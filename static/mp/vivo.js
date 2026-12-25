/* O que faz a turma parecer viva: a faixa balança como pano e responde à velocidade,
   os olhos acompanham quem usa a página e o humor muda com um apertão. Só trabalha no que está na tela. */
(() => {
'use strict';
const {$$, calmo} = window.MP;
const vivos = new Map();
const pontos = d => {
  const n = (d.match(/-?\d+(\.\d+)?/g) || []).map(Number), p = [];
  for (let i = 0; i < n.length; i += 2) p.push([n[i], n[i + 1]]);
  return p;
};

/* Os trechos longos da fita ganham pontos no meio, para poderem ondular. */
function corta(p, de, ate) {
  const largo = Math.abs(ate[0] - de[0]);
  if (largo < 130) return;
  const alcance = Math.min(largo, 2000), n = Math.min(26, Math.ceil(alcance / 80)), perto = de[0] > ate[0] ? de : ate;
  const meio = [];
  for (let i = 1; i < n; i++) meio.push([perto[0] - alcance * i / n, perto[1]]);
  p.push(...(perto === de ? meio : meio.reverse()));
}
function le(svg) {
  const pontas = $$('[data-ponta]', svg).map(el => {
    const p = pontos(el.getAttribute('d')), fim = Math.min(...p.map(a => a[0])), raiz = p.filter(a => a[0] > 118);
    const media = i => raiz.reduce((s, a) => s + a[i], 0) / raiz.length;
    return {el, rx: media(0), ry: media(1), atras: el.dataset.ponta === 'b',
      p: p.map(([x, y]) => [x, y, Math.max(0, Math.min(1, (118 - x) / (118 - fim)))])};
  });
  const fitas = $$('[data-fita]', svg).map(el => {
    const p = [];
    for (const ponto of pontos(el.getAttribute('d'))) {
      if (p.length) corta(p, p[p.length - 1], ponto);
      p.push(ponto);
    }
    return {el, p};
  });
  return {svg, corpo: svg.querySelector('.n-corpo'), pontas, fitas, x: null, y: 0, vx: 0, vy: 0, giro: 0, vgiro: 0, fase: Math.random() * 9, ligado: false};
}

const desenha = p => 'M' + p.map(([x, y]) => x.toFixed(1) + ' ' + y.toFixed(1)).join(' ') + 'z';
let antes = 0, quadro = 0;
function balanca(v, t, dt) {
  const esc = v.r.width / 480, x = v.r.left + scrollX, y = v.r.top + scrollY;
  if (v.x === null || Math.abs(x - v.x) > 700) { v.x = x; v.y = y; }
  const suave = Math.min(1, dt * 14);
  v.vx += ((x - v.x) / dt / esc - v.vx) * suave;
  v.vy += ((y - v.y) / dt / esc - v.vy) * suave;
  v.x = x; v.y = y;
  const lado = v.svg.closest('.vira') ? -1 : 1, alvo = Math.max(-26, Math.min(40, v.vx * lado * .022 + v.vy * .05));
  v.vgiro += ((alvo - v.giro) * 90 - v.vgiro * 8) * dt;
  v.giro += v.vgiro * dt;
  const veloz = Math.min(1, Math.hypot(v.vx, v.vy) / 1400), onda = 7 + veloz * 15, tempo = t / 1000 * 3.4 + v.fase;
  for (const {el, p, rx, ry, atras} of v.pontas) {
    el.setAttribute('d', desenha(p.map(([px, py, s]) => {
      if (!s) return [px, py];
      const a = (v.giro + Math.sin(tempo - 1.1) * 2.6) * (atras ? .8 : 1) * s * Math.PI / 180, dx = px - rx, dy = py - ry;
      const o = Math.sin(tempo - s * 2.5 - (atras ? .7 : 0)) * onda * s;
      return [rx + dx * Math.cos(a) - dy * Math.sin(a) + o * .35, ry + dx * Math.sin(a) + dy * Math.cos(a) + o];
    })));
  }
  for (const {el, p} of v.fitas) {
    el.setAttribute('d', desenha(p.map(([px, py]) => {
      if (px > 40) return [px, py];
      const d = 40 - px, onde = Math.sin(tempo * .9 - d / 170) * (9 + veloz * 26) * Math.min(1, d / 260) * Math.exp(-d / 1500);
      return [px, py + onde - v.giro * .5 * Math.min(1, d / 200) * Math.exp(-d / 700)];
    })));
  }
}
function passo(t) {
  const dt = Math.max(.004, Math.min(.05, (t - antes) / 1000));
  antes = t;
  const lista = [...vivos.values()].filter(v => v.ligado);
  /* primeiro todas as leituras, depois todas as escritas */
  for (const v of lista) v.r = v.corpo.getBoundingClientRect();
  for (const v of lista) if (v.r.width) balanca(v, t, dt);
  quadro = lista.length ? requestAnimationFrame(passo) : 0;
}

const obs = 'IntersectionObserver' in window && new IntersectionObserver(es => {
  for (const e of es) {
    const v = vivos.get(e.target);
    if (v) { v.ligado = e.isIntersecting; v.x = null; }
  }
  if (!quadro) { antes = performance.now(); quadro = requestAnimationFrame(passo); }
}, {rootMargin: '80px'});

const vive = window.MP.vive = (raiz = document) => {
  if (calmo() || !obs) return;
  for (const svg of $$('.nuno:not(.nuno-rosto):not(.vivo),.nuno-vivo:not(.vivo)', raiz)) {
    svg.classList.add('vivo');
    vivos.set(svg, le(svg));
    obs.observe(svg);
  }
};
vive();

/* ── Humor: troca de rosto no meio de um apertão ── */
window.MP.humor = (svg, humor) => {
  if (!svg || svg.classList.contains('humor-' + humor)) return;
  svg.classList.remove(...[...svg.classList].filter(c => c.startsWith('humor-') || c === 'mudou'));
  svg.classList.add('humor-' + humor);
  if (calmo()) return;
  void svg.getBoundingClientRect();
  svg.classList.add('mudou');
};
document.addEventListener('animationend', e => {
  if (e.animationName === 'n-troca') e.target.closest('.nuno')?.classList.remove('mudou');
});
})();
