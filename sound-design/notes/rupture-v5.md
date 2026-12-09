# Sound design notes: Paraspace rupture v5 (record)

Updated Dec 1, 2026 · written by Claude

**Status: reviewed by the director on Dec 1, 2026 and superseded by v6. Verdict: the reverberation and rumble are fine, particularly on the Michael; the rupture itself is very weak and timpani-like; the lead-up should be sharper. v6 keeps v5's rumble and replaces the hit and the lead-up. This page is kept as the record of v5. The current page is `claude/Sound Design Notes - Paraspace Rupture.md`.**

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

## What v5 is

Every layer of v5 starts as a recording from the director's SFX Library (Sonniss GDC 2024 and 2026 bundles). The script cuts, slows, filters, layers and levels them. No sound in it is synthesized.

1. **Lead-up.** A wind gust, a deep fire whoosh and the tank mine's own tail played backwards. All three slow down as they swell, so the pitch falls, under a lowpass that closes. Then a vacuum of true silence.
2. **Crack and boom.** On the frame: a tank mine and an RPG a few milliseconds apart. Just behind them: a recorded explosion, two different howitzer shots (one each side), and a real thunder crash. A rifle shot adds a little edge.
3. **A brief tear.** Cotton being ripped, slowed so it falls in pitch, with a slight waver. 0.20, 0.30 or 0.45 seconds. It is the loudest thing in its own band while it lasts.
4. **Then only low end.** The thunder rolls on, the low end of a long explosion carries the rumble, smaller blasts (fireworks bursts, further howitzer shots) keep arriving, and on larger hulls a metal rail pack shakes. Once the tear has gone, everything above about 220 Hz is filtered away.

Size works as it does in the world: a bigger hull is the same event played slower, lower and longer, with more thunder, rumble and rattle.

| | S fighter | M escort (Crusader scale) | L Michael |
| --- | --- | --- | --- |
| File | `rupture_S_fighter_v5.wav` | `rupture_M_escort_v5.wav` | `rupture_L_michael_v5.wav` |
| Lead-up | 6 frames (0.250 s) | 10 frames (0.417 s) | 16 frames (0.667 s) |
| Hit lands on | sample 12,000 | sample 20,000 | sample 32,000 |
| Blast recordings played at | 95% speed | 78% speed | 62% speed |
| Tear | 0.20 s | 0.30 s | 0.45 s |
| Aftershocks | 4 | 9 | 20 |
| Rattle and shudder | almost none | some | full |
| Length | 2.45 s | 5.42 s | 10.67 s |

All files are 48 kHz, 24-bit stereo. `rupture_v5_audition_S-M-L.wav` plays the three back to back: the hits land at 0.25 s, 3.87 s and 10.53 s.

## Sync

Unchanged. The lead-up comes first and is a whole number of frames at 24 fps; the hit is on frame 6, 10 or 16 of the clip. Put that frame on the cut. Checked on the rendered files: the vacuum before the hit is digital silence and the first sound is on the hit sample exactly.

## Sources

| Layer | Recording | Pack (bundle) |
| --- | --- | --- |
| Hit | `Tank Mine - EXPLOSION - Mounted on Metal Beam - DISTANT - AMBEO BLD.wav` | Pole Position, The Warfare 2 Library (2024, 6 of 9) |
| Hit | `RPG - FIRING AND IMPACT - Through Car Roof Hit Metal - XY - MKH8040.wav`, first quarter second | same |
| Body, aftershocks | `Haubits FH77 Howitzer - FIRING - Multiple Shots 2 - FRONT - MKH8060.wav`, shots 1, 2, 5, 6 | same |
| Body | `EXPLReal_Medium Realistic Explosion 15_DDUMAIS_NONE.wav` | DavidDumais, Explosion SFX Pack (2024, 1 of 9) |
| Rumble | `EXPLDsgn_Nuclear Explosion 07_DDUMAIS_NONE.wav`, low end only | same |
| Thunder | `STORM_Texas Rain Thunder Initial Crash Boom Storm 01 Clap Lightning_ESM_CPS.wav`, from the main clap | Epic Stock Media, Public Spaces (2026, 2 of 5) |
| Crack | `Lynx 50 - FIRING - Take 1 - 65m Behind - ORTF - CM3.wav`, shot 1 | Pole Position, Lynx 50 Cal Sniper Rifle (2024, 5 of 9) |
| Aftershocks | `13 Fireworks_powerful explosions_multiples in a row_near.wav`, four bursts | Ivo Vicic, Fireworks FX (2026, 3 of 5) |
| Rattle | `Metal_Rails_Pack_Rumble_Rattle_Shake_Vibrate_Debris_Mkh8040_Seismic_Activities_03.Wav` | The Soundcatcher, Seismic Activities (2024, 8 of 9) |
| Tear | `CLOTHRip_CottonRips44_InMotionAudio_TornTShirt.wav`, `CLOTHRip_CottonRips13_InMotionAudio_TornTShirt.wav` | InMotionAudio, Torn T-Shirt (2024, 2 of 9) |
| Lead-up | `WHSH_Airy-Whoosh Wind Gust 11_RSCPC_DW.wav` | Rescopic Sound, Distinct Whooshes (2024, 6 of 9) |
| Lead-up | `FIREWhsh_Whoosh Fire Deep Growl Monster Saturated Crisp 03_ESM_EMWI.wav` | Epic Stock Media, Elemental Mutation (2026, 2 of 5) |
| Lead-up | the tank mine's tail, reversed | as above |

