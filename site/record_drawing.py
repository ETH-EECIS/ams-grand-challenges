#!/usr/bin/env python3
"""Drawings of the record circuits, with the size of every device: site/canvas/records/<pdk>/<Q>.svg.

    python3 record_drawing.py actions <workspace>   # <workspace>/<pdk>-<Q>/{actions.json, reference.sp}
    ... draw and grade every folder with Analog Canvas:
        canvas apply actions.json                   # answer.icproj.json, answer.svg
        node grade.mjs answer.icproj.json reference.sp grade | tail -1 > grade.txt    # 1 = same circuit
    python3 record_drawing.py finish <workspace>    # writes the size under every device name
                                                    # (one drawing: add its question, or its folder for a baseline)
    python3 record_drawing.py check                 # every record has a drawing with its netlist's sizes

A layout below belongs to a topology. Devices, connections to check and sizes all come from
sim/records/<pdk>/<Q>.sp, and `finish` takes only a drawing that graded as the same circuit, so a drawing
cannot show another circuit or other sizes than the netlist that was measured. A record with a new topology
needs a layout of its own.

Coordinates are on the editor's 10-unit grid. An NMOS at (x, y) has its drain at (x+10, y-20), gate at
(x-20, y) and source at (x+10, y+20); a PMOS has its source on top. Mirrored parts swap left and right.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RECORDS = ROOT / "sim/records"
OUT = ROOT / "site/canvas/records"
PDKS = ("sky130", "ihp_sg13g2", "gf180")


def num(t):
    m = re.match(r"([-\d.eE+]+?)([unpf]?)$", t)
    return float(m[1]) * {"": 1, "u": 1e-6, "n": 1e-9, "p": 1e-12, "f": 1e-15}[m[2]]


def g3(x):
    """Three significant digits, rounded half up."""
    d = Decimal(f"{x:.9g}")
    q = d.quantize(Decimal(1).scaleb(d.adjusted() - 2), ROUND_HALF_UP)
    return f"{q.normalize():f}"


class Dev:
    """A device of a record netlist: kind, nodes, size as shown on the drawing."""

    def __init__(s, line):
        t = line.split()
        par = {k.lower(): v for k, v in (x.split("=") for x in t if "=" in x)}
        pos = [x for x in t if "=" not in x]
        s.name = pos[0] if pos[0][0] == "L" else pos[0][1:]
        if pos[0][0] == "L":
            s.kind, s.nodes, s.size, s.value = "ind", pos[1:3], f"{g3(num(pos[3]) * 1e9)} nH", pos[3]
            return
        s.model, s.nodes = pos[-1], pos[1:-1]
        low = s.model.lower()
        u = 1 if "sky130" in low else 1e6
        size = lambda *k: next(num(par[x]) for x in k if x in par) * u
        s.w, s.l, s.m = size("w", "r_width", "c_width"), size("l", "r_length", "c_length"), int(float(par.get("m", 1)))
        if "fet" in low or "mos" in low and "cap_" not in low:
            s.kind = "nmos" if ("nfet" in low or "nmos" in low) else "pmos"
            s.nf = int(float(par.get("nf", par.get("ng", 1))))
            s.size = f"{g3(s.w / s.nf)}/{g3(s.l)}" + (f" nf={s.nf}" if s.nf > 1 else "") + (f" m={s.m}" if s.m > 1 else "")
        elif low.split("__")[-1].startswith(("res", "rhigh", "rppd", "rsil", "ppoly", "npoly")):
            s.kind, s.n = "res", 1
            s.resize()
        else:
            s.kind, s.value = "cap", f"{s.w * s.l * s.m * 2:.5g}f"
            s.size = f"{g3(s.w)}×{g3(s.l)}" + (f" m={s.m}" if s.m > 1 else "")

    def resize(s):
        s.size, s.value = f"{g3(s.w)}/{g3(s.l)}" + (f" ×{s.n}" if s.n > 1 else ""), f"{s.l * s.n / s.w * 2:.4g}k"

    def ref(s):
        n = ["VDD" if x == "vdd" else x for x in s.nodes]
        if s.kind in ("nmos", "pmos"):
            return f"X{s.name} {' '.join(n)} {'nch' if s.kind == 'nmos' else 'pch'} l={s.l:.4g}u w={s.w:.4g}u nf=1 m=1"
        return f"{s.name if s.name[0] in 'RCL' else 'C' + s.name} {n[0]} {n[1]} {s.value}"


def join_series(devs):
    """Equal resistors in series (R1, R2, ... of one resistor R) as the one resistor that is drawn."""
    uses, out = [n for x in devs for n in x.nodes], []
    for d in devs:
        last = out[-1] if out else None
        if d.kind == "res" and last is not None and last.kind == "res" and (d.w, d.l) == (last.w, last.l) and d.name.rstrip("0123456789") == last.name.rstrip("0123456789") and last.nodes[1] == d.nodes[0]:
            assert uses.count(d.nodes[0]) == 2, f"{d.nodes[0]}: a tap inside a resistor string"
            last.nodes[1], last.n, last.name = d.nodes[1], last.n + 1, d.name.rstrip("0123456789")
            last.resize()
        else:
            out.append(d)
    return out


def P(i, p): return {"kind": "pin", "instance": i, "pin": p}
def I(i, p): return {"kind": "pin", "instance": {"kind": "instance", "id": i}, "pin": p}
def pt(x, y): return {"kind": "point", "x": x, "y": y}

class Sheet:
    def __init__(s, devs): s.d = {x.name: x for x in devs}; s.a = []; s.used = set(); s.n = 0; s.lbl = {}; s.flat = {}
    def ref(s, name):
        """The drawing's reference: the netlist name, with M or C in front where SPICE would read another part."""
        k = s.d[name].kind; lead = {"nmos": "M", "pmos": "M", "cap": "C"}.get(k, name[0])
        return name if name[0] == lead else lead + name
    def dev(s, name, x, y, mirror=False, rot=None):
        d = s.d[name]; s.used.add(name); sym = {"res": "resistor", "cap": "capacitor", "ind": "inductor"}.get(d.kind, d.kind)
        ref = s.ref(name)
        par = {"w": f"{d.w:.4g}u", "l": f"{d.l:.4g}u"} if sym in ("nmos", "pmos") else {"value": d.value}
        a = {"kind": "place-component", "symbol": sym, "reference": ref, "id": "i-" + name.lower(), "position": {"x": x, "y": y}, "parameters": par}
        if mirror: a["mirror"] = "horizontal"
        if rot: a["rotation"] = rot; s.flat[name] = (x, y)
        s.a.append(a)
        if sym in ("nmos", "pmos"): s.a.append({"kind": "set-model", "target": {"kind": "instance", "reference": ref}, "model": "nch" if sym == "nmos" else "pch"})
    def port(s, name, d, x, y, right=False, rot=None, pid=None):
        a = {"kind": "place-component", "symbol": "port", "reference": name, "direction": d, "pinAnchor": {"pinName": "P", "position": {"x": x, "y": y}}}
        if pid: a["id"] = pid
        if right: a["mirror"] = "horizontal"
        if rot: a["rotation"] = rot
        s.a.append(a)
    def gnd(s, x, y): s.n += 1; s.a.append({"kind": "place-component", "symbol": "ground", "id": f"g{s.n}", "pinAnchor": {"pinName": "0", "position": {"x": x, "y": y}}})
    def vdd(s, x, y): s.n += 1; i = f"v{s.n}"; s.a += [{"kind": "place-component", "symbol": "vdd-port", "id": i, "reference": "VDD", "pinAnchor": {"pinName": "P", "position": {"x": x, "y": y}}}, {"kind": "set-vdd-mode", "instanceId": i, "mode": "global"}]
    def rail(s, x1, x2, y): s.a.append({"kind": "add-power-rail", "start": {"x": x1, "y": y}, "end": {"x": x2, "y": y}, "name": "VDD", "scope": "global"})
    def w(s, a, b, *via, diag=False):
        q = lambda z: z if isinstance(z, dict) else pt(*z) if not isinstance(z[0], str) else P(s.ref(z[0]) if z[0] in s.d else z[0], z[1])
        c = {"kind": "connect", "from": q(a), "to": q(b)}
        if via: c["via"] = [{"x": x, "y": y} for x, y in via]
        if diag: c["routingMode"] = "octilinear"
        s.a.append(c)
    def lab(s, dev, pin, text, x, y): s.a += [{"kind": "add-label", "target": P(s.ref(dev), pin), "text": text, "position": {"x": x, "y": y}}]
    def label(s, name, x, y, anchor): s.lbl[name] = (x, y, anchor)
    def name(s, dev, x, y): s.a.append({"kind": "move", "target": {"kind": "annotation", "id": f"instance-label-i-{dev.lower()}"}, "position": {"x": x, "y": y}})
    def done(s):
        assert s.used == set(s.d), set(s.d) ^ s.used
        return s.a + [{"kind": "apply-label-preset", "preset": "textbook"}]

