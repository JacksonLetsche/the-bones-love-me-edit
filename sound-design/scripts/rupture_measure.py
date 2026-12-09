#!/usr/bin/env python3
"""
rupture_measure.py -- the measurements quoted in the Paraspace rupture sound design notes.

Claude cannot listen to audio, so every version of the rupture has been judged by these
numbers. This file collects them in one place so any render folder can be re-measured.

USAGE
  python3 rupture_measure.py out_v5            (reads rupture_manifest_v5.json in that folder)
  python3 rupture_measure.py out_v4 --json measured.json

It reads the render folder's manifest for each file's hit sample and tear length, measures the
WAVs (and the stems, if they were rendered with --stems), prints one block per file and
finishes with PASS or FAIL on the hard checks (sync, silence before the hit, nothing ticking
or sticking out above the bass once the tear has gone, no clipping).

Requires: Python 3.10+, numpy, scipy. Loudness rows need ffmpeg on the PATH; without it they
are skipped.

WHAT THE ROWS MEAN
  pitch        each 120 ms slice of the low end compared with itself one cycle later.
               Plain bass noise scores about 0.35, a pure tone 1. v3 (the "bass drum") scored
               0.61 to 0.81.
  unevenness   how far the level strays from a straight-line decay, in dB. v3 scored about
               1.8; untouched blast and thunder recordings score 2.8 to 5.6.
  bass vs mid  30-300 Hz against 300-8000 Hz, weighted the way the ear hears at modest level
               (A-weighting). Positive = bass louder than mids as heard.
  hit rows     (added for v6) hit_attack_ms and low_end_attack_ms: time for the hit, and for
               its low end, to reach nine tenths of full level. hit_over_body_db: the loudest
               20 ms of the hit against the level a quarter to half a second later.
               first_40ms_above_500Hz_db: how much of the hit's first instant is crack rather
               than bass. octaves_within_10db_of_strongest: how broad the hit is (of 8).
               For scale: v5 scored 11-39 ms, 26-66 ms, 6-8 dB, -12 to -18 dB, 4 octaves;
               the library's raw blasts score about 1 ms, 1-16 ms, 14-30 dB, -2 to -10 dB,
               6-8 octaves; its drum-like trailer booms score like v5.
"""
import argparse
import glob
import json
import os
import shutil
import subprocess
import wave

import numpy as np
from scipy import signal


# ---------------------------------------------------------------------------------------------
def read_wav(path):
    with wave.open(path, "rb") as w:
        sr, ch, sw, n = w.getframerate(), w.getnchannels(), w.getsampwidth(), w.getnframes()
        raw = np.frombuffer(w.readframes(n), dtype=np.uint8)
    if sw != 3:
        raise SystemExit("expected a 24-bit WAV: %s" % path)
    a = raw.reshape(-1, 3).astype(np.int32)
    v = a[:, 0] | (a[:, 1] << 8) | (a[:, 2] << 16)
    v = np.where(v >= 1 << 23, v - (1 << 24), v).astype(np.float64) / 8388608.0
    return sr, v.reshape(-1, ch).T


def dbfs(x):
    return 20 * np.log10(np.maximum(x, 1e-12))


def a_weight(f):
    f = np.maximum(f, 1e-6)
    ra = (12194.0 ** 2 * f ** 4) / ((f ** 2 + 20.6 ** 2) * np.sqrt((f ** 2 + 107.7 ** 2) * (f ** 2 + 737.9 ** 2)) * (f ** 2 + 12194.0 ** 2))
    return ra * 10 ** (2.0 / 20)


def bandpass(x, sr, lo, hi):
    return signal.sosfilt(signal.butter(4, [lo, min(hi, 0.49 * sr)], "band", fs=sr, output="sos"), x, axis=-1)


def smooth_rms(x, k):
    return np.sqrt(np.maximum(signal.fftconvolve(x ** 2, np.ones(k) / k, mode="same"), 1e-20))


