/* A corrida dos 100 pontos: cada metro da pista é um ponto da nota.
   Parada, a capa mostra o Nuno correndo no lugar. Rolando, é a rolagem que faz ele avançar. */
(() => {
'use strict';
const {$, $$} = window.MP;
const cena = $('[data-corrida]');
if (!cena) return;
const palco = $('.corrida-palco', cena), quem = $('.corrida-nuno', cena), svg = $('svg', quem);
const placar = $('[data-placar]', cena), caixa = placar.parentElement, passos = $$('[data-passo]', cena);
const placas = $('.placas', cena);
const camadas = [['.camada-longe', .05], ['.camada-meio', .2], ['.camada-perto', .58], ['.marcas', 1, 240]]
  .map(([s, ritmo, volta]) => ({el: $(s, cena), ritmo, volta}));
const LARGADA = 44, INICIO = .1, FIM = .9;
let px = 20, percurso = 1, livre = 0, metros = -LARGADA, antes = 0, ultimaRolagem = 0, visivel = true, festejou = false;
let pose = '', passo = 0;

const cabe = () => !MP.calmo() && innerHeight >= 520;
function medir() {
  const ativa = cabe();
  cena.classList.toggle('ativa', ativa);
  if (!ativa) return;
  px = parseFloat(getComputedStyle($('.placa:nth-child(2)', placas)).left) / 25 || 20;
  percurso = Math.round(100 * px * 1.25 + innerHeight * .35);
  cena.style.setProperty('--percurso', percurso + 'px');
  for (const c of camadas) c.volta = c.volta === 240 ? 240 : (c.el.firstElementChild.getBoundingClientRect().width - 1 || 1000);
}
const progresso = () => Math.min(1, Math.max(0, (palco.parentElement.getBoundingClientRect().top * -1 + topo()) / percurso));
const topo = () => parseFloat(getComputedStyle(palco).top) || 0;
const metro = p => p < INICIO ? -LARGADA * (1 - p / INICIO) : Math.min(100, (p - INICIO) / (FIM - INICIO) * 100);

function posar(nova) {
  if (nova === pose) return;
  pose = nova;
  MP.pose(svg, nova);
}
function ritmo(v) {
  for (const a of svg.getAnimations({subtree: true})) a.updatePlaybackRate(v);
}
function pintar(agora) {
  const dt = Math.min(50, agora - antes);
  antes = agora;
  if (!cena.classList.contains('ativa')) return;
  const p = progresso(), m = metro(p), andou = m - metros;
  metros = m;
  if (andou) {
    ultimaRolagem = agora;
    quem.classList.toggle('vira', andou < 0);
  }
  const naCapa = p < .004;
  cena.classList.toggle('na-capa', passo === 0);
  if (naCapa) { livre += dt * .36; quem.classList.remove('vira'); }
  const mundo = livre + m * px;
  for (const {el, ritmo: r, volta} of camadas) el.style.transform = (el.className === 'marcas' ? 'skewX(-34deg) ' : '') + `translate3d(${-(((mundo * r) % volta) + volta) % volta}px,0,0)`;
  placas.style.transform = `translate3d(${-m * px}px,0,0)`;
  placas.style.visibility = naCapa ? 'hidden' : '';

  if (m > 99.4) {
    posar('festa');
    if (!festejou) { festejou = true; const r = quem.getBoundingClientRect(); MP.festeja(r.left + r.width / 2, r.top + r.height * .3, 40); }
  } else if (naCapa || agora - ultimaRolagem < 170) {
    posar('corre');
    if (andou) ritmo(Math.min(1.9, .8 + Math.abs(andou) / Math.max(dt, 8) * 9));
    else if (naCapa) ritmo(1);
  } else posar('parado');
  if (m < 60) festejou = false;

  placar.textContent = Math.round(Math.max(0, m));
  caixa.classList.toggle('ligado', m > -14);
  const novo = m < -15 ? 0 : m < 25 ? 1 : m < 50 ? 2 : m < 80 ? 3 : m < 99.4 ? 4 : 5;
  if (novo !== passo) {
    passo = novo;
    passos.forEach(el => el.classList.toggle('ativo', +el.dataset.passo === passo));
  }
}
let rodando = false;
function quadro(t) {
  if (!visivel || document.hidden) { rodando = false; return; }
  pintar(t);
  requestAnimationFrame(quadro);
}
function rodar() {
  if (rodando || !cena.classList.contains('ativa')) return;
  rodando = true;
  antes = performance.now();
  requestAnimationFrame(quadro);
}
new IntersectionObserver(([e]) => { visivel = e.isIntersecting; if (visivel) rodar(); }).observe(cena);
document.addEventListener('visibilitychange', rodar);
/* O foco por teclado leva a cena até o trecho do link focado. */
cena.addEventListener('focusin', e => {
  const alvo = e.target.closest('[data-passo]');
  if (!alvo || +alvo.dataset.passo === passo || !cena.classList.contains('ativa')) return;
  const inicio = scrollY + cena.getBoundingClientRect().top - topo();
  scrollTo({top: inicio + (+alvo.dataset.passo === 0 ? 0 : percurso), behavior: 'instant'});
});
let refazer;
addEventListener('resize', () => { clearTimeout(refazer); refazer = setTimeout(() => { medir(); rodar(); }, 120); });
medir();
rodar();
document.fonts?.ready.then(medir);
})();
