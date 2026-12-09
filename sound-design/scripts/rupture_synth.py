#!/usr/bin/env python3
"""
rupture_synth.py -- Paraspace rupture sound, fully procedural (no samples, no downloads).

CANON THIS FOLLOWS
  Worldbuilding doc, PARASPACE > Paraspace Interactions:
    "a single crash of thunder simultaneous with a brief, warbling, tearing note";
    the volume of the breach scales with the size of the hull warping -- big ships
    (Michael, Abaddon) give bone-shaking booms, small vessels a thud.
  Edit doc, Signature sounds: thunder-crack + short pitch-bent tearing layer + a sub boom
    scaled with the ship + a crackle of cooling sparks under the tail.

LAYERS (one job each)
  thunder  line-source shock model: many N-waves arriving over a window that grows with the hull
  snap     broadband leading-edge crack
  rumble   band-decayed noise bed: crash body on top (highs die first), rolling rumble below
  sub      mono sine drop, saturated so its harmonics survive small speakers
  punch    short mid-bass knock (the "thud" of a small hull)
  tear     pitch-bent, warbling inharmonic tone + decelerating rip clicks + shredded noise
  sparks   sparse cooling ticks under the tail, lower and longer for bigger hulls

ONE CONTROL
  --size 0.0 (fighter) .. 0.5 (escort / line ship) .. 1.0 (Michael). Everything else is
  interpolated from three anchor columns in ANCHORS, so any hull class is one render away.

FILES
  48 kHz / 24-bit stereo WAV. The hit is on sample 0: drop the clip start on the cut frame.
  Levels are RELATIVE across sizes (shared gain staging); see LEVEL_DB in ANCHORS.

USAGE
  python3 rupture_synth.py --preset all --out out
  python3 rupture_synth.py --size 0.91 --name rupture_radiance --out out   # see SIZE_GUIDE
  python3 rupture_synth.py --preset all --stems --out out      # also write per-layer stems

Requires: Python 3.10+, numpy, scipy. Deterministic for a given --size and --seed.
"""
import argparse
import json
import os
import wave

import numpy as np
from scipy import signal
from scipy.ndimage import minimum_filter1d, uniform_filter1d

SR = 48000
VERSION = "v1"

