# Continuous-time amplifier structure that minimises band-averaged noise PSD x power (GF180MCU (180 nm CMOS, 3.3 V))

This is an open-ended fundamental analog/mixed-signal design challenge (Question Q2, authored by Zhishuai Zhang, Oscar Toomey, and Taekwang Jang, ETH Zurich) evaluated on **GF180MCU (180 nm CMOS, 3.3 V)** using **ngspice**. No known circuit is optimal.

`/app/dut.sp` starts as the current baseline (`/app/baseline.sp` holds an unmodified copy). It passes every gate and scores `0.0`. Explore better circuit architectures (topologies, biasing, clocking, noise cancellation, or feedback schemes) and size them across PVT.

This task scores one PDK. A public record needs more: the same topology must pass on SKY130, IHP SG13G2 and GF180MCU, with only the sizing changed. Prefer a circuit that carries over.

## Figure of merit

- **Metric**: S_in * P = (v_n,rms^2 / (pi * f_u / 2 - 1 MHz)) * P, the band-averaged input-referred noise PSD times total power (invariant to f_u and C_L, proportional to PEF = NEF^2 * VDD), in V^2*W/Hz. Lower is better.
- **Score**: `log10(baseline / (S_in * P))` (baseline = `0.0`, every 10x improvement = `+1.0`, floor = `-1.0`).
- **Baseline (GF180MCU · 3.3 V)**: `S_in_P_V2W_per_Hz` = `7.507e-21`; reference measurements: `P_W` = `8.146e-05`, `A0_dB` = `57.02`, `fu_Hz` = `2.364e+07`, `PM_deg` = `64.03`, `vn_rms_V` = `5.771e-05`.

## Fixed testbench

VDD = 3.3 V. A 1 uA current source flows from VDD into IB. INP is driven by 1.65 V DC, plus the AC stimulus, through 50 Ohm. OUT connects to INN through a 1 GH inductor and INN to ground through 1 F, so the amplifier is a unity-gain follower at DC and open loop in AC. OUT drives a 2 pF load. A second AC bench drives INP and INN together in common mode through 50 Ohm each (with the same DC feedback) to verify CMRR.

Measured: open-loop DC gain A0, CMRR, input DC current |I(VIN)|, unity-gain frequency f_u, phase margin, and maximum closed-loop unity-gain peaking |T/(1+T)| across 1 Hz..10 GHz into 2 pF, total power P (VDD including 1 uA into IB plus VIN power), and input-referred noise integrated from 1 MHz to pi * f_u / 2 (band-averaged PSD S_in = v_n,rms^2 / (pi * f_u / 2 - 1 MHz)). Gain, PM, f_u, and closed-loop peaking hold across 5 corners x 3 temperatures.

## Deliverable & legality rules

Edit `/app/dut.sp` so that it contains **one flat subcircuit** `.subckt DUT VSS INP INN OUT IB` ... `.ends DUT` (ground is port `VSS`; 3.3 V supply is global node `vdd`). No nested helper subcircuits, no sources, no `.model`/`.include`/`.lib`/`.param`/`.control`, at most 120 devices. Allowed devices:

- **MOS**: `X<name> <d> <g> <s> <b> nfet_03v3|pfet_03v3 w=<m> l=<m> [nf=<fingers>] [m=<M>]` (total width `0.22u <= w <= 100u`, `0.28u <= l <= 50u`, explicit metres). Do not pass `ad`, `as`, `pd`, `ps`, or `par`: the bench injects foundry diffusion geometry and `par=m` automatically.
- **Poly resistors**: `ppolyf_u`, `ppolyf_u_1k`, `ppolyf_u_2k`, `ppolyf_u_3k`, `npolyf_u`, `ppolyf_s`, `npolyf_s` (`a b sub`, `r_width`, `r_length`, `m`).
- **MIM capacitors & MOS varactors**: `cap_mim_2f0_m4m5_noshield` (`top bot`, `5u <= c_width, c_length <= 100u`, `m`), `cap_nmos_03v3`, `cap_pmos_03v3` (`g b`, `0.5u <= c_width, c_length <= 100u`, no `m=`).
- **No ideal R, C, or L elements**: build all passives from PDK devices.

Check legality before simulating:
```bash
python3 /app/bench/check.py --pdk gf180 /app/dut.sp Q2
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

- Fast nominal check (`tt`, 27 C only, skips PVT/MC/LPTV): `cd /app/bench && python3 score.py --pdk gf180 --fast Q2 /app/dut.sp`
- Complete evaluation (exact verifier code, takes under a minute): `cd /app/bench && python3 score.py --pdk gf180 Q2 /app/dut.sp`

Keep `/app/dut.sp` as your best verified working design while iterating on copies; `/app/dut.sp` is graded when the run ends.
