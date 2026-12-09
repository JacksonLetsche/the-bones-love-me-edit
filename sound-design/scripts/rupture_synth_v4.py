#!/usr/bin/env python3
"""
rupture_synth_v4.py -- Paraspace rupture v4, fully procedural (no samples, no downloads).

DIRECTION (director, Dec 1 2026)
  on v1: too small and tinny. Wanted depth and presence; a slight descending suck-in lead-up,
         then the central crack and boom with the tear layered in, then residue.
  on v2: still lacks bass. Very bassy throughout, bone-rattling at the large end. No tinkling
         on the tail: a brief tear and little more.
  on v3 (heard on Sony headphones): melodic; it sounds like hitting a bass drum, not a sound
         effect. Worst on the fighter, somewhat on the escort.

WHAT v4 DOES ABOUT IT
  v3's low end was made of pitched voices: a falling sine with overtones, the same an octave
  up, a buzzing growl, and low modes that fell in pitch. A falling pitched tone with one clean
  decay is exactly how a kick drum is built. v4 has NO oscillators at all:
    * the boom is a ragged cluster of pressure pulses (no two arrive together) + low noise
    * the weight is low noise, 20 to 300 Hz, with an uneven, rolling decay
    * later, smaller pulses keep arriving in the tail, so it never falls away like a drum
    * the rattle is low noise broken up by irregular bursts, not a buzz at a fixed pitch
    * the lead-up and the tear are noise bands whose centre falls, not tones
  It keeps v3's balance: bass dominant, nothing but low end after the tear.

LAYERS
  lead        the suck-in: noise bands falling in pitch and swelling, then a vacuum
  crack       short, dark, ragged burst
  shock       the hit: a tight ragged cluster of pressure pulses
  body        low noise blooming just behind the hit, highs dying first, uneven
  rumble      the deepest noise, 20 to 75 Hz, long and rolling
  aftershock  smaller, duller pulses arriving through the tail
  rattle      low noise chopped by irregular bursts (larger hulls)
  tear        brief warbling rip: a noise band with a falling centre + fused grains
  space       large low room on everything except the lead and the rumble

SYNC
  Each file starts with the lead-up, a whole number of 24 fps frames (2000 samples per frame
  at 48 kHz). The hit is on that frame boundary:
      S 6 frames (0.250 s)   M 10 frames (0.4167 s)   L 16 frames (0.6667 s)
  Put that frame on the cut. The manifest records hit_sample for each file.

USAGE
  python3 rupture_synth_v4.py --preset all --out out_v4
  python3 rupture_synth_v4.py --size 0.91 --name rupture_radiance --out out_v4
  python3 rupture_synth_v4.py --preset all --stems --out out_v4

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
VERSION = "v4"

# ----------------------------------------------------------------------------------------
# Artistic controls. Three anchor columns: size 0.0 / 0.5 / 1.0.
# kind: "log" = geometric interpolation (times, frequencies, counts); "lin" = linear (dB etc).
# ----------------------------------------------------------------------------------------
ANCHORS = {
    # name            (small,   mid,    large,  kind)
    "pre_frames":     (6,       10,     16,     "lin"),   # lead-up length, whole frames at 24 fps
    "tail":           (2.2,     5.0,    10.0,   "log"),   # seconds after the hit
    "LEVEL_DB":       (-6.5,    -2.5,   0.0,    "lin"),   # relative output level across sizes
    "bus_rms_db":     (-1.0,    -1.5,   -2.5,   "lin"),   # level into the saturator (RMS, 300 ms after hit)

    # lead: the suck-in (noise only)
    "ld_gap":         (0.012,   0.020,  0.032,  "log"),   # vacuum before the hit, s
    "ld_curve":       (2.4,     2.6,    2.8,    "lin"),
    "ld_fhi":         (1300,    900,    600,    "log"),   # the band starts here, Hz
    "ld_flo":         (140,     100,    70,     "log"),   # ...and has fallen to here at the hit

    # crack
    "ck_tau":         (0.008,   0.012,  0.018,  "log"),
    "ck_lo":          (200,     180,    160,    "log"),
    "ck_hi":          (2400,    2200,   2000,   "log"),

    # shock: the hit itself, a ragged cluster of pressure pulses
    "sh_n":           (6,       10,     22,     "log"),
    "sh_spread":      (0.030,   0.060,  0.130,  "log"),   # s over which the cluster arrives
    "sh_len_near":    (0.013,   0.018,  0.024,  "log"),   # pulse length at the hit, s
    "sh_len_far":     (0.018,   0.028,  0.044,  "log"),
    "sh_lp_near":     (400,     400,    420,    "log"),
    "sh_lp_far":      (220,     180,    140,    "log"),

    # aftershock: smaller, duller pulses through the tail
    "af_n":           (4,       12,     44,     "log"),
    "af_t0":          (0.05,    0.08,   0.15,   "log"),
    "af_spread":      (0.35,    1.20,   3.00,   "log"),
    "af_len":         (0.020,   0.032,  0.050,  "log"),
    "af_lp":          (180,     150,    120,    "log"),

    # body: low noise blooming just behind the hit
    "bd_flo":         (45,      36,     30,     "log"),
    "bd_fhi":         (200,     185,    170,    "log"),
    "bd_tau":         (0.30,    0.62,   1.30,   "log"),   # decay of the lowest band, s
    "bd_att":         (0.005,   0.008,  0.012,  "log"),

    # how much harder the low noise hits at the hit itself, and how fast that settles
    "hit_emph":       (0.9,     0.9,    0.9,    "lin"),
    "hit_emph_t":     (0.07,    0.10,   0.14,   "log"),

    # rumble: the deepest noise
    "rb_flo":         (28,      23,     20,     "log"),
    "rb_fhi":         (110,     82,     72,     "log"),
    "rb_tau":         (0.45,    0.95,   1.80,   "log"),
    "rb_roll_hz":     (6.0,     3.5,    2.0,    "log"),

    # rattle: low noise chopped by irregular bursts
    "ra_rate":        (36.0,    30.0,   24.0,   "log"),   # bursts per second, on average
    "ra_tau":         (0.25,    0.70,   1.50,   "log"),
    "ra_lo":          (50,      44,     40,     "log"),
    "ra_hi":          (190,     175,    160,    "log"),

    # shudder: the whole low end trembles, unevenly (larger hulls)
    "rt_hz":          (14.0,    11.5,   9.5,    "log"),
    "rt_depth":       (0.00,    0.18,   0.40,   "lin"),

    # tear: brief
    "tr_dur":         (0.20,    0.30,   0.45,   "log"),
    "tr_f0":          (1150,    900,    700,    "log"),   # the rip's centre starts here, Hz
    "tr_f1":          (460,     360,    280,    "log"),   # ...and falls to here
    "tr_wr0":         (18.0,    16.0,   14.0,   "log"),   # warble rate at the hit, Hz
    "tr_wr1":         (12.0,    10.0,   9.0,    "log"),
    "tr_wdepth":      (2.2,     2.4,    2.6,    "lin"),   # semitones
    "tr_lp":          (2400,    2000,   1700,   "log"),
    "tr_am0":         (80,      68,     58,     "log"),   # ripping roughness, Hz
    "tr_am1":         (48,      40,     34,     "log"),
    "tr_c0":          (200,     170,    140,    "log"),   # rip grains/s: always fast enough to fuse
    "tr_c1":          (95,      80,     68,     "log"),

    # space: a low room
    "rv_t60":         (1.2,     2.4,    4.2,    "log"),
    "rv_pre":         (0.012,   0.020,  0.035,  "log"),
    "rv_wet_db":      (-8.0,    -7.0,   -6.0,   "lin"),

    # layer gains: RMS over the 300 ms after the hit, dB. Relative; the bus sets absolute level.
    "g_shock":        (-8.0,    -7.5,   -6.5,   "lin"),
    "g_body":         (-7.0,    -7.0,   -7.5,   "lin"),
    "g_rumble":       (-3.5,    -1.5,   0.5,    "lin"),
    "g_after":        (-17.0,   -13.0,  -11.0,  "lin"),   # RMS over its first second
    "g_rattle":       (-24.0,   -15.0,  -11.0,  "lin"),   # RMS over its first 600 ms
    "g_crack":        (-16.0,   -14.0,  -12.0,  "lin"),   # peak dB
    "g_tear_band":    (-21.0,   -21.0,  -21.0,  "lin"),
    "g_tear_rip":     (-25.0,   -25.0,  -25.0,  "lin"),
    "g_lead":         (-19.0,   -17.5,  -8.0,   "lin"),   # RMS of its loudest 60 ms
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
    for k in ("pre_frames", "sh_n", "af_n"):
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
    """One pressure pulse: instant rise, linear fall through zero, instant return. No pitch."""
    n = max(4, int(round(T * SR)))
    return np.linspace(1.0, -1.0, n) / np.sqrt(n / 3.0)


def wander(rng, n, hz, depth):
    m = signal.sosfilt(sos("low", hz, 2), rng.standard_normal(n))
    return np.exp(depth * m / (np.std(m) + 1e-12))


def swept_noise(rng, ph, B):
    """Noise in a band of half-width B Hz around a moving centre (ph = the centre's phase)."""
    z = rng.standard_normal(len(ph)) + 1j * rng.standard_normal(len(ph))
    z = signal.sosfilt(sos("low", B, 4), z)
    y = np.real(z * np.exp(1j * ph))
    return y / (np.std(y) + 1e-12)


def pulses(rng, n, t, amp, len_near, len_far, lp_near, lp_far, span, width):
    """Pressure pulses at times t (s). Later ones are longer, duller and wider."""
    sign = rng.choice([-1.0, 1.0], len(t))
    dist = np.clip(np.asarray(t) / max(span, 1e-6), 0.0, 1.0)
    pan = rng.uniform(-1, 1, len(t)) * width * (0.2 + 0.8 * dist)
    out = np.zeros((2, n))
    K = 5
    edges = np.linspace(0, 1, K + 1)
    for k in range(K):
        hi = dist <= edges[k + 1] if k == K - 1 else dist < edges[k + 1]
        sel = (dist >= edges[k]) & hi
        if not sel.any():
            continue
        frac = 0.5 * (edges[k] + edges[k + 1])
        idx = np.minimum((np.asarray(t)[sel] * SR).astype(int), n - 1)
        gl, gr = pan_gains(pan[sel])
        imp = np.zeros((2, n))
        np.add.at(imp[0], idx, np.asarray(amp)[sel] * sign[sel] * gl)
        np.add.at(imp[1], idx, np.asarray(amp)[sel] * sign[sel] * gr)
        y = signal.fftconvolve(imp, nwave(geo(len_near, len_far, frac))[None, :], mode="full", axes=1)[:, :n]
        out += signal.sosfilt(sos("low", geo(lp_near, lp_far, frac), 4), y, axis=1)
    return out


def band_decay(rng, n, flo, fhi, tau0, tau_exp, tilt, att, mod_lo, mod_hi=None, mono_below=120.0, width=0.6):
    """Half-octave noise bands, each with its own decay: higher bands die sooner."""
    t = np.arange(n) / SR
    out = np.zeros((2, n))
    nb = max(3, int(round(2 * np.log2(fhi / flo))))
    fcs = np.geomspace(flo, fhi, nb)
    bw = (fcs[1] / fcs[0]) ** 0.5
    common = rng.standard_normal(n)
    sides = (rng.standard_normal(n), rng.standard_normal(n))
    for fc in fcs:
        tau = tau0 * (fc / fcs[0]) ** tau_exp
        hi = float(np.clip(np.log2(fc / 90.0) / 1.5, 0.0, 1.0))
        mod = mod_lo if mod_hi is None else mod_lo ** (1.0 - hi) * mod_hi ** hi
        env = np.exp(-t / tau) * (1.0 - np.exp(-t / att)) * mod
        wide = width * float(np.clip(np.log2(fc / mono_below) / 1.2, 0.0, 1.0))
        bp = band(fc / bw, fc * bw, 4)
        for ch in range(2):
            src = np.sqrt(1.0 - wide) * common + np.sqrt(wide) * sides[ch]
            out[ch] += signal.sosfilt(bp, src) * env * (fc / fcs[0]) ** tilt
    return out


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

    def voice():
        return swept_noise(rng, ph, 0.07 * P["ld_fhi"]) + 0.8 * swept_noise(rng, ph, 0.20 * P["ld_fhi"])

    common, sides = voice(), (voice(), voice())
    width = (1.0 - u) ** 0.7
    out = np.zeros((2, n0))
    for ch in range(2):
        out[ch] = np.sqrt(1 - 0.85 * width) * common + np.sqrt(0.85 * width) * sides[ch]
    dark = signal.sosfilt(sos("low", 2.2 * P["ld_flo"], 4), out, axis=1)
    close = u ** 1.5
    out = (1.0 - close) * out + close * 2.0 * dark
    low = signal.sosfilt(band(35, 2.4 * P["ld_flo"], 4), rng.standard_normal(n0))     # bass arrives last
    out = out / (np.std(out) + 1e-12) + 1.3 * low / (np.std(low) + 1e-12) * u ** 0.6
    return out * env


def layer_crack(rng, n, P):
    m = min(n, int(0.3 * SR))
    t = np.arange(m) / SR
    out = np.zeros((2, n))
    common = rng.standard_normal(m)
    bp = band(P["ck_lo"], P["ck_hi"], 4)
    ragged = wander(rng, m, 70.0, 0.6)
    for ch in range(2):
        x = signal.sosfilt(bp, 0.85 * common + 0.5 * rng.standard_normal(m))
        out[ch, :m] = x * np.exp(-t / P["ck_tau"]) * ragged
    return out


def layer_shock(rng, n, P):
    k, spread = P["sh_n"], P["sh_spread"]
    t = spread * rng.random(k) ** 2.0
    amp = np.minimum(rng.lognormal(0.0, 0.5, k), 2.2) * (1.0 + t / (0.3 * spread)) ** -1.0
    t = np.concatenate([[0.0], t])                      # one pulse on the hit, the rest ragged behind it
    amp = np.concatenate([[2.2], amp])
    return pulses(rng, n, t, amp, P["sh_len_near"], P["sh_len_far"], P["sh_lp_near"], P["sh_lp_far"],
                  spread, 0.5)


def layer_aftershock(rng, n, P):
    k, spread = P["af_n"], P["af_spread"]
    t = P["af_t0"] + spread * rng.random(k) ** 1.6
    amp = np.minimum(rng.lognormal(0.0, 0.6, k), 2.5) * (1.0 + (t - P["af_t0"]) / (0.25 * spread)) ** -1.3
    return pulses(rng, n, t, amp, P["af_len"], 1.5 * P["af_len"], P["af_lp"], 0.7 * P["af_lp"],
                  P["af_t0"] + spread, 0.7)


def layer_body(rng, n, P):
    return band_decay(rng, n, P["bd_flo"], P["bd_fhi"], P["bd_tau"], -0.45, -0.40, P["bd_att"],
                      wander(rng, n, 5.0, 0.35), wander(rng, n, 20.0, 0.50))


def layer_rumble(rng, n, P):
    return band_decay(rng, n, P["rb_flo"], P["rb_fhi"], P["rb_tau"], -0.3, -0.10, 0.006,
                      wander(rng, n, P["rb_roll_hz"], 0.35), width=0.0)


def layer_rattle(rng, n, P):
    t = np.arange(n) / SR
    gate = np.zeros(n)
    tt = 0.03
    stop = min(P["tail"], 5.0 * P["ra_tau"])
    while tt < stop:
        L = int(rng.uniform(0.012, 0.026) * SR)
        i0 = int(tt * SR)
        if i0 + L < n:
            gate[i0:i0 + L] += np.exp(rng.normal(0.0, 0.45)) * np.hanning(L)
        tt += 0.3 / P["ra_rate"] + rng.exponential(0.7 / P["ra_rate"])     # never regular
    env = np.exp(-t / P["ra_tau"]) * (1 - np.exp(-t / 0.04)) * gate
    bp = band(P["ra_lo"], P["ra_hi"], 4)
    common = rng.standard_normal(n)
    out = np.zeros((2, n))
    for ch in range(2):
        out[ch] = signal.sosfilt(bp, 0.9 * common + 0.35 * rng.standard_normal(n)) * env
    return out


def layer_tear(rng, n, P):
    """Brief. A noise band whose centre falls and warbles, plus fused rip grains. No tone."""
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
    fc = P["tr_f0"] * 2.0 ** (semis / 12.0)
    ph = 2 * np.pi * np.cumsum(fc) / SR

    am_rate = P["tr_am0"] * (P["tr_am1"] / P["tr_am0"]) ** u * wander(rng, m, 12.0, 0.22)
    rough = 1.0 - 0.75 * (0.5 + 0.5 * np.sin(2 * np.pi * np.cumsum(am_rate) / SR)) ** 2

    def voice():
        return (swept_noise(rng, ph, 0.10 * P["tr_f0"]) + 0.7 * swept_noise(rng, ph, 0.24 * P["tr_f0"])
                + 0.4 * swept_noise(rng, 1.9 * ph, 0.22 * P["tr_f0"]))

    common, sides = voice(), (voice(), voice())
    bandl = np.zeros((2, n))
    for ch in range(2):
        bandl[ch, :m] = (0.8 * common + 0.6 * sides[ch]) * env * rough

    rip = np.zeros((2, n))
    gate = np.zeros(m)
    tt = 0.0
    fmean = np.sqrt(P["tr_f0"] * P["tr_f1"])
    while tt < D * 0.95:
        uu = tt / D
        crate = P["tr_c0"] * (P["tr_c1"] / P["tr_c0"]) ** uu
        i0 = int(tt * SR)
        tau = rng.uniform(0.003, 0.007)
        L = min(m - i0, int(6 * tau * SR))
        if L > 8:
            k = np.arange(L) / SR
            a = np.exp(rng.normal(0.0, 0.35))
            gate[i0:i0 + L] += a * np.exp(-k / (2.5 * tau))
        tt += (1.0 / crate) * float(np.clip(1.0 + 0.3 * rng.standard_normal(), 0.5, 1.7))
    bp = band(fmean * 0.5, fmean * 2.6, 4)
    for ch in range(2):
        rip[ch, :m] = signal.sosfilt(bp, rng.standard_normal(m)) * gate * env

    lp = sos("low", P["tr_lp"], 4)
    bandl = signal.sosfilt(lp, np.tanh(2.5 * norm_peak(bandl)) / np.tanh(2.5), axis=1)
    rip = signal.sosfilt(lp, np.tanh(2.5 * norm_peak(rip)) / np.tanh(2.5), axis=1)
    return bandl, rip


def make_ir(rng, P):
    """A low room: it keeps bass ringing and passes almost nothing above 450 Hz."""
    t60, pre = P["rv_t60"], P["rv_pre"]
    n = int(1.15 * t60 * SR)
    t = np.arange(n) / SR
    ir = np.zeros((2, n))
    common = rng.standard_normal(n)
    for lo, hi, tmul, g, wide in ((45, 160, 1.20, 1.0, 0.25), (160, 450, 0.80, 0.30, 0.8), (450, 1200, 0.40, 0.05, 1.0)):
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
    seed = int(round(4000 + 7919 * size)) if seed is None else seed
    rng = np.random.default_rng(seed)
    n0 = P["pre_frames"] * (SR // FPS)                 # the hit lands on this sample
    n = int(P["tail"] * SR)

    bandl, rip = layer_tear(rng, n, P)
    post = {
        "shock":      (norm_rms(layer_shock(rng, n, P)), P["g_shock"]),
        "body":       (norm_rms(layer_body(rng, n, P)), P["g_body"]),
        "rumble":     (norm_rms(layer_rumble(rng, n, P)), P["g_rumble"]),
        "aftershock": (norm_rms(layer_aftershock(rng, n, P), 1.0), P["g_after"]),
        "rattle":     (norm_rms(layer_rattle(rng, n, P), 0.6), P["g_rattle"]),
        "crack":      (norm_peak(layer_crack(rng, n, P)), P["g_crack"]),
        "tear_band":  (norm_rms(bandl, P["tr_dur"]), P["g_tear_band"]),
        "tear_rip":   (norm_rms(rip, P["tr_dur"]), P["g_tear_rip"]),
    }
    post = {k: v * db(g) for k, (v, g) in post.items()}

    # the low noise is at its hardest on the hit and settles from there, so the hit is the
    # loudest moment and everything falls away from it
    emph = 1.0 + P["hit_emph"] * np.exp(-np.arange(n) / (P["hit_emph_t"] * SR))
    for k in ("body", "rumble"):
        post[k] = post[k] * emph

    send = sum(v for k, v in post.items() if k != "rumble")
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

    # drive: only the low band is pushed (density and grit where the weight is). Driving noise
    # only makes more noise, never a tone. The tear and the crack above it pass clean.
    hit_rms = np.sqrt(np.mean(mix[:, n0:n0 + int(0.3 * SR)] ** 2))
    scale = db(P["bus_rms_db"]) / hit_rms
    mix = mix * scale
    stems = {k: v * scale for k, v in stems.items()}
    low = signal.sosfilt(sos("low", 240, 4), mix, axis=1)
    high = mix - low
    low = signal.sosfilt(sos("low", 260, 4), np.tanh(1.8 * low) / 1.8, axis=1)   # keep the drive's by-products low too
    mix = low + high
    mix = np.tanh(1.5 * mix) / np.tanh(1.5)

    mix = signal.sosfilt(sos("high", 16, 2), mix, axis=1)
    mix = signal.sosfilt(sos("low", 3500, 4), mix, axis=1)        # nothing above the tear survives the drive

    # shudder: the whole low end trembles together, unevenly, starting just after the hit
    if P["rt_depth"] > 0:
        tt = np.maximum(np.arange(mix.shape[1]) - n0, 0) / SR
        rate = P["rt_hz"] * wander(rng, mix.shape[1], 1.2, 0.25)
        shudder = 0.5 - 0.5 * np.cos(2 * np.pi * np.cumsum(rate) / SR)
        shudder = 1.0 - P["rt_depth"] * shudder * (1 - np.exp(-tt / 0.15))
        lowband = signal.sosfilt(sos("low", 260, 4), mix, axis=1)
        mix = lowband * shudder + (mix - lowband)

    # after the tear there is only low end: fade to a dark copy so no fizz or tick can ride the tail
    dark = signal.sosfilt(sos("low", 300, 4), mix, axis=1)
    a_ = n0 + int(P["tr_dur"] * SR)
    b_ = a_ + int(0.15 * SR)
    c = np.zeros(mix.shape[1])
    c[a_:b_] = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, b_ - a_))
    c[b_:] = 1.0
    mix = (1.0 - c) * mix + c * dark

    # the vacuum before the hit is real silence: the filters above must not smear the lead into it
    g0 = n0 - int(P["ld_gap"] * SR)
    gf = int(0.007 * SR)
    mix[:, g0 - gf:g0] *= 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, gf))
    mix[:, g0:n0] = 0.0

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
    ap.add_argument("--out", default="out_v4")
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
