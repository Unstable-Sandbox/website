/* Sand intro, once per page load (flat SVG, no blur or glow):
   the letters S, A, N and D arrive as falling sand that piles up from the bottom of each letter, then a wave runs up the
   letter and the sand hardens into the finished purple letter (outline and bevel included). UNSTABLE, B and X are not touched.
   The black hole and swoosh fade in (stepped) while the sand is still falling, never before it.
   The page head sets html.fxsand only when scripts and motion are allowed (so no-JS and reduced motion show the finished
   letters at once) and removes it again after 7 s as a failsafe. Hiding the tab, an error, or the end of the run all finish
   the intro immediately, so the letters always end fully visible.
   logo-fx.js starts the beam carve a moment after this is done (window.logoSand.onDone).
   Testing aid: ?fxdebug exposes window.__logoSand.at(ms) to freeze one frame. */
(function () {
  var root = document.documentElement;
  var logo = document.querySelector('.logo');
  var svg = logo && logo.querySelector('svg.lm');
  var api = window.logoSand = { done: false, cbs: [], onDone: function (f) { if (api.done) f(); else api.cbs.push(f); }, skip: function () {} };
  function markDone() { if (api.done) return; api.done = true; var l = api.cbs; api.cbs = []; l.forEach(function (f) { try { f(); } catch (e) {} }); }

  var reduce = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  var targets = svg ? [].slice.call(svg.querySelectorAll('.lt.s.sd')) : [];
  if (!svg || reduce || !targets.length || !root.classList.contains('fxsand')) { root.classList.remove('fxsand'); markDone(); return; }

  var NS = 'http://www.w3.org/2000/svg';
  var DEBUG = new URLSearchParams(location.search).has('fxdebug');
  // timeline in ms from the start of the intro
  var START = 150, STAGGER = 280, FILL = 1000, SET = 100, WAVE = 380, HOLE_AT = 1300;
  var END = START + STAGGER * (targets.length - 1) + FILL + SET + WAVE;
  var FRAME_MS = 50;           // 20 fps
  var SAND = ['#d9b46c', '#f1d79a', '#b8904a', '#8a6a35'];

  function el(tag, attrs, parent) {
    var n = document.createElementNS(NS, tag);
    for (var k in attrs) n.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(n);
    return n;
  }
  function rng(seed) { return function () { seed |= 0; seed = seed + 0x6D2B79F5 | 0; var t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
  function clamp(x) { return Math.max(0, Math.min(1, x)); }

  var defs = svg.querySelector('defs');
  var layer = null, built = false, info = [], running = false, timer = 0, t0 = 0, finished = false;

  function build() {
    if (built) return;
    built = true;
    var pat = el('pattern', { id: 'sandp', width: 2.4, height: 2.4, patternUnits: 'userSpaceOnUse' }, defs);
    el('rect', { x: 0.2, y: 0.2, width: 0.8, height: 0.8, fill: SAND[1] }, pat);
    el('rect', { x: 1.4, y: 0.6, width: 0.8, height: 0.8, fill: SAND[2] }, pat);
    el('rect', { x: 0.6, y: 1.6, width: 0.8, height: 0.8, fill: SAND[2] }, pat);
    layer = el('g', { 'class': 'sandfx', 'pointer-events': 'none' });
    svg.insertBefore(layer, svg.querySelector('.gt') || svg.querySelector('.sw') || null);
    info = targets.map(function (g, k) {
      var ink = g.querySelector('use.ink'), bb = ink.getBBox(), id = ink.getAttribute('href').slice(2), r = rng(31 + k * 17);
      var o = { g: g, id: id, x0: bb.x, x1: bb.x + bb.width, top: bb.y, bottom: bb.y + bb.height, w: bb.width, h: bb.height };
      o.hd = el('rect', { x: o.x0 - 4, y: o.bottom + 4, width: o.w + 8, height: 0 }, el('clipPath', { id: 'hd' + id }, defs));
      o.sh = el('rect', { x: o.x0 - 4, y: o.top - 30, width: o.w + 8, height: 0 }, el('clipPath', { id: 'sh' + id }, defs));
      var gc = el('clipPath', { id: 'sg' + id }, defs);
      el('use', { href: '#g' + id, 'clip-rule': 'evenodd' }, gc);
      el('rect', { x: o.x0 - 2, y: o.top - 30, width: o.w + 4, height: 30 }, gc);
      var pile = el('g', { 'clip-path': 'url(#sh' + id + ')' }, layer);
      var inner = el('g', { 'clip-path': 'url(#c' + id + ')' }, pile);
      o.p1 = el('path', { fill: SAND[0] }, inner);
      o.p2 = el('path', { fill: 'url(#sandp)' }, inner);
      o.edge = el('rect', { x: o.x0 - 2, y: o.bottom, width: o.w + 4, height: 0.7, fill: '#fff0c8', opacity: 0 }, inner);
      var gg = el('g', { 'clip-path': 'url(#sg' + id + ')' }, layer);
      o.grains = [];
      for (var j = 0; j < 22; j++) {
        o.grains.push({ el: el('rect', { width: 0.9, height: 0.9, fill: SAND[j % 4 === 3 ? 3 : j % 3], opacity: 0 }, gg), x: o.x0 + r() * o.w, off: r(), v: 38 + r() * 26 });
      }
      o.jit = []; for (j = 0; j < 80; j++) o.jit.push(r() - 0.5);
      o.pile = pile; o.gg = gg; o.shown = false;
      return o;
    });
  }

  function teardown() {
    if (!built) return;
    info.forEach(function (o) { o.g.removeAttribute('clip-path'); o.g.style.opacity = ''; });
    if (layer && layer.parentNode) layer.parentNode.removeChild(layer);
    built = false; layer = null; info = [];
  }

  function surface(o, x, p) {          // sand surface height at x (a low mound that flattens as the letter fills)
    var level = o.bottom + 1 - (o.h + 2.5) * p;
    var mound = (1 - p) * 0.3 * o.h * Math.max(0, 1 - Math.abs((x - (o.x0 + o.x1) / 2) / (o.w / 2)));
    var i = Math.floor((x - o.x0) / 1.2 + 2);
    return level - mound + (o.jit[(i + 80) % 80]) * (1 - p * 0.6);
  }

  function render(t) {
    for (var k = 0; k < info.length; k++) {
      var o = info[k], ts = START + STAGGER * k, p = clamp((t - ts) / FILL), hp = clamp((t - ts - FILL - SET) / WAVE), j, d;
      p = Math.pow(p, 0.9);
      if (t < ts) { o.p1.setAttribute('d', ''); o.p2.setAttribute('d', ''); for (j = 0; j < o.grains.length; j++) o.grains[j].el.setAttribute('opacity', 0); continue; }
      var pts = '', x;
      for (x = o.x0 - 1; x <= o.x1 + 1.01; x += 1.2) pts += 'L' + x.toFixed(2) + ' ' + Math.max(o.top - 2, Math.min(o.bottom + 1, surface(o, x, p))).toFixed(2);
      d = 'M' + (o.x0 - 1) + ' ' + (o.bottom + 2) + pts + 'L' + (o.x1 + 1) + ' ' + (o.bottom + 2) + 'Z';
      o.p1.setAttribute('d', d); o.p2.setAttribute('d', d);
      for (j = 0; j < o.grains.length; j++) {        // grains pour down inside the letter and vanish where they meet the pile
        var gr = o.grains[j];
        if (p >= 1) { gr.el.setAttribute('opacity', 0); continue; }
        var L = o.h + 14, y = o.top - 14 + (((t / 1000) * gr.v + gr.off * L) % L);
        if (y < surface(o, gr.x, p) - 0.4) { gr.el.setAttribute('x', gr.x.toFixed(2)); gr.el.setAttribute('y', y.toFixed(2)); gr.el.setAttribute('opacity', 1); }
        else gr.el.setAttribute('opacity', 0);
      }
      // hardening: a wave runs up the letter; below it the finished letter shows, above it the sand
      var front = hp > 0 ? o.bottom + 2 - hp * (o.h + 4) : o.bottom + 4;
      o.sh.setAttribute('y', o.top - 30); o.sh.setAttribute('height', Math.max(0, front - (o.top - 30)));
      if (hp > 0) {
        o.hd.setAttribute('y', front); o.hd.setAttribute('height', Math.max(0, o.bottom + 4 - front));
        o.g.setAttribute('clip-path', 'url(#hd' + o.id + ')'); o.g.style.opacity = 1;
        o.edge.setAttribute('y', front - 0.3); o.edge.setAttribute('opacity', hp < 1 ? 0.85 : 0);
      }
      if (hp >= 1 && o.pile.style.display !== 'none') { o.pile.style.display = 'none'; o.gg.style.display = 'none'; o.g.removeAttribute('clip-path'); }
    }
    if (t >= HOLE_AT) logo.classList.add('holein');
  }

  function finish() {
    if (finished) return;
    finished = true; running = false; clearTimeout(timer);
    teardown();
    root.classList.remove('fxsand');
    logo.classList.remove('holein');
    markDone();
  }
  api.skip = finish;

  function tick(now) {
    if (!running) return;
    try {
      var t = now - t0;
      if (t >= END) { finish(); return; }
      requestAnimationFrame(tick);
      if (now - last < FRAME_MS) return;
      last = now;
      render(t);
    } catch (e) { finish(); }
  }
  var last = 0;

  try {
    build();
    t0 = performance.now(); running = true;
    render(0);
    requestAnimationFrame(tick);
    timer = setTimeout(finish, END + 4000);                 // however the frames behave, the letters end up finished
    document.addEventListener('visibilitychange', function () { if (document.hidden) finish(); });
    window.addEventListener('pagehide', finish);
  } catch (e) { finish(); }

  if (DEBUG) {
    window.__logoSand = {
      at: function (ms) {
        running = false; clearTimeout(timer); finished = false; root.classList.add('fxsand');
        if (!built) { build(); }
        render(ms);
        if (ms < HOLE_AT) logo.classList.remove('holein');
        return { END: END, HOLE_AT: HOLE_AT };
      }
    };
  }
})();