# ----------------------------------------------------------------------------------------
# Artistic controls. Three anchor columns: size 0.0 / 0.5 / 1.0.
# kind: "log" = interpolate geometrically (times, frequencies, counts); "lin" = linearly (dB).
# ----------------------------------------------------------------------------------------
ANCHORS = {
    # name            (small,   mid,    large,  kind)
    "length":         (1.8,     5.5,    12.0,   "log"),   # file length, s
    "LEVEL_DB":       (-11.0,   -6.5,   0.0,    "lin"),   # relative output level across sizes
    "bus_rms_db":     (-18.0,   -13.5,  -11.5,  "lin"),   # level pushed into the saturator (RMS, first 300 ms)

    # thunder: line source of shock fronts; the window and count grow with the hull
    "th_nsrc":        (10,      260,    2000,   "log"),
    "th_sigma":       (0.55,    0.75,   0.80,   "lin"),   # unevenness of the fronts (crackle)
    "th_spread":      (0.028,   1.05,   4.6,    "log"),   # s over which fronts arrive
    "th_gamma":       (1.4,     2.3,    2.7,    "lin"),   # >1 packs arrivals toward the hit
    "th_tref":        (0.02,    0.20,   0.42,   "log"),   # distance-attenuation knee, s
    "th_alpha":       (1.0,     1.30,   1.50,   "lin"),
    "th_nw_near":     (0.0050,  0.0045, 0.0050, "log"),   # N-wave length at the hit, s
    "th_nw_far":      (0.0075,  0.0130, 0.0200, "log"),   # N-wave length late in the tail, s
    "th_bright":      (0.06,    0.40,   0.60,   "lin"),   # shock-front crackle on the first fronts
    "th_lp_near":     (2400,    8000,   13000,  "log"),   # brightness of the first fronts, Hz
    "th_lp_far":      (900,     380,    150,    "log"),   # brightness of the last fronts, Hz
    "th_ncl":         (0,       3,      6,      "lin"),   # arrival clusters ("roll")
    "th_cluster":     (0.0,     0.22,   0.26,   "lin"),   # share of fronts pulled into clusters

    # snap: leading-edge crack
    "sn_tau":         (0.0030,  0.0075, 0.0130, "log"),
    "sn_hp":          (1100,    1500,   1700,   "log"),

    # bed: the body of the crash (upper bands, gone quickly) and the rumble (lowest bands, long)
    "rb_flo":         (70,      40,     30,     "log"),
    "rb_fhi":         (1400,    4500,   6000,   "log"),   # top of the crash body
    "rb_tau":         (0.055,   0.60,   1.55,   "log"),   # decay constant of the lowest band, s
    "rb_roll_hz":     (9.0,     4.5,    2.4,    "log"),

    # sub boom (mono)
    "sb_f0":          (132,     84,     60,     "log"),   # start pitch, Hz
    "sb_f1":          (74,      41,     26,     "log"),   # resting pitch, Hz
    "sb_tpitch":      (0.030,   0.075,  0.160,  "log"),
    "sb_tau":         (0.085,   0.36,   0.90,   "log"),
    "sb_drive":       (1.4,     2.2,    3.0,    "lin"),
    "sb_flut_hz":     (14.0,    10.0,   7.5,    "log"),   # tail shake rate
    "sb_flut_depth":  (0.0,     0.18,   0.42,   "lin"),   # tail shake depth
    "sb_bloom":       (0.0,     0.35,   0.75,   "lin"),   # second, slower pressure swell
    "sb_bloom_t":     (0.05,    0.13,   0.26,   "log"),

    # punch: mid-bass knock
    "pn_f0":          (260,     210,    180,    "log"),
    "pn_f1":          (98,      72,     55,     "log"),
    "pn_tpitch":      (0.014,   0.022,  0.034,  "log"),
    "pn_tau":         (0.045,   0.075,  0.120,  "log"),
    "pn_drive":       (4.5,     2.5,    2.0,    "lin"),

    # tear: the brief, warbling, tearing note
    "tr_dur":         (0.24,    0.44,   0.72,   "log"),   # "brief" at every size
    "tr_f0":          (1700,    920,    520,    "log"),   # start pitch of the note, Hz
    "tr_bend":        (1.0,     1.25,   1.5,    "lin"),   # octaves it falls
    "tr_wr0":         (36,      27,     19,     "log"),   # warble rate at the hit, Hz
    "tr_wr1":         (21,      14,     8.5,    "log"),   # warble rate at the end, Hz
    "tr_wdepth":      (2.0,     2.3,    2.6,    "lin"),   # warble depth, semitones
    "tr_c0":          (300,     230,    170,    "log"),   # rip clicks/s at the hit
    "tr_c1":          (60,      36,     22,     "log"),   # rip clicks/s at the end
    "tr_formant":     (3600,    2300,   1500,   "log"),   # rip click resonance, Hz
    "tr_hp":          (500,     280,    150,    "log"),
    "tr_drive":       (2.0,     2.6,    3.2,    "lin"),

    # sparks: cooling crackle under the tail
    "sp_count":       (16,      90,     320,    "log"),
    "sp_t0":          (0.05,    0.08,   0.12,   "log"),
    "sp_dur":         (0.55,    2.4,    6.5,    "log"),
    "sp_fhi":         (10500,   8500,   7000,   "log"),
    "sp_flo":         (4200,    2600,   1500,   "log"),
    "sp_big":         (0.0,     0.10,   0.22,   "lin"),   # share of large, low "pops"

    # layer gains. RMS over the first 300 ms, dB (peak dB for snap and sparks). Relative only:
    # the bus sets the absolute level.
    "g_thunder":      (-14.5,   -13.0,  -12.0,  "lin"),
    "g_snap":         (-24.0,   -9.0,   -5.0,   "lin"),
    "g_rumble":       (-21.0,   -14.5,  -13.0,  "lin"),
    "g_sub":          (-15.0,   -13.0,  -12.5,  "lin"),
    "g_punch":        (-13.0,   -17.0,  -20.0,  "lin"),
    "g_tear_tone":    (-27.0,   -17.0,  -16.0,  "lin"),
    "g_tear_rip":     (-31.0,   -19.0,  -18.0,  "lin"),
    "g_sparks":       (-26.0,   -19.0,  -16.0,  "lin"),
}

