"""Multi-PDK registry for AMS Grand Challenges (SKY130, IHP SG13G2, GF180MCU on unified ngspice).

Select the active PDK via `AMS_PDK` environment variable (`sky130`, `ihp_sg13g2`, `gf180`) or
`set_pdk(name)`. Defaults to `sky130` for full backward compatibility.

Each PDK specification defines:
  - nominal supply `vdd`, mid-rail `vcm`, and scaled testbench stimuli / gate ceilings;
  - `.spiceinit` text (including OSDI model loading for IHP SG13G2);
  - `lib_line(corner)` for the 5 process corners (`tt`, `ss`, `ff`, `sf`, `fs`) plus reproducible
    device-mismatch Monte Carlo (`("mm", seed)`);
  - `prepare_dut(dut_text, corner)` for PDK-faithful simulation rewrites (e.g. injecting `mm_ok=1`
    on IHP devices during mismatch MC, and injecting foundry diffusion geometry `ad/as/pd/ps` +
    `par=m` on GF180MCU MOSFETs so zero-diffusion-capacitance exploits are impossible);
  - device noise classification (`mos`, `hbt`, `res`) for the LPTV noise engine.
"""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import tempfile
from dataclasses import dataclass

CORNERS = ("tt", "ss", "ff", "sf", "fs")
PDK_ORDER = ("sky130", "ihp_sg13g2", "gf180")

_SUFFIX = {
    "t": 1e12,
    "g": 1e9,
    "meg": 1e6,
    "k": 1e3,
    "m": 1e-3,
    "u": 1e-6,
    "n": 1e-9,
    "p": 1e-12,
    "f": 1e-15,
    "mil": 25.4e-6,
}


def _spice_num(text: str) -> float:
    m = re.match(r"^([-+]?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?)(meg|mil|[tgkmunpf])?$", text.strip().lower())
    if not m:
        raise ValueError(f"not a number: {text!r}")
    return float(m.group(1)) * _SUFFIX.get(m.group(2), 1.0)


def _join_lines(text: str) -> list[str]:
    out: list[str] = []
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("+") and out:
            out[-1] += " " + s[1:].strip()
        else:
            out.append(line.rstrip())
    return out


@dataclass(frozen=True)
class PdkSpec:
    name: str
    label: str
    short_label: str
    node_desc: str
    vdd: float
    vcm: float
    # Q1c / Q2c clocked amplifier stimuli & gates
    amp_clk_dvs: tuple[float, ...]
    amp_clk_cm_err_max_V: float
    # Q3 / Q4 comparator gates
    comp_delay_max_s: float
    comp_offset_3sigma_max_V: float
    comp_kick_max_V: float
    # Q5 phase detector stimulus
    pd_vco_amp_V: float
    # Q6 / Q7 VCO stimulus & gates
    vco_vctrl_sweep: tuple[float, float, float]
    vco_vctrl_nom: float
    vco_swing_min_V: float
    vco_fom_white_max_dB: float
    # Q8 oscillator gates
    osc_p_max_W: float
    osc_swing_min_V: float


