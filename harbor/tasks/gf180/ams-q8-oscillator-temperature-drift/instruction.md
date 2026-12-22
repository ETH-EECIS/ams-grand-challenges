# On-chip oscillator that minimises worst-corner frequency drift over temperature (GF180MCU (180 nm CMOS, 3.3 V))

This is an open-ended fundamental analog/mixed-signal design challenge (Question Q8, authored by Zhishuai Zhang, Oscar Toomey, and Taekwang Jang, ETH Zurich) evaluated on **GF180MCU (180 nm CMOS, 3.3 V)** using **ngspice**. No known circuit is optimal.

`/app/dut.sp` starts as the current baseline (`/app/baseline.sp` holds an unmodified copy). It passes every gate and scores `0.0`. Explore better circuit architectures (topologies, biasing, clocking, noise cancellation, or feedback schemes) and size them across PVT.

This task scores one PDK. A public record needs more: the same topology must pass on SKY130, IHP SG13G2 and GF180MCU, with only the sizing changed. Prefer a circuit that carries over.

## Figure of merit

- **Metric**: the worst-corner temperature drift max_corner (f_max - f_min) / f(27 C) / 165 C over 13 temperatures from -40 to 125 C across all 5 process corners (tt, ss, ff, sf, fs), in ppm/C. Lower is better.
- **Score**: `log10(baseline / drift)` (baseline = `0.0`, every 10x improvement = `+1.0`, floor = `-1.0`).
- **Baseline (GF180MCU · 3.3 V)**: `TC_worst_corners_ppm_per_C` = `44.62`; reference measurements: `f27_Hz` = `6.719e+06`, `supply_pct_per_V` = `3.426`, `P_W` = `0.0001162`, `swing_V` = `3.173`.

## Fixed testbench

VDD = 3.3 V (also 2.97 and 3.63 V for supply sensitivity). OUT drives 50 fF; there is no other input. The oscillator must start by itself.

Measured: frequency at 13 temperatures from -40 to 125 C across all 5 process corners (tt, ss, ff, sf, fs; 65 points at 3.3 V); worst-corner temperature drift max_corner (f_max - f_min) / f(27 C) / 165 C in ppm/C; supply sensitivity |f(3.63 V) - f(2.97 V)| / f(3.3 V) / 0.66 V in % per volt; power; swing (peak to peak at OUT); oscillation at every corner and temperature.

## Deliverable & legality rules

Edit `/app/dut.sp` so that it contains **one flat subcircuit** `.subckt DUT VSS OUT` ... `.ends DUT` (ground is port `VSS`; 3.3 V supply is global node `vdd`). No nested helper subcircuits, no sources, no `.model`/`.include`/`.lib`/`.param`/`.control`, at most 120 devices. Allowed devices:

- **MOS**: `X<name> <d> <g> <s> <b> nfet_03v3|pfet_03v3 w=<m> l=<m> [nf=<fingers>] [m=<M>]` (total width `0.22u <= w <= 100u`, `0.28u <= l <= 50u`, explicit metres). Do not pass `ad`, `as`, `pd`, `ps`, or `par`: the bench injects foundry diffusion geometry and `par=m` automatically.
- **Poly resistors**: `ppolyf_u`, `ppolyf_u_1k`, `ppolyf_u_2k`, `ppolyf_u_3k`, `npolyf_u`, `ppolyf_s`, `npolyf_s` (`a b sub`, `r_width`, `r_length`, `m`).
- **MIM capacitors & MOS varactors**: `cap_mim_2f0_m4m5_noshield` (`top bot`, `5u <= c_width, c_length <= 100u`, `m`), `cap_nmos_03v3`, `cap_pmos_03v3` (`g b`, `0.5u <= c_width, c_length <= 100u`, no `m=`).
- **No ideal R, C, or L elements**: build all passives from PDK devices.

Check legality before simulating:
```bash
python3 /app/bench/check.py --pdk gf180 /app/dut.sp Q8
```

## Gates

All gates must pass; otherwise (or if the netlist is rejected or simulation fails) the score is `-1.0`:

- `f27_Hz` >= 1e+06: frequency at 27 C (Hz)
- `f27_Hz` <= 1e+07: frequency at 27 C (Hz)
- `P_W` <= 0.00015: power, tt 27 C (W)
- `supply_pct_per_V` <= 10: absolute frequency change between 2.97 and 3.63 V (% per volt)
- `swing_V` >= 1.65: peak-to-peak swing at OUT (V)
- `osc_corners` == true: oscillates at all 5 process corners x 13 temperatures (65 points)

## Tools

- Fast nominal check (`tt`, 27 C only, skips PVT/MC/LPTV): `cd /app/bench && python3 score.py --pdk gf180 --fast Q8 /app/dut.sp`
- Complete evaluation (exact verifier code, takes about a minute): `cd /app/bench && python3 score.py --pdk gf180 Q8 /app/dut.sp`

Keep `/app/dut.sp` as your best verified working design while iterating on copies; `/app/dut.sp` is graded when the run ends.
