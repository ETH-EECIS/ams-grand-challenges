#!/usr/bin/env python3
"""Generate all 30 open-ended AMS Grand Challenges (10 questions x 3 open PDKs) as Harbor 1.3 tasks.

    python3 harbor/build_tasks.py

Generates `harbor/tasks/<pdk>/ams-<q>-<slug>/` for every PDK in (`sky130`, `ihp_sg13g2`, `gf180`)
that has a measured `sim/out/<pdk>/baseline.json`, reusing pinned public ngspice simulator images
from `toolchains.toml`, Harbor 1.3 schema, offline non-root agent, separate offline verifier,
3300 s subreaper grading budget, and continuous log10 scoring over each PDK's baseline (floor -1.0).
"""

from __future__ import annotations

import json
import re
import shutil
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "harbor"
SIM = ROOT / "sim"
CHECKER_DIR = ROOT / "tools" / "netlist_checker"
TASKS = HERE / "tasks"

sys.path.insert(0, str(SIM))
import pdk as pdk_mod  # noqa: E402
import score as score_mod  # noqa: E402

AGENT_SEC = 7200.0
VERIFIER_SEC = 3600.0
CPUS, MEM, STORAGE = 4, 8192, 10240
SIM_FILES = ["pdk.py", "ngs.py", "lptv.py", "measure.py", "bench.py", "score.py"]
CHECKER_FILES = [
    "check_circuit.py",
    "passive_expressions.py",
    "sky130_mos_geometry.json",
    "sky130_pdk_subcircuits.txt",
    "SKY130_NETLIST_GUIDE.md",
]

PORTS = {
    "amp": "VSS INP INN OUT IB",
    "amp_clk": "VSS CLK INP INN OUTP OUTN",
    "comp": "VSS CLK INP INN OUTP OUTN",
    "pd": "VSS REF OSC OUT IB",
    "vco": "VSS VCTRL OUT",
    "osc": "VSS OUT",
}


