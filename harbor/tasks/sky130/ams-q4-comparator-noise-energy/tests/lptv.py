"""Noise of switched and oscillating circuits with ngspice, which has no pss/pnoise.

The circuit is linearised along its large-signal transient. For every noisy device j and
injection time tau:

  h_j(tau)   response of a scalar output y (a voltage at a decision time, a charge per cycle,
             a crossing-time shift) to a charge q injected between the device's noise terminals
             at tau: two transient runs with +q and -q, h = (y+ - y-) / 2q;
  S_j(tau)   the device's terminal-current noise density at its bias at tau (quasi-static): the
             device alone, held by ideal sources at the terminal voltages the transient had at
             tau, measured with .noise at 1 GHz (white) and 1 kHz (white + flicker).

The output variance from white noise is  sum_j  integral h_j(tau)^2 S_j(tau)/2 dtau
(one-sided S; a white source of one-sided density S has autocorrelation S/2 delta).
Flicker noise is returned as K_j(tau) with S_flicker = K_j / f.
"""

from __future__ import annotations

import numpy as np

from measure import trapz
from ngs import LIB, WORKERS, Dut, errors, lib_line, node_map, pmap, prepare_dut, run


class Bench:
    """A testbench text with %LIB%, %TEMP%, %DUT% and %CONTROL% slots and its DUT instance line.

    The text's `.lib %LIB% tt` line is replaced by the requested corner (see pdk.lib_line), and
    %DUT% is passed through `pdk.prepare_dut` for PDK-faithful simulation parasitics / mismatch.
    """

    def __init__(self, text, temp=27.0):
        self.text, self.temp = text, temp
        self.x1 = next(l for l in text.splitlines() if l.strip().upper().startswith("X1 "))

    def deck(self, dut_text, control, temp=None, extra="", corner="tt"):
        t = self.temp if temp is None else temp
        prepared = prepare_dut(dut_text, corner=corner)
        return (
            self.text.replace(".lib %LIB% tt", lib_line(corner))
            .replace("%LIB%", LIB)
            .replace("%TEMP%", f"{t:g}")
            .replace("%DUT%", prepared)
            .replace("%EXTRA%", extra)
            .replace("%CONTROL%", control)
        )


def _terminals(dev):
    """Injection nodes (current flows a -> b inside the device)."""
    if dev.kind == "mos":
        return dev.nodes[0], dev.nodes[2]
    if dev.kind == "hbt_c":
        return dev.nodes[0], dev.nodes[2]
    if dev.kind == "hbt_b":
        return dev.nodes[1], dev.nodes[2]
    return dev.nodes[0], dev.nodes[1]


def pulse(name, a, b, tau, q, width=2e-12, rise=0.5e-12):
    amp = q / (width - rise)
    t0 = tau - width / 2
    return (
        f"{name} {a} {b} PWL(0 0 {t0:.6e} 0 {t0 + rise:.6e} {amp:.6e} "
        f"{t0 + width - rise:.6e} {amp:.6e} {t0 + width:.6e} 0)"
    )


def nominal(bench, dut, tran, devices=None, extra_saves="", temp=None, corner="tt"):
    """One transient saving every device terminal; returns (time, {tb node: v(t)}, data)."""
    nm = node_map(dut, bench.x1)
    devs = dut.devices if devices is None else devices
    nodes = sorted({nm(n) for d in devs for n in d.nodes} - {"0"})
    ctrl = f"{tran}\nwrdata nom.dat " + " ".join(f"v({n})" for n in nodes) + " " + extra_saves
    log, out = run(bench.deck(dut.text, ctrl, temp, corner=corner))
    if "nom" not in out:
        raise RuntimeError("nominal transient failed:\n" + "\n".join(errors(log)[:20]) + log[-2000:])
    d = out["nom"]
    return d["time"], {n: d[f"v({n})"] for n in nodes}, d


