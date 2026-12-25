/* Os passos de uma tarefa. Quem usa decide quais existem, o que está feito e onde a pessoa está. */
(() => {
'use strict';
const {$, $$} = window.MP;
window.MP.trilha = el => {
  const paradas = $$('[data-passo]', el);
  return {
    paradas,
    /* chaves: os passos que valem agora, na ordem */
    mostra(chaves) {
      for (const p of paradas) p.parentElement.hidden = !chaves.includes(p.dataset.passo);
      el.style.setProperty('--n', chaves.length);
    },
    marca(chave, feito, nota = '') {
      const p = paradas.find(x => x.dataset.passo === chave);
      p.classList.toggle('feito', feito);
      const s = $('[data-passo-nota]', p);
      if (s.textContent !== nota) s.textContent = nota;
    },
    vai(chave) {
      for (const p of paradas) if (p.dataset.passo === chave) p.setAttribute('aria-current', 'step'); else p.removeAttribute('aria-current');
    },
  };
};
})();
