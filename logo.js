(function () {
  var logo = document.querySelector('.logo');
  if (!logo) return;
  var reduce = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (reduce) return;

  // intro is a CSS animation that ends on the normal state, so a hidden tab or a failure leaves the full logo
  logo.classList.add('intro');
  setTimeout(function () { logo.classList.remove('intro'); }, 2200);

  // idle animation (glint, meteors, bevel, sparkles) runs only while the logo is on screen in a visible tab
  var visible = true;
  function update() { logo.classList.toggle('run', visible && !document.hidden); }
  if ('IntersectionObserver' in window) {
    new IntersectionObserver(function (e) { visible = e[0].isIntersecting; update(); }).observe(logo);
  }
  document.addEventListener('visibilitychange', update);
  update();
})();
