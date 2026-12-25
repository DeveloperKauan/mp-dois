/* Meu painel. Tudo o que é pessoal vem deste navegador: o curso, a conta e os cursos salvos. */
(() => {
'use strict';
const {$, $$, alvo, salvos, calmo, humor, numero, pontos} = window.MP;
const br = v => v.toLocaleString('pt-BR', {minimumFractionDigits: 1, maximumFractionDigits: 1});
const caixa = $('[data-painel]'), texto = $('[data-pn-texto]'), passo = $('[data-pn-passo]');
const el = $('[data-trilha]'), trilha = MP.trilha(el), palco = $('[data-vaga-palco]');
const PARADA = {vazio: 'curso', nota: 'curso', curso: 'nota', pronto: 'monitoria', turma: 'monitoria'};

/* ── Os três passos: o que já foi e onde o Nuno está ── */
function caminho() {
  const c = alvo.le(), n = MP.nota(), momento = caixa.dataset.momento;
  trilha.marca('curso', !!c, c ? c.nome.split(/[,(]/)[0].trim() : '');
  trilha.marca('nota', !!n, n ? br(pontos(n, c)) : '');
  trilha.marca('monitoria', !!MP.le('mp.monitoria.v1'));
  trilha.vai(PARADA[momento], PARADA[momento] === 'monitoria' ? 'feliz' : 'aberto');
}

function muda() {
  const antes = caixa.dataset.momento, move = [texto, passo];
  const agora = () => { const m = window.mpPainel(); nota(); return m; };
  if (calmo()) { agora(); return caminho(); }
  const some = move.map(x => x.animate({opacity: [1, 0], transform: ['none', 'translateX(-32px)']}, {duration: 130, easing: 'ease-in', fill: 'forwards'}));
  some[0].finished.catch(() => {}).then(() => {
    const m = agora();
    some.forEach(a => a.cancel());
    if (m !== antes) move.forEach((x, i) => x.animate({opacity: [0, 1], transform: ['translateX(64px)', 'none']}, {duration: 420, delay: i * 60, fill: 'backwards', easing: 'cubic-bezier(.2,.8,.2,1)'}));
    caminho();
  });
}

/* ── O curso: a escola acende com o tamanho da disputa ── */
const escura = palco.innerHTML;
async function curso() {
  const c = alvo.le(), troca = $('[data-pn-troca]');
  troca.hidden = !c;
  if (c) return palco.mpTroca(c.id);
  if ($('[data-vaga]', palco)) palco.innerHTML = escura;
}
const campo = $('[data-pn-busca]');
MP.sugere(campo, $('[data-sugestoes]', passo), o => {
  campo.value = '';
  campo.blur();
  $('[data-sugestoes]', passo).hidden = true;
  alvo.define(o, true);
  if (scrollY > caixa.offsetTop) scrollTo({top: 0, behavior: calmo() ? 'auto' : 'smooth'});
});

/* ── A nota em quatro partes ── */
const cerebro = $('[data-pn-cerebro] svg'), partes = $('[data-pn-partes]');
const NOMES = {1: '1ª série', 2: '2ª série', 3: '3ª série', red: 'Redação'};
function nota() {
  const n = MP.nota(), c = alvo.le();
  if (!n) return;
  const total = pontos(n, c), somados = n.nota - total, falta = n.meta ? n.meta - total : null;
  const placa = $('[data-pn-nota]');
  placa.dataset.valor ??= 0;
  numero(placa, +total.toFixed(1), 1);
  $('[data-pn-nota-titulo]').textContent = n.completa ? 'Sua nota estimada' : `Ainda valem ${n.maximo - n.nota} pontos`;
  $('[data-pn-nota-texto]').textContent = falta > .049 ? `Faltam ${br(falta)} para a sua meta de ${n.meta.toLocaleString('pt-BR')}.`
    : falta !== null ? `Você passou da sua meta de ${n.meta.toLocaleString('pt-BR')}.`
    : n.completa ? 'O número oficial sai no boletim e pode vir um pouco diferente.' : `Se acertar tudo o que falta, chega a ${br(n.maximo - somados)}.`;
  $('[data-pn-conta] span').textContent = n.completa ? 'Abrir a minha conta' : 'Continuar a conta';
  for (const li of $$('[data-parte-nota]', partes)) {
    const p = n.partes?.find(x => x.e === li.dataset.parteNota);
    li.hidden = !!n.partes && !p;
    if (!p) continue;
    /* só a 3ª série muda com os pesos do curso */
    const v = p.p === null ? null : p.e === '3' ? p.p - somados : p.p;
    li.classList.toggle('tem', v !== null);
    li.style.setProperty('--peso', p.de);
    li.style.setProperty('--v', ((v ?? 0) / p.de).toFixed(4));
    $('b', li).textContent = n.regime === 'eja' && p.e === '3' ? 'Prova da EJA' : NOMES[p.e];
    $('span', li).textContent = v === null ? `vale ${p.de}` : `${br(v)} de ${p.de}`;
  }
  humor(cerebro, n.completa ? 'oculos' : 'feliz');
}
/* a conta se soma quando chega à tela, não antes */
const chegou = () => { partes.classList.add('visto'); nota(); };
if (calmo() || !('IntersectionObserver' in window)) chegou();
else new IntersectionObserver((es, o) => { if (es.some(e => e.isIntersecting)) { o.disconnect(); chegou(); } }, {threshold: .5}).observe(partes);

/* ── Os outros cursos salvos ── */
const outros = $('[data-pn-salvos]'), lista = $('[data-pn-lista]');
let pedido = 0;
async function guardados() {
  const c = alvo.le(), todos = salvos.ids(), ids = todos.filter(id => id !== c?.id), minha = ++pedido;
  outros.hidden = !ids.length;
  if (!ids.length) return lista.replaceChildren();
  $('h2', outros).textContent = c ? 'Você também salvou' : 'Qual destes é o seu?';
  $('[data-pn-comparar]').textContent = todos.length > 1 ? `Comparar os ${todos.length}` : 'Ver salvos';
  try {
    const r = await fetch('/salvos?ids=' + ids.slice(0, 3).join(','));
    if (!r.ok) throw new Error(r.status);
    const nova = $('[data-lista]', new DOMParser().parseFromString(await r.text(), 'text/html'));
    if (minha !== pedido || !nova) return;
    lista.replaceChildren(document.adoptNode(nova));
    $$('[data-so-js]', lista).forEach(x => x.hidden = false);
    salvos.pinta();
    alvo.pinta();
  } catch { if (minha === pedido && !lista.children.length) outros.hidden = true; }
}

caminho();
curso();
guardados();
document.addEventListener('mp-curso', () => { muda(); curso(); guardados(); });
document.addEventListener('mp-salvos', guardados);
addEventListener('storage', e => { if (/^mp\.(curso|nota|favoritos)/.test(e.key)) { muda(); curso(); guardados(); } });
addEventListener('pageshow', e => { if (e.persisted) { muda(); curso(); guardados(); } });
})();
