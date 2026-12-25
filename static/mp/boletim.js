/* Boletim: a nota é comparada aqui no navegador, sem sair do aparelho. */
(() => {
'use strict';
const {$, $$} = MP;

/* A onda da plateia: cada carinha espera um pouco mais que a anterior. */
for (const li of $$('.plateia li, [data-cem]')) $$('i', li).forEach((f, i) => f.style.setProperty('--i', i));
const cem = $('[data-cem]');
if (cem) {
  const obs = new IntersectionObserver(([e]) => { if (e.isIntersecting) { cem.classList.add('chegou'); obs.disconnect(); } }, {threshold: .25});
  obs.observe(cem);
}

const form = $('[data-boletim]');
if (!form) return;
const campo = $('input', form), erro = $('[data-erro]', form), plateia = $('[data-plateia]');
const faixas = $$('li', plateia).map(li => ({li, de: +li.dataset.de, ate: +li.dataset.ate}));
const nuno = $('[data-nuno]', plateia), balao = $('[data-nota-nuno]', plateia);

const le = texto => {
  const t = texto.trim().replace(',', '.');
  return /^\d+(\.\d+)?$/.test(t) && +t <= 100 ? +t : null;
};
let parou;
function compara(nota) {
  const i = nota === null ? -1 : faixas.findIndex(f => nota >= f.de && nota < f.ate || nota === 100 && f.ate === 100);
  $$('[data-leitura]', form).forEach(p => p.hidden = +p.dataset.leitura !== i);
  faixas.forEach((f, n) => f.li.classList.toggle('aqui', n === i));
  balao.hidden = i < 0;
  if (i < 0) return plateia.removeAttribute('data-faixa');
  plateia.dataset.faixa = i;
  balao.textContent = campo.value.trim().replace('.', ',');
  const f = faixas[i], x = i + .16 + .68 * (nota - f.de) / (f.ate - f.de), antes = parseFloat(plateia.style.getPropertyValue('--x'));
  plateia.style.setProperty('--x', x.toFixed(3));
  if (MP.calmo() || Math.abs(x - antes) < .06) return;
  nuno.classList.toggle('vira', x < antes);
  MP.pose($('svg', nuno), 'corre');
  clearTimeout(parou);
  parou = setTimeout(() => { MP.pose($('svg', nuno), 'parado'); nuno.classList.remove('vira'); }, 820);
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
  else if (innerWidth < 861) { campo.blur(); plateia.scrollIntoView({block: 'end', behavior: MP.calmo() ? 'auto' : 'smooth'}); }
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
