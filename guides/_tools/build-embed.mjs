// בונה גרסת הטמעה (embed.html) למדריך, לשילוב בתוך דף באתר כרמל הדרכה.
// שימוש: node build-embed.mjs <שם-תיקיית-המדריך>
// מה הסקריפט עושה:
// 1. תוחם את כל העיצוב (CSS) של המדריך בתוך .cg-root, כדי שלא ישפיע על האתר.
// 2. מקבע את המדריך למצב בהיר (האתר בהיר).
// 3. הופך נתיבים יחסיים (תמונות, קישורים) לכתובות מלאות בשרת הקבצים של גיטהאב (raw).
// 4. מחליף גלילה לראש החלון בגלילה לראש המדריך.
// גרסת טיזר: node build-embed.mjs <שם> --teaser=3 [--button=1 --cta=guide-form]
//   יוצר embed-teaser.html שבו רק דף הבית ופרקים 1 עד N מלאים. בשאר הפרקים נשארת
//   רק הכותרת, ובמקום התוכן מופיעה ההודעה LOCK_TEXT. התוכן הנעול לא נכלל בקובץ בכלל.
//   עם --button=1 מתווסף כפתור שגולל לאלמנט באתר שה-ID שלו הוא ערך cta (ברירת מחדל: guide-form).
import fs from 'node:fs';
import path from 'node:path';
import postcss from 'postcss';
import prefixer from 'postcss-prefix-selector';
import { parse } from 'node-html-parser';

const name = process.argv[2];
const arg = k => (process.argv.find(a => a.startsWith(`--${k}=`)) || '').split('=')[1];
const TEASER = arg('teaser') ? Number(arg('teaser')) : 0;
const CTA = arg('cta') || 'guide-form';
const BUTTON = arg('button') === '1';
// הנוסח שביקש עודד (כרמל הדרכה), 09.12.2026
const LOCK_TEXT = 'לצפייה במדריך המלא ללא עלות, השאירו פרטים בטופס';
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
      if (/^body[.:#\[ ]/.test(sel)) return sel.replace(/^body/, prefix);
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
// בהטמעה באתר כרמל (לבקשת עודד, 09.12.2026): בלי הלוגו בכותרת העליונה ובלי הכותרת התחתונה.
// הארטיפקט המקורי לא משתנה.
for (const img of body.querySelectorAll('header.top img.logo, header img.logo')) {
  const a = img.closest('a'); (a || img).remove();
}
for (const f of body.querySelectorAll('footer.foot')) f.remove();
if (TEASER) {
  for (const t of body.querySelectorAll('header .brand, header .top-t, .hero h1')) {
    t.set_content('טעימה מהמדריך: ' + t.innerHTML);
  }
  const num = id => Number((id || '').replace(/^ch/, ''));
  for (const art of body.querySelectorAll('article.ch, section.ch, section.page')) {
    if (!/^ch\d+$/.test(art.id) || num(art.id) <= TEASER) continue;
    const head = art.querySelector('header.chh, .ch-head, .banner');
    art.set_content((head ? head.toString() : '') +
      `<div class="cg-lock"><p>${LOCK_TEXT}</p>` +
      (BUTTON ? `<a class="cg-cta" href="#${CTA}" data-target="${CTA}">לקבלת המדריך המלא</a>` : '') + `</div>`);
  }
  for (const a of body.querySelectorAll('a[href^="#ch"]')) {
    if (num(a.getAttribute('href').slice(1)) > TEASER) a.classList.add('cg-locked');
  }
}
for (const el of body.querySelectorAll('[src],[href]')) {
  for (const a of ['src', 'href']) { const v = el.getAttribute(a); if (v != null) el.setAttribute(a, abs(v)); }
}
let html = body.innerHTML.replace(/window\.scrollTo\(0,\s*0\)/g, 'cgScroll()')
  .replace(/document\.body\.classList/g, "document.querySelector('.cg-root').classList")
  .replace(/history\.scrollRestoration\s*=\s*'manual';?/g, '');

const out = `<!-- גרסת הטמעה. נוצר אוטומטית מתוך index.html. לא לערוך ידנית. -->
${fonts}
<style>
${scoped}
${ROOT}{all:initial;display:block;direction:rtl;text-align:right;background:var(--bg);color:var(--ink);font:17px/1.65 Assistant,Arial,sans-serif;overflow-x:clip}
${ROOT}.${'cg-root'} :where(*){all:revert}
${P} *{box-sizing:border-box;min-width:0}
${P} [hidden]{display:none!important}
${/#toc\{position:fixed/.test(css) ? `@media(min-width:901px){${P} .wrap{display:grid;grid-template-columns:270px minmax(0,1fr);align-items:start}${P} .wrap>header,${P} .wrap>footer,${P} .wrap>.lb,${P} .wrap>#lb{grid-column:1/-1}${P} #toc{position:sticky;top:75px;bottom:auto;right:auto;max-height:calc(100vh - 75px)}${P} main{margin-right:0}}` : ''}
${TEASER ? `${P} .cg-lock{max-width:1100px;margin:24px 0;padding:28px;border-radius:14px;background:#F2F4F8;border-inline-start:6px solid #86BF3F}
${P} .cg-lock b{display:block;font-size:22px;color:#2B2C76;margin-bottom:8px}
${P} .cg-lock p{margin:0;font-size:22px;font-weight:700;color:#2B2C76}
${P} .cg-lock .cg-cta{margin-top:18px}
${P} .cg-cta{display:inline-flex;align-items:center;min-height:48px;padding:0 28px;background:#2B2C76;color:#fff;font-weight:700;text-decoration:none;border-radius:999px}
${P} a.cg-locked::after{content:"";display:inline-block;width:.8em;height:.8em;margin-inline-start:8px;vertical-align:-.05em;background:currentColor;opacity:.55;-webkit-mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M6 10V7a6 6 0 0 1 12 0v3h1a1 1 0 0 1 1 1v10a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V11a1 1 0 0 1 1-1zm2 0h8V7a4 4 0 0 0-8 0z'/%3E%3C/svg%3E") center/contain no-repeat;mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M6 10V7a6 6 0 0 1 12 0v3h1a1 1 0 0 1 1 1v10a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V11a1 1 0 0 1 1-1zm2 0h8V7a4 4 0 0 0-8 0z'/%3E%3C/svg%3E") center/contain no-repeat}` : ''}
</style>
<script>var cgFirst=true;function cgScroll(){if(cgFirst){cgFirst=false;return}var r=document.querySelector('${ROOT}');if(r)r.scrollIntoView({block:'start'})}${TEASER && BUTTON ? `
document.addEventListener('click',function(e){var a=e.target.closest&&e.target.closest('a.cg-cta');if(!a)return;e.preventDefault();var t=document.getElementById(a.dataset.target)||document.querySelector('.elementor-form, form');if(t)t.scrollIntoView({behavior:'smooth',block:'start'})});` : ''}</script>
<div class="cg-root" dir="rtl" lang="he">
${html}
</div>
`;
const file = TEASER ? 'embed-teaser.html' : 'embed.html';
fs.writeFileSync(path.join(dir, file), out);
console.log(file, 'written:', out.length, 'bytes');
