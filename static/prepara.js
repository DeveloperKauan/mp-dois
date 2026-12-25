/* Diagnóstico da turma. A correção acontece no servidor; o relatório, só neste aparelho. */
(() => {
  const $ = id => document.getElementById(id);
  const cria = (html, onde) => { onde.insertAdjacentHTML('beforeend', html); return onde.lastElementChild; };
  const banco = JSON.parse($('itens').textContent);
  const painel = $('treino');
  const temas = banco.slice(0, 4).map(q => q.tema);
  const materias = ['Matemática', 'Português', 'Física', 'Geografia'];
  const plano = ['Compare a porcentagem inicial e a que restou usando uma tabela de 100 partes.',
    'Separe a tese das evidências em um parágrafo de opinião.',
    'Converta minutos em horas antes de dividir a distância pelo tempo.',
    'Converta a distância do mapa para centímetros reais e depois para km.'];
  let fila, falhas, acertos, rodada, revisao, pos;

  function botao(texto, acao, classe = 'bt cta', onde = painel) {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = classe;
    b.textContent = texto;
    b.onclick = acao;
    onde.append(b);
    return b;
  }
  function comeca(r) {
    rodada = r;
    fila = [0, 1, 2, 3].map(k => 4 * r + k);
    revisao = false;
    larga();
  }
  function larga() {
    pos = acertos = 0;
    falhas = [];
    pergunta();
  }
  function foco() {
    painel.tabIndex = -1;
    painel.focus({preventScroll: true});
    if (innerWidth < 861 || painel.getBoundingClientRect().top < 0) painel.scrollIntoView();
  }
  const faixa = feito => `<div class="volta-chao" aria-hidden="true" style="--feito:${100 * feito / fila.length}"><i></i>${fila.map(() => `<span style="--p:${100 / fila.length}"></span>`).join('')}</div>`;

  function pergunta() {
    const id = fila[pos], q = banco[id];
    painel.innerHTML = `<p><b>${materias[id % 4]}</b>, questão ${pos + 1} de ${fila.length}</p>${faixa(pos)}<h3></h3><div class="alternativas"></div>`;
    painel.querySelector('h3').textContent = q.texto;
    const grupo = painel.querySelector('.alternativas');
    q.opcoes.forEach((texto, j) => {
      const b = botao('', () => corrige(id, j), 'alternativa', grupo);
      b.innerHTML = `<b>${'ABCD'[j]}</b><span></span>`;
      b.lastChild.textContent = texto;
    });
    foco();
  }
  async function corrige(id, j) {
    const grupo = painel.querySelector('.alternativas'), botoes = [...grupo.children];
    botoes.forEach(b => { b.disabled = true; });
    painel.querySelector('.falha')?.remove();
    let volta;
    try {
      const r = await fetch('/prepara/corrigir', {method: 'POST', body: new URLSearchParams({item: id, resposta: j}), signal: AbortSignal.timeout(15000)});
      if (!r.ok) throw Error();
      volta = await r.json();
    } catch {
      botoes.forEach(b => { b.disabled = false; });
      cria('<p class="nota nota-erro falha">A correção não chegou. Confira a internet e toque de novo na sua resposta.</p>', painel);
      return;
    }
    const certo = volta.correta === j;
    if (certo) acertos++;
    else { falhas.push(id % 4); botoes[j].classList.add('errada'); }
    botoes[volta.correta].classList.add('certa');
    grupo.classList.add('respondida');
    painel.querySelector('.volta-chao').style.setProperty('--feito', 100 * (pos + 1) / fila.length);
    const texto = cria(`<div class="nota ${certo ? 'nota-certo' : 'nota-erro'}" tabindex="-1"><p><b>${certo ? 'Acertou!' : `A resposta é a ${'ABCD'[volta.correta]}.`}</b></p><p></p></div>`, painel);
    texto.lastChild.textContent = volta.explicacao + ' ' + volta.tarefa;
    botao(pos + 1 < fila.length ? 'Próxima questão' : 'Ver resultado', () => ++pos < fila.length ? pergunta() : fim());
    texto.focus();
  }
  function fim() {
    painel.innerHTML = `<h2>${acertos} de ${fila.length} certas</h2>`;
    if (!revisao) {
      const codigo = temas.map((_, k) => falhas.includes(k) ? 'B' : 'A');
      cria(`<p>Código da turma, rodada ${rodada + 1}. Mande só para o seu professor.</p>`, painel);
      cria(`<div class="codigo" role="img" aria-label="${codigo.join(' ')}">${codigo.map(c => `<b>${c}</b>`).join('')}</div>`, painel);
      cria('<small>A é acerto e B é erro, na ordem das questões.</small>', painel);
    }
    if (falhas.length) {
      cria('<h3>Reveja primeiro</h3>', painel);
      falhas.forEach(k => cria(`<p><b>${temas[k]}.</b> ${plano[k]}</p>`, painel));
    } else cria('<p>Você acertou todas. Experimente a outra rodada.</p>', painel);
    const acoes = cria('<div class="acoes"></div>', painel);
    if (!revisao) botao(falhas.length ? 'Treinar o que errei' : 'Fazer mais quatro', () => {
      fila = (falhas.length ? falhas : [0, 1, 2, 3]).map(k => 8 + 4 * rodada + k);
      revisao = true;
      larga();
    }, 'bt cta', acoes);
    botao('Fazer a rodada ' + (2 - rodada), () => comeca(1 - rodada), 'bt bt-2', acoes);
    foco();
  }
  const largada = cria('<div class="acoes"></div>', painel);
  botao('Começar a rodada 1', () => comeca(0), 'bt cta', largada);
  botao('Começar a rodada 2', () => comeca(1), 'bt bt-2', largada);

  /* Um rosto por aluno até caber na tela; acima disso, uma barra. */
  const desenho = (n, erros, tema) => n > 60
    ? `<progress aria-label="Erros em ${tema}" value="${erros}" max="${n}"></progress>`
    : `<div class="turma turma-g alunos" aria-hidden="true">${Array.from({length: n}, (_, k) => `<i${k < erros ? ' class="errou"' : ''}></i>`).join('')}</div>`;
  const saida = $('relatorio');
  function gera(exemplo) {
    const codigos = $('codigos').value.toUpperCase().trim().split(/[\s,]+/);
    if (codigos.some(c => !/^[AB]{4}$/.test(c))) {
      saida.innerHTML = '<p class="nota nota-erro">Cada código tem quatro letras A ou B. Separe um do outro com espaço.</p>';
      return;
    }
    const n = codigos.length;
    const linhas = temas.map((tema, k) => ({tema, k, erros: codigos.filter(c => c[k] === 'B').length})).sort((a, b) => b.erros - a.erros);
    saida.innerHTML = `<h2>${exemplo ? 'Exemplo com ' : ''}${n} ${n === 1 ? 'aluno' : 'alunos'}</h2><p>Do assunto que mais precisa de aula para o que menos precisa. Uma questão por assunto dá só um primeiro sinal.</p>`;
    linhas.forEach(({tema, k, erros}) => cria(`<div class="resultado-tema"><h3>${tema}: ${erros} de ${n} ${erros === 1 ? 'errou' : 'erraram'}</h3>${desenho(n, erros, tema)}${erros ? `<p>${plano[k]}</p>` : ''}</div>`, saida));
    botao('Imprimir ou salvar em PDF', () => window.print(), 'bt bt-2', cria('<div class="acoes"></div>', saida));
    saida.scrollIntoView();
  }
  $('demo').onclick = () => { $('codigos').value = 'ABBA BABA BAAB BBBA AABA'; gera(true); };
  $('gerar').onclick = () => gera(false);
  $('codigos').oninput = () => saida.replaceChildren();
})();
/* Pedido de proposta: monta a mensagem para a pessoa copiar. Nada é enviado. */
(() => {
  const form = document.querySelector('#proposta');
  const pedido = document.querySelector('#pedido');
  const texto = pedido.querySelector('textarea');
  const copiar = pedido.querySelector('button');
  form.oninput = () => { pedido.hidden = true; };
  form.onsubmit = e => {
    e.preventDefault();
    const dados = new FormData(form);
    const turmas = Number(dados.get('turmas'));
    const alunos = Number(dados.get('alunos'));
    if (alunos < turmas) {
      form.elements.alunos.setCustomValidity('Informe o total de estudantes de todas as turmas.');
      form.reportValidity();
      form.elements.alunos.setCustomValidity('');
      return;
    }
    texto.value = 'Olá! Quero uma proposta do Prepara para nossa instituição (' + dados.get('tipo') + '). Temos ' + turmas + (turmas === 1 ? ' turma' : ' turmas') + ' e ' + alunos + (alunos === 1 ? ' estudante' : ' estudantes') + '. Podemos agendar uma demonstração e conversar sobre valores?';
    pedido.hidden = false;
    copiar.textContent = 'Copiar mensagem';
    texto.focus();
  };
  copiar.onclick = async () => {
    try { await navigator.clipboard.writeText(texto.value); copiar.textContent = 'Mensagem copiada'; }
    catch { texto.select(); copiar.textContent = 'Texto selecionado. Use a opção Copiar do aparelho.'; }
  };
})();
