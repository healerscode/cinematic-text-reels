# Cinematic text for vertical reels

The standard for how The Healer's Code videos are made: a style guide, a template for each format and a small working kit for high-impact text in TikTok, Reels and Shorts. An AI agent can download it, follow it and check its own work.

> **Use this as the guide and overall template for every video.** It is not feedback on one video. The Life Path 1 reel inside is a worked example of the method. The end card is approved and stays as it is.

**Watch first:** [examples/effects.mp4](examples/effects.mp4) (each effect, labelled) and [examples/life-path-1-preview.mp4](examples/life-path-1-preview.mp4) (a full reel on stand-in backgrounds).

![The effects](examples/effects-sheet.jpg)

## If you are an agent, read in this order

1. [AGENTS.md](AGENTS.md): how to use this standard, what is fixed and what you choose.
2. [GUIDE.md](GUIDE.md): the laws, the shape of a video, the numbers, the effects, the checklist.
3. [FORMATS.md](FORMATS.md): short hook, text reel, list, quote, talking head. Each has a template in `templates/`.
4. [EXAMPLE-LIFE-PATH-1.md](EXAMPLE-LIFE-PATH-1.md): the standard applied once, beat by beat.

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

## Make a video

```bash
cp templates/list.json reels/my-video.json      # the closest format, then fill in words, times and footage
python3 kit/render.py reels/my-video.json -o out/my-video.mp4
python3 kit/check.py reels/my-video.json out/my-video.mp4
```

A 24.5 s reel took about 2 to 3 minutes on an 8-core laptop. Use `--workers 2` on a small machine.

## The reel file

```json
{"start": 0, "end": 3, "video": "../footage/shot1.mp4", "luma_matte": [0.07, 0.16], "exposure": 0.8}
```
A shot. Use `video` (path from the reel file) or a built-in `plate`: `summit`, `road`, `bloom`, `storm`, `ascend`, `end`. Optional `transition`: `whip`, `flash`, `drop`. `offset` starts later in the clip. `"keep_sound": true` plays the clip's own sound (a voice) and lowers the music under it.

```json
{"bed_file": "/path/to/bed.mp3", "sound_files": {"hit": "/path/to/hit.wav", "tick": "/path/to/click.wav", "whoosh": null}}
```
A brand's own sounds. Put this in `brand.local.json` next to `kit/` (never in git) so every plan on that machine uses it, or in one plan. Cue names: `hit`, `thump`, `tick`, `whoosh`, `shimmer`, `riser`; `null` means silence. Without it, the kit makes its own sounds.

```json
{"start": 19.5, "end": 24.5, "video": "../brand/end-card.mp4", "end_card": true, "cue": "whoosh"}
```
The end card: always the last shot, shown untouched with its own sound. The checker fails a video that leaves it out, cuts it short or changes it.

```json
{"text": "BLAZE", "role": "hero", "fx": "slam", "at": 4.0, "out": 5.25, "y": 890, "size": 330, "exit": "push"}
```
A line. `at` = fully readable and sound hits. `out` = gone. `fx`: `slam`, `rise`, `roll`, `track`, `focus`, `behind`, `cut`. `exit`: `cut`, `whip`, `push`, `embers`. Optional `sweep` (glint start time), `color` (`accent` or a hex code), `cue` (`hit`, `thump`, `whoosh`, `tick`, `shimmer`, `riser`, or `null` for silence).

## What is here

| Path | What |
|---|---|
| `brand/` | the two approved end cards |
| `templates/` | one blank plan per format |
| `reels/` | the worked example and the effects demo; put your own videos here |
| `kit/motion.py` | easing, type, every text effect |
| `kit/plates.py` | stand-in backgrounds and the subject matte |
| `kit/sound.py` | all sound, made from numpy, nothing sampled |
| `kit/render.py` | reel file to MP4 |
| `kit/check.py` | the self-check |
| `kit/sheet.py` | contact sheets |
| `kit/end_card_text.py` | changes only the end card's button text, for approved wording |

## Good neighbours

For other tools, these public repos cover kinetic type well. Nothing here is copied from them.

- [iart-ai/kinetic-typography-skills](https://github.com/iart-ai/kinetic-typography-skills) (MIT): CSS, GSAP, Framer Motion and Remotion.
- [dricosnyman/kinetic-type-skills](https://github.com/dricosnyman/kinetic-type-skills) (MIT): Remotion styles with a gallery.
- [reelstyles/kinetic-typography-skill](https://github.com/reelstyles/kinetic-typography-skill) (MIT): full type films with HyperFrames.

What this one adds: Python and ffmpeg only, sound locked to the landing frame, and a checker.

## License

Code and text: MIT, see [LICENSE](LICENSE). Fonts: Anton, Cinzel and DM Sans under the SIL Open Font License 1.1; their licenses are in `fonts/`. The end cards in `brand/`, the logo, and the names "The Healer's Code" and "healerscode.com" belong to The Healer's Code and are not covered by the MIT license.
