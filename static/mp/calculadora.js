/* Calculadora por matéria, uma prova por vez. A conta roda aqui; nada do que a pessoa digita sai do navegador. */
(() => {
'use strict';
const {$, $$, alvo, calmo, humor, numero, recado} = window.MP, Nota = window.Nota;
const form = $('[data-calculadora]');
if (!form) return;
const c = JSON.parse($('[data-contrato]', form).textContent);
const CHAVE = 'mp.nota.v2', PROVAS = ['1', '2', '3', 'red'], ORDEM = ['curso', ...PROVAS, 'resultado'];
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
const {lido, escreve, pinta} = MP.raia, aMeta = $('[data-meta]');
for (const el of Object.values(campos)) MP.raia(el, agenda, {segue: () => {
  const visiveis = Object.values(campos).filter(x => x.offsetParent && x.name !== 'meta'), proximo = visiveis[visiveis.indexOf(el) + 1];
  if (el.name === 'meta') return el.blur();
  if (proximo) proximo.focus(); else { el.blur(); segue(); }
}});

/* ── Leitura do formulário ── */
const daSerie = s => {
  const modo = marcado(`s${s}_modo`);
  if (modo === 'pendente') return null;
  if (modo === 'total') return lido(campos[`s${s}_total`]);
  const acertos = Object.fromEntries(Object.keys(c.itens[s]).map(m => [m, lido(campos[`s${s}_${m}`])]));
  return Object.values(acertos).every(v => v === null) ? null : Object.fromEntries(Object.entries(acertos).map(([m, v]) => [m, v ?? 0]));
};
let curso = $('[data-curso-id]').value ? {id: $('[data-curso-id]').value, nome: $('[data-curso-nome]').textContent, lugar: $('[data-curso-lugar]').textContent} : null;
const regimeDe = () => marcado('conclusao') === 'eja' ? 'eja' : 'regular';
const leitura = () => {
  const conclusao = marcado('conclusao') || '2026', regime = regimeDe(), area = marcado('area') || null;
  const series = {1: daSerie(1), 2: daSerie(2), 3: daSerie(3)}, red = lido(campos.red);
  return {conclusao, regime, area, series, red, meta: lido(campos.meta), ...Nota.calcular(c, series, red, regime, area)};
};
const feitas = r => r.etapas.filter(e => e.pontos !== null).length;
const nomeDaProva = (e, regime) => regime === 'eja' && e === '3' ? 'prova da EJA' : NOMES[e];
const valendo = regime => PROVAS.filter(e => c.pesos[regime][e === 'red' ? 3 : e - 1]);
const passos = () => ['curso', ...valendo(regimeDe()), 'resultado'];

/* ── Um passo por tela ── */
const trilha = MP.trilha($('[data-trilha]')), telas = Object.fromEntries(ORDEM.map(p => [p, $$(`[data-etapa="${p}"]`, form)]));
const anda = $('[data-anda]'), topo = () => parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--topo')) || 60;
let atual = null, pronto = false;

const rotulos = () => {
  const ordem = passos(), i = ordem.indexOf(atual), depois = ordem[i + 1], r = leitura();
  $('[data-volta]').hidden = i < 1;
  anda.hidden = atual === 'resultado';
  texto($('[data-segue]'), depois === 'resultado' ? 'Ver minha nota' : 'Continuar');
  $('[data-mini]').hidden = !feitas(r);
};
/* A tela nova entra pelo lado para onde a pessoa está indo. */
function vai(passo, {historia = true, rola = true, foca = true} = {}) {
  const ordem = passos();
  if (!ordem.includes(passo)) passo = ordem[1];
  if (passo === 'resultado' && !feitas(leitura())) {
    recado('Marque os acertos de uma prova para ver a sua nota.');
    if (atual) return;
    passo = 'curso';
  }
  if (passo === atual) return;
  const antes = atual, lado = Math.sign(ORDEM.indexOf(passo) - ORDEM.indexOf(antes)) || 1;
  atual = passo;
  if (historia) history.pushState({passo}, '');
  const troca = () => {
    for (const p of ORDEM) for (const el of telas[p]) el.hidden = p !== passo;
    form.dataset.passo = passo;
    document.documentElement.classList.toggle('em-passos', passo !== 'resultado');
    document.documentElement.classList.toggle('no-meio', passo !== 'resultado' && passo !== 'curso');
    rotulos();
    if (rola) {
      /* na nota, o placar encosta no topo; nas provas, a trilha fica à vista */
      const nota = passo === 'resultado', y = (nota ? telas.resultado[0] : $('[data-trilha]')).getBoundingClientRect().top + scrollY - topo() - (nota ? 0 : 6);
      if (nota || scrollY > y) scrollTo({top: y, behavior: 'instant'});
    }
    if (passo === 'resultado') {
      chega();
      MP.contar?.('resultado');
    }
    if (foca) $('h2', telas[passo][0])?.focus({preventScroll: true});
  };
  if (!antes || calmo()) { troca(); trilha.vai(passo); return; }
  const some = telas[antes].map(el => el.animate({opacity: [1, 0], transform: ['none', `translateX(${-lado * 36}px)`]}, {duration: 130, easing: 'ease-in', fill: 'forwards'}));
  some[0].finished.catch(() => {}).then(() => {
    if (atual !== passo) return;
    troca();
    some.forEach(a => a.cancel());
    for (const el of telas[passo]) el.animate({opacity: [0, 1], transform: [`translateX(${lado * 70}px)`, 'none']}, {duration: 420, easing: 'cubic-bezier(.2,.8,.2,1)'});
    trilha.vai(passo);
  });
}
function segue() { const ordem = passos(); vai(ordem[Math.min(ordem.length - 1, ordem.indexOf(atual) + 1)]); }
$('[data-segue]').onclick = segue;
$('[data-volta]').onclick = () => { const ordem = passos(); vai(ordem[Math.max(0, ordem.indexOf(atual) - 1)]); };
for (const p of trilha.paradas) p.onclick = e => { e.preventDefault(); vai(p.dataset.passo); };
for (const a of $$('[data-vai]')) a.onclick = e => { e.preventDefault(); vai(a.dataset.vai); };
addEventListener('popstate', e => { if (e.state?.passo) vai(e.state.passo, {historia: false}); });

/* ── A nota chega: o anel se enche uma prova por vez, e o número sobe junto ── */
const aneis = $$('[data-anel]', form), anelDaNota = $('.placar-anel [data-anel]'), cerebro = $('[data-cerebro] svg'), notas = $$('[data-nota]');
let chegando;
const poeNota = r => {
  const partes = r.etapas.map(e => ({e: e.chave, de: e.maximo, p: e.pontos}));
  for (const a of aneis) MP.anel(a, partes);
  aMeta.style.setProperty('--teto', (r.maximo / 100).toFixed(4));
  aMeta.style.setProperty('--nota', (r.garantidos / 100).toFixed(4));
};
function chega() {
  const r = leitura(), n = $('[data-nota]', anelDaNota);
  poeNota(r);
  if (calmo()) return;
  chegando = true;
  humor(cerebro, 'pensa');
  aMeta.style.setProperty('--nota', 0);
  n.dataset.valor = 0;
  numero(n, 0, 1);
  setTimeout(() => { numero(n, +leitura().garantidos.toFixed(1), 1, 1250); poeNota(leitura()); }, 140);
  MP.anelEntra(anelDaNota, () => {
    chegando = false;
    const agora = leitura();
    humor(cerebro, agora.completa ? 'oculos' : 'feliz');
    if (agora.meta && agora.garantidos >= agora.meta) { const q = anelDaNota.getBoundingClientRect(); MP.festeja(q.left + q.width / 2, q.top + q.height * .4); }
  });
}

/* ── Palpite para a prova que ainda não aconteceu, com quem fez pontuação parecida antes ── */
let historico;
const palpite = async (serie, acertos) => {
  const caixa = $('[data-palpite]', telas[serie][0]);
  if (acertos === null) { caixa.hidden = true; return; }
  try { historico ||= await fetch('/static/pesquisa/previsao.json').then(r => r.json()); } catch { return; }
  const ponto = historico[serie - 1]?.pontos[acertos];
  caixa.hidden = !ponto;
  if (!ponto) return;
  const [n, baixo, meio, alto] = ponto, b = $('button', caixa);
  $('p', caixa).replaceChildren(`De ${n.toLocaleString('pt-BR')} estudantes que acertaram perto de ${acertos} na ${NOMES[serie - 1]}, 8 em cada 10 acertaram `,
    Object.assign(document.createElement('b'), {textContent: `de ${baixo} a ${alto}`}), ' na prova do ano seguinte.');
  b.textContent = `Testar com ${meio} acertos`;
  b.onclick = () => { marca(`s${serie}_modo`, 'total'); escreve(campos[`s${serie}_total`], meio); pinta(campos[`s${serie}_total`]); atualiza(); };
};

/* ── Meta: o botão da barra é aonde a pessoa quer chegar ── */
let alcancou = false;
const respondeMeta = r => {
  const caixa = $('[data-meta-resposta]'), {meta} = r;
  if (!meta) { alcancou = false; return caixa.replaceChildren(Object.assign(document.createElement('p'), {textContent: 'Arraste a barra ou digite a nota que você quer. A gente mostra quanto falta.'})); }
  const falta = meta - r.garantidos;
  if (falta <= 1e-9) {
    caixa.replaceChildren(frase('Meta alcançada.', falta < -.05 ? ` Você está ${br(-falta)} ${-falta < 2 ? 'ponto' : 'pontos'} acima dela.` : ''));
    if (!alcancou && pronto && atual === 'resultado' && !chegando) { const q = campos.meta.getBoundingClientRect(); MP.festeja(q.left + q.width / 2, q.top); }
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
    p.append(` Estes são alguns caminhos, com os acertos na ${nomeDaProva('3', r.regime)}:`);
    const minimo = cursoComMinimo() ? c.minimo : 0, lista = document.createElement('ul');
    lista.append(...Nota.caminhos(c, falta, r.regime, [10, 12, 14, 16, 18, 20], minimo).map(({redacao, acertos}) => {
      const li = document.createElement('li'), a = document.createElement('span'), i = document.createElement('i'), b = document.createElement('span');
      a.textContent = `Redação ${redacao}`;
      li.style.setProperty('--v', ((acertos ?? 0) / c.questoes).toFixed(3));
      b.textContent = acertos === null ? 'não alcança' : plural(acertos, 'acerto', 'acertos');
      if (acertos === null) li.className = 'nao';
      i.className = 'nivel';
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

/* ── O que o Cérebro conta em cada prova ── */
const AREAS = {linguagens: 'português e inglês', matematica: 'matemática', natureza: 'física, química e biologia', humanas: 'as matérias de humanas'};
const dica = (e, r, valores) => {
  if (e === 'red') return r.regime === 'eja' ? 'Ela vale até 20 pontos e entra inteira na soma.' : 'Ela vale até 20 pontos e entra inteira na soma. Só escreve quem está terminando a escola.';
  if (e !== '3') {
    const ano = (+r.conclusao || 2026) - 3 + +e;
    return `${c.aFazer[r.conclusao]?.includes(e) ? 'Vai ser' : 'Foi'} a prova de ${ano}. Cada acerto soma ${br(c.pesos[r.regime][e - 1] / c.questoes, 2)} ponto, de qualquer matéria.`;
  }
  if (!r.area) return `Sem o curso, cada acerto soma ${br(valores.linguagens, 2)} ponto. Escolha o curso no primeiro passo para usar os pesos dele.`;
  const maior = Math.max(...Object.values(valores)), fortes = Object.keys(valores).filter(a => valores[a] > maior - 1e-9);
  const quem = curso ? curso.nome.split(',')[0] : c.areas[r.area].nome;
  return `Para ${quem}, o que mais soma é ${fortes.map(a => AREAS[a]).join(' e ')}: ${br(maior, 2)} ponto por acerto.`;
};

/* ── Tudo o que muda quando um número muda ── */
function atualiza() {
  const r = leitura(), pesos = c.pesos[r.regime], quantas = feitas(r), partes = Object.fromEntries(r.etapas.map(e => [e.chave, e]));
  const garantidos = +r.garantidos.toFixed(1);
  if (!chegando) { poeNota(r); for (const el of notas) numero(el, garantidos, 1); }
  numero($('[data-mini-numero]'), garantidos, 1);
  texto($('[data-mini-texto]'), r.completa ? 'de 100 pontos' : `${r.aberto} em aberto`);
  texto($('[data-frase]'), r.completa ? 'Sua nota estimada' : `Você já tem ${br(r.garantidos)} pontos`);
  texto($('[data-explica]'), r.completa ? 'A Vunesp ajusta as notas antes de somar e não divulga a fórmula. O boletim pode vir um pouco diferente.'
    : `Ainda valem ${r.aberto} pontos. Se acertar tudo que falta, chega a ${br(r.maximo)}.`);
  const nome = curso?.nome.split(/[,(]/)[0].trim();
  texto($('[data-pergunta]'), nome ? `Será que dá para ${nome}? Pergunte para quem já entrou.` : 'Quer saber o que dá para fazer com essa nota? Pergunte para quem já entrou.');
  /* a mensagem fala do curso desta conta, não do que ficou guardado antes */
  $('.placar [data-abre=levar]').dataset.curso = JSON.stringify(curso && {...curso, area: r.area || ''});
  $('[data-guarda]').hidden = !quantas;
  $('[data-mini]').hidden = !quantas;

  /* Cada prova: a parada da trilha, a dica e a linha da soma */
  const valores = Nota.valorDoAcerto(c, r.area, r.regime);
  trilha.mostra(passos());
  trilha.marca('curso', !!(curso || r.area));
  trilha.marca('resultado', false, quantas ? br(r.garantidos) : '');
  for (const e of PROVAS) {
    const peso = pesos[e === 'red' ? 3 : e - 1], x = partes[e], linhas = $$(`[data-parcela="${e}"]`);
    linhas.forEach(l => l.hidden = !peso);
    if (!peso) continue;
    trilha.marca(e, x.pontos !== null, x.pontos === null ? '' : br(x.pontos));
    for (const linha of linhas) {
      texto($('[data-parcela-nome]', linha), r.regime === 'eja' && e === '3' ? 'Prova da EJA' : NOMES[e]);
      texto($('[data-parcela-pontos]', linha), x.pontos === null ? '' : br(x.pontos));
      texto($('[data-parcela-max]', linha), `${x.pontos === null ? 'vale' : 'de'} ${peso}`);
      texto($('[data-parcela-acertos]', linha), x.acertos === null ? '' : plural(x.acertos, 'acerto', 'acertos'));
    }
    texto($('[data-dica]', telas[e][0]), dica(e, r, valores));
    texto($('[data-nome-etapa]', telas[e][0]), nomeDaProva(e, r.regime));
    texto($('[data-peso]', telas[e][0]), String(peso));
  }
  texto($('b', trilha.paradas.find(p => p.dataset.passo === '3')), r.regime === 'eja' ? 'EJA' : NOMES[3]);

  /* Pesos do curso */
  const maior = Math.max(...Object.values(valores));
  $$('[data-cada]', form).forEach(el => {
    const v = valores[el.closest('[data-area]').dataset.area];
    texto(el, r.area ? `${br(v, 2)} cada` : '');
    el.classList.toggle('vale-mais', !!r.area && v > maior - 1e-9);
  });
  $$('[data-valor-area]').map(li => [valores[li.dataset.valorArea], li]).sort((a, b) => b[0] - a[0]).forEach(([v, li], i) => {
    li.style.setProperty('--v', (v / maior).toFixed(3));
    texto($('b', li), br(v, 2));
    li.parentElement.children[i] === li || li.parentElement.insertBefore(li, li.parentElement.children[i]);
  });
  texto($('[data-area-frase]'), r.area ? `Na ${nomeDaProva('3', r.regime)}, para ${c.areas[r.area].nome.toLowerCase()}. O número é quanto cada acerto soma na nota.`
    : 'Escolha o curso ou a área no primeiro passo para ver os pesos. Sem isso, toda questão vale o mesmo.');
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
    numero: br(r.garantidos), legenda: 'de 100 pontos', rodape: 'Estime a sua, matéria por matéria', anel: r.etapas.map(e => ({e: e.chave, nome: r.regime === 'eja' && e.chave === '3' ? 'Prova da EJA' : NOMES[e.chave], de: e.maximo, p: e.pontos}))});
  if (pronto) guarda();
}
let quadro;
function agenda(el) {
  if (el && el.name !== 'meta') MP.contar?.('iniciou');
  cancelAnimationFrame(quadro);
  quadro = requestAnimationFrame(atualiza);
}

/* ── Guardar: na aba, por padrão; no aparelho, só se a pessoa marcar ── */
const lembrar = $('[data-lembrar]');
let tempo;
/* O resumo serve ao painel e aos salvos: a nota agora, de onde ela veio e como ficaria com os pesos de cada área. */
const resumo = () => {
  const l = leitura();
  if (!feitas(l)) return null;
  return {nota: l.garantidos, maximo: l.maximo, completa: l.completa, meta: l.meta, regime: l.regime,
    partes: l.etapas.map(e => ({e: e.chave, de: e.maximo, p: e.pontos})),
    areas: Object.fromEntries(['', ...Object.keys(c.areas)].map(a => [a, Nota.calcular(c, l.series, l.red, l.regime, a || null).garantidos]))};
};
const estado = () => ({v: 2, resumo: resumo(), conclusao: marcado('conclusao'), area: marcado('area'), curso, modos: [1, 2, 3].map(s => marcado(`s${s}_modo`)),
  campos: Object.fromEntries(Object.entries(campos).map(([k, el]) => [k, lido(el)]).filter(([, v]) => v !== null))});
function guarda() {
  clearTimeout(tempo);
  tempo = setTimeout(() => {
    MP.grava(CHAVE, estado(), 'sessionStorage');
    if (lembrar.checked) MP.grava(CHAVE, estado());
    document.dispatchEvent(new CustomEvent('mp-nota'));
  }, 250);
}
lembrar.onchange = () => {
  if (lembrar.checked) { if (MP.grava(CHAVE, estado())) recado('Nota guardada neste aparelho.'); else { lembrar.checked = false; recado('Este navegador bloqueou o armazenamento.'); } }
  else { MP.grava(CHAVE, null); recado('Nota apagada deste aparelho.'); }
};
const restaura = () => {
  const guardado = MP.le(CHAVE), e = MP.le(CHAVE, null, 'sessionStorage') || guardado;
  lembrar.checked = !!guardado;
  if (e?.v !== 2 || typeof e.campos !== 'object') return;
  const url = new URLSearchParams(location.search);
  if (!url.has('conclusao')) marca('conclusao', e.conclusao);
  if (!curso && !url.has('area')) {
    marca('area', e.area);
    if (/^[0-9a-f]{16}$/.test(e.curso?.id)) escolheCurso({id: e.curso.id, nome: String(e.curso.nome), lugar: String(e.curso.lugar), area: e.area}, true);
  }
  if (Array.isArray(e.modos)) e.modos.forEach((m, i) => marca(`s${i + 1}_modo`, m));
  for (const [k, v] of Object.entries(e.campos)) if (campos[k] && typeof v === 'number' && v >= 0 && v <= +campos[k].dataset.max) escreve(campos[k], v);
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
  if (!o) return;
  recado(o.area ? `Pesos de ${c.areas[o.area].nome.toLowerCase()} aplicados.` : 'O edital não deixa clara a área deste curso. A conta usa pesos iguais.');
  if (!alvo.le()) alvo.define(o, true);
}
const busca = $('[data-curso-texto]');
MP.sugere(busca, $('[data-sugestoes]', busca.closest('.passo-busca')), o => { busca.blur(); escolheCurso(o); });
busca.addEventListener('keydown', e => { if (e.key === 'Enter') e.preventDefault(); });
$('[data-curso-troca]').onclick = () => { escolheCurso(null); busca.value = ''; busca.focus(); };
/* "Meu curso", no topo, também vale aqui. */
document.addEventListener('mp-curso', e => { if (e.detail && e.detail.id !== curso?.id) escolheCurso(e.detail); });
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
    trilha.vai(atual);
  } else if (e.target.type === 'radio') atualiza();
});
form.addEventListener('submit', e => { e.preventDefault(); vai('resultado'); });
$('[data-limpar]').onclick = () => {
  const antes = estado();
  Object.values(campos).forEach(el => { escreve(el, null); pinta(el); });
  atualiza();
  vai(passos()[1]);
  recado('Acertos apagados.', {nome: 'Desfazer', faz: () => { for (const [k, v] of Object.entries(antes.campos)) { escreve(campos[k], v); pinta(campos[k]); } atualiza(); }});
};

/* ── Começo: a pessoa cai no primeiro passo que ainda falta ── */
$('[data-sem-js]').remove();
$$('[data-so-js], [data-curso-troca]').forEach(el => el.hidden = false);
if (!Object.values(campos).some(el => el.value)) restaura();
if (!curso && !marcado('area') && alvo.le()) escolheCurso(alvo.le(), true);
Object.values(campos).forEach(pinta);
atualiza();
{
  const r = leitura(), semPontos = r.etapas.filter(e => e.pontos === null && marcado(`s${e.chave}_modo`) !== 'pendente').map(e => e.chave);
  const pedido = {'#resultado': 'resultado', '#acertos': passos()[1]}[location.hash] || /^#etapa-(\w+)$/.exec(location.hash)?.[1];
  const primeiro = pedido && ORDEM.includes(pedido) && (pedido !== 'resultado' || feitas(r)) ? pedido
    : history.state?.passo && ORDEM.includes(history.state.passo) ? history.state.passo
    : feitas(r) ? semPontos.find(e => e !== 'red') || (semPontos.includes('red') && c.aFazer[r.conclusao].includes('red') === false ? 'red' : 'resultado')
    : curso ? passos()[1] : 'curso';
  vai(primeiro, {historia: false, rola: false, foca: false});
  history.replaceState({...history.state, passo: atual}, '');
}
pronto = true;
/* O cartão da página inicial entrega só os acertos. A conta deles já fica guardada para as outras telas. */
if (feitas(leitura()) && !MP.nota()) guarda();
})();
