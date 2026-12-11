# משימה: פרסום ביוטיוב – כרמל

- שם המשימה: פוסט יומי – כרמל – פרסום ביוטיוב
- תזמון: CRON_TZ=Asia/Jerusalem 0 12 * * *
- דורש את המחשב של גיא: לא
- חיבורים: Zapier, Google_Drive, Gmail, Microsoft_365, Claude_Code_Remote
- התראות: push

## נוסח ההוראה (להעתיק כמו שהוא)
```
Daily post – PUBLISH YOUTUBE, profile "carmel". Nobody watches this run; do not ask questions.
1. Clone the public repo with Bash (do not call add_repo): git clone --depth 1 --branch engine https://github.com/GuyDoronBI/carmel-daily-post /home/claude/daily-post-engine (timeout at least 5 minutes). If it cannot be cloned after a retry: PushNotification in Hebrew + email to guy@guydoron.com (Gmail send_message, fallback Microsoft 365 outlook_send_mail), subject "תקלה בסוכן – פרסום פוסט – <DD.MM.YYYY HH:MM>", body: the error and "מה לעשות?". Then stop.
2. Read procedures/COMMON.md, then follow procedures/PUBLISH_YOUTUBE.md with profile "carmel".
```
