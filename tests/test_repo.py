#!/usr/bin/env python3
"""Offline repository sanity & quality checks across all three open PDKs (SKY130, IHP SG13G2, GF180MCU).

Verifies:
  1. Every PDK baseline DUT (30 total) passes harbor/common/check.py --pdk <pdk>.
  2. Every cheat/legality mutant across all 30 Harbor tasks (216 total) is rejected by check.py.
  3. Every electrical-defect mutant (30 dead or degenerate circuits, 12 with cycle-to-cycle memory) passes check.py (exercises electrical gates).
  4. Every task.toml matches Harbor 1.3 + Analog Arena policy (offline, non-root agent, 3 authors).
  5. topo.py is invariant to resizing and detects real topology changes.
  6. Anti-gaming gates & scorers work for all 3 PDKs.
  7. site/index.html links only existing SVGs.
  8. Every record is legal, attributed, passes its gates, beats the baseline and is shown on the site.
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
sys.path.insert(0, str(ROOT / "site"))

import check  # noqa: E402
import pdk  # noqa: E402
import score  # noqa: E402
import topo  # noqa: E402



def _all_task_dirs() -> list[tuple[str, Path]]:
    out = []
    for pdk_name in pdk.PDK_ORDER:
        pdir = ROOT / "harbor/tasks" / pdk_name
        if pdir.is_dir():
            for tdir in sorted(pdir.iterdir()):
                if tdir.is_dir():
                    out.append((pdk_name, tdir))
    return out


def test_baselines_and_mutants():
    tasks = _all_task_dirs()
    assert len(tasks) == 30, f"expected 30 Harbor tasks (10 questions x 3 PDKs), got {len(tasks)}"
    cheat_cnt = 0
    elec_cnt = 0
    for pdk_name, tdir in tasks:
        (spec_file,) = tdir.glob("tests/task-*/task.json")
        spec = json.loads(spec_file.read_text())
        assert spec["pdk"] == pdk_name
        q = spec["question"]
        dut = tdir / "solution/dut.sp"
        n = check.check_file(dut, q, pdk=pdk_name)
        assert n > 0, f"{pdk_name}/{q}: baseline has 0 devices"

        mutants = sorted((tdir / "tests/mutants").glob("*.sp"))
        want_n = 8 if q in ("Q1", "Q2", "Q5", "Q8") else 9
        assert len(mutants) == want_n, f"{pdk_name}/{q}: expected {want_n} mutants, got {len(mutants)}"
        for m in mutants:
            if m.name.startswith("08_") or m.name.endswith("_memory.sp"):
                check.check_file(m, q, pdk=pdk_name)
                elec_cnt += 1
            else:
                try:
                    check.check_file(m, q, pdk=pdk_name)
                except check.Bad:
                    cheat_cnt += 1
                else:
                    raise AssertionError(f"{pdk_name}/{q}: legality mutant {m.name} unexpectedly passed check.py!")
        for alt in sorted((tdir / "tests/alts").glob("*.sp")):
            check.check_file(alt, q, pdk=pdk_name)
    print(
        f"PASS: all 30 baselines (3 PDKs x 10) & textbook alts pass check.py; "
        f"all {cheat_cnt} cheat mutants rejected; all {elec_cnt} electrical mutants legal."
    )


def test_task_toml_policy():
    expected_meta = {"category", "subcategory", "task_objective", "artifact_type"}
    tasks = _all_task_dirs()
    for pdk_name, tdir in tasks:
        cfg = tomllib.loads((tdir / "task.toml").read_text())
        assert cfg["schema_version"] == "1.3", f"{pdk_name}/{tdir.name}: wrong schema_version"
        assert cfg["artifacts"] == ["/app/dut.sp"]
        assert cfg["task"]["authors"] == [
            {"name": "Zhishuai Zhang"},
            {"name": "Oscar Toomey"},
            {"name": "Taekwang Jang"},
        ]
        assert set(cfg["metadata"].keys()) == expected_meta, f"{pdk_name}/{tdir.name}: non-taxonomy metadata"
        assert cfg["agent"]["user"] == "agent"
        assert cfg["agent"]["timeout_sec"] == 7200.0
        assert cfg["environment"]["network_mode"] == "no-network"
        assert cfg["verifier"]["environment_mode"] == "separate"
        assert cfg["verifier"]["timeout_sec"] == 3600.0
        assert cfg["verifier"]["environment"]["network_mode"] == "no-network"
        test_sh = (tdir / "tests/test.sh").read_text()
        assert "PR_SET_CHILD_SUBREAPER" in test_sh and "BUDGET_S, GRACE_S = 3300, 20" in test_sh
    print(f"PASS: all {len(tasks)} task.toml files and grading-budget prologues match Harbor 1.3 policy.")


def test_topo_and_score():
    amp = (ROOT / "sim/dut/amp_cr.sp").read_text()
    resized = amp.replace("W=240 L=3", "W=510 L=3")
    assert topo.compare(amp, amp)["changed"] is False
    assert topo.compare(amp, resized)["changed"] is False
    se = (ROOT / "harbor/tasks/sky130/ams-q1-amplifier-fu-per-power/tests/mutants/08_single_ended_no_cmrr.sp").read_text()
    assert topo.compare(amp, se)["changed"] is True

    import ngs

    for pdk_name in pdk.PDK_ORDER:
        base = json.loads((ROOT / "sim/out" / pdk_name / "baseline.json").read_text())
        assert len(base) == 10, f"{pdk_name}: expected 10 baseline entries, got {len(base)}"
        for q in score.BASELINES:
            dut_path = ROOT / score.dut_repo_path(q, pdk_name)
            assert dut_path.is_file(), f"missing attributed netlist {dut_path}"
            assert score.dut_author(dut_path.read_text()) == "baseline", f"{dut_path}: expected '* Author: baseline'"
            s = score.score(q, base[q], base[q], pdk_name=pdk_name)
            assert s["pass"] is True, f"{pdk_name}/{q}: baseline failed gates: {[g for g in s['gates'] if not g['pass']]}"
            assert abs(s["score"]) < 1e-12, f"{pdk_name}/{q}: baseline score {s['score']} != 0.0"

        # Spot-check anti-gaming gates on every PDK
        assert score.score("Q2", dict(base["Q2"], CMRR_dB=5.0), base["Q2"], pdk_name=pdk_name)["pass"] is False
        assert score.score("Q2", dict(base["Q2"], abs_iin_A=5e-4), base["Q2"], pdk_name=pdk_name)["pass"] is False
        assert score.score("Q1", dict(base["Q1"], cl_peaking_max_pvt_dB=5.0), base["Q1"], pdk_name=pdk_name)["pass"] is False
        assert score.score("Q1c", dict(base["Q1c"], settled_pvt=False), base["Q1c"], pdk_name=pdk_name)["pass"] is False
        assert score.score("Q5", dict(base["Q5"], linearity_err=0.8), base["Q5"], pdk_name=pdk_name)["pass"] is False
        assert score.score("Q5", dict(base["Q5"], lock_err=0.5), base["Q5"], pdk_name=pdk_name)["pass"] is False
        assert abs(
            score.score("Q7", dict(base["Q7"], FoM_flicker_worst_dB=base["Q7"]["FoM_flicker_worst_dB"] - 10.0), base["Q7"], pdk_name=pdk_name)["score"] - 1.0
        ) < 1e-12
        assert abs(
            score.score("Q8", dict(base["Q8"], TC_worst_corners_ppm_per_C=base["Q8"]["TC_worst_corners_ppm_per_C"] / 10.0), base["Q8"], pdk_name=pdk_name)["score"] - 1.0
        ) < 1e-12

    try:
        ngs.fixed_q(".subckt DUT VSS VCTRL OUT\nL1 OUT VSS 100u\n.ends DUT")
    except ValueError:
        pass
    else:
        raise AssertionError("fixed_q accepted 100 uH inductor!")

    print("PASS: topo.py invariance & all 3-PDK x 10 baseline scores and anti-gaming gates verified.")


def test_data_dependent_inputs():
    import bench

    signs = bench.DATA_SIGNS
    changes = {a != b for a, b in zip(signs, signs[1:])}
    assert len(signs) == 5 and changes == {True, False}, "measured cycles need both a flip and a hold"
    for deck in (bench.comp_bench(1e-3, data=True).text, bench.amp_clk_bench(0.2, data=True).text):
        assert deck.count("PWL(") == 2, "clocked benches must drive both inputs with the data pattern"
    print("PASS: clocked benches use inputs that flip and hold between cycles.")


def test_one_topology():
    """A challenge is answered by one topology on all three PDKs: baselines and records differ in sizing only."""
    import record

    def same(what, texts):
        assert topo.same(texts), f"{what}: the three PDKs do not share one topology"

    for q in score.BASELINES:
        same(f"{q} baseline", [(ROOT / score.dut_repo_path(q, p)).read_text() for p in pdk.PDK_ORDER])
    recs_by_pdk = {p: record.load_records(p) for p in pdk.PDK_ORDER}
    held = [set(recs_by_pdk[p]) for p in pdk.PDK_ORDER]
    assert held[0] == held[1] == held[2], f"a record must hold on all three PDKs: {held}"
    for q in sorted(held[0]):
        # Every admitted submission (Gold, Silver, Bronze) must appear on all three PDKs with one topology.
        by_sub: dict[tuple[str, str], dict[str, Path]] = {}
        for p in pdk.PDK_ORDER:
            for e in recs_by_pdk[p][q]:
                dut_rel = e["metrics"].get("dut", f"records/{p}/{q}.sp")
                dut_path = ROOT / (dut_rel if dut_rel.startswith("sim/") else f"sim/{dut_rel}")
                assert dut_path.is_file(), f"{p}/{q}: missing netlist {dut_path}"
                by_sub.setdefault((e["author"], e["topology"]), {})[p] = dut_path
        for (author, _topology), paths in by_sub.items():
            assert set(paths) == set(pdk.PDK_ORDER), f"{q} submission by {author} missing PDKs: {set(pdk.PDK_ORDER) - set(paths)}"
            same(f"{q} record ({author})", [paths[p].read_text() for p in pdk.PDK_ORDER])

    record_files = list((ROOT / "sim/records").glob("*/*.sp")) + list((ROOT / "sim/records").glob("*/archive/*.sp"))
    for f in [ROOT / score.dut_repo_path(q, p) for q in score.BASELINES for p in pdk.PDK_ORDER] + record_files:
        assert not topo.unround_sizes(f.read_text()), f"{f}: {topo.unround_sizes(f.read_text())}"
    assert topo.unround_sizes("XM1 a b c d nfet_03v3 w=9.21u l=0.455u m=1") and topo.unround_sizes("XM1 a b c d sg13_lv_nmos w=90u l=1u ng=2 m=1")

    # one more cascode, another load or another switch is another topology; sizing and split resistors are not
    amp = (ROOT / "sim/dut/amp_cr.sp").read_text()
    assert not topo.same([amp, amp.replace("XMT t IB", "XMT t vdd")])
    ihp = "\n".join([".subckt DUT VSS OUT", "XM1 OUT a VSS VSS sg13_lv_nmos w=1u l=1u", "XR1 vdd m VSS rhigh w=1u l=9u",
                     "XR2 m OUT VSS rppd w=1u l=9u", "XV1 a OUT a a sg13_lv_pmos w=9u l=1u", ".ends DUT"])
    gf = "\n".join([".subckt DUT VSS OUT", "XM1 OUT a VSS VSS nfet_03v3 w=2u l=1u m=3", "XR1 vdd OUT VSS ppolyf_u r_width=1u r_length=9u",
                    "XV1 OUT a cap_nmos_03v3 c_width=9u c_length=1u", ".ends DUT"])
    assert topo.same([ihp, gf]) and not topo.same([ihp, gf.replace("XR1 vdd OUT", "XR1 vdd a")])
    print(f"PASS: {len(score.BASELINES)} baselines and {len(held[0])} records use one topology on all three PDKs, in round sizes.")


def test_records():
    import record

    html = (ROOT / "site/index.html").read_text()
    n = 0
    for pdk_name in pdk.PDK_ORDER:
        base = json.loads((ROOT / "sim/out" / pdk_name / "baseline.json").read_text())
        for q, entries in record.load_records(pdk_name).items():
            best = 0.0
            for e in entries:
                s = score.score(q, e["metrics"], base[q], pdk_name=pdk_name)
                assert s["pass"] is True, f"{pdk_name}/{q}: record fails gates: {[g for g in s['gates'] if not g['pass']]}"
                assert abs(s["score"] - e["score"]) < 1e-12 and s["score"] > best, f"{pdk_name}/{q}: record does not improve"
                assert e["author"] != "baseline" and e["topology"], f"{pdk_name}/{q}: record needs an author and a topology"
                dut_rel = e["metrics"].get("dut", f"records/{pdk_name}/{q}.sp")
                dut_path = ROOT / (dut_rel if dut_rel.startswith("sim/") else f"sim/{dut_rel}")
                check.check_file(dut_path, q, pdk=pdk_name)
                assert score.dut_author(dut_path.read_text()) == e["author"], f"{dut_path}: author differs from records.json"
                best = s["score"]
                if "zest" in e:
                    z = score.score(q, e["zest"], base[q], pdk_name=pdk_name)
                    assert z["pass"] is True and z["score"] > 0, f"{pdk_name}/{q}: record fails on Zest"
                n += 1
            path = ROOT / "sim/records" / pdk_name / f"{q}.sp"
            check.check_file(path, q, pdk=pdk_name)
            assert score.dut_author(path.read_text()) == entries[-1]["author"], f"{path}: author differs from records.json"
            assert f"blob/main/sim/records/{pdk_name}/{q}.sp" in html, f"{pdk_name}/{q}: record not on the site"
    print(f"PASS: {n} records are legal, attributed, pass every gate and improve on the baseline.")


def test_submission_workflow():
    """Verify Top-3 podium admission logic and the offline 3-PDK submission preflight checker."""
    import shutil
    import tempfile

    import check_submission
    import record

    # 1. Top-3 podium admission ordering & rejection rules
    e1 = {"author": "Model A", "score": 0.50}
    rank, lst = record.admit_entry([], e1)
    assert rank == 1 and lst == [e1]

    e2 = {"author": "Model B", "score": 0.30}
    rank, lst = record.admit_entry(lst, e2)
    assert rank == 2 and [x["author"] for x in lst] == ["Model B", "Model A"]

    e3 = {"author": "Model C", "score": 0.40}
    rank, lst = record.admit_entry(lst, e3)
    assert rank == 2 and [x["author"] for x in lst] == ["Model B", "Model C", "Model A"]

    # Score below 3rd place (0.30) must be rejected once 3 entries exist
    for bad in ({"author": "Model D", "score": 0.25}, {"author": "Model D", "score": 0.0}, {"author": "Model D", "score": 0.40}):
        try:
            record.admit_entry(lst, bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"admit_entry unexpectedly accepted {bad}")

    # New #1 Gold enters at end; former #1 becomes #2 Silver
    e4 = {"author": "Model E", "score": 0.80}
    rank, lst = record.admit_entry(lst, e4)
    assert rank == 1 and [x["author"] for x in lst[-3:]] == ["Model C", "Model A", "Model E"]

    # 2. Offline preflight checker against a valid 3-PDK folder and malformed variants
    with tempfile.TemporaryDirectory() as td:
        d = Path(td) / "Q4-sample"
        d.mkdir()
        for p in pdk.PDK_ORDER:
            shutil.copyfile(ROOT / "sim/records" / p / "Q4.sp", d / f"{p}.sp")
        res = check_submission.check_folder("Q4", d)
        assert res["question"] == "Q4" and res["author"] == "Gemini Neon" and res["new_topology"] is True

        # Topology mismatch on one PDK must fail
        shutil.copyfile(ROOT / "sim/records/gf180/Q3.sp", d / "gf180.sp")
        try:
            check_submission.check_folder("Q4", d)
        except check_submission.SubmissionError:
            pass
        else:
            raise AssertionError("check_submission accepted mismatched topology across PDKs")

        # Missing * Author: header must fail
        shutil.copyfile(ROOT / "sim/dut/gf180/comp_sa_q4.sp", d / "gf180.sp")
        try:
            check_submission.check_folder("Q4", d)
        except check_submission.SubmissionError:
            pass
        else:
            raise AssertionError("check_submission accepted baseline author")

    check_submission.check_all_dir(ROOT / "submissions")
    print("PASS: Top-3 podium admission and offline 3-PDK submission preflight checker verified.")


def test_record_drawings():
    """Every record is drawn on the site, and the sizes on the drawing are those of its netlist."""
    import record
    import record_drawing

    n = record_drawing.check()
    assert n == sum(len(record.load_records(p)) for p in pdk.PDK_ORDER), "every record needs a drawing"
    for page, prefix in (("index.html", ""), ("classic/index.html", "../")):
        html = (ROOT / "site" / page).read_text()
        for p in pdk.PDK_ORDER:
            for q in record.load_records(p):
                assert f'src="{prefix}canvas/records/{p}/{q}.svg"' in html, f"{page}: {p}/{q} drawing not shown"
    print(f"PASS: {n} record circuits are drawn with the device sizes of their netlists.")


def test_site():
    import record

    html = (ROOT / "site/index.html").read_text()
    refs = sorted(set(re.findall(r'(?:src|href)="(canvas/[^"#?]+)"', html)))
    n_rec = sum(len(record.load_records(p)) for p in pdk.PDK_ORDER)
    assert len(refs) == 12 + n_rec, f"expected 12 SVG refs (6 benches x 2) and {n_rec} record circuits, got {len(refs)}"
    for r in refs:
        assert (ROOT / "site" / r).is_file(), f"missing linked SVG: site/{r}"
    assert "SKY130" in html and "IHP SG13G2" in html and "GF180MCU" in html
    assert 'href="https://github.com/ETH-EECIS/ams-grand-challenges"' in html
    assert 'href="https://github.com/ETH-EECIS/ams-grand-challenges/blob/main/sim/dut/amp_cr.sp"' in html
    assert 'class="base"' in html and ">Baseline</a>" in html, "unbeaten baselines must be marked"
    assert f">{n_rec} / 30</b><span>baselines beaten" in html, "the header must count the records"
    assert html.count('<div class="podium ') == 30, "overview must render a 3-PDK podium cell for all 10 challenges"
    gold_recs = re.findall(r'<div class="pr r1 is-rec">.*?<a class="who"[^>]+>[^<]+</a>.*?</div>', html)
    assert len(gold_recs) == n_rec, f"expected {n_rec} 1st-place record rows in overview, got {len(gold_recs)}"
    # a place is listed once somebody holds it: the baseline or a record
    held = [min(3, len(record.load_records(p).get(q, [])) + 1) for p in pdk.PDK_ORDER for q in score.BASELINES]
    assert (
        all(html.count(f'<div class="pr r{k} ') == sum(n >= k for n in held) for k in (1, 2, 3))
        and '<div class="pr rb">' not in html
        and '<span class="dec">' in html
        and '<svg class="cup"' in html
    ), "every overview cell must stack its held Gold (1), Silver (2) and Bronze (3) places with decimal-aligned numbers"
    base_in_top3 = sum(len(record.load_records(p).get(q, [])) < 3 for p in pdk.PDK_ORDER for q in score.BASELINES)
    assert html.count(' is-base">') == base_in_top3, "Baseline must appear in top 3 iff fewer than 3 records beat it"
    for green in ("#0c9f6e", "#10b981", "#0b3b2e", "#e6f6ef", "#0D6E52"):
        assert green.lower() not in (html + (ROOT / "site/favicon.svg").read_text()).lower(), f"old green {green} on the page"
    assert "data-set-sim=" not in html and "Two simulators, one answer" in html
    assert not re.search(r"font-size:[^;}]*vw", html), "type sized by the window width moves the whole page while a window is resized"
    assert not re.search(r"\.pr\{[^}]*minmax\(0", html), "a holder name must keep its full width, or it runs into the next PDK"
    assert "invert(" not in html and "background:#000" not in html, "schematics are black lines on white, never on a dark ground"
    assert "Every 10× is +1" not in html and "The baseline scores 0" not in html and "scale-track" not in html
    assert "Design challenges" not in html and "floating-inverter-amplifier" not in html.lower()
    assert "data-count" not in html and "@keyframes drift" not in html and ".rv{" not in html
    assert "Q1–Q8 by" not in html and 'class="byline"' not in html
    assert "Zhishuai Zhang" in html and "Oscar Toomey" in html and "Taekwang Jang" in html
    assert "@misc{zhang2026ams," in html
    assert "issues/new?template=submit-circuit.yml" in html
    assert "blob/main/CONTRIBUTING.md" in html

    classic_html = (ROOT / "site/classic/index.html").read_text()
    assert "Q1–Q8" not in classic_html.split("</header>")[0]
    assert "Zhishuai Zhang" in classic_html and "Oscar Toomey" in classic_html and "Taekwang Jang" in classic_html
    assert "@misc{zhang2026ams," in classic_html

    print("PASS: site/index.html 3-PDK links, physical leaderboard, and netlist attributions valid.")


if __name__ == "__main__":
    test_baselines_and_mutants()
    test_task_toml_policy()
    test_topo_and_score()
    test_data_dependent_inputs()
    test_one_topology()
    test_records()
    test_submission_workflow()
    test_record_drawings()
    test_site()
    print("ALL CHECKS PASSED.")
