/* Logo carve intro, played once per page load (flat SVG, no blur or glow):
   UNSTABLE starts whole, then an emitter at the lower left charges and fires a beam along the logo's slice line, up and to the
   right, into the meteor. As the beam passes it cuts the word (the logo's normal slice: the upper half of each letter slides to
   its offset), the meteor explodes, the beam retracts, the colon of meteors starts falling into the hole together, and the logo rests with only the idle animation.
   The cut is the permanent look; the beam never returns. Thin jagged lightning is redrawn around the beam while it exists.
   About one load in eight is a "black flash": black core, crimson edge, red-black lightning, a short local flash.
   20 fps while the logo is on screen in a visible tab. Under prefers-reduced-motion, or without scripts, the logo is simply
   the finished cut state (the page head only switches the whole word on when scripts and motion are allowed).
   Testing aids, harmless in production: ?flash=black or ?flash=normal forces the kind, ?replay replays the sequence every
   20 s, window.logoReplay([kind]) replays it once, ?fxdebug exposes window.__logoFx.at(kind, ms) to freeze one frame. */
(function () {
  var logo = document.querySelector('.logo');
  var svg = logo && logo.querySelector('svg.lm');
  var meteor = svg && svg.querySelector('.mt0');
  var meteor2 = svg && svg.querySelector('.mt1');
  var whole = svg && svg.querySelector('.whole');
  var cwRect = svg && svg.querySelector('#cw rect');
  var root = document.documentElement;
  if (!svg || !meteor || !whole || !cwRect) { root.classList.remove('fxcarve'); return; }
  if (window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches) { root.classList.remove('fxcarve'); return; }

  var NS = 'http://www.w3.org/2000/svg';
  var query = new URLSearchParams(location.search);
  var FORCE = query.get('flash');
  var REPLAY = query.has('replay');
  var DEBUG = query.has('fxdebug');

  // timeline in ms from the start (the word is whole and still until HOLD, then the emitter charges, then the beam fires)
  var HOLD = 900, CHARGE = 450, EXT = 800, KEEP = 250, RETRACT = 350, AFTER = 750, RESPAWN_AT = 900;
  var F = HOLD + CHARGE, I = F + EXT, END = I + RESPAWN_AT;           // then both meteors start their idle fall into the hole together (CSS)
  var FRAME_MS = 50;           // 20 fps
  var REGEN = 2;               // lightning is redrawn every second frame
  var SLIDE = [-1.2, -1.05];   // the logo's own slice offset of the upper half

  // the beam: one straight line along the slice seam, y = 20.65 - 0.0726 x, from the emitter at the left to the meteor
  var A = { x: 2.5, y: 20.65 - 0.0726 * 2.5 }, B = { x: 168.8, y: 20.65 - 0.0726 * 168.8 };
  var MET = { x: 168.8, y: 9.2 };
  var len = Math.hypot(B.x - A.x, B.y - A.y), dx = (B.x - A.x) / len, dy = (B.y - A.y) / len, nx = -dy, ny = dx;
  function pointAt(u) { var s = u * len; return { x: A.x + dx * s, y: A.y + dy * s }; }
  function uAtX(x) { return Math.max(0, Math.min(1, (x - A.x) / (B.x - A.x))); }
  function span(u0, u1) { var a = pointAt(u0), b = pointAt(u1); return a.x.toFixed(2) + ',' + a.y.toFixed(2) + ' ' + b.x.toFixed(2) + ',' + b.y.toFixed(2); }

  function rng(seed) { return function () { seed |= 0; seed = seed + 0x6D2B79F5 | 0; var t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
  function hash(a, b) { var x = Math.sin(a * 127.1 + b * 311.7) * 43758.5453; return x - Math.floor(x); }
  var ease = { out: function (x) { x = Math.max(0, Math.min(1, x)); return 1 - Math.pow(1 - x, 3); }, inn: function (x) { x = Math.max(0, Math.min(1, x)); return x * x; } };
  function carve(x) { x = Math.max(0, Math.min(1, x)); return 1 - (1 - x) * (1 - x); }       // beam head position over time

  function el(tag, attrs, parent) {
    var n = document.createElementNS(NS, tag);
    for (var k in attrs) n.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(n);
    return n;
  }

  // ---- DOM ----
  var defs = svg.querySelector('defs');
  var info = [].slice.call(svg.querySelectorAll('.lt.u')).map(function (g) {
    var ink = g.querySelector('use.ink'), bb = ink.getBBox();
    return {
      pieces: [].slice.call(g.querySelectorAll('.fl > g[transform]')), href: ink.getAttribute('href'),
      u: uAtX(bb.x + bb.width / 2),
      done: 1 - Math.sqrt(1 - uAtX(bb.x + bb.width))   // the cut halves slide only once the head has passed the whole letter
    };
  });

  var i;
  var clip = el('clipPath', { id: 'fxc' }, defs);   // strip around the beam line: the white flash only lights the letters along it
  el('polygon', { points: [A.x + nx * 2.6, A.y + ny * 2.6, B.x + nx * 2.6, B.y + ny * 2.6, B.x - nx * 2.6, B.y - ny * 2.6, A.x - nx * 2.6, A.y - ny * 2.6].map(function (v) { return v.toFixed(2); }).join(' ').replace(/(\S+) (\S+)/g, '$1,$2') }, clip);

  var fx = el('g', { 'class': 'fxl', 'pointer-events': 'none', 'stroke-linecap': 'round', 'stroke-linejoin': 'round', fill: 'none' });
  svg.insertBefore(fx, svg.querySelector('.sw') || null);

  var flashG = el('g', { opacity: 0, fill: '#ff1f3d', stroke: 'none' }, fx);
  [[34, 0.07], [22, 0.09], [12, 0.12]].forEach(function (c) { el('circle', { cx: MET.x, cy: MET.y, r: c[0], opacity: c[1] * 2 }, flashG); });
  var litG = el('g', { 'clip-path': 'url(#fxc)' }, fx);
  var lit = info.map(function (l) { return el('use', { href: l.href, fill: '#fff', stroke: 'none', opacity: 0 }, litG); });
  var beam = { wide: el('polyline', { opacity: 0 }, fx), mid: el('polyline', { opacity: 0 }, fx), core: el('polyline', { opacity: 0 }, fx) };
  var tA = el('path', { opacity: 0 }, fx), tB = el('path', { opacity: 0 }, fx);
  var orb = el('g', { opacity: 0 }, fx);
  var orbRing = el('circle', { r: 2.4, fill: 'none', 'stroke-width': 0.5 }, orb);
  var orbCore = el('circle', { r: 1, stroke: 'none' }, orb);
  var orbRays = el('path', { 'stroke-width': 0.45 }, orb);
  var charge = [];
  for (i = 0; i < 8; i++) charge.push(el('line', { 'stroke-width': 0.4, opacity: 0 }, fx));
  var NP = 44, parts = [];
  for (i = 0; i < NP; i++) parts.push(el('line', { 'stroke-width': 0.42, opacity: 0 }, fx));
  var ring1 = el('circle', { opacity: 0, 'stroke-width': 1 }, fx), ring2 = el('circle', { opacity: 0, 'stroke-width': 0.5 }, fx);
  var shards = [];
  for (i = 0; i < 8; i++) shards.push(el('polygon', { points: '-1,-0.5 1.2,0 -0.6,0.8', opacity: 0, stroke: 'none' }, fx));
  var burst = el('path', { opacity: 0, stroke: 'none' }, fx);

  var PAL = {
    normal: { wide: ['#8a63ff', 0.22, 6], mid: ['#b9a2ff', 0.55, 3], core: ['#ffffff', 1, 1.15], ta: ['#a98bff', 0.6, 0.55], tb: ['#ffffff', 1, 0.25], orb: '#c9b6ff', orbCore: '#ffffff', sparks: ['#ffffff', '#d9c9ff', '#ffd9a0'], lit: '#ffffff', ring: '#f1e8ff', shard: ['#8266c4', '#d2b8fa', '#ffe4d0'] },
    black: { wide: ['#ff1f3d', 0.3, 7], mid: ['#ff2a4a', 1, 3.8], core: ['#07020a', 1, 2], ta: ['#1a0208', 0.95, 0.75], tb: ['#ff3a55', 1, 0.3], orb: '#ff2a4a', orbCore: '#07020a', sparks: ['#ff2a4a', '#ffffff', '#1a0208'], lit: '#ff3a55', ring: '#ff2a4a', shard: ['#07020a', '#ff2a4a', '#3a0510'] }
  };

  // ---- one run ----
  function makeShot(kind, seed) {
    var r = rng(seed), pal = PAL[kind], shot = { kind: kind, pass: [], hit: [], shards: [] }, j;
    for (j = 0; j < 16; j++) {                   // sparks thrown off along the beam as its head passes
      var u = j / 15 * 0.96, p = pointAt(u), side = r() < 0.5 ? -1 : 1, sp = 8 + r() * 16;
      shot.pass.push({ t0: F + EXT * (1 - Math.sqrt(1 - u)), x: p.x, y: p.y, vx: nx * side * sp + dx * 6, vy: ny * side * sp + dy * 6, life: 0.3 + r() * 0.25, c: pal.sparks[j % 3] });
    }
    for (j = 0; j < 20; j++) {
      var a = r() * 6.2832, s2 = 14 + r() * 34;
      shot.hit.push({ t0: I, x: MET.x, y: MET.y, vx: Math.cos(a) * s2, vy: Math.sin(a) * s2, life: 0.45 + r() * 0.4, c: pal.sparks[j % 3] });
    }
    for (j = 0; j < 8; j++) shot.shards.push({ a: (j + r() * 0.8) / 8 * 6.2832, v: 12 + r() * 16, spin: (r() - 0.5) * 14, sc: 1.1 + r() * 1.1, c: pal.shard[j % 3] });
    shot.burstSeed = r() * 1000;
    return shot;
  }

  function bolt(a, b, segs, amp, rnd) {
    var d = 'M' + a.x.toFixed(2) + ' ' + a.y.toFixed(2), ddx = b.x - a.x, ddy = b.y - a.y, n = Math.hypot(ddx, ddy) || 1, px = -ddy / n, py = ddx / n, k;
    for (k = 1; k <= segs; k++) {
      var f = k / segs, jj = k === segs ? 0 : (rnd() - 0.5) * 2 * amp;
      d += 'L' + (a.x + ddx * f + px * jj).toFixed(2) + ' ' + (a.y + ddy * f + py * jj).toFixed(2);
    }
    return d;
  }
  function lightning(u0, u1, count) {              // thin jagged arcs around the visible part of the beam, some branching
    var d = '', k, rnd = Math.random, du = u1 - u0;
    if (du < 0.01) return '';
    for (k = 0; k < count; k++) {
      var u = u0 + rnd() * du, p = pointAt(u), side = rnd() < 0.5 ? -1 : 1, ang = (rnd() - 0.5) * 1.1;
      var ex0 = nx * side, ey0 = ny * side, ca = Math.cos(ang), sa = Math.sin(ang);
      var ex = ex0 * ca - ey0 * sa, ey = ex0 * sa + ey0 * ca, l = 3 + rnd() * 8;
      d += bolt(p, { x: p.x + ex * l, y: p.y + ey * l }, 4 + (rnd() * 3 | 0), 1, rnd);
      if (rnd() < 0.4) {
        var mid = { x: p.x + ex * l * 0.5, y: p.y + ey * l * 0.5 }, a2 = (rnd() < 0.5 ? -1 : 1) * 0.7, l2 = l * (0.35 + rnd() * 0.3);
        d += bolt(mid, { x: mid.x + (ex * Math.cos(a2) - ey * Math.sin(a2)) * l2, y: mid.y + (ex * Math.sin(a2) + ey * Math.cos(a2)) * l2 }, 3, 0.8, rnd);
      }
    }
    for (k = 0; k < 3; k++) {                      // arcs hugging the beam
      var ua = u0 + rnd() * du * 0.6, ub = Math.min(u1, ua + 0.08 + rnd() * 0.2), off = (0.7 + rnd() * 1.3) * (rnd() < 0.5 ? -1 : 1);
      var steps = Math.max(3, Math.round((ub - ua) * len / 3)), s;
      for (s = 0; s <= steps; s++) {
        var q = pointAt(ua + (ub - ua) * s / steps), o = off + (rnd() - 0.5) * 1.1;
        d += (s ? 'L' : 'M') + (q.x + nx * o).toFixed(2) + ' ' + (q.y + ny * o).toFixed(2);
      }
    }
    return d;
  }

  function styleShot(pal) {
    var map = { wide: pal.wide, mid: pal.mid, core: pal.core };
    for (var k in map) { beam[k].setAttribute('stroke', map[k][0]); beam[k].setAttribute('stroke-width', map[k][2]); beam[k].dataset.o = map[k][1]; }
    tA.setAttribute('stroke', pal.ta[0]); tA.setAttribute('stroke-width', pal.ta[2]); tA.dataset.o = pal.ta[1];
    tB.setAttribute('stroke', pal.tb[0]); tB.setAttribute('stroke-width', pal.tb[2]); tB.dataset.o = pal.tb[1];
    orbRing.setAttribute('stroke', pal.orb); orbCore.setAttribute('fill', pal.orbCore); orbRays.setAttribute('stroke', pal.orb);
    ring1.setAttribute('stroke', pal.ring); ring2.setAttribute('stroke', pal.sparks[1]);
    lit.forEach(function (u) { u.setAttribute('fill', pal.lit); });
  }

  var shot, frame = 0, idleDone = false;

  function setPart(line, p, t) {
    var tau = (t - p.t0) / 1000;
    if (tau < 0 || tau > p.life) { line.setAttribute('opacity', 0); return; }
    var x = p.x + p.vx * tau, y = p.y + p.vy * tau + 14 * tau * tau, vy = p.vy + 28 * tau;
    line.setAttribute('x1', x.toFixed(2)); line.setAttribute('y1', y.toFixed(2));
    line.setAttribute('x2', (x - p.vx * 0.045).toFixed(2)); line.setAttribute('y2', (y - vy * 0.045).toFixed(2));
    line.setAttribute('stroke', p.c);
    line.setAttribute('opacity', (1 - tau / p.life).toFixed(2));
  }

  // everything on screen is a function of t (ms since the start of the run)
  function render(t, regen) {
    var pal = PAL[shot.kind], k;

    // meteor: rests in place, trembles while charging, is gone from the hit on (its replacement is the CSS idle loop, see leave())
    var mx = 0, my = 0, mo = 1;
    if (t >= I) mo = 0;
    else if (t >= F - CHARGE) { var tr = Math.min(1, (t - F + CHARGE) / CHARGE); mx = (hash(t | 0, 1) - 0.5) * 0.25 * tr; my = (hash(t | 0, 2) - 0.5) * 0.25 * tr; }
    meteor.style.opacity = mo;
    meteor.style.transform = 'translate(' + mx.toFixed(2) + 'px,' + my.toFixed(2) + 'px)';

    // the lower meteor starts its fall (a full loop into the hole) the moment the beam hits; the upper one stays gone until the
    // lower one's loop is over, then both spawn together at the colon (see meteorsResume)
    if (t >= I && !logo.classList.contains('go1')) { logo.classList.add('go1'); meteor2.addEventListener('animationend', meteorsResume); resumeTimer = setTimeout(meteorsResume, 12500); }
    else if (t < I && logo.classList.contains('go1')) { logo.classList.remove('go1'); meteor2.removeEventListener('animationend', meteorsResume); clearTimeout(resumeTimer); }

    var quiet = t < F - CHARGE;                   // the word is whole and nothing moves
    if (quiet && idleDone) return;
    idleDone = quiet;

    // the carve: the whole word is shown to the right of the beam head; the cut pieces take over behind it
    var uh = t >= F ? carve((t - F) / EXT) : 0;
    cwRect.setAttribute('x', (t < F ? -60 : t >= I ? 400 : pointAt(uh).x).toFixed(2));
    for (k = 0; k < info.length; k++) {
      var p = t > F + EXT * info[k].done ? ease.out((t - F - EXT * info[k].done) / 220) : 0;
      var tf = 'translate(' + (SLIDE[0] * p).toFixed(3) + 'px,' + (SLIDE[1] * p).toFixed(3) + 'px)';
      for (var q = 0; q < info[k].pieces.length; q++) info[k].pieces[q].style.transform = tf;
    }

    // the beam
    var ut = t > I + KEEP ? ease.inn((t - I - KEEP) / RETRACT) : 0;
    var live = t >= F && t < I + KEEP + RETRACT && uh > ut;
    if (live) {
      var pts = span(ut, uh), flick = 0.85 + 0.15 * hash(frame, 3);
      for (k in beam) { beam[k].setAttribute('points', pts); beam[k].setAttribute('opacity', (beam[k].dataset.o * (k === 'core' ? 1 : flick)).toFixed(2)); }
      if (regen) { tA.setAttribute('d', lightning(ut, uh, 9)); tB.setAttribute('d', tA.getAttribute('d')); }
      tA.setAttribute('opacity', tA.dataset.o); tB.setAttribute('opacity', tB.dataset.o);
    } else {
      for (k in beam) beam[k].setAttribute('opacity', 0);
      tA.setAttribute('opacity', 0); tB.setAttribute('opacity', 0);
    }

    // emitter: rings in while charging, flares as it fires, fades after
    var eo = 0, er = 0;
    if (t >= F - CHARGE && t < F) { er = (t - F + CHARGE) / CHARGE; eo = 0.4 + 0.6 * er; }
    else if (t >= F && t < F + 420) { er = 1 + 0.5 * (1 - (t - F) / 420); eo = 1 - (t - F) / 420; }
    orb.setAttribute('opacity', eo.toFixed(2));
    if (eo > 0) {
      orb.setAttribute('transform', 'translate(' + A.x + ' ' + A.y.toFixed(2) + ')');
      orbRing.setAttribute('r', (t < F ? 4 - 2.8 * er : 1.2 + (t - F) / 420 * 2.2).toFixed(2));
      orbCore.setAttribute('r', (0.35 + 0.75 * Math.min(1.3, er)).toFixed(2));
      var ray = 2 + 2.6 * Math.min(1.3, er), rot = t * 0.004, d = '';
      for (k = 0; k < 4; k++) { var ra = rot + k * 1.5708; d += 'M' + (Math.cos(ra) * 1.4).toFixed(2) + ' ' + (Math.sin(ra) * 1.4).toFixed(2) + 'L' + (Math.cos(ra) * (1.4 + ray)).toFixed(2) + ' ' + (Math.sin(ra) * (1.4 + ray)).toFixed(2); }
      orbRays.setAttribute('d', d);
    }
    for (k = 0; k < 8; k++) {                      // sparks drawn into the emitter
      var cl = charge[k];
      if (t >= F - CHARGE && t < F) {
        var pr = (t - F + CHARGE) / CHARGE, ph = (pr * 1.6 + k / 8) % 1, an = k * 0.785 + hash(k, 5) * 0.6, r0 = 7 * (1 - ph) + 0.8;
        cl.setAttribute('x1', (A.x + Math.cos(an) * r0).toFixed(2)); cl.setAttribute('y1', (A.y + Math.sin(an) * r0).toFixed(2));
        cl.setAttribute('x2', (A.x + Math.cos(an) * (r0 + 1.3)).toFixed(2)); cl.setAttribute('y2', (A.y + Math.sin(an) * (r0 + 1.3)).toFixed(2));
        cl.setAttribute('stroke', pal.sparks[k % 3]); cl.setAttribute('opacity', 0.9);
      } else cl.setAttribute('opacity', 0);
    }

    // letters flash white (clipped to the glyphs along the beam) as the head passes
    for (k = 0; k < info.length; k++) {
      var tp = F + EXT * (1 - Math.sqrt(1 - info[k].u)), a = t >= tp ? Math.exp(-(t - tp) / 120) * 0.85 : 0;
      if (t >= I && t < I + 200) a = Math.max(a, 0.5 * (1 - (t - I) / 200));
      lit[k].setAttribute('opacity', a > 0.02 ? a.toFixed(2) : 0);
    }

    // sparks and the explosion
    var ps = shot.pass.concat(shot.hit), pi;
    for (pi = 0; pi < NP; pi++) { if (ps[pi]) setPart(parts[pi], ps[pi], t); else parts[pi].setAttribute('opacity', 0); }
    var hp = (t - I) / AFTER;
    if (hp >= 0 && hp < 1) {
      var re = ease.out(hp), hp2 = Math.max(0, hp - 0.12) / 0.88;
      ring1.setAttribute('cx', MET.x); ring1.setAttribute('cy', MET.y); ring1.setAttribute('r', (1.5 + 12 * re).toFixed(2)); ring1.setAttribute('opacity', (1 - hp).toFixed(2)); ring1.setAttribute('stroke-width', (1.2 * (1 - hp) + 0.2).toFixed(2));
      ring2.setAttribute('cx', MET.x); ring2.setAttribute('cy', MET.y); ring2.setAttribute('r', (1 + 8 * ease.out(hp2)).toFixed(2)); ring2.setAttribute('opacity', hp > 0.12 ? (1 - hp2).toFixed(2) : 0);
      for (k = 0; k < shards.length; k++) {
        var sh = shot.shards[k], tau = hp * AFTER / 1000, dist = sh.v * tau * (1 - tau * 0.5);
        shards[k].setAttribute('transform', 'translate(' + (MET.x + Math.cos(sh.a) * dist).toFixed(2) + ' ' + (MET.y + Math.sin(sh.a) * dist + 6 * tau * tau).toFixed(2) + ') rotate(' + ((sh.a + sh.spin * tau) * 57.3).toFixed(0) + ') scale(' + (sh.sc * (1 - hp * 0.7)).toFixed(2) + ')');
        shards[k].setAttribute('fill', sh.c); shards[k].setAttribute('opacity', hp < 0.8 ? 1 : ((1 - hp) / 0.2).toFixed(2));
      }
    } else { ring1.setAttribute('opacity', 0); ring2.setAttribute('opacity', 0); for (k = 0; k < shards.length; k++) shards[k].setAttribute('opacity', 0); }

    // impact flash at the meteor: a flat spiked star; the black flash adds a short crimson wash
    var ft = t - I, bo = 0, black = shot.kind === 'black', dur = black ? 260 : 140;
    if (ft >= 0 && ft < dur) {
      var fr = ft / dur, spikes = black ? 12 : 8, R1 = (black ? 20 : 9) * (0.5 + 0.5 * ease.out(fr * 2)), s = '';
      for (k = 0; k < spikes; k++) {
        var sa = k / spikes * 6.2832 + shot.burstSeed, w = 0.13, rl = R1 * (0.55 + 0.45 * hash(k, shot.burstSeed));
        s += 'M' + MET.x + ' ' + MET.y + 'L' + (MET.x + Math.cos(sa - w) * rl * 0.35).toFixed(2) + ' ' + (MET.y + Math.sin(sa - w) * rl * 0.35).toFixed(2) + 'L' + (MET.x + Math.cos(sa) * rl).toFixed(2) + ' ' + (MET.y + Math.sin(sa) * rl).toFixed(2) + 'L' + (MET.x + Math.cos(sa + w) * rl * 0.35).toFixed(2) + ' ' + (MET.y + Math.sin(sa + w) * rl * 0.35).toFixed(2) + 'Z';
      }
      burst.setAttribute('d', s); burst.setAttribute('fill', black ? (fr < 0.5 ? '#07020a' : '#ff2a4a') : '#ffffff'); bo = 1 - fr * 0.6;
    }
    burst.setAttribute('opacity', bo.toFixed(2));
    flashG.setAttribute('opacity', black && ft >= 0 && ft < 180 ? (1 - ft / 180).toFixed(2) : 0);
  }

  // ---- run control ----
  var waiting = false, acc = 0, last = 0, running = false, visible = true, paused = false, done = false, replayTimer = 0;

  var resumeTimer = 0;
  function meteorsResume(e) {                     // the lower meteor's first loop has ended: the pair idles together from here
    if (e && e.animationName !== 'fallL0') return;
    meteor2.removeEventListener('animationend', meteorsResume); clearTimeout(resumeTimer);
    meteor.style.opacity = ''; meteor.style.transform = '';
    logo.classList.remove('mrest');
  }
  function enter(kind) {                          // the whole word, a still meteor, nothing else
    root.classList.add('fxcarve');
    logo.classList.add('fx', 'mrest');
    logo.classList.remove('go1');
    shot = makeShot(kind, (Math.random() * 1e9) | 0);
    styleShot(PAL[kind]);
    idleDone = false; frame = 0; acc = 0; done = false;
    render(0, true);
  }
  function leave() {                              // the finished, cut logo: back to the plain static markup, nothing running
    done = true; running = false;
    cwRect.setAttribute('x', 400);
    info.forEach(function (l) { l.pieces.forEach(function (p) { p.style.transform = ''; }); });
    logo.classList.remove('fx');
    root.classList.remove('fxcarve');
    [beam.wide, beam.mid, beam.core, tA, tB, orb, ring1, ring2, burst, flashG].forEach(function (n) { n.setAttribute('opacity', 0); });
    lit.concat(parts, charge, shards).forEach(function (n) { n.setAttribute('opacity', 0); });
    if (REPLAY) replayTimer = setTimeout(function () { play(); }, 20000);
  }
  function tick(now) {
    if (!running) return;
    requestAnimationFrame(tick);
    if (now - last < FRAME_MS) return;
    acc += Math.min(now - last, 100); last = now;
    frame++;
    if (acc >= END) { render(END, true); leave(); return; }
    render(acc, frame % REGEN === 0);
  }
  function update() {
    var should = visible && !document.hidden && !paused && !done && !waiting;
    if (should && !running) { running = true; last = performance.now(); requestAnimationFrame(tick); }
    if (!should) running = false;
  }
  function play(kind) {
    clearTimeout(replayTimer);
    paused = false;
    enter(kind || (FORCE === 'black' || FORCE === 'normal' ? FORCE : (Math.random() < 0.125 ? 'black' : 'normal')));
    update();
  }

  if ('IntersectionObserver' in window) {
    new IntersectionObserver(function (e) { visible = e[0].isIntersecting; update(); }).observe(logo);
  }
  document.addEventListener('visibilitychange', update);
  window.logoReplay = function (kind) { play(kind === 'black' || kind === 'normal' ? kind : undefined); };
  // the carve starts once the sand intro (logo-sand.js) has finished, plus the short HOLD beat in the timeline
  if (window.logoSand && !window.logoSand.done) { waiting = true; enter('normal'); window.logoSand.onDone(function () { waiting = false; play(); }); } else play();

  if (DEBUG) {
    window.__logoFx = {
      at: function (kind, ms) {
        clearTimeout(replayTimer); paused = true; running = false;
        if (window.logoSand) window.logoSand.skip();
        waiting = false; enter(kind); idleDone = false; frame = 2; render(ms, true);
        return { F: F, I: I, END: END };
      }
    };
  }
})();
