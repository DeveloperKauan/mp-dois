/* Cartaz para compartilhar: desenhado no navegador, nada é enviado. */
(() => {
'use strict';
const {$, recado} = window.MP;
const tela = $('[data-cartaz]');
if (!tela) return;
const C = {pista: '#d90a0a', vinho: '#8a0b0b', papel: '#fffaf4', tinta: '#1a1210', raio: '#f7b500', apagado: '#6a5850', ceu: '#fff1dc'};

/* O Nuno da página vira imagem, com a pose que está no CSS e sem os movimentos. */
async function figura(pose) {
  const css = await fetch($('link[href*="nuno.css"]').href).then(r => r.text());
  const svg = $('.nuno:not(.nuno-rosto)').cloneNode(true);
  svg.setAttribute('class', 'nuno nuno-' + pose);
  svg.setAttribute('xmlns', 'http://www.w3.org/2000/svg');
  svg.setAttribute('width', 1040);
  svg.setAttribute('height', 1040);
  const estilo = document.createElementNS('http://www.w3.org/2000/svg', 'style');
  estilo.textContent = css.split('@media')[0];
  svg.prepend(estilo);
  const img = new Image();
  img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(new XMLSerializer().serializeToString(svg));
  await img.decode();
  return img;
}
function linhas(ctx, texto, largura) {
  const saida = [''];
  for (const p of texto.split(' ')) {
    const teste = (saida.at(-1) + ' ' + p).trim();
    if (ctx.measureText(teste).width > largura && saida.at(-1)) saida.push(p); else saida[saida.length - 1] = teste;
  }
  return saida;
}
const carinha = (ctx, x, y, r, cor, olhos = '#fff') => {
  ctx.fillStyle = cor; ctx.beginPath(); ctx.ellipse(x, y, r, r * .95, 0, 0, 7); ctx.fill();
  if (r < 5) return;
  ctx.fillStyle = olhos;
  for (const dx of [-.16, .36]) { ctx.beginPath(); ctx.ellipse(x + r * dx, y - r * .14, r * .13, r * .25, 0, 0, 7); ctx.fill(); }
};

let pronto;
async function desenha() {
  const d = JSON.parse(tela.dataset.cartaz), ctx = tela.getContext('2d'), L = tela.width, A = tela.height, m = 76;
  await Promise.all([document.fonts.load('italic 900 200px Montserrat'), document.fonts.load('700 40px Jakarta')]);
  const nuno = await figura(d.pose || 'corre');
  ctx.fillStyle = C.papel; ctx.fillRect(0, 0, L, A);

  /* Título */
  ctx.textBaseline = 'alphabetic'; ctx.fillStyle = C.tinta;
  let corpo = 92, titulo;
  do { ctx.font = `italic 900 ${corpo}px Montserrat`; ctx.letterSpacing = '-3px'; titulo = linhas(ctx, d.titulo, L - m * 2); corpo -= 6; } while (titulo.length > 2 && corpo > 46);
  corpo += 6;
  let y = m + corpo * .82;
  for (const l of titulo.slice(0, 3)) { ctx.fillText(l, m, y); y += corpo; }
  ctx.letterSpacing = '0px'; ctx.font = '650 40px Jakarta'; ctx.fillStyle = C.apagado;
  ctx.fillText(d.linha, m, y - corpo + 66); y += -corpo + 66;

  /* Número grande */
  ctx.fillStyle = C.pista; ctx.letterSpacing = '-16px';
  let tam = 330; ctx.font = `italic 900 ${tam}px Montserrat`;
  while (ctx.measureText(d.numero).width > L - m * 2 && tam > 150) { tam -= 10; ctx.font = `italic 900 ${tam}px Montserrat`; }
  y += tam * .86; ctx.fillText(d.numero, m - 14, y);
  ctx.letterSpacing = '-1px'; ctx.font = '800 50px Jakarta'; ctx.fillStyle = C.tinta;
  y += d.numero.includes(',') ? 104 : 78; ctx.fillText(d.legenda, m, y);

  const chao = A - 214;
  /* A fila: uma pessoa por carinha, até onde couber */
  if (d.pessoas) {
    const larg = L - m * 2, alt = chao - 70 - (y + 44), area = larg * alt * .52;
    const passo = Math.max(9, Math.min(64, Math.sqrt(area / Math.max(d.pessoas, 1)))), cols = Math.floor(larg * .62 / passo) || 1;
    for (let i = 0; i < d.pessoas; i++) {
      const px = m + passo / 2 + (i % cols) * passo, py = y + 60 + passo / 2 + Math.floor(i / cols) * passo;
      if (py + passo / 2 > chao - 14) break;
      carinha(ctx, px, py, passo * .43, i || d.turma ? C.pista : C.raio, i || d.turma ? '#fff' : C.tinta);
    }
  }

  /* Pista, com o Nuno na posição certa */
  ctx.fillStyle = C.pista; ctx.fillRect(0, chao, L, A - chao);
  ctx.fillStyle = '#fff'; ctx.fillRect(0, chao + 12, L, 5); ctx.fillRect(0, chao + 86, L, 5);
  ctx.fillStyle = C.vinho; ctx.fillRect(0, A - 14, L, 14);
  const tn = 470;
  ctx.drawImage(nuno, L - tn - 8, chao - tn + 58, tn, tn);
  ctx.fillStyle = '#fff'; ctx.letterSpacing = '0px'; ctx.font = '750 37px Jakarta';
  ctx.fillText(d.rodape, m, chao + 62);
  ctx.font = 'italic 900 54px Montserrat'; ctx.letterSpacing = '-2px'; ctx.fillText('Meu Provão', m, chao + 160);
  ctx.letterSpacing = '0px'; ctx.font = '700 33px Jakarta'; ctx.textAlign = 'right';
  ctx.fillText(location.host.replace(/^www\./, ''), L - m, chao + 158); ctx.textAlign = 'left';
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
