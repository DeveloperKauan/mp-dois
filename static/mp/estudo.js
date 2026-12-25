/* Materiais de estudo. Cada bloco só roda na página que tem o elemento. */
(() => {
'use strict';
const {$, $$} = MP;

/* ── Achar o caderno pelo código do pé da página ── */
const acha = $('[data-acha]');
if (acha) {
  const cadernos = JSON.parse(acha.dataset.acha), codigo = acha.elements.codigo;
  const versoes = $('.acha-versoes', acha), pe = nome => $(`[data-pe=${nome}]`, acha);
  const escreve = (el, texto) => {
    if (el.textContent === texto) return;
    el.textContent = texto;
    el.classList.remove('troca');
    void el.offsetWidth;
    el.classList.add('troca');
  };
  const mostra = () => {
    const c = cadernos[codigo.value], versao = $('input:checked', versoes)?.value, par = c.versoes[versao];
    escreve(pe('codigo'), codigo.value);
    pe('area').textContent = c.dia === 1 ? 'LT-CNT' : 'MT-CHSA';
    pe('serie').textContent = c.serie;
    escreve(pe('versao'), 'CAD0' + (versao || '?'));
    $('[data-dica]', acha).hidden = Boolean(par);
    $('[data-saida]', acha).hidden = !par;
    if (!par) return;
    $('[data-nome]', acha).textContent = `${c.serie}ª série, ${c.dia}º dia, caderno ${versao}`;
    for (const a of $$('[data-elo]', acha)) a.href = par[a.dataset.elo];
  };
  codigo.addEventListener('change', () => {
    const antes = $('input:checked', versoes)?.value;
    versoes.replaceChildren(...Object.keys(cadernos[codigo.value].versoes).map(v => {
      const rotulo = document.createElement('label'), campo = document.createElement('input'), nome = document.createElement('span');
      rotulo.className = 'escolha';
      Object.assign(campo, {type: 'radio', name: 'versao', value: v, checked: v === antes});
      nome.textContent = 'CAD0' + v;
      rotulo.append(campo, nome);
      return rotulo;
    }));
    mostra();
  });
  versoes.addEventListener('change', mostra);
  acha.addEventListener('submit', e => e.preventDefault());
  mostra();
}

/* ── Candidato por vaga: só a 1ª opção ou todo mundo que marcou ── */
const conta = $('[data-conta]');
if (conta) {
  const mostra = () => {
    const qual = $('input:checked', conta).value;
    $('.conta-desenho', conta).classList.toggle('so-primeira', qual === 'primeira');
    for (const el of $$('[data-fala]', conta)) el.hidden = el.dataset.fala !== qual;
  };
  conta.addEventListener('change', mostra);
  mostra();
}

/* ── A fila anda quando alguém da frente vai para outro lugar ── */
const fila = $('[data-fila-anda]');
if (fila) {
  const lista = $('.fila-gente', fila), botao = $('[data-desiste]'), fala = $('[data-fila-fala]'), inicio = lista.innerHTML;
  const numera = () => $$('b', lista).forEach((b, i) => b.textContent = i + 1);
  botao.addEventListener('click', () => {
    if (botao.dataset.fim) {
      delete botao.dataset.fim;
      lista.innerHTML = inicio;
      botao.textContent = 'Alguém da frente desistiu';
      fala.textContent = 'Você está em 6º lugar na fila.';
      return;
    }
    const gente = [...lista.children], onde = gente.findIndex(li => li.matches('.voce'));
    const sai = gente[Math.floor(Math.random() * onde)], antes = new Map(gente.map(li => [li, li.offsetLeft]));
    sai.remove();
    numera();
    if (!MP.calmo()) for (const li of lista.children) {
      const passo = antes.get(li) - li.offsetLeft;
      if (passo) li.animate([{transform: `translateX(${passo}px)`}, {transform: `translate(${passo / 2}px,-16px)`}, {transform: 'none'}], {duration: 460, easing: 'cubic-bezier(.3,1.2,.5,1)'});
    }
    if (onde > 1) { fala.textContent = `Você subiu para o ${onde}º lugar.`; return; }
    fala.textContent = 'Chegou a sua vez: a vaga é sua!';
    botao.textContent = 'Começar de novo';
    botao.dataset.fim = '1';
    const r = $('.voce', lista).getBoundingClientRect();
    MP.festeja(r.left + r.width / 2, r.top);
  });
}

/* ── Copiar o modelo de correção ── */
const copia = $('[data-copia-modelo]');
if (copia) {
  const campo = $('#modelo-correcao');
  copia.hidden = false;
  copia.addEventListener('click', async () => {
    try { await navigator.clipboard.writeText(campo.value); MP.recado('Modelo copiado. Agora é só colar na mensagem.'); }
    catch { campo.select(); MP.recado('Não deu para copiar sozinho. O texto está selecionado: copie e cole na mensagem.'); }
  });
}
})();
