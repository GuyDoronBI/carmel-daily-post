(function(){
"use strict";
var RM = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
var pages = {};
document.querySelectorAll("section.page").forEach(function(s){ pages[s.id] = s; });
var ALIAS = {use: "how", help: "how"};   // old hub anchors
var current = null;           // active task player
var resume = null;            // the task (and step) to return to from the help page
var audio = new Audio(); audio.preload = "none";
var voiceOn = true;            // narration always plays by itself when a step appears (no button, no choice)
var voiceWait = null;         // a player whose narration the browser blocked until the reader's first click or key

function txt(el){ return el ? el.textContent.trim() : ""; }

/* ---------------- routing ---------------- */
function route(){
  var h = decodeURIComponent((location.hash || "").slice(1)) || "home";
  var anchor = null;
  if(ALIAS[h]) h = ALIAS[h];
  if(!pages[h]){
    var base = h.split("-")[0];
    if(pages[base] && !pages[base].classList.contains("tpage")) anchor = document.getElementById(h);
    h = pages[base] ? base : "home";
  }
  var pg = pages[h];
  Object.keys(pages).forEach(function(k){ pages[k].classList.toggle("act", k === h); });
  var modId = pg.classList.contains("tpage") ? pg.getAttribute("data-mod") : h;
  document.querySelectorAll(".side a").forEach(function(a){ a.classList.toggle("act", a.getAttribute("href") === "#" + modId); });
  document.body.classList.toggle("at-home", h === "home");
  if(pg.classList.contains("mod")) paintProgress(pg);
  closeNav(); stopAudio();
  document.querySelectorAll("video").forEach(function(v){ try{ v.pause(); }catch(_){} });
  if(h === "how") showResume();
  window.scrollTo(0, 0);
  if(anchor && pg.contains(anchor)) window.scrollBy(0, anchor.getBoundingClientRect().top - topBar.getBoundingClientRect().bottom - 16);
  document.title = (h === "home" ? "" : txt(pg.querySelector("h1")) + " – ") + "מדריך Microsoft 365 Copilot";
  current = null;
  if(pg.classList.contains("tpage")){
    var p = pg.querySelector(".player");
    var at = (resume && resume.id === h) ? resume.cur : 0;
    if(resume && resume.id === h) resume = null;
    initPlayer(p); current = p;
    fit(p);
    show(p, at, false);
    setTimeout(function(){ if(current === p && p._cur === at) show(p, at, true); }, 350);
  }
}
window.addEventListener("hashchange", route);

/* ---------------- the "מודולים" menu (dropdown under the header) ---------------- */
var mb = document.querySelector(".menu-btn");
function closeNav(){ document.body.classList.remove("nav-open"); if(mb) mb.setAttribute("aria-expanded", "false"); }
if(mb) mb.addEventListener("click", function(){ var on = !document.body.classList.contains("nav-open"); document.body.classList.toggle("nav-open", on); mb.setAttribute("aria-expanded", on ? "true" : "false"); });
var scrim = document.getElementById("scrim");
if(scrim) scrim.addEventListener("click", closeNav);

/* ---------------- fit: the caption card and the whole stage between the sticky header and the sticky nav ---------------- */
var topBar = document.querySelector(".top");
var MOBILE = 600, MINW = 480, GAP = 8;
function mBottom(el){ return parseFloat(getComputedStyle(el).marginBottom) || 0; }
// the caption card keeps the height of the task's longest caption, so the stage does not jump between steps
function capFit(p){
  var cap = p._cap, keep = cap.innerHTML, mh = 0;
  cap.style.minHeight = "";
  p._fr.forEach(function(f){ cap.innerHTML = f.querySelector(".fcap").innerHTML; mh = Math.max(mh, cap.offsetHeight); });
  cap.innerHTML = keep; cap.style.minHeight = mh + "px";
  return mh;
}
// stage size from the free height: window - header - pills row - caption card - nav (aspect 1.6)
function fit(p){
  if(!p || !p._init) return;
  var stage = p.querySelector(".stage");
  if(window.innerWidth <= MOBILE){ stage.style.width = ""; stage.style.minWidth = ""; p._cap.style.minHeight = ""; return; }
  var capH = capFit(p), bar = p.querySelector(".bar"), nav = p.querySelector(".nav");
  var scs = getComputedStyle(stage), sm = (parseFloat(scs.marginTop) || 0) + (parseFloat(scs.marginBottom) || 0);
  var free = window.innerHeight - topBar.offsetHeight - GAP - bar.offsetHeight - mBottom(bar) - capH - mBottom(p._cap) - sm - nav.offsetHeight - GAP;
  var W = p.clientWidth, w = Math.min(W, Math.floor(free * 1.6));
  w = Math.max(w, Math.min(W, MINW));
  stage.style.width = w + "px"; stage.style.minWidth = "0";
}
// scroll as little as needed so the caption card and the whole stage are in view (the pills row too, when it fits)
function reveal(p){
  if(!p || !p._init || window.innerWidth <= MOBILE) return;
  var hb = topBar.getBoundingClientRect().bottom, nt = window.innerHeight - p.querySelector(".nav").offsetHeight;
  var bar = p.querySelector(".bar").getBoundingClientRect(), cap = p._cap.getBoundingClientRect(), st = p.querySelector(".stage").getBoundingClientRect();
  var top = (st.bottom - bar.top <= nt - hb - GAP) ? bar.top : cap.top;
  var lo = st.bottom - (nt - GAP / 2), hi = top - (hb + GAP / 2), dy = 0;   // any scroll delta in [lo, hi] shows it all
  if(lo > hi) dy = cap.top - (hb + GAP);
  else if(lo > 0) dy = Math.min(lo + GAP / 2, hi);
  else if(hi < 0) dy = Math.max(hi - GAP / 2, lo);
  if(Math.abs(dy) >= 1) window.scrollBy(0, dy);
}
function refit(){ if(current){ fit(current); reveal(current); } }
var rsT = 0;
window.addEventListener("resize", function(){ clearTimeout(rsT); rsT = setTimeout(refit, 120); });
// a direct link with #id makes the browser scroll that section under the sticky header: start pages at the top
window.addEventListener("load", function(){ if(!current && !/-/.test(location.hash)) window.scrollTo(0, 0); refit(); });
if(document.fonts && document.fonts.ready) document.fonts.ready.then(refit);

/* ---------------- task player ---------------- */
function geo(cv, which){ var v = cv.getAttribute(which).split(","); return {w:v[0], l:v[1], t:v[2]}; }
function setGeo(cv, g){ cv.style.width = g.w + "%"; cv.style.left = g.l + "%"; cv.style.top = g.t + "%"; }

function initPlayer(p){
  if(p._init) return; p._init = true;
  p._fr = [].slice.call(p.querySelectorAll(".fr"));
  p._pills = [].slice.call(p.querySelectorAll(".prog button"));
  p._aud = [].slice.call(p.querySelectorAll("i[data-a]")).map(function(i){ return i.getAttribute("data-a"); });
  p._cap = p.querySelector(".cap"); p._t = []; p._cur = 0;
  p._fr.forEach(function(f){
    var ptr = f.querySelector(".ptr");
    if(ptr){ ptr.dataset.x = parseFloat(ptr.style.left); ptr.dataset.y = parseFloat(ptr.style.top); }
  });
  p._pills.forEach(function(b, i){ b.addEventListener("click", function(){ show(p, i, true); }); });
  p.querySelector(".prev").addEventListener("click", function(){ show(p, p._cur - 1, true); });
  p.querySelector(".next").addEventListener("click", function(){
    if(p._cur === p._fr.length - 1){ finish(p); } else show(p, p._cur + 1, true);
  });
  p.querySelector(".b-replay").addEventListener("click", function(){ show(p, p._cur, true); });
  p.querySelector(".b-full").addEventListener("click", function(){ openLB(p); });
  p.querySelector(".b-help").addEventListener("click", function(){ openHelp(p); });
  var vb = p.querySelector(".b-voice");
  if(vb) vb.addEventListener("click", function(){
    voiceOn = !voiceOn; syncVoice();
    try{ localStorage.setItem("cg-voice", voiceOn ? "1" : "0"); }catch(_){}
    if(voiceOn) show(p, p._cur, true); else { voiceWait = null; waitMark(false); stopAudio(); }
  });
  p.querySelectorAll(".more button").forEach(function(b){
    b.addEventListener("click", function(){
      var panel = document.getElementById(b.getAttribute("data-p"));
      var on = !panel.classList.contains("on");
      p.querySelectorAll(".panel").forEach(function(x){ x.classList.remove("on"); });
      p.querySelectorAll(".more button").forEach(function(x){ x.classList.remove("on"); x.setAttribute("aria-expanded", "false"); });
      if(on){ panel.classList.add("on"); b.classList.add("on"); b.setAttribute("aria-expanded", "true"); }
    });
  });
}
function syncVoice(){
  document.querySelectorAll(".b-voice").forEach(function(b){
    b.classList.toggle("on", voiceOn); b.querySelector(".bi").textContent = voiceOn ? "🔊" : "🔇";
    b.setAttribute("aria-pressed", voiceOn ? "true" : "false");
    b.title = voiceOn ? "ההקראה פועלת – לחיצה להשתקה" : "ההקראה מושתקת – לחיצה להפעלה";
  });
}
function stopAudio(){ try{ audio.pause(); }catch(_){} }
function playStep(p){
  if(!voiceOn || !p._aud.length) return;
  voiceWait = null; waitMark(false);
  try{
    audio.pause(); audio.src = p._aud[p._cur]; audio.currentTime = 0;
    var pr = audio.play();
    // the browser may block sound until the reader clicks or presses a key on the page: play it then
    if(pr && pr.catch) pr.catch(function(){ if(voiceOn && current === p){ voiceWait = p; waitMark(true); } });
  }catch(_){}
}
function waitMark(on){
  document.querySelectorAll(".b-voice").forEach(function(btn){
    btn.classList.toggle("wait", on);
    var l = btn.querySelector(".bl"); if(l) l.textContent = on ? "לחיצה להקראה" : "הקראה";
  });
}
function voiceResume(){
  var p = voiceWait; voiceWait = null;
  if(p && voiceOn && current === p && audio.paused) playStep(p);
}
window.addEventListener("pointerdown", function(){ setTimeout(voiceResume, 0); }, true);
window.addEventListener("keydown", function(){ setTimeout(voiceResume, 0); }, true);
function clearT(p){ (p._t || []).forEach(clearTimeout); p._t = []; }

function show(p, i, animate){
  var n = p._fr.length;
  i = Math.max(0, Math.min(n - 1, i)); p._cur = i; clearT(p);
  p._fr.forEach(function(f, k){ f.classList.toggle("on", k === i); });
  p._pills.forEach(function(b, k){ b.className = k === i ? "on" : (k < i ? "done" : ""); });
  var fr = p._fr[i];
  p._cap.innerHTML = fr.querySelector(".fcap").innerHTML;
  p.querySelector(".prev").disabled = (i === 0);
  p.querySelector(".next").textContent = (i === n - 1) ? "✓ סיום" : "הבא ←";
  p.querySelector(".done-box").classList.remove("on");
  var cv = fr.querySelector(".cv"), ptr = cv.querySelector(".ptr"), stage = p.querySelector(".stage");
  function ptrIn(){ if(ptr){ ptr.classList.remove("away"); ptr.style.left = ptr.dataset.x + "%"; ptr.style.top = ptr.dataset.y + "%"; } }
  stage.classList.remove("over");
  if(animate && !RM){
    if(ptr){ ptr.style.transition = "none"; ptr.style.left = (+ptr.dataset.x + 8) + "%"; ptr.style.top = (+ptr.dataset.y + 12) + "%"; ptr.classList.add("away"); void ptr.offsetWidth; ptr.style.transition = ""; }
    cv.classList.remove("anim"); setGeo(cv, geo(cv, "data-o")); void cv.offsetWidth;
    stage.classList.add("over");
    p._t.push(setTimeout(function(){ stage.classList.remove("over"); cv.classList.add("anim"); setGeo(cv, geo(cv, "data-f")); }, 900));
    p._t.push(setTimeout(ptrIn, 1750));
    playStep(p);
  } else {
    cv.classList.remove("anim"); setGeo(cv, geo(cv, "data-f"));
    if(ptr){ ptr.style.transition = "none"; ptrIn(); void ptr.offsetWidth; ptr.style.transition = ""; }
  }
  reveal(p);
}
function finish(p){
  var d = p.querySelector(".done-box"); d.classList.add("on");
  var sec = p.closest("section.page"); if(sec) markDone(sec.id);
  p._pills.forEach(function(b){ b.className = "done"; });
  try{ d.scrollIntoView({block: "nearest", behavior: "smooth"}); }catch(_){ d.scrollIntoView(); }
}

document.addEventListener("keydown", function(e){
  var tag = (e.target.tagName || "").toLowerCase();
  if(tag === "input" || tag === "textarea") return;
  if(lb.classList.contains("on")){ if(e.key === "Escape") closeLB(); return; }
  if(e.key === "Escape"){ closeNav(); return; }
  if(!current) return;
  if(e.key === "ArrowLeft"){ e.preventDefault(); if(current._cur === current._fr.length - 1) finish(current); else show(current, current._cur + 1, true); }
  else if(e.key === "ArrowRight"){ e.preventDefault(); show(current, current._cur - 1, true); }
});

/* ---------------- lightbox: the whole screen of the current step ---------------- */
var lb = document.getElementById("lb"), lbf = lb.querySelector(".lbf");
function openLB(p){
  var f = p._fr[p._cur].querySelector(".frame").cloneNode(true);
  var cv = f.querySelector(".cv"); cv.classList.remove("anim"); setGeo(cv, geo(cv, "data-o"));
  var ptr = f.querySelector(".ptr"); if(ptr) ptr.remove();
  lbf.innerHTML = ""; lbf.appendChild(f); lb.classList.add("on"); lb.querySelector(".x").focus();
}
function closeLB(){ lb.classList.remove("on"); lbf.innerHTML = ""; }
lb.addEventListener("click", function(e){ if(e.target === lb || e.target.classList.contains("x")) closeLB(); });

/* ---------------- help: the "how" page, at the part about the demo screen, with a way back to the same step ---------------- */
function openHelp(p){
  var pg = p.closest("section.page");
  resume = {id: pg.id, cur: p._cur, title: txt(pg.querySelector("h1"))};
  location.hash = "#how-demo";
}
function showResume(){
  document.querySelectorAll(".resume").forEach(function(r){
    r.hidden = !resume;
    if(resume){ var a = r.querySelector("a"); a.setAttribute("href", "#" + resume.id); a.textContent = "→ חזרה להדגמה: " + resume.title; }
  });
}

/* ---------------- copy prompt ---------------- */
document.addEventListener("click", function(e){
  var b = e.target.closest && e.target.closest(".cp"); if(!b) return;
  var t = b.getAttribute("data-copy");
  function done(){ b.textContent = "הועתק"; b.classList.add("ok"); setTimeout(function(){ b.textContent = "העתקה"; b.classList.remove("ok"); }, 1600); }
  function fallback(){ var ta = document.createElement("textarea"); ta.value = t; ta.style.position = "fixed"; ta.style.opacity = "0"; document.body.appendChild(ta); ta.select(); try{ document.execCommand("copy"); done(); }catch(_){} ta.remove(); }
  if(navigator.clipboard && navigator.clipboard.writeText){ navigator.clipboard.writeText(t).then(done, fallback); } else fallback();
});

/* ---------------- screen map hotspots ---------------- */
document.querySelectorAll(".hm").forEach(function(hm){
  function sel(i, scroll){
    hm.querySelectorAll("[data-i]").forEach(function(el){ el.classList.toggle("on", el.getAttribute("data-i") === i); });
    if(scroll){ var it = hm.querySelector('.hm-i[data-i="' + i + '"]'); if(it) it.scrollIntoView({block: "nearest", behavior: "smooth"}); }
  }
  hm.querySelectorAll(".hs").forEach(function(b){ b.addEventListener("click", function(){ sel(b.getAttribute("data-i"), true); }); });
  hm.querySelectorAll(".hm-i").forEach(function(b){ b.addEventListener("click", function(e){ if(e.target.tagName === "A") return; sel(b.getAttribute("data-i"), false); }); });
});

/* ---------------- find a task: results appear while typing; the module chips filter them ---------------- */
var fq = document.querySelector(".fq"), fmore = document.querySelector(".f-more"), fcount = document.querySelector(".f-count");
var fres = [].slice.call(document.querySelectorAll(".fres .fx")), chips = [].slice.call(document.querySelectorAll(".chips .chip"));
var fMod = "", fAll = false, FMAX = 6;
function norm(s){ return String(s || "").toLowerCase().replace(/[\u0591-\u05C7]/g, "").replace(/[־\-–,.:;()„”"']/g, " ").replace(/\s+/g, " "); }
function runFind(){
  if(!fq) return;
  var words = norm(fq.value).trim().split(" ").filter(Boolean), hits = [];
  fres.forEach(function(a){
    var k = norm(a.getAttribute("data-k"));
    var ok = (words.length || fMod) && (!fMod || a.getAttribute("data-m") === fMod) && words.every(function(w){ return k.indexOf(w) > -1; });
    a.hidden = true; if(ok) hits.push(a);
  });
  hits.forEach(function(a, i){ a.hidden = !fAll && i >= FMAX; });
  fq.closest("section").classList.toggle("has-q", words.length > 0);
  var n = hits.length, rest = n - FMAX;
  fmore.hidden = fAll || rest <= 0;
  if(!fmore.hidden) fmore.textContent = rest === 1 ? "עוד משימה אחת" : "עוד " + rest + " משימות";
  fcount.textContent = !(words.length || fMod) ? "" : (n === 0 ? "לא נמצאה משימה. אפשר לנסות מילה אחרת, או לבחור מודול." : (n === 1 ? "נמצאה משימה אחת:" : "נמצאו " + n + " משימות:"));
}
if(fq){
  fq.addEventListener("input", function(){ fAll = false; runFind(); });
  fq.addEventListener("keydown", function(e){ if(e.key === "Enter"){ var a = fres.filter(function(x){ return !x.hidden; })[0]; if(a){ e.preventDefault(); location.hash = a.getAttribute("href"); } } });
  chips.forEach(function(c){ c.addEventListener("click", function(){
    fMod = (fMod === c.getAttribute("data-m")) ? "" : c.getAttribute("data-m"); fAll = false;
    chips.forEach(function(x){ var on = x.getAttribute("data-m") === fMod; x.classList.toggle("on", on); x.setAttribute("aria-pressed", on ? "true" : "false"); });
    runFind();
  }); });
  fmore.addEventListener("click", function(){ fAll = true; runFind(); });
}

/* ---------------- print: the module and all its tasks, as a booklet ---------------- */
function printModule(){
  var pg = document.querySelector("section.page.act"); if(!pg) return;
  var modId = pg.classList.contains("tpage") ? pg.getAttribute("data-mod") : pg.id;
  var inc = [pages[modId]];
  Object.keys(pages).forEach(function(k){ if(pages[k].getAttribute("data-mod") === modId) inc.push(pages[k]); });
  document.body.classList.add("printing");
  inc.forEach(function(s){ s.classList.add("pinc"); });
  var imgs = [];
  inc.forEach(function(s){
    s.querySelectorAll("details").forEach(function(d){ d.open = true; });
    s.querySelectorAll(".cv").forEach(function(cv){ if(cv.hasAttribute("data-f")){ cv.classList.remove("anim"); setGeo(cv, geo(cv, "data-f")); } });
    s.querySelectorAll("img").forEach(function(im){ im.loading = "eager"; imgs.push(im); });
  });
  Promise.all(imgs.map(function(im){ return (im.complete && im.naturalWidth) ? 1 : new Promise(function(r){ im.onload = im.onerror = r; }); })).then(function(){
    setTimeout(function(){ window.print(); }, 150);
  });
}
window.addEventListener("afterprint", function(){
  document.body.classList.remove("printing");
  document.querySelectorAll(".pinc").forEach(function(s){ s.classList.remove("pinc"); });
});
document.querySelectorAll(".prt").forEach(function(b){ b.addEventListener("click", printModule); });
window.__printModule = printModule;

syncVoice();
/* ---------------- progress: tasks the reader finished (kept in this browser only) ---------------- */
var DONE = {};
try{ DONE = JSON.parse(localStorage.getItem("cg-done") || "{}") || {}; }catch(_){ DONE = {}; }
function markDone(tid){ DONE[tid] = 1; try{ localStorage.setItem("cg-done", JSON.stringify(DONE)); }catch(_){} }
function paintProgress(scope){
  scope = scope || document;
  scope.querySelectorAll(".tcard[data-tid]").forEach(function(c){ c.classList.toggle("done", !!DONE[c.getAttribute("data-tid")]); });
  scope.querySelectorAll(".mprog").forEach(function(m){
    var cards = m.closest("section.page").querySelectorAll(".tcard[data-tid]"), n = cards.length, d = 0;
    cards.forEach(function(c){ if(DONE[c.getAttribute("data-tid")]) d++; });
    m.querySelector(".mp-d").textContent = d;
    m.querySelector(".mp-bar i").style.width = (n ? d / n * 100 : 0) + "%";
    m.classList.toggle("all", n > 0 && d === n);
  });
}

route();
})();
