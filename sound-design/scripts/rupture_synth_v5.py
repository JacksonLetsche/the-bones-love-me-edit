#!/usr/bin/env python3
"""
rupture_synth_v5.py -- Paraspace rupture v5: the boom is built from RECORDINGS.

DIRECTION (director, Dec 1 2026)
  on v1: too small and tinny. Wanted depth and presence; a slight descending suck-in lead-up,
         then the central crack and boom with the tear layered in, then residue.
  on v2: still lacks bass. Very bassy throughout, bone-rattling at the large end. No tinkling
         on the tail: a brief tear and little more.
  on v3 (heard on Sony headphones): melodic; it sounds like hitting a bass drum, not a sound
         effect. Worst on the fighter, somewhat on the escort.
  after v4: approved building the boom from recorded sources in the SFX Library folder.

WHAT v5 DOES
  v1 to v4 made every sound from maths. v5 makes none of it that way. Every layer starts as a
  real recording from the director's SFX Library (Sonniss GDC 2024 and 2026 bundles):
    * the hit is a tank mine and an RPG going off, a few milliseconds apart
    * the body is a recorded explosion and two different howitzer shots (one each side)
    * the thunder is a real thunder crash (canon: "a single crash of thunder")
    * the crack is a .50 calibre rifle shot heard from 65 m behind
    * the aftershocks are fireworks bursts and further howitzer shots, darkened
    * the rumble is the low end of a long explosion recording
    * the rattle is a metal rail pack shaking, recorded through the structure
    * the tear is cotton being ripped, slowed so it falls in pitch (canon: "a brief,
      warbling, tearing note")
    * the lead-up is a wind gust, a deep fire whoosh and the mine's own tail played
      backwards, all slowing down as they swell, so the pitch falls into the vacuum
  The script cuts, slows, filters, layers and levels the recordings, overdrives the low end
  moderately for density, and sets how fast the whole boom dies away. Size works the way it
  does in the world: a bigger hull is the same event played slower, lower and longer, with
  more thunder, more rumble and more rattle.

  No layer is an oscillator, and no source with a pitch or a ring was used (the library's
  trailer booms, bass drops and metal hits were measured and left out for that reason). Two
  slow control wobbles are kept from v4: the shudder of the low end on larger hulls, and the
  warble in the tear's playback speed.

LAYERS (stems)
  lead        the suck-in, then a vacuum
  punch       tank mine + RPG: the hit itself
  body        explosion + two howitzer shots, just behind the hit
  thunder     thunder crash; on large hulls it rolls on
  crack       rifle shot, darkened (quiet: the tear leads the upper band)
  tear        cotton rip, brief, falling in pitch
  rumble      the deepest layer, long
  aftershock  smaller, duller blasts arriving through the tail
  rattle      rail pack shudder (larger hulls)

SYNC
  Each file starts with the lead-up, a whole number of 24 fps frames (2000 samples per frame
  at 48 kHz). The hit is on that frame boundary:
      S 6 frames (0.250 s)   M 10 frames (0.4167 s)   L 16 frames (0.6667 s)
  Put that frame on the cut. The manifest records hit_sample for each file.

USAGE
  python3 rupture_synth_v5.py --library "/path/to/SFX Library" --preset all --out out_v5
  python3 rupture_synth_v5.py --library "..." --size 0.91 --name rupture_radiance --out out_v5
  python3 rupture_synth_v5.py --library "..." --preset all --stems --out out_v5
  (--library can be left out if the environment variable RUPTURE_SFX_LIBRARY is set, or if
  the library is at the default path below.)

Requires: Python 3.10+, numpy, scipy, and the thirteen library files listed in SOURCES.
Deterministic for a given --size and --seed and the same source files (checked by SHA-256).

LICENCE NOTE
  The sources are from the Sonniss #GameAudioGDC bundles. Their licence allows use and
  modification in personal and commercial projects without attribution, and forbids
  reselling the sounds as they come or claiming authorship of the original recordings. It
  also has a clause headed "No AI training or usage"; its text forbids using the sounds to
  train or develop AI. This script trains nothing: it cuts, slows and filters audio files.
  Whether that heading reaches an AI assistant doing the editing is the licensee's call, and
  is flagged in the sound design notes. The source list below keeps the origin of every
  layer on record.
"""
import argparse
import hashlib
import json
import os
import struct
import wave
from fractions import Fraction

import numpy as np
from scipy import signal
from scipy.ndimage import minimum_filter1d, uniform_filter1d

SR = 48000
FPS = 24
VERSION = "v5"
DEFAULT_LIBRARY = os.environ.get("RUPTURE_SFX_LIBRARY", "SFX Library")