def q3(s):
    s.port("CLK", "input", 270, 400); s.port("INP", "input", 150, 310); s.port("INN", "input", 490, 310, right=True); s.port("OUTN", "output", 110, 190); s.port("OUTP", "output", 530, 190, right=True)
    s.dev("MS1A", 50, 140); s.dev("M5A", 210, 140, True); s.dev("M5B", 430, 140); s.dev("MS1B", 590, 140, True); s.dev("M3A", 210, 230, True); s.dev("M3B", 430, 230)
    s.dev("M1A", 190, 310); s.dev("M1B", 450, 310, True); s.dev("M7", 310, 400); s.dev("MS3A", 60, 270); s.dev("MS3B", 580, 270, True); s.rail(40, 600, 100)
    for n, x in (("MS1A", 60), ("M5A", 200), ("M5B", 440), ("MS1B", 580)): s.w((n, "S"), (x, 100))
    s.vdd(70, 250); s.vdd(570, 250)
    for a, b in (("M5A", "M3A"), ("M5B", "M3B")): s.w((a, "D"), (b, "D")); s.w((a, "G"), (b, "G"))
    s.w(("MS1A", "D"), ("M5A", "D")); s.w(("MS1B", "D"), ("M5B", "D")); s.w(("M3A", "G"), ("M3B", "D"), (230, 180), (440, 180)); s.w(("M3B", "G"), ("M3A", "D"), (410, 200), (200, 200))
    s.w(("M3A", "S"), ("M1A", "D")); s.w(("M3B", "S"), ("M1B", "D")); s.w(("MS3A", "D"), ("M1A", "D")); s.w(("MS3B", "D"), ("M1B", "D"))
    s.w(("M1A", "S"), ("M1B", "S"), (200, 350), (440, 350)); s.w(("M7", "D"), ("M1A", "S"), (320, 350), (200, 350)); s.gnd(320, 420)
    s.w(("CLK", "P"), ("M7", "G")); s.w(("INP", "P"), ("M1A", "G")); s.w(("INN", "P"), ("M1B", "G")); s.w(("OUTN", "P"), ("M5A", "D"), (200, 190)); s.w(("OUTP", "P"), ("M5B", "D"), (440, 190))
    for n, x, y in (("MS1A", 0, 140), ("MS1B", 640, 140), ("MS3A", 10, 270), ("MS3B", 630, 270)): s.w((n, "G"), (x, y)); s.lab(n, "G", "CLK", x, y)

def folded(s):
    """Baseline of Q1 and Q2: folded-cascode OTA with a wide-swing NMOS cascode mirror. Bias on the left."""
    s.port("IB", "input", 0, 330, rot=90); s.rail(80, 880, 100)
    # bias: IB is mirrored into pbc (MPB2), pb (MPB1) and nbc (MNCB)
    s.dev("MB", 10, 390, True); s.dev("MNB2", 90, 390); s.dev("MPB2", 110, 140, True); s.dev("MNB1", 210, 390); s.dev("MPB1", 230, 140, True); s.dev("MPNB", 310, 140); s.dev("MNCB", 310, 390)
    s.w(("MB", "G"), ("MNB2", "G")); s.w(("MB", "D"), ("MNB2", "G"), (0, 350), (50, 350), (50, 390)); s.w(("IB", "P"), ("MB", "D"))
    s.w(("MPB2", "D"), ("MNB2", "D")); s.w(("MPB2", "G"), ("MPB2", "D"), (150, 140), (150, 180), (100, 180)); s.w(("MPB2", "D"), (140, 240), (100, 240)); s.lab("MPB2", "D", "pbc", 140, 240)
    s.w(("MPB1", "D"), ("MNB1", "D")); s.w(("MPB1", "G"), ("MPNB", "G")); s.w(("MPB1", "D"), ("MPB1", "G"), (220, 180), (270, 180), (270, 140)); s.lab("MPB1", "G", "pb", 270, 130)
    s.w(("MNB1", "G"), (160, 390)); s.lab("MNB1", "G", "IB", 160, 390)
    s.w(("MPNB", "D"), ("MNCB", "D")); s.w(("MNCB", "G"), ("MNCB", "D"), (270, 390), (270, 350), (320, 350)); s.w(("MPNB", "D"), (360, 240), (320, 240)); s.lab("MPNB", "D", "nbc", 360, 240)
    # input pair, folded into the cascodes on the right
    s.port("INP", "input", 430, 300); s.port("INN", "input", 630, 300, right=True); s.port("OUT", "output", 920, 280, right=True)
    s.dev("MN1", 470, 300); s.dev("MN2", 590, 300, True); s.dev("MT", 520, 390); s.w(("INP", "P"), ("MN1", "G")); s.w(("INN", "P"), ("MN2", "G"))
    s.w(("MN1", "S"), ("MT", "D"), (480, 350), (530, 350)); s.w(("MN2", "S"), ("MT", "D"), (580, 350), (530, 350)); s.w(("MT", "G"), (470, 390)); s.lab("MT", "G", "IB", 470, 390)
    s.dev("MP1", 710, 140, True); s.dev("MP2", 850, 140); s.dev("MPC1", 710, 240, True); s.dev("MPC2", 850, 240); s.dev("MN3", 710, 320, True); s.dev("MN4", 850, 320); s.dev("MN5", 710, 390, True); s.dev("MN6", 850, 390)
    for a, b in (("MP1", "MPC1"), ("MP2", "MPC2")):
        s.w((a, "D"), (b, "S"))
    s.w(("MN1", "D"), ("MP1", "D"), (480, 180), (700, 180)); s.w(("MN2", "D"), ("MP2", "D"), (580, 200), (860, 200))
    for a, b in (("MPC1", "MN3"), ("MPC2", "MN4")):
        s.w((a, "D"), (b, "D"))
    s.w(("MN3", "S"), ("MN5", "D")); s.w(("MN4", "S"), ("MN6", "D"))
    for a, b, t, y in (("MP1", "MP2", "pb", 130), ("MPC1", "MPC2", "pbc", 230), ("MN3", "MN4", "nbc", 310), ("MN5", "MN6", "", 0)):
        s.w((a, "G"), (b, "G"))
        if t:
            s.lab(a, "G", t, 760, y)
    s.w(("MN5", "G"), ("MPC1", "D"), (740, 390), (740, 280), (700, 280)); s.w(("OUT", "P"), ("MPC2", "D"), (860, 280))
    for n, x in (("MPB2", 100), ("MPB1", 220), ("MPNB", 320), ("MP1", 700), ("MP2", 860)):
        s.w((n, "S"), (x, 100))
    for x in (0, 100, 220, 320, 530, 700, 860):
        s.gnd(x, 410)


