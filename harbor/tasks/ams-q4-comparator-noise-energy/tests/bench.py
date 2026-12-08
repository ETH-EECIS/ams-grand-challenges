"""Fixed testbenches and scorers of the eight runnable grand-challenge questions.

Each measure_<bench>(dut_text, fast=False) returns raw metrics for a flat DUT netlist
(`.subckt DUT VSS <ports>`, global `vdd`); score.py turns them into figures of merit and gates.

  Figures of merit   SKY130 tt, 27 C.
  Functional gates   5 corners x 3 temperatures (PVT); comparator offset from 100 mismatch
                     Monte Carlo samples; amplifier differential operation via CMRR.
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

VDD = 1.8
TIGHT = "option reltol=1e-5 vntol=1e-9 abstol=1e-15"
F_LO = 1e4
PVT = [(c, t) for c in CORNERS for t in (-40, 27, 125)]
NAN = float("nan")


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

AMP_TB = """* AMP testbench (fixed): 1.8 V, 1 uA into IB, 0.9 V through 50 Ohm on INP, DC loop OUT->INN (1 GH, 1 F), 2 pF load
.lib %LIB% tt
.temp %TEMP%
.global vdd
%DUT%
V1 vdd 0 1.8
IB vdd ib 1u
VIN vin 0 0.9 ac 1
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
V1 vdd 0 1.8
IB vdd ib 1u
VCM vcm 0 0.9 ac 1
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

AMP_AC = """op
let pw = -i(v1)*1.8
print pw
ac dec 40 1 10g
let mag = mag(v(out))
let ph = ph(v(out))
wrdata ac.dat mag ph"""

AMP_CM_AC = """ac dec 10 1 100
let mag = mag(v(out))
wrdata cm.dat mag"""

AMP_F1 = 1e6  # lower edge of the noise band, above the flicker corner


def amp_ac(out, log):
    """DC gain (dB), unity-gain frequency and phase margin of the open loop."""
    ac = need(out, "ac", log)
    f, mag, ph = ac["frequency"], ac["mag"], np.unwrap(ac["ph"])
    below = np.where(mag < 1)[0]
    if len(below) == 0 or below[0] == 0:
        return 20 * math.log10(max(mag[0], 1e-30)), NAN, NAN
    i = below[0]
    x = np.interp(0.0, [np.log10(mag[i]), np.log10(mag[i - 1])], [np.log10(f[i]), np.log10(f[i - 1])])
    return 20 * math.log10(max(mag[0], 1e-30)), 10**x, 180 + math.degrees(np.interp(x, np.log10(f), ph))


