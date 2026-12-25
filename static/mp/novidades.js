/* Novidades: mostra o que é novo para você e filtra sem recarregar. */
(() => {
'use strict';
const {$, $$, calmo} = MP, CHAVE = 'mp.novidades.v1';

/* Nova é a notícia que ainda não estava aqui na sua última visita. Na primeira, nenhuma leva a marca. */
const noticias = $$('[data-noticia]'), vistas = MP.le(CHAVE), id = n => n.dataset.noticia;
if (Array.isArray(vistas)) for (const n of noticias) $('[data-nova]', n).hidden = vistas.includes(id(n));
MP.grava(CHAVE, [...new Set([...noticias.map(id), ...(Array.isArray(vistas) ? vistas : [])])].slice(0, 90));

/* Um link para a notícia abre a linha dela, mesmo que ela esteja entre as mais antigas ou fora do filtro. */
const filtro = $('[data-filtro]'), aviso = $('[data-filtro-aviso]'), antigas = $('.noticias-antigas');
const abre = hash => {
  const n = noticias.find(x => '#' + id(x) === hash);
  if (!n) return false;
  if (n.hidden) mostra('');
  if (antigas?.contains(n)) antigas.open = true;
  const d = $('details', n);
  d.open = true;
  d.scrollIntoView({behavior: calmo() ? 'auto' : 'smooth'});
  $('summary', d).focus({preventScroll: true});
  return true;
};
document.addEventListener('click', e => {
  const a = e.target.closest('a[href^="#"]');
  if (a && !e.metaKey && !e.ctrlKey && abre(a.hash)) { e.preventDefault(); history.replaceState(history.state, '', a.hash); }
});
if (location.hash) abre(location.hash);

function mostra(sobre) {
  for (const a of $$('a', filtro)) a.dataset.sobre === sobre ? a.setAttribute('aria-current', 'true') : a.removeAttribute('aria-current');
  const certas = noticias.filter(n => !(n.hidden = !!sobre && n.dataset.sobre !== sobre));
  if (antigas) { antigas.hidden = !$('[data-noticia]:not([hidden])', antigas); antigas.open = !!sobre; }
  return certas;
}
filtro?.addEventListener('click', e => {
  const alvo = e.target.closest('a');
  if (!alvo || e.metaKey || e.ctrlKey || e.shiftKey) return;
  e.preventDefault();
  const {sobre} = alvo.dataset, certas = mostra(sobre);
  if (!calmo()) certas.slice(0, 8).forEach((n, i) => n.animate({opacity: [0, 1], transform: ['translateY(14px)', 'none']},
    {duration: 320, delay: i * 35, easing: 'cubic-bezier(.2,.8,.2,1)', fill: 'backwards'}));
  alvo.scrollIntoView({block: 'nearest', inline: 'center', behavior: calmo() ? 'auto' : 'smooth'});
  aviso.textContent = `${certas.length} ${certas.length === 1 ? 'notícia' : 'notícias'}`;
  history.replaceState(null, '', sobre ? `?vestibular=${sobre}` : location.pathname);
});
})();
