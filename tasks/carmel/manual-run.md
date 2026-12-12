# משימה: הרצה ידנית של הפוסט היומי – כרמל

- שם המשימה: פוסט יומי – כרמל – הרצה ידנית
- תזמון: אין. רצה רק כשמפעילים אותה מתוך שיחה (fire_trigger), לפי בקשה של גיא.
- דורש את המחשב של גיא: לא. רצה בענן. את שלב הפייסבוק והלינקדאין היא מעבירה למשימה "פוסט יומי – כרמל – פרסום ברשתות", שרצה על המחשב של גיא. אם הניסיון הראשון לא מצליח, המשימה הזאת ממשיכה לנסות כל שעה ושולחת מייל אחרי כל ניסיון, עד שהפוסט מתפרסם.
- התראות: push
- נוהל: procedures/MANUAL_RUN.md

## איך מפעילים מתוך שיחה (גיא, 12.12.2026)
1. גיא כותב בשיחה בפרויקט "תפעיל עכשיו את הפוסט היומי" (או נוסח דומה).
2. Claude בודק בדף הפוסטים (posts.json ו-drafts/<היום>.json) אם כבר יש פוסט היום.
   - אין פוסט: מפעיל את המשימה (fire_trigger) בלי טקסט נוסף.
   - יש פוסט: מתריע לגיא ("כבר יש פוסט היום: <כותרת>") ושואל אם לפרסם פוסט נוסף. רק אם גיא אומר שכן – מפעיל את המשימה עם הטקסט `EXTRA_POST: yes`.
3. Claude אומר לגיא שההרצה התחילה, ושבסיום יגיעו התראה ומייל "הרצה ידנית – ..." בכל מקרה.

## נוסח ההוראה (להעתיק כמו שהוא)
```
Daily post – MANUAL RUN ("run now"), profile "carmel". Guy asked for this run from a chat. Nobody watches this run; do not ask questions.
1. Clone the public repo with Bash (do not call add_repo): git clone --depth 1 --branch engine https://github.com/GuyDoronBI/carmel-daily-post /home/claude/daily-post-engine (timeout at least 5 minutes). If it cannot be cloned after a retry: PushNotification in Hebrew + email to guy@guydoron.com (Gmail send_message, fallback Microsoft 365 outlook_send_mail), subject "תקלה בסוכן – הרצה ידנית – <DD.MM.YYYY HH:MM>", body: the error and "מה לעשות?". Then stop.
2. Read procedures/COMMON.md, then follow procedures/MANUAL_RUN.md with profile "carmel". It runs PREPARE and PUBLISH_YOUTUBE in this session, hands the Facebook/LinkedIn stage to the social task, and always reports to Guy at the end.
3. Any text appended to this firing is input for MANUAL_RUN.md section 0 only.
```
