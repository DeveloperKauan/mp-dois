/* Página de cursos: a lista responde enquanto a pessoa digita, filtra ou arrasta a régua.
   A primeira tela vem pronta do servidor e os endereços são os mesmos; aqui só não é preciso recarregar. */
(() => {
'use strict';
const MP = window.MP, {$, $$, calmo, taxa: escreveTaxa, humor} = MP;
const topa = $('[data-topa]'), form = $('#procura'), secao = $('#resultado');
if (!topa) return;
const LOTE = 10;
const lista = $('[data-lista]'), titulo = $('#titulo-resultado'), vazio = $('[data-vazio]'), paginas = $('[data-paginas]');
const br = n => n.toLocaleString('pt-BR'), limpo = t => t.normalize('NFKD').replace(/[\u0300-\u036f]/g, '').toLowerCase();

/* ── Os 925 cursos, uma linha por curso, do mais ao menos disputado ── */
const ESCOLAS = {USP: 'USP', UNESP: 'Unesp', UNICAMP: 'Unicamp', FATEC: 'Fatec'};
const GRUPOS = {A: ['escola estadual', 10], C: ['Etec', 11], B: ['outra escola pública ou EJA', 12]};
let cursos, chegando;
const carrega = () => chegando ||= fetch('/cursos-e-vagas/mapa.json').then(r => r.ok ? r.json() : Promise.reject(new Error(r.status))).then(linhas => {
  cursos = linhas.map((l, posicao) => ({
    id: l[0], nome: l[1], escola: l[2], onde: l[3], quando: l[4], vagas: l[5], primeira: l[6], area: l[7], periodo: l[8], chamados: l[9],
    grupo: l, taxa: l[6] / l[5], posicao, chave: limpo(l[1]),
    busca: limpo(`${l[1]} ${ESCOLAS[l[2]]} ${l[3]} ${l[4]} `) + l[13],
  }));
}).catch(erro => { chegando = null; throw erro; });
(window.requestIdleCallback || setTimeout)(() => carrega().catch(() => {}));

/* Jeitos comuns de digitar no celular, os mesmos do servidor */
const ATALHOS = {ads: 'analise desenvolvimento sistemas', tads: 'analise desenvolvimento sistemas', rh: 'recursos humanos',
  comex: 'comercio exterior', bcc: 'ciencia computacao', sampa: 'sao paulo', sanca: 'sao carlos', sjc: 'sao jose campos', rp: 'ribeirao preto'};
const termos = q => [...new Set(limpo(q).split(/\s+/).filter(Boolean).flatMap(t => (ATALHOS[t] || t).split(' ')))];
/* o curso com aquele nome vem antes do que só tem a palavra no meio */
const longe = (o, ts) => {
  const palavras = o.chave.split(/[^a-z0-9]+/).filter(Boolean);
  return (palavras.every(p => ts.includes(p)) ? 0 : 1000) - ts.filter(t => palavras.includes(t)).length * 20 - ts.filter(t => o.chave.includes(t)).length;
};
const ORDENS = {
  concorridos: (a, b) => a.posicao - b.posicao,
  tranquilos: (a, b) => a.taxa - b.taxa || b.vagas - a.vagas,
  procurados: (a, b) => b.primeira - a.primeira || a.posicao - b.posicao,
  vagas: (a, b) => b.vagas - a.vagas || a.posicao - b.posicao,
  nome: (a, b) => a.chave < b.chave ? -1 : a.chave > b.chave ? 1 : a.posicao - b.posicao,
};

/* ── A régua ── */
const campo = $('.topa-campo', topa), alcance = $('#ate'), nuno = $('.topa-nuno svg', topa), frase = $('[data-topa-frase] span', topa);
const barras = $$('.topa-barras li', topa), PARADAS = alcance.dataset.paradas.split(' ').map(Number), FIM = PARADAS.length - 1;
barras.forEach((b, i) => b.style.setProperty('--k', i));
const paradaDe = taxa => { const t = Math.round(taxa * 10) / 10, i = PARADAS.findIndex(p => t <= p); return i < 0 ? FIM : i; };
let parada = +alcance.value;
const pintaBarras = () => barras.forEach((b, i) => b.classList.toggle('fora', i > parada));
const HUMOR = p => p === FIM ? 'aberto' : PARADAS[p] <= 5 ? 'dorme' : PARADAS[p] <= 40 ? 'feliz' : PARADAS[p] <= 150 ? 'foco' : 'forca';
let descansa;
function vaiPara(p, solto) {
  p = Math.max(0, Math.min(FIM, p));
  topa.style.setProperty('--i', solto ?? p);
  if (p === parada) return;
  parada = p;
  alcance.value = p;
  alcance.setAttribute('aria-valuetext', p < FIM ? `até ${br(PARADAS[p])} por vaga` : 'qualquer disputa');
  pintaBarras();
  clearTimeout(descansa);
  descansa = setTimeout(() => humor(nuno, HUMOR(parada)), 220);
  atualiza();
}
const posicao = x => {
  const r = campo.getBoundingClientRect(), t = parseFloat(getComputedStyle(topa).getPropertyValue('--t'));
  return Math.max(0, Math.min(1, (x - r.left - t / 2) / (r.width - t))) * FIM;
};
let dedo = null, mexeu = false;
campo.addEventListener('pointerdown', e => {
  if (e.button) return;
  dedo = {id: e.pointerId, x: e.clientX, y: e.clientY, anda: false};
  mexeu = true;
});
addEventListener('pointermove', e => {
  if (!dedo || e.pointerId !== dedo.id) return;
  if (!dedo.anda) {
    if (Math.abs(e.clientX - dedo.x) < 5) return;
    dedo.anda = true;
    campo.setPointerCapture?.(e.pointerId);
    campo.classList.add('arrasta');
  }
  const i = posicao(e.clientX);
  vaiPara(Math.round(i), i);
}, {passive: true});
const solta = e => {
  if (!dedo || e.pointerId !== dedo.id) return;
  campo.classList.remove('arrasta');
  /* um toque simples leva a régua até a barra */
  if (e.type === 'pointerup' && !dedo.anda) vaiPara(Math.round(posicao(e.clientX)));
  topa.style.setProperty('--i', parada);
  dedo = null;
  guarda();
};
addEventListener('pointerup', solta);
addEventListener('pointercancel', solta);
alcance.addEventListener('input', () => { mexeu = true; vaiPara(+alcance.value); });
alcance.addEventListener('change', () => guarda());

/* Uma vez por visita, a régua mostra que dá para arrastar. */
if (!calmo() && parada === FIM && !MP.le('mp.topa.v1', false, 'sessionStorage')) setTimeout(() => {
  if (mexeu || scrollY > 200) return;
  MP.grava('mp.topa.v1', true, 'sessionStorage');
  const inicio = performance.now();
  campo.classList.add('arrasta');
  requestAnimationFrame(function passo(t) {
    const p = Math.min(1, (t - inicio) / 1500), i = FIM - Math.sin(p * Math.PI) ** 2 * 5;
    if (mexeu) return;
    topa.style.setProperty('--i', i);
    barras.forEach((b, k) => b.classList.toggle('fora', k > Math.round(i)));
    if (p < 1) return requestAnimationFrame(passo);
    campo.classList.remove('arrasta');
    pintaBarras();
  });
}, 1300);

/* ── A lista ── */
const modelo = $('[data-raia]').content.firstElementChild, ajuda = $('[data-ajuda]');
function raia(o, grupo) {
  const li = modelo.cloneNode(true), lugar = $('.curso-lugar', li), salvar = $('[data-salvar]', li), taxa = o.taxa;
  li.dataset.id = o.id;
  $('.curso-elo', li).href = '/ofertas/2026/' + o.id;
  $('.curso-nome b', li).textContent = o.nome;
  const marca = $('.escola', li);
  marca.className = 'escola escola-' + o.escola.toLowerCase();
  marca.textContent = ESCOLAS[o.escola];
  lugar.replaceChildren(marca, ` ${o.onde}, ${o.quando}`);
  $('.curso-taxa b', li).textContent = escreveTaxa(taxa);
  $('.curso-vagas', li).textContent = grupo ? `${o.grupo[GRUPOS[grupo][1]]} de ${o.vagas} vagas para ${GRUPOS[grupo][0]}`
    : `${o.vagas} ${o.vagas === 1 ? 'vaga' : 'vagas'}${o.chamados ? `, ${o.chamados} ${o.chamados === 1 ? 'chamado' : 'chamados'} em 2026` : ''}`;
  salvar.dataset.salvar = o.id;
  salvar.dataset.nome = `${o.nome}, ${ESCOLAS[o.escola]} ${o.onde}`;
  return li;
}
const filtros = () => Object.fromEntries([...new FormData(form)].map(([k, v]) => [k, String(v).trim()]));
const endereco = f => {
  const pares = Object.entries({...f, ate: parada < FIM ? PARADAS[parada] : ''}).filter(([k, v]) => v && !(k === 'ordem' && v === 'concorridos'));
  return '/cursos-e-vagas' + (pares.length ? '?' + new URLSearchParams(pares) : '');
};
const guarda = () => history.replaceState(history.state, '', endereco(filtros()));

let achados = [], mostrando = 0, quadro = 0;
function acha() {
  const f = filtros(), ts = termos(f.q || '');
  const todos = cursos.filter(o => (!f.uni || o.escola === f.uni) && (!f.area || o.area === f.area) && (!f.turno || o.periodo === f.turno)
    && (!f.grupo_vagas || o.grupo[GRUPOS[f.grupo_vagas][1]]) && ts.every(t => o.busca.includes(t)));
  const contagem = PARADAS.map(() => 0);
  for (const o of todos) contagem[paradaDe(o.taxa)]++;
  const topo = Math.max(1, ...contagem);
  barras.forEach((b, i) => b.style.setProperty('--h', (contagem[i] / topo).toFixed(3)));
  const cabem = todos.filter(o => paradaDe(o.taxa) <= parada).sort(ORDENS[f.ordem] || ORDENS.concorridos);
  if (ts.length && f.ordem !== 'nome') {
    const peso = new Map(cabem.map(o => [o, longe(o, ts)]));
    cabem.sort((a, b) => peso.get(a) - peso.get(b));
  }
  return [cabem, f, ts];
}

/* Quem continua na lista desliza para o lugar novo; quem chega aparece. */
function arruma(novas) {
  const antes = new Map([...lista.children].map(li => [li, li.getBoundingClientRect().top]));
  lista.replaceChildren(...novas);
  if (calmo() || campo.classList.contains('arrasta')) return;
  let chega = 0;
  for (const li of novas) {
    const r = li.getBoundingClientRect(), de = antes.get(li);
    if (r.top > innerHeight + 200) break;
    if (de === undefined) li.animate([{opacity: 0, transform: 'translateY(14px)'}, {opacity: 1, transform: 'none'}], {duration: 320, delay: Math.min(6, chega++) * 26, easing: 'cubic-bezier(.2,.8,.2,1)', fill: 'backwards'});
    else if (Math.abs(de - r.top) > 1) li.animate([{transform: `translateY(${Math.max(-900, Math.min(900, de - r.top))}px)`}, {transform: 'none'}], {duration: 420, easing: 'cubic-bezier(.2,.8,.2,1)'});
  }
}
const texto = $$('select', secao).reduce((m, s) => (m[s.name] = Object.fromEntries([...s.options].map(o => [o.value, o.text])), m), {});
function resumo(f) {
  const partes = [];
  if (f.area) partes.push('de ' + texto.area[f.area].split(' e ')[0].toLowerCase());
  if (f.uni) partes.push(f.uni === 'FATEC' ? 'nas Fatecs' : 'na ' + ESCOLAS[f.uni]);
  if (f.turno) partes.push(texto.turno[f.turno][0].toLowerCase() + texto.turno[f.turno].slice(1));
  if (f.grupo_vagas) partes.push('com vaga para ' + GRUPOS[f.grupo_vagas][0]);
  if (parada < FIM) partes.push(`com até ${br(PARADAS[parada])} por vaga`);
  if (f.q) partes.push(`para “${f.q}”`);
  return partes.join(' ');
}
function pinta() {
  quadro = 0;
  const [cabem, f] = acha();
  achados = cabem;
  mostrando = Math.min(LOTE, cabem.length);
  const velhas = new Map([...lista.children].filter(li => li.dataset.id).map(li => [li.dataset.id, li]));
  const mudouGrupo = lista.dataset.grupo !== (f.grupo_vagas || '');
  const novas = cabem.slice(0, mostrando).map(o => !mudouGrupo && velhas.get(o.id) || raia(o, f.grupo_vagas));
  lista.dataset.grupo = f.grupo_vagas || '';
  if (ajuda && novas.length) novas.splice(Math.min(5, novas.length), 0, ajuda);
  arruma(novas);
  lista.hidden = !cabem.length;
  MP.salvos.pinta();

  const n = cabem.length, sobre = resumo(f), limpa = $('[data-limpa]', titulo);
  titulo.replaceChildren(`${br(n)} ${n === 1 ? 'curso' : 'cursos'} `, Object.assign(document.createElement('span'), {textContent: sobre}), limpa);
  limpa.hidden = !sobre;
  if (parada < FIM) frase.innerHTML = `<b>${br(n)}</b> ${n === 1 ? 'curso tem' : 'cursos têm'} até <b>${br(PARADAS[parada])}</b> ${PARADAS[parada] < 2 ? 'pessoa' : 'pessoas'} por vaga`;
  else frase.textContent = 'Com quantas pessoas você topa disputar?';
  for (const s of $$('select', secao)) s.parentElement.classList.toggle('filtro-ativo', s.name !== 'ordem' && !!s.value);
  pintaMais();
  pintaVazio(f);
  aponta(cabem[0]?.id);
}
function pintaMais() {
  const falta = achados.length - mostrando;
  paginas.replaceChildren();
  if (falta > 0) paginas.append(Object.assign(document.createElement('button'), {type: 'button', className: 'bt bt-2', textContent: falta <= 24 ? `Mostrar os outros ${falta}` : 'Mostrar mais cursos', onclick: () => {
    const novos = achados.slice(mostrando, mostrando + 24).map(o => raia(o, lista.dataset.grupo));
    mostrando += novos.length;
    lista.append(...novos);
    MP.salvos.pinta();
    pintaMais();
    if (!calmo()) novos.slice(0, 8).forEach((li, i) => li.animate([{opacity: 0, transform: 'translateY(18px)'}, {opacity: 1, transform: 'none'}], {duration: 360, delay: i * 30, easing: 'cubic-bezier(.2,.8,.2,1)', fill: 'backwards'}));
    $('a', novos[0]).focus({preventScroll: true});
  }}));
}
/* Sem resultado, o servidor sugere a palavra certa. */
let procurando;
async function pintaVazio(f) {
  procurando?.abort();
  if (achados.length) return vazio.replaceChildren();
  procurando = new AbortController();
  try {
    const r = await fetch(endereco(f), {signal: procurando.signal, headers: {Accept: 'text/html'}});
    const nova = new DOMParser().parseFromString(await r.text(), 'text/html');
    vazio.replaceChildren(...$('[data-vazio]', nova).childNodes);
    MP.vive(vazio);
  } catch { /* outra busca já começou */ }
}
/* No máximo uma vez por quadro, mesmo com o dedo correndo. */
async function atualiza() {
  try { await carrega(); } catch { return; }
  quadro ||= requestAnimationFrame(pinta);
}

const rola = () => secao.scrollIntoView({behavior: calmo() ? 'auto' : 'smooth'});
const q = form.elements.q;
let esperaBusca, pendente = false;
function contarBusca() {
  if (!pendente || !cursos || !q.value.trim()) return;
  pendente = false;
  MP.contar?.(acha()[0].length ? 'busca_ok' : 'busca_vazia');
}
function marcarBusca() {
  clearTimeout(esperaBusca);
  pendente = Boolean(q.value.trim());
  if (pendente && MP.contar) esperaBusca = setTimeout(async () => {
    try { await carrega(); contarBusca(); } catch { /* sem catálogo, não há resultado para medir */ }
  }, 1200);
}
form.addEventListener('submit', async e => {
  e.preventDefault();
  q.blur();
  await atualiza();
  guarda();
  rola();
  // Já temos a lista local. Não reenviar a consulta ao servidor só para contá-la.
  contarBusca();
});
let tempo;
q.addEventListener('input', () => { marcarBusca(); clearTimeout(tempo); tempo = setTimeout(() => { atualiza(); guarda(); }, 120); });
MP.sugere(q, $('[data-sugestoes]', form), o => location.assign(o.url));
document.addEventListener('change', e => { if (e.target.form === form && e.target !== q) { atualiza(); guarda(); } });
document.addEventListener('click', e => {
  if (e.metaKey || e.ctrlKey || e.shiftKey) return;
  const elo = e.target.closest('[data-atalho],[data-limpa],[data-sem-limite],[data-sem-filtros],[data-sugestao]');
  if (!elo) return;
  e.preventDefault();
  const {atalho, limpa, semLimite, sugestao} = elo.dataset;
  if (atalho !== undefined) q.value = elo.textContent;
  if (limpa !== undefined) q.value = '';
  if (sugestao) q.value = sugestao;
  if (atalho !== undefined || sugestao || limpa !== undefined) marcarBusca();
  if (atalho === undefined && semLimite === undefined) for (const s of $$('select', secao)) if (s.name !== 'ordem') s.value = '';
  vaiPara(FIM);
  atualiza();
  guarda();
  if (atalho !== undefined) rola();
});

/* ── No computador, o curso apontado aparece ao lado ── */
const painel = $('.painel'), largo = matchMedia('(min-width:1001px)');
let apontando;
function aponta(id, espera = 0) {
  clearTimeout(apontando);
  if (!id || !largo.matches || !painel) return;
  apontando = setTimeout(() => {
    for (const li of lista.children) li.classList.toggle('apontado', li.dataset.id === id);
    painel.mpTroca(id);
  }, espera);
}
lista.addEventListener('pointerover', e => { if (e.pointerType === 'mouse') { const li = e.target.closest('.curso'); if (li) aponta(li.dataset.id, 110); } });
lista.addEventListener('pointerleave', () => clearTimeout(apontando));
lista.addEventListener('focusin', e => { const li = e.target.closest('.curso'); if (li) aponta(li.dataset.id, 80); });
const primeiro = $('.curso', lista);
if (primeiro) aponta(primeiro.dataset.id);

/* ── O número da raia tocada cresce até virar o número da página do curso ── */
lista.addEventListener('click', e => {
  const li = e.target.closest('.curso');
  if (!li || !e.target.closest('.curso-elo')) return;
  for (const b of $$('.curso-taxa b', lista)) b.style.viewTransitionName = '';
  $('.curso-taxa b', li).style.viewTransitionName = 'numero';
});

/* ── Candidato por vaga: trocou quem entra na conta, as pilhas crescem e o número também ── */
const divisao = $('[data-divisao]');
divisao?.addEventListener('change', e => {
  const n = e.target.value, taxa = $('[data-divisao-taxa]', divisao);
  divisao.classList.toggle('so-primeira', n === '2');
  taxa.textContent = n;
  taxa.classList.remove('troca'); void taxa.offsetWidth; taxa.classList.add('troca');
  $('[data-divisao-pessoas]', divisao).textContent = e.target.dataset.pessoas;
  for (const f of $$('[data-divisao-fala]', divisao)) f.hidden = f.dataset.divisaoFala !== n;
});

/* ── A lista anda: alguém da frente sai, todo mundo sobe um lugar e entra gente nova no fim ── */
const gente = $('[data-lista-gente]');
{
  const botao = $('[data-lista-anda]'), fala = $('[data-lista-fala]'), inicio = gente.innerHTML, rotulo = botao.lastChild;
  let termina = null, primeira = true;
  const arruma = () => [...gente.children].forEach((li, i) => {
    $('b', li).textContent = `${i + 1}º`;
    li.classList.toggle('vez', !i);
    $('small', li).textContent = i ? '' : 'chamado';
  });
  const conta = (saiu, onde) => {
    if (onde === 1) {
      fala.textContent = 'Chegou a sua vez: a vaga é sua!';
      rotulo.textContent = 'Começar de novo';
      botao.dataset.fim = '1';
      const eu = $('.voce', gente), r = eu.getBoundingClientRect();
      humor($('svg', eu), 'riso');
      MP.festeja(r.left + r.width / 2, r.top);
    } else fala.textContent = `O ${saiu}º ${saiu === 1 ? 'preferiu outra universidade' : 'se matriculou em outro curso'}. Você subiu para o ${onde}º lugar.`;
  };
  botao.addEventListener('click', () => {
    termina?.();
    if (botao.dataset.fim) {
      delete botao.dataset.fim;
      gente.innerHTML = inicio;
      rotulo.textContent = 'Tirar alguém da frente';
      fala.textContent = 'Você está em 5º lugar. Faça a lista andar.';
      primeira = true;
      return;
    }
    const fila = [...gente.children], onde = fila.findIndex(li => li.matches('.voce')), quem = primeira ? 0 : Math.floor(Math.random() * onde), sai = fila[quem];
    primeira = false;
    const novo = document.createElement('li');
    novo.innerHTML = `<b></b><i style="--w:${48 + Math.floor(Math.random() * 32)}%"></i><small></small>`;
    const anda = () => {
      clearTimeout(espera);
      termina = null;
      const antes = new Map(fila.map(li => [li, li.offsetTop]));
      sai.remove();
      gente.append(novo);
      arruma();
      if (!calmo()) for (const li of gente.children) {
        const passo = (antes.get(li) ?? li.offsetTop + 44) - li.offsetTop;
        if (passo) li.animate([{transform: `translateY(${passo}px)`}, {transform: 'none'}], {duration: 420, easing: 'cubic-bezier(.3,1.25,.5,1)'});
      }
      conta(quem + 1, onde);
    };
    let espera;
    if (calmo()) return anda();
    sai.classList.add('saiu');
    $('small', sai).textContent = quem ? 'foi para outro curso' : 'não quis a vaga';
    termina = anda;
    espera = setTimeout(anda, 620);
  });
}
})();