PRESETS = {
    # name                       size   what it stands for
    "rupture_S_fighter":        (0.0,   "fighter-scale hull: a thud"),
    "rupture_M_escort":         (0.5,   "Crusader-class escort scale: crack and boom"),
    "rupture_L_michael":        (1.0,   "Michael-class (Headstone Engine): bone-shaking boom"),
}


# Proposed --size for other canon classes, from log hull length with Crusader = 0.5 and
# Michael = 1.0 (class length ranges from the worldbuilding doc; the mapping itself is a proposal):
#   Steeple 0.67 | Cathedral 0.80 | Radiance 0.91
SIZE_GUIDE = {"fighter": 0.0, "crusader": 0.5, "steeple": 0.67, "cathedral": 0.80,
              "radiance": 0.91, "michael": 1.0}


def params(size):
    xs = [0.0, 0.5, 1.0]
    p = {"size": float(size)}
    for k, (a, b, c, kind) in ANCHORS.items():
        if kind == "log":
            p[k] = float(np.exp(np.interp(size, xs, np.log([a, b, c]))))
        else:
            p[k] = float(np.interp(size, xs, [a, b, c]))
    for k in ("th_nsrc", "sp_count"):
        p[k] = int(round(p[k]))
    p["th_ncl"] = int(round(p["th_ncl"]))
    return p


# ----------------------------------------------------------------------------------------
# helpers
# ----------------------------------------------------------------------------------------
def db(x):
    return 10.0 ** (x / 20.0)


def sos(kind, fc, order=2):
    return signal.butter(order, fc, kind, fs=SR, output="sos")


def geo(a, b, x):
    return a * (b / a) ** x


def pan_gains(pan):
    """pan in [-1, 1] -> constant-power (L, R). Amplitude panning only, so mono sums cleanly."""
    ang = (np.asarray(pan) + 1.0) * np.pi / 4.0
    return np.cos(ang), np.sin(ang)


def norm_peak(x):
    pk = np.max(np.abs(x))
    return x / pk if pk > 0 else x


def norm_rms(x, win=0.3):
    """Scale so the RMS over the first `win` seconds is 1 (all channels together)."""
    m = min(x.shape[-1], int(win * SR))
    r = np.sqrt(np.mean(x[..., :m] ** 2))
    return x / r if r > 0 else x


def nwave(T):
    """One shock front: instant rise, linear fall through zero, instant return. Zero mean."""
    n = max(4, int(round(T * SR)))
    k = np.linspace(1.0, -1.0, n)
    return k / np.sqrt(n / 3.0)          # unit energy


# ----------------------------------------------------------------------------------------
# layers. Each returns float64 stereo (2, n) or mono (n,)
# ----------------------------------------------------------------------------------------
def layer_thunder(rng, n, P):
    nsrc, spread = P["th_nsrc"], P["th_spread"]
    t = spread * rng.random(nsrc) ** P["th_gamma"]
    if P["th_ncl"] > 0 and P["th_cluster"] > 0:
        centres = spread * (0.10 + 0.90 * rng.random(P["th_ncl"])) ** 1.7
        pick = rng.random(nsrc) < P["th_cluster"]
        which = rng.integers(0, P["th_ncl"], nsrc)
        tc = np.abs(centres[which] + rng.normal(0.0, 0.03 * spread, nsrc))
        t = np.where(pick, tc, t)
    t = np.clip(t, 0.0, spread)
    dist = t / spread
    raw = np.minimum(rng.lognormal(0.0, P["th_sigma"], nsrc), 3.0)   # uneven, but capped
    amp = raw * (1.0 + t / P["th_tref"]) ** (-P["th_alpha"])
    sign = rng.choice([-1.0, 1.0], nsrc)
    pan = rng.uniform(-1.0, 1.0, nsrc) * (0.40 + 0.60 * dist)   # widens into the tail

    # the primary strike: on sample 0, centred, the loudest thing in the layer
    t = np.concatenate([[0.0, 0.0011, 0.0027], t])
    dist = np.concatenate([[0.0, 0.0, 0.0], dist])
    amp = np.concatenate([np.array([4.5, 3.0, 2.4]), amp])       # 1.5x the loudest possible front
    sign = np.concatenate([[1.0, -1.0, 1.0], sign])
    pan = np.concatenate([[0.0, -0.12, 0.12], pan])

    K = 9
    edges = np.linspace(0.0, 1.0, K + 1) ** 1.6       # finer classes near the hit
    out = np.zeros((2, n))
    for k in range(K):
        hi = dist <= edges[k + 1] if k == K - 1 else dist < edges[k + 1]
        sel = (dist >= edges[k]) & hi
        if not sel.any():
            continue
        frac = 0.5 * (edges[k] + edges[k + 1])
        T = geo(P["th_nw_near"], P["th_nw_far"], frac)
        fc = geo(P["th_lp_near"], P["th_lp_far"], frac)
        idx = np.minimum((t[sel] * SR).astype(int), n - 1)
        gl, gr = pan_gains(pan[sel])
        imp = np.zeros((2, n))
        np.add.at(imp[0], idx, amp[sel] * sign[sel] * gl)
        np.add.at(imp[1], idx, amp[sel] * sign[sel] * gr)
        y = signal.fftconvolve(imp, nwave(T)[None, :], mode="full", axes=1)[:, :n]
        y += P["th_bright"] * (1.0 - frac) ** 2 * imp       # the fronts themselves: crackle
        if fc < 0.45 * SR:
            y = signal.sosfilt(sos("low", fc, 2), y, axis=1)
        out += y
    return out


