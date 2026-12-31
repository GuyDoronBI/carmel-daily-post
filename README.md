# המנוע של שגרות הפוסט היומי (ענף engine)

המערכת החדשה נמצאת בענף `engine` של המאגר. הענף הראשי (`main`) נשאר בדיוק כמו שהיה, בשביל המשימות הישנות הכבויות.

מנוע אחד שמייצר כל יום פוסט, סרטון וגרפיקה, ומפרסם אותם. כל שגרה מוגדרת בפרופיל משלה: `profiles/carmel` (כרמל הדרכה; תכנון של 30 יום קדימה בארטיפקט שמשותף עם צפנת ואייל – tools/plan.py → tools/plan_carmel.py, PREPARE.md 2C) ו-`profiles/guy` (השגרה האישית של גיא, מ-21.12.2026: ערוץ היוטיוב, הפייסבוק והלינקדאין של גיא, תכנון של 30 יום קדימה – tools/plan.py).

## ארבע שכבות
1. **המנוע (משותף)** – `engine/` (סרטון ריבועי ואנכי, מוזיקה, קריינות וכתוביות, מסכים משוחזרים), `post/` (גרפיקה 4:5 ותבנית דף התצוגה), `tools/social_video.sh` (הסרטון המכווץ לרשתות), `tools/social_vertical.sh` (הסרטון האנכי המכווץ לפייסבוק של גיא – Reel), `tools/social_texts.py` (נוסח הפייסבוק ונוסח הלינקדאין של השגרה האישית, עם הקישור ליוטיוב), `tools/carmel_texts.py` (בדיקת הפוסט של כרמל ובניית נוסח הלינקדאין והכותרת והתיאור ליוטיוב, מימין לשמאל), `tools/wait_until.sh` (המתנה לשעת הפרסום), `tools/mute_tab.js` (השתקת הלשונית במחשב של גיא בזמן הפרסום ברשתות; הסרטון שמתפרסם נשאר עם הקול).
2. **הנהלים (משותפים)** – `procedures/`: ‏COMMON (כללים לכל ריצה), ‏PREPARE (הכנה), ‏PUBLISH_YOUTUBE, ‏PUBLISH_SOCIAL (פייסבוק ולינקדאין דרך כרום), ‏NARRATION (קריינות ומילון הגייה).
3. **הפרופילים** – `profiles/<id>/`: ‏profile.json (תוכן, שעות, יעדי פרסום, מצב ניסיון או פעיל), ‏STYLE.md, ‏brand/ (לוגו, צבעים, דמות), ‏CHANNELS.md. תבנית לשגרה חדשה: `profiles/_template/`.
4. **המשימות המתוזמנות** – `tasks/`: הנוסח המלא של כל משימה, לשחזור.

## מה לא נמצא כאן
פרטים אישיים ומזהים (מיילים, מזהי חיבורים ב-Zapier, מזהי דפים, קובץ מצב) נמצאים בקובץ פרטי ב-Google Drive של guydoron3@gmail.com: ‏`daily-post-private.json`. המאגר ציבורי.

## הרצה ידנית של המנוע
1. תיקיית עבודה בתוך המאגר: `work/day` (מתעלמים ממנה ב-git). מעתיקים אליה את `examples/`.
2. `export BRAND_DIR=<repo>/profiles/<id>/brand`
3. `python3 states_day.py` → `python3 <repo>/engine/narration.py spec.json` → `python3 <repo>/engine/video_engine.py spec.json` → `python3 <repo>/post/render.py data.json post.png` → `bash <repo>/tools/social_video.sh post.png video.mp4 social.mp4`

דרישות: python3 עם numpy, scipy, Pillow ו-qrcode, google-chrome, ffmpeg.

## מקור
נבנה ב-11.12.2026 מהענף main של אותו מאגר (שנשאר כמו שהוא). המנוע זהה, חוץ מקריאת המיתוג מתיקיית הפרופיל (נבדק: הפלט זהה פיקסל לפיקסל).
