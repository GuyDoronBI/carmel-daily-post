# Publish: Facebook and LinkedIn via Chrome (any profile)

Deliverable: today's post published as a VIDEO post on EVERY enabled target of `profile.publish.social`. Procedure name for reports: "פרסום ברשתות".
Read first: COMMON.md. If profile "mode" is "test": do nothing; final reply "מצב ניסיון – לא פורסם כלום." and stop.
This procedure never uploads or changes anything on YouTube and never builds a video. It uses no folder on Guy's computer.

## Manual run
If this run's firing text contains `MANUAL KEY: <KEY>` (sent by the manual run, MANUAL_RUN.md), follow MANUAL_RUN.md section 2 "Social stage" and use KEY: the rules below about the 12:27–21:27 window, finishing quietly and the 15:27 / 21:27 messages do not apply to this run.

## 0. Schedule and retry (runs every hour, see profile.schedule.publish_social)
- Today already marked for every enabled target in the state file → finish quietly (no push, no email).
- Today not yet in posts.json (the 12:00 publish is still running, or the draft is pending / hold / publishing / missing / failed) → publish nothing, finish quietly. Draft "cancelled" or "test" → finish quietly.
- Readiness fails (Chrome or Guy's computer not reachable, or a network not signed in) → publish nothing, finish quietly. Not a failure, no push, no email, except:
  • the 15:27 run: if still not published everywhere, one short push only: what is blocking, e.g. "הפוסט של היום עוד לא פורסם בפייסבוק ובלינקדאין שלך – המחשב/כרום לא זמין. אמשיך לנסות כל שעה עד 21:27.";
  • the 21:27 run (last): if still not published everywhere, push + failure email: what blocked it all day and "מה לעשות?".
- Real failures after publishing started → push + failure email right away.
- DUPLICATE GUARD: before publishing on a target, open it (Facebook profile: https://www.facebook.com/me/reels/ and the feed; LinkedIn profile: https://www.linkedin.com/in/me/recent-activity/all/) and check whether today's post is already there (posted today, same opening line / first frame = today's image). If it is, do not publish again – only mark it in the state file.

## 1. Get today's post
- State file first (cheap): Google Drive file id `private.profiles.<profile>.state_file.drive_id`, content {"<network>":[dates],...} (today the keys are "facebook" and "linkedin" for Guy's profiles). download_file_content, read the saved local file. Cannot be read → failed step, publish nothing. Never publish the same day twice on the same target.
- posts.json on the posts page (read only, never publish or change the posts page here): today's entry (Israel date): title, image, video, short, text.
- Readiness (section 2) BEFORE downloading anything, so runs while the computer is off stay short.
- Download videos/<date>_social.mp4 and posts/<date>.png with mcp__claude-artifacts__read_file using "paths" and max_bytes 4194304; copy them into the working folder (not /tmp). ffprobe: plays, first frame = the post image, < 3.8 MB. Missing / unreadable / too big → failed step ("סרטון הרשתות של היום חסר בדף הפוסטים או גדול מדי – מה לעשות?").

## 2. Readiness (all enabled targets must pass before publishing anything)
Claude in Chrome (mcp__claude-in-chrome__*, Guy's real Chrome; load tabs_context_mcp, tabs_create_mcp, tabs_close_mcp, navigate, computer, read_page, find, javascript_tool, file_upload in ONE ToolSearch call; work only in a tab you create). Chrome not reachable → not ready.
- Facebook: https://www.facebook.com/ shows Guy signed in.
- LinkedIn: https://www.linkedin.com/feed/ shows Guy Doron signed in ("Start a post" visible).
Never type passwords or codes.

## facebook-profile
(Duplicate guard first.) Open https://www.facebook.com/post/create (Guy's own profile composer – not a page, not a group). Paste the full post text exactly as in posts.json into the [contenteditable][role=textbox] with a synthetic paste event (DataTransfer text/plain); check innerText length = text length. Attach the video: give the composer's input[type=file] an aria-label via javascript, find it, file_upload the social mp4 (never click a file button – native picker). Facebook turns it into a Reel ("יצירת סרטון Reels"). Before publishing check with javascript: audience "ציבורי"; the switches "קידום פוסט" (boost – NEVER turn on, never pay) and "תווית AI" are aria-checked=false. Click "פרסום" (find the button by ref). The notification "סרטון ה-Reels שלך פורסם" confirms. Verify on the profile's reels page that the newest reel is today's (first frame = today's image), take its link. Thumbnail: if the cover is not the post image: "אפשרויות נוספות" → "עריכת סרטון ה-Reels" → "בחירת תמונה ממוזערת"; the hidden input with accept ".png,.jpg,.jpeg" takes file_upload of the post image; "שמירה". Do not like, comment, share or change anything else; avoid browser dialogs. Then mark it in the state file.
On failure after readiness: retry once (after the duplicate guard); still failing → do NOT continue to the next target; push + failure email.

## linkedin-profile
(Duplicate guard first. The Zapier LinkedIn action cannot upload video.) On https://www.linkedin.com/feed/ patch the page with javascript so file inputs never open the native picker: override HTMLInputElement.prototype.click and EventTarget.prototype.dispatchEvent so that for an input[type=file] they only set aria-label "claude-li-file" (append it to document.body if not connected) and return. Click "Video" in the start-a-post box (find by ref), find "claude-li-file", file_upload the social mp4, wait for the preview, click "Next". Paste the full post text into the editor (.ql-editor / [role=textbox][contenteditable]) with a synthetic paste event. Check it posts as "Guy Doron" to "Anyone". Click "Post". Wait for the upload bar to finish; verify on https://www.linkedin.com/in/me/recent-activity/all/ that the top post has a video (~source duration + 2.5 s). Retry once on error (after the duplicate guard). Then mark it in the state file.
If LinkedIn fails after Facebook was published: partial result – say exactly that ("פורסם בפייסבוק, לא בלינקדאין – מה לעשות?"). Never delete the Facebook post. A later run publishes only the missing target.

## facebook-page
Carmel's Facebook page (Zapier, cloud – needs no computer and no Chrome readiness). Decision (Guy, 11.12.2026): a post with a LINK to the video, never a direct video upload, because our tools cannot always upload a video without Guy's computer. Use Zapier FacebookV2CLIAPI "Create Page Photo" (facebook_pages_create_page_photo) or "Create Page Post" with connection `private.profiles.<profile>.facebook.zapier_connection_id`, page = the Carmel page: message = the post text exactly as in posts.json (the video link is already its last line before the hashtags – VIDEO of the carmel_channel target); never post a first comment; photo = posts/<date>.png by its public posts-page URL. Duplicate guard: before posting, read the page's latest posts (Zapier) and skip if today's text is already there. Verify the new post id/link. Mark it in the state file.

## linkedin-company
Carmel's LinkedIn company page (Zapier, cloud – needs no computer). Same decision and same post as facebook-page: Zapier LinkedInCLIAPI linkedin_create_company_update, company_id = the Carmel page, comment = the post text exactly as in posts.json (video link at the end, before the hashtags; no first comment) (escape LinkedIn reserved characters such as parentheses), image = posts/<date>.png public URL with image_type "post_media". Duplicate guard as above. Verify, mark in the state file.

Targets that run in the cloud (facebook-page, linkedin-company) do not wait for Chrome readiness: if they are the only enabled targets, skip section 2.

## 3. Updating the state file
The Drive connector cannot change file content. Write the updated JSON (keep all dates, add today under the target's key) to <working folder>/state/<state file name> (exact same name). In the Chrome tab: https://drive.google.com/drive/my-drive → the file's row → ⋮ → "File information" → "Manage versions". Before "Upload new version", patch the page with javascript the same way (file input .click/dispatchEvent intercepted, aria-label "claude-file-input"), trigger the button with synthetic pointerdown/mousedown/pointerup/mouseup/click, find the input, file_upload the JSON. Verify with download_file_content. If this fails after posts were published: the posts stay; push + failure email ("פורסם, אבל קובץ המצב לא עודכן – מה לעשות?").

## 4. Finish
Close your tabs. When you published: push "הפוסט של היום (<title>) פורסם כסרטון ב<targets>" with the links. Final reply: the same line (or one short Hebrew line in every other outcome).
