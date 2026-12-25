/* Treino: uma questão por vez, corrigida no servidor. As quatro pílulas guardam o que a pessoa acertou.
   Só o melhor resultado de cada rodada fica no aparelho. */
(() => {
'use strict';
const {$, $$, calmo, humor} = MP;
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
const rodada = palco.dataset.treino, prova = $('[data-prova]', palco), svg = $('.treino-nuno svg', prova), pilulas = $$('[data-passo]', prova);
const vai = i => pilulas.forEach((p, k) => k === i ? p.setAttribute('aria-current', 'step') : p.removeAttribute('aria-current'));
const questoes = $$('.questao', form), modelo = $('[data-volta]', form).content.firstElementChild, erradas = [];
let n = 0;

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

const falada = b => $('span', b).textContent;
async function responde(b) {
  const q = questoes[n], botoes = $$('.alternativa', q);
  botoes.forEach(x => x.disabled = true);
  $('.nota-erro', q)?.remove();
  let r;
  try {
    const volta = await fetch('/prepara/corrigir', {method: 'POST', body: new URLSearchParams({item: q.dataset.item, resposta: b.value}), signal: AbortSignal.timeout?.(15000)});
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
  const certa = botoes[r.correta], acertou = b === certa;
  /* em respostas longas, sobram só a marcada e a certa: elas sobem e abrem espaço para a explicação */
  const ficam = acertou ? [b] : [b, certa], antes = ficam.map(x => x.getBoundingClientRect().top);
  certa.classList.add('certa');
  if (!acertou) { b.classList.add('errada'); erradas.push([n, r.tarefa]); }
  $('.alternativas', q).classList.add('respondida');
  if (!calmo()) ficam.forEach((x, i) => {
    const dy = antes[i] - x.getBoundingClientRect().top;
    if (dy) x.animate({translate: [`0 ${dy}px`, 'none']}, {duration: 360, easing: 'cubic-bezier(.2,.8,.2,1)'});
  });
  pilulas[n].classList.add(acertou ? 'certa' : 'errada');
  humor(svg, acertou ? 'riso' : 'raro');
  if (!calmo()) svg.parentElement.animate(acertou
    ? [{transform: 'none'}, {transform: 'translateY(-26%) rotate(-7deg)', offset: .4, easing: 'ease-in'}, {transform: 'none'}]
    : [{transform: 'none'}, {transform: 'translateX(-7%) rotate(-5deg)', offset: .2}, {transform: 'translateX(6%) rotate(5deg)', offset: .5}, {transform: 'none'}],
    {duration: 460, easing: 'cubic-bezier(.2,.7,.4,1)'});

  const volta = modelo.cloneNode(true), [texto, tarefa] = $$('p', volta), segue = $('button', volta), leva = $('a', volta);
  humor($('svg', volta), acertou ? 'riso' : 'pensa');
  $('strong', volta).textContent = acertou ? 'Acertou!' : `A certa é a ${'ABCD'[r.correta]}`;
  texto.textContent = r.explicacao;
  tarefa.textContent = 'Para fixar: ' + r.tarefa[0].toLowerCase() + r.tarefa.slice(1);
  tarefa.hidden = !acertou;
  segue.textContent = n + 1 < TOTAL ? 'Próxima questão' : 'Ver como foi';
  segue.onclick = avanca;
  leva.hidden = acertou;
  leva.dataset.texto = `Oi! Fiz esta questão de ${q.dataset.materia} no Meu Provão e errei:\n\n“${$('.enunciado', q).textContent}”\n\nMarquei “${falada(b)}” e a certa é “${falada(certa)}”. Alguém me explica?`;
  q.append(volta);
  volta.focus({preventScroll: true});
  /* a questão inteira na tela, do enunciado aos botões; se não couber, os botões ganham */
  const acima = q.getBoundingClientRect().top - 84, abaixo = volta.getBoundingClientRect().bottom - innerHeight + (innerWidth > 860 ? 24 : 100);
  const anda = abaixo > 0 ? abaixo : acima < 0 ? Math.max(acima, abaixo) : 0;
  if (anda) scrollBy({top: anda, behavior: calmo() ? 'auto' : 'smooth'});
}

function avanca() {
  if (++n >= TOTAL) return termina();
  vai(n);
  humor(svg, 'aberto');
  questoes[n - 1].classList.remove('atual');
  questoes[n].classList.add('atual', 'entra');
  $('.enunciado', questoes[n]).focus({preventScroll: true});
  if (prova.getBoundingClientRect().top < 60) prova.scrollIntoView({behavior: calmo() ? 'auto' : 'smooth'});
}

function termina() {
  const acertos = TOTAL - erradas.length, fim = $('[data-fim]', palco), m = melhores();
  const [titulo, texto] = JSON.parse(palco.dataset.fins)[acertos];
  if (!(m[rodada] >= acertos)) MP.grava(CHAVE, {...m, [rodada]: acertos});
  pintaRodadas();
  form.hidden = true;
  $('[data-fim-titulo]', fim).textContent = titulo;
  $('[data-fim-texto]', fim).textContent = texto;
  const leva = $('[data-fim-levar]', fim), proxima = leva.nextElementSibling;
  for (const [i, tarefa] of erradas) {
    const li = $$('li', fim)[i], p = $('p', li);
    li.classList.add('errada');
    p.textContent = tarefa;
    p.hidden = false;
  }
  leva.hidden = !erradas.length;
  proxima.classList.toggle('bt-2', erradas.length > 0);
  leva.dataset.texto = `Oi! Treinei no Meu Provão, acertei ${acertos} de ${TOTAL} e errei em ${erradas.map(([i]) => `${questoes[i].dataset.tema.toLowerCase()} (${questoes[i].dataset.materia})`).join(', ').replace(/, ([^,]*)$/, ' e $1')}. Alguém me ajuda a entender?`;
  const nome = $(`[data-rodada="${rodada}"] b`).textContent;
  MP.cartaz?.({titulo: `Acertei ${acertos} de ${TOTAL} questões`, linha: 'Matemática, português, física e geografia', numero: `${acertos}/${TOTAL}`,
    legenda: `acertos na rodada ${nome}`, rodape: 'E você, acerta quantas?',
    rodada: questoes.map((q, i) => ({nome: q.dataset.materia, certa: !erradas.some(([k]) => k === i)}))});
  $('[data-abre=cartaz-treino]', fim).hidden = !MP.cartaz;
  fim.hidden = false;
  fim.focus({preventScroll: true});
  prova.scrollIntoView({behavior: calmo() ? 'auto' : 'smooth'});
  vai(-1);
  humor(svg, acertos > 2 ? 'riso' : acertos ? 'feliz' : 'pensa');
  if (acertos === TOTAL) setTimeout(() => { const c = svg.getBoundingClientRect(); MP.festeja(c.left + c.width / 2, c.top + c.height * .4, 40); }, calmo() ? 0 : 420);
}
form.addEventListener('click', e => { const b = e.target.closest('.alternativa'); if (b && !b.disabled) responde(b); });
})();
