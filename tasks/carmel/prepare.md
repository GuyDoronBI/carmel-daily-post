# משימה: הכנת פוסט יומי – כרמל

- שם המשימה: פוסט יומי – כרמל – הכנה
- תזמון: CRON_TZ=Asia/Jerusalem 56 3 * * *
- דורש את המחשב של גיא: לא
- חיבורים: Zapier, Google_Drive, Gmail, Microsoft_365, Claude_Code_Remote
- התראות: push

## נוסח ההוראה (להעתיק כמו שהוא)
```
Daily post – PREPARE, profile "carmel". Nobody watches this run; do not ask questions.
1. Clone the public repo with Bash (do not call add_repo): git clone --depth 1 --branch engine https://github.com/GuyDoronBI/carmel-daily-post /home/claude/daily-post-engine (timeout at least 5 minutes). If it cannot be cloned after a retry: PushNotification in Hebrew + email to guy@guydoron.com (Gmail send_message, fallback Microsoft 365 outlook_send_mail), subject "תקלה בסוכן – הכנת פוסט – <DD.MM.YYYY HH:MM>", body: the error and "מה לעשות?". Then stop.
2. Read procedures/COMMON.md, then follow procedures/PREPARE.md with profile "carmel". All settings are in the repo and in the private config that COMMON.md points to.
```
