# Publish: YouTube, OneDrive copies, Carmel accounts, posts page, email (any profile)

Deliverable: today's videos on every enabled YouTube target of `profile.publish.youtube`, the OneDrive copies (if `onedrive_copies`), the post on every enabled Carmel target (section 3A: website, Facebook page, LinkedIn company page), today's entry on the posts page, and the daily email to Tzafnat and Eyal (if `carmel_switches.email`). Procedure name for reports: "פרסום פוסט".
Read first: COMMON.md. If profile "mode" is "test": do nothing; final reply "מצב ניסיון – לא פורסם כלום." and stop.

## 0. Lock
read_file drafts/<YYYY-MM-DD>.json on the posts page:
- missing → push + failure email "לא נמצאה טיוטה לפוסט של היום – לא פורסם כלום. מה לעשות?" and stop.
- "hold" → Guy asked for a correction: push "הפוסט של היום ממתין לתיקון שביקשת – לא פרסמתי." and stop.
- "publishing", "published", "cancelled", "test" → do nothing (one short Hebrew line).
- "pending" → set status "publishing" (publish_files patch, drafts/<date>.json only) before anything else.

## 0A. Both publish switches closed? (Guy, 15.12.2026)
Check this BEFORE setting the status in section 0. If no YouTube target is enabled after applying the switches (COMMON.md 7a: the Carmel switch closed by tools/switches.py – `publish_from` counts – and `guy_switches.publish` false) → publish NOTHING: no YouTube upload, no OneDrive copies, no website, no social post, no posts.json entry, and NO email to Tzafnat and Eyal (even though `carmel_switches.email` is true – that email is only about a published post). A "pending" draft gets the status "cancelled" with a history note "מתגי הפרסום סגורים". This is not a failure: no "תקלה בסוכן" email. Push Guy one line: "הפוסט של היום לא פורסם, כי הפרסום אצל כרמל ואצלך כבוי." and stop. (In a manual run: report the same in its closing email.)

## 1. Public file URLs
list_files → live version V. URLs: https://<posts page slug>.frame.claudeusercontent.com/_f/V/<path> for videos/<date>.mp4, videos/<date>_v.mp4, videos/<date>_thumb.png, posts/<date>.png.
A profile with `publish.media_host` "google_drive" (private posts page, profile "guy"): use the draft's "media" URLs instead (square, vertical, thumb, image – PREPARE.md 8a). Missing → failed step, upload nothing.

