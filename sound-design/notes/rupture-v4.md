# Sound design notes: Paraspace rupture v4 (record)

Updated Dec 1, 2026 · written by Claude

**Status: superseded by v5 on Dec 1, 2026. No verdict on v4 was recorded; the director approved moving to recorded sources. This page is kept as the record of v4 and of why v3 sounded like a drum. The current page is `claude/Sound Design Notes - Paraspace Rupture.md`.**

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

## Why v3 sounded like a drum

v3 got its bass from pitched voices: a sine that falls in pitch, the same an octave up, a buzzing growl, and low resonances that also fell in pitch. All of them started on one sample and died away in one smooth curve. A pitched tone that drops and decays smoothly from a single clean onset is how a kick drum is synthesized. The fighter was the shortest and highest of the three, so it was the most drum-like.

## What v4 is

v4 has no oscillators. Every layer is noise or a pressure pulse.

1. **Lead-up.** Noise bands falling in pitch and swelling, with bass arriving last, into a vacuum that is now true silence.
2. **Crack and boom.** A short, dark, ragged crack. The boom is a tight cluster of pressure pulses, no two arriving together, with low noise blooming just behind it. The hit is the loudest moment and everything settles from it.
3. **A brief tear.** A band of noise whose centre falls and warbles, with fused rip grains. 0.20, 0.30 or 0.45 seconds.
4. **Then only low end.** Deep rolling noise, smaller duller pulses still arriving through the tail, and on larger hulls a rattle of irregular low bursts and an uneven shudder. After the tear, everything above 300 Hz is filtered away.

| v3 element | v4 replacement | Why |
| --- | --- | --- |
| Falling sine sub with overtones | Deep noise, roughly 20 to 100 Hz, rolling | Noise has no note |
| Same drop an octave up | Low noise body, 30 to 200 Hz, highs dying first | Same weight, no pitch |
| Low resonances falling in pitch | A cluster of pressure pulses spread over 30 to 130 ms | A ragged onset instead of one clean strike |
| One smooth decay | Aftershock pulses and uneven rolling in the tail | A drum falls away like a ruler; this does not |
| Growl buzzing at a fixed low pitch | Low noise chopped by irregular bursts | Rattle with no pitch |
| Falling tone in the lead-up | Falling noise bands only | A pitch bend into a hit is a drum fill |
| Pitched, falling tear tone | Noise band with a falling, warbling centre | It still falls and warbles; it no longer plays a note |

| | S fighter | M escort (Crusader scale) | L Michael |
| --- | --- | --- | --- |
| File | `rupture_S_fighter_v4.wav` | `rupture_M_escort_v4.wav` | `rupture_L_michael_v4.wav` |
| Lead-up | 6 frames (0.250 s) | 10 frames (0.417 s) | 16 frames (0.667 s) |
| Hit lands on | sample 12,000 | sample 20,000 | sample 32,000 |
| Pulses in the hit | 7 over 30 ms | 11 over 60 ms | 23 over 130 ms |
| Tear | 0.20 s | 0.30 s | 0.45 s |
| Rattle and shudder | almost none | some | full |
| Length | 2.45 s | 5.42 s | 10.67 s |

All files are 48 kHz, 24-bit stereo. `rupture_v4_audition_S-M-L.wav` plays the three back to back: the hits land at 0.25 s, 3.87 s and 10.53 s.

## Sync

Unchanged. The lead-up comes first and is a whole number of frames at 24 fps; the hit is on frame 6, 10 or 16 of the clip. Put that frame on the cut.

## Measured, v3 against v4

| | S v3 | S v4 | M v3 | M v4 | L v3 | L v4 |
| --- | --- | --- | --- | --- | --- | --- |
| Pitch in the low end (0.35 = pure noise, 1 = a pure tone) | 0.81 | 0.47 | 0.71 | 0.37 | 0.61 | 0.37 |
| Unevenness of the decay (a smooth decay scores about 1.8 dB) | 1.8 dB | 3.5 dB | 1.9 dB | 2.7 dB | 2.3 dB | 3.1 dB |
| Bass against mids as heard, half second after the hit | +3.3 dB | +3.9 dB | +5.1 dB | +4.8 dB | +4.8 dB | +5.6 dB |
| Bass against mids as heard, tail (0.5 to 2 s) | +14.5 dB | +28.5 dB | +16.2 dB | +16.5 dB | +15.0 dB | +19.6 dB |
| Level of the 20 to 60 Hz band, half second after the hit | -25.2 dBFS | -24.5 dBFS | -19.6 dBFS | -20.1 dBFS | -14.5 dBFS | -16.4 dBFS |
| Level of the 60 to 250 Hz band, half second after the hit | -17.8 dBFS | -19.0 dBFS | -14.1 dBFS | -15.6 dBFS | -10.7 dBFS | -11.9 dBFS |
| Energy below 250 Hz | 91% | 92% | 94% | 93% | 94% | 95% |
| Ticks above 1 kHz in the tail | 0 | 0 | 0 | 0 | 0 | 0 |
| Time to fall 20 dB | 1.02 s | 1.15 s | 2.20 s | 1.91 s | 4.33 s | 3.79 s |
| Loudest moment (LUFS) | -14.6 | -15.3 | -11.3 | -11.9 | -8.3 | -8.9 |
| True peak (dBTP) | -8.2 | -7.7 | -4.7 | -3.7 | -1.2 | -1.2 |

