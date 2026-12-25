/* Leva a dúvida pronta para a monitoria: monta a mensagem com o que a pessoa já fez no site, copia e abre o grupo.
   Nada é enviado por aqui. Quem cola, e decide o que contar, é a pessoa. */
(() => {
'use strict';
const {$, $$, alvo, nota, recado} = window.MP;
const br = v => v.toLocaleString('pt-BR', {maximumFractionDigits: 1});
const quero = c => c ? ` Quero ${c.nome}, ${c.lugar}.` : '';
const MODELOS = {
  nota(c, r) {
    if (!r) return `Oi! Quero entender minha nota do Provão.${quero(c)} Acertei ___ na 1ª série, ___ na 2ª e ___ na 3ª. Podem me ajudar com a conta?`;
    return `Oi! Fiz a conta no Meu Provão e minha estimativa ${r.completa ? `deu ${br(r.nota)} de 100` : `está em ${br(r.nota)}, com ${br(r.maximo - r.nota)} pontos ainda por vir`}.${quero(c)} O que vocês acham que eu faço agora?`;
  },
  curso(c) {
    return c ? `Oi!${quero(c)}${c.taxa ? ` São ${window.MP.taxa(c.taxa)} pessoas por vaga.` : ''} Alguém aqui faz esse curso ou já tentou? Queria saber como é.`
      : 'Oi! Estou em dúvida entre ___ e ___. Alguém aqui faz um desses cursos? Queria saber como é.';
  },
  questao: () => 'Oi! Travei em uma questão do Provão de ___, da ___ série, número ___. Fiquei entre ___ e ___. Como vocês resolveram?',
  datas: c => `Oi! Quero entender as próximas datas do Provão.${quero(c)} Quando sai a lista e o que eu preciso separar para a matrícula?`,
  familia: c => `Oi! Sou mãe/pai de um aluno da ___ série.${c ? ` O curso que a gente quer é ${c.nome}, ${c.lugar}.` : ''} Queria entender quais são os próximos passos.`,
};

for (const caixa of $$('[data-mensagem]')) {
  const texto = $('[data-mensagem-texto]', caixa), aviso = $('[data-mensagem-aviso]', caixa), ir = $('[data-mensagem-ir]', caixa);
  let mexeu = false;
  const escreve = () => {
    const assunto = $('input[type=radio]:checked', caixa)?.value || 'nota';
    texto.value = MODELOS[assunto](alvo.le(), nota());
    mexeu = false;
    ajusta();
  };
  /* o balão cresce com a mensagem, sem barra de rolagem dentro */
  const ajusta = () => { texto.style.height = 'auto'; if (texto.scrollHeight) texto.style.height = texto.scrollHeight + 2 + 'px'; };
  texto.addEventListener('input', () => { mexeu = true; ajusta(); });
  caixa.addEventListener('change', e => { if (e.target.type === 'radio') escreve(); });
  ir?.addEventListener('click', () => {
    navigator.clipboard?.writeText(texto.value).then(
      () => { aviso.textContent = 'Mensagem copiada. No grupo, toque no campo de texto e cole.'; recado('Mensagem copiada. É só colar no grupo.'); },
      () => { aviso.textContent = 'Não deu para copiar sozinho. Selecione o texto acima, copie e cole no grupo.'; });
  });
  caixa.closest('dialog')?.addEventListener('mp-abriu', e => {
    const assunto = e.detail?.dataset?.assunto, campo = assunto && $(`input[value="${assunto}"]`, caixa);
    if (campo) campo.checked = true;
    if (e.detail?.dataset?.origem && ir) ir.dataset.origemMonitoria = e.detail.dataset.origem;
    if (!mexeu || campo) escreve(); else ajusta();
  });
  document.addEventListener('mp-curso', () => { if (!mexeu) escreve(); });
  escreve();
}
})();
