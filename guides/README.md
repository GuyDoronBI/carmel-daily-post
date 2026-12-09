# מדריכים להטמעה באתר כרמל הדרכה

כל מדריך נמצא בתיקייה משלו:

- `index.html` – המדריך המלא, עותק של הארטיפקט ב-claude.ai (לצפייה במדריך משתמשים בקישור לארטיפקט).
- `embed.html` – גרסת הטמעה שהאתר של כרמל הדרכה מושך ומשלב בתוך דף. נוצרת אוטומטית, לא לערוך ידנית.
- `embed-teaser.html` – גרסת טיזר (כשיש): דף הבית ופרקים 1 עד N מלאים, ובשאר הפרקים רק הכותרת וכפתור לטופס השארת פרטים באתר (אלמנט עם ID ‏guide-form). נבנית עם `--teaser=N` (כפתור לטופס: `--button=1`).
- `fig/` – התמונות של המדריך.

הכתובת הקבועה של כל מדריך (שרת הקבצים של גיטהאב, בלי צורך בהפעלת GitHub Pages):
`https://raw.githubusercontent.com/GuyDoronBI/carmel-daily-post/main/guides/<שם-התיקייה>/embed.html`

## הטמעה באתר

בווידג'ט HTML של אלמנטור מדביקים את `_tools/elementor-snippet.html`, ומחליפים את הכתובת ב-data-src (embed.html למדריך מלא, embed-teaser.html לטיזר). הקוד מושך את המדריך בדפדפן של הגולש ומציג אותו בתוך הדף.

## עדכון מדריך

1. מעתיקים את כל קובצי הארטיפקט לתיקיית המדריך (index.html ו-fig/).
2. מריצים: `cd guides/_tools && npm i && node build-embed.mjs <שם-התיקייה>`, ולמדריך עם טיזר גם `node build-embed.mjs <שם-התיקייה> --teaser=N`
3. עושים commit ו-push לענף main. שרת הקבצים של גיטהאב מתעדכן תוך כ-5 דקות, והאתר של כרמל מושך את הגרסה החדשה לפי זמן השמירה שהוגדר אצלו (15 דקות).

## מדריכים

| תיקייה | מדריך | ארטיפקט | טיזר |
|---|---|---|---|
| power-query-copilot | Power Query בעזרת Copilot | https://claude.ai/artifact/49w8B6fyxYab2Sfs4S8Nkn | --teaser=3 (גם embed.html מלא) |
| m365-copilot-map | מדריך Microsoft 365 Copilot – מפת היכולות | https://claude.ai/artifact/JhB7Wgtb5E2UjME7prSgJK | --teaser=3 (טיזר בלבד; בתיקייה רק התמונות של דף הבית ופרקים 1–3) |
| excel-data-model | מודל נתונים בסיסי באקסל – מדריך למתחילים | https://claude.ai/artifact/VVQfWNYQqkNwM42LU9S1r7 | --teaser=3 (טיזר בלבד; בתיקייה רק התמונות של דף הבית ופרקים 0–3) |
