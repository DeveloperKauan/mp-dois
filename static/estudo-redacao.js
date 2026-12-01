(() => {
  const oficina = document.querySelector('[data-oficina]');
  if (!oficina) return;
  const el = id => oficina.querySelector('#' + id);
  const texto = el('rascunho-redacao'), baixar = el('baixar-rascunho'), contagem = el('oficina-contagem');
  function contar() {
    const limpo = texto.value.trim(), n = limpo ? limpo.split(/\s+/u).length : 0;
    baixar.disabled = !n;
    contagem.textContent = n + (n === 1 ? ' palavra' : ' palavras');
  }
  contar();
  baixar.hidden = contagem.hidden = false;
  texto.addEventListener('input', contar);
  window.addEventListener('pageshow', contar);
  baixar.addEventListener('click', () => {
    if (!texto.value.trim()) return;
    const url = URL.createObjectURL(new Blob([texto.value], {type:'text/plain;charset=utf-8'}));
    const link = document.createElement('a');
    link.href = url;
    link.download = 'rascunho-redacao.txt';
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 2000);
  });

  const lista = el('redacoesList'), status = el('redacoesStatus');
  const filtro = el('vestibularFilter'), botao = el('loadRedacoes');
  el('filtrosRedacoes').hidden = false;
  el('avisoRedacoes').hidden = true;
  const origem = new URLSearchParams(location.search);
  let ano = /^20\d{2}$/.test(origem.get('ano')) ? origem.get('ano') : '';
  if ([...filtro.options].some(op => op.value === origem.get('vestibular'))) filtro.value = origem.get('vestibular');
  let pedido;
  if (ano) {
    const limpar = document.createElement('button');
    limpar.type = 'button';
    limpar.textContent = 'Ver todas as edições (filtro: ' + ano + ')';
    limpar.addEventListener('click', () => { ano = ''; limpar.remove(); botao.focus(); carregar(); });
    botao.after(limpar);
  }
  const nomes = {provao:'Provão Paulista', fuvest:'Fuvest', enem:'Enem'};
  function exemplo(item) {
    const card = document.createElement('article');
    card.className = 'redacao-exemplo';
    function linha(tag, valor) {
      const elemento = document.createElement(tag);
      elemento.textContent = valor;
      card.append(elemento);
    }
    linha('h4', item.tema || 'Exemplo sem tema informado');
    const dados = [nomes[item.vestibular] || item.vestibular, item.ano].filter(Boolean);
    if (item.nota_total != null) dados.push('Nota: ' + item.nota_total);
    if (dados.length) linha('p', dados.join(' · '));
    if (item.feedback_geral) linha('p', item.feedback_geral);
    for (const candidato of [item.arquivo_url, item.drive_url]) {
      try {
        const url = new URL(candidato);
        if (!['http:', 'https:'].includes(url.protocol)) continue;
        const link = document.createElement('a');
        link.textContent = 'Abrir redação';
        link.href = url.href;
        link.target = '_blank';
        link.rel = 'noopener noreferrer';
        card.append(link);
        break;
      } catch (_) { /* Um exemplo pode ter comentário sem um arquivo público. */ }
    }
    return card;
  }
  async function carregar() {
    pedido?.abort();
    const atual = new AbortController();
    pedido = atual;
    lista.replaceChildren();
    lista.setAttribute('aria-busy','true');
    status.textContent = 'Buscando exemplos…';
    const url = new URL(oficina.dataset.acervo, location.href);
    if (filtro.value) url.searchParams.set('vestibular', filtro.value);
    if (ano) url.searchParams.set('ano', ano);
    try {
      const resposta = await fetch(url, {signal:atual.signal});
      if (!resposta.ok) throw Error();
      const dados = await resposta.json();
      if (pedido !== atual) return;
      if (!Array.isArray(dados)) throw Error();
      const itens = dados.filter(item => item && typeof item === 'object');
      status.textContent = itens.length ? itens.length + (itens.length === 1 ? ' redação encontrada.' : ' redações encontradas.') : 'Nenhuma redação pública para esse filtro. Tente outro vestibular ou leia o trecho comentado acima.';
      lista.replaceChildren(...itens.map(exemplo));
    } catch (erro) {
      if (pedido === atual && erro.name !== 'AbortError') status.textContent = 'Não foi possível abrir o acervo. Tente buscar de novo ou leia o trecho comentado acima.';
    } finally {
      if (pedido === atual) lista.removeAttribute('aria-busy');
    }
  }
  botao.addEventListener('click', carregar);
  filtro.addEventListener('change', carregar);
})();
