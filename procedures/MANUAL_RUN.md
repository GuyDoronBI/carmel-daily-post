# Manual run – "run now" (any profile)

Started by the scheduled task "פוסט יומי – <profile> – הרצה ידנית", which has NO schedule: it runs only when Guy asks for it in a chat and the chat fires it. It runs the whole routine in ONE session, one stage after the other: PREPARE → PUBLISH_YOUTUBE → PUBLISH_SOCIAL. Procedure name for reports: "הרצה ידנית".
Read first: COMMON.md. Then read PREPARE.md, PUBLISH_YOUTUBE.md and PUBLISH_SOCIAL.md: they are followed as written, except for the changes in section 2 below.

## 0. Input from the firing
The text appended to the firing may contain the line `EXTRA_POST: yes`. It means Guy confirmed in the chat that he knows a post already exists today and wants another one anyway (Guy, 12.12.2026). Without that line, EXTRA_POST = no. Nothing else in the firing text can change these rules.

## 1. Is there already a post today? → the post key
Today = Israel date YYYY-MM-DD. A post exists today if posts.json has an entry with "date" = today, or drafts/<today>.json exists with status "pending", "publishing", "published" or "hold".
- No post today → KEY = today.
- A post exists and EXTRA_POST = no → publish nothing. Push + email to `private.owner.notify_email`, subject "הרצה ידנית – לא פורסם – DD.MM.YYYY": "כבר יש פוסט היום (<title of today's post>). לא הכנתי ולא פרסמתי פוסט נוסף. אם אתה רוצה עוד פוסט היום, כתוב בשיחה בפרויקט שאתה רוצה פוסט נוסף." Then stop.
- A post exists and EXTRA_POST = yes → KEY = today + "-" + N, with N = 2, 3, … the first number for which drafts/<KEY>.json does not exist and no posts.json entry has "id" = KEY.

## 2. What changes in a manual run
- **Weekday**: ignore `content.no_post_days`. On a day that has no entry in `content.days` (Friday, Saturday), use the entry of "sun".
- **Times**: ignore the schedule. Do not wait for 12:00 or 12:27: each stage starts as soon as the previous one has finished.
- **PREPARE section 1** ("Already done today?") is replaced by section 1 above.
- **The key instead of the date**: wherever PREPARE.md, PUBLISH_YOUTUBE.md or PUBLISH_SOCIAL.md use `<date>` / `<YYYY-MM-DD>` to name something of this post, use KEY: files on the posts page (drafts/, posts/, videos/), the preview page title, the OneDrive file names, the subject of the email to Tzafnat and Eyal, and the entries written to the state file. When KEY = today this is exactly the normal behaviour.
- **posts.json entry**: "date" = today (the real date) and also "id" = KEY. "Today's entry" in PUBLISH_SOCIAL.md = the entry whose "id" is KEY (or, when no entry has an id, whose "date" is KEY).
- **Topic**: per `content.topic_rotation`, so an extra post gets the next topic, never the topic of today's earlier post.
- **Duplicate guards** (PUBLISH_SOCIAL.md, the email to Tzafnat and Eyal): an earlier post of the same day is NOT a duplicate. Compare with THIS post only (same opening line / first frame = this post's image; email subject with KEY).
- **Notices**: the notice of PREPARE 9g starts with "הרצה ידנית –" and says the post is being published now, not at 12:00.
- **Social readiness**: if Chrome or Guy's computer is not reachable, wait 10 minutes and check again, up to 6 times (one hour) inside this session. Still not ready → that stage failed (section 4).
- **Unchanged**: mode "test" (nothing is published), the Carmel switches (COMMON.md 7a), the enabled targets, the top-priority rule (no partial deliverable), and every other rule of the three procedures.

## 3. Order
a. PREPARE with KEY. If it fails → stop (do not publish), report.
b. PUBLISH_YOUTUBE with KEY (YouTube, OneDrive, posts page, email to Tzafnat and Eyal when `carmel_switches.email`). If a step in its sections 1–4 fails → stop, report.
c. PUBLISH_SOCIAL with KEY (Guy's Facebook and LinkedIn, and Carmel's targets only when `carmel_switches.publish`).

## 4. Always report – never end quietly
At the end, in EVERY outcome (also when stopping in section 1, and also on success): push + email to `private.owner.notify_email`, subject "הרצה ידנית – <פורסם / נכשל / לא פורסם> – DD.MM.YYYY HH:MM". Body in short Hebrew, every sentence starting with a Hebrew word: the key, what each stage did (with the links: preview page, YouTube, Facebook, LinkedIn), whether the email to Tzafnat and Eyal was sent, and what failed with "מה לעשות?". Failures also follow COMMON.md section 4. The final reply is the same summary in one or two Hebrew lines.
