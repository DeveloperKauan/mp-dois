/* Cursos salvos: os códigos saem deste navegador, a página volta com os dados de cada um. */
(() => {
'use strict';
const {$, $$, alvo, salvos, calmo, recado} = window.MP;
const br = v => v.toLocaleString('pt-BR', {minimumFractionDigits: 1, maximumFractionDigits: 1});
const caixa = $('[data-salvos]');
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
}

/* Só o curso escolhido não é uma comparação: o convite para salvar outros continua. */
const nada = caixa.innerHTML;
const comparaveis = () => { const ids = salvos.ids(); return ids.length === 1 && ids[0] === alvo.le()?.id ? [] : ids; };
let pedido = 0;
async function busca() {
  const ids = comparaveis(), minha = ++pedido;
  if (!ids.length) { if ($('[data-lista]', caixa)) caixa.innerHTML = nada; return; }
  const carrega = $('[data-carrega]', caixa), vazio = $('[data-vazio]', caixa);
  if (carrega) { vazio.hidden = true; carrega.hidden = false; }
  try {
    const r = await fetch('/salvos?ids=' + ids.join(','));
    if (!r.ok) throw new Error(r.status);
    const nova = $('[data-salvos]', new DOMParser().parseFromString(await r.text(), 'text/html'));
    if (minha !== pedido) return;
    caixa.replaceChildren(...document.adoptNode(nova).childNodes);
    $$('[data-quero]', caixa).forEach(b => b.hidden = false);
    salvos.pinta();
    alvo.pinta();
    notas();
  } catch {
    if (carrega) carrega.textContent = 'Não deu para buscar os cursos agora. Confira a internet e abra a página de novo.';
  }
}
if (daUrl) { notas(); visita(); }
else busca();

document.addEventListener('mp-salvos', () => {
  if (daUrl) return visita();
  const meus = salvos.ids(), saem = $$('.curso', caixa).filter(li => !meus.includes($('[data-salvar]', li).dataset.salvar));
  if (!saem.length || calmo()) return busca();
  saem.forEach(li => li.classList.add('saindo'));
  setTimeout(busca, 260);
});
/* a nota ou o curso mudaram em outra aba */
addEventListener('storage', e => { if (!daUrl && /^mp\.(favoritos|curso|nota)/.test(e.key)) busca(); });
if (!daUrl) document.addEventListener('mp-curso', busca);
})();
