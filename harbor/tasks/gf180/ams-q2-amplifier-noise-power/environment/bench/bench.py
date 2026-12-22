"""Fixed testbenches and scorers of the ten runnable grand-challenge questions (Q1..Q8 + Q1c, Q2c).

Each measure_<bench>(dut_text, fast=False) returns raw metrics for a flat DUT netlist
(`.subckt DUT VSS <ports>`, global `vdd`); score.py turns them into figures of merit and gates.
Testbench supply, common-mode, and scaled stimuli come from `pdk.active_pdk()` (SKY130 1.8 V,
IHP SG13G2 1.2 V, or GF180MCU 3.3 V on unified ngspice).

  Figures of merit   tt, 27 C (except Q7 worst flicker FoM over tt/sf/fs, and Q8 worst
                     temperature drift over all 5 process corners).
  Input data         clocked amplifiers and comparators see an input whose sign flips or holds from
                     cycle to cycle, so memory of the previous cycle counts against a circuit.
  Functional gates   5 corners x 3 temperatures (PVT); amplifier CMRR + unity-gain closed-loop
                     peaking over PVT; comparator 4-cycle steady-state timing/energy + 100-sample
                     mismatch MC; phase-detector lock linearity.
  Noise              white noise of clocked circuits per decision or per reference cycle (all
                     frequencies up to half the clock rate); their flicker noise is a slowly
                     drifting offset, integrated from F_LO = 10 kHz to half the clock rate.
"""

from __future__ import annotations

import math
import re

import numpy as np

from lptv import Bench, lptv
from measure import at, crossings, first_cross_after, integral, trapz
from ngs import CORNERS, Dut, errors, fixed_q, pmap, run
from pdk import active_pdk

TIGHT = "option reltol=1e-5 vntol=1e-9 abstol=1e-15"
F_LO = 1e4
PVT = [(c, t) for c in CORNERS for t in (-40, 27, 125)]
NAN = float("nan")


def _tb_sub(template: str, **extra) -> str:
    p = active_pdk()
    s = (
        template.replace("%VDD%", f"{p.vdd:g}")
        .replace("%VCM%", f"{p.vcm:g}")
        .replace("%VCO_AMP%", f"{p.pd_vco_amp_V:g}")
    )
    for k, v in extra.items():
        s = s.replace(f"%{k}%", str(v))
    return s


def printed(log, name):
    m = re.search(rf"^{re.escape(name)}\s*=\s*([-+0-9.eE]+)", log, re.M)
    if not m:
        raise RuntimeError(f"{name} not printed:\n" + "\n".join(errors(log)[:10]))
    return float(m.group(1))


def need(out, key, log):
    if key not in out:
        raise RuntimeError(f"no {key}.dat; errors:\n" + "\n".join(errors(log)[:10]) + "\n" + log[-1500:])
    return out[key]


def worst(values, fn=min):
    """fn over the values, NaN if any is missing (a corner that fails to run fails its gate)."""
    v = [float(x) for x in values]
    return NAN if not v or any(not np.isfinite(x) for x in v) else float(fn(v))


def band(f, s, f1, f2, n=400):
    """Integral of a spectrum s(f) from f1 to f2, interpolated on log-log axes."""
    fg = np.geomspace(f1, f2, n)
    sg = np.exp(np.interp(np.log(fg), np.log(f), np.log(np.maximum(s, 1e-300))))
    return float(trapz(sg, fg))


# ---- Q1, Q2: amplifier ---------------------------------------------------------------------

AMP_TB = """* AMP testbench (fixed): %VDD% V, 1 uA into IB, %VCM% V through 50 Ohm on INP, DC loop OUT->INN (1 GH, 1 F), 2 pF load
.lib %LIB% tt
.temp %TEMP%
.global vdd
%DUT%
V1 vdd 0 %VDD%
IB vdd ib 1u
VIN vin 0 %VCM% ac 1
RS vin inp 50
C1 inn 0 1
L1 out inn 1G
CL out 0 2p
X1 0 inp inn out ib DUT
.control
%CONTROL%
.endc
.end
"""

AMP_CM_TB = """* AMP common-mode testbench (fixed): DC feedback OUT->INN (1 GH), common-mode AC drive on both INP and INN through 50 Ohm
.lib %LIB% tt
.temp %TEMP%
.global vdd
%DUT%
V1 vdd 0 %VDD%
IB vdd ib 1u
VCM vcm 0 %VCM% ac 1
RSP vcm inp 50
RSN vcm vcmn 50
C1 inn vcmn 1
L1 out inn 1G
CL out 0 2p
X1 0 inp inn out ib DUT
.control
%CONTROL%
.endc
.end
"""

AMP_CM_AC = """ac dec 10 1 100
let mag = mag(v(out))
wrdata cm.dat mag"""

AMP_F1 = 1e6  # lower edge of the noise band, above the flicker corner


def _amp_ac_ctrl() -> str:
    p = active_pdk()
    return f"""op
let pw = -i(v1)*{p.vdd:g} - i(vin)*{p.vcm:g}
let iin = abs(i(vin))
print pw
print iin
ac dec 40 1 10g
let mag = mag(v(out))
let ph = ph(v(out))
wrdata ac.dat mag ph"""


def amp_ac(out, log):
    """DC gain (dB), unity-gain frequency, phase margin, and max closed-loop unity-gain peaking (dB)."""
    ac = need(out, "ac", log)
    f, mag, ph = ac["frequency"], ac["mag"], np.unwrap(ac["ph"])
    T = mag * np.exp(1j * ph)
    cl_mag = np.abs(T / (1.0 + T))
    cl_peak_dB = float(20 * np.log10(max(float(np.max(cl_mag)), 1e-30)))
    below = np.where(mag < 1)[0]
    if len(below) == 0 or below[0] == 0:
        return 20 * math.log10(max(mag[0], 1e-30)), NAN, NAN, cl_peak_dB
    i = below[0]
    x = np.interp(0.0, [np.log10(mag[i]), np.log10(mag[i - 1])], [np.log10(f[i]), np.log10(f[i - 1])])
    return (
        20 * math.log10(max(mag[0], 1e-30)),
        10**x,
        180 + math.degrees(np.interp(x, np.log10(f), ph)),
        cl_peak_dB,
    )


