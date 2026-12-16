(function () {
  var ranks = document.getElementById('products');
  var data = window.STORE_PRODUCTS;
  if (!ranks || !data || !data.length) return; // keep the static HTML fallback

  var cfg = window.TEBEX || {};
  var HEADLESS = 'https://headless.tebex.io/api/';
  var tebexLoad = null;

  // Tebex.js is only fetched when someone presses a buy button
  function loadTebex() {
    if (window.Tebex) return Promise.resolve();
    if (!tebexLoad) {
      tebexLoad = new Promise(function (ok, fail) {
        var s = document.createElement('script');
        s.src = 'https://js.tebex.io/v/1.js';
        s.onload = ok;
        s.onerror = function () { tebexLoad = null; fail(new Error('script')); };
        document.head.appendChild(s);
      });
    }
    return tebexLoad;
  }

  function api(path, body) {
    return fetch(HEADLESS + path, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
      body: JSON.stringify(body)
    }).then(function (r) {
      if (!r.ok) throw new Error('http ' + r.status);
      return r.json();
    });
  }

  function checkout(pkg, username) {
    var here = location.href.split('#')[0];
    var basket = { complete_url: here, cancel_url: here };
    if (username) basket.username = username;
    return Promise.all([loadTebex(), api('accounts/' + encodeURIComponent(cfg.token) + '/baskets', basket)]).then(function (r) {
      var data = r[1].data;
      return api('baskets/' + encodeURIComponent(data.ident) + '/packages', { package_id: pkg, quantity: 1 }).then(function () {
        try {
          window.Tebex.checkout.init({ ident: data.ident, theme: cfg.theme || 'default' });
          window.Tebex.checkout.launch();
        } catch (e) {
          if (data.links && /^https:\/\//.test(data.links.checkout)) location.href = data.links.checkout;
          else throw e;
        }
      });
    });
  }

  function setupBuy(wrap, button, pkg) {
    var msg = el('p', 'buy-msg');
    msg.setAttribute('role', 'status');
    var field = null;
    if (cfg.needsUsername) {
      field = el('input', 'buy-name');
      field.type = 'text';
      field.maxLength = 16;
      field.placeholder = 'Minecraft username';
      field.setAttribute('aria-label', 'Minecraft username');
      field.autocomplete = 'off';
      // a name typed on one card fills the others
      field.addEventListener('input', function () {
        ranks.querySelectorAll('.buy-name').forEach(function (f) { f.value = field.value; });
        ranks.querySelectorAll('.buy-msg').forEach(function (m) { m.textContent = ''; });
      });
      wrap.appendChild(field);
    }
    wrap.appendChild(msg);
    button.addEventListener('click', function () {
      msg.textContent = '';
      var name = field ? field.value.trim() : '';
      if (field && !/^[A-Za-z0-9_]{3,16}$/.test(name)) { msg.textContent = 'Enter your Minecraft username.'; field.focus(); return; }
      button.disabled = true;
      var label = button.textContent;
      button.textContent = 'Opening';
      checkout(pkg, name).catch(function () {
        msg.textContent = 'Checkout could not open. Try again later.';
      }).then(function () {
        button.disabled = false;
        button.textContent = label;
      });
    });
  }

  var KIND = { rank: 'Rank' };

  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text) n.textContent = text;
    return n;
  }

  function img(cls, src, w, h, alt) {
    var i = el('img', cls);
    i.src = src; i.alt = alt;
    if (w) i.width = w;
    i.height = h;
    return i;
  }

  ranks.textContent = '';
  data.forEach(function (p) {
    var isRank = p.kind === 'rank';
    var card = el('article', 'product');
    card.id = p.id;
    if (p.tier) card.style.setProperty('--tier', p.tier);

    if (isRank) {
      var art = el('div', 'art');
      art.appendChild(img('emb', '../assets/ranks/' + p.art + '-emblem.png', 40, 40, ''));
      var h = el('h3');
      h.appendChild(img('pill', '../assets/ranks/' + p.art + '-pill.png', 0, 9, p.art + '-pill'));
      art.appendChild(h);
      card.appendChild(art);
    } else {
      card.appendChild(el('h3', '', p.name));
    }

    var kind = el('p', 'kind');
    kind.appendChild(el('b', '', KIND[p.kind] || 'Item'));
    kind.appendChild(document.createTextNode(p.type));
    card.appendChild(kind);

    var ul = el('ul', 'perks');
    p.perks.forEach(function (perk) { ul.appendChild(el('li', '', perk)); });
    card.appendChild(ul);

    var buy = el('div', 'buy');
    var price = el('p', 'price');
    price.appendChild(el('small', '', 'Price'));
    price.appendChild(document.createTextNode(p.price));
    buy.appendChild(price);

    var url = (p.checkout || '').trim();
    var pkg = (p.package || '').trim();
    var b;
    if (cfg.token && pkg) {
      b = el('button', 'btn primary', 'Buy');
      b.type = 'button';
      setupBuy(buy, b, pkg);
    } else if (/^https:\/\//i.test(url)) {
      b = el('a', 'btn primary', 'Buy');
      b.href = url;
      b.rel = 'noopener';
    } else {
      b = el('button', 'btn ghost', 'Coming soon');
      b.type = 'button';
      b.disabled = true;
    }
    buy.appendChild(b);
    card.appendChild(buy);
    ranks.appendChild(card);
  });
})();
