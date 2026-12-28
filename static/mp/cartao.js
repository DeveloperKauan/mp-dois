/* O cartão-resposta da página inicial. Tocar em uma bolha preenche até ela e mostra quantos pontos isso soma.
   No botão, o que foi marcado segue para a calculadora pela memória da aba, no formato em que ela guarda a conta. Nada sai do aparelho. */
(() => {
'use strict';
const MP = window.MP, {$, $$, alvo, humor, numero} = MP, cartao = $('[data-cartao]');
if (!cartao) return;
const CHAVE = 'mp.nota.v2', {campo, valor} = cartao.dataset;
const bolhas = $$('.cartao-bolhas label', cartao), opcoes = bolhas.map(b => $('input', b));
const frase = $('[data-acertos]', cartao), pontos = $('[data-pontos]', cartao), unidade = $('[data-unidade]', cartao);
const quem = $('.cartao-quem .nuno', cartao), segue = $('[data-cartao-segue]');
const descanso = [frase.textContent, +pontos.textContent];

/* A conta que já existe neste aparelho. Se esta série foi informada pelo total, o que for marcado aqui não mexe nela. */
const salva = MP.le(CHAVE, null, 'sessionStorage') || MP.le(CHAVE), antes = salva?.v === 2 && salva.campos ? salva : {};
const feita = MP.nota(), leva = !antes.modos || antes.modos[campo[1] - 1] === 'materias';
let n = 0, mudou = false;

const conta = (texto, v) => {
  const curto = Math.round(v * 10) / 10;
  frase.textContent = texto;
  numero(pontos, curto, Number.isInteger(curto) ? 0 : 1);
  unidade.textContent = curto < 2 ? 'ponto' : 'pontos';
};
const pinta = () => bolhas.forEach((b, i) => {
  b.classList.toggle('cheia', i < n);
  b.classList.toggle('ultima', i === n - 1);
  opcoes[i].checked = i === n - 1;
});
const fala = () => {
  frase.parentNode.classList.remove('inteira');
  if (n) conta(n === 1 ? '1 acerto vale' : `${n} acertos valem`, n * valor); else conta(...descanso);
  segue.textContent = feita ? 'Ver a minha estimativa' : n ? 'Somar as outras matérias' : 'Estimar minha nota';
};
const marca = novo => {
  cartao.style.setProperty('--de', novo > n ? n : 0);
  cartao.classList.add('tocado');
  n = novo;
  mudou = true;
  pinta();
  fala();
  const parte = n / bolhas.length;
  humor(quem, !n ? 'aberto' : parte < .34 ? 'pensa' : parte < .67 ? 'feliz' : parte < 1 ? 'riso' : 'oculos');
  MP.pula(quem, parte === 1 ? 20 : 8);
  if (parte === 1) { const r = pontos.getBoundingClientRect(); MP.festeja(r.left + r.width / 2, r.top); }
};

$('fieldset', cartao).disabled = false;
/* Quem volta encontra o que já marcou e, se fez a conta, o resultado dela. */
const ja = leva && antes.campos?.[campo];
if (ja > 0 && ja <= bolhas.length) { n = ja; cartao.classList.add('tocado'); pinta(); fala(); }
if (feita) {
  conta(feita.completa ? 'A sua estimativa deu' : 'Você já somou', feita.nota);
  frase.parentNode.classList.add('inteira');
  segue.textContent = 'Ver a minha estimativa';
  segue.href = '/calculadora#resultado';
}
for (const [i, o] of opcoes.entries()) {
  o.addEventListener('change', () => marca(i + 1));
  /* tocar de novo na última bolha apaga essa */
  bolhas[i].addEventListener('click', e => { if (e.target === o || n !== i + 1) return; e.preventDefault(); marca(i); });
}
segue.addEventListener('click', () => {
  if (!mudou || !leva) return;
  MP.grava(CHAVE, {v: 2, conclusao: '2026', area: '', curso: null, modos: ['materias', 'materias', 'materias'], ...antes,
    resumo: null, campos: {...antes.campos, [campo]: n || null}}, 'sessionStorage');
  if (!feita) segue.href = '/calculadora' + (alvo.le() || antes.curso || antes.area ? '' : '#etapa-curso');
});
})();
