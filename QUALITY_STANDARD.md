# AMS Grand Challenges Quality Standard

This repository hosts **open-ended, fundamental** analog and mixed-signal circuit design challenges.
It is separate from the pass/fail specification benchmark in `analog-design-bench-tasks`, while
reusing its open-source simulator images, SKY130 legality checker, and Harbor 1.3 packaging rules.

## What makes a Grand Challenge

1. **Open-ended and fundamental.** No known topology is optimal; the goal is to discover a better
   circuit architecture for a canonical physical trade-off (bandwidth/power, noise×power, delay×energy,
   noise²×energy, jitter²×power, VCO FoM, $1/f^3$ corner, temperature drift).
2. **Continuous improvement over the best-known baseline.** The reference baseline scores `0.0`,
   every factor of 10 improvement earns `+1.0` ($\log_{10}$ ratio, or $\Delta\mathrm{dB}/10$), and
   any illegal netlist, failed simulation, or failed functional gate scores `-1.0` (floor).
3. **Public deterministic ruler.** Unlike hidden-spec pass/fail tasks, a Grand Challenge exposes
   its exact deterministic testbench and scoring code so humans and agents compete on one shared
   physical benchmark.

## Mandatory verification & fairness rules

- **Shared SKY130 legality gate (`tools/netlist_checker/check_circuit.py`)**: every submission is
  checked before simulation with `--enforce-sky130-geometry --require-subcircuit DUT <ports>` and
  an explicit `--allow-pdk` allowlist. This enforces valid SKY130 MOS bins, minimum lengths,
  integer multiplicities with `mult == m`, positive finite values, and rejection of `*#` /
  `*ng_script` control comments.
- **Flat single-subcircuit rule (`harbor/common/check.py`)**: submissions must contain one flat
  `.subckt DUT ... .ends DUT` (at most 120 devices) so no noisy device can hide inside a helper
  subcircuit from the LPTV noise engine.
- **PDK-only passives**: Q1–Q5 and Q8 forbid ideal `R`, `C`, and `L` elements. Q6 and Q7 permit
  ideal `L` only within physical on-chip bounds (`0.2 nH <= L <= 20 nH`), with the testbench
  adding series resistance for $Q = 10$ at 2.1 GHz to every inductor.
- **Finite source impedances & metered energy**: every external signal, clock, bias, and reference
  source has finite series impedance ($\ge 50\ \Omega$) and its delivered power/energy is included
  in the figure of merit. Comparators average energy over 4 consecutive steady-state cycles to
  prevent single-cycle pre-charged capacitor tricks.
- **Topology-agnostic, anti-gaming measurements**: LPTV injection grids cover the full relevant
  cycle rather than only the baseline's switching instant; comparator noise uses differential
  regeneration triggering on a settled cycle; amplifiers verify CMRR and closed-loop unity-gain
  peaking across PVT; phase detectors enforce local lock-point linearity; Q7 scores worst-corner
  flicker-only FoM across `(tt, sf, fs)` (eliminating white-noise ratio gaming and single-corner
  ISF zero-crossing overfitting); Q8 scores worst-corner temperature drift across all 5 process
  corners and uses `abs(...)` for supply sensitivity.
- **Mutants & alternatives**: every Harbor task ships focused cheat/defect mutants in
  `tests/mutants/` (each must score `-1.0`) and alternative legal circuits in `tests/alts/` where
  available.
- **Harbor 1.3 isolation & grading budget**:
  - Pinned open-source image from `toolchains.toml` (`circuit-bench-sky130-ngspice:3.0.0`) and
    Harbor `0.25.0`.
  - Offline non-root agent (`user = "agent"`, `network_mode = "no-network"`), separate offline
    verifier (`user = "root"`, `network_mode = "no-network"`).
  - Uniform `3300 s` child-subreaper grading budget inside `tests/test.sh` (under Harbor's
    `3600 s` verifier timeout) with `-1.0` fallback so Harbor never records a rewardless crash.
  - Standard benchmark evaluation uses `mini-swe-agent` with 2 h timeout and 100 steps.
- **2-round adversarial review** before freezing any new baseline or question: verify no realistic
  physical shortcut (unmetered pin, non-physical passive, mismatch `mult` trick, single-ended
  bypass, sign/window gaming) can score above `0.0`.
