/* Um caminho de passos: um passo aberto por vez, e a linha se enche até ele.
   Cada passo é um <details>; sem JavaScript, eles continuam abrindo e fechando. */
(() => {
'use strict';
const {$, $$, calmo} = MP;

/* A linha tocada fica debaixo do dedo enquanto a de cima fecha. */
const segura = el => {
  const y = el.getBoundingClientRect().top, fim = performance.now() + 420;
  const passo = agora => {
    const sobra = el.getBoundingClientRect().top - y;
    if (Math.abs(sobra) > .5) scrollBy({top: sobra, behavior: 'instant'});
    if (agora < fim) requestAnimationFrame(passo);
  };
  requestAnimationFrame(passo);
};

for (const rota of $$('[data-rota]')) {
  const passos = $$('.passo', rota), dobra = p => $('details', p);
  let onde = passos.findIndex(p => dobra(p).open);
  if (onde < 0) continue;

  const vai = (i, quieto) => {
    onde = i;
    passos.forEach((p, k) => p.classList.toggle('andou', k < i));
    rota.dispatchEvent(new CustomEvent('mp-passo', {detail: {id: dobra(passos[i]).id, quieto}}));
  };

  /* Quem vem de um link: o passo abre e a tela vai até ele, sem o vaivém das alturas. */
  const vaiPara = (d, jeito = calmo() ? 'instant' : 'smooth') => {
    rota.classList.add('sem-altura');
    const antigas = d.closest('.rota-antes');
    if (antigas) antigas.open = true;
    for (const p of passos) dobra(p).open = dobra(p) === d;
    const r = d.getBoundingClientRect();
    if (jeito === 'instant' || r.top < 90 || r.bottom > innerHeight - 90) d.scrollIntoView({behavior: jeito});
    setTimeout(() => rota.classList.remove('sem-altura'), 500);
  };
  const doPasso = hash => passos.map(dobra).find(d => '#' + d.id === hash);

  document.addEventListener('click', e => {
    const a = e.target.closest('a[href^="#"]'), d = a && doPasso(a.hash);
    if (!d || e.metaKey || e.ctrlKey) return;
    e.preventDefault();
    history.replaceState(history.state, '', a.hash);
    vaiPara(d);
  });
  if (doPasso(location.hash)) requestAnimationFrame(() => vaiPara(doPasso(location.hash), 'instant'));
  addEventListener('hashchange', () => { const d = doPasso(location.hash); if (d) vaiPara(d); });
  rota.addEventListener('click', e => { const s = e.target.closest('.passo>details>summary'); if (s) segura(s); });
  rota.addEventListener('toggle', e => {
    const i = passos.findIndex(p => dobra(p) === e.target);
    if (i < 0 || !e.target.open) return;
    for (const p of passos) if (p !== passos[i]) dobra(p).open = false;
    if (i !== onde) vai(i);
  }, true);
  vai(onde, true);
}
})();
