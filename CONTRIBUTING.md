# Contributing & Submitting a Circuit

Anyone — human analog designers, research groups, or AI agents — can submit a circuit to compete on the **AMS Grand Challenges** leaderboard at [grand-challenges.chip-arena.com](https://grand-challenges.chip-arena.com/).

## What qualifies for the leaderboard

Each challenge ranks the **Top 3 verified designs (Gold #1, Silver #2, Bronze #3)** per PDK on unified **ngspice** (the reference baseline competes in the ranking until 3+ designs beat it). A submission is admitted when it satisfies every rule below:

1. **One topology, three open PDKs.** Provide `sky130.sp`, `ihp_sg13g2.sp`, and `gf180.sp` implementing the **same circuit graph** — only device sizing, finger counts, parallel multipliers, threshold flavors, segmented resistors, and PDK varactor choices may differ (`harbor/common/topo.py` checks isomorphism automatically).
2. **Flat, legal `.subckt DUT`.** Every netlist must contain one flat `.subckt DUT VSS <ports> ... .ends DUT` using only allowed PDK devices (plus ideal `L` in `0.2–20 nH` for Q6/Q7), no nested helper subcircuits, no expressions/quotes, and no simulator command comments (`harbor/common/check.py` checks every PDK).
3. **Layout-round finger widths.** Every MOSFET finger width must be ≤ 10 µm and on a layout grid (multiples of `0.5 µm` at ≥ 1 µm, `0.1 µm` below 1 µm, or the PDK minimum width).
4. **Author attribution.** Include `* Author: <name>` in the header comments of all three `.sp` files (identical across the three PDKs, and not `baseline`).
5. **Pass every gate and enter the Top 3.** On all three PDKs, the circuit must pass every PVT, mismatch Monte Carlo, and functional gate, beat the reference baseline (`score > 0`), and place in the Top 3 (Gold, Silver, or Bronze) on the official `ngspice` testbenches.

---

## Two ways to submit

You only need to supply the **three `.sp` netlists** and a **one-line topology description**. Maintainers run official 3-PDK verification, admit the result, draw the device-sized schematic for new `#1` Gold records, and deploy the updated leaderboard.

### Option A — GitHub Issue Form (fastest, no fork needed)

Open a [**Submit a Circuit** issue](https://github.com/ETH-EECIS/ams-grand-challenges/issues/new?template=submit-circuit.yml), choose the challenge (`Q1`–`Q8`, `Q1c`, `Q2c`), enter your author/model name and 1-line topology description, and paste your three `.sp` netlists.

### Option B — Pull Request (recommended for automated preflight)

1. Fork this repository and create a folder `submissions/<Q>-<slug>/` containing:
   - `sky130.sp`
   - `ihp_sg13g2.sp`
   - `gf180.sp`
   - *(optional)* `submission.json` with `{"question": "Q1", "topology": "One-line topology summary"}`
2. Run the offline preflight check locally (no PDK or simulator needed):
   ```bash
   python3 sim/check_submission.py Q1 submissions/Q1-my-ota
   ```
3. Open a Pull Request against `main`. GitHub Actions will automatically run `tests/test_repo.py` and `sim/check_submission.py --all-dir submissions` to confirm legality, round sizes, attribution, and 3-PDK topology identity.
4. **Please do not hand-edit** `sim/out/*/records.json`, `sim/records/`, or `site/index.html` in external PRs — maintainers generate those with `sim/record.py` and `site/build_page.py` after official simulation.

---

## Local self-verification (exact official containers)

Before submitting, you can run the exact same `ngspice` testbenches used for official grading using the public container images pinned in [`toolchains.toml`](toolchains.toml):

```bash
# 1. Instant offline legality + topology check (Python 3 stdlib only)
python3 sim/check_submission.py Q1 submissions/Q1-my-ota

# 2. Official SKY130 measurement
docker run --rm -v "$PWD":/work -w /work/sim \
  ghcr.io/arcadia-1/circuit-bench-sky130-ngspice@sha256:ab4433f6ff4c26dd1730eddb663e5efe8fbb2a7832a637164d079655fa91fddc \
  python3 score.py --pdk sky130 Q1 ../submissions/Q1-my-ota/sky130.sp

# 3. Official IHP SG13G2 measurement
docker run --rm -v "$PWD":/work -w /work/sim \
  ghcr.io/arcadia-1/circuit-bench-ihp-sg13g2-ngspice@sha256:9bce514e0772a72ac5db6c59b6de7de5fad40623bcc1b3571f35838018377463 \
  python3 score.py --pdk ihp_sg13g2 Q1 ../submissions/Q1-my-ota/ihp_sg13g2.sp

# 4. Official GF180MCU measurement
docker run --rm -v "$PWD":/work -w /work/sim \
  ghcr.io/arcadia-1/circuit-bench-gf180-ngspice@sha256:97eaed51395fdbcf7db592fa6ca65dbbc8b04217fb75806c80f5eff4aee3c242 \
  python3 score.py --pdk gf180 Q1 ../submissions/Q1-my-ota/gf180.sp
```

Tip: add `--fast` before `<Q>` for quick nominal checks during design iteration, then run without `--fast` for full PVT + mismatch Monte Carlo verification.

---

## Maintainer admission workflow

Once a submission passes preflight, maintainers run `sim/record.py` inside each pinned PDK container:

```bash
cd sim
python3 record.py --pdk sky130     Q1 ../submissions/Q1-my-ota "One-line topology summary"
python3 record.py --pdk ihp_sg13g2 Q1 ../submissions/Q1-my-ota "One-line topology summary"
python3 record.py --pdk gf180      Q1 ../submissions/Q1-my-ota "One-line topology summary"
```

- **New `#1` Gold:** `sim/record.py` promotes the new netlist to `sim/records/<pdk>/<Q>.sp` and archives the displaced former `#1` under `sim/records/<pdk>/archive/`. Maintainers then render the new `#1` device-sized schematic via `site/record_drawing.py`.
- **New `#2` Silver or `#3` Bronze:** `sim/record.py` stores the netlist under `sim/records/<pdk>/archive/`, updates `sim/out/<pdk>/records.json`, and keeps the `#1` Gold netlist and schematic unchanged.
- Finally, run `python3 site/build_page.py && python3 -W error tests/test_repo.py` and deploy the site.