Thirteen files. The script records each one's SHA-256 and refuses a file that differs, since the cut points were measured on these exact files.

**How they were chosen.** The library holds 954 WAVs. 67 were picked by name and measured for pitch, hum lines, low-end weight and onset before anything was built. Left out because they measured as pitched or ringing: the three trailer booms, the Bluezone cinematic boom (a steady line at 69 Hz), all nine bass drops and downers, the Haunted Metal booms, the NoiseBox hits and the Cinematic Hit. Left out for steady hum lines: the geofon metal rattle and the interior thunder rumble. Left out for a whine at 1 to 2 kHz: Vortex In.

**Licence.** The bundles' licence was read (both the 2024 and 2026 copies say the same). It grants royalty-free use and modification in personal and commercial projects, including film sync, with no attribution. It forbids reselling the sounds as they come and claiming authorship of the original recordings. It also has a clause headed "No AI training or usage"; its text forbids using the sounds to train or develop AI. Nothing here trains a model; the work is cutting and filtering audio. Whether that heading reaches an AI assistant doing the editing is the director's call as licensee. See open item 2. Claude is not a lawyer.

**Handling.** 71 files (539 MB) were copied from the SFX Library to Claude's private cloud workspace for measuring and rendering. Nothing was written to the Mac and nothing in the SFX Library was changed.

## Measured, v4 against v5