# ----------------------------------------------------------------------------------------
# Sources. Path inside the SFX Library, SHA-256 of the file the timings were measured on.
# ----------------------------------------------------------------------------------------
_B24 = "Sonniss.com-GDC2024-GameAudioBundle"
_B26 = "Sonniss.com-GDC2026-GameAudioBundle"
SOURCES = {
    "mine": (_B24 + "6of9/Pole Position - The Warfare 2 Library/"
             "Tank Mine - EXPLOSION - Mounted on Metal Beam - DISTANT - AMBEO BLD.wav",
             "f3db92bcd0ed21c394bcfcf5084a81281c251f969d1eb1ea31304f7837db3caf"),
    "rpg": (_B24 + "6of9/Pole Position - The Warfare 2 Library/"
            "RPG - FIRING AND IMPACT - Through Car Roof Hit Metal - XY - MKH8040.wav",
            "5b384bc95f6c99384eab3140e4c0ab28fbb5102723aec9ad9b7f3a3df8e9e6c5"),
    "howitzer": (_B24 + "6of9/Pole Position - The Warfare 2 Library/"
                 "Haubits FH77 Howitzer - FIRING - Multiple Shots 2 - FRONT - MKH8060.wav",
                 "9c26f17c78dbafc9f5fe316ed2c5bcc6cda7fdf48358dac9839aef4ab053551c"),
    "rifle": (_B24 + "5of9/Pole Position - Lynx 50 Cal Sniper Rifle/"
              "Lynx 50 - FIRING - Take 1 - 65m Behind - ORTF - CM3.wav",
              "d81ab062a33a71e3a92d1e113b3c181af9f4b333857bf332b5bd62475c87b698"),
    "explosion": (_B24 + "1of9/DavidDumais - Explosion SFX Pack/"
                  "EXPLReal_Medium Realistic Explosion 15_DDUMAIS_NONE.wav",
                  "73da9118e5353260a1711f59f9ff4d4ff28aa1355fcb8e5ef571829efced8cbf"),
    "longblast": (_B24 + "1of9/DavidDumais - Explosion SFX Pack/"
                  "EXPLDsgn_Nuclear Explosion 07_DDUMAIS_NONE.wav",
                  "17f2f472c29bbab97d83908fbd2062a936880b20426f94f9948a840c906e1d9a"),
    "thunder": (_B26 + "2of5/Epic Stock Media - Public Spaces - Storms Lakes Parks and Rural Nature Exteriors/"
                "STORM_Texas Rain Thunder Initial Crash Boom Storm 01 Clap Lightning_ESM_CPS.wav",
                "f2ae2e6e3ffbeb7fecd5d9cdf2feee67cdc3a5c8d564cab96f28e5808ae5d638"),
    "fireworks": (_B26 + "3of5/Ivo Vicic - Fireworks FX/"
                  "13 Fireworks_powerful explosions_multiples in a row_near.wav",
                  "96952124daaccbe6ce1abb7cd11035dc6e937dd885543e2c8e3c733e05218aba"),
    "rails": (_B24 + "8of9/The Soundcatcher - Seismic Activities/"
              "Metal_Rails_Pack_Rumble_Rattle_Shake_Vibrate_Debris_Mkh8040_Seismic_Activities_03.Wav",
              "1f4088ce3c44df16f7bae722087c0f64c12cc4e8cafee3dee2f5ae0733ed9fce"),
    "gust": (_B24 + "6of9/Rescopic Sound - Distinct Whooshes/"
             "WHSH_Airy-Whoosh Wind Gust 11_RSCPC_DW.wav",
             "f9962cafc521ee7a7c745eb2ca9175a66f2db08384381eac2f84aa4218b20298"),
    "growl": (_B26 + "2of5/Epic Stock Media - Elemental Mutation Whooshes and Impacts/"
              "FIREWhsh_Whoosh Fire Deep Growl Monster Saturated Crisp 03_ESM_EMWI.wav",
              "344c8a9a31205fd5842feea827a491d89528f7db1ee5b1ffd4a3a018e23395ef"),
    "rip_long": (_B24 + "2of9/InMotionAudio - Torn T-Shirt/"
                 "CLOTHRip_CottonRips44_InMotionAudio_TornTShirt.wav",
                 "daf277ae0255ac7e4a09e432aba30ce6bbb497d3f2bcd1635bece3dda354ad0b"),
    "rip_short": (_B24 + "2of9/InMotionAudio - Torn T-Shirt/"
                  "CLOTHRip_CottonRips13_InMotionAudio_TornTShirt.wav",
                  "376a2dbf2e38b5460b912f61b4e930dd6fbeb4a0d087a993307a06fdcd5726c1"),
}

# Where each event starts in its file, in seconds (measured; see survey5.py / onsets5.py).
EVENT = {
    "mine": 0.8467,          # the blast arrives
    "rpg": 0.3134,
    "rifle": 0.2790,         # shot 1
    "howitzer_a": 0.1068,    # shot 1
    "howitzer_b": 29.7934,   # shot 2
    "explosion": 0.0139,
    "howitzer_c": 133.4406,  # shots 5 and 6 (aftershocks)
    "howitzer_d": 164.5787,
    "fireworks_a": 2.6482,   # four separate bursts (aftershocks)
    "fireworks_b": 8.0438,
    "fireworks_c": 14.1460,
    "fireworks_d": 18.3421,
    "thunder": 3.3150,       # the main crash (the file opens with rain and a pre-rumble)
    "longblast": 0.60,       # steady section
    "rails": 3.0,
    "gust_peak": 1.30,       # the lead-up reads backwards from these points
    "growl_peak": 0.62,
    "rip_long": 0.030,
    "rip_short": 0.070,
}

