/* Página de um curso: a fila chega, e o cartaz fica pronto para enviar. */
(() => {
'use strict';
const {$, $$, calmo} = window.MP;
$$('[data-so-js]').forEach(el => el.hidden = false);

/* A turma chega aos poucos, da esquerda para a direita, quando a seção aparece. */
const blocos = $$('[data-fila], .listas');
const chega = bloco => {
  const gente = $$('i', bloco), passo = Math.min(70, 1100 / gente.length);
  gente.forEach((i, n) => i.style.setProperty('--a', Math.round(n * passo + Math.random() * 160) + 'ms'));
  bloco.classList.add('chegou');
};
if (calmo() || !('IntersectionObserver' in window)) blocos.forEach(b => b.classList.add('chegou'));
else {
  const obs = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { obs.unobserve(e.target); chega(e.target); } }), {threshold: .15});
  blocos.forEach(b => obs.observe(b));
}

/* Volta para a busca de onde a pessoa veio, com os filtros dela. */
const volta = $('[data-volta]');
if (volta) try {
  const de = new URL(document.referrer);
  if (de.origin === location.origin && de.pathname === '/cursos-e-vagas' && de.search) {
    volta.href = de.pathname + de.search;
    volta.lastChild.textContent = 'Voltar para a busca';
  }
} catch { /* veio de fora do site */ }
})();
