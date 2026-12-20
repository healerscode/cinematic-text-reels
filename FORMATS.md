# Formats: one template for every kind of video

Every video starts from one of these templates. Pick the closest one, copy it into `reels/`, and replace the words and footage. Every format ends on an approved end card (the numbers version for numerology, the general one for everything else) and must pass `kit/check.py`.

![One frame from the text-led templates](examples/formats.jpg)

| Format | Template | Length | Use it for |
|---|---|---|---|
| Short hook | [templates/short-hook.json](templates/short-hook.json) | 12 to 15 s | one idea, said fast |
| Text reel | [templates/text-reel.json](templates/text-reel.json) | 20 to 30 s | an idea told in words over pictures, with a problem and a turn (the Life Path series uses this) |
| List | [templates/list.json](templates/list.json) | 20 to 25 s | tips, signs, steps, myths |
| Quote | [templates/quote.json](templates/quote.json) | 12 s | an affirmation, a teaching or a client's words |
| Talking head | the brand's talking-head kit (see the asset map) | any | a person speaking to camera: lessons, answers, stories, clips from a live |

None fits? Do not invent a format. Ask, and once it is approved, add its template here so the next video can use it.

## Short hook
Hook on frame 0, one SLAM by 2 s, one big idea, one payoff line, end card. Three shots at most before the card. If it needs a second idea, it is a text reel.

## Text reel
The full shape: hook, setup and big idea, proof, tension, turn, payoff, end card (see "The shape of a video" in [GUIDE.md](GUIDE.md)). Drop any part the topic does not need, but keep the order. The tension needs the darkest, quietest moment of the video. Worked example: [EXAMPLE-LIFE-PATH-1.md](EXAMPLE-LIFE-PATH-1.md).

## List
- The hook names the count and the payoff: "3 SIGNS" / "YOU'RE READY" / "TO GROW."
- One shot per item. The number SLAMs in the accent, the item RISEs, one short support line explains it.
- Three items is best, five at most. Put the strongest last and make it the biggest.
- End with a question that makes people pick one, then the end card.

## Quote
- Calm. TRACK-IN and RISE, with one SLAM at most, on the last words.
- The whole line stays on screen together and leaves with EMBER BURN or a whip.
- A client's words need their permission. Never make up a quote.

## Talking head
A person speaking to camera (lessons, answers, stories, clips from lives) does **not** use this repo's templates. It uses the brand's existing talking-head kit and pipeline, which the asset map names, with their approved titles, captions, overlays and end card. Do not restyle those with the effects here.

If a text-led video carries a voice-over, keep the voice with `"keep_sound": true` on its shot and put `"timing": "voice"` in the plan: land each key word within 2 frames of its spoken stress, and the checker stops asking for the beat grid. Real footage is brighter and busier than the plates; if the checker fails contrast, raise `"shade"` (0.80 by default, up to 0.95), then lower the shot's `"exposure"`.

## Editing a video that already exists
Remakes, re-cuts, trims and resizes follow the same standard. Rebuild the text with the closest template rather than keeping old text burned into the footage, and finish on the end card. If only footage with text already on it exists, say so and ask before going on.

## The same in every format
The seven laws, type roles, safe box, contrast, colors, sound levels, the end card, true claims and approved wording only, and `READY` from the checker. Formats change the shape, never the standard.
