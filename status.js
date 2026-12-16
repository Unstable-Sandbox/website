(function () {
  // Player count for the home page. Point STATUS_URL at your own endpoint to stop using mcstatus.io.
  // The endpoint must return JSON like { "online": true, "players": { "online": 12 } }.
  var STATUS_URL = 'https://api.mcstatus.io/v2/status/java/unstablesandbox.com';
  var REFRESH_MS = 60000;
  var TIMEOUT_MS = 5000;

  var cell = document.getElementById('online');
  if (!cell || !window.fetch) return;
  var out = cell.querySelector('strong');
  var timer = 0;

  function show(text) {
    if (text === null) { cell.hidden = true; return; }
    out.textContent = text;
    cell.hidden = false;
  }

  function update() {
    var ctl = window.AbortController ? new AbortController() : null;
    var guard = setTimeout(function () { if (ctl) ctl.abort(); }, TIMEOUT_MS);
    return fetch(STATUS_URL, { cache: 'no-store', credentials: 'omit', referrerPolicy: 'no-referrer', signal: ctl ? ctl.signal : undefined })
      .then(function (r) { if (!r.ok) throw new Error('http'); return r.json(); })
      .then(function (d) {
        if (d && d.online === true && d.players && typeof d.players.online === 'number') show(d.players.online + ' online');
        else if (d && d.online === false) show('Server offline');
        else show(null);
      })
      .catch(function () { show(null); })
      .then(function () { clearTimeout(guard); });
  }

  var running = false;
  function loop() {
    clearTimeout(timer);
    if (document.hidden || running) return;
    running = true;
    update().then(function () {
      running = false;
      if (!document.hidden) timer = setTimeout(loop, REFRESH_MS);
    });
  }

  document.addEventListener('visibilitychange', function () {
    if (document.hidden) clearTimeout(timer); else loop();
  });
  if (document.readyState === 'complete') loop();
  else window.addEventListener('load', loop);
})();
