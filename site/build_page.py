#!/usr/bin/env python3
"""Build the AMS Grand Challenges site from measured multi-PDK baselines and attributed netlists.

Writes site/index.html (current design, see modern.py) and site/classic/index.html (classic layout).

    python3 site/build_page.py
"""

from __future__ import annotations

import html as html_mod
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
SIM = ROOT / "sim"
sys.path.insert(0, str(SIM))

import pdk as pdk_mod  # noqa: E402
import record as record_mod  # noqa: E402
import record_drawing  # noqa: E402
import score as score_mod  # noqa: E402

sys.path.insert(0, str(SITE))
import modern  # noqa: E402

CANVAS = "../canvas"  # drawings as seen from site/classic/index.html
GITHUB = "https://github.com/ETH-EECIS/ams-grand-challenges"
GITHUB_BLOB = f"{GITHUB}/blob/main"

FU = "<i>f</i><sub>u</sub>"


def si(x, unit, digits=3):
    if x is None or (isinstance(x, float) and not math.isfinite(x)):
        return "–"
    for f, p in (
        (1e12, "T"),
        (1e9, "G"),
        (1e6, "M"),
        (1e3, "k"),
        (1, ""),
        (1e-3, "m"),
        (1e-6, "µ"),
        (1e-9, "n"),
        (1e-12, "p"),
        (1e-15, "f"),
        (1e-18, "a"),
    ):
        if abs(x) >= f * 0.9995 or f == 1e-18:
            return f"{x / f:.{digits}g} {p}{unit}"


def db(x):
    return "–" if x is None or not math.isfinite(x) else f"{x:.1f} dB".replace("-", "−")


def dbc(x):
    return "–" if x is None or not math.isfinite(x) else f"{x:.1f} dBc/Hz".replace("-", "−")


PREFIXES = (
    (1e12, "T"),
    (1e9, "G"),
    (1e6, "M"),
    (1e3, "k"),
    (1, ""),
    (1e-3, "m"),
    (1e-6, "µ"),
    (1e-9, "n"),
    (1e-12, "p"),
    (1e-15, "f"),
    (1e-18, "a"),
)


def num(v):
    a = abs(v)
    if a >= 999.5:
        return f"{v:,.0f}"
    if a == 0:
        return "0"
    return f"{v:.{max(0, 2 - math.floor(math.log10(a)))}f}"


class U:
    def __init__(self, unit, power=1, other="", other_scale=1.0, digits=3, square=False):
        self.unit, self.power, self.other, self.other_scale = unit, power, other, other_scale
        self.digits, self.square = digits, square

    def scale(self, x):
        y = abs(x) / self.other_scale
        for sc, _ in PREFIXES:
            if y / sc**self.power >= 0.9995:
                return sc
        return PREFIXES[-1][0]

    def __call__(self, x, scale=None):
        if x is None or not math.isfinite(x):
            return "–"
        sc = scale or self.scale(x)
        v = x / self.other_scale / sc**self.power
        n = num(v) if self.digits == 3 else f"{v:.{self.digits}g}"
        text = f"{n} {dict(PREFIXES)[sc]}{self.unit}{'²' if self.power == 2 else ''}{'·' + self.other if self.other else ''}"
        return (f"({text})<sup>2</sup>" if self.square else text).replace("-", "−")


TDE = U("s", 1, "fJ", 1e-15)
TSE = U("s", 1, "pJ", 1e-12)
V2E = U("V", 2, "fJ", 1e-15)


def V2E_PJ(v):
    """Noise power times energy, always in mV²·pJ so that the three PDKs compare at a glance."""
    return "–" if v is None or not math.isfinite(v) else f"{v / 1e-18:#.3g} mV²·pJ"


T2P = U("s", 2, "µW", 1e-6)


def fmt_sin_p(v):
    if v is None or not math.isfinite(v):
        return "–"
    return f"{num(v / 1e-21)} (nV/√Hz)<sup>2</sup>·mW"


def fmt_sin_rms(r):
    f1, f2 = r["noise_band_Hz"]
    s = r["vn_rms_V"] / math.sqrt(f2 - f1)
    return f"({si(s, 'V/√Hz')})<sup>2</sup>"