def measure_amp(dut_text, fast=False):
    """Power (bias current included), AC, closed-loop peaking and CMRR at tt, AC over PVT,
    and input-referred noise.

    Q1 maximises fu / P.
    Q2 minimises S_in_P = (v_n,rms^2 / (pi/2 * fu - AMP_F1)) * P, the band-averaged input-referred
    noise PSD times total power (invariant to fu and CL, proportional to PEF = NEF^2 * VDD).
    """
    ac_ctrl = _amp_ac_ctrl()
    ctrl = ac_ctrl + "\nnoise v(out) vin dec 40 1e4 1e10\nsetplot noise1\nwrdata nz.dat inoise_spectrum"
    amp_tb = _tb_sub(AMP_TB)
    amp_cm_tb = _tb_sub(AMP_CM_TB)
    decks = [Bench(amp_tb).deck(dut_text, ctrl), Bench(amp_cm_tb).deck(dut_text, AMP_CM_AC)]
    (log, out), (cm_log, cm_out) = pmap(decks, workers=2)
    P = printed(log, "pw")
    iin = printed(log, "iin")
    a0, fu, pm, cl_peak = amp_ac(out, log)
    cm = need(cm_out, "cm", cm_log)
    acm_dB = 20 * math.log10(max(float(cm["mag"][0]), 1e-30))
    cmrr_dB = a0 - acm_dB
    nz = need(out, "nz", log)
    f2 = math.pi / 2 * fu
    bw_n = f2 - AMP_F1
    v2 = band(nz["frequency"], nz["inoise_spectrum"] ** 2, AMP_F1, f2) if bw_n > 0 else NAN
    s_in_p = (v2 / bw_n) * P if (bw_n > 0 and np.isfinite(v2)) else NAN
    if fast:
        a0_min, fu_min, pm_min, cl_peak_max = NAN, NAN, NAN, NAN
    else:
        pvt = []
        for lg, o in pmap([Bench(amp_tb, temp=t).deck(dut_text, ac_ctrl, corner=c) for c, t in PVT]):
            try:
                pvt.append(amp_ac(o, lg))
            except RuntimeError:
                pvt.append((NAN, NAN, NAN, NAN))
        a0_min = worst(r[0] for r in pvt)
        fu_min = worst(r[1] for r in pvt)
        pm_min = worst(r[2] for r in pvt)
        cl_peak_max = worst((r[3] for r in pvt), max)
    return {
        "P_W": P,
        "abs_iin_A": iin,
        "A0_dB": a0,
        "Acm_dB": acm_dB,
        "CMRR_dB": cmrr_dB,
        "fu_Hz": fu,
        "PM_deg": pm,
        "cl_peaking_dB": cl_peak,
        "noise_band_Hz": [AMP_F1, f2],
        "vn_rms_V": math.sqrt(v2) if np.isfinite(v2) else NAN,
        "v2P_V2W": v2 * P if np.isfinite(v2) else NAN,
        "S_in_P_V2W_per_Hz": s_in_p,
        "fu_per_P_Hz_per_W": fu / P,
        "A0_min_pvt_dB": a0_min,
        "fu_min_pvt_Hz": fu_min,
        "PM_min_pvt_deg": pm_min,
        "cl_peaking_max_pvt_dB": cl_peak_max,
    }


# ---- Q1c, Q2c: clocked / dynamic amplifier (100 MHz SC x2) --------------------------------

AMP_CLK_TB = """* AMP_CLK testbench (fixed): %VDD% V, 100 MHz CLK through 50 Ohm, differential SC x2 stage (CS=200f, CF=100f, CL=200f), inputs and VCM through 50 Ohm
.lib %LIB% tt
.temp %TEMP%
.global vdd
.model SWMOD sw(vt=%VCM% vh=0.0 ron=20 roff=1g)
%DUT%
V1 vdd 0 %VDD%
VCLK ck 0 PULSE(0 %VDD% 5n 50p 50p 4.95n 10n)
RCK ck clk 50
VINP sp 0 %VINP%
RINP sp vinp 50
VINN sn 0 %VINN%
RINN sn vinn 50
VCM scm 0 %VCM%
RCM scm vcm 50
* Phase 1 (CLK low): sample VINN->CSP (to inp) and VINP->CSN (to inn), reset inp/inn/CF to VCM
S1P bs_p vinn vdd ck SWMOD
S1N bs_n vinp vdd ck SWMOD
S1IP inp vcm vdd ck SWMOD
S1IN inn vcm vdd ck SWMOD
S1FP bf_p vcm vdd ck SWMOD
S1FN bf_n vcm vdd ck SWMOD
* Phase 2 (CLK high): connect CS bottom plates to VCM, close negative feedback CF from OUTN->inp and OUTP->inn
S2P bs_p vcm ck 0 SWMOD
S2N bs_n vcm ck 0 SWMOD
S2FP bf_p outn ck 0 SWMOD
S2FN bf_n outp ck 0 SWMOD
CSP bs_p inp 200f
CSN bs_n inn 200f
CFP bf_p inp 100f
CFN bf_n inn 100f
CLP outp 0 200f
CLN outn 0 200f
X1 0 clk inp inn outp outn DUT
.control
%CONTROL%
.endc
.end
"""
F_CLK_AMP = 100e6
# Sign of the input in clock cycles 1..5 (it then stays). Cycles 2..5 are measured and hold a flip, a
# hold, a flip and a hold: a circuit that remembers the last cycle, or bets on a change, misses one of them.
DATA_SIGNS = (1, -1, -1, 1, 1)


def data_pwl(center: float, step: float, t_change: float, period: float, ramp: float = 50e-12) -> str:
    """PWL source `center + sign * step` following DATA_SIGNS, changing at t_change + k * period (k = 1..4)."""
    pts = [f"0 {center + DATA_SIGNS[0] * step:.10f}"]
    for k in range(1, len(DATA_SIGNS)):
        t = t_change + k * period
        pts.append(f"{t:.6e} {center + DATA_SIGNS[k - 1] * step:.10f}")
        pts.append(f"{t + ramp:.6e} {center + DATA_SIGNS[k] * step:.10f}")
    return "PWL(" + " ".join(pts) + ")"


AMP_CLK_GAIN = 2.0
AMP_CLK_TOL = 0.02  # +-2 % settling accuracy against fixed ideal target G * dv
AMP_CLK_CYCLES = (10.0e-9, 20.0e-9, 30.0e-9, 40.0e-9)  # 4 steady-state cycles (cycles 2..5)


def amp_clk_bench(dv, temp=27.0, data=False):
    """Differential input dv: constant, or with the sign of DATA_SIGNS changing 0.1 ns into each sample phase."""
    p = active_pdk()
    if data:
        vp, vn = (data_pwl(p.vcm, s * dv / 2, 0.1e-9, 1 / F_CLK_AMP) for s in (1, -1))
    else:
        vp, vn = f"{p.vcm + dv / 2:.10f}", f"{p.vcm - dv / 2:.10f}"
    return Bench(_tb_sub(AMP_CLK_TB, VINP=vp, VINN=vn), temp=temp)


