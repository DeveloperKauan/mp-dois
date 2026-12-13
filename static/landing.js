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
  const hero = document.querySelector('.hero');
  const stage = hero.querySelector('.stage');
  let frame;
  function resetPosition() {
    cancelAnimationFrame(frame);
    frame = null;
    stage.style.removeProperty('--x');
    stage.style.removeProperty('--y');
  }

  // Uma leitura de layout por quadro, mesmo com mouse de alta frequência.
  let x, y;
  hero.addEventListener('pointermove', event => {
    if (event.pointerType !== 'mouse' || reduce.matches) return;
    x = event.clientX;
    y = event.clientY;
    if (frame != null) return;
    frame = requestAnimationFrame(() => {
      frame = null;
      const rect = hero.getBoundingClientRect();
      stage.style.setProperty('--x', ((x - rect.left) / rect.width - .5) * 18 + 'px');
      stage.style.setProperty('--y', -(y - rect.top) / rect.height * 9 + 'px');
    });
  });
  hero.addEventListener('pointerleave', resetPosition);
  window.addEventListener('pagehide', resetPosition);

  // Só animar na primeira aproximação. Nunca esconder conteúdo já na tela.
  let observer;
  if (!reduce.matches && 'IntersectionObserver' in window) {
    observer = new IntersectionObserver(entries => {
      for (const {target, isIntersecting} of entries) {
        if (!isIntersecting) continue;
        target.classList.replace('pending', 'seen');
        observer.unobserve(target);
      }
    }, {rootMargin:'0px 0px 40px'});
    const below = [...document.querySelectorAll('[data-reveal]')]
      .filter(node => node.getBoundingClientRect().top >= innerHeight);
    for (const node of below) {
      node.classList.add('pending');
      observer.observe(node);
    }
  }
  reduce.addEventListener('change', () => {
    resetPosition();
    observer?.disconnect();
    document.querySelectorAll('.pending').forEach(node => node.classList.remove('pending'));
  });
})();
