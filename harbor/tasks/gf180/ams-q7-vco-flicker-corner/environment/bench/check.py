"""Check a DUT netlist against PDK (SKY130, IHP SG13G2, GF180MCU) & Grand Challenge rules.

    python3 check.py [--pdk sky130|ihp_sg13g2|gf180] <dut.sp> <question>

Prints OK or the first problem; exit code 0 / 1.

Enforces:
  - flat single `.subckt DUT <ports>` ... `.ends DUT` (no nested helper subcircuits that could
    hide noisy devices from `sim/lptv.py`, and no elements/directives outside `DUT`);
  - no `*#` / `*ng_script` command-comments, no expressions/quotes, no ground aliases (`0`/`gnd`);
  - PDK-specific device allowlists, pin counts, geometry bounds, integer multipliers (`mult == m`
    on SKY130, no ignored `m=` on IHP HBTs/varicaps, no custom diffusion override on GF180);
  - ideal `L` permitted in Q6 and Q7 only (`0.2 nH <= L <= 20 nH`, given Q=10 at 2.1 GHz by bench);
  - at most MAX_DEVICES = 120 device instances inside `DUT`.
"""

from __future__ import annotations

import math
import os
import re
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

IHP_DEVICES = {
    "sg13_lv_nmos": {"kind": "mos", "pins": 4, "lmin": 0.13e-6, "lmax": 10e-6},
    "sg13_lv_pmos": {"kind": "mos", "pins": 4, "lmin": 0.13e-6, "lmax": 10e-6},
    "sg13_hv_nmos": {"kind": "mos", "pins": 4, "lmin": 0.45e-6, "lmax": 10e-6},
    "sg13_hv_pmos": {"kind": "mos", "pins": 4, "lmin": 0.40e-6, "lmax": 10e-6},
    "npn13g2": {"kind": "hbt", "pins": 4},
    "npn13g2l": {"kind": "hbt", "pins": 4},
    "npn13g2v": {"kind": "hbt", "pins": 4},
    "rsil": {"kind": "res", "pins": 3},
    "rppd": {"kind": "res", "pins": 3},
    "rhigh": {"kind": "res", "pins": 3},
    "cap_cmim": {"kind": "cap", "pins": 2},
    "sg13_hv_svaricap": {"kind": "var", "pins": 4},
    "sg13_moscap_n": {"kind": "moscap", "pins": 2},
    "sg13_moscap_p": {"kind": "moscap", "pins": 2},
}

GF180_MOS = frozenset({"nfet_03v3", "pfet_03v3"})
GF180_RES = frozenset({"ppolyf_u", "ppolyf_u_1k", "ppolyf_u_2k", "ppolyf_u_3k", "npolyf_u", "ppolyf_s", "npolyf_s"})
GF180_MIM = frozenset({"cap_mim_2f0_m4m5_noshield"})
GF180_VAR = frozenset({"cap_nmos_03v3", "cap_pmos_03v3"})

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
_NAME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_.\-\[\]<>]*$")
_NODE_RE = re.compile(r"^[A-Za-z0-9_.\-\[\]<>]+$")
_GROUND_RE = re.compile(r"^(?:0+(?:\.0*)?|\.?0+|gnd!?)$", re.I)


class Bad(Exception):
    pass


def _spice_num(text: str) -> float:
    m = re.match(r"^([-+]?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?)(meg|mil|[tgkmunpf])?$", text.strip().lower())
    if not m:
        raise Bad(f"not a valid numeric literal: {text!r}")
    val = float(m.group(1)) * _SUFFIX.get(m.group(2), 1.0)
    if not math.isfinite(val):
        raise Bad(f"non-finite numeric literal: {text!r}")
    return val


def _whole(val: float, what: str, lo: int = 1, hi: int = 100) -> int:
    if val < lo or val > hi or val != int(val):
        raise Bad(f"{what}={val:g} must be a whole number in [{lo}, {hi}]")
    return int(val)


def _in_range(val: float, lo: float, hi: float, what: str) -> None:
    if not (lo * (1 - 1e-9) <= val <= hi * (1 + 1e-9)):
        raise Bad(f"{what}={val:g} outside allowed range [{lo:g}, {hi:g}]")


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


