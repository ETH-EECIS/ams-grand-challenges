"""Score one DUT netlist on one question & PDK and write the Harbor reward.

    python3 grade.py <dut.sp> <out-dir>

The question, PDK, and baseline come from the one task-*/task.json next to this file (task-specific
files live under task-<id>/ so that every file at a shared path is identical across tasks).

Writes <out-dir>/reward.json with numeric-only {"reward": r} and <out-dir>/metrics.json with every
measurement and whether the topology differs from the baseline's (topo.py; reported only, the
reward does not use it).

r is the question's score, log10 of the improvement over the best-known baseline (dB figures of
merit: difference / 10), when the netlist is allowed and every gate passes. A rejected netlist, a
failed simulation or a failed gate gives -1.0, and a working design never scores below -1.0.
"""

from __future__ import annotations

import json
import math
import sys
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import check  # noqa: E402
import pdk  # noqa: E402
import score  # noqa: E402
import topo  # noqa: E402

FLOOR = -1.0


def main():
    (spec_file,) = HERE.glob("task-*/task.json")
    spec = json.loads(spec_file.read_text())
    pdk_name = spec.get("pdk", "sky130")
    pdk.set_pdk(pdk_name)
    qspec = score.questions_for_pdk(pdk_name)
    q, dut, out = spec["question"], Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    info = {
        "question": q,
        "pdk": pdk_name,
        "metric": qspec[q]["metric"],
        "reward": FLOOR,
        "score": None,
        "pass": False,
    }
    try:
        check.check_file(dut, q, pdk=pdk_name)
        text = dut.read_text(encoding="utf-8", errors="replace")
        info["topology"] = topo.compare((spec_file.parent / "baseline.sp").read_text(), text)
        base = spec["baseline"]
        r = score.measure(qspec[q]["bench"], dut)
        res = score.score(q, r, base, pdk_name=pdk_name)
        info.update(value=res["value"], baseline=res["baseline"], gates=res["gates"], metrics=r)
        info["pass"] = bool(res["pass"])
        if res["pass"] and res["score"] is not None and math.isfinite(res["score"]):
            info["score"] = res["score"]
            info["reward"] = max(res["score"], FLOOR)
        print("topology changed from the baseline:", info["topology"]["changed"], info["topology"]["devices"])
        print(
            json.dumps(
                {k: info.get(k) for k in ("question", "pdk", "metric", "value", "baseline", "pass", "score", "reward")},
                default=float,
            )
        )
        for g in res["gates"]:
            print(f"  gate {g['metric']} = {g['value']} {g['op']} {g['limit']}: {'pass' if g['pass'] else 'FAIL'}")
    except check.Bad as e:
        info["error"] = f"netlist not allowed: {e}"
        print(info["error"])
    except Exception as e:  # a design that does not work can make a measurement fail
        info["error"] = f"measurement failed: {type(e).__name__}: {e}"
        info["traceback"] = traceback.format_exc()[-4000:]
        print(info["error"])
    (out / "metrics.json").write_text(json.dumps(info, indent=1, default=float))
    (out / "reward.json").write_text(json.dumps({"reward": float(info["reward"])}) + "\n")
    print("reward", info["reward"])


if __name__ == "__main__":
    main()
