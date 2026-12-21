// בונה גרסת הטמעה למדריך מסוג "אפליקציה" (כמו m365-copilot-map): עמודים בניתוב #, נגן משימות, תמונות וקריינות.
// מדריכים מהסוג הישן (פרקים) ממשיכים לעבור דרך build-embed.mjs.
//
// שימוש:
//   node build-embed-app.mjs <שם-תיקיית-המדריך>                        -> embed.html (מלא)
//   node build-embed-app.mjs <שם-תיקיית-המדריך> --teaser=3 --button=1  -> embed-teaser.html (טעימה)
// אפשרויות נוספות:
//   --cta=<id>     ה-ID של הטופס באתר שאליו גולל הכפתור (ברירת מחדל: guide-form)
//   --base=<url>   כתובת הבסיס של הקבצים (ברירת מחדל: raw של הענף main). לבדיקות מקומיות בלבד.
//   --out=<dir>    תיקיית הפלט (ברירת מחדל: תיקיית המדריך). לבדיקות מקומיות בלבד.
//
// מה הסקריפט עושה:
// 1. אוסף את ה-CSS (תגיות style או style.css) ותוחם אותו בתוך .cg-root.cg-app, כולל html/body/:root.
//    שמות האנימציות (keyframes) מקבלים תחילית cg- כדי לא להתנגש באנימציות של אלמנטור.
// 2. אוסף את ה-JS (תגית script או app.js) לסקריפט פנימי אחד, כי הווידג'ט באתר לא טוען script src.
//    הסקריפט פועל בתוך עטיפת המדריך: חיפושים ב-document מוגבלים למדריך, גלילה לראש המדריך
//    מתחת לכותרת הדביקה של האתר, וחישוב גודל ההדגמה לפי הגובה הפנוי בפועל.
//    חלונות צפים (תמונה מוגדלת, הסבר, תפריט צד) עוברים לעטיפה נפרדת בסוף ה-body,
//    כדי שעמודות של אלמנטור (transform / z-index) לא יחתכו אותם.
// 3. הופך כל נתיב יחסי (src, href, srcset, data-*, url() ב-CSS ומחרוזות ב-JS) לכתובת מלאה ב-raw.
// 4. מסיר את הלוגו של כרמל ואת הכותרת התחתונה (האתר הוא של כרמל). הארטיפקט לא משתנה.
// 5. טעימה (--teaser=N): דף הבית ומודולים 1 עד N (לפי המספור של המדריך) מלאים עם כל המשימות.
//    בשאר המודולים נשארים הכותרת ומשפט המטרה, ובמקום התוכן הודעה וכפתור לטופס.
//    המשימות של מודולים נעולים לא נכללות בקובץ בכלל, והקישורים אליהן מפנים לעמוד המודול הנעול, עם סמל מנעול.
//
// הגדרת המרווח מלמעלה בווידג'ט (לא חובה): data-top="80" על ה-div של הווידג'ט.
//   בלי הגדרה (או data-top="auto") המדריך מזהה לבד כותרת דביקה או קבועה של האתר בראש החלון.
import fs from 'node:fs';
import path from 'node:path';
import postcss from 'postcss';
import { parse } from 'node-html-parser';

const name = process.argv[2];
const arg = k => { const a = process.argv.find(x => x.startsWith(`--${k}=`)); return a ? a.slice(k.length + 3) : undefined; };
if (!name || name.startsWith('--')) { console.error('usage: node build-embed-app.mjs <guide-folder> [--teaser=N --button=1 --cta=guide-form --base=URL --out=DIR]'); process.exit(1); }
const TEASER = arg('teaser') ? Number(arg('teaser')) : 0;
const BUTTON = arg('button') === '1';
const CTA = arg('cta') || 'guide-form';
// הנוסח שביקש עודד (כרמל הדרכה), 09.12.2026
const LOCK_TEXT = 'לצפייה במדריך המלא ללא עלות, השאירו פרטים בטופס';
const CTA_TEXT = 'לקבלת המדריך המלא';
const TEASER_PREFIX = 'טעימה מהמדריך: ';
let BASE = arg('base') || `https://raw.githubusercontent.com/GuyDoronBI/carmel-daily-post/main/guides/${name}/`;
if (!BASE.endsWith('/')) BASE += '/';