def gate_text(gates, p: pdk_mod.PdkSpec):
    g = {}
    for m, op, lim in gates:
        g.setdefault(m, []).append((op, lim))
    one = lambda m: g[m][0][1]
    parts, pvt = [], []
    if "A0_min_pvt_dB" in g:
        pvt += [f"gain ≥ {one('A0_min_pvt_dB'):g} dB", f"PM ≥ {one('PM_min_pvt_deg'):g}°", f"{FU} ≥ {si(one('fu_min_pvt_Hz'), 'Hz')}"]
    if "cl_peaking_max_pvt_dB" in g:
        pvt.append(f"closed-loop peaking ≤ {one('cl_peaking_max_pvt_dB'):g} dB")
    if "CMRR_dB" in g:
        parts.append(f"CMRR ≥ {one('CMRR_dB'):g} dB")
    if "abs_iin_A" in g:
        parts.append(f"|<i>I</i><sub>in,DC</sub>| ≤ {si(one('abs_iin_A'), 'A')}")
    if "settled_pvt" in g:
        dvs = sorted({abs(x) for x in p.amp_clk_dvs})
        dv_s = " &amp; ".join(f"±{d * 1e3:g} mV" for d in dvs)
        pvt.append(f"settles within ±2 % ({dv_s}, 4 cycles)")
    if "cm_err_max_pvt_V" in g:
        pvt.append(f"|<i>V</i><sub>cm,out</sub> − {p.vcm:g} V| ≤ {si(one('cm_err_max_pvt_V'), 'V')}")
    if "T_settle_s" in g:
        parts.append(f"settling time ≤ {si(one('T_settle_s'), 's')}")
    if "resolved_pvt" in g:
        pvt += ["resolves", f"resets to within {si(one('reset_max_pvt_V'), 'V')}"]
    if "offset_3sigma_V" in g:
        parts.append(f"offset 3σ ≤ {si(one('offset_3sigma_V'), 'V')}")
    if "kick_V" in g:
        parts.append(f"kickback ≤ {si(one('kick_V'), 'V')}")
    if "vn_in_rms_V" in g:
        parts.append(f"noise ≤ {si(one('vn_in_rms_V'), 'V')} rms")
    if "delay_s" in g:
        parts.append(f"delay ≤ {si(one('delay_s'), 's')}")
    if "absK_A" in g:
        parts.append(f"|∂<i>Q</i>/∂<i>t</i>| ≥ {si(one('absK_A'), 'A')} ({si(one('absK_min_pvt_A'), 'A')} at every PVT corner)")
    if "linearity_err" in g:
        parts.append(f"lock linearity error ≤ {one('linearity_err') * 100:g} %")
    if "lock_pvt" in g:
        pvt.append("locks")
    if "f0_Hz" in g:
        lo, hi = sorted(v for _, v in g["f0_Hz"])
        parts.append(f"<i>f</i><sub>osc</sub> {si(lo, 'Hz')} to {si(hi, 'Hz')}")
    if "tuning_span" in g:
        dvc = p.vco_vctrl_sweep[1] - p.vco_vctrl_sweep[0]
        parts.append(f"monotonic tuning ≥ {one('tuning_span') * 100:g} % over ±{dvc:g} V")
    if "f27_Hz" in g:
        lo, hi = sorted(v for _, v in g["f27_Hz"])
        parts.append(f"{si(lo, 'Hz')} to {si(hi, 'Hz')}")
    if "P_W" in g:
        parts.append(f"<i>P</i> ≤ {si(one('P_W'), 'W')}")
    if "supply_pct_per_V" in g:
        parts.append(f"|supply sensitivity| ≤ {one('supply_pct_per_V'):g} %/V")
    if "swing_V" in g:
        parts.append(f"swing ≥ {si(one('swing_V'), 'V')}")
    if "FoM_white_dB" in g:
        parts.append(f"white-noise FoM ≤ {db(one('FoM_white_dB'))}")
    if "osc_pvt" in g:
        pvt.append("starts")
    if "osc_corners" in g:
        parts.append("oscillates at all 5 corners × 13 temperatures")
    out = "; ".join(parts)
    if pvt:
        out = f"{', '.join(pvt)} at every PVT corner" + ("; " + out if out else "")
    return out[0].upper() + out[1:]


AMP_TB = "1 µA into IB, VCM through 50 Ω on INP (metered), 1 GH / 1 F DC loop OUT→INN, 2 pF load, plus CMRR bench"
AMP_CLK_TB = "100 MHz CLK through 50 Ω, differential SC ×2 stage (CS=200 fF, CF=100 fF, CL=200 fF), inputs & VCM through 50 Ω (all 5 sources metered); input sign flips or holds each cycle"
COMP_TB = "500 MHz clock through 50 Ω, inputs VCM ± 0.5 mV through 1 kΩ, sign flips or holds each cycle, 5 fF on each output"
PD_TB = "50 MHz reference through 50 Ω, 50 MHz VCO sine through 1 kΩ, OUT at VCM through 50 Ω, 10 µA from IB"
VCO_TB = "VCTRL through 50 Ω, 10 fF load on OUT; ideal inductors (0.2–20 nH) get Q = 10 at 2.1 GHz"
OSC_TB = "50 fF load on OUT; 5 process corners × 13 temperatures (−40 to 125 °C), ±10 % supply"

AMP_M = [
    ("Power", lambda r: si(r["P_W"], "W")),
    ("Gain", lambda r: db(r["A0_dB"])),
    (FU, lambda r: si(r["fu_Hz"], "Hz")),
    ("Phase margin", lambda r: f"{r['PM_deg']:.0f}°"),
    ("Worst PVT", lambda r: f"{db(r['A0_min_pvt_dB'])}, {r['PM_min_pvt_deg']:.0f}°, {si(r['fu_min_pvt_Hz'], 'Hz')}"),
]
AMP_CLK_M = [
    ("Settling time (±2 %)", lambda r: si(r["T_settle_s"], "s")),
    ("Energy (worst cycle)", lambda r: si(r["E_J"], "J")),
    ("Input noise", lambda r: si(r["vn_in_rms_V"], "V") + " rms"),
    ("Settling error", lambda r: f"{r['err_rel'] * 100:.2f} %"),
    ("Output CM error", lambda r: si(r["cm_err_V"], "V")),
]
COMP_M = [
    ("Delay at 1 mV", lambda r: si(r["delay_s"], "s")),
    ("Energy", lambda r: si(r["E_J"], "J")),
    ("Input noise", lambda r: si(r["vn_in_rms_V"], "V") + " rms"),
    ("Offset 3σ", lambda r: si(r["offset_3sigma_V"], "V")),
    ("Kickback", lambda r: si(r["kick_V"], "V")),
]
VCO_M = [
    ("Frequency", lambda r: si(r["f0_Hz"], "Hz")),
    ("Power", lambda r: si(r["P_W"], "W")),
    ("L(1 MHz)", lambda r: dbc(r["L_1MHz_dBc"])),
    ("White-noise FoM", lambda r: db(r["FoM_white_dB"])),
    ("1/<i>f</i><sup>3</sup> corner", lambda r: si(r["corner_1f3_Hz"], "Hz")),
    ("Tuning, swing", lambda r: f"{r['tuning_span'] * 100:.1f} %, {si(r['swing_V'], 'V')}"),
]
PD_M = [
    ("Timing noise", lambda r: si(r["t_rms_s"], "s") + " rms"),
    ("Power", lambda r: si(r["P_W"], "W")),
    ("Gain |∂<i>Q</i>/∂<i>t</i>|", lambda r: si(r["absK_A"], "A")),
    ("Kickback on VCO", lambda r: si(r["kick_V"], "V")),
]
OSC_M = [
    ("Frequency at 27 °C", lambda r: si(r["f27_Hz"], "Hz")),
    ("Supply sensitivity", lambda r: f"{abs(r['supply_pct_per_V']):.1f} %/V"),
    ("Power", lambda r: si(r["P_W"], "W")),
    ("Swing", lambda r: si(r["swing_V"], "V")),
]