# ----------------------------------------------------------------------------------------
# Artistic controls. Three anchor columns: size 0.0 / 0.5 / 1.0.
# kind: "log" = geometric interpolation (times, frequencies, speeds); "lin" = linear (dB etc).
# ----------------------------------------------------------------------------------------
ANCHORS = {
    # name            (small,   mid,    large,  kind)
    "pre_frames":     (6,       10,     16,     "lin"),   # lead-up length, whole frames at 24 fps
    "tail":           (2.2,     5.0,    10.0,   "log"),   # seconds after the hit
    "LEVEL_DB":       (-7.1,    -3.1,   0.0,    "lin"),   # relative output level across sizes
    "bus_rms_db":     (-2.0,    -2.0,   1.0,    "lin"),   # level into the saturator (RMS, 300 ms after hit)

    # size: the same event, played slower for a bigger hull (1.0 = as recorded)
    "speed":          (0.95,    0.78,   0.62,   "log"),
    "spread":         (0.016,   0.034,  0.070,  "log"),   # s over which the blasts arrive

    # lead: the suck-in
    "ld_gap":         (0.012,   0.020,  0.032,  "log"),   # vacuum before the hit, s
    "ld_curve":       (1.8,     2.0,    2.2,    "lin"),
    "ld_s0":          (1.50,    1.35,   1.20,   "log"),   # playback speed at the start ...
    "ld_s1":          (0.62,    0.52,   0.42,   "log"),   # ... and at the vacuum: the pitch falls
    "ld_fhi":         (2200,    1700,   1300,   "log"),   # a lowpass closes from here ...
    "ld_flo":         (260,     200,    150,    "log"),   # ... to here

    # crack: rifle shot
    "ck_speed":       (0.80,    0.62,   0.50,   "log"),
    "ck_len":         (0.20,    0.30,   0.45,   "log"),
    "ck_lp":          (2600,    2100,   1700,   "log"),

    # punch + body: lowpass and how fast they are made to die away
    "bm_lp":          (480,     380,    300,    "log"),
    "bm_tau":         (0.50,    1.00,   2.10,   "log"),

    # aftershock: smaller, duller blasts arriving through the tail (fireworks bursts and
    # further howitzer shots), so the boom never falls away in one clean line like a drum
    "af_n":           (4,       9,      20,     "log"),
    "af_t0":          (0.07,    0.10,   0.16,   "log"),
    "af_spread":      (0.40,    1.20,   3.00,   "log"),
    "af_lp":          (260,     210,    170,    "log"),

    # thunder
    "th_speed":       (1.00,    0.85,   0.72,   "log"),
    "th_lp":          (430,     360,    300,    "log"),
    "th_tau":         (0.45,    1.20,   3.00,   "log"),

    # shape: how fast the whole boom dies away. The recordings supply the texture; this sets
    # the overall slope, so the weight holds on after the crack and then falls steadily.
    "fall20":         (0.95,    1.75,   3.0,    "log"),   # seconds for the body to fall 20 dB
    "hold":           (0.05,    0.15,   0.35,   "log"),   # seconds the body holds before it starts to fall
    "body_lift":      (0.5,     -1.0,   -1.5,   "lin"),   # dB: how hard the body is held up against the hit

    # roll: irregular dips in the body after the hit, the way thunder rolls
    "roll_hz":        (9.0,     6.5,    4.5,    "log"),   # how fast the dips come
    "roll_db":        (5.5,     4.0,    4.0,    "lin"),   # how deep a typical dip is

    # weight: a broad lift around the bass the ear hears as "bass" (not just the sub it feels)
    "eq_hz":          (140,     118,    95,     "log"),
    "eq_db":          (7.0,     7.5,    8.5,    "lin"),

    # darkness
    "dark_db":        (-2.5,    -2.5,   -2.0,   "lin"),   # everything above 320 Hz, after the drive
    "dark_fade":      (0.10,    0.12,   0.15,   "log"),   # s over which the tail goes fully dark after the tear

    # how much harder the low end hits at the hit itself, and how fast that settles
    "hit_emph":       (0.7,     0.6,    0.5,    "lin"),
    "hit_emph_t":     (0.07,    0.10,   0.14,   "log"),

    # rumble: the deepest layer
    "rb_speed":       (0.90,    0.72,   0.55,   "log"),
    "rb_lp":          (140,     115,    100,    "log"),
    "rb_tau":         (0.45,    0.95,   1.80,   "log"),

    # rattle: rail pack shudder, broken into irregular bursts
    "ra_speed":       (0.90,    0.75,   0.62,   "log"),
    "ra_rate":        (36.0,    30.0,   24.0,   "log"),   # bursts per second, on average
    "ra_tau":         (0.25,    0.70,   1.50,   "log"),
    "ra_lo":          (45,      40,     36,     "log"),
    "ra_hi":          (190,     175,    160,    "log"),

    # shudder: the whole low end trembles, unevenly (larger hulls)
    "rt_hz":          (14.0,    11.5,   9.5,    "log"),
    "rt_depth":       (0.00,    0.18,   0.40,   "lin"),

    # tear: brief
    "tr_dur":         (0.20,    0.30,   0.45,   "log"),
    "tr_s0":          (0.36,    0.30,   0.25,   "log"),   # playback speed at the hit ...
    "tr_s1":          (0.17,    0.14,   0.115,  "log"),   # ... and at the end: the rip falls in pitch
    "tr_wr0":         (18.0,    16.0,   14.0,   "log"),   # warble rate at the hit, Hz ...
    "tr_wr1":         (12.0,    10.0,   9.0,    "log"),   # ... and at the end
    "tr_wdepth":      (2.2,     2.4,    2.6,    "lin"),   # warble depth, semitones
    "tr_close":       (0.40,    0.40,   0.40,   "lin"),   # the lowpass closes to this fraction of tr_lp
    "tr_hp":          (240,     200,    170,    "log"),
    "tr_lp":          (1900,    1600,   1350,   "log"),

    # layer gains, dB. RMS over the 300 ms after the hit unless noted. Relative; the bus sets
    # the absolute level.
    "g_punch":        (-6.5,    -7.5,   -7.5,   "lin"),
    "g_body":         (-7.0,    -6.0,   -4.5,   "lin"),
    "g_thunder":      (-7.0,    -5.0,   -1.5,   "lin"),
    "g_rumble":       (-2.5,    0.5,    4.5,    "lin"),
    "g_after":        (-13.0,   -11.5,  -10.0,  "lin"),   # RMS over its first second
    "g_rattle":       (-26.0,   -16.0,  -12.0,  "lin"),   # RMS over its first 600 ms
    "g_crack":        (-17.5,   -17.5,  -15.5,  "lin"),   # RMS over its first 50 ms
    "g_tear":         (-10.5,   -12.5,  -13.5,  "lin"),   # RMS over its length
    "g_lead":         (-12.0,   -9.0,   -5.5,   "lin"),   # RMS of its loudest 60 ms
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
    p["pre_frames"] = int(round(p["pre_frames"]))
    p["af_n"] = int(round(p["af_n"]))
    return p


# ----------------------------------------------------------------------------------------
# reading the library. Files are data: nothing in them is executed, metadata is skipped.
# ----------------------------------------------------------------------------------------
class Library:
    def __init__(self, root, check_hash=True):
        self.root = root
        self.check_hash = check_hash
        self._hdr = {}
        self._cache = {}
        self.used = {}

    def path(self, key):
        return os.path.join(self.root, SOURCES[key][0])

    def header(self, key):
        if key in self._hdr:
            return self._hdr[key]
        p = self.path(key)
        if not os.path.isfile(p):
            raise SystemExit("Source file not found:\n  %s\nPoint --library at the SFX Library folder." % p)
        h = hashlib.sha256()
        with open(p, "rb") as fh:
            for blk in iter(lambda: fh.read(1 << 20), b""):
                h.update(blk)
        digest = h.hexdigest()
        if self.check_hash and digest != SOURCES[key][1]:
            raise SystemExit("Source file differs from the one v5 was built on (timings may not match):\n  %s\n"
                             "Run with --no-hash-check to use it anyway." % p)
        with open(p, "rb") as fh:
            head = fh.read(12)
            if len(head) < 12 or head[:4] != b"RIFF" or head[8:12] != b"WAVE":
                raise SystemExit("Not a WAV file: %s" % p)
            fmt = None
            off = size = None
            while True:
                ck = fh.read(8)
                if len(ck) < 8:
                    break
                cid, csz = ck[:4], struct.unpack("<I", ck[4:])[0]
                if cid == b"fmt ":
                    if not 16 <= csz <= 1024:
                        raise SystemExit("Bad format chunk: %s" % p)
                    fmt = fh.read(csz)
                elif cid == b"data":
                    off, size = fh.tell(), csz
                    break
                else:
                    fh.seek(csz, 1)
                if csz % 2:
                    fh.seek(1, 1)
        if fmt is None or off is None:
            raise SystemExit("Missing audio data: %s" % p)
        tag, ch, sr, _, align, bits = struct.unpack("<HHIIHH", fmt[:16])
        if tag == 0xFFFE and len(fmt) >= 26:
            tag = struct.unpack("<H", fmt[24:26])[0]
        size = min(size, os.path.getsize(p) - off)
        if not (1 <= ch <= 16 and 8000 <= sr <= 384000 and align > 0 and tag in (1, 3)):
            raise SystemExit("Unsupported WAV layout: %s" % p)
        hd = {"tag": tag, "ch": ch, "sr": sr, "align": align, "bps": align // ch, "bits": bits,
              "off": off, "frames": size // align}
        self._hdr[key] = hd
        self.used[key] = {"file": SOURCES[key][0], "sha256": digest, "sample_rate": sr,
                          "channels": ch, "bits": bits}
        return hd

    def seg(self, key, t0, t1):
        """Source seconds t0..t1 as a (2, n) float array at 48 kHz. Zero beyond the file's end."""
        ck = (key, round(t0, 6), round(t1, 6))
        if ck in self._cache:
            return self._cache[ck]
        hd = self.header(key)
        sr = hd["sr"]
        pad = int(0.03 * sr)
        a, b = int(round(t0 * sr)), int(round(t1 * sr))
        fa = max(0, a - pad)
        fb = min(hd["frames"], b + pad)
        nwant = int(round((t1 - t0) * SR))
        if fb <= fa:
            return np.zeros((2, nwant))
        with open(self.path(key), "rb") as fh:
            fh.seek(hd["off"] + fa * hd["align"])
            raw = np.frombuffer(fh.read((fb - fa) * hd["align"]), dtype=np.uint8)
        raw = raw[:len(raw) // hd["align"] * hd["align"]]
        bps, tag = hd["bps"], hd["tag"]
        if tag == 3 and bps == 4:
            x = raw.view("<f4").astype(np.float64)
        elif tag == 3 and bps == 8:
            x = raw.view("<f8").astype(np.float64)
        elif tag == 1 and bps == 2:
            x = raw.view("<i2").astype(np.float64) / 32768.0
        elif tag == 1 and bps == 3:
            v = raw.reshape(-1, 3).astype(np.int32)
            v = v[:, 0] | (v[:, 1] << 8) | (v[:, 2] << 16)
            x = np.where(v >= 1 << 23, v - (1 << 24), v).astype(np.float64) / 8388608.0
        elif tag == 1 and bps == 4:
            x = raw.view("<i4").astype(np.float64) / 2147483648.0
        else:
            raise SystemExit("Unsupported sample format in %s" % self.path(key))
        x = np.nan_to_num(x.reshape(-1, hd["ch"]).T, nan=0.0, posinf=0.0, neginf=0.0)
        x = np.vstack([x[0], x[0]]) if hd["ch"] == 1 else x[:2]
        if sr != SR:
            fr = Fraction(SR, sr)
            x = signal.resample_poly(x, fr.numerator, fr.denominator, axis=1)
        drop = int(round((a - fa) * SR / sr))
        x = x[:, drop:drop + nwant]
        if x.shape[1] < nwant:
            x = np.concatenate([x, np.zeros((2, nwant - x.shape[1]))], axis=1)
        self._cache[ck] = x
        return x


# ----------------------------------------------------------------------------------------
# helpers
# ----------------------------------------------------------------------------------------
def db(x):
    return 10.0 ** (x / 20.0)


def sos(kind, fc, order=2):
    return signal.butter(order, fc, kind, fs=SR, output="sos")


def band(lo, hi, order=2):
    return signal.butter(order, [lo, min(hi, 0.45 * SR)], "band", fs=SR, output="sos")


def filt(s, x):
    return signal.sosfilt(s, x, axis=-1)


def bell(x, fc, gain_db, q=0.7):
    """A broad lift (or dip) centred on fc."""
    A = 10.0 ** (gain_db / 40.0)
    w = 2 * np.pi * fc / SR
    al = np.sin(w) / (2 * q)
    b = np.array([1 + al * A, -2 * np.cos(w), 1 - al * A])
    a = np.array([1 + al / A, -2 * np.cos(w), 1 - al / A])
    return signal.lfilter(b / a[0], a / a[0], x, axis=-1)


def norm_peak(x):
    pk = np.max(np.abs(x))
    return x / pk if pk > 0 else x


def norm_rms(x, win=0.3):
    m = min(x.shape[-1], int(win * SR))
    r = np.sqrt(np.mean(x[..., :m] ** 2))
    return x / r if r > 0 else x


def wander(rng, n, hz, depth):
    m = signal.sosfilt(sos("low", hz, 2), rng.standard_normal(n))
    return np.exp(depth * m / (np.std(m) + 1e-12))


def warp(x, pos):
    """Read x (channels, N) at fractional sample positions pos (M,). Smooth (Catmull-Rom)
    interpolation; silence outside the recording. This is how a recording is slowed down."""
    n = x.shape[-1]
    i = np.floor(pos).astype(np.int64)
    f = pos - i

    def at(k):
        j = i + k
        ok = (j >= 0) & (j < n)
        return np.where(ok, x[..., np.clip(j, 0, n - 1)], 0.0)

    p0, p1, p2, p3 = at(-1), at(0), at(1), at(2)
    return p1 + 0.5 * f * (p2 - p0 + f * (2 * p0 - 5 * p1 + 4 * p2 - p3 + f * (3 * (p1 - p2) + p3 - p0)))


def play(lib, key, t0, n, speed, src_max=None, fade_in=0.0005, fade_out=0.08):
    """n output samples of source `key` from t0 seconds, at a constant speed.
    src_max limits how many source seconds are used; the end is faded."""
    need = n * speed / SR + 0.02
    if src_max is not None:
        need = min(need, src_max)
    x = lib.seg(key, t0, t0 + need)
    y = warp(x, np.arange(n) * speed)
    m = min(n, int(need * SR / speed))
    fi = max(2, int(fade_in * SR))
    fo = max(2, min(m, int(fade_out * SR)))
    y[:, :fi] *= np.linspace(0.0, 1.0, fi)
    y[:, m - fo:m] *= 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, fo))
    y[:, m:] = 0.0
    return y


def shelf(x, fc, gain_db):
    """Turn everything above fc up or down by gain_db (a gentle high shelf)."""
    A = 10.0 ** (gain_db / 40.0)
    w = 2 * np.pi * fc / SR
    al = np.sin(w) / 2 * np.sqrt(2.0)
    c = np.cos(w)
    b = np.array([A * ((A + 1) + (A - 1) * c + 2 * np.sqrt(A) * al), -2 * A * ((A - 1) + (A + 1) * c),
                  A * ((A + 1) + (A - 1) * c - 2 * np.sqrt(A) * al)])
    a = np.array([(A + 1) - (A - 1) * c + 2 * np.sqrt(A) * al, 2 * ((A - 1) - (A + 1) * c),
                  (A + 1) - (A - 1) * c - 2 * np.sqrt(A) * al])
    return signal.lfilter(b / a[0], a / a[0], x, axis=-1)


def balance(x, win=None):
    """Give both sides the same energy (measured over the first `win` seconds) without
    changing what each side carries."""
    m = x.shape[1] if win is None else min(x.shape[1], int(win * SR))
    l = np.sqrt(np.mean(x[0, :m] ** 2)) + 1e-12
    r = np.sqrt(np.mean(x[1, :m] ** 2)) + 1e-12
    g = np.sqrt(r / l)
    return np.vstack([x[0] * g, x[1] / g])


def delay(x, seconds):
    d = int(round(seconds * SR))
    if d <= 0:
        return x
    y = np.zeros_like(x)
    y[:, d:] = x[:, :x.shape[1] - d]
    return y


def decay(n, tau):
    return np.exp(-np.arange(n) / (tau * SR))


# ----------------------------------------------------------------------------------------
# layers. Everything except `lead` is written from the hit (index 0 = the hit).
# ----------------------------------------------------------------------------------------
def layer_crack(lib, rng, n, P):
    """Rifle shot. The single-sample spike is rounded off so it cannot read as a click."""
    y = play(lib, "rifle", EVENT["rifle"], n, P["ck_speed"], src_max=P["ck_len"] * P["ck_speed"] + 0.02,
             fade_out=0.6 * P["ck_len"])
    y = np.tanh(4.0 * norm_peak(y)) / np.tanh(4.0)
    return filt(sos("low", P["ck_lp"], 2), filt(sos("high", 140, 2), y))


def layer_punch(lib, rng, n, P):
    """The hit itself: tank mine on the frame, RPG a few ms behind it."""
    sp = P["speed"]
    mine = norm_rms(play(lib, "mine", EVENT["mine"], n, sp, src_max=4.2, fade_out=0.8), 0.15)
    rpg = norm_rms(play(lib, "rpg", EVENT["rpg"], n, 0.9 * sp, src_max=0.25, fade_out=0.07), 0.08)
    y = mine + 0.7 * delay(rpg, 0.30 * P["spread"])
    return filt(sos("low", P["bm_lp"], 4), y) * decay(n, P["bm_tau"])


def layer_body(lib, rng, n, P):
    """Explosion and two howitzer shots, arriving raggedly behind the hit. The howitzer is
    read from where its low end has built, so its weight lands near the hit, not late."""
    sp = P["speed"]
    ex = norm_rms(play(lib, "explosion", EVENT["explosion"], n, sp, fade_out=0.3), 0.3)
    ha = norm_rms(play(lib, "howitzer", EVENT["howitzer_a"] + 0.13, n, sp, src_max=6.0, fade_in=0.008, fade_out=1.0), 0.3)
    hb = norm_rms(play(lib, "howitzer", EVENT["howitzer_b"] + 0.13, n, sp, src_max=6.0, fade_in=0.008, fade_out=1.0), 0.3)
    s = P["spread"]
    how = np.zeros((2, n))
    a = delay(ha, 0.55 * s)
    b = delay(hb, 1.00 * s)
    how[0] = 0.85 * a[0] + 0.45 * b[0]
    how[1] = 0.45 * a[1] + 0.85 * b[1]
    y = delay(balance(ex, 1.0), 0.15 * s) + 0.7 * balance(how, 1.0)
    return filt(sos("low", P["bm_lp"], 4), y) * decay(n, P["bm_tau"])


def layer_aftershock(lib, rng, n, P):
    """Later, smaller, duller blasts, each a different recording, scattered left and right."""
    # (the fireworks file has many bursts in a row: one second of each, so the next never plays)
    pool = [("fireworks", "fireworks_a", 0.0, 1.0), ("fireworks", "fireworks_b", 0.0, 0.42),
            ("fireworks", "fireworks_c", 0.0, 0.38), ("fireworks", "fireworks_d", 0.0, 1.0),
            ("howitzer", "howitzer_c", 0.13, 3.0), ("howitzer", "howitzer_d", 0.13, 3.0)]
    k, spread = P["af_n"], P["af_spread"]
    t = np.sort(P["af_t0"] + spread * rng.random(k) ** 1.6)
    amp = np.minimum(rng.lognormal(0.0, 0.5, k), 2.5) * (1.0 + (t - P["af_t0"]) / (0.25 * spread)) ** -1.3
    pan = rng.uniform(-0.7, 0.7, k)
    pick = rng.integers(0, len(pool), k)
    spd = P["speed"] * rng.uniform(0.75, 1.0, k)
    out = np.zeros((2, n))
    for i in range(k):
        key, ev, skip, src_max = pool[pick[i]]
        i0 = int(t[i] * SR)
        m = min(n - i0, int(2.5 * SR))
        if m < SR // 20:
            continue
        y = norm_rms(play(lib, key, EVENT[ev] + skip, m, spd[i], src_max=src_max, fade_in=0.004,
                          fade_out=min(0.4, 0.5 * src_max / spd[i])), 0.2)
        mono = y.mean(axis=0)
        ang = (pan[i] + 1.0) * np.pi / 4.0
        out[0, i0:i0 + m] += amp[i] * np.cos(ang) * mono
        out[1, i0:i0 + m] += amp[i] * np.sin(ang) * mono
    return filt(sos("low", P["af_lp"], 4), filt(sos("high", 30, 2), out))


def layer_thunder(lib, rng, n, P):
    """A real thunder crash from its main clap. The steep lowpass also removes the rain."""
    y = play(lib, "thunder", EVENT["thunder"], n, P["th_speed"], src_max=11.0, fade_in=0.004, fade_out=2.0)
    y = filt(sos("low", P["th_lp"], 4), filt(sos("high", 28, 2), y))
    return balance(y, 1.5) * decay(n, P["th_tau"])


def layer_rumble(lib, rng, n, P):
    """The low end of a long explosion recording, made to die away. Centre only."""
    y = play(lib, "longblast", EVENT["longblast"], n, P["rb_speed"], src_max=8.6, fade_in=0.004, fade_out=1.0)
    y = filt(sos("low", P["rb_lp"], 4), filt(sos("high", 20, 2), y))
    mono = y.mean(axis=0)
    env = 0.75 * decay(n, P["rb_tau"]) + 0.25 * decay(n, 2.6 * P["rb_tau"])
    return np.vstack([mono, mono]) * env


def layer_rattle(lib, rng, n, P):
    """Rail pack shudder, broken into irregular bursts so it never settles into a rate."""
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
    y = play(lib, "rails", EVENT["rails"], n, P["ra_speed"], src_max=24.0, fade_in=0.01, fade_out=0.5)
    y = np.vstack([y[0], y[0]])          # one side only: the recording's two sides cancel in the bass
    return filt(band(P["ra_lo"], P["ra_hi"], 4), y) * env


def layer_tear(lib, rng, n, P):
    """Cotton tearing, slowed and still slowing, so the rip falls in pitch; the speed also
    wavers a little (the warble), and a lowpass closes over it as it goes. Brief."""
    D = P["tr_dur"]
    m = min(n, int(D * SR))
    t = np.arange(m) / SR
    u = t / D
    rate = P["tr_wr0"] * (P["tr_wr1"] / P["tr_wr0"]) ** u
    wn = signal.sosfilt(sos("low", 30, 2), rng.standard_normal(m))
    wn /= np.std(wn) + 1e-12
    wav = 0.8 * np.sin(2 * np.pi * np.cumsum(rate) / SR) + 0.35 * wn
    speed = P["tr_s0"] * (P["tr_s1"] / P["tr_s0"]) ** (u ** 0.7) * 2.0 ** (P["tr_wdepth"] * wav / 12.0)
    pos = np.concatenate([[0.0], np.cumsum(speed)[:-1]])
    span = pos[-1] / SR + 0.05
    a = warp(lib.seg("rip_long", EVENT["rip_long"], EVENT["rip_long"] + span), pos)
    b = warp(lib.seg("rip_short", EVENT["rip_short"], EVENT["rip_short"] + span), pos)
    y = a / (np.sqrt(np.mean(a ** 2)) + 1e-12) + 0.7 * b / (np.sqrt(np.mean(b ** 2)) + 1e-12)
    y = filt(sos("high", P["tr_hp"], 2), y)
    K = 6
    fcs = np.geomspace(P["tr_lp"], P["tr_lp"] * P["tr_close"], K)
    x = (u ** 0.8) * (K - 1)
    shaped = np.zeros_like(y)
    for k, fc in enumerate(fcs):
        w = np.clip(1.0 - np.abs(x - k), 0.0, 1.0)
        if w.any():
            shaped += filt(sos("low", fc, 4), y) * w
    env = np.exp(-t / (D / 2.8)) * np.clip((1.0 - u) / 0.2, 0, 1) * (1 - np.exp(-t / 0.0015))
    out = np.zeros((2, n))
    out[:, :m] = shaped * env
    return out


def layer_lead(lib, rng, n0, P):
    """The suck-in. Three recordings, each read so that it ends at its loudest point just
    before the vacuum, each slowing as it swells (the pitch falls), under a closing lowpass."""
    g0 = n0 - int(P["ld_gap"] * SR)
    u = np.arange(n0) / n0
    env = u ** P["ld_curve"]
    fade = int(0.007 * SR)
    env[g0 - fade:g0] *= 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, fade))
    env[g0:] = 0.0
    env *= 1 - np.exp(-np.arange(n0) / (0.004 * SR))

    speed = P["ld_s0"] * (P["ld_s1"] / P["ld_s0"]) ** (u ** 0.8)
    back = np.cumsum(speed[::-1])[::-1]                 # source samples still to play at each moment
    span = back[0] / SR + 0.05

    def reading_up_to(key, t_end):
        x = lib.seg(key, max(0.0, t_end - span), t_end)
        return warp(x, x.shape[1] - back)

    gust = reading_up_to("gust", EVENT["gust_peak"])
    growl = reading_up_to("growl", EVENT["growl_peak"])
    # the mine's own tail, backwards: it swells into the cut the way the blast will die away
    tail = lib.seg("mine", EVENT["mine"] + 0.12, EVENT["mine"] + 0.12 + span)[:, ::-1]
    suck = warp(tail, tail.shape[1] - back)

    def unit(x):
        return x / (np.sqrt(np.mean((x * env) ** 2)) + 1e-12)

    # the gust is the air (it carries the top of the sweep); the growl and the reversed blast
    # are the weight that arrives last
    y = 1.6 * unit(filt(sos("high", 250, 2), gust)) + 1.0 * unit(filt(sos("low", 320, 2), growl)) \
        + 1.0 * unit(filt(sos("low", 380, 2), suck))

    # closing lowpass: cross-fade through fixed filters from ld_fhi down to ld_flo
    K = 6
    fcs = np.geomspace(P["ld_fhi"], P["ld_flo"], K)
    x = (u ** 0.9) * (K - 1)
    out = np.zeros((2, n0))
    for k, fc in enumerate(fcs):
        w = np.clip(1.0 - np.abs(x - k), 0.0, 1.0)
        if w.any():
            out += filt(sos("low", fc, 4), y) * w
    return out * env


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


