# Manual run – "run now" (any profile)

Started by the scheduled task "פוסט יומי – <profile> – הרצה ידנית", which has NO schedule: it runs only when Guy asks for it in a chat and the chat fires it. It runs in the CLOUD, without Guy's computer (Guy, 12.12.2026). In its own session it runs PREPARE and then PUBLISH_YOUTUBE. The Facebook/LinkedIn stage needs Chrome on Guy's computer, so this session does not run it: it hands it to the existing task "פוסט יומי – <profile> – פרסום ברשתות" (section 3c). Procedure name for reports: "הרצה ידנית".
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
- **Times**: ignore the schedule. Do not wait for 12:00 or 12:27: each stage starts as soon as the previous one has finished (`publish.publish_at` is ignored: in PUBLISH_YOUTUBE.md section 2B skip the wait, keep the order).
- **PREPARE section 1** ("Already done today?") is replaced by section 1 above.
- **The key instead of the date**: wherever PREPARE.md, PUBLISH_YOUTUBE.md or PUBLISH_SOCIAL.md use `<date>` / `<YYYY-MM-DD>` to name something of this post, use KEY: files on the posts page (drafts/, posts/, videos/), the preview page title, the OneDrive file names, the subject of the email to Tzafnat and Eyal, and the entries written to the state file. When KEY = today this is exactly the normal behaviour.
- **posts.json entry**: "date" = today (the real date) and also "id" = KEY. "Today's entry" in PUBLISH_SOCIAL.md = the entry whose "id" is KEY (or, when no entry has an id, whose "date" is KEY).
- **Topic**: per `content.topic_rotation`, so an extra post gets the next topic, never the topic of today's earlier post.
- **Duplicate guards** (PUBLISH_SOCIAL.md, the email to Tzafnat and Eyal): an earlier post of the same day is NOT a duplicate. Compare with THIS post only (same opening line / first frame = this post's image; email subject with KEY).
- **Notices**: the notice of PREPARE 9g starts with "הרצה ידנית –" and says the post is being published now, not at 12:00.
- **Social stage (runs in the social task, fired with `MANUAL KEY: <KEY>`)**: Guy's Facebook and LinkedIn are published only through Guy's computer (Guy, 12.12.2026). The fired run is the first attempt of the retry loop in PUBLISH_SOCIAL.md section 0: it sends the attempt email ("הצליח" / "לא הצליח"); if it did not succeed, the hourly runs of the same task keep trying, each with its own attempt email, until the post is published on both, and then the loop closes.
- **Unchanged**: mode "test" (nothing is published), the Carmel switches (COMMON.md 7a), the enabled targets, the top-priority rule (no partial deliverable), and every other rule of the three procedures.

## 3. Order
a. PREPARE with KEY. If it fails → stop (do not publish), report.
b. PUBLISH_YOUTUBE with KEY (YouTube, OneDrive, posts page, email to Tzafnat and Eyal when `carmel_switches.email`). If a step in its sections 1–4 fails → stop, report.
c. Only while `profile.guy_switches.publish` is true and a guy_* social target is enabled (off since 15.12.2026 – then skip this step and do not mention it in the report; Carmel's networks were already published in step b). Hand the social stage to the computer: with the Claude_Code_Remote tools (load with ToolSearch "list_triggers fire_trigger"), find the task named "פוסט יומי – <profile> – פרסום ברשתות" with list_triggers, and fire_trigger it with text exactly `MANUAL KEY: <KEY>`. Do not run PUBLISH_SOCIAL in this session. If the task cannot be found or fired → that stage failed (section 4). (Guy's Facebook and LinkedIn only.)

## 4. Always report – never end quietly
At the end, in EVERY outcome (also when stopping in section 1, and also on success): push + email to `private.owner.notify_email`, subject "הרצה ידנית – <פורסם / נכשל / לא פורסם> – DD.MM.YYYY HH:MM". Body in short Hebrew, every sentence starting with a Hebrew word: the key, what each stage did (with the links: preview page, YouTube), whether the email to Tzafnat and Eyal was sent, that the Facebook/LinkedIn stage was handed to the task on Guy's computer (which sends an email after every attempt, every hour until it succeeds), and what failed with "מה לעשות?". Failures also follow COMMON.md section 4. The final reply is the same summary in one or two Hebrew lines.
