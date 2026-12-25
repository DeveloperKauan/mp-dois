/* Início: tudo o que é pessoal vem deste navegador. */
(() => {
'use strict';
const {$, $$, salvos, numero, pose, calmo} = window.MP;
const br = v => v.toLocaleString('pt-BR', {minimumFractionDigits: 1, maximumFractionDigits: 1});

/* ── A nota de quem já passou pela calculadora ── */
const pista = $('[data-minha-pista]'), nuno = $('.nuno', pista);
function minhaNota() {
  const n = window.MP.nota();
  if (!n) return;
  const falta = n.meta ? n.meta - n.nota : null;
  $('[data-minha-frase]').textContent = `Você ${n.completa ? 'tem' : 'já tem'} ${br(n.nota)} pontos`;
  $('[data-minha-explica]').textContent = falta > 0.049 ? `Faltam ${br(falta)} para a sua meta de ${n.meta.toLocaleString('pt-BR')}.`
    : falta !== null ? `Você passou da sua meta de ${n.meta.toLocaleString('pt-BR')}.`
    : n.completa ? 'É uma estimativa. O número oficial sai no boletim.' : `Acertando tudo o que falta, chega a ${br(n.maximo)}.`;
  $('[data-minha-acao] span').textContent = 'Abrir minha conta';
  const bandeira = $('[data-minha-meta]');
  bandeira.hidden = !n.meta;
  bandeira.style.setProperty('--meta', n.meta || 0);
  requestAnimationFrame(() => requestAnimationFrame(() => {
    pista.style.setProperty('--teto', n.maximo.toFixed(2));
    pista.style.setProperty('--nota', n.nota.toFixed(2));
    $('.pista-parte', pista).style.setProperty('--p', n.nota.toFixed(2));
    numero($('[data-minha-nota]'), +n.nota.toFixed(1), 1);
    if (calmo()) return;
    pose(nuno, 'corre');
    setTimeout(() => pose(nuno, 'parado'), 700);
  }));
}
$('[data-minha-nota]').dataset.valor = 0;
minhaNota();

/* ── Os cursos salvos, com a mesma raia da lista ── */
const caixa = $('[data-meus-cursos]'), todos = $('[data-meus-todos]');
async function meusCursos() {
  const ids = salvos.ids();
  $('[data-sem-cursos]').hidden = todos.hidden = !!ids.length;
  todos.hidden = !ids.length;
  $('span', todos).textContent = ids.length > 3 ? `Ver os ${ids.length} salvos` : 'Comparar';
  if (!ids.length) return caixa.replaceChildren();
  try {
    const r = await fetch('/salvos?ids=' + ids.join(','));
    if (!r.ok) throw new Error(r.status);
    const lista = $('[data-lista]', new DOMParser().parseFromString(await r.text(), 'text/html'));
    if (!lista) return caixa.replaceChildren();
    [...lista.children].slice(3).forEach(li => li.remove());
    caixa.replaceChildren(document.adoptNode(lista));
    salvos.pinta();
  } catch { todos.hidden = false; }
}
meusCursos();
document.addEventListener('mp-salvos', meusCursos);
addEventListener('pageshow', e => { if (e.persisted) { minhaNota(); meusCursos(); } });
})();
