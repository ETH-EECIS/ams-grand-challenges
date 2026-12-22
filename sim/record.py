"""Admit a new record: check, measure and score a DUT, and keep it if it beats the best result so far.

    python3 record.py [--pdk sky130|ihp_sg13g2|gf180] Q1 my_dut.sp "Topology in one line"

The netlist must carry `* Author: <name>` in its header. It is admitted only if it is legal
(harbor/common/check.py), passes every gate, and improves on both the baseline and the current
record. It is then copied to sim/records/<pdk>/<Q>.sp and its full measurement is appended to
sim/out/<pdk>/records.json, which keeps every past record. Baselines are never changed.
"""

from __future__ import annotations

import datetime
import json
import shutil
import sys
from pathlib import Path

SIM = Path(__file__).resolve().parent
ROOT = SIM.parent
sys.path.insert(0, str(ROOT / "harbor/common"))


def load_records(pdk_name: str) -> dict[str, list[dict]]:
    """{question: [records, oldest first]} of a PDK; the last one is the current record."""
    f = SIM / "out" / pdk_name / "records.json"
    return json.loads(f.read_text()) if f.is_file() else {}


def main(argv):
    import check
    import score
    from pdk import active_pdk_name, set_pdk

    if "--pdk" in argv:
        i = argv.index("--pdk")
        set_pdk(argv[i + 1])
        del argv[i : i + 2]
    q, dut, topology = argv
    p = active_pdk_name()
    text = Path(dut).read_text()
    author = score.dut_author(text)
    if author == "baseline":
        raise SystemExit("not admitted: the netlist needs a `* Author: <name>` header line")
    try:
        check.check_file(Path(dut), q, pdk=p)
    except check.Bad as e:
        raise SystemExit(f"not admitted: netlist not allowed: {e}")

    spec = score.questions_for_pdk(p)[q]
    base = json.loads((SIM / "out" / p / "baseline.json").read_text())[q]
    r = score.measure(spec["bench"], dut)
    res = score.score(q, r, base, p)
    failed = [g["metric"] for g in res["gates"] if not g["pass"]]
    print(json.dumps({k: res[k] for k in ("question", "pdk", "metric", "value", "baseline", "pass", "score")}, indent=1, default=float))
    if not res["pass"]:
        raise SystemExit(f"not admitted: fails {', '.join(failed) or 'measurement'}")
    records = load_records(p)
    best = records.get(q, [{"score": 0.0}])[-1]["score"]
    if res["score"] <= best:
        raise SystemExit(f"not admitted: score {res['score']:.4f} does not beat {best:.4f}")

    dest = SIM / "records" / p / f"{q}.sp"
    dest.parent.mkdir(parents=True, exist_ok=True)
    if Path(dut).resolve() != dest.resolve():
        shutil.copyfile(dut, dest)
    r["dut"] = f"records/{p}/{q}.sp"
    records.setdefault(q, []).append(
        {
            "author": author,
            "topology": topology,
            "date": datetime.date.today().isoformat(),
            "simulator": "ngspice",
            "value": res["value"],
            "score": res["score"],
            "metrics": r,
        }
    )
    (SIM / "out" / p / "records.json").write_text(json.dumps(records, indent=1, default=float) + "\n")
    print(f"record: {p} {q} by {author}, score {res['score']:.4f}")


if __name__ == "__main__":
    main(sys.argv[1:])
