"""Score a DUT on one of the ten runnable questions (Q1..Q8, Q1c, Q2c), or measure the baselines.

    python3 score.py [--pdk sky130|ihp_sg13g2|gf180] baseline [Q1 ...]
    python3 score.py [--pdk ...] Q3 my_comparator.sp
    python3 score.py [--pdk ...] --fast Q3 my.sp
    python3 score.py [--pdk ...] bench comp my.sp

Score = log10 of the improvement over the PDK's baseline (baseline = 0); for figures of merit
in dB, score = (baseline - FoM) / 10. A DUT that fails a gate is not scored.
"""

from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

import numpy as np

import bench
from pdk import PDKS, active_pdk_name, set_pdk

OUT = Path("out")

BENCHES = {
    "amp": bench.measure_amp,
    "amp_clk": bench.measure_amp_clk,
    "comp": bench.measure_comp,
    "pd": bench.measure_pd,
    "vco": bench.measure_vco,
    "vco_flicker": bench.measure_vco_flicker,
    "osc": bench.measure_osc,
}

AMP_GATES = [
    ("A0_min_pvt_dB", ">=", 40),
    ("PM_min_pvt_deg", ">=", 60),
    ("fu_min_pvt_Hz", ">=", 5e6),
    ("cl_peaking_max_pvt_dB", "<=", 3.0),
    ("CMRR_dB", ">=", 30),
    ("abs_iin_A", "<=", 1e-6),
]

BASELINES = {
    "Q1": "amp_cr",
    "Q1c": "amp_clk_cr",
    "Q2": "amp_cr",
    "Q2c": "amp_clk_cr",
    "Q3": "comp_sa",
    "Q4": "comp_sa_q4",
    "Q5": "pd_ss",
    "Q6": "lcvco",
    "Q7": "lcvco",
    "Q8": "osc_relax",
}


def questions_for_pdk(pdk_name: str | None = None) -> dict:
    p = PDKS[(pdk_name or active_pdk_name()).lower()]
    amp_clk_gates = [
        ("settled_pvt", "==", True),
        ("cm_err_max_pvt_V", "<=", p.amp_clk_cm_err_max_V),
    ]
    comp_gates = [
        ("resolved_pvt", "==", True),
        ("reset_max_pvt_V", "<=", 0.05),
        ("offset_3sigma_V", "<=", p.comp_offset_3sigma_max_V),
        ("kick_V", "<=", p.comp_kick_max_V),
    ]
    vco_gates = [
        ("f0_Hz", ">=", 1.9e9),
        ("f0_Hz", "<=", 2.3e9),
        ("monotonic", "==", True),
        ("tuning_span", ">=", 0.01),
        ("swing_V", ">=", p.vco_swing_min_V),
        ("osc_pvt", "==", True),
    ]
    return {
        "Q1": {"bench": "amp", "metric": "fu_per_P_Hz_per_W", "better": "max", "gates": list(AMP_GATES)},
        "Q1c": {
            "bench": "amp_clk",
            "metric": "TsE_sJ",
            "better": "min",
            "gates": amp_clk_gates + [("vn_in_rms_V", "<=", 1e-3)],
        },
        "Q2": {"bench": "amp", "metric": "S_in_P_V2W_per_Hz", "better": "min", "gates": list(AMP_GATES)},
        "Q2c": {
            "bench": "amp_clk",
            "metric": "v2E_V2J",
            "better": "min",
            "gates": amp_clk_gates + [("T_settle_s", "<=", 4.5e-9)],
        },
        "Q3": {
            "bench": "comp",
            "metric": "TdE_sJ",
            "better": "min",
            "gates": comp_gates + [("vn_in_rms_V", "<=", 1e-3)],
        },
        "Q4": {
            "bench": "comp",
            "metric": "v2E_V2J",
            "better": "min",
            "gates": comp_gates + [("delay_s", "<=", p.comp_delay_max_s)],
        },
        "Q5": {
            "bench": "pd",
            "metric": "t2P_s2W",
            "better": "min",
            "gates": [
                ("absK_A", ">=", 50e-6),
                ("linearity_err", "<=", 0.25),
                ("lock_err", "<=", 0.10),
                ("P_W", "<=", 100e-6),
                ("kick_V", "<=", 0.05),
                ("lock_pvt", "==", True),
                ("absK_min_pvt_A", ">=", 25e-6),
            ],
        },
        "Q6": {"bench": "vco", "metric": "FoM_dB", "better": "min_dB", "gates": vco_gates},
        "Q7": {
            "bench": "vco_flicker",
            "metric": "FoM_flicker_worst_dB",
            "better": "min_dB",
            "gates": vco_gates + [("FoM_white_dB", "<=", p.vco_fom_white_max_dB)],
        },
        "Q8": {
            "bench": "osc",
            "metric": "TC_worst_corners_ppm_per_C",
            "better": "min",
            "gates": [
                ("f27_Hz", ">=", 1e6),
                ("f27_Hz", "<=", 10e6),
                ("P_W", "<=", p.osc_p_max_W),
                ("supply_pct_per_V", "<=", 10),
                ("swing_V", ">=", p.osc_swing_min_V),
                ("osc_corners", "==", True),
            ],
        },
    }


# Default SKY130 view for backward-compatible imports.
QUESTIONS = questions_for_pdk("sky130")


def baseline_dut_path(q: str, pdk_name: str | None = None, sim_dir: Path | None = None) -> Path:
    p = (pdk_name or active_pdk_name()).lower()
    root = sim_dir or Path(".")
    cand = root / "dut" / p / f"{BASELINES[q]}.sp"
    if cand.is_file():
        return cand
    if p == "sky130":
        return root / "dut" / f"{BASELINES[q]}.sp"
    return cand


