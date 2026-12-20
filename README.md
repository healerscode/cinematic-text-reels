# Cinematic text for vertical reels

A style guide and a small working kit for high-impact text in TikTok, Reels and Shorts videos. Made so that an AI agent can download it, match the examples, and check its own work.

**Watch first:** [examples/effects.mp4](examples/effects.mp4) (each effect, labelled) and [examples/life-path-1-preview.mp4](examples/life-path-1-preview.mp4) (a full reel on stand-in backgrounds).

![The effects](examples/effects-sheet.jpg)

## If you are an agent, read in this order

1. [GUIDE.md](GUIDE.md): the laws, the numbers, the effect recipes, the checklist.
2. [REBUILD-LIFE-PATH-1.md](REBUILD-LIFE-PATH-1.md): a full reel, beat by beat.
3. `reels/life-path-1.json`: the same plan as data. Copy it to start a new reel.

If you are a person: copy the prompt in [PROMPT-FOR-MUSE.md](PROMPT-FOR-MUSE.md).

## Setup

Python 3.9 or newer and ffmpeg. No accounts, no keys, no paid services, no GPU.

```bash
pip install -r requirements.txt
```

If ffmpeg is not on your PATH, set `FFMPEG=/path/to/ffmpeg`.

## Check it works

```bash
python3 kit/render.py reels/life-path-1.json --still 4.5 -o out/frame.png
python3 kit/check.py reels/life-path-1.json
```

Tested with Python 3.9, numpy 2.0, Pillow 11.3 and ffmpeg 6.0.

The still should match [examples/still-cobalt.jpg](examples/still-cobalt.jpg), and the checker should print `READY`.

## Make a reel

```bash
python3 kit/render.py reels/life-path-1.json -o out/reel.mp4
python3 kit/check.py reels/life-path-1.json out/reel.mp4
```

A 23 s reel took about 3 minutes on an 8-core laptop. Use `--workers 2` on a small machine.

## The reel file

```json
{"start": 0, "end": 3, "video": "../footage/shot1.mp4", "luma_matte": [0.07, 0.16], "exposure": 0.8}
```
A shot. Use `video` (path from the reel file) or a built-in `plate`: `summit`, `road`, `bloom`, `storm`, `ascend`, `end`. Optional `transition`: `whip`, `flash`, `drop`. `offset` starts later in the clip.

```json
{"text": "BLAZE", "role": "hero", "fx": "slam", "at": 4.0, "out": 5.25, "y": 890, "size": 330, "exit": "push"}
```
A line. `at` = fully readable and sound hits. `out` = gone. `fx`: `slam`, `rise`, `roll`, `track`, `focus`, `behind`, `cut`. `exit`: `cut`, `whip`, `push`, `embers`. Optional `sweep` (glint start time), `color` (`accent` or a hex code), `cue` (`hit`, `thump`, `whoosh`, `tick`, `shimmer`, `riser`, or `null` for silence).

## What is here

| Path | What |
|---|---|
| `kit/motion.py` | easing, type, every text effect |
| `kit/plates.py` | stand-in backgrounds and the subject matte |
| `kit/sound.py` | all sound, made from numpy, nothing sampled |
| `kit/render.py` | reel file to MP4 |
| `kit/check.py` | the self-check |
| `kit/sheet.py` | contact sheets |

## Good neighbours

For other tools, these public repos cover kinetic type well. Nothing here is copied from them.

- [iart-ai/kinetic-typography-skills](https://github.com/iart-ai/kinetic-typography-skills) (MIT): CSS, GSAP, Framer Motion and Remotion.
- [dricosnyman/kinetic-type-skills](https://github.com/dricosnyman/kinetic-type-skills) (MIT): Remotion styles with a gallery.
- [reelstyles/kinetic-typography-skill](https://github.com/reelstyles/kinetic-typography-skill) (MIT): full type films with HyperFrames.

What this one adds: Python and ffmpeg only, sound locked to the landing frame, and a checker.

## License

Code and text: MIT, see [LICENSE](LICENSE). Fonts: Anton, Cinzel and DM Sans under the SIL Open Font License 1.1; their licenses are in `fonts/`. The names "The Healer's Code" and "healerscode.com" are not covered by the MIT license.