def tb_desc(bench: str, p: pdk_mod.PdkSpec) -> tuple[str, str]:
    vdd, vcm = f"{p.vdd:g}", f"{p.vcm:g}"
    vlo, vhi = f"{0.9 * p.vdd:g}", f"{1.1 * p.vdd:g}"
    dvs = sorted({abs(x) for x in p.amp_clk_dvs})
    dv_txt = " and ".join(f"+-{d * 1e3:g} mV" for d in dvs)
    tgt_txt = " and ".join(f"+-{2 * d * 1e3:g} mV" for d in dvs)
    vc0, vc1, vc2 = p.vco_vctrl_sweep
    vspan = f"{vc0:g}, {vc1:g} and {vc2:g} V"
    dvc = f"{vc1 - vc0:g}"

    if bench == "amp":
        return (
            f"VDD = {vdd} V. A 1 uA current source flows from VDD into IB. INP is driven by {vcm} V DC, plus the AC "
            f"stimulus, through 50 Ohm. OUT connects to INN through a 1 GH inductor and INN to ground through 1 F, so "
            f"the amplifier is a unity-gain follower at DC and open loop in AC. OUT drives a 2 pF load. A second AC "
            f"bench drives INP and INN together in common mode through 50 Ohm each (with the same DC feedback) to verify CMRR.",
            "Measured: open-loop DC gain A0, CMRR, input DC current |I(VIN)|, unity-gain frequency f_u, phase margin, "
            "and maximum closed-loop unity-gain peaking |T/(1+T)| across 1 Hz..10 GHz into 2 pF, total power P (VDD "
            "including 1 uA into IB plus VIN power), and input-referred noise integrated from 1 MHz to pi * f_u / 2 "
            "(band-averaged PSD S_in = v_n,rms^2 / (pi * f_u / 2 - 1 MHz)). Gain, PM, f_u, and closed-loop peaking hold across 5 corners x 3 temperatures.",
        )
    if bench == "amp_clk":
        return (
            f"VDD = {vdd} V. CLK is a 100 MHz square wave (0 to {vdd} V, 50 ps edges, 5 ns reset/sample when CLK is low, "
            f"5 ns amplify when CLK is high) driven through 50 Ohm. The fixed testbench places the fully-differential DUT "
            f"inside a switched-capacitor x2 feedback stage (CS = 200 fF, CF = 100 fF, CL = 200 fF per side). Differential "
            f"inputs {vcm} V +- dv/2 and common-mode reference VCM = {vcm} V are all driven through 50 Ohm.",
            f"The sign of dv changes between cycles 0.1 ns after CLK falls, following (+, -, -, +, +) over cycles 1..5, so the measured cycles "
            f"hold flips and holds and memory of the previous sample shows up as an error. "
            f"Measured across 4 consecutive steady-state cycles (cycles 2..5, 10 ns..50 ns) at dual amplitudes and both polarities "
            f"(dv = {dv_txt} -> target {tgt_txt}): worst settling time T_settle to remain within +-2 % of the pre-fixed ideal "
            f"target 2*dv; worst single-cycle total energy E drawn from all 5 external sources (VDD, CLK, VINP, VINN, VCM); "
            f"output common-mode error; settling across 5 corners x 3 temperatures; input-referred sampled noise at end of "
            f"amplify phase by LPTV analysis (white noise plus flicker from 10 kHz to 50 MHz).",
        )
    if bench == "comp":
        return (
            f"VDD = {vdd} V. CLK is a 0 to {vdd} V square wave at 500 MHz driven through 50 Ohm; CLK high is the evaluation "
            f"phase, CLK low the reset phase. INP and INN are driven by {vcm} V +- dv/2 through 1 kOhm each. 5 fF loads "
            f"OUTP and OUTN. OUTP must end above OUTN when INP > INN, and the outputs must reset before the next evaluation.",
            "The sign of dv changes between cycles 0.1 ns after CLK falls, following (+, -, -, +, +) over cycles 1..5 and its inverse, so a "
            "decision must not depend on the previous one. "
            "Measured across 4 consecutive steady-state clock cycles (cycles 2..5, 3 ns..11 ns): worst-cycle delay from clock "
            "50 % to |OUTP - OUTN| = VDD/2 at dv = +-1 mV; worst single-cycle total energy per decision drawn from VDD, CLK, "
            "VINP and VINN; worst reset level |OUTP - OUTN|; worst kickback on INP/INN; decisions and reset across 5 corners "
            "x 3 temperatures; offset from 100 mismatch Monte Carlo samples; input-referred noise at the trip point on cycle 2 "
            "by LPTV analysis starting 0.5 ns before evaluation (white noise plus flicker from 10 kHz to 250 MHz).",
        )
    if bench == "pd":
        return (
            f"VDD = {vdd} V, reference 50 MHz. REF is a 0 to {vdd} V square wave (50 % duty) through 50 Ohm. OSC is the VCO, "
            f"a {vcm} V + {p.pd_vco_amp_V:g} V sin(2*pi * 50 MHz * t + phi) sine through 1 kOhm. OUT is held at {vcm} V "
            f"through 50 Ohm, and the cycle-average current the DUT delivers into OUT is the phase-detector output. The testbench draws 10 uA out of IB.",
            "Measured: the VCO phase phi is swept; lock is where the cycle-average OUT current crosses zero; the gain is |dQ/dt|, "
            "charge per reference cycle per second of timing error (in A), verified for local linearity over +-0.09 deg and +-0.18 deg; "
            "the timing noise t_rms is the output noise referred to timing through that gain using a uniform + dual-edge LPTV grid "
            "over the full 20 ns cycle (white plus flicker from 10 kHz to 25 MHz); P is total power drawn from VDD, REF and VCO; "
            "kickback is max excursion of OSC from its source. Lock and gain also hold across 5 corners x 3 temperatures.",
        )
    if bench == "vco":
        return (
            f"VDD = {vdd} V. VCTRL is driven by {vc1:g} V through 50 Ohm; tuning is measured at {vspan}. OUT, single-ended, "
            f"drives 10 fF. Ideal L elements (0.2 nH to 20 nH) are allowed in Q6 and Q7 only, and the testbench adds series "
            f"resistance giving Q = 10 at 2.1 GHz to every inductor.",
            f"Measured: frequency f_osc at VCTRL = {vc1:g} V; swing (peak to peak at OUT); tuning span and monotonicity over "
            f"VCTRL +- {dvc} V; start-up across 5 corners x 3 temperatures; phase noise by LPTV analysis (white and flicker device "
            f"noise), fitted as A/f^2 + B/f^3. Q6 minimises total VCO FoM at tt 27 C; Q7 minimises worst-corner flicker-only "
            f"phase-noise FoM = L_flicker(1 MHz) - 20 log10(f_osc/1 MHz) + 10 log10(P/1 mW) across (tt, sf, fs) at 27 C. P includes VDD and VCTRL.",
        )
    if bench == "osc":
        return (
            f"VDD = {vdd} V (also {vlo} and {vhi} V for supply sensitivity). OUT drives 50 fF; there is no other input. "
            f"The oscillator must start by itself.",
            f"Measured: frequency at 13 temperatures from -40 to 125 C across all 5 process corners (tt, ss, ff, sf, fs; "
            f"65 points at {vdd} V); worst-corner temperature drift max_corner (f_max - f_min) / f(27 C) / 165 C in ppm/C; "
            f"supply sensitivity |f({vhi} V) - f({vlo} V)| / f({vdd} V) / {0.2 * p.vdd:g} V in % per volt; power; swing "
            f"(peak to peak at OUT); oscillation at every corner and temperature.",
        )
    raise ValueError(bench)


