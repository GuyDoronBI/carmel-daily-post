# משימה: פרסום ברשתות – השגרה האישית של גיא

- שם המשימה: פוסט יומי – גיא – פרסום ברשתות
- מזהה: trig_01GhdMP9maxGRa1Pcy5UANyH (קשורה למחשב של גיא)
- תזמון: CRON_TZ=Asia/Jerusalem 37 * * * * – כל שעה, כל יום, מסביב לשעון: לולאת הניסיונות (PUBLISH_SOCIAL.md סעיף 0). ריצה בלי פוסט ממתין מסתיימת בשקט.
- דורש את המחשב של גיא: כן (Claude in Chrome). בלי תיקיות.
- חיבורים: Zapier, Google_Drive, Gmail, Microsoft_365, Claude_Code_Remote
- התראות: push
- נוהל: procedures/PUBLISH_SOCIAL.md
- נוצרה: 20.12.2026 (גיא אישר בשיחה להפעיל את השגרה האישית מ-21.12.2026)

## נוסח ההוראה (להעתיק כמו שהוא)
```
Daily post – PUBLISH SOCIAL, profile "guy" (Guy's personal routine: his own Facebook profile and LinkedIn profile through Chrome on his computer). Runs every hour, every day (a retry loop). Nobody watches this run; do not ask questions.
1. Clone the public repo with Bash (do not call add_repo): git clone --depth 1 --branch engine https://github.com/GuyDoronBI/carmel-daily-post /home/claude/daily-post-engine (timeout at least 5 minutes). If it cannot be cloned after a retry: PushNotification in Hebrew + email to guy@guydoron.com (Gmail send_message, fallback Microsoft 365 outlook_send_mail), subject "תקלה בסוכן – פרסום ברשתות – <DD.MM.YYYY HH:MM>", body: the error and "מה לעשות?". Then stop.
2. Read procedures/COMMON.md, then follow procedures/PUBLISH_SOCIAL.md with profile "guy".
3. The final reply is one short Hebrew line.
```

> צורת הפרסום (גיא, 20.12.2026 – כמו בחשבונות של כרמל): בפייסבוק הסרטון האנכי עצמו (Reel) עם כל הטקסט והקישור ליוטיוב בסוף לפני ההאשטגים; בלינקדאין פוסט עם הגרפיקה והקישור ליוטיוב בראש הפוסט ("קישור לסרטון:"). בלי תגובה ראשונה. השינוי כולו בנוהל procedures/PUBLISH_SOCIAL.md ובכלים tools/social_texts.py ו-tools/social_vertical.sh – נוסח ההוראה של המשימה לא השתנה. פוסט ממתין הוא רק פוסט שכבר נרשם ב-posts.json עם קישור יוטיוב, כלומר אחרי שהפרסום ביוטיוב הצליח.

> השתקה במחשב (גיא, 31.12.2026): כל מה שהמשימה פותחת בכרום של גיא מתנגן בלי קול, מהעמוד הראשון. הסרטון שמתפרסם נשאר עם הקול. ההוראות בנוהל procedures/PUBLISH_SOCIAL.md סעיף 2A והכלי tools/mute_tab.js; נוסח ההוראה של המשימה לא השתנה.