def layer_snap(rng, n, P):
    m = min(n, int(0.25 * SR))
    t = np.arange(m) / SR
    out = np.zeros((2, n))
    env = np.exp(-t / P["sn_tau"])
    common = rng.standard_normal(m)
    for ch in range(2):
        x = 0.8 * common + 0.6 * rng.standard_normal(m)
        x = signal.sosfilt(sos("high", P["sn_hp"], 2), x)
        out[ch, :m] = x * env
    out[:, 0] += 1.5                                    # the click itself, on sample 0
    return out


def layer_rumble(rng, n, P):
    t = np.arange(n) / SR
    out = np.zeros((2, n))
    nb = max(5, int(round(2 * np.log2(P["rb_fhi"] / P["rb_flo"]))))      # half-octave bands
    fcs = np.geomspace(P["rb_flo"], P["rb_fhi"], nb)
    width = (fcs[1] / fcs[0]) ** 0.5
    common = rng.standard_normal(n)
    sides = (rng.standard_normal(n), rng.standard_normal(n))

    def wander(hz, depth):
        m = signal.sosfilt(sos("low", hz, 2), rng.standard_normal(n))
        return np.exp(depth * m / (np.std(m) + 1e-12))

    roll = wander(P["rb_roll_hz"], 0.45)            # slow roll of the low end
    crackle = wander(28.0, 0.60)                    # fast, uneven breakup of the crash body
    for fc in fcs:
        bp = signal.butter(2, [fc / width, min(fc * width, 0.45 * SR)], "band", fs=SR, output="sos")
        tau = P["rb_tau"] * (fc / fcs[0]) ** (-0.42)                # highs die first
        hi = float(np.clip(np.log2(fc / 150.0) / 1.5, 0.0, 1.0))    # 0 = rumble band, 1 = crash band
        mod = roll ** (1.0 - hi) * crackle ** hi
        env = np.exp(-t / tau) * (1.0 - np.exp(-t / 0.003)) * mod
        wide = float(np.clip(np.log2(fc / 110.0) / 1.5, 0.0, 1.0))  # mono below ~110 Hz
        for ch in range(2):
            src = np.sqrt(1.0 - 0.7 * wide) * common + np.sqrt(0.7 * wide) * sides[ch]
            out[ch] += signal.sosfilt(bp, src) * env * (fc / fcs[0]) ** (-0.30)
    return out


def layer_sub(n, P):
    t = np.arange(n) / SR
    f = P["sb_f1"] + (P["sb_f0"] - P["sb_f1"]) * np.exp(-t / P["sb_tpitch"])
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / P["sb_tau"]) * (1 - np.exp(-t / 0.0015))
    if P["sb_flut_depth"] > 0:
        shake = 0.5 - 0.5 * np.cos(2 * np.pi * P["sb_flut_hz"] * t)
        x *= 1.0 - P["sb_flut_depth"] * shake * (1 - np.exp(-t / 0.12))
    if P["sb_bloom"] > 0:
        tb = P["sb_bloom_t"]
        eb = (t / tb) * np.exp(1.0 - t / tb)            # swells to 1 at tb, then falls away
        fb = P["sb_f1"] * (1.0 + 0.22 * np.exp(-t / (2 * tb)))
        x += P["sb_bloom"] * np.sin(2 * np.pi * np.cumsum(fb) / SR + 0.7) * eb
    d = P["sb_drive"]
    return np.tanh(d * x) / np.tanh(d)