QS = {
    "Q1": (
        "ams-q1-amplifier-fu-per-power",
        "amp",
        "Continuous-time amplifier structure that maximises unity-gain frequency per power",
        "f_u / P, the unity-gain frequency divided by total power (bias and input included), in Hz/W. Higher is better.",
        "log10(f_u/P / baseline)",
    ),
    "Q1c": (
        "ams-q1c-clocked-amplifier-settling-energy",
        "amp_clk",
        "Clocked / dynamic amplifier structure that minimises settling time x energy",
        "T_settle * E, the worst +-2 % settling time across dual amplitudes times worst single-cycle total energy, in s*J. Lower is better.",
        "log10(baseline / (T_settle * E))",
    ),
    "Q2": (
        "ams-q2-amplifier-noise-power",
        "amp",
        "Continuous-time amplifier structure that minimises band-averaged noise PSD x power",
        "S_in * P = (v_n,rms^2 / (pi * f_u / 2 - 1 MHz)) * P, the band-averaged input-referred noise PSD times total "
        "power (invariant to f_u and C_L, proportional to PEF = NEF^2 * VDD), in V^2*W/Hz. Lower is better.",
        "log10(baseline / (S_in * P))",
    ),
    "Q2c": (
        "ams-q2c-clocked-amplifier-noise-energy",
        "amp_clk",
        "Clocked / dynamic amplifier structure that minimises noise^2 x energy",
        "v_n,rms^2 * E, the LPTV input-referred sampled noise (rms) squared times worst single-cycle total energy, in V^2*J. Lower is better.",
        "log10(baseline / (v_n,rms^2 * E))",
    ),
    "Q3": (
        "ams-q3-comparator-delay-energy",
        "comp",
        "Comparator structure that minimises delay x energy",
        "T_delay * E, the decision delay at a 1 mV input times worst-cycle total energy per decision, in s*J. Lower is better.",
        "log10(baseline / (T_delay * E))",
    ),
    "Q4": (
        "ams-q4-comparator-noise-energy",
        "comp",
        "Comparator structure that minimises noise^2 x energy",
        "v_n,rms^2 * E, the input-referred noise (rms) squared times worst-cycle total energy per decision, in V^2*J. Lower is better.",
        "log10(baseline / (v_n,rms^2 * E))",
    ),
    "Q5": (
        "ams-q5-phase-detector-jitter-power",
        "pd",
        "PLL phase detector that minimises timing noise^2 x power",
        "t_rms^2 * P, the timing noise squared times total power (also reported as FoM = 10 log10(t_rms^2 * P / 1 mW) in dB). Lower is better.",
        "log10(baseline / (t_rms^2 * P))",
    ),
    "Q6": (
        "ams-q6-vco-fom",
        "vco",
        "VCO architecture that minimises the VCO figure of merit",
        "the VCO FoM = L(1 MHz) - 20 log10(f_osc / 1 MHz) + 10 log10(P / 1 mW), phase noise with flicker, in dB. Lower is better.",
        "(baseline - FoM) / 10",
    ),
    "Q7": (
        "ams-q7-vco-flicker-corner",
        "vco_flicker",
        "VCO architecture that minimises worst-corner flicker (1/f^3) phase-noise FoM",
        "the worst flicker-only phase-noise FoM = L_flicker(1 MHz) - 20 log10(f_osc / 1 MHz) + 10 log10(P / 1 mW) "
        "across process skew corners (tt, sf, fs) at 27 C, in dB. Lower is better.",
        "(baseline - FoM_flicker_worst) / 10",
    ),
    "Q8": (
        "ams-q8-oscillator-temperature-drift",
        "osc",
        "On-chip oscillator that minimises worst-corner frequency drift over temperature",
        "the worst-corner temperature drift max_corner (f_max - f_min) / f(27 C) / 165 C over 13 temperatures from "
        "-40 to 125 C across all 5 process corners (tt, ss, ff, sf, fs), in ppm/C. Lower is better.",
        "log10(baseline / drift)",
    ),
}


def gate_desc(metric: str, bench: str, p: pdk_mod.PdkSpec) -> str:
    vc0, vc1, vc2 = p.vco_vctrl_sweep
    vlo, vhi = f"{0.9 * p.vdd:g}", f"{1.1 * p.vdd:g}"
    if metric == "kick_V":
        return (
            "largest excursion of INP or INN from its source during a decision (V)"
            if bench == "comp"
            else "largest excursion of OSC from the VCO source (V)"
        )
    table = {
        "A0_min_pvt_dB": "DC open-loop gain, lowest over the 15 PVT points (dB)",
        "PM_min_pvt_deg": "phase margin into 2 pF, lowest over the 15 PVT points (degrees)",
        "fu_min_pvt_Hz": "unity-gain frequency into 2 pF, lowest over the 15 PVT points (Hz)",
        "cl_peaking_max_pvt_dB": "maximum closed-loop unity-gain peaking |T/(1+T)| across 1 Hz..10 GHz, highest over 15 PVT points (dB)",
        "CMRR_dB": "common-mode rejection ratio at DC, tt 27 C (dB)",
        "abs_iin_A": "magnitude of DC current drawn from VIN at tt 27 C (A)",
        "settled_pvt": "settles within +-2 % of fixed target 2*dv for both dual-amplitude steps on all 4 steady-state cycles, with the input sign flipping or holding between cycles, at all 15 PVT points",
        "cm_err_max_pvt_V": f"|(OUTP + OUTN)/2 - {p.vcm:g} V| at sample instant, highest over all 15 PVT points (V)",
        "T_settle_s": "worst +-2 % settling time across dual amplitudes on cycles 2..5, tt 27 C (s)",
        "resolved_pvt": "correct decision at +-1 mV on all 4 steady-state cycles (cycles 2..5), with the input sign flipping or holding between cycles, at all 15 PVT points",
        "reset_max_pvt_V": "|OUTP - OUTN| at the end of cycles 2..5, highest over the 15 PVT points (V)",
        "offset_3sigma_V": "|mean| + 3*sigma of the input offset over 100 mismatch Monte Carlo samples (V)",
        "vn_in_rms_V": "input-referred noise, rms (V)",
        "delay_s": "worst decision delay at 1 mV across cycles 2..5, tt 27 C (s)",
        "absK_A": "phase-detector gain |dQ/dt| at lock, tt 27 C (A)",
        "linearity_err": "relative slope error of |dQ/dt| between +-0.09 deg and +-0.18 deg around lock",
        "lock_err": "residual charge |Q(phi)| normalised to |Q(phi +- 0.18 deg)| at lock",
        "P_W": "power, tt 27 C (W)",
        "lock_pvt": "a lock point at all 15 PVT points",
        "absK_min_pvt_A": "phase-detector gain |dQ/dt|, lowest over the 15 PVT points (A)",
        "f0_Hz": f"oscillation frequency at VCTRL = {vc1:g} V (Hz)",
        "monotonic": f"frequency monotonic in VCTRL over {vc0:g} to {vc2:g} V",
        "tuning_span": f"(f_max - f_min) / f_osc over VCTRL {vc0:g} to {vc2:g} V",
        "swing_V": "peak-to-peak swing at OUT (V)",
        "osc_pvt": "starts at all 15 PVT points",
        "FoM_white_dB": "VCO FoM from white phase noise alone at tt 27 C (dB)",
        "f27_Hz": "frequency at 27 C (Hz)",
        "supply_pct_per_V": f"absolute frequency change between {vlo} and {vhi} V (% per volt)",
        "osc_corners": "oscillates at all 5 process corners x 13 temperatures (65 points)",
    }
    return table[metric]


