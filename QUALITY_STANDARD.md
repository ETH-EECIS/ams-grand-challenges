# AMS Grand Challenges Quality Standard

This repository hosts **open-ended, fundamental** analog and mixed-signal circuit design challenges
across **three open foundry PDKs** (`sky130`, `ihp_sg13g2`, `gf180`) on unified **ngspice**.
It is separate from the pass/fail specification benchmark in `analog-design-bench-tasks`, while
reusing its open-source simulator images, legality rules, and Harbor 1.3 packaging policy.

## What makes a Grand Challenge

1. **Open-ended and fundamental.** No known topology is optimal; the goal is to discover a better
   circuit architecture for a canonical physical trade-off (bandwidth/power, settling×energy,
   noise×power, noise²×energy, delay×energy, jitter²×power, VCO FoM, $1/f^3$ flicker FoM,
   worst-corner temperature drift).
2. **One topology on every PDK.** A better answer is a topology that holds across technologies, not a
   circuit tuned to one of them. The baseline and the record of a question each use one topology on all
   three PDKs, and only sizing may differ. Fingers, parallel copies, threshold flavours, resistors made of
   several segments, and the varactor a PDK offers do not count as topology (`harbor/common/topo.py`).
3. **Continuous improvement over the best-known baseline.** Each PDK's reference baseline scores
   `0.0`, every factor of 10 improvement earns `+1.0` ($\log_{10}$ ratio, or $\Delta\mathrm{dB}/10$),
   and any illegal netlist, failed simulation, or failed functional gate scores `-1.0` (floor).
4. **Public deterministic ruler.** Unlike hidden-spec pass/fail tasks, a Grand Challenge exposes
   its exact deterministic testbench and scoring code so humans and agents compete on one shared
   physical benchmark across multiple foundry technologies.

## Mandatory verification & fairness rules

- **Multi-PDK legality gate (`harbor/common/check.py --pdk <pdk>`)**:
  - **SKY130 (`1.8 V`)**: delegates to `tools/netlist_checker/check_circuit.py --enforce-sky130-geometry`
    with an explicit `--allow-pdk` allowlist (`mult == m`, valid MOS bins & minimum lengths).
  - **IHP SG13G2 (`1.2 V` BiCMOS)**: enforces allowed LV/HV CMOS, SiGe HBTs (`npn13G2/l/v`,
    forbidding `m=` because ngspice ignores it on VBIC HBTs — use `Nx`), poly resistors (`rsil`,
    `rppd`, `rhigh`), MIM caps (`cap_cmim`), varicaps (`sg13_hv_svaricap`, `Nx/Ny` only), and
    moscaps; automatically injects `mm_ok=1` during mismatch MC (`sim/pdk.py`).
  - **GF180MCU (`3.3 V`)**: enforces `nfet_03v3`/`pfet_03v3`, poly resistors (`ppolyf_u*`,
    `npolyf_u`, `ppolyf_s`, `npolyf_s`), MIM caps (`cap_mim_2f0_m4m5_noshield`), and MOS varactors
    (`cap_nmos_03v3`/`cap_pmos_03v3`, no `m=`); forbids custom `ad/as/pd/ps/par` overrides and
    automatically injects foundry diffusion parasitics (`w*0.18u`) and `par=m` during simulation.
  - All three PDKs enforce positive finite numeric literals, ground via `VSS` only (never `0`/`gnd`),
    and rejection of `*#` / `*ng_script` simulator command comments.
- **Flat single-subcircuit rule**: submissions must contain one flat `.subckt DUT ... .ends DUT`
  (at most 120 devices) so no noisy device can hide inside a helper subcircuit from the LPTV noise
  engine.
- **PDK-only passives**: Q1–Q5, Q1c, Q2c, and Q8 forbid ideal `R`, `C`, and `L` elements. Q6 and Q7
  permit ideal `L` only within physical on-chip bounds (`0.2 nH <= L <= 20 nH`), with the testbench
  adding series resistance for $Q = 10$ at 2.1 GHz to every inductor.
- **Finite source impedances & metered energy**: every external signal, clock, bias, and reference
  source has finite series impedance ($\ge 50\ \Omega$) and its delivered power/energy is included
  in the figure of merit. Clocked amplifiers (`Q1c`/`Q2c`) and comparators (`Q3`/`Q4`) measure
  worst single-cycle energy over 4 consecutive steady-state cycles to block single-cycle pre-charge
  or energy-harvesting shortcuts.
- **Topology-agnostic, anti-gaming measurements**: LPTV injection grids cover the full relevant
  cycle (and capture both collector and base noise channels on IHP SiGe HBTs); comparator noise uses
  differential regeneration triggering on a settled cycle; amplifiers verify CMRR, `|I(VIN)| <= 1 uA`,
  and closed-loop unity-gain peaking across PVT; phase detectors enforce local lock-point linearity;
  Q7 scores worst-corner flicker-only FoM across `(tt, sf, fs)`; Q8 scores worst-corner temperature
  drift across all 5 process corners and uses `abs(...)` for supply sensitivity.
- **Data-dependent inputs**: clocked amplifiers and comparators see an input whose sign follows
  (+, -, -, +, +) over five cycles. The measured cycles contain flips and holds, so an incomplete
  reset, hysteresis, or a circuit that bets on a repeating input fails its settling or decision gate.
- **Mutants & alternatives**: every one of the 30 Harbor tasks ships focused PDK-specific cheat and
  electrical-defect mutants in `tests/mutants/` (each must score `-1.0`).
- **Harbor 1.3 isolation & grading budget**:
  - Pinned open-source ngspice images from `toolchains.toml` (`sky130`, `ihp_sg13g2`, `gf180`) and
    Harbor `0.25.0`.
  - Offline non-root agent (`user = "agent"`, `network_mode = "no-network"`), separate offline
    verifier (`user = "root"`, `network_mode = "no-network"`).
  - Uniform `3300 s` child-subreaper grading budget inside `tests/test.sh` (under Harbor's
    `3600 s` verifier timeout) with `-1.0` fallback so Harbor never records a rewardless crash.
  - Standard benchmark evaluation uses `mini-swe-agent` with 2 h timeout and 100 steps.
- **2-round adversarial review** before freezing any new baseline or question: verify no realistic
  physical shortcut can score above `0.0`.
