# Sound design notes: Paraspace rupture (current version: v6)

Updated Dec 1, 2026 · written by Claude

**Status: v6 implemented and measured. Not auditioned (Claude cannot listen to audio). Awaiting the director's review. v1, v2 and v3 are rejected. v4 was superseded with no verdict. v5: rumble accepted as fine, hit and lead-up rejected.**

*(In this repository the project's `claude/` files live under `sound-design/`. See the README.)*

Review playback: the director listens on Sony headphones, which reproduce the full low end.

## Decision log

| Date | Decision | From |
| --- | --- | --- |
| Dec 1, 2026 | v1 rejected: too small and tinny for every ship type; lacks depth and presence | Director |
| Dec 1, 2026 | Reference family: a ship dropping out of hyperspace in Star Wars, heard from the place it arrives. Deeper | Director |
| Dec 1, 2026 | Structure: a slight lead-up, a descending sucking-in sound; then the boom with the tear layered in, fading from that point; then the residual effects. Everything moves from the central crack and boom | Director |
| Dec 1, 2026 | v2 rejected: all three still lack bass. They must be very bassy throughout, bone-rattling at the large end | Director |
| Dec 1, 2026 | The tinkling on the tail, worst on the Michael, goes. In its place: a brief tear and little more | Director |
| Dec 1, 2026 | v3 rejected: it is melodic and sounds like hitting a bass drum rather than a sound effect, particularly the fighter and somewhat the escort | Director |
| Dec 1, 2026 | Approved: build the boom from recorded sources, using the sound effects in the SFX Library folder | Director |
| Dec 1, 2026 | v5: the reverberation and rumble are fine, particularly on the Michael | Director |
| Dec 1, 2026 | v5: the rupture event itself, the centrepiece, is very weak and timpani-like. It should be less like a bass drum, a bit sharper and rounder | Director |
| Dec 1, 2026 | v5: the lead-up should be a sharper sound | Director |

## Why v5's hit was a drum

v5's hit was measured against two groups of sounds from the SFX Library: raw recordings of real blasts (rifle, shotgun, tank mine, fireworks), and the drum-like trailer booms and bass drops that were left out of v5 for sounding pitched.

| The hit itself | v5 (S, M, L) | Raw blasts | Drum-like library sounds |
| --- | --- | --- | --- |
| Time to reach full level | 39, 11, 25 ms | 0 to 4 ms | 2 to 23 ms |
| Time for the low end to reach full level | 41, 67, 26 ms | 1 to 16 ms | 5 to 40 ms |
| Share of the first 40 ms above 500 Hz | -14, -12, -18 dB | -2 to -10 dB | -19 to -30 dB |
| Octaves within 10 dB of the strongest (of 8) | 4, 4, 4 | 4 to 8, mostly 6 to 8 | 1 to 4 |
| Hit against what follows it | 8, 8, 6 dB | 15 dB and up | 5 to 17 dB |

On every row v5 sat with the drums or between the two groups, never with the blasts. It arrived like a soft mallet, nearly all of it lay between 60 and 250 Hz, and it barely stood above its own rumble. v3 and v4 measure the same way.

The cause was a target of Claude's. After "still lacks bass" on v2, every version was tuned so that bass outweighed everything else as heard, including at the instant of the hit. That took the crack out of the hit, and a low thump with no crack is a drum. The pitch test used since v3 could not see this, because the hit was never pitched; it was dull and slow.

## What v6 changes

1. **The hit is new.** Six recordings of sharp real blasts start on the same sample: a 12-gauge shotgun at 1 m, a .50 calibre rifle at 4 m and at 65 m, the tank mine, the RPG and a fireworks burst. They are barely slowed (100%, 92%, 84% speed).
   - Above about 230 Hz they are the **crack**: full and bright for an instant, rounding off within about a tenth of a second, then handing over to the tear.
   - Below it they are the **punch**: one tight low pressure pulse, dead centre, arriving with the crack and not allowed to ring.
   - The bed steps back for that instant and blooms in behind it, so the order is crack and punch, then boom.
2. **The lead-up is new.** A bright whoosh, the wind gust, and two blasts played backwards. It still slows as it swells, so the pitch falls, but it is brighter, swells later and more steeply, and is cut dead in 2 ms.
3. **The bed is v5's.** Thunder, rumble, aftershocks, rattle and shudder use v5's settings and v5's seeds, so the tail is the same performance, sample for sample in shape. It sits about 2 dB lower in the file because the hit now takes the peak. Two things differ at the hit and not in the tail: the bed's own low swell is turned down, and the tear is 4 dB louder so it is heard behind the new crack.

**How "sharper and rounder" was read.** Sharper: it arrives in a few milliseconds and carries real crack. Rounder: the low end arrives with the crack instead of swelling in after it; the crack's top closes down quickly instead of hissing on; and the single-sample spikes of the gunshots are rounded off. If "rounder" meant something else, that is the first thing to correct.

**One reversal to know about.** At the hit, mids now outweigh bass as heard by 3 to 5 dB for the first half second. From v3 to v5 it was the other way round by 3 to 6 dB. The bass is still all there, and the tail is as bass-only as before. If this tips back toward v1's "tinny", `g_crack` turns the crack down.

| | S fighter | M escort (Crusader scale) | L Michael |
| --- | --- | --- | --- |
| File | `rupture_S_fighter_v6.wav` | `rupture_M_escort_v6.wav` | `rupture_L_michael_v6.wav` |
| Lead-up | 6 frames (0.250 s) | 10 frames (0.417 s) | 16 frames (0.667 s) |
| Hit lands on | sample 12,000 | sample 20,000 | sample 32,000 |
| Hit recordings played at | 100% speed | 92% speed | 84% speed |
| Crack rounds off within | 0.09 s | 0.14 s | 0.20 s |
| Tear | 0.20 s | 0.30 s | 0.45 s |
| Rattle and shudder | almost none | some | full |
| Length | 2.45 s | 5.42 s | 10.67 s |

All files are 48 kHz, 24-bit stereo. `rupture_v6_audition_S-M-L.wav` plays the three back to back: the hits land at 0.25 s, 3.87 s and 10.53 s.

## Sync

Unchanged. The lead-up comes first and is a whole number of frames at 24 fps; the hit is on frame 6, 10 or 16 of the clip. Put that frame on the cut. Checked on the rendered files: the vacuum before the hit is digital silence and the hit starts on the hit sample.

## Measured, v5 against v6

The hit:

| | S v5 | S v6 | M v5 | M v6 | L v5 | L v6 |
| --- | --- | --- | --- | --- | --- | --- |
| Time to reach full level | 38.8 ms | 3.7 ms | 10.8 ms | 4.0 ms | 25.1 ms | 4.8 ms |
| Time for the low end to reach full level | 40.8 ms | 5.9 ms | 66.5 ms | 6.0 ms | 26.2 ms | 7.0 ms |
| Loudest 20 ms comes this long after the hit | 48 ms | 12 ms | 66 ms | 12 ms | 57 ms | 14 ms |
| Share of the first 40 ms above 500 Hz | -13.9 dB | -6.5 dB | -12.4 dB | -6.7 dB | -18.1 dB | -8.0 dB |
| Octaves within 10 dB of the strongest | 4 | 6 | 4 | 5 | 4 | 6 |
| Hit against the body a quarter second later | 7.8 dB | 11.2 dB | 8.0 dB | 10.7 dB | 6.3 dB | 10.2 dB |
| The same, as heard | 10.4 dB | 19.9 dB | 13.8 dB | 23.8 dB | 9.5 dB | 20.3 dB |
| Loudness of the hit as heard, v6 against v5 | | +6.9 dB | | +8.1 dB | | +8.3 dB |
| Loudest later moment, against the hit | -4.1 dB | -7.7 dB | -2.7 dB | -5.7 dB | -1.3 dB | -5.4 dB |
| Bass against mids as heard, half second after the hit | +5.0 dB | -3.4 dB | +4.2 dB | -4.4 dB | +5.3 dB | -4.9 dB |

The lead-up:

| | S v5 | S v6 | M v5 | M v6 | L v5 | L v6 |
| --- | --- | --- | --- | --- | --- | --- |
| Spectral centre of its last 60 ms | 167 Hz | 733 Hz | 149 Hz | 609 Hz | 91 Hz | 501 Hz |
| Share of its last 60 ms above 1 kHz | -51 dB | -5.8 dB | -64 dB | -7.9 dB | -71 dB | -10.0 dB |
| Time spent within 10 dB of its final level | 117 ms | 38 ms | 204 ms | 48 ms | 322 ms | 72 ms |
| Spectral centre, first third to last third | 338→113 Hz | 1077→691 Hz | 329→102 Hz | 902→624 Hz | 335→122 Hz | 857→614 Hz |
| Level against the hit | -14.7 dB | -13.4 dB | -14.3 dB | -12.7 dB | -13.7 dB | -12.8 dB |

The tail and the rest:

| | S v5 | S v6 | M v5 | M v6 | L v5 | L v6 |
| --- | --- | --- | --- | --- | --- | --- |
| Tail waveform against v5's (1.00 = identical shape) | | 1.00 | | 1.00 | | 1.00 |
| Tail level against v5's | | -2.4 dB | | -1.7 dB | | -2.5 dB |
| Bass against mids as heard, tail (0.5 to 2 s) | +26.7 dB | +26.3 dB | +29.2 dB | +25.7 dB | +29.2 dB | +26.3 dB |
| Pitch in the low end (0.35 = pure noise, 1 = a pure tone) | 0.36 | 0.38 | 0.38 | 0.39 | 0.39 | 0.38 |
| Unevenness of the decay | 3.0 dB | 3.0 dB | 3.6 dB | 3.5 dB | 3.4 dB | 3.5 dB |
| Level of the 20 to 60 Hz band, half second after the hit | -26.1 dBFS | -27.8 dBFS | -20.3 dBFS | -21.7 dBFS | -18.0 dBFS | -18.8 dBFS |
| Level of the 60 to 250 Hz band, half second after the hit | -19.7 dBFS | -22.5 dBFS | -16.6 dBFS | -18.7 dBFS | -12.7 dBFS | -15.5 dBFS |
| Ticks above 1 kHz in the tail | 0 | 0 | 0 | 0 | 0 | 0 |
| Loudest thing above 700 Hz once the tear has gone, against the hit's upper band | -62 dB | -55 dB | -62 dB | -51 dB | -54 dB | -66 dB |
| Tear against everything else in its band, last two thirds of its length | | +3.6 dB | | +4.9 dB | | +6.9 dB |
| Time to fall 20 dB | 1.32 s | 1.19 s | 2.10 s | 2.10 s | 4.11 s | 3.63 s |
| True peak (dBTP) | -8.3 | -8.3 | -4.3 | -4.3 | -1.2 | -1.2 |
| Loudness lost on phone-class speakers | 6.6 LU | 4.7 LU | 7.5 LU | 5.0 LU | 9.1 LU | 5.9 LU |
| Level lost when summed to mono | 0.5 dB | 0.3 dB | 0.6 dB | 0.4 dB | 0.4 dB | 0.3 dB |

"As heard" means weighted the way the ear hears at modest level (A-weighting), which counts a crack far more than a rumble of the same energy.

The escort sits 2.8 LU under the Michael and the fighter 6.7 LU under it (v5: 3.2 and 6.4).

Other checks, all passed: the three files and all 30 stems rebuild bit for bit on a rerun; four in-between sizes (0.25, 0.67, 0.80, 0.91) render cleanly, with full level inside 5 ms, the hit 10 to 12 dB over the body, and no ticks; format confirmed as 48 kHz 24-bit stereo; no clipping, clean end; left and right within 0.7 dB.

## Sources

Sixteen recordings, all from the director's SFX Library (Sonniss GDC 2024 and 2026 bundles). Three are new in v6; four of v5's are also used in the hit.

| Layer | Recording | Pack (bundle) |
| --- | --- | --- |
| Hit (new) | `GUNShotg_Saiga 12 Cal.12 SOURCE Single Shots 1m Side MKH8040_DRCA_SG12_MONO.wav`, shot 2 | Dramatic Cat, Saiga-12 (2024, 1 of 9) |
| Hit (new) | `Lynx 50 - FIRING - Take 2 - 4m Left - CSS5.wav`, shot 1 | Pole Position, Lynx 50 Cal Sniper Rifle (2024, 5 of 9) |
| Hit | `Lynx 50 - FIRING - Take 1 - 65m Behind - ORTF - CM3.wav`, shot 1 | same |
| Hit, thump, lead-up | `Tank Mine - EXPLOSION - Mounted on Metal Beam - DISTANT - AMBEO BLD.wav` | Pole Position, The Warfare 2 Library (2024, 6 of 9) |
| Hit, thump | `RPG - FIRING AND IMPACT - Through Car Roof Hit Metal - XY - MKH8040.wav`, first quarter second | same |
| Body, aftershocks | `Haubits FH77 Howitzer - FIRING - Multiple Shots 2 - FRONT - MKH8060.wav`, shots 1, 2, 5, 6 | same |
| Hit, aftershocks, lead-up | `13 Fireworks_powerful explosions_multiples in a row_near.wav`, four bursts | Ivo Vicic, Fireworks FX (2026, 3 of 5) |
| Body | `EXPLReal_Medium Realistic Explosion 15_DDUMAIS_NONE.wav` | DavidDumais, Explosion SFX Pack (2024, 1 of 9) |
| Rumble | `EXPLDsgn_Nuclear Explosion 07_DDUMAIS_NONE.wav`, low end only | same |
| Thunder | `STORM_Texas Rain Thunder Initial Crash Boom Storm 01 Clap Lightning_ESM_CPS.wav`, from the main clap | Epic Stock Media, Public Spaces (2026, 2 of 5) |
| Rattle | `Metal_Rails_Pack_Rumble_Rattle_Shake_Vibrate_Debris_Mkh8040_Seismic_Activities_03.Wav` | The Soundcatcher, Seismic Activities (2024, 8 of 9) |
| Tear | `CLOTHRip_CottonRips44_InMotionAudio_TornTShirt.wav`, `CLOTHRip_CottonRips13_InMotionAudio_TornTShirt.wav` | InMotionAudio, Torn T-Shirt (2024, 2 of 9) |
| Lead-up (new) | `WHSH_Pure SciFi-Whoosh Fast 03_RSCPC_DW.wav` | Rescopic Sound, Distinct Whooshes (2024, 6 of 9) |
| Lead-up | `WHSH_Airy-Whoosh Wind Gust 11_RSCPC_DW.wav` | same |
| Lead-up | `FIREWhsh_Whoosh Fire Deep Growl Monster Saturated Crisp 03_ESM_EMWI.wav` | Epic Stock Media, Elemental Mutation (2026, 2 of 5) |

The script records each file's SHA-256 and refuses a file that differs, since the cut points were measured on these exact files.

**How the new ones were chosen.** Seventeen more recordings (gunshots, cracks, impacts and two whooshes) were pulled from the library by name and measured for attack, breadth and weight. The shotgun at 1 m is the core: it reaches full level in 3 ms and is even within 6 dB from 30 Hz to 4 kHz. The rifle at 4 m adds weight and width. Left out: the whip crack (noise before the crack), the Dragunov at 30 m (a double thump), the SPAS-12 at 20 m (all crack, no body), the howitzer's own muzzle blast (harsh and slow to full level), the designed cannon, car explosion and gore smash (67 to 98 ms attacks), and the ice and wood cracks (bright with no body).

**Licence.** Unchanged from v5 and still open. The Sonniss licence grants royalty-free use and modification in personal and commercial projects, including film sync, with no attribution, and forbids reselling the sounds as they come or claiming authorship of the recordings. It has a clause headed "No AI training or usage" whose text forbids using the sounds to train or develop AI. Nothing here trains a model. Whether that heading reaches an AI assistant doing the editing is the director's call as licensee. Claude is not a lawyer.

**Handling.** 88 files (688 MB) have now been copied from the SFX Library to Claude's private cloud workspace for measuring and rendering. Nothing was written to the Mac and nothing in the SFX Library was changed.

## Known limits

1. **Not auditioned.** The numbers show the hit now measures like a blast and not like a drum. They cannot show that it sounds right.
2. **The bed is about 2 dB quieter in the file.** The hit takes the peak, so everything behind it sits 1.7 to 2.5 dB lower than in v5 at the same peak level, and the bass bands in the first half second read 1 to 3 dB lower. Turned up to match, the rumble is v5's.
3. **"Rounder" is an interpretation.** See above.
4. **The balance at the hit is reversed** from bass-heavy to crack-forward. Deliberate, and the likeliest thing to need trimming by ear.
5. **The rifle at 4 m overloaded its recorder** for about 2 ms at the shot. It is one of six layers and its spikes are rounded off, but it is not a clean recording.
6. **The tip of the hit is rounded off** (soft-clipped) so the bed is not pushed lower still. More rounding would win back bed level at the cost of a grittier hit; `clip` is the control.
7. **The tear is covered by the crack for its first 40 ms** and leads its band after that.
8. **The lead-up is shorter in effect.** It is the same length on the timeline, but it only becomes audible in roughly its last 80, 110 and 165 ms.
9. **The Michael is long.** 10.7 s against M2's 3 to 4 s hold. Unchanged.

## Open items for the director

1. **Listen** to the audition file.
2. **"Rounder".** Confirm or correct the reading above.
3. **Licence clause.** Open since v5: confirm you are content that using these sounds through Claude sits inside the Sonniss "No AI training or usage" clause as you read it. If not, neither v5 nor v6 should go into the edit.
4. **Where the files should live on the Mac.** Open since v5. Claude has access to the SFX Library folder only and has written nothing there.
5. **Shudder and rattle.** Claude's reading of "bone-rattling". The rumble was called fine with them in, so they stay unless told otherwise.
6. **Edit doc.** Its Signature sounds entry still lists "a crackle of cooling sparks under the tail". The sound has had none since v3. The document has not been changed.
7. **Lead-up over the previous shot.** The Michael's lead-up starts 16 frames before the M2 cut, over the end of M1. In v6 only about the last 4 of those frames are audible.
8. **Perspective in space.** Heard clean, or through the airframe and helmet like other space effects. v6 is built clean.
9. **Which class is "mid".** Still Crusader scale. Proposed sizes for the rest: Steeple 0.67, Cathedral 0.80, Radiance 0.91.
10. **Level spread between sizes.** Escort about 3 LU and fighter about 6.5 LU under the Michael. Never confirmed.

## Version history

| Version | Outcome | Notes |
| --- | --- | --- |
| v1 | Rejected Dec 1 | Thunder crackle, hit on sample 0, no lead-up. Record and the nuelprod study: `claude/Sound Design Notes - Paraspace Rupture v1.md` |
| v2 | Rejected Dec 1 | Lead-up, deep boom, long tear, spark crackle. Script: `claude/rupture_synth_v2.py` |
| v3 | Rejected Dec 1 | Bass-dominant, clean tail, brief tear; pitched bass voices. Script: `claude/rupture_synth_v3.py` |
| v4 | Superseded, no verdict recorded | No oscillators: noise and pressure pulses. Record: `claude/Sound Design Notes - Paraspace Rupture v4.md`. Script: `claude/rupture_synth_v4.py` |
| v5 | Rumble fine; hit and lead-up rejected Dec 1 | First version from recordings. Record: `claude/Sound Design Notes - Paraspace Rupture v5.md`. Script: `claude/rupture_synth_v5.py` |
| v6 | Awaiting review | This page. New hit and lead-up over v5's bed. Script: `claude/rupture_synth_v6.py` |

## Reproduce

- `python3 rupture_synth_v6.py --library "/path/to/SFX Library" --preset all --out out_v6` rebuilds the three files bit for bit (checked by rerun). The `--library` argument can be left out if the `RUPTURE_SFX_LIBRARY` environment variable is set.
- `python3 rupture_synth_v6.py --size 0.91 --name rupture_radiance --out out_v6` renders another class. Add `--stems` for the ten layers. `--seed` gives a different take of the bed (aftershock timing, rattle, dips); the hit does not change with the seed.
- Every artistic control is in the `ANCHORS` table at the top of the script, three columns for the three sizes, in three groups: the hit, the lead-up, the bed. The ones most likely to be wanted:
  - Hit: `g_crack` (how much crack), `g_punch` (how much low punch), `ck_time` and `ck_tau` (how fast the crack rounds off and dies), `pn_tau` (how long the punch lasts), `hit_speed` (lower for a bigger, darker hit), `duck` (how far the bed steps back), `clip` (how much the tip is rounded).
  - Lead-up: `g_lead` (level), `ld_curve` (how late and steep), `ld_fhi` and `ld_flo` (how bright), `ld_s0` and `ld_s1` (how far the pitch falls).
  - Bed: as v5. `g_rumble`, `g_thunder`, `g_body`, `eq_db`, `fall20`, `g_tear`, `g_after`, `g_rattle`, `rt_depth`.
- `python3 rupture_measure.py out_v6` re-measures a render folder and prints every figure on this page except the "as heard" hit rows and the comparisons with v5, ending in PASS or FAIL on the hard checks. It now includes the hit and lead-up rows; it reproduced the v5 and v6 columns above. Loudness rows need ffmpeg.
- Built with Python 3.13, numpy 2.5.3, scipy 1.18.1. Seeds: S 5000, M 8960, L 12919 (the same as v5, which is why the tail is the same).

## Session record, Dec 1, 2026 (v6)

- **Changed:** the hit and the lead-up. The bed is v5's.
- **Saved:** `claude/rupture_synth_v6.py`, the updated `claude/rupture_measure.py` and this page in the project; the previous page kept as `claude/Sound Design Notes - Paraspace Rupture v5.md`. Earlier scripts untouched. Outputs delivered in chat: three WAVs, the audition file, both scripts.
- **Scripts run:** a measurement of the hit across v3 to v5, the library's raw blasts and its drum-like sounds; onset measurements of 17 newly copied recordings; `rupture_synth_v6.py`; `rupture_measure.py` on v4, v5 and v6.
- **Reviewed by Claude:** spectrograms and waveforms of the hit, the lead-up and the whole files; level curves of v5 against v6. No listening.
- **Approvals received:** none for v6. From the review of v5: the reverberation and rumble are fine.
- **Known defects:** none measured; see Known limits.
- **Next bounded task:** the director's listen. Then adjust the hit or lead-up from specific notes.
