"""Admit a new podium circuit: check, measure and score a DUT, and keep it if it enters the Top 3.

    python3 record.py [--pdk sky130|ihp_sg13g2|gf180] Q1 my_circuit "Topology in one line"

A submission is one topology that works on all three PDKs, so `my_circuit` is a folder with sky130.sp,
ihp_sg13g2.sp and gf180.sp: the same circuit, sized for each PDK (harbor/common/topo.py decides). Run the
command once per PDK, in that PDK's image; the tests accept a submission only when all three PDKs are in.

Sizes are those of a real layout: fingers of at most 10 um with round widths, then nf (ng on IHP) and m.
Every netlist must carry `* Author: <name>` in its header. It is admitted if it is legal
(harbor/common/check.py), passes every gate, beats the baseline (`score > 0`), and ranks in the Top 3
(Gold #1, Silver #2, or Bronze #3) on that PDK.
- A new #1 Gold netlist is written to `sim/records/<pdk>/<Q>.sp`, and any displaced former #1 is archived
  under `sim/records/<pdk>/archive/<Q>_<slug>_<hash>.sp` so Silver/Bronze links keep working.
- A new #2 Silver or #3 Bronze netlist is written to `sim/records/<pdk>/archive/<Q>_<slug>_<hash>.sp`,
  leaving `sim/records/<pdk>/<Q>.sp` untouched.
`sim/out/<pdk>/records.json` keeps admitted entries sorted ascending by `score` (`[-1]` is always #1 Gold).
Baselines are never changed.
"""

from __future__ import annotations

import datetime
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

SIM = Path(__file__).resolve().parent
ROOT = SIM.parent
sys.path.insert(0, str(ROOT / "harbor/common"))

PODIUM_SIZE = 3
RANK_LABELS = {1: "Gold", 2: "Silver", 3: "Bronze"}


def load_records(pdk_name: str) -> dict[str, list[dict]]:
    """{question: [records, ascending by score]} of a PDK; the last one is the #1 Gold record."""
    f = SIM / "out" / pdk_name / "records.json"
    return json.loads(f.read_text()) if f.is_file() else {}


def archive_filename(q: str, author: str, netlist_text: str) -> str:
    """Deterministic archive filename for non-#1 podium or displaced netlists."""
    slug = re.sub(r"[^a-z0-9]+", "-", author.strip().lower()).strip("-")[:32] or "entry"
    sha = hashlib.sha256(netlist_text.encode("utf-8")).hexdigest()[:8]
    return f"{q}_{slug}_{sha}.sp"


def admit_entry(entries: list[dict], new_entry: dict, *, max_podium: int = PODIUM_SIZE) -> tuple[int, list[dict]]:
    """Check whether `new_entry` qualifies for the Top-`max_podium` podium and return `(rank, updated_list)`.

    `entries` is sorted strictly ascending by `score` (`[-1]` is #1 Gold).
    Raises `ValueError` if `new_entry` does not beat baseline, ties an existing entry, or misses Top 3.
    """
    sc = float(new_entry["score"])
    if sc <= 0.0:
        raise ValueError(f"score {sc:.4f} does not beat baseline (0.0000)")
    for e in entries:
        if abs(sc - float(e["score"])) <= 1e-12:
            raise ValueError(f"score {sc:.4f} ties existing entry by {e.get('author', '?')}")
    if len(entries) >= max_podium:
        cutoff = float(entries[-max_podium]["score"])
        if sc <= cutoff:
            raise ValueError(f"score {sc:.4f} does not enter the top {max_podium} (current #{max_podium} is {cutoff:.4f})")

    updated = sorted([*entries, new_entry], key=lambda e: float(e["score"]))
    idx = next(i for i, e in enumerate(updated) if e is new_entry)
    rank = len(updated) - idx
    return rank, updated


