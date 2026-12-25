'use strict';
const $ = (s) => document.querySelector(s),
  $$ = (s) => [...document.querySelectorAll(s)],
  main = $('main'),
  modal = $('dialog'),
  KEY = 'prepara.ritmo.v1',
  { portal, grupo, canal, prepara } = document.body.dataset;
function memory() {
  try {
    const value = JSON.parse(localStorage.getItem(KEY));
    if (
      value &&
      Object.hasOwn(tracks, value.cfg.goal) &&
      durations.includes(value.cfg.time) &&
      Number.isInteger(value.cfg.focus) &&
      subjects[value.cfg.focus] &&
      /^([01]\d|2[0-3]):[0-5]\d$/.test(value.cfg.hour) &&
      (!value.cfg.end || /^\d{4}-\d{2}-\d{2}$/.test(value.cfg.end)) &&
      value.cfg.byDay &&
      Array.isArray(value.cfg.days) &&
      Array.isArray(value.skip) &&
      value.changes &&
      Array.isArray(value.log) &&
      [...value.log, value.active]
        .filter(Boolean)
        .every(
          (x) =>
            subjects[x.id] && durations.includes(x.mins) && x.notes && (x.id >= 4 || EXERCISES[x.variant]),
        )
    )
      return value;
  } catch {}
  return null;
}
let saveWait,
  state = memory(),
  persist = !!state,
  draft = state ? null : seed(),
  route = '',
  undo = null,
  toastID,
  miniDay = today(),
  now = today(),
  teamExample = 0,
  // Em qual parada o Nuno estava: a tela é refeita a cada passo e ele continua dali.
  volteiAte = null,
  corridaID;
const ic = (nome, tamanho = 20) =>
  `<svg class="ic" width="${tamanho}" height="${tamanho}" aria-hidden="true" focusable="false"><use href="/static/icones.svg#${nome}"/></svg>`;
