// Map pictures: a thumbnail zooms open into a dialog. Without dialog support the link opens the picture itself.
(function () {
  var dlg = document.querySelector('dialog.lightbox');
  if (!dlg || !dlg.showModal) return;
  var img = dlg.querySelector('img');
  var btn = dlg.querySelector('[data-close]');
  var links = Array.prototype.slice.call(document.querySelectorAll('.gallery a'));
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)');
  var bd, cur = -1, closing = false, token = 0;
  var EASE = 'cubic-bezier(.2,.7,.2,1)';
  var OPEN_MS = 300, CLOSE_MS = 240;

  function thumb(i) { return links[i].querySelector('img'); }

  function show(i) {
    var t = thumb(i), mine = ++token;
    cur = i;
    img.style.setProperty('--ar', t.getAttribute('width') + ' / ' + t.getAttribute('height'));
    var stem = links[i].getAttribute('href').split('/').pop().replace(/\.[^.]+$/, '');
    img.alt = stem;
    dlg.setAttribute('aria-label', stem);
    img.src = t.currentSrc || t.src;
    var big = new Image();
    big.onload = function () {
      if (mine !== token) return;
      img.style.setProperty('--ar', big.naturalWidth + ' / ' + big.naturalHeight);
      img.src = big.src;
    };
    big.src = links[i].href;
  }

  function fromRect() {
    var r = links[cur].getBoundingClientRect();
    var vis = r.bottom > 0 && r.top < innerHeight && r.right > 0 && r.left < innerWidth;
    return vis ? r : null;
  }

  function zoom(from, to, opening) {
    var ms = opening ? OPEN_MS : CLOSE_MS, anims = [];
    var opt = { duration: ms, easing: opening ? EASE : 'cubic-bezier(.5,0,.8,.4)', fill: 'forwards' };
    var fade = function (a, b) { return [{ opacity: a }, { opacity: b }]; };
    if (reduce.matches) {
      opt.duration = 150; opt.easing = 'linear';
      anims.push(img.animate(opening ? fade(0, 1) : fade(1, 0), opt));
    } else if (from) {
      var s = from.width / to.width;
      var f = 'translate(' + (from.left - to.left) + 'px,' + (from.top - to.top) + 'px) scale(' + s + ')';
      anims.push(img.animate(opening ? [{ transform: f }, { transform: 'none' }] : [{ transform: 'none' }, { transform: f }], opt));
    } else {
      var c = 'scale(.9)';
      anims.push(img.animate(opening ? [{ transform: c, opacity: 0 }, { transform: 'none', opacity: 1 }] : [{ transform: 'none', opacity: 1 }, { transform: c, opacity: 0 }], opt));
    }
    anims.push(btn.animate(opening ? fade(0, 1) : fade(1, 0), opt));
    try { anims.push(bd = dlg.animate(opening ? fade(0, 1) : fade(1, 0), { duration: opt.duration, easing: 'linear', fill: 'forwards', pseudoElement: '::backdrop' })); } catch (e) {}
    var done = Promise.all(anims.map(function (a) { return a.finished.catch(function () {}); }));
    return Promise.race([done, new Promise(function (r) { setTimeout(r, opt.duration + 150); })]);
  }

  function open(i) {
    closing = false;
    links[i].focus({ preventScroll: true });
    dlg.showModal();
    show(i);
    var from = fromRect(), to = img.getBoundingClientRect();
    zoom(from, to, true).then(function () {
      if (closing) return;
      dlg.getAnimations({ subtree: true }).forEach(function (a) { a.cancel(); });
    });
  }

  function close() {
    if (closing || !dlg.open) return;
    closing = true;
    zoom(fromRect(), img.getBoundingClientRect(), false).then(function () {
      dlg.close();
    });
  }

  function step(d) {
    if (closing) return;
    show((cur + d + links.length) % links.length);
  }

  links.forEach(function (a, i) {
    a.addEventListener('click', function (e) {
      e.preventDefault();
      open(i);
    });
  });
  dlg.addEventListener('click', function (e) {
    if (e.target.closest('[data-close]')) return close();
    if (e.target === img) return;
    close();
  });
  dlg.addEventListener('cancel', function (e) { e.preventDefault(); close(); });
  dlg.addEventListener('keydown', function (e) {
    if (e.key === 'ArrowLeft') { step(-1); e.preventDefault(); }
    else if (e.key === 'ArrowRight') { step(1); e.preventDefault(); }
  });
  dlg.addEventListener('close', function () {
    token++;
    if (bd) bd.cancel();
    dlg.getAnimations({ subtree: true }).forEach(function (a) { a.cancel(); });
    img.removeAttribute('src');
    links[cur].focus({ preventScroll: true });
  });
})();