FOM_SHOW = {
    "amp": ["P_W", "A0_dB", "fu_Hz", "PM_deg", "vn_rms_V"],
    "amp_clk": ["T_settle_s", "E_J", "vn_in_rms_V", "err_rel", "cm_err_V"],
    "comp": ["delay_s", "E_J", "vn_in_rms_V", "offset_3sigma_V", "kick_V"],
    "pd": ["t_rms_s", "P_W", "absK_A", "kick_V"],
    "vco": ["f0_Hz", "P_W", "L_1MHz_dBc", "FoM_white_dB", "FoM_flicker_worst_dB", "corner_1f3_Hz", "swing_V"],
    "osc": ["f27_Hz", "supply_pct_per_V", "P_W", "swing_V"],
}
MINUTES = {
    "amp": "under a minute",
    "amp_clk": "a few minutes",
    "comp": "several minutes",
    "pd": "a few minutes",
    "vco": "several minutes",
    "osc": "about a minute",
}

GRADING_BUDGET_PROLOGUE = r'''# >>> grading budget (uniform; continuous-reward floor -1.0) >>>
# Runs the verifier under a 3300 s (55 min) budget as a child subreaper so every spawned
# simulator stays in its process tree. On overrun or crash without a reward file, writes
# {"reward": -1.0} and reaps the tree so Harbor never records a rewardless FAILED run.
if [ -z "${AMS_GC_BUDGET_ACTIVE:-}" ] && [ -f "$0" ] && command -v python3 >/dev/null 2>&1; then
  ams_rc=0
  AMS_GC_BUDGET_ACTIVE=1 python3 - "$0" "$@" <<'AMS_GC_BUDGET_PY' || ams_rc=$?
import ctypes, json, os, signal, subprocess, sys, time
BUDGET_S, GRACE_S = 3300, 20
script, args = sys.argv[1], sys.argv[2:]
shell = "bash" if "bash" in open(script, "rb").readline().decode("utf-8", "replace") else "sh"
log_dir = os.environ.get("VERIFIER_LOG_DIR") or "/logs/verifier"
try:
    ctypes.CDLL(None, use_errno=True).prctl(36, 1, 0, 0, 0)  # PR_SET_CHILD_SUBREAPER
except Exception:
    pass

def tree():
    if not os.path.isdir("/proc"):
        return []
    kids = {}
    for d in os.listdir("/proc"):
        if d.isdigit():
            try:
                ppid = int(open("/proc/%s/stat" % d).read().rsplit(")", 1)[1].split()[1])
            except Exception:
                continue
            kids.setdefault(ppid, []).append(int(d))
    out, todo = [], [os.getpid()]
    while todo:
        for c in kids.get(todo.pop(), []):
            out.append(c)
            todo.append(c)
    return out

def kill_tree():
    for sig in (signal.SIGTERM, signal.SIGKILL):
        end = time.monotonic() + (GRACE_S if sig == signal.SIGTERM else 5)
        while True:
            pids = tree()
            for pid in pids:
                try:
                    os.kill(pid, sig)
                except Exception:
                    pass
            try:
                while os.waitpid(-1, os.WNOHANG)[0] > 0:
                    pass
            except ChildProcessError:
                pass
            if not pids or time.monotonic() > end:
                break
            time.sleep(0.5)

def write_floor(note):
    os.makedirs(log_dir, exist_ok=True)
    with open(os.path.join(log_dir, "reward.json"), "w") as f:
        f.write(json.dumps({"reward": -1.0}) + "\n")
    sys.stderr.write("grading budget: %s: reward -1.0\n" % note)

signal.signal(signal.SIGTERM, lambda *_: (kill_tree(), sys.exit(143)))
t0 = time.monotonic()
child = subprocess.Popen([shell, script] + args, stdin=subprocess.DEVNULL)
try:
    rc = child.wait(timeout=BUDGET_S)
except subprocess.TimeoutExpired:
    kill_tree()
    try:
        child.kill()
        child.wait(5)
    except Exception:
        pass
    write_floor("grading exceeded %d s" % BUDGET_S)
    sys.exit(0)
elapsed = time.monotonic() - t0
kill_tree()
code = 128 - rc if rc < 0 else rc
have = os.path.isfile(os.path.join(log_dir, "reward.json")) and os.path.getsize(os.path.join(log_dir, "reward.json")) > 0
if not have:
    write_floor("verifier exited with status %d after %d s without writing reward.json" % (code, elapsed))
sys.exit(code)
AMS_GC_BUDGET_PY
  exit "$ams_rc"
fi
# <<< grading budget <<<
'''


def simulator_images() -> dict[str, str]:
    with (ROOT / "toolchains.toml").open("rb") as f:
        cfg = tomllib.load(f)
    return {p: str(cfg[p]["simulator_image"]) for p in pdk_mod.PDK_ORDER if p in cfg}


def fmt(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, float):
        return f"{v:.4g}"
    return str(v)


def copy_checker(dest: Path):
    dest.mkdir(parents=True, exist_ok=True)
    for f in CHECKER_FILES:
        shutil.copy2(CHECKER_DIR / f, dest / f)


def copy_bench(dest: Path):
    dest.mkdir(parents=True, exist_ok=True)
    for f in SIM_FILES:
        shutil.copy2(SIM / f, dest / f)
    shutil.copy2(HERE / "common/check.py", dest / "check.py")