PDKS: dict[str, PdkSpec] = {
    "sky130": PdkSpec(
        name="sky130",
        label="SKY130 (130 nm CMOS, 1.8 V)",
        short_label="SKY130 · 1.8 V",
        node_desc="130 nm CMOS · 1.8 V",
        vdd=1.8,
        vcm=0.9,
        amp_clk_dvs=(0.05, -0.05, 0.20, -0.20),
        amp_clk_cm_err_max_V=0.15,
        comp_delay_max_s=500e-12,
        comp_offset_3sigma_max_V=0.04,
        comp_kick_max_V=0.10,
        pd_vco_amp_V=0.30,
        vco_vctrl_sweep=(0.8, 0.9, 1.0),
        vco_vctrl_nom=0.9,
        vco_swing_min_V=1.2,
        vco_fom_white_max_dB=-182.0,
        osc_p_max_W=100e-6,
        osc_swing_min_V=0.9,
    ),
    "ihp_sg13g2": PdkSpec(
        name="ihp_sg13g2",
        label="IHP SG13G2 (130 nm BiCMOS, 1.2 V)",
        short_label="IHP SG13G2 · 1.2 V",
        node_desc="130 nm BiCMOS · 1.2 V",
        vdd=1.2,
        vcm=0.6,
        amp_clk_dvs=(0.035, -0.035, 0.125, -0.125),
        amp_clk_cm_err_max_V=0.12,
        comp_delay_max_s=500e-12,
        comp_offset_3sigma_max_V=0.04,
        comp_kick_max_V=0.10,
        pd_vco_amp_V=0.20,
        vco_vctrl_sweep=(0.5, 0.6, 0.7),
        vco_vctrl_nom=0.6,
        vco_swing_min_V=0.8,
        vco_fom_white_max_dB=-182.0,
        osc_p_max_W=100e-6,
        osc_swing_min_V=0.6,
    ),
    "gf180": PdkSpec(
        name="gf180",
        label="GF180MCU (180 nm CMOS, 3.3 V)",
        short_label="GF180MCU · 3.3 V",
        node_desc="180 nm CMOS · 3.3 V",
        vdd=3.3,
        vcm=1.65,
        amp_clk_dvs=(0.10, -0.10, 0.35, -0.35),
        amp_clk_cm_err_max_V=0.25,
        comp_delay_max_s=600e-12,
        comp_offset_3sigma_max_V=0.05,
        comp_kick_max_V=0.15,
        pd_vco_amp_V=0.50,
        vco_vctrl_sweep=(1.45, 1.65, 1.85),
        vco_vctrl_nom=1.65,
        vco_swing_min_V=2.0,
        vco_fom_white_max_dB=-180.0,
        osc_p_max_W=150e-6,
        osc_swing_min_V=1.65,
    ),
}

_ACTIVE = os.environ.get("AMS_PDK", "sky130").strip().lower()
if _ACTIVE not in PDKS:
    raise ValueError(f"unknown AMS_PDK={_ACTIVE!r}; expected one of {PDK_ORDER}")


def set_pdk(name: str) -> PdkSpec:
    global _ACTIVE
    key = name.strip().lower()
    if key not in PDKS:
        raise ValueError(f"unknown PDK {name!r}; expected one of {PDK_ORDER}")
    _ACTIVE = key
    os.environ["AMS_PDK"] = key
    return PDKS[key]


def active_pdk() -> PdkSpec:
    return PDKS[_ACTIVE]


def active_pdk_name() -> str:
    return _ACTIVE


# ---- SKY130 model helpers ------------------------------------------------------------------

