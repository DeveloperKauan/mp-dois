(() => {
  'use strict';
  const d = window.DadosAlcance, el = id => document.getElementById(id);
  const numero = v => v.toLocaleString('pt-BR');
  const pct = (a,b) => b ? (a/b).toLocaleString('pt-BR',{style:'percent', maximumFractionDigits:1}) : '—';
  const pos = n => n == null ? '—' : n.toLocaleString('pt-BR',{maximumFractionDigits:1});
  const texto = (tag, valor) => {
    const no = document.createElement(tag);
    no.textContent = valor;
    return no;
  };
  const soma = (linhas, acao) => linhas.reduce((n,l) => n + (!acao || acao === l.acao ? l.n : 0),0);
  const entradas = ls => ls.filter(l => l.origem !== 'interno' && l.acao === 'vista');
  let dados = [], exemplo = false;
  function tabela(id, nomes, linhas) {
    const tabela = document.createElement('table');
    const cab = tabela.createTHead().insertRow();
    nomes.forEach(nome => cab.append(texto('th',nome)));
    const corpo = tabela.createTBody();
    for (const itens of linhas) {
      const tr = corpo.insertRow();
      itens.forEach(item => { tr.insertCell().textContent = item; });
    }
    const lista = document.createElement('div');
    lista.className = 'rolar';
    lista.tabIndex = 0;
    lista.append(tabela);
    el(id).replaceChildren(linhas.length ? lista : texto('p','Sem dados neste recorte.'));
  }
  function numeros(id, itens) {
    el(id).replaceChildren(...itens.map(([nome,n]) => {
      const div = texto('div', nome);
      div.append(texto('strong',n));
      return div;
    }));
  }
  function barras(id, ls, campo, rotulos) {
    const totais = d.agrupar(ls,campo).map(([s,linhas]) => [rotulos[s], soma(linhas)]).sort((a,b) => b[1]-a[1]);
    const bloco = el(id);
    bloco.replaceChildren();
    if (!totais.length) bloco.append(texto('p','Sem entradas neste recorte.'));
    for (const [nome,n] of totais.slice(0,8)) {
      const faixa = texto('div',nome);
      faixa.className = 'barra';
      faixa.append(texto('b',numero(n)));
      const barra = document.createElement('progress');
      barra.max = totais[0][1];
      barra.value = n;
      barra.setAttribute('aria-label',nome);
      bloco.append(faixa,barra);
    }
  }

  function filtrados() {
    const [a,b,t,o] = ['desde','ate','tela','origem'].map(id => el(id).value);
    return dados.filter(l => (!a || l.dia >= a) && (!b || l.dia <= b) && (!t || l.tela === t) && (!o || l.origem === o));
  }
  function pintar() {
    const ls = filtrados();
    const conta = a => soma(ls,a);
    const sem = conta('busca_vazia'), buscas = sem + conta('busca_ok');
    const vistas = conta('vista'), externos = entradas(ls);
    numeros('numeros', [['Entradas',numero(soma(externos))],['Páginas vistas',numero(vistas)],
      ['Simulações concluídas',numero(conta('resultado'))],['Cliques no grupo',numero(conta('clicou_grupo'))]]);
    el('exportar').disabled = exemplo || !ls.length;
    barras('canais',externos,'origem',d.origens);
    barras('entradas',externos,'pagina',d.paginas);
    const funil = ['calculadora','enem'].map(pagina => {
      const grupo = ls.filter(l => l.pagina === pagina);
      const v = soma(grupo,'vista'), ini = soma(grupo,'iniciou'), fim = soma(grupo,'resultado');
      return [d.paginas[pagina],numero(v),numero(ini),numero(fim),fim<=ini ? pct(fim,ini) : 'Rever período'];
    });
    tabela('funil',['Ferramenta','Vistas','Inícios','Resultados','Conclusão'],funil);
    let pista = buscas ? numero(sem) + ' de ' + numero(buscas) + ' buscas ficaram sem resultado (' + pct(sem,buscas) + ').' : 'Nenhuma busca registrada neste recorte.';
    if (sem) pista += ' Confira as sugestões de nomes de curso, siglas e cidades.';
    if (conta('iniciou') > conta('resultado')) pista += ' Compare a conclusão das calculadoras por tamanho de tela.';
    el('pistas').textContent = ls.length ? pista : 'Sem dados para estes filtros.';
    const cliques = Object.keys(d.acoes).filter(k => k.startsWith('clicou_'));
    const paginas = d.agrupar(ls,'pagina').map(([k,linhas]) => {
      const top = cliques.map(acao => [acao,soma(linhas,acao)]).sort((a,b) => b[1]-a[1])[0];
      return [d.paginas[k],soma(linhas,'vista'),soma(entradas(linhas)),top[1] ? d.acoes[top[0]] + ' (' + numero(top[1]) + ')' : '—',
        soma(linhas,'clicou_monitoria'),soma(linhas,'clicou_grupo'),soma(linhas,'clicou_vunesp')];
    }).sort((a,b)=>b[1]-a[1]);
    tabela('paginas',['Página','Vistas','Entradas','Clique mais comum','Monitoria','Grupo','Vunesp'],paginas);
    for (const [id,chave,nome] of [['dias','dia','Dia'],['versoes','versao','Versão']]) {
      const grupos = d.agrupar(ls,chave).sort(([a],[b]) => b.localeCompare(a));
      tabela(id,[nome,'Entradas','Vistas','Inícios','Resultados','Cliques no grupo'],grupos.map(([k,l]) =>
        [k,soma(entradas(l)),soma(l,'vista'),soma(l,'iniciou'),soma(l,'resultado'),soma(l,'clicou_grupo')]));
    }
  }
  function receber(linhas, fonte) {
    dados = linhas;
    el('relatorio').hidden = !linhas.length;
    if (!linhas.length) {
      el('estado').textContent = 'Ainda não há contagens nesta instância. Você também pode consultar os registros do Render.';
      return;
    }
    const dias = Array.from(new Set(linhas.map(l => l.dia))).sort();
    el('desde').value = dias[0];
    el('ate').value = dias.at(-1);
    el('tela').value = '';
    el('origem').replaceChildren(new Option('Todas',''));
    for (const k of new Set(linhas.map(l=>l.origem))) el('origem').add(new Option(d.origens[k],k));
    el('estado').textContent = fonte + ' · ' + dias.length + (dias.length===1 ? ' dia com registros' : ' dias com registros');
    pintar();
  }

  function busca(agora, antes) {
    if (antes && agora.tipo !== antes.tipo) throw new Error('Selecione a mesma aba nos dois períodos.');
    const total = d.totais(agora.dados);
    const grupos = d.resumo(agora);
    const antigos = new Map(antes ? d.resumo(antes).map(r => [r.nome,r]) : []);
    const consultas = agora.tipo === 'consultas';
    numeros('totais-google', [['Impressões',numero(total.imp)],['Cliques',numero(total.cliques)],['CTR',pct(total.cliques,total.imp)],['Posição média',pos(total.pos)]]);
    el('dimensao').textContent = consultas ? 'Por intenção de busca' : 'Por tipo de página';
    const colunas = ['Grupo','Impressões','Cliques','CTR','Posição'];
    const medidas = g => [g.nome,numero(g.imp),numero(g.cliques),pct(g.cliques,g.imp),pos(g.pos)];
    const linhas = grupos.map(g => {
      const linha = medidas(g);
      if (antes) {
        const a = antigos.get(g.nome);
        const dif = (v,w) => (v>w ? '+' : '') + numero(v-w);
        linha.push(a ? dif(g.imp,a.imp) : '—',a ? dif(g.cliques,a.cliques) : '—');
        antigos.delete(g.nome);
      }
      return linha;
    });
    if (antes) for (const k of antigos.keys()) linhas.push([k,'—','—','—','—','—','—']);
    tabela('grupos',antes ? [...colunas,'Δ impressões','Δ cliques'] : colunas,linhas);
    const revisar = grupos.find(g => g.imp && g.cliques * total.imp < total.cliques * g.imp) || grupos[0];
    const dica = revisar.pos > 10 ? 'Confira se a página certa foi indexada e se responde à dúvida logo no início.'
      : 'Compare o título e a descrição com a dúvida pesquisada antes de testar uma mudança.';
    el('prioridade').textContent = 'Vale investigar “' + revisar.nome + '”, com ' + numero(revisar.imp)
      + ' impressões e ' + numero(revisar.cliques) + ' cliques. ' + dica;
    el('detalhe-consultas').hidden = !consultas;
    const top = [...agora.dados].sort((a,b)=>b.imp-a.imp).slice(0,15);
    tabela('consultas',['Consulta',...colunas.slice(1)], consultas ? top.map(medidas) : []);
    el('estado-google').textContent = 'Soma das linhas exportadas' + (antes ? ' · Δ indica a mudança em relação ao período anterior. Ausências aparecem como traço.' : '.');
    el('google').hidden = false;
  }

  async function arquivo(f) {
    if (!f || f.size > 12*1024*1024) throw new Error('Escolha um arquivo de texto ou CSV de até 12 MB.');
    return f.text();
  }
  function limparExemplo() {
    if (!exemplo) return;
    exemplo = false;
    dados = [];
    el('amostra').hidden = el('relatorio').hidden = el('google').hidden = true;
    el('estado').textContent = 'Nenhuma contagem carregada.';
    el('estado-google').textContent = 'Nenhum CSV carregado.';
  }
  for (const id of ['desde','ate','origem','tela']) el(id).onchange = pintar;
  async function carregar(ler, fonte) {
    limparExemplo();
    el('relatorio').hidden = true;
    el('estado').textContent = 'Lendo contagens…';
    try { receber(await ler(),fonte); }
    catch (e) { el('estado').textContent = e.message; }
  }
  el('abrir')?.addEventListener('click', () => carregar(async () => {
    const chave = el('chave').value.trim();
    el('chave').value = '';
    if (chave.length < 32) throw new Error('Confira a chave privada no Render.');
    const r = await fetch('/api/alcance',{headers:{Authorization:'Bearer '+chave}, credentials:'omit',
      cache:'no-store', redirect:'error', referrerPolicy:'no-referrer', mode:'same-origin'});
    if (!r.ok) throw new Error(r.status === 403 ? 'Chave não reconhecida.' : 'Contagens indisponíveis. Use a importação dos registros do Render.');
    return d.validar(await r.json());
  },'Banco desta instância'));
  el('ler').onclick = () => carregar(() => {
    const linhas = d.uso(el('logs').value);
    el('logs').value = '';
    return linhas;
  },'Registros importados');
  el('arquivo').onchange = e => carregar(async () => d.uso(await arquivo(e.target.files[0])),'Arquivo importado');
  el('exportar').onclick = () => {
    if (exemplo) return;
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([d.csvUso(filtrados())],{type:'text/csv;charset=utf-8'}));
    a.download = 'meu-provao-' + el('desde').value + '-' + el('ate').value + '.csv';
    a.click();
    setTimeout(()=>URL.revokeObjectURL(a.href),1000);
  };
  el('comparar').onclick = async () => {
    limparExemplo();
    el('google').hidden = true;
    try {
      const antes = el('anterior').files[0];
      busca(d.gsc(await arquivo(el('atual').files[0])),antes ? d.gsc(await arquivo(antes)) : null);
    } catch (e) { el('estado-google').textContent = e.message; }
  };
  el('exemplo').onclick = () => {
    exemplo = true;
    el('amostra').hidden = false;
    const linhas = [
      ['capa','google','pequena','vista',42], ['capa','interno','grande','vista',12],
      ['capa','google','pequena','clicou_monitoria',9], ['capa','google','pequena','clicou_grupo',4],
      ['provao','linktree','pequena','vista',19], ['provao','linktree','pequena','clicou_vunesp',6],
      ['calculadora','interno','pequena','vista',31], ['calculadora','interno','pequena','iniciou',22],
      ['calculadora','interno','pequena','resultado',13], ['cursos','instagram','grande','vista',23],
      ['cursos','instagram','grande','busca_ok',15], ['cursos','instagram','grande','busca_vazia',3],
      ['enem','google','grande','vista',18], ['enem','google','grande','iniciou',12], ['enem','google','grande','resultado',9]
    ];
    receber(d.validar(linhas.map(l => ['2026-12-01','local',...l])),'Contagens fictícias');
    busca(d.gsc('Consultas,Cliques,Impressões,Posição\nmeu provao,20,100,2\nprovão paulista,8,630,13\ncalculadora do provão,15,175,6'));
  };
  el('limpar').onclick = () => location.replace('/alcance');
  addEventListener('pagehide', () => {
    document.querySelectorAll('input,textarea').forEach(c => { c.value=''; });
    el('relatorio').hidden = el('google').hidden = true;
  });
  addEventListener('pageshow', e => { if (e.persisted) location.reload(); });
})();