def _parse_flat_body(path: Path, q: str, allow_inline_semicolon: bool = False) -> list[str]:
    """Parse flat `.subckt DUT <ports>` ... `.ends` and return body element lines."""
    text = path.read_text(encoding="utf-8", errors="replace")
    joined: list[str] = []
    for raw in text.splitlines():
        s = raw.rstrip("\r").strip()
        if not s:
            continue
        low = s.lower()
        if low.startswith("*#") or low.startswith("*ng_script"):
            raise Bad("`*#` and `*ng_script` command comments are forbidden")
        if s.startswith("*"):
            continue
        if not allow_inline_semicolon:
            for bad_ch in ("{", "}", "'", '"', ";", "$"):
                if bad_ch in s:
                    raise Bad(f"character {bad_ch!r} is not allowed (no expressions, quotes, or inline comments)")
        else:
            s = s.split(";", 1)[0].strip()
        if s.startswith("+") and joined:
            joined[-1] += " " + s[1:].strip()
        else:
            joined.append(s)

    if not joined:
        raise Bad("netlist is empty")
    subckts = [i for i, l in enumerate(joined) if l.lower().startswith(".subckt")]
    ends = [i for i, l in enumerate(joined) if l.lower().startswith(".ends")]
    if len(subckts) != 1 or len(ends) != 1:
        raise Bad("netlist must contain exactly one flat `.subckt DUT ... .ends DUT` (no nested helper subcircuits)")
    if subckts[0] != 0 or ends[0] != len(joined) - 1:
        raise Bad("nothing except comments may appear outside `.subckt DUT ... .ends DUT`")

    head = joined[0].split()
    expected_pins = PORTS[q].lower().split()
    if len(head) < 3 or head[1].lower() != "dut" or [p.lower() for p in head[2:]] != expected_pins:
        raise Bad(f".subckt header must be `.subckt DUT {PORTS[q]}`")

    body = joined[1:-1]
    if not body:
        raise Bad("subcircuit DUT has no devices")
    if len(body) > MAX_DEVICES:
        raise Bad(f"more than {MAX_DEVICES} devices ({len(body)})")
    return body


def _check_inductor(toks: list[str], q: str, line: str) -> None:
    if q not in ("Q6", "Q7"):
        raise Bad("ideal inductors are allowed in Q6 and Q7 only")
    if len(toks) < 4:
        raise Bad(f"malformed inductor line: {line}")
    for n in toks[1:3]:
        if _GROUND_RE.match(n) or not _NODE_RE.match(n):
            raise Bad(f"{toks[0]}: invalid node {n!r} (use VSS, not 0 or gnd)")
    val = _spice_num(toks[3].split("=")[-1])
    if not (L_MIN_H <= val <= L_MAX_H):
        raise Bad(f"inductor {toks[0]}={toks[3]} outside physical bounds [{L_MIN_H * 1e9:g} nH, {L_MAX_H * 1e9:g} nH]")
    for extra in toks[4:]:
        if not extra.lower().startswith("m="):
            raise Bad(f"{toks[0]}: unsupported inductor parameter {extra}")
        _whole(_spice_num(extra.split("=", 1)[1]), f"{toks[0]} m")


def _split_x_instance(toks: list[str], line: str) -> tuple[str, list[str], str, dict[str, float]]:
    name = toks[0]
    if not _NAME_RE.match(name):
        raise Bad(f"bad element name: {name}")
    positional: list[str] = []
    params: dict[str, float] = {}
    for tok in toks[1:]:
        if "=" in tok:
            k, _, v = tok.partition("=")
            k = k.lower()
            if not k or k in params:
                raise Bad(f"{name}: bad or duplicate parameter {tok}")
            params[k] = _spice_num(v)
        else:
            if params:
                raise Bad(f"{name}: positional token {tok} after parameter")
            positional.append(tok)
    if len(positional) < 2:
        raise Bad(f"{name}: malformed X instance: {line}")
    nodes = positional[:-1]
    for n in nodes:
        if _GROUND_RE.match(n) or not _NODE_RE.match(n):
            raise Bad(f"{name}: node {n!r} is not allowed (use VSS, not 0 or gnd)")
    model = positional[-1].lower()
    return name, nodes, model, params


