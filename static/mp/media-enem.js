/* O boletim fica apenas nos campos sem nome. Um ano completo por média. */
(() => {
  'use strict';
  const raiz = document.querySelector('.media-form');
  const form = raiz.querySelector('form');
  const todos = seletor => Array.from(form.querySelectorAll(seletor));
  const anos = todos('[data-edicao]');
  const duas = form.querySelector('[data-duas]');
  const erro = form.querySelector('.media-erro');
  const saida = form.querySelector('.media-saida');
  const placar = document.querySelector('#placar');
  const inicial = placar.cloneNode(true);
  const notas = ano => todos('input[data-ano="' + ano + '"]');
  const pesos = id => todos('input[data-peso="' + id + '"]');
  const soma = valores => valores.reduce((a, b) => a + b, 0);
  const fmt = n => n.toLocaleString('pt-BR', {minimumFractionDigits: 2, maximumFractionDigits: 2});

  function limparResultado() {
    if (!saida.hidden) {
      placar.replaceChildren(...inicial.cloneNode(true).childNodes);
      saida.hidden = true;
      saida.replaceChildren();
    }
    erro.textContent = '';
    todos('[aria-invalid]').forEach(campo => campo.removeAttribute('aria-invalid'));
  }

  function atualizar() {
    limparResultado();
    for (const ano of anos) {
      todos('[data-ano="' + ano.dataset.edicao + '"]').forEach(el => { el.hidden = !ano.checked; });
    }
    todos('[data-segundo]').forEach(el => { el.hidden = !duas.checked; });
    form.querySelector('[data-notas]').style.setProperty('--colunas', Math.max(1, anos.filter(a => a.checked).length));
    form.querySelector('[data-pesos]').style.setProperty('--colunas', duas.checked ? 2 : 1);
  }

  function avisar(campo, mensagem) {
    erro.textContent = mensagem;
    campo.setAttribute('aria-invalid', 'true');
    campo.focus();
  }

  function ler(campos, boletim) {
    const valores = [];
    for (const [i, campo] of campos.entries()) {
      const texto = campo.value.trim().replace(',', '.');
      const valor = Number(texto);
      if (!/^\d+(?:\.\d+)?$/.test(texto) || !Number.isFinite(valor)) {
        avisar(campo, 'Preencha ' + campo.getAttribute('aria-label') + ' com um número válido, sem sinal.');
        return;
      }
      if (boletim && i === 4 && (!valor || valor > 1000)) {
        avisar(campo, 'Confira a redação. Para o Sisu, use uma edição com nota acima de zero e até 1.000.');
        return;
      }
      valores.push(valor);
    }
    if (!boletim && !soma(valores)) {
      avisar(campos[0], 'Pelo menos um dos pesos do curso precisa ser maior que zero.');
      return;
    }
    return valores;
  }

  function texto(tag, conteudo) {
    const el = document.createElement(tag);
    el.textContent = conteudo;
    return el;
  }

  let exemplo = false;
  form.addEventListener('input', e => {
    if (e.target.hasAttribute('data-ano')) {
      exemplo = false;
      window.MP?.contar?.('iniciou');
    }
  });
  function calcular(e) {
    e.preventDefault();
    limparResultado();
    const boletins = [];
    for (const ano of anos.filter(a => a.checked)) {
      const valores = ler(notas(ano.dataset.edicao), true);
      if (!valores) return;
      boletins.push({ano: ano.dataset.edicao, valores});
    }
    if (!boletins.length) return avisar(anos[0], 'Escolha pelo menos uma edição do Enem.');
    const resultados = [];
    for (const id of (duas.checked ? ['A', 'B'] : ['A'])) {
      const p = ler(pesos(id), false);
      if (!p) return;
      const total = soma(p);
      const medias = boletins.map(({ano, valores}) => {
        const pontos = soma(valores.map((n, i) => n * p[i]));
        return {ano, pontos, media: pontos / total};
      }).sort((a, b) => b.media - a.media);
      const melhores = medias.filter(m => Math.abs(m.media - medias[0].media) < 1e-9).map(m => m.ano);
      resultados.push({id, medias, total, melhores});
    }
    saida.append(texto('h2', 'Sua média por curso'));
    placar.replaceChildren();
    for (const {id, medias, total, melhores} of resultados) {
      const titulo = 'Curso ' + id + ' · Enem ' + melhores.join(' e ');
      placar.append(texto('span', titulo), texto('strong', fmt(medias[0].media)));
      const bloco = document.createElement('section');
      bloco.append(texto('h3', titulo + ' · ' + fmt(medias[0].media)));
      for (const m of medias) {
        bloco.append(texto('p', m.ano + ' · ' + fmt(m.pontos) + ' ÷ ' + fmt(total) + ' = ' + fmt(m.media)));
      }
      saida.append(bloco);
    }
    saida.append(texto('p', 'Maior média entre as edições informadas, sem bônus ou verificação das notas mínimas. Confira a classificação no Sisu.'));
    saida.hidden = false;
    if (!exemplo) window.MP?.contar?.('resultado');
    saida.focus({preventScroll: true});
    saida.scrollIntoView({block: 'center'});
  }

  form.addEventListener('submit', calcular);
  form.addEventListener('input', atualizar);
  form.addEventListener('reset', () => queueMicrotask(atualizar));
  form.querySelector('[data-exemplo]').addEventListener('click', () => {
    form.reset();
    exemplo = true;
    anos[1].checked = true;
    duas.checked = true;
    for (const [grupo, valores] of [[notas(2026), [600,650,700,800,900]], [notas(2025), [650,700,700,640,950]],
                                    [pesos('A'), [1,1,1,2,1]], [pesos('B'), [1,1,1,1,3]]]) {
      grupo.forEach((campo, i) => { campo.value = valores[i]; });
    }
    queueMicrotask(() => form.requestSubmit());
  });
  atualizar();
  raiz.hidden = false;
})();
