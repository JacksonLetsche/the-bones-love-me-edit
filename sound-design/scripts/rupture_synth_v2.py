#!/usr/bin/env python3
"""
rupture_synth_v2.py -- Paraspace rupture v2, fully procedural (no samples, no downloads).

DIRECTION (director, Dec 1 2026)
  v1 was rejected: too small and tinny at every size. Wanted instead: depth and presence, in
  the family of a ship dropping out of hyperspace heard from the place it arrives. Structure:
    1. a slight lead-up: a descending, sucking-in sound
    2. the central crack and boom, with the tear layered in and fading from that point
    3. the residual effects afterward
  Everything moves from the central crack and boom.

CANON IT STILL FOLLOWS (worldbuilding doc, Paraspace Interactions; edit doc, Signature sounds)
  crash of thunder + warbling tearing note at the same instant; size of the hull sets the
  scale (small = thud, Michael = bone-shaking boom); sub boom; cooling sparks under the tail.

LAYERS
  lead     the suck-in: a noise band and a tone both falling in pitch, swelling, collapsing from
           wide to centre, then a short vacuum before the hit
  crack    dark leading-edge burst + a handful of shock fronts
  sub      sine drop (two voices beating on larger hulls), saturated, with an octave partner
  body     the "whump": low-mid modes that fall in pitch + a low noise burst
  tear     low growling rip: falling, warbling harmonic tone + rip clicks + shredded noise,
           fading from the hit
  bed      rolling low rumble
  wash     soft backwash after the hit, darkening as it goes
  sparks   sparse, dark cooling ticks
  space    large dark reverb on everything except the lead and the sub

SYNC
  The hit is NOT on sample 0 any more. Each file starts with the lead-up, a whole number of
  24 fps frames long (2000 samples per frame at 48 kHz). The hit is on the frame boundary:
      S 6 frames (0.250 s)   M 10 frames (0.4167 s)   L 16 frames (0.6667 s)
  Put the clip so that frame lands on the cut. The manifest records hit_sample for each file.

USAGE
  python3 rupture_synth_v2.py --preset all --out out_v2
  python3 rupture_synth_v2.py --size 0.91 --name rupture_radiance --out out_v2
  python3 rupture_synth_v2.py --preset all --stems --out out_v2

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
FPS = 24
VERSION = "v2"

# ----------------------------------------------------------------------------------------
# Artistic controls. Three anchor columns: size 0.0 / 0.5 / 1.0.
# kind: "log" = geometric interpolation (times, frequencies, counts); "lin" = linear (dB etc).
# ----------------------------------------------------------------------------------------
ANCHORS = {
    # name            (small,   mid,    large,  kind)
    "pre_frames":     (6,       10,     16,     "lin"),   # lead-up length, whole frames at 24 fps
    "tail":           (2.6,     6.5,    13.0,   "log"),   # seconds after the hit
    "LEVEL_DB":       (-9.0,    -4.5,   0.0,    "lin"),   # relative output level across sizes
    "bus_rms_db":     (-12.5,   -12.0,  -11.5,  "lin"),   # level into the saturator (RMS, 300 ms after hit)

    # lead: the suck-in
    "ld_gap":         (0.012,   0.020,  0.032,  "log"),   # vacuum before the hit, s
    "ld_curve":       (2.4,     2.6,    2.8,    "lin"),   # how late the swell arrives
    "ld_fhi":         (2200,    1500,   1000,   "log"),   # noise band starts here, Hz
    "ld_flo":         (170,     120,    80,     "log"),   # ...and has fallen to here at the hit
    "ld_thi":         (430,     300,    210,    "log"),   # tone starts here, Hz
    "ld_tlo":         (118,     90,     70,     "log"),   # ...and falls to here

    # crack
    "ck_tau":         (0.006,   0.010,  0.016,  "log"),
    "ck_lo":          (250,     220,    180,    "log"),
    "ck_hi":          (4500,    4000,   3500,   "log"),
    "ck_nfront":      (5,       18,     60,     "log"),
    "ck_spread":      (0.018,   0.060,  0.160,  "log"),
    "ck_nw_near":     (0.006,   0.008,  0.011,  "log"),   # shock-front length at the hit, s
    "ck_nw_far":      (0.009,   0.014,  0.022,  "log"),
    "ck_lp_near":     (3500,    3200,   3000,   "log"),
    "ck_lp_far":      (900,     600,    400,    "log"),

    # sub
    "sb_f0":          (98,      82,     68,     "log"),   # start pitch, Hz
    "sb_f1":          (48,      38,     30,     "log"),   # resting pitch, Hz
    "sb_tpitch":      (0.060,   0.120,  0.220,  "log"),
    "sb_tau":         (0.30,    0.75,   1.05,   "log"),
    "sb_drive":       (2.0,     2.6,    3.2,    "lin"),
    "sb_beat":        (0.0,     2.2,    3.1,    "lin"),   # Hz between the two sub voices (throb)
    "sb_bloom":       (0.20,    0.40,   0.60,   "lin"),   # second, slower pressure swell
    "sb_bloom_t":     (0.07,    0.13,   0.24,   "log"),
    "sb_oct_db":      (-7.0,    -8.0,   -9.0,   "lin"),   # octave partner, for small speakers

    # body: the whump
    "bd_flo":         (95,      70,     52,     "log"),
    "bd_fhi":         (370,     330,    260,    "log"),
    "bd_tau":         (0.16,    0.30,   0.50,   "log"),
    "bd_ntau":        (0.09,    0.18,   0.34,   "log"),

    # tear: low growling rip, fading from the hit
    "tr_dur":         (0.55,    1.00,   1.70,   "log"),
    "tr_f0":          (300,     260,    180,    "log"),
    "tr_f1":          (110,     95,     62,     "log"),
    "tr_wr0":         (16.0,    13.0,   10.0,   "log"),   # warble rate at the hit, Hz
    "tr_wr1":         (8.0,     6.5,    5.0,    "log"),
    "tr_wdepth":      (1.4,     1.6,    1.8,    "lin"),   # semitones
    "tr_lp":          (2200,    2000,   1500,   "log"),   # top of the tone's harmonics, Hz
    "tr_am0":         (70,      55,     42,     "log"),   # ripping roughness rate at the hit, Hz
    "tr_am1":         (22,      16,     11,     "log"),
    "tr_c0":          (160,     120,    90,     "log"),   # rip clicks/s at the hit
    "tr_c1":          (26,      18,     12,     "log"),
    "tr_formant":     (950,     700,    480,    "log"),
    "tr_drive":       (3.0,     3.0,    3.0,    "lin"),

    # bed: rolling low rumble
    "rb_flo":         (45,      32,     25,     "log"),
    "rb_fhi":         (900,     700,    550,    "log"),
    "rb_tau":         (0.26,    0.90,   2.20,   "log"),
    "rb_roll_hz":     (6.0,     3.5,    2.0,    "log"),

    # wash: backwash after the hit
    "ws_flo":         (250,     220,    180,    "log"),
    "ws_fhi":         (3200,    2600,   2000,   "log"),
    "ws_tau":         (0.50,    1.00,   1.90,   "log"),
    "ws_att":         (0.020,   0.040,  0.070,  "log"),

    # sparks
    "sp_count":       (10,      45,     140,    "log"),
    "sp_t0":          (0.10,    0.16,   0.25,   "log"),
    "sp_dur":         (0.70,    2.40,   6.00,   "log"),
    "sp_fhi":         (4200,    3600,   3000,   "log"),
    "sp_flo":         (1400,    1100,   800,    "log"),

    # space
    "rv_t60":         (1.1,     2.5,    4.6,    "log"),
    "rv_pre":         (0.012,   0.022,  0.040,  "log"),
    "rv_wet_db":      (-11.0,   -8.0,   -6.0,   "lin"),

    # layer gains: RMS over the 300 ms after the hit, dB. Relative; the bus sets absolute level.
    "g_sub":          (-9.0,    -8.5,   -8.0,   "lin"),
    "g_body":         (-11.0,   -10.5,  -10.0,  "lin"),
    "g_fronts":       (-13.5,   -12.0,  -11.5,  "lin"),
    "g_burst":        (-10.0,   -5.0,   -2.0,   "lin"),   # peak dB
    "g_tear_tone":    (-14.5,   -10.0,  -9.0,   "lin"),
    "g_tear_rip":     (-18.0,   -15.0,  -14.0,  "lin"),
    "g_bed":          (-17.0,   -14.0,  -13.0,  "lin"),
    "g_wash":         (-26.0,   -23.0,  -22.0,  "lin"),
    "g_sparks":       (-3.0,    -8.0,   -6.0,   "lin"),   # peak dB
    "g_lead":         (-18.0,   -16.0,  -15.0,  "lin"),   # RMS of its loudest 60 ms
}

PRESETS = {
    "rupture_S_fighter": (0.0, "fighter-scale hull"),
    "rupture_M_escort":  (0.5, "Crusader-class escort scale"),
    "rupture_L_michael": (1.0, "Michael-class (Headstone Engine)"),
}

# Proposed --size for other canon classes (log hull length, Crusader = 0.5, Michael = 1.0):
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
    for k in ("pre_frames", "ck_nfront", "sp_count"):
        p[k] = int(round(p[k]))
    return p


# ----------------------------------------------------------------------------------------
# helpers
# ----------------------------------------------------------------------------------------
def db(x):
    return 10.0 ** (x / 20.0)


def sos(kind, fc, order=2):
    return signal.butter(order, fc, kind, fs=SR, output="sos")


def band(lo, hi, order=2):
    return signal.butter(order, [lo, min(hi, 0.45 * SR)], "band", fs=SR, output="sos")


def geo(a, b, x):
    return a * (b / a) ** x


def pan_gains(pan):
    ang = (np.asarray(pan) + 1.0) * np.pi / 4.0
    return np.cos(ang), np.sin(ang)


def norm_peak(x):
    pk = np.max(np.abs(x))
    return x / pk if pk > 0 else x


def norm_rms(x, win=0.3):
    m = min(x.shape[-1], int(win * SR))
    r = np.sqrt(np.mean(x[..., :m] ** 2))
    return x / r if r > 0 else x


def nwave(T):
    n = max(4, int(round(T * SR)))
    return np.linspace(1.0, -1.0, n) / np.sqrt(n / 3.0)


def wander(rng, n, hz, depth):
    m = signal.sosfilt(sos("low", hz, 2), rng.standard_normal(n))
    return np.exp(depth * m / (np.std(m) + 1e-12))


# ----------------------------------------------------------------------------------------
# layers. Everything except `lead` is written from the hit (index 0 = the hit).
# ----------------------------------------------------------------------------------------
def layer_lead(rng, n0, P):
    """The suck-in. Stereo (2, n0), ending in a short vacuum right before the hit."""
    u = np.arange(n0) / n0
    env = u ** P["ld_curve"]
    g0 = n0 - int(P["ld_gap"] * SR)
    fade = int(0.007 * SR)
    env[g0 - fade:g0] *= 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, fade))
    env[g0:] = 0.0
    env *= 1 - np.exp(-np.arange(n0) / (0.004 * SR))

    # noise band sliding down
    fc = P["ld_fhi"] * (P["ld_flo"] / P["ld_fhi"]) ** (u ** 0.8)
    ph = 2 * np.pi * np.cumsum(fc) / SR

    def swept(B):
        z = rng.standard_normal(n0) + 1j * rng.standard_normal(n0)
        z = signal.sosfilt(sos("low", B, 4), z)
        return np.real(z * np.exp(1j * ph))

    def voice():
        a, b = swept(0.04 * P["ld_fhi"]), swept(0.14 * P["ld_fhi"])   # breath, not a whistle
        return a / (np.std(a) + 1e-12) + 0.8 * b / (np.std(b) + 1e-12)

    common, sides = voice(), (voice(), voice())
    width = (1.0 - u) ** 0.7                         # wide at first, centred at the hit
    out = np.zeros((2, n0))
    for ch in range(2):
        out[ch] = np.sqrt(1 - 0.85 * width) * common + np.sqrt(0.85 * width) * sides[ch]
    dark = signal.sosfilt(sos("low", 2.2 * P["ld_flo"], 4), out, axis=1)
    close = u ** 1.5                                 # the top closes down toward the hit
    out = (1.0 - close) * out + close * 2.0 * dark

    # tone falling into the boom, with a little of the tear's warble
    wob = 0.35 * np.sin(2 * np.pi * 11.0 * np.arange(n0) / SR)
    ft = P["ld_thi"] * (P["ld_tlo"] / P["ld_thi"]) ** (u ** 0.85) * 2.0 ** (wob / 12.0)
    pht = 2 * np.pi * np.cumsum(ft) / SR
    tone = sum(np.sin(k * pht + 0.3 * k) / k for k in range(1, 7))
    tone = signal.sosfilt(sos("low", 1200, 2), tone)
    # low swell underneath: arrives last
    fs = 1.8 * P["sb_f0"] * (1.0 / 1.8) ** u
    low = np.sin(2 * np.pi * np.cumsum(fs) / SR)
    mono = 0.9 * tone / 1.6 + 1.4 * low * u ** 0.8
    out = out / (np.std(out) + 1e-12) + 0.9 * mono / (np.std(mono) + 1e-12)
    return out * env


def layer_fronts(rng, n, P):
    nf, spread = P["ck_nfront"], P["ck_spread"]
    t = spread * rng.random(nf) ** 1.8
    amp = np.minimum(rng.lognormal(0.0, 0.6, nf), 2.5) * (1.0 + t / (0.25 * spread)) ** -1.2
    t = np.concatenate([[0.0, 0.0016], t])
    amp = np.concatenate([[3.6, 2.2], amp])
    sign = rng.choice([-1.0, 1.0], len(t))
    sign[0] = 1.0
    dist = t / spread
    pan = rng.uniform(-1, 1, len(t)) * (0.15 + 0.6 * dist)
    pan[:2] = 0.0
    out = np.zeros((2, n))
    K = 5
    edges = np.linspace(0, 1, K + 1)
    for k in range(K):
        hi = dist <= edges[k + 1] if k == K - 1 else dist < edges[k + 1]
        sel = (dist >= edges[k]) & hi
        if not sel.any():
            continue
        frac = 0.5 * (edges[k] + edges[k + 1])
        idx = np.minimum((t[sel] * SR).astype(int), n - 1)
        gl, gr = pan_gains(pan[sel])
        imp = np.zeros((2, n))
        np.add.at(imp[0], idx, amp[sel] * sign[sel] * gl)
        np.add.at(imp[1], idx, amp[sel] * sign[sel] * gr)
        y = signal.fftconvolve(imp, nwave(geo(P["ck_nw_near"], P["ck_nw_far"], frac))[None, :],
                               mode="full", axes=1)[:, :n]
        out += signal.sosfilt(sos("low", geo(P["ck_lp_near"], P["ck_lp_far"], frac), 2), y, axis=1)
    return out


def layer_burst(rng, n, P):
    m = min(n, int(0.3 * SR))
    t = np.arange(m) / SR
    out = np.zeros((2, n))
    common = rng.standard_normal(m)
    bp = band(P["ck_lo"], P["ck_hi"])
    for ch in range(2):
        x = signal.sosfilt(bp, 0.85 * common + 0.5 * rng.standard_normal(m))
        out[ch, :m] = x * np.exp(-t / P["ck_tau"])
    return out


def layer_sub(n, P):
    t = np.arange(n) / SR
    f = P["sb_f1"] + (P["sb_f0"] - P["sb_f1"]) * np.exp(-t / P["sb_tpitch"])
    ph = 2 * np.pi * np.cumsum(f) / SR
    att = 1 - np.exp(-t / 0.0015)
    x = np.sin(ph)
    if P["sb_beat"] > 0:                               # second voice: slow throb in the tail
        x = x + 0.35 * np.sin(ph + 2 * np.pi * P["sb_beat"] * t) * (1 - np.exp(-t / 0.15))
    x *= np.exp(-t / P["sb_tau"]) * att
    if P["sb_bloom"] > 0:
        tb = P["sb_bloom_t"]
        eb = (t / tb) * np.exp(1.0 - t / tb)
        fb = P["sb_f1"] * (1.0 + 0.22 * np.exp(-t / (2 * tb)))
        x += P["sb_bloom"] * np.sin(2 * np.pi * np.cumsum(fb) / SR + 0.7) * eb
    d = P["sb_drive"]
    y = np.tanh(d * x / np.max(np.abs(x))) / np.tanh(d)
    octave = np.sin(2 * ph + 0.4) * np.exp(-t / (0.6 * P["sb_tau"])) * att
    return y + db(P["sb_oct_db"]) * octave


def layer_body(rng, n, P):
    t = np.arange(n) / SR
    att = 1 - np.exp(-t / 0.001)
    out = np.zeros((2, n))
    fks = np.geomspace(P["bd_flo"], P["bd_fhi"], 7) * (1 + 0.05 * rng.standard_normal(7))
    for i, fk in enumerate(fks):
        f = fk * (1.0 + 0.6 * np.exp(-t / (rng.uniform(0.03, 0.09) * (P["bd_tau"] / 0.3) ** 0.5)))
        tau = P["bd_tau"] * (fk / fks[0]) ** -0.45 * rng.uniform(0.8, 1.25)
        a = (fk / fks[0]) ** -0.6 * np.exp(rng.normal(0, 0.25))
        v = a * np.sin(2 * np.pi * np.cumsum(f) / SR + rng.uniform(0, 2 * np.pi)) * np.exp(-t / tau) * att
        gl, gr = pan_gains(0.0 if fk < 130 else rng.uniform(-0.3, 0.3))
        out[0] += v * gl
        out[1] += v * gr
    bp = band(P["bd_flo"] * 0.8, P["bd_fhi"] * 2.2)
    common = rng.standard_normal(n)
    env = np.exp(-t / P["bd_ntau"]) * att * wander(rng, n, 22.0, 0.35)
    mode_rms = np.sqrt(np.mean(out[:, :int(0.3 * SR)] ** 2))
    for ch in range(2):
        x = signal.sosfilt(bp, 0.85 * common + 0.5 * rng.standard_normal(n)) * env
        out[ch] += 0.9 * mode_rms * x / (np.sqrt(np.mean(x[:int(0.3 * SR)] ** 2)) + 1e-12)
    return out


def layer_tear(rng, n, P):
    """Returns (tone, rip), stereo (2, n). Starts at the hit and fades from there."""
    D = P["tr_dur"]
    m = min(n, int(D * SR))
    t = np.arange(m) / SR
    u = t / D
    env = np.exp(-t / (D / 3.2)) * np.clip((1.0 - u) / 0.15, 0, 1) * (1 - np.exp(-t / 0.0015))

    rate = P["tr_wr0"] * (P["tr_wr1"] / P["tr_wr0"]) ** u
    phw = 2 * np.pi * np.cumsum(rate) / SR
    wn = signal.sosfilt(sos("low", 30, 2), rng.standard_normal(m))
    wn /= np.std(wn) + 1e-12
    w = 0.8 * np.sin(phw) + 0.35 * wn
    semis = 12.0 * np.log2(P["tr_f1"] / P["tr_f0"]) * u ** 0.55 + P["tr_wdepth"] * w
    f = P["tr_f0"] * 2.0 ** (semis / 12.0)

    def voice(ratio, phase0):
        fv = f * ratio
        ph = 2 * np.pi * np.cumsum(fv) / SR + phase0
        K = int(P["tr_lp"] / (np.min(fv) + 1e-9)) + 1
        y = np.zeros(m)
        for k in range(1, min(K, 40) + 1):
            g = np.clip((P["tr_lp"] - k * fv) / (0.25 * P["tr_lp"]), 0.0, 1.0)
            if not g.any():
                break
            y += g * np.sin(k * ph + 0.9 * k) / k ** 0.9
        return y

    # ripping roughness: an uneven, slowing flutter on the tone
    am_rate = P["tr_am0"] * (P["tr_am1"] / P["tr_am0"]) ** u * wander(rng, m, 12.0, 0.22)
    rough = (0.5 + 0.5 * np.sin(2 * np.pi * np.cumsum(am_rate) / SR)) ** 2
    rough = 1.0 - 0.75 * rough
    tone = np.zeros((2, n))
    for ratio, gain, pan in ((1.0, 1.0, 0.0), (0.5, 0.65, 0.0), (1.4142, 0.5, -0.3), (2.0 ** (7.1 / 12), 0.35, 0.3)):
        v = gain * voice(ratio, rng.uniform(0, 2 * np.pi)) * env * rough
        gl, gr = pan_gains(pan)
        tone[0, :m] += v * gl
        tone[1, :m] += v * gr

    rip = np.zeros((2, n))
    gate = np.zeros(m)
    tt = 0.0
    while tt < D * 0.95:
        uu = tt / D
        crate = P["tr_c0"] * (P["tr_c1"] / P["tr_c0"]) ** (uu ** 0.7)
        i0 = int(tt * SR)
        fr = P["tr_formant"] * 2.0 ** (0.4 * rng.standard_normal()) * (1.0 - 0.4 * uu)
        tau = rng.uniform(0.003, 0.008) * (1.0 + 1.5 * uu)
        L = min(m - i0, int(6 * tau * SR))
        if L > 8:
            k = np.arange(L) / SR
            a = np.exp(rng.normal(0.0, 0.4))
            c = a * np.exp(-k / tau) * (0.7 * np.sin(2 * np.pi * fr * k + rng.uniform(0, 2 * np.pi))
                                        + 0.3 * rng.standard_normal(L))
            gl, gr = pan_gains(rng.uniform(-0.6, 0.6))
            rip[0, i0:i0 + L] += c * gl
            rip[1, i0:i0 + L] += c * gr
            gate[i0:i0 + L] += a * np.exp(-k / (2.5 * tau))
        tt += (1.0 / crate) * float(np.clip(1.0 + 0.3 * rng.standard_normal(), 0.45, 1.9))
    bp = band(P["tr_formant"] * 0.35, P["tr_formant"] * 3.0)
    for ch in range(2):
        rip[ch, :m] += 0.6 * signal.sosfilt(bp, rng.standard_normal(m)) * gate
        rip[ch, :m] *= env
    rip = signal.sosfilt(sos("low", P["tr_formant"] * 4.0, 2), rip, axis=1)

    d = P["tr_drive"]
    tone = np.tanh(d * norm_peak(tone)) / np.tanh(d)
    tone = signal.sosfilt(sos("low", P["tr_lp"] * 1.3, 2), tone, axis=1)
    rip = np.tanh(d * norm_peak(rip)) / np.tanh(d)
    return tone, rip


def band_decay(rng, n, flo, fhi, tau0, tau_exp, tilt, att, mod_lo, mod_hi=None, mono_below=110.0, width=0.7):
    """Half-octave noise bands, each with its own decay: higher bands die sooner."""
    t = np.arange(n) / SR
    out = np.zeros((2, n))
    nb = max(4, int(round(2 * np.log2(fhi / flo))))
    fcs = np.geomspace(flo, fhi, nb)
    bw = (fcs[1] / fcs[0]) ** 0.5
    common = rng.standard_normal(n)
    sides = (rng.standard_normal(n), rng.standard_normal(n))
    for fc in fcs:
        tau = tau0 * (fc / fcs[0]) ** tau_exp
        hi = float(np.clip(np.log2(fc / 150.0) / 1.5, 0.0, 1.0))
        mod = mod_lo if mod_hi is None else mod_lo ** (1.0 - hi) * mod_hi ** hi
        env = np.exp(-t / tau) * (1.0 - np.exp(-t / att)) * mod
        wide = width * float(np.clip(np.log2(fc / mono_below) / 1.5, 0.0, 1.0))
        bp = band(fc / bw, fc * bw)
        for ch in range(2):
            src = np.sqrt(1.0 - wide) * common + np.sqrt(wide) * sides[ch]
            out[ch] += signal.sosfilt(bp, src) * env * (fc / fcs[0]) ** tilt
    return out


def layer_bed(rng, n, P):
    roll = wander(rng, n, P["rb_roll_hz"], 0.45)
    return band_decay(rng, n, P["rb_flo"], P["rb_fhi"], P["rb_tau"], -0.5, -0.55, 0.004,
                      roll, wander(rng, n, 18.0, 0.5))


def layer_wash(rng, n, P):
    return band_decay(rng, n, P["ws_flo"], P["ws_fhi"], P["ws_tau"], -0.7, -0.40, P["ws_att"],
                      wander(rng, n, 5.0, 0.3), mono_below=60.0, width=0.85)


def layer_sparks(rng, n, P):
    out = np.zeros((2, n))
    uu = rng.beta(1.5, 3.4, P["sp_count"])
    for u in uu:
        i0 = int((P["sp_t0"] + P["sp_dur"] * u) * SR)
        if i0 >= n - 16:
            continue
        fr = geo(P["sp_fhi"], P["sp_flo"], u) * 2.0 ** (0.45 * rng.standard_normal())
        tau = rng.uniform(0.0005, 0.0022) * (1 + 1.2 * u)
        a = np.exp(rng.normal(0.0, 0.7)) * (1 - u) ** 1.4
        L = min(n - i0, max(16, int(7 * tau * SR)))
        k = np.arange(L) / SR
        c = a * np.exp(-k / tau) * (0.5 * np.sin(2 * np.pi * fr * k + rng.uniform(0, 2 * np.pi))
                                    + 0.5 * rng.standard_normal(L))
        gl, gr = pan_gains(rng.uniform(-0.9, 0.9))
        out[0, i0:i0 + L] += c * gl
        out[1, i0:i0 + L] += c * gr
    return signal.sosfilt(sos("low", 3500, 4), out, axis=1)       # dark embers, no fizz


def make_ir(rng, P):
    t60, pre = P["rv_t60"], P["rv_pre"]
    n = int(1.15 * t60 * SR)
    t = np.arange(n) / SR
    ir = np.zeros((2, n))
    for lo, hi, tmul, g in ((70, 250, 1.25, 1.0), (250, 900, 1.0, 0.8), (900, 3200, 0.55, 0.45)):
        bp = band(lo, hi)
        for ch in range(2):
            ir[ch] += g * signal.sosfilt(bp, rng.standard_normal(n)) * np.exp(-6.91 * t / (t60 * tmul))
    ir *= 1 - np.exp(-t / 0.012)                          # soft build, no slap
    ir = np.concatenate([np.zeros((2, int(pre * SR))), ir], axis=1)
    return ir / np.sqrt(np.mean(np.sum(ir ** 2, axis=1)))  # unit energy per channel


# ----------------------------------------------------------------------------------------
# bus
# ----------------------------------------------------------------------------------------
def limiter(x, ceiling, look_ms=4.0):
    L = max(1, int(look_ms * 1e-3 * SR))
    pk = np.max(np.abs(x), axis=0)
    g = np.minimum(1.0, ceiling / np.maximum(pk, 1e-12))
    gm = minimum_filter1d(g, size=2 * L + 1, mode="nearest")
    gs = uniform_filter1d(gm, size=2 * L + 1, mode="nearest")
    return x * np.minimum(gs, g)


def true_peak_db(x):
    up = signal.resample_poly(x, 4, 1, axis=-1)
    return 20 * np.log10(np.max(np.abs(up)) + 1e-12)


def render(size, seed=None, want_stems=False):
    P = params(size)
    seed = int(round(2000 + 7919 * size)) if seed is None else seed
    rng = np.random.default_rng(seed)
    n0 = P["pre_frames"] * (SR // FPS)                 # the hit lands on this sample
    n = int(P["tail"] * SR)                            # samples from the hit to the end

    tone, rip = layer_tear(rng, n, P)
    post = {                                            # everything from the hit onward
        "sub":       (norm_rms(np.tile(layer_sub(n, P), (2, 1))), P["g_sub"]),
        "body":      (norm_rms(layer_body(rng, n, P)), P["g_body"]),
        "fronts":    (norm_rms(layer_fronts(rng, n, P)), P["g_fronts"]),
        "burst":     (norm_peak(layer_burst(rng, n, P)), P["g_burst"]),
        "tear_tone": (norm_rms(tone), P["g_tear_tone"]),
        "tear_rip":  (norm_rms(rip), P["g_tear_rip"]),
        "bed":       (norm_rms(layer_bed(rng, n, P)), P["g_bed"]),
        "wash":      (norm_rms(layer_wash(rng, n, P), 1.0), P["g_wash"]),
        "sparks":    (norm_peak(layer_sparks(rng, n, P)), P["g_sparks"]),
    }
    post = {k: v * db(g) for k, (v, g) in post.items()}

    # space: one large dark room on everything except the sub (kept tight)
    send = sum(v for k, v in post.items() if k != "sub")
    ir = make_ir(rng, P)
    wet = np.stack([signal.fftconvolve(send[ch], ir[ch])[:n] for ch in range(2)])
    send_rms = np.sqrt(np.mean(send[:, :int(0.3 * SR)] ** 2))
    wet_rms = np.sqrt(np.mean(wet[:, :int(1.0 * SR)] ** 2))
    post["space"] = wet * (send_rms / wet_rms) * db(P["rv_wet_db"])

    lead = layer_lead(rng, n0, P)
    k60 = int(0.06 * SR)
    run = np.sqrt(np.maximum(uniform_filter1d(np.mean(lead ** 2, axis=0), size=k60, mode="constant"), 0.0))
    lead = lead / (np.max(run) + 1e-12) * db(P["g_lead"])

    stems = {k: np.concatenate([np.zeros((2, n0)), v], axis=1) for k, v in post.items()}
    stems["lead"] = np.concatenate([lead, np.zeros((2, n))], axis=1)
    mix = sum(stems.values())

    # drive, in two bands so the lows do not chew up everything above them
    hit_rms = np.sqrt(np.mean(mix[:, n0:n0 + int(0.3 * SR)] ** 2))
    scale = db(P["bus_rms_db"]) / hit_rms
    mix = mix * scale
    stems = {k: v * scale for k, v in stems.items()}
    low = signal.sosfilt(sos("low", 180, 4), mix, axis=1)
    high = mix - low
    mix = np.tanh(1.8 * low) / 1.8 + np.tanh(2.0 * high) / 2.0
    mix = np.tanh(1.5 * mix) / np.tanh(1.5)

    mix = signal.sosfilt(sos("high", 18, 2), mix, axis=1)
    fade = int(min(0.25 * n, 0.6 * SR))
    mix[:, -fade:] *= 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, fade))

    mix = norm_peak(mix) * db(-1.3)
    mix = limiter(mix, db(-1.3))
    tp = true_peak_db(mix)
    if tp > -1.0:
        mix *= db(-1.0 - tp)
    mix *= db(P["LEVEL_DB"])
    return mix, (stems if want_stems else None), P, seed, n0


def write_wav24(path, x, rng=None):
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
    ap.add_argument("--out", default="out_v2")
    a = ap.parse_args()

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
        mix, stems, P, seed, n0 = render(size, a.seed, a.stems)
        path = os.path.join(a.out, f"{name}_{VERSION}.wav")
        write_wav24(path, mix)
        stem_trim_db = None
        if stems:
            sd = os.path.join(a.out, f"{name}_{VERSION}_stems")
            os.makedirs(sd, exist_ok=True)
            top = max(np.max(np.abs(v)) for v in stems.values())
            trim = min(1.0, db(-1.0) / top)
            stem_trim_db = round(20 * np.log10(trim), 2)
            for k, v in stems.items():
                write_wav24(os.path.join(sd, f"{k}.wav"), v * trim)
        manifest[name] = {"file": os.path.basename(path), "size": size, "seed": seed, "sr": SR,
                          "bits": 24, "seconds": round(mix.shape[1] / SR, 4),
                          "hit_sample": n0, "hit_frame_24fps": P["pre_frames"],
                          "hit_seconds": round(n0 / SR, 4), "stem_trim_db": stem_trim_db, "params": P}
        print(f"wrote {path}  size={size}  seed={seed}  {mix.shape[1] / SR:.2f}s  hit at frame {P['pre_frames']} ({n0 / SR:.4f}s)")
    with open(os.path.join(a.out, f"rupture_manifest_{VERSION}.json"), "w") as fh:
        json.dump({"version": VERSION, "numpy": np.__version__, "renders": manifest}, fh, indent=1)


if __name__ == "__main__":
    main()
