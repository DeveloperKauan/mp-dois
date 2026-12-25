/* Novidades: mostra o que é novo para você, filtra sem recarregar e faz o Nuno correr até as próximas datas. */
(() => {
'use strict';
const {$, $$} = MP, CHAVE = 'mp.novidades.v1';
$$('[data-so-js]').forEach(el => el.hidden = false);

/* Nova é a notícia que ainda não estava aqui na sua última visita. Na primeira, nenhuma leva a marca. */
const noticias = $$('[data-noticia]'), vistas = MP.le(CHAVE);
if (Array.isArray(vistas)) for (const n of noticias) $('[data-nova]', n).hidden = vistas.includes(n.id);
MP.grava(CHAVE, [...new Set([...noticias.map(n => n.id), ...(Array.isArray(vistas) ? vistas : [])])].slice(0, 90));

const filtro = $('[data-filtro]'), aviso = $('[data-filtro-aviso]'), antigas = $('.noticias-antigas');
filtro?.addEventListener('click', e => {
  const alvo = e.target.closest('a');
  if (!alvo || e.metaKey || e.ctrlKey || e.shiftKey) return;
  e.preventDefault();
  const sobre = alvo.dataset.sobre;
  for (const a of $$('a', filtro)) a === alvo ? a.setAttribute('aria-current', 'true') : a.removeAttribute('aria-current');
  const certas = noticias.filter(n => !(n.hidden = !!sobre && n.dataset.sobre !== sobre));
  if (antigas) { antigas.hidden = !$('[data-noticia]:not([hidden])', antigas); antigas.open = !!sobre; }
  if (!MP.calmo()) certas.slice(0, 8).forEach((n, i) => n.animate([{opacity: 0, transform: 'translateY(14px)'}, {opacity: 1, transform: 'none'}],
    {duration: 320, delay: i * 35, easing: 'cubic-bezier(.2,.8,.2,1)', fill: 'backwards'}));
  alvo.scrollIntoView({block: 'nearest', inline: 'center', behavior: MP.calmo() ? 'auto' : 'smooth'});
  aviso.textContent = `${certas.length} ${certas.length === 1 ? 'notícia' : 'notícias'}`;
  history.replaceState(null, '', sobre ? `?vestibular=${sobre}` : location.pathname);
});

const frente = $('[data-frente]');
if (frente) {
  const rolo = $('[data-rolo]', frente), nuno = $('.frente-nuno', frente), svg = $('svg', nuno), setas = $$('[data-passo]', frente);
  let antes = rolo.scrollLeft, para;
  const olha = () => {
    const x = rolo.scrollLeft;
    if (Math.abs(x - antes) > 1 && !MP.calmo()) {
      nuno.classList.toggle('vira', x < antes);
      MP.pose(svg, 'corre');
      clearTimeout(para);
      para = setTimeout(() => { MP.pose(svg, 'parado'); nuno.classList.remove('vira'); }, 160);
    }
    antes = x;
    setas[0].disabled = x < 4;
    setas[1].disabled = x > rolo.scrollWidth - rolo.clientWidth - 4;
  };
  rolo.addEventListener('scroll', olha, {passive: true});
  addEventListener('resize', olha);
  for (const b of setas) b.addEventListener('click', () => {
    const [um, dois] = $$('.placa-dia', rolo), passo = dois ? dois.offsetLeft - um.offsetLeft : rolo.clientWidth / 2;
    rolo.scrollBy({left: b.dataset.passo * passo * (innerWidth > 1100 ? 2 : 1), behavior: MP.calmo() ? 'auto' : 'smooth'});
  });
  olha();
}
})();