| | S v4 | S v5 | M v4 | M v5 | L v4 | L v5 |
| --- | --- | --- | --- | --- | --- | --- |
| Pitch in the low end (0.35 = pure noise, 1 = a pure tone; v3 scored 0.81, 0.71, 0.61) | 0.47 | 0.36 | 0.37 | 0.38 | 0.37 | 0.39 |
| Unevenness of the decay (v3's drum-like decay scored about 1.8 dB) | 3.5 dB | 3.0 dB | 2.7 dB | 3.6 dB | 3.1 dB | 3.4 dB |
| Bass against mids as heard, half second after the hit | +3.9 dB | +5.0 dB | +4.8 dB | +4.2 dB | +5.6 dB | +5.3 dB |
| Bass against mids as heard, tail (0.5 to 2 s) | +32.9 dB | +26.7 dB | +26.5 dB | +29.2 dB | +26.7 dB | +29.2 dB |
| Level of the 20 to 60 Hz band, half second after the hit | -24.5 dBFS | -26.1 dBFS | -20.1 dBFS | -20.3 dBFS | -16.4 dBFS | -18.0 dBFS |
| Level of the 60 to 250 Hz band, half second after the hit | -19.0 dBFS | -19.7 dBFS | -15.6 dBFS | -16.6 dBFS | -11.9 dBFS | -12.7 dBFS |
| Energy below 250 Hz | 92% | 88% | 93% | 93% | 95% | 95% |
| Ticks above 1 kHz in the tail | 0 | 0 | 0 | 0 | 0 | 0 |
| Time to fall 20 dB | 1.15 s | 1.32 s | 1.91 s | 2.10 s | 3.79 s | 4.11 s |
| Loudest moment (LUFS) | -15.3 | -16.2 | -11.9 | -13.0 | -8.9 | -9.8 |
| True peak (dBTP) | -7.7 | -8.3 | -3.7 | -4.3 | -1.2 | -1.2 |

How the first two rows are measured. Pitch: each 120 ms slice of the low end is compared with itself one cycle later; a tone repeats and scores near 1, and plain bass noise scores about 0.35. Unevenness: how far the level strays from a straight-line decay. For scale, the untouched blast and thunder recordings score 0.29 to 0.40 for pitch and 2.8 to 5.6 dB for unevenness.

The tail row is measured with a tighter method than in earlier versions of this page, so the v4 figures differ from the ones printed before. At these values it means one thing: the tail is bass and nothing else.

v5 only:

| | S | M | L |
| --- | --- | --- | --- |
| Tear against everything else in its own band while it lasts (v4: +7.3, +11.3, +12.1) | +5.4 dB | +8.4 dB | +10.3 dB |
| Tear's spectral centre, first quarter to last | 1106→608 Hz | 853→462 Hz | 706→269 Hz |
| Loudest thing above 700 Hz later than 0.2 s after the tear, against the hit's own upper band | -62 dB | -62 dB | -54 dB |
| Lead-up level against the hit | -14.7 dB | -14.3 dB | -13.7 dB |
| Lead-up spectral centre, first third to last third | 338→113 Hz | 329→102 Hz | 335→122 Hz |
| Loudest 20 ms comes this long after the hit | 48 ms | 66 ms | 57 ms |
| Loudest later moment, against the hit | -4.1 dB | -2.7 dB | -1.3 dB |
| Left against right, first 1.5 s | 0.2 dB apart | 0.2 dB apart | level |
| Loudness lost on laptop-class speakers | 1.9 LU | 2.3 LU | 3.0 LU |
| Loudness lost on phone-class speakers | 6.6 LU | 7.5 LU | 9.1 LU |
| Level lost when summed to mono | 0.5 dB | 0.6 dB | 0.4 dB |

The escort sits 3.2 LU under the Michael and the fighter 6.4 LU under it (v4: 3.0 and 6.4).

Other checks, all passed: the three files and all 27 stems rebuild bit for bit on a rerun; four in-between sizes (0.25, 0.67, 0.80, 0.91) render cleanly with the same balance and no ticks; format confirmed as 48 kHz 24-bit stereo; no clipping, no DC offset, clean end.

## Known limits

1. **Not auditioned.** Everything above is measurement. The numbers show v5 keeps v4's balance and is not pitched; they cannot show whether it finally sounds like a rupture.
2. **A little less bass level than v4.** Recordings have sharper peaks than noise, so less fits under the same peak. Across the three sizes the bass bands sit 0.2 to 1.6 dB lower and the loudest moment about 1 LU lower. The balance of bass to mids is the same as v4.
3. **The recordings are shaped, not left alone.** The script sets how fast the whole boom dies away, puts back some irregular dips that layering irons out, overdrives the low end moderately for density, and keeps v4's low-end shudder on larger hulls. An earlier draft with heavier overdrive was up to 1 LU louder but put more grit above the bass; the lighter setting was kept.
4. **Three of the thirteen sources are designed library sounds, not raw field recordings:** the long explosion used for the rumble, the wind gust and the fire whoosh.
5. **The rifle crack is quiet.** It was turned down so the tear leads the upper band. If the hit wants more edge, `g_crack` is the control.
6. **On the Michael the body stays close to the hit.** Its loudest later moment is 1.3 dB under the hit (v4: 0.3 dB). The crack and tear exist only at the hit, so it should still read as the event; flagged because the direction is that everything moves from the hit.
7. **The Michael is long.** 10.7 s against M2's 3 to 4 s hold. It has fallen 20 dB by 4.1 s after the hit.
8. **No shared room.** v4 put its layers in one synthetic low room. v5 does not; each recording brings its own space.

## Open items for the director

1. **Listen** to the audition file.
2. **Licence clause.** Confirm you are content that using these sounds through Claude sits inside the Sonniss "No AI training or usage" clause as you read it (see Sources). If not, v5 should not go into the edit and the sources need to come from elsewhere.
3. **Where the files should live on the Mac.** Claude has access to the SFX Library folder only and has written nothing there. Name a folder (for example `08_Audio`) if you want the WAVs and script placed on the Mac.
4. **Shudder and rattle.** Claude's reading of "bone-rattling", unanswered from v3. Keep, deepen or remove.
5. **Edit doc.** Its Signature sounds entry still lists "a crackle of cooling sparks under the tail". The sound has had none since v3. The document has not been changed.
6. **Lead-up over the previous shot.** Unanswered from v2: the Michael's lead-up starts 16 frames before the M2 cut, over the end of M1.
7. **Perspective in space.** Unanswered from v1: heard clean, or through the airframe and helmet like other space effects. v5 is built clean.
8. **Which class is "mid".** Still Crusader scale. Proposed sizes for the rest: Steeple 0.67, Cathedral 0.80, Radiance 0.91.
9. **Level spread between sizes.** Kept at v4's: escort about 3 LU and fighter about 6.4 LU under the Michael. Never confirmed.

## Version history

| Version | Outcome | Notes |
| --- | --- | --- |
| v1 | Rejected Dec 1 | Thunder crackle, hit on sample 0, no lead-up. Record and the nuelprod study: `claude/Sound Design Notes - Paraspace Rupture v1.md` |
| v2 | Rejected Dec 1 | Lead-up, deep boom, long tear, spark crackle. Script: `claude/rupture_synth_v2.py` |
| v3 | Rejected Dec 1 | Bass-dominant, clean tail, brief tear; pitched bass voices. Script: `claude/rupture_synth_v3.py` |
| v4 | Superseded, no verdict recorded | No oscillators: noise and pressure pulses. Record, and why v3 sounded like a drum: `claude/Sound Design Notes - Paraspace Rupture v4.md`. Script: `claude/rupture_synth_v4.py` |
| v5 | Awaiting review | This page. Recorded sources. Script: `claude/rupture_synth_v5.py` |

## Reproduce

- `python3 rupture_synth_v5.py --library "/path/to/SFX Library" --preset all --out out_v5` rebuilds the three files bit for bit (checked by rerun). The `--library` argument can be left out if the `RUPTURE_SFX_LIBRARY` environment variable is set.
- `python3 rupture_synth_v5.py --size 0.91 --name rupture_radiance --out out_v5` renders another class. Add `--stems` for the nine layers. `--seed` gives a different take of the same design (aftershock timing, rattle, dips).
- Every artistic control is in the `ANCHORS` table at the top of the script, three columns for the three sizes. The ones most likely to be wanted: `g_rumble`, `g_thunder` and `g_body` for weight; `eq_db` for the bass the ear hears; `speed` for how much a bigger hull slows the blasts; `fall20` for how fast it dies away; `g_tear` and `tr_dur` for the tear; `g_crack` for edge; `g_after` for aftershocks; `g_rattle` and `rt_depth` for rattle and shudder; `g_lead` for the lead-up.
- Which recording feeds which layer is in the `SOURCES` and `EVENT` tables just above.
- `python3 rupture_measure.py out_v5` re-measures a render folder and prints every figure on this page, ending in PASS or FAIL on the hard checks (sync, silence before the hit, no ticks, nothing above the bass after the tear, no clipping). It works on any version's folder; it reproduced the v4 and v5 columns above. Loudness rows need ffmpeg.
- Built with Python 3.13, numpy 2.5.3, scipy 1.18.1. Seeds: S 5000, M 8960, L 12919.

## Session record, Dec 1, 2026 (v5)

- **Changed:** method. Synthesis replaced by recorded sources, as approved.
- **Saved:** `claude/rupture_synth_v5.py`, `claude/rupture_measure.py` (the measurements, in one file, saved to the project for the first time) and this page in the project; the previous page kept as `claude/Sound Design Notes - Paraspace Rupture v4.md`. Earlier scripts untouched. Outputs delivered in chat: three WAVs, the audition file, the script.
- **Scripts run:** library survey and onset measurements (in Claude's workspace), `rupture_synth_v5.py`, and the measurement scripts used for v3 and v4 plus two new checks (upper band after the tear; left and right balance).
- **Reviewed by Claude:** spectrograms, waveforms and level curves of all three files and of the tear and lead-up alone. No listening.
- **Approvals received:** the recorded-source method. Nothing about v5 itself.
- **Known defects:** none measured; see Known limits.
- **Next bounded task:** the director's listen. Then either adjust v5 from specific notes or answer open items 2 to 9.
