# מדריכים להטמעה באתר כרמל הדרכה

כל מדריך נמצא בתיקייה משלו:

- `index.html` – המדריך המלא, עותק של הארטיפקט ב-claude.ai (לצפייה במדריך משתמשים בקישור לארטיפקט).
- `embed.html` – גרסת הטמעה שהאתר של כרמל הדרכה מושך ומשלב בתוך דף. נוצרת אוטומטית, לא לערוך ידנית.
- `fig/` – התמונות של המדריך.

הכתובת הקבועה של כל מדריך (שרת הקבצים של גיטהאב, בלי צורך בהפעלת GitHub Pages):
`https://raw.githubusercontent.com/GuyDoronBI/carmel-daily-post/main/guides/<שם-התיקייה>/embed.html`

## עדכון מדריך

1. מעתיקים את כל קובצי הארטיפקט לתיקיית המדריך (index.html ו-fig/).
2. מריצים: `cd guides/_tools && npm i && node build-embed.mjs <שם-התיקייה>`
3. עושים commit ו-push לענף main. שרת הקבצים של גיטהאב מתעדכן תוך כ-5 דקות, והאתר של כרמל מושך את הגרסה החדשה לפי זמן השמירה שהוגדר אצלו (15 דקות).

## מדריכים

| תיקייה | מדריך | ארטיפקט |
|---|---|---|
| power-query-copilot | Power Query בעזרת Copilot | https://claude.ai/artifact/49w8B6fyxYab2Sfs4S8Nkn |