const poses = Object.fromEntries(
  [...$('#nunos').content.children].map((el) => [el.dataset.pose, el.innerHTML]),
);
const safe = (x) =>
  String(x ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;');
const btn = (key, label, cl = 'elo', attr = '') =>
  `<button type="button" class="${cl}" data-act="${key}" ${attr}>${label}</button>`;
const elo = (key, label, cl = '', attr = '') =>
  `<a href="#${key}" class="${cl}" data-act="${key}" ${attr}>${label}</a>`;
const on = (v) => 'aria-pressed="' + !!v + '"',
  opt = (v, name, sel) => `<option value="${safe(v)}" ${sel ? 'selected' : ''}>${safe(name)}</option>`;
const dataLonga = (d) =>
    parseDay(d).toLocaleDateString('pt-BR', { weekday: 'long', day: 'numeric', month: 'long' }),
  diaDoMes = (d) => parseDay(d).toLocaleDateString('pt-BR', { day: 'numeric', month: 'long' });
const maiuscula = (t) => t[0].toUpperCase() + t.slice(1);
const quantas = (n, um, varios) => `${n} ${n === 1 ? um : varios}`;
// “Hoje é dia de porcentagem”: só os temas da lista perdem a maiúscula.
const noMeio = (x) =>
  subjects.some((s) => s[1] === x.topic) ? x.topic[0].toLowerCase() + x.topic.slice(1) : x.topic;
function message(text, canUndo = false) {
  clearTimeout(toastID);
  const n = $('.toast');
  (modal.open ? modal : document.body).append(n);
  n.innerHTML = `<span>${safe(text)}</span>` + (canUndo ? btn('undo', 'Desfazer', '') : '');
  n.hidden = true;
  void n.offsetWidth;
  n.hidden = false;
  toastID = setTimeout(() => (n.hidden = true), 5200);
}
function save() {
  if (!persist || !state) return;
  try {
    localStorage.setItem(KEY, JSON.stringify(state));
  } catch {
    persist = false;
    message('Não foi possível salvar. Mantenha esta aba aberta.');
  }
}
function pop(title, body) {
  modal.innerHTML = `${btn('close', ic('x', 22), 'folha-fechar', 'aria-label="Fechar"')}<h2 id="modalTitle">${title}</h2>${body}`;
  if (!modal.open) modal.showModal();
  else modal.querySelector('button').focus();
}
function go(where, replace = false) {
  if (modal.open) modal.close();
  if (route === 'focus' && where !== 'focus') stopClock();
  if (state && where === 'start') where = 'today';
  if (!state && ['today', 'week', 'progress', 'focus', 'end'].includes(where)) where = 'start';
  if (where === 'focus' && !state.active) where = 'today';
  if (where === 'end' && !state.log.length) where = 'today';
  if (where === 'start' && route === 'setup') draft = seed();
  const changed = route !== where;
  // Da sessão para o fim da sessão, o Nuno completa a volta. Nas outras telas ele já começa no lugar.
  if (changed && !(route === 'focus' && where === 'end')) volteiAte = null;
  route = where;
  if (location.hash !== '#' + where) history[replace ? 'replaceState' : 'pushState']({}, '', '#' + where);
  render();
  if (changed) {
    window.scrollTo({ top: 0, behavior: 'instant' });
    main.focus({ preventScroll: true });
  }
}
const home = () => (state ? 'today' : 'start');
const abas = [
  ['today', 'house', 'Hoje'],
  ['week', 'calendar-days', 'Semana'],
  ['progress', 'chart-no-axes-column', 'Progresso'],
  ['materiais', 'book-open', 'Materiais'],
];
function render() {
  const isApp = state && ['today', 'progress', 'week', 'end', 'materiais'].includes(route),
    focus = route === 'focus',
    classMode = ['treino', 'turmas'].includes(route);
  const atual = (k) => (route === k || (route === 'end' && k === 'today') ? 'aria-current="page"' : '');
  const acoes = focus
    ? btn('pause', ic('pause', 18) + 'Pausar e sair', 'bt bt-2 bt-p')
    : isApp
      ? btn('settings', ic('sliders-horizontal', 18) + '<span>Ajustes</span>', 'bt bt-2 bt-p')
      : route === 'setup'
        ? btn('home', 'Cancelar', 'bt bt-2 bt-p')
        : route === 'school'
          ? btn('home', 'Sou estudante', 'bt bt-2 bt-p')
          : classMode
            ? btn('school', 'Para escolas', 'bt bt-2 bt-p')
            : elo('materiais', 'Materiais', 'elo') +
              elo('school', 'Para escolas', 'elo') +
              btn(state ? 'today' : 'setup', state ? 'Meu plano' : 'Criar plano', 'bt bt-p');
  $('header').innerHTML =
    `<div class="topo-miolo"><a class="marca" href="#${home()}" data-act="home" aria-label="Plano da semana, início"><span class="marca-selo">${poses.rosto}</span><span class="marca-nome">Plano da semana</span></a>${isApp ? `<nav class="rotas" aria-label="Seu plano">${abas.map(([k, , t]) => elo(k, t, '', atual(k))).join('')}</nav>` : ''}<div class="topo-acoes">${acoes}</div></div>`;
  const barra = $('.barra');
  barra.hidden = !isApp;
  barra.innerHTML = isApp
    ? abas.map(([k, i, t]) => elo(k, ic(i, 23) + `<span>${t}</span>`, '', atual(k))).join('')
    : '';
  document.body.className = route + (isApp ? ' app' : '');
  $('#turma').hidden = !classMode;
  $('#screen').hidden = classMode;
  $('#screen').innerHTML = classMode
    ? ''
    : (
        {
          materiais: resources,
          start: landing,
          setup: setup,
          today: dashboard,
          week: weekly,
          progress: progress,
          focus: lesson,
          end: result,
          school: schools,
        }[route] || landing
      )();
  $('footer').hidden = focus || route === 'setup';
  $('footer').innerHTML =
    `<div class="rodape-corpo"><div class="miolo rodape-base"><p>${isApp ? (persist ? 'Seu plano está salvo neste navegador.' : 'Seu plano existe só nesta aba.') : 'Um plano de estudos do Meu Provão. É gratuito e funciona sem internet depois da primeira visita.'}</p>${elo('school', 'Para escolas')}<a href="${portal}/monitoria" target="_blank" rel="noopener noreferrer">Monitoria gratuita</a>${prepara ? `<a href="${safe(prepara)}" target="_blank" rel="noopener noreferrer">Prepara, cursinho digital</a>` : ''}${btn(isApp ? 'settings' : 'privacy', isApp ? 'Meus dados' : 'Privacidade', 'rodape-dados')}<a href="${portal}/">Meu Provão</a></div></div>`;
  document.title =
    {
      today: 'Hoje',
      week: 'Minha semana',
      focus: 'Sessão de estudo',
      progress: 'Progresso',
      end: 'Sessão concluída',
      school: 'Para escolas',
      setup: 'Montar minha semana',
      materiais: 'Materiais',
      treino: 'Diagnóstico da turma',
      turmas: 'Relatório da turma',
    }[route] + ' | Plano da semana';
  if (route === 'start') document.title = 'Plano da semana | Meu Provão';
  if (focus) updateTimer();
  if (route === 'start') refreshPreview();
  else corre();
  if (route === 'turmas') requestAnimationFrame(() => $('#turmas').scrollIntoView());
}

/* A sessão em quatro passos. A barra de cada um se enche quando ele termina, como na calculadora. */
function volta(x, idx = 0, nomes = null) {
  const p = parts(x);
  return `<div class="trilha volta" data-parada="${idx}" style="--n:${p.length}"><ol class="volta-trechos">${p
    .map(
      ([nome, m], i) =>
        `<li class="${i < idx ? 'feito' : ''}"><a${i === idx ? ' aria-current="step"' : ''}><i></i><b>${nomes?.[i] ? `<span class="longo">${nomes[i]}</span><span class="curto">${nome}</span>` : nome}</b><small>${m} min</small></a></li>`,
    )
    .join('')}</ol></div>`;
}
/* O Nuno ao lado do título, com a cara do momento. */
const comNuno = (texto, humor) =>
  `<div class="com-nuno"><div>${texto}</div><div class="volta-nuno nuno-toque" aria-hidden="true">${poses[humor]}</div></div>`;
/* Quando um passo termina, a barra dele se enche na frente da pessoa. */
function corre() {
  const v = $('#screen .volta');
  clearTimeout(corridaID);
  if (!v) {
    volteiAte = null;
    return;
  }
  const ate = Number(v.dataset.parada),
    de = volteiAte ?? ate;
  volteiAte = ate;
  if (MP.calmo()) return;
  if (de < ate) {
    const novos = [...v.querySelectorAll('li')].slice(de, ate);
    novos.forEach((li) => li.classList.remove('feito'));
    void v.offsetWidth;
    novos.forEach((li) => li.classList.add('feito'));
  }
  if (route !== 'end') return;
  corridaID = setTimeout(() => {
    const r = $('#screen .volta-nuno').getBoundingClientRect();
    MP.festeja(r.left + r.width / 2, r.top + r.height / 3, 34);
  }, 320);
}

/* Um dia por linha. O medidor à direita é o tempo de estudo, de 0 a 45 minutos. */
const nomeDoDia = (d) => (d === today() ? 'Hoje' : DAYS[day(d)]);
const minutosDoDia = (x) => (x.id == null || x.kind === 'end' ? 0 : x.mins);
const temaDoDia = (x) =>
  x.id != null ? x.topic : x.kind === 'end' ? 'Depois da prova' : 'Dia livre';
const detalheDoDia = (x) =>
  ({ done: 'Concluído', active: 'Em andamento', review: 'Revisão de ' + subjects[x.id ?? 0][0], end: 'Escolher outro objetivo' })[
    x.kind
  ] || (x.id != null ? subjects[x.id][0] : 'Incluir um estudo');
function miolo(x, curto) {
  const tem = x.id != null;
  return `<span class="dia-quando"><b>${nomeDoDia(x.d)}</b> ${Number(x.d.slice(-2))}</span><span class="dia-raia"><span class="dia-icone">${ic(tem ? subjects[x.id][2] : 'sun', 22)}</span><span class="dia-nome"><b>${safe(temaDoDia(x))}</b>${curto ? '' : `<small>${safe(detalheDoDia(x))}</small>`}</span></span><span class="dia-fim">${x.kind === 'done' ? ic('circle-check', 24) : tem ? `${x.mins} min` : curto ? '' : ic('plus')}</span>`;
}
const classeDoDia = (x, resto = '') =>
  `dia line ${resto} ${x.kind === 'done' ? 'dia-feito' : ''} ${x.id == null ? 'dia-livre' : ''}`;
const rows = (lines) =>
  `<div class="dias">${lines.map((x) => `<button type="button" class="${classeDoDia(x)}" data-act="slot:${x.d}" style="--m:${minutosDoDia(x)}">${miolo(x)}</button>`).join('')}</div>`;
function times(t, action = 'time') {
  return `<div class="escolhas segments" role="group" aria-label="Tempo de estudo">${durations.map((v) => btn(action + ':' + v, v + ' min', 'chip', on(v === t))).join('')}</div>`;
}
const PASSOS = ['Tentar lembrar', 'Ver um exemplo', 'Praticar', 'Anotar o que aprendi'];
function preview() {
  const data = makeWeek(draft);
  return `<div class="semana-topo"><h2>Sua semana</h2><span class="badge" aria-live="polite"></span></div>
 <div class="dias dias-curtos days">${data.map((x) => `<button type="button" class="${classeDoDia(x, 'date')}" data-act="peek:${x.d}" style="--m:${minutosDoDia(x)}" ${x.id == null ? 'disabled' : ''}>${miolo(x, true)}</button>`).join('')}</div>`;
}
/* Na chegada, a sessão do dia passa inteira, passo por passo. Trocar o tempo ou o dia começa outra. */
function refreshPreview() {
  const data = makeWeek(draft),
    sel = data.find((x) => x.d === miniDay && x.id != null) ||
      data.find((x) => x.id != null) || { ...data[0], id: 0, topic: 'Porcentagem' };
  $('.badge').textContent = quantas(data.filter((x) => x.id != null).reduce((n, x) => n + x.mins, 0), 'minuto', 'minutos');
  $$('#demoPlan .dia').forEach((el, i) => {
    el.style.setProperty('--m', minutosDoDia(data[i]));
    el.setAttribute('aria-pressed', data[i].d === sel.d);
    if (data[i].id != null) el.querySelector('.dia-fim').textContent = data[i].mins + ' min';
  });
  clearTimeout(corridaID);
  $('#demoVolta').innerHTML =
    comNuno(`<h2 class="item">${sel.d === today() ? 'Hoje' : parseDay(sel.d).toLocaleDateString('pt-BR', { weekday: 'long' }).replace('-feira', '')}: ${sel.mins} minutos de ${safe(noMeio(sel))}</h2>`, 'pensa') +
    volta(sel, 0, PASSOS.map((t, i) => (i === 2 && sel.id === 4 ? 'Escrever' : t)));
  if (MP.calmo()) return;
  const v = $('#demoVolta .volta'),
    nuno = $('#demoVolta .nuno'),
    passos = [...v.querySelectorAll('li')];
  const anda = (i) => {
    if (!v.isConnected) return;
    passos.forEach((li, k) => {
      li.classList.toggle('feito', k < i);
      if (k === i) li.firstElementChild.setAttribute('aria-current', 'step');
      else li.firstElementChild.removeAttribute('aria-current');
    });
    MP.humor(nuno, ['pensa', 'oculos', 'foco', 'aberto', 'feliz'][i]);
    if (i < passos.length) corridaID = setTimeout(() => anda(i + 1), 1500);
  };
  const chegou = new IntersectionObserver(
    ([e]) => {
      if (!e.isIntersecting) return;
      chegou.disconnect();
      corridaID = setTimeout(() => anda(1), 900);
    },
    { threshold: 0.6 },
  );
  chegou.observe(v);
}
/* A monitoria: o convite no fim da página e a dúvida da sessão, pronta para colar no grupo. */
const linkDoGrupo = (classe, texto, extra = '') =>
  `<a class="${classe}" href="${safe(grupo)}" ${canal ? 'data-grupo-monitoria data-origem-monitoria="estudar"' : ''} target="_blank" rel="noopener noreferrer" ${extra}>${texto}</a>`;
const convite = () =>
  `<section class="convite" aria-labelledby="titulo-convite"><div class="miolo convite-grade"><div class="turma convite-turma" aria-hidden="true">${poses.turma}</div>
 <div class="convite-texto"><h2 id="titulo-convite">Travou no plano? Pergunta pra turma</h2><p>Na monitoria gratuita, universitários ajudam com a prova, a nota, o curso e a matrícula.</p>
 <div class="acoes">${linkDoGrupo('bt bt-papel bt-g', ic('message-circle', 22) + ({ whatsapp: 'Entrar no grupo do WhatsApp', discord: 'Entrar pelo Discord' }[canal] || 'Ver como falar com a equipe'))}</div></div></div></section>`;
function duvida(l) {
  const q = l.id < 4 && EXERCISES[l.variant],
    escrito = (l.notes[3] || '').trim().replace(/[.\s]+$/, ''),
    // “Não entendi” no meio da frase perde a maiúscula; “IMC” continua como está.
    anotei = /^\p{Lu}(\p{Ll}|\s)/u.test(escrito) ? escrito[0].toLowerCase() + escrito.slice(1) : escrito;
  if (l.ok === false)
    return `Oi! Estudei ${noMeio(l)} e errei esta: “${q.enunciado}” Marquei ${q.alternativas[l.answer]} e a resposta é ${q.alternativas[q.gabarito]}. ${anotei ? `Minha dúvida: ${anotei}.` : 'Alguém me explica?'}`;
  return `Oi! Estudei ${noMeio(l)} hoje e ainda ficou uma dúvida: ${anotei || '___'}. Alguém me explica?`;
}
const levar = (l) =>
  `<section class="levar-duvida" aria-labelledby="titulo-levar"><div class="secao-topo com-rosto"><div><h2 id="titulo-levar">Leve essa dúvida para a monitoria</h2><p>Universitários respondem no grupo, de graça. A mensagem já está escrita, é só ajustar.</p></div>${poses.cerebro}</div>
 <div class="mensagem"><label class="mensagem-balao"><span class="so-leitor">Sua mensagem</span><textarea rows="4" maxlength="700" id="recado-grupo">${safe(duvida(l))}</textarea></label>
 ${linkDoGrupo('bt bt-g', ic('copy', 22) + ({ whatsapp: 'Copiar e abrir o WhatsApp', discord: 'Copiar e abrir o Discord' }[canal] || 'Copiar e ver como falar com a equipe'), 'data-copia')}
 <p class="miudo apagado" role="status" id="recado-aviso">A mensagem fica no seu aparelho até você colar no grupo. Não mande RG, CPF, boletim ou senha.</p></div></section>`;
function landing() {
  if (!draft || !draft.cfg.days.includes(day(today())) || draft.cfg.end) draft = seed();
  return `<section class="capa hero"><div class="miolo hero-grade"><div class="hero-texto"><a class="elo volta-casa" href="${portal}/estudar">${ic('arrow-left', 18)}Voltar ao Meu Provão</a><h1>Quanto tempo você tem hoje?</h1>
 <p class="capa-texto">Escolha o tempo e veja a sua semana de estudo pronta. Se um dia apertar, o plano se ajusta sem acumular matéria.</p>
 ${times(draft.cfg.time)}<div class="acoes">${btn('setup', 'Montar minha semana', 'bt bt-g primary')}<small>Grátis e sem cadastro</small></div></div>
 <div id="demoPlan" class="semana">${preview()}</div></div><div class="miolo" id="demoVolta"></div></section>
 <section class="secao"><div class="miolo"><div class="secao-topo"><h2>Semana boa é a que cabe na sua vida</h2></div>
 <ul class="raias ajustes">${[
   ['timer', 'Só sobraram 5 minutos?', 'Encurte a sessão de hoje. Os outros dias continuam como estavam.'],
   ['circle-help', 'Um assunto travou?', 'Marque a dúvida e ele volta antes, na próxima revisão.'],
   ['rotate-ccw', 'Perdeu um dia?', 'Retome com uma sessão de cada vez, sem dobrar o trabalho de amanhã.'],
 ]
   .map(([i, t, p]) => `<li><span class="raia-icone">${ic(i, 24)}</span><h3>${t}</h3><p>${p}</p></li>`)
   .join('')}</ul><div class="acoes">${btn('materiais', ic('book-open', 20) + 'Começar por uma matéria', 'bt bt-2')}</div></div></section>
 ${convite()}`;
}
function setup() {
  if (!draft) draft = structuredClone(state || seed());
  if (draft.cfg.end < today()) draft.cfg.end = '';
  const c = draft.cfg;
  return `<div class="miolo montar"><div><h1>${state ? 'Ajuste sua semana' : 'Sua primeira semana'}</h1>
 <p class="capa-texto">Dá para mudar tudo depois.</p><form id="plan">
 <div class="campos-2"><label class="campo">Seu objetivo<select id="goal">${Object.keys(tracks)
   .map((t) => opt(t, t, c.goal === t))
   .join('')}</select></label>
 <label class="campo">O que mais precisa de treino<select id="priority">${subjects.map((t, i) => opt(i, t[0], c.focus === i)).join('')}</select></label></div>
 <p class="nota">${ic('lightbulb')}<span id="trackTip" aria-live="polite">${tracks[c.goal].tip}</span></p>
 <label id="personal" class="campo" ${c.focus !== 5 ? 'hidden' : ''}>Assunto ou material<input id="custom" maxlength="56" placeholder="Ex. Caderno de química, capítulo 3" value="${safe(c.custom)}" ${c.focus === 5 ? 'required' : ''}></label>
 <label class="caixa"><input type="checkbox" id="only" ${c.only ? 'checked' : ''}><span>Estudar só essa matéria</span></label>
 <fieldset><legend>Em quais dias dá para estudar?</legend><div class="dias-semana">${week(today())
   .map((d) => btn('day:' + day(d), DAYS[day(d)], 'date', on(c.days.includes(day(d)))))
   .join('')}</div></fieldset>
 <fieldset><legend>Quanto tempo por dia?</legend>${times(c.time)}</fieldset>
 <details class="dobra" ${c.end ? 'open' : ''}><summary>Horário e data da prova</summary><div class="dobra-corpo campos-2"><label class="campo">Horário para a agenda<input type="time" required id="hour" value="${c.hour}"></label><label class="campo">Data da prova, se houver<input type="date" id="limit" min="${today()}" value="${c.end < today() ? '' : c.end}"></label></div></details>
 <div class="guardar"><label class="caixa"><input type="checkbox" id="remember" ${state ? (persist ? 'checked' : '') : ''}><span>Guardar meu plano e minhas notas neste navegador</span></label>
 <small>${persist ? 'Se você desmarcar e atualizar, a cópia salva é apagada. O plano continua nesta aba até você fechar a página.' : 'Em um computador compartilhado, deixe desmarcado. O plano some quando você fechar a aba.'}</small></div>
 <p id="estimate" aria-live="polite"></p>
 <button class="bt bt-g primary">${state ? 'Atualizar plano' : 'Ver meu plano'}</button></form></div>
 <aside class="semana" aria-label="Como fica a sua semana"><div class="semana-topo"><h2>Como fica</h2></div><div class="dias dias-curtos" id="amostra"></div></aside></div>`;
}
function estimate() {
  const semana = makeWeek(draft),
    n = semana.filter((x) => x.id != null && x.kind !== 'done');
  $('#estimate').textContent = n.length
    ? `${quantas(n.length, 'sessão', 'sessões')} nos próximos 7 dias, ${n.reduce((a, b) => a + b.mins, 0)} minutos no total.`
    : 'Nenhuma sessão nos próximos 7 dias.';
  const caixa = $('#amostra');
  if (!caixa.children.length)
    caixa.innerHTML = semana.map(() => '<div></div>').join('');
  [...caixa.children].forEach((el, i) => {
    el.className = classeDoDia(semana[i]);
    el.innerHTML = miolo(semana[i], true);
    el.style.setProperty('--m', minutosDoDia(semana[i]));
  });
}
function reason(x) {
  return (
    {
      focus: 'Você escolheu essa matéria como prioridade.',
      review: 'Está na hora de voltar a esse assunto.',
      mix: 'Uma pausa na matéria principal para variar o estudo.',
      pick: 'Você escolheu esse tema para hoje.',
    }[x.kind] || ''
  );
}
function dashboard() {
  const slots = makeWeek(state, today(), 8),
    x = slots[0],
    more = slots.slice(1).filter((y) => y.id != null),
    active = x.kind === 'active',
    finished = x.kind === 'done',
    ready = x.id != null && !finished,
    l = lastOf(state, x.id);
  const title = active
    ? 'Continue de onde parou'
    : ready
      ? (x.kind === 'review' ? 'Hoje é dia de rever ' : 'Hoje é dia de ') + noMeio(x)
      : finished
        ? 'O treino de hoje está feito'
        : x.kind === 'end'
          ? 'Hora de escolher uma nova meta'
          : 'Hoje é dia livre';
  const hint = active
    ? `${x.topic}, etapa ${x.idx + 1} de 4. O seu rascunho está guardado.`
    : ready
      ? `${subjects[x.id][0]}, ${x.mins} minutos. ${reason(x)}`
      : finished
        ? `Você concluiu ${noMeio(x)}. As suas notas estão no caderno.`
        : x.kind === 'end'
          ? 'A data da sua prova passou. O caderno continua aqui.'
          : more.length
            ? 'O próximo estudo é ' + dataLonga(more[0].d) + '. Se quiser, comece agora.'
            : 'Você decide qual será o próximo passo.';
  return `<section class="capa hoje"><div class="miolo"><div class="hoje-topo"><p>${maiuscula(dataLonga(today()))}</p>${btn('edit', ic('sliders-horizontal', 18) + 'Editar plano')}</div>
 ${comNuno(`<h1>${safe(title)}</h1><p class="capa-texto">${safe(hint)}</p>`, finished ? 'feliz' : ready ? 'aberto' : 'dorme')}
 <div class="acoes">${btn(ready ? 'begin' : x.kind === 'end' ? 'edit' : finished ? 'progress' : 'addtoday', ready ? ic('play') + (active ? 'Continuar' : 'Começar agora') : finished ? 'Abrir meu caderno' : x.kind === 'end' ? 'Escolher objetivo' : 'Estudar agora', 'bt bt-g')}${ready && !active ? btn('slot:' + x.d, 'Mudar tempo ou tema') + btn('skip:' + x.d, 'Hoje não dá') : active ? btn('abandon', 'Descartar sessão') : finished ? btn('addtoday', 'Estudar mais um pouco') : btn('week', 'Ver a semana')}</div></div>
 ${ready || finished ? `<div class="miolo">${volta(x, finished ? 4 : active ? x.idx : 0)}</div>` : ''}</section>
 <section class="secao"><div class="miolo hoje-grade"><div><div class="secao-linha"><h2>Próximos dias</h2>${btn('week', 'Ver a semana')}</div>${more.length ? rows(more.slice(0, 3)) : '<p>Sem outras sessões nos próximos seis dias.</p>'}<div class="acoes">${btn('ics', ic('calendar-days') + 'Levar para o calendário')}</div></div>
 ${ready && l ? `<div class="recado-meu"><h2>Você anotou</h2><p class="written">${safe(l.notes[3] || l.notes[0] || 'Nada por escrito. Tente lembrar do que mudou desde a última sessão.')}</p><small>${dataLonga(l.date)}</small></div>` : ''}</div></section>`;
}
// Se hoje encerrou a semana, o próximo dia disponível ainda pode ser exportado.
function calendarSlots() {
  const slots = makeWeek(state, today(), 8);
  return slots.slice(0, slots[0].kind === 'done' ? 8 : 7).filter((x) => x.id != null && x.kind !== 'done');
}
function weekly() {
  const slots = makeWeek(state),
    n = slots.filter((x) => x.id != null && x.kind !== 'done');
  return `<div class="miolo estreito"><div class="secao-linha"><h1>Sua semana</h1>${btn('edit', ic('sliders-horizontal', 18) + 'Editar plano')}</div>
 <p class="capa-texto">De ${diaDoMes(today())} a ${diaDoMes(shift(today(), 6))}, ${quantas(n.reduce((v, x) => v + x.mins, 0), 'minuto', 'minutos')} de estudo pela frente. Toque em um dia para mudar.</p>
 ${rows(slots)}<div class="acoes">${btn('ics', ic('calendar-days') + 'Levar para o calendário', 'bt bt-2')}${btn('today', 'Voltar para hoje')}</div></div>`;
}
function slot(d, force = false) {
  const x = makeWeek(state).find((v) => v.d === d);
  if (!x) return;
  if (x.kind === 'end') {
    edit();
    return;
  }
  if (x.kind === 'done' && !force) {
    go('progress');
    return;
  }
  if (x.kind === 'active') {
    launch(x);
    return;
  }
  let id = force || x.id == null ? state.cfg.focus : x.id;
  pop(
    d === today() ? 'Hoje' : maiuscula(dataLonga(d)),
    `<form id="slot" class="pilha" data-date="${d}" data-extra="${force}"><label class="campo">Matéria<select id="choose">${subjects.map((s, i) => opt(i, `${s[0]} (${noMeio({ topic: priorityName(state.cfg, i) })})`, id === i)).join('')}</select></label><label id="slotCustom" class="campo" ${id !== 5 ? 'hidden' : ''}>Assunto ou material<input id="slotTopic" maxlength="56" value="${safe(x.id === 5 ? x.topic : state.cfg.custom)}" placeholder="Ex. Química, capítulo 3"></label><label class="campo">Tempo<select id="duration">${durations.map((m) => opt(m, m + ' min', m === x.mins)).join('')}</select></label>
 <button class="bt primary">${force ? 'Começar agora' : 'Salvar neste dia'}</button>${x.id != null && !force ? btn('skip:' + d, 'Deixar o dia livre', 'bt bt-2') : ''}</form>`,
  );
}
function weekHistory() {
  const days = week(shift(today(), -6));
  const counts = days.map((d) => state.log.filter((x) => x.date === d).length);
  const max = Math.max(...counts, 3);
  return `<div class="historia" aria-label="Sessões por dia" role="group" style="--max:${max}">${days.map((d, i) => `<div${i === 6 ? ' class="hoje"' : ''}><b>${counts[i] || ''}</b><span aria-hidden="true">${'<i></i>'.repeat(Math.min(counts[i], 6))}</span><small>${nomeDoDia(d)}<br>${Number(d.slice(-2))}<span class="so-leitor">: ${quantas(counts[i], 'sessão', 'sessões')}</span></small></div>`).join('')}</div>`;
}
const HUMOR = ['Ficou uma dúvida', 'Precisa de mais prática', 'Consegui explicar'];
function progress() {
  let all = state.log.slice().reverse(),
    recent = all.filter((x) => x.date >= shift(today(), -6));
  return `<div class="miolo estreito"><h1>Seu progresso</h1><p class="capa-texto">Nos últimos sete dias</p>
 <div class="peitos">${[
   [new Set(recent.map((x) => x.date)).size, 'dia de estudo', 'dias de estudo'],
   [recent.length, 'sessão', 'sessões'],
   [recent.filter((x) => x.review).length, 'revisão', 'revisões'],
 ]
   .map(([n, um, varios]) => `<div class="peito"><b class="peito-numero">${n}</b><span class="peito-legenda">${n === 1 ? um : varios}</span></div>`)
   .join('')}</div>
 ${all.length ? weekHistory() : ''}
 <h2 class="caderno">Seu caderno</h2><p>${all.length ? 'Abra uma sessão para reler o que você escreveu.' : 'As suas anotações aparecem aqui quando você termina uma sessão.'}</p>
 ${all
   .map(
     (x, j) => `<details class="dobra entry"><summary><span>${safe(x.topic)}<small>${maiuscula(dataLonga(x.date))}. ${HUMOR[x.level]}.</small></span></summary><div class="dobra-corpo">
 ${Object.keys(x.notes)
   .filter((n) => x.notes[n])
   .map((k) => `<div><small>${parts(x)[k][0]}</small><p class="written">${safe(x.notes[k])}</p></div>`)
   .join('')}
 ${x.ok !== null ? `<div class="nota ${x.ok ? 'nota-certo' : ''}">${ic(x.ok ? 'circle-check' : 'circle-help')}<p>${safe(EXERCISES[x.variant].enunciado)}</p><p>Você marcou <b>${safe(EXERCISES[x.variant].alternativas[x.answer])}</b>. ${safe(EXERCISES[x.variant].explicacao)}</p></div>` : ''}
 ${!state.active ? `<div>${btn('redo:' + j, 'Rever agora', 'bt bt-2 bt-p')}</div>` : ''}</div></details>`,
   )
   .join('')}
 <div class="acoes">${btn('today', 'Voltar para hoje', 'bt primary')}${all.length ? btn('download', ic('download') + 'Baixar caderno') : ''}</div></div>`;
}
function lesson() {
  const a = state.active,
    track = tracks[a.goal] || tracks[state.cfg.goal],
    i = a.idx,
    id = a.id,
    [, , , pergunta, exemplo, dica, desafio] = subjects[id],
    l = lastOf(state, id),
    q = EXERCISES[a.variant],
    answered = a.answer != null;
  const pad = (text, holder) =>
    `<label class="campo">${text}<textarea maxlength="1800" rows="4" id="draft" placeholder="${holder}">${safe(a.notes[i])}</textarea></label>`;
  const alt = [
    'De 50 figurinhas, 20% são repetidas. Restam 80% diferentes. Multiplicando 0,8 por 50, temos 40.',
    'Em “o pátio deve ter sombra porque o sol aquece os bancos”, a primeira parte é a proposta e a segunda explica por quê.',
    'Se uma viagem de 60 km leva 40 minutos na estrada e 20 no posto, o total é uma hora. A média é 60 km/h.',
    'Uma escala de 1 para 20 mil representa 200 metros por centímetro. Com 5 centímetros, temos 1 km.',
    'Se faltam linhas de ônibus à noite, quem trabalha até tarde fica sem acesso à biblioteca. Qual mudança concreta ajudaria?',
  ];
  const prompts = [
    `<h1>${pergunta}</h1>${l?.notes[3] ? `<details class="dobra"><summary>O que anotei da última vez</summary><div class="dobra-corpo"><p>${safe(l.notes[3])}</p></div></details>` : ''}<p>Antes de abrir o exemplo, tente explicar em voz alta ou escreva aqui.</p>${pad('Rascunho, se quiser', 'O que eu lembro')}`,
    `<h1>${id === 5 ? 'Use o seu material' : 'Veja um exemplo'}</h1><p class="exemplo">${a.count % 2 && alt[id] ? alt[id] : exemplo}</p><p>${dica}</p><div class="nota">${ic('lightbulb')}<p><b>Dica para ${safe({ 'Provão Paulista': 'o Provão Paulista', Enem: 'o Enem', Vestibular: 'o vestibular', 'Prova da escola': 'a prova da escola', 'Estudar por conta': 'estudar por conta' }[a.goal || state.cfg.goal])}.</b> ${track.tip}</p></div>${a.mins >= 15 ? pad('Como você explicaria isso a um colega?', 'Escreva ou responda em voz alta') : ''}`,
    id < 4
      ? `<h1 class="question">${safe(q.enunciado)}</h1>${a.count >= reading.length ? '<small>Você já viu este exercício. Tente resolver sem consultar a resposta anterior.</small>' : ''}<div class="alternativas answers ${answered ? 'respondida' : ''}">${q.alternativas.map((v, j) => btn('answer:' + j, `<b>${'ABCD'[j]}</b><span>${safe(v)}</span>`, 'alternativa ' + (answered ? (q.gabarito === j ? 'certa' : a.answer === j ? 'errada' : '') : ''), answered ? 'disabled' : '')).join('')}</div>${answered ? `<div class="nota ${a.answer === q.gabarito ? 'nota-certo' : 'nota-erro'}" id="feedback" tabindex="-1">${ic(a.answer === q.gabarito ? 'circle-check' : 'lightbulb')}<p><b>${a.answer === q.gabarito ? 'Acertou!' : 'Você marcou ' + safe(q.alternativas[a.answer]) + '. A resposta é ' + safe(q.alternativas[q.gabarito]) + '.'}</b></p><p>${safe(q.explicacao)}</p></div>` : ''}`
      : `<h1>${id === 4 ? writing[a.count % 4] : 'Agora sem consultar'}</h1><p>${id === 4 ? track.writing : 'Escolha um problema do seu material. Resolva, confira e anote onde teve dúvida.'}</p>${a.mins >= 30 ? '<p>Inclua outro exemplo em uma situação diferente e veja se a ideia funciona.</p>' : ''}${pad(id === 4 ? 'Seu parágrafo' : 'Sua tentativa', 'Você também pode fazer no papel.')}<details class="dobra"><summary>Conferir meu trabalho</summary><div class="dobra-corpo"><p>${id === 4 ? 'Dá para achar a sua posição na primeira frase? O exemplo ajuda a entender o motivo? Troque um trecho genérico por algo concreto.' : 'Compare com o material. Você repetiu o resultado ou consegue justificar cada passo?'}</p></div></details>`,
    `<h1>O que fica para a próxima?</h1><p>${id < 4 ? q.tarefa : desafio}</p>${pad('Recado para a próxima sessão', 'Uma ideia, um erro ou uma dúvida')}<div class="como-foi" role="group" aria-labelledby="como"><h2 id="como">Como foi?</h2><p>A sua resposta conclui a sessão e marca a próxima revisão.</p><div class="humores">${[
      ['Ainda tenho dúvida', 'volta logo'],
      ['Preciso praticar', 'volta em uns 3 dias'],
      ['Consigo explicar', 'volta em uma semana'],
    ]
      .map(([v, quando], j) => btn('finish:' + j, `<b>${v}</b><small>${quando}</small>`, 'choice'))
      .join('')}</div></div>`,
  ];
  return `<div class="miolo sessao lesson"><div class="secao-linha"><p><b>${safe(a.topic)}</b></p>${btn('timer', ic('clock', 18) + '<span id="timer" class="num"></span><span class="so-leitor" id="timerAction"></span>', 'bt bt-2 bt-p', 'title="Pausar ou retomar o tempo"')}</div>
 ${volta(a, i)}<div class="etapa">
 ${prompts[i]}${a.mins >= 30 && i === 2 && answered && id < 4 ? `<div class="pilha"><h2>Para ir além</h2><p>${desafio} ${a.mins === 45 ? 'Crie um segundo exemplo com outra situação e confira se o raciocínio ainda funciona.' : ''}</p>${pad('Minha explicação', 'Escreva ou use seu caderno')}</div>` : ''}</div>
 <div class="acoes sessao-acoes">${i > 0 ? btn('prev', 'Voltar', 'bt bt-2') : ''}${i < 3 ? btn('next', ['Ver o exemplo', 'Praticar', 'Rever e concluir'][i], 'bt primary', i === 2 && id < 4 && !answered ? 'disabled' : '') : ''}</div></div>`;
}
function result() {
  const l = state.log.at(-1),
    slots = makeWeek(state, today(), 15),
    next = slots.find((x) => x.id != null && x.kind !== 'done'),
    rev = slots.find((x) => x.id === l.id && x.kind === 'review');
  const travou = l.ok === false || l.level === 0;
  return `<div class="miolo sessao fim">${comNuno(`<h1>Sessão concluída!</h1><p class="capa-texto">${safe(l.topic)}. ${l.ok === false ? 'O exercício deixou uma dúvida, então o tema volta antes.' : l.level === 0 ? 'Vamos retomar este assunto em breve.' : 'O seu caderno está em dia.'}</p>`, 'festa')}
 ${volta(l, 4)}
 ${travou ? levar(l) : l.notes[3] ? `<div class="recado-meu"><h2>Você anotou</h2><p class="written">${safe(l.notes[3])}</p></div>` : ''}
 ${next ? `<h2>Próxima sessão</h2>${rows([next])}` : '<p>Você chegou ao fim das datas planejadas. Ajuste a semana para continuar.</p>'}
 ${rev ? `<p>${safe(l.topic)} volta em ${dataLonga(rev.d)}. ${l.level === 0 ? 'Vamos retomar a dúvida em outra situação.' : l.level === 1 ? 'Mais uma chance de praticar.' : 'Tente explicar sem olhar as suas notas.'}</p>` : ''}
 <div class="acoes">${btn('week', 'Ver minha semana', travou ? 'bt bt-2 primary' : 'bt primary')}${btn('progress', 'Abrir meu caderno')}</div>
 ${persist ? '' : `<div class="nota">${ic('info')}<p>Este plano existe só nesta aba. Se fechar a página, ele some.</p><p>${btn('keep', 'Guardar neste navegador', 'bt bt-2 bt-p')}</p></div>`}
 ${l.review && state.log.length > 1 && $('#contato') ? `<details class="dobra entry"><summary>Quero ajuda na revisão da semana</summary><div class="dobra-corpo"><p>Estamos avaliando um piloto com correção comentada e acompanhamento do plano. Pergunte à equipe se há vaga. Não há cobrança aqui.</p><p><a href="${safe($('#contato').href)}" target="_blank" rel="noopener noreferrer">Perguntar no Instagram</a></p></div></details>` : ''}</div>`;
}
function resources() {
  const links = [
    ['file-check', 'Provas e gabaritos', 'O código do pé da página abre a prova certa', '/estudar/provas'],
    ['list-checks', 'Matéria por matéria', 'Onde estão as 90 questões e os guias da equipe', '/estudar'],
    ['pen-line', 'Oficina de redação', 'Conte as linhas e confira as regras', '/estudar/redacao'],
    ['graduation-cap', 'Outros vestibulares', 'Compare o Provão com Fuvest e Enem', '/estudar/edital#vestibulares'],
  ];
  return `<div class="miolo estreito"><h1>O que você quer revisar?</h1>
 <p class="capa-texto">Abra uma matéria para ver um exemplo e, se quiser, estude agora.</p>
 <div class="library">${subjects.map((s, i) => `<details class="dobra"><summary><span class="raia-icone">${ic(s[2], 24)}</span><span>${s[0]}<small>${safe(priorityName(state?.cfg || {}, i))}</small></span></summary><div class="dobra-corpo"><h3>${s[3]}</h3><p>${s[4]}</p><div>${btn('study:' + i, state ? 'Estudar agora' : 'Montar plano com este tema', 'bt bt-2 bt-p')}</div></div></details>`).join('')}</div>
 <h2 class="caderno">No Meu Provão</h2><p>Estes materiais abrem em outra aba e precisam de internet.</p>
 <ul class="raias">${links.map(([i, t, p, alvo]) => `<li><a class="raia-elo" href="${portal}${alvo}" target="_blank" rel="noopener noreferrer"><span class="raia-icone">${ic(i, 24)}</span><span><b>${t}</b><small>${p}</small></span>${ic('arrow-up-right')}</a></li>`).join('')}</ul>
 <div class="acoes">${btn('home', state ? 'Voltar para hoje' : 'Voltar ao início', 'bt bt-2')}${btn('treino', 'Diagnóstico da turma')}</div></div>`;
}
const turma = (total, erros) =>
  `<div class="erros" style="--p:${Math.round((100 * erros) / total)}" aria-hidden="true"><i></i></div>`;
function schools() {
  const data = [
    [
      'Porcentagem',
      18,
      9,
      'Mostre que a pergunta pede quem ainda falta. Calcule a parte que já terminou e subtraia do total.',
    ],
    [
      'Interpretação de texto',
      12,
      8,
      'Separe o ponto de vista da explicação. Peça que a turma troque o motivo sem mudar a tese.',
    ],
    ['Velocidade média', 10, 7, 'Refaça o trajeto incluindo as paradas e converta o tempo total em horas.'],
    [
      'Escala',
      14,
      6,
      'Mostre uma régua na planta da sala. Marque um centímetro e converta a distância real para metros antes de comparar.',
    ],
  ][teamExample];
  return `<section class="capa"><div class="miolo hero-grade"><div class="hero-texto"><h1>Da dúvida da turma à próxima aula</h1><p class="capa-texto">Veja onde os alunos travaram, leve uma ação pronta para a sala e confira na mesma semana se funcionou.</p>
 <div class="acoes">${btn('treino', 'Fazer o diagnóstico', 'bt bt-g')}${btn('turmas', 'Relatório e proposta')}</div></div>
 <div class="turma-exemplo"><h2>Uma semana com ${data[0].toLowerCase()}</h2><div class="escolhas segments">${['Matemática', 'Português', 'Física', 'Geografia'].map((t, i) => btn('class:' + i, t, 'chip', on(i === teamExample))).join('')}</div>
 <ol class="passos-turma"><li><h3>Segunda</h3><p><b>${data[1]} de 30</b> erraram a primeira atividade.</p>${turma(30, data[1])}</li>
 <li><h3>Quarta, na aula</h3><p id="intervention">${data[3]}</p></li>
 <li><h3>Sexta</h3><p><b>${data[2]} de 30</b> erraram uma atividade parecida.</p>${turma(30, data[2])}</li></ol>
 <small>Turma fictícia, para mostrar como funciona. As duas atividades são diferentes, então o resultado serve para orientar a conversa.</small>
 <div>${btn('guide', ic('download') + 'Baixar este roteiro de aula', 'bt bt-2')}</div></div></div></section>`;
}
function edit() {
  draft = structuredClone(state);
  draft.cfg.start = today();
  go('setup');
  estimate();
}
function download(content, name, type = 'text/plain;charset=utf-8') {
  const url = URL.createObjectURL(new Blob([content], { type })),
    a = document.createElement('a');
  a.href = url;
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 4000);
}
const acoes = (...botoes) => `<div class="acoes">${botoes.join('')}</div>`;
function comemora() {
  const r = $('#feedback')?.getBoundingClientRect();
  if (r) MP.festeja(r.left + 34, r.top + 26, 18);
}
function stopClock() {
  clearTimeout(saveWait);
  const a = state?.active;
  if (a?.since) {
    a.elapsed += Math.max(0, Date.now() - a.since);
    a.since = null;
  }
  if (a && route === 'focus') save();
}
function updateTimer() {
  const a = state?.active;
  if (!a || !$('#timer')) return;
  const n = Math.floor((a.elapsed + (a.since ? Math.max(0, Date.now() - a.since) : 0)) / 1000);
  $('#timerAction').textContent = a.since ? 'Pausar cronômetro' : 'Retomar cronômetro';
  $('#timer').textContent =
    (a.since ? '' : 'Pausado em ') + Math.floor(n / 60) + ':' + String(n % 60).padStart(2, '0');
}
function remember() {
  persist = true;
  save();
  if (persist) message('Progresso salvo neste navegador.');
  render();
}
function launch(x) {
  if (!state.active) state.active = createSession(state, x);
  if (!state.active.since) state.active.since = Date.now();
  save();
  go('focus');
}
function reschedule(d) {
  undo = structuredClone(state);
  state.skip.push(d);
  delete state.changes[d];
  save();
  modal.close();
  render();
  const next = makeWeek(state, today(), 14).find((x) => x.d > d && x.id != null);
  message(
    next
      ? 'Dia livre. A próxima sessão é ' + dataLonga(next.d) + '.'
      : 'Dia livre. Ajuste a semana quando quiser.',
    true,
  );
}
function action(key) {
  const [act, arg] = key.split(':'),
    n = Number(arg),
    a = state?.active;
  switch (act) {
    case 'close':
      modal.close();
      break;
    case 'home':
      if (route === 'setup') draft = null;
      go(home());
      break;
    case 'materiais':
    case 'treino':
    case 'turmas':
    case 'today':
    case 'week':
    case 'progress':
    case 'school':
      go(act);
      break;
    case 'edit':
      edit();
      break;
    case 'setup':
      if (!draft) draft = seed();
      go('setup');
      estimate();
      break;
    case 'time':
      draft.cfg.time = n;
      document
        .querySelectorAll('[data-act^="time:"]')
        .forEach((el) => el.setAttribute('aria-pressed', el.dataset.act === key));
      if (route === 'start') refreshPreview();
      else estimate();
      break;
    case 'peek':
      miniDay = arg;
      refreshPreview();
      $('[data-act="' + key + '"]')?.focus({ preventScroll: true });
      break;
    case 'day': {
      const c = draft.cfg;
      if (c.days.length === 1 && c.days.includes(n)) {
        message('Escolha pelo menos um dia.');
        break;
      }
      c.days = c.days.includes(n) ? c.days.filter((k) => k !== n) : [...c.days, n];
      $('[data-act="' + key + '"]').setAttribute('aria-pressed', c.days.includes(n));
      estimate();
      break;
    }
    case 'begin': {
      const slot = makeWeek(state)[0];
      if (slot.id == null || slot.kind === 'done') {
        render();
        break;
      }
      launch(slot);
      break;
    }
    case 'slot':
      slot(arg);
      break;
    case 'addtoday':
      slot(today(), true);
      break;
    case 'redo': {
      const x = state.log.slice().reverse()[n];
      launch({ ...x, kind: 'review' });
      break;
    }
    case 'skip':
      reschedule(arg);
      break;
    case 'undo':
      if (undo) {
        state = undo;
        undo = null;
        save();
        render();
        message('Alteração desfeita.');
      }
      break;
    case 'timer':
      if (a.since) stopClock();
      else {
        a.since = Date.now();
        save();
      }
      updateTimer();
      break;
    case 'pause':
      go('today');
      break;
    case 'abandon':
      pop(
        'Descartar sessão?',
        '<p>O rascunho desta sessão será apagado. As sessões concluídas ficam no caderno.</p>' +
          acoes(btn('drop', 'Descartar rascunho', 'bt bt-perigo'), btn('close', 'Continuar estudando', 'bt bt-2')),
      );
      break;
    case 'drop':
      state.active = null;
      save();
      go('today');
      break;
    case 'answer':
      if (a.answer == null) {
        a.answer = n;
        save();
        render();
        $('#feedback').focus({ preventScroll: true });
        $('#feedback').scrollIntoView({ block: 'nearest' });
        if (n === EXERCISES[a.variant].gabarito) comemora();
      }
      break;
    case 'prev':
    case 'next':
      a.idx += act === 'prev' ? -1 : 1;
      save();
      render();
      main.focus({ preventScroll: true });
      window.scrollTo(0, 0);
      break;
    case 'finish':
      stopClock();
      complete(state, a, n);
      save();
      go('end', true);
      break;
    case 'keep':
      if (!persist && memory()) {
        pop(
          'Já existe um plano neste navegador',
          '<p>Abra o plano salvo em outra aba ou baixe seu caderno antes de substituir a cópia.</p>' +
            acoes(btn('replace', 'Substituir plano salvo', 'bt bt-perigo'), btn('close', 'Cancelar', 'bt bt-2')),
        );
        break;
      }
      modal.close();
      remember();
      break;
    case 'replace':
      modal.close();
      remember();
      break;
    case 'privacy':
      pop(
        'Seu plano é seu',
        '<p>Você pode usar só esta aba ou guardar o plano neste navegador. O site não envia suas respostas, anotações ou datas para lugar nenhum.</p><p>Em um computador compartilhado, use só a aba. Quando você fecha ou atualiza a página, o plano some.</p>' +
          acoes(btn('close', 'Entendi', 'bt')),
      );
      break;
    case 'settings':
      pop(
        'Seus dados',
        `<p>${persist ? 'O plano e o caderno ficam só neste navegador.' : 'Seu progresso dura até você fechar ou atualizar a página.'}</p>${acoes(persist ? '' : btn('keep', 'Guardar neste navegador', 'bt'), btn('download', ic('download') + 'Baixar caderno', 'bt bt-2'), btn('reset', ic('trash-2') + 'Apagar e recomeçar', 'bt bt-perigo'))}`,
      );
      break;
    case 'reset':
      pop(
        'Apagar tudo?',
        '<p>O plano, o histórico e as anotações saem deste navegador. Não dá para desfazer.</p>' +
          acoes(btn('erase', 'Apagar tudo', 'bt bt-perigo'), btn('close', 'Manter meus dados', 'bt bt-2')),
      );
      break;
    case 'erase':
      try {
        if (persist) localStorage.removeItem(KEY);
      } catch {
        if (persist) {
          message('Falha ao apagar. Verifique o navegador.');
          break;
        }
      }
      state = null;
      persist = false;
      draft = seed();
      undo = null;
      go('start', true);
      break;
    case 'ics': {
      const slots = calendarSlots();
      if (!slots.length) {
        message('Escolha um dia de estudo para exportar.');
        break;
      }
      pop(
        'Levar para a agenda',
        `<p>${quantas(slots.length, 'sessão', 'sessões')} com início às ${state.cfg.hour}. Abra o arquivo no celular ou no computador e os horários entram na sua agenda. Se o plano mudar, baixe de novo.</p>${acoes(btn('export', ic('download') + 'Baixar para a agenda', 'bt'), btn('edit', 'Mudar o horário'))}`,
      );
      break;
    }
    case 'export':
      download(toCalendar(calendarSlots(), state.cfg.hour), 'prepara.ics', 'text/calendar;charset=utf-8');
      modal.close();
      break;
    case 'download':
      download(
        'Meu caderno de estudos\n\n' +
          state.log
            .map(
              (x) =>
                x.topic +
                ', ' +
                dataLonga(x.date) +
                '\n' +
                Object.entries(x.notes)
                  .map(([k, v]) => parts(x)[k][0] + ': ' + v)
                  .join('\n') +
                (x.ok != null ? '\n' + EXERCISES[x.variant].explicacao : ''),
            )
            .join('\n\n'),
        'caderno-prepara.txt',
      );
      break;
    case 'class':
      teamExample = n;
      render();
      $('[data-act="' + key + '"]').focus({ preventScroll: true });
      break;
    case 'study': {
      if (!state) {
        draft = seed();
        draft.cfg.focus = n;
        go('setup');
        estimate();
        break;
      }
      if (state.active) {
        message('Conclua ou descarte a sessão em andamento antes de mudar de matéria.');
        break;
      }
      if (state.cfg.end && state.cfg.end < today()) {
        edit();
        message('Ajuste a data do plano para voltar a estudar.');
        break;
      }
      launch({ id: n, topic: priorityName(state.cfg, n), mins: makeWeek(state)[0].mins, kind: 'pick' });
      break;
    }
    case 'guide': {
      const q = EXERCISES[teamExample],
        r = EXERCISES[teamExample + 4];
      download(
        [
          'Roteiro de revisão do Meu Provão',
          subjects[teamExample][1],
          'Segunda: peça que resolvam individualmente.',
          q.enunciado,
          q.alternativas.join(' / '),
          'Quarta: ' + $('#intervention').textContent,
          'Gabarito da primeira atividade: ' + q.alternativas[q.gabarito] + '. ' + q.explicacao,
          'Sexta: retome com uma nova situação, sem revelar a resposta.',
          r.enunciado,
          r.alternativas.join(' / '),
          'Gabarito da segunda atividade: ' + r.alternativas[r.gabarito] + '. ' + r.explicacao,
          'Registre as dúvidas que ficaram para a próxima semana.',
        ].join('\n\n'),
        'roteiro-prepara.txt',
      );
      break;
    }
  }
}
document.addEventListener('click', (e) => {
  if (e.target.closest('[data-copia]')) {
    const aviso = $('#recado-aviso');
    (navigator.clipboard?.writeText($('#recado-grupo').value) || Promise.reject()).then(
      () => (aviso.textContent = 'Mensagem copiada. No grupo, toque no campo de texto e cole.'),
      () => (aviso.textContent = 'Não deu para copiar sozinho. Selecione o texto acima, copie e cole no grupo.'),
    );
  }
  const b = e.target.closest('[data-act]');
  if (!b || b.disabled) return;
  if (b.tagName === 'A') {
    if (e.metaKey || e.ctrlKey || e.shiftKey) return;
    e.preventDefault();
  }
  if (b.dataset.act !== 'undo') {
    undo = null;
    $('.toast').hidden = true;
  }
  action(b.dataset.act);
});
document.addEventListener('input', (e) => {
  const el = e.target,
    c = draft?.cfg;
  if (el.id === 'draft') {
    state.active.notes[state.active.idx] = el.value;
    clearTimeout(saveWait);
    saveWait = setTimeout(save, 270);
  }
  if (el.id === 'goal') {
    c.goal = el.value;
    $('#trackTip').textContent = tracks[c.goal].tip;
  }
  if (el.id === 'choose') $('#slotCustom').hidden = el.value !== '5';
  if (el.id === 'priority') {
    c.focus = Number(el.value);
    $('#personal').hidden = c.focus !== 5;
    $('#custom').required = c.focus === 5;
  }
  if (el.id === 'limit') {
    c.end = el.value;
    estimate();
  }
});
document.addEventListener(
  'invalid',
  (e) => {
    const section = e.target.closest('details');
    if (section) section.open = true;
  },
  true,
);
document.addEventListener('submit', (e) => {
  const f = e.target;
  if (!['plan', 'slot'].includes(f.id)) return;
  e.preventDefault();
  if (f.id === 'plan') {
    Object.assign(draft.cfg, {
      goal: $('#goal').value,
      focus: Number($('#priority').value),
      only: $('#only').checked,
      end: $('#limit').value,
      hour: $('#hour').value,
      custom: $('#custom').value.trim(),
    });
    if (draft.cfg.focus === 5 && !draft.cfg.custom) {
      message('Dê um nome ao assunto.');
      return;
    }
    if (draft.cfg.end && !makeWeek(draft).some((x) => x.id != null)) {
      message('Escolha um dia até a data limite.');
      return;
    }
    if (persist && !$('#remember').checked) {
      try {
        localStorage.removeItem(KEY);
      } catch {
        message('Não foi possível apagar a cópia.');
        return;
      }
    }
    const keep = $('#remember').checked;
    state = draft;
    draft = null;
    if (keep && !persist && memory()) {
      go('today', true);
      action('keep');
      return;
    }
    persist = keep;
    save();
    go('today', true);
  } else if (f.id === 'slot') {
    const d = f.dataset.date,
      id = Number($('#choose').value),
      time = Number($('#duration').value);
    const topic =
      id === 5 ? $('#slotTopic').value.trim() || priorityName(state.cfg, id) : priorityName(state.cfg, id);
    if (f.dataset.extra === 'true') {
      launch({ id, mins: time, topic, kind: 'pick' });
      return;
    }
    undo = structuredClone(state);
    state.skip = state.skip.filter((k) => k !== d);
    state.changes[d] = { force: true, time, id, topic };
    save();
    modal.close();
    render();
    message('Plano atualizado.', true);
  }
});
window.addEventListener('storage', (e) => {
  if ((e.key !== KEY && e.key !== null) || !persist) return;
  clearTimeout(saveWait);
  undo = null;
  draft = null;
  if (modal.open) modal.close();
  // Não regravar o cronômetro de outra aba nem apagar um rascunho local.
  const fresh = memory();
  if (
    route === 'focus' &&
    state.active &&
    fresh &&
    JSON.stringify(state.active.notes) !== JSON.stringify(fresh.active?.notes)
  ) {
    persist = false;
    stopClock();
    go('today', true);
    message('Outra aba mudou o plano. Seu rascunho continua só nesta aba.');
    return;
  }
  if (route === 'focus') route = '';
  state = fresh;
  persist = !!state;
  if (!state) {
    go('start', true);
    message('Plano removido em outra aba.');
    return;
  }
  if (route === 'setup') {
    go('today', true);
    message('Plano atualizado em outra aba.');
    return;
  }
  if (!route) go('today', true);
  else render();
});
function fromHash() {
  const h = location.hash.slice(1);
  if (h === 'main') {
    if (!route) go(home(), true);
    main.focus();
    return;
  }
  go(
    [
      'school',
      'materiais',
      'treino',
      'turmas',
      'week',
      'progress',
      'today',
      'end',
      'focus',
      'setup',
    ].includes(h)
      ? h
      : home(),
    true,
  );
  if (route === 'setup') estimate();
}
window.addEventListener('popstate', fromHash);
document.addEventListener('visibilitychange', () => {
  if (document.hidden) {
    stopClock();
  } else {
    if (now !== today()) {
      now = today();
      if (route !== 'setup') render();
    }
    updateTimer();
  }
});
window.addEventListener('pagehide', stopClock);
setInterval(() => {
  if (!document.hidden) {
    if (now !== today()) {
      now = today();
      if (route !== 'setup') render();
    }
    if (route === 'focus') updateTimer();
  }
}, 1000);
if (state?.active) state.active.since = null;
fromHash();

if ('serviceWorker' in navigator && window.isSecureContext) {
  window.addEventListener('load', () =>
    navigator.serviceWorker.register('/prepara-sw.js', { scope: '/prepara' }).catch(() => {}),
  );
}
