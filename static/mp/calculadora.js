/* Calculadora por matéria. A conta roda aqui; nada do que a pessoa digita sai do navegador. */
(() => {
'use strict';
const {$, $$, calmo, numero, pose, recado} = window.MP, Nota = window.Nota;
const form = $('[data-calculadora]');
if (!form) return;
const c = JSON.parse($('[data-contrato]', form).textContent);
const CHAVE = 'mp.nota.v2', ETAPAS = ['1', '2', '3', 'red'];
const NOMES = {1: '1ª série', 2: '2ª série', 3: '3ª série', red: 'Redação'};
const br = (v, casas = 1) => v.toLocaleString('pt-BR', {minimumFractionDigits: casas, maximumFractionDigits: casas});
const curto = v => v.toLocaleString('pt-BR', {maximumFractionDigits: 1});
const plural = (n, um, varios) => `${n} ${n === 1 ? um : varios}`;
const texto = (el, t) => { if (el && el.textContent !== t) el.textContent = t; };
/* Monta <p>: negrito primeiro, resto depois, sempre como texto. */
const frase = (forte, resto = '') => {
  const p = document.createElement('p'), b = document.createElement('b');
  b.textContent = forte;
  p.append(b, resto);
  return p;
};

/* ── Campos ── */
const campos = Object.fromEntries($$('[data-max]', form).map(el => [el.name, el]));
const marcado = nome => $(`[name="${nome}"]:checked`, form)?.value ?? '';
const marca = (nome, valor) => { const el = $$(`[name="${nome}"]`, form).find(x => x.value === String(valor)); if (el) el.checked = true; };
const lido = el => {
  const t = el.value.trim().replace(',', '.');
  const v = t === '' ? NaN : Number(t);
  return Number.isFinite(v) && v >= 0 ? Math.min(v, +el.dataset.max) : null;
};
const escreve = (el, v) => { el.value = v === null ? '' : String(v).replace('.', ','); };
const arruma = el => {
  const inteiro = el.dataset.passo === '1';
  let t = el.value.replace(inteiro ? /\D/g : /[^\d.,]/g, '').replace('.', ',').replace(/(,.*),/g, '$1');
  if (Number(t.replace(',', '.')) > +el.dataset.max) {
    t = el.dataset.max;
    const linha = el.closest('.materia');
    linha.classList.remove('passou'); void linha.offsetWidth; linha.classList.add('passou');
  }
  if (t !== el.value) el.value = t;
};

/* ── A pistinha de cada matéria: arrasta de lado, toca para marcar, rola a página sem mexer no número ── */
const pinta = el => {
  const v = lido(el), linha = el.closest('.materia'), f = v === null ? 0 : v / el.dataset.max;
  linha.style.setProperty('--v', f.toFixed(4));
  linha.classList.toggle('vazia', v === null);
  linha.classList.toggle('cheia', f === 1);
  linha.classList.toggle('perto-do-fim', f > .8);
};
const muda = (el, v) => {
  const max = +el.dataset.max, novo = Math.max(0, Math.min(max, Math.round(v * 2) / 2));
  if (lido(el) === novo && el.value !== '') return;
  escreve(el, novo);
  pinta(el);
  agenda();
};
for (const el of Object.values(campos)) {
  const passo = +el.dataset.passo, max = +el.dataset.max, linha = el.closest('.materia'), caixa = el.parentElement;
  const botao = (sinal, simbolo, fala) => {
    const b = document.createElement('button');
    b.type = 'button'; b.tabIndex = -1;
    b.setAttribute('aria-label', `${fala}: ${el.dataset.nome}`);
    b.innerHTML = `<svg class="ic" width="20" height="20" viewBox="0 0 24 24" aria-hidden="true"><path d="${simbolo}"/></svg>`;
    const anda = () => muda(el, (lido(el) ?? 0) + sinal * passo);
    let espera, repete, segurou;
    const solta = () => { clearTimeout(espera); clearInterval(repete); };
    b.onpointerdown = e => { if (e.button) return; segurou = false; solta(); espera = setTimeout(() => { segurou = true; repete = setInterval(anda, 70); }, 380); };
    b.onpointerup = b.onpointerleave = b.onpointercancel = solta;
    b.oncontextmenu = e => e.preventDefault();
    b.onclick = () => { if (!segurou) anda(); segurou = false; };
    return b;
  };
  el.before(botao(-1, 'M5 12h14', 'Tirar'));
  el.after(botao(1, 'M12 5v14M5 12h14', 'Somar'));

  const pista = document.createElement('div');
  pista.className = 'pistinha';
  pista.setAttribute('aria-hidden', 'true');
  pista.innerHTML = '<i></i><b></b>';
  caixa.before(pista);
  let toque = null;
  const vai = x => {
    const r = pista.getBoundingClientRect(), folga = 23;
    muda(el, Math.round(Math.max(0, Math.min(1, (x - r.left - folga) / (r.width - folga * 2))) * max / passo) * passo);
  };
  const agarra = e => { toque.puxa = true; pista.setPointerCapture(e.pointerId); linha.classList.add('puxando'); };
  pista.onpointerdown = e => {
    if (e.button) return;
    toque = {x: e.clientX, y: e.clientY, puxa: false};
    if (e.pointerType === 'mouse') { agarra(e); vai(e.clientX); }
  };
  pista.onpointermove = e => {
    if (!toque) return;
    if (!toque.puxa) {
      const dx = Math.abs(e.clientX - toque.x);
      if (dx < 6 || dx < Math.abs(e.clientY - toque.y)) return;
      agarra(e);
    }
    vai(e.clientX);
  };
  pista.onpointerup = e => { if (toque && !toque.puxa) vai(e.clientX); toque = null; linha.classList.remove('puxando'); };
  pista.onpointercancel = () => { toque = null; linha.classList.remove('puxando'); };

  el.addEventListener('input', () => { arruma(el); pinta(el); agenda(); });
  el.addEventListener('focus', () => el.select());
  el.addEventListener('keydown', e => {
    const quanto = {ArrowUp: passo, ArrowDown: -passo, PageUp: 5, PageDown: -5}[e.key];
    if (quanto) { e.preventDefault(); muda(el, (lido(el) ?? 0) + quanto); }
    else if (e.key === 'Enter') {
      e.preventDefault();
      const visiveis = Object.values(campos).filter(x => x.offsetParent);
      const proximo = visiveis[visiveis.indexOf(el) + 1];
      if (proximo && proximo.name !== 'meta') proximo.focus(); else if (el.name !== 'meta') $('[data-segue]').focus();
    }
  });
}

/* ── Leitura do formulário ── */
const daSerie = s => {
  const modo = marcado(`s${s}_modo`);
  if (modo === 'pendente') return null;
  if (modo === 'total') return lido(campos[`s${s}_total`]);
  const acertos = Object.fromEntries(Object.keys(c.itens[s]).map(m => [m, lido(campos[`s${s}_${m}`])]));
  return Object.values(acertos).every(v => v === null) ? null : Object.fromEntries(Object.entries(acertos).map(([m, v]) => [m, v ?? 0]));
};
let curso = $('[data-curso-id]').value ? {id: $('[data-curso-id]').value, nome: $('[data-curso-nome]').textContent, lugar: $('[data-curso-lugar]').textContent} : null;
const leitura = () => {
  const conclusao = marcado('conclusao') || '2026', regime = conclusao === 'eja' ? 'eja' : 'regular';
  const area = marcado('area') || null;
  const series = {1: daSerie(1), 2: daSerie(2), 3: daSerie(3)}, red = lido(campos.red);
  return {conclusao, regime, area, series, red, meta: lido(campos.meta), ...Nota.calcular(c, series, red, regime, area)};
};

/* ── O Nuno corre até a nota ── */
const pista = $('[data-corrida]'), fixo = $('[data-placar-fixo]'), nunos = $$('[data-nuno]');
let notaAntes = Number(getComputedStyle(pista).getPropertyValue('--nota')) || 0, parar;
const corre = nota => {
  pista.style.setProperty('--nota', nota.toFixed(2));
  fixo.style.setProperty('--nota', nota.toFixed(2));
  if (Math.abs(nota - notaAntes) < .05 || calmo()) { notaAntes = nota; return; }
  for (const n of nunos) { n.classList.toggle('vira', nota < notaAntes); pose($('svg', n), 'corre'); }
  notaAntes = nota;
  clearTimeout(parar);
  parar = setTimeout(() => nunos.forEach(n => { n.classList.remove('vira'); pose($('svg', n), 'parado'); }), 640);
};

/* ── Abas: uma prova por vez ── */
const abas = $$('[data-aba]'), secoes = Object.fromEntries($$('[data-etapa]', form).map(s => [s.dataset.etapa, s]));
let atual = '1';
const valendo = regime => ETAPAS.filter(e => c.pesos[regime][e === 'red' ? 3 : e - 1]);
const abre = (etapa, foca) => {
  atual = etapa;
  for (const a of abas) {
    const sim = a.dataset.aba === etapa;
    a.setAttribute('aria-selected', sim);
    a.tabIndex = sim ? 0 : -1;
    if (sim && foca) a.focus();
  }
  for (const [e, s] of Object.entries(secoes)) s.hidden = e !== etapa;
  const ordem = valendo(leitura().regime), depois = ordem[ordem.indexOf(etapa) + 1];
  texto($('[data-segue]'), depois ? (depois === 'red' ? 'Continuar para a redação' : `Continuar para a ${NOMES[depois]}`) : 'Ver minha nota');
};
const topoDasProvas = () => {
  const y = $('[data-abas]').getBoundingClientRect().top + scrollY - parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--topo') || 60) - 14;
  if (scrollY > y) scrollTo({top: y, behavior: calmo() ? 'auto' : 'smooth'});
};
abas.forEach(a => {
  a.onclick = () => abre(a.dataset.aba);
  a.onkeydown = e => {
    const lado = {ArrowRight: 1, ArrowLeft: -1}[e.key];
    if (!lado) return;
    e.preventDefault();
    const ordem = valendo(leitura().regime);
    abre(ordem[(ordem.indexOf(atual) + lado + ordem.length) % ordem.length], true);
  };
});
const vaiAoResultado = () => { const r = $('#resultado'); r.scrollIntoView({behavior: calmo() ? 'auto' : 'smooth'}); r.focus({preventScroll: true}); };
$('[data-segue]').onclick = () => {
  const ordem = valendo(leitura().regime), depois = ordem[ordem.indexOf(atual) + 1];
  if (!depois) return vaiAoResultado();
  abre(depois);
  topoDasProvas();
  secoes[depois].querySelector('input:checked, input')?.focus({preventScroll: true});
};

/* ── Palpite para a prova que ainda não aconteceu, com quem fez pontuação parecida antes ── */
let historico;
const palpite = async (serie, acertos) => {
  const alvo = $('[data-palpite]', secoes[serie]);
  if (!alvo) return;
  if (acertos === null) { alvo.hidden = true; return; }
  try { historico ||= await fetch('/static/pesquisa/previsao.json').then(r => r.json()); } catch { return; }
  const ponto = historico[serie - 1]?.pontos[acertos];
  if (!ponto) { alvo.hidden = true; return; }
  const [n, baixo, meio, alto] = ponto;
  const p = document.createElement('p'), b = document.createElement('button'), img = new Image();
  p.append(`De ${n.toLocaleString('pt-BR')} estudantes que acertaram perto de ${acertos} na ${NOMES[serie - 1]}, 8 em cada 10 acertaram `,
    Object.assign(document.createElement('b'), {textContent: `de ${baixo} a ${alto}`}), ' na prova do ano seguinte.');
  Object.assign(b, {type: 'button', className: 'bt bt-2 bt-p', textContent: `Testar com ${meio} acertos`});
  b.onclick = () => { marca(`s${serie}_modo`, 'total'); escreve(campos[`s${serie}_total`], meio); pinta(campos[`s${serie}_total`]); atualiza(); campos[`s${serie}_total`].focus({preventScroll: true}); };
  Object.assign(img, {src: '/static/mp/rosto.svg', alt: ''});
  alvo.className = 'palpite';
  alvo.replaceChildren(img, p, b);
  alvo.hidden = false;
};

/* ── Meta ── */
let alcancou = false;
const respondeMeta = r => {
  const caixa = $('[data-meta-resposta]'), bandeira = $('[data-bandeira]'), {meta} = r;
  const linha = campos.meta.closest('.materia');
  linha.style.setProperty('--tenho', (r.garantidos / 100).toFixed(4));
  linha.style.setProperty('--teto', (r.maximo / 100).toFixed(4));
  bandeira.hidden = !meta;
  if (!meta) { alcancou = false; return caixa.replaceChildren(Object.assign(document.createElement('p'), {textContent: 'Arraste a bandeira ou digite a nota que você quer. A gente mostra quanto falta.'})); }
  bandeira.style.setProperty('--meta', meta);
  const falta = meta - r.garantidos;
  if (falta <= 1e-9) {
    caixa.replaceChildren(frase('Meta alcançada.', falta < -.05 ? ` Você está ${br(-falta)} ${-falta < 2 ? 'ponto' : 'pontos'} acima dela.` : ''));
    if (!alcancou && pronto) { const q = caixa.getBoundingClientRect(); MP.festeja(q.left + Math.min(q.width, 420) / 2, q.top); }
    alcancou = true;
    return;
  }
  alcancou = false;
  if (falta > r.aberto + 1e-9)
    return caixa.replaceChildren(r.completa ? frase(`Faltaram ${br(falta)} pontos.`, ' Mude os acertos de uma matéria para ver o que teria feito diferença.')
      : frase('Essa meta passou do que ainda dá para somar.', ` O máximo agora é ${br(r.maximo)}.`));
  const abertas = r.etapas.filter(e => e.pontos === null).map(e => e.chave);
  const p = frase(`Faltam ${br(falta)} pontos.`);
  if (abertas.length === 1 && abertas[0] === 'red') p.append(` Você precisa de ${curto(falta)} na redação.`);
  else if (abertas.length === 2 && abertas[0] === '3' && abertas[1] === 'red') {
    p.append(' Estes são alguns caminhos até lá:');
    const minimo = !curso || cursoComMinimo() ? c.minimo : 0, lista = document.createElement('ul');
    lista.append(...Nota.caminhos(c, falta, r.regime, [10, 12, 14, 16, 18, 20], minimo).map(({redacao, acertos}) => {
      const li = document.createElement('li'), a = document.createElement('span'), i = document.createElement('i'), b = document.createElement('span');
      a.textContent = `Redação ${redacao}`;
      li.style.setProperty('--v', ((acertos ?? 0) / c.questoes).toFixed(3));
      b.textContent = acertos === null ? 'não alcança' : plural(acertos, 'acerto', 'acertos');
      if (acertos === null) li.className = 'nao';
      li.append(a, i, b);
      return li;
    }));
    return caixa.replaceChildren(p, lista);
  } else if (abertas.length === 1) {
    const n = Math.ceil(falta * c.questoes / c.pesos[r.regime][abertas[0] - 1] - 1e-9);
    p.append(` São ${plural(n, 'acerto', 'acertos')} de 90 na ${NOMES[abertas[0]]}, espalhados pelas matérias.`);
  } else {
    const ritmo = falta / r.aberto, provas = abertas.filter(e => e !== 'red').map(e => NOMES[e]);
    p.append(` É acertar ${Math.ceil(ritmo * 100)}% do que ainda falta: uns ${Math.ceil(ritmo * c.questoes)} de 90 na ${provas.join(' e na ')}` + (abertas.includes('red') ? ` e ${br(ritmo * c.redacao, 0)} na redação.` : '.'));
  }
  caixa.replaceChildren(p);
};
const cursoComMinimo = () => !curso?.lugar || !/^Fatec/.test(curso.lugar);

/* ── Tudo o que muda quando um número muda ── */
const nota = $('[data-nota]'), notaFixa = $('[data-placar-numero]'), corredorNota = $('[data-corredor-nota]');
let pronto = false;
function atualiza() {
  const r = leitura(), pesos = c.pesos[r.regime], preenchida = r.etapas.some(e => e.pontos !== null);
  const partes = Object.fromEntries(r.etapas.map(e => [e.chave, e]));

  /* Pista e placares */
  $$('[data-chao] .pista-parte').forEach((el, i) => el.style.setProperty('--p', (partes[ETAPAS[i]]?.pontos ?? 0).toFixed(2)));
  pista.style.setProperty('--teto', r.maximo.toFixed(2));
  corre(r.garantidos);
  numero(nota, +r.garantidos.toFixed(1), 1);
  numero(notaFixa, +r.garantidos.toFixed(1), 1);
  texto(corredorNota, preenchida ? br(r.garantidos) : '0');
  texto($('[data-placar-texto]'), r.completa || !preenchida ? 'de 100 pontos' : `e ainda valem ${r.aberto}`);
  $('#resultado').toggleAttribute('data-vazio', !preenchida);
  texto($('[data-frase]'), !preenchida ? 'Sua nota aparece aqui' : r.completa ? 'Sua nota estimada' : `Você já tem ${br(r.garantidos)} pontos`);
  texto($('[data-explica]'), !preenchida ? 'Preencha os acertos de uma prova para começar.'
    : r.completa ? 'A Vunesp ajusta as notas antes de somar e não divulga a fórmula. O boletim pode vir um pouco diferente.'
    : `Ainda valem ${r.aberto} pontos. Se acertar tudo que falta, chega a ${br(r.maximo)}.`);
  $$('[data-humor]').forEach(el => el.hidden = (el.dataset.humor === 'festa') !== r.completa);
  $('[data-acoes]').hidden = $('[data-lembrar-bloco]').hidden = !preenchida;
  $('[data-placar-elo]').classList.toggle('pronto', r.completa && pronto);

  /* Cada prova */
  const valores = Nota.valorDoAcerto(c, r.area, r.regime);
  for (const e of ETAPAS) {
    const peso = pesos[e === 'red' ? 3 : e - 1], x = partes[e], aba = abas.find(a => a.dataset.aba === e), linha = $(`[data-parcela="${e}"]`);
    const nome = r.regime === 'eja' && e === '3' ? 'Prova da EJA' : NOMES[e];
    aba.hidden = linha.hidden = !peso;
    if (!peso) { secoes[e].hidden = true; continue; }
    aba.style.setProperty('--w', peso);
    aba.style.setProperty('--v', ((x.pontos ?? 0) / peso).toFixed(4));
    texto($('b', aba), nome);
    const pontos = $('[data-aba-pontos]', aba);
    if (x.pontos === null) texto(pontos, 'vale ' + peso);
    else { const de = document.createElement('small'); de.textContent = ` de ${peso}`; pontos.replaceChildren(br(x.pontos), de); }
    const soma = $('[data-soma]', secoes[e]), resumo = x.pontos === null ? `Vale ${peso} pontos`
      : (x.acertos === null ? '' : `${plural(x.acertos, 'acerto', 'acertos')}, `) + `${br(x.pontos)} de ${peso} pontos`;
    texto(soma, resumo);
    texto($('[data-nome-etapa]', secoes[e]), nome);
    texto($('[data-peso]', secoes[e]), String(peso));
    linha.style.setProperty('--v', ((x.pontos ?? 0) / peso).toFixed(4));
    linha.classList.toggle('falta', x.pontos === null);
    texto($('th', linha), nome);
    texto($('[data-parcela-acertos]', linha), x.acertos === null ? '' : plural(x.acertos, 'acerto', 'acertos'));
    texto($('[data-parcela-pontos]', linha), x.pontos === null ? 'falta' : br(x.pontos));
    texto($('[data-parcela-max]', linha), `de ${peso}`);
  }
  if (secoes[atual].hidden && !partes[atual]) abre(valendo(r.regime)[0]);

  /* Pesos do curso */
  $$('[data-cada]', form).forEach(el => texto(el, r.area ? `, ${br(valores[el.closest('[data-area]').dataset.area], 2)} cada` : ''));
  const maior = Math.max(...Object.values(valores));
  $$('[data-valor-area]').map(li => [valores[li.dataset.valorArea], li]).sort((a, b) => b[0] - a[0]).forEach(([v, li], i) => {
    li.style.setProperty('--v', (v / maior).toFixed(3));
    li.classList.toggle('maior', !!r.area && v === maior);
    texto($('b', li), br(v, 2));
    li.parentElement.children[i] === li || li.parentElement.insertBefore(li, li.parentElement.children[i]);
  });
  texto($('[data-area-frase]'), r.area ? `Na ${r.regime === 'eja' ? 'prova da EJA' : '3ª série'}, para ${c.areas[r.area].nome.toLowerCase()}. O número é quanto cada acerto soma na nota.`
    : 'Escolha o curso ou a área lá em cima para ver os pesos. Sem isso, toda questão vale o mesmo.');
  $$('[data-quadro]').forEach(tr => tr.classList.toggle('aqui', tr.dataset.quadro === r.area));

  /* Mínimo, palpite, meta, relatos */
  const iii = partes[3]?.acertos;
  $('[data-minimo]').hidden = !(iii !== null && iii !== undefined && iii < c.minimo && cursoComMinimo());
  for (const s of [2, 3]) palpite(s, r.regime === 'regular' && marcado(`s${s}_modo`) === 'pendente' ? partes[s - 1]?.acertos ?? null : null);
  respondeMeta(r);
  const relatos = $('[data-relatos]');
  if (relatos) {
    const faixas = JSON.parse(relatos.dataset.relatos), aqui = r.completa ? faixas.findIndex(f => r.garantidos >= f.de && (r.garantidos < f.ate || f.ate === 100)) : -1;
    $$('.faixas li', relatos).forEach((li, i) => li.classList.toggle('aqui', i === aqui));
  }
  $('[data-elo-curso]').href = curso ? '/ofertas/2026/' + curso.id : '/cursos-e-vagas' + (r.area ? '?area=' + r.area : '');
  texto($('[data-elo-nome]'), curso ? 'Ver a disputa de ' + curso.nome : r.area ? `Ver a disputa em ${c.areas[r.area].nome.toLowerCase()}` : 'Ver a disputa dos cursos');
  MP.cartaz?.({titulo: curso ? curso.nome : 'Minha nota no Provão', linha: curso ? curso.lugar : r.completa ? 'Estimativa, matéria por matéria' : 'O que já somei até agora',
    numero: br(r.garantidos), legenda: r.completa ? 'pontos de 100, na minha estimativa' : `pontos, e ainda valem ${r.aberto}`, rodape: 'Calcule a sua, matéria por matéria:', pose: 'corre'});
  mostraFixo();
  if (pronto) guarda();
}
let quadro;
function agenda() { cancelAnimationFrame(quadro); quadro = requestAnimationFrame(atualiza); }

/* ── Guardar: na aba, por padrão; no aparelho, só se a pessoa marcar ── */
const lembrar = $('[data-lembrar]');
let tempo;
/* O resumo serve ao início e aos salvos: a nota agora e como ela ficaria com os pesos de cada área. */
const resumo = () => {
  const l = leitura();
  if (!l.etapas.some(e => e.pontos !== null)) return null;
  return {nota: l.garantidos, maximo: l.maximo, completa: l.completa, meta: l.meta,
    areas: Object.fromEntries(['', ...Object.keys(c.areas)].map(a => [a, Nota.calcular(c, l.series, l.red, l.regime, a || null).garantidos]))};
};
const estado = () => ({v: 2, resumo: resumo(), conclusao: marcado('conclusao'), area: marcado('area'), curso, modos: [1, 2, 3].map(s => marcado(`s${s}_modo`)),
  campos: Object.fromEntries(Object.entries(campos).map(([k, el]) => [k, lido(el)]).filter(([, v]) => v !== null))});
function guarda() {
  clearTimeout(tempo);
  tempo = setTimeout(() => {
    MP.grava(CHAVE, estado(), 'sessionStorage');
    if (lembrar.checked) MP.grava(CHAVE, estado());
  }, 250);
}
lembrar.onchange = () => {
  if (lembrar.checked) { if (MP.grava(CHAVE, estado())) recado('Nota guardada neste aparelho.'); else { lembrar.checked = false; recado('Este navegador bloqueou o armazenamento.'); } }
  else { MP.grava(CHAVE, null); recado('Nota apagada deste aparelho.'); }
};
const restaura = () => {
  const guardado = MP.le(CHAVE), e = MP.le(CHAVE, null, 'sessionStorage') || guardado;
  lembrar.checked = !!guardado;
  if (e?.v !== 2 || typeof e.campos !== 'object') return false;
  const url = new URLSearchParams(location.search);
  if (!url.has('conclusao')) marca('conclusao', e.conclusao);
  if (!curso && !url.has('area')) {
    marca('area', e.area);
    if (/^[0-9a-f]{16}$/.test(e.curso?.id)) escolheCurso({id: e.curso.id, nome: String(e.curso.nome), lugar: String(e.curso.lugar), area: e.area}, true);
  }
  if (Array.isArray(e.modos)) e.modos.forEach((m, i) => marca(`s${i + 1}_modo`, m));
  for (const [k, v] of Object.entries(e.campos)) if (campos[k] && typeof v === 'number' && v >= 0 && v <= +campos[k].dataset.max) escreve(campos[k], v);
  return true;
};

/* ── Curso, área e ano ── */
function escolheCurso(o, quieto) {
  curso = o && {id: o.id, nome: o.nome, lugar: o.lugar};
  $('[data-curso-id]').value = o ? o.id : '';
  texto($('[data-curso-nome]'), o ? o.nome : '');
  texto($('[data-curso-lugar]'), o ? o.lugar : '');
  $('[data-curso-escolhido]').hidden = !o;
  $('[data-curso-busca]').hidden = !!o;
  if (o) marca('area', o.area || '');
  if (quieto) return;
  atualiza();
  if (o) {
    $('[data-curso-troca]').focus({preventScroll: true});
    recado(o.area ? `Pesos de ${c.areas[o.area].nome.toLowerCase()} aplicados.` : 'O edital não deixa clara a área deste curso. A conta usa pesos iguais.');
  }
}
const busca = $('[data-curso-texto]');
MP.sugere(busca, $('[data-sugestoes]', busca.closest('.perfil-busca')), escolheCurso);
busca.addEventListener('keydown', e => { if (e.key === 'Enter') e.preventDefault(); });
$('[data-curso-troca]').onclick = () => { escolheCurso(null); busca.value = ''; busca.focus(); };
form.addEventListener('change', e => {
  if (e.target.name === 'conclusao') {
    /* A prova que ainda não aconteceu fica pendente; a que já aconteceu volta a pedir acertos. */
    const falta = c.aFazer[e.target.value];
    for (const s of [1, 2, 3]) {
      const vazia = daSerie(s) === null;
      if (falta.includes(String(s)) && vazia) marca(`s${s}_modo`, 'pendente');
      else if (!falta.includes(String(s)) && marcado(`s${s}_modo`) === 'pendente') marca(`s${s}_modo`, 'materias');
    }
    atualiza();
    abre(valendo(leitura().regime)[0]);
  } else if (e.target.type === 'radio') atualiza();
});
form.addEventListener('submit', e => { e.preventDefault(); vaiAoResultado(); });
$('[data-limpar]').onclick = () => {
  const antes = estado();
  Object.values(campos).forEach(el => { escreve(el, null); pinta(el); });
  atualiza();
  abre(valendo(leitura().regime)[0]);
  recado('Acertos apagados.', {nome: 'Desfazer', faz: () => { for (const [k, v] of Object.entries(antes.campos)) { escreve(campos[k], v); pinta(campos[k]); } atualiza(); }});
  topoDasProvas();
};

/* ── O placar fixo aparece quando a pista e o resultado estão fora da tela ── */
let vePista = true, veResultado = false;
function mostraFixo() { fixo.classList.toggle('ligado', !vePista && !veResultado && !$('#resultado').hasAttribute('data-vazio')); }
const vigia = (alvo, margem, ve) => new IntersectionObserver(es => { ve(es.at(-1)); mostraFixo(); }, {rootMargin: margem}).observe(alvo);
vigia(pista, '-70px 0px -90px', e => vePista = e.isIntersecting);
vigia($('.placar'), '0px 0px -120px', e => veResultado = e.isIntersecting || e.boundingClientRect.bottom < 0);

/* ── Começo ── */
$('[data-sem-js]').remove();
$$('[data-so-js], [data-abas], [data-fim], [data-curso-troca]').forEach(el => el.hidden = false);
const doServidor = Object.values(campos).some(el => el.value);
if (!doServidor) restaura();
Object.values(campos).forEach(pinta);
const primeira = leitura();
abre(valendo(primeira.regime).find(e => primeira.etapas.find(x => x.chave === e).pontos === null) || valendo(primeira.regime)[0]);
atualiza();
pronto = true;
})();
