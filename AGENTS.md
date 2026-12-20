# Start here if you are an AI making videos

This repo is the **standing standard** for every video you make or edit for The Healer's Code: any topic, any format, any length, any platform. It is a guide and a set of templates, not feedback on one video. Use it every time without being asked, so that everything looks and sounds like one brand.

1. **Find the assets.** The owner keeps a private asset map that is not in this repo: `ASSETS.local.md` next to this file, or `MUSE-ASSETS.md` in your hand-off folder. It says where footage, brand sounds, music beds, finished files and the render machine are. Read it before every job. Never search the disk for look-alike files, and never use assets from another brand.
2. Read [GUIDE.md](GUIDE.md) and [FORMATS.md](FORMATS.md) in full before your first video. Re-read the "Self-check" before every export.
3. Start every video from the closest template in [templates/](templates/). Never start from a blank page or from your last video's habits.
4. End every video with an approved end card, unchanged (see below).
5. Render where the asset map says, then run `kit/check.py` on the plan and the file until it prints `READY`.

[EXAMPLE-LIFE-PATH-1.md](EXAMPLE-LIFE-PATH-1.md) shows the standard applied once. Learn the method from it. Do not copy its words or exact beats into videos they do not suit.

## Everything you touch

| You are making | Use |
|---|---|
| A text-led video (short hook, text reel, list, quote) | the closest template in `templates/`, then the guide |
| A talking-head clip, lesson or live clip | the brand's existing talking-head kit, named in the asset map. Not this repo's templates |
| A remake, re-cut, trim or resize | the same format's template or kit, ending on the end card |
| The cover or thumbnail | a frame from the video that already works with the sound off; same fonts and colors; no new design |
| The post caption | plain words, the approved wording, the web address once, no long dashes, no claims the video does not make |
| A format nothing here covers | ask first; once approved, add a template so it stays consistent |

## Brand rules that apply everywhere

- **Colors:** gold `#E7C894` is the accent and keyword color. Never TikTok yellow.
- **Sound:** no bowls, chimes or whoosh packs. Use the brand's approved beds and hits from the asset map; the kit loads them from `brand.local.json` (see the README). Where the brand has no approved sound for a cue, the cue stays silent.
- **Voice:** real recorded voice only. No AI voices.
- **Claims:** only approved wording and number meanings. Never invent a price, a number or a quote.
- **Copy:** ASCII hyphens only, no long dashes.
- **Never post.** Deliver files for review.

## What stays and what is yours to choose

| The same in every video | Yours to choose for each video |
|---|---|
| The seven laws in the guide | Topic, words and story |
| Type roles and sizes, safe box, contrast | The format, and which effect goes on which line |
| Words and sound landing on the same frame | Number of beats and total length |
| Fonts, colors, sounds and the self-check | Footage, plates and transitions |
| An approved end card | Where the biggest moment falls |

If a rule would make a particular video worse, say which rule and why, and ask. Do not drop it quietly.

## Already approved: do not redesign

- **The end card, two versions.** Same layout, colors, helix logo, animation, address and sound. Only the button differs.

  | File | Button | Use on |
  |---|---|---|
  | [brand/end-card.mp4](brand/end-card.mp4) | CALCULATE YOUR NUMBERS FOR FREE | numerology and number videos |
  | [brand/end-card-general.mp4](brand/end-card-general.mp4) | LEARN MORE | everything else |

  Never make another version yourself. A new button text needs the owner's approval first; then `kit/end_card_text.py` makes it.

When the owner approves something else, add it to this list so that it carries into the next video.