def _check_sky130(path: Path, q: str) -> int:
    checker = find_check_circuit()
    cmd = [
        sys.executable,
        str(checker),
        str(path),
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
        raise Bad(msg.splitlines()[0])

    body = _parse_flat_body(path, q, allow_inline_semicolon=True)
    for line in body:
        toks = line.split()
        if not toks or toks[0].startswith("."):
            raise Bad(f"directives are not allowed inside DUT: {line}")
        c = toks[0][0].upper()
        if c not in ("X", "L"):
            raise Bad(f"only SKY130 PDK X-devices (and ideal L in Q6/Q7) are allowed inside DUT: {line}")
        if c == "L":
            _check_inductor(toks, q, line)
    return len(body)


def _check_ihp(path: Path, q: str) -> int:
    body = _parse_flat_body(path, q)
    seen: set[str] = set()
    for line in body:
        toks = line.split()
        if toks[0].startswith("."):
            raise Bad(f"directives are not allowed inside DUT: {line}")
        ename = toks[0].lower()
        if ename in seen:
            raise Bad(f"duplicate element name {toks[0]}")
        seen.add(ename)
        c = ename[0]
        if c == "l":
            _check_inductor(toks, q, line)
            continue
        if c != "x":
            raise Bad(f"{toks[0]}: only IHP SG13G2 PDK X-devices (and ideal L in Q6/Q7) are allowed")
        name, nodes, model, params = _split_x_instance(toks, line)
        if model not in IHP_DEVICES:
            raise Bad(f"{name}: unknown or disallowed IHP model {model!r}")
        spec = IHP_DEVICES[model]
        if len(nodes) != spec["pins"]:
            raise Bad(f"{name}: {model} expects {spec['pins']} nodes, got {len(nodes)}")
        kind = spec["kind"]
        if kind == "mos":
            extra = set(params) - {"w", "l", "ng", "m"}
            if extra:
                raise Bad(f"{name}: {model} takes w, l, ng, m only (not {', '.join(sorted(extra))})")
            if "w" not in params or "l" not in params:
                raise Bad(f"{name}: {model} requires w and l")
            ng = _whole(params.get("ng", 1.0), f"{name} ng", 1, 100)
            _whole(params.get("m", 1.0), f"{name} m", 1, 100)
            _in_range(params["w"] / ng, 0.15e-6, 10e-6, f"{name} w/ng")
            _in_range(params["l"], spec["lmin"], spec["lmax"], f"{name} l")
        elif kind == "hbt":
            if "m" in params:
                raise Bad(f"{name}: m is not allowed on {model} (ngspice ignores m on IHP HBTs; use Nx)")
            extra = set(params) - {"nx"}
            if extra:
                raise Bad(f"{name}: {model} takes Nx only (not {', '.join(sorted(extra))})")
            _whole(params.get("nx", 1.0), f"{name} Nx", 1, 10)
        elif kind == "res":
            extra = set(params) - {"w", "l", "m"}
            if extra:
                raise Bad(f"{name}: {model} takes w, l, m only (not {', '.join(sorted(extra))})")
            if "w" not in params or "l" not in params:
                raise Bad(f"{name}: {model} requires w and l")
            _in_range(params["w"], 0.5e-6, 100e-6, f"{name} w")
            _in_range(params["l"], 0.5e-6, 250e-6, f"{name} l")
            _whole(params.get("m", 1.0), f"{name} m", 1, 100)
        elif kind == "cap":
            extra = set(params) - {"w", "l", "m"}
            if extra:
                raise Bad(f"{name}: {model} takes w, l, m only (not {', '.join(sorted(extra))})")
            if "w" not in params or "l" not in params:
                raise Bad(f"{name}: {model} requires w and l")
            _in_range(params["w"], 1.14e-6, 75e-6, f"{name} w")
            _in_range(params["l"], 1.14e-6, 75e-6, f"{name} l")
            _whole(params.get("m", 1.0), f"{name} m", 1, 100)
        elif kind == "var":
            if "m" in params:
                raise Bad(f"{name}: m is not allowed on {model} (ngspice ignores m on sg13_hv_svaricap; use Nx/Ny)")
            extra = set(params) - {"w", "l", "nx", "ny"}
            if extra:
                raise Bad(f"{name}: {model} takes w, l, Nx, Ny only (not {', '.join(sorted(extra))})")
            if "w" not in params or "l" not in params:
                raise Bad(f"{name}: {model} requires w and l")
            _in_range(params["w"], 0.5e-6, 50e-6, f"{name} w")
            _in_range(params["l"], 0.3e-6, 10e-6, f"{name} l")
            _whole(params.get("nx", 1.0), f"{name} Nx", 1, 20)
            _whole(params.get("ny", 1.0), f"{name} Ny", 1, 20)
        elif kind == "moscap":
            extra = set(params) - {"w", "l", "m", "ng"}
            if extra:
                raise Bad(f"{name}: {model} takes w, l, m, ng only (not {', '.join(sorted(extra))})")
            if "w" not in params or "l" not in params:
                raise Bad(f"{name}: {model} requires w and l")
            _in_range(params["w"], 0.5e-6, 100e-6, f"{name} w")
            _in_range(params["l"], 0.5e-6, 100e-6, f"{name} l")
            _whole(params.get("m", 1.0), f"{name} m", 1, 100)
            _whole(params.get("ng", 1.0), f"{name} ng", 1, 100)
    return len(body)


def _check_gf180(path: Path, q: str) -> int:
    body = _parse_flat_body(path, q)
    seen: set[str] = set()
    for line in body:
        toks = line.split()
        if toks[0].startswith("."):
            raise Bad(f"directives are not allowed inside DUT: {line}")
        ename = toks[0].lower()
        if ename in seen:
            raise Bad(f"duplicate element name {toks[0]}")
        seen.add(ename)
        c = ename[0]
        if c == "l":
            _check_inductor(toks, q, line)
            continue
        if c != "x":
            raise Bad(f"{toks[0]}: only GF180MCU PDK X-devices (and ideal L in Q6/Q7) are allowed")
        name, nodes, model, params = _split_x_instance(toks, line)
        if model in GF180_MOS:
            if len(nodes) != 4:
                raise Bad(f"{name}: {model} expects 4 nodes (d g s b), got {len(nodes)}")
            extra = set(params) - {"w", "l", "nf", "m"}
            if extra:
                raise Bad(
                    f"{name}: {model} takes w, l, nf, m only (not {', '.join(sorted(extra))}; "
                    "diffusion parasitics and par=m are set by the bench)"
                )
            if "w" not in params or "l" not in params:
                raise Bad(f"{name}: {model} requires w and l")
            _in_range(params["w"], 0.22e-6, 100e-6, f"{name} w")
            _in_range(params["l"], 0.28e-6, 50e-6, f"{name} l")
            nf = _whole(params.get("nf", 1.0), f"{name} nf", 1, 100)
            _in_range(params["w"] / nf, 0.22e-6, 100e-6, f"{name} finger width w/nf")
            _whole(params.get("m", 1.0), f"{name} m", 1, 100)
        elif model in GF180_RES:
            if len(nodes) != 3:
                raise Bad(f"{name}: {model} expects 3 nodes (a b sub), got {len(nodes)}")
            extra = set(params) - {"r_length", "r_width", "m"}
            if extra:
                raise Bad(f"{name}: {model} takes r_length, r_width, m only (not {', '.join(sorted(extra))})")
            if "r_length" not in params or "r_width" not in params:
                raise Bad(f"{name}: {model} requires r_length and r_width")
            _in_range(params["r_width"], 0.8e-6, 50e-6, f"{name} r_width")
            _in_range(params["r_length"], 0.8e-6, 2000e-6, f"{name} r_length")
            _whole(params.get("m", 1.0), f"{name} m", 1, 100)
        elif model in GF180_MIM:
            if len(nodes) != 2:
                raise Bad(f"{name}: {model} expects 2 nodes (top bot), got {len(nodes)}")
            extra = set(params) - {"c_width", "c_length", "m"}
            if extra:
                raise Bad(f"{name}: {model} takes c_width, c_length, m only (not {', '.join(sorted(extra))})")
            if "c_width" not in params or "c_length" not in params:
                raise Bad(f"{name}: {model} requires c_width and c_length")
            _in_range(params["c_width"], 5e-6, 100e-6, f"{name} c_width")
            _in_range(params["c_length"], 5e-6, 100e-6, f"{name} c_length")
            _whole(params.get("m", 1.0), f"{name} m", 1, 100)
        elif model in GF180_VAR:
            if len(nodes) != 2:
                raise Bad(f"{name}: {model} expects 2 nodes (g b), got {len(nodes)}")
            extra = set(params) - {"c_width", "c_length"}
            if extra:
                raise Bad(f"{name}: {model} takes c_width and c_length only (not {', '.join(sorted(extra))})")
            if "c_width" not in params or "c_length" not in params:
                raise Bad(f"{name}: {model} requires c_width and c_length")
            _in_range(params["c_width"], 0.5e-6, 100e-6, f"{name} c_width")
            _in_range(params["c_length"], 0.5e-6, 100e-6, f"{name} c_length")
        else:
            raise Bad(f"{name}: unknown or disallowed GF180MCU model {model!r}")
    return len(body)


def check_file(path: Path | str, q: str, pdk: str | None = None) -> int:
    if q not in PORTS:
        raise Bad(f"unknown question {q!r}")
    p = Path(path)
    if not p.is_file() or not p.read_text(encoding="utf-8", errors="replace").strip():
        raise Bad(f"{p} is missing or empty")

    pdk_name = (pdk or os.environ.get("AMS_PDK", "sky130")).strip().lower()
    if pdk_name == "sky130":
        return _check_sky130(p, q)
    if pdk_name == "ihp_sg13g2":
        return _check_ihp(p, q)
    if pdk_name == "gf180":
        return _check_gf180(p, q)
    raise Bad(f"unknown PDK {pdk_name!r}")


if __name__ == "__main__":
    argv = sys.argv[1:]
    pdk_arg = None
    if "--pdk" in argv:
        i = argv.index("--pdk")
        pdk_arg = argv[i + 1]
        del argv[i : i + 2]
    if len(argv) != 2:
        print("usage: python3 check.py [--pdk sky130|ihp_sg13g2|gf180] <dut.sp> <question>")
        sys.exit(2)
    try:
        k = check_file(argv[0], argv[1], pdk=pdk_arg)
        print(f"OK: {k} devices")
    except (Bad, OSError) as e:
        print(f"NOT OK: {e}")
        sys.exit(1)
