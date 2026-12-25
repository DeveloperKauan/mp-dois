/* Cartaz para compartilhar: desenhado no navegador com os mesmos desenhos da página. Nada é enviado. */
(() => {
'use strict';
const {$, recado} = window.MP;
const tela = $('[data-cartaz]');
if (!tela) return;
const C = {pista: '#d90a0a', papel: '#fffaf4', tinta: '#1a1210', apagado: '#6a5850', vazio: '#ecdccd'};
const PARTES = {1: '#f7b500', 2: '#ff511c', 3: '#a30a10', red: C.tinta};
const L = tela.width, A = tela.height, M = 72, PE = 104;
const titulo = tam => `italic 900 ${tam}px Montserrat`, texto = (tam, peso = 700) => `${peso} ${tam}px Jakarta`;

/* Um SVG da página vira imagem, com o rosto que está no CSS e sem os movimentos. */
let regras;
async function figura(svg, largura) {
  regras ||= fetch($('link[href*="nuno.css"]').href).then(r => r.text()).then(t => t.split('@media')[0]);
  const css = await regras, copia = svg.cloneNode(true), [x, y, w, h] = svg.getAttribute('viewBox').split(' ').map(Number);
  const estilo = document.createElementNS('http://www.w3.org/2000/svg', 'style'), escala = largura / w;
  copia.setAttribute('xmlns', 'http://www.w3.org/2000/svg');
  copia.setAttribute('viewBox', `${x} ${y - 20} ${w + 20} ${h + 40}`);
  copia.setAttribute('width', (w + 20) * escala);
  copia.setAttribute('height', (h + 40) * escala);
  /* a fonte da página não chega à imagem: estes textos são escritos no cartaz */
  copia.querySelectorAll('text').forEach(t => t.remove());
  estilo.textContent = css;
  copia.prepend(estilo);
  const img = new Image();
  img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(new XMLSerializer().serializeToString(copia));
  await img.decode();
  return {img, desenha: (ctx, px, py) => ctx.drawImage(img, px, py - 20 * escala)};
}
function linhas(ctx, frase, largura) {
  const saida = [''];
  for (const p of frase.split(' ')) {
    const teste = (saida.at(-1) + ' ' + p).trim();
    if (ctx.measureText(teste).width > largura && saida.at(-1)) saida.push(p); else saida[saida.length - 1] = teste;
  }
  return saida;
}
const escreve = (ctx, fonte, cor, espaco = 0) => { ctx.font = fonte; ctx.fillStyle = cor; ctx.letterSpacing = espaco + 'px'; };

/* Título e lugar. Devolve onde o bloco termina. */
function cabeca(ctx, d) {
  let tam = 112, nome;
  do { tam -= 4; escreve(ctx, titulo(tam), C.tinta, -tam * .035); nome = linhas(ctx, d.titulo, L - M * 2); }
  while (tam > 40 && (nome.length > 2 || nome.length * tam > 150));
  let y = M + tam * .74;
  nome.forEach((l, i) => ctx.fillText(l, M, y + i * tam * .98));
  y += (nome.length - 1) * tam * .98 + 56;
  escreve(ctx, texto(39, 650), C.apagado);
  ctx.fillText(d.linha, M, y);
  return y;
}
/* O número grande com a legenda ao lado */
function destaque(ctx, d, y, maior) {
  let n = maior;
  do { n -= 10; escreve(ctx, titulo(n), C.pista, -n * .06); } while (ctx.measureText(d.numero).width > L * .56);
  /* a barra de "3/4" sobe mais que os algarismos */
  y += 34 + Math.max(n * .71, ctx.measureText(d.numero).actualBoundingBoxAscent);
  ctx.fillText(d.numero, M - n * .035, y);
  const x = M + ctx.measureText(d.numero).width + n * .06;
  escreve(ctx, texto(46, 800), C.tinta, -1);
  const legenda = linhas(ctx, d.legenda, L - M - x).slice(0, 4);
  legenda.forEach((l, i) => ctx.fillText(l, x, y - (legenda.length - 1 - i) * 54));
  return y;
}
/* A escola à noite ou a sala vista do fundo, de borda a borda */
async function comCena(ctx, d) {
  const cena = $('[data-cena]'), svg = $(':scope > svg', cena), noite = svg.classList.contains('v-predio');
  const lado = 724, x = L - lado - 6, y = A - PE - lado, u = lado / 600, topo = y + 74 * u;
  const [desenho, nuno] = await Promise.all([figura(svg, lado), figura($('.v-nuno svg', cena), lado * (noite ? .29 : .27))]);
  ctx.fillStyle = noite ? '#2a1512' : '#ffc21a';
  ctx.fillRect(0, topo, L, A - topo);
  ctx.fillStyle = noite ? '#8a0b0b' : '#e6a200';
  ctx.beginPath();
  if (noite) { ctx.moveTo(0, y + 512 * u); ctx.lineTo(x + 4, y + 508 * u); ctx.lineTo(L, y + 499 * u); }
  else { ctx.moveTo(0, y + 314 * u); ctx.lineTo(L, y + 304 * u); }
  ctx.lineTo(L, A); ctx.lineTo(0, A); ctx.fill();
  ctx.save();
  ctx.beginPath(); ctx.rect(0, topo, L, A - topo); ctx.clip();
  desenho.desenha(ctx, x, y);
  ctx.restore();
  escreve(ctx, titulo((noite ? 42 : 62) * u), C.papel, -2);
  if (noite) ctx.fillText('1 vaga', x + 352 * u, y + 580 * u);
  else { ctx.textAlign = 'center'; ctx.fillText('1 vaga', x + 304 * u, y + 148 * u); ctx.textAlign = 'left'; }
  nuno.desenha(ctx, noite ? x + lado * .58 : x + lado * .68, noite ? y - 6 : y + 186 * u);
  /* a conta em salas, no céu ao lado da escola */
  escreve(ctx, texto(39, 750), noite ? C.papel : C.tinta, -.4);
  const frase = linhas(ctx, d.frase, noite ? 318 : 300);
  let fy = topo + 84;
  for (const l of frase) { ctx.fillText(l, M, fy); fy += 50; }
  escreve(ctx, texto(29, 650), noite ? '#d9c6b8' : '#4a3306');
  for (const l of linhas(ctx, d.rodape, 270)) { ctx.fillText(l, M, fy + 18); fy += 38; }
}
/* A nota: o anel de 100 pontos, o que veio de cada prova e o Nuno ao lado, no mesmo chão. */
async function comAnel(ctx, d, y) {
  const raio = 236, grosso = 56, cx = M + raio + grosso / 2, cy = y + 66 + raio + grosso / 2, chao = cy + raio + grosso / 2;
  const volta = Math.PI * 2 / 100, ponta = Math.asin(grosso / 2 / raio) + .012;
  ctx.lineCap = 'round';
  ctx.lineWidth = grosso;
  const arco = (de, quanto, cor) => {
    const a = de * volta - Math.PI / 2 + ponta, b = a + Math.max(0, quanto * volta - ponta * 2);
    ctx.strokeStyle = cor;
    ctx.beginPath(); ctx.arc(cx, cy, raio, a, b); ctx.stroke();
  };
  let de = 0;
  for (const e of d.anel) { arco(de, e.de, C.vazio); de += e.de; }
  de = 0;
  for (const e of d.anel) {
    if (e.p) { const a = de * volta - Math.PI / 2 + ponta, livre = Math.max(0, e.de * volta - ponta * 2); ctx.strokeStyle = PARTES[e.e]; ctx.beginPath(); ctx.arc(cx, cy, raio, a, a + livre * e.p / e.de); ctx.stroke(); }
    de += e.de;
  }
  ctx.textAlign = 'center';
  escreve(ctx, titulo(150), C.tinta, -8);
  ctx.fillText(d.numero, cx - 6, cy + 44);
  escreve(ctx, texto(34, 700), C.apagado);
  ctx.fillText(d.legenda, cx, cy + 100);
  ctx.textAlign = 'left';
  const largura = L - M - (cx + raio + grosso / 2) - 24, nuno = await figura($('[data-cartaz-nuno]').content.firstElementChild, largura);
  nuno.desenha(ctx, L - M - largura + 14, chao - largura * .82);
  /* a legenda em duas colunas, com a cor de cada prova */
  const passo = 104, meia = (L - M * 2) / 2;
  d.anel.forEach((e, i) => {
    const x = M + i % 2 * meia, ly = chao + 96 + Math.floor(i / 2) * passo;
    ctx.fillStyle = PARTES[e.e];
    ctx.beginPath(); ctx.roundRect(x, ly - 27, 30, 30, 11); ctx.fill();
    escreve(ctx, texto(33, 700), C.tinta, -.3);
    ctx.fillText(e.nome, x + 48, ly);
    escreve(ctx, texto(31, 600), C.apagado, -.2);
    ctx.fillText(e.p === null ? `falta, vale ${e.de}` : `${e.p.toLocaleString('pt-BR', {maximumFractionDigits: 1})} de ${e.de}`, x + 48, ly + 42);
  });
  escreve(ctx, texto(36, 750), C.tinta, -.4);
  ctx.fillText(d.rodape, M, A - PE - 44);
}
/* O treino: uma linha por matéria, com o certo ou o errado de cada uma, e o Nuno ao lado. */
async function comRodada(ctx, d, y) {
  const topo = destaque(ctx, d, y, 400) + 78, largura = 440;
  ctx.lineCap = ctx.lineJoin = 'round';
  d.rodada.forEach((r, i) => {
    const ly = topo + i * 104;
    ctx.fillStyle = r.certa ? '#1e7b4f' : '#fde9e3';
    ctx.beginPath(); ctx.roundRect(M, ly, 70, 70, 20); ctx.fill();
    ctx.strokeStyle = r.certa ? '#fff' : C.pista;
    ctx.lineWidth = 9;
    ctx.beginPath();
    if (r.certa) { ctx.moveTo(M + 19, ly + 37); ctx.lineTo(M + 31, ly + 49); ctx.lineTo(M + 52, ly + 24); }
    else { ctx.moveTo(M + 23, ly + 23); ctx.lineTo(M + 47, ly + 47); ctx.moveTo(M + 47, ly + 23); ctx.lineTo(M + 23, ly + 47); }
    ctx.stroke();
    escreve(ctx, texto(42, 750), C.tinta, -.5);
    ctx.fillText(r.nome, M + 94, ly + 50);
  });
  const nuno = await figura($('[data-cartaz-nuno]').content.firstElementChild, largura);
  nuno.desenha(ctx, L - largura - 44, A - PE - largura * .86);
  escreve(ctx, texto(36, 750), C.tinta, -.4);
  ctx.fillText(d.rodape, M, A - PE - 44);
}
/* A comparação com a turma: o número, a barra de 100 alunos e o Nuno embaixo dela. */
async function comTurma(ctx, d, y) {
  const topo = destaque(ctx, d, y, 400) + 74, vao = 10, util = L - M * 2 - vao * 2, cores = [C.pista, '#f7b500', '#e2cfbd'];
  let x = M;
  d.cem.forEach((v, i) => {
    const w = Math.max(14, util * v / 100);
    ctx.fillStyle = cores[i];
    ctx.beginPath(); ctx.roundRect(x, topo, Math.min(w, L - M - x), 54, 14); ctx.fill();
    x += w + vao;
  });
  const largura = 440, nuno = await figura($('[data-cartaz-nuno]').content.firstElementChild, largura);
  nuno.desenha(ctx, L - largura - 44, A - PE - largura * .86);
  escreve(ctx, texto(34, 650), C.apagado, -.2);
  ['acertaram menos', 'o mesmo tanto', 'acertaram mais'].forEach((nome, i) => {
    const ly = topo + 132 + i * 60;
    ctx.fillStyle = cores[i];
    ctx.beginPath(); ctx.roundRect(M, ly - 27, 30, 30, 11); ctx.fill();
    ctx.fillStyle = C.tinta;
    ctx.fillText(`${d.cem[i]} ${nome}`, M + 48, ly);
  });
  escreve(ctx, texto(36, 750), C.tinta, -.4);
  linhas(ctx, d.rodape, L - largura - M - 60).forEach((l, i, todas) => ctx.fillText(l, M, A - PE - 44 - (todas.length - 1 - i) * 48));
}

let pronto;
async function desenha() {
  const d = JSON.parse(tela.dataset.cartaz), ctx = tela.getContext('2d');
  await Promise.all([document.fonts.load(titulo(200)), document.fonts.load(texto(40))]);
  ctx.textBaseline = 'alphabetic';
  ctx.fillStyle = C.papel;
  ctx.fillRect(0, 0, L, A);
  const y = cabeca(ctx, d);
  if (d.cena) { destaque(ctx, d, y, 330); await comCena(ctx, d); }
  else await (d.anel ? comAnel : d.rodada ? comRodada : comTurma)(ctx, d, y);
  ctx.fillStyle = C.pista;
  ctx.fillRect(0, A - PE, L, PE);
  escreve(ctx, titulo(50), '#fff', -2);
  ctx.fillText('Meu Provão', M, A - 34);
  escreve(ctx, texto(33), '#fff');
  ctx.textAlign = 'right';
  ctx.fillText(location.host.replace(/^www\./, ''), L - M, A - 36);
  ctx.textAlign = 'left';
}
const garante = () => pronto ||= desenha().catch(e => { pronto = null; throw e; });
tela.closest('dialog').addEventListener('mp-abriu', () => { pronto = null; garante().catch(() => recado('Não deu para montar a imagem. O link continua funcionando.')); });
const arquivo = async () => {
  await garante();
  const blob = await new Promise(r => tela.toBlob(r, 'image/png'));
  return new File([blob], 'meu-provao.png', {type: 'image/png'});
};
const baixa = async () => {
  const f = await arquivo(), a = Object.assign(document.createElement('a'), {download: f.name, href: URL.createObjectURL(f)});
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 10000);
};
const envia = $('[data-cartaz-envia]');
if (!navigator.canShare?.({files: [new File([''], 'a.png', {type: 'image/png'})]})) envia.hidden = true;
envia.onclick = async () => {
  try { await navigator.share({files: [await arquivo()], title: document.title}); }
  catch (e) { if (e.name !== 'AbortError') recado('Não deu para enviar daqui. Baixe a imagem e mande pelo aplicativo.'); }
};
$('[data-cartaz-baixa]').onclick = () => baixa().catch(() => recado('Não deu para baixar a imagem neste navegador.'));
window.MP.cartaz = dados => { tela.dataset.cartaz = JSON.stringify(dados); pronto = null; };
})();
