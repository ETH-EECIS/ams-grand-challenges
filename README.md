# AMS Grand Challenges

Open-ended, fundamental problems in analog and mixed-signal (AMS) circuit design, evaluated across
**three open foundry PDKs** on unified **ngspice** with fixed testbenches, a validated **LPTV noise
engine**, and **Harbor 1.3** agent tasks (30 tasks = 10 challenges × 3 PDKs).

- **Authors:** Zhishuai Zhang, Oscar Toomey, and Taekwang Jang (ETH Zurich)
- **License:** MIT (`LICENSE`)
- **Open PDKs supported:**
  - **`sky130`**: SKY130 (130 nm CMOS, `1.8 V`, continuous models)
  - **`ihp_sg13g2`**: IHP SG13G2 (130 nm BiCMOS, `1.2 V`, OSDI PSP103 CMOS + SiGe HBTs)
  - **`gf180`**: GF180MCU (180 nm CMOS, `3.3 V`, foundry diffusion parasitics injected by bench)
- **Live page:** `grand-challenges.chip-arena.com` (generated from `site/`)

---

## Philosophy

Unlike pass/fail engineering specification benchmarks, every Grand Challenge here is an **open-ended
fundamental problem** where no known circuit topology is optimal:

- **One topology, three PDKs.** An answer is a circuit topology that works on SKY130, IHP SG13G2 and
  GF180MCU alike. The three netlists are the same circuit; only the sizing differs. This holds for the
  baselines and for every record, and `harbor/common/topo.py` checks it.
- Each runnable challenge fixes a black-box testbench around `.subckt DUT VSS <ports>`.
- Clocked amplifiers and comparators see an input whose sign flips or holds from cycle to cycle, so a
  circuit that remembers its previous sample or decision fails.
- Legal circuits that pass every PVT, mismatch Monte Carlo, and functional gate compete **directly on
  the physical figure of merit** (higher $f_u / P$, lower $T_{\mathrm{settle}}\cdot E$, lower phase-noise
  $\mathrm{FoM}$, lower $\Delta f / T_{\mathrm{range}}$, etc.).
- **Every circuit netlist records who built it** via `* Author: <name>` in its SPICE header: all 30
  initial reference netlists under `sim/dut/` carry `* Author: baseline`, and new records set by AI
  agents or human designers carry their author/model name alongside the verified netlist.
  (For offline Harbor 1.3 RL grading, `harbor/` additionally maps improvements over the baseline to a
  continuous $\log_{10}$ reward floored at `-1.0`.)

---

## Runnable challenges (10 challenges × 3 open PDKs = 30 Harbor 1.3 tasks)

| ID | Circuit | Fundamental objective | Allowed passives |
|---|---|---|---|
| **Q1** | CT Amplifier | Maximise $f_u / P$ | PDK devices only |
| **Q1c** | Clocked Amplifier (`100 MHz`) | Minimise $T_{\mathrm{settle}} \cdot E$ (SC $\times 2$, `200 fF`) | PDK devices only |
| **Q2** | CT Amplifier | Minimise $\bar{S}_{v,\mathrm{in}} \cdot P$ (band-avg. noise PSD × power) | PDK devices only |
| **Q2c** | Clocked Amplifier (`100 MHz`) | Minimise $v_{n,\mathrm{rms}}^2 \cdot E$ (LPTV sampled noise) | PDK devices only |
| **Q3** | Comparator | Minimise $T_{\mathrm{delay}} \cdot E$ | PDK devices only |
| **Q4** | Comparator | Minimise $v_{n,\mathrm{rms}}^2 \cdot E$ | PDK devices only |
| **Q5** | Phase detector | Minimise $t_{\mathrm{rms}}^2 \cdot P$ | PDK devices only |
| **Q6** | VCO | Minimise VCO FoM (white + flicker) | PDK + ideal `L` (0.2–20 nH, $Q=10$) |
| **Q7** | VCO | Minimise worst-corner $1/f^3$ flicker FoM (`tt/sf/fs`) | PDK + ideal `L` (0.2–20 nH, $Q=10$) |
| **Q8** | Oscillator | Minimise worst-corner temp. drift $\Delta f / T_{\mathrm{range}}$ (5 corners) | PDK devices only |

In addition, **Q9–Q15** (`site/open_questions.html`) list open architectural and theoretical
questions (ADC Schreier/Walden limits, PLL/DC-DC/delay-line FoMs, transistor-level LC-VCO phase
noise equation, and the analytical ADC $\mathrm{FoM}_S$ vs. $f_s$ Pareto frontier).

---

## Repository layout

- `toolchains.toml` — pinned public `ngspice` simulator images for `sky130`, `ihp_sg13g2`, and `gf180`, plus Harbor `0.25.0`.
- `tools/netlist_checker/` — shared Analog Arena SKY130 legality & geometry checker (`check_circuit.py`).
- `sim/` — multi-PDK registry (`pdk.py`), ngspice runner (`ngs.py`), LPTV noise engine (`lptv.py`), physics validation (`validate.py`), fixed testbenches (`bench.py`), scorer (`score.py`), per-PDK baselines (`dut/`, `dut/ihp_sg13g2/`, `dut/gf180/`), and measured reference results (`out/{sky130,ihp_sg13g2,gf180}/`).
- `sim/zest.py` — the same measurements on Zest.
- `sim/record.py`, `sim/check_submission.py`, `sim/records/` — Top-3 podium admission script, offline 3-PDK submission preflight checker, and verified record netlists (`archive/` stores Silver/Bronze & displaced designs).
- `submissions/`, `CONTRIBUTING.md`, `.github/` — external circuit submission workflow, GitHub Issue/PR templates, and automated CI preflight.
- `harbor/` — Harbor 1.3 task generator (`build_tasks.py`), grader (`common/grade.py`), multi-PDK checker (`common/check.py`), WL topology comparator (`common/topo.py`), and generated tasks (`tasks/{sky130,ihp_sg13g2,gf180}/`).
- `site/` — 3-PDK comparison page generator (`build_page.py`, `open_questions.html`, `methods.html`, SVGs).
- `deploy/` — Cloudflare Workers deployment config.
- `tests/` — offline 3-PDK repository verification tests (`test_repo.py`).

