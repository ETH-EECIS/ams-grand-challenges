# On-chip oscillator that minimises worst-corner frequency drift over temperature (IHP SG13G2 (130 nm BiCMOS, 1.2 V))

This is an open-ended fundamental analog/mixed-signal design challenge (Question Q8, authored by Zhishuai Zhang, Oscar Toomey, and Taekwang Jang, ETH Zurich) evaluated on **IHP SG13G2 (130 nm BiCMOS, 1.2 V)** using **ngspice**. No known circuit is optimal.

`/app/dut.sp` starts as the current baseline (`/app/baseline.sp` holds an unmodified copy). It passes every gate and scores `0.0`. Explore better circuit architectures (topologies, biasing, clocking, noise cancellation, or feedback schemes) and size them across PVT.

This task scores one PDK. A public record needs more: the same topology must pass on SKY130, IHP SG13G2 and GF180MCU, with only the sizing changed. Prefer a circuit that carries over.

## Figure of merit

- **Metric**: the worst-corner temperature drift max_corner (f_max - f_min) / f(27 C) / 165 C over 13 temperatures from -40 to 125 C across all 5 process corners (tt, ss, ff, sf, fs), in ppm/C. Lower is better.
- **Score**: `log10(baseline / drift)` (baseline = `0.0`, every 10x improvement = `+1.0`, floor = `-1.0`).
- **Baseline (IHP SG13G2 · 1.2 V)**: `TC_worst_corners_ppm_per_C` = `40.8`; reference measurements: `f27_Hz` = `5.358e+06`, `supply_pct_per_V` = `8.588`, `P_W` = `1.545e-05`, `swing_V` = `1.184`.

## Fixed testbench

VDD = 1.2 V (also 1.08 and 1.32 V for supply sensitivity). OUT drives 50 fF; there is no other input. The oscillator must start by itself.

Measured: frequency at 13 temperatures from -40 to 125 C across all 5 process corners (tt, ss, ff, sf, fs; 65 points at 1.2 V); worst-corner temperature drift max_corner (f_max - f_min) / f(27 C) / 165 C in ppm/C; supply sensitivity |f(1.32 V) - f(1.08 V)| / f(1.2 V) / 0.24 V in % per volt; power; swing (peak to peak at OUT); oscillation at every corner and temperature.

## Deliverable & legality rules

Edit `/app/dut.sp` so that it contains **one flat subcircuit** `.subckt DUT VSS OUT` ... `.ends DUT` (ground is port `VSS`; 1.2 V supply is global node `vdd`). No nested helper subcircuits, no sources, no `.model`/`.include`/`.lib`/`.param`/`.control`, at most 120 devices. Allowed devices:

- **MOS**: `X<name> <d> <g> <s> <b> <model> w=<m> l=<m> [ng=<N>] [m=<M>]` in `sg13_lv_nmos`, `sg13_lv_pmos` (`l >= 0.13u`), `sg13_hv_nmos` (`l >= 0.45u`), `sg13_hv_pmos` (`l >= 0.40u`), with `0.15u <= w/ng <= 10u`, `l <= 10u` (explicit metres, e.g. `w=2u l=0.13u`).
- **SiGe HBTs**: `X<name> <c> <b> <e> <bn> npn13G2|npn13G2l|npn13G2v [Nx=<1..10>]` (`m=` is forbidden because ngspice ignores it on IHP VBIC HBTs).
- **Poly resistors**: `rsil`, `rppd`, `rhigh` (`p n bn`, `0.5u <= w <= 100u`, `0.5u <= l <= 250u`).
- **Capacitors & varactors**: `cap_cmim` (`p n`, `1.14u <= w, l <= 75u`), `sg13_hv_svaricap` (`g1 w g2 bn`, `Nx/Ny` only, no `m=`), `sg13_moscap_n`, `sg13_moscap_p` (`g sub`).
- **No ideal R, C, or L elements**: build all passives from PDK devices.

Check legality before simulating:
```bash
python3 /app/bench/check.py --pdk ihp_sg13g2 /app/dut.sp Q8
```

## Gates

All gates must pass; otherwise (or if the netlist is rejected or simulation fails) the score is `-1.0`:

- `f27_Hz` >= 1e+06: frequency at 27 C (Hz)
- `f27_Hz` <= 1e+07: frequency at 27 C (Hz)
- `P_W` <= 0.0001: power, tt 27 C (W)
- `supply_pct_per_V` <= 10: absolute frequency change between 1.08 and 1.32 V (% per volt)
- `swing_V` >= 0.6: peak-to-peak swing at OUT (V)
- `osc_corners` == true: oscillates at all 5 process corners x 13 temperatures (65 points)

## Tools

- Fast nominal check (`tt`, 27 C only, skips PVT/MC/LPTV): `cd /app/bench && python3 score.py --pdk ihp_sg13g2 --fast Q8 /app/dut.sp`
- Complete evaluation (exact verifier code, takes about a minute): `cd /app/bench && python3 score.py --pdk ihp_sg13g2 Q8 /app/dut.sp`

Keep `/app/dut.sp` as your best verified working design while iterating on copies; `/app/dut.sp` is graded when the run ends.
