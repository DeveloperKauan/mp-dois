/* Página inicial: o topo acompanha a capa, a busca de vagas troca a cena e cada seção se monta quando chega à tela. */
(() => {
'use strict';
const MP = window.MP, {$, $$, alvo, calmo} = MP;
const aoVer = (el, fn, limite = .3) => {
  if (!el) return;
  if (!('IntersectionObserver' in window)) return fn(true);
  const obs = new IntersectionObserver(es => fn(es.at(-1).isIntersecting, obs), {threshold: limite});
  obs.observe(el);
};

/* ── O topo fica vermelho enquanto a capa está atrás dele ── */
const corDoNavegador = $('meta[name=theme-color]');
const sobreACapa = sim => { document.body.classList.toggle('na-capa', sim); corDoNavegador.content = sim ? '#d90a0a' : '#fffaf4'; };
sobreACapa(true);
if ('IntersectionObserver' in window) new IntersectionObserver(es => sobreACapa(es.at(-1).isIntersecting), {rootMargin: '-60px 0px 0px'}).observe($('.heroi'));

/* ── Vagas: a busca e os atalhos trocam a cena sem sair da página ── */
const secao = $('#cursos'), palco = $('[data-vaga-palco]', secao), busca = $('[data-vaga-busca]', secao), texto = $('input', busca), atalhos = $$('.vagas-atalhos a', secao);
MP.sugere(texto, $('[data-sugestoes]', busca), o => {
  texto.value = '';
  texto.blur();
  alvo.define(o, true);
  palco.mpTroca(o.id);
});
/* Enter sem escolher uma sugestão segue para a página de cursos, com a busca feita. */
for (const a of atalhos) a.addEventListener('click', e => {
  if (e.metaKey || e.ctrlKey || e.shiftKey) return;
  e.preventDefault();
  palco.mpTroca(a.dataset.trocaVaga);
});
const marca = id => atalhos.forEach(a => a.toggleAttribute('aria-current', a.dataset.trocaVaga === id));
palco.addEventListener('mp-vaga', e => marca(e.detail));
marca($('[data-vaga]', palco)?.dataset.vaga);
document.addEventListener('mp-curso', e => { if (e.detail) palco.mpTroca(e.detail.id); });
if (alvo.le()) palco.mpTroca(alvo.le().id);

/* ── As peças do site se montam uma vez, quando chegam à tela ── */
const bento = $('.bento'), anel = $('[data-anel-capa] [data-anel]');
if (bento) aoVer(bento, (visivel, obs) => {
  if (!visivel) return;
  obs?.disconnect();
  bento.classList.add('visto');
  if (calmo()) return;
  MP.anelEntra(anel);
  const numero = $('[data-anel-numero]', anel);
  numero.dataset.valor = 0;
  MP.numero(numero, +anel.closest('[data-anel-capa]').dataset.anelCapa, 1, 1250);
}, .18);
})();
