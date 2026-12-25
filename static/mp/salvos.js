/* Cursos salvos: os códigos saem deste navegador, a página volta com os dados de cada um. */
(() => {
'use strict';
const {$, $$, alvo, salvos, calmo, recado} = window.MP;
const br = v => v.toLocaleString('pt-BR', {minimumFractionDigits: 1, maximumFractionDigits: 1});
let caixa = $('[data-salvos]');
const daUrl = caixa.hasAttribute('data-lista-na-url');

function notas() {
  const n = window.MP.nota();
  if (!n) return;
  for (const el of $$('[data-nota-area]', caixa)) {
    const v = n.areas[el.dataset.notaArea], d = $('[data-minha-nota]', el);
    if (!Number.isFinite(v)) continue;
    d.textContent = br(v);
    d.classList.add('tem');
    $('[data-minha-legenda]', el).textContent = n.completa ? 'sua nota aqui' : 'sua nota até agora';
  }
}

/* Lista que veio de um link: a pessoa decide se guarda. */
function visita() {
  const guardar = $('[data-guardar]', caixa), daqui = $$('[data-salvar]', caixa).map(b => b.dataset.salvar), meus = salvos.ids();
  if (!guardar) return;
  guardar.hidden = daqui.every(id => meus.includes(id));
  guardar.onclick = () => {
    const juntos = [...new Set([...salvos.ids(), ...daqui])];
    if (juntos.length > 24) return recado('Cabem 24 cursos. Tire alguns antes de salvar esta lista.');
    if (salvos.define(juntos)) { recado('Lista salva neste aparelho.'); guardar.hidden = true; }
  };
  $('[data-explica]').textContent = 'Esta lista veio por um link. Salve os cursos neste aparelho para comparar depois.';
}

async function busca() {
  const ids = salvos.ids(), carrega = $('[data-carrega]', caixa), vazio = $('[data-vazio]', caixa);
  if (carrega && ids.length) { vazio.hidden = true; carrega.hidden = false; }
  try {
    const r = await fetch('/salvos' + (ids.length ? '?ids=' + ids.join(',') : ''));
    if (!r.ok) throw new Error(r.status);
    const nova = document.adoptNode($('[data-salvos]', new DOMParser().parseFromString(await r.text(), 'text/html')));
    nova.removeAttribute('data-lista-na-url');
    caixa.replaceWith(nova);
    caixa = nova;
    $$('[data-quero]', caixa).forEach(b => b.hidden = false);
    salvos.pinta();
    alvo.pinta();
    notas();
  } catch {
    if (carrega) carrega.textContent = 'Não deu para buscar os cursos agora. Confira a internet e abra a página de novo.';
  }
}
if (daUrl) { notas(); visita(); }
else if (salvos.ids().length) busca();

document.addEventListener('mp-salvos', () => {
  if (daUrl) return visita();
  const meus = salvos.ids(), saem = $$('.curso', caixa).filter(li => !meus.includes($('[data-salvar]', li).dataset.salvar));
  if (!saem.length || calmo()) return busca();
  saem.forEach(li => li.classList.add('saindo'));
  setTimeout(busca, 260);
});
addEventListener('storage', e => { if (!daUrl && e.key === 'mp.favoritos.2026.v1') busca(); });
})();