def q2p(s):
    # current-reuse OTA with cascodes MC on the PMOS pair; their gate voltage comes from the divider RA, RB
    s.port("IB", "input", 0, 150, rot=90)
    for i, (x, r) in {"INP": (200, False), "INN": (480, True)}.items():
        s.port(i, "input", x, 210, right=r, pid=i.lower() + "1"); s.port(i, "input", x, 360, right=r, pid=i.lower() + "2")
    s.port("OUT", "output", 520, 320, right=True)
    s.dev("MB", 10, 230, True); s.dev("MN3", 90, 230); s.dev("MPD", 110, 140, True); s.dev("MPT", 330, 140)
    s.dev("MP1", 220, 210); s.dev("MP2", 460, 210, True); s.dev("MC1", 240, 280, True); s.dev("MC2", 440, 280); s.dev("MN1", 220, 360); s.dev("MN2", 460, 360, True); s.dev("MNT", 330, 440)
    s.rail(80, 640, 100); s.w(("MPD", "S"), (100, 100)); s.w(("MPT", "S"), (340, 100))
    s.w(("MB", "G"), ("MN3", "G")); s.w(("MB", "D"), ("MN3", "G"), (0, 190), (50, 190), (50, 230)); s.w(("IB", "P"), ("MB", "D")); s.w(("MPD", "G"), ("MPT", "G")); s.w(("MPD", "D"), ("MPT", "G"), (100, 180), (150, 180), (150, 140)); s.w(("MN3", "D"), ("MPD", "D")); s.gnd(0, 250); s.gnd(100, 250)
    s.w(("MP1", "S"), ("MPT", "D"), (230, 170), (340, 170)); s.w(("MP2", "S"), ("MPT", "D"), (450, 170), (340, 170))
    for i in "12":
        s.w((f"MP{i}", "D"), (f"MC{i}", "S")); s.w((f"MC{i}", "D"), (f"MN{i}", "D"))
    s.w(("MC1", "G"), ("MC2", "G")); s.lab("MC1", "G", "vb", 340, 270)
    s.w(("MN1", "S"), ("MNT", "D"), (230, 400), (340, 400)); s.w(("MN2", "S"), ("MNT", "D"), (450, 400), (340, 400)); s.w(("MNT", "G"), ("MC1", "D"), (140, 440), (140, 320), (230, 320)); s.gnd(340, 460); s.w(("OUT", "P"), ("MC2", "D"), (450, 320))
    s.dev("RA", 620, 170); s.dev("RB", 620, 260); s.w(("RA", "1"), (620, 100)); s.w(("RA", "2"), ("RB", "1")); s.gnd(620, 280); s.w(("RA", "2"), (580, 210), (620, 210)); s.lab("RA", "2", "vb", 580, 210)


def q5(s):
    s.port("REF", "input", 50, 250, pid="ref1"); s.port("REF", "input", 290, 210, pid="ref2"); s.port("OSC", "input", 110, 200, rot=90); s.port("IB", "input", 220, 220, rot=270); s.port("OUT", "output", 530, 360, right=True)
    s.dev("MS", 100, 250); s.dev("CS", 170, 330); s.dev("MB", 230, 140, True); s.dev("MT", 340, 140); s.dev("MG", 340, 210); s.dev("M1", 250, 300); s.dev("M2", 450, 300, True); s.dev("M3", 270, 410, True); s.dev("M4", 430, 410)
    s.rail(200, 370, 100); s.w(("MB", "S"), (220, 100)); s.w(("MT", "S"), (350, 100)); s.w(("MB", "G"), ("MT", "G")); s.w(("MB", "D"), ("MT", "G"), (220, 180), (270, 180), (270, 140)); s.w(("IB", "P"), ("MB", "D")); s.w(("MT", "D"), ("MG", "S")); s.w(I("ref2", "P"), ("MG", "G")); s.w(I("ref1", "P"), ("MS", "G")); s.w(("OSC", "P"), ("MS", "D"))
    s.w(("M1", "S"), ("MG", "D"), (260, 260), (350, 260)); s.w(("M2", "S"), ("MG", "D"), (440, 260), (350, 260)); s.w(("MS", "S"), ("CS", "1"), (110, 300), (170, 300)); s.w(("CS", "1"), ("M1", "G"), (170, 300)); s.gnd(170, 350)
    s.w(("M1", "D"), ("M3", "D")); s.w(("M2", "D"), ("M4", "D")); s.w(("M2", "G"), ("M2", "D"), (480, 300), (480, 340), (440, 340)); s.w(("M3", "G"), ("M4", "G")); s.w(("M3", "G"), ("M3", "D"), (300, 410), (300, 370), (260, 370)); s.gnd(260, 430); s.gnd(440, 430); s.w(("OUT", "P"), ("M4", "D"), (440, 360))


