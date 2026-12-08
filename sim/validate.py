"""Check the LPTV noise engine against circuits whose answer is known across all open PDKs.

  rc       stationary RC: sampled v(C) variance = kT/C
  switch   PDK NMOS switch sampling onto C: ~ kT/C
  lc       van der Pol LC oscillator, noise from the tank resistor only:
           L(df) = kT / (R C^2 A^2 (2 pi df)^2)   (Hajimiri, Gamma_rms^2 = 1/2)
  comp_mc  StrongARM: engine vs transient-noise Monte Carlo with bias-modulated sources
  flicker  VCO: ISF prediction of the frequency shift from a slow current vs a transient

    python3 validate.py [--pdk sky130|ihp_sg13g2|gf180] rc switch lc
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

from lptv import Bench, lptv
from measure import at, crossings
from ngs import Dut, kt
from pdk import active_pdk, active_pdk_name, set_pdk

RES = {}


def rc():
    bench = Bench(
        """* RC kT/C
.lib %LIB% tt
.temp %TEMP%
%DUT%
V1 in 0 0.5
X1 0 in out DUT
C1 out 0 100f
.control
%CONTROL%
.endc
.end
"""
    )
    dut = Dut(".subckt DUT VSS IN OUT\nR1 IN OUT 10k\n.ends DUT")
    td = 11e-9
    taus = td - np.geomspace(3e-12, 10e-9, 60)[::-1]
    tran = "tran 1p 12n 0 5p"
    r = lptv(bench, dut, tran, taus, tran + "\nwrdata m.dat v(out)", lambda o: at(o["m"]["time"], o["m"]["v(out)"], td))
    want = kt() / 100e-15
    RES["rc"] = {"var": r["var"], "kT/C": want, "ratio": r["var"] / want}


def switch():
    p = active_pdk()
    name = active_pdk_name()
    if name == "sky130":
        dev = "XM1 OUT CK IN VSS sky130_fd_pr__nfet_01v8 W=1 L=0.15"
        vin = 0.5
    elif name == "ihp_sg13g2":
        dev = "XM1 OUT CK IN VSS sg13_lv_nmos w=1u l=0.13u ng=1 m=1"
        vin = 0.35
    elif name == "gf180":
        dev = "XM1 OUT CK IN VSS nfet_03v3 w=2u l=0.28u m=1"
        vin = 0.8
    else:
        raise ValueError(name)
    bench = Bench(
        f"""* NMOS switch sampling ({name})
.lib %LIB% tt
.temp %TEMP%
%DUT%
V1 in 0 {vin:g}
VCK ck 0 PULSE({p.vdd:g} 0 5n 50p 50p 10n 20n)
X1 0 in ck out DUT
C1 out 0 100f
.control
%CONTROL%
.endc
.end
"""
    )
    dut = Dut(f".subckt DUT VSS IN CK OUT\n{dev}\n.ends DUT")
    td = 6e-9
    taus = np.concatenate([np.linspace(3.0e-9, 4.8e-9, 20, endpoint=False), np.linspace(4.8e-9, 5.4e-9, 60)])
    tran = "tran 1p 6.5n 0 2p"
    r = lptv(bench, dut, tran, taus, tran + "\nwrdata m.dat v(out)", lambda o: at(o["m"]["time"], o["m"]["v(out)"], td))
    want = kt() / 100e-15
    RES["switch"] = {"pdk": name, "var": r["var"], "kT/C": want, "ratio": r["var"] / want}


def lc():
    R, L, C, gm = 1e3, 10e-9, 2.533e-12, 2e-3
    A = 0.5
    beta = 4 * (gm - 1 / R) / (3 * A**2)
    bench = Bench(
        """* van der Pol LC
.lib %LIB% tt
.temp %TEMP%
%DUT%
X1 0 out DUT
.ic v(out)=0.1
.control
%CONTROL%
.endc
.end
"""
    )
    dut = Dut(
        f""".subckt DUT VSS OUT
