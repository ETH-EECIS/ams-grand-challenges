#!/usr/bin/env python3
"""Build site/index.html from measured SKY130 baselines and site/ static sections.

    python3 site/build_page.py
"""

from __future__ import annotations

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
SIM = ROOT / "sim"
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


def signed(x):
    return f"{x:+.2f}".replace("-", "−")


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
V2E = U("V", 2, "fJ", 1e-15)
T2P = U("s", 2, "µW", 1e-6)


def fmt_sin_p(v):
    """Format S_in * P (V^2*W/Hz) in (nV/sqrt(Hz))^2 * mW (= 1e-21 V^2*W/Hz)."""
    if v is None or not math.isfinite(v):
        return "–"
    return f"{num(v / 1e-21)} (nV/√Hz)<sup>2</sup>·mW"


def fmt_sin_rms(r):
    f1, f2 = r["noise_band_Hz"]
    s = r["vn_rms_V"] / math.sqrt(f2 - f1)
    return f"({si(s, 'V/√Hz')})<sup>2</sup>"


def gates_of(folder: Path):
    src = (folder / "score.py").read_text()
    a = src.index("AMP_GATES =")
    b = src.index("\n}\n", src.index("QUESTIONS = {")) + 3
    ns = {}
    exec(src[a:b], ns)
    return {q: s["gates"] for q, s in ns["QUESTIONS"].items()}


def gate_text(gates):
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
        pvt.append("settles within ±2 % (±50 mV &amp; ±200 mV, 4 cycles)")
    if "cm_err_max_pvt_V" in g:
        pvt.append(f"|<i>V</i><sub>cm,out</sub> − 0.9 V| ≤ {si(one('cm_err_max_pvt_V'), 'V')}")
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
        parts.append(f"monotonic tuning ≥ {one('tuning_span') * 100:g} % over ±0.1 V")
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


AMP_TB = "1.8 V supply, 1 µA into IB, 0.9 V through 50 Ω on INP (metered), 1 GH / 1 F DC loop OUT→INN, 2 pF load, plus CMRR bench"
AMP_CLK_TB = "1.8 V supply, 100 MHz CLK through 50 Ω, differential SC ×2 stage (CS=200 fF, CF=100 fF, CL=200 fF), inputs & VCM through 50 Ω (all 5 sources metered)"
COMP_TB = "1.8 V supply, 500 MHz clock through 50 Ω, inputs 0.9 V ± 0.5 mV through 1 kΩ, 5 fF on each output"
PD_TB = "1.8 V supply, 50 MHz reference through 50 Ω, 50 MHz VCO sine 0.9 ± 0.3 V through 1 kΩ, OUT at 0.9 V through 50 Ω, 10 µA from IB"
VCO_TB = "1.8 V supply, 0.9 V through 50 Ω on VCTRL, 10 fF load on OUT; ideal inductors (0.2–20 nH) get Q = 10 at 2.1 GHz"
OSC_TB = "1.8 V supply, 50 fF load on OUT; 5 process corners × 13 temperatures (−40 to 125 °C), ±10 % supply"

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
    ("Tuning, swing", lambda r: f"{r['tuning_span'] * 100:.0f} % over ±0.1 V, {si(r['swing_V'], 'V')}"),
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

PREVIOUS = {
    "amp": "five-transistor OTA",
    "comp": "StrongARM latch, initial sizing",
    "pd": "sampling PD, initial sizing",
    "vco": "current-starved ring oscillator",
    "osc": "three-stage RC ring",
}

