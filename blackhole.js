/* Hero black hole: a small canvas 2D drawing (no libraries), in the style of a Gargantua render.
   A black shadow with a thin photon ring (the logo art's orange, gold, white and cyan), the disc seen
   nearly edge-on as a bright tapering band, its lensed far side arching over the top and a fainter arch
   below, warm haze fading into the page, a few small stars.
   Capped at 20 fps, paused while off screen or in a hidden tab, one still frame under prefers-reduced-motion.
   If anything fails the CSS fallback (.hole) stays visible. */
(function () {
  var TAU = 6.2832;
  var SPOT_SECONDS = 7;     // the hot spot runs once round: along the near band, then over the top arch
  var EMBERS = 16;          // small bright points travelling the same loop at their own speeds

  var cv = document.getElementById('bh');
  if (!cv || !cv.getContext) return;
  var ctx = cv.getContext('2d');
  if (!ctx) return;
  var hero = (cv.closest && cv.closest('.hero')) || cv.parentNode;
  var reduce = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;

  var S = 0, dpr = 1, stars = [], embers = [];
  var HR = parseFloat(cv.getAttribute('data-hole')) || 0.15; // shadow radius as a fraction of the canvas
  var TILT = -0.2;

  function seed() {
    var r = 7;
    function rnd() { r = (r * 16807) % 2147483647; return r / 2147483647; }
    stars = [];
    for (var i = 0; i < 18; i++) {
      stars.push({ a: rnd() * Math.PI * 2, d: 0.2 + rnd() * 0.28, s: 0.7 + rnd() * 1.0, p: rnd() * 6.28, f: 2 + rnd() * 2.5, c: rnd() < 0.3 ? '170,235,255' : '235,225,255' });
    }
    embers = [];
    for (var j = 0; j < EMBERS; j++) {
      embers.push({ off: rnd(), per: 6 + rnd() * 6, dir: j % 2 ? 1 : -1, lane: (rnd() - 0.5) * 0.5, r: 0.05 + rnd() * 0.06, w: rnd() < 0.4 });
    }
  }

  function size() {
    var w = cv.clientWidth || 460;
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    S = Math.min(Math.round(w * dpr), 1400);
    dpr = S / w;
    cv.width = S; cv.height = S;
  }

  // the disc: a flat band tapering to points, white hot in the middle, gold, orange, then red-brown at the ends
  function band(R, h, tips, alpha, grad) {
    var L = R * 5.2, t = R * 0.9;
    ctx.globalAlpha = alpha;
    ctx.fillStyle = grad;
    ctx.beginPath();
    ctx.moveTo(-L, 0);
    ctx.bezierCurveTo(-L * 0.5, -h * 0.1, -t * 2, -h, -t * 0.6, -h);
    ctx.lineTo(t * 0.6, -h);
    ctx.bezierCurveTo(t * 2, -h, L * 0.5, -h * 0.1, L, 0);
    ctx.bezierCurveTo(L * 0.5, h * 0.1, t * 2, h * 0.85, t * 0.6, h * 0.85);
    ctx.lineTo(-t * 0.6, h * 0.85);
    ctx.bezierCurveTo(-t * 2, h * 0.85, -L * 0.5, h * 0.1, -L, 0);
    ctx.closePath();
    ctx.fill();
    ctx.globalAlpha = 1;
  }

  // a point on the loop in the disc frame (x along the band, y across it): near band, then the far side over the top
  // u runs 0 to 2; the first half is the band in front, the second the arch behind
  function orbit(u, R, lane) {
    if (u < 1) return { x: R * 4.6 * (1 - 2 * u), y: R * (0.42 + lane * 0.2), near: true, k: Math.sin(Math.PI * u) };
    var v = u - 1, th = Math.PI + Math.PI * v;
    return { x: Math.cos(th) * R * (1.9 + lane * 0.5) * 1.45, y: Math.sin(th) * R * (1.9 + lane * 0.5), near: false, k: Math.sin(Math.PI * v) };
  }

  // embers and the hot spot, drawn in the tilted disc frame; far ones sit behind the shadow, near ones in front
  function travellers(c, R, T, near) {
    if (reduce) return;
    ctx.save();
    ctx.translate(c, c);
    ctx.rotate(TILT);
    for (var i = 0; i < embers.length; i++) {
      var e = embers[i];
      var ph = (T / e.per * e.dir + e.off) % 1; if (ph < 0) ph += 1;
      var p = orbit(ph * 2, R, e.lane);
      if (p.near !== near) continue;
      var side = near ? -p.x / (R * 4.6) : 0;           // left is the approaching side: brighter
      var a = Math.pow(p.k, 0.7) * (0.55 + 0.45 * side + (near ? 0 : 0.15));
      ctx.fillStyle = e.w ? 'rgba(255,248,235,' + a.toFixed(2) + ')' : 'rgba(255,196,120,' + a.toFixed(2) + ')';
      ctx.beginPath(); ctx.arc(p.x, p.y, Math.max(1.1 * dpr, R * e.r), 0, TAU); ctx.fill();
    }
    // the hot spot: flares as it crosses the left (approaching) side of the band
    var u = ((T / SPOT_SECONDS) % 1) * 2;
    var q = orbit(u, R, 0);
    if (q.near === near) {
      var d = near ? 0.5 - q.x / (R * 9.2) : 0.5;           // 1 on the far left, 0 on the far right
      var flare = Math.pow(q.k, 0.6) * (0.4 + 0.9 * d);
      var sg = ctx.createRadialGradient(q.x, q.y, 0, q.x, q.y, R * 0.9);
      sg.addColorStop(0, 'rgba(255,255,250,' + Math.min(1, flare).toFixed(2) + ')');
      sg.addColorStop(0.35, 'rgba(255,214,140,' + Math.min(0.9, flare * 0.8).toFixed(2) + ')');
      sg.addColorStop(1, 'rgba(255,140,70,0)');
      ctx.save();
      ctx.translate(q.x, q.y);
      ctx.scale(near ? 2.2 : 1.3, near ? 0.6 : 1);
      ctx.translate(-q.x, -q.y);
      ctx.fillStyle = sg;
      ctx.fillRect(q.x - R, q.y - R, R * 2, R * 2);
      ctx.restore();
    }
    ctx.restore();
  }

  function frame(t) {
    var c = S / 2, R = S * HR;
    var T = t / 1000;
    var breath = reduce ? 1 : 0.86 + 0.14 * Math.sin(T / 3.4 * TAU);
    var topA = reduce ? 1 : 0.78 + 0.22 * Math.sin(T / 5.5 * TAU);
    var lowA = reduce ? 0.4 : 0.28 + 0.22 * Math.sin(T / 6.7 * TAU + 2);
    var wob = reduce ? 1 : 1 + 0.05 * Math.sin(T / 3.1 * TAU) + 0.03 * Math.sin(T / 1.9 * TAU + 1);
    var grow = reduce ? 1 : 1 + 0.07 * Math.sin(T / 4.3 * TAU + 1);
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.clearRect(0, 0, S, S);

    // a large dim haze, warm near the hole and violet further out
    var gl = ctx.createRadialGradient(c, c, R, c, c, S * 0.5);
    gl.addColorStop(0, 'rgba(255,128,80,.2)');
    gl.addColorStop(0.2, 'rgba(190,90,120,.12)');
    gl.addColorStop(0.5, 'rgba(110,70,200,.06)');
    gl.addColorStop(1, 'rgba(60,40,170,0)');
    ctx.fillStyle = gl;
    ctx.fillRect(0, 0, S, S);

    for (var i = 0; i < stars.length; i++) {
      var s = stars[i], r0 = S * s.d;
      var tw = reduce ? 0.8 : 0.5 + 0.5 * Math.sin(T / s.f * TAU + s.p);
      ctx.fillStyle = 'rgba(' + s.c + ',' + tw.toFixed(2) + ')';
      ctx.beginPath(); ctx.arc(c + Math.cos(s.a) * r0, c + Math.sin(s.a) * r0 * 0.8, s.s * dpr, 0, 6.3); ctx.fill();
    }

    // the lensed far side of the disc: a thick arch over the top, a thinner fainter one below
    var ar = ctx.createRadialGradient(0, 0, R * 0.8, 0, 0, R * 2.7);
    ar.addColorStop(0, 'rgba(255,246,232,1)');
    ar.addColorStop(0.22, 'rgba(255,214,140,1)');
    ar.addColorStop(0.4, 'rgba(255,146,72,.92)');
    ar.addColorStop(0.66, 'rgba(196,64,50,.58)');
    ar.addColorStop(1, 'rgba(110,40,80,0)');
    ctx.fillStyle = ar;
    for (var half = 0; half < 2; half++) {
      ctx.save();
      ctx.translate(c, c);
      ctx.rotate(TILT);           // the cut lies along the band that covers it
      ctx.beginPath();
      if (half === 0) ctx.rect(-S, -S, S * 2, S + R * 0.42); else ctx.rect(-S, R * 0.42, S * 2, S);
      ctx.clip();
      ctx.globalAlpha = half === 0 ? topA : lowA;
      var sx = half === 0 ? 1.45 * grow : 1.12 * (2 - grow), sy = half === 0 ? wob * grow : 0.92 * (2 - wob);
      ctx.beginPath();
      ctx.save();
      ctx.scale(sx, sy);
      ctx.arc(0, 0, R * 2.7, 0, TAU);            // the outer edge is a stretched dome
      ctx.restore();
      ctx.arc(0, 0, R * 1.25, 0, TAU, true);     // the inner edge stays a true circle around the ring
      ctx.scale(sx, sy);                         // only the colour falloff is stretched
      ctx.fill('evenodd');
      ctx.restore();
    }

    travellers(c, R, T, false);

    // warm haze lying along the disc plane
    ctx.save();
    ctx.translate(c, c + R * 0.4);
    ctx.rotate(TILT);
    ctx.scale(1, 0.2);
    var hz = ctx.createRadialGradient(0, 0, R * 0.5, 0, 0, R * 6);
    hz.addColorStop(0, 'rgba(255,150,80,.5)');
    hz.addColorStop(1, 'rgba(160,60,60,0)');
    ctx.fillStyle = hz;
    ctx.fillRect(-R * 7, -R * 7, R * 14, R * 14);
    ctx.restore();

    // the shadow
    ctx.fillStyle = '#02010a';
    ctx.beginPath(); ctx.arc(c, c, R, 0, 6.2832); ctx.fill();
    // light from the disc's underside, filling the bottom of the shadow
    ctx.save();
    ctx.beginPath(); ctx.arc(c, c, R, 0, 6.2832); ctx.clip();
    var lo = ctx.createLinearGradient(0, c + R * 0.15, 0, c + R);
    lo.addColorStop(0, 'rgba(255,244,230,' + (0.95 * breath).toFixed(2) + ')');
    lo.addColorStop(0.5, 'rgba(255,196,130,' + (0.45 * breath).toFixed(2) + ')');
    lo.addColorStop(1, 'rgba(255,140,80,0)');
    ctx.fillStyle = lo;
    ctx.fillRect(c - R, c + R * 0.15, R * 2, R);
    ctx.restore();

    // photon ring hugging the shadow: orange outside, gold, white hot, cyan and indigo inside
    var bands = [[1.29, 'rgba(255,122,72,.95)', 0.075], [1.225, 'rgba(255,210,122,.95)', 0.07], [1.16, 'rgba(255,255,255,.97)', 0.095], [1.085, 'rgba(88,212,255,.95)', 0.07], [1.025, 'rgba(74,72,216,.95)', 0.065]];
    for (var k = 0; k < bands.length; k++) {
      ctx.globalAlpha = reduce ? 1 : 0.45 + 0.55 * (0.5 + 0.5 * Math.sin(T / (2.4 + k * 0.45) * TAU + k * 1.7));
      ctx.strokeStyle = bands[k][1];
      ctx.lineWidth = Math.max(1.2 * dpr, R * bands[k][2]);
      ctx.beginPath(); ctx.arc(c, c, R * bands[k][0], 0, 6.2832); ctx.stroke();
    }
    ctx.globalAlpha = 1;

    // the near side of the disc: a bright flat band across the lower part of the shadow, tilted
    ctx.save();
    ctx.translate(c, c + R * 0.42);
    ctx.rotate(TILT);
    var L = R * 5.2, h = R * 0.27;
    var shift = reduce ? 0 : Math.sin(T / 4 * TAU) * 0.1;
    var g = ctx.createLinearGradient(-L, 0, L, 0);
    g.addColorStop(0, 'rgba(120,34,28,0)');
    g.addColorStop(0.14, 'rgba(176,60,38,.8)');
    g.addColorStop(0.3, 'rgba(255,128,58,.95)');
    g.addColorStop(0.42 + shift * 0.3, 'rgba(255,206,128,1)');
    g.addColorStop(0.5 + shift, 'rgba(255,250,240,1)');
    g.addColorStop(0.58 + shift * 0.3, 'rgba(255,214,140,1)');
    g.addColorStop(0.72, 'rgba(255,140,64,.85)');
    g.addColorStop(0.88, 'rgba(150,46,38,.5)');
    g.addColorStop(1, 'rgba(110,34,30,0)');
    band(R, h * 2.2, 0, 0.3 * breath, g);   // soft outer
    band(R, h * 1.4, 0, 0.55 * breath, g);
    band(R, h, 0, 0.95 * breath, g);
    var core = ctx.createLinearGradient(-L * 0.7, 0, L * 0.7, 0);
    core.addColorStop(0, 'rgba(255,230,190,0)');
    core.addColorStop(0.5, 'rgba(255,255,255,1)');
    core.addColorStop(1, 'rgba(255,230,190,0)');
    band(R, h * 0.38, 0, breath, core);
    ctx.restore();
    travellers(c, R, T, true);
  }

  var running = false, visible = true, last = 0;
  function loop(t) {
    if (!running) return;
    requestAnimationFrame(loop);
    if (t - last < 50) return; // 20 fps
    last = t;
    frame(t);
  }
  function update() {
    var should = !reduce && visible && !document.hidden;
    if (should && !running) { running = true; requestAnimationFrame(loop); }
    if (!should) running = false;
  }

  try {
    seed(); size(); frame(6000);
    hero.classList.add('has-bh');
  } catch (e) { return; }

  if (!reduce) {
    if ('IntersectionObserver' in window) {
      new IntersectionObserver(function (e) { visible = e[0].isIntersecting; update(); }).observe(cv);
    }
    document.addEventListener('visibilitychange', update);
    update();
  }
  var rt;
  window.addEventListener('resize', function () {
    clearTimeout(rt);
    rt = setTimeout(function () { size(); frame(6000); }, 150);
  });
})();
