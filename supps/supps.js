/* Hero pills lean toward the pointer. Mouse only, off with reduced motion. */
(function () {
  'use strict';
  var hero = document.querySelector('.s-hero');
  var pills = document.querySelector('.s-pills');
  if (!hero || !pills || !matchMedia('(hover: hover) and (pointer: fine)').matches ||
      matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  hero.addEventListener('pointermove', function (e) {
    var r = hero.getBoundingClientRect();
    pills.style.setProperty('--px', ((e.clientX - r.left) / r.width * 2 - 1).toFixed(3));
    pills.style.setProperty('--py', ((e.clientY - r.top) / r.height * 2 - 1).toFixed(3));
  });
})();
