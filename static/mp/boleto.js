/* O boleto sai da máquina uma linha por vez e só até onde a tela alcança: quem rola vê a próxima linha ser impressa.
   A página nunca para e nada muda de lugar, porque o espaço do papel já está reservado. */
(() => {
'use strict';
const {$, $$, calmo} = window.MP;
const caixa = $('[data-boleto]');
if (!caixa || calmo()) return;
const papel = $('[data-boleto-papel]', caixa), corre = $('.boleto-corre', caixa);
let paradas = [], feitas = 0, andando = false;

/* Uma parada no fim de cada linha. Duas peças lado a lado saem juntas. */
function mede() {
  const topo = papel.getBoundingClientRect().top, porAltura = new Map();
  for (const linha of $$('[data-linha]', papel)) {
    const y = Math.round(linha.getBoundingClientRect().bottom - topo);
    const perto = [...porAltura.keys()].find(k => Math.abs(k - y) < 8) ?? y;
    porAltura.set(perto, [...porAltura.get(perto) || [], linha]);
  }
  paradas = [...porAltura].map(([y, linhas]) => ({y, linhas})).sort((a, b) => a.y - b.y);
  paradas.at(-1).y = papel.offsetHeight;
}
/* O papel sobe com a borda rasgada e o texto desce a mesma medida: a borda anda e o texto fica parado. */
function estica(y) {
  const falta = papel.offsetHeight - y;
  corre.style.transform = `translateY(${-falta}px)`;
  papel.style.transform = `translateY(${falta}px)`;
}
function imprime() {
  if (andando || feitas >= paradas.length) return;
  const topo = caixa.getBoundingClientRect().top + 13, fim = innerHeight * .93, de = feitas ? paradas[feitas - 1].y : 0;
  if (topo + (de + paradas[feitas].y) / 2 > fim) return caixa.classList.remove('rodando');
  andando = true;
  caixa.classList.add('rodando');
  const {y, linhas} = paradas[feitas++];
  estica(y);
  for (const l of linhas) l.classList.add('figura-viva');
  setTimeout(() => {
    andando = false;
    if (feitas < paradas.length) return imprime();
    caixa.classList.remove('rodando');
    setTimeout(carimba, 160);
  }, 165);
}
function carimba() {
  removeEventListener('scroll', imprime);
  removeEventListener('resize', refaz);
  corre.style.transform = papel.style.transform = '';
  const nuno = $('.boleto-nuno', papel), selo = $('.boleto-carimbo', papel), a = nuno.getBoundingClientRect(), b = selo.getBoundingClientRect();
  nuno.style.setProperty('--ate', b.left + b.width / 2 - a.left - a.width / 2 + 'px');
  caixa.classList.remove('imprimindo');
  caixa.classList.add('carimbando');
}
const refaz = () => { mede(); estica(feitas ? paradas[Math.min(feitas, paradas.length) - 1].y : 0); };

caixa.classList.add('imprimindo');
refaz();
addEventListener('scroll', imprime, {passive: true});
addEventListener('resize', refaz);
document.fonts?.ready.then(refaz);
addEventListener('beforeprint', () => { if (feitas < paradas.length) { feitas = paradas.length; carimba(); } });
imprime();
})();
