"""Small waveform measurements shared by the scorers."""

from __future__ import annotations

import numpy as np

trapz = getattr(np, "trapezoid", None) or getattr(np, "trapz")


def at(t, v, t0):
    return float(np.interp(t0, t, v))


def crossings(t, v, level, rising=True, t_from=None, t_to=None):
    """Interpolated times where v crosses level (rising or falling) inside [t_from, t_to]."""
    s = v - level
    if rising:
        i = np.where((s[:-1] < 0) & (s[1:] >= 0))[0]
    else:
        i = np.where((s[:-1] > 0) & (s[1:] <= 0))[0]
    tc = t[i] - s[i] * (t[i + 1] - t[i]) / (s[i + 1] - s[i])
    if t_from is not None:
        tc = tc[tc >= t_from]
    if t_to is not None:
        tc = tc[tc <= t_to]
    return tc


def integral(t, y, t0, t1):
    """Trapezoid integral of y over [t0, t1], with interpolated end points."""
    m = (t > t0) & (t < t1)
    tt = np.concatenate([[t0], t[m], [t1]])
    yy = np.concatenate([[np.interp(t0, t, y)], y[m], [np.interp(t1, t, y)]])
    return float(trapz(yy, tt))


def first_cross_after(t, v, level, t0, rising=True):
    c = crossings(t, v, level, rising, t_from=t0)
    return float(c[0]) if len(c) else float("nan")
