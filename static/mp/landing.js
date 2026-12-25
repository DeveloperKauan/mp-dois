/* Capa: o curso e os pontos escolhidos aqui vão escrevendo a mensagem da monitoria. */
(() => {
'use strict';
const MP = window.MP, {$, $$, alvo, numero} = MP;

/* ── Vagas: a busca troca a cena sem sair da página ── */
const secao = $('#cursos'), palco = $('[data-vaga-palco]', secao), busca = $('[data-vaga-busca]', secao), campo = $('input', busca);
MP.sugere(campo, $('[data-sugestoes]', busca), o => {
  campo.value = '';
  campo.blur();
  alvo.define(o, true);
  palco.mpTroca(o.id);
});
/* Enter sem escolher uma sugestão segue para a página de cursos, com a busca feita. */
for (const a of $$('.vagas-atalhos a', secao)) a.addEventListener('click', e => {
  if (e.metaKey || e.ctrlKey || e.shiftKey) return;
  e.preventDefault();
  palco.mpTroca(a.dataset.trocaVaga);
});
document.addEventListener('mp-curso', e => { if (e.detail) palco.mpTroca(e.detail.id); });
if (alvo.le()) palco.mpTroca(alvo.le().id);

/* ── Pontos: a mesma conta da calculadora para as duas primeiras séries ── */
const caixa = $('[data-pontos]'), total = $('[data-pontos-total]', caixa);
const reguas = $$('[data-regua]', caixa).map(el => el.mpRegua), CHAVE = 'mp.nota.v2';
const guardado = MP.le(CHAVE, null, 'sessionStorage') || MP.le(CHAVE);
const soma = () => reguas.reduce((t, r) => t + +r.campo.value, 0) * 25 / 90;
const pinta = () => numero(total, +soma().toFixed(1), 1);
let tempo;
const guarda = () => {
  /* Não passa por cima de uma conta mais completa que a pessoa já fez na calculadora. */
  if (guardado?.v === 2 && (guardado.campos?.red != null || guardado.modos?.[2] !== 'materias' && guardado.modos?.[2] !== undefined)) return;
  const nota = soma(), areas = Object.fromEntries(['', 'exatas', 'biologicas', 'humanas'].map(a => [a, nota]));
  MP.grava(CHAVE, {v: 2, conclusao: '2026', area: '', curso: null, modos: ['total', 'total', 'materias'],
    campos: {s1_total: +reguas[0].campo.value, s2_total: +reguas[1].campo.value},
    resumo: {nota, maximo: nota + 50, completa: false, meta: null, areas}}, 'sessionStorage');
  document.dispatchEvent(new CustomEvent('mp-nota'));
};
if (guardado?.v === 2) reguas.forEach((r, i) => { const v = guardado.campos?.[`s${i + 1}_total`]; if (typeof v === 'number') r.define(v); });
total.dataset.valor = 30.6;
pinta();
caixa.addEventListener('input', () => { pinta(); clearTimeout(tempo); tempo = setTimeout(guarda, 200); });
})();
