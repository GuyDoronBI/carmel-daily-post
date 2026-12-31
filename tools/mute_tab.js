// Silences ONE browser tab on Guy's computer (Guy, 31.12.2026). Used by procedures/PUBLISH_SOCIAL.md, "Silent tab":
// paste this whole file as the text of javascript_tool, in the same browser_batch as the navigate or the click before it.
// It turns off only the PLAYBACK in this tab: every video/audio already on the page, every one added or started later,
// and Web Audio. It never touches a control of the site, a file input or the uploaded file, and the page keeps
// reading back its own volume settings, so the published video keeps its sound.
// It lives as long as the page does: moving inside the site keeps it, a full page load needs it again. Safe to repeat.
// Returns {silent, media, audible}: silent must be true and audible 0.
(() => {
  const KEY = '__claudeSilentTab';
  if (!window[KEY]) {
    const M = HTMLMediaElement.prototype;
    const muted = Object.getOwnPropertyDescriptor(M, 'muted');
    const volume = Object.getOwnPropertyDescriptor(M, 'volume');
    const wanted = new WeakMap(); // what the page asked for, so that its players see their own values
    const seen = new Set();       // weak references to media that is not in the page (new Audio() and the like)
    const want = el => {
      if (!wanted.has(el)) wanted.set(el, { muted: muted.get.call(el), volume: volume.get.call(el) });
      return wanted.get(el);
    };
    const hush = el => {
      want(el);
      if (!muted.get.call(el)) muted.set.call(el, true);
    };
    const all = () => {
      const list = new Set(document.querySelectorAll('video,audio'));
      for (const ref of seen) { const el = ref.deref(); if (el) list.add(el); else seen.delete(ref); }
      return [...list];
    };
    Object.defineProperty(M, 'muted', { configurable: true, enumerable: true,
      get() { return want(this).muted; }, set(v) { want(this).muted = !!v; hush(this); } });
    Object.defineProperty(M, 'volume', { configurable: true, enumerable: true,
      get() { return want(this).volume; },
      set(v) { volume.set.call(this, v); want(this).volume = volume.get.call(this); hush(this); } });
    const play = M.play;
    M.play = function () {
      if (!this.isConnected && !wanted.has(this)) seen.add(new WeakRef(this));
      hush(this);
      return play.apply(this, arguments);
    };
    for (const type of ['loadstart', 'loadedmetadata', 'play', 'playing', 'volumechange'])
      window.addEventListener(type, e => {
        if (!(e.target instanceof HTMLMediaElement)) return;
        hush(e.target);
        if (type === 'volumechange') e.stopImmediatePropagation(); // the page must not store our mute as Guy's choice
      }, true);
    new MutationObserver(list => {
      for (const m of list) for (const n of m.addedNodes) {
        if (n instanceof HTMLMediaElement) hush(n);
        else if (n.querySelectorAll) n.querySelectorAll('video,audio').forEach(hush);
      }
    }).observe(document, { childList: true, subtree: true });
    // Web Audio: only the live output (speakers); offline processing of a file is left alone.
    if (window.AudioContext && window.AudioNode) {
      const connect = AudioNode.prototype.connect, disconnect = AudioNode.prototype.disconnect, sinks = new WeakMap();
      const sink = node => {
        const ctx = node && node.context;
        if (!ctx || !(ctx instanceof AudioContext) || node !== ctx.destination) return null;
        if (!sinks.has(ctx)) { const g = ctx.createGain(); g.gain.value = 0; connect.call(g, node); sinks.set(ctx, g); }
        return sinks.get(ctx);
      };
      AudioNode.prototype.connect = function (to, ...rest) {
        const g = sink(to);
        if (!g) return connect.call(this, to, ...rest);
        connect.call(this, g, rest[0] || 0);
        return to;
      };
      AudioNode.prototype.disconnect = function (to, ...rest) {
        const g = arguments.length ? sink(to) : null;
        if (!g) return disconnect.apply(this, arguments);
        return rest.length ? disconnect.call(this, g, rest[0]) : disconnect.call(this, g);
      };
    }
    Object.defineProperty(window, KEY, { value: () => {
      const list = all();
      list.forEach(hush);
      return { silent: true, media: list.length, audible: list.filter(el => !muted.get.call(el)).length };
    } });
  }
  return window[KEY]();
})()