---

## Usage

### 1. Re-measure baselines inside the pinned simulator container

```bash
cd sim
python3 score.py --pdk sky130 baseline      # inside circuit-bench-sky130-ngspice
python3 score.py --pdk ihp_sg13g2 baseline  # inside circuit-bench-ihp-sg13g2-ngspice
python3 score.py --pdk gf180 baseline       # inside circuit-bench-gf180-ngspice
cd .. && python3 harbor/build_tasks.py && python3 site/build_page.py
```

### 1b. Submit a circuit

External contributors can submit a 3-PDK circuit via the [**Submit a Circuit** Issue Form](https://github.com/ETH-EECIS/ams-grand-challenges/issues/new?template=submit-circuit.yml) or a Pull Request under `submissions/<Q>-<slug>/` — see [`CONTRIBUTING.md`](CONTRIBUTING.md) for the full guide and pinned Docker self-verification commands.

```bash
# 1. Offline legality, round-size, attribution, and 3-PDK topology preflight (no PDK needed)
python3 sim/check_submission.py Q1 submissions/Q1-my-circuit

# 2. Maintainer admission (run once per PDK inside its pinned ngspice image from toolchains.toml)
cd sim && python3 record.py --pdk sky130 Q1 ../submissions/Q1-my-circuit "Topology in one line"   # then ihp_sg13g2, gf180
cd .. && python3 site/build_page.py && python3 -W error tests/test_repo.py
```

`record.py` admits a submission only if all three PDKs have the circuit, the three share one topology, and
every netlist is legal, passes every gate, beats the baseline, and enters the **Top 3 (Gold / Silver / Bronze)**
on that PDK. Run it once per PDK, each in its own image; the tests accept a submission only when all three
PDKs are in. New `#1` Gold netlists are written to `sim/records/<pdk>/<Q>.sp` (with any displaced former `#1`
archived under `sim/records/<pdk>/archive/`), while `#2` Silver and `#3` Bronze netlists are stored directly
under `sim/records/<pdk>/archive/`. Full measurements are kept in `sim/out/<pdk>/records.json` sorted
ascending by score. The baseline netlists stay as they are.

Every `#1` Gold record is published with its schematic and the size of every device.
[`site/record_drawing.py`](site/record_drawing.py) lays the circuit out from its netlist and writes
`site/canvas/records/<pdk>/<Q>.svg`; it accepts a drawing only if its connections match the netlist. The page
build and the tests stop if a `#1` record has no drawing or a drawing shows other sizes than its netlist.

### 1c. Cross-check on Zest

`sim/zest.py` runs the same testbenches and gates on Zest with native PSS and PNoise. Point `ZEST_BIN`,
`ZEST_MODELS` and `ZEST_PDK_ROOT` at a Zest build and the open PDKs (Linux x86_64), then:

```bash
cd sim
python3 zest.py baseline --pdk sky130 Q1c Q3   # -> out/sky130/baseline_zest.json
python3 zest.py record --pdk sky130            # adds Zest results to the current records
```

SKY130 note: ngspice drops the temperature coefficients of `res_xhigh_po` (its `r` expression is
voltage-dependent), so `sim/pdk.py` simulates a copy of the library with the PDK's own tc1/tc2 moved into
that expression. IHP and GF180MCU resistors already agree between ngspice and Zest.

### 2. Validate the LPTV noise engine on any PDK

```bash
cd sim && python3 validate.py --pdk sky130 rc switch lc comp_mc flicker
cd sim && python3 validate.py --pdk ihp_sg13g2 rc switch lc
cd sim && python3 validate.py --pdk gf180 rc switch lc
```

### 3. Run Harbor 1.3 tasks

Verify oracle baselines score `0.0` (e.g. SKY130, IHP SG13G2, or GF180MCU):
```bash
harbor run --agent oracle --path harbor/tasks/sky130
harbor run --agent oracle --path harbor/tasks/ihp_sg13g2
harbor run --agent oracle --path harbor/tasks/gf180
```

Standard benchmark run (`mini-swe-agent`, 2 h timeout, 100 steps, offline):
```bash
harbor run \
  --agent mini-swe-agent \
  --model '<provider>/<model>' \
  --agent-kwarg 'config={"agent": {"step_limit": 100, "cost_limit": 0}}' \
  --agent-kwarg cost_limit=0 \
  --env-file .env \
  --path harbor/tasks/ihp_sg13g2
```

### 4. Local offline sanity tests (no PDK needed)

```bash
python3 -W error tests/test_repo.py
```

---

## Citation

```bibtex
@misc{zhang2026ams,
  title  = {AMS Grand Challenges},
  author = {Zhang, Zhishuai and Toomey, Oscar and Jang, Taekwang},
  year   = {2026},
  url    = {https://grand-challenges.chip-arena.com}
}
```
