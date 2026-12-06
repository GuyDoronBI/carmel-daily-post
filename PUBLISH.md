# פרסום הפוסט היומי

The ONE publish procedure. Used (a) in Guy's "אישור פוסט" conversation (his project conversation, woken daily at 04:41) right after Guy approves, and (b) by the 10:00 task "פרסום פוסט" when the draft is still "pending".
Everything comes from the posts page artifact (slug `5c349782-d224-443f-a754-5b60b84e7d13`, title "פוסט יומי – חידושי מייקרוסופט | כרמל הדרכה", public: shared_live "public" + artifact_title on every publish, mode "patch"). No local files are needed.

## 0. Lock
read_file drafts/<YYYY-MM-DD>.json. Publish only if status is "pending" (10:00 task) or Guy approved in the conversation ("pending" or "hold"). If "publishing" or "published": stop (already handled). If "hold" (10:00 task) or "cancelled": do not publish.
Set status "publishing" (publish_files patch, drafts/<date>.json only) before anything else.

## 1. Public file URLs
list_files → live version V. URLs: https://5c349782-d224-443f-a754-5b60b84e7d13.frame.claudeusercontent.com/_f/V/<path> for videos/<date>.mp4, videos/<date>_v.mp4, videos/<date>_thumb.png, posts/<date>.png.

## 2. YouTube (Zapier YouTubeV4CLIAPI, default connection = Guy's channel @guydoronbi)
a. upload_video (tool youtube_upload_video): video = square URL, title = draft yt_title, description = draft yt_desc, privacy_status "unlisted", made_for_kids "false", notify_subscribers "false". → id A.
b. upload_video: vertical URL, title = yt_title + " #Shorts" (≤100 chars), same description, unlisted. → id B.
c. add_video_to_playlist (youtube_add_video_to_playlist): playlist_id "PLItf45I4-YWc", video A, then video B.
d. upload_video_thumbnail (youtube_update_video_thumbnail): video A, image = thumb URL. If YouTube refuses the thumbnail (e.g. phone not verified) – note it in the push, it is not a failure.
Links: VIDEO = https://www.youtube.com/watch?v=A, SHORT = https://www.youtube.com/shorts/B. Retry a failed call once; still failing = failed step.

## 3. OneDrive copies (Zapier OneDriveCLIAPI, guy@guydoron.com)
Folder "כרמל הדרכה - סרטונים יומיים" (onedrive_find_folder). onedrive_upload_file each video from its URL, names "<date> - <program> - <item> (ריבועי).mp4" and "(אנכי).mp4". onedrive_create_sharing_link for each: type "view", scope "anonymous" → two download links.

## 4. The page
Fresh read of posts.json; add at the TOP: {"date","program","title","image":"posts/<date>.png","images":[...carousel],"video":VIDEO,"short":SHORT,"text": text with {{VIDEO}}→VIDEO and {{SHORT}}→SHORT,"sources":[...],"series_no"}. publish_files (patch) posts.json + drafts/<date>.json with status "published" and the links. Remove videos/*.mp4 older than 3 days (keep today's – the personal-profile task may need them). Label "Post YYYY-MM-DD". On a version conflict re-read and retry once.

## 5. Email to Eyal and Tzafnat (only if 1–4 all succeeded)
Search Outlook sent mail to eyal.shrem@ctraining.co.il from today; if today's "פוסט יומי מוכן לפרסום" was already sent, do not send again.
Microsoft 365 outlook_send_mail, ONE email to eyal.shrem@ctraining.co.il and Tzafnat.K@ctraining.co.il. Subject "פוסט יומי מוכן לפרסום – <program> – DD.MM.YYYY". bodyType html:
<div dir="rtl"><p>היי אייל וצפנת,</p><p>הפוסט של היום מוכן: <b>[item]</b> ב-[program].</p><p>הדף עם הטקסט והתמונה: <a href="https://claude.ai/artifact/CPPEi6VtckKTgAEMmR7WRY">פוסט יומי – חידושי מייקרוסופט</a></p><p>סרטון ריבועי ביוטיוב: <a href="VIDEO">VIDEO</a><br>סרטון אנכי (Shorts): <a href="SHORT">SHORT</a></p><p>להורדה מ-OneDrive (חופשי לשימוש): <a href="[sq link]">סרטון ריבועי</a> · <a href="[v link]">סרטון אנכי</a></p><p>בדף יש כפתור להעתקת הטקסט, ואת התמונה אפשר לשמור בלחיצה ימנית.</p><p>סוכן פוסט יומי</p></div>
Signed "סוכן פוסט יומי" – never Guy's name. No other version of this email.

## 6. Finish
PushNotification to Guy: "פורסם: <program> – <item>" + VIDEO + SHORT, and whether the email went out.
When publishing in Guy's approval conversation, also tell him there in a few short lines what was published and where (YouTube links, posts page, email sent). The day's approval page (drafts/<date>.json "preview") stays in the artifacts folder "אישור פוסטים"; do not delete it.

## Failure (top rule)
A step in 1–4 fails → do NOT send the email; set the draft status back to "pending" if nothing was published yet, otherwise "failed" with what was done; push Guy + failure email (Gmail send_message from guydoron3@gmail.com to guy@guydoron.com; fallback Microsoft 365 outlook_send_mail): subject "תקלה בסוכן – פרסום פוסט – <DD.MM.YYYY HH:MM>", body: which step, the error, what was already published, "מה לעשות?".