def upper_band(m, sr, lo=700.0):
    """Level above `lo` Hz over time, from a short-time spectrum whose leakage is negligible
    (a plain filter lets the loud bass bleed through and hides what is being looked for)."""
    f, t, Z = signal.stft(m, sr, window=("kaiser", 18.0), nperseg=1024, noverlap=1024 - 96, boundary=None, padded=False)
    return t, np.sqrt((np.abs(Z[f >= lo]) ** 2).sum(axis=0) + 1e-30)


def loudness(path, pre=None):
    """Max momentary loudness (LUFS) via ffmpeg, optionally after a filter. None without ffmpeg."""
    if not shutil.which("ffmpeg"):
        return None
    af = (pre + "," if pre else "") + "ebur128"
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", af, "-f", "null", "-"],
                       capture_output=True, text=True)
    M = []
    for line in r.stderr.splitlines():
        if " M:" in line and " S:" in line:
            try:
                M.append(float(line.split(" M:")[1].split()[0]))
            except ValueError:
                pass
    return max(M) if M else None


# ---------------------------------------------------------------------------------------------
def measure(path, hit, tear, gap, stems_dir=None):
    sr, x = read_wav(path)
    mono = x.mean(axis=0)
    out = {"file": os.path.basename(path), "seconds": round(x.shape[1] / sr, 3)}
    hard = {}

    # --- sync and cleanliness -------------------------------------------------------------
    g = int(gap * sr)
    out["hit_frame_24fps"] = hit / (sr / 24)
    out["vacuum_max"] = float(np.abs(x[:, hit - g:hit]).max())
    first = np.nonzero(np.abs(x[:, hit:]).max(axis=0) > 1e-5)[0]
    out["first_sound_samples_after_hit"] = int(first[0]) if len(first) else None
    up4 = signal.resample_poly(x, 4, 1, axis=-1)
    out["true_peak_dbtp"] = round(float(dbfs(np.abs(up4).max())), 2)
    out["end_level_dbfs"] = round(float(dbfs(np.abs(x[:, -int(0.01 * sr):]).max())), 1)
    hard["hit is on a whole frame"] = float(out["hit_frame_24fps"]).is_integer()
    hard["silence before the hit"] = out["vacuum_max"] < 1e-5
    # (a recording faded in over a fifth of a millisecond can leave the first sample or two at zero)
    hard["first sound within 0.1 ms of the hit sample"] = (out["first_sound_samples_after_hit"] is not None
                                                           and out["first_sound_samples_after_hit"] <= 0.0001 * sr)
    hard["no clipping (true peak at or under -1 dBTP)"] = out["true_peak_dbtp"] <= -0.99
    hard["clean end"] = out["end_level_dbfs"] < -90

    # --- the hit itself: how fast, how strong, how broad (added for v6) ----------------------
    post = mono[hit:hit + int(1.2 * sr)]
    e2 = smooth_rms(post, int(0.002 * sr))[:int(0.15 * sr)]
    out["hit_attack_ms"] = round(1000 * float(np.argmax(e2 > 0.9 * e2.max())) / sr, 1)
    lowb = signal.sosfilt(signal.butter(4, [25, 400], "band", fs=sr, output="sos"), mono)[hit:hit + int(1.2 * sr)]
    el = smooth_rms(lowb, int(0.005 * sr))[:int(0.15 * sr)]
    out["low_end_attack_ms"] = round(1000 * float(np.argmax(el > 0.9 * el.max())) / sr, 1)
    e20h = smooth_rms(post, int(0.02 * sr))
    if len(e20h) > int(0.5 * sr):
        out["hit_over_body_db"] = round(float(20 * np.log10(e20h[:int(0.1 * sr)].max() / np.median(e20h[int(0.25 * sr):int(0.5 * sr)]))), 1)
    s40 = post[:int(0.04 * sr)]
    X = np.abs(np.fft.rfft(s40)) ** 2
    f = np.fft.rfftfreq(len(s40), 1 / sr)
    out["first_40ms_above_500Hz_db"] = round(float(10 * np.log10(X[f >= 500].sum() / X[f >= 25].sum())), 1)
    s150 = post[:int(0.15 * sr)]
    X = np.abs(np.fft.rfft(s150)) ** 2
    f = np.fft.rfftfreq(len(s150), 1 / sr)
    octs = np.array([X[(f >= c / np.sqrt(2)) & (f < c * np.sqrt(2))].sum() for c in (31.5, 63, 125, 250, 500, 1000, 2000, 4000)])
    out["octaves_within_10db_of_strongest"] = int((10 * np.log10(octs / octs.max() + 1e-12) > -10).sum())

    # --- pitch and unevenness of the low end ------------------------------------------------
    low = signal.sosfilt(signal.butter(4, [25, 400], "band", fs=sr, output="sos"), mono)
    env = smooth_rms(low, int(0.02 * sr))
    post = env[hit:]
    idx = np.nonzero(post > post.max() * 10 ** (-30 / 20))[0]
    a, end = hit + int(0.04 * sr), hit + int(idx[-1])
    seg = low[a:end]
    w = int(0.12 * sr)
    vals = []
    for s0 in range(0, max(1, len(seg) - w), w // 2):
        s = seg[s0:s0 + w]
        if len(s) < w or np.sqrt(np.mean(s ** 2)) < 1e-6:
            continue
        s = s - s.mean()
        ac = signal.correlate(s, s, mode="full")[len(s) - 1:]
        ac = ac / (ac[0] + 1e-20)
        la, lb = int(0.008 * sr), int(0.040 * sr)
        vals.append(float(np.max(ac[la:lb] * len(s) / (len(s) - np.arange(la, lb)))))
    out["pitch_0to1"] = round(float(np.median(vals)), 2) if vals else None
    e = env[a:end:int(0.005 * sr)]
    ed = 20 * np.log10(e)
    tt = np.arange(len(ed)) * 0.005
    out["unevenness_db"] = round(float(np.std(ed - np.polyval(np.polyfit(tt, ed, 1), tt))), 1)

    # --- balance ------------------------------------------------------------------------------
    def spectrum_from_onset(s):
        """Whole-segment spectrum, no window at the start so the onset counts in full."""
        win = np.ones(len(s))
        k = int(0.3 * len(s))
        win[-k:] = 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, k))
        return np.fft.rfftfreq(len(s), 1 / sr), np.abs(np.fft.rfft(s * win)) ** 2

    s = mono[hit - int(0.005 * sr):hit + int(0.5 * sr)]
    f, p = spectrum_from_onset(s)
    pa = p * a_weight(f) ** 2
    out["bass_vs_mid_as_heard_hit_db"] = round(float(10 * np.log10(pa[(f >= 30) & (f < 300)].sum() / pa[(f >= 300) & (f < 8000)].sum())), 1)
    s = mono[hit + int(0.5 * sr):hit + int(2.0 * sr)]
    if len(s) > sr // 2:
        f, t, Z = signal.stft(s, sr, window=("kaiser", 18.0), nperseg=8192, noverlap=8192 - 1024, boundary=None, padded=False)
        pa = (np.abs(Z) ** 2).mean(axis=1) * a_weight(f) ** 2
        out["bass_vs_mid_as_heard_tail_db"] = round(float(10 * np.log10(pa[(f >= 30) & (f < 300)].sum() / pa[(f >= 300) & (f < 8000)].sum())), 1)
    s = mono[hit:hit + int(0.5 * sr)]
    bands = {"20-60": (20, 60), "60-250": (60, 250), "250-2000": (250, 2000), "2000-8000": (2000, 8000)}
    bp = {k: float(np.mean(bandpass(s, sr, lo, hi) ** 2)) for k, (lo, hi) in bands.items()}
    out["band_levels_dbfs"] = {k: round(float(10 * np.log10(v + 1e-20)), 1) for k, v in bp.items()}
    out["energy_below_250Hz_pct"] = round(100 * (bp["20-60"] + bp["60-250"]) / sum(bp.values()), 1)

    # --- shape over time ----------------------------------------------------------------------
    pk_env = smooth_rms(np.max(np.abs(x), axis=0), int(0.005 * sr))[hit:]
    idx = np.nonzero(pk_env > pk_env.max() * 10 ** (-20 / 20))[0]
    out["fall_20db_s"] = round(float(idx[-1] / sr), 2)
    e20 = smooth_rms(mono, int(0.02 * sr))[hit:]
    ipk = int(np.argmax(e20))
    out["loudest_20ms_after_hit_ms"] = round(1000 * ipk / sr, 1)
    out["loudest_later_moment_db"] = round(float(20 * np.log10(e20[int(0.25 * sr):].max() / e20[ipk])), 1)
    s = x[:, hit:hit + int(1.5 * sr)]
    out["left_minus_right_db"] = round(float(10 * np.log10(np.mean(s[0] ** 2) / np.mean(s[1] ** 2))), 2)
    out["mono_sum_loss_db"] = round(float(dbfs(np.sqrt(np.mean(mono ** 2))) - dbfs(np.sqrt(np.mean(x ** 2)))), 2)

    # --- lead-up --------------------------------------------------------------------------------
    k50 = int(0.05 * sr)
    e50 = np.sqrt(np.maximum(signal.fftconvolve(np.mean(x ** 2, axis=0), np.ones(k50) / k50, mode="same"), 0))
    out["lead_level_vs_hit_db"] = round(float(dbfs(np.max(e50[:hit - k50 // 2]) / np.max(e50[hit:hit + int(0.3 * sr)]))), 1)
    third = hit // 3

    def centroid(s):
        ff, pp = signal.welch(s, sr, nperseg=min(len(s), 8192))
        return int(round(float(np.sum(ff * pp) / np.sum(pp))))

    out["lead_centre_first_to_last_third_hz"] = [centroid(mono[:third]), centroid(mono[2 * third:hit])]
    g0 = hit - g
    el = smooth_rms(mono[:g0], int(0.01 * sr))
    endlvl = el[-int(0.02 * sr):].max()
    out["lead_within_10db_of_its_end_ms"] = round(1000 * float(g0 - np.argmax(el > endlvl * 10 ** (-10 / 20))) / sr)
    s60 = mono[g0 - int(0.06 * sr):g0]
    X = np.abs(np.fft.rfft(s60 * np.hanning(len(s60)))) ** 2
    f = np.fft.rfftfreq(len(s60), 1 / sr)
    tot = X[f >= 30].sum() + 1e-30
    out["lead_last_60ms_centre_hz"] = int((f[f >= 30] * X[f >= 30]).sum() / tot)
    out["lead_last_60ms_above_1kHz_db"] = round(float(10 * np.log10(X[f >= 1000].sum() / tot + 1e-12)), 1)

    # --- after the tear: ticks, and anything at all above the bass -------------------------------
    hp = signal.sosfilt(signal.butter(4, 1000, "high", fs=sr, output="sos"), mono)
    start = hit + int((tear + 0.2) * sr)
    k = int(0.003 * sr)
    fast = smooth_rms(hp[start:], k)
    slow = smooth_rms(hp[start:], k * 30) + 1e-9
    full = np.sqrt(np.mean(mono[hit:hit + int(0.3 * sr)] ** 2))
    peaks, _ = signal.find_peaks(fast, distance=int(0.008 * sr))
    out["ticks_after_tear"] = int(sum(1 for i in peaks if fast[i] > 2.5 * slow[i] and fast[i] > full * 10 ** (-40 / 20)))
    t, eu = upper_band(mono, sr)
    tt = t - hit / sr
    ref = eu[(tt >= 0) & (tt < 0.1)].max()
    late = eu[tt >= tear + 0.2]
    out["upper_band_after_tear_vs_hit_db"] = round(float(20 * np.log10(late.max() / ref)), 0) if len(late) else None
    hard["no ticks after the tear"] = out["ticks_after_tear"] == 0
    hard["nothing above 700 Hz within 45 dB of the hit once the tear has gone"] = (
        out["upper_band_after_tear_vs_hit_db"] is None or out["upper_band_after_tear_vs_hit_db"] <= -45)

    # --- loudness (needs ffmpeg) ------------------------------------------------------------------
    lu = loudness(path)
    if lu is not None:
        out["loudest_moment_lufs"] = lu
        out["lost_on_laptop_speakers_lu"] = round(lu - loudness(path, "highpass=f=110,highpass=f=110"), 1)
        out["lost_on_phone_speakers_lu"] = round(lu - loudness(path, "highpass=f=200,highpass=f=200"), 1)

    # --- the tear, from the stems -------------------------------------------------------------------
    if stems_dir and os.path.isdir(stems_dir):
        st = {os.path.basename(q)[:-4]: read_wav(q)[1] for q in glob.glob(os.path.join(stems_dir, "*.wav"))}
        tear_st = sum(v for k_, v in st.items() if k_.startswith("tear"))
        rest = sum(v for k_, v in st.items() if not k_.startswith("tear"))
        a_, b_ = hit, hit + int(tear * sr)

        def lvl(z):
            return dbfs(np.sqrt(np.mean(bandpass(z, sr, 450, 2400)[:, a_:b_] ** 2)))

        out["tear_vs_rest_in_its_band_db"] = round(float(lvl(tear_st) - lvl(rest)), 1)
        a_ = hit + int(0.35 * tear * sr)          # once the crack has handed over (v6)
        out["tear_vs_rest_last_two_thirds_db"] = round(float(lvl(tear_st) - lvl(rest)), 1)
        q = int(tear * sr) // 4
        seg = tear_st.mean(axis=0)[hit:hit + 4 * q]
        cs = []
        for i in range(4):
            s = seg[i * q:(i + 1) * q]
            X = np.abs(np.fft.rfft(s * np.hanning(len(s)))) ** 2
            ff = np.fft.rfftfreq(len(s), 1 / sr)
            cs.append(int((ff * X).sum() / (X.sum() + 1e-30)))
        out["tear_centre_by_quarter_hz"] = cs
    out["hard_checks"] = hard
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", help="a render folder holding rupture_manifest_<version>.json")
    ap.add_argument("--json", default=None, help="also save the numbers to this file")
    a = ap.parse_args()
    mans = sorted(glob.glob(os.path.join(a.folder, "rupture_manifest_*.json")))
    if not mans:
        raise SystemExit("no rupture_manifest_*.json in %s" % a.folder)
    man = json.load(open(mans[-1]))
    res, ok = [], True
    for name, r in man["renders"].items():
        path = os.path.join(a.folder, r["file"])
        P = r["params"]
        m = measure(path, r["hit_sample"], P["tr_dur"], P["ld_gap"], path[:-4] + "_stems")
        res.append(m)
        print("== %s  (%.2f s, hit on frame %g)" % (m["file"], m["seconds"], m["hit_frame_24fps"]))
        for k, v in m.items():
            if k not in ("file", "seconds", "hit_frame_24fps", "hard_checks"):
                print("   %-38s %s" % (k, v))
        for k, v in m["hard_checks"].items():
            print("   %-4s %s" % ("ok" if v else "FAIL", k))
            ok = ok and v
    lu = [m.get("loudest_moment_lufs") for m in res]
    if len(lu) == 3 and None not in lu:
        print("size spread: the second file sits %.1f LU and the first %.1f LU under the third" % (lu[2] - lu[1], lu[2] - lu[0]))
    if a.json:
        with open(a.json, "w") as fh:
            json.dump(res, fh, indent=1)
    print("PASS: every hard check" if ok else "FAIL: see above")
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
