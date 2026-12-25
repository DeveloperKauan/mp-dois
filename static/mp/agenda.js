/* Datas do Provão: o calendário acompanha o caminho, e o que foi visto fica marcado só neste navegador. */
(() => {
'use strict';
const {$, $$, le, grava, festeja, recado, calmo, humor, alvo} = MP;
const CHAVE = 'mp.agenda.2026.v1';
for (const el of $$('[data-so-js]')) el.hidden = false;

/* ── O calendário acompanha o passo aberto (caminho.js) ── */
$('[data-rota]').addEventListener('mp-passo', e => {
  const dias = $$('.mes a').filter(a => a.classList.toggle('aberto', a.hash === '#' + e.detail.id));
  if (!dias[0]) return;
  const m = dias[0].closest('.mes'), grade = m.parentElement;
  grade.scrollTo({left: m.offsetLeft - grade.offsetLeft - parseFloat(getComputedStyle(grade).paddingLeft), behavior: e.detail.quieto || calmo() ? 'instant' : 'smooth'});
});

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

/* ── O que aconteceu com você: no celular começa tudo fechado, e tocar de novo fecha ── */
const sortes = $('[data-sortes]'), pequena = matchMedia('(max-width:860px)');
if (sortes) {
  const opcoes = $$('input', sortes), HUMOR = {errada: 'pensa', chamado: 'riso', outro: 'pensa', espera: 'aberto'};
  if (pequena.matches) opcoes.forEach(o => o.checked = false);
  let aberta = opcoes.find(o => o.checked) || null;
  sortes.addEventListener('click', e => {
    const o = e.target.closest('input');
    if (!o) return;
    if (o === aberta && pequena.matches) { o.checked = false; aberta = null; return; }
    aberta = o;
    const svg = $('svg', o.parentElement);
    humor(svg, 'feliz');
    setTimeout(() => humor(svg, HUMOR[o.value]), 900);
    if (o.value === 'chamado') { const r = svg.getBoundingClientRect(); festeja(r.left + r.width / 2, r.top + 8); }
    if (pequena.matches) requestAnimationFrame(() => o.parentElement.scrollIntoView({block: 'start', behavior: calmo() ? 'auto' : 'smooth'}));
  });
}
})();