def q6(s):
    mosvar = s.d["V1"].kind != "cap"
    s.port("VCTRL", "input", 100, 300, pid="vc2"); s.port("VCTRL", "input", 540, 300, right=True, pid="vc1"); s.port("OUT", "output", 540, 210, right=True)
    s.dev("MP2", 260, 150, True); s.dev("MP1", 380, 150); s.dev("MN2", 260, 430, True); s.dev("MN1", 380, 430); s.dev("L1", 320, 290, rot=90); s.rail(230, 410, 20)
    s.dev("L3", 280, 60); s.dev("CTP", 360, 60); s.w(("L3", "1"), (280, 20)); s.w(("CTP", "1"), (360, 20)); s.w(("L3", "2"), ("MP2", "S"), (280, 110), (250, 110)); s.w(("CTP", "2"), ("MP1", "S"), (360, 110), (390, 110)); s.w(("L3", "2"), ("CTP", "2"), (280, 110), (360, 110))
    for a, b in (("MP2", "MP1"), ("MP1", "MP2")): x1, x2 = ((360, 390) if a == "MP2" else (280, 250)); s.w((a, "G"), (b, "D"), (x1, 230), (x2, 230), diag=True)
    for a, b in (("MN2", "MN1"), ("MN1", "MN2")): x1, x2 = ((360, 390) if a == "MN2" else (280, 250)); s.w((a, "G"), (b, "D"), (x1, 350), (x2, 350), diag=True)
    s.w(("L1", "2"), ("MP2", "D"), (250, 290)); s.w(("L1", "1"), ("MP1", "D"), (390, 290)); s.w(("MP2", "D"), ("MN2", "D")); s.w(("MP1", "D"), ("MN1", "D"))
    s.dev("C2", 220, 340); s.gnd(220, 360); s.dev("C1", 420, 340); s.gnd(420, 360); s.w(("C2", "1"), ("MN2", "D"), (220, 310), (250, 310)); s.w(("C1", "1"), ("MN1", "D"), (420, 310), (390, 310))
    if mosvar:
        s.dev("V2", 200, 260, True); s.dev("V1", 440, 260)
        s.w(("V2", "G"), ("MP2", "D"), (250, 260)); s.w(("V1", "G"), ("MP1", "D"), (390, 260))
        for n, i, xb, xs in (("V2", "vc2", 150, 190), ("V1", "vc1", 490, 450)):
            s.w((n, "S"), (n, "D"), (xs, 230), (xb, 230), (xb, 300), (xs, 300)); s.w(I(i, "P"), (n, "D"), (xb, 300), (xs, 300)); s.w((n, "B"), (n, "S"), (xb, 260), (xb, 230), (xs, 230))
        s.label("V2", 143, 256, "end"); s.label("V1", 497, 256, "start")
    else:
        s.dev("V2", 190, 260, rot=90); s.dev("V1", 450, 260, rot=90)
        s.w(("V2", "1"), ("MP2", "D"), (250, 260)); s.w(("V1", "2"), ("MP1", "D"), (390, 260)); s.w(I("vc2", "P"), ("V2", "2"), (140, 300), (140, 260)); s.w(I("vc1", "P"), ("V1", "1"), (500, 300), (500, 260))
    s.dev("L2", 280, 520); s.dev("CTN", 360, 520); s.gnd(280, 550); s.gnd(360, 540); s.w(("MN2", "S"), ("L2", "1"), (250, 470), (280, 470)); s.w(("MN1", "S"), ("CTN", "1"), (390, 470), (360, 470)); s.w(("L2", "1"), ("CTN", "1"), (280, 470), (360, 470)); s.w(("OUT", "P"), ("MP1", "D"), (390, 210))

def q1x(s):
    # first stage: PMOS pair, diode loads M3 outside, cross-coupled loads M4 inside
    s.port("IB", "input", 270, 130, rot=90); s.port("INP", "input", 150, 190); s.port("INN", "input", 390, 190, right=True)
    s.dev("M1", 190, 190); s.dev("M2", 350, 190, True); s.dev("M4A", 210, 350, True); s.dev("M4B", 330, 350); s.dev("M3A", 30, 350); s.dev("M3B", 510, 350, True)
    s.w(("INP", "P"), ("M1", "G")); s.w(("INN", "P"), ("M2", "G")); s.w(("M1", "S"), ("IB", "P"), (200, 150), (270, 150)); s.w(("M2", "S"), ("IB", "P"), (340, 150), (270, 150))
    s.w(("M4A", "G"), ("M4B", "D"), (310, 270), (340, 270), diag=True); s.w(("M4B", "G"), ("M4A", "D"), (230, 270), (200, 270), diag=True)
    s.w(("M1", "D"), ("M4A", "D")); s.w(("M2", "D"), ("M4B", "D")); s.w(("M3A", "D"), ("M1", "D"), (40, 250), (200, 250)); s.w(("M3B", "D"), ("M2", "D"), (500, 250), (340, 250))
    s.w(("M3A", "G"), ("M3A", "D"), (0, 350), (0, 310), (40, 310)); s.w(("M3B", "G"), ("M3B", "D"), (540, 350), (540, 310), (500, 310))
    s.w(("M3A", "D"), (0, 250), (40, 250)); s.lab("M3A", "D", "a1", 0, 250); s.w(("M3B", "D"), (540, 250), (500, 250)); s.lab("M3B", "D", "b1", 540, 250)
    for x in (40, 200, 340, 500):
        s.gnd(x, 370)
    # second stage: NMOS pair, PMOS diodes M7 outside, cross-coupled M8 inside
    s.dev("M8A", 800, 150, True); s.dev("M8B", 940, 150); s.dev("M7A", 620, 150); s.dev("M7B", 1120, 150, True); s.dev("M5A", 780, 350); s.dev("M5B", 960, 350, True); s.rail(610, 1250, 110)
    for n, x in (("M7A", 630), ("M8A", 790), ("M8B", 950), ("M7B", 1110)):
        s.w((n, "S"), (x, 110))
    s.w(("M8A", "G"), ("M8B", "D"), (920, 250), (950, 250), diag=True); s.w(("M8B", "G"), ("M8A", "D"), (820, 250), (790, 250), diag=True)
    s.w(("M8A", "D"), ("M5A", "D")); s.w(("M8B", "D"), ("M5B", "D")); s.w(("M7A", "D"), ("M5A", "D"), (630, 270), (790, 270)); s.w(("M7B", "D"), ("M5B", "D"), (1110, 270), (950, 270))
    s.w(("M7A", "G"), ("M7A", "D"), (590, 150), (590, 190), (630, 190)); s.w(("M7B", "G"), ("M7B", "D"), (1150, 150), (1150, 190), (1110, 190)); s.gnd(790, 370); s.gnd(950, 370)
    s.w(("M5A", "G"), (720, 350)); s.lab("M5A", "G", "a1", 720, 350); s.w(("M5B", "G"), (1020, 350)); s.lab("M5B", "G", "b1", 1020, 350)
    # output stage
    s.port("OUT", "output", 1280, 250, right=True); s.dev("M9", 1220, 150); s.dev("M10", 1220, 350); s.w(("M9", "S"), (1230, 110)); s.w(("M9", "G"), ("M7B", "D"), (1180, 150), (1180, 270), (1110, 270))
    s.w(("M9", "D"), ("M10", "D")); s.w(("OUT", "P"), ("M9", "D"), (1230, 250)); s.gnd(1230, 370); s.w(("M10", "G"), (1160, 350)); s.lab("M10", "G", "a1", 1160, 350)

