/* A cena da vaga acende quando chega à tela e troca de curso sem recarregar a página. */
(() => {
'use strict';
const MP = window.MP, {$, $$, alvo, calmo} = MP;
const obs = !calmo() && 'IntersectionObserver' in window && new IntersectionObserver(es => es.forEach(e => {
  if (e.isIntersecting) { e.target.classList.add('visto'); obs.unobserve(e.target); }
}), {threshold: .35});
const cenas = raiz => $$('[data-cena]', raiz).forEach(c => obs ? obs.observe(c) : c.classList.add('visto'));
cenas(document);

const guardadas = new Map();
const busca = id => {
  if (!guardadas.has(id)) {
    const pedido = fetch(`/ofertas/2026/${id}/vaga`).then(r => r.ok ? r.text() : Promise.reject(new Error(r.status)));
    guardadas.set(id, pedido);
    pedido.catch(() => guardadas.delete(id));
  }
  return guardadas.get(id);
};

for (const palco of $$('[data-vaga-palco]')) {
  let vez = 0;
  /* Troca o quadro inteiro pelo do curso escolhido. Sem rede, um toque abre a página do curso; uma troca que a pessoa não pediu (sozinha) não sai do lugar. */
  const troca = async (id, foca, sozinha) => {
    const minha = ++vez;
    if ($('[data-vaga]', palco)?.dataset.vaga === id) return;
    let html;
    try { html = await busca(id); } catch { return sozinha || palco.hasAttribute('data-fica') || location.assign('/ofertas/2026/' + id); }
    if (minha !== vez) return;
    const altura = palco.offsetHeight, antes = $('.vaga-numero b', palco)?.dataset.valorFinal;
    palco.innerHTML = html;
    const novo = $('[data-vaga]', palco), numero = $('.vaga-numero b', novo), taxa = +numero.dataset.valorFinal;
    novo.classList.add('entra');
    $$('[data-so-js]', novo).forEach(el => el.hidden = false);
    if (antes) {
      const inteiro = taxa >= 9.95;
      numero.dataset.valor = antes;
      MP.numero(numero, inteiro ? Math.round(taxa) : taxa, inteiro ? 0 : 1);
    }
    alvo.pinta();
    MP.vive(palco);
    cenas(palco);
    /* a página não dá um tranco quando o quadro novo tem outra altura */
    if (!calmo() && altura !== palco.offsetHeight)
      palco.animate([{height: altura + 'px'}, {height: palco.offsetHeight + 'px'}], {duration: 380, easing: 'cubic-bezier(.2,.8,.2,1)'});
    if (foca) $('h3 a', novo).focus({preventScroll: true});
    palco.dispatchEvent(new CustomEvent('mp-vaga', {detail: id, bubbles: true}));
  };
  palco.mpTroca = troca;
  palco.addEventListener('pointerover', e => {
    const a = e.target.closest('[data-troca-vaga]');
    if (a) busca(a.dataset.trocaVaga).catch(() => {});
  });
  palco.addEventListener('click', e => {
    const a = e.target.closest('[data-troca-vaga]');
    if (!a || e.metaKey || e.ctrlKey || e.shiftKey) return;
    e.preventDefault();
    troca(a.dataset.trocaVaga, true);
    const topo = palco.getBoundingClientRect().top;
    if (topo < 60) scrollBy({top: topo - 84, behavior: calmo() ? 'auto' : 'smooth'});
  });
}
})();
