"""Measure DUTs on Zest (zest-mlir) with the same testbenches and gates as bench.py uses on ngspice.

    python3 zest.py baseline [--pdk sky130|ihp_sg13g2|gf180] [Q1c Q3 ...]
    python3 zest.py record   [--pdk ...] [Q1 ...]

`baseline` writes out/<pdk>/baseline_zest.json; `record` adds a `zest` entry to the current record of each
question in out/<pdk>/records.json. Analyses are native: DC, AC, noise, transient, PSS with sampled or
cycle-coherent PNoise, and autonomous-oscillator (PPV) phase noise.

Environment: ZEST_BIN (zest-sim executable), ZEST_MODELS (its models folder), ZEST_PDK_ROOT (folder with
sky130/continuous, ihp-sg13g2 and gf180mcuD), ZEST_CACHE (compiled-model cache), ZEST_WORKERS (default 12).
"""

import csv
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from bench import DATA_SIGNS, F_CLK, F_CLK_AMP, data_pwl
from pdk import CORNERS, PDKS, PDK_ORDER, _spice_num, prepare_dut, set_pdk
from score import BASELINES, baseline_dut_path, dut_author, questions_for_pdk, score

SIM = Path(__file__).resolve().parent
ZEST = os.environ.get("ZEST_BIN", "zest-sim")
MODELS = os.environ.get("ZEST_MODELS", "models")
PDK_ROOT = os.environ.get("ZEST_PDK_ROOT", "/opt/pdk")
XDG_CACHE = os.environ.get("ZEST_CACHE", os.path.join(tempfile.gettempdir(), "zest-cache"))
RUN_TMP = os.environ.get("AMS_WORK", os.path.join(tempfile.gettempdir(), "zest-ams-work"))
WORKERS = int(os.environ.get("ZEST_WORKERS", "12"))

NAN = float("nan")
F_LO = 1e4
PVT = [(c, t) for c in CORNERS for t in (-40, 27, 125)]
OSC_TEMPS = (-40, -25, -10, 5, 20, 27, 35, 50, 65, 80, 95, 110, 125)


def is_fin(x):
    return x is not None and isinstance(x, (int, float)) and math.isfinite(x)


def worst(vals, fn=min):
    v = [float(x) for x in vals]
    return NAN if not v or any(not math.isfinite(x) for x in v) else float(fn(v))


_SKY130_RAW_FILES = (
    "parameters_fet_tt.spice",
    "parameters_res_nom.spice",
    "parameters_cap_nom.spice",
    "models_global.spice",
    "models_fet.spice",
    "models_bjt.spice",
    "models_diodes.spice",
    "models_resistors.spice",
    "models_capacitors.spice",
)


def pdk_header(pdk_name: str, corner) -> str:
    is_mm = isinstance(corner, tuple) and corner[0] == "mm"
    if pdk_name == "sky130":
        d = f"{PDK_ROOT}/sky130/continuous"
        if is_mm:
            inc = "\n".join(f'.include "{d}/{fn}"' for fn in _SKY130_RAW_FILES)
            return (
                f".option seed={int(corner[1])}\n"
                ".param MC_MM_SWITCH=1\n"
                ".param MC_PR_SWITCH=0\n"
                ".param corner_factor=1\n"
                ".param process_mc_factor=1\n"
                ".param mismatch_factor=1\n"
                f"{inc}\n"
            )
        return f'.lib "{d}/sky130.lib.spice" {corner}\n'
    if pdk_name == "ihp_sg13g2":
        va = f"{PDK_ROOT}/ihp-sg13g2/libs.tech/verilog-a"
        m = f"{PDK_ROOT}/ihp-sg13g2/libs.tech/ngspice/models"
        hdls = (
            f'.hdl "{va}/psp103/psp103.va"\n'
            f'.hdl "{va}/r3_cmc/r3_cmc.va"\n'
            f'.hdl "{va}/mosvar/mosvar.va"\n'
            f'.hdl "{va}/cap_cmomi/cap_cmomi.va"\n'
            f'.hdl "{va}/cap_cmomf/cap_cmomf.va"\n'
        )
        if is_mm:
            return (
                f".option seed={int(corner[1])}\n"
                f"{hdls}"
                f'.lib "{m}/cornerMOSlv.lib" mos_tt_mismatch\n'
                f'.lib "{m}/cornerMOShv.lib" mos_tt_mismatch\n'
                f'.lib "{m}/cornerRES.lib" res_typ_mismatch\n'
                f'.lib "{m}/cornerCAP.lib" cap_typ_mismatch\n'
                f'.lib "{m}/cornerHBT.lib" hbt_typ_mismatch\n'
                f'.lib "{m}/cornerMOSCAP.lib" moscap_tt_mismatch\n'
            )
        res_sec = {"tt": "res_typ", "ss": "res_wcs", "ff": "res_bcs", "sf": "res_typ", "fs": "res_typ"}[corner]
        cap_sec = {"tt": "cap_typ", "ss": "cap_wcs", "ff": "cap_bcs", "sf": "cap_typ", "fs": "cap_typ"}[corner]
        hbt_sec = {"tt": "hbt_typ", "ss": "hbt_wcs", "ff": "hbt_bcs", "sf": "hbt_typ", "fs": "hbt_typ"}[corner]
        return (
            f"{hdls}"
            f'.lib "{m}/cornerMOSlv.lib" mos_{corner}\n'
            f'.lib "{m}/cornerMOShv.lib" mos_{corner}\n'
            f'.lib "{m}/cornerRES.lib" {res_sec}\n'
            f'.lib "{m}/cornerCAP.lib" {cap_sec}\n'
            f'.lib "{m}/cornerHBT.lib" {hbt_sec}\n'
            f'.lib "{m}/cornerMOSCAP.lib" moscap_tt\n'
        )
    if pdk_name == "gf180":
        ng = f"{PDK_ROOT}/gf180mcuD/libs.tech/ngspice"
        sm = f"{ng}/sm141064.ngspice"
        if is_mm:
            return (
                f".option seed={int(corner[1])}\n"
                f'.include "{ng}/design.ngspice"\n'
                ".param sw_stat_mismatch=1\n"
                f'.lib "{sm}" typical\n'
                f'.lib "{sm}" res_typical\n'
                f'.lib "{sm}" mimcap_typical\n'
                f'.lib "{sm}" moscap_typical\n'
            )
        mos_sec = {"tt": "typical", "ss": "ss", "ff": "ff", "sf": "sf", "fs": "fs"}[corner]
        res_sec = {"tt": "res_typical", "ss": "res_ss", "ff": "res_ff", "sf": "res_typical", "fs": "res_typical"}[corner]
        cap_sec = {"tt": "mimcap_typical", "ss": "mimcap_ss", "ff": "mimcap_ff", "sf": "mimcap_typical", "fs": "mimcap_typical"}[corner]
        mcap_sec = {"tt": "moscap_typical", "ss": "moscap_ss", "ff": "moscap_ff", "sf": "moscap_typical", "fs": "moscap_typical"}[corner]
        return (
            f'.include "{ng}/design.ngspice"\n'
            f'.lib "{sm}" {mos_sec}\n'
            f'.lib "{sm}" {res_sec}\n'
            f'.lib "{sm}" {cap_sec}\n'
            f'.lib "{sm}" {mcap_sec}\n'
        )
    raise ValueError(pdk_name)


def fixed_q(text: str, f=2.1e9, q=10.0) -> str:
    out = []
    for line in text.splitlines():
        t = line.split()
        if t and t[0][0].lower() == "l" and len(t) >= 4:
            val = _spice_num(t[3].split("=")[-1])
            extra = [tok for tok in t[4:] if tok.lower().startswith("m=")]
            mid = f"{t[0].lower()}_q"
            r_val = 2 * math.pi * f * val / q
            out.append(" ".join([t[0], t[1], mid] + t[3:]))
            out.append(" ".join([f"R{t[0]}_q", mid, t[2], f"{r_val:.6g}"] + extra))
        else:
            out.append(line)
    return "\n".join(out) + "\n"


def read_csv_cols(path: str) -> dict[str, list[float]]:
    with open(path) as f:
        reader = csv.reader(f)
        header = [h.strip().lower() for h in next(reader)]
        cols = {h: [] for h in header}
        for row in reader:
            if not row:
                continue
            for h, val in zip(header, row):
                if h == "analysis":
                    cols[h].append(val)
                else:
                    cols[h].append(float(val) if val != "" else NAN)
    return cols


