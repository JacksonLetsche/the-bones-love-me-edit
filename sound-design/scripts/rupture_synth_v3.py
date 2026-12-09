#!/usr/bin/env python3
"""
rupture_synth_v3.py -- Paraspace rupture v3, fully procedural (no samples, no downloads).

DIRECTION (director)
  Dec 1 2026, on v1: too small and tinny. Wanted depth and presence; a slight descending
    suck-in lead-up, then the central crack and boom with the tear layered in, then residue.
  Dec 1 2026, on v2: still lacks bass. All three must be very bassy, bone-rattling at the
    large end. The tinkling on the tail (worst on the Michael) goes: a brief tear and
    little more.

WHAT v3 DOES ABOUT IT
  * Bass is built from harmonic-rich voices, not sine waves, so it keeps its overtones
    through the whole decay and stays audible on small speakers as well as felt on big ones.
  * A "growl" voice sits under the boom on larger hulls: a very low, buzzing tone with a
    slow shake. That is the rattle.
  * The mid band holds only the crack and a brief tear. Sparks and backwash are gone.
  * The room is a low room: it sustains bass, not hiss.

LAYERS
  lead     the suck-in: breath, tone and bass falling in pitch and swelling, then a vacuum
  crack    short dark burst + a few shock fronts
  sub      harmonic-rich sub drop (odd harmonics), long decay, slow second swell
  bass     the same drop an octave up, all harmonics: the part every speaker can play
  growl    low buzzing voice with a slow shake
  rattle   one uneven shudder across the whole low end on larger hulls (none on a fighter)
  thump    low modes falling in pitch + a low noise burst: the "whump" of the hit
  bed      rolling low rumble
  tear     brief warbling rip, low and dark, gone in a fraction of a second
  space    large low room on everything except the lead and the sub

SYNC
  Each file starts with the lead-up, a whole number of 24 fps frames (2000 samples per frame
  at 48 kHz). The hit is on that frame boundary:
      S 6 frames (0.250 s)   M 10 frames (0.4167 s)   L 16 frames (0.6667 s)
  Put that frame on the cut. The manifest records hit_sample for each file.

USAGE
  python3 rupture_synth_v3.py --preset all --out out_v3
  python3 rupture_synth_v3.py --size 0.91 --name rupture_radiance --out out_v3
  python3 rupture_synth_v3.py --preset all --stems --out out_v3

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
VERSION = "v3"

# ----------------------------------------------------------------------------------------
# Artistic controls. Three anchor columns: size 0.0 / 0.5 / 1.0.
# kind: "log" = geometric interpolation (times, frequencies, counts); "lin" = linear (dB etc).
# ----------------------------------------------------------------------------------------
ANCHORS = {
    # name            (small,   mid,    large,  kind)
    "pre_frames":     (6,       10,     16,     "lin"),   # lead-up length, whole frames at 24 fps
    "tail":           (2.0,     4.8,    10.0,   "log"),   # seconds after the hit
    "LEVEL_DB":       (-7.0,    -3.5,   0.0,    "lin"),   # relative output level across sizes
    "bus_rms_db":     (-5.0,    -5.0,   -5.0,   "lin"),   # level into the saturator (RMS, 300 ms after hit)

    # lead: the suck-in
    "ld_gap":         (0.012,   0.020,  0.032,  "log"),   # vacuum before the hit, s
    "ld_curve":       (2.4,     2.6,    2.8,    "lin"),
    "ld_fhi":         (1300,    900,    600,    "log"),   # breath band starts here, Hz
    "ld_flo":         (140,     100,    70,     "log"),   # ...and has fallen to here at the hit
    "ld_thi":         (300,     220,    160,    "log"),   # tone starts here, Hz
    "ld_tlo":         (100,     84,     72,     "log"),   # ...and falls to the boom's start pitch

    # crack
    "ck_tau":         (0.006,   0.009,  0.013,  "log"),
    "ck_lo":          (200,     180,    160,    "log"),
    "ck_hi":          (2600,    2400,   2200,   "log"),
    "ck_nfront":      (5,       14,     40,     "log"),
    "ck_spread":      (0.018,   0.050,  0.120,  "log"),
    "ck_nw_near":     (0.008,   0.010,  0.013,  "log"),
    "ck_nw_far":      (0.011,   0.016,  0.024,  "log"),
    "ck_lp_near":     (2600,    2400,   2200,   "log"),
    "ck_lp_far":      (600,     450,    320,    "log"),

    # sub: the drop itself
    "sb_f0":          (100,     84,     72,     "log"),   # start pitch, Hz
    "sb_f1":          (44,      36,     30,     "log"),   # resting pitch, Hz
    "sb_tpitch":      (0.07,    0.13,   0.22,   "log"),
    "sb_sag":         (2.0,     2.5,    3.0,    "lin"),   # semitones it keeps sinking through the tail
    "sb_tau":         (0.42,    0.90,   1.50,   "log"),
    "sb_cut":         (300,     280,    260,    "log"),   # top of the sub's overtones, Hz
    "sb_bloom":       (0.20,    0.40,   0.60,   "lin"),   # second, slower swell
    "sb_bloom_t":     (0.07,    0.13,   0.24,   "log"),

    # bass: an octave above the sub, the part small speakers can play
    "bs_tau":         (0.30,    0.60,   1.00,   "log"),
    "bs_cut":         (380,     350,    320,    "log"),

    # growl: the rattle
    "gr_f0":          (70,      54,     42,     "log"),
    "gr_f1":          (46,      35,     27,     "log"),
    "gr_tau":         (0.30,    0.80,   1.60,   "log"),
    "gr_cut":         (360,     330,    300,    "log"),
    "gr_shake_hz":    (15.0,    12.0,   9.5,    "log"),
    "gr_shake":       (0.10,    0.25,   0.40,   "lin"),   # depth of the growl's own shake

    # rattle: one uneven shudder across the whole low end, starting just after the hit
    "rt_hz":          (14.0,    11.5,   9.5,    "log"),
    "rt_depth":       (0.00,    0.22,   0.45,   "lin"),

    # thump: the whump of the hit
    "th_flo":         (85,      65,     50,     "log"),
    "th_fhi":         (250,     225,    200,    "log"),
    "th_tau":         (0.14,    0.26,   0.45,   "log"),
    "th_ntau":        (0.08,    0.15,   0.28,   "log"),

    # bed: rolling low rumble
    "rb_flo":         (42,      32,     25,     "log"),
    "rb_fhi":         (320,     260,    220,    "log"),
    "rb_tau":         (0.35,    0.90,   2.00,   "log"),
    "rb_roll_hz":     (6.0,     3.5,    2.0,    "log"),

    # tear: brief
    "tr_dur":         (0.20,    0.30,   0.45,   "log"),
    "tr_f0":          (400,     300,    220,    "log"),
    "tr_f1":          (200,     150,    110,    "log"),
    "tr_wr0":         (18.0,    16.0,   14.0,   "log"),   # warble rate at the hit, Hz
    "tr_wr1":         (12.0,    10.0,   9.0,    "log"),
    "tr_wdepth":      (1.4,     1.6,    1.8,    "lin"),   # semitones
    "tr_lp":          (2400,    2000,   1700,   "log"),
    "tr_am0":         (80,      68,     58,     "log"),   # ripping roughness, Hz
    "tr_am1":         (48,      40,     34,     "log"),
    "tr_c0":          (200,     170,    140,    "log"),   # rip grains/s: always fast enough to fuse
    "tr_c1":          (95,      80,     68,     "log"),
    "tr_formant":     (900,     700,    520,    "log"),
    "tr_drive":       (3.0,     3.0,    3.0,    "lin"),

    # space: a low room
    "rv_t60":         (1.2,     2.4,    4.2,    "log"),
    "rv_pre":         (0.012,   0.020,  0.035,  "log"),
    "rv_wet_db":      (-8.0,    -7.0,   -6.0,   "lin"),

    # layer gains: RMS over the 300 ms after the hit, dB. Relative; the bus sets absolute level.
    "g_sub":          (-8.0,    -8.0,   -8.0,   "lin"),
    "g_bass":         (-5.5,    -6.0,   -6.5,   "lin"),
    "g_growl":        (-15.5,   -11.5,  -9.0,   "lin"),
    "g_thump":        (-10.0,   -10.5,  -11.0,  "lin"),
    "g_bed":          (-15.0,   -13.0,  -12.0,  "lin"),
    "g_fronts":       (-20.0,   -19.0,  -18.0,  "lin"),
    "g_burst":        (-18.0,   -16.0,  -14.0,  "lin"),   # peak dB
    "g_tear_tone":    (-21.0,   -21.0,  -21.0,  "lin"),
    "g_tear_rip":     (-24.0,   -24.0,  -24.0,  "lin"),
    "g_lead":         (-17.0,   -15.5,  -14.0,  "lin"),   # RMS of its loudest 60 ms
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
    for k in ("pre_frames", "ck_nfront"):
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


def rich(ph, f, cut, power, odd_only=False, phases=None):
    """A tone with overtones up to `cut` Hz. The overtones are part of the tone, not added by
    clipping, so they stay for the whole decay. phases=None lines them up (a buzz)."""
    y = np.zeros_like(ph)
    cut = np.broadcast_to(np.asarray(cut, dtype=float), f.shape)
    K = min(40, int(np.max(cut) / max(np.min(f), 1.0)) + 1)
    for k in range(1, K + 1):
        if odd_only and k % 2 == 0:
            continue
        g = np.clip((cut - k * f) / (0.3 * cut), 0.0, 1.0)
        if not np.any(g > 0):
            break
        th = 0.0 if phases is None else phases[k % len(phases)]
        y += g * np.sin(k * ph + th) / k ** power
    return y


# ----------------------------------------------------------------------------------------
# layers. Everything except `lead` is written from the hit (index 0 = the hit).
# ----------------------------------------------------------------------------------------
def layer_lead(rng, n0, P):
    u = np.arange(n0) / n0
    env = u ** P["ld_curve"]
    g0 = n0 - int(P["ld_gap"] * SR)
    fade = int(0.007 * SR)
    env[g0 - fade:g0] *= 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, fade))
    env[g0:] = 0.0
    env *= 1 - np.exp(-np.arange(n0) / (0.004 * SR))

    fc = P["ld_fhi"] * (P["ld_flo"] / P["ld_fhi"]) ** (u ** 0.8)
    ph = 2 * np.pi * np.cumsum(fc) / SR

    def swept(B):
        z = rng.standard_normal(n0) + 1j * rng.standard_normal(n0)
        z = signal.sosfilt(sos("low", B, 4), z)
        return np.real(z * np.exp(1j * ph))

    def voice():
        a, b = swept(0.05 * P["ld_fhi"]), swept(0.16 * P["ld_fhi"])
        return a / (np.std(a) + 1e-12) + 0.8 * b / (np.std(b) + 1e-12)

    common, sides = voice(), (voice(), voice())
    width = (1.0 - u) ** 0.7
    out = np.zeros((2, n0))
    for ch in range(2):
        out[ch] = np.sqrt(1 - 0.85 * width) * common + np.sqrt(0.85 * width) * sides[ch]
    dark = signal.sosfilt(sos("low", 2.2 * P["ld_flo"], 4), out, axis=1)
    close = u ** 1.5
    out = (1.0 - close) * out + close * 2.0 * dark

    wob = 0.35 * np.sin(2 * np.pi * 11.0 * np.arange(n0) / SR)
    ft = P["ld_thi"] * (P["ld_tlo"] / P["ld_thi"]) ** (u ** 0.85) * 2.0 ** (wob / 12.0)
    pht = 2 * np.pi * np.cumsum(ft) / SR
    tone = rich(pht, ft, 3.0 * P["ld_thi"], 1.0)
    fs = 1.8 * P["sb_f0"] * (1.0 / 1.8) ** u
    phs = 2 * np.pi * np.cumsum(fs) / SR
    low = rich(phs, fs, 3.2 * P["sb_f0"], 1.4)                    # bass arrives last
    mono = tone / (np.std(tone) + 1e-12) + 1.8 * low / (np.std(low) + 1e-12) * u ** 0.6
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
        out += signal.sosfilt(sos("low", geo(P["ck_lp_near"], P["ck_lp_far"], frac), 4), y, axis=1)
    return out


def layer_burst(rng, n, P):
    m = min(n, int(0.3 * SR))
    t = np.arange(m) / SR
    out = np.zeros((2, n))
    common = rng.standard_normal(m)
    bp = band(P["ck_lo"], P["ck_hi"], 4)
    for ch in range(2):
        x = signal.sosfilt(bp, 0.85 * common + 0.5 * rng.standard_normal(m))
        out[ch, :m] = x * np.exp(-t / P["ck_tau"])
    return out


def sub_track(rng, n, P):
    """Pitch of the drop, shared by the sub and the bass an octave above it. After the fast
    drop it keeps sinking and drifts a little, so the tail never sits on one fixed note."""
    t = np.arange(n) / SR
    f = P["sb_f1"] + (P["sb_f0"] - P["sb_f1"]) * np.exp(-t / P["sb_tpitch"])
    f = f * 2.0 ** (-(P["sb_sag"] / 12.0) * (1 - np.exp(-t / (1.5 * P["sb_tau"]))))
    f = f * wander(rng, n, 0.7, 0.008)
    return t, f, 2 * np.pi * np.cumsum(f) / SR


def layer_sub(rng, track, P):
    t, f, ph = track
    th = rng.uniform(0, 2 * np.pi, 16)
    th[1] = 0.0
    cut = P["sb_cut"] * (0.6 + 0.4 * np.exp(-t / (1.2 * P["sb_tau"])))      # mellows as it fades
    x = rich(ph, f, cut, 1.5, odd_only=True, phases=th)
    env = np.exp(-t / P["sb_tau"]) * (1 - np.exp(-t / 0.0015))
    if P["sb_bloom"] > 0:
        tb = P["sb_bloom_t"]
        env = env + P["sb_bloom"] * (t / tb) * np.exp(1.0 - t / tb) * np.exp(-t / (1.3 * P["sb_tau"]))
    return x * env


def layer_bass(rng, track, P):
    t, f, ph = track
    th = rng.uniform(0, 2 * np.pi, 16)
    cut = P["bs_cut"] * (0.6 + 0.4 * np.exp(-t / (1.2 * P["bs_tau"])))
    x = rich(2 * ph, 2 * f, cut, 1.05, phases=th)
    return x * np.exp(-t / P["bs_tau"]) * (1 - np.exp(-t / 0.0015))


def layer_growl(rng, n, P):
    t = np.arange(n) / SR
    f = P["gr_f1"] + (P["gr_f0"] - P["gr_f1"]) * np.exp(-t / (0.5 * P["gr_tau"]))
    f = f * wander(rng, n, 3.0, 0.02)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = rich(ph, f, P["gr_cut"], 1.0)                    # overtones lined up: a buzz you can count
    rate = P["gr_shake_hz"] * wander(rng, n, 1.5, 0.12)
    shake = 0.5 - 0.5 * np.cos(2 * np.pi * np.cumsum(rate) / SR)
    env = np.exp(-t / P["gr_tau"]) * (1 - np.exp(-t / 0.03)) * (1.0 - P["gr_shake"] * shake)
    return x * env


def layer_thump(rng, n, P):
    t = np.arange(n) / SR
    att = 1 - np.exp(-t / 0.001)
    out = np.zeros((2, n))
    fks = np.geomspace(P["th_flo"], P["th_fhi"], 7) * (1 + 0.05 * rng.standard_normal(7))
    for fk in fks:
        f = fk * (1.0 + 0.6 * np.exp(-t / (rng.uniform(0.03, 0.09) * (P["th_tau"] / 0.3) ** 0.5)))
        tau = P["th_tau"] * (fk / fks[0]) ** -0.45 * rng.uniform(0.8, 1.25)
        a = (fk / fks[0]) ** -0.8 * np.exp(rng.normal(0, 0.25))
        v = a * np.sin(2 * np.pi * np.cumsum(f) / SR + rng.uniform(0, 2 * np.pi)) * np.exp(-t / tau) * att
        gl, gr = pan_gains(0.0 if fk < 130 else rng.uniform(-0.3, 0.3))
        out[0] += v * gl
        out[1] += v * gr
    bp = band(P["th_flo"] * 0.6, P["th_fhi"] * 1.1, 4)
    common = rng.standard_normal(n)
    env = np.exp(-t / P["th_ntau"]) * att * wander(rng, n, 22.0, 0.35)
    mode_rms = np.sqrt(np.mean(out[:, :int(0.3 * SR)] ** 2))
    for ch in range(2):
        x = signal.sosfilt(bp, 0.9 * common + 0.4 * rng.standard_normal(n)) * env
        out[ch] += 0.8 * mode_rms * x / (np.sqrt(np.mean(x[:int(0.3 * SR)] ** 2)) + 1e-12)
    return out


def layer_bed(rng, n, P):
    t = np.arange(n) / SR
    out = np.zeros((2, n))
    nb = max(4, int(round(2 * np.log2(P["rb_fhi"] / P["rb_flo"]))))
    fcs = np.geomspace(P["rb_flo"], P["rb_fhi"], nb)
    bw = (fcs[1] / fcs[0]) ** 0.5
    common = rng.standard_normal(n)
    sides = (rng.standard_normal(n), rng.standard_normal(n))
    roll = wander(rng, n, P["rb_roll_hz"], 0.45)
    for fc in fcs:
        tau = P["rb_tau"] * (fc / fcs[0]) ** -0.5
        env = np.exp(-t / tau) * (1.0 - np.exp(-t / 0.004)) * roll
        wide = 0.6 * float(np.clip(np.log2(fc / 120.0) / 1.2, 0.0, 1.0))     # mono below 120 Hz
        bp = band(fc / bw, fc * bw, 4)
        for ch in range(2):
            src = np.sqrt(1.0 - wide) * common + np.sqrt(wide) * sides[ch]
            out[ch] += signal.sosfilt(bp, src) * env * (fc / fcs[0]) ** -0.30
    return out


def layer_tear(rng, n, P):
    """Brief. Returns (tone, rip), stereo (2, n), starting at the hit."""
    D = P["tr_dur"]
    m = min(n, int(D * SR))
    t = np.arange(m) / SR
    u = t / D
    env = np.exp(-t / (D / 2.8)) * np.clip((1.0 - u) / 0.2, 0, 1) * (1 - np.exp(-t / 0.0015))

    rate = P["tr_wr0"] * (P["tr_wr1"] / P["tr_wr0"]) ** u
    phw = 2 * np.pi * np.cumsum(rate) / SR
    wn = signal.sosfilt(sos("low", 30, 2), rng.standard_normal(m))
    wn /= np.std(wn) + 1e-12
    w = 0.8 * np.sin(phw) + 0.35 * wn
    semis = 12.0 * np.log2(P["tr_f1"] / P["tr_f0"]) * u ** 0.55 + P["tr_wdepth"] * w
    f = P["tr_f0"] * 2.0 ** (semis / 12.0)

    am_rate = P["tr_am0"] * (P["tr_am1"] / P["tr_am0"]) ** u * wander(rng, m, 12.0, 0.22)
    rough = 1.0 - 0.75 * (0.5 + 0.5 * np.sin(2 * np.pi * np.cumsum(am_rate) / SR)) ** 2
    tone = np.zeros((2, n))
    for ratio, gain, pan in ((1.0, 1.0, 0.0), (0.5, 0.7, 0.0), (1.4142, 0.45, -0.3), (2.0 ** (7.1 / 12), 0.3, 0.3)):
        fv = f * ratio
        v = gain * rich(2 * np.pi * np.cumsum(fv) / SR + rng.uniform(0, 2 * np.pi), fv, P["tr_lp"], 0.9,
                        phases=rng.uniform(0, 2 * np.pi, 16)) * env * rough
        gl, gr = pan_gains(pan)
        tone[0, :m] += v * gl
        tone[1, :m] += v * gr

    # rip: grains fast enough to fuse into one tearing texture, never separate ticks
    rip = np.zeros((2, n))
    gate = np.zeros(m)
    tt = 0.0
    while tt < D * 0.95:
        uu = tt / D
        crate = P["tr_c0"] * (P["tr_c1"] / P["tr_c0"]) ** uu
        i0 = int(tt * SR)
        fr = P["tr_formant"] * 2.0 ** (0.4 * rng.standard_normal()) * (1.0 - 0.3 * uu)
        tau = rng.uniform(0.003, 0.007)
        L = min(m - i0, int(6 * tau * SR))
        if L > 8:
            k = np.arange(L) / SR
            a = np.exp(rng.normal(0.0, 0.35))
            c = a * np.exp(-k / tau) * (0.6 * np.sin(2 * np.pi * fr * k + rng.uniform(0, 2 * np.pi))
                                        + 0.4 * rng.standard_normal(L))
            gl, gr = pan_gains(rng.uniform(-0.6, 0.6))
            rip[0, i0:i0 + L] += c * gl
            rip[1, i0:i0 + L] += c * gr
            gate[i0:i0 + L] += a * np.exp(-k / (2.5 * tau))
        tt += (1.0 / crate) * float(np.clip(1.0 + 0.3 * rng.standard_normal(), 0.5, 1.7))
    bp = band(P["tr_formant"] * 0.4, P["tr_formant"] * 2.6)
    for ch in range(2):
        rip[ch, :m] += 0.6 * signal.sosfilt(bp, rng.standard_normal(m)) * gate
        rip[ch, :m] *= env

    d = P["tr_drive"]
    lp = sos("low", P["tr_lp"], 4)
    tone = signal.sosfilt(lp, np.tanh(d * norm_peak(tone)) / np.tanh(d), axis=1)
    rip = signal.sosfilt(lp, np.tanh(d * norm_peak(rip)) / np.tanh(d), axis=1)
    return tone, rip


def make_ir(rng, P):
    """A low room: it keeps bass ringing and passes almost nothing above 1 kHz."""
    t60, pre = P["rv_t60"], P["rv_pre"]
    n = int(1.15 * t60 * SR)
    t = np.arange(n) / SR
    ir = np.zeros((2, n))
    common = rng.standard_normal(n)
    for lo, hi, tmul, g, wide in ((45, 160, 1.20, 1.0, 0.25), (160, 450, 0.80, 0.6, 0.8), (450, 1200, 0.40, 0.05, 1.0)):
        bp = band(lo, hi, 4)
        for ch in range(2):
            src = np.sqrt(1 - wide) * common + np.sqrt(wide) * rng.standard_normal(n)
            ir[ch] += g * signal.sosfilt(bp, src) * np.exp(-6.91 * t / (t60 * tmul))
    ir *= 1 - np.exp(-t / 0.012)
    ir = np.concatenate([np.zeros((2, int(pre * SR))), ir], axis=1)
    return ir / np.sqrt(np.mean(np.sum(ir ** 2, axis=1)))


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
    seed = int(round(3000 + 7919 * size)) if seed is None else seed
    rng = np.random.default_rng(seed)
    n0 = P["pre_frames"] * (SR // FPS)                 # the hit lands on this sample
    n = int(P["tail"] * SR)

    def mono2(x):
        return np.tile(x, (2, 1))

    tone, rip = layer_tear(rng, n, P)
    track = sub_track(rng, n, P)
    post = {
        "sub":       (norm_rms(mono2(layer_sub(rng, track, P))), P["g_sub"]),
        "bass":      (norm_rms(mono2(layer_bass(rng, track, P))), P["g_bass"]),
        "growl":     (norm_rms(mono2(layer_growl(rng, n, P)), 0.6), P["g_growl"]),
        "thump":     (norm_rms(layer_thump(rng, n, P)), P["g_thump"]),
        "bed":       (norm_rms(layer_bed(rng, n, P)), P["g_bed"]),
        "fronts":    (norm_rms(layer_fronts(rng, n, P)), P["g_fronts"]),
        "burst":     (norm_peak(layer_burst(rng, n, P)), P["g_burst"]),
        "tear_tone": (norm_rms(tone, P["tr_dur"]), P["g_tear_tone"]),
        "tear_rip":  (norm_rms(rip, P["tr_dur"]), P["g_tear_rip"]),
    }
    post = {k: v * db(g) for k, (v, g) in post.items()}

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

    # drive: the low band is pushed hard (density, grit); the little above it is left clean
    hit_rms = np.sqrt(np.mean(mix[:, n0:n0 + int(0.3 * SR)] ** 2))
    scale = db(P["bus_rms_db"]) / hit_rms
    mix = mix * scale
    stems = {k: v * scale for k, v in stems.items()}
    low = signal.sosfilt(sos("low", 300, 4), mix, axis=1)
    high = mix - low
    # only the low band is driven (density and grit where the weight is); the tear and the
    # crack above it pass clean, so the drive cannot turn them into fizz
    mix = np.tanh(1.5 * low) / 1.5 + high
    mix = np.tanh(1.25 * mix) / np.tanh(1.25)

    mix = signal.sosfilt(sos("high", 16, 2), mix, axis=1)
    mix = signal.sosfilt(sos("low", 3500, 4), mix, axis=1)        # nothing above the tear survives the drive

    # rattle: the whole low end shudders together. Applied after the drive, so the drive cannot
    # iron it flat. It starts just after the hit, so the hit itself stays solid.
    if P["rt_depth"] > 0:
        tt = np.maximum(np.arange(mix.shape[1]) - n0, 0) / SR
        rate = P["rt_hz"] * wander(rng, mix.shape[1], 1.2, 0.15)
        shudder = 0.5 - 0.5 * np.cos(2 * np.pi * np.cumsum(rate) / SR)
        shudder = 1.0 - P["rt_depth"] * shudder * (1 - np.exp(-tt / 0.15))
        lowband = signal.sosfilt(sos("low", 300, 4), mix, axis=1)
        mix = lowband * shudder + (mix - lowband)

    # after the tear there is only low end: fade to a dark copy so no fizz or tick can ride the tail
    dark = signal.sosfilt(sos("low", 600, 4), mix, axis=1)
    a_ = n0 + int(P["tr_dur"] * SR)
    b_ = a_ + int(0.15 * SR)
    c = np.zeros(mix.shape[1])
    c[a_:b_] = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, b_ - a_))
    c[b_:] = 1.0
    mix = (1.0 - c) * mix + c * dark
    fade = int(min(0.25 * n, 0.6 * SR))
    mix[:, -fade:] *= 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, fade))

    mix = norm_peak(mix) * db(-1.2)
    mix = limiter(mix, db(-1.2))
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
    ap.add_argument("--out", default="out_v3")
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
