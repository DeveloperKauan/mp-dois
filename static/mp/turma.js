/* A carteirinha: cada toque preenche o cartão e escreve a apresentação que vai copiada para o grupo.
   Nada é enviado por aqui. As escolhas ficam em mp.turma.v1, só neste aparelho. */
(() => {
'use strict';
const MP = window.MP, {$, $$} = MP, folha = $('#turma');
if (!folha) return;
const SERIES = {1: ['1ª série', 'sou da 1ª série'], 2: ['2ª série', 'sou da 2ª série'], 3: ['3ª série', 'sou da 3ª série'], familia: ['Família', 'sou mãe ou pai de um aluno']};
const FOCOS = {aulas: ['Aulas', 'quero começar pelas aulas', 'oculos'], questoes: ['Questões', 'quero treinar questões', 'foco'], redacao: ['Redação', 'quero treinar redação', 'pensa'], apoio: ['Nota e matrícula', 'quero ajuda com a nota e a matrícula', 'feliz']};
const carteira = $('[data-carteira]', folha), foto = $('.carteira-foto', folha), ir = $('[data-turma-ir]', folha), aviso = $('[data-turma-aviso]', folha);
const antes = aviso?.textContent, guardado = MP.le('mp.turma.v1', {}) || {};
const escolha = {serie: SERIES[guardado.serie] ? String(guardado.serie) : '', foco: FOCOS[guardado.foco] ? guardado.foco : ''};

const apresentacao = () => {
  const partes = [SERIES[escolha.serie]?.[1], FOCOS[escolha.foco]?.[1]].filter(Boolean);
  if (!partes.length) return 'Oi! Quero estudar com vocês para o Provão.';
  const frase = partes.join(' e ') + (partes.length < 2 && escolha.serie ? ' e quero estudar com vocês' : '');
  return `Oi! ${frase[0].toUpperCase()}${frase.slice(1)}.`;
};
function pinta(qual) {
  for (const [nome, tabela] of [['serie', SERIES], ['foco', FOCOS]]) {
    const valor = tabela[escolha[nome]]?.[0], campo = $(`[data-campo=${nome}]`, carteira);
    if (!valor || campo.textContent === valor) continue;
    campo.textContent = valor;
    campo.classList.remove('novo');
    void campo.offsetWidth;
    campo.classList.add('novo');
  }
  const pronta = !!(escolha.serie && escolha.foco);
  MP.humor(foto.firstElementChild, pronta ? 'riso' : FOCOS[escolha.foco]?.[2] || (escolha.serie ? 'feliz' : 'aberto'));
  foto.classList.toggle('formado', pronta);
  if (pronta && !carteira.classList.contains('completa')) ir?.classList.add('pronta');
  carteira.classList.toggle('completa', pronta);
  if (aviso) aviso.textContent = escolha.serie || escolha.foco ? `Já vai copiado: “${apresentacao()}”` : antes;
  if (!qual) return;
  carteira.classList.remove('mexeu');
  void carteira.offsetWidth;
  carteira.classList.add('mexeu');
}
for (const nome of ['serie', 'foco']) for (const campo of $$(`input[name=turma-${nome}]`, folha)) {
  campo.checked = campo.value === escolha[nome];
  campo.addEventListener('change', () => {
    escolha[nome] = campo.value;
    MP.grava('mp.turma.v1', escolha);
    pinta(nome);
    const icone = campo.nextElementSibling;
    icone.classList.remove('figura-viva');
    void icone.offsetWidth;
    icone.classList.add('figura-viva');
  });
}
folha.addEventListener('mp-abriu', e => {
  const origem = e.detail?.dataset?.origem;
  if (origem) for (const link of $$('[data-grupo-monitoria]', folha)) link.dataset.origemMonitoria = origem;
  carteira.classList.remove('mexeu');
  folha.scrollTop = 0;
});
ir?.addEventListener('click', () => {
  MP.copia(apresentacao()).then(() => { aviso.textContent = 'Apresentação copiada. No grupo, toque no campo de texto e cole.'; }, () => { aviso.textContent = `No grupo, conte quem é você: “${apresentacao()}”`; });
});
pinta();
})();
