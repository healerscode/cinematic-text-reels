# The cinematic text guide

**This is the standard for every video, on any topic and in any format.** It is a method and a set of templates, not notes on one video. The formats and their templates are in [FORMATS.md](FORMATS.md). The Life Path 1 reel is only the worked example. What is fixed and what you choose is listed in [AGENTS.md](AGENTS.md).

Exact numbers for high-impact text in vertical social video. Everything here is implemented in `kit/`; if you use another tool, copy the numbers.

Canvas 1080x1920, 24 fps (it matches AI-generated footage, which is usually 24). Coordinates are pixels from the top left; `y` is the text **baseline**.

## The seven laws

1. **`at` is the landing, not the start.** A word is fully readable on frame `at`, and its sound peaks on that same frame. The entrance happens *before* it. This one change is most of the difference between "animated" and "cinematic".
2. **Size shows importance.** Never stretch a line to fill the width: that makes short filler words huge and important long words small. One line per screen is the biggest, at least 1.8x its neighbours.
3. **One idea per screen.** At most 9 words and 4 lines. When the idea is done, clear it. Do not stack a paragraph.
4. **Vary the entrance by meaning.** A fact slams. A setup line rises. A name gathers and shines. A fear comes into focus. If every word fades up the same way, nothing is emphasised.
5. **Everything lands on the beat grid.** 120 bpm: one beat = 0.5 s = 12 frames. Land on beats, or half beats for small words.
6. **Silence before impact.** Leave 0.4 to 0.8 s with nothing new before the biggest word of a section.
7. **Nothing is ever frozen.** Held text grows 1.2% per second. The background always pushes in.

## The shape of a video

Copy the closest template from [templates/](templates/) and fill it. Every format is a cut-down of this full shape. Keep the order; use only the parts the topic needs.

| Part | Job | Usual effect | Length |
|---|---|---|---|
| Hook | say who or what it is for on frame 0, first punch by 2 s | BEHIND or cut, then SLAM | 2 to 3 s |
| Setup and big idea | one strong verb, then the name of the idea | RISE, SLAM, TRACK-IN | 3 to 4 s |
| Proof | up to three short items | SLOT ROLL | 3 to 4 s |
| Tension | the problem, in words people really say | drop, FOCUS PULL, EMBER BURN | 2 to 3 s |
| Turn | the answer | RISE | 1 to 2 s |
| Payoff | the line worth sharing | TRACK-IN, SLAM in the accent | 3 to 4 s |
| End card | the approved card, nothing added | none | 5 s |

Per format: [FORMATS.md](FORMATS.md). Short hook, text reel, list, quote and talking head each have a template.

## The end card

Every video ends with an approved end card. There are two, identical except for the button:

| [brand/end-card.mp4](brand/end-card.mp4) | [brand/end-card-general.mp4](brand/end-card-general.mp4) |
|---|---|
| ![Numbers version](brand/end-card.jpg) | ![General version](brand/end-card-general.jpg) |
| numerology and number videos | everything else |

```json
{"start": 19.5, "end": 24.5, "video": "../brand/end-card.mp4", "end_card": true, "cue": "whoosh"}
```

- `"end_card": true` passes it through untouched: no grain, glow, grading, shake or text on top. Its own sound plays.
- Keep it on screen for 5 s. The animation takes about 2.5 s; the last frame then holds so people can read the button and the address.
- It already asks viewers to act. Do not add another call-to-action screen before it.
- If you have the project that made it, render from that for the best quality, with the same design.
- The rules below for type, safe box, pills and color are for the screens **before** the card. Never use them as a reason to change it.

## Type

| Role | Font | Size (px) | Tracking | Use |
|---|---|---|---|---|
| hero | Anton | 300 to 340 | 0 | one word, once or twice per reel |
| title | Anton | 150 to 270 | 0.01 em | the point of the screen |
| voice | Cinzel SemiBold | 70 to 118 | 0.04 em | the sentence around the point |
| support | DM Sans 600 | 54 to 64 | 0 | one short practical line, rare |
| numeral | Anton | 900 to 1150 | 0 | giant number behind the subject |

