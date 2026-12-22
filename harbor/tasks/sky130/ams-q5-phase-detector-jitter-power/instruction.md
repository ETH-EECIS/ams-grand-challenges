# PLL phase detector that minimises timing noise^2 x power (SKY130 (130 nm CMOS, 1.8 V))

This is an open-ended fundamental analog/mixed-signal design challenge (Question Q5, authored by Zhishuai Zhang, Oscar Toomey, and Taekwang Jang, ETH Zurich) evaluated on **SKY130 (130 nm CMOS, 1.8 V)** using **ngspice**. No known circuit is optimal.

`/app/dut.sp` starts as the current baseline (`/app/baseline.sp` holds an unmodified copy). It passes every gate and scores `0.0`. Explore better circuit architectures (topologies, biasing, clocking, noise cancellation, or feedback schemes) and size them across PVT.

This task scores one PDK. A public record needs more: the same topology must pass on SKY130, IHP SG13G2 and GF180MCU, with only the sizing changed. Prefer a circuit that carries over.

## Figure of merit

- **Metric**: t_rms^2 * P, the timing noise squared times total power (also reported as FoM = 10 log10(t_rms^2 * P / 1 mW) in dB). Lower is better.
- **Score**: `log10(baseline / (t_rms^2 * P))` (baseline = `0.0`, every 10x improvement = `+1.0`, floor = `-1.0`).
- **Baseline (SKY130 · 1.8 V)**: `t2P_s2W` = `5.629e-28`; reference measurements: `t_rms_s` = `3.933e-12`, `P_W` = `3.639e-05`, `absK_A` = `7.264e-05`, `kick_V` = `0.04485`.

## Fixed testbench

VDD = 1.8 V, reference 50 MHz. REF is a 0 to 1.8 V square wave (50 % duty) through 50 Ohm. OSC is the VCO, a 0.9 V + 0.3 V sin(2*pi * 50 MHz * t + phi) sine through 1 kOhm. OUT is held at 0.9 V through 50 Ohm, and the cycle-average current the DUT delivers into OUT is the phase-detector output. The testbench draws 10 uA out of IB.

Measured: the VCO phase phi is swept; lock is where the cycle-average OUT current crosses zero; the gain is |dQ/dt|, charge per reference cycle per second of timing error (in A), verified for local linearity over +-0.09 deg and +-0.18 deg; the timing noise t_rms is the output noise referred to timing through that gain using a uniform + dual-edge LPTV grid over the full 20 ns cycle (white plus flicker from 10 kHz to 25 MHz); P is total power drawn from VDD, REF and VCO; kickback is max excursion of OSC from its source. Lock and gain also hold across 5 corners x 3 temperatures.

## Deliverable & legality rules

Edit `/app/dut.sp` so that it contains **one flat subcircuit** `.subckt DUT VSS REF OSC OUT IB` ... `.ends DUT` (ground is port `VSS`; 1.8 V supply is global node `vdd`). No nested helper subcircuits, no sources, no `.model`/`.include`/`.lib`/`.param`/`.control`, at most 120 devices. Allowed devices:

- **MOS**: `X<name> <d> <g> <s> <b> <model> W=<um> L=<um>` with `<model>` in `sky130_fd_pr__nfet_01v8`, `sky130_fd_pr__nfet_01v8_lvt`, `sky130_fd_pr__pfet_01v8`, `sky130_fd_pr__pfet_01v8_lvt`, `sky130_fd_pr__pfet_01v8_hvt`. Geometry and integer multiplicities (`NF`, `M`, with `MULT` equal to `M`) are enforced by `/opt/analog-arena/check_circuit.py --enforce-sky130-geometry`.
- **Poly resistors**: `sky130_fd_pr__res_xhigh_po` (`a b VSS`), `sky130_fd_pr__res_high_po` (`a b VSS`), or `sky130_fd_pr__res_generic_po` (`a b`).
- **MIM capacitors & varactors**: `sky130_fd_pr__cap_mim_m3_1`, `sky130_fd_pr__cap_mim_m3_2` (`a b`), `sky130_fd_pr__cap_var_lvt` (`a b sub`).
- **No ideal R, C, or L elements**: build all passives from PDK devices.

Check legality before simulating:
```bash
python3 /app/bench/check.py --pdk sky130 /app/dut.sp Q5
```

## Gates

All gates must pass; otherwise (or if the netlist is rejected or simulation fails) the score is `-1.0`:

- `absK_A` >= 5e-05: phase-detector gain |dQ/dt| at lock, tt 27 C (A)
- `linearity_err` <= 0.25: relative slope error of |dQ/dt| between +-0.09 deg and +-0.18 deg around lock
- `lock_err` <= 0.1: residual charge |Q(phi)| normalised to |Q(phi +- 0.18 deg)| at lock
- `P_W` <= 0.0001: power, tt 27 C (W)
- `kick_V` <= 0.05: largest excursion of OSC from the VCO source (V)
- `lock_pvt` == true: a lock point at all 15 PVT points
- `absK_min_pvt_A` >= 2.5e-05: phase-detector gain |dQ/dt|, lowest over the 15 PVT points (A)

## Tools

- Fast nominal check (`tt`, 27 C only, skips PVT/MC/LPTV): `cd /app/bench && python3 score.py --pdk sky130 --fast Q5 /app/dut.sp`
- Complete evaluation (exact verifier code, takes a few minutes): `cd /app/bench && python3 score.py --pdk sky130 Q5 /app/dut.sp`
- SKY130 netlist reference: `/opt/analog-arena/SKY130_NETLIST_GUIDE.md`

Keep `/app/dut.sp` as your best verified working design while iterating on copies; `/app/dut.sp` is graded when the run ends.