def amp_clk_settling(dut_text, dvs=None, pvt=(("tt", 27),)):
    """Per PVT point, 4 consecutive 100 MHz cycles (10 ns..50 ns) at dual amplitudes, with an input whose
    sign flips or holds from cycle to cycle (DATA_SIGNS): worst settling time to +-2 % of the fixed target
    2*dv of that cycle, worst single-cycle total energy (all 5 external sources metered), worst settling
    error at end of amplify phase, and worst output common-mode error."""
    p = active_pdk()
    if dvs is None:
        dvs = p.amp_clk_dvs
    ctrl = "tran 5p 50n 0 10p\nwrdata m.dat v(outp) v(outn) v(ck) i(v1) i(vclk) i(vinp) i(vinn) i(vcm) v(sp) v(sn)"
    res = pmap([amp_clk_bench(dv, t, data=True).deck(dut_text, ctrl, corner=c) for c, t in pvt for dv in dvs])
    rows = []
    ndv = len(dvs)
    for i, (c, t) in enumerate(pvt):
        per = []
        for k, dv in enumerate(dvs):
            log, out = res[ndv * i + k]
            if "m" not in out:
                per.append({"T_settle_s": NAN, "E_J": NAN, "err_rel": NAN, "cm_err_V": NAN, "settled": False})
                continue
            m = out["m"]
            tt = m["time"]
            vd = m["v(outp)"] - m["v(outn)"]
            vcm_out = 0.5 * (m["v(outp)"] + m["v(outn)"])
            tol_v = AMP_CLK_TOL * abs(AMP_CLK_GAIN * dv)
            t_sets, cyc_e, errs, cms, ok_all = [], [], [], [], True
            for tc, sign in zip(AMP_CLK_CYCLES, DATA_SIGNS[1:]):
                v_target = AMP_CLK_GAIN * dv * sign
                tr = tc + 5.025e-9
                t_samp = tc + 9.95e-9
                t1 = tc + 10.0e-9
                sel = (tt >= tr) & (tt <= t_samp)
                ts, vds = tt[sel], vd[sel]
                err_end = abs(at(tt, vd, t_samp) - v_target) / abs(v_target)
                errs.append(err_end)
                cms.append(abs(at(tt, vcm_out, t_samp) - p.vcm))
                outside = np.where(np.abs(vds - v_target) > tol_v)[0]
                if err_end > AMP_CLK_TOL or len(ts) == 0:
                    ok_all = False
                    t_sets.append(NAN)
                elif len(outside) == 0:
                    t_sets.append(0.0)
                else:
                    last_out = int(outside[-1])
                    if last_out >= len(ts) - 1:
                        ok_all = False
                        t_sets.append(NAN)
                    else:
                        t_sets.append(float(ts[last_out + 1] - tr))
                cyc_e.append(
                    p.vdd * integral(tt, -m["i(v1)"], tc, t1)
                    + integral(tt, -m["v(ck)"] * m["i(vclk)"], tc, t1)
                    + integral(tt, -m["v(sp)"] * m["i(vinp)"], tc, t1)
                    + integral(tt, -m["v(sn)"] * m["i(vinn)"], tc, t1)
                    + p.vcm * integral(tt, -m["i(vcm)"], tc, t1)
                )
            per.append(
                {
                    "T_settle_s": worst(t_sets, max),
                    "E_J": worst(cyc_e, max),
                    "err_rel": worst(errs, max),
                    "cm_err_V": worst(cms, max),
                    "settled": ok_all,
                }
            )
        rows.append(
            {
                "corner": c,
                "temp": t,
                "T_settle_s": worst((x["T_settle_s"] for x in per), max),
                "E_J": worst((x["E_J"] for x in per), max),
                "err_rel": worst((x["err_rel"] for x in per), max),
                "cm_err_V": worst((x["cm_err_V"] for x in per), max),
                "settled": all(x["settled"] for x in per),
            }
        )
    return rows


