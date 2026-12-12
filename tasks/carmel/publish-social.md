# משימה: פרסום בפייסבוק ובלינקדאין – כרמל

- שם המשימה: פוסט יומי – כרמל – פרסום ברשתות
- תזמון: CRON_TZ=Asia/Jerusalem 27 * * * * – כל שעה, כל יום, מסביב לשעון (גיא, 12.12.2026). זו לולאת הניסיונות: ריצה שאין לה פוסט ממתין מסתיימת בשקט; ריצה שיש לה פוסט ממתין מנסה לפרסם ושולחת לגיא מייל עם התוצאה. חצי שעה לא אפשרי – המינימום הוא שעה.
- דורש את המחשב של גיא: כן (Claude in Chrome). בלי תיקיות.
- חיבורים: Zapier, Google_Drive, Gmail, Microsoft_365, Claude_Code_Remote
- התראות: push

## נוסח ההוראה (להעתיק כמו שהוא)
```
Daily post – PUBLISH SOCIAL, profile "carmel". Runs every hour, every day (a retry loop). Nobody watches this run; do not ask questions.
1. Clone the public repo with Bash (do not call add_repo): git clone --depth 1 --branch engine https://github.com/GuyDoronBI/carmel-daily-post /home/claude/daily-post-engine (timeout at least 5 minutes). If it cannot be cloned after a retry: PushNotification in Hebrew + email to guy@guydoron.com, subject "תקלה בסוכן – פרסום ברשתות – <DD.MM.YYYY HH:MM>", body: the error and "מה לעשות?".
2. Read procedures/COMMON.md, then follow procedures/PUBLISH_SOCIAL.md with profile "carmel".
```

> הערה (12.12.2026): במשימה הקיימת עדיין שמור הנוסח הקודם ("12:27–21:27"), כי שינוי נוסח במשימה שרצה על המחשב דורש אישור של גיא במחשב. הנוהל PUBLISH_SOCIAL.md גובר עליו.
