# Clocked / dynamic amplifier structure that minimises settling time x energy (GF180MCU (180 nm CMOS, 3.3 V))

This is an open-ended fundamental analog/mixed-signal design challenge (Question Q1c, authored by Zhishuai Zhang, Oscar Toomey, and Taekwang Jang, ETH Zurich) evaluated on **GF180MCU (180 nm CMOS, 3.3 V)** using **ngspice**. No known circuit is optimal.

`/app/dut.sp` starts as the current baseline (`/app/baseline.sp` holds an unmodified copy). It passes every gate and scores `0.0`. Explore better circuit architectures (topologies, biasing, clocking, noise cancellation, or feedback schemes) and size them across PVT.

This task scores one PDK. A public record needs more: the same topology must pass on SKY130, IHP SG13G2 and GF180MCU, with only the sizing changed. Prefer a circuit that carries over.

## Figure of merit

- **Metric**: T_settle * E, the worst +-2 % settling time across dual amplitudes times worst single-cycle total energy, in s*J. Lower is better.
- **Score**: `log10(baseline / (T_settle * E))` (baseline = `0.0`, every 10x improvement = `+1.0`, floor = `-1.0`).
- **Baseline (GF180MCU · 3.3 V)**: `TsE_sJ` = `6.998e-20`; reference measurements: `T_settle_s` = `1.02e-09`, `E_J` = `6.861e-11`, `vn_in_rms_V` = `0.0002884`, `err_rel` = `0.003445`, `cm_err_V` = `0.04879`.

## Fixed testbench

VDD = 3.3 V. CLK is a 100 MHz square wave (0 to 3.3 V, 50 ps edges, 5 ns reset/sample when CLK is low, 5 ns amplify when CLK is high) driven through 50 Ohm. The fixed testbench places the fully-differential DUT inside a switched-capacitor x2 feedback stage (CS = 200 fF, CF = 100 fF, CL = 200 fF per side). Differential inputs 1.65 V +- dv/2 and common-mode reference VCM = 1.65 V are all driven through 50 Ohm.

The sign of dv changes between cycles 0.1 ns after CLK falls, following (+, -, -, +, +) over cycles 1..5, so the measured cycles hold flips and holds and memory of the previous sample shows up as an error. Measured across 4 consecutive steady-state cycles (cycles 2..5, 10 ns..50 ns) at dual amplitudes and both polarities (dv = +-100 mV and +-350 mV -> target +-200 mV and +-700 mV): worst settling time T_settle to remain within +-2 % of the pre-fixed ideal target 2*dv; worst single-cycle total energy E drawn from all 5 external sources (VDD, CLK, VINP, VINN, VCM); output common-mode error; settling across 5 corners x 3 temperatures; input-referred sampled noise at end of amplify phase by LPTV analysis (white noise plus flicker from 10 kHz to 50 MHz).

## Deliverable & legality rules

Edit `/app/dut.sp` so that it contains **one flat subcircuit** `.subckt DUT VSS CLK INP INN OUTP OUTN` ... `.ends DUT` (ground is port `VSS`; 3.3 V supply is global node `vdd`). No nested helper subcircuits, no sources, no `.model`/`.include`/`.lib`/`.param`/`.control`, at most 120 devices. Allowed devices:

- **MOS**: `X<name> <d> <g> <s> <b> nfet_03v3|pfet_03v3 w=<m> l=<m> [nf=<fingers>] [m=<M>]` (total width `0.22u <= w <= 100u`, `0.28u <= l <= 50u`, explicit metres). Do not pass `ad`, `as`, `pd`, `ps`, or `par`: the bench injects foundry diffusion geometry and `par=m` automatically.
- **Poly resistors**: `ppolyf_u`, `ppolyf_u_1k`, `ppolyf_u_2k`, `ppolyf_u_3k`, `npolyf_u`, `ppolyf_s`, `npolyf_s` (`a b sub`, `r_width`, `r_length`, `m`).
- **MIM capacitors & MOS varactors**: `cap_mim_2f0_m4m5_noshield` (`top bot`, `5u <= c_width, c_length <= 100u`, `m`), `cap_nmos_03v3`, `cap_pmos_03v3` (`g b`, `0.5u <= c_width, c_length <= 100u`, no `m=`).
- **No ideal R, C, or L elements**: build all passives from PDK devices.

Check legality before simulating:
```bash
python3 /app/bench/check.py --pdk gf180 /app/dut.sp Q1c
```

## Gates

All gates must pass; otherwise (or if the netlist is rejected or simulation fails) the score is `-1.0`:

- `settled_pvt` == true: settles within +-2 % of fixed target 2*dv for both dual-amplitude steps on all 4 steady-state cycles, with the input sign flipping or holding between cycles, at all 15 PVT points
- `cm_err_max_pvt_V` <= 0.25: |(OUTP + OUTN)/2 - 1.65 V| at sample instant, highest over all 15 PVT points (V)
- `vn_in_rms_V` <= 0.001: input-referred noise, rms (V)

## Tools

- Fast nominal check (`tt`, 27 C only, skips PVT/MC/LPTV): `cd /app/bench && python3 score.py --pdk gf180 --fast Q1c /app/dut.sp`
- Complete evaluation (exact verifier code, takes a few minutes): `cd /app/bench && python3 score.py --pdk gf180 Q1c /app/dut.sp`

Keep `/app/dut.sp` as your best verified working design while iterating on copies; `/app/dut.sp` is graded when the run ends.