QUESTIONS = [
    ("Q1", f'Continuous-time amplifier that maximises <span class="m">{FU}/<i>P</i></span>', "amp", "amp_sky130", AMP_TB,
     "Current-reuse OTA: stacked PMOS and NMOS input pairs sharing one bias current", ".ac .noise · CMRR · PVT",
     ("fu_per_P_Hz_per_W", lambda v: f"{v / 1e12:.3g} MHz/µW"), AMP_M),
    ("Q1c", 'Clocked / dynamic amplifier that minimises <span class="m"><i>T</i><sub>settle</sub>·<i>E</i>/cycle</span>', "amp_clk", "amp_clk_sky130", AMP_CLK_TB,
     "Clock-gated differential current-reuse OTA with resistive CMFB in a 100 MHz SC ×2 stage", ".tran (4 cycles) · PVT · LPTV",
     ("TsE_sJ", TDE), AMP_CLK_M),
    ("Q2", 'Continuous-time amplifier that minimises <span class="m"><i>S</i><sub>in</sub>·<i>P</i></span>', "amp", "amp_sky130", AMP_TB,
     "Current-reuse OTA: band-averaged input-referred noise PSD (1 MHz to πf_u/2) × power", ".ac .noise · CMRR · PVT",
     ("S_in_P_V2W_per_Hz", fmt_sin_p), [("Input noise", lambda r: si(r["vn_rms_V"], "V") + " rms")] + AMP_M[:3]),
    ("Q2c", 'Clocked / dynamic amplifier that minimises <span class="m"><i>v</i><sub>n,rms</sub><sup>2</sup>·<i>E</i>/cycle</span>', "amp_clk", "amp_clk_sky130", AMP_CLK_TB,
     "Clock-gated differential current-reuse OTA with resistive CMFB in a 100 MHz SC ×2 stage", ".tran + LPTV noise · PVT",
     ("v2E_V2J", V2E), AMP_CLK_M),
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
     "RC relaxation oscillator: comparator with resistive hysteresis and TC-compensated poly divider", ".tran · 5 corners × 13 temps",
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
STRUCT = {"Q1": "current-reuse OTA", "Q1c": "clock-gated diff. CR-OTA", "Q2": "current-reuse OTA",
          "Q2c": "clock-gated diff. CR-OTA", "Q3": "StrongARM (T·E sizing)",
          "Q4": "StrongARM (v²·E sizing)", "Q5": "sampling PD", "Q6": "LC VCO, resistor tail",
          "Q7": "LC VCO, resistor tail", "Q8": "TC-compensated RC relaxation osc."}

I = lambda x: f"<i>{x}</i>"
FACTORS = {
    "Q1": [(f"{FU}", "", "unity-gain frequency into 2 pF", lambda r: U("Hz")(r["fu_Hz"])),
           (I("P"), "÷", "total power, bias included", lambda r: U("W")(r["P_W"])),
           (f"{FU}/{I('P')}", "=", "", lambda r: f"{r['fu_per_P_Hz_per_W'] / 1e12:.3g} MHz/µW")],
    "Q1c": [(f"{I('T')}<sub>settle</sub>", "", "worst ±2 % settling time (±50 mV & ±200 mV)", lambda r: U("s")(r["T_settle_s"])),
            (I("E"), "×", "worst-cycle energy (all 5 external sources)", lambda r: U("J")(r["E_J"])),
            (f"{I('T')}<sub>settle</sub>·{I('E')}", "=", "", lambda r: TDE(r["TsE_sJ"]))],
    "Q2": [(f"{I('S')}<sub>in</sub>", "", f"band-avg. input noise PSD, 1 MHz to π{FU}/2", fmt_sin_rms),
           (I("P"), "×", "total power, bias & input included", lambda r: U("W")(r["P_W"])),
           (f"{I('S')}<sub>in</sub>·{I('P')}", "=", "proportional to PEF = NEF²·VDD", lambda r: fmt_sin_p(r["S_in_P_V2W_per_Hz"]))],
    "Q2c": [(f"{I('v')}<sub>n,rms</sub><sup>2</sup>", "", "LPTV sampled input noise (10 kHz to 50 MHz)", lambda r: U("V", square=True)(r["vn_in_rms_V"])),
            (I("E"), "×", "worst-cycle energy (all 5 external sources)", lambda r: U("J")(r["E_J"])),
            (f"{I('v')}<sub>n,rms</sub><sup>2</sup>·{I('E')}", "=", "", lambda r: V2E(r["v2E_V2J"]))],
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
            lambda r: f"{20 * math.log10(r['f0_Hz'] / 1e6):.1f} dB <small>({si(r['f0_Hz'], 'Hz')})</small>"),
           (I("P"), "+", f"10 log({I('P')}/1 mW)", lambda r: f"{10 * math.log10(r['P_W'] / 1e-3):.1f} dB <small>({si(r['P_W'], 'W')})</small>".replace("-", "−")),
           ("FoM", "=", "", lambda r: db(r["FoM_dB"]))],
    "Q7": [("PN<sub>flicker</sub>", "", "1/<i>f</i><sup>3</sup> part at 1 MHz (tt 27 °C)", lambda r: dbc(r["L_flicker_1MHz_dBc"])),
           (f"{I('f')}<sub>osc</sub>", "−", f"20 log({I('f')}<sub>osc</sub>/1 MHz)",
            lambda r: f"{20 * math.log10(r['f0_Hz'] / 1e6):.1f} dB <small>({si(r['f0_Hz'], 'Hz')})</small>"),
           (I("P"), "+", f"10 log({I('P')}/1 mW)", lambda r: f"{10 * math.log10(r['P_W'] / 1e-3):.1f} dB <small>({si(r['P_W'], 'W')})</small>".replace("-", "−")),
           ("FoM<sub>1/f³</sub>", "=", "worst over (tt, sf, fs) at 27 °C", lambda r: db(r["FoM_flicker_worst_dB"]))],
    "Q8": [(f"{I('f')}<sub>max</sub>", "", "highest frequency at tt, −40 to 125 °C", lambda r: U("Hz", digits=6)(max(r["f_vs_T_Hz"].values()))),
           (f"{I('f')}<sub>min</sub>", "−", "lowest frequency at tt", lambda r: U("Hz", digits=6)(min(r["f_vs_T_Hz"].values()))),
           (f"{I('f')}<sub>27 °C</sub>", "÷", "frequency at tt, 27 °C", lambda r: U("Hz", digits=6)(r["f27_Hz"])),
           (f"{I('T')}<sub>range</sub>", "÷", "temperature range", lambda r: "165 °C"),
           (f"max<sub>corner</sub> Δ{I('f')}/{I('T')}<sub>range</sub>", "=", "worst over tt, ss, ff, sf, fs", lambda r: f"{r['TC_worst_corners_ppm_per_C']:.1f} ppm/°C")],
}


