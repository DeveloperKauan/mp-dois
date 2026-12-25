/* Trilha: leva o Nuno de uma parada para a outra. Quem usa decide quais paradas existem e o que está feito. */
(() => {
'use strict';
const {$, $$, calmo, humor} = window.MP;
window.MP.trilha = el => {
  const paradas = $$('[data-passo]', el), svg = $('.trilha-nuno svg', el);
  let aqui = +el.style.getPropertyValue('--i'), chega;
  return {
    paradas,
    /* chaves: as paradas que valem agora, na ordem */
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
    vai(chave, rosto = 'aberto') {
      const vistas = paradas.filter(p => !p.parentElement.hidden), i = vistas.findIndex(p => p.dataset.passo === chave);
      for (const p of paradas) if (p.dataset.passo === chave) p.setAttribute('aria-current', 'step'); else p.removeAttribute('aria-current');
      el.style.setProperty('--i', i);
      clearTimeout(chega);
      if (i !== aqui && !calmo()) {
        humor(svg, i > aqui ? 'foco' : 'raro');
        chega = setTimeout(() => { humor(svg, i > 0 ? 'feliz' : rosto); chega = setTimeout(() => humor(svg, rosto), 1500); }, 720);
      } else humor(svg, rosto);
      aqui = i;
    },
  };
};
})();
