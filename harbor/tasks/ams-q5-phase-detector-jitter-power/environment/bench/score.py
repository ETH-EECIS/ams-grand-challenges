"""Score a DUT on one of the eight runnable questions, or measure the baselines.

    python3 score.py baseline [Q1 ...]     # measure each question's baseline -> out/baseline.json
    python3 score.py Q3 my_comparator.sp   # gates, figure of merit, score vs baseline
    python3 score.py --fast Q3 my.sp       # quick nominal tt/27C check (skips PVT/MC/LPTV)
    python3 score.py bench comp my.sp      # raw metrics of one bench

Score = log10 of the improvement over the baseline (baseline = 0); for figures of merit in dB,
score = (baseline - FoM) / 10. A DUT that fails a gate is not scored. Gate limits are in QUESTIONS.
"""

from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

import numpy as np

import bench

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

# Gates hold at tt 27 C unless named *_pvt (worst of 5 corners x 3 temperatures) or offset (mismatch MC).
AMP_GATES = [
    ("A0_min_pvt_dB", ">=", 40),
    ("PM_min_pvt_deg", ">=", 60),
    ("fu_min_pvt_Hz", ">=", 5e6),
    ("cl_peaking_max_pvt_dB", "<=", 3.0),
    ("CMRR_dB", ">=", 30),
    ("abs_iin_A", "<=", 1e-6),
]
AMP_CLK_GATES = [
    ("settled_pvt", "==", True),
    ("cm_err_max_pvt_V", "<=", 0.15),
]
COMP_GATES = [
    ("resolved_pvt", "==", True),
    ("reset_max_pvt_V", "<=", 0.05),
    ("offset_3sigma_V", "<=", 0.04),
    ("kick_V", "<=", 0.1),
]
VCO_GATES = [
    ("f0_Hz", ">=", 1.9e9),
    ("f0_Hz", "<=", 2.3e9),
    ("monotonic", "==", True),
    ("tuning_span", ">=", 0.01),
    ("swing_V", ">=", 1.2),
    ("osc_pvt", "==", True),
]

QUESTIONS = {
    "Q1": {"bench": "amp", "metric": "fu_per_P_Hz_per_W", "better": "max", "gates": AMP_GATES},
    "Q1c": {
        "bench": "amp_clk",
        "metric": "TsE_sJ",
        "better": "min",
        "gates": AMP_CLK_GATES + [("vn_in_rms_V", "<=", 1e-3)],
    },
    "Q2": {"bench": "amp", "metric": "S_in_P_V2W_per_Hz", "better": "min", "gates": AMP_GATES},
    "Q2c": {
        "bench": "amp_clk",
        "metric": "v2E_V2J",
        "better": "min",
        "gates": AMP_CLK_GATES + [("T_settle_s", "<=", 4.5e-9)],
    },
    "Q3": {"bench": "comp", "metric": "TdE_sJ", "better": "min", "gates": COMP_GATES + [("vn_in_rms_V", "<=", 1e-3)]},
    "Q4": {"bench": "comp", "metric": "v2E_V2J", "better": "min", "gates": COMP_GATES + [("delay_s", "<=", 500e-12)]},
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
    "Q6": {"bench": "vco", "metric": "FoM_dB", "better": "min_dB", "gates": VCO_GATES},
    "Q7": {
        "bench": "vco_flicker",
        "metric": "FoM_flicker_worst_dB",
        "better": "min_dB",
        "gates": VCO_GATES + [("FoM_white_dB", "<=", -182)],
    },
    "Q8": {
        "bench": "osc",
        "metric": "TC_worst_corners_ppm_per_C",
        "better": "min",
        "gates": [
            ("f27_Hz", ">=", 1e6),
            ("f27_Hz", "<=", 10e6),
            ("P_W", "<=", 100e-6),
            ("supply_pct_per_V", "<=", 10),
            ("swing_V", ">=", 0.9),
            ("osc_corners", "==", True),
        ],
    },
}

# Best-known structure per question (dut/<name>.sp); the reference every score is measured against.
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


def check(value, op, limit):
    if op == "==":
        return value == limit
    return value is not None and bool(np.isfinite(value)) and {">=": value >= limit, "<=": value <= limit}[op]


def measure(name, path, fast=False):
    t = time.time()
    r = BENCHES[name](Path(path).read_text(), fast=fast)
    r["runtime_s"] = round(time.time() - t, 1)
    r["dut"] = str(path)
    return r


def score(q, r, base):
    spec = QUESTIONS[q]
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
        "metric": spec["metric"],
        "value": v,
        "baseline": b,
        "gates": gates,
        "pass": ok,
        "score": s if ok else None,
    }


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    argv = sys.argv[1:]
    fast = False
    if "--fast" in argv:
        fast = True
        argv.remove("--fast")
    cmd = argv[0]
    if cmd == "baseline":
        qs = argv[1:] or list(QUESTIONS)
        path = OUT / "baseline.json"
        base = json.loads(path.read_text()) if path.exists() else {}
        base = {q: r for q, r in base.items() if q in QUESTIONS}
        done = {}
        for q in qs:
            key = (QUESTIONS[q]["bench"], BASELINES[q])
            if key not in done:
                done[key] = measure(QUESTIONS[q]["bench"], Path("dut") / f"{BASELINES[q]}.sp")
                print(q, BASELINES[q], "done", done[key]["runtime_s"], "s", flush=True)
            base[q] = done[key]
            path.write_text(json.dumps(base, indent=1, default=float))
        summary = {q: score(q, base[q], base[q]) for q in QUESTIONS if q in base}
        (OUT / "baseline-scores.json").write_text(json.dumps(summary, indent=1, default=float))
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
            OUT.joinpath(f"bench-{name}-{Path(argv[2]).stem}.json").write_text(json.dumps(r, indent=1, default=float))
        print(json.dumps(r, indent=1, default=float))
    else:
        q, dut = cmd, argv[1]
        if fast:
            r = measure(QUESTIONS[q]["bench"], dut, fast=True)
            print(json.dumps(r, indent=1, default=float))
            sys.exit(0)
        base = json.loads((OUT / "baseline.json").read_text())[q]
        r = measure(QUESTIONS[q]["bench"], dut)
        res = score(q, r, base)
        res["metrics"] = r
        (OUT / f"{q}-{Path(dut).stem}.json").write_text(json.dumps(res, indent=1, default=float))
        print(
            json.dumps(
                {k: res[k] for k in ("question", "metric", "value", "baseline", "pass", "score")},
                indent=1,
                default=float,
            )
        )
