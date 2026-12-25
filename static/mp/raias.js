/* A raia de uma matéria: o número e a tira com um pedaço por questão, que se toca ou se arrasta. */
(() => {
'use strict';
const lido = el => {
  const t = el.value.trim().replace(',', '.');
  const v = t === '' ? NaN : Number(t);
  return Number.isFinite(v) && v >= 0 ? Math.min(v, +el.dataset.max) : null;
};
const escreve = (el, v) => { el.value = v === null ? '' : String(v).replace('.', ','); };
const arruma = (el, linha) => {
  const inteiro = el.dataset.passo === '1';
  let t = el.value.replace(inteiro ? /\D/g : /[^\d.,]/g, '').replace('.', ',').replace(/(,.*),/g, '$1');
  if (Number(t.replace(',', '.')) > +el.dataset.max) {
    t = el.dataset.max;
    linha.classList.remove('passou'); void linha.offsetWidth; linha.classList.add('passou');
  }
  if (t !== el.value) el.value = t;
};
const pinta = el => {
  const v = lido(el), linha = el.closest('[data-raia]'), f = v === null ? 0 : v / el.dataset.max;
  linha.style.setProperty('--v', f.toFixed(4));
  linha.classList.toggle('vazia', v === null);
  linha.classList.toggle('cheia', f === 1);
};

/* opcoes.pista: um elemento da página que serve de tira no lugar da padrão; opcoes.botoes: põe os botões de tirar e somar. */
const raia = (el, mudou, {pista, botoes = false, segue} = {}) => {
  const passo = +el.dataset.passo, linha = el.closest('[data-raia]'), caixa = el.parentElement;
  const muda = v => {
    const novo = Math.max(0, Math.min(+el.dataset.max, Math.round(v * 2) / 2));
    if (lido(el) === novo && el.value !== '') return;
    escreve(el, novo);
    pinta(el);
    mudou(el);
  };
  const botao = (sinal, simbolo, fala) => {
    const b = document.createElement('button');
    b.type = 'button'; b.tabIndex = -1;
    b.setAttribute('aria-label', `${fala}: ${el.dataset.nome}`);
    b.innerHTML = `<svg class="ic" width="20" height="20" viewBox="0 0 24 24" aria-hidden="true"><path d="${simbolo}"/></svg>`;
    const anda = () => muda((lido(el) ?? 0) + sinal * passo);
    let espera, repete, segurou;
    const solta = () => { clearTimeout(espera); clearInterval(repete); };
    b.onpointerdown = e => { if (e.button) return; segurou = false; solta(); espera = setTimeout(() => { segurou = true; repete = setInterval(anda, 70); }, 380); };
    b.onpointerup = b.onpointerleave = b.onpointercancel = solta;
    b.oncontextmenu = e => e.preventDefault();
    b.onclick = () => { if (!segurou) anda(); segurou = false; };
    return b;
  };
  if (botoes) {
    el.before(botao(-1, 'M5 12h14', 'Tirar'));
    el.after(botao(1, 'M12 5v14M5 12h14', 'Somar'));
  }

  if (!pista) {
    pista = document.createElement('div');
    pista.className = 'pistinha';
    pista.setAttribute('aria-hidden', 'true');
    pista.innerHTML = '<i></i>';
    caixa.after(pista);
  }
  /* Arrasta de lado, toca para marcar e rola a página sem mexer no número. Com poucos pedaços, vale o que está debaixo do dedo. */
  let toque = null;
  const em = x => {
    const r = pista.getBoundingClientRect(), n = Math.max(0, Math.min(1, (x - r.left) / r.width)) * el.dataset.max / passo;
    return (+el.dataset.max > 40 ? Math.round(n) : Math.ceil(n - .05)) * passo;
  };
  const vai = x => muda(em(x));
  /* Tocar de novo no único pedaço marcado volta para zero. */
  const toca = x => { const v = em(x); muda(v === passo && lido(el) === passo ? 0 : v); };
  const agarra = e => { toque.puxa = true; pista.setPointerCapture(e.pointerId); linha.classList.add('puxando'); };
  const solta = () => { toque = null; linha.classList.remove('puxando'); };
  pista.onpointerdown = e => {
    if (e.button) return;
    toque = {x: e.clientX, y: e.clientY, puxa: false};
    if (e.pointerType === 'mouse') { agarra(e); toca(e.clientX); }
  };
  pista.onpointermove = e => {
    if (!toque) return;
    if (!toque.puxa) {
      const dx = Math.abs(e.clientX - toque.x);
      if (dx < 6 || dx < Math.abs(e.clientY - toque.y)) return;
      agarra(e);
    }
    vai(e.clientX);
  };
  pista.onpointerup = e => { if (toque && !toque.puxa) toca(e.clientX); solta(); };
  pista.onpointercancel = solta;

  el.addEventListener('input', () => { arruma(el, linha); pinta(el); mudou(el); });
  el.addEventListener('focus', () => el.select());
  el.addEventListener('keydown', e => {
    const quanto = {ArrowUp: passo, ArrowDown: -passo, PageUp: 5, PageDown: -5}[e.key];
    if (quanto) { e.preventDefault(); muda((lido(el) ?? 0) + quanto); }
    else if (e.key === 'Enter' && segue) { e.preventDefault(); segue(el); }
  });
};
MP.raia = Object.assign(raia, {lido, escreve, pinta});
})();
