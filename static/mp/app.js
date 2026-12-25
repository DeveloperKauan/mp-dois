/* Comportamento comum a todas as páginas. Nada aqui envia dados: salvos e progresso ficam no navegador. */
(() => {
'use strict';
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const calmo = matchMedia('(prefers-reduced-motion:reduce)');
const MP = window.MP = {$, $$, calmo: () => calmo.matches};

/* ── Recado: confirma uma ação e, quando dá, permite desfazer ── */
const recado = $('[data-recado]');
let recadoTempo;
MP.recado = (texto, acao) => {
  if (!recado) return;
  clearTimeout(recadoTempo);
  recado.replaceChildren(Object.assign(document.createElement('span'), {textContent: texto}));
  if (acao) {
    const el = document.createElement(acao.href ? 'a' : 'button');
    el.textContent = acao.nome;
    if (acao.href) el.href = acao.href;
    else { el.type = 'button'; el.onclick = () => { recado.hidden = true; acao.faz(); }; }
    recado.append(el);
  }
  recado.hidden = true;
  void recado.offsetWidth;
  recado.hidden = false;
  recadoTempo = setTimeout(() => recado.hidden = true, acao ? 6500 : 4200);
};

/* ── Armazenamento local, tolerante a navegador que bloqueia ── */
MP.le = (chave, padrao = null, onde = 'localStorage') => {
  try { return JSON.parse(window[onde].getItem(chave)) ?? padrao; } catch { return padrao; }
};
MP.grava = (chave, valor, onde = 'localStorage') => {
  try {
    if (valor == null || Array.isArray(valor) && !valor.length) window[onde].removeItem(chave);
    else window[onde].setItem(chave, JSON.stringify(valor));
    return true;
  } catch { return false; }
};

/* A última conta da calculadora: a desta aba ou a que a pessoa pediu para lembrar. */
MP.nota = () => {
  const e = MP.le('mp.nota.v2', null, 'sessionStorage') || MP.le('mp.nota.v2'), r = e?.v === 2 && e.resumo;
  return r && [r.nota, r.maximo].every(Number.isFinite) && typeof r.areas === 'object' ? r : null;
};

/* ── Cursos salvos ── */
const FAVORITOS = 'mp.favoritos.2026.v1', LIMITE = 24;
const salvos = MP.salvos = {
  ids() {
    const v = MP.le(FAVORITOS, []);
    return Array.isArray(v) ? [...new Set(v.filter(x => typeof x === 'string' && /^[0-9a-f]{16}$/.test(x)))].slice(0, LIMITE) : [];
  },
  tem: id => salvos.ids().includes(id),
  define(ids) {
    const certo = MP.grava(FAVORITOS, ids);
    if (!certo) MP.recado('Este navegador bloqueou o armazenamento. Não deu para salvar.');
    salvos.pinta(certo);
    document.dispatchEvent(new CustomEvent('mp-salvos', {detail: ids}));
    return certo;
  },
  alterna(id, nome) {
    const ids = salvos.ids();
    if (ids.includes(id)) {
      if (salvos.define(ids.filter(x => x !== id)))
        MP.recado('Curso removido dos salvos.', {nome: 'Desfazer', faz: () => salvos.define(ids)});
    } else if (ids.length >= LIMITE) {
      MP.recado(`Você já salvou ${LIMITE} cursos. Remova um para salvar outro.`, {nome: 'Ver salvos', href: '/salvos'});
    } else if (salvos.define([...ids, id])) {
      MP.recado(nome ? `${nome} salvo.` : 'Curso salvo.', {nome: 'Ver salvos', href: '/salvos'});
    }
  },
  pinta(bateu) {
    const ids = salvos.ids();
    for (const b of $$('[data-salvar]')) {
      const ligado = ids.includes(b.dataset.salvar), nome = b.dataset.nome || 'curso';
      b.hidden = false;
      b.setAttribute('aria-pressed', ligado);
      b.setAttribute('aria-label', (ligado ? 'Remover dos salvos: ' : 'Salvar ') + nome);
      const t = $('.salvar-texto', b);
      if (t) t.textContent = ligado ? 'Salvo' : 'Salvar';
    }
    for (const el of $$('[data-salvos-total]')) {
      el.hidden = !ids.length;
      el.textContent = ids.length;
      el.closest('a')?.setAttribute('aria-label', ids.length ? `Cursos salvos: ${ids.length}` : 'Cursos salvos');
      if (bateu) { el.classList.remove('bateu'); void el.offsetWidth; el.classList.add('bateu'); }
    }
  },
};
document.addEventListener('click', e => {
  const b = e.target.closest('[data-salvar]');
  if (b) salvos.alterna(b.dataset.salvar, b.dataset.nome);
});
addEventListener('storage', e => { if (!e.key || e.key === FAVORITOS) salvos.pinta(); });
addEventListener('pageshow', () => salvos.pinta());
salvos.pinta();

/* ── Topo ganha uma linha quando a página rola ── */
const topo = $('.topo');
if (topo) {
  const olhar = () => topo.classList.toggle('rolou', scrollY > 6);
  addEventListener('scroll', olhar, {passive: true});
  olhar();
}

/* ── Conteúdo que surge uma vez, quando chega à tela ── */
MP.surgir = raiz => {
  const itens = $$('.surge:not(.visto)', raiz);
  if (!itens.length) return;
  if (calmo.matches || !('IntersectionObserver' in window)) return itens.forEach(i => i.classList.add('visto'));
  const obs = new IntersectionObserver(es => es.forEach(e => {
    if (e.isIntersecting) { e.target.classList.add('visto'); obs.unobserve(e.target); }
  }), {rootMargin: '0px 0px -8% 0px', threshold: .08});
  itens.forEach(i => obs.observe(i));
};
MP.surgir(document);
addEventListener('beforeprint', () => $$('.surge').forEach(i => i.classList.add('visto')));

/* ── Janelas ── */
document.addEventListener('click', e => {
  const abre = e.target.closest('[data-abre]');
  if (abre) {
    const d = document.getElementById(abre.dataset.abre);
    if (d?.showModal) { e.preventDefault(); d.showModal(); d.dispatchEvent(new CustomEvent('mp-abriu', {detail: abre})); }
    return;
  }
  if (e.target.matches('dialog.folha')) {
    const r = e.target.getBoundingClientRect();
    if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) e.target.close();
  }
});

/* ── Nuno: olha para onde você aponta, corre entre as abas e pula no toque ── */
let olharEm;
function olha(x, y) {
  cancelAnimationFrame(olharEm);
  olharEm = requestAnimationFrame(() => {
    for (const n of $$('.nuno')) {
      const r = n.getBoundingClientRect();
      if (r.bottom < 0 || r.top > innerHeight || !r.width) continue;
      const rosto = n.classList.contains('nuno-rosto');
      const cx = r.left + r.width * (rosto ? .75 : .69), cy = r.top + r.height * (rosto ? .59 : .33);
      const espelho = n.closest('.vira') ? -1 : 1;
      const dx = (x - cx) * espelho, dy = y - cy, d = Math.hypot(dx, dy) || 1, f = Math.min(1, d / 160);
      n.style.setProperty('--olhar-x', (dx / d * f * (dx > 0 ? 9 : 26)).toFixed(1) + 'px');
      n.style.setProperty('--olhar-y', (dy / d * f * 10).toFixed(1) + 'px');
    }
  });
}
if (!calmo.matches) {
  addEventListener('pointermove', e => { if (e.pointerType === 'mouse') olha(e.clientX, e.clientY); }, {passive: true});
  addEventListener('pointerdown', e => olha(e.clientX, e.clientY), {passive: true});
  addEventListener('focusin', e => {
    if (!e.target.matches(':focus-visible')) return;
    const r = e.target.getBoundingClientRect();
    olha(r.left + r.width / 2, r.top + r.height / 2);
  });
}
MP.pose = (svg, pose) => {
  if (!svg) return;
  svg.setAttribute('class', svg.getAttribute('class').replace(/nuno-(corre|parado|acena|pula|festa|pensa)/, 'nuno-' + pose));
};
let saltos = 0;
document.addEventListener('click', e => {
  const n = e.target.closest('.capa-nuno, .nuno-toque');
  if (!n || calmo.matches) return;
  const r = n.getBoundingClientRect();
  n.animate([{translate: getComputedStyle(n).translate === 'none' ? '0 0' : getComputedStyle(n).translate},
    {translate: (n.matches('.capa-nuno') && innerWidth > 860 ? '-50%' : '0') + ' -44px', easing: 'cubic-bezier(.4,0,.8,.4)'},
    {translate: getComputedStyle(n).translate === 'none' ? '0 0' : getComputedStyle(n).translate}],
    {duration: 520, easing: 'cubic-bezier(.2,.7,.4,1)'});
  if (++saltos % 5 === 0) MP.festeja(r.left + r.width / 2, r.top + r.height / 3);
});

/* ── Fitas da faixa do Nuno: só quando a meta é alcançada ── */
MP.festeja = (x, y, quantas = 26) => {
  if (calmo.matches) return;
  const cores = ['#d90a0a', '#f7b500', '#1a1210', '#fff', '#8a0b0b'];
  const palco = document.createElement('div');
  palco.setAttribute('aria-hidden', 'true');
  palco.style.cssText = 'position:fixed;inset:0;z-index:85;pointer-events:none;overflow:hidden';
  for (let i = 0; i < quantas; i++) {
    const f = document.createElement('i'), a = -Math.PI / 2 + (Math.random() - .5) * 2.3, v = 120 + Math.random() * 230;
    f.style.cssText = `position:absolute;left:${x}px;top:${y}px;width:${14 + Math.random() * 16}px;height:${6 + Math.random() * 5}px;background:${cores[i % 5]};transform:skewX(-24deg)`;
    palco.append(f);
    const giro = (Math.random() - .5) * 900, dx = Math.cos(a) * v, dy = Math.sin(a) * v;
    f.animate([{transform: 'skewX(-24deg)', opacity: 1},
      {transform: `translate(${dx}px,${dy}px) rotate(${giro / 2}deg) skewX(-24deg)`, opacity: 1, offset: .38, easing: 'cubic-bezier(.4,0,1,.6)'},
      {transform: `translate(${dx * 1.35}px,${dy + 430}px) rotate(${giro}deg) skewX(-24deg)`, opacity: 0}],
      {duration: 1300 + Math.random() * 700, easing: 'cubic-bezier(.1,.8,.3,1)', fill: 'forwards'});
  }
  document.body.append(palco);
  setTimeout(() => palco.remove(), 2200);
};

/* ── Números que correm até o valor. Cada algarismo tem a mesma largura para não tremer. ── */
const algarismos = v => [...v].map(c => /\d/.test(c) ? `<i>${c}</i>` : c).join('');
MP.numero = (el, valor, casas = 0) => {
  if (!el) return;
  const texto = v => v.toLocaleString('pt-BR', {minimumFractionDigits: casas, maximumFractionDigits: casas});
  const de = Number(el.dataset.valor ?? valor);
  el.dataset.valor = valor;
  cancelAnimationFrame(el.mpQuadro);
  if (calmo.matches || de === valor) { el.innerHTML = algarismos(texto(valor)); return; }
  const inicio = performance.now(), dura = Math.min(700, 260 + Math.abs(valor - de) * 14);
  const quadro = t => {
    const p = Math.min(1, (t - inicio) / dura), q = 1 - (1 - p) ** 3;
    el.innerHTML = algarismos(texto(de + (valor - de) * q));
    if (p < 1) el.mpQuadro = requestAnimationFrame(quadro);
  };
  el.mpQuadro = requestAnimationFrame(quadro);
};

/* ── Pessoas por vaga: inteiro a partir de 10, uma casa abaixo disso ── */
MP.taxa = v => v.toLocaleString('pt-BR', {maximumFractionDigits: v < 9.95 ? 1 : 0, minimumFractionDigits: v < 9.95 ? 1 : 0});

/* ── Busca com sugestões do catálogo. A consulta vai no corpo do pedido, nunca no endereço. ── */
let buscas = 0;
MP.sugere = (campo, lista, escolhe) => {
  const id = 'sugestoes-' + ++buscas;
  let itens = [], ativo = -1, pedido, tempo;
  lista.id = id;
  lista.setAttribute('role', 'listbox');
  Object.entries({role: 'combobox', 'aria-expanded': 'false', 'aria-controls': id, 'aria-autocomplete': 'list'}).forEach(([k, v]) => campo.setAttribute(k, v));
  const fecha = () => { lista.hidden = true; ativo = -1; campo.setAttribute('aria-expanded', 'false'); campo.removeAttribute('aria-activedescendant'); };
  const marca = n => {
    ativo = (n + itens.length) % itens.length;
    [...lista.children].forEach((li, i) => li.setAttribute('aria-selected', i === ativo));
    campo.setAttribute('aria-activedescendant', id + '-' + ativo);
  };
  const mostra = () => {
    lista.replaceChildren(...itens.map((o, i) => {
      const li = document.createElement('li');
      li.id = id + '-' + i;
      li.setAttribute('role', 'option');
      li.setAttribute('aria-selected', 'false');
      const nome = document.createElement('b'), onde = document.createElement('span'), taxa = document.createElement('small');
      nome.textContent = o.nome;
      onde.textContent = o.lugar;
      taxa.textContent = MP.taxa(o.taxa) + ' por vaga';
      li.append(nome, onde, taxa);
      li.onpointerdown = e => { e.preventDefault(); fecha(); escolhe(o); };
      return li;
    }));
    lista.hidden = !itens.length;
    campo.setAttribute('aria-expanded', String(!lista.hidden));
    ativo = -1;
  };
  campo.addEventListener('input', () => {
    clearTimeout(tempo);
    pedido?.abort();
    const q = campo.value.trim();
    if (q.length < 2) { itens = []; return fecha(); }
    tempo = setTimeout(async () => {
      pedido = new AbortController();
      try {
        const r = await fetch('/api/catalogo', {method: 'POST', body: new URLSearchParams({q, detalhes: 'disputa'}), signal: pedido.signal});
        if (!r.ok) return;
        itens = (await r.json()).itens || [];
        if (document.activeElement === campo) mostra();
      } catch { /* sem sugestões, o botão de buscar continua funcionando */ }
    }, 160);
  });
  campo.addEventListener('keydown', e => {
    if (lista.hidden || !itens.length) return;
    if (e.key === 'ArrowDown') { e.preventDefault(); marca(ativo + 1); }
    else if (e.key === 'ArrowUp') { e.preventDefault(); marca(ativo < 0 ? itens.length - 1 : ativo - 1); }
    else if (e.key === 'Escape') { e.preventDefault(); fecha(); }
    else if (e.key === 'Enter' && ativo >= 0) { e.preventDefault(); const o = itens[ativo]; fecha(); escolhe(o); }
  });
  campo.addEventListener('blur', () => setTimeout(fecha, 120));
  campo.addEventListener('focus', () => {
    if (itens.length && campo.value.trim().length > 1) mostra();
    /* No celular o teclado cobre a metade de baixo: o campo sobe para as sugestões caberem. */
    if (innerWidth <= 860) setTimeout(() => campo.scrollIntoView({block: 'start', behavior: calmo.matches ? 'auto' : 'smooth'}), 220);
  });
};
for (const f of $$('[data-busca]')) MP.sugere($('input[type=search]', f), $('[data-sugestoes]', f), o => location.assign(o.url));

/* ── Sem internet: segura o envio e explica ── */
addEventListener('offline', () => MP.recado('Sem conexão. Deixe a página aberta e tente de novo quando a internet voltar.'));
addEventListener('online', () => MP.recado('Conexão de volta. Você já pode tentar novamente.'));
document.addEventListener('submit', e => {
  if (navigator.onLine || e.target.method === 'dialog') return;
  e.preventDefault();
  MP.recado('Sem conexão. Suas respostas continuam na tela.');
}, true);

/* ── Dados neste aparelho ── */
const NOMES = {
  'mp.favoritos.2026.v1': ['Cursos salvos', v => `${v.length} ${v.length === 1 ? 'curso' : 'cursos'}`],
  'mp.nota.v2': ['Nota da calculadora', () => 'acertos e meta'],
  'mp.agenda.2026.v1': ['Agenda', v => `${v.length} ${v.length === 1 ? 'etapa marcada' : 'etapas marcadas'}`],
  'mp.revisao.v1': ['Treino guardado', () => 'um bloco de questões'],
  'meu-provao.cenario.v1': ['Cenário antigo da calculadora', () => 'da versão anterior'],
};
const nossas = () => Object.keys(localStorage).filter(k => k in NOMES || k.startsWith('mp.roteiro.v1.'));
const dados = $('[data-dados]');
if (dados?.showModal) {
  const lista = $('[data-dados-lista]', dados), aviso = $('[data-dados-aviso]', dados);
  const confirma = $('[data-dados-confirma]', dados), baixar = $('[data-dados-baixar]', dados), apagar = $('[data-dados-apagar]', dados);
  const mostra = () => {
    confirma.hidden = true;
    lista.replaceChildren();
    try {
      const chaves = nossas();
      for (const k of chaves) {
        const [nome, resumo] = NOMES[k] || ['Roteiro de estudo', v => `${v.length} ${v.length === 1 ? 'etapa feita' : 'etapas feitas'}`];
        const li = document.createElement('li'), s = document.createElement('span');
        let texto = '';
        try { texto = resumo(MP.le(k, [])); } catch { /* valor antigo: mostra só o nome */ }
        s.textContent = texto;
        li.append(nome, s);
        lista.append(li);
      }
      baixar.hidden = apagar.hidden = !chaves.length;
      aviso.textContent = chaves.length ? '' : 'Não há nada guardado neste navegador.';
    } catch { aviso.textContent = 'O navegador bloqueou o acesso aos dados locais.'; }
  };
  for (const b of $$('[data-abrir-dados]')) { b.hidden = false; b.onclick = () => { mostra(); dados.showModal(); }; }
  baixar.onclick = () => {
    const copia = Object.fromEntries(nossas().map(k => [k, MP.le(k, localStorage.getItem(k))]));
    const link = Object.assign(document.createElement('a'), {download: 'meu-provao.json',
      href: URL.createObjectURL(new Blob([JSON.stringify(copia, null, 2)], {type: 'application/json'}))});
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 10000);
  };
  apagar.onclick = () => { confirma.hidden = false; $('[data-dados-nao]', dados).focus(); };
  $('[data-dados-nao]', dados).onclick = () => { confirma.hidden = true; apagar.focus(); };
  $('[data-dados-sim]', dados).onclick = () => {
    try {
      nossas().forEach(k => localStorage.removeItem(k));
      sessionStorage.removeItem('mp.nota.v2');
      sessionStorage.removeItem('meu-provao.monitoria.origem');
      location.replace('/');
    } catch { aviso.textContent = 'O navegador bloqueou o acesso aos dados locais.'; }
  };
}

/* ── Um endereço com # abre a dobra onde o assunto está ── */
const abre = () => {
  const alvo = location.hash.length > 1 && document.getElementById(decodeURIComponent(location.hash.slice(1)));
  const dobra = alvo && alvo.closest('details:not([open])');
  if (dobra) { dobra.open = true; alvo.scrollIntoView(); }
};
addEventListener('hashchange', abre);
abre();

/* ── Filtros que recarregam a página assim que mudam ── */
document.addEventListener('change', e => { if (e.target.matches('[data-envia]')) e.target.form.requestSubmit(); });

/* ── Copiar e compartilhar ── */
document.addEventListener('click', async e => {
  const b = e.target.closest('[data-compartilha]');
  if (!b) return;
  const url = new URL(b.dataset.compartilha || location.pathname, location.origin).href;
  const conteudo = {title: b.dataset.titulo || document.title, url};
  try {
    if (navigator.share && matchMedia('(pointer:coarse)').matches) await navigator.share(conteudo);
    else { await navigator.clipboard.writeText(url); MP.recado('Link copiado.'); }
  } catch (erro) { if (erro.name !== 'AbortError') MP.recado('Não deu para copiar. Use o endereço da barra do navegador.'); }
});
})();