def q8(s):
    # 2-stage comparator relaxation oscillator with series-parallel 2nd-order TC timing & differential-TC hysteresis
    s.rail(300, 940, 100)
    # RC timing (R1S + R1A||R1B + C1) and differential-TC hysteresis divider (RA1, RA2, RF)
    s.dev("R1S", 80, 240, rot=90); s.dev("R1A", 170, 200, rot=90); s.dev("R1B", 170, 280, rot=90); s.dev("C1", 220, 350)
    s.dev("RF", 210, 140, rot=90); s.dev("RA1", 310, 170); s.dev("RA2", 310, 330)
    s.w(("R1S", "1"), ("R1A", "2"), (120, 240), (120, 200)); s.w(("R1S", "1"), ("R1B", "2"), (120, 240), (120, 280))
    s.w(("R1A", "1"), ("C1", "1"), (220, 200)); s.w(("R1B", "1"), ("C1", "1"), (220, 280))
    s.w(("C1", "1"), (250, 240), (220, 240)); s.lab("C1", "1", "vc", 250, 240); s.gnd(220, 370)
    s.w(("RA1", "1"), (310, 100)); s.w(("RA1", "2"), ("RA2", "1")); s.w(("RF", "1"), ("RA1", "2"), (260, 140), (260, 240), (310, 240))
    s.w(("RA1", "2"), (340, 240), (310, 240)); s.lab("RA1", "2", "th", 340, 240); s.gnd(310, 350)
    # Bias (RB, MB)
    s.dev("RB", 390, 190); s.dev("MB", 380, 350)
    s.w(("RB", "1"), (390, 100)); s.w(("RB", "2"), ("MB", "D")); s.w(("MB", "G"), ("MB", "D"), (360, 310), (390, 310))
    s.w(("MB", "D"), (420, 310), (390, 310)); s.lab("MB", "D", "nb", 420, 310); s.gnd(390, 370)
    # Stage-1 diff pair (M1..M4, MT)
    s.dev("M3", 510, 150, True); s.dev("M4", 630, 150); s.dev("M1", 490, 260); s.dev("M2", 650, 260, True); s.dev("MT", 560, 350)
    s.w(("M3", "S"), (500, 100)); s.w(("M4", "S"), (640, 100)); s.w(("M3", "G"), ("M4", "G")); s.w(("M3", "G"), ("M3", "D"), (530, 190), (500, 190))
    s.w(("M3", "D"), ("M1", "D")); s.w(("M4", "D"), ("M2", "D"))
    s.w(("M1", "G"), (450, 260)); s.lab("M1", "G", "vc", 450, 260); s.w(("M2", "G"), (690, 260)); s.lab("M2", "G", "th", 690, 260)
    s.w(("M1", "S"), ("MT", "D"), (500, 300), (570, 300)); s.w(("M2", "S"), ("MT", "D"), (640, 300), (570, 300))
    s.w(("MT", "G"), (520, 350)); s.lab("MT", "G", "nb", 520, 350); s.gnd(570, 370)
    # Stage-2 CS gain (M5, M6)
    s.dev("M5", 740, 150); s.dev("M6", 740, 350)
    s.w(("M5", "S"), (750, 100)); s.w(("M5", "G"), ("M4", "D"), (720, 190), (640, 190)); s.w(("M5", "D"), ("M6", "D"))
    s.w(("M6", "G"), (700, 350)); s.lab("M6", "G", "nb", 700, 350); s.gnd(750, 370)
    # Dual inverter output buffer (MP1/MN1, MP2/MN2) + OUT feedback bus
    s.dev("MP1", 830, 180); s.dev("MN1", 830, 340); s.dev("MP2", 920, 180); s.dev("MN2", 920, 340)
    s.w(("MP1", "S"), (840, 100)); s.w(("MP2", "S"), (930, 100)); s.gnd(840, 360); s.gnd(930, 360)
    s.w(("MP1", "G"), ("MN1", "G")); s.w(("MP1", "G"), ("M5", "D"), (810, 260), (750, 260)); s.w(("MP1", "D"), ("MN1", "D"))
    s.w(("MP2", "G"), ("MN2", "G")); s.w(("MP2", "G"), ("MP1", "D"), (900, 260), (840, 260)); s.w(("MP2", "D"), ("MN2", "D"))
    s.port("OUT", "output", 1020, 260, right=True); s.w(("OUT", "P"), ("MP2", "D"), (930, 260))
    s.w(("R1S", "2"), ("MP2", "D"), (20, 240), (20, 50), (990, 50), (990, 260), (930, 260))
    s.w(("RF", "2"), ("R1S", "2"), (20, 140), (20, 240))


def q4(s):
    # PMOS-reservoir complementary current-reuse StrongARM comparator
    s.rail(180, 1120, 100)
    # Left: PMOS reservoir (CP, MRP) + complementary current-reuse input pair (MP1/MN1, MP2/MN2, MT)
    s.dev("CP", 200, 140); s.dev("MRP", 310, 140, True)
    s.w(("CP", "1"), (200, 100)); s.w(("MRP", "S"), (300, 100))
    s.w(("MRP", "G"), (360, 140)); s.lab("MRP", "G", "CLK", 360, 140)
    s.dev("MP1", 140, 230); s.dev("MN1", 140, 350); s.dev("MP2", 360, 230, True); s.dev("MN2", 360, 350, True)
    s.dev("MT", 240, 430); s.gnd(250, 450)
    s.w(("CP", "2"), ("MP1", "S"), (200, 180), (150, 180)); s.w(("CP", "2"), ("MRP", "D"), (200, 180), (300, 180))
    s.w(("MRP", "D"), ("MP2", "S"), (300, 180), (350, 180))
    s.w(("MP1", "D"), ("MN1", "D")); s.w(("MP2", "D"), ("MN2", "D"))
    s.port("INP", "input", 70, 290); s.port("INN", "input", 430, 290, right=True); s.port("CLK", "input", 180, 430)
    s.w(("INP", "P"), ("MP1", "G"), (100, 290), (100, 230)); s.w(("INP", "P"), ("MN1", "G"), (100, 290), (100, 350))
    s.w(("INN", "P"), ("MP2", "G"), (400, 290), (400, 230)); s.w(("INN", "P"), ("MN2", "G"), (400, 290), (400, 350))
    s.w(("MN1", "D"), (200, 290), (150, 290)); s.lab("MN1", "D", "p", 200, 290)
    s.w(("MN2", "D"), (300, 290), (350, 290)); s.lab("MN2", "D", "q", 300, 290)
    s.w(("MN1", "S"), ("MN2", "S"), (150, 390), (350, 390)); s.w(("MT", "D"), ("MN1", "S"), (250, 390), (150, 390))
    s.w(("CLK", "P"), ("MT", "G"))
    # Right: StrongARM regenerative latch (M5, M6, M3, M4) + reset switches (MS1..MS4)
    s.port("OUTN", "output", 630, 190); s.port("OUTP", "output", 1050, 190, right=True)
    s.dev("MS1", 570, 140); s.dev("M5", 730, 140, True); s.dev("M6", 950, 140); s.dev("MS2", 1110, 140, True)
    s.dev("M3", 730, 240, True); s.dev("M4", 950, 240)
    s.dev("MS3", 570, 310); s.dev("MS4", 1110, 310, True)
    for n, x in (("MS1", 580), ("M5", 720), ("M6", 960), ("MS2", 1100)):
        s.w((n, "S"), (x, 100))
    s.vdd(580, 290); s.vdd(1100, 290)
    for a, b in (("M5", "M3"), ("M6", "M4")):
        s.w((a, "D"), (b, "D")); s.w((a, "G"), (b, "G"))
    s.w(("MS1", "D"), ("M5", "D")); s.w(("MS2", "D"), ("M6", "D"))
    s.w(("M3", "G"), ("M4", "D"), (750, 180), (960, 180)); s.w(("M4", "G"), ("M3", "D"), (930, 200), (720, 200))
    s.w(("OUTN", "P"), ("M5", "D"), (720, 190)); s.w(("OUTP", "P"), ("M6", "D"), (960, 190))
    s.w(("MS3", "D"), ("M3", "S"), (580, 350), (720, 350)); s.w(("MS4", "D"), ("M4", "S"), (1100, 350), (960, 350))
    s.w(("M3", "S"), (760, 350), (720, 350)); s.lab("M3", "S", "p", 760, 350)
    s.w(("M4", "S"), (920, 350), (960, 350)); s.lab("M4", "S", "q", 920, 350)
    for n, x, y in (("MS1", 520, 140), ("MS2", 1160, 140), ("MS3", 520, 310), ("MS4", 1160, 310)):
        s.w((n, "G"), (x, y)); s.lab(n, "G", "CLK", x, y)