QUESTIONS = [
    ("Q1", f'Continuous-time amplifier that maximises <span class="m">{FU}/<i>P</i></span>', "amp", "amp_sky130", AMP_TB,
     "Current-reuse OTA (SKY130 &amp; GF180MCU) / folded-cascode OTA (1.2 V IHP SG13G2)", ".ac .noise · CMRR · PVT",
     ("fu_per_P_Hz_per_W", lambda v: f"{v / 1e12:#.3g} MHz/µW"), AMP_M),
    ("Q1c", 'Clocked / dynamic amplifier that minimises <span class="m"><i>T</i><sub>settle</sub>·<i>E</i>/cycle</span>', "amp_clk", "amp_clk_sky130", AMP_CLK_TB,
     "2-stage fully-differential Miller OTA, both stages equalized in reset, in a 100 MHz SC ×2 stage", ".tran (4 cycles) · PVT · LPTV",
     ("TsE_sJ", TSE), AMP_CLK_M),
    ("Q2", 'Continuous-time amplifier that minimises <span class="m"><i>S</i><sub>in</sub>·<i>P</i></span>', "amp", "amp_sky130", AMP_TB,
     "Current-reuse / folded-cascode OTA: band-averaged input noise PSD (1 MHz to πf_u/2) × power", ".ac .noise · CMRR · PVT",
     ("S_in_P_V2W_per_Hz", fmt_sin_p), [("Input noise", lambda r: si(r["vn_rms_V"], "V") + " rms")] + AMP_M[:3]),
    ("Q2c", 'Clocked / dynamic amplifier that minimises <span class="m"><i>v</i><sub>n,rms</sub><sup>2</sup>·<i>E</i>/cycle</span>', "amp_clk", "amp_clk_sky130", AMP_CLK_TB,
     "2-stage fully-differential Miller OTA, both stages equalized in reset, in a 100 MHz SC ×2 stage", ".tran + LPTV noise · PVT",
     ("v2E_V2J", V2E_PJ), AMP_CLK_M),
    ("Q3", 'Comparator structure that minimises <span class="m"><i>T</i><sub>delay</sub>·<i>E</i>/conv</span>', "comp", "comp_sky130", COMP_TB,
     "StrongARM latch sized for delay × energy", ".tran · PVT · MC", ("TdE_sJ", TDE), COMP_M),
    ("Q4", 'Comparator structure that minimises <span class="m"><i>v</i><sub>n,rms</sub><sup>2</sup>·<i>E</i>/conv</span>', "comp", "comp_sky130", COMP_TB,
     "StrongARM latch sized for noise² × energy (wide input pair)", ".tran + LPTV noise · MC", ("v2E_V2J", V2E), COMP_M),
    ("Q5", 'PLL phase detector that minimises <span class="m"><i>t</i><sub>rms</sub><sup>2</sup>·<i>P</i></span>', "pd", "pd_sky130", PD_TB,
     "Sampling phase detector: REF samples OSC onto MIM cap, M2 converts held voltage to current", "lock + .tran + LPTV · PVT",
     ("FoM_dB", db), PD_M),
    ("Q6", "VCO architecture that minimises the VCO FoM", "vco", "vco_sky130", VCO_TB,
     "LC VCO: complementary cross-coupled pairs on a poly-resistor tail, MOS varactors", ".tran + LPTV noise · PVT",
     ("FoM_dB", db), VCO_M),
    ("Q7", "VCO architecture that minimises worst-corner flicker (1/<i>f</i><sup>3</sup>) phase-noise FoM", "vco", "vco_sky130", VCO_TB,
     "LC VCO: complementary cross-coupled pairs on a poly-resistor tail, MOS varactors", ".tran + LPTV (tt/sf/fs) · PVT",
     ("FoM_flicker_worst_dB", db), VCO_M),
    ("Q8", 'On-chip oscillator that minimises worst-corner <span class="m">Δ<i>f</i>/<i>T</i><sub>range</sub></span>', "osc", "osc_sky130", OSC_TB,
     "RC relaxation oscillator: comparator with resistive hysteresis and TC-compensated poly resistors", ".tran · 5 corners × 13 temps",
     ("TC_worst_corners_ppm_per_C", lambda v: f"{v:.1f} ppm/°C"), OSC_M),
]

CIRCUIT = {"Q1": "CT Amplifier", "Q1c": "Clocked Amplifier", "Q2": "CT Amplifier", "Q2c": "Clocked Amplifier",
           "Q3": "Comparator", "Q4": "Comparator", "Q5": "PLL phase detector",
           "Q6": "VCO", "Q7": "VCO", "Q8": "On-chip oscillator"}
GOAL = {"Q1": f'max <span class="m">{FU}/<i>P</i></span>',
        "Q1c": 'min <span class="m"><i>T</i><sub>settle</sub>·<i>E</i></span>',
        "Q2": 'min <span class="m"><i>S</i><sub>in</sub>·<i>P</i></span>',
        "Q2c": 'min <span class="m"><i>v</i><sub>n,rms</sub><sup>2</sup>·<i>E</i></span>',
        "Q3": 'min <span class="m"><i>T</i><sub>delay</sub>·<i>E</i></span>',
        "Q4": 'min <span class="m"><i>v</i><sub>n,rms</sub><sup>2</sup>·<i>E</i></span>',
        "Q5": 'min <span class="m"><i>t</i><sub>rms</sub><sup>2</sup>·<i>P</i></span>',
        "Q6": "min VCO FoM", "Q7": "min worst-corner 1/<i>f</i><sup>3</sup> FoM",
        "Q8": 'min worst-corner <span class="m">Δ<i>f</i>/<i>T</i><sub>range</sub></span>'}

