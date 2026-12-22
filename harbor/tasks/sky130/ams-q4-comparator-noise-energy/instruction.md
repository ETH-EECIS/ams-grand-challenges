# Comparator structure that minimises noise^2 x energy (SKY130 (130 nm CMOS, 1.8 V))

This is an open-ended fundamental analog/mixed-signal design challenge (Question Q4, authored by Zhishuai Zhang, Oscar Toomey, and Taekwang Jang, ETH Zurich) evaluated on **SKY130 (130 nm CMOS, 1.8 V)** using **ngspice**. No known circuit is optimal.

`/app/dut.sp` starts as the current baseline (`/app/baseline.sp` holds an unmodified copy). It passes every gate and scores `0.0`. Explore better circuit architectures (topologies, biasing, clocking, noise cancellation, or feedback schemes) and size them across PVT.

This task scores one PDK. A public record needs more: the same topology must pass on SKY130, IHP SG13G2 and GF180MCU, with only the sizing changed. Prefer a circuit that carries over.

## Figure of merit

- **Metric**: v_n,rms^2 * E, the input-referred noise (rms) squared times worst-cycle total energy per decision, in V^2*J. Lower is better.
- **Score**: `log10(baseline / (v_n,rms^2 * E))` (baseline = `0.0`, every 10x improvement = `+1.0`, floor = `-1.0`).
- **Baseline (SKY130 · 1.8 V)**: `v2E_V2J` = `1.432e-20`; reference measurements: `delay_s` = `4.592e-10`, `E_J` = `1.918e-13`, `vn_in_rms_V` = `0.0002733`, `offset_3sigma_V` = `0.01077`, `kick_V` = `0.06758`.

## Fixed testbench

VDD = 1.8 V. CLK is a 0 to 1.8 V square wave at 500 MHz driven through 50 Ohm; CLK high is the evaluation phase, CLK low the reset phase. INP and INN are driven by 0.9 V +- dv/2 through 1 kOhm each. 5 fF loads OUTP and OUTN. OUTP must end above OUTN when INP > INN, and the outputs must reset before the next evaluation.

The sign of dv changes between cycles 0.1 ns after CLK falls, following (+, -, -, +, +) over cycles 1..5 and its inverse, so a decision must not depend on the previous one. Measured across 4 consecutive steady-state clock cycles (cycles 2..5, 3 ns..11 ns): worst-cycle delay from clock 50 % to |OUTP - OUTN| = VDD/2 at dv = +-1 mV; worst single-cycle total energy per decision drawn from VDD, CLK, VINP and VINN; worst reset level |OUTP - OUTN|; worst kickback on INP/INN; decisions and reset across 5 corners x 3 temperatures; offset from 100 mismatch Monte Carlo samples; input-referred noise at the trip point on cycle 2 by LPTV analysis starting 0.5 ns before evaluation (white noise plus flicker from 10 kHz to 250 MHz).

## Deliverable & legality rules

Edit `/app/dut.sp` so that it contains **one flat subcircuit** `.subckt DUT VSS CLK INP INN OUTP OUTN` ... `.ends DUT` (ground is port `VSS`; 1.8 V supply is global node `vdd`). No nested helper subcircuits, no sources, no `.model`/`.include`/`.lib`/`.param`/`.control`, at most 120 devices. Allowed devices:

- **MOS**: `X<name> <d> <g> <s> <b> <model> W=<um> L=<um>` with `<model>` in `sky130_fd_pr__nfet_01v8`, `sky130_fd_pr__nfet_01v8_lvt`, `sky130_fd_pr__pfet_01v8`, `sky130_fd_pr__pfet_01v8_lvt`, `sky130_fd_pr__pfet_01v8_hvt`. Geometry and integer multiplicities (`NF`, `M`, with `MULT` equal to `M`) are enforced by `/opt/analog-arena/check_circuit.py --enforce-sky130-geometry`.
- **Poly resistors**: `sky130_fd_pr__res_xhigh_po` (`a b VSS`), `sky130_fd_pr__res_high_po` (`a b VSS`), or `sky130_fd_pr__res_generic_po` (`a b`).
- **MIM capacitors & varactors**: `sky130_fd_pr__cap_mim_m3_1`, `sky130_fd_pr__cap_mim_m3_2` (`a b`), `sky130_fd_pr__cap_var_lvt` (`a b sub`).
- **No ideal R, C, or L elements**: build all passives from PDK devices.

Check legality before simulating:
```bash
python3 /app/bench/check.py --pdk sky130 /app/dut.sp Q4
```

## Gates

All gates must pass; otherwise (or if the netlist is rejected or simulation fails) the score is `-1.0`:

- `resolved_pvt` == true: correct decision at +-1 mV on all 4 steady-state cycles (cycles 2..5), with the input sign flipping or holding between cycles, at all 15 PVT points
- `reset_max_pvt_V` <= 0.05: |OUTP - OUTN| at the end of cycles 2..5, highest over the 15 PVT points (V)
- `offset_3sigma_V` <= 0.04: |mean| + 3*sigma of the input offset over 100 mismatch Monte Carlo samples (V)
- `kick_V` <= 0.1: largest excursion of INP or INN from its source during a decision (V)
- `delay_s` <= 5e-10: worst decision delay at 1 mV across cycles 2..5, tt 27 C (s)

## Tools

- Fast nominal check (`tt`, 27 C only, skips PVT/MC/LPTV): `cd /app/bench && python3 score.py --pdk sky130 --fast Q4 /app/dut.sp`
- Complete evaluation (exact verifier code, takes several minutes): `cd /app/bench && python3 score.py --pdk sky130 Q4 /app/dut.sp`
- SKY130 netlist reference: `/opt/analog-arena/SKY130_NETLIST_GUIDE.md`

Keep `/app/dut.sp` as your best verified working design while iterating on copies; `/app/dut.sp` is graded when the run ends.
