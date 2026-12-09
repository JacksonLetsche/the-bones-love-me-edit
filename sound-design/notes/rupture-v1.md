# Sound design notes: nuelprod study and Paraspace rupture v1

Session of Nov 30, 2026 · written by Claude

**Status: v1 was reviewed and REJECTED by the director on Dec 1, 2026: too small and tinny for every ship type. Superseded by v2; current notes are in `claude/Sound Design Notes - Paraspace Rupture.md`. This page is kept as the record of v1 and of the nuelprod study.**

*(In this repository the project's `claude/` files live under `sound-design/`. See the README.)*

## 1. What nuelprod does

Nuel (@nuelprod) is an Italian composer and producer: verified, about 31.5K followers, 25 posts, bio "Synth Alchemist". His recent reels are anime fight scenes with the sound rebuilt live on hardware, clip on top and hands on the synths below (Evangelion, One Piece, My Hero Academia, Black Clover, Fate, Fire Force). Two of them have passed 2 million plays.

**How this was studied.** The profile, the captions and stats of his 12 pinned and latest reels, and a machine listen-through of two impact-heavy reels (Garp's Galaxy Impact, Bakugo vs All For One). The layer descriptions below come from that listening tool, checked against his own captions. Where the two disagreed about gear, the captions win.

**His rig, per his captions**

- Arturia MiniFreak: build-up sweeps, sub and bass, granular textures.
- Mutable Instruments Plaits into a 100 Grit distortion: the blasts and impacts, with pitch and modulation changed on every hit.
- Moog Grandmother: shaped tonal elements, such as the AT Field in the Evangelion clip.

**Technique notes**

1. One voice, one job. Sub, mid body, leading-edge snap, noise texture and a pitched element are separate layers that stay out of each other's band.
2. The sub is a clean, centred sine drop, roughly 40 to 80 Hz, landing with the hit.
3. The weight comes from a driven mid layer, not from the sub: oscillators and noise pushed through distortion. That is the part a phone speaker can reproduce.
4. Everything moves in pitch. Sweeps rise into a hit and fall out of it; nothing sits on one note.
5. Texture is granular: noise chopped by fast modulation so it crackles instead of hissing.
6. Contrast makes size. Build, then near-silence, then the hit. The gap does as much work as the hit.
7. The hit lands exactly on the cut or the flash. Nothing leads it.
8. Sub in the middle, noise and tail wide.
9. It is performed, so no two hits are identical.

**What transfers to the rupture**

| nuelprod habit | In rupture v1 | Reason |
| --- | --- | --- |
| One job per layer | Yes | Sub, crash, snap, tear, sparks |
| Centred sine sub drop | Yes | Pitch and length scale with the hull |
| Driven mid body | Yes | Two-band saturation keeps the hit present on small speakers |
| Pitch movement | Yes | The tear falls 1 to 1.5 octaves while it warbles; the sub drops |
| Granular crackle | Yes | Rip clicks inside the tear, spark crackle in the tail |
| Hit on the cut | Yes | The hit is on sample 0 of every file |
| Per-hit variation | Available | Each size has its own seed; `--seed` gives another take |
| Build-up riser | **No** | Canon makes the crash and the tear simultaneous, and M2's exit happens on the cut. A riser would announce the ship before the stretch frame |
| Silence before the hit | Not in the file | It is a mix move: duck M1's tail for 2 to 3 frames before the M2 cut. Proposal, unapproved |

## 2. Canon the sound follows

- **Worldbuilding doc, Paraspace Interactions.** The rupture is heard despite vacuum because of dimensional tearing. It is "a single crash of thunder simultaneous with a brief, warbling, tearing note". Its volume scales with the size of the hull warping: Michaels and Abaddons give bone-shaking booms, small vessels a thud.
- **Edit doc, Signature sounds.** Thunder-crack, a short pitch-bent tearing layer, a sub boom scaled with the ship, and a crackle of cooling sparks under the tail. A fighter is a thud; Headstone Engine's arrival in M2 shakes the room.

## 3. Rupture v1

**Files.** 48 kHz, 24-bit, stereo WAV. The hit is on sample 0, so the clip start goes on the cut frame.

| File | Stands for | `--size` |
| --- | --- | --- |
| `rupture_S_fighter_v1.wav` | Fighter-scale hull | 0.0 |
| `rupture_M_escort_v1.wav` | Crusader-class escort scale | 0.5 |
| `rupture_L_michael_v1.wav` | Michael-class (Headstone Engine) | 1.0 |
| `rupture_v1_audition_S-M-L.wav` | The three back to back at their delivered levels: S at 0.0 s, M at 2.8 s, L at 9.3 s | |

**Layers**

| Layer | What it is | How it scales with the hull |
| --- | --- | --- |
| thunder | Many shock fronts (N-waves) arriving over a window, each later one duller and wider | 10 fronts in 28 ms for a fighter; 2,000 over 4.6 s for a Michael |
| snap | Broadband leading-edge crack | Almost absent on a fighter |
| rumble | Noise in half-octave bands, highs dying first: crash body on top, rolling low end below | Decay constant of the lowest band: 0.06 s, 0.6 s, 1.6 s |
| sub | Centred sine drop, saturated so its harmonics survive small speakers | 132→74 Hz, 84→41 Hz, 60→26 Hz; larger hulls add a slower swell and a shake in the tail (7.5 Hz on the Michael) |
| punch | Short mid-bass knock | Carries the fighter's thud; minor on a Michael |
| tear | Falling, warbling inharmonic tone, decelerating rip clicks, shredded noise | 0.24 s from 1,700 Hz; 0.44 s from 920 Hz; 0.72 s from 520 Hz |
| sparks | Sparse noisy ticks that fall in pitch as they cool | 16 over 0.5 s; 90 over 2.4 s; 320 over 6.5 s, some of them low pops |

**Measured**

| | S fighter | M escort | L Michael |
| --- | --- | --- | --- |
| Length | 1.8 s | 5.5 s | 12.0 s |
| True peak | -12.3 dBTP | -7.6 dBTP | -1.0 dBTP |
| Loudest moment (max momentary) | -26.9 LUFS | -16.3 LUFS | -9.5 LUFS |
| Same, everything below 200 Hz removed | -32.3 LUFS | -17.9 LUFS | -10.8 LUFS |
| Time to fall 20 dB | 0.20 s | 1.03 s | 2.89 s |
| Time to fall 40 dB | 0.37 s | 2.54 s | 6.35 s |
| Hit position | sample 0 | sample 0 | sample 0 |
| Separate claps after the hit | 0 | 0 | 0 |
| Level lost when summed to mono | 0.1 dB | 0.3 dB | 0.3 dB |

The escort sits 6.8 LU under the Michael and the fighter 17.4 LU under it. Levels are relative on purpose: the three files share one gain structure, so dropping them on a timeline keeps the size relationship. Normalising them would erase it.

## 4. Known limits

1. **Procedural, not recorded.** The edit doc asks for a real thunder-crack. v1's crash is a synthesis model, with no samples and nothing downloaded. A recorded crack can replace the `thunder` and `snap` stems later.
2. **Not auditioned.** Levels, timing, decay, spectra and mono behaviour were measured. Whether the tear reads as tearing or as a laser is a question for ears.
3. **"Directly proportional" is compressed.** A Michael is thousands of times longer than a fighter. Taken literally that is a level range of 70 dB or more, which no mix can carry, so size is told by level, pitch, length and density together.
4. **The Michael's tail outlasts M2.** M2 holds 3 to 4 seconds; the file runs 12. It has fallen 20 dB by 2.9 s, so a cut or fade at M3 loses little.
5. **The fighter's thud lives below 200 Hz.** It loses about 5 LU on a small speaker, where the Michael loses about 1.
6. **No perspective filter.** The files are full range.

## 5. Decisions needed from the director

1. **Does it sound right?** Listen on headphones or real speakers; a phone will not play the sub.
2. **Perspective in space.** The edit doc's mix rule puts every space effect behind the airframe and helmet. The worldbuilding doc says the rupture is heard because of dimensional tearing, with no medium. Is the rupture the one sound that arrives clean in M2, or does it take the helmet filter too?
3. **Which class is "mid".** v1 maps the middle file to Crusader scale. M2's nearer ranks are Radiance and Crusader. Proposed sizes for the other classes, from log hull length: Steeple 0.67, Cathedral 0.80, Radiance 0.91.
4. **Recorded thunder.** Keep the procedural crash, or source a licence-clean recording for the crack.
5. **Level spread.** 6.8 and 17.4 LU below the Michael, or wider, or narrower.

## 6. Reproduce

- Script: `rupture_synth.py` (saved to this project as `claude/rupture_synth.py`). One control, `--size` from 0.0 to 1.0; every other value is interpolated from three anchor columns in `ANCHORS`.
- `python3 rupture_synth.py --preset all --out out` rebuilds the three files bit for bit (checked by rerun).
- `python3 rupture_synth.py --size 0.91 --name rupture_radiance --out out` renders another class.
- Add `--stems` for the eight layers as separate files.
- Built with Python 3.13, numpy 2.5.3, scipy 1.18.1. Seeds: S 1000, M 4960, L 8919.

## Sources

- [@nuelprod on Instagram](https://www.instagram.com/nuelprod/)
- [Garp Galaxy Impact reel](https://www.instagram.com/reel/Df7nxCjvYnJ/)
- [Bakugo vs All For One reel](https://www.instagram.com/reel/DgLEhE5P1bp/)
- *The Final Crusade* worldbuilding document and the "Love Me" edit document (project files)