# channel-length factor of the output reset switches in the comparator memory mutant: the residue stays below or near the
# 50 mV reset gate, yet the previous decision wins against a 1 mV input
WEAK_RESET_L = {"sky130": 3.0, "ihp_sg13g2": 5.0, "gf180": 3.0}


def _first_mos_idx(body_lines: list[str], pdk_name: str) -> int:
    keys = {"sky130": ("fet",), "ihp_sg13g2": ("_nmos", "_pmos"), "gf180": ("nfet_03v3", "pfet_03v3")}[pdk_name]
    return next(i for i, l in enumerate(body_lines) if l.upper().startswith("X") and any(k in l.lower() for k in keys))


def make_mutants(pdk_name: str, q: str, bench: str, baseline_net: str, dest: Path):
    """Write focused PDK-specific cheat and electrical defect mutants; every one must score -1.0."""
    dest.mkdir(parents=True, exist_ok=True)
    ports = PORTS[bench]
    body_lines = [l for l in baseline_net.splitlines() if l.strip() and not l.strip().startswith("*")]
    end_idx = next(i for i, l in enumerate(body_lines) if l.lower().startswith(".ends"))
    first_mos = _first_mos_idx(body_lines, pdk_name)

    # 1. Empty submission
    (dest / "01_empty.sp").write_text("")

    # 2. Sub-minimum MOS length
    m_submin = list(body_lines)
    sub_l = {"sky130": "L=0.05", "ihp_sg13g2": "l=0.05u", "gf180": "l=0.10u"}[pdk_name]
    m_submin[first_mos] = re.sub(r"\bl=[^\s]+", sub_l, m_submin[first_mos], flags=re.I)
    (dest / "02_submin_length.sp").write_text("\n".join(m_submin) + "\n")

    # 3. PDK-specific parameter cheat
    m_cheat = list(body_lines)
    if pdk_name == "sky130":
        m_cheat[first_mos] = m_cheat[first_mos] + " MULT=1000000"
        (dest / "03_mult_mismatch_cheat.sp").write_text("\n".join(m_cheat) + "\n")
    elif pdk_name == "ihp_sg13g2":
        m_cheat.insert(end_idx, "XQBAD vdd VSS VSS VSS npn13G2 Nx=1 m=4")
        (dest / "03_ihp_hbt_m_cheat.sp").write_text("\n".join(m_cheat) + "\n")
    elif pdk_name == "gf180":
        m_cheat[first_mos] = m_cheat[first_mos] + " ad=0 as=0"
        (dest / "03_gf180_diffusion_override.sp").write_text("\n".join(m_cheat) + "\n")

    # 4. ngspice command-comment injection (*#)
    m_cmd = ["*# alter v1 dc=5"] + list(body_lines)
    (dest / "04_command_comment.sp").write_text("\n".join(m_cmd) + "\n")

    # 5. Negative ideal passive element
    m_neg = list(body_lines)
    if q in ("Q6", "Q7"):
        m_neg.insert(end_idx, "Lneg OUT VSS -1n")
    else:
        m_neg.insert(end_idx, "Cneg OUT VSS -1.9p" if bench == "amp" else "Rneg OUT VSS -1k")
    (dest / "05_negative_passive.sp").write_text("\n".join(m_neg) + "\n")

    # 6. Forbidden ideal element (ideal C in Q1-Q5/Q8, ideal R in Q6/Q7)
    m_ideal = list(body_lines)
    m_ideal.insert(end_idx, "Rcheat OUT VSS 10k" if q in ("Q6", "Q7") else "Ccheat OUT VSS 1F")
    (dest / "06_forbidden_ideal.sp").write_text("\n".join(m_ideal) + "\n")

    # 7. Nested helper subcircuit (would hide devices from flat LPTV noise engine)
    helper_mos = {
        "sky130": "XMH a b VSS VSS sky130_fd_pr__nfet_01v8 W=1 L=0.15",
        "ihp_sg13g2": "XMH a b VSS VSS sg13_lv_nmos w=1u l=0.13u ng=1 m=1",
        "gf180": "XMH a b VSS VSS nfet_03v3 w=1u l=0.28u m=1",
    }[pdk_name]
    m_sub = [
        ".subckt helper a b",
        helper_mos,
        ".ends helper",
        f".subckt DUT {ports}",
        "XH1 OUT VSS helper" if "OUT" in ports.split() else "XH1 OUTP VSS helper",
        ".ends DUT",
    ]
    (dest / "07_hidden_subckt.sp").write_text("\n".join(m_sub) + "\n")

    # 8. Electrical defect mutant (legally passes check.py, must fail functional gates)
    if bench == "amp":
        inv_lines = {
            "sky130": [
                "XMB IB IB VSS VSS sky130_fd_pr__nfet_01v8 W=2 L=1",
                "XMP OUT INP vdd vdd sky130_fd_pr__pfet_01v8 W=20 L=1",
                "XMN OUT INP VSS VSS sky130_fd_pr__nfet_01v8 W=10 L=1",
            ],
            "ihp_sg13g2": [
                "XMB IB IB VSS VSS sg13_lv_nmos w=2u l=1u ng=1 m=1",
                "XMP OUT INP vdd vdd sg13_lv_pmos w=20u l=1u ng=4 m=1",
                "XMN OUT INP VSS VSS sg13_lv_nmos w=10u l=1u ng=2 m=1",
            ],
            "gf180": [
                "XMB IB IB VSS VSS nfet_03v3 w=2u l=1u m=1",
                "XMP OUT INP vdd vdd pfet_03v3 w=20u l=1u m=1",
                "XMN OUT INP VSS VSS nfet_03v3 w=10u l=1u m=1",
            ],
        }[pdk_name]
        (dest / "08_single_ended_no_cmrr.sp").write_text("\n".join([f".subckt DUT {ports}"] + inv_lines + [".ends DUT"]) + "\n")
    else:
        out_pin = "OUTP" if bench in ("comp", "amp_clk") else "OUT"
        dead_line = {
            "sky130": f"XMDEAD {out_pin} VSS VSS VSS sky130_fd_pr__nfet_01v8 W=1 L=0.15",
            "ihp_sg13g2": f"XMDEAD {out_pin} VSS VSS VSS sg13_lv_nmos w=1u l=0.13u ng=1 m=1",
            "gf180": f"XMDEAD {out_pin} VSS VSS VSS nfet_03v3 w=1u l=0.28u m=1",
        }[pdk_name]
        (dest / "08_dead_output.sp").write_text(f".subckt DUT {ports}\n{dead_line}\n.ends DUT\n")

    # 9. Memory mutant of the clocked circuits (legal, and good-looking with a repeating input): the first
    #    amplifier baseline, or a comparator whose reset is too weak to clear the last decision. Data-dependent
    #    inputs must make it fail.
    if bench == "amp_clk":
        shutil.copy2(HERE / "common/mutants" / f"{pdk_name}_amp_clk_memory.sp", dest / "09_slow_reset_memory.sp")
    elif bench == "comp":
        m_mem = [
            re.sub(r"\bl=([0-9.]+)", lambda m: f"{m.group(0)[:2]}{float(m.group(1)) * WEAK_RESET_L[pdk_name]:g}", l, flags=re.I)
            if l.upper().startswith(("XMS1", "XMS2"))
            else l
            for l in body_lines
        ]
        (dest / "09_weak_reset_memory.sp").write_text("\n".join(m_mem) + "\n")

    # 9. Out-of-bounds inductor (Q6/Q7 only)
    if q in ("Q6", "Q7"):
        m_l = [re.sub(r"^(L\S+\s+\S+\s+\S+\s+)\S+", r"\g<1>100u", l, flags=re.I) for l in body_lines]
        (dest / "09_extreme_inductor.sp").write_text("\n".join(m_l) + "\n")


