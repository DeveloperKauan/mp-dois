// Os links e as grades funcionam sem script. Com ele, só um mês ocupa a página.
(() => {
  const indice = document.querySelector('.cal-indice');
  const meses = [...document.querySelectorAll('.cal-mes')];
  if (!indice || !meses.length) return;
  const links = [...indice.querySelectorAll('a')];
  function selecionar(mes, dia) {
    const painel = mes.querySelector('.cal-leitura');
    const botao = painel.querySelector('button');
    const datas = [...mes.querySelectorAll('[data-etapas]')];
    const eventos = [...mes.querySelectorAll('.cal-eventos > li')];
    const ids = dia?.dataset.etapas.split(' ') || [];
    for (const d of datas) {
      if (dia === d) d.setAttribute('aria-current', 'true');
      else d.removeAttribute('aria-current');
    }
    for (const evento of eventos) evento.hidden = !!dia && !ids.includes(evento.id);
    painel.hidden = false;
    const data = dia ? dia.querySelector('time').dateTime.split('-').reverse().slice(0, 2).join('/') : '';
    painel.querySelector('p').textContent = dia ? 'Agenda de ' + data : 'Agenda do mês';
    botao.textContent = dia ? 'Ver mês inteiro' : 'Ver um dia';
    mes.dataset.dia = dia ? dia.querySelector('time').dateTime : '';
  }
  for (const mes of meses) {
    mes.querySelector('.cal-todas').addEventListener('click', () => {
      const dia = mes.dataset.dia ? null : mes.querySelector('[data-etapas]');
      selecionar(mes, dia);
    });
    for (const dia of mes.querySelectorAll('[data-etapas]')) {
      dia.addEventListener('click', () => selecionar(mes, dia));
    }
  }
  function atualizar(rolar) {
    const alvo = document.getElementById(location.hash.slice(1));
    const mes = alvo?.closest('.cal-mes') || document.getElementById(indice.dataset.mesInicial) || meses[0];
    for (const item of meses) item.hidden = item !== mes;
    const dias = [...mes.querySelectorAll('[data-etapas]')];
    const evento = alvo?.closest('.cal-eventos > li');
    const diaAtual = dias.find(d => d.querySelector('time').dateTime === mes.dataset.dia);
    const paraEvento = e => dias.find(d => d.dataset.etapas.split(' ').includes(e));
    const proxima = document.querySelector('.mp-proxima-data a');
    const dia = evento
      ? (diaAtual?.dataset.etapas.split(' ').includes(evento.id) ? diaAtual : paraEvento(evento.id))
      : (diaAtual || paraEvento(proxima?.hash.slice(1)) || dias[0]);
    selecionar(mes, dia);
    for (const link of links) {
      const ativo = alvo?.id === 'meses-sem-dia' ? alvo : mes;
      if (link.hash === '#' + ativo.id) link.setAttribute('aria-current', 'location');
      else link.removeAttribute('aria-current');
    }
    if (rolar && alvo) {
      if (alvo.hasAttribute('tabindex')) alvo.focus({preventScroll:true});
      alvo.scrollIntoView({block:'start'});
    }
  }
  window.addEventListener('hashchange', () => atualizar(true));
  atualizar(Boolean(location.hash));
})();
