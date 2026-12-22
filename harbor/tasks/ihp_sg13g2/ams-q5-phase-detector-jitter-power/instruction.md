# PLL phase detector that minimises timing noise^2 x power (IHP SG13G2 (130 nm BiCMOS, 1.2 V))

This is an open-ended fundamental analog/mixed-signal design challenge (Question Q5, authored by Zhishuai Zhang, Oscar Toomey, and Taekwang Jang, ETH Zurich) evaluated on **IHP SG13G2 (130 nm BiCMOS, 1.2 V)** using **ngspice**. No known circuit is optimal.

`/app/dut.sp` starts as the current baseline (`/app/baseline.sp` holds an unmodified copy). It passes every gate and scores `0.0`. Explore better circuit architectures (topologies, biasing, clocking, noise cancellation, or feedback schemes) and size them across PVT.

This task scores one PDK. A public record needs more: the same topology must pass on SKY130, IHP SG13G2 and GF180MCU, with only the sizing changed. Prefer a circuit that carries over.

## Figure of merit

- **Metric**: t_rms^2 * P, the timing noise squared times total power (also reported as FoM = 10 log10(t_rms^2 * P / 1 mW) in dB). Lower is better.
- **Score**: `log10(baseline / (t_rms^2 * P))` (baseline = `0.0`, every 10x improvement = `+1.0`, floor = `-1.0`).
- **Baseline (IHP SG13G2 · 1.2 V)**: `t2P_s2W` = `9.447e-28`; reference measurements: `t_rms_s` = `3.959e-12`, `P_W` = `6.026e-05`, `absK_A` = `0.0002296`, `kick_V` = `0.0152`.

## Fixed testbench

VDD = 1.2 V, reference 50 MHz. REF is a 0 to 1.2 V square wave (50 % duty) through 50 Ohm. OSC is the VCO, a 0.6 V + 0.2 V sin(2*pi * 50 MHz * t + phi) sine through 1 kOhm. OUT is held at 0.6 V through 50 Ohm, and the cycle-average current the DUT delivers into OUT is the phase-detector output. The testbench draws 10 uA out of IB.

Measured: the VCO phase phi is swept; lock is where the cycle-average OUT current crosses zero; the gain is |dQ/dt|, charge per reference cycle per second of timing error (in A), verified for local linearity over +-0.09 deg and +-0.18 deg; the timing noise t_rms is the output noise referred to timing through that gain using a uniform + dual-edge LPTV grid over the full 20 ns cycle (white plus flicker from 10 kHz to 25 MHz); P is total power drawn from VDD, REF and VCO; kickback is max excursion of OSC from its source. Lock and gain also hold across 5 corners x 3 temperatures.

## Deliverable & legality rules

Edit `/app/dut.sp` so that it contains **one flat subcircuit** `.subckt DUT VSS REF OSC OUT IB` ... `.ends DUT` (ground is port `VSS`; 1.2 V supply is global node `vdd`). No nested helper subcircuits, no sources, no `.model`/`.include`/`.lib`/`.param`/`.control`, at most 120 devices. Allowed devices:

- **MOS**: `X<name> <d> <g> <s> <b> <model> w=<m> l=<m> [ng=<N>] [m=<M>]` in `sg13_lv_nmos`, `sg13_lv_pmos` (`l >= 0.13u`), `sg13_hv_nmos` (`l >= 0.45u`), `sg13_hv_pmos` (`l >= 0.40u`), with `0.15u <= w/ng <= 10u`, `l <= 10u` (explicit metres, e.g. `w=2u l=0.13u`).
- **SiGe HBTs**: `X<name> <c> <b> <e> <bn> npn13G2|npn13G2l|npn13G2v [Nx=<1..10>]` (`m=` is forbidden because ngspice ignores it on IHP VBIC HBTs).
- **Poly resistors**: `rsil`, `rppd`, `rhigh` (`p n bn`, `0.5u <= w <= 100u`, `0.5u <= l <= 250u`).
- **Capacitors & varactors**: `cap_cmim` (`p n`, `1.14u <= w, l <= 75u`), `sg13_hv_svaricap` (`g1 w g2 bn`, `Nx/Ny` only, no `m=`), `sg13_moscap_n`, `sg13_moscap_p` (`g sub`).
- **No ideal R, C, or L elements**: build all passives from PDK devices.

Check legality before simulating:
```bash
python3 /app/bench/check.py --pdk ihp_sg13g2 /app/dut.sp Q5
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

- Fast nominal check (`tt`, 27 C only, skips PVT/MC/LPTV): `cd /app/bench && python3 score.py --pdk ihp_sg13g2 --fast Q5 /app/dut.sp`
- Complete evaluation (exact verifier code, takes a few minutes): `cd /app/bench && python3 score.py --pdk ihp_sg13g2 Q5 /app/dut.sp`

Keep `/app/dut.sp` as your best verified working design while iterating on copies; `/app/dut.sp` is graded when the run ends.
