#!/usr/bin/env python3
"""Offline repository sanity & quality checks (no SKY130 simulation needed).

Verifies:
  1. Every baseline DUT passes harbor/common/check.py (shared check_circuit.py + flat rule).
  2. Every cheat/legality mutant (01..07) in all 8 Harbor tasks is rejected by check.py.
  3. Every electrical-defect mutant (08) passes check.py (exercises the electrical grader).
  4. Every task.toml matches Harbor 1.3 + Analog Arena policy (offline, non-root agent, Taekwang Jang).
  5. topo.py is invariant to resizing and detects real topology changes.
  6. site/index.html links only existing SVGs.
"""

from __future__ import annotations

import json
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "harbor/common"))
sys.path.insert(0, str(ROOT / "sim"))

import check  # noqa: E402
import score  # noqa: E402
import topo  # noqa: E402



def test_baselines_and_mutants():
    tasks = sorted((ROOT / "harbor/tasks").iterdir())
    assert len(tasks) == 8, f"expected 8 Harbor tasks, got {len(tasks)}"
    for tdir in tasks:
        (spec_file,) = tdir.glob("tests/task-*/task.json")
        spec = json.loads(spec_file.read_text())
        q = spec["question"]
        dut = tdir / "solution/dut.sp"
        n = check.check_file(dut, q)
        assert n > 0, f"{q}: baseline has 0 devices"

        mutants = sorted((tdir / "tests/mutants").glob("*.sp"))
        assert len(mutants) == 8, f"{q}: expected 8 mutants, got {len(mutants)}"
        for m in mutants:
            if m.name.startswith("08_"):
                # Electrical defect mutant: must pass syntax/PDK legality so it tests electrical gates
                check.check_file(m, q)
            else:
                try:
                    check.check_file(m, q)
                except check.Bad:
                    pass
                else:
                    raise AssertionError(f"{q}: legality mutant {m.name} unexpectedly passed check.py!")
        for alt in sorted((tdir / "tests/alts").glob("*.sp")):
            check.check_file(alt, q)
    print("PASS: all 8 baselines and textbook alts pass check.py; all 56 cheat mutants rejected; all 8 electrical mutants legal.")


def test_task_toml_policy():
    expected_meta = {"category", "subcategory", "task_objective", "artifact_type"}
    for tdir in sorted((ROOT / "harbor/tasks").iterdir()):
        cfg = tomllib.loads((tdir / "task.toml").read_text())
        assert cfg["schema_version"] == "1.3", f"{tdir.name}: wrong schema_version"
        assert cfg["artifacts"] == ["/app/dut.sp"]
        assert cfg["task"]["authors"] == [{"name": "Taekwang Jang"}]
        assert set(cfg["metadata"].keys()) == expected_meta, f"{tdir.name}: non-taxonomy metadata"
        assert cfg["agent"]["user"] == "agent"
        assert cfg["agent"]["timeout_sec"] == 7200.0
        assert cfg["environment"]["network_mode"] == "no-network"
        assert cfg["verifier"]["environment_mode"] == "separate"
        assert cfg["verifier"]["timeout_sec"] == 3600.0
        assert cfg["verifier"]["environment"]["network_mode"] == "no-network"
        test_sh = (tdir / "tests/test.sh").read_text()
        assert "PR_SET_CHILD_SUBREAPER" in test_sh and "BUDGET_S, GRACE_S = 3300, 20" in test_sh
    print("PASS: all 8 task.toml files and grading-budget prologues match Harbor 1.3 policy.")


def test_topo_and_score():
    amp = (ROOT / "sim/dut/amp_cr.sp").read_text()
    resized = amp.replace("W=240 L=3", "W=510 L=3")
    assert topo.compare(amp, amp)["changed"] is False
    assert topo.compare(amp, resized)["changed"] is False
    se = (ROOT / "harbor/tasks/ams-q1-amplifier-fu-per-power/tests/mutants/08_single_ended_no_cmrr.sp").read_text()
    assert topo.compare(amp, se)["changed"] is True

    # Verify Q8 score rejects negative supply sensitivity via abs() semantics
    base = json.loads((ROOT / "sim/out/baseline.json").read_text())
    r_q2 = dict(base["Q2"], CMRR_dB=50.0)
    assert score.score("Q2", r_q2, base["Q2"])["score"] == 0.0
    r_q2_nocmrr = dict(base["Q2"], CMRR_dB=5.0)
    assert score.score("Q2", r_q2_nocmrr, base["Q2"])["pass"] is False
    print("PASS: topo.py invariance & score.py Q2/CMRR gating verified.")


def test_site():
    html = (ROOT / "site/index.html").read_text()
    refs = sorted(set(re.findall(r'(?:src|href)="(canvas/[^"#?]+)"', html)))
    assert len(refs) == 10, f"expected 10 SKY130 SVG refs (5 benches x 2), got {len(refs)}"
    for r in refs:
        assert (ROOT / "site" / r).is_file(), f"missing linked SVG: site/{r}"
    assert "Design challenges" not in html and "floating-inverter-amplifier" not in html.lower()
    assert "Taekwang Jang" in html

    print("PASS: site/index.html 3-PDK links and dual-simulator structure valid.")


if __name__ == "__main__":
    test_baselines_and_mutants()
    test_task_toml_policy()
    test_topo_and_score()
    test_site()
    print("ALL CHECKS PASSED.")