I = lambda x: f"<i>{x}</i>"
FACTORS = {
    "Q1": [(f"{FU}", "", "unity-gain frequency into 2 pF", lambda r: U("Hz")(r["fu_Hz"])),
           (I("P"), "÷", "total power, bias included", lambda r: U("W")(r["P_W"])),
           (f"{FU}/{I('P')}", "=", "", lambda r: f"{r['fu_per_P_Hz_per_W'] / 1e12:#.3g} MHz/µW")],
    "Q1c": [(f"{I('T')}<sub>settle</sub>", "", "worst ±2 % settling time (4 cycles)", lambda r: U("s")(r["T_settle_s"])),
            (I("E"), "×", "worst-cycle energy (all 5 external sources)", lambda r: U("J")(r["E_J"])),
            (f"{I('T')}<sub>settle</sub>·{I('E')}", "=", "", lambda r: TSE(r["TsE_sJ"]))],
    "Q2": [(f"{I('S')}<sub>in</sub>", "", f"band-avg. input noise PSD, 1 MHz to π{FU}/2", fmt_sin_rms),
           (I("P"), "×", "total power, bias & input included", lambda r: U("W")(r["P_W"])),
           (f"{I('S')}<sub>in</sub>·{I('P')}", "=", "proportional to PEF = NEF²·VDD", lambda r: fmt_sin_p(r["S_in_P_V2W_per_Hz"]))],
    "Q2c": [(f"{I('v')}<sub>n,rms</sub><sup>2</sup>", "", "LPTV sampled input noise (10 kHz to 50 MHz)", lambda r: U("V", square=True)(r["vn_in_rms_V"])),
            (I("E"), "×", "worst-cycle energy (all 5 external sources)", lambda r: U("J")(r["E_J"])),
            (f"{I('v')}<sub>n,rms</sub><sup>2</sup>·{I('E')}", "=", "", lambda r: V2E_PJ(r["v2E_V2J"]))],
    "Q3": [(f"{I('T')}<sub>delay</sub>", "", "delay at a 1 mV input", lambda r: U("s")(r["delay_s"])),
           (I("E"), "×", "energy per decision (VDD + CLK + inputs)", lambda r: U("J")(r["E_J"])),
           (f"{I('T')}<sub>delay</sub>·{I('E')}", "=", "", lambda r: TDE(r["TdE_sJ"]))],
    "Q4": [(f"{I('v')}<sub>n,rms</sub><sup>2</sup>", "", "input-referred noise", lambda r: U("V", square=True)(r["vn_in_rms_V"])),
           (I("E"), "×", "energy per decision (VDD + CLK + inputs)", lambda r: U("J")(r["E_J"])),
           (f"{I('v')}<sub>n,rms</sub><sup>2</sup>·{I('E')}", "=", "", lambda r: V2E(r["v2E_V2J"]))],
    "Q5": [(f"{I('t')}<sub>rms</sub><sup>2</sup>", "", "timing noise, 10 kHz to 25 MHz", lambda r: U("s", square=True)(r["t_rms_s"])),
           (I("P"), "×", "power incl. reference and VCO sources", lambda r: U("W")(r["P_W"])),
           (f"{I('t')}<sub>rms</sub><sup>2</sup>·{I('P')}", "=", "", lambda r: T2P(r["t2P_s2W"])),
           ("FoM", "=", f"10 log({I('t')}<sub>rms</sub><sup>2</sup>{I('P')}/1 mW)", lambda r: db(r["FoM_dB"]))],
    "Q6": [("PN", "", "phase noise at 1 MHz offset, with flicker", lambda r: dbc(r["L_1MHz_dBc"])),
           (f"{I('f')}<sub>osc</sub>", "−", f"20 log({I('f')}<sub>osc</sub>/1 MHz)",
            lambda r: f"{20 * math.log10(r['f0_Hz'] / 1e6):.1f} dB"),
           (I("P"), "+", f"10 log({I('P')}/1 mW)", lambda r: f"{10 * math.log10(r['P_W'] / 1e-3):.1f} dB".replace("-", "−")),
           ("FoM", "=", "", lambda r: db(r["FoM_dB"]))],
    "Q7": [("PN<sub>1/f³</sub>", "", "1/<i>f</i><sup>3</sup> part at 1 MHz (tt 27 °C)", lambda r: dbc(r["L_flicker_1MHz_dBc"])),
           (f"{I('f')}<sub>osc</sub>", "−", f"20 log({I('f')}<sub>osc</sub>/1 MHz)",
            lambda r: f"{20 * math.log10(r['f0_Hz'] / 1e6):.1f} dB"),
           (I("P"), "+", f"10 log({I('P')}/1 mW)", lambda r: f"{10 * math.log10(r['P_W'] / 1e-3):.1f} dB".replace("-", "−")),
           ("FoM<sub>1/f³</sub>", "=", "worst over (tt, sf, fs) at 27 °C", lambda r: db(r["FoM_flicker_worst_dB"]))],
    "Q8": [(f"{I('f')}<sub>max</sub>", "", "highest frequency at tt, −40 to 125 °C", lambda r: U("Hz", digits=5)(max(r["f_vs_T_Hz"].values()))),
           (f"{I('f')}<sub>min</sub>", "−", "lowest frequency at tt", lambda r: U("Hz", digits=5)(min(r["f_vs_T_Hz"].values()))),
           (f"{I('f')}<sub>27 °C</sub>", "÷", "frequency at tt, 27 °C", lambda r: U("Hz", digits=5)(r["f27_Hz"])),
           (f"max<sub>corner</sub> Δ{I('f')}/{I('T')}<sub>range</sub>", "=", "worst over tt, ss, ff, sf, fs (165 °C)", lambda r: f"{r['TC_worst_corners_ppm_per_C']:.1f} ppm/°C")],
}


ZEST_AN = {
    "Q1": ".dc .ac · CMRR · PVT",
    "Q1c": ".tran · PSS + PNoise (sampled) · PVT",
    "Q2": ".dc .ac .noise · CMRR · PVT",
    "Q2c": "PSS + PNoise (sampled) · PVT",
    "Q3": ".tran · PSS + PNoise · PVT · 100-seed MC",
    "Q4": "reset-phase PSS + PNoise · 100-seed MC",
    "Q5": "lock + PSS + cycle-charge PNoise · PVT",
    "Q6": "autonomous PSS + PPV PNoise · PVT",
    "Q7": "autonomous PSS + PPV PNoise (tt/sf/fs)",
    "Q8": ".tran (gear2) · 5 corners × 13 temps",
}

