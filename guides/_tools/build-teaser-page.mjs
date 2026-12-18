// בונה דף עצמאי לצפייה במדריך המקוצר (הטעימה) בדפדפן, לענף gh-pages.
// הכתובת של embed-teaser.html ב-raw מיועדת להטמעה באתר בלבד: בלחיצה רגילה הדפדפן מציג אותה כקוד.
// שימוש: node build-teaser-page.mjs <שם-תיקיית-המדריך> <תיקיית-gh-pages> [--cta-url=<כתובת>]
//   יוצר <תיקיית-gh-pages>/<שם>-teaser/index.html ומעתיק אליו את הקבצים שבשימוש (תמונות, וגם קריינות במדריכים עם קריינות).
//   בדף הצפייה אין טופס, ולכן כפתור "לקבלת המדריך המלא" (כשיש) נפתח בכתובת cta-url
//   (ברירת מחדל: האתר של כרמל הדרכה).
// עובד גם למדריכים מהסוג הישן (build-embed.mjs) וגם למדריכים מסוג אפליקציה (build-embed-app.mjs).
import fs from 'node:fs';
import path from 'node:path';
const [name, out] = process.argv.slice(2).filter(a => !a.startsWith('--'));
const ctaUrl = (process.argv.find(a => a.startsWith('--cta-url=')) || '--cta-url=https://ctraining.co.il/').slice(10);
if (!name || !out) { console.error('usage: node build-teaser-page.mjs <guide-folder> <gh-pages-dir> [--cta-url=URL]'); process.exit(1); }
const src = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..', name);
const base = `https://raw.githubusercontent.com/GuyDoronBI/carmel-daily-post/main/guides/${name}/`;
let html = fs.readFileSync(path.join(src, 'embed-teaser.html'), 'utf8');
const dest = path.join(out, `${name}-teaser`);
fs.rmSync(dest, { recursive: true, force: true });
const files = new Set([...html.matchAll(/https:\/\/raw\.githubusercontent\.com\/[^"')\s]+/g)].map(m => m[0]));
let copied = 0, bytes = 0;
for (const u of files) {
  if (!u.startsWith(base)) throw new Error('unexpected address: ' + u);
  const rel = u.slice(base.length).split(/[?#]/)[0];
  const from = path.join(src, rel);
  if (!rel || rel.endsWith('/') || (fs.existsSync(from) && fs.statSync(from).isDirectory())) continue;
  fs.mkdirSync(path.dirname(path.join(dest, rel)), { recursive: true });
  fs.copyFileSync(from, path.join(dest, rel));
  copied++; bytes += fs.statSync(from).size;
}
html = html.replaceAll(base, '');
// כפתור לטופס: בדף הצפייה אין טופס, ולכן הכפתור פותח את האתר
html = html.replace(/<a class="cg-cta" href="#[^"]*"/g, `<a class="cg-cta" href="${ctaUrl}" target="_blank" rel="noopener"`);
const title = (html.match(/<h1[^>]*>([\s\S]*?)<\/h1>/) || [, name])[1].replace(/<[^>]+>/g, '').trim();
// רקע הדף בצבע הרקע של המדריך (מדריך מסוג אפליקציה: --soft)
const bg = (/class="cg-root cg-app"/.test(html) && (html.match(/--soft:\s*(#[0-9a-fA-F]{3,8})/) || [])[1]) || '#F2F4F8';
fs.mkdirSync(dest, { recursive: true });
fs.writeFileSync(path.join(dest, 'index.html'), `<!DOCTYPE html>
<html lang="he" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>${title}</title>
<style>html{background:${bg}}body{margin:0}</style>
</head>
<body>
${html}
</body>
</html>
`);
console.log(dest, copied, 'files,', (bytes / 1048576).toFixed(1), 'MB;', title);