How the first two rows are measured. Pitch: each 120 ms slice of the low end is compared with itself one cycle later; a tone repeats and scores near 1, and plain bass noise scores about 0.35. Unevenness: how far the level strays from a straight-line decay.

v4 only:

| | S | M | L |
| --- | --- | --- | --- |
| Tear against everything else in its own band while it lasts | +7.3 dB | +11.3 dB | +12.1 dB |
| Lead-up level against the hit | -14.0 dB | -11.8 dB | -12.2 dB |
| Lead-up spectral centre, first third to last third | 417→219 Hz | 369→180 Hz | 298→142 Hz |
| Loudness lost on laptop-class speakers | 2.9 LU | 2.2 LU | 2.5 LU |
| Loudness lost on phone-class speakers | 7.9 LU | 7.5 LU | 8.6 LU |
| Level lost when summed to mono | 0.4 dB | 0.5 dB | 0.3 dB |

The escort sits 3.0 LU under the Michael and the fighter 6.4 LU under it.

## Known limits

1. **Not auditioned.** Everything above is measurement.
2. **A little less bass level than v3.** The balance is as bass-heavy as v3, but noise packs less energy under the same peak than a tone does, so most of the bass bands sit 0.5 to 2 dB lower.
3. **The fighter is still the least noise-like.** It scores 0.47 for pitch against 0.37 for the other two. A short low thud has little time to reveal that it is noise.
4. **Still procedural.** No recordings; nothing downloaded.
5. **The Michael is long.** 10.7 s against M2's 3 to 4 s hold. It has fallen 20 dB by 3.8 s after the hit.

## Method: where this stands after four versions

Each version fixed what was named and exposed something else: tinny, then thin in the bass, then drum-like. All four were built by synthesis and judged by measurement, because Claude cannot hear them. If v4 still reads as synthetic, the next step should be a change of method rather than a fifth tuning pass: build the boom from recorded sources (thunder, explosions, sonic booms), which is what the edit doc itself recommends, and keep this script for the lead-up, the tear and the size scaling. That needs either recordings the director supplies or permission to download licence-clean ones. Proposal, unapproved.

## Open items for the director

1. **Listen** to the audition file.
2. **Recorded sources.** See Method above: approve or decline that route if v4 falls short.
3. **Shudder and rattle.** Claude's reading of "bone-rattling", unanswered from v3. Keep, deepen or remove.
4. **Edit doc.** Its Signature sounds entry still lists "a crackle of cooling sparks under the tail". The sound has had none since v3. The document has not been changed.
5. **Lead-up over the previous shot.** Unanswered from v2: the Michael's lead-up starts 16 frames before the M2 cut, over the end of M1.
6. **Perspective in space.** Unanswered from v1: heard clean, or through the airframe and helmet like other space effects. v4 is built clean.
7. **Which class is "mid".** Still Crusader scale. Proposed sizes for the rest: Steeple 0.67, Cathedral 0.80, Radiance 0.91.

## Version history

| Version | Outcome | Notes |
| --- | --- | --- |
| v1 | Rejected Dec 1 | Thunder crackle, hit on sample 0, no lead-up. Record and the nuelprod study: `claude/Sound Design Notes - Paraspace Rupture v1.md` |
| v2 | Rejected Dec 1 | Lead-up, deep boom, long tear, spark crackle. Script: `claude/rupture_synth_v2.py` |
| v3 | Rejected Dec 1 | Bass-dominant, clean tail, brief tear; pitched bass voices. Script: `claude/rupture_synth_v3.py` |
| v4 | Awaiting review | This page. Script: `claude/rupture_synth_v4.py` |

## Reproduce

- `python3 rupture_synth_v4.py --preset all --out out_v4` rebuilds the three files bit for bit (checked by rerun).
- `python3 rupture_synth_v4.py --size 0.91 --name rupture_radiance --out out_v4` renders another class. Add `--stems` for the ten layers. `--seed` gives a different take of the same design.
- Every artistic control is in the `ANCHORS` table at the top of the script, three columns for the three sizes. The ones most likely to be wanted: `g_rumble` and `g_body` for weight; `sh_n` and `sh_spread` for how ragged the hit is; `g_after` for the aftershocks; `g_rattle` and `rt_depth` for rattle and shudder; `tr_dur` and `g_tear_band` for the tear.
- Built with Python 3.13, numpy 2.5.3, scipy 1.18.1. Seeds: S 4000, M 7960, L 11919.
