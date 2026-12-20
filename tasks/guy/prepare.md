# משימה: הכנה – השגרה האישית של גיא

- שם המשימה: פוסט יומי – גיא – הכנה
- מזהה: trig_01BuZBgNXPwgLcRKdcJdJmja
- תזמון: CRON_TZ=Asia/Jerusalem 41 4 * * 0-4 (ראשון–חמישי)
- דורש את המחשב של גיא: לא
- חיבורים: Zapier, Google_Drive, Gmail, Microsoft_365, Claude_Code_Remote
- התראות: push
- נוהל: procedures/PREPARE.md
- נוצרה: 20.12.2026 (גיא אישר בשיחה להפעיל את השגרה האישית מ-21.12.2026)

## נוסח ההוראה (להעתיק כמו שהוא)
```
Daily post – PREPARE, profile "guy" (Guy's personal routine – his own channels only, never Carmel's). Nobody watches this run; do not ask questions.
1. Clone the public repo with Bash (do not call add_repo): git clone --depth 1 --branch engine https://github.com/GuyDoronBI/carmel-daily-post /home/claude/daily-post-engine (timeout at least 5 minutes). If it cannot be cloned after a retry: PushNotification in Hebrew + email to guy@guydoron.com (Gmail send_message, fallback Microsoft 365 outlook_send_mail), subject "תקלה בסוכן – הכנת פוסט – <DD.MM.YYYY HH:MM>", body: the error and "מה לעשות?". Then stop.
2. Read procedures/COMMON.md, then follow procedures/PREPARE.md with profile "guy" (content type "personal-mix": profiles/guy/CONTENT.md, including the 30-day plan update in section 2P and the public media copies in section 8a). All settings are in the repo and in the private config files that COMMON.md points to.
3. The final reply is one or two short Hebrew lines.
```
