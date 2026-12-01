(() => {
  'use strict';
  const intro = document.getElementById('intro');
  const page = document.getElementById('page');
  const replay = document.getElementById('replay');
  const compact = document.getElementById('compact');
  const skip = document.getElementById('skip');
  const status = document.getElementById('status');
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
  let timers = [];
  let playing = false;
  let leaving = false;
  let version = 'compact';
  let generation = 0;

  function finish() {
    if (!playing) return;
    timers.forEach(clearTimeout);
    timers = [];
    playing = false;
    leaving = false;
    document.documentElement.classList.remove('intro-pending');
    intro.hidden = true;
    intro.className = 'intro';
    document.body.classList.remove('intro-active', 'preview-full-motion');
    page.inert = false;
    intro.setAttribute('aria-hidden', 'true');
    skip.tabIndex = -1;
    status.textContent = version === 'compact'
      ? 'Primero la animación de carga; después, la página.'
      : 'Caja ilustrada · vista previa completa de 8 segundos';
    (version === 'compact' ? compact : replay).focus({ preventScroll: true });
  }

  function reveal() {
    if (!playing || leaving) return;
    leaving = true;
    document.documentElement.classList.remove('intro-pending');
    intro.classList.add('is-leaving');
    page.classList.add('reveal');
    timers.push(setTimeout(finish, version === 'compact' ? 600 : 1000));
  }

  function contentReady() {
    const hero = page.querySelector('img');
    const imageReady = hero && typeof hero.decode === 'function'
      ? hero.decode().catch(() => {})
      : Promise.resolve();
    const fontsReady = document.fonts ? document.fonts.ready : Promise.resolve();
    return Promise.allSettled([imageReady, fontsReady]);
  }

  function play(mode = 'compact', manual = false) {
    if (playing) return;
    const currentGeneration = ++generation;
    version = mode;
    playing = true;
    leaving = false;
    let minimumElapsed = false;
    let ready = false;
    clearTimeout(window.kvIntroFallback);
    document.documentElement.classList.add('intro-pending');
    page.classList.remove('reveal');
    intro.className = mode === 'compact' ? 'intro intro-compact' : 'intro';
    intro.hidden = false;
    page.inert = true;
    intro.setAttribute('aria-hidden', 'false');
    skip.tabIndex = 0;
    skip.focus({ preventScroll: true });
    document.body.classList.add('intro-active');
    // Autoplay respects reduced motion; explicit previews opt into full motion.
    if (manual) document.body.classList.add('preview-full-motion');
    void intro.offsetWidth;
    intro.classList.add('is-playing');
    const attemptReveal = () => {
      if (playing && generation === currentGeneration && minimumElapsed && ready) reveal();
    };
    timers.push(setTimeout(() => {
      minimumElapsed = true;
      attemptReveal();
    }, mode === 'compact' ? 4000 : 7000));
    contentReady().then(() => {
      ready = true;
      attemptReveal();
    });
    // Slow or failed assets cannot keep the visitor behind the loader indefinitely.
    timers.push(setTimeout(reveal, 8000));
  }

  replay.hidden = false;
  compact.hidden = false;
  replay.addEventListener('click', () => play('box', true));
  compact.addEventListener('click', () => play('compact', true));
  skip.addEventListener('click', finish);
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape') finish();
  });
  reducedMotion.addEventListener('change', () => {
    if (playing) finish();
  });
  play();
})();
