/* Leitura local dos arquivos. Não usa a rede ou armazenamento do navegador. */
(() => {
  'use strict';
  const paginas = {
    capa:'Início', provao:'Provão Paulista', agenda:'Calendário', calculadora:'Nota do Provão', enem:'Enem e Sisu',
    cursos:'Cursos e vagas', comparacao:'Comparações', ficha:'Fichas de curso', vestibulares:'Vestibulares',
    corte:'Nota de corte', monitoria:'Monitoria', noticias:'Novidades', sobre:'Sobre', provas:'Provas anteriores',
    estudo:'Estudar', material:'Materiais', analises:'Desempenho', acertos:'Análise de acertos', plano:'Plano de estudos'
  };
  const origens = {
    google:'Google', bing:'Bing', outro_buscador:'Outros buscadores', ia:'Assistentes de IA', instagram:'Instagram',
    whatsapp:'WhatsApp', linktree:'Linktree', tiktok:'TikTok', youtube:'YouTube', antigo:'Sites antigos',
    outros:'Outras referências', sem_origem:'Origem desconhecida', interno:'Navegação interna'
  };
  const acoes = {
    vista:'Página vista', iniciou:'Início de simulação', resultado:'Resultado da simulação',
    busca_ok:'Busca com resultado', busca_vazia:'Busca sem resultado', clicou_grupo:'Grupo',
    clicou_calculadora:'Calculadora', clicou_cursos:'Cursos', clicou_ficha:'Ficha de curso',
    clicou_agenda:'Calendário', clicou_estudo:'Estudo', clicou_monitoria:'Monitoria',
    clicou_vunesp:'Vunesp', clicou_provao:'Guia do Provão'
  };
  const limpar = s => s.trim().normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/\s+/g,' ');
  const falha = msg => { throw new Error(msg); };
  function validar(linhas) {
    return linhas.map(r => {
      const [dia, versao, pagina, origem, tela, acao, n] = r;
      if (r.length !== 7 || !/^\d{4}-\d{2}-\d{2}$/.test(dia) || !Number.isFinite(Date.parse(dia)) ||
          !/^(?:[0-9a-f]{12}|local)$/.test(versao) || !Object.hasOwn(paginas,pagina) ||
          !Object.hasOwn(origens,origem) || !Object.hasOwn(acoes,acao) || !['pequena','grande'].includes(tela) ||
          !Number.isSafeInteger(n) || n < 1) falha('Há uma linha de contagem inválida.');
      return {dia,versao,pagina,origem,tela,acao,n};
    });
  }

  function uso(texto) {
    const linhas = [];
    const padrao = /\bmp_uso_v1 (\d{4}-\d\d-\d\d) ([a-z0-9]+) ([a-z_]+) ([a-z_]+) (pequena|grande) ([a-z_]+)\b/g;
    for (const m of texto.matchAll(padrao)) linhas.push([...m.slice(1), 1]);
    if (!linhas.length && texto.trim().startsWith('dia,versao,pagina,origem,tela,acao,total')) {
      for (const l of texto.trim().split(/\r?\n/).slice(1)) {
        const r = l.split(',');
        linhas.push([...r.slice(0,-1), Number(r.at(-1))]);
      }
    }
    if (!linhas.length) falha('Não encontrei contagens mp_uso_v1 nem um CSV de uso do painel.');
    return validar(linhas);
  }
  function agrupar(linhas, campo) {
    const grupos = new Map();
    for (const r of linhas) {
      const k = r[campo];
      if (!grupos.has(k)) grupos.set(k, []);
      grupos.get(k).push(r);
    }
    return [...grupos];
  }
  function csvUso(linhas) {
    const mapa = new Map();
    for (const r of linhas) {
      const chave = [r.dia,r.versao,r.pagina,r.origem,r.tela,r.acao].join(',');
      mapa.set(chave,(mapa.get(chave)||0)+r.n);
    }
    return ['dia,versao,pagina,origem,tela,acao,total', ...[...mapa].sort().map(r => r.join(','))].join('\n');
  }

  // Aspas duplicadas, vírgulas decimais, BOM e CSV em português ou inglês.
  function csv(texto) {
    const linhas = [];
    const cab = texto.split(/\r?\n/,1)[0];
    const sep = cab.includes(';') ? ';' : cab.includes('\t') ? '\t' : ',';
    let cel = '', linha = [], aspas = false;
    for (let i=0; i<=texto.length; i++) {
      const c = texto[i] ?? '\n';
      if (c === '"') {
        if (aspas && texto[i+1] === '"') { cel += '"'; i++; }
        else aspas = !aspas;
      } else if (!aspas && (c === sep || c === '\n')) {
        linha.push(cel.trim());
        cel = '';
        if (c === '\n') {
          if (linha.some(Boolean)) linhas.push(linha);
          linha = [];
        }
      } else cel += c;
    }
    if (aspas || linhas.length < 2) falha('Confira o formato do CSV do Search Console.');
    return linhas;
  }
  function contar(s) {
    if (!/^(?:\d+|\d{1,3}(?:[.,\s]\d{3})+)$/.test(s)) falha('Esperava números inteiros para cliques e impressões.');
    const n = Number(s.replace(/\D/g,''));
    if (!Number.isSafeInteger(n)) falha('Contagem fora da faixa.');
    return n;
  }
  function tema(termo) {
    const t = limpar(termo);
    if (/^meu ?provao$/.test(t)) return 'Meu Provão · termo exato';
    if (/^provao paulista$/.test(t)) return 'Provão Paulista · termo exato';
    if (/\bmeu ?provao\b/.test(t)) return 'Outras buscas com a marca';
    if (/resultado|boletim|lista|chamada|matricula|classificacao|vunesp/.test(t)) return 'Resultado e chamadas';
    if (/nota|corte|acerto|calcul|simul/.test(t)) return 'Notas e calculadoras';
    if (/vaga|concorr|curso|usp|unesp|unicamp|fatec|medicina/.test(t)) return 'Cursos e concorrência';
    if (/gabarito|provas? anteriores|redacao|questoes|estud|monitoria/.test(t)) return 'Provas e estudo';
    if (/provao/.test(t)) return 'Outras buscas pelo Provão';
    if (/enem|sisu|fuvest|vestibular/.test(t)) return 'Outros vestibulares';
    return 'Outras buscas';
  }
  function grupoPagina(s) {
    let u;
    try { u = new URL(s); } catch { falha('O arquivo de páginas deve conter URLs completas.'); }
    if (u.origin === 'https://meuprovao.onrender.com' || u.origin === 'https://provao.onrender.com' || u.origin === 'https://development-meu-provao.onrender.com') return 'Domínio antigo';
    if (u.origin !== 'https://mp-dois.onrender.com') falha('Use uma exportação de uma propriedade do Meu Provão.');
    const p = u.pathname;
    if (p.startsWith('/ofertas/')) return paginas.ficha;
    if (p.startsWith('/cursos-e-vagas/')) return paginas.comparacao;
    if (p.startsWith('/estudar/')) return paginas.material;
    const destinos = new Map([['/','capa'],['/calculadora','calculadora'],['/calculadora/enem-sisu','enem'],
      ['/cursos-e-vagas','cursos'],['/agenda','agenda'],['/provao-paulista','provao'],['/monitoria','monitoria'],
      ['/guia-vestibulares','vestibulares'],['/estudar','estudo'],['/provas-anteriores','provas'],['/sobre','sobre'],
      ['/novidades','noticias'],['/analises','analises'],['/nota-de-corte-provao-paulista','corte']]);
    return paginas[destinos.get(p)] || 'Outras páginas';
  }
  function gsc(texto) {
    const [cab,...linhas] = csv(texto.trim());
    const nomes = cab.map(limpar);
    const tipo = /^(?:top )?(?:queries|query|consultas?|principais consultas|consultas principais|pesquisas principais)$/.test(nomes[0]) ? 'consultas'
      : /^(?:pages?|top pages|url|paginas?|principais paginas|paginas principais)$/.test(nomes[0]) ? 'paginas' : null;
    const c = nomes.findIndex(x => /^(cliques|clicks)$/.test(x));
    const i = nomes.findIndex(x => /^(impressoes|impressions)$/.test(x));
    const p = nomes.findIndex(x => /^(posicao( media)?|(average )?position)$/.test(x));
    if (!tipo || c < 0 || i < 0 || p < 0) falha('Exporte Consultas ou Páginas com cliques, impressões e posição em um único período.');
    const vistos = new Set();
    const dados = linhas.map(r => {
      if (!r[0] || vistos.has(r[0]) || r.length !== nomes.length) falha('Há linhas incompletas ou repetidas neste CSV.');
      vistos.add(r[0]);
      const cliques = contar(r[c]), imp = contar(r[i]), pos = Number(r[p].replace(',','.'));
      if (cliques > imp || !Number.isFinite(pos) || pos < 1) falha('Confira cliques, impressões e posição no CSV.');
      const grupo = tipo === 'consultas' ? tema(r[0]) : grupoPagina(r[0]);
      return {grupo, nome:tipo === 'consultas' ? r[0] : grupo, cliques, imp, pos};
    });
    return {tipo,dados};
  }
  function totais(lista) {
    let imp = 0, cliques = 0, peso = 0;
    for (const linha of lista) {
      imp += linha.imp;
      cliques += linha.cliques;
      peso += linha.imp * linha.pos;
    }
    return {imp,cliques,pos:imp ? peso/imp : null};
  }
  function resumo(arquivo) {
    return agrupar(arquivo.dados,'grupo').map(([nome,lista]) => ({nome,...totais(lista)})).sort((a,b) => b.imp-a.imp);
  }
  const api = {paginas,origens,acoes,validar,uso,agrupar,csvUso,gsc,totais,resumo};
  if (typeof module !== 'undefined') module.exports = api;
  else window.DadosAlcance = api;
})();
