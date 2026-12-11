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