def score_val(metric_value, base_value, metric):
    if metric.endswith("_dB"):
        return (base_value - metric_value) / 10
    if metric == "fu_per_P_Hz_per_W":
        return math.log10(metric_value / base_value)
    return math.log10(base_value / metric_value)


def factor_table(q, r):
    rows = []
    for sym, op, desc, fn in FACTORS[q]:
        total = op == "="
        rows.append(
            f'<tr{" class=\"tot\"" if total else ""}><td class="op">{op}</td>'
            f'<th><span class="m">{sym}</span>{f"<small>{desc}</small>" if desc else ""}</th>'
            f"<td>{fn(r)}</td></tr>"
        )
    return f'<table class="fac"><tr><td></td><th></th><th>SKY130</th></tr>{"".join(rows)}</table>'


def question_html(qtuple, base, prev_all, gates):
    qid, title, bench, folder, tb, dut, an, (metric, fmt), measured = qtuple
    r = base[qid]
    mrows = "".join(f"<tr><th>{lab}</th><td>{fn(r)}</td></tr>" for lab, fn in measured)
    prev = ""
    t = prev_all.get(bench)
    if t and metric in t and t[metric] is not None and math.isfinite(t[metric]) and t[metric] != r[metric]:
        prev = (
            f'<p class="gate"><b>Previous textbook baseline</b> {PREVIOUS[bench]}: {fmt(t[metric])}, '
            f"score {signed(score_val(t[metric], r[metric], metric))}</p>"
        )
    return f"""  <section class="q" id="{qid.lower()}">
    <div class="qhead">
      <h3><span class="id">{qid}</span>{title}</h3>
      <p class="struct"><b>Baseline</b> {dut}</p>
      {factor_table(qid, r)}
    </div>
    <div class="impls">
      <div class="impl">
        <h4>SKY130<span>ngspice</span></h4>
        <figure class="fig"><a class="pane" href="canvas/{folder}/answer.svg" target="_blank" rel="noopener" title="Testbench: {tb}"><img src="canvas/{folder}/answer.svg" alt="Testbench: {tb}" loading="lazy"><span class="tag">Testbench</span><span class="an">{an}</span></a><a class="pane" href="canvas/{folder}/cell-DUT.svg" target="_blank" rel="noopener" title="Baseline: {dut}"><img src="canvas/{folder}/cell-DUT.svg" alt="Baseline: {dut}" loading="lazy"><span class="tag">Baseline</span></a></figure>
        <details><summary>All measurements and gates</summary><table class="meas">{mrows}</table><p class="gate"><b>Gates</b> {gate_text(gates[qid])}</p>{prev}</details>
      </div>
    </div>
  </section>
"""


