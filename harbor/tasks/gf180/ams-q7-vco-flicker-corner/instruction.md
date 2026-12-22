# VCO architecture that minimises worst-corner flicker (1/f^3) phase-noise FoM (GF180MCU (180 nm CMOS, 3.3 V))

This is an open-ended fundamental analog/mixed-signal design challenge (Question Q7, authored by Zhishuai Zhang, Oscar Toomey, and Taekwang Jang, ETH Zurich) evaluated on **GF180MCU (180 nm CMOS, 3.3 V)** using **ngspice**. No known circuit is optimal.

`/app/dut.sp` starts as the current baseline (`/app/baseline.sp` holds an unmodified copy). It passes every gate and scores `0.0`. Explore better circuit architectures (topologies, biasing, clocking, noise cancellation, or feedback schemes) and size them across PVT.

This task scores one PDK. A public record needs more: the same topology must pass on SKY130, IHP SG13G2 and GF180MCU, with only the sizing changed. Prefer a circuit that carries over.

## Figure of merit

- **Metric**: the worst flicker-only phase-noise FoM = L_flicker(1 MHz) - 20 log10(f_osc / 1 MHz) + 10 log10(P / 1 mW) across process skew corners (tt, sf, fs) at 27 C, in dB. Lower is better.
- **Score**: `(baseline - FoM_flicker_worst) / 10` (baseline = `0.0`, every 10x improvement = `+1.0`, floor = `-1.0`).
- **Baseline (GF180MCU · 3.3 V)**: `FoM_flicker_worst_dB` = `-192.3`; reference measurements: `f0_Hz` = `2.081e+09`, `P_W` = `0.0117`, `L_1MHz_dBc` = `-130.7`, `FoM_white_dB` = `-187.5`, `FoM_flicker_worst_dB` = `-192.3`, `corner_1f3_Hz` = `3.186e+05`, `swing_V` = `2.481`.

## Fixed testbench

VDD = 3.3 V. VCTRL is driven by 1.65 V through 50 Ohm; tuning is measured at 1.45, 1.65 and 1.85 V. OUT, single-ended, drives 10 fF. Ideal L elements (0.2 nH to 20 nH) are allowed in Q6 and Q7 only, and the testbench adds series resistance giving Q = 10 at 2.1 GHz to every inductor.

Measured: frequency f_osc at VCTRL = 1.65 V; swing (peak to peak at OUT); tuning span and monotonicity over VCTRL +- 0.2 V; start-up across 5 corners x 3 temperatures; phase noise by LPTV analysis (white and flicker device noise), fitted as A/f^2 + B/f^3. Q6 minimises total VCO FoM at tt 27 C; Q7 minimises worst-corner flicker-only phase-noise FoM = L_flicker(1 MHz) - 20 log10(f_osc/1 MHz) + 10 log10(P/1 mW) across (tt, sf, fs) at 27 C. P includes VDD and VCTRL.

## Deliverable & legality rules

Edit `/app/dut.sp` so that it contains **one flat subcircuit** `.subckt DUT VSS VCTRL OUT` ... `.ends DUT` (ground is port `VSS`; 3.3 V supply is global node `vdd`). No nested helper subcircuits, no sources, no `.model`/`.include`/`.lib`/`.param`/`.control`, at most 120 devices. Allowed devices:

- **MOS**: `X<name> <d> <g> <s> <b> nfet_03v3|pfet_03v3 w=<m> l=<m> [nf=<fingers>] [m=<M>]` (total width `0.22u <= w <= 100u`, `0.28u <= l <= 50u`, explicit metres). Do not pass `ad`, `as`, `pd`, `ps`, or `par`: the bench injects foundry diffusion geometry and `par=m` automatically.
- **Poly resistors**: `ppolyf_u`, `ppolyf_u_1k`, `ppolyf_u_2k`, `ppolyf_u_3k`, `npolyf_u`, `ppolyf_s`, `npolyf_s` (`a b sub`, `r_width`, `r_length`, `m`).
- **MIM capacitors & MOS varactors**: `cap_mim_2f0_m4m5_noshield` (`top bot`, `5u <= c_width, c_length <= 100u`, `m`), `cap_nmos_03v3`, `cap_pmos_03v3` (`g b`, `0.5u <= c_width, c_length <= 100u`, no `m=`).
- **Inductors (Q6/Q7 only)**: ideal `L<name> <a> <b> <value>` within `0.2 nH <= L <= 20 nH` is allowed; the testbench adds series resistance giving Q = 10 at 2.1 GHz to every inductor. Ideal `R` and `C` are not allowed.

Check legality before simulating:
```bash
python3 /app/bench/check.py --pdk gf180 /app/dut.sp Q7
```

## Gates

All gates must pass; otherwise (or if the netlist is rejected or simulation fails) the score is `-1.0`:

- `f0_Hz` >= 1.9e+09: oscillation frequency at VCTRL = 1.65 V (Hz)
- `f0_Hz` <= 2.3e+09: oscillation frequency at VCTRL = 1.65 V (Hz)
- `monotonic` == true: frequency monotonic in VCTRL over 1.45 to 1.85 V
- `tuning_span` >= 0.01: (f_max - f_min) / f_osc over VCTRL 1.45 to 1.85 V
- `swing_V` >= 2: peak-to-peak swing at OUT (V)
- `osc_pvt` == true: starts at all 15 PVT points
- `FoM_white_dB` <= -180: VCO FoM from white phase noise alone at tt 27 C (dB)

## Tools

- Fast nominal check (`tt`, 27 C only, skips PVT/MC/LPTV): `cd /app/bench && python3 score.py --pdk gf180 --fast Q7 /app/dut.sp`
- Complete evaluation (exact verifier code, takes several minutes): `cd /app/bench && python3 score.py --pdk gf180 Q7 /app/dut.sp`

Keep `/app/dut.sp` as your best verified working design while iterating on copies; `/app/dut.sp` is graded when the run ends.