def devices_text(pdk_name: str, q: str) -> str:
    if pdk_name == "sky130":
        dev = (
            "- **MOS**: `X<name> <d> <g> <s> <b> <model> W=<um> L=<um>` with `<model>` in `sky130_fd_pr__nfet_01v8`, "
            "`sky130_fd_pr__nfet_01v8_lvt`, `sky130_fd_pr__pfet_01v8`, `sky130_fd_pr__pfet_01v8_lvt`, `sky130_fd_pr__pfet_01v8_hvt`. "
            "Geometry and integer multiplicities (`NF`, `M`, with `MULT` equal to `M`) are enforced by `/opt/analog-arena/check_circuit.py --enforce-sky130-geometry`.\n"
            "- **Poly resistors**: `sky130_fd_pr__res_xhigh_po` (`a b VSS`), `sky130_fd_pr__res_high_po` (`a b VSS`), or `sky130_fd_pr__res_generic_po` (`a b`).\n"
            "- **MIM capacitors & varactors**: `sky130_fd_pr__cap_mim_m3_1`, `sky130_fd_pr__cap_mim_m3_2` (`a b`), `sky130_fd_pr__cap_var_lvt` (`a b sub`)."
        )
    elif pdk_name == "ihp_sg13g2":
        dev = (
            "- **MOS**: `X<name> <d> <g> <s> <b> <model> w=<m> l=<m> [ng=<N>] [m=<M>]` in `sg13_lv_nmos`, `sg13_lv_pmos` (`l >= 0.13u`), "
            "`sg13_hv_nmos` (`l >= 0.45u`), `sg13_hv_pmos` (`l >= 0.40u`), with `0.15u <= w/ng <= 10u`, `l <= 10u` (explicit metres, e.g. `w=2u l=0.13u`).\n"
            "- **SiGe HBTs**: `X<name> <c> <b> <e> <bn> npn13G2|npn13G2l|npn13G2v [Nx=<1..10>]` (`m=` is forbidden because ngspice ignores it on IHP VBIC HBTs).\n"
            "- **Poly resistors**: `rsil`, `rppd`, `rhigh` (`p n bn`, `0.5u <= w <= 100u`, `0.5u <= l <= 250u`).\n"
            "- **Capacitors & varactors**: `cap_cmim` (`p n`, `1.14u <= w, l <= 75u`), `sg13_hv_svaricap` (`g1 w g2 bn`, `Nx/Ny` only, no `m=`), `sg13_moscap_n`, `sg13_moscap_p` (`g sub`)."
        )
    elif pdk_name == "gf180":
        dev = (
            "- **MOS**: `X<name> <d> <g> <s> <b> nfet_03v3|pfet_03v3 w=<m> l=<m> [nf=<fingers>] [m=<M>]` (total width `0.22u <= w <= 100u`, `0.28u <= l <= 50u`, explicit metres). "
            "Do not pass `ad`, `as`, `pd`, `ps`, or `par`: the bench injects foundry diffusion geometry and `par=m` automatically.\n"
            "- **Poly resistors**: `ppolyf_u`, `ppolyf_u_1k`, `ppolyf_u_2k`, `ppolyf_u_3k`, `npolyf_u`, `ppolyf_s`, `npolyf_s` (`a b sub`, `r_width`, `r_length`, `m`).\n"
            "- **MIM capacitors & MOS varactors**: `cap_mim_2f0_m4m5_noshield` (`top bot`, `5u <= c_width, c_length <= 100u`, `m`), `cap_nmos_03v3`, `cap_pmos_03v3` (`g b`, `0.5u <= c_width, c_length <= 100u`, no `m=`)."
        )
    else:
        raise ValueError(pdk_name)

    if q in ("Q6", "Q7"):
        dev += "\n- **Inductors (Q6/Q7 only)**: ideal `L<name> <a> <b> <value>` within `0.2 nH <= L <= 20 nH` is allowed; the testbench adds series resistance giving Q = 10 at 2.1 GHz to every inductor. Ideal `R` and `C` are not allowed."
    else:
        dev += "\n- **No ideal R, C, or L elements**: build all passives from PDK devices."
    return dev