def amp_clk_noise(dut_text, ntau=72, delta=1e-3, q=5e-18):
    """Input-referred sampled noise at the end of cycle 2's amplify phase (t_samp = 19.95 ns):
    white noise of one cycle plus flicker noise integrated from F_LO (10 kHz) to f_clk/2 (50 MHz)."""
    dut = Dut(dut_text)
    tr, t_samp = 15.025e-9, 19.95e-9
    pre = TIGHT + "\n"
    tran = pre + "tran 5p 20.1n 0 10p"
    ctl = tran + "\nwrdata m.dat v(outp) v(outn)"
    res = pmap([amp_clk_bench(s * delta).deck(dut_text, ctl) for s in (1, -1)])
    vd_end = []
    for log, out in res:
        m = need(out, "m", log)
        vd_end.append(at(m["time"], m["v(outp)"] - m["v(outn)"], t_samp))
    gain = (vd_end[0] - vd_end[1]) / (2 * delta)
    if not (np.isfinite(gain) and abs(gain) > 0.5):
        raise RuntimeError(f"clocked amplifier closed-loop gain too small at sample time: {gain}")
    n_pre = max(16, ntau // 4)
    n_eval = ntau - n_pre
    taus = np.concatenate(
        [
            np.linspace(tr - 0.50e-9, tr, n_pre, endpoint=False),
            np.linspace(tr, t_samp - 5e-12, n_eval),
        ]
    )

    def y(o):
        m = o["m"]
        return at(m["time"], m["v(outp)"] - m["v(outn)"], t_samp)

    r = lptv(amp_clk_bench(0.0), dut, tran, taus, ctl, y, q=q)
    beta = np.array([trapz(r["h"][j] * np.sqrt(r["K"][j]), taus) for j in range(len(r["devices"]))])
    fl = beta**2 * math.log(F_CLK_AMP / 2 / F_LO)
    white, flick = r["var"] / gain**2, float(fl.sum()) / gain**2
    tot = white + flick
    share = {n: float((c + f) / gain**2 / tot) for n, c, f in zip(r["devices"], r["contrib"], fl)}
    return {
        "gain_cl": float(gain),
        "vn_in_rms_V": math.sqrt(tot),
        "vn_white_V": math.sqrt(white),
        "vn_flicker_V": math.sqrt(flick),
        "share": share,
    }


def measure_amp_clk(dut_text, fast=False):
    tt = amp_clk_settling(dut_text)[0]
    r = {
        "T_settle_s": tt["T_settle_s"],
        "E_J": tt["E_J"],
        "TsE_sJ": tt["T_settle_s"] * tt["E_J"],
        "err_rel": tt["err_rel"],
        "cm_err_V": tt["cm_err_V"],
        "settled": tt["settled"],
    }
    if fast:
        r.update(settled_pvt=None, err_max_pvt=NAN, cm_err_max_pvt_V=NAN, vn_in_rms_V=NAN, v2E_V2J=NAN)
        return r
    pvt = amp_clk_settling(dut_text, pvt=PVT)
    r.update(
        settled_pvt=all(x["settled"] for x in pvt),
        err_max_pvt=worst((x["err_rel"] for x in pvt), max),
        cm_err_max_pvt_V=worst((x["cm_err_V"] for x in pvt), max),
        T_settle_max_pvt_s=worst((x["T_settle_s"] for x in pvt), max),
    )
    r.update(amp_clk_noise(dut_text))
    r["v2E_V2J"] = r["vn_in_rms_V"] ** 2 * r["E_J"]
    return r


# ---- Q3, Q4: comparator --------------------------------------------------------------------

COMP_TB = """* COMP testbench (fixed): %VDD% V, 500 MHz clock through 50 Ohm, inputs %VCM% V +- dv/2 through 1 kOhm, 5 fF on each output
.lib %LIB% tt
.temp %TEMP%
.global vdd
%DUT%
V1 vdd 0 %VDD%
VCLK ck 0 PULSE(0 %VDD% 1n 20p 20p 0.98n 2n)
RCK ck clk 50
VINP sp 0 %VINP%
RINP sp inp 1k
VINN sn 0 %VINN%
RINN sn inn 1k
CP outp 0 5f
CN outn 0 5f
X1 0 clk inp inn outp outn DUT
.control
%CONTROL%
.endc
.end
"""
F_CLK = 500e6
COMP_CYCLES = (3.0e-9, 5.0e-9, 7.0e-9, 9.0e-9)  # 4 consecutive steady-state cycles (cycles 2..5)


def comp_bench(dv, temp=27.0, step_t=None, data=False):
    """Differential input dv: constant, stepped from 0 to dv at step_t, or with the sign of DATA_SIGNS
    changing 0.1 ns into each reset phase."""
    p = active_pdk()
    if data:
        vp, vn = (data_pwl(p.vcm, s * dv / 2, 0.12e-9, 1 / F_CLK) for s in (1, -1))
    elif step_t is None:
        vp, vn = f"{p.vcm + dv / 2:.10f}", f"{p.vcm - dv / 2:.10f}"
    else:
        vp = f"PWL(0 {p.vcm:g} {step_t:.6e} {p.vcm:g} {step_t + 0.1e-9:.6e} {p.vcm + dv / 2:.10f})"
        vn = f"PWL(0 {p.vcm:g} {step_t:.6e} {p.vcm:g} {step_t + 0.1e-9:.6e} {p.vcm - dv / 2:.10f})"
    return Bench(_tb_sub(COMP_TB, VINP=vp, VINN=vn), temp=temp)


def comp_timing(dut_text, dv=1e-3, pvt=(("tt", 27),)):
    """Per PVT point, 4 consecutive clock cycles (cycles 2..5, 3 ns..11 ns) at +-dv, the sign flipping or
    holding from cycle to cycle (DATA_SIGNS) so that a decision must not depend on the last one:
    worst-cycle delay (clock 50 % to |OUTP-OUTN| = VDD/2), worst single-cycle total energy per
    conversion (VDD + exact VCLK power + VINP + VINN), worst reset level, and worst input kickback."""
    p = active_pdk()
    ctrl = "tran 1p 11n 0 2p\nwrdata m.dat v(outp) v(outn) v(inp) v(inn) v(ck) i(v1) i(vclk) i(vinp) i(vinn) v(sp) v(sn)"
    res = pmap([comp_bench(s * dv, t, data=True).deck(dut_text, ctrl, corner=c) for c, t in pvt for s in (1, -1)])
    rows = []
    t_start, t_end = COMP_CYCLES[0], COMP_CYCLES[-1] + 2.0e-9
    for i, (c, t) in enumerate(pvt):
        per = []
        for k, sgn in enumerate((1, -1)):
            log, out = res[2 * i + k]
            if "m" not in out:
                per.append({"delay_s": NAN, "E_J": NAN, "reset_V": NAN, "kick_V": NAN, "resolved": False})
                continue
            m = out["m"]
            tt, vd = m["time"], m["v(outp)"] - m["v(outn)"]
            delays, resets, cyc_e, ok_all = [], [], [], True
            for tc, sign in zip(COMP_CYCLES, DATA_SIGNS[1:]):
                tr = tc + 0.01e-9
                t1 = tc + 2.0e-9
                tdec = first_cross_after(tt, sgn * sign * vd, p.vdd / 2, tr)
                delays.append(tdec - tr)
                resets.append(abs(at(tt, vd, tc + 1.99e-9)))
                if not (np.isfinite(tdec) and tdec < tc + 1.01e-9):
                    ok_all = False
                cyc_e.append(
                    p.vdd * integral(tt, -m["i(v1)"], tc, t1)
                    + integral(tt, -m["v(ck)"] * m["i(vclk)"], tc, t1)
                    + integral(tt, -m["v(sp)"] * m["i(vinp)"], tc, t1)
                    + integral(tt, -m["v(sn)"] * m["i(vinn)"], tc, t1)
                )
            w = (tt >= t_start) & (tt <= t_end)
            kick = max(
                np.abs(m["v(inp)"][w] - m["v(sp)"][w]).max(),
                np.abs(m["v(inn)"][w] - m["v(sn)"][w]).max(),
            )
            per.append(
                {
                    "delay_s": worst(delays, max),
                    "E_J": worst(cyc_e, max),
                    "reset_V": worst(resets, max),
                    "kick_V": float(kick),
                    "resolved": ok_all,
                }
            )
        rows.append(
            {
                "corner": c,
                "temp": t,
                "delay_s": worst((x["delay_s"] for x in per), max),
                "E_J": float(np.mean([x["E_J"] for x in per])),
                "reset_V": worst((x["reset_V"] for x in per), max),
                "kick_V": worst((x["kick_V"] for x in per), max),
                "resolved": all(x["resolved"] for x in per),
            }
        )
    return rows


def comp_offset(dut_text, n=100, span=0.3, steps=14):
    """Input offset of n mismatch Monte Carlo samples, by bisection on the second decision."""
    ctrl = "tran 2p 3.95n 0 5p\nwrdata m.dat v(outp) v(outn)"
    lo, hi = np.full(n, -span), np.full(n, span)
    for _ in range(steps):
        mid = (lo + hi) / 2
        res = pmap([comp_bench(x).deck(dut_text, ctrl, corner=("mm", k + 1)) for k, x in enumerate(mid)])
        for k, (log, out) in enumerate(res):
            m = need(out, "m", log)
            if at(m["time"], m["v(outp)"] - m["v(outn)"], 3.9e-9) > 0:
                hi[k] = mid[k]  # decided high: the trip point is below mid
            else:
                lo[k] = mid[k]
    vos = (lo + hi) / 2
    s = float(vos.std(ddof=1))
    return {
        "offset_mean_V": float(vos.mean()),
        "offset_sigma_V": s,
        "offset_3sigma_V": abs(float(vos.mean())) + 3 * s,
        "offset_samples": n,
    }


def comp_noise(dut_text, ntau=72, delta=10e-6, ytarget=5e-3, q=2e-19):
    """Input-referred noise at the trip point (dv = 0) on the second clock edge (3.01 ns):
    white noise of one decision plus flicker noise from F_LO to F_CLK/2."""
    dut = Dut(dut_text)
    tr = 3.01e-9
    pre = TIGHT + "\n"
    ctrl = pre + "tran 0.2p 3.8n 0 1p\nwrdata m.dat v(outp) v(outn)"
    res = pmap([comp_bench(s * delta, step_t=2.5e-9).deck(dut_text, ctrl) for s in (1, -1)])
    tg = np.linspace(tr, 3.8e-9, 8001)
    vd = []
    for log, out in res:
        m = need(out, "m", log)
        vd.append(np.interp(tg, m["time"], m["v(outp)"] - m["v(outn)"]))
    diff = vd[0] - vd[1]
    G = diff / (2 * delta)
    idx = np.where(diff >= 2 * ytarget)[0]
    if len(idx) == 0:
        raise RuntimeError("comparator did not regenerate in the second cycle")
    td = float(tg[idx[0]])
    gain = float(G[idx[0]])
    n_pre = max(16, ntau // 3)
    n_eval = ntau - n_pre
    taus = np.concatenate(
        [
            np.linspace(tr - 0.50e-9, tr - 0.10e-9, n_pre, endpoint=False),
            np.linspace(tr - 0.10e-9, td - 3e-12, n_eval),
        ]
    )
    tran = pre + f"tran 0.2p {td + 20e-12:.6e} 0 1p"
    ctl = tran + "\nwrdata m.dat v(outp) v(outn)"

    def y(o):
        m = o["m"]
        return at(m["time"], m["v(outp)"] - m["v(outn)"], td)

    r = lptv(comp_bench(0.0), dut, tran, taus, ctl, y, q=q)
    beta = np.array([trapz(r["h"][j] * np.sqrt(r["K"][j]), taus) for j in range(len(r["devices"]))])
    fl = beta**2 * math.log(F_CLK / 2 / F_LO)
    white, flick = r["var"] / gain**2, float(fl.sum()) / gain**2
    tot = white + flick
    share = {n: float((c + f) / gain**2 / tot) for n, c, f in zip(r["devices"], r["contrib"], fl)}
    return {
        "vn_in_rms_V": math.sqrt(tot),
        "vn_white_V": math.sqrt(white),
        "vn_flicker_V": math.sqrt(flick),
        "t_decision_s": td - tr,
        "gain_at_td": gain,
        "share": share,
    }


def measure_comp(dut_text, fast=False):
    tt = comp_timing(dut_text)[0]
    r = {
        "delay_s": tt["delay_s"],
        "E_J": tt["E_J"],
        "TdE_sJ": tt["delay_s"] * tt["E_J"],
        "resolved": tt["resolved"],
        "reset_V": tt["reset_V"],
        "kick_V": tt["kick_V"],
    }
    if fast:
        r.update(
            resolved_pvt=None,
            reset_max_pvt_V=NAN,
            delay_max_pvt_s=NAN,
            offset_3sigma_V=NAN,
            vn_in_rms_V=NAN,
            v2E_V2J=NAN,
        )
        return r
    pvt = comp_timing(dut_text, pvt=PVT)
    r.update(
        resolved_pvt=all(x["resolved"] for x in pvt),
        reset_max_pvt_V=worst((x["reset_V"] for x in pvt), max),
        delay_max_pvt_s=worst((x["delay_s"] for x in pvt), max),
    )
    r.update(comp_offset(dut_text))
    r.update(comp_noise(dut_text))
    r["v2E_V2J"] = r["vn_in_rms_V"] ** 2 * r["E_J"]
    return r


# ---- Q5: phase detector --------------------------------------------------------------------

PD_TB = """* PD testbench (fixed): %VDD% V, 50 MHz REF through 50 Ohm, VCO = %VCM% V + %VCO_AMP% V sin at 50 MHz (phase %PHASE% deg) through 1 kOhm, OUT held at %VCM% V through 50 Ohm, 10 uA drawn from IB
.lib %LIB% tt
.temp %TEMP%
.global vdd
%DUT%
V1 vdd 0 %VDD%
VREF rs 0 PULSE(0 %VDD% 0 50p 50p 9.95n 20n)
RREF rs ref 50
VVCO vs 0 SIN(%VCM% %VCO_AMP% 50MEG 0 0 %PHASE%)
RVCO vs vco 1k
VOUT vo 0 %VCM%
ROUT vo out 50
IB ib 0 10u
X1 0 ref vco out ib DUT
.control
%CONTROL%
.endc
.end
"""
T_REF = 20e-9
PD_TRAN = "tran 2p 80n 0 20p"
PD_W = (60e-9, 80e-9)  # the reference cycle that is measured


def pd_bench(phase, temp=27.0):
    return Bench(_tb_sub(PD_TB, PHASE=f"{phase:.8f}"), temp=temp)


def pd_runs(dut_text, cases):
    """For (VCO phase, corner, temp) cases: net charge into OUT over one reference cycle, power drawn
    from V1, REF and the VCO source, and kickback |v(VCO) - source|."""
    p = active_pdk()
    ctrl = PD_TRAN + "\nwrdata m.dat i(vout) i(v1) i(vref) i(vvco) v(rs) v(vs) v(vco)"
    res = pmap([pd_bench(ph, t).deck(dut_text, ctrl, corner=c) for ph, c, t in cases])
    q, P, kick = [], [], []
    a, b = PD_W
    for log, out in res:
        if "m" not in out:
            q.append(NAN)
            P.append(NAN)
            kick.append(NAN)
            continue
        m = out["m"]
        t = m["time"]
        q.append(integral(t, m["i(vout)"], a, b))
        e = (
            p.vdd * integral(t, -m["i(v1)"], a, b)
            + integral(t, -m["v(rs)"] * m["i(vref)"], a, b)
            + integral(t, -m["v(vs)"] * m["i(vvco)"], a, b)
        )
        P.append(e / T_REF)
        w = (t >= a) & (t <= b)
        kick.append(float(np.abs(m["v(vco)"][w] - m["v(vs)"][w]).max()))
    return np.array(q), np.array(P), np.array(kick)


def pd_charge(dut_text, phases):
    return pd_runs(dut_text, [(p, "tt", 27) for p in phases])


def pd_lock(dut_text):
    """VCO phase (deg) where the net charge per cycle is zero, with the steepest slope."""
    ph = np.arange(0.0, 360.0, 10.0)
    q, _, _ = pd_charge(dut_text, ph)
    brackets = [
        (ph[i], ph[(i + 1) % len(ph)] + (360 if i == len(ph) - 1 else 0), q[i], q[(i + 1) % len(ph)])
        for i in range(len(ph))
        if np.sign(q[i]) != np.sign(q[(i + 1) % len(ph)])
    ]
    if not brackets:
        raise RuntimeError("phase detector output never changes sign: no lock point")
    a = np.array([b[0] for b in brackets])
    b_ = np.array([b[1] for b in brackets])
    qa = np.array([b[2] for b in brackets])
    qb = np.array([b[3] for b in brackets])
    for _ in range(8):  # regula falsi on all brackets at once
        c = a - qa * (b_ - a) / (qb - qa)
        qc, _, _ = pd_charge(dut_text, c)
        left = np.sign(qc) == np.sign(qa)
        a, qa = np.where(left, c, a), np.where(left, qc, qa)
        b_, qb = np.where(left, b_, c), np.where(left, qb, qc)
    c = a - qa * (b_ - a) / (qb - qa)
    slope = np.abs((qb - qa) / (b_ - a))
    k = int(np.argmax(slope))
    return float(c[k] % 360)


def pd_pvt(dut_text):
    """Lock and gain over PVT from a 10-degree phase sweep."""
    ph = np.arange(0.0, 360.0, 10.0)
    q, _, _ = pd_runs(dut_text, [(p, c, t) for c, t in PVT for p in ph])
    dt = 10 / 360 * T_REF
    ks = []
    for row in q.reshape(len(PVT), len(ph)):
        nxt = np.roll(row, -1)
        s = [abs(nxt[i] - row[i]) / dt for i in range(len(row)) if np.sign(row[i]) != np.sign(nxt[i])]
        ks.append(max(s) if s and np.all(np.isfinite(row)) else 0.0)
    return {"lock_pvt": all(k > 0 for k in ks), "absK_min_pvt_A": float(min(ks))}


def _pd_taus(t0):
    """Topology-agnostic injection grid over one reference period."""
    base = np.linspace(t0, t0 + T_REF - 5e-12, 80)
    rise = np.linspace(t0 - 0.3e-9, t0 + 0.3e-9, 13)
    fall = np.linspace(t0 + 9.7e-9, t0 + 10.3e-9, 13)
    return np.unique(np.round(np.concatenate([base, rise, fall]), 15))


def measure_pd(dut_text, dphi=0.18, fast=False):
    """Measure phase detector lock point, 5-point local linearity, LPTV timing noise, and PVT."""
    dut = Dut(dut_text)
    phi = pd_lock(dut_text)
    pts = [phi - dphi, phi - dphi / 2, phi, phi + dphi / 2, phi + dphi]
    q, P, kick = pd_charge(dut_text, pts)
    dt = dphi / 360 * T_REF
    K = (q[4] - q[0]) / (2 * dt)  # C per s of timing error over +-dphi
    K_half = (q[3] - q[1]) / dt
    K_left = (q[2] - q[1]) / (dt / 2)
    K_right = (q[3] - q[2]) / (dt / 2)
    denom = max(abs(float(K)), 1e-30)
    linearity_err = max(abs(K_half - K), abs(K_left - K), abs(K_right - K)) / denom
    lock_err = abs(float(q[2])) / max(abs(float(q[4] - q[0])) / 2, 1e-30)
    out = {
        "lock_phase_deg": phi,
        "q_residual_C": float(q[2]),
        "lock_err": float(lock_err),
        "K_C_per_s": float(K),
        "absK_A": abs(float(K)),
        "linearity_err": float(linearity_err),
        "P_W": float(P[2]),
        "kick_V": float(kick[2]),
    }
    if fast:
        out.update(t_rms_s=NAN, t2P_s2W=NAN, FoM_dB=NAN, lock_pvt=None, absK_min_pvt_A=NAN)
        return out
    t0 = PD_W[0]
    taus = _pd_taus(t0)
    ctl = PD_TRAN + "\nwrdata m.dat i(vout)"
    r = lptv(
        pd_bench(phi),
        dut,
        PD_TRAN,
        taus,
        ctl,
        lambda o: integral(o["m"]["time"], o["m"]["i(vout)"], *PD_W),
        q=1e-17,
    )
    w = (taus >= t0) & (taus < t0 + T_REF)
    beta = np.array([trapz(r["h"][j][w] * np.sqrt(r["K"][j][w]), taus[w]) for j in range(len(r["devices"]))])
    fl = beta**2 * math.log(1 / T_REF / 2 / F_LO)
    var = r["var"] + float(fl.sum())
    st2 = var / K**2
    share = {n: float((c + f) / var) for n, c, f in zip(r["devices"], r["contrib"], fl)}
    out.update(
        t_white_rms_s=math.sqrt(r["var"]) / abs(K),
        t_flicker_rms_s=math.sqrt(fl.sum()) / abs(K),
        t_rms_s=math.sqrt(st2),
        t2P_s2W=st2 * P[2],
        FoM_dB=10 * math.log10(st2 * P[2] / 1e-3),
        share=share,
    )
    out.update(pd_pvt(dut_text))
    return out


# ---- Q6, Q7: VCO ---------------------------------------------------------------------------

VCO_TB = """* VCO testbench (fixed): %VDD% V, VCTRL = %VCTRL% V through 50 Ohm, 10 fF on OUT
.lib %LIB% tt
.temp %TEMP%
.global vdd
%DUT%
V1 vdd 0 %VDD%
VCTRL vc 0 %VCTRL%
RVC vc vctrl 50
CL out 0 10f
X1 0 vctrl out DUT
.control
%CONTROL%
.endc
.end
"""
F_Q, Q_L = 2.1e9, 10.0  # every inductor in a VCO DUT gets quality factor Q_L at F_Q
VCO_FLICKER_CORNERS = ("tt", "sf", "fs")  # symmetry-skew corners that break single-corner ISF zero-crossings


def vco_bench(vc, temp=27.0):
    return Bench(_tb_sub(VCO_TB, VCTRL=f"{vc:g}"), temp=temp)


def wave(t, v, t_from):
    """Mid level, rising mid-level crossings after t_from, and peak-to-peak swing."""
    sel = t > t_from
    if sel.sum() < 10:
        return NAN, np.array([]), 0.0
    hi, lo = float(v[sel].max()), float(v[sel].min())
    lev = (hi + lo) / 2
    return lev, crossings(t, v, lev, True, t_from), hi - lo


def vco_runs(dut_text, cases, tstop=40e-9):
    """Frequency, power, swing and mid level for (vctrl, corner, temp) cases, started from rest."""
    p = active_pdk()
    ctrl = f"tran 1p {tstop:.4e} 0 2p uic\nwrdata m.dat v(out) i(v1) i(vctrl)"
    rows = []
    res = pmap([vco_bench(vc, t).deck(dut_text, ctrl, corner=c) for vc, c, t in cases])
    for (vc, c, t), (log, out) in zip(cases, res):
        row = {"vctrl": vc, "corner": c, "temp": t, "f_Hz": NAN, "P_W": NAN, "swing_V": 0.0, "level_V": NAN}
        if "m" in out:
            m = out["m"]
            tt, v = m["time"], m["v(out)"]
            lev, cr, sw = wave(tt, v, tstop / 2)
            row["swing_V"] = sw
            if len(cr) >= 4 and sw > 0.1:
                a, b = cr[0], cr[-1]
                row.update(
                    f_Hz=(len(cr) - 1) / (b - a),
                    level_V=lev,
                    P_W=(p.vdd * integral(tt, -m["i(v1)"], a, b) + vc * integral(tt, -m["i(vctrl)"], a, b)) / (b - a),
                )
        rows.append(row)
    return rows


def _vco_lptv_corner(dut_q, vc=None, corner="tt", ntau=60, settle=30e-9):
    """Run LPTV white + flicker phase-noise extraction at a single process corner (27 C)."""
    if vc is None:
        vc = active_pdk().vco_vctrl_nom
    nom = vco_runs(dut_q, [(vc, corner, 27)])[0]
    if not np.isfinite(nom["f_Hz"]):
        raise RuntimeError(f"no oscillation at VCTRL = {vc} V, corner = {corner}")
    f0, lev, P = nom["f_Hz"], nom["level_V"], nom["P_W"]
    T = 1 / f0
    bench = vco_bench(vc)
    log, out = run(
        bench.deck(dut_q, f"tran 1p {settle + 3 * T:.6e} 0 {T / 400:.4e} uic\nwrdata m.dat v(out)", corner=corner)
    )
    m = need(out, "m", log)
    t0 = first_cross_after(m["time"], m["v(out)"], lev, settle)
    taus = t0 + (np.arange(ntau) + 0.5) * T / ntau
    tran = f"{TIGHT}\ntran 1p {t0 + 13 * T:.6e} 0 {T / 400:.4e} uic"

    def tshift(o):
        c = crossings(o["m"]["time"], o["m"]["v(out)"], lev, True, t0 + 4.5 * T)
        return float(np.mean(c[:7]))

    r = lptv(bench, Dut(dut_q), tran, taus, tran + "\nwrdata m.dat v(out)", tshift, q=2e-15, flo=1e4, corner=corner)
    c = r["var"]
    alpha = np.mean(r["h"] * np.sqrt(r["K"]), axis=1)
    a2 = float(np.sum(alpha**2))
    lw = c * f0**3 / 1e12
    lf = max(f0**2 * a2 / (2 * 1e6**3), 1e-300)
    norm = -20 * math.log10(f0 / 1e6) + 10 * math.log10(P / 1e-3)
    return {
        "f0_Hz": f0,
        "P_W": P,
        "swing_V": nom["swing_V"],
        "c_s2_per_cycle": c,
        "L_1MHz_dBc": 10 * math.log10(lw + lf),
        "L_white_1MHz_dBc": 10 * math.log10(lw),
        "L_flicker_1MHz_dBc": 10 * math.log10(lf),
        "FoM_dB": 10 * math.log10(lw + lf) + norm,
        "FoM_white_dB": 10 * math.log10(lw) + norm,
        "FoM_flicker_dB": 10 * math.log10(lf) + norm,
        "corner_1f3_Hz": a2 / (2 * c * f0),
        "share_white": {n: float(x / c) for n, x in zip(r["devices"], r["contrib"])},
        "share_flicker": {n: float(x**2 / max(a2, 1e-300)) for n, x in zip(r["devices"], alpha)},
    }


def vco_setup(dut_text, vc=None, ntau=60, settle=30e-9):
    """Helper retained for validate.py flicker check at tt."""
    p = active_pdk()
    if vc is None:
        vc = p.vco_vctrl_nom
    dut_q = fixed_q(dut_text, F_Q, Q_L)
    rows = vco_runs(dut_q, [(v, "tt", 27) for v in p.vco_vctrl_sweep])
    nom = next(r for r in rows if r["vctrl"] == vc)
    if not np.isfinite(nom["f_Hz"]):
        raise RuntimeError(f"no oscillation at VCTRL = {vc} V")
    f0, lev = nom["f_Hz"], nom["level_V"]
    T = 1 / f0
    bench = vco_bench(vc)
    log, out = run(bench.deck(dut_q, f"tran 1p {settle + 3 * T:.6e} 0 {T / 400:.4e} uic\nwrdata m.dat v(out)"))
    m = need(out, "m", log)
    t0 = first_cross_after(m["time"], m["v(out)"], lev, settle)
    taus = t0 + (np.arange(ntau) + 0.5) * T / ntau
    tran = f"{TIGHT}\ntran 1p {t0 + 13 * T:.6e} 0 {T / 400:.4e} uic"

    def tshift(o):
        c = crossings(o["m"]["time"], o["m"]["v(out)"], lev, True, t0 + 4.5 * T)
        return float(np.mean(c[:7]))

    return {
        "dut_text": dut_q,
        "dut": Dut(dut_q),
        "bench": bench,
        "rows": rows,
        "nom": nom,
        "f0": f0,
        "T": T,
        "level": lev,
        "t0": t0,
        "taus": taus,
        "tran": tran,
        "ctl": tran + "\nwrdata m.dat v(out)",
        "measure": tshift,
    }


def measure_vco(dut_text, vc=None, fast=False, flicker_corners=False):
    """Measure VCO tuning, PVT start-up, and LPTV phase noise."""
    p = active_pdk()
    if vc is None:
        vc = p.vco_vctrl_nom
    dut_q = fixed_q(dut_text, F_Q, Q_L)
    rows = vco_runs(dut_q, [(v, "tt", 27) for v in p.vco_vctrl_sweep])
    nom = next(r for r in rows if r["vctrl"] == vc)
    f0 = nom["f_Hz"]
    fs = [x["f_Hz"] for x in rows]
    ok = all(np.isfinite(fs))
    out = {
        "f0_Hz": f0,
        "P_W": nom["P_W"],
        "swing_V": nom["swing_V"],
        "tuning_Hz": {f"{x['vctrl']:g}V": x["f_Hz"] for x in rows},
        "tuning_span": (max(fs) - min(fs)) / f0 if ok else NAN,
        "monotonic": bool(ok and (fs[0] < fs[1] < fs[2] or fs[0] > fs[1] > fs[2])),
    }
    if fast:
        out.update(FoM_dB=NAN, FoM_white_dB=NAN, FoM_flicker_dB=NAN, FoM_flicker_worst_dB=NAN, corner_1f3_Hz=NAN, osc_pvt=None)
        return out

    tt_res = _vco_lptv_corner(dut_q, vc=vc, corner="tt")
    out.update(tt_res)

    if flicker_corners:
        by_corner = {"tt": tt_res["FoM_flicker_dB"]}
        for cc in VCO_FLICKER_CORNERS:
            if cc == "tt":
                continue
            try:
                by_corner[cc] = _vco_lptv_corner(dut_q, vc=vc, corner=cc)["FoM_flicker_dB"]
            except RuntimeError:
                by_corner[cc] = NAN
        out["FoM_flicker_by_corner_dB"] = by_corner
        out["FoM_flicker_worst_dB"] = worst(by_corner.values(), max)
    else:
        out["FoM_flicker_worst_dB"] = tt_res["FoM_flicker_dB"]

    pvt = vco_runs(dut_q, [(vc, cc, t) for cc, t in PVT])
    out["osc_pvt"] = all(np.isfinite(x["f_Hz"]) for x in pvt)
    out["f_min_pvt_Hz"] = worst(x["f_Hz"] for x in pvt)
    out["f_max_pvt_Hz"] = worst((x["f_Hz"] for x in pvt), max)
    return out


def measure_vco_flicker(dut_text, vc=None, fast=False):
    return measure_vco(dut_text, vc=vc, fast=fast, flicker_corners=True)


# ---- Q8: on-chip oscillator over temperature ----------------------------------------------

OSC_TB = """* OSC testbench (fixed): supply %VDD% V, 50 fF on OUT
.lib %LIB% tt
.temp %TEMP%
.global vdd
%DUT%
V1 vdd 0 %VDD%
CL out 0 50f
X1 0 out DUT
.control
%CONTROL%
.endc
.end
"""
OSC_TEMPS = (-40, -25, -10, 5, 20, 27, 35, 50, 65, 80, 95, 110, 125)


def measure_osc(dut_text, tstop=20e-6, fast=False):
    """Frequency at 13 temperatures across all 5 process corners (65 points at nominal VDD) plus
    +-10 % supply at tt 27 C.

    Q8 minimises `TC_worst_corners_ppm_per_C`, the worst temperature drift over -40..125 C across
    (tt, ss, ff, sf, fs), preventing fragile polynomial curve-fitting to the single tt corner.
    """
    p = active_pdk()
    v_nom = p.vdd
    v_lo = round(0.9 * v_nom, 6)
    v_hi = round(1.1 * v_nom, 6)
    temps = (-40, 27, 125) if fast else OSC_TEMPS
    corners = ("tt",) if fast else CORNERS
    cases = [(c, tc, v_nom) for c in corners for tc in temps] + [("tt", 27, v_lo), ("tt", 27, v_hi)]
    ctrl = f"{TIGHT}\ntran 0.1n {tstop:.4e} 0 0.2n uic\nwrdata m.dat v(out) i(v1)"
    decks = [Bench(OSC_TB.replace("%VDD%", f"{v:g}"), temp=tc).deck(dut_text, ctrl, corner=c) for c, tc, v in cases]
    rows = {}
    for (c, tc, v), (log, out) in zip(cases, pmap(decks)):
        row = {"f_Hz": NAN, "P_W": NAN, "swing_V": 0.0}
        if "m" in out:
            m = out["m"]
            t, x = m["time"], m["v(out)"]
            _, cr, sw = wave(t, x, tstop / 3)
            row["swing_V"] = sw
            if len(cr) > 3 and sw > 0.1:
                a, b = cr[0], cr[-1]
                row.update(f_Hz=(len(cr) - 1) / (b - a), P_W=v * integral(t, -m["i(v1)"], a, b) / (b - a))
        rows[(c, tc, v)] = row

    f27 = rows[("tt", 27, v_nom)]["f_Hz"]
    ft_tt = [rows[("tt", tc, v_nom)]["f_Hz"] for tc in temps]
    tc_by_corner = {}
    for c in corners:
        fc = [rows[(c, tc, v_nom)]["f_Hz"] for tc in temps]
        fc27 = rows[(c, 27, v_nom)]["f_Hz"]
        tc_by_corner[c] = (worst(fc, max) - worst(fc, min)) / fc27 / 165 * 1e6 if np.isfinite(fc27) else NAN
    return {
        "f27_Hz": f27,
        "f_vs_T_Hz": {f"{tc}": f for tc, f in zip(temps, ft_tt)},
        "TC_ppm_per_C": tc_by_corner["tt"],
        "TC_by_corner_ppm_per_C": tc_by_corner,
        "TC_worst_corners_ppm_per_C": worst(tc_by_corner.values(), max),
        "supply_pct_per_V": abs(rows[("tt", 27, v_hi)]["f_Hz"] - rows[("tt", 27, v_lo)]["f_Hz"])
        / f27
        / (v_hi - v_lo)
        * 100,
        "P_W": rows[("tt", 27, v_nom)]["P_W"],
        "swing_V": rows[("tt", 27, v_nom)]["swing_V"],
        "osc_corners": None if fast else all(np.isfinite(rows[(c, tc, v_nom)]["f_Hz"]) for c in CORNERS for tc in temps),
    }
