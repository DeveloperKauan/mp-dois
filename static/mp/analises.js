/* Comparar acertos: tudo acontece no aparelho, com os totais públicos de cada turma. */
(() => {
'use strict';
const {$, $$, calmo, le, pose} = MP, {lido, escreve, pinta} = MP.raia;
const form = $('[data-comparador]');
if (!form) return;
const provas = JSON.parse($('[data-provas]', form).textContent);
const campo = $('#acertos'), serie = $('#serie'), ano = $('#ano');
const morro = $('[data-morro]'), nuno = $('[data-nuno]', morro), balao = $('[data-nuno-nota]', morro), secao = $('[data-cem]'), pelotao = $('[data-pelotao]');
const materias = $$('[data-materia]', form).map(linha => ({linha, chave: linha.dataset.materia, campo: $('input', linha)}));
const br = (v, casas = 0) => v.toLocaleString('pt-BR', {minimumFractionDigits: casas, maximumFractionDigits: casas});
const texto = (s, t) => { const el = $(`[data-${s}]`, document); if (el) el.textContent = t; };
$$('[data-so-js]').forEach(el => el.hidden = false);
const prova = () => provas[ano.value][serie.value];

/* Quantos ficaram abaixo, empataram e ficaram acima a cada 100, somando sempre 100. */
const aCadaCem = (hist, n) => {
  const total = hist.reduce((s, x) => s + x, 0), abaixo = hist.slice(0, n).reduce((s, x) => s + x, 0);
  const exatos = [abaixo, hist[n], total - abaixo - hist[n]].map(x => 100 * x / total), cem = exatos.map(Math.floor);
  [0, 1, 2].sort((a, b) => (cem[a] - exatos[a]) - (cem[b] - exatos[b])).slice(0, 100 - cem[0] - cem[1] - cem[2]).forEach(i => cem[i]++);
  return cem;
};

/* ── O Nuno sobe o morro seguindo o contorno da turma ── */
let onde = parseFloat(morro.style.getPropertyValue('--p')) || 0, quadro, parou;
const altura = p => {
  const h = prova().hist, pico = Math.max(...h), x = p / 100 * (h.length - 1), i = Math.floor(x);
  return (h[i] + ((h[i + 1] ?? h[i]) - h[i]) * (x - i)) / pico;
};
const poe = p => {
  onde = p;
  morro.style.setProperty('--p', p.toFixed(2));
  morro.style.setProperty('--y', altura(p).toFixed(3));
};
const corre = (sim, tras) => {
  nuno.classList.toggle('vira', sim && tras);
  pose($('svg', nuno), sim ? 'corre' : 'parado');
};
function anda(ate) {
  cancelAnimationFrame(quadro);
  clearTimeout(parou);
  const de = onde, falta = ate - de;
  if (calmo() || Math.abs(falta) < .05) { poe(ate); return corre(false); }
  corre(true, falta < 0);
  if ($('.puxando .morro') || Math.abs(falta) < 3) { poe(ate); parou = setTimeout(corre, 260, false); return; }
  const inicio = performance.now(), dura = Math.min(1300, 380 + Math.abs(falta) * 16);
  const passo = t => {
    const f = Math.min(1, (t - inicio) / dura), q = f < .5 ? 2 * f * f : 1 - (2 - 2 * f) ** 2 / 2;
    poe(de + falta * q);
    if (f < 1) quadro = requestAnimationFrame(passo); else corre(false);
  };
  quadro = requestAnimationFrame(passo);
}

/* ── 100 carinhas ── */
pelotao.replaceChildren(...Array.from({length: 100}, (_, i) => { const f = document.createElement('i'); f.style.setProperty('--i', i); return f; }));
pelotao.classList.add('turma');
const carinhas = [...pelotao.children];
let festejou = false;

function total() {
  const n = lido(campo), d = prova(), tem = n !== null && n <= d.limite;
  balao.hidden = !tem;
  balao.textContent = tem ? n : '';
  anda(tem ? 100 * n / d.limite : 0);
  $('[data-dica]').hidden = tem;
  const titulo = $('[data-titulo]');
  if (!tem) {
    titulo.textContent = 'Quantos alunos ficaram atrás de você?';
    secao.hidden = true;
    secao.classList.remove('chegou');
    return;
  }
  const cem = aCadaCem(d.hist, n);
  if (cem[0] < 10) titulo.textContent = 'Dá para subir esse morro';
  else {
    const b = document.createElement('b');
    b.textContent = cem[0];
    titulo.replaceChildren('Você ficou na frente de ', b, ' de cada 100 alunos');
  }
  carinhas.forEach((f, i) => f.style.setProperty('--cor-gente', i < cem[0] ? 'var(--pista)' : i < cem[0] + cem[1] ? 'var(--tinta)' : '#dfbfaf'));
  cem.forEach((v, i) => $(`[data-parte="${i}"]`).textContent = v);
  if (secao.hidden) { secao.hidden = false; secao.classList.add('chegou'); setTimeout(() => secao.classList.remove('chegou'), 1500); }
  clearTimeout(total.fala);
  total.fala = setTimeout(() => texto('fala', `Com ${n} acertos, ${cem[0]} de cada 100 alunos da ${serie.value}ª série de ${ano.value} acertaram menos que você.`), 700);
  if (cem[0] >= 90 && !festejou) { festejou = true; setTimeout(() => { const r = nuno.getBoundingClientRect(); MP.festeja(r.left + r.width / 2, r.top + r.height / 3); }, 900); }
  MP.cartaz?.({titulo: `${n} acertos no Provão`, linha: `Prova da ${serie.value}ª série, turma de ${ano.value}`, numero: String(cem[0]), legenda: 'de cada 100 ficaram atrás de mim',
    pessoas: cem[0], turma: true, rodape: 'Compare os seus acertos:', pose: cem[0] >= 75 ? 'festa' : 'corre'});
}

/* ── Matéria por matéria ── */
function porMateria() {
  const d = prova(), lugares = [];
  for (const {linha, chave, campo: c} of materias) {
    const m = d.medias.find(x => x.chave === chave), p = $('[data-lugar]', linha), n = m && lido(c);
    p.replaceChildren();
    if (!m || n === null) continue;
    const cem = aCadaCem(m.hist, n), b = document.createElement('b'), folga = n - m.media;
    b.textContent = cem[0];
    p.append('Na frente de ', b, ` de cada 100 alunos. ${Math.abs(folga) < .5 ? 'Bem na média.' : `${Math.abs(folga).toLocaleString('pt-BR', {maximumFractionDigits: 1})} ${folga > 0 ? 'acima' : 'abaixo'} da média.`}`);
    p.classList.toggle('acima', folga > 0);
    lugares.push({nome: m.nome, cem: cem[0], sobra: m.itens - n});
  }
  const resumo = $('[data-resumo]');
  resumo.hidden = lugares.length < 3;
  if (resumo.hidden) return;
  lugares.sort((a, b) => b.cem - a.cem);
  const melhor = lugares[0], treino = [...lugares].sort((a, b) => a.cem - b.cem || b.sobra - a.sobra)[0];
  $('[data-resumo-texto]').textContent = `Seu ponto forte é ${melhor.nome}: na frente de ${melhor.cem} de cada 100. Onde você mais pode crescer é ${treino.nome}.`;
  $('[data-resumo-elo]').textContent = `Treinar ${treino.nome}`;
  $('[data-resumo-elo]').href = '/estudar#materias';
}
/* Todas as matérias preenchidas: o total é a soma delas. */
const soma = () => {
  const vistas = materias.filter(m => !m.linha.hidden).map(m => lido(m.campo));
  if (vistas.some(v => v === null)) return;
  escreve(campo, vistas.reduce((s, v) => s + v, 0));
  pinta(campo);
  total();
};

function trocaProva() {
  const d = prova();
  campo.dataset.max = d.limite;
  if (lido(campo) !== null && +campo.value > d.limite) escreve(campo, d.limite);
  $$('.morro svg:not(.nuno) path').forEach(p => p.setAttribute('d', d.contorno));
  morro.classList.remove('nasce'); void morro.offsetWidth; morro.classList.add('nasce');
  $('[data-meio]').style.setProperty('--x', 100 * d.quartis[1] / d.limite);
  $('[data-regua]').replaceChildren(...Array.from({length: Math.floor(d.limite / 10) + 1}, (_, k) => {
    const s = document.createElement('span');
    s.textContent = k * 10;
    s.style.setProperty('--x', 1000 * k / d.limite);
    return s;
  }));
  texto('mediana', d.quartis[1]); texto('total', br(d.total)); texto('limite', d.limite);
  $('[data-fora]').hidden = !d.fora.length;
  texto('fora-texto', d.fora.map(f => `${f.nome} conta ${f.contam} das ${f.itens} questões`).join(' e '));
  for (const {linha, chave, campo: c} of materias) {
    const m = d.medias.find(x => x.chave === chave);
    linha.hidden = !m;
    if (!m) continue;
    c.dataset.max = m.itens;
    if (lido(c) !== null && +c.value > m.itens) escreve(c, m.itens);
    linha.style.setProperty('--itens', m.itens);
    linha.style.setProperty('--m', (m.media / m.itens).toFixed(3));
    $('[data-media]', linha).textContent = `média ${br(m.media, 1)} de ${m.itens}`;
    pinta(c);
  }
  total();
  porMateria();
}

MP.raia(campo, total, {pista: morro, folga: 0});
for (const m of materias) MP.raia(m.campo, () => { porMateria(); soma(); }, {pista: $('.pistinha', m.linha), segue: () => {
  const vistas = materias.filter(x => !x.linha.hidden);
  vistas[vistas.indexOf(m) + 1]?.campo.focus();
}});
serie.onchange = ano.onchange = trocaProva;
form.addEventListener('submit', e => { e.preventDefault(); total(); });

/* ── O que a pessoa já colocou na calculadora serve aqui também ── */
const conta = le('mp.nota.v2', null, 'sessionStorage') || le('mp.nota.v2'), c = conta?.v === 2 && conta.campos || {};
const daConta = n => {
  const certos = Object.fromEntries(materias.map(m => [m.chave, c[`s${n}_${m.chave}`]]).filter(([, v]) => Number.isInteger(v)));
  const todos = c[`s${n}_total`], por = Object.values(certos);
  return por.length ? {certos, total: por.reduce((s, v) => s + v, 0)} : Number.isInteger(todos) ? {certos, total: todos} : null;
};
const puxa = () => {
  const d = daConta(serie.value);
  $('[data-veio]').hidden = !d;
  if (!d) return;
  for (const m of materias) {
    const v = d.certos[m.chave];
    escreve(m.campo, v === undefined ? null : Math.min(v, +m.campo.dataset.max));
  }
  escreve(campo, Math.min(d.total, prova().limite));
};
if (!campo.value) {
  const n = [3, 2, 1].find(daConta);
  if (n) { serie.value = n; trocaProva(); puxa(); trocaProva(); serie.onchange = () => { trocaProva(); if (!$('[data-veio]').hidden || daConta(serie.value)) { puxa(); trocaProva(); } }; }
}
$('[data-limpa]').onclick = () => {
  escreve(campo, null);
  materias.forEach(m => { escreve(m.campo, null); pinta(m.campo); });
  $('[data-veio]').hidden = true;
  serie.onchange = trocaProva;
  total(); porMateria();
  campo.focus();
};
if (campo.value) { pinta(campo); total(); }
})();