## 2. YouTube (Zapier YouTubeV4CLIAPI) – for each enabled target
Connection: `private.profiles.<profile>.youtube.<target>.connection_id` (pass it as connection_id). Playlist: `...youtube.<target>.playlist_id` (or per CHANNELS.md). Privacy: from the target in profile.json – EXCEPT carmel_channel, which is uploaded "unlisted" here and switched to public only in section 3A, when everything else is ready. Before uploading to carmel_channel check the connection: GET https://www.googleapis.com/youtube/v3/channels?part=snippet&mine=true must return customUrl "@-carmeltraining694"; otherwise failed step, upload nothing. Before uploading to guy_channel check the same way that customUrl is "@guydoronbi" (connection `private.profiles.<profile>.youtube.guy_channel.connection_id`; empty = the default YouTube connection). Description: per the target's description_format.
a. youtube_upload_video: square URL, title = draft yt_title, description, privacy, made_for_kids "false", notify_subscribers "false" → id A.
b. youtube_upload_video: vertical URL, title = yt_title + " #Shorts" (≤ 100 chars) → id B.
c. youtube_add_video_to_playlist: A, then B.
d. youtube_update_video_thumbnail: A, thumb URL. A refused thumbnail (e.g. phone not verified) is noted in the push, not a failure.
e. (No first comment on the Shorts or anywhere else – Guy, 15.12.2026. The course link is in the description and in the post text.)
f. Language (Carmel 14.12): for A and for B – youtube_make_api_get_request GET https://www.googleapis.com/youtube/v3/videos?part=snippet&id=<id>, then youtube_make_api_mutating_request PUT https://www.googleapis.com/youtube/v3/videos?part=snippet with body {"id":"<id>","snippet":{"title": <same>,"description": <same>,"categoryId": <same>,"tags": <same if any>,"defaultLanguage":"iw","defaultAudioLanguage":"iw"}} on the same connection.
g. Hebrew captions (Tzafnat 14.12 items 3–7: YouTube's automatic captions mixed Hebrew and English, invented words and showed "[מוזיקה]"): read videos/<date>_captions.srt from the posts page and upload it to A and to B: youtube_make_api_mutating_request POST https://www.googleapis.com/upload/youtube/v3/captions with querystring {"part":"snippet","uploadType":"multipart"}, header Content-Type "multipart/related; boundary=XXCAPXX", body:
   --XXCAPXX / Content-Type: application/json; charset=UTF-8 / (empty line) / {"snippet":{"videoId":"<id>","language":"iw","name":"עברית","isDraft":false}} / --XXCAPXX / Content-Type: application/octet-stream / (empty line) / <the whole srt text> / --XXCAPXX--   (each "/" = a new line). Checked 14.12.2026: the endpoint accepts this format.
   Success = HTTP 200 with a caption id; put "captions":{"A": id, "B": id} in the draft. Retry once. Still failing, or the srt file is missing → failed step: do NOT send the email to Tzafnat and Eyal (section 5); push + failure email to Guy: "הסרטונים עלו ליוטיוב בלי כתוביות – מה לעשות?". The captions stay off unless the viewer presses CC.
Links per target: VIDEO = https://www.youtube.com/watch?v=A, SHORT = https://www.youtube.com/shorts/B. The links that go into the post text come from the first ENABLED target in the list (carmel_channel while the Carmel switch is open). Retry a failed call once; still failing = failed step.

## 3. OneDrive copies (Zapier OneDriveCLIAPI)
Folder `private.profiles.<profile>.onedrive_folder` (onedrive_find_folder). onedrive_upload_file each video from its URL: "<date> - <program> - <item> (ריבועי).mp4" and "(אנכי).mp4". onedrive_create_sharing_link for each: type "view", scope "anonymous".

## 3A. Carmel's accounts – only if `carmel_switches.publish` is true
Everything here runs in the cloud through Zapier; Guy's computer is not needed. TEXT = the draft text with {{VIDEO}}/{{SHORT}} replaced by the carmel_channel links. Category and playlist: the table in CHANNELS.md; topic not in it → failed step, publish nothing.
Order matters: what can be undone comes first, the public networks last. After each step write the result into drafts/<date>.json under "carmel" ({"site","youtube_public","facebook","linkedin"}). A step that fails after one retry → stop there, publish nothing further, send no email to Tzafnat and Eyal, and report to Guy exactly what is public and what is not + "מה לעשות?".
1. **Text check**: TEXT has no "{{", the LinkedIn text (step 5) is at most 3,000 characters, and both links open the right videos.
2. **Website** (`publish.website.enabled`): section 7 below – create the page, publish it and check it (the video is still unlisted; an unlisted video plays when embedded). Check failed → set the page back to status "draft" and stop. Nothing is public at that point.
3. **YouTube public**: for A and B – GET part=snippet,status, then PUT https://www.googleapis.com/youtube/v3/videos?part=status with {"id","status":{"privacyStatus":"public","selfDeclaredMadeForKids":false,"embeddable":true}}. GET again: privacyStatus must be "public".
4. **Facebook page** (`carmel_facebook_page`) – the VERTICAL VIDEO itself, uploaded straight to the page; Facebook turns it into a Reel by itself (Guy, 15.12.2026; upload and deletion were tested that day). Page id 417791234999584 ("כרמל הדרכה"), connection `private.profiles.<profile>.facebook.zapier_connection_id`.
   - Duplicate guard: read action post_by_you (facebook_pages_new_post_by_you) – a post with the same opening line exists → do not post again.
   - Post: facebook_pages_create_page_video (execute_zapier_write_action, selected_api FacebookV2CLIAPI, action "page_video"; fields checked 16.12.2026): page = the page id; source = public URL of videos/<date>_v.mp4 (the vertical video); description = TEXT in full, unchanged – the YouTube link stays at the end, right before the hashtags (STYLE.md item 10); title = the post title. No graphic, no first comment.
   - An error or a timeout does not prove that nothing was uploaded: wait 3 minutes and run the duplicate guard again BEFORE the one retry.
   - Verify with post_by_you (processing can take a few minutes: check up to 5 times, 2 minutes apart) that the video is there with the full text; keep the link. Never fall back to a photo post: not there after the retry → failed step.
5. **LinkedIn company page** (`carmel_linkedin_company`): company_id 10677726, connection `private.profiles.<profile>.linkedin.zapier_connection_id`. Duplicate guard: linkedin_make_api_get_request GET https://api.linkedin.com/rest/posts, querystring q=author, author=urn:li:organization:10677726, count=5, sortBy=LAST_MODIFIED, header LinkedIn-Version 202611 (add no other header; checked 15.12.2026). LinkedIn text (Guy, 15.12.2026) = TEXT with the video line moved to the top: first line exactly `קישור לסרטון:`, second line the VIDEO link alone, an empty line, then the rest of TEXT WITHOUT its line "🎬 סרטון ההדגמה: ..." (remove that line and the extra empty line it leaves). Check before posting: VIDEO appears exactly once, on the second line, and nothing else in the text changed. The video file itself cannot be uploaded to LinkedIn through Zapier. Post: linkedin_create_company_update, comment = the LinkedIn text, image = public URL of posts/<date>.png, image_type "post_media". Escape reserved characters of LinkedIn's little text format such as parentheses with a backslash; leave # alone. Verify with the same GET that the commentary starts with "קישור לסרטון:" and the intact link, is complete up to the hashtags and shows no stray backslashes (the API itself returns \\# and \\_ inside hashtags – that is normal). Link = https://www.linkedin.com/feed/update/<post urn>.

## 4. The posts page
Fresh read of posts.json; add at the TOP: {"date","program","title","image":"posts/<date>.png","images":[...],"video":VIDEO,"short":SHORT,"text": text with {{VIDEO}}/{{SHORT}} replaced,"sources":[...],"series_no"} and, when published on Carmel's accounts, "site", "facebook", "linkedin" (links). publish_files (patch) posts.json + drafts/<date>.json with status "published" and the links. Remove videos/*.mp4 older than 3 days (keep today's: the social procedure needs videos/<date>_social.mp4). Label "Post YYYY-MM-DD".
Profile with content.type "personal-mix": the posts.json entry also has "kind", "idea_id", "domain", "topic"; then (best-effort, not a failure) update the plan artifact: run tools/plan.py with the new posts.json and save plan.json (today's row becomes "published" with the links).
Profile with `content.plan.artifact_slug` (Carmel, Guy 20.12.2026): then (best-effort, not a failure – mention a failure in the push of section 6; the next prepare run marks the row anyway) update the plan artifact: read plan.json fresh from it, run `python3 <repo>/tools/plan.py <profile> plan.json --posts posts.json` with the new posts.json, and save plan.json (patch, plan.json only, with the sharing rule of PREPARE.md 2C step 4). Today's row becomes "published" with the public links (YouTube, Shorts, Facebook, LinkedIn, Carmel website). The plan is shared with Carmel: nothing else goes into it.

## 5. Daily email to Tzafnat and Eyal – only if `profile.carmel_switches.email` is true (Guy, 12.12.2026: true)
Sent on every day a post is published, as the LAST step. While `carmel_switches.publish` is true it is sent only after the post is live on every enabled Carmel target (section 3A).
Part of this procedure's deliverable. All of these must exist before sending: VIDEO, SHORT, the Hebrew captions on both (section 2g), both OneDrive download links (section 3), the post text, posts/<date>.png and – when publishing on Carmel – the links of the website page, the Facebook post and the LinkedIn post. If any is missing → do NOT send (no partial email), failed step (push + failure email to Guy: "המייל לצפנת ולאייל לא נשלח כי חסר: <what> – מה לעשות?").
- Duplicate guard: before sending, search Outlook sent items (outlook_email_search) for today's subject below; if it was already sent, do not send again.
- Send with Microsoft 365 outlook_send_mail (from guy@guydoron.com), to `private.contacts.tzafnat.email` and `private.contacts.eyal.email`, nobody else.
- Subject: "הפוסט היומי – <program> – <title> – DD.MM.YYYY".
- bodyType "html", simple <p> paragraphs and <ul> lists only, no style/dir attributes. Plain Hebrew; every sentence starts with a Hebrew word. Content, in this order:
  1. <p>היי צפנת ואייל,</p>
  2. Carmel publish on: <p>הפוסט היומי של היום פורסם בחשבונות של כרמל: ביוטיוב, באתר, בדף הפייסבוק ובדף הלינקדאין. אלה הקישורים, כדי שתוכלו לראות איך הוא נראה בכל מקום:</p><ul><li>פייסבוק: <link></li><li>לינקדאין: <link></li><li>אתר כרמל: <link></li><li>יוטיוב, סרטון ריבועי: VIDEO</li><li>יוטיוב, סרטון אנכי (Shorts): SHORT</li></ul> (name only targets that are enabled and published)
     Carmel publish off: <p>הפוסט היומי של היום פורסם בערוצים של גיא. מצורפים הפרטים והסרטונים להורדה.</p>
  3. the post graphic as a link (Outlook strips images): <p>הגרפיקה של הפוסט: <public URL of posts/<date>.png></p>
  4. <p>הנושא: <program> – <title></p>
  5. <p>טקסט הפוסט:</p> then the post text exactly as in posts.json (line breaks as <br>)
  6. only when Carmel publish is off (otherwise the links are already in 2): <p>הסרטונים ביוטיוב:</p><ul><li>סרטון ריבועי: VIDEO</li><li>סרטון אנכי (Shorts): SHORT</li></ul>
  7. <p>להורדת הסרטונים:</p><ul><li>סרטון ריבועי: <OneDrive link of the square video></li><li>סרטון אנכי: <OneDrive link of the vertical video></li></ul>
  8. <p>יאיר יומכם</p><p>סוכן פוסט יומי</p>
  Signature is "סוכן פוסט יומי", never Guy's name. No requests or questions to them in this email.
- Verify in Sent Items that it left. Put "carmel_email": "sent <HH:MM>" in drafts/<date>.json (and in the push to Guy, section 6).

## 6. Finish
Push + email to `private.owner.notify_email`, subject "הפוסט היומי פורסם – DD.MM.YYYY": <program> – <item>, where it was published with all the links (Carmel: YouTube, website, Facebook, LinkedIn; Guy: YouTube), and whether the email to Tzafnat and Eyal was sent.

## Failure
A step in 1–4 (3A included) fails → draft status back to "pending" if nothing was published yet, otherwise "failed" with what was done; push + failure email (what was already published).
Only step 5 (the email to Tzafnat and Eyal) fails → the draft stays "published" (the social procedure still runs); "carmel_email": "failed" in the draft; push + failure email to Guy: what failed and "מה לעשות?". Never retry the email in a way that could send it twice.

## 7. Carmel website page – only if `carmel_switches.publish` and `profile.publish.website.enabled` (called from section 3A, step 2)
API by Zapier, connection 02b67ff8-f0fb-8a77-aa0a-6c7379fe2f12 ("אתר כרמל - סוכן פוסט יומי"):
a. Duplicate guard: GET /wp-json/wp/v2/videos?context=edit&status=publish,draft&per_page=5 – a page with this title exists → use it, do not create another.
b. Featured image: videos/<date>_site.png (1024x1024) by its public posts-page URL. Zapier code action `code_action_app235435cliapi__upload_media_from_url` (tool_name api_by_zapier_upload_media_from_url, execute_zapier_write_action) with image_url, file_name "<date>.png", title, mode "multipart" → media id M. Tested 11.12.2026. (A raw image body through "API Request" is refused with 415.) If the code action is missing, recreate it with write_code_action: download the image without auth, POST it as multipart/form-data field "file" to /wp-json/wp/v2/media with the connection's auth.
c. POST https://ctraining.co.il/wp-json/wp/v2/videos with status "draft": title = yt_title without " | כרמל הדרכה"; slug = 3–7 English words about the topic, with hyphens (like the existing pages); featured_media M; cat_video = [category id from CHANNELS.md]; content = the embedded video first, then the YouTube description WITHOUT the "עקבו אחרינו" block, as HTML (<p>, <br>, real <a href> links; same structure as https://ctraining.co.il/videos/powerpoint-designer/: intro, תוכן עניינים, למידע נוסף). Video: <div style="max-width:640px;margin:0 auto 24px"><iframe src="https://www.youtube.com/embed/A" title="<title>" style="width:100%;aspect-ratio:1/1;border:0" allow="encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe></div>. (The site's own video widget at the top of the page is filled from a field that the API does not expose – checked 15.12.2026 – so the video goes into the content.)
d. POST /wp-json/wp/v2/videos/<id> {"status":"publish"} → link.
e. Check the public page: GET <link>?nocache=<time> – HTTP 200, contains "/embed/A" and the title, and no OTHER video inside the page's main video widget (elementor-widget-video with a youtube_url that is not A; the "more videos" lists do not count). Fails → status back to "draft", failed step.
f. The link goes to posts.json ("site"), the draft and the email.
Ad videos (content.ad_video) never go to the website.