BOTH_AN = {
    "Q1": ".ac .noise · CMRR · PVT",
    "Q1c": ".tran · LPTV / PSS+PNoise · PVT",
    "Q2": ".ac .noise · CMRR · PVT",
    "Q2c": "LPTV / PSS+PNoise (sampled) · PVT",
    "Q3": ".tran · LPTV / PSS+PNoise · PVT · MC",
    "Q4": "LPTV / PSS+PNoise (sampled) · MC",
    "Q5": "lock · LPTV / cycle PNoise · PVT",
    "Q6": "LPTV / PPV PNoise · PVT",
    "Q7": "LPTV / PPV PNoise (tt/sf/fs) · PVT",
    "Q8": ".tran · 5 corners × 13 temps",
}


def sim_label_html():
    return (
        '<span class="only-both">ngspice &amp; Zest</span>'
        '<span class="only-ng">ngspice</span>'
        '<span class="only-ze">Zest</span>'
    )


def dual_val(ng_val: str, ze_val: str) -> str:
    return (
        f'<span class="v-ng"><span class="sb">ngspice</span>{ng_val}</span>'
        f'<span class="v-ze"><span class="sb">Zest</span>{ze_val}</span>'
    )


def classic_badge(author: str, rel_path: str) -> str:
    esc = html_mod.escape(author)
    url = f"{GITHUB_BLOB}/{rel_path}"
    title = html_mod.escape(f"SPICE netlist by {author} ({rel_path})")
    return f'<a class="by" href="{url}" target="_blank" rel="noopener" title="{title}">{esc}</a>'


def factor_table(q, bases_by_pdk, zest_by_pdk, meta, active_pdks):
    hdr = "".join(f"<th>{pdk_mod.PDKS[p].short_label}</th>" for p in active_pdks)
    rows = []
    for sym, op, desc, fn in FACTORS[q]:
        total = op == "="
        cells = []
        for p in active_pdks:
            ng_s = fn(bases_by_pdk[p][q]) if q in bases_by_pdk[p] else "–"
            ze_s = fn(zest_by_pdk[p][q]) if (p in zest_by_pdk and q in zest_by_pdk[p]) else "–"
            cells.append(f"<td>{dual_val(ng_s, ze_s)}</td>")
        rows.append(
            f'<tr{" class=\"tot\"" if total else ""}><td class="op">{op}</td>'
            f'<th><span class="m">{sym}</span>{f"<small>{desc}</small>" if desc else ""}</th>'
            f'{"".join(cells)}</tr>'
        )
    att = "".join(
        f"<td>{classic_badge(*meta[(p, q)])}</td>" if (p, q) in meta else "<td>–</td>"
        for p in active_pdks
    )
    rows.append(f'<tr><td class="op"></td><th>Author &amp; netlist</th>{att}</tr>')
    return f'<table class="fac"><tr><td></td><th></th>{hdr}</tr>{"".join(rows)}</table>'


def question_html(qtuple, bases_by_pdk, zest_by_pdk, meta, active_pdks):
    qid, title, _, folder, tb, dut, an, _, measured = qtuple
    zan = ZEST_AN.get(qid, an)
    ban = BOTH_AN.get(qid, an)
    an_html = (
        f'<span class="only-ng">{an}</span>'
        f'<span class="only-ze">{zan}</span>'
        f'<span class="only-both">{ban}</span>'
    )
    pdk_details = []
    for p in active_pdks:
        if qid not in bases_by_pdk[p]:
            continue
        r_ng = bases_by_pdk[p][qid]
        r_ze = zest_by_pdk.get(p, {}).get(qid)
        spec = pdk_mod.PDKS[p]
        qgates = score_mod.questions_for_pdk(p)[qid]["gates"]
        hdr_row = '<tr class="meas-hdr"><th></th><th class="col-ng">ngspice</th><th class="col-ze">Zest</th></tr>'
        mrows = "".join(
            f'<tr><th>{lab}</th><td class="col-ng">{fn(r_ng)}</td>'
            f'<td class="col-ze">{fn(r_ze) if r_ze is not None else "–"}</td></tr>'
            for lab, fn in measured
        )
        badge = classic_badge(*meta[(p, qid)]) if (p, qid) in meta else ""
        pdk_details.append(
            f"<details><summary>{spec.label} — measurements &amp; gates</summary>"
            f"<p class=\"gate\"><b>Netlist</b> {badge}</p>"
            f'<table class="meas">{hdr_row}{mrows}</table>'
            f'<p class="gate"><b>Gates</b> {gate_text(qgates, spec)}</p></details>'
        )
    return f"""  <section class="q" id="{qid.lower()}">
    <div class="qhead">
      <h3><span class="id">{qid}</span>{title}</h3>
      <p class="struct"><b>Baseline</b> {dut}</p>
      {factor_table(qid, bases_by_pdk, zest_by_pdk, meta, active_pdks)}
    </div>
    <div class="impls">
      <div class="impl">
        <h4>Reference topology &amp; testbench<span>{" · ".join(pdk_mod.PDKS[p].short_label for p in active_pdks)}</span></h4>
        <figure class="fig"><a class="pane" href="{CANVAS}/{folder}/answer.svg" target="_blank" rel="noopener" title="Testbench: {tb}"><img src="{CANVAS}/{folder}/answer.svg" alt="Testbench: {tb}"><span class="tag">Testbench</span><span class="an">{an_html}</span></a><a class="pane" href="{CANVAS}/{folder}/cell-DUT.svg" target="_blank" rel="noopener" title="Baseline: {dut}"><img src="{CANVAS}/{folder}/cell-DUT.svg" alt="Baseline: {dut}"><span class="tag">Baseline</span></a></figure>
        {classic_records(qid, active_pdks)}
        {"".join(pdk_details)}
      </div>
    </div>
  </section>
"""


def classic_records(qid, active_pdks) -> str:
    """The record circuits of a question, drawn with every device size."""
    panes = "".join(
        f'<a class="pane" href="{CANVAS}/records/{p}/{qid}.svg" target="_blank" rel="noopener" title="{modern.SIZE_NOTE}">'
        f'<img src="{CANVAS}/records/{p}/{qid}.svg" alt="{qid} record circuit, {pdk_mod.PDKS[p].short_label}" loading="lazy">'
        f'<span class="tag">Record · {pdk_mod.PDKS[p].short_label}</span></a>'
        for p in active_pdks
        if record_mod.load_records(p).get(qid)
    )
    return f'<figure class="fig recs">{panes}</figure>' if panes else ""


