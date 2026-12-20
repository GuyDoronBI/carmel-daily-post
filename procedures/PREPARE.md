# Prepare the daily post (any profile)

Deliverable: a complete draft on the profile's posts page – post text, graphic, square video, vertical video, YouTube thumbnail and social video, plus `drafts/<date>.json` – AND a private preview page artifact, AND a notice to Guy. Status "pending" (live mode) or "test" (test mode). If any step fails: no pending/test draft is saved, nothing is published, failure report (COMMON.md 4, procedure name "הכנת פוסט").

Read first: COMMON.md, the profile's style file, procedures/NARRATION.md. Use ONLY this repo's engines; do not rewrite them. Every engine command runs with `BRAND_DIR=<repo>/<profile.brand_dir>` in the environment.
Install once: `pip install --break-system-packages -q qrcode`. Needs python3 with numpy, scipy, Pillow, google-chrome, ffmpeg.

Posts page = artifact `private.profiles.<profile>.posts_page.slug` (title `...posts_page.title`).

## 1. Already done today?
Israel weekday Friday or Saturday and the profile lists it in `content.no_post_days` → final reply "אין פוסט בשישי ובשבת." and stop (no notice, no failure).
read_file posts.json and drafts/<YYYY-MM-DD>.json (Israel date; missing = not started). If posts.json has today, or the draft exists with status "pending", "test", "hold", "publishing" or "published": push Guy "הפוסט של היום כבר מוכן/פורסם" and stop. (Profile with content.type "personal-mix": before stopping, still run the plan update of section 2P, so the 30-day plan moves forward every day.)

