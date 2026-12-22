# On-chip oscillator that minimises worst-corner frequency drift over temperature (SKY130 (130 nm CMOS, 1.8 V))

This is an open-ended fundamental analog/mixed-signal design challenge (Question Q8, authored by Zhishuai Zhang, Oscar Toomey, and Taekwang Jang, ETH Zurich) evaluated on **SKY130 (130 nm CMOS, 1.8 V)** using **ngspice**. No known circuit is optimal.

`/app/dut.sp` starts as the current baseline (`/app/baseline.sp` holds an unmodified copy). It passes every gate and scores `0.0`. Explore better circuit architectures (topologies, biasing, clocking, noise cancellation, or feedback schemes) and size them across PVT.

This task scores one PDK. A public record needs more: the same topology must pass on SKY130, IHP SG13G2 and GF180MCU, with only the sizing changed. Prefer a circuit that carries over.

## Figure of merit

- **Metric**: the worst-corner temperature drift max_corner (f_max - f_min) / f(27 C) / 165 C over 13 temperatures from -40 to 125 C across all 5 process corners (tt, ss, ff, sf, fs), in ppm/C. Lower is better.
- **Score**: `log10(baseline / drift)` (baseline = `0.0`, every 10x improvement = `+1.0`, floor = `-1.0`).
- **Baseline (SKY130 · 1.8 V)**: `TC_worst_corners_ppm_per_C` = `52.29`; reference measurements: `f27_Hz` = `2.515e+06`, `supply_pct_per_V` = `6.162`, `P_W` = `1.361e-05`, `swing_V` = `1.784`.

## Fixed testbench

VDD = 1.8 V (also 1.62 and 1.98 V for supply sensitivity). OUT drives 50 fF; there is no other input. The oscillator must start by itself.

Measured: frequency at 13 temperatures from -40 to 125 C across all 5 process corners (tt, ss, ff, sf, fs; 65 points at 1.8 V); worst-corner temperature drift max_corner (f_max - f_min) / f(27 C) / 165 C in ppm/C; supply sensitivity |f(1.98 V) - f(1.62 V)| / f(1.8 V) / 0.36 V in % per volt; power; swing (peak to peak at OUT); oscillation at every corner and temperature.

## Deliverable & legality rules

Edit `/app/dut.sp` so that it contains **one flat subcircuit** `.subckt DUT VSS OUT` ... `.ends DUT` (ground is port `VSS`; 1.8 V supply is global node `vdd`). No nested helper subcircuits, no sources, no `.model`/`.include`/`.lib`/`.param`/`.control`, at most 120 devices. Allowed devices:

- **MOS**: `X<name> <d> <g> <s> <b> <model> W=<um> L=<um>` with `<model>` in `sky130_fd_pr__nfet_01v8`, `sky130_fd_pr__nfet_01v8_lvt`, `sky130_fd_pr__pfet_01v8`, `sky130_fd_pr__pfet_01v8_lvt`, `sky130_fd_pr__pfet_01v8_hvt`. Geometry and integer multiplicities (`NF`, `M`, with `MULT` equal to `M`) are enforced by `/opt/analog-arena/check_circuit.py --enforce-sky130-geometry`.
- **Poly resistors**: `sky130_fd_pr__res_xhigh_po` (`a b VSS`), `sky130_fd_pr__res_high_po` (`a b VSS`), or `sky130_fd_pr__res_generic_po` (`a b`).
- **MIM capacitors & varactors**: `sky130_fd_pr__cap_mim_m3_1`, `sky130_fd_pr__cap_mim_m3_2` (`a b`), `sky130_fd_pr__cap_var_lvt` (`a b sub`).
- **No ideal R, C, or L elements**: build all passives from PDK devices.

Check legality before simulating:
```bash
python3 /app/bench/check.py --pdk sky130 /app/dut.sp Q8
```

## Gates

All gates must pass; otherwise (or if the netlist is rejected or simulation fails) the score is `-1.0`:

- `f27_Hz` >= 1e+06: frequency at 27 C (Hz)
- `f27_Hz` <= 1e+07: frequency at 27 C (Hz)
- `P_W` <= 0.0001: power, tt 27 C (W)
- `supply_pct_per_V` <= 10: absolute frequency change between 1.62 and 1.98 V (% per volt)
- `swing_V` >= 0.9: peak-to-peak swing at OUT (V)
- `osc_corners` == true: oscillates at all 5 process corners x 13 temperatures (65 points)

## Tools

- Fast nominal check (`tt`, 27 C only, skips PVT/MC/LPTV): `cd /app/bench && python3 score.py --pdk sky130 --fast Q8 /app/dut.sp`
- Complete evaluation (exact verifier code, takes about a minute): `cd /app/bench && python3 score.py --pdk sky130 Q8 /app/dut.sp`
- SKY130 netlist reference: `/opt/analog-arena/SKY130_NETLIST_GUIDE.md`

Keep `/app/dut.sp` as your best verified working design while iterating on copies; `/app/dut.sp` is graded when the run ends.
