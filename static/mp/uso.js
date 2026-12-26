/* Somente categorias. Nenhum cookie, ID, URL, curso, nota ou texto de campo no envio. */
(() => {
  'use strict';
  const pagina = document.currentScript.dataset.pagina;
  const opcao = document.querySelector('[data-opcao-uso]');
  const chave = 'mp.semContagem';
  if (navigator.globalPrivacyControl === true || navigator.doNotTrack === '1' || window.doNotTrack === '1') return;
  let pausado = false;
  try { pausado ||= localStorage.getItem(chave) === '1'; } catch { /* não precisa de armazenamento */ }
  if (opcao) {
    const rotulo = () => { opcao.textContent = pausado ? 'Permitir contagens' : 'Desativar contagens neste navegador'; };
    opcao.hidden = false;
    rotulo();
    opcao.onclick = () => {
      pausado = !pausado;
      if (pausado) window.MP?.revogarGoogle?.();
      try {
        if (pausado) localStorage.setItem(chave, '1');
        else localStorage.removeItem(chave);
        rotulo();
        if (!pausado) location.reload();
      } catch { opcao.textContent = 'Preferência válida só nesta página'; }
    };
  }
  if (pausado || !pagina || !window.MP) return;

  function canal() {
    let host = '';
    try { host = new URL(document.referrer).hostname; } catch { /* sem origem informada */ }
    if (host === location.hostname) return 'interno';
    const campanha = new URLSearchParams(location.search).get('utm_source');
    if (['instagram', 'tiktok', 'linktree', 'whatsapp', 'youtube'].includes(campanha)) return campanha;
    if (!host) return 'sem_origem';
    const de = dominio => host === dominio || host.endsWith('.' + dominio);
    if (['chatgpt.com','chat.openai.com','perplexity.ai','claude.ai','copilot.microsoft.com','gemini.google.com'].includes(host.replace(/^www\./, ''))) return 'ia';
    if (de('google.com') || de('google.com.br')) return 'google';
    if (de('bing.com')) return 'bing';
    if (de('duckduckgo.com') || de('search.yahoo.com') || de('ecosia.org')) return 'outro_buscador';
    if (de('instagram.com')) return 'instagram';
    if (de('tiktok.com')) return 'tiktok';
    if (de('linktr.ee')) return 'linktree';
    if (de('whatsapp.com') || de('wa.me')) return 'whatsapp';
    if (de('youtube.com') || de('youtu.be')) return 'youtube';
    if (['provao.onrender.com', 'meuprovao.onrender.com', 'development-meu-provao.onrender.com'].includes(host)) return 'antigo';
    return 'outros';
  }

  const origem = canal(), tela = matchMedia('(max-width: 760px)').matches ? 'pequena' : 'grande';
  const vistos = new Set();
  function contar(acao) {
    if (pausado || document.visibilityState !== 'visible' || document.prerendering) return;
    if (!acao.startsWith('busca_') && vistos.has(acao)) return;
    if (acao === 'resultado' && !vistos.has('iniciou')) return;
    vistos.add(acao);
    window.MP.google?.(pagina, origem, tela, acao);
    fetch('/eventos/uso', {
      method: 'POST', mode: 'same-origin', credentials: 'omit', keepalive: true,
      referrerPolicy: 'no-referrer', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify([pagina, origem, tela, acao])
    }).catch(() => {});
  }
  /* Prefetch e abas em segundo plano não viram visualizações. */
  function mostrar() {
    if (vistos.has('vista')) return;
    contar('vista');
    if (vistos.has('vista')) {
      const inicial = document.querySelector('[data-busca-inicial]')?.dataset.buscaInicial;
      if (inicial) contar(inicial);
    }
  }
  window.MP.contar = contar;
  document.addEventListener('visibilitychange', mostrar);
  document.addEventListener('prerenderingchange', mostrar);
  mostrar();

  const destinos = new Map([
    ['/calculadora', 'calculadora'], ['/calculadora/enem-sisu', 'calculadora'],
    ['/provao-paulista', 'provao'], ['/agenda', 'agenda'], ['/cursos-e-vagas', 'cursos'],
    ['/estudar', 'estudo'], ['/provas-anteriores', 'estudo'], ['/monitoria', 'monitoria']
  ]);
  document.addEventListener('click', e => {
    const a = e.target.closest('a[href]');
    if (!a) return;
    if (a.hasAttribute('data-grupo-monitoria')) return contar('clicou_grupo');
    if (a.hostname === 'vunesp.com.br' || a.hostname.endsWith('.vunesp.com.br')) return contar('clicou_vunesp');
    if (a.origin !== location.origin || a.getAttribute('href').startsWith('#')) return;
    const p = a.pathname;
    const acao = p.startsWith('/ofertas/') ? 'ficha' : p.startsWith('/estudar/') ? 'estudo'
      : p.startsWith('/cursos-e-vagas/') ? 'cursos' : destinos.get(p);
    if (acao) contar('clicou_' + acao);
  }, true);
})();