R1 OUT VSS {R:g}
L1 OUT VSS {L:g}
C1 OUT VSS {C:g}
B1 OUT VSS I=-{gm:g}*v(out)+{beta:.6g}*v(out)*v(out)*v(out)
.ends DUT"""
    )
    tran = "tran 1p 75n 0 2p uic"

    def tcross(o):
        c = crossings(o["m"]["time"], o["m"]["v(out)"], 0.0, True, 60e-9, 75e-9)
        return float(np.mean(c))

    from ngs import run

    _, out = run(bench.deck(dut.text, tran + "\nwrdata m.dat v(out)"))
    t, v = out["m"]["time"], out["m"]["v(out)"]
    c = crossings(t, v, 0.0, True, 40e-9, 75e-9)
    T = float(np.mean(np.diff(c)))
    amp = float(v[t > 50e-9].max())
    t0 = float(c[0])
    taus = t0 + np.linspace(0, T, 48, endpoint=False) + T / 96
    r = lptv(bench, dut, tran, taus, tran + "\nwrdata m.dat v(out)", tcross)
    f0 = 1 / T
    df = 1e6
    Lsim = r["var"] * f0**3 / df**2
    Lwant = kt() / (R * C**2 * amp**2 * (2 * np.pi * df) ** 2)
    RES["lc"] = {
        "f0": f0,
        "amp": amp,
        "L_sim_dBc": 10 * np.log10(Lsim),
        "L_theory_dBc": 10 * np.log10(Lwant),
        "diff_dB": 10 * np.log10(Lsim / Lwant),
    }


def comp_mc(nruns=400, ytarget=0.5e-3, nt=0.2371e-12, only=None, tmax=None):
    """StrongARM: engine vs transient-noise Monte Carlo at the same decision time."""
    import bench
    import score as sc
    from ngs import pmap

    dut_text = sc.baseline_dut_path("Q3").read_text()
    dut = Dut(dut_text)
    tr = 3.01e-9
    pre = bench.TIGHT + "\n"
    ctrl = pre + "tran 0.2p 3.8n 0 1p\nwrdata m.dat v(outp) v(outn)"
    delta = 10e-6
    res = pmap([bench.comp_bench(s * delta, step_t=2.5e-9).deck(dut_text, ctrl) for s in (1, -1)])
    tg = np.linspace(tr, 3.8e-9, 8001)
    vd = [np.interp(tg, o["m"]["time"], o["m"]["v(outp)"] - o["m"]["v(outn)"]) for _, o in res]
    i = np.where((vd[0] - vd[1]) >= 2 * ytarget)[0][0]
    td, gain = float(tg[i]), float((vd[0][i] - vd[1][i]) / (2 * delta))
    taus = np.linspace(tr - 0.16e-9, td - 3e-12, 60)
    tran = pre + f"tran 0.2p {td + 20e-12:.6e} 0 1p"
    r = lptv(
        bench.comp_bench(0.0),
        dut,
        tran,
        taus,
        tran + "\nwrdata m.dat v(outp) v(outn)",
        lambda o: at(o["m"]["time"], o["m"]["v(outp)"] - o["m"]["v(outn)"], td),
        q=2e-19,
    )
    S, contrib, names = r["S"], r["contrib"], r["devices"]
    sel = [j for j, n in enumerate(names) if only is None or n in only]
    eng = float(np.sqrt(contrib[sel].sum()) / gain)
    na = 1 / np.sqrt(2 * nt)
    lines = []
    for j in sel:
        d = dut.devices[j]
        a, b = d.nodes[0], d.nodes[2]
        env = np.sqrt(np.maximum(S[j], 0))
        tk = (np.floor(taus / nt) + 0.5) * nt
        pts = [(0.0, env[0])] + list(zip(tk, env))
        pwl = " ".join(f"{t:.9e} {e:.6e}" for t, e in pts)
        lines += [
            f"Venv{j} env{j} 0 PWL({pwl})",
            f"Vnz{j} nz{j} 0 0 TRNOISE({na:.6e} {nt:.4e} 0 0)",
            f"Bnz{j} {a} {b} I=v(env{j})*v(nz{j})",
        ]
    noisy = dut.with_lines(lines)
    step = tmax or nt
    tran = pre + f"tran {step:.4e} {td + 20e-12:.6e} 0 {step:.4e}"
    decks = [
        bench.comp_bench(0.0).deck(noisy, f"setseed {k + 1}\n" + tran + "\nwrdata m.dat v(outp) v(outn)")
        for k in range(nruns)
    ]
    ys = []
    for log, out in pmap(decks):
        if "m" in out and out["m"]["time"][-1] >= td:
            ys.append(at(out["m"]["time"], out["m"]["v(outp)"] - out["m"]["v(outn)"], td))
    ys = np.array(ys)
    mc = float(np.std(ys, ddof=1) / gain)
    RES["comp_mc"] = {
        "devices": [names[j] for j in sel],
        "t_d_after_clock_s": td - tr,
        "gain": gain,
        "engine_V": eng,
        "montecarlo_V": mc,
        "runs": len(ys),
        "mc_rel_stderr": 1 / np.sqrt(2 * (len(ys) - 1)),
        "ratio": mc / eng,
    }


def flicker(i0=0.5e-6, devices=("XMN1", "XMP1")):
    """Flicker upconversion of the VCO baseline: ISF prediction vs DC current perturbation."""
    import bench
    import score as sc
    from lptv import impulse
    from ngs import pmap

    s = bench.vco_setup(sc.baseline_dut_path("Q6").read_text())
    devs = [d for d in s["dut"].devices if d.name in devices]
    h = impulse(s["bench"], s["dut"], devs, s["taus"], s["ctl"], s["measure"], q=2e-17)
    T = s["T"]
    tran = f"{bench.TIGHT}\ntran 1p 70n 0 {T / 400:.4e} uic\nwrdata m.dat v(out)"
    cases = [None] + [(d, sg) for d in devs for sg in (1, -1)]
    decks = [
        s["bench"].deck(
            s["dut"].with_lines(
                [] if c is None else [f"Itst {c[0].nodes[0]} {c[0].nodes[2]} DC {c[1] * i0:.6e}"]
            ),
            tran,
        )
        for c in cases
    ]
    f = []
    for log, out in pmap(decks):
        cr = crossings(out["m"]["time"], out["m"]["v(out)"], s["level"], True, 30e-9)
        f.append((len(cr) - 1) / (cr[-1] - cr[0]))
    rows = {}
    for j, d in enumerate(devs):
        meas = (f[1 + 2 * j] - f[2 + 2 * j]) / (2 * f[0])
        pred = -i0 * float(np.mean(h[j]))
        rows[d.name] = {"df_over_f_measured": meas, "df_over_f_predicted": pred, "ratio": meas / pred}
    RES["flicker"] = {"f0": f[0], "i0": i0, **rows}


if __name__ == "__main__":
    argv = sys.argv[1:]
    if "--pdk" in argv:
        i = argv.index("--pdk")
        set_pdk(argv[i + 1])
        del argv[i : i + 2]
    for name in argv:
        globals()[name]()
        print(json.dumps({name: RES[name]}, default=float), flush=True)