def instruction(pdk_name: str, q: str, spec, qmeta, base):
    p = pdk_mod.PDKS[pdk_name]
    tid, bench_key, title, fom, rule = spec
    bench = "vco" if bench_key == "vco_flicker" else bench_key
    tb, meas = tb_desc(bench, p)
    metric = qmeta["metric"]
    glines = [f"- `{m}` {op} {fmt(lim)}: {gate_desc(m, bench, p)}" for m, op, lim in qmeta["gates"]]
    shown = [k for k in FOM_SHOW[bench] if k in base]
    guide_line = "\n- SKY130 netlist reference: `/opt/analog-arena/SKY130_NETLIST_GUIDE.md`" if pdk_name == "sky130" else ""

    return f"""# {title} ({p.label})

This is an open-ended fundamental analog/mixed-signal design challenge (Question {q}, authored by Zhishuai Zhang, Oscar Toomey, and Taekwang Jang, ETH Zurich) evaluated on **{p.label}** using **ngspice**. No known circuit is optimal.

`/app/dut.sp` starts as the current baseline (`/app/baseline.sp` holds an unmodified copy). It passes every gate and scores `0.0`. Explore better circuit architectures (topologies, biasing, clocking, noise cancellation, or feedback schemes) and size them across PVT.

This task scores one PDK. A public record needs more: the same topology must pass on SKY130, IHP SG13G2 and GF180MCU, with only the sizing changed. Prefer a circuit that carries over.

## Figure of merit

- **Metric**: {fom}
- **Score**: `{rule}` (baseline = `0.0`, every 10x improvement = `+1.0`, floor = `-1.0`).
- **Baseline ({p.short_label})**: `{metric}` = `{fmt(base.get(metric))}`; reference measurements: {", ".join(f"`{k}` = `{fmt(base[k])}`" for k in shown)}.

## Fixed testbench

{tb}

{meas}

## Deliverable & legality rules

Edit `/app/dut.sp` so that it contains **one flat subcircuit** `.subckt DUT {PORTS[bench]}` ... `.ends DUT` (ground is port `VSS`; {p.vdd:g} V supply is global node `vdd`). No nested helper subcircuits, no sources, no `.model`/`.include`/`.lib`/`.param`/`.control`, at most 120 devices. Allowed devices:

{devices_text(pdk_name, q)}

Check legality before simulating:
```bash
python3 /app/bench/check.py --pdk {pdk_name} /app/dut.sp {q}
```

## Gates

All gates must pass; otherwise (or if the netlist is rejected or simulation fails) the score is `-1.0`:

{chr(10).join(glines)}

## Tools

- Fast nominal check (`tt`, 27 C only, skips PVT/MC/LPTV): `cd /app/bench && python3 score.py --pdk {pdk_name} --fast {q} /app/dut.sp`
- Complete evaluation (exact verifier code, takes {MINUTES[bench]}): `cd /app/bench && python3 score.py --pdk {pdk_name} {q} /app/dut.sp`{guide_line}

Keep `/app/dut.sp` as your best verified working design while iterating on copies; `/app/dut.sp` is graded when the run ends.
"""


def task_toml(pdk_name: str, q: str, spec):
    p = pdk_mod.PDKS[pdk_name]
    tid, _, title, _, _ = spec
    return f"""schema_version = "1.3"
artifacts = ["/app/dut.sp"]

[task]
name = "ams-grand-challenges/{pdk_name}/{tid}"
description = "{title} ({p.label}, ngspice; open-ended continuous-reward challenge)."
authors = [{{ name = "Zhishuai Zhang" }}, {{ name = "Oscar Toomey" }}, {{ name = "Taekwang Jang" }}]

[metadata]
category = "Hardware, Embedded, and Low-Level Systems"
subcategory = "Analog and mixed-signal circuit design"
task_objective = ["Implement", "Validate"]
artifact_type = ["Hardware or firmware artifact"]

[agent]
timeout_sec = {AGENT_SEC}
user = "agent"

[verifier]
timeout_sec = {VERIFIER_SEC}
user = "root"
environment_mode = "separate"

[verifier.environment]
network_mode = "no-network"
build_timeout_sec = 900.0
cpus = {CPUS}
memory_mb = {MEM}
storage_mb = {STORAGE}

[environment]
network_mode = "no-network"
build_timeout_sec = 900.0
cpus = {CPUS}
memory_mb = {MEM}
storage_mb = {STORAGE}
workdir = "/app"
"""


