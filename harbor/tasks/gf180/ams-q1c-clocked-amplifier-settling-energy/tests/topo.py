"""Compare the topology of DUT netlists, within one PDK or across the three.

    python3 topo.py <baseline.sp> <dut.sp>                     # does the DUT differ from the baseline?
    python3 topo.py --same <sky130.sp> <ihp_sg13g2.sp> <gf180.sp>    # exit 1 unless all are one topology

An answer to a grand challenge is one topology that works on all three PDKs; only its sizing may differ.

Topology here is the circuit graph with sizes and device flavours left out: a device is its class
(nmos, pmos, var, res, cap, ind, bjt) and its terminal roles (MOS drain and source are interchangeable,
the gate and the body are not), a net is a port name, vdd, or an unnamed internal node. What each PDK
builds in its own way does not count as a difference:
- identical devices in parallel count once, so fingers, M= and split transistors are free;
- resistors in series or in parallel count as one resistor (a temperature-compensated resistor is made
  of two materials), and a resistor's body terminal is left out;
- a varactor is one device between two nodes, whether it is a MOS with drain and source tied or a MOS
  capacitor.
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


def device_class(model: str) -> str:
    """Class of a PDK device of SKY130, IHP SG13G2 or GF180MCU."""
    m = model.lower().split("__")[-1]
    if m.startswith(("cap_var", "cap_nmos", "cap_pmos")) or "varicap" in m or "moscap" in m:
        return "var"
    if "nfet" in m or "nmos" in m:
        return "nmos"
    if "pfet" in m or "pmos" in m:
        return "pmos"
    if m.startswith("cap"):
        return "cap"
    if m.startswith(("res", "rsil", "rppd", "rhigh", "ppolyf", "npolyf")):
        return "res"
    if m.startswith("npn"):
        return "bjt"
    raise ValueError(f"unknown device model {model!r}")


def _merge_resistors(devs, ports):
    """Series and parallel resistors as one: [(class, terminals)] with every such group replaced by one resistor."""
    fixed = {p.upper() for p in ports} | {"VDD"}
    rest = [d for d in devs if d[0] != "res"]
    used = {n.upper() for _, terms in rest for _, n in terms}
    res = {tuple(sorted(n.upper() for _, n in terms)) for c, terms in devs if c == "res"}
    while True:
        res = {r for r in res if r[0] != r[1]}
        for n in sorted({n for r in res for n in r} - fixed - used):
            at = [r for r in res if n in r]
            if len(at) == 2:  # an internal node between two resistors only
                res -= set(at)
                res.add(tuple(sorted(next(x for x in r if x != n) for r in at)))
                break
        else:
            return rest + [("res", (("t", a), ("t", b))) for a, b in sorted(res)]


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
            nodes, cls = rest[:-1], device_class(rest[-1])
            if cls in ("nmos", "pmos"):
                d, g, s_, b = nodes
                if d.upper() == s_.upper():
                    out.append(("var", (("g", g), ("c", d))))
                else:
                    out.append((cls, (("ds", d), ("g", g), ("ds", s_), ("b", b))))
            elif cls == "bjt":
                out.append((cls, tuple(zip("cbes", nodes))))
            elif cls == "var":
                out.append((cls, (("g", nodes[0]), ("c", nodes[1]))))
            else:
                out.append((cls, (("t", nodes[0]), ("t", nodes[1]))))
        elif c in "RCL":
            out.append(({"R": "res", "C": "cap", "L": "ind"}[c], (("t", t[1]), ("t", t[2]))))
    return ports, _merge_resistors(out, ports)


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


def same(texts) -> bool:
    """True when all netlists are one topology."""
    return len({signature(t)[0] for t in texts}) == 1


MIN_WIDTH_UM = (0.42, 0.22, 0.15)  # smallest transistor of SKY130, GF180MCU and IHP SG13G2


def unround_sizes(text: str) -> list[str]:
    """MOS devices no layout engineer would draw. A finger is at most 10 um wide; its width is a multiple of
    0.5 um from 1 um up and of 0.1 um below, or the PDK minimum."""
    bad = []
    for line in text.splitlines():
        t = line.split()
        if not t or t[0][0] not in "xX":
            continue
        par = {k.lower(): v for k, v in (x.split("=") for x in t if "=" in x)}
        model = [x for x in t if "=" not in x][-1]
        if device_class(model) not in ("nmos", "pmos"):
            continue
        um = lambda v: float(v[:-1]) if v[-1] == "u" else float(v)
        finger = um(par["w"]) / float(par.get("nf", par.get("ng", 1)))
        step = 0.5 if finger >= 1 else 0.1
        ok = abs(finger / step - round(finger / step)) < 1e-6 or any(abs(finger - m) < 1e-9 for m in MIN_WIDTH_UM)
        if not ok or finger > 10 + 1e-9:
            bad.append(f"{t[0]}: finger {finger:g} um")
    return bad


if __name__ == "__main__":
    if sys.argv[1] == "--same":
        ok = same([open(f).read() for f in sys.argv[2:]])
        print("same topology" if ok else "different topologies")
        sys.exit(not ok)
    print(json.dumps(compare(open(sys.argv[1]).read(), open(sys.argv[2]).read()), indent=1))
