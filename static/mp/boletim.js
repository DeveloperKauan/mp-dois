/* Boletim: a nota é comparada aqui no navegador, sem sair do aparelho. */
(() => {
'use strict';
const {$, $$} = MP;

/* ── O que aconteceu com você: no celular começa tudo fechado, e tocar de novo fecha ── */
const sortes = $('[data-sortes]'), pequena = matchMedia('(max-width:860px)');
if (sortes) {
  const opcoes = $$('input', sortes), HUMOR = {errada: 'pensa', chamado: 'riso', outro: 'pensa', espera: 'aberto'};
  if (pequena.matches) opcoes.forEach(o => o.checked = false);
  let aberta = opcoes.find(o => o.checked) || null;
  sortes.addEventListener('click', e => {
    const o = e.target.closest('input');
    if (!o) return;
    if (o === aberta && pequena.matches) { o.checked = false; aberta = null; return; }
    aberta = o;
    const svg = $('svg', o.parentElement);
    MP.pose(svg, 'pula');
    MP.humor(svg, 'feliz');
    setTimeout(() => MP.humor(svg, HUMOR[o.value]), 900);
    if (o.value === 'chamado') { const r = svg.getBoundingClientRect(); MP.festeja(r.left + r.width / 2, r.top + 8); }
    if (pequena.matches) requestAnimationFrame(() => o.parentElement.scrollIntoView({block: 'start', behavior: MP.calmo() ? 'auto' : 'smooth'}));
  });
}

const form = $('[data-boletim]');
if (!form) return;
const campo = $('input', form), erro = $('[data-erro]', form), grafico = $('[data-aprovados]'), leva = $('[data-boletim-leva]', form);
const faixas = $$('li', grafico).map(li => ({li, de: +li.dataset.de, ate: +li.dataset.ate, h: li.style.getPropertyValue('--h')}));
const nuno = $('[data-nuno]', grafico), svg = $('svg', nuno), balao = $('[data-nota-nuno]', grafico);
const alta = faixas.reduce((m, f, i) => +f.h > +faixas[m].h ? i : m, 0);

const le = texto => {
  const t = texto.trim().replace(',', '.');
  return /^\d+(\.\d+)?$/.test(t) && +t <= 100 ? +t : null;
};
let onde = 'faixa' in grafico.dataset ? +grafico.dataset.faixa : -1;
function compara(nota) {
  const i = nota === null ? -1 : faixas.findIndex(f => nota >= f.de && nota < f.ate || nota === 100 && f.ate === 100);
  $$('[data-leitura]', form).forEach(p => p.hidden = +p.dataset.leitura !== i);
  faixas.forEach((f, n) => { f.li.classList.toggle('aqui', n === i); f.li.classList.toggle('menos', n < i); });
  balao.hidden = leva.hidden = i < 0;
  const f = faixas[i < 0 ? alta : i], digitada = campo.value.trim().replace('.', ',');
  grafico.style.setProperty('--h', f.h);
  grafico.style.setProperty('--x', (i < 0 ? alta + .5 : i + .22 + .56 * (nota - f.de) / (f.ate - f.de)).toFixed(3));
  MP.humor(svg, i < 0 ? 'aberto' : i === 0 ? 'forca' : i === faixas.length - 1 ? 'riso' : 'feliz');
  if (i >= 0) {
    balao.textContent = digitada;
    $('a', leva).dataset.texto = `Oi! Saiu a minha nota do Provão: ${digitada}. O que dá para fazer com ela agora?`;
  }
  if (i === onde) return;
  onde = i;
  /* de uma coluna para a outra, ele vai pulando */
  if (!MP.calmo()) nuno.animate([{transform: 'none'}, {transform: 'translateY(-54px) rotate(-5deg)', easing: 'ease-in'}, {transform: 'none'}], {duration: 560, easing: 'ease-out'});
  if (i === faixas.length - 1) setTimeout(() => { const r = nuno.getBoundingClientRect(); MP.festeja(r.left + r.width / 2, r.top + 20); }, 520);
}
const reclama = sim => {
  erro.hidden = !sim;
  sim ? campo.setAttribute('aria-invalid', 'true') : campo.removeAttribute('aria-invalid');
};
campo.addEventListener('input', () => { const nota = le(campo.value); compara(nota); if (nota !== null || !campo.value.trim()) reclama(false); });
campo.addEventListener('blur', () => reclama(campo.value.trim() !== '' && le(campo.value) === null));
form.addEventListener('submit', e => {
  e.preventDefault();
  const nota = le(campo.value);
  reclama(nota === null);
  compara(nota);
  if (nota === null) campo.focus();
  else if (innerWidth < 861) { campo.blur(); grafico.scrollIntoView({block: 'nearest', behavior: MP.calmo() ? 'auto' : 'smooth'}); }
});

/* Quem já fez a conta aqui pode ver onde a estimativa cairia. */
const usa = $('[data-usa]', form), conta = MP.nota();
if (conta?.completa && !campo.value) {
  const texto = conta.nota.toLocaleString('pt-BR', {maximumFractionDigits: 1});
  $('span', usa).textContent = `Usar ${texto}, a nota da minha conta`;
  usa.hidden = false;
  usa.onclick = () => { campo.value = texto; compara(le(texto)); reclama(false); usa.hidden = true; };
}
})();
