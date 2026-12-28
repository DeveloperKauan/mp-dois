/* Meu curso. Tudo o que é pessoal vem deste navegador: o curso e a conta. Os cursos salvos ficam em salvos.js. */
(() => {
'use strict';
const {$, $$, alvo, calmo, humor, numero, pontos} = window.MP;
const br = v => v.toLocaleString('pt-BR', {minimumFractionDigits: 1, maximumFractionDigits: 1});
const caixa = $('[data-painel]'), texto = $('[data-pn-texto]'), passo = $('[data-pn-passo]');
const el = $('[data-trilha]'), trilha = MP.trilha(el), palco = $('[data-vaga-palco]');
const PARADA = {vazio: 'curso', nota: 'curso', curso: 'nota', pronto: 'monitoria', turma: 'monitoria'};

/* ── Os três passos: o que já foi e em qual a pessoa está ── */
function caminho() {
  const c = alvo.le(), n = MP.nota(), momento = caixa.dataset.momento;
  trilha.marca('curso', !!c, c ? c.nome.split(/[,(]/)[0].trim() : '');
  trilha.marca('nota', !!n, n ? br(pontos(n, c)) : '');
  trilha.marca('monitoria', !!MP.le('mp.monitoria.v1'));
  trilha.vai(PARADA[momento]);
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

/* ── A nota: o anel e o que veio de cada prova ── */
const cerebro = $('[data-pn-cerebro] svg'), partes = $('[data-pn-partes]'), roda = $('.pn-anel [data-anel]');
const NOMES = {1: '1ª série', 2: '2ª série', 3: '3ª série', red: 'Redação'};
let visto = false;
function nota() {
  const n = MP.nota(), c = alvo.le();
  if (!n) return;
  const total = pontos(n, c), somados = n.nota - total, falta = n.meta ? n.meta - total : null;
  $('[data-pn-nota-titulo]').textContent = n.completa ? 'Sua nota estimada' : `Ainda valem ${n.maximo - n.nota} pontos`;
  $('[data-pn-nota-texto]').textContent = falta > .049 ? `Faltam ${br(falta)} para a sua meta de ${n.meta.toLocaleString('pt-BR')}.`
    : falta !== null ? `Você passou da sua meta de ${n.meta.toLocaleString('pt-BR')}.`
    : n.completa ? 'O número oficial sai no boletim e pode vir um pouco diferente.' : `Se acertar tudo o que falta, chega a ${br(n.maximo - somados)}.`;
  $('[data-pn-conta] span').textContent = n.completa ? 'Ver a minha estimativa' : 'Continuar a estimativa';
  /* só a 3ª série muda com os pesos do curso */
  const novas = n.partes?.map(p => ({...p, p: p.p !== null && p.e === '3' ? p.p - somados : p.p}));
  for (const li of $$('[data-parte-nota]', partes)) {
    const p = novas?.find(x => x.e === li.dataset.parteNota);
    li.hidden = !!novas && !p;
    if (!p) continue;
    $('a > b', li).textContent = n.regime === 'eja' && p.e === '3' ? 'Prova da EJA' : NOMES[p.e];
    const b = document.createElement('b');
    b.textContent = p.p === null ? p.de : br(p.p);
    $('span', li).replaceChildren(...(p.p === null ? ['vale ', b] : [b, ` de ${p.de}`]));
  }
  const placa = $('[data-pn-nota]');
  if (!visto) { placa.dataset.valor = 0; return; }
  if (novas) MP.anel(roda, novas);
  numero(placa, +total.toFixed(1), 1);
  humor(cerebro, n.completa ? 'oculos' : 'feliz');
}
/* o anel se desenha quando chega à tela, não antes */
const chegou = () => {
  visto = true;
  if (!MP.nota()) return;
  nota();
  MP.anelEntra(roda);
};
nota();
if (calmo() || !('IntersectionObserver' in window)) chegou();
else new IntersectionObserver((es, o) => { if (es.some(e => e.isIntersecting)) { o.disconnect(); chegou(); } }, {threshold: .5}).observe(roda);

caminho();
curso();
document.addEventListener('mp-curso', () => { muda(); curso(); });
addEventListener('storage', e => { if (/^mp\.(curso|nota|favoritos)/.test(e.key)) { muda(); curso(); } });
addEventListener('pageshow', e => { if (e.persisted) { muda(); curso(); } });
})();
