# video-engine (rebuilt)

Renders the guide videos of `guides/m365-copilot-map/vid/` (overview, m01..m14, how) in their v2 look.
The original engine (`engine_v2`, HTML drawn in a browser) was lost; this is a Pillow + ffmpeg rebuild whose
numbers were measured on frames of the finished videos (mainly m03.mp4, overview.mp4, how.mp4).
No browser is needed for the module videos.

| file | what |
|---|---|
| `design.py` | the look: sizes, colours, fonts, timing (`TIMING`), backgrounds, caption pill, window, title/end card, Pillow primitives |
| `render.py` | script JSON -> mp4 (+ poster jpg); `--still N` renders one frame for checks |
| `fetch_emoji.py` | downloads Microsoft Fluent "Flat" emoji SVGs into `emoji/` (the originals show Fluent emoji, not Noto) |
| `fonts/` | Rubik 400/500/600/700 TTFs (built from the guide's woff2 files, Hebrew + Latin merged) |
| `emoji/` | Fluent Flat SVGs by code point (`1f3af.svg`); a missing one falls back to Noto Color Emoji |
| `examples/m03.json` | reconstructed script of m03 (visuals measured; narration text approximate) |
| `examples/how.json` | reconstructed script of how.mp4 (captions read off the video; actions are guesses) |
| `how-video/` | the filmed "how to use the guide" video: `film.py` (Playwright; dry run only, see "How-video check" below), `cards.py`, `assemble.py` |

Needs: Python 3 with Pillow (raqm), numpy, cairosvg (logos, emoji), fontTools + brotli (only to rebuild fonts), ffmpeg.

## Render

```
python3 fetch_emoji.py examples/m03.json            # once per new emoji
python3 render.py examples/m03.json --aud <narration dir> --out m03.mp4
python3 render.py examples/m03.json --aud <dir> --still 2 --out s2.png      # settled frame of scene 2
python3 render.py examples/m03.json --silent --out test.mp4                   # no narration, estimated lengths
```
`--img` defaults to `guides/m365-copilot-map/img`. Output: 1920x1080, 30 fps, H.264 CRF 18 (yuv420p) + AAC
48 kHz mono 128k (as the originals), and `<out>-poster.jpg` (the title card, 1280x720).
Scene length = lead + narration + tail (`TIMING`: lead 0.40 s on the title, 0.15 s elsewhere; tail 0.35 s
title, 0.25 s scenes, 0.80 s end card); `"dur"` in a scene overrides; `--lead/--tail` override all.

## Script JSON

```json
{"id": "m03", "title": "...", "label": "...", "sources": [],
 "scenes": [{"cap": "caption pill text", "say": "narration text", "visual": {...}}]}
```
Visual types (SPEC of the original engine, plus the extensions marked +):

| type | fields |
|---|---|
| `title` | `big`, `small`, + `logo` (fig name, default `cp-logo`) |
| `card` | `kicker`, `items`: `"🎯 **label:** text"` (leading emoji -> icon tile, `**bold**` -> navy bold), + or `{"icon": "of-excel", "text": "..."}` |
| `compare` | `right` / `left`: `{"h": "...", "items": [...], + "icon": "emoji or fig"}` |
| `shot` | `img` (name in img dir), `focus` [x0,y0,x1,y1] = the final camera rect in image px (widened to 2:1 around its centre), `mark` [x0,y0,x1,y1] = rect to frame in red (the guide's hl/area rect) |
| `route` | `route` (the guide hash, documentation only), + `png`: a ready screenshot of the guide page at 1700 px wide (any height); + `pan` px limit |
| `modules` | + `groups`: `[{"h": "...", "col": 0, "items": [[1, "..."], ["of-excel", "..."]]}]` (default: the 14-module map) |
| `end` | `big`, `small` |
| any | + `"dur": seconds` |

`route` needs a PNG of the page: there is no browser here, so make it with any browser (window 1700 px wide,
full-page screenshot) or stitch it from a screen capture. The m03 test used a capture stitched from the real video.

## Narration

The narration of the guide videos is made with ElevenLabs through Zapier, as in the repo's `NARRATION.md`:
- tool `elevenlabs_convert_text_to_speech` (action `text_to_speech`), voice **Itamar** `l7Q9rbdCC6j3J5dNlOOg`,
  model `eleven_v4`, output `mp3_44100_128`; the voice's own settings (Stability 50, Similarity 75) unchanged.
- download the returned `audio_url` with curl into the narration folder.
- one file per scene, named `<id>-<sceneIndex>.mp3` (0-based, e.g. `m03-0.mp3` ... `m03-14.mp3`).
- write `say` by the pronunciation rules of `NARRATION.md`: product names in Hebrew spelling (קופיילוט, אקסל,
  פאוור, אאוטלוק, טימס, שרפוינט, וואן-דרייב), acronyms as A.I. / B.I., numbers in words, niqqud on ambiguous
  words, and the pronunciation dictionary there (e.g. הֶפְרֶשִׁ֫ים). `cap` and the visuals keep normal spelling.
- optional check: ElevenLabs speech-to-text (`scribe_v1`, `heb`) as described in `NARRATION.md`.
The guide videos have no music and no word captions (only the caption pill).

## How the look was measured (main numbers)

- Window `WIN` (110,44)-(1810,894), radius 28, 1 px white hairline outside, soft violet shadow.
- Background: fitted model (light base + 4 corner glows), mean error ~1.5 levels; title/end: 120° gradient
  blue -> violet -> pink (11 stops) + 2 glows, mean error ~1.6.
- Caption pill y 960-1043, Rubik 600 43 px, navy text, green dot.
- Cards: width grows with the longest line (min 1080, max 1600), rows 146 + gap 26, coloured right border 10 px,
  icon tile 96, Fluent emoji 60 px, text Rubik 54 px with 4+ rows and 57.5 px with 3 or fewer (measured),
  kicker pill gradient; reveal 0.17 s + 0.42 s stagger, 0.5 s fade + 30 px slide.
- Compare: panels 810 wide, gap 60, gradient heads 136 tall, items 57.5 px wrapping at ~436 px, green checks.
- Shots: hold the whole image to 0.6 s, zoom 4.0 s (sine ease, log-scale size) to `focus`, then dim
  rgba(40,24,143,.20) outside the mark + white ring + red frame fade in 0.45 s; image fades in from white 0.4 s.
- Route: fade in from white 0.4 s, hold 0.8 s, smoothstep pan to 0.8 s before the cut.
- Title fades in from black 0.5 s; end card fades in 0.3 s / out 0.8 s (the how video keeps 0.7 s, as assemble_v2); hard cuts between scenes.

## Known differences from the originals

- Text is drawn by FreeType/raqm, the originals by Chrome: glyph positions differ by 1-3 px in places.
- Emoji need `fetch_emoji.py` (Fluent Flat from github.com/microsoft/fluentui-emoji); unknown names fall back to Noto.
- During a shot's zoom the camera path differs by up to ~10 screen px from the original (the end rect is exact).
- Card shadows are close but the gap between cards is a little lighter than in the originals.

## How-video check (2026-12-18)

What was run: `film.py` with a fake browser (`how-video/mock_playwright/`), then `cards.py` and `assemble.py`, on `examples/how.json`:

    MOCKLOG=actions.json PYTHONPATH=how-video/mock_playwright python3 how-video/film.py examples/how.json --url https://example.invalid/ --out work/scenes
    python3 how-video/cards.py examples/how.json --out work/cards
    python3 how-video/assemble.py examples/how.json --cards work/cards --scenes work/scenes --out work/how.mp4

Result: the whole chain works. The video is 1920x1080 with an AAC track, the title and end cards and the captions look right, and the
filmed frames sit in the rounded window. The real browser was not tested: this environment does not allow installing one.

Fixed: an action timed after the end of its scene was dropped without a word (s6's Escape at 4.0 s in a 3.0 s scene). film.py now
lengthens the scene to the last action + 1 s and prints a line saying so.

Still open before a real film:
- Run `film.py` once on a computer with Playwright and Chromium, against the guide's index.html, and look at the frames.
- `examples/how.json` is a sketch rebuilt from the old video. Scenes s3, s5 and s8 have no actions, and s2 opens the search but never
  types a word or picks a task, so the video would not move from screen to screen. The actions and selectors have to be written in a
  real browser (the button texts exist in the guide: "למצוא משימה", "הבא", "הגדלה", "סיום").
- There is no narration for this video yet (no `how-*.mp3` in the guide's aud/). Without it each scene gets a length from its text.