def layer_punch(n, P):
    t = np.arange(n) / SR
    f = P["pn_f1"] + (P["pn_f0"] - P["pn_f1"]) * np.exp(-t / P["pn_tpitch"])
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / P["pn_tau"]) * (1 - np.exp(-t / 0.0008))
    return np.tanh(P["pn_drive"] * x) / np.tanh(P["pn_drive"])


def layer_tear(rng, n, P):
    """Returns (tone, rip), both stereo (2, n)."""
    D = P["tr_dur"]
    m = min(n, int(D * SR))
    t = np.arange(m) / SR
    u = t / D

    # warble: a slowing wobble, not a clean LFO
    rate = P["tr_wr0"] * (P["tr_wr1"] / P["tr_wr0"]) ** u
    phw = 2 * np.pi * np.cumsum(rate) / SR
    wn = signal.sosfilt(sos("low", 45, 2), rng.standard_normal(m))
    wn /= np.std(wn) + 1e-12
    w = 0.8 * np.sin(phw) + 0.35 * wn
    semis = -12.0 * P["tr_bend"] * u ** 0.6 + P["tr_wdepth"] * (0.5 + 0.5 * u) * w
    f = P["tr_f0"] * 2.0 ** (semis / 12.0)

    taper = np.clip((1.0 - u) / 0.18, 0.0, 1.0) ** 1.5          # closes over the last 18 %
    env = (1 - np.exp(-t / 0.0012)) * (1 - 0.72 * u) * taper
    env *= 1.0 - 0.5 * (0.5 + 0.5 * np.sin(phw + 1.3))          # tremolo locked to the warble

    # tone: inharmonic partials (sheet-metal, not a synth lead), upper partials die sooner
    tone = np.zeros((2, n))
    ratios = [1.0, 1.483, 2.0, 2.741, 3.52, 4.37]
    amps = [1.0, 0.70, 0.55, 0.42, 0.30, 0.22]
    ph1 = None
    for i, (r, a) in enumerate(zip(ratios, amps)):
        fi = np.minimum(f * r * (1 + 0.004 * rng.standard_normal()), 0.45 * SR)
        ph = 2 * np.pi * np.cumsum(fi) / SR + rng.uniform(0, 2 * np.pi)
        if i == 0:
            ph1 = ph
        v = a * np.sin(ph + 0.8 * np.sin(ph)) * env * (1 - u) ** (0.45 * i)
        gl, gr = pan_gains(0.0 if i == 0 else 0.35 * (-1) ** i)
        tone[0, :m] += v * gl
        tone[1, :m] += v * gr

    # rip: decelerating clicks through a resonance, plus noise shredded by the clicks
    rip = np.zeros((2, n))
    gate = np.zeros(m)
    tt = 0.0
    while tt < D * 0.97:
        uu = tt / D
        crate = P["tr_c0"] * (P["tr_c1"] / P["tr_c0"]) ** (uu ** 0.8)
        i0 = int(tt * SR)
        fr = P["tr_formant"] * 2.0 ** (0.35 * rng.standard_normal()) * (1.0 - 0.35 * uu)
        tau = rng.uniform(0.0016, 0.0042) * (1.0 + 1.2 * uu)
        L = min(m - i0, int(6 * tau * SR))
        if L > 8:
            k = np.arange(L) / SR
            a = np.exp(rng.normal(0.0, 0.35)) * (1 - uu) ** 0.55
            c = a * np.exp(-k / tau) * np.sin(2 * np.pi * fr * k + rng.uniform(0, 2 * np.pi))
            gl, gr = pan_gains(rng.uniform(-0.55, 0.55))
            rip[0, i0:i0 + L] += c * gl
            rip[1, i0:i0 + L] += c * gr
            gate[i0:i0 + L] += a * np.exp(-k / (2.2 * tau))
        tt += (1.0 / crate) * float(np.clip(1.0 + 0.28 * rng.standard_normal(), 0.45, 1.8))
    chop = 0.5 + 0.5 * np.sign(np.sin(ph1))                       # pitched roughness
    for ch in range(2):
        nz = signal.sosfilt(
            signal.butter(2, [P["tr_formant"] * 0.45, min(P["tr_formant"] * 3.2, 0.45 * SR)],
                          "band", fs=SR, output="sos"),
            rng.standard_normal(m))
        rip[ch, :m] += 0.55 * nz * gate * (0.35 + 0.65 * chop)
        rip[ch, :m] *= taper

    d = P["tr_drive"]
    hp = sos("high", P["tr_hp"], 2)
    tone = signal.sosfilt(hp, np.tanh(d * norm_peak(tone)) / np.tanh(d), axis=1)
    rip = signal.sosfilt(hp, np.tanh(d * norm_peak(rip)) / np.tanh(d), axis=1)
    return tone, rip