def qs_noise(dut, bench, devs, volts, temp=27.0, flo=1e3, fhi=1e9, corner="tt"):
    """S_white[j, k] (A^2/Hz) and K[j, k] (A^2) for devices devs at bias points volts[node][k]."""
    nm = node_map(dut, bench.x1)
    nk = len(next(iter(volts.values())))
    elems, alters = [], []  # alters[j] = list of (source, node tuple) to set per point
    for j, d in enumerate(devs):
        # Apply PDK simulation rewrite (e.g., GF180 MOS diffusion params) to the isolated device line.
        dline = prepare_dut(d.line, corner=corner).strip()
        t = dline.split()
        nn = len(d.nodes)
        rest = " ".join(t[1 + nn :])
        if d.kind == "mos":
            elems += [
                f"Vd{j} qd{j} 0 0",
                f"Vg{j} qg{j} 0 0 ac 1",
                f"Vb{j} qb{j} 0 0",
                f"XQ{j} qd{j} qg{j} 0 qb{j} {rest}",
                f"H{j} qh{j} 0 Vd{j} 1",
            ]
            dn, gn, sn, bn = (nm(n) for n in d.nodes)
            alters.append([(f"vd{j}", dn, sn), (f"vg{j}", gn, sn), (f"vb{j}", bn, sn)])
        elif d.kind in ("hbt_c", "hbt_b"):
            sense = f"Vc{j}" if d.kind == "hbt_c" else f"Vb{j}"
            elems += [
                f"Vc{j} qc{j} 0 0",
                f"Vb{j} qb{j} 0 0 ac 1",
                f"Vs{j} qs{j} 0 0",
                f"XQ{j} qc{j} qb{j} 0 qs{j} {rest}",
                f"H{j} qh{j} 0 {sense} 1",
            ]
            cn, bn, en, sn = (nm(n) for n in d.nodes)
            alters.append([(f"vc{j}", cn, en), (f"vb{j}", bn, en), (f"vs{j}", sn, en)])
        else:
            a, b = (nm(n) for n in d.nodes[:2])
            if nn == 3:
                s = nm(d.nodes[2])
                elems += [
                    f"Va{j} qa{j} 0 0 ac 1",
                    f"Vs{j} qs{j} 0 0",
                    f"{t[0][0]}Q{j} qa{j} 0 qs{j} {rest}",
                    f"H{j} qh{j} 0 Va{j} 1",
                ]
                alters.append([(f"va{j}", a, b), (f"vs{j}", s, b)])
            else:
                elems += [
                    f"Va{j} qa{j} 0 0 ac 1",
                    f"{t[0][0]}Q{j} qa{j} 0 {rest}",
                    f"H{j} qh{j} 0 Va{j} 1",
                ]
                alters.append([(f"va{j}", a, b)])
    src = {}
    for j, d in enumerate(devs):
        if d.kind == "mos":
            src[j] = f"vg{j}"
        elif d.kind in ("hbt_c", "hbt_b"):
            src[j] = f"vb{j}"
        else:
            src[j] = f"va{j}"

    def v(n, k):
        return 0.0 if n == "0" else float(volts[n][k])

    chunks = [list(range(nk))[i::WORKERS] for i in range(min(WORKERS, nk))]
    decks = []
    for ks in chunks:
        ctrl = []
        for k in ks:
            for j in range(len(devs)):
                for name, p, m in alters[j]:
                    ctrl.append(f"alter {name} dc={v(p, k) - v(m, k):.6e}")
            for j in range(len(devs)):
                ctrl += [
                    f"noise v(qh{j}) {src[j]} lin 2 {flo:g} {fhi:g}",
                    "setplot noise1",
                    f"wrdata q{j}_{k}.dat onoise_spectrum",
                    "destroy all",
                ]
        text = (
            f"* quasi-static device noise\n{lib_line(corner)}\n.temp {temp:g}\n"
            + "\n".join(elems)
            + "\n.control\n"
            + "\n".join(ctrl)
            + "\n.endc\n.end\n"
        )
        decks.append(text)
    S = np.zeros((len(devs), nk))
    K = np.zeros((len(devs), nk))
    for log, out in pmap(decks):
        for key, d in out.items():
            j, k = (int(x) for x in key[1:].split("_"))
            sp = d["onoise_spectrum"] ** 2
            S[j, k] = sp[1]
            K[j, k] = max(sp[0] - sp[1], 0.0) * flo
    return S, K


def impulse(bench, dut, devs, taus, control, measure, q=2e-17, width=2e-12, rise=0.5e-12, temp=None, corner="tt"):
    """h[j, k] = d(measure)/d(charge injected in device j at taus[k])."""
    decks = []
    for d in devs:
        a, b = _terminals(d)
        for tau in taus:
            for sgn in (1, -1):
                decks.append(
                    bench.deck(
                        dut.with_lines([pulse("Iinjlptv", a, b, tau, sgn * q, width, rise)]),
                        control,
                        temp,
                        corner=corner,
                    )
                )
    res = pmap(decks)
    y = np.array([measure(out) if out else np.nan for _, out in res])
    bad = [errors(l) for (l, o), yy in zip(res, y) if not np.isfinite(yy)]
    if bad:
        raise RuntimeError(f"{len(bad)} impulse runs failed, first: {bad[0][:5]}")
    y = y.reshape(len(devs), len(taus), 2)
    return (y[..., 0] - y[..., 1]) / (2 * q)


def lptv(bench, dut, tran, taus, control, measure, devices=None, temp=None, flo=1e3, corner="tt", **kw):
    """White-noise output variance of `measure`, with per-device detail."""
    t = bench.temp if temp is None else temp
    devs = dut.devices if devices is None else devices
    time, volts, _ = nominal(bench, dut, tran, devs, temp=t, corner=corner)
    vk = {n: np.interp(taus, time, v) for n, v in volts.items()}
    S, K = qs_noise(dut, bench, devs, vk, temp=t, flo=flo, corner=corner)
    h = impulse(bench, dut, devs, taus, control, measure, temp=t, corner=corner, **kw)
    contrib = np.array([trapz(h[j] ** 2 * S[j] / 2, taus) for j in range(len(devs))])
    return {
        "taus": np.asarray(taus),
        "h": h,
        "S": S,
        "K": K,
        "devices": [d.name for d in devs],
        "contrib": contrib,
        "var": float(contrib.sum()),
    }