def measure_amp(dut_text, fast=False):
    """Power (bias current included), AC and CMRR at tt, AC over PVT, and input-referred noise.

    Q1 maximises fu / P.
    Q2 minimises S_in_P = (v_n,rms^2 / (pi/2 * fu - AMP_F1)) * P, the band-averaged input-referred
    noise PSD times total power (invariant to fu and CL, proportional to PEF = NEF^2 * VDD).
    """
    ctrl = AMP_AC + "\nnoise v(out) vin dec 40 1e4 1e10\nsetplot noise1\nwrdata nz.dat inoise_spectrum"
    decks = [Bench(AMP_TB).deck(dut_text, ctrl), Bench(AMP_CM_TB).deck(dut_text, AMP_CM_AC)]
    (log, out), (cm_log, cm_out) = pmap(decks, workers=2)
    P = printed(log, "pw")
    a0, fu, pm = amp_ac(out, log)
    cm = need(cm_out, "cm", cm_log)
    acm_dB = 20 * math.log10(max(float(cm["mag"][0]), 1e-30))
    cmrr_dB = a0 - acm_dB
    nz = need(out, "nz", log)
    f2 = math.pi / 2 * fu
    bw_n = f2 - AMP_F1
    v2 = band(nz["frequency"], nz["inoise_spectrum"] ** 2, AMP_F1, f2) if bw_n > 0 else NAN
    s_in_p = (v2 / bw_n) * P if (bw_n > 0 and np.isfinite(v2)) else NAN
    if fast:
        a0_min, fu_min, pm_min = NAN, NAN, NAN
    else:
        pvt = []
        for lg, o in pmap([Bench(AMP_TB, temp=t).deck(dut_text, AMP_AC, corner=c) for c, t in PVT]):
            try:
                pvt.append(amp_ac(o, lg))
            except RuntimeError:
                pvt.append((NAN, NAN, NAN))
        a0_min = worst(r[0] for r in pvt)
        fu_min = worst(r[1] for r in pvt)
        pm_min = worst(r[2] for r in pvt)
    return {
        "P_W": P,
        "A0_dB": a0,
        "Acm_dB": acm_dB,
        "CMRR_dB": cmrr_dB,
        "fu_Hz": fu,
        "PM_deg": pm,
        "noise_band_Hz": [AMP_F1, f2],
        "vn_rms_V": math.sqrt(v2) if np.isfinite(v2) else NAN,
        "v2P_V2W": v2 * P if np.isfinite(v2) else NAN,
        "S_in_P_V2W_per_Hz": s_in_p,
        "fu_per_P_Hz_per_W": fu / P,
        "A0_min_pvt_dB": a0_min,
        "fu_min_pvt_Hz": fu_min,
        "PM_min_pvt_deg": pm_min,
    }


# ---- Q3, Q4: comparator --------------------------------------------------------------------

COMP_TB = """* COMP testbench (fixed): 1.8 V, 500 MHz clock through 50 Ohm, inputs 0.9 V +- dv/2 through 1 kOhm, 5 fF on each output
.lib %LIB% tt
.temp %TEMP%
.global vdd
%DUT%
V1 vdd 0 1.8
VCLK ck 0 PULSE(0 1.8 1n 20p 20p 0.98n 2n)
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


def comp_bench(dv, temp=27.0):
    return Bench(
        COMP_TB.replace("%VINP%", f"{0.9 + dv / 2:.10f}").replace("%VINN%", f"{0.9 - dv / 2:.10f}"),
        temp=temp,
    )


def comp_timing(dut_text, dv=1e-3, pvt=(("tt", 27),)):
    """Per PVT point, second clock cycle at +-dv: delay (clock 50 % to |OUTP-OUTN| = VDD/2),
    total energy per conversion (VDD + clock + input sources), reset level and input kickback."""
    ctrl = "tran 1p 5n 0 2p\nwrdata m.dat v(outp) v(outn) v(inp) v(inn) i(v1) i(vclk) i(vinp) i(vinn)"
    res = pmap([comp_bench(s * dv, t).deck(dut_text, ctrl, corner=c) for c, t in pvt for s in (1, -1)])
    rows = []
    for i, (c, t) in enumerate(pvt):
        per = []
        for k, sgn in enumerate((1, -1)):
            log, out = res[2 * i + k]
            if "m" not in out:
                per.append({"delay_s": NAN, "E_J": NAN, "reset_V": NAN, "kick_V": NAN, "resolved": False})
                continue
            m = out["m"]
            tt, vd = m["time"], m["v(outp)"] - m["v(outn)"]
            tr = 3.01e-9
            tdec = first_cross_after(tt, sgn * vd, VDD / 2, tr)
            vp = 0.9 + sgn * dv / 2
            vn = 0.9 - sgn * dv / 2
            e = (
                VDD * integral(tt, -m["i(v1)"], 3.0e-9, 5.0e-9)
                + VDD * integral(tt, -m["i(vclk)"], 3.0e-9, 4.0e-9)
                + vp * integral(tt, -m["i(vinp)"], 3.0e-9, 5.0e-9)
                + vn * integral(tt, -m["i(vinn)"], 3.0e-9, 5.0e-9)
            )
            w = (tt >= 3.0e-9) & (tt <= 5.0e-9)
            kick = max(
                np.abs(m["v(inp)"][w] - vp).max(),
                np.abs(m["v(inn)"][w] - vn).max(),
            )
            per.append(
                {
                    "delay_s": tdec - tr,
                    "E_J": e,
                    "reset_V": abs(at(tt, vd, 4.99e-9)),
                    "kick_V": float(kick),
                    "resolved": bool(tdec < 4.01e-9),
                }
            )
        rows.append(
            {
                "corner": c,
                "temp": t,
                "delay_s": worst(p["delay_s"] for p in per),
                "E_J": float(np.mean([p["E_J"] for p in per])),
                "reset_V": worst((p["reset_V"] for p in per), max),
                "kick_V": worst((p["kick_V"] for p in per), max),
                "resolved": all(p["resolved"] for p in per),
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
    white noise of one decision plus flicker noise from F_LO to F_CLK/2.

    Measuring on the second cycle ensures stateful pre-charging topologies (e.g. FIA reservoir
    capacitors) have completed a reset phase; integrating from tr - 0.50 ns captures pre-edge
    reset/preamp noise as well as evaluation noise.
    """
    dut = Dut(dut_text)
    tr = 3.01e-9
    pre = TIGHT + "\n"
    ctrl = pre + "tran 0.2p 3.8n 0 1p\nwrdata m.dat v(outp) v(outn)"
    res = pmap([comp_bench(s * delta).deck(dut_text, ctrl) for s in (1, -1)])
    tg = np.linspace(tr, 3.8e-9, 8001)
    vd = []
    for log, out in res:
        m = need(out, "m", log)
        vd.append(np.interp(tg, m["time"], m["v(outp)"] - m["v(outn)"]))
    G = (vd[0] - vd[1]) / (2 * delta)
    idx = np.where(vd[0] >= ytarget)[0]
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

