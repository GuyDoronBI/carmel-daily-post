# Publish: YouTube, OneDrive copies, posts page (any profile)

Deliverable: today's videos on every enabled YouTube target of `profile.publish.youtube`, the OneDrive copies (if `onedrive_copies`), and today's entry on the posts page. Procedure name for reports: "פרסום פוסט".
Read first: COMMON.md. If profile "mode" is "test": do nothing; final reply "מצב ניסיון – לא פורסם כלום." and stop.

## 0. Lock
read_file drafts/<YYYY-MM-DD>.json on the posts page:
- missing → push + failure email "לא נמצאה טיוטה לפוסט של היום – לא פורסם כלום. מה לעשות?" and stop.
- "hold" → Guy asked for a correction: push "הפוסט של היום ממתין לתיקון שביקשת – לא פרסמתי." and stop.
- "publishing", "published", "cancelled", "test" → do nothing (one short Hebrew line).
- "pending" → set status "publishing" (publish_files patch, drafts/<date>.json only) before anything else.

## 1. Public file URLs
list_files → live version V. URLs: https://<posts page slug>.frame.claudeusercontent.com/_f/V/<path> for videos/<date>.mp4, videos/<date>_v.mp4, videos/<date>_thumb.png, posts/<date>.png.

## 2. YouTube (Zapier YouTubeV4CLIAPI) – for each enabled target
Connection: `private.profiles.<profile>.youtube.<target>.connection_id` (pass it as connection_id). Playlist: `...youtube.<target>.playlist_id` (or per CHANNELS.md). Privacy: from the target in profile.json. Description: per the target's description_format.
a. youtube_upload_video: square URL, title = draft yt_title, description, privacy, made_for_kids "false", notify_subscribers "false" → id A.
b. youtube_upload_video: vertical URL, title = yt_title + " #Shorts" (≤ 100 chars) → id B.
c. youtube_add_video_to_playlist: A, then B.
d. youtube_update_video_thumbnail: A, thumb URL. A refused thumbnail (e.g. phone not verified) is noted in the push, not a failure.
e. Shorts first comment (Carmel, 06.12): for B, the course / category link from the draft: Zapier youtube_make_api_mutating_request, POST https://www.googleapis.com/youtube/v3/commentThreads?part=snippet, body {"snippet":{"videoId":"B","topLevelComment":{"snippet":{"textOriginal":"🎓 <course name>: <url>"}}}} on the same connection. Not tested yet: if refused (scope/permission), note it in the push to Guy – not a failure.
Links per target: VIDEO = https://www.youtube.com/watch?v=A, SHORT = https://www.youtube.com/shorts/B. The links that go into the post text come from the target marked first in the list. Retry a failed call once; still failing = failed step.

## 3. OneDrive copies (Zapier OneDriveCLIAPI)
Folder `private.profiles.<profile>.onedrive_folder` (onedrive_find_folder). onedrive_upload_file each video from its URL: "<date> - <program> - <item> (ריבועי).mp4" and "(אנכי).mp4". onedrive_create_sharing_link for each: type "view", scope "anonymous".

## 4. The posts page
Fresh read of posts.json; add at the TOP: {"date","program","title","image":"posts/<date>.png","images":[...],"video":VIDEO,"short":SHORT,"text": text with {{VIDEO}}/{{SHORT}} replaced,"sources":[...],"series_no"}. publish_files (patch) posts.json + drafts/<date>.json with status "published" and the links. Remove videos/*.mp4 older than 3 days (keep today's: the social procedure needs videos/<date>_social.mp4). Label "Post YYYY-MM-DD".

## 5. Email to Carmel – only if `profile.publish.notify_carmel_by_email` is true (now false).

## 6. Finish
Push + email to `private.owner.notify_email`, subject "הפוסט היומי פורסם ביוטיוב – DD.MM.YYYY": "פורסם ביוטיוב: <program> – <item>" + VIDEO + SHORT.

## Failure
A step in 1–4 fails → draft status back to "pending" if nothing was published yet, otherwise "failed" with what was done; push + failure email (what was already published).

## 6. Carmel website – only if `profile.publish.website.enabled` (now false)
After the Carmel YouTube upload. API by Zapier, connection 02b67ff8-f0fb-8a77-aa0a-6c7379fe2f12 (API by Zapier, "אתר כרמל - סוכן פוסט יומי"):
a. Featured image: videos/<date>_site.png (1024x1024) by its public posts-page URL. Zapier code action `code_action_app235435cliapi__upload_media_from_url` (API by Zapier, execute_zapier_write_action) with image_url, file_name "<date>.png", title, mode "multipart" → media id M. Tested 11.12.2026: upload 201, then deleted. (A raw image body through "API Request" is refused with 415 – use the code action.) If the code action is missing, recreate it with write_code_action: download the image without auth, POST it as multipart/form-data field "file" to /wp-json/wp/v2/media with the connection's auth.
b. POST https://ctraining.co.il/wp-json/wp/v2/videos: title = yt_title without " | כרמל הדרכה", content = the YouTube description WITHOUT "עקבו אחרינו", with the Carmel YouTube video embedded at the top, status "publish", featured_media M, cat_video = the category id from CHANNELS.md. Tested 11.12.2026 (draft created and deleted).
c. Verify the page URL (GET), put it in posts.json ("site").
Ad videos (content.ad_video) never go to the website.
