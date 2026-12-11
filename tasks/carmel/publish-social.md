# משימה: פרסום בפייסבוק ובלינקדאין – כרמל

- שם המשימה: פוסט יומי – כרמל – פרסום ברשתות
- תזמון: CRON_TZ=Asia/Jerusalem 27 12-21 * * *
- דורש את המחשב של גיא: כן (Claude in Chrome). בלי תיקיות.
- חיבורים: Zapier, Google_Drive, Gmail, Microsoft_365, Claude_Code_Remote
- התראות: push

## נוסח ההוראה (להעתיק כמו שהוא)
```
Daily post – PUBLISH SOCIAL, profile "carmel". Runs every hour 12:27–21:27 Israel time. Nobody watches this run; do not ask questions.
1. Clone the public repo with Bash (do not call add_repo): git clone --depth 1 --branch engine https://github.com/GuyDoronBI/carmel-daily-post /home/claude/daily-post-engine (timeout at least 5 minutes). If it cannot be cloned after a retry: finish quietly, except in the 21:27 run: PushNotification in Hebrew + email to guy@guydoron.com, subject "תקלה בסוכן – פרסום ברשתות – <DD.MM.YYYY HH:MM>", body: the error and "מה לעשות?".
2. Read procedures/COMMON.md, then follow procedures/PUBLISH_SOCIAL.md with profile "carmel".
```
