/* Treino: uma questão por vez. A resposta é corrigida no servidor; só o melhor resultado de cada rodada fica no aparelho. */
(() => {
'use strict';
const {$, $$, calmo} = window.MP;
const CHAVE = 'mp.treino.v1', TOTAL = 4;

/* ── Melhor resultado de cada rodada ── */
const melhores = () => { const v = MP.le(CHAVE, {}); return v && typeof v === 'object' ? v : {}; };
const pintaRodadas = () => {
  const m = melhores();
  for (const a of $$('[data-rodada]')) {
    const n = m[a.dataset.rodada];
    if (!(n >= 0)) continue;
    $$('i', a).forEach((i, k) => i.classList.toggle('passou', k < n));
    $('[data-melhor]', a).textContent = `Melhor: ${n} de ${TOTAL}`;
  }
};
addEventListener('pageshow', pintaRodadas);
pintaRodadas();

/* ── Questões por matéria ── */
document.addEventListener('change', e => {
  if (!e.target.matches('[data-ver-serie]')) return;
  for (const l of $$('.quantas')) { l.hidden = l.dataset.serie !== e.target.value; l.classList.add('troca'); }
});

const palco = $('[data-treino]'), form = $('[data-questoes]');
if (!palco || form.classList.contains('corrigida')) return;
const rodada = palco.dataset.treino, prova = $('[data-prova]', palco), quem = $('[data-nuno]', prova);
const questoes = $$('.questao', form), barreiras = $$('.prova-mundo .barreira', prova), erradas = [];
const poses = Object.fromEntries($$('[data-pose]', quem).map(e => [e.dataset.pose, e]));
const posa = nome => { for (const k in poses) poses[k].hidden = k !== nome; };
/* O mundo anda 1,15 s; a barreira chega ao Nuno quando 62% do caminho já passou. */
const DURA = 1150, TOQUE = 660;
let n = 0;

function corre(ate, acertou) {
  const corpo = $('svg', poses.anda);
  posa('anda');
  prova.style.setProperty('--m', ate);
  if (acertou === false) barreiras[ate - 1].classList.add('caiu', 'cai');
  if (calmo()) return Promise.resolve();
  MP.pose(corpo, 'corre');
  if (acertou) quem.animate([{transform: 'none', easing: 'cubic-bezier(.2,.7,.4,1)'},
    {transform: 'translateY(-60%) rotate(-7deg)', easing: 'cubic-bezier(.6,0,.8,.3)'}, {transform: 'none'}], {duration: 620, delay: TOQUE - 320});
  if (acertou === false) quem.animate([{transform: 'none'}, {transform: 'rotate(15deg) translateY(4%)', offset: .3}, {transform: 'rotate(-6deg)', offset: .7}, {transform: 'none'}],
    {duration: 460, delay: TOQUE - 60, easing: 'ease-out'});
  return new Promise(ok => setTimeout(() => { MP.pose(corpo, 'parado'); ok(); }, DURA));
}

/* As opções do formulário viram botões: um toque já responde. */
for (const q of questoes) for (const rotulo of $$('.alternativa', q)) {
  const b = document.createElement('button');
  b.type = 'button';
  b.className = 'alternativa' + (rotulo.textContent.trim().length > 34 ? ' longa' : '');
  b.value = $('input', rotulo).value;
  b.append(...$$('b,span', rotulo));
  rotulo.replaceWith(b);
}
form.addEventListener('submit', e => e.preventDefault());

const icone = nome => $(`.modelo-${nome}`, form).content.cloneNode(true);
for (const nome of ['check', 'x']) {
  const t = document.createElement('template');
  t.className = 'modelo-' + nome;
  t.innerHTML = `<svg class="ic" aria-hidden="true"><use href="${$('.questao-materia use').getAttribute('href').split('#')[0]}#${nome}"/></svg>`;
  form.append(t);
}

async function responde(b) {
  const q = questoes[n], botoes = $$('.alternativa', q), lista = $('.alternativas', q);
  botoes.forEach(x => x.disabled = true);
  $('.nota-erro', q)?.remove();
  let r;
  try {
    const volta = await fetch('/prepara/corrigir', {method: 'POST', body: new URLSearchParams({item: q.dataset.item, resposta: b.value}), signal: AbortSignal.timeout(15000)});
    if (!volta.ok) throw volta;
    r = await volta.json();
  } catch {
    botoes.forEach(x => x.disabled = false);
    const erro = document.createElement('p');
    erro.className = 'nota nota-erro';
    erro.setAttribute('role', 'alert');
    erro.textContent = 'Não deu para corrigir. Confira a internet e toque de novo na sua resposta.';
    q.append(erro);
    return b.focus();
  }
  const acertou = +b.value === r.correta;
  lista.classList.add('respondida');
  botoes[r.correta].classList.add('certa');
  if (!acertou) { b.classList.add('errada'); erradas.push([n, r.tarefa]); }

  const volta = document.createElement('div'), titulo = document.createElement('strong');
  const texto = document.createElement('p'), tarefa = document.createElement('p'), segue = document.createElement('button');
  volta.className = 'volta';
  volta.tabIndex = -1;
  titulo.append(icone(acertou ? 'check' : 'x'), acertou ? 'Acertou, o Nuno pulou!' : `Caiu. A certa é a ${'ABCD'[r.correta]}.`);
  titulo.classList.toggle('errou', !acertou);
  texto.textContent = r.explicacao;
  tarefa.className = 'volta-tarefa';
  tarefa.textContent = 'Para fixar: ' + r.tarefa[0].toLowerCase() + r.tarefa.slice(1);
  segue.type = 'button';
  segue.className = 'bt';
  segue.textContent = n + 1 < TOTAL ? 'Próxima barreira' : 'Cruzar a chegada';
  segue.onclick = avanca;
  volta.append(titulo, texto, tarefa, segue);
  q.append(volta);
  volta.focus({preventScroll: true});
  const topo = prova.getBoundingClientRect().top;
  if (topo < 40 || segue.getBoundingClientRect().bottom > innerHeight - 70) prova.scrollIntoView({behavior: calmo() ? 'auto' : 'smooth'});
  corre(n + 1, acertou);
}

function avanca() {
  if (++n >= TOTAL) return termina();
  posa('pensa');
  questoes[n - 1].classList.remove('atual');
  questoes[n].classList.add('atual', 'entra');
  $('.enunciado', questoes[n]).focus({preventScroll: true});
}

async function termina() {
  const acertos = TOTAL - erradas.length, fim = $('[data-fim]', palco), m = melhores();
  const [titulo, texto] = JSON.parse(palco.dataset.fins)[acertos];
  if (!(m[rodada] >= acertos)) MP.grava(CHAVE, {...m, [rodada]: acertos});
  pintaRodadas();
  form.hidden = true;
  $('[data-fim-titulo]', fim).textContent = titulo;
  $('[data-fim-texto]', fim).textContent = texto;
  for (const [i, tarefa] of erradas) {
    const li = $$('li', fim)[i], p = $('p', li);
    li.classList.add('caiu');
    $('.barreira', li).classList.add('caiu');
    p.textContent = tarefa;
    p.hidden = false;
  }
  const nome = $(`[data-rodada="${rodada}"] b`).textContent;
  MP.cartaz?.({titulo: `Pulei ${acertos} de ${TOTAL} barreiras`, linha: 'Matemática, português, física e geografia', numero: `${acertos}/${TOTAL}`,
    legenda: `acertos na rodada ${nome}`, rodape: 'E você, pula quantas?', pose: acertos > 2 ? 'pula' : 'corre'});
  $('[data-abre=cartaz-treino]', fim).hidden = !MP.cartaz;
  fim.hidden = false;
  fim.focus({preventScroll: true});
  prova.scrollIntoView({behavior: calmo() ? 'auto' : 'smooth'});
  await corre(TOTAL + 1);
  posa(acertos > 2 ? 'festa' : 'pensa');
  if (acertos === TOTAL) { const c = quem.getBoundingClientRect(); MP.festeja(c.left + c.width / 2, c.top + c.height * .4, 40); }
}
form.addEventListener('click', e => { const b = e.target.closest('.alternativa'); if (b && !b.disabled) responde(b); });
})();