def q1c(s):
    # 2-stage dual-reservoir dynamic floating-inverter amplifier (Q1c & Q2c)
    s.rail(330, 900, 80)
    # Block A: 2-stage non-overlapping clock buffer (CLK -> ckb -> ckd)
    s.port("CLK", "input", 20, 290)
    s.dev("MIP1", 100, 230); s.dev("MIN1", 100, 350); s.dev("MIP2", 190, 230); s.dev("MIN2", 190, 350)
    s.vdd(110, 210); s.vdd(200, 210); s.gnd(110, 370); s.gnd(200, 370)
    s.w(("CLK", "P"), ("MIP1", "G"), (60, 290), (60, 230)); s.w(("CLK", "P"), ("MIN1", "G"), (60, 290), (60, 350))
    s.w(("MIP1", "D"), ("MIN1", "D"))
    s.w(("MIP1", "D"), ("MIP2", "G"), (110, 290), (150, 290), (150, 230)); s.w(("MIP1", "D"), ("MIN2", "G"), (110, 290), (150, 290), (150, 350))
    s.lab("MIP1", "D", "ckb", 135, 275)
    s.w(("MIP2", "D"), ("MIN2", "D")); s.w(("MIP2", "D"), (240, 290), (200, 290)); s.lab("MIP2", "D", "ckd", 240, 290)

    # Block B: Stage-1 floating reservoir + complementary diff pair (INP -> n1n, INN -> n1p)
    s.dev("MPR1", 340, 120); s.dev("CR1", 350, 300); s.dev("MNR1", 340, 500)
    s.label("CR1", 332, 294, "end")
    s.w(("MPR1", "S"), (350, 80)); s.gnd(350, 520)
    s.w(("MPR1", "G"), (290, 120)); s.lab("MPR1", "G", "CLK", 290, 120)
    s.w(("MNR1", "G"), (290, 500)); s.lab("MNR1", "G", "ckb", 290, 500)
    s.w(("MPR1", "D"), ("CR1", "1")); s.w(("CR1", "2"), ("MNR1", "D"))
    s.dev("MPE1", 560, 180); s.dev("MNE1", 560, 430)
    s.w(("MPE1", "S"), ("MPR1", "D"), (570, 150), (350, 150)); s.w(("MPE1", "G"), (500, 180)); s.lab("MPE1", "G", "ckb", 500, 180)
    s.w(("MNE1", "S"), ("MNR1", "D"), (570, 460), (350, 460)); s.w(("MNE1", "G"), (500, 430)); s.lab("MNE1", "G", "ckd", 500, 430)
    s.dev("MP1", 470, 250); s.dev("MN1", 470, 350); s.dev("MP2", 670, 250, True); s.dev("MN2", 670, 350, True)
    s.w(("MPE1", "D"), ("MP1", "S"), (570, 210), (480, 210)); s.w(("MPE1", "D"), ("MP2", "S"), (570, 210), (660, 210))
    s.w(("MNE1", "D"), ("MN1", "S"), (570, 390), (480, 390)); s.w(("MNE1", "D"), ("MN2", "S"), (570, 390), (660, 390))
    s.w(("MP1", "D"), ("MN1", "D")); s.w(("MP2", "D"), ("MN2", "D"))
    s.port("INP", "input", 400, 300); s.port("INN", "input", 740, 300, right=True)
    s.w(("INP", "P"), ("MP1", "G"), (430, 300), (430, 250)); s.w(("INP", "P"), ("MN1", "G"), (430, 300), (430, 350))
    s.w(("INN", "P"), ("MP2", "G"), (710, 300), (710, 250)); s.w(("INN", "P"), ("MN2", "G"), (710, 300), (710, 350))
    s.w(("MN1", "D"), (530, 300), (480, 300)); s.lab("MN1", "D", "n1n", 530, 300)
    s.w(("MN2", "D"), (610, 300), (660, 300)); s.lab("MN2", "D", "n1p", 610, 300)

    # Block C: Stage-2 floating reservoir + complementary diff pair (n1n -> OUTP, n1p -> OUTN)
    s.dev("MPR2", 870, 120); s.dev("CR2", 880, 300); s.dev("MNR2", 870, 500)
    s.label("CR2", 862, 294, "end")
    s.w(("MPR2", "S"), (880, 80)); s.gnd(880, 520)
    s.w(("MPR2", "G"), (820, 120)); s.lab("MPR2", "G", "CLK", 820, 120)
    s.w(("MNR2", "G"), (820, 500)); s.lab("MNR2", "G", "ckb", 820, 500)
    s.w(("MPR2", "D"), ("CR2", "1")); s.w(("CR2", "2"), ("MNR2", "D"))
    s.dev("MPE2", 1110, 180); s.dev("MNE2", 1110, 430)
    s.w(("MPE2", "S"), ("MPR2", "D"), (1120, 150), (880, 150)); s.w(("MPE2", "G"), (1050, 180)); s.lab("MPE2", "G", "ckb", 1050, 180)
    s.w(("MNE2", "S"), ("MNR2", "D"), (1120, 460), (880, 460)); s.w(("MNE2", "G"), (1050, 430)); s.lab("MNE2", "G", "ckd", 1050, 430)
    s.dev("MP3", 980, 250); s.dev("MN3", 980, 350); s.dev("MP4", 1260, 250, True); s.dev("MN4", 1260, 350, True)
    s.w(("MPE2", "D"), ("MP3", "S"), (1120, 210), (990, 210)); s.w(("MPE2", "D"), ("MP4", "S"), (1120, 210), (1250, 210))
    s.w(("MNE2", "D"), ("MN3", "S"), (1120, 390), (990, 390)); s.w(("MNE2", "D"), ("MN4", "S"), (1120, 390), (1250, 390))
    s.w(("MP3", "D"), ("MN3", "D")); s.w(("MP4", "D"), ("MN4", "D"))
    s.w(("MP3", "G"), ("MN3", "G"), (940, 250), (940, 350)); s.w(("MP3", "G"), (910, 300), (940, 250), (940, 300)); s.lab("MP3", "G", "n1n", 910, 300)
    s.w(("MP4", "G"), ("MN4", "G"), (1300, 250), (1300, 350)); s.w(("MP4", "G"), (1330, 300), (1300, 250), (1300, 300)); s.lab("MP4", "G", "n1p", 1330, 300)
    s.port("OUTP", "output", 1040, 300, right=True); s.port("OUTN", "output", 1200, 300)
    s.w(("OUTP", "P"), ("MN3", "D"), (990, 300)); s.w(("OUTN", "P"), ("MN4", "D"), (1250, 300))

    # Block D: Miller compensation + Phase-1 differential equalization & auto-zero CM reset
    s.dev("CM1", 1470, 130, rot=90); s.dev("RZ1", 1590, 130, rot=90)
    s.w(("CM1", "2"), (1410, 130)); s.lab("CM1", "2", "OUTP", 1410, 130)
    s.w(("CM1", "1"), ("RZ1", "2")); s.w(("RZ1", "1"), (1650, 130)); s.lab("RZ1", "1", "n1n", 1650, 130)
    s.dev("CM2", 1470, 210, rot=90); s.dev("RZ2", 1590, 210, rot=90)
    s.w(("CM2", "2"), (1410, 210)); s.lab("CM2", "2", "OUTN", 1410, 210)
    s.w(("CM2", "1"), ("RZ2", "2")); s.w(("RZ2", "1"), (1650, 210)); s.lab("RZ2", "1", "n1p", 1650, 210)
    # 6 reset switches in 2x3 grid
    for name, x, y, top, g, bot, is_p in (
        ("MEQ",  1430, 330, "n1n",  "ckb", "n1p",  False),
        ("MEQ1", 1560, 330, "INP",  "CLK", "n1n",  True),
        ("MEQ2", 1690, 330, "INN",  "CLK", "n1p",  True),
        ("MRST", 1430, 470, "OUTP", "ckb", "OUTN", False),
        ("MR1",  1560, 470, "INP",  "CLK", "OUTN", True),
        ("MR2",  1690, 470, "INN",  "CLK", "OUTP", True),
    ):
        s.dev(name, x, y)
        p_top, p_bot = ("S", "D") if is_p else ("D", "S")
        s.w((name, p_top), (x + 10, y - 40)); s.lab(name, p_top, top, x + 10, y - 40)
        s.w((name, p_bot), (x + 10, y + 40)); s.lab(name, p_bot, bot, x + 10, y + 40)
        s.w((name, "G"), (x - 40, y)); s.lab(name, "G", g, x - 40, y)


