# PLL phase detector that minimises timing noise^2 x power (GF180MCU (180 nm CMOS, 3.3 V))

This is an open-ended fundamental analog/mixed-signal design challenge (Question Q5, authored by Zhishuai Zhang, Oscar Toomey, and Taekwang Jang, ETH Zurich) evaluated on **GF180MCU (180 nm CMOS, 3.3 V)** using **ngspice**. No known circuit is optimal.

`/app/dut.sp` starts as the current baseline (`/app/baseline.sp` holds an unmodified copy). It passes every gate and scores `0.0`. Explore better circuit architectures (topologies, biasing, clocking, noise cancellation, or feedback schemes) and size them across PVT.

This task scores one PDK. A public record needs more: the same topology must pass on SKY130, IHP SG13G2 and GF180MCU, with only the sizing changed. Prefer a circuit that carries over.

## Figure of merit

- **Metric**: t_rms^2 * P, the timing noise squared times total power (also reported as FoM = 10 log10(t_rms^2 * P / 1 mW) in dB). Lower is better.
- **Score**: `log10(baseline / (t_rms^2 * P))` (baseline = `0.0`, every 10x improvement = `+1.0`, floor = `-1.0`).
- **Baseline (GF180MCU · 3.3 V)**: `t2P_s2W` = `1.013e-27`; reference measurements: `t_rms_s` = `3.477e-12`, `P_W` = `8.381e-05`, `absK_A` = `5.647e-05`, `kick_V` = `0.04168`.

## Fixed testbench

VDD = 3.3 V, reference 50 MHz. REF is a 0 to 3.3 V square wave (50 % duty) through 50 Ohm. OSC is the VCO, a 1.65 V + 0.5 V sin(2*pi * 50 MHz * t + phi) sine through 1 kOhm. OUT is held at 1.65 V through 50 Ohm, and the cycle-average current the DUT delivers into OUT is the phase-detector output. The testbench draws 10 uA out of IB.

Measured: the VCO phase phi is swept; lock is where the cycle-average OUT current crosses zero; the gain is |dQ/dt|, charge per reference cycle per second of timing error (in A), verified for local linearity over +-0.09 deg and +-0.18 deg; the timing noise t_rms is the output noise referred to timing through that gain using a uniform + dual-edge LPTV grid over the full 20 ns cycle (white plus flicker from 10 kHz to 25 MHz); P is total power drawn from VDD, REF and VCO; kickback is max excursion of OSC from its source. Lock and gain also hold across 5 corners x 3 temperatures.

## Deliverable & legality rules

Edit `/app/dut.sp` so that it contains **one flat subcircuit** `.subckt DUT VSS REF OSC OUT IB` ... `.ends DUT` (ground is port `VSS`; 3.3 V supply is global node `vdd`). No nested helper subcircuits, no sources, no `.model`/`.include`/`.lib`/`.param`/`.control`, at most 120 devices. Allowed devices:

- **MOS**: `X<name> <d> <g> <s> <b> nfet_03v3|pfet_03v3 w=<m> l=<m> [nf=<fingers>] [m=<M>]` (total width `0.22u <= w <= 100u`, `0.28u <= l <= 50u`, explicit metres). Do not pass `ad`, `as`, `pd`, `ps`, or `par`: the bench injects foundry diffusion geometry and `par=m` automatically.
- **Poly resistors**: `ppolyf_u`, `ppolyf_u_1k`, `ppolyf_u_2k`, `ppolyf_u_3k`, `npolyf_u`, `ppolyf_s`, `npolyf_s` (`a b sub`, `r_width`, `r_length`, `m`).
- **MIM capacitors & MOS varactors**: `cap_mim_2f0_m4m5_noshield` (`top bot`, `5u <= c_width, c_length <= 100u`, `m`), `cap_nmos_03v3`, `cap_pmos_03v3` (`g b`, `0.5u <= c_width, c_length <= 100u`, no `m=`).
- **No ideal R, C, or L elements**: build all passives from PDK devices.

Check legality before simulating:
```bash
python3 /app/bench/check.py --pdk gf180 /app/dut.sp Q5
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

- Fast nominal check (`tt`, 27 C only, skips PVT/MC/LPTV): `cd /app/bench && python3 score.py --pdk gf180 --fast Q5 /app/dut.sp`
- Complete evaluation (exact verifier code, takes a few minutes): `cd /app/bench && python3 score.py --pdk gf180 Q5 /app/dut.sp`

Keep `/app/dut.sp` as your best verified working design while iterating on copies; `/app/dut.sp` is graded when the run ends.
