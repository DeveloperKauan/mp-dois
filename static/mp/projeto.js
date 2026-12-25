/* Quem somos: cada Nuno corre até o próximo e entrega o bastão. */
(() => {
'use strict';
const pista = MP.$('[data-revezamento]');
if (!pista || MP.calmo()) return;
const time = MP.$$('.corredor-vez', pista), espera = ms => new Promise(r => setTimeout(r, ms));
const vez = quem => time.forEach(c => c.classList.toggle('leva', c === quem));
let correndo = false;
async function corrida() {
  if (correndo) return;
  correndo = true;
  time.forEach(c => c.getAnimations().forEach(a => a.effect.target === c && a.cancel()));
  const passo = time[1].offsetLeft - time[0].offsetLeft, largura = time[0].offsetWidth;
  const folga = Math.max(0, Math.min(passo * .3, pista.clientWidth - time.at(-1).offsetLeft - largura * .56));
  for (const [i, c] of time.entries()) {
    const svg = MP.$('.nuno', c), ultimo = i === time.length - 1;
    vez(c);
    await espera(i ? 160 : 500);
    MP.pose(svg, 'corre');
    await c.animate([{transform: 'none'}, {transform: `translateX(${ultimo ? folga : passo - largura * .7}px)`}],
      {duration: ultimo ? 620 : 1150, easing: 'cubic-bezier(.45,.05,.55,.95)', fill: 'forwards'}).finished;
    MP.pose(svg, 'parado');
  }
  const r = time.at(-1).getBoundingClientRect();
  MP.festeja(r.left + r.width / 2, r.top + r.height / 3);
  correndo = false;
}
pista.addEventListener('click', corrida);
corrida();
})();