FONTS = "https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&family=STIX+Two+Text:ital@0;1&display=swap"
CSS = """:root{
  --paper:#fff; --rule:#D5DCE6; --ink:#14191F; --ink-2:#4A5361; --pen:#215CAF; --zest:#8E6713;
  --ze:#8E6713; --accent:#215CAF; --deep:#08407E; --tint:#e9eff7; --tint-2:#d3deef; --ink-3:#6F7785; --line-2:#c5cedb; --sans:"Inter","Helvetica Neue",Arial,sans-serif;
  --sans:"Inter","Helvetica Neue",Arial,sans-serif;
  --math:"STIX Two Text","Times New Roman",serif;
  --code:"JetBrains Mono",ui-monospace,Menlo,monospace;
}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);font:400 .95rem/1.55 var(--sans);-webkit-font-smoothing:antialiased;font-variant-numeric:tabular-nums}
.page{max-width:104rem;margin:0 auto;padding:2.2rem 2rem 3rem;display:flex;flex-direction:column;gap:1.4rem}
h1{font:700 clamp(1.8rem,3vw,2.4rem)/1.12 var(--sans);margin:0;letter-spacing:-.022em}
.hero-top{display:flex;align-items:flex-start;justify-content:space-between;gap:1rem 1.5rem}
.gh-badge{display:inline-flex;align-items:center;gap:.5rem;flex-shrink:0;padding:.42rem .78rem;background:#fff;border:1px solid var(--rule);border-radius:4px;color:var(--ink);text-decoration:none;font:500 .84rem/1.2 var(--sans);transition:border-color .14s,color .14s,box-shadow .14s}
.gh-badge:hover{border-color:var(--pen);color:var(--pen);box-shadow:0 1px 4px rgba(33,92,175,.08)}
.gh-badge svg{display:block;flex-shrink:0}
.gh-txt b{font-weight:700}
.gh-txt span{color:var(--ink-2);font-family:var(--code);font-size:.93em}
.gh-badge:hover .gh-txt span{color:var(--pen)}
.lede{margin:.6rem 0 0;color:var(--ink-2);font-size:1.06em;max-width:72rem}
.byline{margin:.35rem 0 0;color:var(--ink-2);font-size:.92em}
.bar{position:sticky;top:0;z-index:10;display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:.5rem 1.5rem;margin:-.4rem -2rem 0;padding:.55rem 2rem;background:rgba(255,255,255,.94);backdrop-filter:blur(6px);border-bottom:1px solid var(--rule)}
nav{display:flex;flex-wrap:wrap;gap:.3rem 1.4rem;font-weight:600}
.ver{display:inline-flex;border:1px solid var(--rule);border-radius:3px;background:#fff;overflow:hidden;font:600 .83rem/1.2 var(--sans)}
.ver a,.ver span{padding:.32rem .68rem;text-decoration:none;color:var(--pen)}
.ver span{background:var(--ink);color:#fff}
.ver a:hover{background:rgba(33,92,175,.08)}
.bar-r{display:flex;flex-wrap:wrap;align-items:center;gap:.5rem 1.2rem}
.sim-lbl{color:var(--ink-2);font-weight:500;margin-right:.15rem}
.sim-btns{display:inline-flex;border:1px solid var(--rule);border-radius:3px;background:#fff;overflow:hidden}
.sim-btns button{appearance:none;border:0;border-left:1px solid var(--rule);background:transparent;color:var(--ink-2);font:600 .83rem/1.2 var(--sans);padding:.32rem .68rem;cursor:pointer;transition:background .12s,color .12s}
.sim-btns button:first-child{border-left:0}
.sim-btns button:hover{color:var(--ink);background:rgba(20,25,31,.04)}
.sim-btns button[aria-pressed="true"]{background:var(--pen);color:#fff}
.sim-btns button[data-set-sim="zest"][aria-pressed="true"]{background:var(--zest);color:#fff}
.v-ng,.v-ze{display:block;line-height:1.38}
.v-ze{color:var(--zest)}
.sb{display:inline-block;width:3.6rem;font:500 .73em/1 var(--code);color:var(--ink-2);letter-spacing:0}
.v-ze .sb{color:var(--zest);opacity:.85}
.page[data-sim="both"] .only-ng,.page[data-sim="both"] .only-ze{display:none}
.page[data-sim="ngspice"] .v-ze,.page[data-sim="ngspice"] .sb,.page[data-sim="ngspice"] .only-ze,.page[data-sim="ngspice"] .only-both,.page[data-sim="ngspice"] .col-ze,.page[data-sim="ngspice"] .meas-hdr{display:none}
.page[data-sim="zest"] .v-ng,.page[data-sim="zest"] .sb,.page[data-sim="zest"] .only-ng,.page[data-sim="zest"] .only-both,.page[data-sim="zest"] .col-ng,.page[data-sim="zest"] .meas-hdr{display:none}
.page[data-sim="zest"] .v-ze{color:inherit}
.cell-row{display:inline-flex;align-items:center;gap:.55rem}
.by{display:inline-block;padding:.1rem .42rem;border-radius:3px;background:#fff;border:1px solid var(--rule);font:500 .76em/1.2 var(--code);color:var(--ink-2);text-decoration:none}
.by:hover{border-color:var(--pen);color:var(--pen)}
.sec,.q{scroll-margin-top:3.6rem}
nav a,.ov a{color:var(--pen);text-decoration:none}
nav a:hover,.ov a:hover{text-decoration:underline}
.sec{margin:1.4rem 0 0;font:650 1.35em/1.2 var(--sans);letter-spacing:-.012em;border-bottom:1.5px solid var(--ink);padding-bottom:.35rem}
.sec small{font:400 .6em/1 var(--sans);color:var(--ink-2);margin-left:.7em}
.id{font:700 1em/1 var(--sans);color:var(--pen);margin-right:.5em}
.m{font-family:var(--math);font-size:1.06em;white-space:nowrap}
.m i,i{font-family:var(--math);font-style:italic}
sub,sup{font-size:.7em;line-height:0}
code{font-family:var(--code);font-size:.82em;color:var(--ink-2)}
table{border-collapse:collapse}
.ov{width:100%;font-size:.94em}
.ov th,.ov td{text-align:left;padding:.38rem .9rem .38rem 0;border-top:1px solid var(--rule);vertical-align:middle;white-space:nowrap}
.ov tr:first-child th,.fac tr:first-child th{font-weight:600;font-size:.86em;color:var(--ink-2);border-top:0;white-space:nowrap}
.fac tr:first-child td{border-top:0}
.ov th a{font-weight:700}
.q{display:grid;grid-template-columns:minmax(38rem,1.85fr) minmax(0,2.35fr);gap:1.6rem;border-top:1.5px solid var(--ink);padding-top:.8rem}
.qhead h3{margin:0 0 .35rem;font:600 1.05em/1.35 var(--sans)}
.qhead p{margin:.4rem 0 0}
.struct{color:var(--ink-2);font-size:.92em}
.struct b{color:var(--ink);font-weight:600}
.fac{width:100%;margin:.7rem 0 0;font-size:.9em}
.fac th,.fac td{text-align:left;padding:.3rem .65rem .3rem 0;border-top:1px solid var(--rule);vertical-align:middle}
.fac td{white-space:nowrap}
.fac td small{font-size:.82em;color:var(--ink-2);font-weight:400}
.fac th{font-weight:400}
.fac th small{display:block;font:400 .8em/1.25 var(--sans);color:var(--ink-2)}
.fac td.op{width:1.4rem;padding-right:.25rem;color:var(--ink-2);font-family:var(--math);text-align:center}
.fac tr.tot th,.fac tr.tot td{border-top:1.5px solid var(--ink);font-weight:700}
.fac tr.tot+tr.tot th,.fac tr.tot+tr.tot td{border-top:1px solid var(--rule)}
.impl h4{margin:0 0 .35rem;font:600 1em/1.2 var(--sans);color:var(--pen)}
.impl h4 span{font-weight:400;font-size:.88em;color:var(--ink-2);margin-left:.5em}
.fig{margin:0;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.5rem}
.fig.recs{grid-template-columns:repeat(3,minmax(0,1fr));margin:.5rem 0}
.pane{position:relative;display:block;aspect-ratio:3/2;background:#fff;border:1px solid var(--rule);border-radius:2px}
.pane:hover{border-color:var(--pen)}
.pane img{position:absolute;inset:0;width:100%;height:100%;object-fit:contain;padding:1.5rem .5rem .65rem}
.tag{position:absolute;top:.4rem;left:.55rem;font-weight:600;font-size:.82em;color:var(--ink-2)}
.an{position:absolute;bottom:.38rem;right:.55rem;left:.55rem;text-align:right;font:.7em/1.15 var(--code);color:var(--ink-2);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
details{margin:.4rem 0 0;font-size:.9em}
summary{cursor:pointer;color:var(--pen);font-weight:600}
details[open] summary{margin-bottom:.3rem}
.meas th{text-align:left;font-weight:400;color:var(--ink-2);padding:.08rem 1rem .08rem 0;white-space:nowrap}
.meas td{padding:.08rem 1.1rem .08rem 0;white-space:nowrap}
.gate{margin:.35rem 0 0;color:var(--ink-2)}
.gate b{color:var(--ink);font-weight:600}
.open{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:.9rem 2rem;margin:0;padding:0;list-style:none}
.open li{border-top:1px solid var(--rule);padding-top:.45rem}
.open b{font-weight:600}
.open p{margin:.25rem 0 0;color:var(--ink-2)}
.methods p,.cite p{margin:.5rem 0 0;color:var(--ink-2);max-width:74rem}
.methods strong,.cite strong{color:var(--ink);font-weight:600}
.cite pre{margin:.5rem 0 0;padding:.65rem .85rem;background:#fff;border:1px solid var(--rule);border-radius:3px;font:400 .8rem/1.5 var(--code);color:var(--ink);overflow-x:auto;max-width:44rem}
@media (max-width:1180px){.q{grid-template-columns:minmax(0,1fr)}.open{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media (max-width:760px){.hero-top{flex-direction:column-reverse;align-items:flex-start}.open{grid-template-columns:minmax(0,1fr)}.ov,.fac{display:block;overflow-x:auto;white-space:nowrap}}
"""