def layer_sparks(rng, n, P):
    out = np.zeros((2, n))
    count = P["sp_count"]
    uu = rng.beta(1.5, 3.4, count)                     # quick rise, long thinning tail
    times = P["sp_t0"] + P["sp_dur"] * uu
    for u, tt in zip(uu, times):
        i0 = int(tt * SR)
        if i0 >= n - 16:
            continue
        big = rng.random() < P["sp_big"]
        if big:
            fr = rng.uniform(500, 1800)
            tau = rng.uniform(0.0012, 0.0036)
            a = np.exp(rng.normal(0.4, 0.5))
        else:
            fr = geo(P["sp_fhi"], P["sp_flo"], u) * 2.0 ** (0.45 * rng.standard_normal())  # cooling
            fr = min(fr, 0.42 * SR)
            tau = rng.uniform(0.00020, 0.0011) * (1 + 1.2 * u)
            a = np.exp(rng.normal(0.0, 0.7))
        a *= (1 - u) ** 1.4
        L = min(n - i0, max(16, int(7 * tau * SR)))
        k = np.arange(L) / SR
        body = 0.55 * np.sin(2 * np.pi * fr * k + rng.uniform(0, 2 * np.pi)) + 0.45 * rng.standard_normal(L)
        c = a * np.exp(-k / tau) * body
        gl, gr = pan_gains(rng.uniform(-0.9, 0.9))
        out[0, i0:i0 + L] += c * gl
        out[1, i0:i0 + L] += c * gr
    return out


# ----------------------------------------------------------------------------------------
# bus
# ----------------------------------------------------------------------------------------
def limiter(x, ceiling, look_ms=4.0):
    """Lookahead peak limiter. x is (2, n). Gain is linked across channels."""
    L = max(1, int(look_ms * 1e-3 * SR))
    pk = np.max(np.abs(x), axis=0)
    g = np.minimum(1.0, ceiling / np.maximum(pk, 1e-12))
    gm = minimum_filter1d(g, size=2 * L + 1, mode="nearest")     # covers n-L .. n+L
    gs = uniform_filter1d(gm, size=2 * L + 1, mode="nearest")    # smooth: always <= g[n]
    return x * np.minimum(gs, g)


def true_peak_db(x):
    up = signal.resample_poly(x, 4, 1, axis=-1)
    return 20 * np.log10(np.max(np.abs(up)) + 1e-12)


