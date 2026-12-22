#!/usr/bin/env python3
"""Drawings of the record circuits, with the size of every device: site/canvas/records/<pdk>/<Q>.svg.

    python3 record_drawing.py actions <workspace>   # <workspace>/<pdk>-<Q>/{actions.json, reference.sp}
    ... draw and grade every folder with Analog Canvas:
        canvas apply actions.json                   # answer.icproj.json, answer.svg
        node grade.mjs answer.icproj.json reference.sp grade | tail -1 > grade.txt    # 1 = same circuit
    python3 record_drawing.py finish <workspace>    # writes the size under every device name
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
    def __init__(s, line):
        t = line.split(); par = {k.lower(): v for k, v in (x.split("=") for x in t if "=" in x)}; pos = [x for x in t if "=" not in x]
        s.name = pos[0] if pos[0][0] == "L" else pos[0][1:]; s.par = par
        if pos[0][0] == "L": s.kind, s.nodes, s.size, s.value = "ind", pos[1:3], f"{g3(num(pos[3]) * 1e9)} nH", pos[3]; return
        s.model, s.nodes = pos[-1], pos[1:-1]; low = s.model.lower(); u = 1 if "sky130" in low else 1e6
        w = num(par.get("w") or par.get("r_width") or par.get("c_width")) * u; l = num(par.get("l") or par.get("r_length") or par.get("c_length")) * u; m = int(float(par.get("m", 1)))
        mul = f" ×{m}" if m > 1 else ""
        if "fet" in low or "mos" in low and "cap_" not in low:
            s.kind = "nmos" if ("nfet" in low or "nmos" in low) else "pmos"; s.size = f"{g3(w)}/{g3(l)}{mul}"; s.w, s.l, s.m = w, l, m
        elif "res" in low or low.startswith(("rhigh", "rppd", "rsil", "ppoly", "npoly")): s.kind = "res"; s.size = f"{g3(w)}/{g3(l)}{mul}"; s.value = f"{l/w*2:.4g}k"
        else: s.kind = "cap"; s.size = f"{g3(w)}×{g3(l)}{mul}"; s.value = f"{w*l*m*2:.5g}f"
    def ref(s):
        n = ["VDD" if x == "vdd" else x for x in s.nodes]
        if s.kind in ("nmos", "pmos"): return f"X{s.name} {' '.join(n)} {'nch' if s.kind=='nmos' else 'pch'} l={s.l:.4g}u w={s.w:.4g}u nf=1 m=1"
        return f"{s.name if s.name[0] in 'RCL' else 'C'+s.name} {n[0]} {n[1]} {s.value}"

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

def q2(s):
    s.port("IB", "input", 0, 150, rot=90)
    for i, (x, r) in {"INP": (200, False), "INN": (440, True)}.items(): s.port(i, "input", x, 210, right=r, pid=i.lower() + "1"); s.port(i, "input", x, 290, right=r, pid=i.lower() + "2")
    s.port("OUT", "output", 480, 250, right=True)
    s.dev("MB", 10, 230, True); s.dev("MN3", 90, 230); s.dev("MPD", 110, 140, True); s.dev("MPT", 310, 140); s.dev("MP1", 220, 210); s.dev("MP2", 420, 210, True); s.dev("MN1", 220, 290); s.dev("MN2", 420, 290, True); s.dev("MNT", 310, 370)
    s.rail(80, 340, 100); s.w(("MPD", "S"), (100, 100)); s.w(("MPT", "S"), (320, 100))
    s.w(("MB", "G"), ("MN3", "G")); s.w(("MB", "D"), ("MN3", "G"), (0, 190), (50, 190), (50, 230)); s.w(("IB", "P"), ("MB", "D")); s.w(("MPD", "G"), ("MPT", "G")); s.w(("MPD", "D"), ("MPT", "G"), (100, 180), (150, 180), (150, 140)); s.w(("MN3", "D"), ("MPD", "D")); s.gnd(0, 250); s.gnd(100, 250)
    s.w(("MP1", "S"), ("MPT", "D"), (230, 170), (320, 170)); s.w(("MP2", "S"), ("MPT", "D"), (410, 170), (320, 170)); s.w(("MP1", "D"), ("MN1", "D")); s.w(("MP2", "D"), ("MN2", "D"))
    s.w(("MN1", "S"), ("MNT", "D"), (230, 330), (320, 330)); s.w(("MN2", "S"), ("MNT", "D"), (410, 330), (320, 330)); s.w(("MNT", "G"), ("MN1", "D"), (140, 370), (140, 250), (230, 250)); s.gnd(320, 390); s.w(("OUT", "P"), ("MP2", "D"), (410, 250))

def q2c(s):
    s.port("IB", "input", 10, 150, rot=90)
    for i, (x, r) in {"INP": (200, False), "INN": (440, True)}.items(): s.port(i, "input", x, 210, right=r, pid=i.lower() + "1"); s.port(i, "input", x, 440, right=r, pid=i.lower() + "2")
    s.port("OUT", "output", 480, 320, right=True)
    s.dev("MB", 20, 230, True); s.dev("MN3", 100, 230); s.dev("MPD", 120, 140, True); s.dev("MPT", 310, 140); s.dev("MP1", 220, 210); s.dev("MP2", 420, 210, True); s.dev("MCP1", 240, 280, True); s.dev("MCP2", 400, 280)
    s.dev("MCN1", 240, 370, True); s.dev("MCN2", 400, 370); s.dev("MN1", 220, 440); s.dev("MN2", 420, 440, True); s.dev("MNT", 310, 520)
    s.rail(90, 340, 100); s.w(("MPD", "S"), (110, 100)); s.w(("MPT", "S"), (320, 100))
    s.w(("MB", "G"), ("MN3", "G")); s.w(("MB", "D"), ("MN3", "G"), (10, 190), (60, 190), (60, 230)); s.w(("IB", "P"), ("MB", "D")); s.w(("MPD", "G"), ("MPT", "G")); s.w(("MPD", "D"), ("MPT", "G"), (110, 180), (160, 180), (160, 140)); s.w(("MN3", "D"), ("MPD", "D")); s.gnd(10, 250); s.gnd(110, 250)
    s.w(("MP1", "S"), ("MPT", "D"), (230, 170), (320, 170)); s.w(("MP2", "S"), ("MPT", "D"), (410, 170), (320, 170))
    for i in "12": s.w((f"MP{i}", "D"), (f"MCP{i}", "S")); s.w((f"MCP{i}", "D"), (f"MCN{i}", "D")); s.w((f"MCN{i}", "S"), (f"MN{i}", "D"))
    s.w(("MCP1", "G"), ("MCP2", "G")); s.w(("MCN1", "G"), ("MCN2", "G")); s.lab("MCP1", "G", "vbp", 320, 270); s.lab("MCN1", "G", "vbn", 320, 360)
    s.w(("MN1", "S"), ("MNT", "D"), (230, 480), (320, 480)); s.w(("MN2", "S"), ("MNT", "D"), (410, 480), (320, 480)); s.w(("MNT", "G"), ("MCN1", "D"), (140, 520), (140, 320), (230, 320)); s.gnd(320, 540); s.w(("OUT", "P"), ("MCP2", "D"), (410, 320))
    ys = [140, 200, 270, 330, 400, 460]
    for n, y in zip(("RA1", "RA2", "RB1", "RB2", "RC1", "RC2"), ys): s.dev(n, 600, y)
    s.vdd(600, 120)
    for a, b in zip(("RA1", "RA2", "RB1", "RB2", "RC1"), ("RA2", "RB1", "RB2", "RC1", "RC2")): s.w((a, "2"), (b, "1"))
    s.gnd(600, 480); s.w(("RA2", "2"), (560, 230), (600, 230)); s.lab("RA2", "2", "vbn", 560, 230); s.w(("RB2", "2"), (560, 360), (600, 360)); s.lab("RB2", "2", "vbp", 560, 360)

def q5(s):
    s.port("REF", "input", 50, 250, pid="ref1"); s.port("REF", "input", 270, 210, pid="ref2"); s.port("OSC", "input", 110, 200, rot=90); s.port("IB", "input", 220, 220, rot=270); s.port("OUT", "output", 490, 360, right=True)
    s.dev("MS", 100, 250); s.dev("CS", 170, 330); s.dev("MB", 230, 140, True); s.dev("MT", 320, 140); s.dev("MG", 320, 210); s.dev("M1", 250, 300); s.dev("M2", 410, 300, True); s.dev("M3", 270, 410, True); s.dev("M4", 390, 410)
    s.rail(200, 350, 100); s.w(("MB", "S"), (220, 100)); s.w(("MT", "S"), (330, 100)); s.w(("MB", "G"), ("MT", "G")); s.w(("MB", "D"), ("MT", "G"), (220, 180), (270, 180), (270, 140)); s.w(("IB", "P"), ("MB", "D")); s.w(("MT", "D"), ("MG", "S")); s.w(I("ref2", "P"), ("MG", "G")); s.w(I("ref1", "P"), ("MS", "G")); s.w(("OSC", "P"), ("MS", "D"))
    s.w(("M1", "S"), ("MG", "D"), (260, 260), (330, 260)); s.w(("M2", "S"), ("MG", "D"), (400, 260), (330, 260)); s.w(("MS", "S"), ("CS", "1"), (110, 300), (170, 300)); s.w(("CS", "1"), ("M1", "G"), (170, 300)); s.gnd(170, 350)
    s.w(("M1", "D"), ("M3", "D")); s.w(("M2", "D"), ("M4", "D")); s.w(("M2", "G"), ("M2", "D"), (440, 300), (440, 340), (400, 340)); s.w(("M3", "G"), ("M4", "G")); s.w(("M3", "G"), ("M3", "D"), (300, 410), (300, 370), (260, 370)); s.gnd(260, 430); s.gnd(400, 430); s.w(("OUT", "P"), ("M4", "D"), (400, 360))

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

def q1r(s):
    s.port("IB", "input", 230, 150, rot=90); s.port("INP", "input", 90, 220); s.port("INN", "input", 370, 220, right=True); s.port("OUT", "output", 920, 250, right=True)
    s.dev("M1", 130, 220); s.dev("M2", 330, 220, True); s.dev("M3", 150, 350, True); s.dev("M4", 310, 350); s.dev("R1", 180, 300, rot=90); s.dev("R2", 280, 300, rot=90)
    s.w(("INP", "P"), ("M1", "G")); s.w(("INN", "P"), ("M2", "G")); s.w(("M1", "S"), ("IB", "P"), (140, 170), (230, 170)); s.w(("M2", "S"), ("IB", "P"), (320, 170), (230, 170)); s.w(("M1", "D"), ("M3", "D")); s.w(("M2", "D"), ("M4", "D"))
    s.w(("R1", "2"), ("M3", "D"), (140, 300)); s.w(("R2", "1"), ("M4", "D"), (320, 300)); s.w(("R1", "1"), ("R2", "2")); s.w(("M3", "G"), ("M4", "G")); s.w(("M3", "G"), ("R1", "1"), (230, 350), (230, 300)); s.gnd(140, 370); s.gnd(320, 370)
    s.w(("M3", "D"), (100, 270), (140, 270)); s.lab("M3", "D", "a1", 100, 270); s.w(("M4", "D"), (360, 270), (320, 270)); s.lab("M4", "D", "b1", 360, 270)
    s.dev("M7", 490, 160, True); s.dev("M8", 650, 160); s.dev("R3", 520, 210, rot=90); s.dev("R4", 620, 210, rot=90); s.dev("M5", 470, 340); s.dev("M6", 670, 340, True)
    s.w(("M7", "D"), ("M5", "D")); s.w(("M8", "D"), ("M6", "D")); s.w(("R3", "2"), ("M7", "D"), (480, 210)); s.w(("R4", "1"), ("M8", "D"), (660, 210)); s.w(("R3", "1"), ("R4", "2")); s.w(("M7", "G"), ("M8", "G")); s.w(("M7", "G"), ("R3", "1"), (570, 160), (570, 210)); s.gnd(480, 360); s.gnd(660, 360)
    s.w(("M5", "G"), (420, 340)); s.lab("M5", "G", "a1", 420, 340); s.w(("M6", "G"), (720, 340)); s.lab("M6", "G", "b1", 720, 340)
    s.dev("M9", 850, 160); s.dev("M10", 850, 340); s.rail(460, 880, 120); s.w(("M7", "S"), (480, 120)); s.w(("M8", "S"), (660, 120)); s.w(("M9", "S"), (860, 120))
    s.w(("M9", "G"), ("M8", "D"), (790, 160), (790, 250), (660, 250)); s.w(("M9", "D"), ("M10", "D")); s.w(("OUT", "P"), ("M9", "D"), (860, 250)); s.gnd(860, 360); s.w(("M10", "G"), (800, 340)); s.lab("M10", "G", "a1", 800, 340)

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

def layout(q, names):
    if q == "Q1":
        return q1r if "R1" in names else q1x
    if q == "Q2":
        return q2c if "MCP1" in names else q2
    return {"Q3": q3, "Q5": q5, "Q6": q6, "Q7": q6}[q]


def records():
    return [(p, f.stem, f) for p in PDKS for f in sorted((RECORDS / p).glob("*.sp"))]


def circuit(f):
    """(subckt pins, devices, hash of the circuit) of a record netlist."""
    lines = [" ".join(l.split()) for l in f.read_text().splitlines() if l.strip() and l.lstrip()[0] not in "*"]
    pins = next(l for l in lines if l.lower().startswith(".subckt")).split()[2:]
    return pins, [Dev(l) for l in lines if l[0] in "XL"], hashlib.sha256("\n".join(lines).encode()).hexdigest()[:16]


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


LABEL = r'(<text data-object-id="instance-label-i-{}"[^>]*?) x="([^"]*)" y="([^"]*)" text-anchor="([^"]*)" transform="[^"]*"([^>]*>.*?</text>)'
SIZE = '<text data-size-of="{}" x="{:g}" y="{:g}" text-anchor="{}" font-size="12.5" fill="#215CAF" style="font-style:normal;font-weight:600">{}</text>'


def finish(ws):
    """Write the size of every device under its name and store the drawing with the hash of its netlist."""
    for p, q, f in records():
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
        x0, y0, w, h = (float(v) for v in re.search(r'viewBox="([^"]*)"', svg)[1].split())
        svg = re.sub(r'viewBox="[^"]*"', f'viewBox="{x0 + 22:g} {y0 + 24:g} {w - 44:g} {h - 48:g}"', svg, count=1)   # narrower margin
        out = OUT / p / f"{q}.svg"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(svg)
        print(out.relative_to(ROOT))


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
    elif len(sys.argv) == 3 and sys.argv[1] in ("actions", "finish"):
        {"actions": actions, "finish": finish}[sys.argv[1]](sys.argv[2])
    else:
        sys.exit(__doc__)