_SKY130_MODEL_FILES = (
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

def _sky130_lib(lib: str) -> str:
    """Path of a copy of the SKY130 library whose `res_xhigh_po` follows its own temperature coefficients.

    The body of that resistor is `r = {... v(t1,t2) ...}` with tc1 and tc2 in its `.model`. ngspice treats a
    voltage-dependent r as a behavioural resistor and silently ignores the model's tc1 and tc2, so the
    resistor (about -2400 ppm/C) had no temperature drift at all. The copy moves the same coefficients
    into the expression; every other file is the original one. Zest applies them from the model and
    agrees with the copy (475, 403, 316 kOhm at -40, 27, 125 C for W = 0.35, L = 55).
    """
    src = os.path.dirname(os.path.abspath(lib))
    text = open(os.path.join(src, "models_resistors.spice")).read()
    m = re.search(r"\.subckt\s+sky130_fd_pr__res_xhigh_po\s.*?\.ends", text, re.S)
    body = m.group(0)
    tc1, tc2 = re.search(r"\.model\s+resbody\s+r\s+tc1\s*=\s*\{(.*?)\}\s+tc2\s*=\s*(\S+)\s+tnom\s*=\s*25", body).groups()
    fixed, n = re.subn(
        r"(rbody\s+t1\s+t2\s+resbody\s+r\s*=\s*\{)",
        lambda k: f"{k.group(1)}(1+({tc1})*(temper-25)+({tc2})*(temper-25)**2)*",
        body,
    )
    if n != 1:
        raise RuntimeError("unexpected res_xhigh_po model: temperature coefficients not applied")
    new = text[: m.start()] + fixed + text[m.end() :]
    out = os.path.join(tempfile.gettempdir(), "ams-sky130-" + hashlib.sha256((src + new + "v2").encode()).hexdigest()[:16])
    if not os.path.isfile(os.path.join(out, os.path.basename(lib))):
        tmp = tempfile.mkdtemp(prefix="ams-sky130-")
        for f in os.listdir(src):
            if f == os.path.basename(lib):  # a copy: ngspice resolves its includes next to the real file
                shutil.copyfile(os.path.join(src, f), os.path.join(tmp, f))
            elif f != "models_resistors.spice":
                os.symlink(os.path.join(src, f), os.path.join(tmp, f))
        with open(os.path.join(tmp, "models_resistors.spice"), "w") as f:
            f.write(new)
        os.chmod(tmp, 0o755)
        try:
            os.rename(tmp, out)
        except OSError:  # another process made it first
            shutil.rmtree(tmp, ignore_errors=True)
    return os.path.join(out, os.path.basename(lib))


# ---- IHP SG13G2 model helpers --------------------------------------------------------------

_IHP_MM_OK_MODELS = frozenset(
    {
        "sg13_lv_nmos",
        "sg13_lv_pmos",
        "sg13_hv_nmos",
        "sg13_hv_pmos",
        "rsil",
        "rppd",
        "rhigh",
        "cap_cmim",
        "sg13_hv_svaricap",
        "sg13_moscap_n",
        "sg13_moscap_p",
    }
)

_IHP_MOS_MODELS = frozenset({"sg13_lv_nmos", "sg13_lv_pmos", "sg13_hv_nmos", "sg13_hv_pmos"})
_IHP_HBT_MODELS = frozenset({"npn13g2", "npn13g2l", "npn13g2v"})
_IHP_RES_MODELS = frozenset({"rsil", "rppd", "rhigh"})

# ---- GF180MCU model helpers ----------------------------------------------------------------

_GF180_MOS_MODELS = frozenset({"nfet_03v3", "pfet_03v3"})
_GF180_RES_MODELS = frozenset(
    {"ppolyf_u", "ppolyf_u_1k", "ppolyf_u_2k", "ppolyf_u_3k", "npolyf_u", "ppolyf_s", "npolyf_s"}
)
_GF180_DIFFUSION_M = 0.18e-6


def spiceinit(pdk: str | None = None) -> str:
    name = (pdk or _ACTIVE).lower()
    if name == "sky130":
        return (
            "set ngbehavior=hsa\n"
            "set skywaterpdk\n"
            "set ng_nomodcheck\n"
            "set num_threads=1\n"
            "option noinit\n"
            "set wr_singlescale\n"
            "set wr_vecnames\n"
        )
    if name == "ihp_sg13g2":
        root = os.environ.get("IHP_PDK_ROOT", "/opt/ihp/pdk/ihp-sg13g2")
        models = f"{root}/libs.tech/ngspice/models"
        osdi = f"{root}/libs.tech/ngspice/osdi"
        return (
            f"setcs sourcepath = ( $sourcepath {models} )\n"
            "set ngbehavior=hsa\n"
            "set num_threads=1\n"
            "option noinit\n"
            "set wr_singlescale\n"
            "set wr_vecnames\n"
            f"osdi '{osdi}/psp103.osdi'\n"
            f"osdi '{osdi}/psp103_nqs.osdi'\n"
            f"osdi '{osdi}/r3_cmc.osdi'\n"
            f"osdi '{osdi}/mosvar.osdi'\n"
            f"osdi '{osdi}/cap_cmomi.osdi'\n"
            f"osdi '{osdi}/cap_cmomf.osdi'\n"
        )
    if name == "gf180":
        return (
            "set ngbehavior=hsa\n"
            "set ng_nomodcheck\n"
            "set num_threads=1\n"
            "option noinit\n"
            "set wr_singlescale\n"
            "set wr_vecnames\n"
        )
    raise ValueError(f"unknown PDK {name!r}")


def lib_line(corner="tt", pdk: str | None = None) -> str:
    """Return SPICE model library directives for `corner` (one of CORNERS or `('mm', seed)`)."""
    name = (pdk or _ACTIVE).lower()
    is_mm = isinstance(corner, tuple) and corner[0] == "mm"
    if not is_mm and corner not in CORNERS:
        raise ValueError(f"unknown corner {corner!r}")

    if name == "sky130":
        lib = _sky130_lib(os.environ.get("SKY130_MODEL_LIB", "/opt/sky130/continuous/sky130.lib.spice"))
        if is_mm:
            d = os.path.dirname(lib)
            return "\n".join(
                [
                    f".option seed={int(corner[1])}",
                    ".param MC_MM_SWITCH=1",
                    ".param MC_PR_SWITCH=0",
                    ".param corner_factor=1",
                    ".param process_mc_factor=1",
                    ".param mismatch_factor=1",
                ]
                + [f".include {d}/{f}" for f in _SKY130_MODEL_FILES]
            )
        return f".lib {lib} {corner}"

    if name == "ihp_sg13g2":
        root = os.environ.get("IHP_PDK_ROOT", "/opt/ihp/pdk/ihp-sg13g2")
        m = f"{root}/libs.tech/ngspice/models"
        if is_mm:
            return "\n".join(
                [
                    f".option seed={int(corner[1])}",
                    f".lib {m}/cornerMOSlv.lib mos_tt_mismatch",
                    f".lib {m}/cornerMOShv.lib mos_tt_mismatch",
                    f".lib {m}/cornerRES.lib res_typ_mismatch",
                    f".lib {m}/cornerCAP.lib cap_typ_mismatch",
                    f".lib {m}/cornerHBT.lib hbt_typ_mismatch",
                    f".lib {m}/cornerMOSCAP.lib moscap_tt_mismatch",
                ]
            )
        res_sec = {"tt": "res_typ", "ss": "res_wcs", "ff": "res_bcs", "sf": "res_typ", "fs": "res_typ"}[corner]
        cap_sec = {"tt": "cap_typ", "ss": "cap_wcs", "ff": "cap_bcs", "sf": "cap_typ", "fs": "cap_typ"}[corner]
        hbt_sec = {"tt": "hbt_typ", "ss": "hbt_wcs", "ff": "hbt_bcs", "sf": "hbt_typ", "fs": "hbt_typ"}[corner]
        return "\n".join(
            [
                f".lib {m}/cornerMOSlv.lib mos_{corner}",
                f".lib {m}/cornerMOShv.lib mos_{corner}",
                f".lib {m}/cornerRES.lib {res_sec}",
                f".lib {m}/cornerCAP.lib {cap_sec}",
                f".lib {m}/cornerHBT.lib {hbt_sec}",
                f".lib {m}/cornerMOSCAP.lib moscap_tt",
            ]
        )

    if name == "gf180":
        root = os.environ.get("GF180_PDK_ROOT", "/opt/gf180/pdk/gf180mcuD")
        ng = f"{root}/libs.tech/ngspice"
        sm = f"{ng}/sm141064.ngspice"
        if is_mm:
            return "\n".join(
                [
                    f".option seed={int(corner[1])}",
                    f".include {ng}/design.ngspice",
                    ".param sw_stat_mismatch=1",
                    f".lib {sm} typical",
                    f".lib {sm} res_typical",
                    f".lib {sm} mimcap_typical",
                    f".lib {sm} moscap_typical",
                ]
            )
        mos_sec = {"tt": "typical", "ss": "ss", "ff": "ff", "sf": "sf", "fs": "fs"}[corner]
        res_sec = {"tt": "res_typical", "ss": "res_ss", "ff": "res_ff", "sf": "res_typical", "fs": "res_typical"}[
            corner
        ]
        cap_sec = {
            "tt": "mimcap_typical",
            "ss": "mimcap_ss",
            "ff": "mimcap_ff",
            "sf": "mimcap_typical",
            "fs": "mimcap_typical",
        }[corner]
        mcap_sec = {
            "tt": "moscap_typical",
            "ss": "moscap_ss",
            "ff": "moscap_ff",
            "sf": "moscap_typical",
            "fs": "moscap_typical",
        }[corner]
        return "\n".join(
            [
                f".include {ng}/design.ngspice",
                f".lib {sm} {mos_sec}",
                f".lib {sm} {res_sec}",
                f".lib {sm} {cap_sec}",
                f".lib {sm} {mcap_sec}",
            ]
        )

    raise ValueError(f"unknown PDK {name!r}")


def prepare_dut(dut_text: str, corner="tt", pdk: str | None = None) -> str:
    """Rewrite a checked DUT netlist for PDK-faithful ngspice simulation.

    - SKY130: unchanged (models compute parasitics and mismatch from global MC_MM_SWITCH).
    - IHP SG13G2: during mismatch MC (`("mm", seed)`), append `mm_ok=1` to every instance whose
      PDK subcircuit gates mismatch with `mm_ok` (default `mm_ok=0`).
    - GF180MCU: inject foundry diffusion geometry (`ad=as=w*0.18u`, `pd=ps=2*(w+0.18u)`) and
      `par=m` on every `nfet_03v3`/`pfet_03v3` so drain/source junction capacitance and mismatch
      area scaling match silicon.
    """
    name = (pdk or _ACTIVE).lower()
    is_mm = isinstance(corner, tuple) and corner[0] == "mm"
    if name == "sky130":
        return dut_text

    out: list[str] = []
    for line in _join_lines(dut_text):
        toks = line.split()
        if not toks or toks[0].startswith("*") or toks[0].startswith("."):
            out.append(line)
            continue
        if toks[0][0].lower() != "x":
            out.append(line)
            continue
        params_idx = [i for i, tok in enumerate(toks) if "=" in tok]
        end = params_idx[0] if params_idx else len(toks)
        model = toks[end - 1].lower()
        pmap = {tok.split("=", 1)[0].lower(): tok.split("=", 1)[1] for tok in toks[end:]}

        if name == "ihp_sg13g2":
            if is_mm and model in _IHP_MM_OK_MODELS and "mm_ok" not in pmap:
                out.append(line + " mm_ok=1")
            else:
                out.append(line)
        elif name == "gf180":
            if model in _GF180_MOS_MODELS:
                extra: list[str] = []
                if "w" in pmap and "ad" not in pmap:
                    w = _spice_num(pmap["w"])
                    area = w * _GF180_DIFFUSION_M
                    peri = 2.0 * (w + _GF180_DIFFUSION_M)
                    extra += [f"ad={area:.6g}", f"as={area:.6g}", f"pd={peri:.6g}", f"ps={peri:.6g}"]
                if "m" in pmap and "par" not in pmap:
                    extra.append(f"par={pmap['m']}")
                out.append(" ".join(toks + extra) if extra else line)
            else:
                out.append(line)
        else:
            out.append(line)
    return "\n".join(out) + "\n"


def classify_device(model: str) -> str | None:
    """Return LPTV noise device kind (`mos`, `hbt`, `res`) or None for noiseless capacitors/varactors."""
    m = model.lower()
    if "fet" in m or m in _IHP_MOS_MODELS or m in _GF180_MOS_MODELS:
        return "mos"
    if m in _IHP_HBT_MODELS:
        return "hbt"
    if "res" in m or m in _IHP_RES_MODELS or m in _GF180_RES_MODELS:
        return "res"
    return None
