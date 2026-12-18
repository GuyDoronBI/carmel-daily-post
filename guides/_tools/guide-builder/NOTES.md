# guide-builder

Builds an interactive Hebrew (RTL) software guide, a single `index.html` plus `img/ aud/ fig/ fonts/ vid/`, from one content file (JSON).
The reference output is `guides/m365-copilot-map/index.html`. This tool rebuilds that file **byte for byte** from
`examples/m365-copilot-map.content.json`.

## Files

| file | role |
|---|---|
| `style.css`, `app.js` | the page's inline `<style>` and `<script>`, copied verbatim from the reference page |
| `engine.py` | the HTML generator: inline text markup (`T`), frame geometry, and the `Guide` class (one method per page part) |
| `build.py` | CLI: content → `index.html`, copies only the media the page references, and checks media and cross-references |
| `extract.py` | CLI: existing `index.html` → content JSON (the reverse of the build) |
| `test_roundtrip.py` | extract → build → compare (bytes and media set) |
| `narration.py` | lists the steps that need an `aud/*.mp3`, writes the manifest, checks mp3s, and merges `say` lines |
| `examples/m365-copilot-map.content.json` | the content of the reference guide, extracted and merged with the SAY lines |
| `examples/narration_say.py` | the recovered `SAY` dict (173 lines, from the old `narration_say.py`) |
| `examples/m365-copilot-map.aud-manifest.json` | the narration manifest for the reference guide |

## Commands

```
python3 build.py <content.json> <out_dir> --media <dir with img/ aud/ fig/ fonts/ vid/>
        [--no-copy] [--allow-missing] [--css style.css] [--js app.js]
python3 extract.py <index.html> <out.content.json> [--say <SAY .py|.json>]
python3 test_roundtrip.py            # defaults: the reference guide and the example content
python3 narration.py <content.json> --media <dir> [--manifest <path>] [--merge-say <SAY>] [--write]
```

* `build.py` stops with a list of any missing media files. It also stops on broken references: an unknown module id in
  `groups`, `path.route`, `home.doors` or a `decision` block, a duplicate id, or a module that is in no group. Image sizes
  are read from `img/` with Pillow, so `img/` must exist even with `--no-copy`. Font files named by `url()` in the CSS are copied too.
* `narration.py` writes `<media>/aud/manifest.json` by default. Use `--manifest` to keep it out of a published folder.
  It exits with code 1 if any mp3 is missing. It does not record: the agent records each `say` text through ElevenLabs
  via Zapier (voice Itamar `l7Q9rbdCC6j3J5dNlOOg`, model `eleven_v4`, output `mp3_44100_128`), saves the result as the
  step's file, and runs the script again to verify.

## Round-trip result

`python3 test_roundtrip.py` → **PASS**, with no normalization:

* `style.css` and `app.js` are identical to the inline blocks.
* A fresh extraction equals the committed example (ignoring `say`/`say_status`).
* The built `index.html` is **byte-identical** to the reference (526,622 bytes; 14 modules, 35 tasks).
* The media copied by the build are exactly the 315 files the reference page references. The reference folder holds
  more files than that; the extra ones are unreferenced and are not copied.
* Of 1,239 text fields, 1,237 are plain marked-up text. 2 are kept verbatim as `{"html": ...}` because the page has markup
  that `T()` never produces: the doubled `<bdi><bdi>Copilot</bdi></bdi>` in how-to step 3, and the how-to mock caption,
  which has `<b class="ui">` without `nw`.
* Every block was recovered as a structured block, with no raw `html` blocks: note 33, p 14, table 12,
  fig 8 (flow 4, hub 3, anatomy 1), ul 2, decision 1, legend 1, helplink 1, hotmap 1.
* A check with a changed title, brand and `storage_prefix`, cut to 2 modules, builds cleanly. The output has no
  trace of the old title or of the `cg-` storage prefix.

## Content schema

### Text values

Any text is either a string with light markup, or `{"html": "..."}`, which is inserted verbatim.
Markup rules in a string:

