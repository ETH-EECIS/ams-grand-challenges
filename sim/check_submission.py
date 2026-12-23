#!/usr/bin/env python3
"""Offline preflight checker for external 3-PDK circuit submissions (no PDK or simulator needed).

Usage:
    python3 sim/check_submission.py <Q> <folder>
    python3 sim/check_submission.py --all-dir submissions

Checks every requirement that can be verified without ngspice:
  1. Valid challenge ID (Q1, Q1c, Q2, Q2c, Q3, Q4, Q5, Q6, Q7, Q8).
  2. All three PDK netlists exist: sky130.sp, ihp_sg13g2.sp, gf180.sp.
  3. Every netlist carries the same `* Author: <name>` header (and `<name>` != `baseline`).
  4. Every netlist passes `harbor/common/check.py --pdk <pdk>` legality & geometry rules.
  5. Every netlist uses layout-round finger widths (`harbor/common/topo.py::unround_sizes`).
  6. All three PDKs implement one identical circuit topology (`harbor/common/topo.py::same`).
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

SIM = Path(__file__).resolve().parent
ROOT = SIM.parent
sys.path.insert(0, str(ROOT / "harbor/common"))
sys.path.insert(0, str(SIM))

import check  # noqa: E402
import pdk  # noqa: E402
import topo  # noqa: E402

CANON_Q = {q.lower(): q for q in check.PORTS}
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


class SubmissionError(Exception):
    pass


def parse_author(text: str) -> str:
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


def normalize_question(raw: str) -> str:
    q = CANON_Q.get(raw.strip().lower())
    if not q:
        raise SubmissionError(f"unknown challenge {raw!r}; expected one of {', '.join(check.PORTS)}")
    return q


def infer_question(folder: Path) -> str:
    """Infer challenge ID from `submission.json` (if present) or folder prefix `<Q>-<slug>`."""
    meta = folder / "submission.json"
    if meta.is_file():
        try:
            data = json.loads(meta.read_text(encoding="utf-8"))
        except Exception as e:
            raise SubmissionError(f"{meta}: invalid JSON: {e}") from e
        if "question" not in data or not isinstance(data["question"], str):
            raise SubmissionError(f"{meta}: must contain string field 'question'")
        return normalize_question(data["question"])
    m = re.match(r"^(Q\d+c?)(?:[-_]|$)", folder.name, re.I)
    if not m:
        raise SubmissionError(
            f"{folder.name}: folder name must start with `<Q>-` (e.g. `Q1-my-ota`, `Q1c-fia`) "
            "or contain `submission.json`"
        )
    return normalize_question(m.group(1))


def check_folder(question: str, folder: Path | str) -> dict:
    """Validate one 3-PDK submission folder offline. Returns a summary dict or raises SubmissionError."""
    q = normalize_question(question)
    root = Path(folder)
    if not root.is_dir():
        raise SubmissionError(f"{root} is not a directory")

    errors: list[str] = []
    texts: dict[str, str] = {}
    authors: dict[str, str] = {}
    device_counts: dict[str, int] = {}

    for p in pdk.PDK_ORDER:
        f = root / f"{p}.sp"
        if not f.is_file():
            errors.append(f"missing {p}.sp (every submission must include sky130.sp, ihp_sg13g2.sp, gf180.sp)")
            continue
        text = f.read_text(encoding="utf-8", errors="replace")
        if not text.strip():
            errors.append(f"{p}.sp is empty")
            continue
        texts[p] = text
        author = parse_author(text)
        authors[p] = author
        if author.lower() == "baseline":
            errors.append(f"{p}.sp needs a `* Author: <name>` header line (cannot be `baseline`)")
        try:
            device_counts[p] = check.check_file(f, q, pdk=p)
        except check.Bad as e:
            errors.append(f"{p}.sp legality check failed: {e}")
        try:
            odd = topo.unround_sizes(text)
        except Exception as e:
            errors.append(f"{p}.sp size check failed: {e}")
        else:
            if odd:
                errors.append(f"{p}.sp non-round finger widths: {'; '.join(odd[:4])}")

    if len(authors) == len(pdk.PDK_ORDER):
        uniq_authors = set(authors.values())
        if len(uniq_authors) > 1:
            detail = ", ".join(f"{p}={a!r}" for p, a in authors.items())
            errors.append(f"inconsistent `* Author:` headers across PDKs ({detail})")

    if len(texts) == len(pdk.PDK_ORDER) and not errors:
        try:
            same_topo = topo.same([texts[p] for p in pdk.PDK_ORDER])
        except Exception as e:
            errors.append(f"topology comparison failed: {e}")
        else:
            if not same_topo:
                errors.append("the three netlists do not share one topology (only sizing may differ across PDKs)")

    if errors:
        raise SubmissionError("\n  - ".join([f"{root} ({q}) failed offline preflight:"] + errors))

    base_path = ROOT / "sim/dut" / f"{BASELINES[q]}.sp"
    topo_info = topo.compare(base_path.read_text(encoding="utf-8"), texts["sky130"]) if base_path.is_file() else {}
    return {
        "question": q,
        "folder": str(root),
        "author": authors["sky130"],
        "devices": device_counts,
        "new_topology": bool(topo_info.get("changed", True)),
    }


def check_all_dir(submissions_root: Path | str) -> list[dict]:
    """Check every submission subfolder inside `submissions_root`."""
    base = Path(submissions_root)
    if not base.is_dir():
        return []
    dirs = [d for d in sorted(base.iterdir()) if d.is_dir() and not d.name.startswith((".", "_"))]
    results: list[dict] = []
    failures: list[str] = []
    for d in dirs:
        try:
            q = infer_question(d)
            results.append(check_folder(q, d))
        except SubmissionError as e:
            failures.append(str(e))
    if failures:
        raise SubmissionError("\n".join(failures))
    return results


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[0] == "--all-dir":
        try:
            results = check_all_dir(argv[1])
        except SubmissionError as e:
            print(f"FAIL:\n{e}", file=sys.stderr)
            return 1
        if not results:
            print(f"OK: no pending submission folders under {argv[1]}")
            return 0
        for r in results:
            kind = "new topology" if r["new_topology"] else "same topology as baseline (resizing)"
            devs = ", ".join(f"{k}={v}" for k, v in r["devices"].items())
            print(f"OK: {r['question']} ({r['folder']}) by {r['author']} [{devs}; {kind}]")
        return 0

    if len(argv) == 2 and not argv[0].startswith("-"):
        try:
            r = check_folder(argv[0], argv[1])
        except SubmissionError as e:
            print(f"FAIL:\n{e}", file=sys.stderr)
            return 1
        kind = "new topology" if r["new_topology"] else "same topology as baseline (resizing)"
        devs = ", ".join(f"{k}={v}" for k, v in r["devices"].items())
        print(f"OK: {r['question']} ({r['folder']}) by {r['author']} [{devs}; {kind}]")
        print("Next step: verify electrical gates & FoM inside the pinned ngspice containers (see CONTRIBUTING.md).")
        return 0

    print(
        "usage:\n"
        "  python3 sim/check_submission.py <Q> <folder>\n"
        "  python3 sim/check_submission.py --all-dir <submissions_dir>",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
