"""Run ngspice decks across open PDKs (SKY130, IHP SG13G2, GF180MCU) and read what they write.

Every run gets a fresh directory with its PDK-specific `.spiceinit`; results come back from
`wrdata` files as {vector name: numpy array}. `pmap` runs many decks at once across worker processes.
"""

from __future__ import annotations

import math
import os
import re
import shutil
import subprocess
import tempfile
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from pdk import (
    CORNERS,
    active_pdk_name,
    classify_device,
    lib_line,
    prepare_dut,
    spiceinit,
)

LIB = os.environ.get("SKY130_MODEL_LIB", "/opt/sky130/continuous/sky130.lib.spice")
WORK = os.environ.get("AMS_WORK", "/tmp/ams-runs")
WORKERS = int(os.environ.get("AMS_WORKERS", str(max(1, min(os.cpu_count() or 4, 16)))))
K_B = 1.380649e-23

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


def spice_num(text):
    m = re.match(r"^([-+]?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?)(meg|mil|[tgkmunpf])?", text.strip().lower())
    if not m:
        raise ValueError(f"not a number: {text!r}")
    return float(m.group(1)) * _SUFFIX.get(m.group(2), 1.0)


L_MIN_H, L_MAX_H = 0.2e-9, 20e-9  # physical on-chip inductor bounds for Q6/Q7 (0.2 nH to 20 nH)


def fixed_q(text, f=2.1e9, q=10.0):
    """Give every ideal inductor in the netlist a series resistance for quality factor q at f.

    None of SKY130, IHP SG13G2, or GF180MCU ships a continuous tunable ngspice inductor model;
    the VCO bench accepts plain L elements within [L_MIN_H, L_MAX_H] and adds this loss (and with
    it the loss resistor's thermal noise) to each of them. If an inductor carries an integer
    multiplier `m=<n>`, the series resistor carries the same `m=<n>` so the parallel combination
    preserves quality factor q.
    """
    out = []
    for line in join_lines(text):
        t = line.split()
        if t and t[0][0].lower() == "l" and len(t) >= 4:
            value = spice_num(t[3].split("=")[-1])
            if not (L_MIN_H <= value <= L_MAX_H):
                raise ValueError(
                    f"inductor {t[0]}={t[3]} outside allowed physical range [{L_MIN_H * 1e9:g} nH, {L_MAX_H * 1e9:g} nH]"
                )
            extra = [tok for tok in t[4:] if tok.lower().startswith("m=")]
            mid = f"{t[0].lower()}_q"
            r_val = 2 * math.pi * f * value / q
            r_line = " ".join([f"R{t[0]}_q", mid, t[2], f"{r_val:.6g}"] + extra)
            out += [" ".join([t[0], t[1], mid] + t[3:]), r_line]
        else:
            out.append(line)
    return "\n".join(out) + "\n"


def kt(temp_c=27.0):
    return K_B * (temp_c + 273.15)


def read_wrdata(path):
    with open(path) as f:
        names = f.readline().split()
    data = np.loadtxt(path, skiprows=1, ndmin=2)
    return {n.lower(): data[:, i] for i, n in enumerate(names)}


def run(deck, timeout=900, keep=False, pdk=None):
    """Run one deck; return (log text, {stem: {vector: array}}) for every *.dat it wrote."""
    os.makedirs(WORK, exist_ok=True)
    d = tempfile.mkdtemp(prefix="ng-", dir=WORK)
    with open(os.path.join(d, ".spiceinit"), "w") as f:
        f.write(spiceinit(pdk))
    with open(os.path.join(d, "deck.sp"), "w") as f:
        f.write(deck)
    try:
        p = subprocess.run(["ngspice", "-b", "deck.sp"], cwd=d, capture_output=True, text=True, timeout=timeout)
        log = p.stdout + p.stderr
    except subprocess.TimeoutExpired:
        log = "TIMEOUT"
    out = {}
    for name in os.listdir(d):
        if name.endswith(".dat"):
            try:
                out[name[:-4]] = read_wrdata(os.path.join(d, name))
            except Exception as e:  # noqa: BLE001 - an unreadable file is reported, not fatal
                log += f"\nunreadable {name}: {e}"
    if not keep:
        shutil.rmtree(d, ignore_errors=True)
    else:
        log += f"\nkept {d}"
    return log, out


def errors(log):
    bad = [
        l
        for l in log.splitlines()
        if re.search(r"\berror\b|aborted|TIMEOUT|singular|too small", l, re.I) and "warning" not in l.lower()
    ]
    return bad


def _run1(args):
    deck, timeout, pdk = args
    return run(deck, timeout, pdk=pdk)


def pmap(decks, timeout=900, workers=None, pdk=None):
    """Run decks in parallel; results in order."""
    p = pdk or active_pdk_name()
    with ProcessPoolExecutor(max_workers=workers or WORKERS) as ex:
        return list(ex.map(_run1, [(d, timeout, p) for d in decks], chunksize=1))


# ---- netlist handling ---------------------------------------------------------------------


def join_lines(text):
    out = []
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("+") and out:
            out[-1] += " " + s[1:].strip()
        else:
            out.append(line.rstrip())
    return out


class Device:
    def __init__(self, name, kind, nodes, line):
        self.name, self.kind, self.nodes, self.line = name, kind, nodes, line

    def __repr__(self):
        return f"{self.name}({self.kind} {' '.join(self.nodes)})"


class Dut:
    """A flat `.subckt DUT VSS <ports>` netlist and the noisy devices in it (MOS, HBT, resistors)."""

    def __init__(self, text):
        self.text = text.strip() + "\n"
        lines = join_lines(self.text)
        head = next(i for i, l in enumerate(lines) if l.lower().startswith(".subckt"))
        self.ports = lines[head].split()[2:]
        self.devices = []
        for l in lines[head + 1 :]:
            t = l.split()
            if not t or t[0].startswith("*") or t[0].startswith("."):
                continue
            c = t[0][0].lower()
            if c == "x":
                params = [i for i, tok in enumerate(t) if "=" in tok]
                end = params[0] if params else len(t)
                model = t[end - 1].lower()
                nodes = t[1 : end - 1]
                kind = classify_device(model)
                if kind == "mos":
                    self.devices.append(Device(t[0], "mos", nodes, l))
                elif kind == "hbt":
                    # Capture both collector-emitter (shot) and base-emitter (shot + 1/f) noise channels.
                    self.devices.append(Device(f"{t[0]}:c", "hbt_c", nodes, l))
                    self.devices.append(Device(f"{t[0]}:b", "hbt_b", nodes, l))
                elif kind == "res":
                    self.devices.append(Device(t[0], "res", nodes, l))
            elif c == "r":
                self.devices.append(Device(t[0], "res", t[1:3], l))

    def with_lines(self, extra):
        """The netlist with extra element lines inside the subckt (before .ends)."""
        i = self.text.lower().rfind(".ends")
        return self.text[:i] + "".join(e + "\n" for e in extra) + self.text[i:]


def node_map(dut, x1_line):
    """Map DUT-internal node names to testbench node names for instance X1."""
    t = x1_line.split()
    parent = t[1 : 1 + len(dut.ports)]
    m = {p.lower(): q.lower() for p, q in zip(dut.ports, parent)}

    def name(n):
        n = n.lower()
        if n in m:
            return m[n]
        if n in ("0", "gnd", "vdd"):
            return "0" if n in ("0", "gnd") else "vdd"
        return f"{t[0].lower()}.{n}"

    return name