def render(lib, size, seed=None, want_stems=False):
    P = params(size)
    seed = int(round(5000 + 7919 * size)) if seed is None else seed
    rng = np.random.default_rng(seed)
    n0 = P["pre_frames"] * (SR // FPS)                 # the hit lands on this sample
    n = int(P["tail"] * SR)

    post = {
        "punch":   (norm_rms(layer_punch(lib, rng, n, P)), P["g_punch"]),
        "body":    (norm_rms(layer_body(lib, rng, n, P)), P["g_body"]),
        "thunder": (norm_rms(layer_thunder(lib, rng, n, P)), P["g_thunder"]),
        "rumble":  (norm_rms(layer_rumble(lib, rng, n, P)), P["g_rumble"]),
        "aftershock": (norm_rms(layer_aftershock(lib, rng, n, P), 1.0), P["g_after"]),
        "rattle":  (norm_rms(layer_rattle(lib, rng, n, P), 0.6), P["g_rattle"]),
        "crack":   (norm_rms(layer_crack(lib, rng, n, P), 0.05), P["g_crack"]),
        "tear":    (norm_rms(layer_tear(lib, rng, n, P), P["tr_dur"]), P["g_tear"]),
    }
    post = {k: v * db(g) for k, (v, g) in post.items()}

    # the low end is at its hardest on the hit and settles from there, so the hit is the
    # loudest moment and everything falls away from it
    emph = 1.0 + P["hit_emph"] * np.exp(-np.arange(n) / (P["hit_emph_t"] * SR))
    for k in ("punch", "body", "thunder", "rumble", "aftershock"):
        post[k] = bell(post[k], P["eq_hz"], P["eq_db"])
    for k in ("punch", "body", "rumble"):
        post[k] = post[k] * emph

    lead = layer_lead(lib, rng, n0, P)
    k60 = int(0.06 * SR)
    run = np.sqrt(np.maximum(uniform_filter1d(np.mean(lead ** 2, axis=0), size=k60, mode="constant"), 0.0))
    lead = balance(lead / (np.max(run) + 1e-12) * db(P["g_lead"]))

    stems = {k: np.concatenate([np.zeros((2, n0)), v], axis=1) for k, v in post.items()}
    stems["lead"] = np.concatenate([lead, np.zeros((2, n))], axis=1)
    mix = sum(stems.values())

    # drive: only the low band is pushed (density where the weight is). The crack and the tear
    # above it pass clean.
    hit_rms = np.sqrt(np.mean(mix[:, n0:n0 + int(0.3 * SR)] ** 2))
    scale = db(P["bus_rms_db"]) / hit_rms
    mix = mix * scale
    stems = {k: v * scale for k, v in stems.items()}
    # shape: follow the boom's level in slow motion (400 ms window) and steer it onto a straight
    # fall. Slow enough that every crack, roll and aftershock inside it is left as recorded.
    e = np.sqrt(uniform_filter1d(np.mean(mix[:, n0:] ** 2, axis=0), size=int(0.4 * SR), mode="nearest"))
    tpost = np.arange(n) / SR
    ref = e[int(0.2 * SR)]
    target = ref * db(P["body_lift"] - 20.0 * np.maximum(tpost - 0.2 - P["hold"], 0.0) / P["fall20"])
    steer = np.clip(20 * np.log10(target / np.maximum(e, 1e-9)), -14.0, 14.0)
    steer *= np.clip((tpost - 0.10) / 0.20, 0.0, 1.0)          # the hit itself is not touched
    steer = uniform_filter1d(steer, size=int(0.3 * SR), mode="nearest")
    mix[:, n0:] *= db(steer)

    # ...but no real blast falls in a perfectly even line. Layering and steering iron out the
    # recordings' own unevenness, so some is put back: irregular dips open in the body after
    # the hit (never a boost, so nothing later can rise above the hit).
    z = signal.sosfilt(sos("low", P["roll_hz"], 2), rng.standard_normal(n))
    z /= np.std(z) + 1e-12
    dips = -P["roll_db"] * np.maximum(-z, 0.0) * np.clip((tpost - 0.08) / 0.15, 0.0, 1.0)
    mix[:, n0:] *= db(dips)
    low = filt(sos("low", 240, 4), mix)
    high = mix - low
    low = filt(sos("low", 260, 4), np.tanh(1.8 * low) / 1.8)   # keep the drive's by-products low too
    mix = low + high
    mix = np.tanh(1.5 * mix) / np.tanh(1.5)

    mix = filt(sos("high", 16, 2), mix)
    mix = filt(sos("low", 3500, 4), mix)
    mix = shelf(mix, 320.0, P["dark_db"])          # the drive adds grit above the bass: lean it back

    # the boom sits in the middle. Below 120 Hz both sides carry the same signal. Above it the
    # recordings keep their width, but their centre of mass is moved to the middle (measured
    # over the first 1.5 s), and the hit itself is narrow, opening out over the next half second.
    mid = mix.mean(axis=0)
    side = filt(sos("high", 120, 4), mix[0] - mid)
    mid_hi = filt(sos("high", 120, 4), mid)
    w = slice(n0, n0 + int(1.5 * SR))
    for _ in range(2):
        side = side - mid_hi * (np.dot(mid[w], side[w]) / (np.dot(mid[w], mid_hi[w]) + 1e-20))
    tt = np.maximum(np.arange(mix.shape[1]) - n0, 0) / SR
    width = np.where(np.arange(mix.shape[1]) < n0, 1.0, 1.0 - 0.65 * np.exp(-tt / 0.22))
    mix = np.vstack([mid + side * width, mid - side * width])

    # shudder: the whole low end trembles together, unevenly, starting just after the hit
    if P["rt_depth"] > 0:
        tt = np.maximum(np.arange(mix.shape[1]) - n0, 0) / SR
        rate = P["rt_hz"] * wander(rng, mix.shape[1], 1.2, 0.25)
        shudder = 0.5 - 0.5 * np.cos(2 * np.pi * np.cumsum(rate) / SR)
        shudder = 1.0 - P["rt_depth"] * shudder * (1 - np.exp(-tt / 0.15))
        lowband = filt(sos("low", 260, 4), mix)
        mix = lowband * shudder + (mix - lowband)

    # after the tear there is only low end: fade to a dark copy so nothing can tick or fizz
    # on the tail (debris in the explosions, rain in the thunder)
    dark = filt(sos("low", 220, 4), mix)
    a_ = n0 + int(0.8 * P["tr_dur"] * SR)          # starts as the tear begins its own fade-out
    b_ = a_ + int(P["dark_fade"] * SR)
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
    ap.add_argument("--library", default=DEFAULT_LIBRARY, help="the SFX Library folder")
    ap.add_argument("--preset", choices=list(PRESETS) + ["all"])
    ap.add_argument("--size", type=float, help="0.0 fighter .. 1.0 Michael")
    ap.add_argument("--name", default=None)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--stems", action="store_true")
    ap.add_argument("--no-hash-check", action="store_true",
                    help="use source files even if they differ from the ones v5 was built on")
    ap.add_argument("--out", default="out_v5")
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

    lib = Library(a.library, check_hash=not a.no_hash_check)
    os.makedirs(a.out, exist_ok=True)
    manifest = {}
    for name, size in jobs:
        mix, stems, P, seed, n0 = render(lib, size, a.seed, a.stems)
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
        json.dump({"version": VERSION, "numpy": np.__version__, "scipy": __import__("scipy").__version__,
                   "sources": lib.used, "events_s": EVENT, "renders": manifest}, fh, indent=1)


if __name__ == "__main__":
    main()
