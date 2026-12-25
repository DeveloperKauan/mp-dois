/* Página de um curso e listas de chamada: a lista anda quando chega à tela, e a volta leva para a busca de onde a pessoa veio. */
(() => {
'use strict';
const {$, $$, calmo, nota} = window.MP;

const escadas = $$('[data-escada]');
if (calmo() || !('IntersectionObserver' in window)) escadas.forEach(e => e.classList.add('visto'));
else {
  const obs = new IntersectionObserver(es => es.forEach(e => {
    if (e.isIntersecting) { obs.unobserve(e.target); e.target.classList.add('visto'); }
  }), {threshold: .3});
  escadas.forEach(e => obs.observe(e));
}

/* Volta para a busca de onde a pessoa veio, com os filtros dela. */
const volta = $('[data-volta]');
if (volta) try {
  const de = new URL(document.referrer);
  if (de.origin === location.origin && de.pathname === '/cursos-e-vagas' && de.search) {
    volta.href = de.pathname + de.search;
    $('span', volta).textContent = 'Voltar';
  }
} catch { /* veio de fora do site */ }

/* Quem já fez a conta vê quanto ela dá com o peso deste curso. */
const minha = $('[data-minha-nota]');
const pinta = () => {
  const r = minha && nota();
  if (!r) return;
  const v = r.areas[minha.dataset.area] ?? r.nota;
  $('span', minha).textContent = `${r.completa ? 'Minha nota aqui' : 'Minha nota até agora'}: ${v.toLocaleString('pt-BR', {maximumFractionDigits: 1})}`;
};
pinta();
addEventListener('pageshow', pinta);
})();
