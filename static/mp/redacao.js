/* Oficina de redação. O texto fica nesta aba (sessionStorage) e nunca é enviado. */
(() => {
'use strict';
const {$, $$} = MP;
const CHAVE = 'mp.redacao.v1', LETRAS = 62;
const oficina = $('.capa-redacao'), texto = $('#rascunho-redacao'), tema = $('[data-tema]', oficina);
const tamanho = $('[data-tamanho]', oficina), nuno = $('.papel-nuno svg', oficina);
const leva = $('[data-leva-redacao]', oficina), baixar = $('[data-baixar]', oficina), copiar = $('[data-copiar]', oficina), limpar = $('[data-limpar]', oficina);

/* Linhas à mão: cada parágrafo ocupa pelo menos uma, com umas 60 letras em cada. */
const linhas = t => t.split('\n').reduce((n, p) => n + Math.ceil(p.trim().length / LETRAS), 0);
const leitura = n =>
  n <= 7 ? 'Até 7 linhas, a nota é zero.' :
  n <= 15 ? 'Já vale nota, mas até 15 linhas perde ponto em expressão.' :
  n <= 20 ? 'Com mais de 20, dá para tirar a nota máxima em expressão.' :
  n <= 30 ? 'Tamanho de redação completa. Agora releia com calma.' :
  'Passou das 30 linhas da folha. Corte o que se repete.';
const cara = n => !n ? 'dorme' : n <= 7 ? 'pensa' : n <= 15 ? 'foco' : n <= 20 ? 'feliz' : n <= 30 ? 'riso' : 'raro';
/* No celular a folha começa curta e desce junto com o texto. */
texto.rows = matchMedia('(max-width:760px)').matches ? 9 : 17;
const cresce = () => { texto.style.height = 'auto'; texto.style.height = `${texto.scrollHeight}px`; };
let antes = -1;
const conta = () => {
  const n = linhas(texto.value), vazio = !texto.value.trim();
  baixar.hidden = copiar.hidden = limpar.hidden = leva.hidden = vazio;
  cresce();
  leva.dataset.texto = `Oi! Estou treinando redação para o Provão com o tema “${tema.textContent}”. Escrevi umas ${n} linhas. Alguém pode ler e me dizer o que melhorar?`;
  if (n === antes) return;
  tamanho.style.setProperty('--l', n);
  tamanho.dataset.fase = n <= 7 ? 'zero' : n <= 20 ? 'meio' : n <= 30 ? 'certo' : 'passou';
  MP.humor(nuno, cara(n));
  $('[data-linhas]', oficina).textContent = n === 1 ? '1 linha' : `${n} linhas`;
  const novo = leitura(n), fala = $('[data-leitura]', oficina);
  if (fala.textContent !== novo) fala.textContent = novo;
  if (antes >= 0 && antes <= 20 && n > 20) { const r = nuno.getBoundingClientRect(); MP.festeja(r.left + r.width / 2, r.top + r.height / 2); }
  antes = n;
};
const guarda = () => MP.grava(CHAVE, texto.value.trim() ? {tema: tema.textContent, texto: texto.value} : null, 'sessionStorage');

const opcoes = $$('input[name=tema]', oficina), salvo = MP.le(CHAVE, null, 'sessionStorage');
if (typeof salvo?.texto === 'string' && !texto.value) {
  texto.value = salvo.texto;
  const era = opcoes.find(o => o.value === salvo.tema);
  if (era) era.checked = true;
}
const troca = mexe => {
  const novo = opcoes.find(o => o.checked).value;
  if (tema.textContent === novo) return;
  tema.textContent = novo;
  if (!mexe) return;
  tema.classList.remove('troca');
  void tema.offsetWidth;
  tema.classList.add('troca');
  antes = -1;
  conta();
  guarda();
};
troca(false);
opcoes.forEach(o => o.addEventListener('change', () => troca(true)));
texto.addEventListener('input', () => { conta(); guarda(); });
addEventListener('resize', cresce);
conta();

const inteiro = () => `${tema.textContent}\n\n${texto.value.trim()}\n`;
baixar.addEventListener('click', () => {
  const link = Object.assign(document.createElement('a'), {download: 'rascunho-redacao.txt',
    href: URL.createObjectURL(new Blob([inteiro()], {type: 'text/plain;charset=utf-8'}))});
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 10000);
});
copiar.addEventListener('click', async () => {
  try { await navigator.clipboard.writeText(inteiro()); MP.recado('Texto copiado.'); }
  catch { texto.select(); MP.recado('Não deu para copiar sozinho. O texto está selecionado: use a opção de copiar do aparelho.'); }
});
limpar.addEventListener('click', () => {
  const era = texto.value, poe = t => { texto.value = t; conta(); guarda(); };
  poe('');
  texto.focus();
  MP.recado('Folha em branco.', {nome: 'Trazer o texto de volta', faz: () => poe(era)});
});

/* ── Os quatro critérios marcados ── */
const criterios = $$('[data-criterios] input');
criterios.forEach(c => c.addEventListener('change', () => {
  if (!c.checked || criterios.some(x => !x.checked)) return;
  const r = c.nextElementSibling.getBoundingClientRect();
  MP.festeja(r.left + r.width / 2, r.top);
  MP.recado('Os quatro critérios estão lá. Agora leia o texto em voz alta para alguém.');
}));

/* ── Redações do acervo ── */
const galeria = $('[data-galeria]'), abre = $('[data-galeria-abre]', galeria), aviso = $('[data-galeria-aviso]', galeria);
const lista = $('[data-galeria-lista]', galeria), filtro = $('#vestibular');
const PROVAS = {provao: 'Provão Paulista', fuvest: 'Fuvest', enem: 'Enem'};
const pedida = new URLSearchParams(location.search).get('vestibular');
if (pedida in PROVAS) filtro.value = pedida;
$('[data-galeria-busca]', galeria).hidden = false;
const linha = (tag, conteudo) => Object.assign(document.createElement(tag), {textContent: conteudo});
const publico = endereco => { try { return ['http:', 'https:'].includes(new URL(endereco).protocol); } catch { return false; } };
const exemplo = r => {
  const li = document.createElement('li'), arquivo = [r.arquivo_url, r.drive_url].find(publico);
  li.append(linha('b', r.tema || 'Sem tema informado'), linha('small', [PROVAS[r.vestibular] || r.vestibular, r.ano, r.nota_total != null && `nota ${r.nota_total}`].filter(Boolean).join(', ')));
  if (r.feedback_geral) li.append(linha('p', r.feedback_geral));
  if (arquivo) li.append(Object.assign(linha('a', 'Abrir a redação'), {href: arquivo, target: '_blank', rel: 'noopener noreferrer'}));
  return li;
};
abre.addEventListener('click', async () => {
  abre.disabled = true;
  aviso.textContent = 'Buscando os exemplos…';
  lista.replaceChildren();
  try {
    const r = await fetch(galeria.dataset.galeria + (filtro.value ? '?vestibular=' + filtro.value : ''));
    if (!r.ok) throw 0;
    const itens = await r.json();
    lista.replaceChildren(...itens.map(exemplo));
    aviso.textContent = !itens.length ? 'Ainda não há exemplo dessa prova no acervo.' : itens.length === 1 ? '1 redação' : `${itens.length} redações`;
  } catch { aviso.textContent = 'O acervo não abriu agora. Tente de novo daqui a pouco.'; }
  abre.disabled = false;
});
})();
