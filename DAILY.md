# אישור פוסט – ההכנה היומית (04:00)

Procedure for the scheduled task "אישור פוסט". Read STYLE.md and NARRATION.md first. Work fully on your own until step 8.

## 0. Fixed resources
- Repo: this repo (already cloned to /home/claude/carmel-daily-post). Use ONLY its engines; do not rewrite them.
  Install once: `pip install --break-system-packages -q qrcode`.
- Posts page artifact: slug `5c349782-d224-443f-a754-5b60b84e7d13`, https://claude.ai/artifact/CPPEi6VtckKTgAEMmR7WRY, title "פוסט יומי – חידושי מייקרוסופט | כרמל הדרכה". Public: every publish_files call passes shared_live "public" and artifact_title. Always mode "patch". Never touch index.html, never create or delete the artifact.
- ElevenLabs via Zapier (App226160CLIAPI) – see NARRATION.md.

## 1. Already done today?
Read posts.json and drafts/<YYYY-MM-DD>.json (read_file; missing = not started). If posts.json has today's date, or the draft exists with status "pending", "hold", "publishing" or "published": push Guy "הפוסט של היום כבר מוכן/פורסם" and stop.

## 2. Program, research, item
Rotation: Copilot → Excel → Power BI → Office 365 → Planner → Visio → Azure → Copilot. Today's program = the one after the newest posts.json entry that has "program" (none → Copilot).
Research Microsoft news for TODAY'S PROGRAM since the last posts.json entry of that program (none → last 30 days); official sources (techcommunity, powerbi.microsoft.com/blog, microsoft.com/microsoft-365/blog, azure.microsoft.com/updates, M365 roadmap, learn.microsoft.com what's-new). Note date, URL, GA / preview / rollout. Do not repeat a topic or URL already in posts.json. No new item → a somewhat older important one (≤3 months). Monthly bundles → "עדכוני <חודש>", carousel graphic.
Pick ONE item: the most practical, time-saving for the audience in STYLE.md.

## 3. Post text
Per STYLE.md. Leave the YouTube links as the placeholders {{VIDEO}} and {{SHORT}} (filled at publish time).

## 4. Screens + spec
Work folder /home/claude/day. Copy examples/states_day.py, examples/spec.json, examples/data.json and adapt:
- states_day.py: 4–6 recreated screens with FICTITIOUS data (engine/apps.py helpers: excel, copilot_app, powerbi, generic_app). Run it.
- spec.json: per STYLE.md; "program", "series_no" (= posts.json entries + 1), "date"; a "point" for every demo step.

## 5. Narration
Per NARRATION.md: write voice/lines.json (say + show per scene), record each line, download, transcribe, then `python3 <repo>/engine/narration.py spec.json`. Read every CHECK line; re-record a mispronounced line (only that line). Use the pronunciation dictionary in NARRATION.md.

## 6. Video, thumbnail, graphic
- Stills first: `python3 <repo>/engine/video_engine.py spec.json --still T` for T = 3, 20, 35, 50, 65, 78 – open each still_*.png and still_v_*.png with Read; fix cut / overlapping / wrong-direction text and any printed WARNING.
- Full render: `python3 <repo>/engine/video_engine.py spec.json` (long timeout) → video.mp4, video_vertical.mp4, thumb.png. Check both durations with ffprobe (60–100 s) and look at a contact sheet of each.
- Graphic: data.json per STYLE.md (screenshot = one of the states), `python3 <repo>/post/render.py data.json post.png` (+ post_2.png… for a carousel). Open with Read and fix until clean.

## 7. Save the draft on the posts page (not visible on the page)
publish_files (patch), label "draft YYYY-MM-DD", files:
- posts/YYYY-MM-DD.png (+ posts/YYYY-MM-DD_2.png … for a carousel)
- videos/YYYY-MM-DD.mp4, videos/YYYY-MM-DD_v.mp4, videos/YYYY-MM-DD_thumb.png
- drafts/YYYY-MM-DD.json: {"date","program","series_no","title","item","text" (with {{VIDEO}}/{{SHORT}}),"images":[...],"sources":[{"title","url"}],"course":{"name","url"},"yt_title","yt_desc","status":"pending","created":"<ISO time>","history":[]}
(Video files are up to ~20 MB each; if a call is too large, publish the videos in a second call.) Take the new version id V.

## 8. Ask Guy for approval (this conversation is "אישור פוסט")
- First line of your reply: "אישור פוסט – DD.MM.YYYY".
- Send him with SendUserFile: post.png (+ carousel), video.mp4, video_vertical.mp4, thumb.png. Then the post text in a SendUserMessage.
- PushNotification: "אישור פוסט – DD.MM: <program> – <item>. מאשר? אם לא תאשר עד 10:00 – הפוסט יתפרסם."
- End with a short message: "כתוב 'מאשר' כדי לפרסם עכשיו, או כתוב מה לתקן. אם לא תכתוב כלום עד 10:00 – אפרסם אוטומטית."

## 9. When Guy answers in this conversation
- "מאשר" (or a clear yes) → follow PUBLISH.md now.
- A correction → FIRST update drafts/YYYY-MM-DD.json status "hold" (with the request in "history"), then fix only what he asked (keep everything else), re-render what changed, re-upload the changed files, show him the new version and ask again. Keep "hold" until he approves; on approval follow PUBLISH.md. (The 10:00 task does not publish a draft on hold.)
- "לא לפרסם" → status "cancelled"; nothing is published today.

## Failure (top rule)
Any step 1–7 fails → no draft with status "pending" is saved, nothing is published, nothing is sent to anyone but Guy. Push + failure email to Guy (from Gmail send_message guydoron3@gmail.com → guy@guydoron.com; if Gmail fails, Microsoft 365 outlook_send_mail): subject "תקלה בסוכן – אישור פוסט – <DD.MM.YYYY HH:MM>", body: which step, the error, "מה לעשות?".
