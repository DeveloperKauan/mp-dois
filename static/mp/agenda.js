/* Agenda: marca o que já foi visto, só neste navegador. */
(() => {
'use strict';
const {$$, le, grava, festeja, recado} = window.MP;
const CHAVE = 'mp.agenda.2026.v1';
const caixas = $$('[data-evento]');
const lidas = () => { const v = le(CHAVE, []); return Array.isArray(v) ? v : []; };
const pinta = () => { const v = lidas(); caixas.forEach(c => { c.checked = v.includes(c.dataset.evento); }); };
$$('[data-so-js]').forEach(el => { el.hidden = false; });
caixas.forEach(c => c.addEventListener('change', () => {
  const v = new Set(lidas());
  c.checked ? v.add(c.dataset.evento) : v.delete(c.dataset.evento);
  if (!grava(CHAVE, v.size ? [...v] : null)) recado('O navegador não deixou guardar. A marca vale só até fechar a página.');
  if (c.checked) { const r = c.nextElementSibling.getBoundingClientRect(); festeja(r.left + 13, r.top + r.height / 2); }
}));
pinta();
addEventListener('pageshow', pinta);
addEventListener('storage', e => { if (e.key === CHAVE) pinta(); });
})();
