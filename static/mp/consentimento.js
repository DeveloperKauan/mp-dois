/* O Google só é carregado após uma escolha positiva. Nenhum campo do aluno é lido. */
(() => {
  'use strict';
  const caixa = document.querySelector('.permissao-ga'), trocar = document.querySelector('[data-trocar-ga]');
  if (!caixa || !window.MP || navigator.globalPrivacyControl || navigator.doNotTrack === '1' || window.doNotTrack === '1') return;
  const chave = 'mp.analytics.v1';
  let escolha, quadro, vista;
  try {
    if (localStorage.getItem('mp.semContagem') === '1') return;
    escolha = localStorage.getItem(chave);
  } catch { return; }

  // Caminho editorial sem parâmetros, fragmentos ou códigos de ofertas.
  const caminho = location.pathname.startsWith('/ofertas/') ? '/ofertas/' : location.pathname;
  let referencia = '';
  try {
    const ref = new URL(document.referrer);
    if (ref.origin === location.origin || /(^|\.)(google\.com(\.br)?|bing\.com|instagram\.com|linktr\.ee|youtube\.com|tiktok\.com|chatgpt\.com)$/.test(ref.hostname))
      referencia = ref.origin + '/';
  } catch { /* sem referência */ }
  const fila = [];
  function enviar(evento) {
    if (quadro?.contentWindow?.registrar) quadro.contentWindow.registrar(...evento, caminho, referencia);
    else fila.push(evento);
  }
  function ativar() {
    if (quadro || !vista || escolha !== 'sim') return;
    quadro = document.createElement('iframe');
    // Janela sem interação. Com display:none o Google dispara rolagem em uma página de altura zero.
    quadro.setAttribute('aria-hidden', 'true');
    quadro.tabIndex = -1;
    quadro.style.cssText = 'position:fixed;top:0;left:0;width:1px;height:1px;opacity:0;pointer-events:none;border:0';
    quadro.dataset.caminho = caminho;
    quadro.dataset.referencia = referencia;
    quadro.title = 'Estatísticas opcionais';
    quadro.referrerPolicy = 'no-referrer';
    quadro.onload = () => {
      if (!quadro?.contentWindow?.registrar) return;
      for (const evento of fila.splice(0)) enviar(evento);
    };
    quadro.src = '/medicao-google';
    document.body.append(quadro);
    enviar(vista);
  }
  function mostrar() {
    caixa.hidden = Boolean(escolha);
    if (trocar) {
      trocar.hidden = false;
      trocar.textContent = escolha === 'sim' ? 'Desativar Google Analytics' : 'Permitir Google Analytics';
    }
  }
  function escolher(valor) {
    escolha = valor;
    try { localStorage.setItem(chave, valor); } catch { /* escolha só nesta página */ }
    if (valor === 'sim') ativar();
    else {
      quadro?.remove();
      quadro = undefined;
      fila.length = 0;
      for (const item of document.cookie.split(';')) {
        const nome = item.trim().split('=')[0];
        if (nome.startsWith('mpga_')) document.cookie = nome + '=; Max-Age=0; Path=/; SameSite=Lax';
      }
    }
    mostrar();
  }
  for (const botao of caixa.querySelectorAll('[data-ga]')) botao.onclick = () => escolher(botao.dataset.ga);
  if (trocar) trocar.onclick = () => escolher(escolha === 'sim' ? 'nao' : 'sim');
  window.MP.revogarGoogle = () => escolher('nao');
  window.MP.google = (pagina, origem, tela, acao) => {
    const evento = [pagina, origem, tela, acao];
    if (acao === 'vista') { vista = evento; ativar(); }
    else if (escolha === 'sim') enviar(evento);
  };
  window.addEventListener('storage', e => {
    if (e.key === chave || e.key === 'mp.semContagem' || e.key === null) location.reload();
  });
  mostrar();
})();