* `` `x` `` → `<code dir="ltr">x</code>`.
* `**x**` → `<b class="ui nw">` (no wrap) if the visible text is 18 characters or fewer, otherwise `<b class="ui">`.
  Use it for UI labels.
* Runs of Latin text are wrapped in `<bdi>` automatically. Raw tags such as `<a href="#screen">2</a>` pass through.

Exception: the texts of an `anatomy` diagram are inserted without this processing.

### Top level

```json
{"schema": 1, "title": "מדריך Microsoft 365 Copilot", "lang": "he",
 "brand": {"name": "כרמל הדרכה", "url": "https://ctraining.co.il", "logo": "fig/carmel-logo.svg"},
 "footer": {"by": "...", "site_text": "...", "whatsapp_url": "...", "whatsapp_text": "...",
            "phone_url": "tel:...", "phone_label": "טלפון: ", "phone": "...", "copyright": "© ..."},
 "storage_prefix": "cg-",
 "ui": {"next": "הבא ←"},
 "groups": [{"title": "יסודות", "modules": ["intro", "screen", "chat"]}],
 "home": {...}, "path": {...}, "find": {...}, "modules_page": {...}, "how": {...},
 "modules": [...]}
```

* `title` is the page title, the home `<h1>` and the document title used in `app.js`. The literal in the stock `app.js`
  is replaced with it.
* `storage_prefix` is optional (default `cg-`). It is the localStorage key prefix for progress; give each guide its own.
* `ui` is optional. It overrides any template label in `engine.UI`, which holds about 60 Hebrew strings (buttons, tabs,
  aria labels, `{n}` count wordings). Only the keys you give are replaced.
* `groups` sets the side-menu sections. Every module must be in a group.

### Pages

* `home`: `purpose`, `updated`, `lead`, `howlink`, `videos` (optional list of `{label, length, src, poster, aria?}`), and
  `doors`, a list of `{page, title, text, icon, color, color_dark}`. `page` is `path` / `find` / `modules` / `how` or a module id.
* `path`: `h1`, `lead`, `start` (the label on the first row), `route`, a list of `{module, text?}` where `text`
  defaults to the module's `short`, and `more`, an optional last row `{href, title, text}`.
* `find`: `h1`, `lead`, `placeholder`. The search key of each task is its title, module title and `when`, unless the task sets `keys`.
* `modules_page`: `h1`, `lead`.
* `how`: `h1`, `lead`, `video`, `steps` (list of `{title, text}`), `demo_h2`, `sublead`, `items` (list of texts), and
  `mock` (`{img, target|area, view, text, current, total}`), a static picture of the player.

### Module

```json
{"id": "chat", "title": "שיחה עם Copilot", "goal": "...", "short": "one line for path/cards",
 "color": "#2563EB", "color_dark": "#1D4ED8",
 "icon": {"kind": "fx", "src": "fig/fx-chat.svg"},
 "video": {"src": "vid/m03.mp4", "poster": "vid/m03-poster.jpg", "length": "3 דקות"},
 "brief": ["key point", "..."],
 "topics": [{"title": "מבנה של הנחיה טובה", "blocks": [ ... ]}],
 "tasks": [ ... ],
 "count": "optional override of the count line", "cols": "optional c2|c3 task-card layout"}
```

* `icon.kind` is `fx` (illustration) or `app` (app icon).
* Module numbers come from the module's position in the list.
* `topics` are reading sections; `tasks` are demos. A module may have either or both.

### Task

```json
{"id": "send", "title": "כתיבת הנחיה ושליחתה", "when": "...", "start": "...", "result": "...",
 "steps": [ ... ],
 "notes": [ blocks ], "examples": [{"title": "...", "prompt": "...", "copy": "optional clipboard text"}],
 "trouble": [["symptom:", "fix"]],
 "group": "optional heading shown above this task's card", "keys": "optional search words",
 "voice": true}
```

A tab is shown only for the optional parts that are present: `when` always, `notes`, `examples`, `trouble`, and "all steps".

### Step

