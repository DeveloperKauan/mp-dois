/* A conversa da capa: cada pergunta troca a conversa inteira, sem rolagem dentro do cartão.
   As respostas já vêm na página; só a busca de curso consulta o servidor, com o texto no corpo do pedido. */
(() => {
'use strict';
const MP = window.MP, {$, $$, alvo, calmo} = MP;
const caixa = $('[data-conversa]');
if (!caixa) return;
const corpo = $('[data-corpo]', caixa), perguntas = $('[data-perguntas]', caixa);
const espera = ms => new Promise(r => setTimeout(r, calmo() ? 0 : ms));
const molde = nome => $(`template[data-resposta="${nome}"]`, caixa).content.cloneNode(true);
const feitas = new Set();
let vez = 0;

const minha = texto => {
  const m = document.createElement('div'), p = document.createElement('p');
  m.className = 'msg msg-minha';
  p.textContent = texto;
  m.append(p);
  return m;
};
/* A pergunta sai do botão e voa até virar balão. */
const voa = (balao, de) => {
  if (calmo() || !de) return;
  const a = de, b = balao.getBoundingClientRect();
  balao.animate([{transform: `translate(${a.right - b.right}px,${a.top - b.top}px) scale(${Math.min(1, a.width / b.width)})`, background: '#fde9e3'}, {transform: 'none', background: '#cfe9d3'}],
    {duration: 480, easing: 'cubic-bezier(.3,1.25,.45,1)'});
};
const digita = quem => {
  const linha = quem.cloneNode(true), balao = $('.msg-balao', linha);
  balao.className = 'msg-balao digitando';
  balao.innerHTML = '<i></i><i></i><i></i>';
  balao.setAttribute('aria-hidden', 'true');
  return linha;
};
/* Mostra as respostas uma a uma, com o tempo de alguém digitando. */
const responde = async (fragmento, minhaVez, ajusta) => {
  ajusta?.(fragmento);
  let antes = '';
  for (const m of [...fragmento.children]) {
    const quem = [...m.classList].find(c => /^msg-(nuvem|cerebro|arquivo)$/.test(c));
    m.classList.toggle('junta', quem === antes);
    antes = quem;
    const pontos = digita(m);
    pontos.classList.add('entra');
    corpo.append(pontos);
    await espera(Math.min(1050, 380 + m.textContent.length * 4));
    if (minhaVez !== vez) return false;
    m.classList.add('entra');
    pontos.replaceWith(m);
    await espera(260);
    if (minhaVez !== vez) return false;
  }
  return true;
};
/* Três perguntas por vez: as que ainda não foram feitas vêm primeiro. */
const oferece = () => {
  const todas = $$('.pergunta', perguntas), novas = todas.filter(p => !feitas.has(p.dataset.pergunta));
  const mostra = [...novas, ...todas.filter(p => !novas.includes(p) && p.dataset.pergunta !== atual)].slice(0, 3);
  todas.forEach(p => { p.hidden = !mostra.includes(p); p.classList.remove('entra'); });
  mostra.forEach((p, i) => { perguntas.append(p); p.style.setProperty('--i', i); void p.offsetWidth; p.classList.add('entra'); });
};
let atual = '';
const limpa = async () => {
  if (!calmo()) await Promise.all([...corpo.children].map(m => m.animate({transform: 'translateY(-26px)', opacity: 0}, {duration: 150, easing: 'ease-in', fill: 'forwards'}).finished.catch(() => {})));
  corpo.replaceChildren();
};
const pergunta = async botao => {
  const minhaVez = ++vez, chave = atual = botao.dataset.pergunta, de = botao.getBoundingClientRect(), balao = minha(botao.textContent);
  feitas.add(chave);
  corpo.style.minHeight = corpo.offsetHeight + 'px';
  corpo.focus({preventScroll: true});
  botao.style.visibility = 'hidden';
  await limpa();
  if (minhaVez !== vez) return;
  corpo.append(balao);
  voa(balao, de);
  botao.style.visibility = '';
  oferece();
  const topo = caixa.getBoundingClientRect().top;
  if (topo < 0) scrollBy({top: topo - 90, behavior: calmo() ? 'auto' : 'smooth'});
  await espera(430);
  if (minhaVez !== vez) return;
  await responde(molde(chave), minhaVez, chave === 'vaga' ? ligaBusca : null);
  if (minhaVez === vez) corpo.style.minHeight = '';
};
const ligaBusca = f => {
  const area = $('[data-msg-busca]', f), campo = $('input', area);
  MP.sugere(campo, $('[data-sugestoes]', area), o => mostraCurso(o));
  campo.addEventListener('keydown', e => { if (e.key === 'Enter') e.preventDefault(); });
};
const mostraCurso = async o => {
  const minhaVez = ++vez;
  document.activeElement?.blur();
  alvo.define(o, true);
  $('[data-msg-busca]', corpo)?.remove();
  const balao = minha(`${o.nome}, ${o.lugar}`);
  balao.classList.add('entra');
  corpo.append(balao);
  await espera(420);
  if (minhaVez !== vez) return;
  await responde(molde('vaga-escolhida'), minhaVez, f => {
    $('[data-r=taxa]', f).textContent = MP.taxa(o.taxa);
    $('[data-r=frase]', f).textContent = o.frase;
    $('[data-r=elo]', f).href = o.url;
  });
};
perguntas.addEventListener('click', e => {
  const p = e.target.closest('.pergunta');
  if (!p || e.metaKey || e.ctrlKey || e.shiftKey) return;
  e.preventDefault();
  pergunta(p);
});

/* Abertura: a primeira pergunta já está lá; as respostas chegam depois do pouso do Nuno. */
if (calmo()) corpo.classList.remove('abertura');
else (async () => {
  const minhaVez = ++vez, respostas = $$('.msg:not(.msg-minha)', corpo), f = document.createElement('div');
  corpo.style.minHeight = corpo.offsetHeight + 'px';
  respostas.forEach(m => f.append(m));
  corpo.classList.remove('abertura');
  await espera(1050);
  if (minhaVez !== vez) return;
  await responde(f, minhaVez);
  if (minhaVez === vez) corpo.style.minHeight = '';
})();
})();
