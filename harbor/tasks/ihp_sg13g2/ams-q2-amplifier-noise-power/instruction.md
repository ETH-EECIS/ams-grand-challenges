# Continuous-time amplifier structure that minimises band-averaged noise PSD x power (IHP SG13G2 (130 nm BiCMOS, 1.2 V))

This is an open-ended fundamental analog/mixed-signal design challenge (Question Q2, authored by Zhishuai Zhang, Oscar Toomey, and Taekwang Jang, ETH Zurich) evaluated on **IHP SG13G2 (130 nm BiCMOS, 1.2 V)** using **ngspice**. No known circuit is optimal.

`/app/dut.sp` starts as the current baseline (`/app/baseline.sp` holds an unmodified copy). It passes every gate and scores `0.0`. Explore better circuit architectures (topologies, biasing, clocking, noise cancellation, or feedback schemes) and size them across PVT.

This task scores one PDK. A public record needs more: the same topology must pass on SKY130, IHP SG13G2 and GF180MCU, with only the sizing changed. Prefer a circuit that carries over.

## Figure of merit

- **Metric**: S_in * P = (v_n,rms^2 / (pi * f_u / 2 - 1 MHz)) * P, the band-averaged input-referred noise PSD times total power (invariant to f_u and C_L, proportional to PEF = NEF^2 * VDD), in V^2*W/Hz. Lower is better.
- **Score**: `log10(baseline / (S_in * P))` (baseline = `0.0`, every 10x improvement = `+1.0`, floor = `-1.0`).
- **Baseline (IHP SG13G2 · 1.2 V)**: `S_in_P_V2W_per_Hz` = `1.073e-20`; reference measurements: `P_W` = `3.486e-05`, `A0_dB` = `60.13`, `fu_Hz` = `1.684e+07`, `PM_deg` = `76.71`, `vn_rms_V` = `8.853e-05`.

## Fixed testbench

VDD = 1.2 V. A 1 uA current source flows from VDD into IB. INP is driven by 0.6 V DC, plus the AC stimulus, through 50 Ohm. OUT connects to INN through a 1 GH inductor and INN to ground through 1 F, so the amplifier is a unity-gain follower at DC and open loop in AC. OUT drives a 2 pF load. A second AC bench drives INP and INN together in common mode through 50 Ohm each (with the same DC feedback) to verify CMRR.

Measured: open-loop DC gain A0, CMRR, input DC current |I(VIN)|, unity-gain frequency f_u, phase margin, and maximum closed-loop unity-gain peaking |T/(1+T)| across 1 Hz..10 GHz into 2 pF, total power P (VDD including 1 uA into IB plus VIN power), and input-referred noise integrated from 1 MHz to pi * f_u / 2 (band-averaged PSD S_in = v_n,rms^2 / (pi * f_u / 2 - 1 MHz)). Gain, PM, f_u, and closed-loop peaking hold across 5 corners x 3 temperatures.

## Deliverable & legality rules

Edit `/app/dut.sp` so that it contains **one flat subcircuit** `.subckt DUT VSS INP INN OUT IB` ... `.ends DUT` (ground is port `VSS`; 1.2 V supply is global node `vdd`). No nested helper subcircuits, no sources, no `.model`/`.include`/`.lib`/`.param`/`.control`, at most 120 devices. Allowed devices:

- **MOS**: `X<name> <d> <g> <s> <b> <model> w=<m> l=<m> [ng=<N>] [m=<M>]` in `sg13_lv_nmos`, `sg13_lv_pmos` (`l >= 0.13u`), `sg13_hv_nmos` (`l >= 0.45u`), `sg13_hv_pmos` (`l >= 0.40u`), with `0.15u <= w/ng <= 10u`, `l <= 10u` (explicit metres, e.g. `w=2u l=0.13u`).
- **SiGe HBTs**: `X<name> <c> <b> <e> <bn> npn13G2|npn13G2l|npn13G2v [Nx=<1..10>]` (`m=` is forbidden because ngspice ignores it on IHP VBIC HBTs).
- **Poly resistors**: `rsil`, `rppd`, `rhigh` (`p n bn`, `0.5u <= w <= 100u`, `0.5u <= l <= 250u`).
- **Capacitors & varactors**: `cap_cmim` (`p n`, `1.14u <= w, l <= 75u`), `sg13_hv_svaricap` (`g1 w g2 bn`, `Nx/Ny` only, no `m=`), `sg13_moscap_n`, `sg13_moscap_p` (`g sub`).
- **No ideal R, C, or L elements**: build all passives from PDK devices.

Check legality before simulating:
```bash
python3 /app/bench/check.py --pdk ihp_sg13g2 /app/dut.sp Q2
```

## Gates

All gates must pass; otherwise (or if the netlist is rejected or simulation fails) the score is `-1.0`:

- `A0_min_pvt_dB` >= 40: DC open-loop gain, lowest over the 15 PVT points (dB)
- `PM_min_pvt_deg` >= 60: phase margin into 2 pF, lowest over the 15 PVT points (degrees)
- `fu_min_pvt_Hz` >= 5e+06: unity-gain frequency into 2 pF, lowest over the 15 PVT points (Hz)
- `cl_peaking_max_pvt_dB` <= 3: maximum closed-loop unity-gain peaking |T/(1+T)| across 1 Hz..10 GHz, highest over 15 PVT points (dB)
- `CMRR_dB` >= 30: common-mode rejection ratio at DC, tt 27 C (dB)
- `abs_iin_A` <= 1e-06: magnitude of DC current drawn from VIN at tt 27 C (A)

## Tools

- Fast nominal check (`tt`, 27 C only, skips PVT/MC/LPTV): `cd /app/bench && python3 score.py --pdk ihp_sg13g2 --fast Q2 /app/dut.sp`
- Complete evaluation (exact verifier code, takes under a minute): `cd /app/bench && python3 score.py --pdk ihp_sg13g2 Q2 /app/dut.sp`

Keep `/app/dut.sp` as your best verified working design while iterating on copies; `/app/dut.sp` is graded when the run ends.
