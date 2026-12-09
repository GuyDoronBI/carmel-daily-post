# אישור פוסט – ההכנה היומית (04:00)

Procedure for the scheduled task "אישור פוסט" (03:56). Read STYLE.md and NARRATION.md first. Work fully on your own through step 8, then finish. Steps APPROVAL and 9 happen in Guy's own conversation, not in the scheduled run.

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

## 8. Approval page (artifact) + notify Guy  (changed 06.12.2026)
WHY: the scheduled run is a separate session that Guy does NOT see. Guy reviews the post on a private artifact page and approves in his project conversation (the "אישור פוסט" conversation that a separate scheduled task wakes at 04:41 – see APPROVAL below). Do not wait for him in this run.
a. Build the page in a work folder: copy post/preview.html → index.html (do not change its design). Write posts.json = a JSON array with ONE object: {"date","title","image":"graphic.png","video":"square.mp4","text": draft text with {{VIDEO}} → "[קישור ליוטיוב – יתווסף בפרסום]" and {{SHORT}} → "[קישור – יתווסף בפרסום]","sources":[...]}.
b. Create a NEW artifact with publish_files (no slug): files index.html + posts.json, title "אישור פוסט DD.MM.YYYY", icon "approval". It is private to Guy.
c. Copy the media into it from the posts page with copy_file (from_slug 5c349782-d224-443f-a754-5b60b84e7d13, base_version = the new artifact's version): videos/<date>.mp4 → square.mp4, more_files: videos/<date>_v.mp4 → vertical.mp4, posts/<date>.png → graphic.png, videos/<date>_thumb.png → thumb.png.
d. File it in Guy's artifacts folder "אישור פוסטים" (move_to_folder, folder_id 4b041ae2-9280-4f56-9359-06909ddc3cec). Load the tool first with ToolSearch ("select:mcp__claude-artifacts__move_to_folder", then a keyword search "move_to_folder artifact folder"). BEST-EFFORT (07.12.2026): if the tool is not available in this session or the move fails, this is NOT a failed step – continue, and note "הדף לא תויק בתיקייה" in the notice of step g. Never delete approval pages (deleting needs Guy's confirmation each time; he will ask to clean the folder himself).
e. Check: list_files on the new artifact shows index.html, posts.json, square.mp4, vertical.mp4, graphic.png, thumb.png with the same sizes as on the posts page. The page makes a click anywhere on the graphic (which has a drawn caption strip "רוצים לראות את זה בפעולה? קישור לסרטון הדגמה נמצא בפוסט 👇" – not a play button) replace it with the square video and play it, and also shows players for both videos. Any missing/mismatched file = failed step (top rule).
f. Save the page in the draft: drafts/<date>.json gets "preview":{"slug","url"} (publish_files patch on the posts page).
g. Notify Guy: "הפוסט של היום מוכן – DD.MM: <program> – <item>. הדף לצפייה: <url>." Load PushNotification with ToolSearch ("select:PushNotification") and send it. ALSO, always, send the same text as an email to guy@guydoron.com (Gmail send_message from guydoron3@gmail.com; if Gmail fails, Microsoft 365 outlook_send_mail), subject "הפוסט היומי מוכן – DD.MM.YYYY". BEST-EFFORT (07.12.2026): a missing PushNotification tool is NOT a failed step as long as the email was sent. Only if both the push and the email fail is it a failed step.
h. Final reply: one line with the page link. Do NOT send files in this run; Guy does not see this session.

## APPROVAL (in Guy's conversation, woken daily at 04:41 by the task "הצגת פוסט לאישור")
- Read drafts/<today>.json. If missing or status "failed": tell Guy in one line that today's draft is not ready and what the push/failure email said; stop.
- Show Guy, in that conversation: first line "אישור פוסט – DD.MM.YYYY", program and item, the approval page link (preview.url) – the page shows the post exactly as on the posts page – and: "כתוב 'מאשר' כדי לפרסם עכשיו, או כתוב מה לתקן. אם לא תכתוב כלום עד 12:00 – אפרסם אוטומטית."
- Give real links only. Never build file URLs by hand or send links you have not checked.

## 9. When Guy answers in the approval conversation
- "מאשר" (or a clear yes) → follow PUBLISH.md now.
- A correction → FIRST update drafts/YYYY-MM-DD.json status "hold" (with the request in "history"), then fix only what he asked (keep everything else), re-render what changed, re-upload the changed files, show him the new version and ask again. The 03:56 run's work folder does not exist in this conversation: a text-only fix is an edit of the draft text; a graphic or video fix means cloning the repo and redoing the needed parts of steps 4–6 here. After any fix, update the SAME approval page (its posts.json and/or media with publish_files / copy_file on its slug) and give Guy the same link again. Keep "hold" until he approves; on approval follow PUBLISH.md. (The 12:00 task does not publish a draft on hold.)
- "לא לפרסם" → status "cancelled"; nothing is published today.

## Failure (top rule)
Any step 1–8 fails (incl. the approval page; NOT 8d filing or a missing PushNotification tool – see 8d/8g) → no draft with status "pending" is saved, nothing is published, nothing is sent to anyone but Guy. Push (if the tool exists) + failure email to Guy (from Gmail send_message guydoron3@gmail.com → guy@guydoron.com; if Gmail fails, Microsoft 365 outlook_send_mail): subject "תקלה בסוכן – אישור פוסט – <DD.MM.YYYY HH:MM>", body: which step, the error, "מה לעשות?".