def render(size, seed=None, want_stems=False):
    P = params(size)
    seed = int(round(1000 + 7919 * size)) if seed is None else seed
    rng = np.random.default_rng(seed)
    n = int(P["length"] * SR)

    tone, rip = layer_tear(rng, n, P)
    sub2 = np.tile(layer_sub(n, P), (2, 1))
    punch2 = np.tile(layer_punch(n, P), (2, 1))
    layers = {
        "thunder":   (norm_rms(layer_thunder(rng, n, P)), P["g_thunder"]),
        "snap":      (norm_peak(layer_snap(rng, n, P)), P["g_snap"]),
        "rumble":    (norm_rms(layer_rumble(rng, n, P)), P["g_rumble"]),
        "sub":       (norm_rms(sub2), P["g_sub"]),
        "punch":     (norm_rms(punch2), P["g_punch"]),
        "tear_tone": (norm_rms(tone), P["g_tear_tone"]),
        "tear_rip":  (norm_rms(rip), P["g_tear_rip"]),
        "sparks":    (norm_peak(layer_sparks(rng, n, P)), P["g_sparks"]),
    }
    stems = {k: v * db(g) for k, (v, g) in layers.items()}
    mix = sum(stems.values())

    # drive: two bands, so the sub does not chew up the highs; then one soft clip on the sum
    w300 = int(0.3 * SR)
    raw_rms = np.sqrt(np.mean(mix[:, :w300] ** 2))
    mix = norm_rms(mix) * db(P["bus_rms_db"])
    stems = {k: v * (db(P["bus_rms_db"]) / raw_rms) for k, v in stems.items()}   # stems sum to the bus input
    low = signal.sosfilt(sos("low", 150, 4), mix, axis=1)
    high = mix - low
    mix = np.tanh(1.6 * low) / 1.6 + np.tanh(2.2 * high) / 2.2
    mix = np.tanh(1.5 * mix) / np.tanh(1.5)

    mix = signal.sosfilt(sos("high", 18, 2), mix, axis=1)
    fade = int(min(0.25 * n, 0.5 * SR))
    mix[:, -fade:] *= 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, fade))

    mix = norm_peak(mix) * db(-1.3)
    mix = limiter(mix, db(-1.3))
    tp = true_peak_db(mix)
    if tp > -1.0:
        mix *= db(-1.0 - tp)
    mix *= db(P["LEVEL_DB"])
    return mix, (stems if want_stems else None), P, seed


def write_wav24(path, x, rng=None):
    """x: (2, n) float. 24-bit PCM with TPDF dither."""
    rng = rng or np.random.default_rng(0)
    y = x.T * 8388607.0
    y = y + (rng.random(y.shape) - rng.random(y.shape))
    yi = np.clip(np.round(y), -8388608, 8388607).astype("<i4")
    b = np.frombuffer(yi.tobytes(), dtype=np.uint8).reshape(-1, 4)[:, :3]
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(3)
        w.setframerate(SR)
        w.writeframes(b.tobytes())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--preset", choices=list(PRESETS) + ["all"])
    ap.add_argument("--size", type=float, help="0.0 fighter .. 1.0 Michael")
    ap.add_argument("--name", default=None)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--stems", action="store_true")
    ap.add_argument("--out", default="out")
    a = ap.parse_args()

    jobs = []
    if a.preset == "all":
        jobs = [(k, v[0]) for k, v in PRESETS.items()]
    elif a.preset:
        jobs = [(a.preset, PRESETS[a.preset][0])]
    elif a.size is not None:
        if not 0.0 <= a.size <= 1.0:
            ap.error("--size must be within 0..1")
        jobs = [(a.name or f"rupture_size{a.size:.2f}", a.size)]
    else:
        ap.error("give --preset or --size")

    os.makedirs(a.out, exist_ok=True)
    manifest = {}
    for name, size in jobs:
        mix, stems, P, seed = render(size, a.seed, a.stems)
        path = os.path.join(a.out, f"{name}_{VERSION}.wav")
        write_wav24(path, mix)
        stem_gain_db = None
        if stems:
            # Stems are the layers as they enter the bus (before drive). One shared trim keeps
            # their balance and stops any of them clipping; the trim is recorded in the manifest.
            sd = os.path.join(a.out, f"{name}_{VERSION}_stems")
            os.makedirs(sd, exist_ok=True)
            top = max(np.max(np.abs(v)) for v in stems.values())
            trim = min(1.0, db(-1.0) / top)
            stem_gain_db = round(20 * np.log10(trim), 2)
            for k, v in stems.items():
                write_wav24(os.path.join(sd, f"{k}.wav"), v * trim)
        manifest[name] = {"file": os.path.basename(path), "size": size, "seed": seed,
                          "sr": SR, "bits": 24, "seconds": round(mix.shape[1] / SR, 3),
                          "stem_trim_db": stem_gain_db, "params": P}
        print(f"wrote {path}  size={size}  seed={seed}  {mix.shape[1] / SR:.2f}s")
    with open(os.path.join(a.out, f"rupture_manifest_{VERSION}.json"), "w") as fh:
        json.dump({"version": VERSION, "numpy": np.__version__, "renders": manifest}, fh, indent=1)


if __name__ == "__main__":
    main()
