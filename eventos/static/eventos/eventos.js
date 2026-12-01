const loader = document.getElementById('entrada');
const root = document.documentElement;
const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');

if (root.classList.contains('loading')) {
  const hero = document.querySelector('.hero-image');
  let finished = false;
  const deadline = setTimeout(reveal, 4800);

  function reveal() {
    if (finished) return;
    finished = true;
    clearTimeout(deadline);
    clearTimeout(window.eventsLoaderFallback);
    document.removeEventListener('keydown', skipLoader);
    loader.classList.add('is-leaving');
    root.classList.remove('loading');
    if (!reducedMotion.matches && window.scrollY < 80) root.classList.add('hero-enter');
    setTimeout(() => loader.remove(), 650);
  }

  function skipLoader(event) {
    if (event.key === 'Escape') reveal();
  }

  const minimum = new Promise(resolve => setTimeout(resolve, 4000));
  const imageReady = hero?.decode ? hero.decode().catch(() => {}) : Promise.resolve();
  Promise.all([minimum, imageReady]).then(reveal);
  document.addEventListener('keydown', skipLoader);
}

const service = document.querySelector('#quote-form select[name="servicio"]');
document.querySelectorAll('[data-service]').forEach(link => {
  link.addEventListener('click', () => {
    service.value = link.dataset.service;
  });
});

const result = document.getElementById('quote-result');
if (result) {
  const form = document.getElementById('quote-form');
  form.addEventListener('submit', event => {
    event.preventDefault();
    result.textContent = 'Prueba completada. No se envió ni se guardó ninguna solicitud.';
  });
  form.addEventListener('input', () => {
    result.textContent = '';
  });
  document.getElementById('quote-submit').disabled = false;
}

const header = document.querySelector('.header');
const announcement = document.querySelector('.announcement');

function updateHeader() {
  const offset = announcement ? -announcement.getBoundingClientRect().bottom : window.scrollY;
  header.classList.toggle('is-scrolled', offset >= 24);
}

window.addEventListener('scroll', updateHeader, { passive: true });
window.addEventListener('resize', updateHeader);
window.addEventListener('pageshow', updateHeader);
updateHeader();

const snacksTrack = document.getElementById('snacks-track');
const snackControls = document.getElementById('snack-controls');
const previousSnack = document.getElementById('snack-prev');
const nextSnack = document.getElementById('snack-next');

if (snacksTrack) {
  const cards = [...snacksTrack.children];
  let stops = [];
  let activeIndex = -1;
  let destinationIndex = null;
  let frameId = null;

  function updateCarousel() {
    const scroll = snacksTrack.scrollLeft;
    const closestIndex = stops.reduce((closest, stop, index) =>
      Math.abs(stop - scroll) < Math.abs(stops[closest] - scroll) ? index : closest, 0);
    if (activeIndex !== closestIndex) {
      cards[activeIndex]?.classList.remove('snack-current');
      cards[closestIndex].classList.add('snack-current');
      activeIndex = closestIndex;
    }
    const buttonPosition = destinationIndex === null ? scroll : stops[destinationIndex];
    previousSnack.setAttribute('aria-disabled', String(buttonPosition <= 1));
    nextSnack.setAttribute('aria-disabled', String(buttonPosition >= stops.at(-1) - 1));
  }

  function stopArrowAnimation() {
    if (frameId === null) return;
    cancelAnimationFrame(frameId);
    frameId = null;
    destinationIndex = null;
    snacksTrack.classList.remove('snacks-animating');
    updateCarousel();
  }

  function measureCarousel() {
    stopArrowAnimation();
    const maxScroll = Math.max(0, snacksTrack.scrollWidth - snacksTrack.clientWidth);
    const firstLeft = cards[0].getBoundingClientRect().left;
    // Align the last card with the right edge, matching its native snap point.
    stops = cards.map((card, index) => index === cards.length - 1
      ? maxScroll
      : Math.min(maxScroll, card.getBoundingClientRect().left - firstLeft));
    snackControls.hidden = maxScroll <= 1;
    snacksTrack.classList.toggle('snacks-scrollable', maxScroll > 1);
    updateCarousel();
  }

  function moveSnacks(direction, button) {
    if (button.getAttribute('aria-disabled') === 'true') return;
    const target = Math.max(0, Math.min(stops.length - 1, (destinationIndex ?? activeIndex) + direction));
    const end = stops[target];
    if (frameId !== null) cancelAnimationFrame(frameId);
    const start = snacksTrack.scrollLeft;
    const distance = end - start;
    const duration = reducedMotion.matches
      ? 320
      : Math.min(680, Math.max(440, Math.abs(distance) * .7));
    let startedAt;
    destinationIndex = target;
    snacksTrack.classList.add('snacks-animating');
    updateCarousel();

    function animate(now) {
      startedAt ??= now;
      const progress = Math.min(1, (now - startedAt) / duration);
      const eased = progress ** 2 * (3 - 2 * progress);
      snacksTrack.scrollLeft = start + distance * eased;
      if (progress < 1) {
        frameId = requestAnimationFrame(animate);
      } else {
        stopArrowAnimation();
      }
    }
    frameId = requestAnimationFrame(animate);
  }

  previousSnack.addEventListener('click', () => moveSnacks(-1, previousSnack));
  nextSnack.addEventListener('click', () => moveSnacks(1, nextSnack));
  snacksTrack.addEventListener('scroll', updateCarousel, { passive: true });
  snacksTrack.addEventListener('pointerdown', stopArrowAnimation, { passive: true });
  snacksTrack.addEventListener('wheel', stopArrowAnimation, { passive: true });
  snacksTrack.addEventListener('keydown', event => {
    if (event.target !== snacksTrack || snackControls.hidden) return;
    if (event.key !== 'ArrowLeft' && event.key !== 'ArrowRight') return;
    event.preventDefault();
    const forward = event.key === 'ArrowRight';
    moveSnacks(forward ? 1 : -1, forward ? nextSnack : previousSnack);
  });
  window.addEventListener('resize', measureCarousel);
  measureCarousel();
}

if ('IntersectionObserver' in window) {
  function showOnScroll(element) {
    element.classList.remove('reveal-pending');
    element.classList.add('reveal-visible');
    revealObserver.unobserve(element);
  }

  const revealObserver = new IntersectionObserver(entries => {
    for (const entry of entries) {
      if (entry.isIntersecting) showOnScroll(entry.target);
    }
  }, { rootMargin: '0px 0px -8% 0px' });

  const scrollElements = document.querySelectorAll(
    '[data-reveal], .section-heading > p, .snacks, .snack-controls, .coffee-photo, .care-photo, .feature-copy > p, .feature-copy > a, .extras-list, .quote form'
  );
  for (const element of scrollElements) {
    if (element.hidden || element.getBoundingClientRect().top < window.innerHeight) continue;
    element.classList.add('reveal-pending');
    revealObserver.observe(element);
    element.addEventListener('focusin', () => {
      element.classList.remove('reveal-pending', 'reveal-visible');
      revealObserver.unobserve(element);
    }, { once: true });
  }
}
