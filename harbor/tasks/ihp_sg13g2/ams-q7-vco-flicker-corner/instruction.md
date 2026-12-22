# VCO architecture that minimises worst-corner flicker (1/f^3) phase-noise FoM (IHP SG13G2 (130 nm BiCMOS, 1.2 V))

This is an open-ended fundamental analog/mixed-signal design challenge (Question Q7, authored by Zhishuai Zhang, Oscar Toomey, and Taekwang Jang, ETH Zurich) evaluated on **IHP SG13G2 (130 nm BiCMOS, 1.2 V)** using **ngspice**. No known circuit is optimal.

`/app/dut.sp` starts as the current baseline (`/app/baseline.sp` holds an unmodified copy). It passes every gate and scores `0.0`. Explore better circuit architectures (topologies, biasing, clocking, noise cancellation, or feedback schemes) and size them across PVT.

This task scores one PDK. A public record needs more: the same topology must pass on SKY130, IHP SG13G2 and GF180MCU, with only the sizing changed. Prefer a circuit that carries over.

## Figure of merit

- **Metric**: the worst flicker-only phase-noise FoM = L_flicker(1 MHz) - 20 log10(f_osc / 1 MHz) + 10 log10(P / 1 mW) across process skew corners (tt, sf, fs) at 27 C, in dB. Lower is better.
- **Score**: `(baseline - FoM_flicker_worst) / 10` (baseline = `0.0`, every 10x improvement = `+1.0`, floor = `-1.0`).
- **Baseline (IHP SG13G2 · 1.2 V)**: `FoM_flicker_worst_dB` = `-191.1`; reference measurements: `f0_Hz` = `2.115e+09`, `P_W` = `0.002176`, `L_1MHz_dBc` = `-122.2`, `FoM_white_dB` = `-186.3`, `FoM_flicker_worst_dB` = `-191.1`, `corner_1f3_Hz` = `2.362e+05`, `swing_V` = `1.141`.

## Fixed testbench

VDD = 1.2 V. VCTRL is driven by 0.6 V through 50 Ohm; tuning is measured at 0.5, 0.6 and 0.7 V. OUT, single-ended, drives 10 fF. Ideal L elements (0.2 nH to 20 nH) are allowed in Q6 and Q7 only, and the testbench adds series resistance giving Q = 10 at 2.1 GHz to every inductor.

Measured: frequency f_osc at VCTRL = 0.6 V; swing (peak to peak at OUT); tuning span and monotonicity over VCTRL +- 0.1 V; start-up across 5 corners x 3 temperatures; phase noise by LPTV analysis (white and flicker device noise), fitted as A/f^2 + B/f^3. Q6 minimises total VCO FoM at tt 27 C; Q7 minimises worst-corner flicker-only phase-noise FoM = L_flicker(1 MHz) - 20 log10(f_osc/1 MHz) + 10 log10(P/1 mW) across (tt, sf, fs) at 27 C. P includes VDD and VCTRL.

## Deliverable & legality rules

Edit `/app/dut.sp` so that it contains **one flat subcircuit** `.subckt DUT VSS VCTRL OUT` ... `.ends DUT` (ground is port `VSS`; 1.2 V supply is global node `vdd`). No nested helper subcircuits, no sources, no `.model`/`.include`/`.lib`/`.param`/`.control`, at most 120 devices. Allowed devices:

- **MOS**: `X<name> <d> <g> <s> <b> <model> w=<m> l=<m> [ng=<N>] [m=<M>]` in `sg13_lv_nmos`, `sg13_lv_pmos` (`l >= 0.13u`), `sg13_hv_nmos` (`l >= 0.45u`), `sg13_hv_pmos` (`l >= 0.40u`), with `0.15u <= w/ng <= 10u`, `l <= 10u` (explicit metres, e.g. `w=2u l=0.13u`).
- **SiGe HBTs**: `X<name> <c> <b> <e> <bn> npn13G2|npn13G2l|npn13G2v [Nx=<1..10>]` (`m=` is forbidden because ngspice ignores it on IHP VBIC HBTs).
- **Poly resistors**: `rsil`, `rppd`, `rhigh` (`p n bn`, `0.5u <= w <= 100u`, `0.5u <= l <= 250u`).
- **Capacitors & varactors**: `cap_cmim` (`p n`, `1.14u <= w, l <= 75u`), `sg13_hv_svaricap` (`g1 w g2 bn`, `Nx/Ny` only, no `m=`), `sg13_moscap_n`, `sg13_moscap_p` (`g sub`).
- **Inductors (Q6/Q7 only)**: ideal `L<name> <a> <b> <value>` within `0.2 nH <= L <= 20 nH` is allowed; the testbench adds series resistance giving Q = 10 at 2.1 GHz to every inductor. Ideal `R` and `C` are not allowed.

Check legality before simulating:
```bash
python3 /app/bench/check.py --pdk ihp_sg13g2 /app/dut.sp Q7
```

## Gates

All gates must pass; otherwise (or if the netlist is rejected or simulation fails) the score is `-1.0`:

- `f0_Hz` >= 1.9e+09: oscillation frequency at VCTRL = 0.6 V (Hz)
- `f0_Hz` <= 2.3e+09: oscillation frequency at VCTRL = 0.6 V (Hz)
- `monotonic` == true: frequency monotonic in VCTRL over 0.5 to 0.7 V
- `tuning_span` >= 0.01: (f_max - f_min) / f_osc over VCTRL 0.5 to 0.7 V
- `swing_V` >= 0.8: peak-to-peak swing at OUT (V)
- `osc_pvt` == true: starts at all 15 PVT points
- `FoM_white_dB` <= -182: VCO FoM from white phase noise alone at tt 27 C (dB)

## Tools

- Fast nominal check (`tt`, 27 C only, skips PVT/MC/LPTV): `cd /app/bench && python3 score.py --pdk ihp_sg13g2 --fast Q7 /app/dut.sp`
- Complete evaluation (exact verifier code, takes several minutes): `cd /app/bench && python3 score.py --pdk ihp_sg13g2 Q7 /app/dut.sp`

Keep `/app/dut.sp` as your best verified working design while iterating on copies; `/app/dut.sp` is graded when the run ends.
