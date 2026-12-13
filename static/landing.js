(() => {
  const toggle = document.querySelector('#toggle');
  const menu = document.querySelector('#menu');
  const compact = matchMedia('(max-width:880px)');
  function setMenu(open) {
    menu.hidden = compact.matches && !open;
    toggle.setAttribute('aria-expanded', String(open));
  }
  setMenu(false);
  toggle.hidden = false;
  compact.addEventListener('change', () => setMenu(false));
  toggle.addEventListener('click', () => setMenu(menu.hidden));
  document.addEventListener('click', event => {
    if (!toggle.contains(event.target)) setMenu(false);
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && compact.matches && !menu.hidden) {
      setMenu(false);
      toggle.focus();
    }
  });

  const demo = document.querySelector('.demo');
  const fields = [...demo.querySelectorAll('input[type=range]')];
  const score = document.querySelector('#score');
  const format = new Intl.NumberFormat('pt-BR', {minimumFractionDigits:2, maximumFractionDigits:2});
  function update() {
    let sum = 0;
    for (const field of fields) {
      field.nextElementSibling.textContent = field.value.replace('.', ',');
      sum += field.valueAsNumber * Number(field.dataset.peso) / Number(field.max);
    }
    score.textContent = format.format(sum);
  }
  demo.addEventListener('input', update);
  window.addEventListener('pageshow', update);
  update();
  document.documentElement.classList.add('ready');

  const reduce = matchMedia('(prefers-reduced-motion: reduce)');
  if (reduce.matches) return;
  if ('IntersectionObserver' in window) {
    const observer = new IntersectionObserver(entries => {
      for (const entry of entries) {
        if (entry.isIntersecting) {
          entry.target.classList.add('seen');
          observer.unobserve(entry.target);
        }
      }
    }, {threshold:0.12});
    document.querySelectorAll('[data-reveal]').forEach(node => observer.observe(node));
  }
  const hero = document.querySelector('.hero');
  const stage = hero.querySelector('.stage');
  hero.addEventListener('pointermove', event => {
    if (event.pointerType !== 'mouse' || reduce.matches) return;
    const rect = hero.getBoundingClientRect();
    stage.style.setProperty('--x', (event.clientX / rect.width - .5) * 14 + 'px');
    stage.style.setProperty('--y', -Math.max(0, (event.clientY - rect.top) / rect.height) * 7 + 'px');
  });
  hero.addEventListener('pointerleave', () => {
    stage.style.removeProperty('--x');
    stage.style.removeProperty('--y');
  });
})();
