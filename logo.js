(function () {
  var logo = document.querySelector('.logo');
  if (!logo) return;
  if (window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches) return;

  // idle animation (glint, meteors, bevel, sparkles) runs only while the logo is on screen in a visible tab
  var visible = true;
  function update() { logo.classList.toggle('run', visible && !document.hidden); }
  if ('IntersectionObserver' in window) {
    new IntersectionObserver(function (e) { visible = e[0].isIntersecting; update(); }).observe(logo);
  }
  document.addEventListener('visibilitychange', update);
  update();
})();