PD_TB = """* PD testbench (fixed): 1.8 V, 50 MHz REF through 50 Ohm, VCO = 0.9 V + 0.3 V sin at 50 MHz (phase %PHASE% deg) through 1 kOhm, OUT held at 0.9 V through 50 Ohm, 10 uA drawn from IB
.lib %LIB% tt
.temp %TEMP%
.global vdd
%DUT%
V1 vdd 0 1.8
VREF rs 0 PULSE(0 1.8 0 50p 50p 9.95n 20n)
RREF rs ref 50
VVCO vs 0 SIN(0.9 0.3 50MEG 0 0 %PHASE%)
RVCO vs vco 1k
VOUT vo 0 0.9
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
    return Bench(PD_TB.replace("%PHASE%", f"{phase:.8f}"), temp=temp)


def pd_runs(dut_text, cases):
    """For (VCO phase, corner, temp) cases: net charge into OUT over one reference cycle, power drawn
    from V1, REF and the VCO source (which pays for the DUT's load on the VCO), and the kickback
    |v(VCO) - source|. A run that fails gives NaN."""
    ctrl = PD_TRAN + "\nwrdata m.dat i(vout) i(v1) i(vref) i(vvco) v(rs) v(vs) v(vco)"
    res = pmap([pd_bench(p, t).deck(dut_text, ctrl, corner=c) for p, c, t in cases])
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
            VDD * integral(t, -m["i(v1)"], a, b)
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
    """Lock and gain over PVT from a 10-degree phase sweep: a lock point exists where the charge per
    cycle changes sign; |K| is the chord slope of the steepest such bracket."""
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
    """Topology-agnostic injection grid over one reference period: uniform 250 ps coverage across
    the entire 20 ns cycle plus symmetric refinement around both REF edges (rising and falling)."""
    base = np.linspace(t0, t0 + T_REF - 5e-12, 80)
    rise = np.linspace(t0 - 0.3e-9, t0 + 0.3e-9, 13)
    fall = np.linspace(t0 + 9.7e-9, t0 + 10.3e-9, 13)
    taus = np.unique(np.round(np.concatenate([base, rise, fall]), 15))
    return taus


def measure_pd(dut_text, dphi=0.18, fast=False):
    dut = Dut(dut_text)
    phi = pd_lock(dut_text)
    q, P, kick = pd_charge(dut_text, [phi - dphi, phi, phi + dphi])
    dt = dphi / 360 * T_REF
    K = (q[2] - q[0]) / (2 * dt)  # C per s of timing error
    out = {
        "lock_phase_deg": phi,
        "q_residual_C": float(q[1]),
        "K_C_per_s": float(K),
        "absK_A": abs(float(K)),
        "P_W": float(P[1]),
        "kick_V": float(kick[1]),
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
        t2P_s2W=st2 * P[1],
        FoM_dB=10 * math.log10(st2 * P[1] / 1e-3),
        share=share,
    )
    out.update(pd_pvt(dut_text))
    return out


# ---- Q6, Q7: VCO ---------------------------------------------------------------------------

VCO_TB = """* VCO testbench (fixed): 1.8 V, VCTRL = %VCTRL% V through 50 Ohm, 10 fF on OUT
.lib %LIB% tt
.temp %TEMP%
.global vdd
%DUT%
V1 vdd 0 1.8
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
VCS = (0.8, 0.9, 1.0)


def vco_bench(vc, temp=27.0):
    return Bench(VCO_TB.replace("%VCTRL%", f"{vc:g}"), temp=temp)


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
                    P_W=(VDD * integral(tt, -m["i(v1)"], a, b) + vc * integral(tt, -m["i(vctrl)"], a, b)) / (b - a),
                )
        rows.append(row)
    return rows