SCRIPT = """<script>
(function(){
  var page = document.querySelector('.page');
  var btns = document.querySelectorAll('[data-set-sim]');
  function apply(mode, pushUrl){
    if (mode !== 'both' && mode !== 'ngspice' && mode !== 'zest') mode = 'both';
    page.setAttribute('data-sim', mode);
    btns.forEach(function(b){
      b.setAttribute('aria-pressed', b.getAttribute('data-set-sim') === mode ? 'true' : 'false');
    });
    if (pushUrl && window.history && history.replaceState) {
      var u = new URL(window.location.href);
      if (mode === 'both') u.searchParams.delete('sim'); else u.searchParams.set('sim', mode);
      history.replaceState(null, '', u.pathname + u.search + u.hash);
    }
    document.querySelectorAll('[data-keep-query]').forEach(function(a){
      a.setAttribute('href', a.getAttribute('data-keep-query') + window.location.search);
    });
  }
  btns.forEach(function(b){
    b.addEventListener('click', function(){ apply(b.getAttribute('data-set-sim'), true); });
  });
  var init = new URLSearchParams(window.location.search).get('sim');
  apply(init || 'both', false);
})();
</script>"""


def main():
    records = {p: record_mod.load_records(p) for p in pdk_mod.PDK_ORDER}
    record_drawing.check()  # no record goes online without a drawing of its current netlist
    bases_by_pdk: dict[str, dict] = {}
    zest_by_pdk: dict[str, dict] = {}
    meta: dict[tuple[str, str], tuple[str, str]] = {}
    active_pdks: list[str] = []
    for p in pdk_mod.PDK_ORDER:
        f = SIM / "out" / p / "baseline.json"
        if not f.is_file() and p == "sky130":
            f = SIM / "out" / "baseline.json"
        if f.is_file():
            bases_by_pdk[p] = json.loads(f.read_text())
            active_pdks.append(p)
            zf = SIM / "out" / p / "baseline_zest.json"
            if zf.is_file():
                zest_by_pdk[p] = json.loads(zf.read_text())
            for q in score_mod.BASELINES:
                rel = score_mod.dut_repo_path(q, p)
                dut_file = ROOT / rel
                author = bases_by_pdk[p].get(q, {}).get("author") or (
                    score_mod.dut_author(dut_file.read_text()) if dut_file.is_file() else "baseline"
                )
                meta[(p, q)] = (author, rel)

    pdk_hdr = "".join(f"<th>{pdk_mod.PDKS[p].short_label}</th>" for p in active_pdks)
    ov_rows = []
    for qtuple in QUESTIONS:
        qid = qtuple[0]
        metric, fmt = qtuple[7]
        cells = []
        for p in active_pdks:
            rec = modern.current_record(records, p, qid)
            link = modern.holder(rec["author"], f"sim/records/{p}/{qid}.sp") if rec else modern.holder(*meta[(p, qid)])
            cells.append(modern.board_cell(metric, fmt, bases_by_pdk[p][qid], zest_by_pdk.get(p, {}).get(qid), rec, link))
        ov_rows.append(
            f'<tr><th><a href="#{qid.lower()}">{qid}</a></th><td>{CIRCUIT[qid]}</td>'
            f'<td>{GOAL[qid]}</td>{"".join(cells)}</tr>'
        )
    ov_html = (
        f'<table class="ov"><tr><th></th><th>Circuit</th><th>Goal</th>{pdk_hdr}</tr>'
        + "".join(ov_rows)
        + "</table>"
    )

    groups = "".join(question_html(qt, bases_by_pdk, zest_by_pdk, meta, active_pdks) for qt in QUESTIONS)
    methods = (SITE / "methods.html").read_text().replace('<p class="rules">', "<p>")
    open_qs = (SITE / "open_questions.html").read_text().strip()
    pdk_list = " · ".join(pdk_mod.PDKS[p].short_label for p in active_pdks)

    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Analog and Mixed-Signal Circuit Design Grand Challenges</title>