def miller2(s):
    """Baseline of Q1c and Q2c: 2-stage fully-differential Miller OTA, both stages equalized while CLK is low."""
    # clock inverter and the output equalizer it drives
    s.port("CLK", "input", -200, 200); s.dev("MIP", -140, 160); s.dev("MIN", -140, 240); s.dev("MRST", -60, 200); s.vdd(-130, 140); s.gnd(-130, 260)
    s.w(("MIP", "G"), ("MIN", "G")); s.w(("CLK", "P"), ("MIP", "G"), (-160, 200)); s.w(("MIP", "D"), ("MIN", "D")); s.w(("MRST", "G"), ("MIP", "D"), (-130, 200)); s.lab("MRST", "G", "ckb", -105, 192)
    s.w(("MRST", "D"), (-50, 160)); s.lab("MRST", "D", "OUTP", -50, 160); s.w(("MRST", "S"), (-50, 240)); s.lab("MRST", "S", "OUTN", -50, 240)
    # bias
    s.dev("RB", -50, 360); s.dev("MBN", -60, 450); s.vdd(-50, 340); s.gnd(-50, 470); s.w(("RB", "2"), ("MBN", "D")); s.w(("MBN", "G"), ("MBN", "D"), (-100, 450), (-100, 410), (-50, 410))
    s.w(("RB", "2"), (-10, 390), (-50, 390)); s.lab("RB", "2", "nb", -10, 390)
    # first stage: resistive common-mode feedback on the loads, two switches between its outputs
    s.rail(100, 700, 100); s.dev("MP1", 320, 140, True); s.dev("MP2", 480, 140); s.dev("R1A", 350, 200, rot=270); s.dev("R1B", 450, 200, rot=90)
    s.dev("MEQP", 400, 260, rot=90); s.dev("MEQ", 400, 320, rot=270); s.dev("MN1", 300, 390); s.dev("MN2", 500, 390, True); s.dev("MT1", 390, 450); s.gnd(400, 470)
    s.port("INP", "input", 280, 390); s.port("INN", "input", 520, 390, right=True)
    s.w(("MP1", "D"), ("MN1", "D")); s.w(("MP2", "D"), ("MN2", "D")); s.w(("MP1", "G"), ("MP2", "G")); s.w(("R1A", "2"), ("R1B", "2")); s.w(("R1A", "2"), ("MP1", "G"), (400, 200), (400, 140))
    s.w(("R1A", "1"), ("MP1", "D"), (310, 200)); s.w(("R1B", "1"), ("MP2", "D"), (490, 200))
    s.w(("MEQP", "D"), ("MP1", "D"), (310, 270)); s.w(("MEQP", "S"), ("MP2", "D"), (490, 270)); s.w(("MEQ", "D"), ("MP1", "D"), (310, 310)); s.w(("MEQ", "S"), ("MP2", "D"), (490, 310))
    s.w(("MEQP", "G"), (400, 220)); s.lab("MEQP", "G", "CLK", 400, 230); s.w(("MEQ", "G"), (400, 360)); s.lab("MEQ", "G", "ckb", 400, 360)
    s.w(("MN1", "S"), ("MT1", "D"), (310, 420), (400, 420)); s.w(("MN2", "S"), ("MT1", "D"), (490, 420), (400, 420)); s.w(("MT1", "G"), (340, 450)); s.lab("MT1", "G", "nb", 340, 450)
    # second stage of each half: Miller capacitor with nulling resistor, common mode sensed on cm2
    for sx, i, j, o, ab in ((1, 1, 3, "OUTP", "A"), (-1, 2, 4, "OUTN", "B")):
        X = lambda x: 400 + sx * (x - 400)
        mp, mn, cm, rz, c, r, d = f"MP{j}", f"MN{j}", f"CM{i}", f"RZ{i}", f"C2{ab}", f"R2{ab}", f"MP{i}"
        s.dev(mp, X(130), 140, sx > 0); s.dev(mn, X(130), 450, sx > 0); s.gnd(X(120), 470); s.w((mp, "D"), (mn, "D")); s.w((mp, "G"), (d, "D"), (X(180), 140), (X(180), 180), (X(310), 180))
        s.dev(cm, X(170), 240, rot=270 if sx > 0 else 90); s.dev(rz, X(240), 240, rot=270 if sx > 0 else 90)
        s.w((cm, "1"), (mp, "D"), (X(120), 240)); s.w((cm, "2"), (rz, "1")); s.w((rz, "2"), (d, "D"), (X(310), 240))
        s.port(o, "output", X(80), 270, right=sx < 0); s.w((o, "P"), (mp, "D"), (X(120), 270))
        s.dev(c, X(160), 350); s.dev(r, X(220), 350); s.w((c, "1"), (mp, "D"), (X(160), 300), (X(120), 300)); s.w((r, "1"), (c, "1"), (X(220), 300), (X(160), 300))
        s.w((c, "2"), (mn, "G"), (X(160), 450)); s.w((r, "2"), (mn, "G"), (X(220), 450)); s.w((r, "2"), (X(250), 450), (X(220), 450)); s.lab(r, "2", "cm2", X(250), 450)
        for n, x in ((mp, X(120)), (d, X(310))): s.w((n, "S"), (x, 100))
    for n, x, y in (("R1B", 450, 186), ("RZ2", 560, 226), ("CM2", 630, 223), ("MEQP", 355, 258), ("MEQ", 355, 335), ("C2B", 600, 355), ("R2B", 540, 355)): s.name(n, x, y)


