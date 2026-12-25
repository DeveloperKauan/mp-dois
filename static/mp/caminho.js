/* Um caminho de passos: um passo aberto por vez, e o personagem desce pela faixa até ele.
   Cada passo é um <details>; sem JavaScript, eles continuam abrindo e fechando. */
(() => {
'use strict';
const {$, $$, calmo, humor} = MP;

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
  const guia = $('[data-rota-nuno]', rota), passos = $$('.passo', rota);
  if (!guia) continue;
  const dobra = p => $('details', p), svg = $('svg', guia);
  let onde = passos.findIndex(p => p.contains(guia));

  const vai = (i, quieto) => {
    const antes = guia.getBoundingClientRect(), d = dobra(passos[i]), subiu = i < onde;
    $('summary', d).append(guia);
    onde = i;
    passos.forEach((p, k) => p.classList.toggle('andou', k < i));
    rota.dispatchEvent(new CustomEvent('mp-passo', {detail: {id: d.id, quieto}}));
    if (quieto || calmo()) { humor(svg, d.dataset.humor); return; }
    const dy = antes.top - guia.getBoundingClientRect().top;
    humor(svg, 'foco');
    svg.classList.add('voando');
    const corre = guia.animate([{transform: `translateY(${dy}px)`}, {transform: `translateY(${dy * .4}px) rotate(${subiu ? -20 : 20}deg)`, offset: .45}, {transform: 'none'}],
      {duration: Math.min(820, 420 + Math.abs(dy) * .6), easing: 'cubic-bezier(.5,.02,.2,1)'});
    corre.onfinish = () => { svg.classList.remove('voando'); humor(svg, dobra(passos[onde]).dataset.humor); };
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