## 2. Content: program, research, item
Follow `profile.content`. For type "microsoft-news":
- Today's program = the one after the newest posts.json entry that has "program" in `content.rotation` (none → `first_program_if_empty`).
- Research news for that program since the last posts.json entry of that program (none → `window_days_if_no_previous` days), in `content.sources`. Note date, URL, GA / preview / rollout. Do not repeat a topic or URL already in posts.json. No new item → a somewhat older important one (≤ `older_item_max_months`). Monthly bundles → as in `content.monthly_bundles`.
- Pick per `content.pick`.
For type "weekly-mix" (Carmel): today's entry in `content.days` (sun..thu) gives the kind, the series label (spec/data "series_label") and the music style (spec "music": {"style": ...}).
- Topic: per `content.topic_rotation` from `content.topics` (the CHANNELS.md category check applies only while a Carmel target is enabled).
- kind "news": as in microsoft-news above, for the topic. kinds "tip", "mistake", "adoption", "prompt": a practical item from the official docs/support pages of the topic (`content.sources`), something an end user can do tomorrow; "mistake" = a common mistake + the fix, shown as before/after; "prompt" = a ready prompt/automation/skill idea shown working. Never invent features, shortcuts or field stories (`content.field_story`). Use the English UI names.
- Record "kind", "topic" and "domain" (the business area of the example, style file – never one of the last 3 posts' domains) in the draft and in posts.json.
Other content types are defined in their profile's own files.
For type "personal-mix" (profile "guy", Guy 20.12.2026): follow `profiles/<profile>/CONTENT.md` (profile.json `content_rules`), with this order:
- **2P. The 30-day plan first**: read plan.json from the plan artifact (`private.profiles.<profile>.plan_page.slug`) and posts.json from the posts page; run `python3 <repo>/tools/plan.py <profile> plan.json --posts posts.json`; fill every "needs_detail" news row (research) and every "needs_idea" row (CONTENT.md); run plan.py again. Today's topic = today's row. Check it (CONTENT.md: official docs, "לא כמו כרמל"); replace only for a reason written there and record "changed". Save plan.json to the plan artifact (patch, plan.json only; the artifact is private – no shared_live) BEFORE continuing, and once more at the end of section 9 with today's row "status": "ready" and the preview link. A plan that cannot be saved → failed step.
- Record "kind", "topic" (= the row's program), "domain" and "idea_id" in the draft and later in posts.json. There is no course (no "course" in spec/data; the "Course link" section below is for Carmel only).

## 3. Post text
Per the style file. Leave the YouTube links as {{VIDEO}} and {{SHORT}} (filled at publish time).
**The line that opens the pain part must be new every day** (Tzafnat 15.12, Guy 16.12.2026; style file item 2). After writing the text, save it to a file and run `python3 <repo>/tools/check_opening.py <text file> <posts.json> <drafts/*.json of the last 14 days>` (read posts.json and those drafts from the posts page first; drafts count too, because an unpublished post is not in posts.json). Exit code 1 → rewrite the line it names and run again, until it prints OK. Apply the same rule to the narration and the on-screen text of the video.

## 4. Screens + spec
Work folder: `<repo>/work/day` (inside the repo so the examples' relative engine path works; `work/` is git-ignored). Copy examples/states_day.py, spec.json, data.json and adapt:
- states_day.py: 4–6 recreated screens with FICTITIOUS data (engine/apps.py helpers: excel, copilot_app, powerbi, generic_app). Fix its engine path to `<repo>/engine` if needed. Run it.
- spec.json: per the style file; "chapter_titles" with a content-specific title for every section (style file, "תוכן עניינים" – the engine stops on a missing or generic title); "program", "series_no" (= posts.json entries + 1), "date" (both internal only: Carmel shows no series tag – brand.json "series_tag": false, Guy 12.12.2026; never add a series number to the graphic, video, post text or YouTube title); a "point" for every demo step; "cover" (the question + 3 values) when the style file asks for it; "series_label"; "music"; "course" (the matched course or category page, see "Course link").

## 5. Narration
Per NARRATION.md: voice/lines.json, record each line, download, transcribe, then `python3 <repo>/engine/narration.py spec.json`. Read every CHECK line; re-record only a mispronounced line. Use the pronunciation dictionary.

## 6. Video, thumbnail, graphic
- Stills first: `python3 <repo>/engine/video_engine.py spec.json --still T` for T = 3, 20, 35, 50, 65, 78 – open each still_*.png and still_v_*.png with Read; fix cut / overlapping / wrong-direction text and any WARNING. Check also: light background, the colour logo at the top and nothing covering it or touching it in any scene (check the opening question, every demo step and "חשוב לדעת" – Guy 15.12.2026), no captions inside the picture.
- Full render: `python3 <repo>/engine/video_engine.py spec.json` (long timeout) → video.mp4, video_vertical.mp4, thumb.png, site_cover.png (when the brand has logo_waves), chapters.json, captions.srt. Open captions.srt and check: every product name spelled exactly (Power Apps, SharePoint ...), no invented words, English words on their own line, nothing like "[מוזיקה]". Open thumb.png and site_cover.png with Read. Both durations 60–100 s (ffprobe); look at a contact sheet of each.
- Graphic: data.json per the style file (the headline is the video's question and ends with "?"), `python3 <repo>/post/render.py data.json post.png` (+ post_2.png … for a carousel). Open with Read and fix until clean. For Carmel check on every image (Tzafnat 14.12.2026, Guy 15.12.2026): NO web address anywhere on it (only the course name in the footer; the link is in the post text), and NO icon tile at the top left (only the Carmel logo at the top). Either one visible → fix before saving the draft; never turn on brand.json "graphic_url" / "graphic_icon".

## 7. Social video (for Facebook / LinkedIn)
`bash <repo>/tools/social_video.sh post.png video.mp4 social.mp4` – 2.5 s of the graphic, then the square video, 720x900, ≤ 3,700,000 bytes (the artifact read tool returns ≤ 4 MB and Chrome file_upload takes ≤ 3.8 MB). The script checks size and duration and exits non-zero on failure = failed step.
Profile "guy" (and any profile with an enabled `guy_facebook_profile` target – Guy, 20.12.2026): ALSO `bash <repo>/tools/social_vertical.sh video_vertical.mp4 social_v.mp4` – the vertical video for Guy's Facebook profile (a Reel), 720x1280 H.264, ≤ 3,700,000 bytes; exit ≠ 0 = failed step. Look at a contact sheet of it (sharp text, nothing cut). Keep the vertical video 60–90 s for this profile (Facebook Reels take at most 90 s).

## 8. Save the draft on the posts page
publish_files (patch), label "draft YYYY-MM-DD" (videos in a second call if one call is too large):
- posts/YYYY-MM-DD.png (+ _2.png … for a carousel)
- videos/YYYY-MM-DD.mp4, videos/YYYY-MM-DD_v.mp4, videos/YYYY-MM-DD_thumb.png, videos/YYYY-MM-DD_social.mp4, videos/YYYY-MM-DD_social_v.mp4 (profile "guy"), videos/YYYY-MM-DD_site.png (site_cover.png, when made), videos/YYYY-MM-DD_captions.srt (captions.srt – required)
- drafts/YYYY-MM-DD.json: {"date","profile","program","series_no","title","item","text" (with {{VIDEO}}/{{SHORT}}),"images":[...],"sources":[{"title","url"}],"course":{"name","url","matched"},"kind","topic","domain","chapters":[...from chapters.json],"yt_title","yt_desc" (per the style file's YouTube description format, TOC from chapters),"status": "pending" (live) or "test" (test),"created":"<ISO time>","history":[]}
Then list_files and check every file is there with the right size.

## 8a. Public media copies – only when `profile.publish.media_host` is "google_drive" (profile "guy", 20.12.2026)
The posts page of such a profile is private, so Zapier cannot download from it. The Drive connector takes at most ~7 MB per file (checked 20.12.2026), so the two videos go up as smaller copies made with `bash <repo>/tools/upload_copy.sh video.mp4 up.mp4` and `bash <repo>/tools/upload_copy.sh video_vertical.mp4 up_v.mp4` (HEVC, same resolution and sound, ≤ 6,200,000 bytes; exit code ≠ 0 = failed step). Upload four files to the Drive folder `private.profiles.<profile>.media_folder_id` with Google Drive create_file (base64Content = a file reference `sha256:<hash>:<absolute path>`, contentMimeType video/mp4 or image/png, disableConversionToGoogleType true, parentId = the folder): `<date>.mp4` (= up.mp4), `<date>_v.mp4` (= up_v.mp4), `<date>_thumb.png`, `<date>.png` (the graphic). The posts page keeps the full-size videos. share_file each one: permissionId "anyoneWithLink", role "reader". The download URL of each is `https://drive.google.com/uc?export=download&id=<file id>`. Check each create_file result: fileSize = the local size. Put in the draft: "media": {"square","vertical","thumb","image"} (URLs) and "media_ids" (Drive ids). Any failure → failed step (no pending draft).

## 9. Preview page (private artifact) + notice
a. Work folder: copy post/preview.html → index.html (do not change its design). posts.json = a JSON array with ONE object: {"date","title","image":"graphic.png","video":"square.mp4","text": draft text with {{VIDEO}} → "[קישור ליוטיוב – יתווסף בפרסום]" and {{SHORT}} → "[קישור – יתווסף בפרסום]","sources":[...]}.
b. Create a NEW artifact with publish_files (no slug): index.html + posts.json, title "פוסט יומי DD.MM.YYYY" (profile "guy": "פוסט יומי אישי DD.MM.YYYY"; test mode: "ניסיון – " before it), icon "approval". It is private to Guy.
c. copy_file the media into it from the posts page (from_slug = posts page, base_version = the new artifact's version): videos/<date>.mp4 → square.mp4, more_files: videos/<date>_v.mp4 → vertical.mp4, posts/<date>.png → graphic.png, videos/<date>_thumb.png → thumb.png.
d. Best-effort (not a failure): move_to_folder to `private.profiles.<profile>.preview_folder_id`.
e. Check: list_files on the new artifact shows the six files with the same sizes as on the posts page. Missing/mismatched = failed step.
f. Save the link in the draft: drafts/<date>.json gets "preview":{"slug","url"} (publish_files patch on the posts page).
g. Notice to Guy (push + email to `private.owner.notify_email`, subject "הפוסט היומי מוכן – DD.MM.YYYY"):
   live: "הפוסט של היום מוכן ויתפרסם אוטומטית ב-<publish time> – DD.MM: <program> – <item>. הדף לצפייה: <url>."
   live, but no publish target is enabled after applying the switches (COMMON.md 7a, tools/switches.py): subject "הפוסט היומי מוכן, לא יפורסם – DD.MM.YYYY", text: "הפוסט של היום מוכן לצפייה ולא יתפרסם, כי הפרסום כבוי – DD.MM: <program> – <item>. הדף לצפייה: <url>."
   test: "ניסיון – הפוסט של היום הוכן במערכת החדשה ולא יתפרסם – DD.MM: <program> – <item>. הדף לצפייה: <url>."
   Push missing is not a failure if the email was sent; both failing is.
h. Final reply: one Hebrew line with the preview link.

## Course link (Guy, 11.12.2026) – Carmel profile only
Every Carmel post links to a REAL Carmel course when one matches the topic; otherwise to the matching category page on the site (CHANNELS.md mapping). Never invent a course URL.
- Live course list: API by Zapier, connection 02b67ff8-f0fb-8a77-aa0a-6c7379fe2f12 (API by Zapier, "אתר כרמל - סוכן פוסט יומי"), GET https://ctraining.co.il/wp-json/wp/v2/course with query_params per_page=100, page=1..X-WP-TotalPages, _fields=id,title,link (≈224 courses, 3 pages).
- Pick the course whose title is clearly about the same product and level as the topic (e.g. Copilot Cowork → "קורס Copilot Cowork"; Excel + Copilot → excel-365-copilot; Power Automate → power-automate). Prefer an end-user course over an admin/developer one. No clear match → the category page.
- The chosen name + link replace the brand.json course for this post (post text, end card / QR, YouTube description, website page). Record "course": {"name","url","matched": true|false} in the draft.