<link rel="icon" type="image/svg+xml" href="../favicon.svg">
<meta name="description" content="Open-ended fundamental problems in analog and mixed-signal circuit design across three open foundry PDKs (SKY130, IHP SG13G2, GF180MCU) on ngspice and Zest.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="{FONTS}">
<style>
{CSS}{modern.HOLDER_CSS}.ov tr:first-child th:nth-child(n+4){{padding-left:1rem}}
</style>
</head>
<body>
<main class="page" data-sim="both">
  <header>
    <div class="hero-top">
      <h1>Analog and Mixed-Signal Circuit Design Grand Challenges</h1>
      <a class="gh-badge" href="{GITHUB}" target="_blank" rel="noopener" aria-label="ETH-EECIS/ams-grand-challenges on GitHub" title="View ETH-EECIS/ams-grand-challenges on GitHub">
        <svg viewBox="0 0 16 16" width="20" height="20" aria-hidden="true"><path fill="currentColor" d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27s1.36.09 2 .27c1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.01 8.01 0 0 0 16 8c0-4.42-3.58-8-8-8Z"/></svg>
        <span class="gh-txt"><b>ETH-EECIS</b><span>/ams-grand-challenges</span></span>
      </a>
    </div>
    <p class="lede">Open-ended, fundamental problems in analog and mixed-signal circuit design. Each runnable question fixes a testbench around a black-box <code>.subckt DUT</code>; only the circuit inside is designed. Legal circuits that pass every PVT, Monte Carlo, and functional gate compete directly on the physical figure of merit across three open foundry PDKs (<strong>{pdk_list}</strong>) with both <strong>ngspice</strong> and <strong>Zest</strong> reported as reference, and every netlist records its author (<code>baseline</code> for the initial reference designs, or the AI agent / human designer that sets a new record).</p>
  </header>
  <div class="bar">
    <nav><a href="#questions">Runnable challenges (10 × {len(active_pdks)} PDKs)</a><a href="#open">Open questions (Q9–Q15)</a><a href="#methods">Methods</a><a href="#citation">Citation</a></nav>
    <div class="bar-r">
      <div><span class="sim-lbl">Simulator:</span> <span class="sim-btns" role="group" aria-label="Reference simulator"><button type="button" data-set-sim="both" aria-pressed="true">Both</button><button type="button" data-set-sim="ngspice" aria-pressed="false">ngspice</button><button type="button" data-set-sim="zest" aria-pressed="false">Zest</button></span></div>
      <div class="ver" role="group" aria-label="Site version"><a href="../" data-keep-query="../">New</a><span>Classic</span></div>
    </div>
  </div>

  <h2 class="sec" id="questions">Runnable challenges<small>fixed testbench, physical figure of merit &amp; attributed netlists · {pdk_list} · {sim_label_html()}</small></h2>
  {ov_html}
{groups}
  <h2 class="sec" id="open">Open questions<small>fundamental architectural &amp; theoretical problems</small></h2>
  {open_qs}

  <details class="methods" id="methods" open><summary>Methods and rules</summary>
{methods}  </details>

  <section class="cite" id="citation">
    <h2 class="sec">Citation<small>Zhishuai Zhang, Oscar Toomey, Taekwang Jang · ETH Zurich</small></h2>
    <pre>@misc{{zhang2026ams,
  title  = {{AMS Grand Challenges}},
  author = {{Zhang, Zhishuai and Toomey, Oscar and Jang, Taekwang}},
  year   = {{2026}},
  url    = {{https://grand-challenges.chip-arena.com}}
}}</pre>
  </section>
</main>
{SCRIPT}
</body>
</html>
"""
    new_page = modern.render(
        sys.modules[__name__],
        bases_by_pdk,
        zest_by_pdk,
        meta,
        active_pdks,
        (SITE / "methods.html").read_text(),
        open_qs,
        records,
    )
    (SITE / "classic").mkdir(exist_ok=True)
    for out, text in ((SITE / "index.html", new_page), (SITE / "classic" / "index.html", page)):
        out.write_text(text)
        print("wrote", out.relative_to(ROOT), len(text), "bytes", f"({len(active_pdks)} PDKs)")


if __name__ == "__main__":
    main()
