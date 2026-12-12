(() => {
  const $ = (s, root=document) => root.querySelector(s);
  const menu = $('.mp-menu');
  if (!menu) return;
  menu.addEventListener('keydown', e => {
    if (e.key === 'Escape') {
      menu.open = false;
      $('summary', menu).focus();
    }
  });
  document.addEventListener('click', e => {
    if (!menu.contains(e.target) || e.target.closest('a')) menu.open = false;
  });

  // A pesquisa completa continua sendo um GET nativo. As sugestões só recebem
  // o termo digitado, nunca os campos do formulário de simulação.
  async function catalogo(body, signal) {
    const response = await fetch('/api/catalogo', {method:'POST', body, signal,
      referrerPolicy:'no-referrer', credentials:'omit'});
    if (!response.ok) throw new Error('Catálogo indisponível');
    return (await response.json()).itens;
  }

  function descrever(node, curso) {
    node.textContent = curso.curso;
    const detalhes = document.createElement('small');
    detalhes.textContent = [curso.local, curso.campus, curso.turno].join(' · ');
    node.append(detalhes);
  }
  const campo = $('#curso-vagas');
  const opcoes = $('#sugestoes');
  if (campo && opcoes) {
    const aviso = $('.lp-busca-aviso');
    let timer, busca, posicao = -1;
    campo.setAttribute('role', 'combobox');
    campo.setAttribute('aria-autocomplete','list');
    campo.setAttribute('aria-controls',opcoes.id);
    function fechar() {
      aviso.textContent = '';
      clearTimeout(timer);
      busca?.abort();
      opcoes.hidden = true;
      campo.setAttribute('aria-expanded','false');
      campo.removeAttribute('aria-activedescendant');
      posicao = -1;
    }
    fechar();
    campo.addEventListener('input', () => {
      fechar();
      const q = campo.value.trim();
      if (q.length < 2) return;
      timer = setTimeout(async () => {
        busca = new AbortController();
        const {signal} = busca;
        try {
          aviso.textContent = 'Buscando cursos…';
          const itens = await catalogo(new URLSearchParams({q}), signal);
          if (signal.aborted || document.activeElement !== campo) return;
          aviso.textContent = itens.length ? '' : 'Nenhum resultado. Tente apenas o curso ou a cidade.';
          if (!itens.length) return;
          opcoes.replaceChildren();
          itens.forEach((curso, i) => {
            const item = document.createElement('div');
            item.id = 'sugestao-' + i;
            item.setAttribute('role','option');
            descrever(item, curso);
            item.addEventListener('click', () => {
              const dest = new URL(curso.url, location.origin);
              dest.search = new URLSearchParams({q, item_lista:curso.id});
              location.assign(dest);
            });
            opcoes.append(item);
          });
          opcoes.hidden = false;
          campo.setAttribute('aria-expanded','true');
        } catch {
          if (!signal.aborted) aviso.textContent = 'Sugestões indisponíveis. Use Buscar para abrir o catálogo.';
        }
      }, 220);
    });
    campo.addEventListener('keydown', e => {
      if (e.key === 'Escape') { e.preventDefault(); fechar(); return; }
      if (opcoes.hidden) return;
      if (e.key === 'Enter' && posicao >= 0) {
        e.preventDefault();
        opcoes.children[posicao].click();
      }
      if (['ArrowDown','ArrowUp'].includes(e.key)) {
        e.preventDefault();
        const n = opcoes.children.length;
        posicao = e.key === 'ArrowDown' ? (posicao+1)%n : (posicao<=0 ? n-1 : posicao-1);
        [...opcoes.children].forEach((el,i) => el.setAttribute('aria-selected',i===posicao));
        campo.setAttribute('aria-activedescendant',opcoes.children[posicao].id);
        opcoes.children[posicao].scrollIntoView({block:'nearest'});
      }
    });
    opcoes.addEventListener('mousedown', e => e.preventDefault());
    campo.addEventListener('blur', fechar);
    campo.form.addEventListener('submit', fechar);
    window.addEventListener('pageshow', fechar);
  }

  const chave = 'mp.favoritos.2026.v1';
  const dialog = $('.mp-lista'), lista = $('[data-lista]'), abrir = $('[data-salvos]');
  const botoes = document.querySelectorAll('[data-salvar]');
  const comparar = $('[data-comparar]'), retorno = $('.mp-retorno');
  if (!dialog?.showModal) return;
  let tempo, consulta;
  function avisar(texto) {
    clearTimeout(tempo);
    retorno.hidden = false;
    retorno.textContent = texto;
    tempo = setTimeout(() => retorno.hidden = true, 2900);
  }
  function ler() {
    try {
      const ids = JSON.parse(localStorage.getItem(chave) || '[]');
      return [...new Set(ids.filter(id => typeof id === 'string' && /^[0-9a-f]{16}$/.test(id)))].slice(0,24);
    } catch { return []; }
  }
  function atualizar() {
    const ids = ler();
    abrir.hidden = false;
    $('span',abrir).textContent = ids.length || '';
    for (const botao of botoes) {
      const salvo = ids.includes(botao.dataset.salvar);
      const titulo = salvo ? 'Remover dos salvos' : 'Salvar curso';
      botao.hidden = false;
      botao.setAttribute('aria-pressed',salvo);
      const secao = botao.closest('li,.ficha-capa');
      botao.setAttribute('aria-label',titulo + ' · ' + $('h3,h1',secao).textContent.trim() +
        ' · ' + $('.catalogo-local,.ficha-campus',secao).textContent.trim());
      botao.title = titulo;
      botao.replaceChildren($('svg',abrir).cloneNode(true));
      if (secao.matches('.ficha-capa')) botao.append(salvo ? 'Salvo' : 'Salvar curso');
    }
  }
  function alternar(id) {
    const ids = ler(), remover = ids.includes(id);
    if (!remover && ids.length >= 24) return avisar('Remova um curso para salvar outro. O limite é 24.');
    try {
      const novos = remover ? ids.filter(k => k!==id) : [...ids,id];
      if (novos.length) localStorage.setItem(chave,JSON.stringify(novos));
      else localStorage.removeItem(chave);
      atualizar();
      if (!dialog.open) avisar(remover ? 'Curso removido.' : 'Curso salvo neste navegador.');
      return true;
    } catch {
      const msg = 'O navegador bloqueou o armazenamento. Seus cursos não foram alterados.';
      if (dialog.open) lista.textContent = msg;
      else avisar(msg);
      return false;
    }
  }
  function selecionadas() {
    return [...lista.querySelectorAll('input:checked')].map(el => el.value);
  }
  lista.addEventListener('change', () => {
    const limite = selecionadas().length === 2;
    comparar.disabled = !limite;
    lista.querySelectorAll('input:not(:checked)').forEach(el => el.disabled = limite);
  });
  async function exibir() {
    consulta?.abort();
    consulta = new AbortController();
    const ids = ler(), {signal} = consulta;
    comparar.hidden = true;
    comparar.disabled = true;
    if (!ids.length) {
      const link = document.createElement('a');
      link.href = '/cursos-e-vagas';
      link.textContent = 'Explorar o catálogo';
      lista.replaceChildren('Marque o ícone de salvar em um curso para vê-lo aqui. ',link);
      return;
    }
    lista.textContent = 'Buscando cursos…';
    try {
      const cursos = await catalogo(new URLSearchParams(ids.map(id => ['id',id])),signal);
      if (signal.aborted) return;
      lista.replaceChildren();
      for (const id of ids) {
        const curso = cursos.find(v => v.id === id);
        const linha = document.createElement('article');
        const escolha = document.createElement('input');
        escolha.type = 'checkbox';
        escolha.value = id;
        const nome = document.createElement(curso ? 'a':'span');
        if (curso) {
          nome.href = curso.url;
          descrever(nome,curso);
        } else {
          escolha.hidden = true;
          nome.textContent = 'Oferta indisponível';
        }
        escolha.setAttribute('aria-label','Comparar ' + nome.textContent);
        const remover = document.createElement('button');
        remover.textContent = 'Remover';
        remover.setAttribute('aria-label','Remover ' + nome.textContent);
        remover.onclick = () => {
          if (alternar(id)) { $('form button',dialog).focus(); exibir(); }
        };
        linha.append(escolha,nome,remover);
        lista.append(linha);
      }
      comparar.hidden = cursos.length < 2;
    } catch {
      if (!signal.aborted) lista.textContent = 'Não foi possível consultar os cursos. Verifique a conexão e abra a lista de novo.';
    }
  }
  comparar.addEventListener('click', () => {
    const [primeira,segunda] = selecionadas();
    if (!primeira || !segunda) return;
    const form = document.createElement('form');
    form.method = 'post';
    form.action = '/ofertas/2026/' + primeira + '#resultado-comparacao';
    for (const [name,value] of Object.entries({acao_comparacao:'aplicar', comparar_id:segunda})) {
      const input = document.createElement('input');
      Object.assign(input,{type:'hidden',name,value});
      form.append(input);
    }
    document.body.append(form);
    form.submit();
  });
  abrir.onclick = () => { dialog.showModal(); exibir(); };
  dialog.addEventListener('close', () => consulta?.abort());
  for (const botao of botoes) botao.onclick = () => alternar(botao.dataset.salvar);
  window.addEventListener('storage', e => {
    if (!e.key || e.key === chave) { atualizar(); if (dialog.open) exibir(); }
  });
  window.addEventListener('pageshow', atualizar);
  atualizar();
})();

