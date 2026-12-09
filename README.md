# The Bones: "Love Me" Cinematic Edit

Production repository for a fully animated, rendered cinematic edit set in the world of *The Final Crusade*. The edit runs about 44 seconds: five black voice-over beats, four unbroken single shots, and a four-shot slow-motion montage that lands on each "love me" in the music.

## Contents

| Path | What it is |
| --- | --- |
| `docs/love-me-edit.md` | The edit document: concept, structure, timing map, shot list, montage, voice-over, ships, environments, effects, quality bar, sound design, open decisions |
| `docs/The_Final_Crusade_Worldbuilding.txt` | Worldbuilding document (plain-text export): history, Paraspace, fleets, ships |
| `docs/PROJECT_INSTRUCTIONS.md` | Standing production instructions: roles, source-of-truth order, edit and canon constraints, hardware and render-farm rules, review loop |
| `sound-design/notes/` | Sound design notes for the Paraspace rupture, v1 to v6 (v6 is current) |
| `sound-design/scripts/` | Python scripts that build and measure the rupture sound, v1 to v6 |

## Sound design scripts

`rupture_synth_v6.py` is the current rupture builder, and `rupture_measure.py` re-measures a render folder. Requirements: Python 3.10+, numpy, scipy (ffmpeg optional, for loudness rows).

```
python3 sound-design/scripts/rupture_synth_v6.py --library "/path/to/SFX Library" --preset all --out out_v6
python3 sound-design/scripts/rupture_measure.py out_v6
```

v5 and v6 build the sound from recordings in a local copy of the Sonniss GDC 2024 and 2026 game audio bundles. **Those recordings are not in this repository** and are subject to Sonniss's own licence, so you need your own copy of the bundles for v5 and v6. The scripts check each source file's SHA-256. v1 to v4 are fully procedural and need no external files.

The notes refer to project files by their original paths (`claude/rupture_synth_v6.py` and so on). In this repository those live under `sound-design/`. The current notes page is `sound-design/notes/rupture-v6-current.md`.

## Licence

- Code in `sound-design/scripts/` is MIT licensed (see `LICENSE`).
- Everything else, including the documents in `docs/` and `sound-design/notes/`, is copyright J.C. Letsche and Letsche Studios 2026, all rights reserved (see `NOTICE.md`). It is public to read, not to reuse.
