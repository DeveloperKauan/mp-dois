/* Cartaz para compartilhar: desenhado no navegador com os mesmos desenhos da página. Nada é enviado. */
(() => {
'use strict';
const {$, recado} = window.MP;
const tela = $('[data-cartaz]');
if (!tela) return;
const C = {pista: '#d90a0a', papel: '#fffaf4', tinta: '#1a1210', apagado: '#6a5850'};
const L = tela.width, A = tela.height, M = 72, PE = 104;
const titulo = tam => `italic 900 ${tam}px Montserrat`, texto = (tam, peso = 700) => `${peso} ${tam}px Jakarta`;

/* Um SVG da página vira imagem, com o rosto que está no CSS e sem os movimentos. */
let regras;
async function figura(svg, largura, sobra = 0) {
  regras ||= fetch($('link[href*="nuno.css"]').href).then(r => r.text()).then(t => t.split('@media')[0]);
  const css = await regras, copia = svg.cloneNode(true), [x, y, w, h] = svg.getAttribute('viewBox').split(' ').map(Number);
  const estilo = document.createElementNS('http://www.w3.org/2000/svg', 'style'), escala = largura / w;
  copia.setAttribute('xmlns', 'http://www.w3.org/2000/svg');
  copia.setAttribute('viewBox', `${x - sobra} ${y - 20} ${w + sobra + 20} ${h + 40}`);
  copia.setAttribute('width', (w + sobra + 20) * escala);
  copia.setAttribute('height', (h + 40) * escala);
  /* a fonte da página não chega à imagem: estes textos são escritos no cartaz */
  copia.querySelectorAll('text').forEach(t => t.remove());
  estilo.textContent = css;
  copia.prepend(estilo);
  const img = new Image();
  img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(new XMLSerializer().serializeToString(copia));
  await img.decode();
  return {img, desenha: (ctx, px, py) => ctx.drawImage(img, px - sobra * escala, py - 20 * escala)};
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

/* Título, lugar e o número grande com a legenda ao lado. Devolve onde o bloco termina. */
function cabeca(ctx, d, maior) {
  let tam = 112, nome;
  do { tam -= 4; escreve(ctx, titulo(tam), C.tinta, -tam * .035); nome = linhas(ctx, d.titulo, L - M * 2); }
  while (tam > 40 && (nome.length > 2 || nome.length * tam > 150));
  let y = M + tam * .74;
  nome.forEach((l, i) => ctx.fillText(l, M, y + i * tam * .98));
  y += (nome.length - 1) * tam * .98 + 56;
  escreve(ctx, texto(39, 650), C.apagado);
  ctx.fillText(d.linha, M, y);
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
/* Sem cena, o Nuno atravessa o cartaz puxando a faixa. */
async function comNuno(ctx, d) {
  const largura = 600, x = L - largura - 22, y = A - PE - 520;
  const nuno = await figura($('[data-cartaz-nuno]').content.firstElementChild, largura, 520);
  nuno.desenha(ctx, x, y);
  escreve(ctx, texto(40, 750), C.tinta, -.4);
  linhas(ctx, d.rodape, L - M * 2).forEach((l, i, todas) => ctx.fillText(l, M, A - PE - 46 - (todas.length - 1 - i) * 52));
}

let pronto;
async function desenha() {
  const d = JSON.parse(tela.dataset.cartaz), ctx = tela.getContext('2d');
  await Promise.all([document.fonts.load(titulo(200)), document.fonts.load(texto(40))]);
  ctx.textBaseline = 'alphabetic';
  ctx.fillStyle = C.papel;
  ctx.fillRect(0, 0, L, A);
  cabeca(ctx, d, d.cena ? 330 : 400);
  await (d.cena ? comCena : comNuno)(ctx, d);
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