document.querySelectorAll('[data-roteiro]').forEach(roteiro => {
  const chave = 'mp.roteiro.v1.' + roteiro.dataset.roteiro;
  const itens = [...roteiro.querySelectorAll('input')];
  const status = roteiro.querySelector('small');
  function progresso(gravar) {
    try {
      const marcados = itens.filter(el => el.checked).map(el => el.value);
      if (gravar) {
        if (marcados.length) localStorage.setItem(chave,JSON.stringify(marcados));
        else localStorage.removeItem(chave);
      }
      status.textContent = marcados.length + ' de ' + itens.length + ' etapas · só neste navegador';
    } catch { status.textContent = 'Não foi possível salvar neste navegador.'; }
  }
  try {
    const valores = JSON.parse(localStorage.getItem(chave) || '[]');
    itens.forEach(el => el.checked = Array.isArray(valores) && valores.includes(el.value));
    progresso(false);
  } catch { status.textContent = 'O progresso local está indisponível.'; }
  roteiro.addEventListener('change', () => progresso(true));
});

// Mantém o formulário visível durante uma queda de rede. Nunca reenvia um POST.
(() => {
  const aviso = document.querySelector('.mp-alerta-rede');
  if (!aviso) return;
  let tempo;
  function atualizar() {
    clearTimeout(tempo);
    aviso.hidden = false;
    aviso.textContent = navigator.onLine
      ? 'Conexão restabelecida. Você já pode tentar novamente.'
      : 'Sem conexão. Deixe a página aberta e tente de novo quando a internet voltar.';
    if (navigator.onLine) tempo = setTimeout(() => aviso.hidden = true, 4600);
  }
  window.addEventListener('offline', atualizar);
  window.addEventListener('online', atualizar);
  if (!navigator.onLine) atualizar();
  document.addEventListener('submit', e => {
    if (navigator.onLine || e.target.method === 'dialog') return;
    e.preventDefault();
    atualizar();
  });
})();