- No capital under 38 px tall.
- At most two font families on one screen, plus support.
- **One baseline per line.** Draw every word with the same baseline anchor (`anchor="ls"` in Pillow). Never position words by their bounding box: J, Q, commas and quote marks then push words up or down by several pixels.
- Gap between lines: at least 45 px from one baseline to the top of the next line's capitals.
- Fill: white text gets a 10 to 20% darker foot. The accent gets a metal ramp: bright top edge, dark belly, bounce at the foot.
- No outlines, no hard drop shadow, no pill behind a headline. For contrast, darken the picture itself in a soft cloud around the words (blur about 56 px, 80% strength). Contrast target 4.5:1 or more.

## Safe box

Keep every word inside **x 120 to 960, y 288 to 1248**. Put the biggest word around y 650 to 1000.

This is a deliberately strict overlap of published third-party measurements: Reels 14% top, 35% bottom, 6% sides; TikTok about 240 top, 660 bottom, 120 sides; Shorts up to 288 top and 672 bottom. One Shorts measurement also asks for 192 px on the right. The platforms change their layout and TikTok's varies with caption length, so check the current official templates ([TikTok](https://ads.tiktok.com/help/article/video-ads-specifications?lang=en), [YouTube](https://support.google.com/google-ads/answer/9128498?hl=en)) before paid ads. Only the giant numeral and the picture may leave the box.

## Color

| | cobalt (recommended) | ember (warm) |
|---|---|---|
| main text | `#F4F6FA` | `#FFF8EC` |
| accent, one line per screen | `#E7C894` gold | `#FFC45C` |
| light in the picture | `#2F5BFF` | `#FF8A1E` |
| dark | `#04060B` | `#060409` |

The accent marks the payoff only. If two things on a screen are gold, neither is special. Switch with `"theme"` in the reel file or `--theme`.

## Effect recipes

Frames are at 24 fps. `e` is progress 0 to 1 through the entrance.

### 1. SLAM: facts, verbs, the word that matters
- 5 frames (0.21 s) in. Scale 2.4 to 1.0 with `1 + 1.4 * (1 - e^3)`, so it *accelerates* into place. Opacity reaches 100% by 45% of the way.
- On landing: compress 5%, then ring out: `scale = 1 - 0.05 * exp(-14t) * cos(2 pi 5 t)`.
- Camera shake 13 px across and 17 px down, gone in about 0.3 s. Text shakes half as much as the picture, which reads as depth.
- Motion blur while moving. **The landing frame itself is sharp.**
- Sound: sub hit on the landing, with a short whoosh that ends on it.
- At most 5 per reel. Frame by frame: [examples/slam-frame-by-frame.jpg](examples/slam-frame-by-frame.jpg).

### 2. RISE: setup lines and sentences
- Each word climbs 1.5 cap heights out of an invisible line at its own baseline. 11 frames, `1 - 2^(-10e)`.
- Words 70 ms apart. The **last** word lands on `at`.
- Mask edge 14 px soft. No fade: the mask does the reveal.
- Sound: one soft tick for the whole line, not one per word.

### 3. SLOT ROLL: lists
- One position. Each new word knocks the last one up and out. 0.19 s, pitch 1.55 cap heights, `1 - (1 - e)^2.2`.
- Hold each word 1.0 s (2 beats). Same y, same size, same color.
- Sound: short thump per word.

### 4. TRACK-IN and SWEEP: names and titles
- 0.75 s before the landing, letters start 0.42 em too far apart and 14 px blurred, then gather and sharpen. Center letters lead, outer letters follow by up to 0.22 s.
- 0.25 to 0.5 s after landing, one glint crosses the line: 0.55 s, 46 px wide, leaning. Once, never looping.
- Sound: shimmer on the landing or the glint.

### 5. FOCUS PULL: feelings, shadow, doubt
- 12 frames. Blur 26 px to 0, scale 1.14 to 1.0, ease in-out.
- Split the red and blue channels 16 px apart at the start, closed at the end.
- Sound: low whoosh, no hit.

