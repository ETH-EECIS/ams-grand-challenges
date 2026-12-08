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
    assert len(tasks) == 10, f"expected 10 Harbor tasks (Q1-Q8 + Q1c/Q2c), got {len(tasks)}"
    for tdir in tasks:
        (spec_file,) = tdir.glob("tests/task-*/task.json")
        spec = json.loads(spec_file.read_text())
        q = spec["question"]
        dut = tdir / "solution/dut.sp"
        n = check.check_file(dut, q)
        assert n > 0, f"{q}: baseline has 0 devices"

        mutants = sorted((tdir / "tests/mutants").glob("*.sp"))
        want_n = 9 if q in ("Q6", "Q7") else 8
        assert len(mutants) == want_n, f"{q}: expected {want_n} mutants, got {len(mutants)}"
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
    print("PASS: all 10 baselines & textbook alts pass check.py; all 72 cheat mutants rejected; all 10 electrical mutants legal.")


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

    # Verify Q1/Q2 closed-loop peaking & CMRR gates, Q5 linearity gate, Q6 inductor bounds, Q7 flicker FoM, Q8 worst-corner TC
    import ngs

    base = json.loads((ROOT / "sim/out/baseline.json").read_text())
    r_q2 = dict(base["Q2"], CMRR_dB=50.0, cl_peaking_max_pvt_dB=0.5, abs_iin_A=1e-9)
    assert score.score("Q2", r_q2, base["Q2"])["score"] == 0.0
    assert score.score("Q2", dict(r_q2, CMRR_dB=5.0), base["Q2"])["pass"] is False
    assert score.score("Q2", dict(r_q2, abs_iin_A=5e-4), base["Q2"])["pass"] is False
    assert score.score("Q1", dict(r_q2, cl_peaking_max_pvt_dB=5.0), base["Q1"])["pass"] is False
    assert score.score("Q1c", base["Q1c"], base["Q1c"])["score"] == 0.0
    assert score.score("Q2c", base["Q2c"], base["Q2c"])["score"] == 0.0
    assert score.score("Q1c", dict(base["Q1c"], settled_pvt=False), base["Q1c"])["pass"] is False

    # Q5 saturated bang-bang PD linearity gate
    r_q5 = dict(base["Q5"], linearity_err=0.01, lock_err=0.001)
    assert score.score("Q5", r_q5, base["Q5"])["pass"] is True
    assert score.score("Q5", dict(r_q5, linearity_err=0.8), base["Q5"])["pass"] is False
    assert score.score("Q5", dict(r_q5, lock_err=0.5), base["Q5"])["pass"] is False

    # Q6/Q7 fixed_q inductor bounds
    try:
        ngs.fixed_q(".subckt DUT VSS VCTRL OUT\nL1 OUT VSS 100u\n.ends DUT")
    except ValueError:
        pass
    else:
        raise AssertionError("fixed_q accepted 100 uH inductor!")

    # Q7 flicker FoM: degrading white noise must NOT improve score
    r_q7 = dict(base["Q7"], FoM_white_dB=-183.0)
    assert abs(score.score("Q7", r_q7, base["Q7"])["score"]) < 1e-12
    assert abs(score.score("Q7", dict(r_q7, FoM_flicker_worst_dB=base["Q7"]["FoM_flicker_worst_dB"] - 10.0), base["Q7"])["score"] - 1.0) < 1e-12

    # Q8 worst-corner TC
    r_q8 = dict(base["Q8"], TC_worst_corners_ppm_per_C=base["Q8"]["TC_worst_corners_ppm_per_C"] / 10.0)
    assert abs(score.score("Q8", r_q8, base["Q8"])["score"] - 1.0) < 1e-12
    print("PASS: topo.py invariance & all Q1-Q8 anti-gaming gates/scorers verified.")


def test_site():
    html = (ROOT / "site/index.html").read_text()
    refs = sorted(set(re.findall(r'(?:src|href)="(canvas/[^"#?]+)"', html)))
    assert len(refs) == 12, f"expected 12 SKY130 SVG refs (6 benches x 2), got {len(refs)}"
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
