// בונה דף עצמאי לצפייה במדריך המקוצר (הטעימה) בדפדפן, לענף gh-pages.
// הכתובת של embed-teaser.html ב-raw מיועדת להטמעה באתר בלבד: בלחיצה רגילה הדפדפן מציג אותה כקוד.
// שימוש: node build-teaser-page.mjs <שם-תיקיית-המדריך> <תיקיית-gh-pages>
//   יוצר <תיקיית-gh-pages>/<שם>-teaser/index.html ומעתיק אליו את התמונות שבשימוש.
import fs from 'node:fs';
import path from 'node:path';
const [name, out] = process.argv.slice(2);
if (!name || !out) { console.error('usage: node build-teaser-page.mjs <guide-folder> <gh-pages-dir>'); process.exit(1); }
const src = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..', name);
const base = `https://raw.githubusercontent.com/GuyDoronBI/carmel-daily-post/main/guides/${name}/`;
let html = fs.readFileSync(path.join(src, 'embed-teaser.html'), 'utf8');
const dest = path.join(out, `${name}-teaser`);
fs.rmSync(dest, { recursive: true, force: true });
const files = new Set([...html.matchAll(/https:\/\/raw\.githubusercontent\.com\/[^"')\s]+/g)].map(m => m[0]));
for (const u of files) {
  if (!u.startsWith(base)) throw new Error('unexpected address: ' + u);
  const rel = u.slice(base.length);
  fs.mkdirSync(path.dirname(path.join(dest, rel)), { recursive: true });
  fs.copyFileSync(path.join(src, rel), path.join(dest, rel));
}
html = html.replaceAll(base, '');
const title = (html.match(/<h1[^>]*>([\s\S]*?)<\/h1>/) || [, name])[1].replace(/<[^>]+>/g, '').trim();
fs.mkdirSync(dest, { recursive: true });
fs.writeFileSync(path.join(dest, 'index.html'), `<!DOCTYPE html>
<html lang="he" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>${title}</title>
<style>html{background:#F2F4F8}body{margin:0}</style>
</head>
<body>
${html}
</body>
</html>
`);
console.log(dest, files.size, 'files;', title);