### 6. BEHIND: depth, and the hook
- A giant numeral sits in the sky **behind** the person or mountain. Order: picture, numeral, subject cut-out, other text.
- It grows 2.2% per second.
- Needs a matte. For a dark figure on a bright sky, add `"luma_matte": [0.07, 0.16]` to the shot (the luminance range where figure turns to sky). Holes in the figure: raise both numbers. Bites out of the numeral near dark clouds: lower both. For anything else, make a cut-out with a segmentation tool.

### 7. EMBER BURN: exit only
- Text burns away left to right in 0.8 s with a bright edge, shedding about 260 sparks that drift up and right.
- Once per reel, where something is being let go.

### Exits
| Name | Time | When |
|---|---|---|
| cut | 0 | with a picture cut on the same frame |
| whip | 0.17 s | up and away, accelerating |
| push | 0.21 s | text flies through the lens into the next idea |
| embers | 0.8 s | see above |

Exits are always faster than entrances, except embers.

### Transitions between shots
| Name | Numbers | When |
|---|---|---|
| whip | sideways blur to 220 px, 0.125 s out, 0.2 s in | keeping energy |
| flash | light on the cut, fades at `exp(-11t)` | a reveal |
| drop | cut to 12% brightness, back up over 0.8 s, music ducks | the turn into the shadow |

Never fade to black in the middle of a reel. It tells people it is over.

## Light and texture
- **Bloom:** take the text and the brightest parts of the picture, blur small and large, screen back at about a third.
- **Grain:** 3 to 4%, different every frame, on top of everything.
- **Vignette:** corners at about 45%.
- **Particles at two depths:** many tiny far ones, a few large soft near ones.
- Draw shapes at 2x and scale down, or curves come out jagged. Pillow's `ellipse` and `rounded_rectangle` are not smoothed.

## Sound
- Stereo, 48 kHz, **-14 LUFS, true peak at or under -1 dBTP**. After ffmpeg `loudnorm`, always add `-ar 48000 -ac 2`: that filter changes the sample rate.
- Layers: bed, beat pulse, one cue per *line*, hits on the few big words.
- The kit makes every sound itself unless `brand.local.json` (or the plan) names the brand's own files. Use the brand's files whenever they exist, and set a sound the brand does not use to `null` so it stays silent.
- Whooshes and risers **end** on the landing. Hits **start** on it.
- Duck the bed about 75% for 0.16 s under every hit. The hole is what makes the hit feel big.
- Phones cannot play 40 Hz. Every sub hit also needs a knock near 200 Hz and a 20 ms crack.
- With a voice: land each key word on its spoken stress, within 2 frames, and lower everything else by 12 dB.
- Adding your own track: put `"music": "../track.mp3"` in the reel file. It must already contain the effects, because it replaces the built-in mix. Use only music you have the rights to.

## Do and don't

| Don't | Do |
|---|---|
| Fit every line to 950 px wide | Pick the size by role |
| Word-by-word fade up for everything | Match the effect to the meaning |
| Start on an empty picture | Readable text on frame 0 |
| Orange pill behind headlines | Gold type, or nothing |
| Leave five lines stacked | Clear the screen for the next idea |
| A tick on every word | One cue per line, hits on big words |
| Web address on every frame | Web address once, on the end card |
| Fade the last scene to black | Clear the text fast and cut straight to the end card |
| Cut the end card short | Hold it for 5 s |
| Redesign the end card | Use the approved file |

## Self-check before export

Run `python3 kit/check.py reels/NAME.json out/NAME.mp4`. It must print `READY`. Then look at it yourself:

1. Make a contact sheet: `python3 kit/sheet.py out/NAME.mp4 0 8 8 4 sheet.png`. Is the biggest word on each screen the most important one?
2. Does frame 0 work as a thumbnail?
3. Watch with the sound off. Does it make sense?
4. Watch at 25% size. Can you read every line once, without hurrying?
5. Count the SLAMs. More than 5? Remove some.
6. Is every claim true? For numerology: dates like the 1st, 10th, 19th and 28th give a **Birth Day** number. The **Life Path** uses the whole date of birth. Never mix them up, for any number.
7. Does it end on the approved end card, unchanged?