(() => {
  const progresso = document.querySelector('.cal-progresso');
  if (!progresso) return;
  const chave = 'mp.agenda.2026.v1';
  const etapas = [...document.querySelectorAll('[data-evento]')];
  function contar(gravar) {
    const feitas = etapas.filter(el => el.checked).map(el => el.dataset.evento);
    let onde = 'neste navegador';
    if (gravar) {
      try {
        if (feitas.length) localStorage.setItem(chave, JSON.stringify(feitas));
        else localStorage.removeItem(chave);
      } catch { onde = 'só nesta página, sem salvar'; }
    }
    progresso.textContent = feitas.length + ' de ' + etapas.length + ' etapas conferidas (' + onde + '). Marcar uma etapa não confirma matrícula ou inscrição.';
  }
  function ler() {
    let salvas = [];
    try { salvas = JSON.parse(localStorage.getItem(chave) || '[]'); } catch {}
    etapas.forEach(el => el.checked = Array.isArray(salvas) && salvas.includes(el.dataset.evento));
    contar(false);
  }
  etapas.forEach(el => {
    el.closest('label').hidden = false;
    el.addEventListener('change', () => contar(true));
  });
  progresso.hidden = false;
  ler();
  window.addEventListener('pageshow', ler);
  window.addEventListener('storage', e => { if (e.key === chave) ler(); });
})();

