# Clocked / dynamic amplifier structure that minimises noise^2 x energy (IHP SG13G2 (130 nm BiCMOS, 1.2 V))

This is an open-ended fundamental analog/mixed-signal design challenge (Question Q2c, authored by Zhishuai Zhang, Oscar Toomey, and Taekwang Jang, ETH Zurich) evaluated on **IHP SG13G2 (130 nm BiCMOS, 1.2 V)** using **ngspice**. No known circuit is optimal.

`/app/dut.sp` starts as the current baseline (`/app/baseline.sp` holds an unmodified copy). It passes every gate and scores `0.0`. Explore better circuit architectures (topologies, biasing, clocking, noise cancellation, or feedback schemes) and size them across PVT.

This task scores one PDK. A public record needs more: the same topology must pass on SKY130, IHP SG13G2 and GF180MCU, with only the sizing changed. Prefer a circuit that carries over.

## Figure of merit

- **Metric**: v_n,rms^2 * E, the LPTV input-referred sampled noise (rms) squared times worst single-cycle total energy, in V^2*J. Lower is better.
- **Score**: `log10(baseline / (v_n,rms^2 * E))` (baseline = `0.0`, every 10x improvement = `+1.0`, floor = `-1.0`).
- **Baseline (IHP SG13G2 · 1.2 V)**: `v2E_V2J` = `9.891e-19`; reference measurements: `T_settle_s` = `1.185e-09`, `E_J` = `5.873e-12`, `vn_in_rms_V` = `0.0004104`, `err_rel` = `0.01372`, `cm_err_V` = `0.08399`.

## Fixed testbench

VDD = 1.2 V. CLK is a 100 MHz square wave (0 to 1.2 V, 50 ps edges, 5 ns reset/sample when CLK is low, 5 ns amplify when CLK is high) driven through 50 Ohm. The fixed testbench places the fully-differential DUT inside a switched-capacitor x2 feedback stage (CS = 200 fF, CF = 100 fF, CL = 200 fF per side). Differential inputs 0.6 V +- dv/2 and common-mode reference VCM = 0.6 V are all driven through 50 Ohm.

The sign of dv changes between cycles 0.1 ns after CLK falls, following (+, -, -, +, +) over cycles 1..5, so the measured cycles hold flips and holds and memory of the previous sample shows up as an error. Measured across 4 consecutive steady-state cycles (cycles 2..5, 10 ns..50 ns) at dual amplitudes and both polarities (dv = +-35 mV and +-125 mV -> target +-70 mV and +-250 mV): worst settling time T_settle to remain within +-2 % of the pre-fixed ideal target 2*dv; worst single-cycle total energy E drawn from all 5 external sources (VDD, CLK, VINP, VINN, VCM); output common-mode error; settling across 5 corners x 3 temperatures; input-referred sampled noise at end of amplify phase by LPTV analysis (white noise plus flicker from 10 kHz to 50 MHz).

## Deliverable & legality rules

Edit `/app/dut.sp` so that it contains **one flat subcircuit** `.subckt DUT VSS CLK INP INN OUTP OUTN` ... `.ends DUT` (ground is port `VSS`; 1.2 V supply is global node `vdd`). No nested helper subcircuits, no sources, no `.model`/`.include`/`.lib`/`.param`/`.control`, at most 120 devices. Allowed devices:

- **MOS**: `X<name> <d> <g> <s> <b> <model> w=<m> l=<m> [ng=<N>] [m=<M>]` in `sg13_lv_nmos`, `sg13_lv_pmos` (`l >= 0.13u`), `sg13_hv_nmos` (`l >= 0.45u`), `sg13_hv_pmos` (`l >= 0.40u`), with `0.15u <= w/ng <= 10u`, `l <= 10u` (explicit metres, e.g. `w=2u l=0.13u`).
- **SiGe HBTs**: `X<name> <c> <b> <e> <bn> npn13G2|npn13G2l|npn13G2v [Nx=<1..10>]` (`m=` is forbidden because ngspice ignores it on IHP VBIC HBTs).
- **Poly resistors**: `rsil`, `rppd`, `rhigh` (`p n bn`, `0.5u <= w <= 100u`, `0.5u <= l <= 250u`).
- **Capacitors & varactors**: `cap_cmim` (`p n`, `1.14u <= w, l <= 75u`), `sg13_hv_svaricap` (`g1 w g2 bn`, `Nx/Ny` only, no `m=`), `sg13_moscap_n`, `sg13_moscap_p` (`g sub`).
- **No ideal R, C, or L elements**: build all passives from PDK devices.

Check legality before simulating:
```bash
python3 /app/bench/check.py --pdk ihp_sg13g2 /app/dut.sp Q2c
```

## Gates

All gates must pass; otherwise (or if the netlist is rejected or simulation fails) the score is `-1.0`:

- `settled_pvt` == true: settles within +-2 % of fixed target 2*dv for both dual-amplitude steps on all 4 steady-state cycles, with the input sign flipping or holding between cycles, at all 15 PVT points
- `cm_err_max_pvt_V` <= 0.12: |(OUTP + OUTN)/2 - 0.6 V| at sample instant, highest over all 15 PVT points (V)
- `T_settle_s` <= 4.5e-09: worst +-2 % settling time across dual amplitudes on cycles 2..5, tt 27 C (s)

## Tools

- Fast nominal check (`tt`, 27 C only, skips PVT/MC/LPTV): `cd /app/bench && python3 score.py --pdk ihp_sg13g2 --fast Q2c /app/dut.sp`
- Complete evaluation (exact verifier code, takes a few minutes): `cd /app/bench && python3 score.py --pdk ihp_sg13g2 Q2c /app/dut.sp`

Keep `/app/dut.sp` as your best verified working design while iterating on copies; `/app/dut.sp` is graded when the run ends.
