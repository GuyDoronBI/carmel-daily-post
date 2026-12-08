// בונה גרסת הטמעה (embed.html) למדריך, לשילוב בתוך דף באתר כרמל הדרכה.
// שימוש: node build-embed.mjs <שם-תיקיית-המדריך>
// מה הסקריפט עושה:
// 1. תוחם את כל העיצוב (CSS) של המדריך בתוך .cg-root, כדי שלא ישפיע על האתר.
// 2. מקבע את המדריך למצב בהיר (האתר בהיר).
// 3. הופך נתיבים יחסיים (תמונות, קישורים) לכתובות מלאות בשרת הקבצים של גיטהאב (raw).
// 4. מחליף גלילה לראש החלון בגלילה לראש המדריך.
import fs from 'node:fs';
import path from 'node:path';
import postcss from 'postcss';
import prefixer from 'postcss-prefix-selector';
import { parse } from 'node-html-parser';

const name = process.argv[2];
if (!name) { console.error('usage: node build-embed.mjs <guide-folder>'); process.exit(1); }
const BASE = `https://raw.githubusercontent.com/GuyDoronBI/carmel-daily-post/main/guides/${name}/`;
const dir = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..', name);
const doc = parse(fs.readFileSync(path.join(dir, 'index.html'), 'utf8'), { comment: false });

const ROOT = '.cg-root';
// תחילית משולשת כדי שכללי המדריך יגברו על כללי האתר (כולל ערכת אלמנטור)
const P = '.cg-root.cg-root.cg-root';
const abs = u => (!u || /^([a-z]+:|#|\/\/)/i.test(u)) ? u : new URL(u, BASE).href;

// 1. איסוף כל העיצוב
let css = '';
for (const s of doc.querySelectorAll('style')) { css += s.innerHTML + '\n'; s.remove(); }
css = css.replace(/color-scheme:\s*light dark/g, 'color-scheme:light');
// מוחק כללים של מצב כהה/בהיר לפי data-theme ושל html
const dropped = postcss.parse(css);
dropped.walkRules(r => { if (/:root\[data-theme|^html\b/.test(r.selector)) r.remove(); });
const scoped = postcss([
  prefixer({
    prefix: P,
    transform(prefix, sel, prefixed) {
      if (sel.startsWith(':root') || sel === 'body') return prefix;
      if (sel.startsWith('*')) return `${prefix} ${sel}`;
      if (sel.startsWith('.wrap')) return `${prefix} ${sel}`;
      return prefixed;
    }
  })
]).process(dropped.toString(), { from: undefined }).css;

// 2. גופנים
const fonts = doc.querySelectorAll('head link[rel=stylesheet]').map(l => l.toString()).join('\n');

// 3. תוכן הגוף עם נתיבים מלאים
const body = doc.querySelector('body');
for (const el of body.querySelectorAll('[src],[href]')) {
  for (const a of ['src', 'href']) { const v = el.getAttribute(a); if (v != null) el.setAttribute(a, abs(v)); }
}
let html = body.innerHTML.replace(/window\.scrollTo\(0,\s*0\)/g, 'cgScroll()');

const out = `<!-- גרסת הטמעה. נוצר אוטומטית מתוך index.html. לא לערוך ידנית. -->
${fonts}
<style>
${scoped}
${ROOT}{all:initial;display:block;direction:rtl;text-align:right;background:var(--bg);color:var(--ink);font:17px/1.65 Assistant,Arial,sans-serif;overflow-x:clip}
${ROOT}.${'cg-root'} :where(*){all:revert}
${P} *{box-sizing:border-box;min-width:0}
${P} [hidden]{display:none!important}
</style>
<script>var cgFirst=true;function cgScroll(){if(cgFirst){cgFirst=false;return}var r=document.querySelector('${ROOT}');if(r)r.scrollIntoView({block:'start'})}</script>
<div class="cg-root" dir="rtl" lang="he">
${html}
</div>
`;
fs.writeFileSync(path.join(dir, 'embed.html'), out);
console.log('embed.html written:', out.length, 'bytes');
