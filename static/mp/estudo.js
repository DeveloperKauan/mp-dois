/* Materiais de estudo. Cada bloco só roda na página que tem o elemento. */
(() => {
'use strict';
const {$, $$} = MP;

/* ── A série, o dia e o caderno certos: as folhas saem da pasta ── */
const acha = $('[data-acha]');
if (acha) {
  const {cadernos, antigos} = JSON.parse(acha.dataset.acha), pasta = $('[data-pasta]'), arquivo = $('.pasta>svg', pasta);
  const extra = $('[data-foi-extra]', acha), de2025 = $('[data-de-2025]', acha), saida = $('[data-saida]', pasta), leva = $('[data-leva-prova]', pasta);
  const valor = nome => acha.elements[nome].value;
  const mostra = mexeu => {
    const antigo = de2025.checked, serie = valor('serie'), dia = $('input[name=codigo]:checked', acha)?.dataset.dia || '1';
    acha.classList.toggle('antigo', antigo);
    acha.classList.toggle('com-extra', extra.checked && !antigo);
    for (const f of $$('[data-da-serie]', acha)) f.toggleAttribute('data-fora', f.dataset.daSerie !== serie);
    /* trocou a série ou a aplicação: continua no mesmo dia de prova */
    const campo = $$(`[data-da-serie="${serie}"] input`, acha).find(c => c.dataset.dia === dia && c.parentElement.hasAttribute('data-extra') === (extra.checked && !antigo));
    campo.checked = true;
    const c = cadernos[campo.value], versao = valor('versao'), velho = antigo && antigos[serie][dia - 1];
    const par = velho ? [velho.prova, velho.gabarito] : c.versoes[versao];
    $('[data-pe=codigo]', pasta).textContent = campo.value;
    $('[data-pe=area]', pasta).textContent = dia === '1' ? 'LT-CNT' : 'MT-CHSA';
    $('[data-pe=serie]', pasta).textContent = serie;
    $('[data-falta]', pasta).hidden = !!par;
    saida.hidden = !par;
    /* a cada escolha as folhas entram e saem de novo */
    if (mexeu && par && !MP.calmo()) { pasta.classList.remove('cheia'); void pasta.offsetWidth; }
    pasta.classList.toggle('cheia', !!par);
    MP.humor(arquivo, par ? 'riso' : 'pensa');
    if (!par) return;
    const nome = velho ? `${serie}ª série, ${dia}º dia, prova de 2025` : `${serie}ª série, ${dia}º dia, caderno ${versao}`;
    $('[data-nome]', pasta).textContent = nome;
    $('[data-aviso]', pasta).textContent = velho?.aviso || (velho ? `É a versão 1 da prova principal. O PDF tem ${velho.tamanho}.` : 'PDF oficial, no site da Vunesp. Cada caderno tem o seu gabarito.');
    for (const a of $$('[data-elo]', pasta)) a.href = par[a.dataset.elo];
    leva.dataset.texto = `Oi! Estou corrigindo a prova do Provão ${velho ? 'de 2025' : 'de 2026'} (${serie}ª série, ${dia}º dia${velho ? '' : `, caderno ${versao}`}) e não entendi a questão `;
    if (mexeu) requestAnimationFrame(() => saida.scrollIntoView({block: 'nearest', behavior: MP.calmo() ? 'auto' : 'smooth'}));
  };
  acha.addEventListener('change', e => {
    mostra(true);
    /* a soma dos dois dias, logo abaixo, usa a mesma série */
    if (e.target.name === 'serie') for (const r of $$('[data-somar] [name=serie]')) r.checked = r.value.includes(e.target.value + 'ª');
  });
  acha.addEventListener('submit', e => e.preventDefault());
  if (location.hash === '#treinar-2025') { de2025.checked = true; requestAnimationFrame(() => acha.scrollIntoView()); }
  mostra();
}

/* ── A soma dos dois dias responde sem recarregar a página ── */
const somar = $('[data-somar]');
somar?.addEventListener('submit', async e => {
  e.preventDefault();
  const botao = $('.bt', somar), saida = $('[data-soma-saida]'), erro = $('[data-soma-erro]', somar);
  botao.disabled = true;
  try {
    const r = await fetch(somar.action, {method: 'POST', body: new URLSearchParams(new FormData(somar)), signal: AbortSignal.timeout(15000)});
    const nova = new DOMParser().parseFromString(await r.text(), 'text/html'), falhou = $('[data-soma-erro]', nova).firstElementChild;
    erro.replaceChildren(...(falhou ? [falhou] : []));
    if (falhou) return $(`#dia${falhou.textContent.trim()[0]}`, somar).focus();
    saida.replaceChildren(...$('[data-soma-saida]', nova).childNodes);
    const cem = $('.cem', saida), ate = cem?.style.getPropertyValue('--a');
    if (cem && !MP.calmo()) { cem.style.setProperty('--a', 0); void cem.offsetWidth; requestAnimationFrame(() => cem.style.setProperty('--a', ate)); }
    saida.scrollIntoView({block: 'nearest', behavior: MP.calmo() ? 'auto' : 'smooth'});
  } catch { somar.submit(); }
  finally { botao.disabled = false; }
});

/* ── Pesos: a coluna do curso escolhido fica marcada ── */
const tabela = $('.pesos-tabela'), curso = MP.alvo.le();
if (tabela && curso?.area) {
  const fala = $('[data-minha-area]');
  for (const c of $$(`[data-area="${curso.area}"]`, tabela)) c.classList.add('minha');
  fala.textContent = `A coluna amarela é a de ${curso.nome.split(',')[0]}, o seu curso.`;
  fala.hidden = false;
}

/* ── Candidato por vaga: trocou quem entra na conta, as pilhas crescem e o número também ── */
const divisao = $('[data-divisao]');
divisao?.addEventListener('change', e => {
  const n = e.target.value, taxa = $('[data-divisao-taxa]', divisao);
  divisao.classList.toggle('so-primeira', n === '2');
  taxa.textContent = n;
  taxa.classList.remove('troca'); void taxa.offsetWidth; taxa.classList.add('troca');
  $('[data-divisao-pessoas]', divisao).textContent = e.target.dataset.pessoas;
  for (const f of $$('[data-divisao-fala]', divisao)) f.hidden = f.dataset.divisaoFala !== n;
});

/* ── A lista anda: alguém da frente sai, todo mundo sobe um lugar e entra gente nova no fim ── */
const lista = $('[data-lista-gente]');
if (lista) {
  const botao = $('[data-lista-anda]'), fala = $('[data-lista-fala]'), inicio = lista.innerHTML, rotulo = botao.lastChild;
  let termina = null, primeira = true;
  const arruma = () => [...lista.children].forEach((li, i) => {
    $('b', li).textContent = `${i + 1}º`;
    li.classList.toggle('vez', !i);
    $('small', li).textContent = i ? '' : 'chamado';
  });
  const conta = (saiu, onde) => {
    if (onde === 1) {
      fala.textContent = 'Chegou a sua vez: a vaga é sua!';
      rotulo.textContent = 'Começar de novo';
      botao.dataset.fim = '1';
      const eu = $('.voce', lista), r = eu.getBoundingClientRect();
      MP.humor($('svg', eu), 'riso');
      MP.festeja(r.left + r.width / 2, r.top);
    } else fala.textContent = `O ${saiu}º ${saiu === 1 ? 'preferiu outra universidade' : 'se matriculou em outro curso'}. Você subiu para o ${onde}º lugar.`;
  };
  botao.addEventListener('click', () => {
    termina?.();
    if (botao.dataset.fim) {
      delete botao.dataset.fim;
      lista.innerHTML = inicio;
      rotulo.textContent = 'Tirar alguém da frente';
      fala.textContent = 'Você está em 5º lugar. Faça a lista andar.';
      primeira = true;
      return;
    }
    const gente = [...lista.children], onde = gente.findIndex(li => li.matches('.voce')), quem = primeira ? 0 : Math.floor(Math.random() * onde), sai = gente[quem];
    primeira = false;
    const novo = document.createElement('li');
    novo.innerHTML = `<b></b><i style="--w:${48 + Math.floor(Math.random() * 32)}%"></i><small></small>`;
    const anda = () => {
      clearTimeout(espera);
      termina = null;
      const antes = new Map(gente.map(li => [li, li.offsetTop]));
      sai.remove();
      lista.append(novo);
      arruma();
      if (!MP.calmo()) for (const li of lista.children) {
        const passo = (antes.get(li) ?? li.offsetTop + 44) - li.offsetTop;
        if (passo) li.animate([{transform: `translateY(${passo}px)`}, {transform: 'none'}], {duration: 420, easing: 'cubic-bezier(.3,1.25,.5,1)'});
      }
      conta(quem + 1, onde);
    };
    let espera;
    if (MP.calmo()) return anda();
    sai.classList.add('saiu');
    $('small', sai).textContent = quem ? 'foi para outro curso' : 'não quis a vaga';
    termina = anda;
    espera = setTimeout(anda, 620);
  });
}

/* ── Provão, Fuvest ou Enem: com a escola e o ano, cada prova diz se já vale ── */
const qual = $('[data-qual]');
if (qual) {
  const provas = $$('[data-caminho]'), abre = (c, sim) => { c.classList.toggle('aberto', sim); $('.caminho-abre', c).setAttribute('aria-expanded', sim); };
  for (const c of provas) $('.caminho-abre', c).addEventListener('click', () => abre(c, !c.classList.contains('aberto')));
  const doLink = () => { const c = provas.find(x => '#' + x.id === location.hash); if (c) abre(c, true); };
  addEventListener('hashchange', doLink);
  doLink();
  const situacao = (prova, publica, ano) => {
    if (prova === 'provao') return !publica ? ['nao', 'Só para a rede pública'] : ano === 'fim' ? ['nao', 'Só para quem ainda estuda'] : ['vale', ano === '3' ? 'Vale: é a última parte da nota' : 'Vale desde já: soma na nota'];
    return ano === '3' || ano === 'fim' ? ['vale', 'Vale para a faculdade'] : ['treino', 'Por enquanto, só de treino'];
  };
  const HUMOR = {vale: 'riso', treino: 'foco', nao: 'dorme'};
  qual.addEventListener('change', () => {
    const escola = qual.elements.escola.value, ano = qual.elements.ano.value;
    if (!escola || !ano) return;
    const ditos = provas.map(c => {
      const [classe, frase] = situacao(c.dataset.caminho, escola === 'publica', ano), selo = $('[data-vale]', c);
      c.classList.remove('vale', 'treino', 'nao');
      c.classList.add(classe);
      MP.humor($('svg', c), HUMOR[classe]);
      selo.hidden = false;
      $('span', selo).textContent = frase;
      $('use', selo)?.setAttribute('href', $('use', selo).getAttribute('href').replace(/#.*/, {vale: '#circle-check', treino: '#notebook-pen', nao: '#minus'}[classe]));
      selo.classList.remove('troca'); void selo.offsetWidth; selo.classList.add('troca');
      return `${$('h3', c).textContent}: ${frase}.`;
    });
    $('[data-qual-fala]').textContent = ditos.join(' ');
    $('[data-leva-qual]').dataset.texto = `Oi! ${ano === 'fim' ? 'Já terminei o ensino médio' : `Estou no ${ano === '3' ? '3º ano' : `${ano}º ano`}`} em escola ${escola === 'publica' ? 'pública' : 'particular'}. Quais vestibulares vale a pena eu fazer e por onde começo?`;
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
