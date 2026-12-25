/* Novidades: mostra o que é novo para você, filtra sem recarregar e faz o Nuno correr até as próximas datas. */
(() => {
'use strict';
const {$, $$, calmo, humor} = MP, CHAVE = 'mp.novidades.v1';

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

/* A linha do tempo: o Nuno fica, as datas passam por ele. O que ficou para trás ganha a cor da faixa. */
const frente = $('[data-frente]');
if (frente) {
  const rolo = $('[data-rolo]', frente), nuno = $('.frente-nuno', frente), svg = $('svg', nuno);
  const setas = $$('[data-passo]', frente), dias = $$('[data-dia]', rolo);
  let antes = rolo.scrollLeft, para;
  const olha = () => {
    const x = rolo.scrollLeft, nariz = nuno.getBoundingClientRect().right - nuno.offsetWidth * .3;
    if (Math.abs(x - antes) > 1 && !calmo()) {
      svg.classList.add('voando');
      nuno.classList.toggle('vira', x < antes);
      humor(svg, 'foco');
      clearTimeout(para);
      para = setTimeout(() => { svg.classList.remove('voando'); nuno.classList.remove('vira'); humor(svg, 'aberto'); }, 170);
    }
    antes = x;
    for (const d of dias) d.classList.toggle('foi', d.getBoundingClientRect().left < nariz);
    setas[0].disabled = x < 4;
    setas[1].disabled = x > rolo.scrollWidth - rolo.clientWidth - 4;
  };
  rolo.addEventListener('scroll', olha, {passive: true});
  addEventListener('resize', olha);
  for (const b of setas) b.addEventListener('click', () => {
    const passo = dias[1] ? dias[1].offsetLeft - dias[0].offsetLeft : rolo.clientWidth / 2;
    rolo.scrollBy({left: b.dataset.passo * passo * (innerWidth > 1100 ? 2 : 1), behavior: calmo() ? 'auto' : 'smooth'});
  });
  olha();
}
})();
