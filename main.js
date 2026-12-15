(function () {
  var buttons = document.querySelectorAll('.copy');

  function fallbackCopy(text) {
    var t = document.createElement('textarea');
    t.value = text;
    t.setAttribute('readonly', '');
    t.style.position = 'fixed';
    t.style.opacity = '0';
    document.body.appendChild(t);
    t.select();
    var ok = false;
    try { ok = document.execCommand('copy'); } catch (e) {}
    document.body.removeChild(t);
    return ok;
  }

  function copy(text) {
    if (navigator.clipboard && window.isSecureContext) {
      return navigator.clipboard.writeText(text).then(function () { return true; }, function () { return fallbackCopy(text); });
    }
    return Promise.resolve(fallbackCopy(text));
  }

  buttons.forEach(function (btn) {
    var label = btn.querySelector('[data-label]');
    var original = label ? label.textContent : '';
    var timer;
    btn.addEventListener('click', function () {
      copy(btn.getAttribute('data-copy')).then(function (ok) {
        if (!label) return;
        label.textContent = ok ? 'Copied!' : 'Press Ctrl+C';
        btn.classList.toggle('done', ok);
        clearTimeout(timer);
        timer = setTimeout(function () {
          label.textContent = original;
          btn.classList.remove('done');
        }, 1800);
      });
    });
  });

  // A link to the page you are already on scrolls to the top instead of reloading.
  document.addEventListener('click', function (e) {
    if (e.defaultPrevented || e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    var a = e.target.closest && e.target.closest('a[href]');
    if (!a || a.target) return;
    var u = new URL(a.href, location.href);
    if (u.origin !== location.origin || u.hash) return;
    var norm = function (p) { return p.replace(/index\.html$/, ''); };
    if (norm(u.pathname) !== norm(location.pathname)) return;
    e.preventDefault();
    window.scrollTo({ top: 0, behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
    if (location.hash) history.replaceState(null, '', location.pathname + location.search);
  });

  // Nav marker: slides to the current page, the section in view on home, or the hovered link.
  var nav = document.querySelector('.top nav');
  if (nav) {
    var links = [].slice.call(nav.querySelectorAll('a'));
    var ind = document.createElement('span');
    ind.className = 'nav-ind';
    ind.setAttribute('aria-hidden', 'true');
    nav.appendChild(ind);
    nav.classList.add('has-ind');
    var current = nav.querySelector('a[aria-current]');
    var onHome = !!document.getElementById('modes');
    var hovered = null;
    var first = true;

    function place(a) {
      if (!a) { ind.style.opacity = '0'; return; }
      ind.style.opacity = '1';
      ind.style.width = a.offsetWidth + 'px';
      ind.style.transform = 'translateX(' + a.offsetLeft + 'px)';
    }
    function setCurrent(a) {
      if (a === current) return;
      links.forEach(function (l) { l.removeAttribute('aria-current'); });
      if (a) a.setAttribute('aria-current', onHome ? 'location' : 'page');
      current = a;
      if (!hovered) place(current);
    }
    function sync() {
      if (!onHome) return;
      var y = 120, pick = links[0], best = -1e9;
      links.forEach(function (l) {
        var h = l.getAttribute('href');
        if (h && h.charAt(0) === '#' && h.length > 1) {
          var sec = document.getElementById(h.slice(1));
          var t = sec && sec.getBoundingClientRect().top;
          if (sec && t <= y && t > best) { best = t; pick = l; }
        }
      });
      setCurrent(pick);
    }
    links.forEach(function (l) {
      l.addEventListener('mouseenter', function () { hovered = l; place(l); });
      l.addEventListener('mouseleave', function () { hovered = null; place(current); });
      l.addEventListener('focus', function () { place(l); });
      l.addEventListener('blur', function () { place(current); });
      l.addEventListener('click', function () {
        var h = l.getAttribute('href');
        if (onHome && h && (h.charAt(0) === '#' || h === './')) setCurrent(l);
      });
    });
    var ticking = false;
    window.addEventListener('scroll', function () {
      if (ticking) return;
      ticking = true;
      requestAnimationFrame(function () { ticking = false; sync(); });
    }, { passive: true });
    window.addEventListener('resize', function () { place(hovered || current); });
    // first placement without animation
    ind.style.transition = 'none';
    sync();
    place(current);
    ind.offsetWidth;
    ind.style.transition = '';
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(function () { place(hovered || current); });
  }
})();