```json
{"text": "לחיצה על **חדש** לפתיחת שיחה חדשה.", "detail": "optional second line",
 "img": "N01.jpg", "target": [1625, 65, 1910, 105], "view": [1240, 0, 680],
 "say": "narration text", "audio": "optional, default aud/<module>-<task>-<n>.mp3"}
```

* `img` is a file in `img/`.
* `target` is a click box `[x0, y0, x1, y1]` in image pixels; it draws a numbered frame and the pointer. Use `area`
  instead for a dashed "explained here" box with no click. Leave both out for a full-screen step.
* `view` is the zoom rectangle `[x, y, width]` in image pixels, with height = width / 1.6. If it is missing,
  `engine.auto_view` picks one: the box plus a margin, at least 680 px wide, kept inside the image.
* `say` is used only by `narration.py`; the page itself does not contain it. `say_status` (`missing` / `check`) is set by the SAY merge.

### Blocks (in `topics[].blocks` and `tasks[].notes`)

| type | fields | example |
|---|---|---|
| `p` | `text` | `{"type": "p", "text": "..."}` |
| `ul` | `items` | `{"type": "ul", "items": ["...", "..."]}` |
| `note` | `kind` = `info` / `warn` / `rec`, `text` | `{"type": "note", "kind": "warn", "text": "..."}` |
| `table` | `head`, `rows` (lists of texts), `cls?` | `{"type": "table", "head": ["מיקום", "..."], "rows": [["...", "..."]]}` |
| `fig` | `diagram` (below) or `html`, `caption` | `{"type": "fig", "caption": "...", "diagram": {...}}` |
| `hotmap` | `img`, `alt`, `spots`: `{box, title, text, link?}` | clickable regions on a screenshot |
| `examples` | `items` like task examples | |
| `decision` | `head`, `rows`: `{need, tool, module}` or `{need, split: [{when, tool, module}]}` | "which tool for which need" table |
| `legend` | `items` | the key to the player's frame marks |
| `helplink` | `text`, `href?` (default `how-demo`) | link to the how-to page |
| `html` | `html` | raw escape hatch |

### Diagrams (`fig.diagram`)

* `flow`: `aria`, `rows: [{items, eq?}]`, `loop?`. An item is a node `{title, sub?, tone?}`, `{"arrow": {}}`, or
  `{"col": {note?, nodes}}`. `tone` is a colour name such as `navy` or `green`.
* `hub`: `aria`, `center` (a node), `spokes` (a list of nodes).
* `anatomy`: `parts: [{key, text, title, desc}]`, a coloured prompt sentence with labels.

## Gaps and caveats

* **Auto-crop.** The original algorithm that chose the zoom frame of each step is lost. All 183 reference views are
  stored explicitly in the content. `auto_view` is a reasonable default for new guides, not the old algorithm.
  Note that `0` and `-0.0` in a view produce different CSS (`0.000%` vs `-0.000%`); the extractor keeps the sign.
* **2 verbatim texts** (see the round-trip result). Fixing the doubled `<bdi>` in the source text would change one byte sequence of the page.
* **app.js** contains two guide-specific values, the title literal and the `cg-` storage prefix. `engine.adapt_js`
  swaps both from the content. Any other change to the player's behaviour means editing `app.js`.
* **Narration.** 183 steps need audio, and all 183 mp3s exist in the reference folder. The recovered SAY dict is older
  than the page:
  * 10 steps have no `say` text (`say_status: "missing"`): search-find 5–7, notebooks-tour 5–9 and teams-meeting 6–7.
    These tasks gained steps after the SAY dict was written, so their existing mp3s were made from texts that are lost.
  * 16 steps are flagged `check`, meaning the step count changed or the text similarity is below 0.5. All steps of
    search-find, notebooks-tour and teams-meeting are flagged because their SAY lines belong to an older step order.
    notebooks-instr-1 also differs in content. excel-personal-2 and powerpoint-brand-2 are false positives, caused by
    English terms transliterated with vowel marks.
  * Before re-recording, write the 10 missing lines, review the flagged ones, and run `narration.py` again.
* The old `content.py`/`engine.py` (Dec 16) were used only as references; this engine follows the newer reference page.
