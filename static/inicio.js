// Atalhos e comparação permanecem no documento. O filtro não faz requisições.
(() => {
  const todas = document.querySelector('.lp-todas');
  const area = todas.querySelector('.lp-filtrar');
  const busca = area.querySelector('input');
  const limpar = area.querySelector('button');
  const status = area.querySelector('[role=status]');
  const normalizar = valor => valor.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
  const grupos = Array.from(todas.querySelectorAll('nav > div'));
  const opcoes = [...todas.querySelectorAll('[data-termos]')].map(link => ({
    link, termos: normalizar(link.textContent + ' ' + link.dataset.termos)
  }));
  const categorias = todas.querySelector('.lp-categorias');
  const compacto = matchMedia('(max-width: 47.99rem)');
  let ativa = 0;
  [...categorias.children].forEach((botao, i) => {
    botao.onclick = () => {
      ativa = i;
      filtrar();
    };
  });
  compacto.addEventListener('change', filtrar);
  function filtrar() {
    const consulta = normalizar(busca.value.trim());
    const termos = consulta.split(/\s+/);
    let n = 0;
    for (const opcao of opcoes) {
      opcao.link.hidden = !termos.every(t => opcao.termos.includes(t));
      if (!opcao.link.hidden) n++;
    }
    categorias.hidden = !!consulta || !compacto.matches;
    grupos.forEach((g,i) => {
      categorias.children[i].setAttribute('aria-pressed', i === ativa);
      g.hidden = (!categorias.hidden && i !== ativa) || !g.querySelector('a:not([hidden])');
    });
    limpar.hidden = !consulta;
    status.classList.toggle('mp-sr', n !== 0);
    status.textContent = !consulta ? '' : !n ? 'Nenhum atalho encontrado. Tente uma palavra como “provas”.' :
      n === 1 ? 'Um atalho encontrado.' : n + ' atalhos encontrados.';
  }
  area.hidden = false;
  busca.addEventListener('input', filtrar);
  limpar.onclick = () => { busca.value = ''; filtrar(); busca.focus(); };
  todas.addEventListener('keydown', e => {
    if (e.key === 'Escape') {
      e.preventDefault();
      if (busca.value) limpar.click();
      else {
        todas.open = false;
        todas.querySelector('summary').focus();
      }
    }
    if (e.key === 'Enter' && e.target === busca) {
      e.preventDefault();
      todas.querySelector('nav > div:not([hidden]) a:not([hidden])')?.click();
    }
  });
  function abrirMapa() {
    if (location.hash === '#mapa') {
      todas.open = true;
      todas.querySelector('summary').scrollIntoView({block:'start'});
    }
  }
  window.addEventListener('hashchange', abrirMapa);
  window.addEventListener('pageshow', () => { filtrar(); abrirMapa(); });
  todas.addEventListener('toggle', () => {
    if (todas.open && todas.getBoundingClientRect().top > innerHeight * 0.3) {
      todas.querySelector('summary').scrollIntoView({block:'start'});
    }
    if (!todas.open && location.hash === '#mapa') history.replaceState(null, '', location.pathname + location.search);
  });
})();

// Referência exclusivamente para o boletim da edição indicada, nunca uma previsão.
(() => {
  const campo = document.getElementById('nota-local');
  if (!campo) return;
  const area = campo.closest('.lp-minha-faixa');
  const aviso = area.querySelector('[role=status]');
  const faixas = [...document.querySelectorAll('#notas-aprovados [data-min]')];
  function destacar() {
    const texto = campo.value.trim();
    const nota = Number(texto.replace(',', '.'));
    const invalido = !!texto && (!/^\d{1,3}([.,]\d{1,13})?$/.test(texto) || nota > 100);
    campo.setAttribute('aria-invalid', String(invalido));
    aviso.textContent = invalido ? 'Use uma nota de 0 a 100. Por exemplo, 72,5.' : '';
    for (const faixa of faixas) {
      const ativa = !!texto && !invalido && nota >= Number(faixa.dataset.min) &&
        (nota < Number(faixa.dataset.max) || (nota === 100 && faixa === faixas.at(-1)));
      faixa.classList.toggle('lp-destaque', ativa);
      if (ativa) {
        const total = faixa.querySelector('strong').textContent;
        aviso.textContent = 'Sua faixa vai de ' + faixa.querySelector('span').textContent + ' pontos e reúne ' + total + ' relatos.';
      }
    }
  }
  area.hidden = false;
  campo.addEventListener('input', destacar);
  window.addEventListener('pagehide', () => { campo.value = ''; destacar(); });
})();

(() => {
  const roteiro = document.querySelector('[data-voltar-roteiro]');
  const agenda = document.querySelector('[data-voltar-agenda]');
  const botao = document.querySelector('[data-ver-salvos]');
  const abrir = document.querySelector('[data-salvos]');
  botao.onclick = () => {
    abrir.click();
    const dlg = document.querySelector('.mp-lista');
    if (dlg.open) dlg.addEventListener('close', () => { if (!botao.hidden) botao.focus(); }, {once:true});
  };
  function atualizar() {
    const total = Number(abrir.querySelector('span').textContent);
    botao.hidden = !total;
    botao.textContent = total === 1 ? 'Ver meu curso salvo' : 'Ver meus ' + total + ' cursos salvos';
    try {
      const etapas = JSON.parse(localStorage.getItem('mp.agenda.2026.v1') || '[]');
      agenda.hidden = !Array.isArray(etapas) || !etapas.length;
    } catch { agenda.hidden = true; }
    if (!roteiro) return;
    roteiro.hidden = true;
    try {
      const meses = roteiro.dataset.voltarRoteiro.split(' ').filter(Boolean);
      for (const mes of meses.sort().reverse()) {
        const feitos = JSON.parse(localStorage.getItem('mp.roteiro.v1.' + mes));
        if (!Array.isArray(feitos) || !feitos.length || !feitos.every(v => ['1','2','3'].includes(v))) continue;
        const destino = new URL(roteiro.href);
        destino.searchParams.set('mes', mes);
        roteiro.textContent = 'Retomar checklist de ' + mes.slice(-2) + '/' + mes.slice(0,4);
        roteiro.href = destino.href;
        roteiro.hidden = false;
        break;
      }
    } catch { roteiro.hidden = true; }
  }
  new MutationObserver(atualizar).observe(abrir.querySelector('span'), {childList:true});
  window.addEventListener('pageshow', atualizar);
  window.addEventListener('storage', atualizar);
  atualizar();
})();
