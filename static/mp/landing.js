/* Capa: o grupo de exemplo anda sozinho, a busca de vagas troca a cena e o botão do grupo nunca some de vista. */
(() => {
'use strict';
const MP = window.MP, {$, $$, alvo, calmo} = MP;
const aoVer = (el, fn, limite = .3) => {
  if (!el) return;
  if (!('IntersectionObserver' in window)) return fn(true);
  const obs = new IntersectionObserver(es => fn(es.at(-1).isIntersecting, obs), {threshold: limite});
  obs.observe(el);
};

/* ── O botão do topo aparece quando o da capa sai da tela ── */
aoVer($('[data-chamada] .bt'), visivel => document.body.classList.toggle('sem-chamada', !visivel), 0);

/* ── A conversa: uma dúvida de cada vez, no ritmo de quem digita. Para quando sai da tela, com a aba escondida ou no botão. ── */
const papo = $('[data-papo]'), fila = $('[data-papo-fila]', papo), pausa = $('[data-papo-pausa]', papo), campo = $('[data-papo-campo]', papo);
if (papo && !calmo()) {
  const cenas = $$('template[data-cena]', papo).map(t => ({falas: [...t.content.children], fim: 'fim' in t.dataset}));
  const bonecos = Object.fromEntries($$('[data-quem]', papo).map(b => [b.dataset.quem, b]));
  let naTela = false, parado = false, acabou = false, espera = null;
  const anda = () => naTela && !parado && !document.hidden;
  const regula = () => {
    if (!espera) return;
    clearTimeout(espera.id);
    if (espera.desde) espera.falta -= performance.now() - espera.desde;
    espera.desde = 0;
    if (!anda()) return;
    espera.desde = performance.now();
    espera.id = setTimeout(() => { const {pronto} = espera; espera = null; pronto(); }, Math.max(0, espera.falta));
  };
  const respira = ms => new Promise(pronto => { espera = {pronto, falta: ms, desde: 0, id: 0}; regula(); });

  /* Cada balão novo empurra os outros para cima. A altura do celular não muda. */
  const poe = (no, noLugarDe) => {
    const antes = fila.offsetHeight;
    if (noLugarDe) noLugarDe.replaceWith(no); else fila.append(no);
    no.classList.add('entra');
    const subiu = fila.offsetHeight - antes;
    if (subiu) fila.animate([{transform: `translateY(${subiu}px)`}, {transform: 'none'}], {duration: 420, easing: 'cubic-bezier(.2,.8,.2,1)'});
    while (fila.children.length > 9) fila.firstElementChild.remove();
    return no;
  };
  const reage = (quem, humor, pula) => {
    const b = bonecos[quem];
    if (!b) return;
    clearTimeout(b.volta);
    MP.humor(b.firstElementChild, humor);
    if (pula) {
      b.animate([{transform: 'none'}, {transform: 'translateY(-16px) scale(.97,1.05)', offset: .38}, {transform: 'translateY(3px) scale(1.04,.94)', offset: .72}, {transform: 'none'}], {duration: 520, easing: 'ease-out'});
      b.volta = setTimeout(() => MP.humor(b.firstElementChild, b.dataset.calmo), 3600);
    }
  };
  const digitando = fala => {
    const no = fala.cloneNode(true);
    $('p', no).outerHTML = '<p class="digita"><i></i><i></i><i></i></p>';
    no.setAttribute('aria-hidden', 'true');
    return no;
  };
  const conta = async () => {
    await respira(3400);
    for (const cena of cenas) {
      for (const fala of cena.falas) {
        const quem = fala.dataset.de;
        if (!quem) { poe(fala.cloneNode(true)); await respira(1000); continue; }
        reage(quem, 'pensa');
        const pontinhos = poe(digitando(fala));
        await respira(1150);
        poe(fala.cloneNode(true), pontinhos);
        reage(quem, fala.dataset.humor, true);
        await respira(cena.fim ? 200 : 900 + fala.textContent.length * 17);
      }
      if (!cena.fim) await respira(1500);
    }
    acabou = true;
    campo.classList.add('chama');
    pausa.classList.add('fim');
    pausa.setAttribute('aria-label', 'Ver a conversa de novo');
  };
  pausa.hidden = false;
  pausa.addEventListener('click', () => {
    if (acabou) {
      acabou = false;
      parado = false;
      campo.classList.remove('chama');
      pausa.classList.remove('fim');
      pausa.setAttribute('aria-label', 'Pausar a conversa');
      conta();
      return;
    }
    parado = !parado;
    pausa.classList.toggle('parado', parado);
    pausa.setAttribute('aria-label', parado ? 'Continuar a conversa' : 'Pausar a conversa');
    regula();
  });
  aoVer($('.papo', papo), visivel => { naTela = visivel; regula(); }, .25);
  document.addEventListener('visibilitychange', regula);
  conta();
}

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

/* ── No fim, a turma comemora quem chegou até aqui ── */
const turma = $('[data-turma-fim]');
if (turma && !calmo()) aoVer(turma, (visivel, obs) => {
  if (!visivel) return;
  obs?.disconnect();
  [...turma.children].forEach((n, i) => n.animate(
    [{transform: 'none'}, {transform: 'translateY(-26px) scale(.96,1.06)', offset: .4}, {transform: 'translateY(4px) scale(1.05,.92)', offset: .74}, {transform: 'none'}],
    {duration: 620, delay: 120 + i * 130, easing: 'ease-out'}));
}, .8);
})();