def vco_setup(dut_text, vc=0.9, ntau=60, settle=30e-9):
    """Bench, injection times over one period and the crossing-time measure for the ISF at VCTRL = vc."""
    dut_text = fixed_q(dut_text, F_Q, Q_L)
    rows = vco_runs(dut_text, [(v, "tt", 27) for v in VCS])
    nom = next(r for r in rows if r["vctrl"] == vc)
    if not np.isfinite(nom["f_Hz"]):
        raise RuntimeError(f"no oscillation at VCTRL = {vc} V")
    f0, lev = nom["f_Hz"], nom["level_V"]
    T = 1 / f0
    bench = vco_bench(vc)
    log, out = run(bench.deck(dut_text, f"tran 1p {settle + 3 * T:.6e} 0 {T / 400:.4e} uic\nwrdata m.dat v(out)"))
    m = need(out, "m", log)
    t0 = first_cross_after(m["time"], m["v(out)"], lev, settle)
    taus = t0 + (np.arange(ntau) + 0.5) * T / ntau
    tran = f"{TIGHT}\ntran 1p {t0 + 13 * T:.6e} 0 {T / 400:.4e} uic"

    def tshift(o):
        c = crossings(o["m"]["time"], o["m"]["v(out)"], lev, True, t0 + 4.5 * T)
        return float(np.mean(c[:7]))

    return {
        "dut_text": dut_text,
        "dut": Dut(dut_text),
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


def measure_vco(dut_text, vc=0.9, fast=False):
    if fast:
        dut_q = fixed_q(dut_text, F_Q, Q_L)
        rows = vco_runs(dut_q, [(v, "tt", 27) for v in VCS])
        nom = next(r for r in rows if r["vctrl"] == vc)
        f0 = nom["f_Hz"]
        fs = [x["f_Hz"] for x in rows]
        ok = all(np.isfinite(fs))
        return {
            "f0_Hz": f0,
            "P_W": nom["P_W"],
            "swing_V": nom["swing_V"],
            "tuning_Hz": {f"{x['vctrl']:g}V": x["f_Hz"] for x in rows},
            "tuning_span": (max(fs) - min(fs)) / f0 if ok else NAN,
            "monotonic": bool(ok and (fs[0] < fs[1] < fs[2] or fs[0] > fs[1] > fs[2])),
            "FoM_dB": NAN,
            "FoM_white_dB": NAN,
            "corner_1f3_Hz": NAN,
            "osc_pvt": None,
        }
    s = vco_setup(dut_text, vc)
    r = lptv(s["bench"], s["dut"], s["tran"], s["taus"], s["ctl"], s["measure"], q=2e-17, flo=1e4)
    f0, P, c = s["f0"], s["nom"]["P_W"], r["var"]
    alpha = np.mean(r["h"] * np.sqrt(r["K"]), axis=1)  # (1/T) integral h sqrt(K) dtau over one period
    a2 = float(np.sum(alpha**2))
    lw = c * f0**3 / 1e12  # 1/df^2 (white) part of L(1 MHz)
    lf = f0**2 * a2 / (2 * 1e6**3)  # 1/df^3 (flicker) part of L(1 MHz)
    norm = -20 * math.log10(f0 / 1e6) + 10 * math.log10(P / 1e-3)
    fs = [x["f_Hz"] for x in s["rows"]]
    ok = all(np.isfinite(fs))
    pvt = vco_runs(s["dut_text"], [(vc, cc, t) for cc, t in PVT])
    return {
        "f0_Hz": f0,
        "P_W": P,
        "swing_V": s["nom"]["swing_V"],
        "tuning_Hz": {f"{x['vctrl']:g}V": x["f_Hz"] for x in s["rows"]},
        "tuning_span": (max(fs) - min(fs)) / f0 if ok else NAN,
        "monotonic": bool(ok and (fs[0] < fs[1] < fs[2] or fs[0] > fs[1] > fs[2])),
        "c_s2_per_cycle": c,
        "L_1MHz_dBc": 10 * math.log10(lw + lf),
        "L_white_1MHz_dBc": 10 * math.log10(lw),
        "L_flicker_1MHz_dBc": 10 * math.log10(lf),
        "FoM_dB": 10 * math.log10(lw + lf) + norm,
        "FoM_white_dB": 10 * math.log10(lw) + norm,
        "corner_1f3_Hz": a2 / (2 * c * f0),
        "osc_pvt": all(np.isfinite(x["f_Hz"]) for x in pvt),
        "f_min_pvt_Hz": worst(x["f_Hz"] for x in pvt),
        "f_max_pvt_Hz": worst((x["f_Hz"] for x in pvt), max),
        "share_white": {n: float(x / c) for n, x in zip(r["devices"], r["contrib"])},
        "share_flicker": {n: float(x**2 / a2) for n, x in zip(r["devices"], alpha)},
    }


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
    """Frequency at 13 temperatures (tt, 1.8 V), at +-10 % supply (27 C) and at the other corners.
    Steps of at most 0.2 ns with tight tolerances, so a switching instant is placed to well under
    1e-3 of a period and frequencies resolve to a few ppm."""
    temps = (-40, 27, 125) if fast else OSC_TEMPS
    cases = [("tt", tc, 1.8) for tc in temps] + [("tt", 27, 1.62), ("tt", 27, 1.98)]
    if not fast:
        cases += [(c, 27, 1.8) for c in CORNERS[1:]]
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
    f27 = rows[("tt", 27, 1.8)]["f_Hz"]
    ft = [rows[("tt", tc, 1.8)]["f_Hz"] for tc in temps]
    return {
        "f27_Hz": f27,
        "f_vs_T_Hz": {f"{tc}": f for tc, f in zip(temps, ft)},
        "TC_ppm_per_C": (worst(ft, max) - worst(ft, min)) / f27 / 165 * 1e6,
        "supply_pct_per_V": abs(rows[("tt", 27, 1.98)]["f_Hz"] - rows[("tt", 27, 1.62)]["f_Hz"]) / f27 / 0.36 * 100,
        "P_W": rows[("tt", 27, 1.8)]["P_W"],
        "swing_V": rows[("tt", 27, 1.8)]["swing_V"],
        "osc_corners": None if fast else all(np.isfinite(rows[(c, 27, 1.8)]["f_Hz"]) for c in CORNERS),
    }
