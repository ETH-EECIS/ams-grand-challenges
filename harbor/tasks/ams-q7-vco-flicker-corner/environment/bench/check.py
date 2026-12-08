"""Check a DUT netlist against SKY130 PDK & Grand Challenge rules before simulation.

    python3 check.py <dut.sp> <question>      prints OK or the first problem; exit code 0 / 1

Delegates device legality, SKY130 geometry bins, `mult == m` mismatch enforcement, positive
finite values, and `*#`/`*ng_script` command-comment rejection to the shared Analog Arena
`check_circuit.py` (`--enforce-sky130-geometry`), then enforces the flat single-subcircuit
structure required by the LPTV noise engine:
  - exactly one `.subckt DUT <ports>` ... `.ends DUT` (no nested helper subcircuits that could
    hide noisy devices from `sim/lptv.py`, and no top-level elements outside `DUT`);
  - SKY130 PDK devices only in Q1-Q5 and Q8; Q6-Q7 additionally allow ideal `L` (given Q=10 at
    2.1 GHz by the VCO testbench);
  - at most MAX_DEVICES = 120 device instances inside `DUT`, and ideal inductors in Q6/Q7 bounded
    to physical on-chip values (`0.2 nH <= L <= 20 nH`).
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

PORTS = {
    "Q1": "VSS INP INN OUT IB",
    "Q1c": "VSS CLK INP INN OUTP OUTN",
    "Q2": "VSS INP INN OUT IB",
    "Q2c": "VSS CLK INP INN OUTP OUTN",
    "Q3": "VSS CLK INP INN OUTP OUTN",
    "Q4": "VSS CLK INP INN OUTP OUTN",
    "Q5": "VSS REF OSC OUT IB",
    "Q6": "VSS VCTRL OUT",
    "Q7": "VSS VCTRL OUT",
    "Q8": "VSS OUT",
}

ALLOWED_PDK = (
    "sky130_fd_pr__nfet_01v8",
    "sky130_fd_pr__nfet_01v8_lvt",
    "sky130_fd_pr__pfet_01v8",
    "sky130_fd_pr__pfet_01v8_lvt",
    "sky130_fd_pr__pfet_01v8_hvt",
    "sky130_fd_pr__res_xhigh_po",
    "sky130_fd_pr__res_high_po",
    "sky130_fd_pr__res_generic_po",
    "sky130_fd_pr__cap_mim_m3_1",
    "sky130_fd_pr__cap_mim_m3_2",
    "sky130_fd_pr__cap_var_lvt",
)

MAX_DEVICES = 120
L_MIN_H, L_MAX_H = 0.2e-9, 20e-9  # physical on-chip inductor bounds for Q6/Q7 (0.2 nH to 20 nH)
_SUFFIX = {
    "t": 1e12,
    "g": 1e9,
    "meg": 1e6,
    "k": 1e3,
    "m": 1e-3,
    "u": 1e-6,
    "n": 1e-9,
    "p": 1e-12,
    "f": 1e-15,
    "mil": 25.4e-6,
}


def _spice_num(text: str) -> float:
    import re

    m = re.match(r"^([-+]?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?)(meg|mil|[tgkmunpf])?$", text.strip().lower())
    if not m:
        raise Bad(f"not a valid numeric literal: {text!r}")
    return float(m.group(1)) * _SUFFIX.get(m.group(2), 1.0)


class Bad(Exception):
    pass


def find_check_circuit() -> Path:
    """Locate the shared Analog Arena SKY130 check_circuit.py."""
    here = Path(__file__).resolve().parent
    env_path = os.environ.get("ANALOG_ARENA_CHECK_CIRCUIT")
    candidates = [
        Path(env_path) if env_path else None,
        Path("/opt/analog-arena/check_circuit.py"),
        here / "analog-arena/check_circuit.py",
        here.parent / "analog-arena/check_circuit.py",
        here.parents[1] / "tools/netlist_checker/check_circuit.py" if len(here.parents) > 1 else None,
    ]
    for p in candidates:
        if p is not None and p.is_file():
            return p
    raise Bad("shared check_circuit.py not found")


def _check_flat_structure(path: Path, q: str) -> int:
    """Verify exactly one flat `.subckt DUT <ports>` ... `.ends` and count devices."""
    text = path.read_text(encoding="utf-8", errors="replace")
    joined: list[str] = []
    for raw in text.split("\n"):
        s = raw.rstrip("\r").strip()
        if not s:
            continue
        if s.startswith("+") and joined:
            joined[-1] += " " + s[1:].strip()
        elif not s.startswith("*"):
            joined.append(s.split(";", 1)[0].strip())
    if not joined:
        raise Bad("netlist is empty")

    subckts = [i for i, l in enumerate(joined) if l.lower().startswith(".subckt")]
    ends = [i for i, l in enumerate(joined) if l.lower().startswith(".ends")]
    if len(subckts) != 1 or len(ends) != 1:
        raise Bad("netlist must contain exactly one flat `.subckt DUT ... .ends DUT` (no nested helper subcircuits)")
    if subckts[0] != 0 or ends[0] != len(joined) - 1:
        raise Bad("nothing except comments may appear outside `.subckt DUT ... .ends DUT`")

    body = joined[1:-1]
    if not body:
        raise Bad("subcircuit DUT has no devices")
    n = 0
    for line in body:
        toks = line.split()
        if not toks or toks[0].startswith("."):
            raise Bad(f"directives are not allowed inside DUT: {line}")
        c = toks[0][0].upper()
        if c not in ("X", "L"):
            raise Bad(f"only SKY130 PDK X-devices (and ideal L in Q6/Q7) are allowed inside DUT: {line}")
        if c == "L":
            if q not in ("Q6", "Q7"):
                raise Bad("ideal inductors are allowed in Q6 and Q7 only")
            if len(toks) < 4:
                raise Bad(f"malformed inductor line: {line}")
            val = _spice_num(toks[3].split("=")[-1])
            if not (L_MIN_H <= val <= L_MAX_H):
                raise Bad(
                    f"inductor {toks[0]}={toks[3]} outside physical bounds [{L_MIN_H * 1e9:g} nH, {L_MAX_H * 1e9:g} nH]"
                )
        n += 1
    if n > MAX_DEVICES:
        raise Bad(f"more than {MAX_DEVICES} devices ({n})")
    return n


def check_file(path: Path | str, q: str) -> int:
    if q not in PORTS:
        raise Bad(f"unknown question {q!r}")
    p = Path(path)
    if not p.is_file() or not p.read_text(encoding="utf-8", errors="replace").strip():
        raise Bad(f"{p} is missing or empty")

    checker = find_check_circuit()
    cmd = [
        sys.executable,
        str(checker),
        str(p),
        "--require-subcircuit",
        "DUT",
        *PORTS[q].split(),
        "--enforce-sky130-geometry",
        "--allow-pdk",
        *ALLOWED_PDK,
    ]
    if q in ("Q6", "Q7"):
        cmd += ["--allow-ideal", "L"]

    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        msg = (proc.stdout + proc.stderr).strip() or "check_circuit.py rejected netlist"
        first = msg.splitlines()[0]
        raise Bad(first)

    return _check_flat_structure(p, q)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("usage: python3 check.py <dut.sp> <question>")
        sys.exit(2)
    try:
        k = check_file(sys.argv[1], sys.argv[2])
        print(f"OK: {k} devices")
    except (Bad, OSError) as e:
        print(f"NOT OK: {e}")
        sys.exit(1)
