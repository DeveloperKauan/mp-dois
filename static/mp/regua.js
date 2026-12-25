/* Régua: a cabeça acompanha o dedo na hora; quem usa a página escuta "input" no próprio campo. */
(() => {
'use strict';
const {$, $$, humor} = window.MP;
const HUMORES = [[.15, 'dorme'], [.35, 'pensa'], [.6, 'aberto'], [.8, 'feliz'], [1.01, 'riso']];
const texto = v => v.toLocaleString('pt-BR', {maximumFractionDigits: 1});
window.MP.regua = el => {
  const campo = $('input[type=range]', el), saida = $('[data-regua-valor]', el), svg = $('.regua-nuno svg', el);
  let descansa;
  const pinta = () => {
    const v = +campo.value, x = (v - campo.min) / (campo.max - campo.min);
    el.style.setProperty('--x', x.toFixed(4));
    saida.textContent = texto(v);
    campo.setAttribute('aria-valuetext', `${texto(v)} ${campo.dataset.unidade}`);
    return x;
  };
  campo.addEventListener('input', () => {
    const x = pinta();
    humor(svg, 'foco');
    clearTimeout(descansa);
    descansa = setTimeout(() => humor(svg, HUMORES.find(h => x < h[0])[1]), 260);
  });
  pinta();
  return {campo, pinta, define(v) { campo.value = v; pinta(); }};
};
for (const el of $$('[data-regua]')) el.mpRegua = window.MP.regua(el);
})();
