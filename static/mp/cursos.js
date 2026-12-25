/* Página de cursos: filtros sem recarregar e a pista que mostra cada curso. */
(() => {
'use strict';
const {$, $$, calmo} = window.MP;
const largada = $('[data-largada]');
if (!largada) return;
$$('[data-com-js]').forEach(el => el.hidden = false);

/* ── Filtros: a mesma página do servidor, trocando só a pista e a lista ── */
const form = $('#procura');
let pedido;
async function troca(url, rolar) {
  pedido?.abort();
  pedido = new AbortController();
  const secao = $('#resultado');
  secao.classList.add('buscando');
  try {
    const r = await fetch(url, {signal: pedido.signal, headers: {Accept: 'text/html'}});
    if (!r.ok) throw new Error(r.status);
    const nova = new DOMParser().parseFromString(await r.text(), 'text/html');
    const foco = document.activeElement?.name;
    for (const alvo of ['#resultado', '.largada-chao', '[data-fala]']) $(alvo).replaceWith(document.adoptNode($(alvo, nova)));
    anda(parseFloat($('[data-corredor]', nova).style.getPropertyValue('--onde')));
    if (foco && foco !== 'q') $(`#resultado [name="${foco}"]`)?.focus();
    form.elements.q.value = new URL(url, location).searchParams.get('q') || '';
    $('#procura [name=ordem]')?.remove();
    const ordem = $('#procura [name=ordem]', nova);
    if (ordem) form.append(document.adoptNode(ordem));
    history.replaceState(null, '', url);
    window.MP.salvos.pinta();
    liga();
    if (rolar) $('#resultado').scrollIntoView({behavior: calmo() ? 'auto' : 'smooth'});
  } catch (e) {
    if (e.name !== 'AbortError') location.assign(url);
  }
}
const endereco = () => {
  const campos = new URLSearchParams([...new FormData(form)].filter(([, v]) => v));
  return form.action.split('?')[0] + (campos.size ? '?' + campos : '');
};
form.addEventListener('submit', e => { e.preventDefault(); form.elements.q.blur(); troca(endereco(), true); });
document.addEventListener('change', e => { if (e.target.form === form && e.target.name !== 'q') troca(endereco()); });
document.addEventListener('click', async e => {
  if (e.metaKey || e.ctrlKey || e.shiftKey) return;
  const elo = e.target.closest('[data-filtra]');
  if (elo) {
    e.preventDefault();
    return troca(elo.href.split('#')[0], !!elo.closest('.motivos'));
  }
  const mais = e.target.closest('[data-mais]');
  if (!mais) return;
  e.preventDefault();
  if (mais.ariaDisabled === 'true') return;
  mais.ariaDisabled = 'true';
  try {
    const r = await fetch(mais.href);
    if (!r.ok) throw new Error(r.status);
    const nova = new DOMParser().parseFromString(await r.text(), 'text/html');
    const novas = [...$('[data-lista]', nova).children].map(li => document.adoptNode(li));
    $('[data-lista]').append(...novas);
    $('[data-anterior]', nova)?.remove();
    $('[data-paginas]').replaceWith(document.adoptNode($('[data-paginas]', nova)));
    window.MP.salvos.pinta();
    $('a', novas[0])?.focus({preventScroll: true});
  } catch { location.assign(mais.href); }
});

/* ── O Nuno corre até o curso apontado ── */
const corredor = $('[data-corredor]'), svg = $('svg', corredor);
let onde = parseFloat(corredor.style.getPropertyValue('--onde')), parar;
function anda(x) {
  if (!Number.isFinite(x)) return;
  const fala = $('[data-fala]');
  if (Math.abs(x - onde) > 1.2 && !calmo()) {
    corredor.classList.toggle('vira', x < onde);
    window.MP.pose(svg, 'corre');
    clearTimeout(parar);
    parar = setTimeout(() => { corredor.classList.remove('vira'); window.MP.pose(svg, 'parado'); }, 480);
  }
  onde = x;
  corredor.style.setProperty('--onde', x + '%');
  fala.style.setProperty('--onde', x);
  fala.classList.toggle('vira', x > 56);
}
$('[data-fala]').classList.toggle('vira', onde > 56);

/* ── Cada traço tem nome ── */
let mapa, chegando;
const carrega = () => chegando ||= fetch('/cursos-e-vagas/mapa.json').then(r => r.json()).then(linhas => {
  mapa = [[], [], [], []];
  for (const l of linhas) mapa[l[3]].push(l);
  mapa.forEach(raia => raia.sort((a, b) => a[5] - b[5]));
}).catch(() => { chegando = null; });
const perto = (raia, x) => mapa[raia].reduce((a, b) => Math.abs(b[5] - x) < Math.abs(a[5] - x) ? b : a);
let atual;
function mostra(campo, clientX, toque) {
  if (!mapa) return;
  const r = campo.getBoundingClientRect(), raia = +campo.parentElement.dataset.raia;
  const curso = perto(raia, (clientX - r.left) / r.width * 100);
  if (curso === atual) return;
  atual = curso;
  const fala = $('[data-fala]'), b = document.createElement('b');
  b.textContent = window.MP.taxa(curso[4]) + ' por vaga';
  const nome = Object.assign(document.createElement(toque ? 'a' : 'span'), {textContent: `${curso[1]}, ${curso[2]}`});
  if (toque) nome.href = '/ofertas/2026/' + curso[0];
  fala.replaceChildren(b, nome);
  $$('.largada-mira').forEach(m => m.remove());
  const mira = document.createElement('i');
  mira.className = 'largada-mira';
  mira.style.left = curso[5] + '%';
  campo.append(mira);
  anda(curso[5]);
}
function liga() {
  atual = null;
  for (const campo of $$('.largada-raia .largada-campo')) {
    campo.onpointerenter = carrega;
    campo.onpointermove = e => { if (e.pointerType === 'mouse') mostra(campo, e.clientX); };
    campo.onclick = async e => {
      const toque = e.pointerType !== 'mouse';
      if (toque) { await carrega(); mostra(campo, e.clientX, true); }
      else if (atual) location.assign('/ofertas/2026/' + atual[0]);
    };
  }
}
liga();
})();