def out_dir_for_pdk(pdk_name: str | None = None) -> Path:
    p = (pdk_name or active_pdk_name()).lower()
    return OUT / p


def check(value, op, limit):
    if op == "==":
        return value == limit
    return value is not None and bool(np.isfinite(value)) and {">=": value >= limit, "<=": value <= limit}[op]


def dut_author(text: str) -> str:
    """Extract `* Author: <name>` from a SPICE netlist header (defaults to `baseline`)."""
    for line in text.splitlines():
        s = line.strip()
        if not s:
            continue
        if s.lower().startswith(".subckt"):
            break
        if s.startswith("*") and ":" in s:
            k, _, v = s.lstrip("*").partition(":")
            if k.strip().lower() == "author" and v.strip():
                return v.strip()
    return "baseline"


def dut_repo_path(q: str, pdk_name: str | None = None) -> str:
    """Repository-relative path (`sim/dut/...`) of a PDK's reference netlist for question `q`."""
    p = (pdk_name or active_pdk_name()).lower()
    if p == "sky130":
        return f"sim/dut/{BASELINES[q]}.sp"
    return f"sim/dut/{p}/{BASELINES[q]}.sp"


def measure(name, path, fast=False):
    t = time.time()
    text = Path(path).read_text()
    r = BENCHES[name](text, fast=fast)
    r["runtime_s"] = round(time.time() - t, 1)
    r["dut"] = str(path)
    r["author"] = dut_author(text)
    r["pdk"] = active_pdk_name()
    return r


def score(q, r, base, pdk_name: str | None = None):
    spec = questions_for_pdk(pdk_name)[q]
    gates = [
        {"metric": m, "op": op, "limit": lim, "value": r.get(m), "pass": bool(check(r.get(m), op, lim))}
        for m, op, lim in spec["gates"]
    ]
    v, b = r.get(spec["metric"]), base.get(spec["metric"])
    if v is None or b is None or not (np.isfinite(v) and np.isfinite(b)):
        s = None
    elif spec["better"] == "max":
        s = math.log10(v / b) if v > 0 and b > 0 else None
    elif spec["better"] == "min":
        s = math.log10(b / v) if v > 0 and b > 0 else None
    else:
        s = (b - v) / 10
    ok = all(g["pass"] for g in gates) and s is not None and math.isfinite(s)
    return {
        "question": q,
        "pdk": (pdk_name or active_pdk_name()).lower(),
        "metric": spec["metric"],
        "value": v,
        "baseline": b,
        "gates": gates,
        "pass": ok,
        "score": s if ok else None,
    }


if __name__ == "__main__":
    argv = sys.argv[1:]
    fast = False
    if "--fast" in argv:
        fast = True
        argv.remove("--fast")
    if "--pdk" in argv:
        i = argv.index("--pdk")
        set_pdk(argv[i + 1])
        del argv[i : i + 2]

    pdk_name = active_pdk_name()
    qspec = questions_for_pdk(pdk_name)
    out_dir = out_dir_for_pdk(pdk_name)
    out_dir.mkdir(parents=True, exist_ok=True)

    cmd = argv[0]
    if cmd == "baseline":
        qs = argv[1:] or list(qspec)
        path = out_dir / "baseline.json"
        base = json.loads(path.read_text()) if path.exists() else {}
        base = {q: r for q, r in base.items() if q in qspec}
        done = {}
        for q in qs:
            key = (qspec[q]["bench"], BASELINES[q])
            if key not in done:
                dut_path = baseline_dut_path(q, pdk_name)
                done[key] = measure(qspec[q]["bench"], dut_path)
                print(pdk_name, q, BASELINES[q], "done", done[key]["runtime_s"], "s", flush=True)
            base[q] = done[key]
            path.write_text(json.dumps(base, indent=1, default=float))
        summary = {q: score(q, base[q], base[q], pdk_name) for q in qspec if q in base}
        (out_dir / "baseline-scores.json").write_text(json.dumps(summary, indent=1, default=float))
        if pdk_name == "sky130":
            OUT.mkdir(exist_ok=True)
            (OUT / "baseline.json").write_text(path.read_text())
            (OUT / "baseline-scores.json").write_text((out_dir / "baseline-scores.json").read_text())
        print(
            json.dumps(
                {
                    q: {
                        "value": v["value"],
                        "pass": v["pass"],
                        "failed": [g["metric"] for g in v["gates"] if not g["pass"]],
                    }
                    for q, v in summary.items()
                },
                indent=1,
                default=float,
            )
        )
    elif cmd == "bench":
        name = argv[1]
        r = measure(name, argv[2], fast=fast)
        if not fast:
            out_dir.joinpath(f"bench-{name}-{Path(argv[2]).stem}.json").write_text(
                json.dumps(r, indent=1, default=float)
            )
        print(json.dumps(r, indent=1, default=float))
    else:
        q, dut = cmd, argv[1]
        if fast:
            r = measure(qspec[q]["bench"], dut, fast=True)
            print(json.dumps(r, indent=1, default=float))
            sys.exit(0)
        base_path = out_dir / "baseline.json"
        if not base_path.exists() and pdk_name == "sky130":
            base_path = OUT / "baseline.json"
        base = json.loads(base_path.read_text())[q]
        r = measure(qspec[q]["bench"], dut)
        res = score(q, r, base, pdk_name)
        res["metrics"] = r
        (out_dir / f"{q}-{Path(dut).stem}.json").write_text(json.dumps(res, indent=1, default=float))
        print(
            json.dumps(
                {k: res[k] for k in ("question", "pdk", "metric", "value", "baseline", "pass", "score")},
                indent=1,
                default=float,
            )
        )