def layout(q, names):
    return {"Q1": q1x, "Q1c": q1c, "Q2": q2p, "Q2c": q1c, "Q3": q3, "Q4": q4, "Q5": q5, "Q6": q6, "Q7": q6, "Q8": q8}[q]


BASELINES = {"amp_sky130": ("sim/dut/amp_cr.sp", folded), "amp_clk_sky130": ("sim/dut/amp_clk_cr.sp", miller2)}  # drawn here; shown without sizes, which differ per PDK


def records():
    return [(p, f.stem, f) for p in PDKS for f in sorted((RECORDS / p).glob("*.sp"))]


def circuit(f):
    """(subckt pins, devices, hash of the circuit) of a record netlist."""
    lines = [" ".join(l.split()) for l in f.read_text().splitlines() if l.strip() and l.lstrip()[0] not in "*"]
    pins = next(l for l in lines if l.lower().startswith(".subckt")).split()[2:]
    return pins, join_series([Dev(l) for l in lines if l[0] in "XL"]), hashlib.sha256("\n".join(lines).encode()).hexdigest()[:16]


def sheet(q, devs):
    s = Sheet(devs)
    layout(q, s.d)(s)
    return s


def reference(p, q, pins, devs):
    return f"* {p} {q}\n.subckt DUT {' '.join(pins)}\n" + "\n".join(x.ref() for x in devs) + "\n.ends DUT\n"


def actions(ws):
    for p, q, f in records():
        pins, devs, _ = circuit(f)
        d = Path(ws) / f"{p}-{q}"
        d.mkdir(parents=True, exist_ok=True)
        (d / "actions.json").write_text(json.dumps({"actions": sheet(q, devs).done()}, indent=1))
        (d / "reference.sp").write_text(reference(p, q, pins, devs))
        print(d.name, len(devs), "devices")
    for name, (path, draw) in BASELINES.items():
        pins, devs, _ = circuit(ROOT / path)
        d, s = Path(ws) / f"baseline-{name}", Sheet(devs)
        d.mkdir(parents=True, exist_ok=True)
        draw(s)
        (d / "actions.json").write_text(json.dumps({"actions": s.done()}, indent=1))
        (d / "reference.sp").write_text(reference("baseline", name, pins, devs))


LABEL = r'(<text data-object-id="instance-label-i-{}"[^>]*?) x="([^"]*)" y="([^"]*)" text-anchor="([^"]*)" transform="[^"]*"([^>]*>.*?</text>)'
SIZE = '<text data-size-of="{}" x="{:g}" y="{:g}" text-anchor="{}" font-size="11.8" fill="#215CAF" style="font-style:normal;font-weight:600">{}</text>'


def trim(svg, w=0):
    """The drawing with a narrower margin, at least w wide before that."""
    x0, y0, w0, h = (float(v) for v in re.search(r'viewBox="([^"]*)"', svg)[1].split())
    return re.sub(r'viewBox="[^"]*"', f'viewBox="{x0 + 22:g} {y0 + 24:g} {max(w, w0) - 44:g} {h - 48:g}"', svg, count=1)


def finish(ws, only_q=None):
    """Write the size of every device under its name and store the drawing with the hash of its netlist."""
    for p, q, f in records():
        if only_q and q != only_q:
            continue
        pins, devs, sha = circuit(f)
        d = Path(ws) / f"{p}-{q}"
        assert (d / "reference.sp").read_text() == reference(p, q, pins, devs), f"{d.name}: drawn for another netlist"
        assert (d / "grade.txt").read_text().strip() == "1", f"{d.name}: the drawing is not the record circuit"
        s, svg = sheet(q, devs), (d / "answer.svg").read_text()
        for x in devs:
            m = re.search(LABEL.format(re.escape(x.name.lower())), svg, re.S)
            assert m, f"{d.name}: no label of {x.name}"
            lx, ly, anchor = float(m[2]), float(m[3]) - 8, m[4]
            sx, sy = lx, ly + 17
            if x.name in s.flat:                       # lying part: name above, size below
                cx, cy = s.flat[x.name]
                lx, ly, sx, sy, anchor = cx, cy - 15, cx, cy + 23, "middle"
            if x.name in s.lbl:
                lx, ly, anchor = s.lbl[x.name]
                sx, sy = lx, ly + 17
            name = f'{m[1]} x="{lx:g}" y="{ly:g}" text-anchor="{anchor}"{m[5]}'
            svg = svg[: m.start()] + name + SIZE.format(x.name, sx, sy, anchor, x.size) + svg[m.end():]
        svg = svg.replace("<svg ", f'<svg data-netlist="{sha}" ', 1).replace(">DUT</title>", f">{q} record circuit, {p}</title>", 1)
        x0 = float(re.search(r'viewBox="(\S+)', svg)[1])
        ends = [float(x) + 6.8 * len(t) for x, t in re.findall(r'<text data-size-of="[^"]*" x="([^"]*)" y="[^"]*" text-anchor="start"[^>]*>([^<]*)<', svg)]
        svg = trim(svg, max(ends, default=0) + 30 - x0)
        out = OUT / p / f"{q}.svg"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(svg)
        print(out.relative_to(ROOT))
    for name, (path, _) in BASELINES.items():
        if only_q and name != only_q:
            continue
        pins, devs, _sha = circuit(ROOT / path)
        d = Path(ws) / f"baseline-{name}"
        assert (d / "reference.sp").read_text() == reference("baseline", name, pins, devs), f"{d.name}: drawn for another netlist"
        assert (d / "grade.txt").read_text().strip() == "1", f"{d.name}: the drawing is not the baseline"
        (ROOT / "site/canvas" / name / "cell-DUT.svg").write_text(trim((d / "answer.svg").read_text()))
        print(f"site/canvas/{name}/cell-DUT.svg")


def check():
    """Every record has a drawing made from its current netlist, showing each device once with its size."""
    want = set()
    for p, q, f in records():
        _, devs, sha = circuit(f)
        out = OUT / p / f"{q}.svg"
        want.add(out)
        assert out.is_file(), f"{p}/{q}: the record has no drawing"
        svg = out.read_text()
        assert f'data-netlist="{sha}"' in svg, f"{p}/{q}: the drawing is of an older netlist"
        shown = re.findall(r'<text data-size-of="([^"]+)"[^>]*>([^<]+)</text>', svg)
        assert sorted(shown) == sorted((x.name, x.size) for x in devs), f"{p}/{q}: sizes differ from the netlist"
    assert set(OUT.glob("*/*.svg")) == want, "a drawing without a record"
    return len(want)


if __name__ == "__main__":
    if sys.argv[1:] == ["check"]:
        print(f"{check()} record drawings match their netlists")
    elif len(sys.argv) in (3, 4) and sys.argv[1] in ("actions", "finish"):
        if sys.argv[1] == "finish" and len(sys.argv) == 4:
            finish(sys.argv[2], sys.argv[3])
        else:
            {"actions": actions, "finish": finish}[sys.argv[1]](sys.argv[2])
    else:
        sys.exit(__doc__)