def main(argv):
    import check
    import score
    import topo
    from pdk import PDK_ORDER, active_pdk_name, set_pdk

    if "--pdk" in argv:
        i = argv.index("--pdk")
        set_pdk(argv[i + 1])
        del argv[i : i + 2]
    q, folder, topology = argv
    p = active_pdk_name()
    duts = {k: Path(folder) / f"{k}.sp" for k in PDK_ORDER}
    authors = {}
    for k, f in duts.items():
        if not f.is_file():
            raise SystemExit(f"not admitted: {f} is missing; a record needs the circuit on all three PDKs")
        author_k = score.dut_author(f.read_text())
        if author_k == "baseline":
            raise SystemExit(f"not admitted: {f} needs a `* Author: <name>` header line")
        authors[k] = author_k
        try:
            check.check_file(f, q, pdk=k)
        except check.Bad as e:
            raise SystemExit(f"not admitted: {f} not allowed: {e}")
        if odd := topo.unround_sizes(f.read_text()):
            raise SystemExit(f"not admitted: {f}: use whole-number finger widths ({'; '.join(odd[:4])})")
    if len(set(authors.values())) > 1:
        raise SystemExit(f"not admitted: inconsistent `* Author:` headers across PDKs ({authors})")
    if not topo.same([f.read_text() for f in duts.values()]):
        raise SystemExit("not admitted: the three netlists are not the same topology; only sizing may differ")
    dut = duts[p]
    dut_text = dut.read_text()
    author = authors[p]

    spec = score.questions_for_pdk(p)[q]
    base = json.loads((SIM / "out" / p / "baseline.json").read_text())[q]
    r = score.measure(spec["bench"], dut)
    res = score.score(q, r, base, p)
    failed = [g["metric"] for g in res["gates"] if not g["pass"]]
    print(json.dumps({k: res[k] for k in ("question", "pdk", "metric", "value", "baseline", "pass", "score")}, indent=1, default=float))
    if not res["pass"]:
        raise SystemExit(f"not admitted: fails {', '.join(failed) or 'measurement'}")

    records = load_records(p)
    existing = records.get(q, [])
    entry = {
        "author": author,
        "topology": topology,
        "date": datetime.date.today().isoformat(),
        "simulator": "ngspice",
        "value": res["value"],
        "score": res["score"],
        "metrics": r,
    }
    try:
        rank, updated = admit_entry(existing, entry)
    except ValueError as e:
        raise SystemExit(f"not admitted: {e}")

    dest = SIM / "records" / p / f"{q}.sp"
    if rank == 1:
        if existing and dest.is_file():
            prev = existing[-1]
            prev_text = dest.read_text()
            arch_name = archive_filename(q, prev["author"], prev_text)
            arch_dest = SIM / "records" / p / "archive" / arch_name
            arch_dest.parent.mkdir(parents=True, exist_ok=True)
            if not arch_dest.is_file():
                shutil.copyfile(dest, arch_dest)
            prev["metrics"]["dut"] = f"records/{p}/archive/{arch_name}"
            if isinstance(prev.get("zest"), dict):
                prev["zest"]["dut"] = f"records/{p}/archive/{arch_name}"
        dest.parent.mkdir(parents=True, exist_ok=True)
        if Path(dut).resolve() != dest.resolve():
            shutil.copyfile(dut, dest)
        r["dut"] = f"records/{p}/{q}.sp"
    else:
        arch_name = archive_filename(q, author, dut_text)
        arch_dest = SIM / "records" / p / "archive" / arch_name
        arch_dest.parent.mkdir(parents=True, exist_ok=True)
        if Path(dut).resolve() != arch_dest.resolve():
            shutil.copyfile(dut, arch_dest)
        r["dut"] = f"records/{p}/archive/{arch_name}"

    records[q] = updated
    (SIM / "out" / p / "records.json").write_text(json.dumps(records, indent=1, default=float) + "\n")
    medal = RANK_LABELS.get(rank, f"#{rank}")
    print(f"podium #{rank} ({medal}): {p} {q} by {author}, score {res['score']:.4f} -> sim/{r['dut']}")


if __name__ == "__main__":
    main(sys.argv[1:])
