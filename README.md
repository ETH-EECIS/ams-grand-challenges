# AMS Grand Challenges

Open-ended, fundamental problems in analog and mixed-signal (AMS) circuit design, evaluated on
open-source tools (**SKY130** continuous models + **ngspice**) with fixed testbenches, a validated
**LPTV noise engine**, and **Harbor 1.3** agent tasks.

- **Questions Q1–Q8 author:** Taekwang Jang (ETH Zurich)
- **Live page:** `grand-challenges.chip-arena.com` (generated from `site/`)

---

## Philosophy

Unlike pass/fail engineering specification benchmarks (such as `analog-design-bench-tasks`), every
Grand Challenge here is an **open-ended fundamental problem** where no known circuit topology is
optimal:

- Each runnable challenge fixes a black-box testbench around `.subckt DUT VSS <ports>`.
- The current best-known structure scores **`0.0`** (passes every PVT/MC/functional gate).
- A better legal circuit earns a continuous score equal to **$\log_{10}$ of the improvement** over
  the baseline (or $\Delta\mathrm{FoM}/10$ for dB metrics). Every 10× improvement is `+1.0`.
- An illegal netlist, failed simulation, or failed gate scores **`-1.0`** (floor).

---

## Runnable challenges (10 tasks: Q1–Q8 + clocked Q1c, Q2c)

| ID | Circuit | Fundamental objective | Current baseline (score `0.0`) | Allowed passives |
|---|---|---|---|---|
| **Q1** | CT Amplifier | Maximise $f_u / P$ | Current-reuse OTA (`amp_cr.sp`) | SKY130 PDK only |
| **Q1c** | Clocked Amplifier (`100 MHz`) | Minimise $T_{\mathrm{settle}} \cdot E$ (SC $\times 2$, `200 fF`) | Clock-gated diff. CR-OTA (`amp_clk_cr.sp`) | SKY130 PDK only |
| **Q2** | CT Amplifier | Minimise $\bar{S}_{v,\mathrm{in}} \cdot P$ (band-avg. noise PSD × power) | Current-reuse OTA (`amp_cr.sp`) | SKY130 PDK only |
| **Q2c** | Clocked Amplifier (`100 MHz`) | Minimise $v_{n,\mathrm{rms}}^2 \cdot E$ (LPTV sampled noise) | Clock-gated diff. CR-OTA (`amp_clk_cr.sp`) | SKY130 PDK only |
| **Q3** | Comparator | Minimise $T_{\mathrm{delay}} \cdot E$ | StrongARM (`comp_sa.sp`) | SKY130 PDK only |
| **Q4** | Comparator | Minimise $v_{n,\mathrm{rms}}^2 \cdot E$ | StrongARM (`comp_sa_q4.sp`) | SKY130 PDK only |
| **Q5** | Phase detector | Minimise $t_{\mathrm{rms}}^2 \cdot P$ | Sampling PD (`pd_ss.sp`) | SKY130 PDK only |
| **Q6** | VCO | Minimise VCO FoM (white + flicker) | Complementary LC VCO (`lcvco.sp`) | SKY130 PDK + ideal `L` (0.2–20 nH, $Q=10$) |
| **Q7** | VCO | Minimise worst-corner $1/f^3$ flicker FoM (`tt/sf/fs`) | Complementary LC VCO (`lcvco.sp`) | SKY130 PDK + ideal `L` (0.2–20 nH, $Q=10$) |
| **Q8** | Oscillator | Minimise worst-corner temp. drift $\Delta f / T_{\mathrm{range}}$ (5 corners) | TC-compensated RC relaxation osc. (`osc_relax.sp`) | SKY130 PDK only |

In addition, **Q9–Q15** (`site/open_questions.html`) list open architectural and theoretical
questions (ADC Schreier/Walden limits, PLL/DC-DC/delay-line FoMs, transistor-level LC-VCO phase
noise equation, and the analytical ADC $\mathrm{FoM}_S$ vs. $f_s$ Pareto frontier).

---

## Repository layout

- `toolchains.toml` — pinned simulator image (`circuit-bench-sky130-ngspice:3.0.0`) and Harbor `0.25.0`.
- `tools/netlist_checker/` — shared Analog Arena SKY130 legality & geometry checker (`check_circuit.py`).
- `sim/` — LPTV noise engine (`lptv.py`), physics validation (`validate.py`), fixed testbenches (`bench.py`), scorer (`score.py`), and baselines (`dut/`).
- `harbor/` — Harbor 1.3 task generator (`build_tasks.py`), grader (`common/grade.py`), checker wrapper (`common/check.py`), WL topology comparator (`common/topo.py`), and generated tasks (`tasks/`).
- `site/` — static page source (`build_page.py`, `open_questions.html`, `methods.html`, SKY130 SVGs).
- `deploy/` — Cloudflare Workers deployment config.
- `tests/` — repository-level verification tests (`test_repo.py`).

---

## Usage

### 1. Re-measure baselines inside the pinned simulator container (Linux / podman)

> **Note:** After upgrading Q2's FoM, switching Q5/Q6/Q7 baselines to SKY130 PDK passives, and
> tightening Q1/Q2 CMRR, Q3/Q4 input-energy & cycle-2 noise, Q5 LPTV grid, and Q8 `abs(supply)`,
> re-run the baseline measurement once inside the pinned `circuit-bench-sky130-ngspice:3.0.0`
> image on your Linux server, then regenerate Harbor tasks and the webpage:

```bash
cd sim && python3 score.py baseline
cd .. && python3 harbor/build_tasks.py && python3 site/build_page.py
```

### 2. Validate the LPTV noise engine

```bash
cd sim && python3 validate.py rc switch lc comp_mc flicker
```

### 3. Run Harbor tasks

Verify oracle baselines score `0.0`:
```bash
harbor run --agent oracle --path harbor/tasks
```

Standard benchmark run (`mini-swe-agent`, 2 h timeout, 100 steps, offline):
```bash
harbor run \
  --agent mini-swe-agent \
  --model '<provider>/<model>' \
  --agent-kwarg 'config={"agent": {"step_limit": 100, "cost_limit": 0}}' \
  --agent-kwarg cost_limit=0 \
  --env-file .env \
  --path harbor/tasks
```

### 4. Local offline sanity tests (no PDK needed)

```bash
python3 tests/test_repo.py
```
