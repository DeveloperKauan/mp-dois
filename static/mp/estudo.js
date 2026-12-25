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
    const r = await fetch(somar.action, {method: 'POST', body: new URLSearchParams(new FormData(somar)), signal: AbortSignal.timeout?.(15000)});
    const nova = new DOMParser().parseFromString(await r.text(), 'text/html'), falhou = $('[data-soma-erro]', nova).firstElementChild;
    erro.replaceChildren(...(falhou ? [falhou] : []));
    if (falhou) return $(`#dia${falhou.textContent.trim()[0]}`, somar).focus();
    saida.replaceChildren(...$('[data-soma-saida]', nova).childNodes);
    $('.cem', saida)?.classList.add('enche');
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

/* ── Provão, Fuvest ou Enem: com a escola e o ano, cada prova diz se já vale ── */
const qual = $('[data-qual]');
if (qual) {
  const provas = $$('[data-caminho]'), abre = (c, sim) => { c.classList.toggle('aberto', sim); $('.caminho-abre', c).setAttribute('aria-expanded', sim); };
  for (const c of provas) $('.caminho-abre', c).addEventListener('click', () => abre(c, !c.classList.contains('aberto')));
  const doLink = () => { const c = provas.find(x => '#' + x.id === location.hash); if (c) { abre(c, true); c.scrollIntoView(); } };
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
})();
