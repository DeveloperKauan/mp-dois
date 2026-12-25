/* Leva a dúvida pronta para a monitoria: monta a mensagem com o que a pessoa já fez no site, copia e abre o grupo.
   Nada é enviado por aqui. Quem cola, e decide o que contar, é a pessoa. */
(() => {
'use strict';
const {$, $$, alvo, nota, recado} = window.MP;
const {pontos} = window.MP, br = v => v.toLocaleString('pt-BR', {maximumFractionDigits: 1});
const quero = c => c ? ` Quero ${c.nome}, ${c.lugar}.` : '';
const penso = c => c ? ` Penso em ${c.nome}, ${c.lugar}.` : '';
const MODELOS = {
  nota(c, r) {
    if (!r) return `Oi! Quero entender minha nota do Provão.${penso(c)} Acertei ___ na 1ª série, ___ na 2ª e ___ na 3ª. Podem me ajudar com a conta?`;
    return `Oi! Fiz a conta no Meu Provão e minha estimativa ${r.completa ? `deu ${br(pontos(r, c))} de 100` : `está em ${br(pontos(r, c))}, com ${br(r.maximo - r.nota)} pontos ainda por vir`}.${quero(c)} O que vocês acham que eu faço agora?`;
  },
  curso(c) {
    return c ? `Oi!${quero(c)}${c.taxa ? ` São ${window.MP.taxa(c.taxa)} pessoas por vaga.` : ''} Alguém aqui faz esse curso ou já tentou? Queria saber como é.`
      : 'Oi! Estou em dúvida entre ___ e ___. Alguém aqui faz um desses cursos? Queria saber como é.';
  },
  questao: () => 'Oi! Travei em uma questão do Provão de ___, da ___ série, número ___. Fiquei entre ___ e ___. Como vocês resolveram?',
  datas: c => `Oi! Quero entender as próximas datas do Provão.${penso(c)} Quando sai a lista e o que eu preciso separar para a matrícula?`,
  familia: c => `Oi! Sou mãe/pai de um aluno da ___ série.${c ? ` O curso que a gente quer é ${c.nome}, ${c.lugar}.` : ''} Queria entender quais são os próximos passos.`,
};

for (const caixa of $$('[data-mensagem]')) {
  const texto = $('[data-mensagem-texto]', caixa), aviso = $('[data-mensagem-aviso]', caixa), ir = $('[data-mensagem-ir]', caixa);
  let mexeu = false, escolheu = false, deste = null, dito = '', ditoEm = '';
  /* o assunto começa pelo que a pessoa já fez no site */
  const sugere = () => {
    if (escolheu) return;
    const campo = $(`input[value="${nota() ? 'nota' : alvo.le() ? 'curso' : 'nota'}"]`, caixa);
    if (campo) campo.checked = true;
  };
  const escreve = () => {
    const assunto = $('input[type=radio]:checked', caixa)?.value || 'nota';
    texto.value = assunto === ditoEm && dito || MODELOS[assunto](deste || alvo.le(), nota());
    mexeu = false;
    ajusta();
  };
  /* o balão cresce com a mensagem, sem barra de rolagem dentro */
  const ajusta = () => { texto.style.height = 'auto'; if (texto.scrollHeight) texto.style.height = texto.scrollHeight + 2 + 'px'; };
  texto.addEventListener('input', () => { mexeu = true; ajusta(); });
  caixa.addEventListener('change', e => { if (e.target.type === 'radio') { escolheu = true; escreve(); } });
  ir?.addEventListener('click', () => {
    navigator.clipboard?.writeText(texto.value).then(
      () => { aviso.textContent = 'Mensagem copiada. No grupo, toque no campo de texto e cole.'; recado('Mensagem copiada. É só colar no grupo.'); },
      () => { aviso.textContent = 'Não deu para copiar sozinho. Selecione o texto acima, copie e cole no grupo.'; });
  });
  caixa.closest('dialog')?.addEventListener('mp-abriu', e => {
    const assunto = e.detail?.dataset?.assunto, campo = assunto && $(`input[value="${assunto}"]`, caixa);
    if (campo) { campo.checked = true; escolheu = true; } else sugere();
    /* quem abriu de um curso pergunta sobre ele, mesmo que o seu curso seja outro */
    try { deste = JSON.parse(e.detail?.dataset?.curso || 'null'); } catch { deste = null; }
    dito = e.detail?.dataset?.texto || '';
    ditoEm = assunto || '';
    if (e.detail?.dataset?.origem && ir) ir.dataset.origemMonitoria = e.detail.dataset.origem;
    if (!mexeu || campo) escreve(); else ajusta();
  });
  for (const quando of ['mp-curso', 'mp-nota']) document.addEventListener(quando, () => { if (!mexeu) { sugere(); escreve(); } });
  sugere();
  escreve();
}

/* O modelo para pedir uma correção em um curso */
const copia = $('[data-copia-modelo]');
if (copia) {
  const campo = $('#modelo-correcao');
  copia.hidden = false;
  copia.addEventListener('click', async () => {
    try { await navigator.clipboard.writeText(campo.value); recado('Modelo copiado. Agora é só colar na mensagem.'); }
    catch { campo.select(); recado('Não deu para copiar sozinho. O texto está selecionado: copie e cole na mensagem.'); }
  });
}
})();