FONTS = "https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400&family=STIX+Two+Text:ital@0;1&display=swap"
CSS = """:root{
  --paper:#F6F7F2; --rule:#D3D9CB; --ink:#1B2420; --ink-2:#56625B; --pen:#1F4FB8;
  --sans:"Inter","Helvetica Neue",Arial,sans-serif;
  --math:"STIX Two Text","Times New Roman",serif;
  --code:"JetBrains Mono",ui-monospace,Menlo,monospace;
}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);font:400 .95rem/1.55 var(--sans);-webkit-font-smoothing:antialiased;font-variant-numeric:tabular-nums}
.page{max-width:100rem;margin:0 auto;padding:2.2rem 2rem 3rem;display:flex;flex-direction:column;gap:1.4rem}
h1{font:700 clamp(1.8rem,3vw,2.4rem)/1.12 var(--sans);margin:0;letter-spacing:-.022em}
.lede{margin:.6rem 0 0;color:var(--ink-2);font-size:1.06em;max-width:64rem}
.byline{margin:.35rem 0 0;color:var(--ink-2);font-size:.92em}
.bar{position:sticky;top:0;z-index:10;display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:.5rem 1.5rem;margin:-.4rem -2rem 0;padding:.55rem 2rem;background:rgba(246,247,242,.94);backdrop-filter:blur(6px);border-bottom:1px solid var(--rule)}
nav{display:flex;flex-wrap:wrap;gap:.3rem 1.4rem;font-weight:600}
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
.ov{width:100%;font-size:.95em}
.ov th,.ov td{text-align:left;padding:.35rem 1rem .35rem 0;border-top:1px solid var(--rule);vertical-align:baseline}
.ov tr:first-child th,.fac tr:first-child th{font-weight:600;font-size:.88em;color:var(--ink-2);border-top:0}
.ov th a{font-weight:700}
.q{display:grid;grid-template-columns:minmax(30rem,1.45fr) minmax(0,3fr);gap:1.6rem;border-top:1.5px solid var(--ink);padding-top:.8rem}
.qhead h3{margin:0 0 .35rem;font:600 1.05em/1.35 var(--sans)}
.qhead p{margin:.4rem 0 0}
.struct{color:var(--ink-2);font-size:.92em}
.struct b{color:var(--ink);font-weight:600}
.fac{width:100%;margin:.7rem 0 0;font-size:.95em}
.fac th,.fac td{text-align:left;padding:.28rem .8rem .28rem 0;border-top:1px solid var(--rule);vertical-align:baseline}
.fac td{white-space:nowrap}
.fac td small{font-size:.82em;color:var(--ink-2);font-weight:400}
.fac th{font-weight:400}
.fac th small{display:block;font:400 .8em/1.25 var(--sans);color:var(--ink-2)}
.fac td.op{width:1.6rem;padding-right:.3rem;color:var(--ink-2);font-family:var(--math);text-align:center}
.fac tr.tot th,.fac tr.tot td{border-top:1.5px solid var(--ink);font-weight:700}
.fac tr.tot+tr.tot th,.fac tr.tot+tr.tot td{border-top:1px solid var(--rule)}
.impl h4{margin:0 0 .35rem;font:600 1em/1.2 var(--sans);color:var(--pen)}
.impl h4 span{font-weight:400;font-size:.9em;color:var(--ink-2);margin-left:.5em}
.fig{margin:0;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.5rem}
.pane{position:relative;display:block;aspect-ratio:3/2;background:#fff;border:1px solid var(--rule);border-radius:2px}
.pane:hover{border-color:var(--pen)}
.pane img{position:absolute;inset:0;width:100%;height:100%;object-fit:contain;padding:1.5rem .5rem .6rem}
.tag{position:absolute;top:.4rem;left:.55rem;font-weight:600;font-size:.82em;color:var(--ink-2)}
.an{position:absolute;bottom:.4rem;right:.55rem;font:.72em/1 var(--code);color:var(--ink-2)}
details{margin:.45rem 0 0;font-size:.92em}
summary{cursor:pointer;color:var(--pen);font-weight:600}
details[open] summary{margin-bottom:.3rem}
.meas th{text-align:left;font-weight:400;color:var(--ink-2);padding:.05rem 1rem .05rem 0;white-space:nowrap}
.meas td{padding:.05rem 0}
.gate{margin:.35rem 0 0;color:var(--ink-2)}
.gate b{color:var(--ink);font-weight:600}
.open{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:.9rem 2rem;margin:0;padding:0;list-style:none}
.open li{border-top:1px solid var(--rule);padding-top:.45rem}
.open b{font-weight:600}
.open p{margin:.25rem 0 0;color:var(--ink-2)}
.methods p{margin:.5rem 0 0;color:var(--ink-2);max-width:72rem}
.methods strong{color:var(--ink);font-weight:600}
@media (max-width:1100px){.q{grid-template-columns:minmax(0,1fr)}.open{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media (max-width:760px){.open{grid-template-columns:minmax(0,1fr)}.ov{display:block;overflow-x:auto;white-space:nowrap}}
"""


