(() => {
'use strict';
const {$, $$} = window.MP;
const decimal = (n, casas) => n.toLocaleString('pt-BR', {minimumFractionDigits: casas, maximumFractionDigits: casas});

/* Pesos: a raia da matéria que mais vale leva o Nuno. */
const pesos = $('[data-pesos]');
if (pesos) {
  const valores = JSON.parse(pesos.dataset.pesos), raias = $$('[data-area]', pesos), lider = $('.pesos-lider', pesos);
  const maior = Math.max(...Object.values(valores).flatMap(v => Object.values(v)));
  const frases = {
    exatas: ['matematica', 'matemática', 'humanas', 'Em humanas'],
    biologicas: ['natureza', 'física, química e biologia', 'humanas', 'Em humanas'],
    humanas: ['linguagens', 'português e inglês', 'exatas', 'Em exatas'],
  };
  const nomes = {exatas: 'Em exatas', biologicas: 'Em biológicas e saúde', humanas: 'Em humanas'};
  const mostrar = area => {
    let primeiro = raias[0];
    for (const r of raias) {
      const v = valores[area][r.dataset.area];
      r.style.setProperty('--v', v / maior);
      $('.pesos-valor b', r).textContent = decimal(v, 2);
      if (v > valores[area][primeiro.dataset.area]) primeiro = r;
    }
    const [prova, nome, outra, inicio] = frases[area], v = valores[area][prova];
    pesos.style.setProperty('--lider-x', v / maior * .72);
    pesos.style.setProperty('--lider-y', (primeiro.offsetTop + primeiro.offsetParent.offsetTop * (primeiro.offsetParent !== pesos) + primeiro.offsetHeight / 2) + 'px');
    $('[data-pesos-frase]').innerHTML = `${nomes[area]}, 10 acertos a mais em ${nome} somam <strong>${decimal(v * 10, 1)} pontos</strong>. ${inicio}, os mesmos 10 somam ${decimal(valores[outra][prova] * 10, 1)}.`;
  };
  const atual = () => $('[name=area-exemplo]:checked', pesos).value;
  pesos.addEventListener('change', () => mostrar(atual()));
  addEventListener('resize', () => mostrar(atual()));
  addEventListener('pageshow', () => mostrar(atual()));
  mostrar(atual());
}

/* O mesmo curso em outras cidades */
$('.disputa-cursos')?.addEventListener('change', e => {
  for (const c of $$('[data-comparacao]')) c.hidden = c.dataset.comparacao !== e.target.value;
});
addEventListener('pageshow', () => {
  const marcado = $('[name=curso-exemplo]:checked');
  if (marcado) for (const c of $$('[data-comparacao]')) c.hidden = c.dataset.comparacao !== marcado.value;
});

/* Questão: a resposta é corrigida no servidor e não fica guardada. */
const questao = $('[data-questao]');
questao?.addEventListener('click', async e => {
  const botao = e.target.closest('.alternativa');
  if (!botao) return;
  const botoes = $$('.alternativa', questao), saida = $('[data-resposta]', questao), nuno = $('[data-treino-nuno] svg');
  botoes.forEach(b => b.disabled = true);
  try {
    const r = await fetch('/prepara/corrigir', {method: 'POST', body: new URLSearchParams({item: questao.dataset.questao, resposta: botao.value})});
    if (!r.ok) throw r;
    const {correta, explicacao} = await r.json(), acertou = +botao.value === correta;
    $('.alternativas', questao).classList.add('respondida');
    botoes[correta].classList.add('certa');
    if (!acertou) botao.classList.add('errada');
    const titulo = document.createElement('strong'), texto = document.createElement('p'), elo = document.createElement('div');
    titulo.textContent = acertou ? 'Acertou!' : `Quase. A resposta é a ${'ABCD'[correta]}.`;
    texto.textContent = explicacao;
    elo.className = 'acoes';
    elo.innerHTML = '<a class="bt bt-p" href="/estudar#praticar">Fazer mais questões</a>';
    saida.replaceChildren(titulo, texto, elo);
    MP.pose(nuno, acertou ? 'festa' : 'parado');
    if (acertou) { const c = nuno.getBoundingClientRect(); MP.festeja(c.left + c.width / 2, c.top + c.height / 2, 22); }
  } catch {
    botoes.forEach(b => b.disabled = false);
    saida.textContent = 'Não deu para corrigir agora. Confira a internet e toque de novo.';
  }
});
})();
