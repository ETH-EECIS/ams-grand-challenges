"""Compare the topology of two DUT netlists (report only; it does not change the score).

    python3 topo.py <baseline.sp> <dut.sp>

Topology here is the circuit graph with sizes and device flavours left out: a device is its class
(nmos, pmos, res, cap, ind) and its terminal roles (MOS drain and source are interchangeable, the gate
and the body are not), a net is a port name, vdd, or an unnamed internal node. Identical devices in
parallel count once, so splitting a transistor into fingers or setting M= is not a topology change.
Two netlists have the same topology when their graphs are isomorphic; this is decided by
Weisfeiler-Lehman refinement.
"""

from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter


def _h(x: str) -> str:
    return hashlib.sha256(x.encode()).hexdigest()[:16]


def devices(text: str):
    """[(class, ((role, net), ...))] of the subckt body, in the netlist subset check.py accepts."""
    joined, out, ports = [], [], []
    for raw in text.splitlines():
        s = raw.strip()
        if s.startswith("+") and joined:
            joined[-1] += " " + s[1:].strip()
        elif s and not s.startswith("*"):
            joined.append(s.split(";")[0].strip())
    for l in joined:
        t = l.split()
        if l.lower().startswith(".subckt"):
            ports = [p.upper() for p in t[2:]]
            continue
        if l.startswith("."):
            continue
        c = t[0][0].upper()
        if c == "X":
            rest = [x for x in t[1:] if "=" not in x]
            model = rest[-1].lower().split("__")[-1]
            nodes = rest[:-1]
            if "nfet" in model or "pfet" in model:
                cls = "nmos" if "nfet" in model else "pmos"
                out.append((cls, (("ds", nodes[0]), ("g", nodes[1]), ("ds", nodes[2]), ("b", nodes[3]))))
            elif model.startswith("res"):
                if len(nodes) == 3:
                    out.append(("res", (("t", nodes[0]), ("t", nodes[1]), ("b", nodes[2]))))
                else:
                    out.append(("res", (("t", nodes[0]), ("t", nodes[1]))))
            elif model.startswith("cap_var"):
                out.append(("var", (("t", nodes[0]), ("t", nodes[1]), ("b", nodes[2]))))
            elif model.startswith("cap"):
                out.append(("cap", (("t", nodes[0]), ("t", nodes[1]))))
        elif c in "RCL":
            out.append(({"R": "res", "C": "cap", "L": "ind"}[c], (("t", t[1]), ("t", t[2]))))
    return ports, out


def signature(text: str, rounds: int = 6):
    ports, devs = devices(text)
    named = set(ports) | {"VDD"}

    def net_label(n):
        u = n.upper()
        return u if u in named else "net"

    # identical devices in parallel count once
    uniq = sorted({(cls, tuple(sorted((r, n.upper()) for r, n in terms))) for cls, terms in devs})
    nets = sorted({n for _, terms in uniq for _, n in terms})
    lab_d = {i: cls for i, (cls, _) in enumerate(uniq)}
    lab_n = {n: net_label(n) for n in nets}
    for _ in range(rounds):
        new_d = {
            i: _h(lab_d[i] + "|" + ",".join(sorted(f"{r}:{lab_n[n]}" for r, n in terms)))
            for i, (_, terms) in enumerate(uniq)
        }
        new_n = {
            n: _h(
                lab_n[n]
                + "|"
                + ",".join(sorted(f"{r}:{lab_d[i]}" for i, (_, terms) in enumerate(uniq) for r, m in terms if m == n))
            )
            for n in nets
        }
        lab_d, lab_n = new_d, new_n
    sig = _h(",".join(sorted(lab_d.values())) + "#" + ",".join(sorted(lab_n.values())))
    return sig, dict(Counter(cls for cls, _ in uniq)), len([n for n in nets if net_label(n) == "net"])


def compare(baseline_text: str, dut_text: str) -> dict:
    s0, c0, n0 = signature(baseline_text)
    s1, c1, n1 = signature(dut_text)
    return {
        "changed": s0 != s1,
        "devices": c1,
        "internal_nets": n1,
        "baseline_devices": c0,
        "baseline_internal_nets": n0,
    }


if __name__ == "__main__":
    print(json.dumps(compare(open(sys.argv[1]).read(), open(sys.argv[2]).read()), indent=1))
