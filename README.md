# carmel-daily-post

מנועים קבועים לפוסט השיווקי היומי של כרמל הדרכה: גרפיקה לפוסט וסרטון קצר (דקה עד דקה וחצי) על חידוש של מייקרוסופט.

## מבנה
- `engine/` – מנוע הסרטון: `video_engine.py` (סרטון ריבועי 1080 וסרטון אנכי 1080x1920, קריינות, כתוביות מסונכרנות, סמן עכבר וזרקור בהדגמה, תמונת שער ליוטיוב), `music.py` (מוזיקה מקורית שמשתנה כל יום ומתאימה את עצמה לשלבי הסרטון), `narration.py` (בדיקת הקריינות מול התמלול וכתוביות), `apps.py` + `_base.py` (מסכי תוכנה משוחזרים), מיתוג (`brand.json` – כולל צבעים, סמל וקורס לכל תוכנה, `logo.svg`, `character.png` – הדמות המאוירת) וגופן Heebo.
- `post/` – מנוע הגרפיקה לפוסט: `render.py` (4:5, 1080x1350, עם צילום מסך מהסרטון; קרוסלה לימי חבילות עדכונים) + `logo.png`.
- `STYLE.md` – סגנון כרמל: הטקסט, הגרפיקה, הסרטונים ויוטיוב.
- `DAILY.md` – ההכנה היומית ב-04:00, דף האישור (ארטיפקט בתיקייה "אישור פוסטים") והאישור בשיחה של גיא.
- `post/preview.html` – התבנית של דף האישור.
- `PUBLISH.md` – הפרסום (אחרי אישור, או ב-10:00 בלי אישור).
- `CARMEL_CHANNELS.md` – שיוך הנושאים לקטגוריות באתר כרמל ולרשימות ההשמעה ביוטיוב של כרמל.
- `NARRATION.md` – הקול, ההגדרות, כללי ההגייה ומילון ההגייה הקבוע.
- `examples/` – דוגמה שנבדקה (Accounting skills, 23.11.2026): `states_day.py`, `spec.json`, `data.json`.

## שימוש יומי
1. מעתיקים את `examples/` לתיקיית עבודה ומשנים: `states_day.py` (המסכים), `spec.json` (תסריט), `data.json` (גרפיקה).
2. `python3 states_day.py`
3. קריינות לפי `NARRATION.md` → `voice/*.mp3`, `voice/*.stt.json`, `voice/lines.json`, ואז `python3 <repo>/engine/narration.py spec.json`
4. `python3 <repo>/engine/video_engine.py spec.json` → `video.mp4` (ריבועי), `video_vertical.mp4` (אנכי), `thumb.png` (שער ליוטיוב). בדיקה מהירה: `--still 50` (שומר גם still_v_ אנכי)
5. `python3 <repo>/post/render.py data.json post.png`

דרישות: python3 עם numpy, scipy, Pillow ו-qrcode (`pip install --break-system-packages qrcode`), google-chrome, ffmpeg.
