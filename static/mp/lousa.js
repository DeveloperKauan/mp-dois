/* A lousa da capa: o giz escreve traço por traço, a turma acompanha com os olhos e uma cena puxa a outra.
   Para quando sai da tela, com a aba escondida ou no botão. Com movimento reduzido, só o giz escreve, no lugar: ninguém pula,
   nada passeia pela lousa e a cena só troca quando a pessoa escolhe. */
(() => {
'use strict';
const MP = window.MP, {$, $$, calmo} = MP;
const lousa = $('[data-lousa]');
if (!lousa) return;
const quadro = $('.lousa-quadro', lousa), mao = $('.lousa-mao', lousa), giz = $('[data-giz]', mao), pausa = $('[data-lousa-pausa]', lousa);
const opcoes = $$('input[name=lousa]', lousa), turma = Object.fromEntries($$('[data-quem]', lousa).map(b => [b.dataset.quem, b]));
/* Quanto cada cena corre, e a cara da turma no começo e no fim dela. */
const CENAS = {
  aulas: {vel: 1.25, antes: {nuvem: 'aberto', arquivo: 'aberto'}, depois: {nuvem: 'feliz', arquivo: 'riso'}},
  questoes: {vel: 1.3, antes: {nuvem: 'pensa', arquivo: 'raro'}, depois: {nuvem: 'riso', arquivo: 'feliz'}},
  redacao: {vel: 1.7, antes: {nuvem: 'foco', arquivo: 'aberto'}, depois: {nuvem: 'feliz', arquivo: 'pisca'}},
  apoio: {vel: 1.2, antes: {nuvem: 'raro', arquivo: 'foco'}, depois: {nuvem: 'riso', arquivo: 'riso'}},
};
const ordem = Object.keys(CENAS);
let vivas = [], relogio = 0, rota = [], depois = null, naTela = false, parada = false, cena = null, mexeu = false;

/* ── Escrever ── */
const tracosDe = raiz => $$('path.gz,.gz>path', raiz);
/* Põe os traços na fila e devolve em que instante a escrita termina. A rota é por onde o giz passa. */
function escreve(tracos, vel, comeco = 0) {
  let t = comeco, ultimo = rota.at(-1);
  for (const p of tracos) {
    const total = p.getTotalLength(), a = p.getPointAtLength(0);
    if (ultimo) t += Math.min(240, 24 + Math.hypot(a.x - ultimo.x, a.y - ultimo.y) / 2.4);
    const dura = Math.max(46, Math.min(820, total / vel));
    /* escondido até a sua vez: há navegador que desenha a ponta redonda de um traço ainda vazio */
    vivas.push(p.animate([{strokeDashoffset: 1.02, visibility: 'hidden'}, {strokeDashoffset: 0, visibility: 'visible'}], {duration: dura, delay: t, fill: 'backwards'}));
    const n = Math.min(14, Math.max(2, Math.ceil(total / 26)));
    for (let i = 0; i <= n; i++) {
      const {x, y} = i ? p.getPointAtLength(total * i / n) : a;
      rota.push({t: t + dura * i / n, x, y});
    }
    ultimo = rota.at(-1);
    t += dura;
  }
  return t;
}
/* O giz segue a rota; os olhos da turma seguem o giz. */
function segue(fim) {
  if (rota.length < 2 || calmo()) return;
  mao.removeAttribute('hidden');
  const quadros = rota.map(r => ({transform: `translate(${r.x}px,${r.y}px)`, offset: Math.min(1, r.t / fim)}));
  if (quadros[0].offset) quadros.unshift({...quadros[0], offset: 0});
  vivas.push(giz.animate(quadros, {duration: fim, fill: 'both'}));
  vivas.push(giz.animate([{opacity: 1}, {opacity: 0}], {duration: 180, delay: fim + 60, fill: 'both'}));
}
const olha = (x, y) => {
  for (const [quem, b] of Object.entries(turma)) {
    const r = {nuvem: [130, 400], arquivo: [300, 400], cerebro: [560, 390]}[quem], lado = quem === 'cerebro' ? -1 : 1;
    b.style.setProperty('--olhar-x', Math.max(-17, Math.min(17, (x - r[0]) / 15)) * lado + 'px');
    b.style.setProperty('--olhar-y', Math.max(-13, Math.min(6, (y - r[1]) / 18)) + 'px');
  }
};
const poeCara = caras => { for (const [quem, humor] of Object.entries(caras)) MP.humor(turma[quem].firstElementChild, humor); };
const pula = quem => calmo() || turma[quem].animate([{translate: '0 0'}, {translate: '0 -18px', offset: .4}, {translate: '0 2px', offset: .78}, {translate: '0 0'}], {duration: 520, easing: 'ease-out'});

/* ── O relógio: um só, que para junto com tudo ── */
let marcos = [], anda = false, ultimoQuadro = 0;
function passo(agora) {
  if (!anda) return;
  relogio += Math.min(80, agora - ultimoQuadro);
  ultimoQuadro = agora;
  if (rota.length && relogio <= rota.at(-1).t) {
    const r = rota.find(p => p.t >= relogio);
    if (r) olha(r.x, r.y);
  }
  while (marcos.length && marcos[0].t <= relogio) marcos.shift().faz();
  requestAnimationFrame(passo);
}
function regula() {
  const deve = naTela && !parada && !document.hidden && marcos.length > 0;
  for (const a of vivas) if (a.playState !== 'finished') deve ? a.play() : a.pause();
  if (deve && !anda) { anda = true; ultimoQuadro = performance.now(); requestAnimationFrame(passo); }
  anda = deve;
}
const marca = (t, faz) => { marcos.push({t, faz}); marcos.sort((a, b) => a.t - b.t); };

/* ── Uma cena ── */
const aba = id => $(`[for=lousa-${id}]`, lousa);
const vaiSozinha = () => !mexeu && !calmo();
function limpa() {
  for (const a of vivas) a.cancel();
  vivas = []; rota = []; marcos = []; relogio = 0;
  mao.setAttribute('hidden', '');
  turma.nuvem.classList.remove('formado');
  $$('.terminou', lousa).forEach(n => n.classList.remove('terminou'));
}
function termina(id) {
  $(`[data-cena=${id}]`, lousa).classList.add('terminou');
  poeCara(CENAS[id].depois);
  /* No fim do caminho até a matrícula, o Nuno se forma. */
  turma.nuvem.classList.toggle('formado', id === 'apoio');
  pula('nuvem');
  setTimeout(() => pula('arquivo'), 130);
  olha(350, 470);
}
/* A barrinha em cima da aba mostra quanto falta para trocar. */
const corre = (id, ms) => vivas.push($('i', aba(id)).animate([{transform: 'scaleX(0)'}, {transform: 'scaleX(1)'}], {duration: ms, easing: 'linear'}));
const proxima = id => { const n = ordem[(ordem.indexOf(id) + 1) % ordem.length]; $('#lousa-' + n).checked = true; mostra(n); };

function mostra(id) {
  limpa();
  cena = id;
  const caixa = $(`[data-cena=${id}]`, lousa), {vel, antes} = CENAS[id];
  aba(id).classList.remove('figura-viva');
  void aba(id).offsetWidth;
  aba(id).classList.add('figura-viva');
  poeCara(antes);
  if (id === 'questoes') return pergunta(caixa, vel);
  const fim = escreve(tracosDe(caixa), vel, 260);
  segue(fim);
  marca(fim, () => termina(id));
  if (vaiSozinha()) { corre(id, fim + 3200); marca(fim + 3200, () => proxima(id)); }
  regula();
}

/* ── A questão: quem quiser responde; se ninguém tocar, o giz resolve ── */
const caixaOpcoes = $('.lousa-opcoes', lousa);
let resolver = null;
function pergunta(caixa, vel) {
  const frase = $('[data-frase]', caixa), conta = $('[data-solucao]', caixa), solucao = tracosDe(conta);
  frase.textContent = frase.dataset.original ||= frase.textContent;
  conta.style.visibility = 'hidden';
  caixaOpcoes.classList.remove('respondida');
  caixaOpcoes.hidden = true;
  const fim = escreve(tracosDe(caixa).filter(p => !conta.contains(p)), vel, 260);
  segue(fim);
  marca(fim, () => { caixaOpcoes.hidden = false; frase.textContent = 'Qual é a certa? Toque nela.'; });
  resolver = (escolha) => {
    resolver = null;
    marcos = [];
    for (const a of vivas) a.cancel();
    vivas = []; rota = []; relogio = 0;
    caixaOpcoes.classList.add('respondida');
    conta.style.visibility = '';
    const certo = escolha === '12';
    if (escolha) { poeCara({nuvem: certo ? 'riso' : 'raro'}); if (certo) pula('nuvem'); }
    frase.textContent = certo ? 'Isso! 10% de 40 é 4. Três vezes 4 dá 12.' : escolha ? 'Quase! Veja: 10% de 40 é 4. Três vezes 4 dá 12.' : '10% de 40 é 4. Três vezes 4 dá 12.';
    const ate = escreve(solucao, vel, escolha ? 420 : 200);
    segue(ate);
    marca(ate, () => termina('questoes'));
    if (vaiSozinha()) { corre('questoes', ate + 3400); marca(ate + 3400, () => proxima('questoes')); }
    regula();
  };
  marca(fim + (vaiSozinha() ? 5200 : 9000), () => resolver?.(''));
  regula();
}
caixaOpcoes.addEventListener('click', e => {
  const b = e.target.closest('[data-responde]');
  if (!b || !resolver) return;
  retoma();
  resolver(b.dataset.responde);
});

/* ── Controles ── */
function retoma() { parada = false; pausa.classList.remove('parada'); pausa.setAttribute('aria-label', 'Pausar a lousa'); }
/* Quem escolhe uma aba fica nela: dali em diante a lousa não troca sozinha. */
for (const o of opcoes) o.addEventListener('change', () => { mexeu = true; retoma(); mostra(o.value); });
lousa.classList.add('pronta');
if (!calmo()) {
  pausa.hidden = false;
  pausa.addEventListener('click', () => {
    if (!marcos.length) { retoma(); return mostra(cena); }
    parada = !parada;
    pausa.classList.toggle('parada', parada);
    pausa.setAttribute('aria-label', parada ? 'Continuar a lousa' : 'Pausar a lousa');
    regula();
  });
  document.addEventListener('visibilitychange', regula);
}
new IntersectionObserver(es => {
  naTela = es.at(-1).isIntersecting;
  if (naTela && !cena) return mostra(opcoes.find(o => o.checked).value);
  regula();
}, {threshold: .12}).observe(quadro);
})();