(() => {
  const abrir = document.querySelector('.mp-local-abrir');
  const painel = document.querySelector('.mp-local');
  if (!abrir || !painel?.showModal) return;
  const fixas = ['meu-provao.cenario.v1','mp.favoritos.2026.v1','mp.agenda.2026.v1','mp.revisao.v1'];
  const aviso = painel.querySelector('[role=status]');
  const baixar = painel.querySelector('[data-baixar-local]');
  function chaves() {
    return Object.keys(localStorage).filter(k => fixas.includes(k) || k.startsWith('mp.roteiro.v1.'));
  }
  function erro() { aviso.textContent = 'O navegador bloqueou o acesso aos dados locais.'; }
  abrir.hidden = false;
  abrir.onclick = () => {
    painel.querySelector('details').open = false;
    aviso.textContent = '';
    painel.showModal();
    try {
      const temDados = chaves().length > 0;
      baixar.disabled = !temDados;
      painel.querySelector('details').hidden = !temDados;
      if (!temDados) aviso.textContent = 'Não há dados salvos aqui.';
    } catch { erro(); }
  };
  baixar.onclick = () => {
    try {
      const dados = {};
      for (const k of chaves()) {
        const valor = localStorage.getItem(k);
        try { dados[k] = JSON.parse(valor); } catch { dados[k] = valor; }
      }
      const link = document.createElement('a');
      link.download = 'meu-provao.json';
      link.href = URL.createObjectURL(new Blob([JSON.stringify(dados,null,2)], {type:'application/json'}));
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 10000);
    } catch { erro(); }
  };
  painel.querySelector('[data-apagar-local]').onclick = () => {
    try {
      chaves().forEach(k => localStorage.removeItem(k));
      sessionStorage.removeItem('meu-provao.monitoria.origem');
      location.replace('/');
    } catch { erro(); }
  };
})();

(() => {
  const chave = 'mp.revisao.v1';
  const painel = document.querySelector('.mp-guardar');
  const retomar = document.querySelector('.mp-retomar-treino');
  if (painel) {
    const form = document.querySelector('.mp-exercicios') || document.querySelector('#praticar > .mp-seguir');
    painel.hidden = false;
    painel.querySelector('button').onclick = () => {
      const aviso = painel.querySelector('[role=status]');
      try {
        const dados = new FormData(form);
        localStorage.setItem(chave, JSON.stringify({bloco:dados.get('revisao'), temas:dados.getAll('tema')}));
        aviso.textContent = 'Bloco salvo. Abra Estudar para retomá-lo. Suas respostas não foram guardadas.';
      } catch { aviso.textContent = 'Não foi possível guardar o bloco neste navegador.'; }
    };
  }
  if (!retomar) return;
  const materias = {matematica:'Matemática', portugues:'Português', fisica:'Física', geografia:'Geografia'};
  function atualizar() {
    retomar.hidden = true;
    retomar.querySelectorAll('input').forEach(el => el.remove());
    try {
      const {bloco,temas} = JSON.parse(localStorage.getItem(chave) || '{}');
      if (!['1','2'].includes(bloco) || !Array.isArray(temas) || !temas.length ||
          temas.length > 4 || new Set(temas).size !== temas.length ||
          !temas.every(t => typeof t === 'string' && Object.hasOwn(materias, t))) return;
      for (const valor of [bloco,...temas]) {
        const input = document.createElement('input');
        input.type = 'hidden';
        input.name = valor === bloco ? 'revisao' : 'tema';
        input.value = valor;
        retomar.append(input);
      }
      retomar.querySelector('span').textContent = 'Bloco ' + bloco + ' · ' + temas.map(t => materias[t]).join(' · ');
      retomar.hidden = false;
    } catch { /* O treino sem armazenamento permanece disponível. */ }
  }
  atualizar();
  window.addEventListener('pageshow', atualizar);
  window.addEventListener('storage', atualizar);
})();