const dir = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..', name);
const outDir = arg('out') ? path.resolve(arg('out')) : dir;
const src = fs.readFileSync(path.join(dir, 'index.html'), 'utf8');
const doc = parse(src, { comment: false });
const fail = msg => { console.error('ERROR: ' + msg); process.exit(1); };
const warn = msg => console.warn('warning: ' + msg);

// ---------- כתובות ----------
const isRel = u => !!u && !/^([a-z][a-z0-9+.-]*:|#|\/\/|\/)/i.test(u.trim());
const ASSET_EXT = /\.(jpe?g|png|gif|webp|avif|svg|ico|mp3|m4a|ogg|wav|mp4|webm|vtt|pdf|woff2?|ttf|otf|css|js|json)$/i;
const missing = new Set();
// relative path -> absolute raw address; only for files (or folders) that exist inside the guide folder
function absAsset(u, fromDir = dir) {
  if (!isRel(u)) return null;
  const v = u.trim();
  if (/[\s<>"']/.test(v) || v.length > 400) return null;
  const clean = v.split(/[?#]/)[0];
  if (!clean) return null;
  let dec; try { dec = decodeURI(clean); } catch { return null; }
  const file = path.resolve(fromDir, dec);
  if (!(file + path.sep).startsWith(dir + path.sep) && file !== dir) return null;
  if (!fs.existsSync(file)) { if (ASSET_EXT.test(clean)) missing.add(v); return null; }
  let rel = path.relative(dir, file).split(path.sep).join('/');
  if (fs.statSync(file).isDirectory()) rel += '/';
  return BASE + rel + v.slice(clean.length);
}
const cssUrls = (css, fromDir) => css.replace(/url\(\s*(['"]?)([^'")]+)\1\s*\)/g, (m, q, u) => {
  const a = absAsset(u, fromDir); return a ? `url(${q || '"'}${a}${q || '"'})` : m;
});

// ---------- איסוף CSS ו-JS ----------
const cssParts = [];
const fonts = [];
for (const el of doc.querySelectorAll('style, link')) {
  if (el.tagName === 'STYLE') { cssParts.push(cssUrls(el.rawText, dir)); el.remove(); continue; }
  const rel = (el.getAttribute('rel') || '').toLowerCase().split(/\s+/);
  const href = el.getAttribute('href');
  if (!rel.includes('stylesheet') && !rel.includes('preconnect')) { el.remove(); continue; }
  if (rel.includes('stylesheet') && isRel(href)) {
    const f = path.join(dir, href.split(/[?#]/)[0]);
    if (!fs.existsSync(f)) fail('stylesheet not found: ' + href);
    cssParts.push(cssUrls(fs.readFileSync(f, 'utf8'), path.dirname(f)));
  } else fonts.push(el.toString());
  el.remove();
}
const jsParts = [];
for (const el of doc.querySelectorAll('script')) {
  const s = el.getAttribute('src');
  if (s) {
    if (!isRel(s)) fail('external script is not supported by the site widget: ' + s);
    const f = path.join(dir, s.split(/[?#]/)[0]);
    if (!fs.existsSync(f)) fail('script not found: ' + s);
    jsParts.push(fs.readFileSync(f, 'utf8'));
  } else if (!/json|template/i.test(el.getAttribute('type') || '')) jsParts.push(el.rawText);
  el.remove();
}
if (!cssParts.length) fail('no CSS found');
if (!jsParts.length) fail('no script found');

// ---------- גוף המדריך ----------
const body = doc.querySelector('body');
if (!body) fail('no <body>');
const wrapEl = body.querySelector('.wrap');
if (!wrapEl) fail('no .wrap element');
// בהטמעה באתר כרמל (לבקשת עודד, 09.12.2026): בלי הלוגו ובלי הכותרת התחתונה. הארטיפקט לא משתנה.
const stats = { logo: 0, footers: 0 };
for (const img of body.querySelectorAll('header img.logo')) {
  const a = img.closest('a'); (a && a.closest('header') ? a : img).remove(); stats.logo++;
}
for (const el of body.querySelectorAll('.hlogo')) { el.remove(); stats.logo++; }
for (const f of body.querySelectorAll('footer.foot')) { f.remove(); stats.footers++; }
if (!stats.logo) warn('no Carmel logo found to remove');

const pageIds = new Set(body.querySelectorAll('section.page').map(s => s.id));
const lockedMods = new Set(), lockedTasks = new Map(); // task id -> module id
if (TEASER) {
  for (const t of body.querySelectorAll('header .top-t, .hero h1')) t.set_content(TEASER_PREFIX + t.innerHTML);
  const mods = body.querySelectorAll('section.page.mod');
  if (!mods.length) fail('teaser: no module pages (section.page.mod)');
  for (const m of mods) {
    const n = parseInt((m.querySelector('.mnum') || {}).text, 10);
    if (!Number.isFinite(n)) fail('teaser: module without a number (.mnum): ' + m.id);
    if (n > TEASER) lockedMods.add(m.id);
  }
  for (const t of body.querySelectorAll('section.page.tpage')) {
    const mod = t.getAttribute('data-mod');
    if (lockedMods.has(mod)) { lockedTasks.set(t.id, mod); t.remove(); }
  }
  for (const m of mods) {
    if (!lockedMods.has(m.id)) continue;
    const head = m.querySelector('header.mh');
    if (!head) fail('teaser: locked module without header.mh: ' + m.id);
    for (const b of head.querySelectorAll('.prt')) b.remove();
    m.set_content(head.toString() + `<div class="cg-lock"><p>${LOCK_TEXT}</p>` +
      (BUTTON ? `<a class="cg-cta" href="#${CTA}" data-target="${CTA}">${CTA_TEXT}</a>` : '') + `</div>`);
  }
}
for (const id of lockedTasks.keys()) pageIds.delete(id);
let html = body.innerHTML;

// ---------- מעבר על התגיות: קישורים נעולים וכתובות מלאות ----------
const TAG = /<([a-zA-Z][\w:-]*)((?:\s+[^\s=\/>"']+(?:\s*=\s*(?:"[^"]*"|'[^']*'|[^\s"'=<>`]+))?)*)\s*(\/?)>/g;
const ATTR = /(\s+)([^\s=\/>"']+)(?:(\s*=\s*)("[^"]*"|'[^']*'|[^\s"'=<>`]+))?/g;
const unq = v => (v[0] === '"' || v[0] === "'") ? v.slice(1, -1) : v;
let rewritten = 0;
html = html.replace(TAG, (tag, tname, attrs, slash) => {
  if (!attrs) return tag;
  let hash = null, cls = null;
  const list = [];
  attrs.replace(ATTR, (m, sp, k, eq, v) => { list.push({ sp, k, eq, v }); return m; });
  for (const a of list) {
    if (a.v == null) continue;
    const key = a.k.toLowerCase(); let val = unq(a.v);
    const q = a.v[0] === "'" ? "'" : '"';
    if (key === 'href' && val.startsWith('#')) hash = a;
    if (key === 'class') cls = a;
    let nv = null;
    if (key === 'src' || key === 'href' || key === 'poster' || key.startsWith('data-')) {
      const x = absAsset(val); if (x) nv = x;
    } else if (key === 'srcset') {
      const parts = val.split(',').map(p => { const [u, ...d] = p.trim().split(/\s+/); const x = absAsset(u); return [x || u, ...d].join(' '); });
      const j = parts.join(', '); if (j !== val) nv = j;
    } else if (key === 'style' && /url\(/.test(val)) {
      const x = cssUrls(val.replace(/&quot;/g, '"'), dir).replace(/"/g, '&quot;'); if (x !== val) nv = x;
    }
    if (nv != null) { a.v = q + nv + q; a.eq = a.eq || '='; rewritten++; }
  }
  if (TEASER && tname.toLowerCase() === 'button') {
    const dm = list.find(a => a.k.toLowerCase() === 'data-m' && a.v != null);
    if (dm && lockedMods.has(unq(dm.v))) {
      if (cls) cls.v = `"${unq(cls.v)} cg-locked"`;
      else list.push({ sp: ' ', k: 'class', eq: '=', v: '"cg-locked"' });
    }
  }
  if (TEASER && tname.toLowerCase() === 'a' && hash) {
    const id = unq(hash.v).slice(1);
    let locked = false;
    if (lockedTasks.has(id)) { hash.v = `"#${lockedTasks.get(id)}"`; locked = true; }
    else if (lockedMods.has(id)) locked = true;
    if (locked) {
      if (cls) cls.v = `"${unq(cls.v)} cg-locked"`;
      else list.push({ sp: ' ', k: 'class', eq: '=', v: '"cg-locked"' });
    }
  }
  return `<${tname}${list.map(a => a.sp + a.k + (a.v == null ? '' : a.eq + a.v)).join('')}${slash ? '/' : ''}>`;
});
if (missing.size) fail('asset files referenced but missing: ' + [...missing].join(', '));
const leftover = html.match(/\s(?:src|href|poster|srcset|data-[\w-]+)\s*=\s*["']?(?!https?:|#|data:|mailto:|tel:)[\w.-]+\/[^"'\s>]*\.(?:jpe?g|png|gif|webp|svg|mp3|m4a|mp4|webm)/gi);
if (leftover) fail('relative asset paths left: ' + leftover.slice(0, 5).join(' | '));
// אין קישורים פנימיים מתים
const dead = [...html.matchAll(/href="#([^"]*)"/g)].map(m => m[1]).filter(id => id && !pageIds.has(id) && !pageIds.has(id.split('-')[0]) && id !== CTA);
if (dead.length) fail('links to pages that are not in the file: ' + [...new Set(dead)].join(', '));

// ---------- CSS תחום ----------
const P = '.cg-root.cg-app.cg-app';
const root = postcss.parse(cssParts.join('\n'));
const kf = new Set();
root.walkAtRules(/keyframes$/i, r => { kf.add(r.params.trim()); r.params = 'cg-' + r.params.trim(); });
root.walkDecls(/^(-webkit-)?animation(-name)?$/i, d => {
  d.value = d.value.split(',').map(part => part.replace(/[^\s]+/g, t => kf.has(t) ? 'cg-' + t : t)).join(',');
});
function scope(sel) {
  sel = sel.trim();
  if (/^html$/i.test(sel) || /^html[\s>]/i.test(sel) && !/^html[\s>]+body/i.test(sel)) return null;
  sel = sel.replace(/^html[\s>]+(?=body)/i, '');
  if (sel === ':root' || sel === 'body') return P;
  if (/^:root[.:#\[]/.test(sel)) return P + sel.slice(5);
  if (/^body[.:#\[]/.test(sel)) return P + sel.slice(4);
  if (/^body\s*[>~+\s]/.test(sel)) return P + sel.slice(4);
  return `${P} ${sel}`;
}
root.walkRules(r => {
  if (r.parent && r.parent.type === 'atrule' && /keyframes$/i.test(r.parent.name)) return;
  const sels = r.selectors.map(scope).filter(Boolean);
  if (!sels.length) r.remove(); else r.selectors = sels;
});
const guideCss = root.toString();

const LOCK_SVG = `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M6 10V7a6 6 0 0 1 12 0v3h1a1 1 0 0 1 1 1v10a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V11a1 1 0 0 1 1-1zm2 0h8V7a4 4 0 0 0-8 0z'/%3E%3C/svg%3E")`;
const css = `/* הפרדה מהאתר: איפוס, ואז ביטול עיצוב ברירת המחדל של ערכת העיצוב (חוץ מ-SVG) */
${P}{all:initial;-webkit-locale:"he";display:block;position:relative;direction:rtl;text-align:right;--cg-top:0px;--cg-hb:64px}
${P} :where(:not(svg, svg *)){all:revert}
${guideCss}
/* התאמות להטמעה */
${P}{min-width:0;max-width:100%}
/* שכבת הרקע של הארטיפקט קבועה על כל החלון, ובאתר היא צובעת גם את הכותרת ואת שולי העמוד. בהטמעה הרקע נשאר רק בתוך המדריך */
${P}::before{content:none}
${P} .top{top:var(--cg-top)}
${P} .side{top:var(--cg-hb);z-index:99990;max-height:calc(100vh - var(--cg-hb))}
${P} .scrim{top:var(--cg-hb);z-index:99989}
${P} #lb{z-index:100050}
${P} #help{z-index:100060}
${P} section.page{scroll-margin-top:calc(var(--cg-top) + 80px)}
/* כותרת השער: בעמודה צרה של האתר השם באנגלית יורד שורה במקום להיחתך */
${P} .hero h1 bdi{white-space:normal}
${P}.cg-portal{background:none;position:static;height:0;overflow:visible}
@media print{.cg-print-hide{display:none!important}${P}{overflow:visible}}
${TEASER ? `${P} .cg-lock{margin:26px 0;padding:26px 28px;border-radius:18px;background:var(--tint, #f3f4f8);border-right:6px solid var(--lime)}
${P} .cg-lock p{margin:0;font-size:24px;font-weight:700;color:var(--navy);line-height:1.45}
${P} .cg-lock .cg-cta{margin-top:18px}
${P} .cg-cta{display:inline-flex;align-items:center;min-height:52px;padding:0 28px;background:var(--navy);color:#fff;font-weight:800;text-decoration:none;border-radius:999px}
${P} .cg-cta:hover{background:var(--navy2, #1f2060)}
${P} a.cg-locked::after,${P} .chip.cg-locked::after{content:"";flex:0 0 auto;display:inline-block;width:.85em;height:.85em;margin-inline-start:8px;vertical-align:-.05em;background:currentColor;opacity:.7;-webkit-mask:${LOCK_SVG} center/contain no-repeat;mask:${LOCK_SVG} center/contain no-repeat}
${P} .side a.cg-locked::after{margin-inline-start:auto}
${P} .tidx a.cg-locked,${P} .side a.cg-locked{color:var(--mut)}
${P} .mc.cg-locked,${P} .fx.cg-locked,${P} .tcard.cg-locked{position:relative}
${P} .mc.cg-locked::after,${P} .fx.cg-locked::after{position:absolute;top:20px;left:20px;width:22px;height:22px;margin:0;color:var(--ink, #1b1b1b)}
${P} .mc.cg-locked .ico{background:#4f5563!important}
${P} .mc.cg-locked .mc-c{color:var(--ink2, #333)}
${P} .mc.cg-locked>.n{background:#9aa1b0}` : ''}
`;

// ---------- JS ----------
let app = jsParts.join('\n;\n');
const PATCHES = [
  // [what, find, replace, min, max]
  ['document queries scoped to the guide', /document\.querySelectorAll\(/g, 'cgQA(', 1, 999],
  ['', /document\.querySelector\(/g, 'cgQ(', 1, 999],
  ['', /document\.getElementById\(/g, 'cgId(', 0, 999],
  ['body classes -> guide roots', /document\.body\.classList/g, 'cgBody.classList', 1, 99],
  ['scroll to the top -> to the top of the guide', /window\.scrollTo\(\s*0\s*,\s*0\s*\)/g, 'cgScrollTop()', 1, 9],
  ['scroll without the theme smooth scrolling', /window\.scrollBy\(\s*0\s*,\s*/g, 'cgScrollBy(', 0, 9],
  ['stage fit: the host header is part of the used height', /window\.innerHeight\s*-\s*topBar\.offsetHeight/g, 'window.innerHeight - cgTop() - topBar.offsetHeight', 1, 1],
  ['keep the host page title', /document\.title\s*=/g, 'cgTitle =', 0, 9],
  ['route: ignore hashes of the host page', /(function route\(\)\{\s*var h = [^;]+;)/, '$1\n  if(!cgOwns(h) && cgShown()) return;', 1, 1],
  ['arrow keys only while the guide is in view', /if\(!current\) return;/g, 'if(!current || !cgInView()) return;', 1, 1],
  ['copy buttons inside the guide only', /if\(!b\) return;/g, 'if(!b || !cgIn(b)) return;', 0, 1],
  ['mobile too: keep the caption and the stage between the headers and the nav (the host header takes height)', /(function reveal\(p\)\{\s*if\(!p \|\| !p\._init) \|\| window\.innerWidth <= MOBILE\) return;/, '$1) return;', 1, 1],
  ['no arrow keys in host form fields', /if\(tag === "input" \|\| tag === "textarea"\) return;/g, 'if(tag === "input" || tag === "textarea" || tag === "select" || e.target.isContentEditable) return;', 0, 1],
];
for (const [what, re, rep, min, max] of PATCHES) {
  const n = (app.match(new RegExp(re.source, re.flags.includes('g') ? re.flags : re.flags + 'g')) || []).length;
  if (n < min || n > max) fail(`app.js changed: "${what}" expected ${min}..${max} matches of ${re}, found ${n}. Update PATCHES in build-embed-app.mjs.`);
  app = app.replace(re, rep);
}
// מחרוזות של נתיבים יחסיים ב-JS
app = app.replace(/(["'])((?:\.\/)?[\w-]+\/[\w\-./]*)\1/g, (m, q, u) => { const a = absAsset(u); if (a) { rewritten++; return q + a + q; } return m; });
const OK_DOC = /^document\.(addEventListener|createElement|createTextNode|fonts|execCommand|body\.appendChild|documentElement)/;
const OK_WIN = /^window\.(addEventListener|matchMedia|innerWidth|innerHeight|print|__\w+)/;
for (const m of app.matchAll(/\b(document|window)\.[\w.]+/g)) {
  if (!(m[1] === 'document' ? OK_DOC : OK_WIN).test(m[0])) warn('check this use in the embedded app: ' + m[0]);
}

const helpers = `(function(){
"use strict";
var NAME = ${JSON.stringify(name)};
var cs = document.currentScript;
var root = (cs && cs.closest(".cg-app")) || document.querySelector('.cg-app[data-guide="' + NAME + '"]');
if(!root) return;
/* floating layers go to the end of <body>, inside a second .cg-root, so the Elementor columns (transform, z-index) cannot clip them */
[].slice.call(document.querySelectorAll('.cg-portal[data-guide="' + NAME + '"]')).forEach(function(n){ n.remove(); });
var portal = document.createElement("div");
portal.className = "cg-root cg-app cg-portal"; portal.setAttribute("dir", "rtl"); portal.setAttribute("lang", "he"); portal.setAttribute("data-guide", NAME);
["#lb", "#help", ".side", ".scrim"].forEach(function(s){ var e = root.querySelector(s); if(e) portal.appendChild(e); });
document.body.appendChild(portal);
var CGR = [root, portal];
function cgIn(el){ return !!el && (root.contains(el) || portal.contains(el)); }
function cgQA(s){ var o = []; CGR.forEach(function(r){ o.push.apply(o, r.querySelectorAll(s)); }); return o; }
function cgQ(s){ for(var i = 0; i < CGR.length; i++){ var e = CGR[i].querySelector(s); if(e) return e; } return null; }
function cgId(id){ return cgQ("#" + (window.CSS && CSS.escape ? CSS.escape(id) : id)); }
function cls(m){ return function(){ var a = arguments, r = root.classList[m].apply(root.classList, a); if(m === "toggle") portal.classList.toggle(a[0], r); else portal.classList[m].apply(portal.classList, a); return r; }; }
var cgBody = {classList: {add: cls("add"), remove: cls("remove"), toggle: cls("toggle"), contains: function(c){ return root.classList.contains(c); }}};
var cgTitle = "";
/* pages and routing: the guide answers only to its own hashes */
var pageIds = {};
[].slice.call(root.querySelectorAll("section.page")).forEach(function(s){ pageIds[s.id] = 1; });
function cgOwns(h){ return !h || !!pageIds[h] || !!pageIds[String(h).split("-")[0]]; }
function cgShown(){ return !!root.querySelector("section.page.act"); }
function hashNow(){ try{ return decodeURIComponent((location.hash || "").slice(1)); }catch(_){ return ""; } }
var cgDeep = !!hashNow() && cgOwns(hashNow()), cgNav = false;
window.addEventListener("hashchange", function(){ if(hashNow() && cgOwns(hashNow())) cgNav = true; });
/* the host page's sticky / fixed header: data-top="80" on the widget div, or automatic detection */
var cfgEl = root.closest("[data-top]"), cfg = cfgEl ? String(cfgEl.getAttribute("data-top")).trim() : "auto";
var FIXED = /^\\d+(\\.\\d+)?(px)?$/.test(cfg) ? parseFloat(cfg) : null;
function detectTop(){
  var W = window.innerWidth, H = window.innerHeight, y = 0, xs = [Math.round(W / 2), 6, W - 6];
  for(var g = 0; g < 4; g++){
    var best = 0;
    xs.forEach(function(x){
      var els = document.elementsFromPoint ? document.elementsFromPoint(x, y + 1) : [];
      for(var i = 0; i < els.length; i++){
        if(cgIn(els[i])) continue;
        for(var n = els[i]; n && n !== document.body && n !== document.documentElement; n = n.parentElement){
          var st = getComputedStyle(n);
          if(st.position === "fixed" || st.position === "sticky"){
            var r = n.getBoundingClientRect();
            if(r.top <= y + 1 && r.bottom > y + 1 && r.width >= W * 0.5 && r.height < H * 0.45 && st.visibility !== "hidden" && +st.opacity !== 0) best = Math.max(best, r.bottom);
            break;
          }
        }
        break;
      }
    });
    if(best <= y + 1) break;
    y = Math.ceil(best);
  }
  return y;
}
var lastTop = -1;
function cgTop(){
  var t = FIXED !== null ? FIXED : detectTop();
  if(t !== lastTop){ lastTop = t; CGR.forEach(function(r){ r.style.setProperty("--cg-top", t + "px"); }); }
  return t;
}
function headBottom(){
  var tb = root.querySelector(".top"), b = tb ? tb.getBoundingClientRect().bottom : cgTop() + 64;
  b = Math.max(0, Math.round(b));
  CGR.forEach(function(r){ r.style.setProperty("--cg-hb", b + "px"); });
}
var rq = 0;
function onScroll(){ if(rq) return; rq = requestAnimationFrame(function(){ rq = 0; var r = root.getBoundingClientRect(); if(r.bottom > 0 && r.top < window.innerHeight){ cgTop(); if(root.classList.contains("nav-open")) headBottom(); } }); }
window.addEventListener("scroll", onScroll, {passive: true});
window.addEventListener("resize", onScroll);
cgTop();
var mbtn = root.querySelector(".menu-btn");
if(mbtn) mbtn.addEventListener("click", headBottom, true);
/* scrolling: never smooth (theme scroll-behavior), and to the top of the guide below the host header */
function instant(fn){
  var h = document.documentElement.style, b = document.body.style, ph = h.scrollBehavior, pb = b.scrollBehavior;
  h.scrollBehavior = "auto"; b.scrollBehavior = "auto";
  try{ fn(); } finally { h.scrollBehavior = ph; b.scrollBehavior = pb; }
}
function cgScrollBy(dy){ instant(function(){ window.scrollBy(0, dy); }); }
function toGuideTop(){ var y = root.getBoundingClientRect().top + window.pageYOffset - cgTop(); instant(function(){ window.scrollTo(0, Math.max(0, Math.round(y))); }); }
function cgScrollTop(){
  if(!cgNav && !cgDeep) return;          /* first view without a guide hash: leave the host page where it is */
  toGuideTop();
  if(FIXED === null){                    /* a header that becomes fixed or shrinks after the jump: align again and refit */
    var t0 = lastTop;
    [120, 400].forEach(function(ms){ setTimeout(function(){ if(cgTop() !== t0){ t0 = lastTop; toGuideTop(); window.dispatchEvent(new Event("resize")); } }, ms); });
  }
}
function cgInView(){ var r = root.getBoundingClientRect(); return r.bottom > cgTop() + 40 && r.top < window.innerHeight - 40; }
/* button to the site form (teaser) */
root.addEventListener("click", function(e){
  var a = e.target.closest && e.target.closest("a.cg-cta"); if(!a) return;
  var t = document.getElementById(a.getAttribute("data-target") || "");
  if(!t){ var fs = [].slice.call(document.querySelectorAll(".elementor-form, form")).filter(function(f){ return !cgIn(f); }); t = fs[0]; }
  if(!t) return;                         /* no form on this page: the link works as a normal link */
  e.preventDefault();
  window.scrollTo({top: Math.max(0, t.getBoundingClientRect().top + window.pageYOffset - cgTop() - 16), behavior: "smooth"});
});
/* print a module: only the guide, without the host page */
var hidden = [];
window.addEventListener("beforeprint", function(){
  if(!root.classList.contains("printing")) return;
  for(var n = root; n && n !== document.body && n.parentElement; n = n.parentElement){
    [].slice.call(n.parentElement.children).forEach(function(s){ if(s !== n && s !== portal && !/^(SCRIPT|STYLE|LINK)$/.test(s.tagName)){ s.classList.add("cg-print-hide"); hidden.push(s); } });
  }
});
window.addEventListener("afterprint", function(){ hidden.forEach(function(s){ s.classList.remove("cg-print-hide"); }); hidden = []; });
/* ---------- the guide's own script (app.js), adapted by build-embed-app.mjs ---------- */
${app}
})();`;

// בדיקת תחביר של הסקריפט המשולב
try { new Function(helpers); } catch (e) { fail('embedded script has a syntax error: ' + e.message); }
if (/<\/script/i.test(helpers)) fail('script contains </script');

const out = `<!-- גרסת הטמעה${TEASER ? ` (טעימה: דף הבית ומודולים 1–${TEASER})` : ''}. נוצר אוטומטית מתוך index.html בעזרת build-embed-app.mjs. לא לערוך ידנית. -->
${fonts.join('\n')}
<style>
${css}</style>
<div class="cg-root cg-app" dir="rtl" lang="he" data-guide="${name}">
${html}
<script>
${helpers}
</script>
</div>
`;
const file = TEASER ? 'embed-teaser.html' : 'embed.html';
fs.mkdirSync(outDir, { recursive: true });
fs.writeFileSync(path.join(outDir, file), out);
const refs = new Set([...out.matchAll(new RegExp(BASE.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '([^"\'\\s)]+)', 'g'))].map(m => m[1]));
console.log(`${file} written: ${out.length} bytes; ${rewritten} paths made absolute; ${refs.size} distinct files ` +
  `(${[...refs].filter(r => r.startsWith('img/')).length} img, ${[...refs].filter(r => r.startsWith('aud/')).length} aud, ${[...refs].filter(r => r.startsWith('fig/')).length} fig); ` +
  `logo removed ${stats.logo}, footers removed ${stats.footers}` +
  (TEASER ? `; locked modules ${lockedMods.size} (${[...lockedMods].join(', ')}), removed tasks ${lockedTasks.size}` : ''));
