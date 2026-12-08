# מדריכים להטמעה באתר כרמל הדרכה

כל מדריך נמצא בתיקייה משלו:

- `index.html` – המדריך המלא, עותק של הארטיפקט ב-claude.ai, לצפייה ישירה בדפדפן.
- `embed.html` – גרסת הטמעה שהאתר של כרמל הדרכה מושך ומשלב בתוך דף. נוצרת אוטומטית, לא לערוך ידנית.
- `fig/` – התמונות של המדריך.

הכתובת הקבועה של כל מדריך:
`https://guydoronbi.github.io/carmel-daily-post/guides/<שם-התיקייה>/embed.html`

## עדכון מדריך

1. מעתיקים את כל קובצי הארטיפקט לתיקיית המדריך (index.html ו-fig/).
2. מריצים: `cd guides/_tools && npm i && node build-embed.mjs <שם-התיקייה>`
3. עושים commit ו-push לענף main. GitHub Pages מתעדכן תוך כדקה, והאתר של כרמל מושך את הגרסה החדשה לפי זמן השמירה שהוגדר אצלו.

## מדריכים

| תיקייה | מדריך | ארטיפקט |
|---|---|---|
| power-query-copilot | Power Query בעזרת Copilot | https://claude.ai/artifact/49w8B6fyxYab2Sfs4S8Nkn |
