# משימה: פרסום ביוטיוב – כרמל

- שם המשימה: פוסט יומי – כרמל – פרסום ביוטיוב
- מזהה: trig_01Fu1CvtzETGXSTJgmeME1FK
- תזמון: CRON_TZ=Asia/Jerusalem 24 11 * * 0-4 (ראשון–חמישי). המשימה מתחילה ב-11:24, מכינה הכול בלי לפרסם, מחכה ומפרסמת ב-12:00 בדיוק (PUBLISH_YOUTUBE.md סעיף 2B; צפנת וגיא, 21.12.2026)
- דורש את המחשב של גיא: לא
- חיבורים: Zapier, Google_Drive, Gmail, Microsoft_365, Claude_Code_Remote
- התראות: push
- הנוסח של ההוראה לא השתנה: השעה נקבעת ב-profile.json (publish.publish_at)

## נוסח ההוראה (להעתיק כמו שהוא)
```
Daily post – PUBLISH YOUTUBE, profile "carmel". Nobody watches this run; do not ask questions.
1. Clone the public repo with Bash (do not call add_repo): git clone --depth 1 --branch engine https://github.com/GuyDoronBI/carmel-daily-post /home/claude/daily-post-engine (timeout at least 5 minutes). If it cannot be cloned after a retry: PushNotification in Hebrew + email to guy@guydoron.com (Gmail send_message, fallback Microsoft 365 outlook_send_mail), subject "תקלה בסוכן – פרסום פוסט – <DD.MM.YYYY HH:MM>", body: the error and "מה לעשות?". Then stop.
2. Read procedures/COMMON.md, then follow procedures/PUBLISH_YOUTUBE.md with profile "carmel".
```