def run_zest(deck_text: str, threads: int = 2, timeout: int = 600) -> tuple[int, str, dict[str, dict]]:
    os.makedirs(XDG_CACHE, exist_ok=True)
    os.makedirs(RUN_TMP, exist_ok=True)
    d = tempfile.mkdtemp(prefix="z-", dir=RUN_TMP)
    deck_path = os.path.join(d, "deck.sp")
    with open(deck_path, "w") as f:
        f.write(deck_text)
    env = dict(os.environ)
    env["XDG_CACHE_HOME"] = XDG_CACHE
    env["ZEST_THREADS"] = str(threads)
    try:
        p = subprocess.run(
            [ZEST, "--models", MODELS, "-w", "-q", "deck.sp"],
            cwd=d,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
        rc, log = p.returncode, p.stdout
    except subprocess.TimeoutExpired:
        rc, log = -1, "TIMEOUT"
    out = {}
    for fn in os.listdir(d):
        if fn.endswith(".csv"):
            # deck.dc.csv -> "dc", deck.tran.tr.csv -> "tran.tr", deck.pnoise.pn.csv -> "pnoise.pn"
            key = fn[len("deck."):-len(".csv")]
            try:
                out[key] = read_csv_cols(os.path.join(d, fn))
            except Exception as e:
                log += f"\ncsv err {fn}: {e}"
    shutil.rmtree(d, ignore_errors=True)
    return rc, log, out


def run_batch(items, fn, workers=10):
    with ThreadPoolExecutor(max_workers=min(workers, WORKERS)) as ex:
        return list(ex.map(fn, items))


# ---- Numerical waveform & spectrum helpers (matching ams-grand-challenges/sim/measure.py) ----

def trapz(y, x) -> float:
    return sum(0.5 * (y[k] + y[k + 1]) * (x[k + 1] - x[k]) for k in range(len(x) - 1))


def interp1(xq: float, xs: list[float], ys: list[float]) -> float:
    n = len(xs)
    if xq <= xs[0]:
        return ys[0]
    if xq >= xs[-1]:
        return ys[-1]
    lo, hi = 0, n - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if xs[mid] <= xq:
            lo = mid
        else:
            hi = mid
    dx = xs[hi] - xs[lo]
    if dx <= 0:
        return ys[lo]
    w = (xq - xs[lo]) / dx
    return ys[lo] * (1.0 - w) + ys[hi] * w


def interp_vec(xqs: list[float], xs: list[float], ys: list[float]) -> list[float]:
    out, j, n = [], 0, len(xs)
    for x in xqs:
        if x <= xs[0]:
            out.append(ys[0])
            continue
        if x >= xs[-1]:
            out.append(ys[-1])
            continue
        while j + 1 < n and xs[j + 1] < x:
            j += 1
        dx = xs[j + 1] - xs[j]
        w = (x - xs[j]) / dx if dx > 0 else 0.0
        out.append(ys[j] * (1.0 - w) + ys[j + 1] * w)
    return out


def integral(t: list[float], y: list[float], t1: float, t2: float) -> float:
    y1, y2 = interp1(t1, t, y), interp1(t2, t, y)
    xs, ys = [t1], [y1]
    for tk, yk in zip(t, y):
        if t1 < tk < t2:
            xs.append(tk)
            ys.append(yk)
    xs.append(t2)
    ys.append(y2)
    return trapz(ys, xs)


def crossings(t: list[float], y: list[float], level: float, rising: bool = True, t_after: float = -1e30) -> list[float]:
    out = []
    for k in range(len(t) - 1):
        if t[k + 1] <= t_after:
            continue
        y0, y1 = y[k] - level, y[k + 1] - level
        hit = (y0 < 0.0 <= y1) if rising else (y0 > 0.0 >= y1)
        if hit and y1 != y0:
            tc = t[k] + (-y0) / (y1 - y0) * (t[k + 1] - t[k])
            if tc > t_after:
                out.append(tc)
    return out


def first_cross_after(t: list[float], y: list[float], level: float, t_after: float) -> float:
    cr = crossings(t, y, level, True, t_after)
    return cr[0] if cr else NAN


def log_band(fs: list[float], ss: list[float], f1: float, f2: float, n: int = 400) -> float:
    if not (f2 > f1 > 0):
        return NAN
    lfs = [math.log(max(f, 1e-300)) for f in fs]
    lss = [math.log(max(s, 1e-300)) for s in ss]
    lf1, lf2 = math.log(f1), math.log(f2)
    lfg = [lf1 + k * (lf2 - lf1) / (n - 1) for k in range(n)]
    fg = [math.exp(x) for x in lfg]
    sg = [math.exp(v) for v in interp_vec(lfg, lfs, lss)]
    return trapz(sg, fg)


# ---- 1. Q1 & Q2: Continuous-time Amplifier (`amp_cr.sp`) ----

def parse_amp_ac(ac_cols):
    fs = ac_cols["frequency"]
    re = ac_cols["out.re"]
    im = ac_cols["out.im"]
    mags = [math.hypot(r, i) for r, i in zip(re, im)]
    raw_ph = [math.atan2(i, r) for r, i in zip(re, im)]
    ph = [raw_ph[0]]
    for k in range(1, len(raw_ph)):
        d = raw_ph[k] - raw_ph[k - 1]
        while d > math.pi:
            d -= 2 * math.pi
        while d < -math.pi:
            d += 2 * math.pi
        ph.append(ph[-1] + d)
    cl_mags = []
    for r, i in zip(re, im):
        # |T / (1 + T)|
        num = math.hypot(r, i)
        den = math.hypot(1.0 + r, i)
        cl_mags.append(num / max(den, 1e-30))
    cl_peak_dB = 20.0 * math.log10(max(max(cl_mags), 1e-30))
    a0_dB = 20.0 * math.log10(max(mags[0], 1e-30))
    below = [k for k, m in enumerate(mags) if m < 1.0]
    if not below or below[0] == 0:
        return a0_dB, NAN, NAN, cl_peak_dB
    i = below[0]
    lm0, lm1 = math.log10(max(mags[i - 1], 1e-30)), math.log10(max(mags[i], 1e-30))
    lf0, lf1 = math.log10(fs[i - 1]), math.log10(fs[i])
    w = (0.0 - lm0) / (lm1 - lm0) if lm1 != lm0 else 0.0
    lfu = lf0 + w * (lf1 - lf0)
    fu = 10.0 ** lfu
    ph_at_fu = ph[i - 1] + w * (ph[i] - ph[i - 1])
    pm = 180.0 + math.degrees(ph_at_fu)
    return a0_dB, fu, pm, cl_peak_dB


def measure_amp(pdk_name: str, dut_raw: str) -> dict:
    p = PDKS[pdk_name]

    def make_diff(corner="tt", temp=27, with_noise=False):
        dut = prepare_dut(dut_raw, corner, pdk_name)
        nz = "nz1 (out 0) noise start=10k stop=10G dec=40\n" if with_noise else ""
        return (
            f"* {pdk_name} amp {corner} {temp}\n"
            f"{pdk_header(pdk_name, corner)}"
            f".option temp={temp}\n"
            ".global vdd\n"
            f"{dut}\n"
            f"V1 vdd 0 {p.vdd:g}\n"
            "IB vdd ib 1u\n"
            f"VIN vin 0 {p.vcm:g} ac 1\n"
            "RS vin inp 50\n"
            "C1 inn 0 1\n"
            "L1 out inn 1G\n"
            "CL out 0 2p\n"
            "X1 0 inp inn out ib DUT\n"
            "simulator lang=spectre\n"
            "save out v1:p vin:p\n"
            "op1 dc\n"
            "ac1 ac start=1 stop=10G dec=40\n"
            f"{nz}"
        )

    dut_tt = prepare_dut(dut_raw, "tt", pdk_name)
    cm_deck = (
        f"* {pdk_name} amp_cm\n"
        f"{pdk_header(pdk_name, 'tt')}"
        ".option temp=27\n"
        ".global vdd\n"
        f"{dut_tt}\n"
        f"V1 vdd 0 {p.vdd:g}\n"
        "IB vdd ib 1u\n"
        f"VCM vcm 0 {p.vcm:g} ac 1\n"
        "RSP vcm inp 50\n"
        "RSN vcm vcmn 50\n"
        "C1 inn vcmn 1\n"
        "L1 out inn 1G\n"
        "CL out 0 2p\n"
        "X1 0 inp inn out ib DUT\n"
        "simulator lang=spectre\n"
        "save out\n"
        "ac1 ac start=1 stop=100 dec=10\n"
    )

    rc, log, out = run_zest(make_diff("tt", 27, with_noise=True), threads=4)
    if rc != 0 or "dc" not in out or "ac.ac1" not in out or "noise.nz1" not in out:
        raise RuntimeError(f"{pdk_name} amp tt failed:\n{log[-1200:]}")
    _, cm_log, cm_out = run_zest(cm_deck, threads=2)

    iv1 = out["dc"]["v1:p"][0]
    ivin = out["dc"]["vin:p"][0]
    P = -iv1 * p.vdd - ivin * p.vcm
    iin = abs(ivin)
    a0, fu, pm, cl_peak = parse_amp_ac(out["ac.ac1"])
    cm_re, cm_im = cm_out["ac.ac1"]["out.re"][0], cm_out["ac.ac1"]["out.im"][0]
    acm_dB = 20.0 * math.log10(max(math.hypot(cm_re, cm_im), 1e-30))
    cmrr_dB = a0 - acm_dB

    # Input-referred noise PSD S_in(f) = S_out(f) / |H(f)|^2
    ac_fs = out["ac.ac1"]["frequency"]
    ac_g2 = [r * r + i * i for r, i in zip(out["ac.ac1"]["out.re"], out["ac.ac1"]["out.im"])]
    nz_fs = out["noise.nz1"]["frequency"]
    nz_sout = out["noise.nz1"]["out"]
    lac_fs = [math.log(f) for f in ac_fs]
    lac_g2 = [math.log(max(g2, 1e-300)) for g2 in ac_g2]
    g2_at_nz = [math.exp(v) for v in interp_vec([math.log(f) for f in nz_fs], lac_fs, lac_g2)]
    s_in = [so / max(g2, 1e-300) for so, g2 in zip(nz_sout, g2_at_nz)]

    f2 = math.pi / 2.0 * fu
    bw_n = f2 - 1e6
    v2 = log_band(nz_fs, s_in, 1e6, f2) if bw_n > 0 else NAN
    s_in_p = (v2 / bw_n) * P if (bw_n > 0 and is_fin(v2)) else NAN

    # Warm the 5 corners at 27 C first, then run remaining 10 temperatures
    warm_corners = [(c, 27) for c in CORNERS]
    rest_pvt = [(c, t) for c, t in PVT if t != 27]
    pvt_map = {}
    for (c, t), (r_c, lg, o) in zip(warm_corners, run_batch(warm_corners, lambda ct: run_zest(make_diff(ct[0], ct[1]), threads=2), workers=5)):
        pvt_map[(c, t)] = parse_amp_ac(o["ac.ac1"]) if (r_c == 0 and "ac.ac1" in o) else (NAN, NAN, NAN, NAN)
    for (c, t), (r_c, lg, o) in zip(rest_pvt, run_batch(rest_pvt, lambda ct: run_zest(make_diff(ct[0], ct[1]), threads=1), workers=10)):
        pvt_map[(c, t)] = parse_amp_ac(o["ac.ac1"]) if (r_c == 0 and "ac.ac1" in o) else (NAN, NAN, NAN, NAN)

    pvt_vals = [pvt_map[ct] for ct in PVT]
    return {
        "P_W": P,
        "abs_iin_A": iin,
        "A0_dB": a0,
        "Acm_dB": acm_dB,
        "CMRR_dB": cmrr_dB,
        "fu_Hz": fu,
        "PM_deg": pm,
        "cl_peaking_dB": cl_peak,
        "vn_rms_V": math.sqrt(v2) if is_fin(v2) else NAN,
        "noise_band_Hz": [1e6, f2],
        "v2P_V2W": v2 * P if is_fin(v2) else NAN,
        "S_in_P_V2W_per_Hz": s_in_p,
        "fu_per_P_Hz_per_W": fu / P,
        "A0_min_pvt_dB": worst(r[0] for r in pvt_vals),
        "fu_min_pvt_Hz": worst(r[1] for r in pvt_vals),
        "PM_min_pvt_deg": worst(r[2] for r in pvt_vals),
        "cl_peaking_max_pvt_dB": worst((r[3] for r in pvt_vals), max),
    }


# ---- 2. Q1c & Q2c: 100 MHz Clocked SC x2 Amplifier (`amp_clk_cr.sp`) ----

def make_amp_clk_deck(pdk_name: str, dut_raw: str, dv: float, corner: str, temp: float, body: str, noisy_tb: bool = True, data: bool = False) -> str:
    p = PDKS[pdk_name]
    dut = prepare_dut(dut_raw, corner, pdk_name)
    if data:
        vp, vn = (data_pwl(p.vcm, s * dv / 2, 0.1e-9, 1 / F_CLK_AMP) for s in (1, -1))
    else:
        vp, vn = f"{p.vcm + dv / 2:.10f}", f"{p.vcm - dv / 2:.10f}"
    nz_opt = "" if noisy_tb else " isnoisy=no"
    return (
        f"* {pdk_name} amp_clk {corner} {temp} {dv}\n"
        f"{pdk_header(pdk_name, corner)}"
        f".temp {temp}\n"
        ".option reltol=1e-4\n"
        ".global vdd\n"
        f".model SWMOD sw(vt={p.vcm:g} vh=0.0 ron=20 roff=1g)\n"
        f"{dut}\n"
        f"V1 vdd 0 {p.vdd:g}\n"
        f"VCLK ck 0 PULSE(0 {p.vdd:g} 5n 50p 50p 4.95n 10n)\n"
        f"RCK ck clk 50{nz_opt}\n"
        f"VINP sp 0 {vp}\n"
        f"RINP sp vinp 50{nz_opt}\n"
        f"VINN sn 0 {vn}\n"
        f"RINN sn vinn 50{nz_opt}\n"
        f"VCM scm 0 {p.vcm:g}\n"
        f"RCM scm vcm 50{nz_opt}\n"
        "S1P bs_p vinn vdd ck SWMOD\n"
        "S1N bs_n vinp vdd ck SWMOD\n"
        "S1IP inp vcm vdd ck SWMOD\n"
        "S1IN inn vcm vdd ck SWMOD\n"
        "S1FP bf_p vcm vdd ck SWMOD\n"
        "S1FN bf_n vcm vdd ck SWMOD\n"
        "S2P bs_p vcm ck 0 SWMOD\n"
        "S2N bs_n vcm ck 0 SWMOD\n"
        "S2FP bf_p outn ck 0 SWMOD\n"
        "S2FN bf_n outp ck 0 SWMOD\n"
        "CSP bs_p inp 200f\n"
        "CSN bs_n inn 200f\n"
        "CFP bf_p inp 100f\n"
        "CFN bf_n inn 100f\n"
        "CLP outp 0 200f\n"
        "CLN outn 0 200f\n"
        "X1 0 clk inp inn outp outn DUT\n"
        "simulator lang=spectre\n"
        f"{body}"
    )


def eval_amp_clk_tran(p, dv: float, tr_cols: dict) -> dict:
    tt = tr_cols["time"]
    vd = [a - b for a, b in zip(tr_cols["outp"], tr_cols["outn"])]
    vcm_out = [0.5 * (a + b) for a, b in zip(tr_cols["outp"], tr_cols["outn"])]
    tol_v = 0.02 * abs(2.0 * dv)
    iv1 = [-x for x in tr_cols["v1:p"]]
    pck = [-v * i for v, i in zip(tr_cols["ck"], tr_cols["vclk:p"])]
    pinp = [-v * i for v, i in zip(tr_cols["sp"], tr_cols["vinp:p"])]
    pinn = [-v * i for v, i in zip(tr_cols["sn"], tr_cols["vinn:p"])]
    ivcm = [-x for x in tr_cols["vcm:p"]]

    t_sets, cyc_e, errs, cms, ok_all = [], [], [], [], True
    for tc, sign in zip((10.0e-9, 20.0e-9, 30.0e-9, 40.0e-9), DATA_SIGNS[1:]):
        v_target = 2.0 * dv * sign
        tr = tc + 5.025e-9
        t_samp = tc + 9.95e-9
        t1 = tc + 10.0e-9
        idx = [k for k, tk in enumerate(tt) if tr <= tk <= t_samp]
        err_end = abs(interp1(t_samp, tt, vd) - v_target) / abs(v_target)
        errs.append(err_end)
        cms.append(abs(interp1(t_samp, tt, vcm_out) - p.vcm))
        outside = [j for j, k in enumerate(idx) if abs(vd[k] - v_target) > tol_v]
        if err_end > 0.02 or not idx:
            ok_all = False
            t_sets.append(NAN)
        elif not outside:
            t_sets.append(0.0)
        else:
            last_out = outside[-1]
            if last_out >= len(idx) - 1:
                ok_all = False
                t_sets.append(NAN)
            else:
                t_sets.append(tt[idx[last_out + 1]] - tr)
        cyc_e.append(
            p.vdd * integral(tt, iv1, tc, t1)
            + integral(tt, pck, tc, t1)
            + integral(tt, pinp, tc, t1)
            + integral(tt, pinn, tc, t1)
            + p.vcm * integral(tt, ivcm, tc, t1)
        )
    return {
        "T_settle_s": worst(t_sets, max),
        "E_J": worst(cyc_e, max),
        "err_rel": worst(errs, max),
        "cm_err_V": worst(cms, max),
        "settled": ok_all,
    }


def measure_amp_clk(pdk_name: str, dut_raw: str) -> dict:
    p = PDKS[pdk_name]
    body_tr = "save outp outn ck sp sn v1:p vclk:p vinp:p vinn:p vcm:p\ntr tran step=5p stop=50n maxstep=10p\n"

    # Warm all 5 corners with 1 dv first
    warm = [(c, 27, p.amp_clk_dvs[0]) for c in CORNERS]
    all_jobs = [(c, t, dv) for c, t in PVT for dv in p.amp_clk_dvs]
    rest = [j for j in all_jobs if j not in warm]

    res_map = {}
    for j, (rc, lg, o) in zip(warm, run_batch(warm, lambda x: run_zest(make_amp_clk_deck(pdk_name, dut_raw, x[2], x[0], x[1], body_tr, data=True), threads=2), workers=5)):
        res_map[j] = eval_amp_clk_tran(p, j[2], o["tran.tr"]) if (rc == 0 and "tran.tr" in o) else {"T_settle_s": NAN, "E_J": NAN, "err_rel": NAN, "cm_err_V": NAN, "settled": False}
    for j, (rc, lg, o) in zip(rest, run_batch(rest, lambda x: run_zest(make_amp_clk_deck(pdk_name, dut_raw, x[2], x[0], x[1], body_tr, data=True), threads=1), workers=12)):
        res_map[j] = eval_amp_clk_tran(p, j[2], o["tran.tr"]) if (rc == 0 and "tran.tr" in o) else {"T_settle_s": NAN, "E_J": NAN, "err_rel": NAN, "cm_err_V": NAN, "settled": False}

    def agg(c, t):
        per = [res_map[(c, t, dv)] for dv in p.amp_clk_dvs]
        return {
            "T_settle_s": worst((x["T_settle_s"] for x in per), max),
            "E_J": worst((x["E_J"] for x in per), max),
            "err_rel": worst((x["err_rel"] for x in per), max),
            "cm_err_V": worst((x["cm_err_V"] for x in per), max),
            "settled": all(x["settled"] for x in per),
        }

    tt = agg("tt", 27)
    pvt_rows = [agg(c, t) for c, t in PVT]

    # Small-signal gain at t_samp = 19.95 ns + Native PSS + Sampled PNoise
    body_g = "save outp outn\ntr tran step=5p stop=20.1n maxstep=10p\n"
    g_res = run_batch([1e-3, -1e-3], lambda dv: run_zest(make_amp_clk_deck(pdk_name, dut_raw, dv, "tt", 27, body_g), threads=1), workers=2)
    vds_end = []
    for rc, lg, o in g_res:
        m = o["tran.tr"]
        vds_end.append(interp1(19.95e-9, m["time"], [a - b for a, b in zip(m["outp"], m["outn"])]))
    gain_cl = (vds_end[0] - vds_end[1]) / 2e-3

    body_pn = (
        "save outp outn\n"
        # 80 sidebands fold noise up to 8 GHz; 15 (1.5 GHz) cut off a fifth of the noise power of fast amplifiers
        "ss pss period=10n tstab=10n points=400\n"
        "pn (outp outn) pnoise start=10k stop=50M dec=12 maxsideband=80 noisetype=sampled sampletime=9.95n\n"
    )
    rc, lg, o = run_zest(make_amp_clk_deck(pdk_name, dut_raw, 0.0, "tt", 27, body_pn, noisy_tb=False), threads=4, timeout=3600)
    if rc != 0 or "pnoise.pn" not in o:
        raise RuntimeError(f"{pdk_name} amp_clk pnoise failed:\n{lg[-1200:]}")
    fs = o["pnoise.pn"]["frequency"]
    ss = o["pnoise.pn"]["outp,outn"]
    var_out = trapz(ss, fs)
    vn_in_rms = math.sqrt(max(var_out, 0.0)) / abs(gain_cl)

    return {
        "T_settle_s": tt["T_settle_s"],
        "E_J": tt["E_J"],
        "TsE_sJ": tt["T_settle_s"] * tt["E_J"],
        "err_rel": tt["err_rel"],
        "cm_err_V": tt["cm_err_V"],
        "settled": tt["settled"],
        "settled_pvt": all(x["settled"] for x in pvt_rows),
        "err_max_pvt": worst((x["err_rel"] for x in pvt_rows), max),
        "cm_err_max_pvt_V": worst((x["cm_err_V"] for x in pvt_rows), max),
        "T_settle_max_pvt_s": worst((x["T_settle_s"] for x in pvt_rows), max),
        "gain_cl": gain_cl,
        "vn_in_rms_V": vn_in_rms,
        "v2E_V2J": (vn_in_rms ** 2) * tt["E_J"],
    }


# ---- 3. Q3 & Q4: 500 MHz Dynamic Comparator (`comp_sa.sp` & `comp_sa_q4.sp`) ----

def make_comp_deck(pdk_name: str, dut_raw: str, vp_spec: str, vn_spec: str, corner: str, temp: float, body: str, noisy_tb: bool = True, tight: bool = False) -> str:
    p = PDKS[pdk_name]
    dut = prepare_dut(dut_raw, corner, pdk_name)
    nz_opt = "" if noisy_tb else " isnoisy=0"
    tol = "reltol=1e-5 vntol=1e-9 abstol=1e-15" if tight else "reltol=1e-4"
    return (
        f"* {pdk_name} comp {corner} {temp}\n"
        f"{pdk_header(pdk_name, corner)}"
        f".option temp={temp} {tol}\n"
        ".global vdd\n"
        f"{dut}\n"
        f"V1 vdd 0 {p.vdd:g}\n"
        f"VCLK ck 0 PULSE(0 {p.vdd:g} 1n 20p 20p 0.98n 2n)\n"
        f"VINP sp 0 {vp_spec}\n"
        f"VINN sn 0 {vn_spec}\n"
        "CP outp 0 5f\n"
        "CN outn 0 5f\n"
        "X1 0 clk inp inn outp outn DUT\n"
        "simulator lang=spectre\n"
        f"rck (ck clk) resistor r=50{nz_opt}\n"
        f"rinp (sp inp) resistor r=1k{nz_opt}\n"
        f"rinn (sn inn) resistor r=1k{nz_opt}\n"
        f"{body}"
    )


def eval_comp_tran(p, sgn: int, m: dict) -> dict:
    tt = m["time"]
    vd = [a - b for a, b in zip(m["outp"], m["outn"])]
    svd = {s: [sgn * s * x for x in vd] for s in (1, -1)}
    iv1 = [-x for x in m["v1:p"]]
    pck = [-v * i for v, i in zip(m["ck"], m["vclk:p"])]
    pinp = [-v * i for v, i in zip(m["sp"], m["vinp:p"])]
    pinn = [-v * i for v, i in zip(m["sn"], m["vinn:p"])]

    delays, resets, cyc_e, ok_all = [], [], [], True
    for tc, sign in zip((3.0e-9, 5.0e-9, 7.0e-9, 9.0e-9), DATA_SIGNS[1:]):
        tr = tc + 0.01e-9
        t1 = tc + 2.0e-9
        tdec = first_cross_after(tt, svd[sign], p.vdd / 2.0, tr)
        delays.append(tdec - tr if is_fin(tdec) else NAN)
        resets.append(abs(interp1(tc + 1.99e-9, tt, vd)))
        if not (is_fin(tdec) and tdec < tc + 1.01e-9):
            ok_all = False
        cyc_e.append(
            p.vdd * integral(tt, iv1, tc, t1)
            + integral(tt, pck, tc, t1)
            + integral(tt, pinp, tc, t1)
            + integral(tt, pinn, tc, t1)
        )
    kick = 0.0
    for tk, vinp_k, vinn_k, vp, vn in zip(tt, m["inp"], m["inn"], m["sp"], m["sn"]):
        if 3.0e-9 <= tk <= 11.0e-9:
            kick = max(kick, abs(vinp_k - vp), abs(vinn_k - vn))
    return {
        "delay_s": worst(delays, max),
        "E_J": worst(cyc_e, max),
        "reset_V": worst(resets, max),
        "kick_V": kick,
        "resolved": ok_all,
    }


def comp_noise(pdk_name: str, dut_raw: str) -> dict:
    """Input-referred noise at the decision instant: sampled PNoise over the small-signal gain at that instant.

    The orbit needs 800 points per 2 ns: the gain grows e-fold in tens of ps, and 200 points overestimate the
    noise power by up to 0.7 dB."""
    p = PDKS[pdk_name]
    # Small-signal regeneration instant td & gain + Native PSS + Sampled PNoise
    delta = 10e-6
    body_g = "save outp outn\ntr tran step=0.5p stop=3.8n maxstep=1p\n"
    def run_step(s):
        vp = f"PWL(0 {p.vcm:g} 2.5e-9 {p.vcm:g} 2.6e-9 {p.vcm + s * delta / 2.0:.10f})"
        vn = f"PWL(0 {p.vcm:g} 2.5e-9 {p.vcm:g} 2.6e-9 {p.vcm - s * delta / 2.0:.10f})"
        res = run_zest(make_comp_deck(pdk_name, dut_raw, vp, vn, "tt", 27, body_g, tight=True), threads=1)
        if "tran.tr" in res[2] and res[2]["tran.tr"]["time"][-1] > 3.7e-9:
            return res
        # The tight tolerances can stop the transient at its first step; 1e-4 still resolves a 10 uV input.
        return run_zest(make_comp_deck(pdk_name, dut_raw, vp, vn, "tt", 27, body_g), threads=1)

    (_, _, op), (_, _, om) = run_batch([1, -1], run_step, workers=2)
    tg = [3.01e-9 + k * (3.8e-9 - 3.01e-9) / 4000 for k in range(4001)]
    vdp = interp_vec(tg, op["tran.tr"]["time"], [a - b for a, b in zip(op["tran.tr"]["outp"], op["tran.tr"]["outn"])])
    vdm = interp_vec(tg, om["tran.tr"]["time"], [a - b for a, b in zip(om["tran.tr"]["outp"], om["tran.tr"]["outn"])])
    td, gain_td = None, None
    for tk, a, b in zip(tg, vdp, vdm):
        if a - b >= 10e-3:
            td = tk
            gain_td = (a - b) / (2.0 * delta)
            break
    if td is None:
        raise RuntimeError(f"{pdk_name} comp did not regenerate")

    # PSS started in reset phase (tstab=4.5n, clock rises at 5.0n) with 10 uV deterministic bias
    sample_dt = 0.5e-9 + (td - 3.0e-9)
    # The bias only starts the regeneration. A larger one helps when the shooting does not converge.
    body_pn = (
        "save outp outn\n"
        "ss pss period=2n tstab=4.5n points=800\n"
        f"pn (outp outn) pnoise start=10k stop=250M dec=12 maxsideband=15 noisetype=sampled sampletime={sample_dt:.9e}\n"
    )
    for bias in (delta, 3 * delta, 10 * delta):
        vp0, vn0 = f"{p.vcm + bias / 2:.10f}", f"{p.vcm - bias / 2:.10f}"
        rc, lg, o = run_zest(make_comp_deck(pdk_name, dut_raw, vp0, vn0, "tt", 27, body_pn, noisy_tb=False), threads=4, timeout=900)
        if rc == 0 and "pnoise.pn" in o:
            break
    else:
        raise RuntimeError(f"{pdk_name} comp pnoise failed:\n{lg[-1200:]}")
    fs = o["pnoise.pn"]["frequency"]
    ss = o["pnoise.pn"]["outp,outn"]
    var_out = trapz(ss, fs)
    vn_in_rms = math.sqrt(max(var_out, 0.0)) / abs(gain_td)
    return {"t_decision_s": td - 3.01e-9, "gain_at_td": gain_td, "vn_in_rms_V": vn_in_rms}


def measure_comp(pdk_name: str, dut_raw: str) -> dict:
    p = PDKS[pdk_name]
    dv = 1e-3
    body_tr = "save outp outn inp inn ck sp sn v1:p vclk:p vinp:p vinn:p\ntr tran step=1p stop=11n maxstep=2p\n"

    warm = [(c, 27, 1) for c in CORNERS]
    all_jobs = [(c, t, s) for c, t in PVT for s in (1, -1)]
    rest = [j for j in all_jobs if j not in warm]

    res_map = {}
    def run_one(job):
        c, t, s = job
        vp, vn = (data_pwl(p.vcm, s * k * dv / 2, 0.12e-9, 1 / F_CLK) for k in (1, -1))
        return run_zest(make_comp_deck(pdk_name, dut_raw, vp, vn, c, t, body_tr), threads=2 if job in warm else 1)

    for j, (rc, lg, o) in zip(warm, run_batch(warm, run_one, workers=5)):
        res_map[j] = eval_comp_tran(p, j[2], o["tran.tr"]) if (rc == 0 and "tran.tr" in o) else {"delay_s": NAN, "E_J": NAN, "reset_V": NAN, "kick_V": NAN, "resolved": False}
    for j, (rc, lg, o) in zip(rest, run_batch(rest, run_one, workers=12)):
        res_map[j] = eval_comp_tran(p, j[2], o["tran.tr"]) if (rc == 0 and "tran.tr" in o) else {"delay_s": NAN, "E_J": NAN, "reset_V": NAN, "kick_V": NAN, "resolved": False}

    def agg(c, t):
        per = [res_map[(c, t, 1)], res_map[(c, t, -1)]]
        return {
            "delay_s": worst((x["delay_s"] for x in per), max),
            "E_J": 0.5 * (per[0]["E_J"] + per[1]["E_J"]) if all(is_fin(x["E_J"]) for x in per) else NAN,
            "reset_V": worst((x["reset_V"] for x in per), max),
            "kick_V": worst((x["kick_V"] for x in per), max),
            "resolved": all(x["resolved"] for x in per),
        }

    tt = agg("tt", 27)
    pvt_rows = [agg(c, t) for c, t in PVT]

    nz = comp_noise(pdk_name, dut_raw)

    # 100-sample mismatch Monte Carlo input offset bisection (exact ams-grand-challenges protocol)
    n_mc, span_mc, steps_mc = 100, 0.3, 14
    body_mm = "save outp outn\ntr tran step=2p stop=3.95n maxstep=5p\n"
    def run_mm_sample(args):
        seed_k, dv_k = args
        vp_k = f"{p.vcm + dv_k / 2.0:.10f}"
        vn_k = f"{p.vcm - dv_k / 2.0:.10f}"
        return run_zest(make_comp_deck(pdk_name, dut_raw, vp_k, vn_k, ("mm", seed_k), 27, body_mm), threads=1)

    # Warm the mismatch engine cache once on seed=1 before 24-worker fanout
    rc_w, lg_w, o_w = run_mm_sample((1, 0.0))
    if rc_w != 0 or "tran.tr" not in o_w:
        raise RuntimeError(f"{pdk_name} comp mismatch MC warmup failed:\n{lg_w[-1200:]}")

    lo_mc = [-span_mc] * n_mc
    hi_mc = [span_mc] * n_mc
    for _ in range(steps_mc):
        mid_mc = [0.5 * (a + b) for a, b in zip(lo_mc, hi_mc)]
        jobs_mc = [(k + 1, mid_mc[k]) for k in range(n_mc)]
        res_mc = run_batch(jobs_mc, run_mm_sample, workers=24)
        for k, (rc_k, lg_k, o_k) in enumerate(res_mc):
            if rc_k != 0 or "tran.tr" not in o_k:
                raise RuntimeError(f"{pdk_name} comp MC seed={k+1} failed:\n{lg_k[-800:]}")
            mk = o_k["tran.tr"]
            vdk = [a - b for a, b in zip(mk["outp"], mk["outn"])]
            if interp1(3.9e-9, mk["time"], vdk) > 0.0:
                hi_mc[k] = mid_mc[k]
            else:
                lo_mc[k] = mid_mc[k]
    vos = [0.5 * (a + b) for a, b in zip(lo_mc, hi_mc)]
    off_mean = sum(vos) / n_mc
    off_sigma = math.sqrt(sum((x - off_mean) ** 2 for x in vos) / (n_mc - 1))
    off_3sigma = abs(off_mean) + 3.0 * off_sigma

    return {
        "delay_s": tt["delay_s"],
        "E_J": tt["E_J"],
        "TdE_sJ": tt["delay_s"] * tt["E_J"],
        "resolved": tt["resolved"],
        "reset_V": tt["reset_V"],
        "kick_V": tt["kick_V"],
        "resolved_pvt": all(x["resolved"] for x in pvt_rows),
        "reset_max_pvt_V": worst((x["reset_V"] for x in pvt_rows), max),
        "delay_max_pvt_s": worst((x["delay_s"] for x in pvt_rows), max),
        "offset_mean_V": off_mean,
        "offset_sigma_V": off_sigma,
        "offset_3sigma_V": off_3sigma,
        "offset_samples": n_mc,
        **nz,
        "v2E_V2J": nz["vn_in_rms_V"] ** 2 * tt["E_J"],
    }


# ---- 4. Q5: 50 MHz Sampling Phase Detector (`pd_ss.sp`) ----

def make_pd_deck(pdk_name: str, dut_raw: str, phase_deg: float, corner: str, temp: float, pnoise_mode: bool = False) -> str:
    p = PDKS[pdk_name]
    dut = prepare_dut(dut_raw, corner, pdk_name)
    nz_opt = " isnoisy=0" if pnoise_mode else ""
    if pnoise_mode:
        tail = (
            "simulator lang=spectre\n"
            f"rref (rs ref) resistor r=50{nz_opt}\n"
            f"rvco (vs vco) resistor r=1k{nz_opt}\n"
            f"rout (vo out) resistor r=50{nz_opt}\n"
            "gobs (0 qobs vo out) vccs gm=20m\n"
            "robs (qobs 0) resistor r=100k isnoisy=0\n"
            "cobs (qobs 0) capacitor c=160p\n"
            "save out qobs\n"
            "ss pss period=20n tstab=60n points=400\n"
            "pn (qobs 0) pnoise start=10k stop=25M dec=15 maxsideband=15 noisetype=timeaverage\n"
        )
    else:
        tail = (
            "RREF rs ref 50\n"
            "RVCO vs vco 1k\n"
            "ROUT vo out 50\n"
            "simulator lang=spectre\n"
            "save vout:p v1:p vref:p vvco:p rs vs vco\n"
            "tr tran step=5p stop=80n maxstep=20p\n"
        )
    return (
        f"* {pdk_name} pd {corner} {temp} {phase_deg}\n"
        f"{pdk_header(pdk_name, corner)}"
        f".option temp={temp} reltol=1e-4\n"
        ".global vdd\n"
        f"{dut}\n"
        f"V1 vdd 0 {p.vdd:g}\n"
        f"VREF rs 0 PULSE(0 {p.vdd:g} 0 50p 50p 9.95n 20n)\n"
        f"VVCO vs 0 SIN({p.vcm:g} {p.pd_vco_amp_V:g} 50MEG 0 0 {phase_deg:.8f})\n"
        f"VOUT vo 0 {p.vcm:g}\n"
        "IB ib 0 10u\n"
        "X1 0 ref vco out ib DUT\n"
        f"{tail}"
    )


def eval_pd_cases(pdk_name: str, dut_raw: str, cases: list[tuple[float, str, float]], workers: int = 12):
    p = PDKS[pdk_name]
    res = run_batch(cases, lambda c: run_zest(make_pd_deck(pdk_name, dut_raw, c[0], c[1], c[2]), threads=1), workers=workers)
    qs, Ps, kicks = [], [], []
    a, b = 60e-9, 80e-9
    for rc, lg, o in res:
        if rc != 0 or "tran.tr" not in o:
            qs.append(NAN); Ps.append(NAN); kicks.append(NAN)
            continue
        m = o["tran.tr"]
        t = m["time"]
        qs.append(integral(t, m["vout:p"], a, b))
        e = (
            p.vdd * integral(t, [-x for x in m["v1:p"]], a, b)
            + integral(t, [-v * i for v, i in zip(m["rs"], m["vref:p"])], a, b)
            + integral(t, [-v * i for v, i in zip(m["vs"], m["vvco:p"])], a, b)
        )
        Ps.append(e / 20e-9)
        kk = 0.0
        for tk, vc, vs in zip(t, m["vco"], m["vs"]):
            if a <= tk <= b:
                kk = max(kk, abs(vc - vs))
        kicks.append(kk)
    return qs, Ps, kicks


def measure_pd(pdk_name: str, dut_raw: str) -> dict:
    # Warm the 5 corners first
    run_batch([(0.0, c, 27) for c in CORNERS], lambda c: run_zest(make_pd_deck(pdk_name, dut_raw, c[0], c[1], c[2]), threads=2), workers=5)

    # Lock search at tt, 27 C
    ph_grid = [10.0 * k for k in range(36)]
    q_grid, _, _ = eval_pd_cases(pdk_name, dut_raw, [(ph, "tt", 27) for ph in ph_grid])
    brackets = []
    for i in range(len(ph_grid)):
        j = (i + 1) % len(ph_grid)
        if q_grid[i] * q_grid[j] <= 0:
            brackets.append([ph_grid[i], ph_grid[j] + (360.0 if j == 0 else 0.0), q_grid[i], q_grid[j]])
    if not brackets:
        raise RuntimeError(f"{pdk_name} pd no lock point")
    for _ in range(8):
        cs = [b[0] - b[2] * (b[1] - b[0]) / (b[3] - b[2]) for b in brackets]
        qcs, _, _ = eval_pd_cases(pdk_name, dut_raw, [(c, "tt", 27) for c in cs], workers=max(1, len(cs)))
        for b, c, qc in zip(brackets, cs, qcs):
            if qc * b[2] >= 0:
                b[0], b[2] = c, qc
            else:
                b[1], b[3] = c, qc
    roots = [(b[0] - b[2] * (b[1] - b[0]) / (b[3] - b[2])) % 360.0 for b in brackets]
    probe_pts = [x for r0 in roots for x in (r0 - 0.1, r0 + 0.1)]
    qp, _, _ = eval_pd_cases(pdk_name, dut_raw, [(x, "tt", 27) for x in probe_pts], workers=max(1, len(probe_pts)))
    phi = max(range(len(roots)), key=lambda i: abs(qp[2 * i + 1] - qp[2 * i]))
    phi = roots[phi]

    dphi = 0.18
    pts = [phi - dphi, phi - dphi / 2.0, phi, phi + dphi / 2.0, phi + dphi]
    q5, P5, k5 = eval_pd_cases(pdk_name, dut_raw, [(x, "tt", 27) for x in pts], workers=5)
    dt = dphi / 360.0 * 20e-9
    K = (q5[4] - q5[0]) / (2.0 * dt)
    K_half = (q5[3] - q5[1]) / dt
    K_l = (q5[2] - q5[1]) / (dt / 2.0)
    K_r = (q5[3] - q5[2]) / (dt / 2.0)
    lin_err = max(abs(K_half - K), abs(K_l - K), abs(K_r - K)) / max(abs(K), 1e-30)
    lock_err = abs(q5[2]) / max(abs(q5[4] - q5[0]) / 2.0, 1e-30)

    # Native PSS + Coherent Cycle-Charge PNoise
    rc, lg, o = run_zest(make_pd_deck(pdk_name, dut_raw, phi, "tt", 27, pnoise_mode=True), threads=4)
    if rc != 0 or "pnoise.pn" not in o:
        raise RuntimeError(f"{pdk_name} pd pnoise failed:\n{lg[-1200:]}")
    fs = o["pnoise.pn"]["frequency"]
    sq = o["pnoise.pn"]["qobs"]
    G_obs, C_obs, T_ref = 1.0 / 100e3, 160e-12, 20e-9
    si = []
    for f, sv in zip(fs, sq):
        s_curr = sv * (G_obs ** 2 + (2.0 * math.pi * f * C_obs) ** 2)
        x = math.pi * f * T_ref
        sinc = math.sin(x) / x if x > 1e-12 else 1.0
        si.append(s_curr * (T_ref * sinc) ** 2)
    var_q = trapz(si, fs)
    st2 = max(var_q, 0.0) / (K ** 2)
    t_rms = math.sqrt(st2)

    # PVT sweep (18-point 20-deg phase grid across 15 PVT points)
    ph_pvt = [10.0 * k for k in range(36)]
    q_pvt, _, _ = eval_pd_cases(pdk_name, dut_raw, [(ph, c, t) for c, t in PVT for ph in ph_pvt], workers=12)
    dt_p = 10.0 / 360.0 * 20e-9
    ks = []
    for i in range(len(PVT)):
        row = q_pvt[i * 36 : (i + 1) * 36]
        slopes = [
            abs(row[(j + 1) % 36] - row[j]) / dt_p
            for j in range(36)
            if is_fin(row[j]) and is_fin(row[(j + 1) % 36]) and row[j] * row[(j + 1) % 36] < 0
        ]
        ks.append(max(slopes) if slopes and all(is_fin(x) for x in row) else 0.0)

    return {
        "lock_phase_deg": phi,
        "absK_A": abs(K),
        "linearity_err": lin_err,
        "lock_err": lock_err,
        "P_W": P5[2],
        "kick_V": k5[2],
        "t_rms_s": t_rms,
        "t2P_s2W": st2 * P5[2],
        "FoM_dB": 10.0 * math.log10(max(st2 * P5[2] / 1e-3, 1e-300)),
        "lock_pvt": all(k > 0 for k in ks),
        "absK_min_pvt_A": min(ks),
    }


# ---- 5. Q6 & Q7: 2.1 GHz LC VCO (`lcvco.sp`) with Native Autonomous PSS + PPV PNoise ----

def make_vco_deck(pdk_name: str, dut_q: str, vc: float, corner: str, temp: float, pnoise_mode: bool = False) -> str:
    p = PDKS[pdk_name]
    dut = prepare_dut(dut_q, corner, pdk_name)
    if pnoise_mode:
        tail = (
            "simulator lang=spectre\n"
            "save out v1:p vctrl:p\n"
            "osc (out 0) pss fund=2.1G tstab=15n points=200\n"
            "pn (out 0) pnoise start=1k stop=10M dec=1 maxsideband=30\n"
        )
    else:
        tail = (
            "simulator lang=spectre\n"
            "save out v1:p vctrl:p\n"
            "tr tran step=5p stop=30n maxstep=15p\n"
        )
    return (
        f"* {pdk_name} vco {corner} {temp} {vc}\n"
        f"{pdk_header(pdk_name, corner)}"
        f".option temp={temp} reltol=1e-4\n"
        ".global vdd\n"
        f"{dut}\n"
        f"V1 vdd 0 PULSE(0 {p.vdd:g} 0 100p 100p 1 2)\n"
        f"VCTRL vc 0 PULSE(0 {vc:g} 0 100p 100p 1 2)\n"
        "RVC vc vctrl 50\n"
        "CL out 0 10f\n"
        "X1 0 vctrl out DUT\n"
        f"{tail}"
    )


def eval_vco_tran(p, vc: float, m: dict, tstop: float = 30e-9) -> dict:
    t, v = m["time"], m["out"]
    sel = [vk for tk, vk in zip(t, v) if tk > tstop / 2.0]
    if len(sel) < 10:
        return {"f_Hz": NAN, "P_W": NAN, "swing_V": 0.0}
    hi, lo = max(sel), min(sel)
    lev, sw = 0.5 * (hi + lo), hi - lo
    cr = crossings(t, v, lev, True, tstop / 2.0)
    if len(cr) < 4 or sw <= 0.1:
        return {"f_Hz": NAN, "P_W": NAN, "swing_V": sw}
    a, b = cr[0], cr[-1]
    P = (
        p.vdd * integral(t, [-x for x in m["v1:p"]], a, b)
        + vc * integral(t, [-x for x in m["vctrl:p"]], a, b)
    ) / (b - a)
    return {"f_Hz": (len(cr) - 1) / (b - a), "P_W": P, "swing_V": sw}


def eval_vco_pss_pnoise(pdk_name: str, dut_q: str, vc: float, corner: str) -> dict:
    p = PDKS[pdk_name]
    rc, lg, o = run_zest(make_vco_deck(pdk_name, dut_q, vc, corner, 27, pnoise_mode=True), threads=4)
    if rc != 0 or "pss.osc" not in o or "pnoise.pn" not in o:
        raise RuntimeError(f"{pdk_name} vco pss/pnoise {corner} failed:\n{lg[-1200:]}")
    pss = o["pss.osc"]
    t, v = pss["time"], pss["out"]
    T = t[-1] - t[0]
    f0 = 1.0 / T
    sw = max(v) - min(v)
    P = (
        p.vdd * trapz([-x for x in pss["v1:p"]], t)
        + vc * trapz([-x for x in pss["vctrl:p"]], t)
    ) / T
    pn = o["pnoise.pn"]
    d = {round(math.log10(f)): s for f, s in zip(pn["frequency"], pn["out"])}
    l_1m = d[6]
    y3 = (1e3 ** 2) * d[3]
    y7 = (1e7 ** 2) * d[7]
    c3 = max((y3 - y7) / (1e-3 - 1e-7), 1e-300)
    c2 = max(y7 - c3 * 1e-7, 1e-300)
    lw = c2 / 1e12
    lf = c3 / 1e18
    norm = -20.0 * math.log10(f0 / 1e6) + 10.0 * math.log10(P / 1e-3)
    return {
        "f0_Hz": f0,
        "P_W": P,
        "swing_V": sw,
        "L_1MHz_dBc": 10.0 * math.log10(l_1m),
        "L_white_1MHz_dBc": 10.0 * math.log10(lw),
        "L_flicker_1MHz_dBc": 10.0 * math.log10(lf),
        "FoM_dB": 10.0 * math.log10(l_1m) + norm,
        "FoM_white_dB": 10.0 * math.log10(lw) + norm,
        "FoM_flicker_dB": 10.0 * math.log10(lf) + norm,
        "corner_1f3_Hz": c3 / c2,
    }


def measure_vco_all(pdk_name: str, dut_raw: str) -> dict:
    p = PDKS[pdk_name]
    vc = p.vco_vctrl_nom
    dut_q = fixed_q(dut_raw, 2.1e9, 10.0)

    # Warm all 5 corners with transient startup check first
    warm = [(vc, c, 27) for c in CORNERS]
    tune_jobs = [(v, "tt", 27) for v in p.vco_vctrl_sweep]
    pvt_jobs = [(vc, c, t) for c, t in PVT]
    rest = [j for j in (tune_jobs + pvt_jobs) if j not in warm]

    tr_map = {}
    for j, (rc, lg, o) in zip(warm, run_batch(warm, lambda x: run_zest(make_vco_deck(pdk_name, dut_q, x[0], x[1], x[2]), threads=2), workers=5)):
        tr_map[j] = eval_vco_tran(p, j[0], o["tran.tr"]) if (rc == 0 and "tran.tr" in o) else {"f_Hz": NAN, "P_W": NAN, "swing_V": 0.0}
    for j, (rc, lg, o) in zip(rest, run_batch(rest, lambda x: run_zest(make_vco_deck(pdk_name, dut_q, x[0], x[1], x[2]), threads=1), workers=10)):
        tr_map[j] = eval_vco_tran(p, j[0], o["tran.tr"]) if (rc == 0 and "tran.tr" in o) else {"f_Hz": NAN, "P_W": NAN, "swing_V": 0.0}

    fs = [tr_map[(v, "tt", 27)]["f_Hz"] for v in p.vco_vctrl_sweep]
    ok_tune = all(is_fin(f) for f in fs)
    osc_pvt = all(is_fin(tr_map[(vc, c, t)]["f_Hz"]) for c, t in PVT)

    # Autonomous PSS + PPV PNoise across VCO_FLICKER_CORNERS = ('tt', 'sf', 'fs')
    pn_corners = ("tt", "sf", "fs")
    pn_res = {c: eval_vco_pss_pnoise(pdk_name, dut_q, vc, c) for c in pn_corners}
    tt_pn = pn_res["tt"]
    by_corner = {c: pn_res[c]["FoM_flicker_dB"] for c in pn_corners}

    out = dict(tt_pn)
    out.update(
        tuning_Hz={f"{v:g}V": f for v, f in zip(p.vco_vctrl_sweep, fs)},
        tuning_span=(max(fs) - min(fs)) / tt_pn["f0_Hz"] if ok_tune else NAN,
        monotonic=bool(ok_tune and (fs[0] < fs[1] < fs[2] or fs[0] > fs[1] > fs[2])),
        osc_pvt=osc_pvt,
        FoM_flicker_by_corner_dB=by_corner,
        FoM_flicker_worst_dB=worst(by_corner.values(), max),
    )
    return out


# ---- 6. Q8: On-Chip RC Relaxation Oscillator over Temperature & Corners (`osc_relax.sp`) ----

def make_osc_deck(pdk_name: str, dut_raw: str, corner: str, temp: float, vdd: float) -> str:
    dut = prepare_dut(dut_raw, corner, pdk_name)
    return (
        f"* {pdk_name} osc {corner} {temp} {vdd}\n"
        f"{pdk_header(pdk_name, corner)}"
        f".option temp={temp} reltol=1e-5\n"
        ".global vdd\n"
        f"{dut}\n"
        f"V1 vdd 0 PULSE(0 {vdd:g} 0 5n 5n 1 2)\n"
        "CL out 0 50f\n"
        "X1 0 out DUT\n"
        "simulator lang=spectre\n"
        "save out v1:p\n"
        "tr tran step=1n stop=20u maxstep=2n method=gear2\n"
    )


def eval_osc_tran(vdd: float, m: dict, tstop: float = 20e-6) -> dict:
    t, x = m["time"], m["out"]
    sel = [vk for tk, vk in zip(t, x) if tk > tstop / 3.0]
    if len(sel) < 10:
        return {"f_Hz": NAN, "P_W": NAN, "swing_V": 0.0}
    hi, lo = max(sel), min(sel)
    lev, sw = 0.5 * (hi + lo), hi - lo
    cr = crossings(t, x, lev, True, tstop / 3.0)
    if len(cr) <= 3 or sw <= 0.1:
        return {"f_Hz": NAN, "P_W": NAN, "swing_V": sw}
    a, b = cr[0], cr[-1]
    P = vdd * integral(t, [-i for i in m["v1:p"]], a, b) / (b - a)
    return {"f_Hz": (len(cr) - 1) / (b - a), "P_W": P, "swing_V": sw}


def measure_osc(pdk_name: str, dut_raw: str) -> dict:
    p = PDKS[pdk_name]
    v_nom = p.vdd
    v_lo, v_hi = round(0.9 * v_nom, 6), round(1.1 * v_nom, 6)

    warm = [(c, 27, v_nom) for c in CORNERS] + [("tt", 27, v_lo), ("tt", 27, v_hi)]
    all_cases = [(c, tc, v_nom) for c in CORNERS for tc in OSC_TEMPS] + [("tt", 27, v_lo), ("tt", 27, v_hi)]
    rest = [j for j in all_cases if j not in warm]

    rows = {}
    for j, (rc, lg, o) in zip(warm, run_batch(warm, lambda x: run_zest(make_osc_deck(pdk_name, dut_raw, x[0], x[1], x[2]), threads=2), workers=7)):
        rows[j] = eval_osc_tran(j[2], o["tran.tr"]) if (rc == 0 and "tran.tr" in o) else {"f_Hz": NAN, "P_W": NAN, "swing_V": 0.0}
    for j, (rc, lg, o) in zip(rest, run_batch(rest, lambda x: run_zest(make_osc_deck(pdk_name, dut_raw, x[0], x[1], x[2]), threads=1), workers=12)):
        rows[j] = eval_osc_tran(j[2], o["tran.tr"]) if (rc == 0 and "tran.tr" in o) else {"f_Hz": NAN, "P_W": NAN, "swing_V": 0.0}

    f27 = rows[("tt", 27, v_nom)]["f_Hz"]
    tc_by_corner = {}
    for c in CORNERS:
        fc = [rows[(c, tc, v_nom)]["f_Hz"] for tc in OSC_TEMPS]
        fc27 = rows[(c, 27, v_nom)]["f_Hz"]
        tc_by_corner[c] = (worst(fc, max) - worst(fc, min)) / fc27 / 165.0 * 1e6 if is_fin(fc27) else NAN

    return {
        "f27_Hz": f27,
        "f_vs_T_Hz": {f"{tc}": rows[("tt", tc, v_nom)]["f_Hz"] for tc in OSC_TEMPS},
        "TC_ppm_per_C": tc_by_corner["tt"],
        "TC_by_corner_ppm_per_C": tc_by_corner,
        "TC_worst_corners_ppm_per_C": worst(tc_by_corner.values(), max),
        "supply_pct_per_V": abs(rows[("tt", 27, v_hi)]["f_Hz"] - rows[("tt", 27, v_lo)]["f_Hz"]) / f27 / (v_hi - v_lo) * 100.0 if is_fin(f27) else NAN,
        "P_W": rows[("tt", 27, v_nom)]["P_W"],
        "swing_V": rows[("tt", 27, v_nom)]["swing_V"],
        "osc_corners": all(is_fin(rows[(c, tc, v_nom)]["f_Hz"]) for c in CORNERS for tc in OSC_TEMPS),
    }


MEASURE = {
    "amp": measure_amp,
    "amp_clk": measure_amp_clk,
    "comp": measure_comp,
    "pd": measure_pd,
    "vco": measure_vco_all,
    "vco_flicker": measure_vco_all,
    "osc": measure_osc,
}


def measure(pdk_name: str, q: str, path: Path, done: dict) -> dict:
    """Measure a netlist once per bench; `done` keeps results of questions that share a bench and a netlist."""
    fn = MEASURE[questions_for_pdk(pdk_name)[q]["bench"]]
    text = path.read_text()
    key = (fn, text)
    if key not in done:
        t0 = time.time()
        r = fn(pdk_name, text)
        r.update(
            runtime_s=round(time.time() - t0, 2),
            dut=str(path.relative_to(SIM)),
            author=dut_author(text),
            pdk=pdk_name,
            simulator="zest",
        )
        done[key] = r
    return done[key]


def main(argv):
    cmd = argv.pop(0)
    pdks = list(PDK_ORDER)
    if "--pdk" in argv:
        i = argv.index("--pdk")
        pdks = [argv[i + 1]]
        del argv[i : i + 2]
    for p in pdks:
        set_pdk(p)
        base = json.loads((SIM / "out" / p / "baseline.json").read_text())
        f = SIM / "out" / p / ("baseline_zest.json" if cmd == "baseline" else "records.json")
        if cmd == "record" and not f.is_file():
            continue
        done: dict = {}
        for q in argv or list(BASELINES):
            data = json.loads(f.read_text()) if f.is_file() else {}
            if cmd == "record" and q not in data:
                continue
            path = SIM / "records" / p / f"{q}.sp" if cmd == "record" else baseline_dut_path(q, p, SIM)
            try:
                r = measure(p, q, path, done)
            except Exception as e:  # keep going: the other questions do not depend on this one
                print(f"{p} {q} FAILED {type(e).__name__}: {str(e)[-300:]}", flush=True)
                continue
            if cmd == "record":
                data[q][-1]["zest"] = r
            else:
                data[q] = r
            res = score(q, r, base[q], p)
            f.write_text(json.dumps(data, indent=1 if cmd == "record" else 2, default=float) + "\n")
            failed = [(g["metric"], g["value"]) for g in res["gates"] if not g["pass"]]
            print(f"{p} {q} {res['metric']} zest {res['value']:.4g} ngspice baseline {res['baseline']:.4g} failed {failed} {r['runtime_s']} s", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