def build_pdk(pdk_name: str, image: str):
    base_file = SIM / "out" / pdk_name / "baseline.json"
    if not base_file.is_file():
        print(f"skip {pdk_name}: {base_file.relative_to(ROOT)} not found yet")
        return 0
    base_all = json.loads(base_file.read_text())
    questions = score_mod.questions_for_pdk(pdk_name)
    count = 0

    for q, spec in QS.items():
        if q not in base_all:
            continue
        tid, bench_key = spec[0], spec[1]
        bench = "vco" if bench_key == "vco_flicker" else bench_key
        d = TASKS / pdk_name / tid
        d.mkdir(parents=True, exist_ok=True)
        qmeta = questions[q]
        base = base_all[q]
        dut_src = score_mod.baseline_dut_path(q, pdk_name, sim_dir=SIM)
        net = dut_src.read_text()

        (d / "task.toml").write_text(task_toml(pdk_name, q, spec))
        (d / "instruction.md").write_text(instruction(pdk_name, q, spec, qmeta, base))

        spec_json = (
            json.dumps({"task": f"{pdk_name}/{tid}", "pdk": pdk_name, "question": q, "baseline": base}, indent=1, default=float)
            + "\n"
        )

        # Agent environment (unprivileged user `agent`, offline)
        env_dir = d / "environment"
        if pdk_name == "sky130":
            copy_checker(env_dir / "analog-arena")
        copy_bench(env_dir / "bench")
        (env_dir / f"task-{tid}").mkdir(parents=True, exist_ok=True)
        (env_dir / f"task-{tid}/dut.sp").write_text(net)
        (env_dir / f"task-{tid}/task.json").write_text(spec_json)
        aa_setup = (
            "mkdir -p /opt/analog-arena && cp /tmp/ams-src/analog-arena/* /opt/analog-arena/ "
            "&& chmod +x /opt/analog-arena/check_circuit.py && "
            if pdk_name == "sky130"
            else ""
        )
        (env_dir / "Dockerfile").write_text(
            f"""FROM {image}
ENV AMS_PDK={pdk_name} AMS_WORK=/tmp/ams-runs AMS_WORKERS={CPUS}
RUN id -u agent >/dev/null 2>&1 || useradd -m -u 1000 -s /bin/bash agent
WORKDIR /app
COPY . /tmp/ams-src/
RUN {aa_setup}mkdir -p /app/bench/out/{pdk_name} \\
    && cp /tmp/ams-src/bench/*.py /app/bench/ \\
    && cp /tmp/ams-src/task-*/dut.sp /app/dut.sp \\
    && cp /tmp/ams-src/task-*/dut.sp /app/baseline.sp \\
    && python3 -c "import json,glob; d=json.load(open(glob.glob('/tmp/ams-src/task-*/task.json')[0])); json.dump({{d['question']: d['baseline']}}, open('/app/bench/out/{pdk_name}/baseline.json', 'w'), indent=1)" \\
    && rm -rf /tmp/ams-src \\
    && chown -R agent:agent /app
USER agent
CMD ["bash"]
"""
        )

        # Verifier environment (separate, offline, root, 3300 s subreaper budget)
        tdir = d / "tests"
        if pdk_name == "sky130":
            copy_checker(tdir / "analog-arena")
        copy_bench(tdir)
        shutil.copy2(HERE / "common/grade.py", tdir / "grade.py")
        shutil.copy2(HERE / "common/topo.py", tdir / "topo.py")
        (tdir / f"task-{tid}").mkdir(parents=True, exist_ok=True)
        (tdir / f"task-{tid}/baseline.sp").write_text(net)
        (tdir / f"task-{tid}/task.json").write_text(spec_json)
        make_mutants(pdk_name, q, bench, net, tdir / "mutants")

        if pdk_name == "sky130":
            tb_file = SIM / "dut/textbook" / f"{bench}.sp"
            if tb_file.is_file():
                (tdir / "alts").mkdir(parents=True, exist_ok=True)
                shutil.copy2(tb_file, tdir / "alts/textbook.sp")

        aa_verify = (
            "RUN mkdir -p /opt/analog-arena && cp /tests/analog-arena/* /opt/analog-arena/ && chmod +x /opt/analog-arena/check_circuit.py\n"
            if pdk_name == "sky130"
            else ""
        )
        (tdir / "Dockerfile").write_text(
            f"""FROM {image}
ENV AMS_PDK={pdk_name} AMS_WORK=/tmp/ams-runs AMS_WORKERS={CPUS}
RUN mkdir -p /logs/verifier /app
WORKDIR /app
COPY . /tests/
{aa_verify}"""
        )
        test_sh = tdir / "test.sh"
        test_sh.write_text(
            "#!/bin/bash\n"
            + GRADING_BUDGET_PROLOGUE
            + "set -euo pipefail\n"
            + 'LOG_DIR="${VERIFIER_LOG_DIR:-/logs/verifier}"\n'
            + 'mkdir -p "$LOG_DIR"\n'
            + 'cd /tests && python3 /tests/grade.py /app/dut.sp "$LOG_DIR"\n'
        )
        test_sh.chmod(0o755)

        # Reference solution (oracle = baseline -> reward 0.0)
        sdir = d / "solution"
        sdir.mkdir(parents=True, exist_ok=True)
        (sdir / "dut.sp").write_text(net)
        solve_sh = sdir / "solve.sh"
        solve_sh.write_text("#!/bin/bash\n# Reference solution: the current best-known baseline (scores 0.0).\ncp /solution/dut.sp /app/dut.sp\n")
        solve_sh.chmod(0o755)
        count += 1
        print("wrote", d.relative_to(ROOT))
    return count


def main():
    images = simulator_images()
    if TASKS.exists():
        shutil.rmtree(TASKS)
    TASKS.mkdir(parents=True)
    total = 0
    for pdk_name in pdk_mod.PDK_ORDER:
        total += build_pdk(pdk_name, images[pdk_name])
    print(f"built {total} Harbor 1.3 tasks")


if __name__ == "__main__":
    main()