def main():
    base = json.loads((SIM / "out/baseline.json").read_text())
    prev = json.loads((SIM / "out/baseline_textbook.json").read_text()) if (SIM / "out/baseline_textbook.json").exists() else {}
    gates = gates_of(SIM)

    ov_rows = []
    for qtuple in QUESTIONS:
        qid = qtuple[0]
        metric, fmt = qtuple[7]
        ov_rows.append(
            f'<tr><th><a href="#{qid.lower()}">{qid}</a></th><td>{CIRCUIT[qid]}</td>'
            f'<td>{GOAL[qid]}</td><td>{STRUCT[qid]}</td><td>{fmt(base[qid][metric])}</td></tr>'
        )
    ov_html = (
        '<table class="ov"><tr><th></th><th>Circuit</th><th>Goal</th>'
        '<th>Best-known baseline (score 0)</th><th>Baseline value</th></tr>'
        + "".join(ov_rows)
        + "</table>"
    )

    groups = "".join(question_html(qt, base, prev, gates) for qt in QUESTIONS)
    methods = (SITE / "methods.html").read_text().replace('<p class="rules">', "<p>")
    open_qs = (SITE / "open_questions.html").read_text().strip()

    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Analog and Mixed-Signal Circuit Design Grand Challenges</title>
<meta name="description" content="Open-ended fundamental problems in analog and mixed-signal circuit design, with fixed SKY130 testbenches, LPTV noise scorers, and Harbor evaluation tasks.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="{FONTS}">
<style>
{CSS}</style>
</head>
<body>
<main class="page">
  <header>
    <h1>Analog and Mixed-Signal Circuit Design Grand Challenges</h1>
    <p class="lede">Open-ended, fundamental problems in analog and mixed-signal circuit design. Each runnable question fixes a testbench around a black-box DUT; only the box is designed. The baseline is the best verified structure so far and scores 0; score is log<sub>10</sub> of the improvement over it. Everything runs on open tools: SKY130 with ngspice.</p>
    <p class="byline">Questions Q1–Q8 (including clocked amplifier variants Q1c, Q2c) authored by <strong>Taekwang Jang</strong> (ETH Zurich).</p>
  </header>
  <div class="bar">
    <nav><a href="#questions">Runnable challenges (Q1–Q8, Q1c–Q2c)</a><a href="#open">Open questions (Q9–Q15)</a><a href="#methods">Methods</a></nav>
  </div>

  <h2 class="sec" id="questions">Runnable challenges<small>fixed testbench, best-known baseline and scorer · SKY130, ngspice</small></h2>
  {ov_html}
{groups}
  <h2 class="sec" id="open">Open questions<small>fundamental architectural &amp; theoretical problems</small></h2>
  {open_qs}

  <details class="methods" id="methods" open><summary>Methods and rules</summary>
{methods}  </details>
</main>
</body>
</html>
"""
    (SITE / "index.html").write_text(page)
    print("wrote", (SITE / "index.html").relative_to(ROOT), len(page), "bytes")


if __name__ == "__main__":
    main()
