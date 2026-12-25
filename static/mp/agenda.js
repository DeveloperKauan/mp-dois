/* Datas do Provão: o Nuno desce até o dia que a pessoa abriu, o calendário acompanha e as marcas ficam só neste navegador. */
(() => {
'use strict';
const {$, $$, le, grava, festeja, recado, calmo, humor, alvo} = MP;
const CHAVE = 'mp.agenda.2026.v1', CORRIDA = 'cubic-bezier(.5,.02,.2,1)';
for (const el of $$('[data-so-js]')) el.hidden = false;

/* ── O caminho ── */
const rota = $('[data-rota]'), nuno = $('[data-rota-nuno]', rota), passos = $$('.passo', rota);
const dobra = p => $('details', p), svg = nuno && $('svg', nuno);
let onde = passos.findIndex(p => p.contains(nuno));

const vai = (i, quieto) => {
  const antes = nuno.getBoundingClientRect(), d = dobra(passos[i]), subiu = i < onde;
  $('summary', d).append(nuno);
  onde = i;
  passos.forEach((p, k) => p.classList.toggle('andou', k < i));
  const dias = $$('.mes a').filter(a => a.classList.toggle('aberto', a.hash === '#' + d.id));
  if (dias[0]) { const m = dias[0].closest('.mes'); m.parentElement.scrollTo({left: m.offsetLeft - m.parentElement.offsetLeft - parseFloat(getComputedStyle(m.parentElement).paddingLeft), behavior: quieto || calmo() ? 'instant' : 'smooth'}); }
  if (quieto || calmo()) { humor(svg, d.dataset.humor); return; }
  const dy = antes.top - nuno.getBoundingClientRect().top;
  humor(svg, 'foco');
  svg.classList.add('voando');
  const corre = nuno.animate([{transform: `translateY(${dy}px)`}, {transform: `translateY(${dy * .4}px) rotate(${subiu ? -20 : 20}deg)`, offset: .45}, {transform: 'none'}],
    {duration: Math.min(820, 420 + Math.abs(dy) * .6), easing: CORRIDA});
  corre.onfinish = () => { svg.classList.remove('voando'); humor(svg, dobra(passos[onde]).dataset.humor); };
};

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

/* Quem vem do calendário ou de um link: a linha abre e a tela vai até ela, sem o vaivém das alturas. */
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
if (nuno) {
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

/* ── O que já foi visto e os papéis separados ── */
const caixas = $$('[data-evento]'), arquivo = $('.papeis .pasta>svg');
const lidas = () => { const v = le(CHAVE, []); return Array.isArray(v) ? v : []; };
const pinta = () => {
  const v = lidas();
  for (const c of caixas) c.checked = v.includes(c.dataset.evento);
  humor(arquivo, ['aberto', 'feliz', 'riso'][v.filter(x => x.startsWith('papel-')).length] || 'riso');
};
for (const c of caixas) c.addEventListener('change', () => {
  const v = new Set(lidas());
  c.checked ? v.add(c.dataset.evento) : v.delete(c.dataset.evento);
  if (!grava(CHAVE, v.size ? [...v] : null)) recado('O navegador não deixou guardar. A marca vale só até fechar a página.');
  else pinta();
  if (c.checked && c.dataset.evento.startsWith('papel-') && $$('.papel input').every(x => x.checked)) {
    const r = arquivo.getBoundingClientRect();
    festeja(r.left + r.width / 2, r.top + r.height * .3);
  }
});
pinta();
addEventListener('pageshow', pinta);
addEventListener('storage', e => { if (e.key === CHAVE) pinta(); });

/* ── Uma universidade por vez. Começa pela do curso escolhido. ── */
const caixa = $('[data-matriculas]'), abas = $$('[role=tab]', caixa), painel = a => document.getElementById(a.getAttribute('aria-controls'));
const mostra = (aba, foco) => {
  for (const a of abas) {
    const sim = a === aba;
    a.setAttribute('aria-selected', sim);
    a.tabIndex = sim ? 0 : -1;
    painel(a).hidden = !sim;
  }
  if (foco) aba.focus();
};
caixa.classList.add('em-abas');
for (const a of abas) {
  const p = painel(a);
  p.setAttribute('role', 'tabpanel');
  p.setAttribute('aria-labelledby', a.id);
  a.addEventListener('click', () => {
    mostra(a);
    if (!calmo()) p.animate({opacity: [0, 1], transform: ['translateY(12px)', 'none']}, {duration: 320, easing: 'cubic-bezier(.2,.8,.2,1)'});
  });
}
$('[role=tablist]', caixa).addEventListener('keydown', e => {
  const i = abas.indexOf(document.activeElement), n = {ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: abas.length - 1}[e.key];
  if (n === undefined || i < 0) return;
  e.preventDefault();
  mostra(abas[(n + abas.length) % abas.length], true);
});
const doLink = () => { const el = location.hash.length > 1 && document.getElementById(decodeURIComponent(location.hash.slice(1))); return el && abas.find(a => painel(a).contains(el)); };
const doCurso = () => { const c = alvo.le(); return c && abas.find(a => painel(a).dataset.escolas.split(' ').includes(c.escola)); };
mostra(doLink() || doCurso() || abas[0]);
addEventListener('hashchange', () => { const a = doLink(); if (a) { mostra(a); document.getElementById(location.hash.slice(1)).scrollIntoView(); } });
if (doLink()) document.getElementById(decodeURIComponent(location.hash.slice(1))).scrollIntoView({behavior: 'instant'});
})();
