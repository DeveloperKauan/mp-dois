'use strict';
const $ = (s) => document.querySelector(s),
  main = $('main'),
  modal = $('dialog'),
  KEY = 'prepara.ritmo.v1',
  portal = document.body.dataset.portal;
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
  teamExample = 0;
const icons = {
  calendar: 'M4 5h16v16H4zM4 10h16M8 3v4m8-4v4M9 15h1m4 0h1',
  clock: 'M12 6v6l4 2M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0',
  book: 'M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14',
  percent: 'M5 19 19 5M10 7a3 3 0 1 1-6 0 3 3 0 0 1 6 0m10 10a3 3 0 1 1-6 0 3 3 0 0 1 6 0',
  globe: 'M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0M2 12h20M12 2q-9 10 0 20 9-10 0-20',
  spark: 'M14 2 3 14h8l-1 8 11-12h-8z',
  pen: 'M4 16 17 3l4 4L8 20l-5 1zM14 6l4 4',
  x: 'M6 6l12 12M18 6 6 18',
  check: 'M4 12l5 5L20 6',
  play: 'M7 4v16l13-8z',
  pause: 'M8 5v14M16 5v14',
  chart: 'M5 20v-6m7 6V4m7 16V9',
  sun: 'M17 12a5 5 0 1 1-10 0 5 5 0 0 1 10 0M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1 1m12 12 1 1M5 19l1-1M18 6l1-1',
  tune: 'M4 8h4m5 0h7M4 16h9m5 0h2M13 8a2.5 2.5 0 1 1-5 0 2.5 2.5 0 0 1 5 0m5 8a2.5 2.5 0 1 1-5 0 2.5 2.5 0 0 1 5 0',
  plus: 'M4 12h16m-8-8v16',
  repeat: 'M19 10a8 8 0 1 0-1 7m1-13v6h-6',
  lock: 'M5 10h14v11H5zM8 10V7a4 4 0 0 1 8 0v3',
};
const ic = (k) => `<svg class="ic" aria-hidden="true" viewBox="0 0 24 24"><path d="${icons[k]}"/></svg>`;
const safe = (x) =>
  String(x ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;');
const btn = (key, label, cl = 'link', attr = '') =>
  `<button type="button" class="${cl}" data-act="${key}" ${attr}>${label}</button>`;
const on = (v) => 'aria-pressed="' + !!v + '"',
  opt = (v, name, sel) => `<option value="${safe(v)}" ${sel ? 'selected' : ''}>${safe(name)}</option>`;
const label = (id) => `<span class="icon ${subjects[id][3]}">${ic(subjects[id][2])}</span>`;
const logo = `<button type="button" class="logo" aria-label="Prepara, início" data-act="home"><img src="/static/logo-nuno.svg" width="43" height="43" alt=""><span>Prepara</span></button>`;
const brain =
  '<img class="sticker" src="/static/cerebro.svg" width="150" height="122" alt="Cérebro, guia de estudos">';
function message(text, canUndo = false) {
  clearTimeout(toastID);
  const n = $('.toast');
  n.innerHTML = safe(text) + (canUndo ? btn('undo', 'Desfazer') : '');
  n.classList.add('seen');
  toastID = setTimeout(() => n.classList.remove('seen'), 5200);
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
  modal.innerHTML = `<div class="bar"><h2 id="modalTitle">${title}</h2>${btn('close', ic('x'), 'plain', 'aria-label="Fechar"')}</div>${body}`;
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
  route = where;
  if (location.hash !== '#' + where) history[replace ? 'replaceState' : 'pushState']({}, '', '#' + where);
  render();
  if (changed) {
    window.scrollTo(0, 0);
    main.focus({ preventScroll: true });
  }
}
const home = () => (state ? 'today' : 'start');
function render() {
  const isApp = state && ['today', 'progress', 'week', 'end', 'materiais'].includes(route),
    focus = route === 'focus';
  const nav = [
    ['today', 'sun', 'Hoje'],
    ['week', 'calendar', 'Semana'],
    ['progress', 'chart', 'Progresso'],
    ['materiais', 'book', 'Materiais'],
  ];
  $('header').innerHTML =
    `<div class="wrap bar">${logo}${focus ? btn('pause', 'Pausar e sair', 'soft') : isApp ? `<nav class="dock">${nav.map(([k, i, t]) => btn(k, ic(i) + t, 'tab', route === k || (route === 'end' && k === 'today') ? 'aria-current="page"' : '')).join('')}</nav>${btn('settings', ic('tune') + '<span>Ajustes</span>', 'plain', 'aria-label="Ajustes"')}` : route === 'setup' ? btn('home', 'Cancelar', 'soft') : route === 'school' ? btn('home', 'Sou estudante', 'soft') : ['treino', 'turmas'].includes(route) ? btn('school', 'Para escolas', 'soft') : `<div class="flex">${btn('materiais', 'Materiais', 'link resource-link')}${btn('school', 'Para escolas')}${btn(state ? 'today' : 'setup', state ? 'Meu plano' : 'Criar plano', 'soft')}</div>`}</div>`;
  document.body.className = route + (isApp ? ' app' : '');
  const classMode = ['treino', 'turmas'].includes(route);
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
  $('footer').innerHTML =
    focus || route === 'setup'
      ? ''
      : `<div class="wrap bar"><span>${isApp ? (persist ? 'Salvo neste navegador' : 'Apenas nesta aba') : 'Prepara · Plano de estudos'}</span><div class="flex">${btn('school', 'Para escolas')}<a href="${portal}/#monitoria" target="_blank" rel="noopener noreferrer">Monitoria gratuita ↗</a>${btn(isApp ? 'settings' : 'privacy', isApp ? 'Meus dados' : 'Privacidade')}</div></div>`;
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
      treino: 'Diagnóstico',
      turmas: 'Relatório da turma',
    }[route] + ' | Prepara';
  if (route === 'start') document.title = 'Prepara | Seu plano de estudos para o vestibular';
  if (focus) updateTimer();
  if (route === 'turmas') requestAnimationFrame(() => $('#turmas').scrollIntoView());
}
function times(t, action = 'time') {
  return `<div class="segments" role="group" aria-label="Tempo de estudo">${durations.map((v) => btn(action + ':' + v, v + ' min', 'chip', on(v === t))).join('')}</div>`;
}
function preview() {
  const data = makeWeek(draft),
    sel = data.find((x) => x.d === miniDay && x.id != null) ||
      data.find((x) => x.id != null) || { ...data[0], id: 0, topic: 'Porcentagem' },
    p = parts(sel);
  return `<div class="planner"><div class="disc"></div><div class="paper"><div class="holes">${'<i></i>'.repeat(7)}</div>
 <div class="bar"><strong>Minha semana</strong><span class="badge" aria-live="polite">${draft.cfg.days.length * draft.cfg.time} min</span></div>
 <div class="days">${data.map((x, i) => btn('peek:' + x.d, `<span>${DAYS[day(x.d)]}</span><b>${i === 0 ? 'Hoje' : Number(x.d.slice(-2))}</b>`, 'date', on(x.d === sel.d) + (x.id == null ? ' disabled' : ''))).join('')}</div>
 <div class="item" aria-live="polite">${label(sel.id)}<div><small>${subjects[sel.id][0]}</small><h3>${safe(sel.topic)}</h3></div></div>
 <div class="schedule">${p.map(([t, m], i) => `<div><i></i>${['Tentar lembrar', 'Ver um exemplo', sel.id === 4 ? 'Escrever um parágrafo' : 'Colocar em prática', 'Anotar o que aprendi'][i]}<span>${m} min</span></div>`).join('')}</div>
 </div>${brain}<span class="tape" aria-hidden="true"></span></div>`;
}
function refreshPreview() {
  const template = document.createElement('template');
  template.innerHTML = preview();
  for (const selector of ['.badge', '.days', '.item', '.schedule']) {
    const current = $('#demoPlan ' + selector);
    current.replaceChildren(...template.content.querySelector(selector).childNodes);
  }
}
function landing() {
  if (!draft || !draft.cfg.days.includes(day(today())) || draft.cfg.end) draft = seed();
  const cfg = draft.cfg;
  return `<div class="wrap hero"><div class="copy"><div class="eyebrow"><i></i>Plano de estudos gratuito</div><h1>Quanto tempo<br><span>você tem hoje?</span></h1>
 <p>Escolha seu tempo e veja o que estudar. Se o dia apertar, o Prepara reorganiza sua semana.</p>
 ${times(cfg.time)}<div class="align">${btn('setup', 'Montar minha semana', 'primary')}<small>Sem cadastro</small></div></div>
 <div id="demoPlan">${preview()}</div></div>
 <section class="extra"><div class="wrap"><h2>Quando o plano muda</h2><div class="explain"><div>${ic('clock')}<h3>Só sobraram 5 minutos?</h3><p>Encurte a sessão de hoje e mantenha os outros dias como estavam.</p></div><div>${ic('repeat')}<h3>Um assunto travou?</h3><p>Marque a dúvida. O assunto ganha prioridade na próxima revisão.</p></div><div>${ic('calendar')}<h3>Perdeu um dia?</h3><p>Retome com uma sessão de cada vez. Nada de dobrar o trabalho amanhã.</p></div></div></div></section>
 <section class="wrap materials-call"><img src="/static/arquivo.svg" alt="" width="142" height="110"><div><div class="eyebrow"><i></i>Materiais abertos</div><h2>Quer começar por uma matéria?</h2><p>Veja exemplos, pratique redação ou use sua própria apostila.</p></div>${btn('materiais', 'Explorar materiais', 'soft')}</section>`;
}
function setup() {
  if (!draft) draft = structuredClone(state || seed());
  if (draft.cfg.end < today()) draft.cfg.end = '';
  const c = draft.cfg;
  return `<div class="measure"><h1>${state ? 'Ajuste sua semana' : 'Sua primeira semana'}</h1>
 <p>Você pode mudar tudo depois.</p><form id="plan">
 <div class="cols"><label>Seu objetivo<select id="goal">${Object.keys(tracks)
   .map((t) => opt(t, t, c.goal === t))
   .join('')}</select></label>
 <label>Prioridade<select id="priority">${subjects.map((t, i) => opt(i, t[0], c.focus === i)).join('')}</select></label></div>
 <small id="trackTip" aria-live="polite">${tracks[c.goal].tip}</small>
 <label id="personal" ${c.focus !== 5 ? 'hidden' : ''}>Assunto ou material<input id="custom" maxlength="56" placeholder="Ex. Caderno de química, capítulo 3" value="${safe(c.custom)}" ${c.focus === 5 ? 'required' : ''}></label>
 <label class="toggle"><input type="checkbox" id="only" ${c.only ? 'checked' : ''}>Estudar só essa prioridade</label>
 <fieldset><legend>Quando dá para estudar?</legend><div class="days setupdays">${week(today())
   .map((d) => btn('day:' + day(d), DAYS[day(d)], 'date', on(c.days.includes(day(d)))))
   .join('')}</div></fieldset>
 <fieldset><legend>Tempo por dia</legend>${times(c.time)}</fieldset>
 <details ${c.end ? 'open' : ''}><summary>Horário e data da prova</summary><div class="cols"><label>Horário para a agenda<input type="time" required id="hour" value="${c.hour}"></label><label>Data limite, se houver<input type="date" id="limit" min="${today()}" value="${c.end < today() ? '' : c.end}"></label></div></details>
 <label class="toggle"><input type="checkbox" id="remember" ${state ? (persist ? 'checked' : '') : ''}>Guardar meu plano e minhas notas neste navegador</label>
 <small class="storage-help">${persist ? 'Desmarcar e atualizar exclui a cópia salva. O plano continua nesta aba até você atualizar ou fechar a página.' : 'Em um computador compartilhado, deixe desmarcado. Nesse modo, atualizar ou fechar a aba apaga o plano temporário.'}</small>
 <div id="estimate" aria-live="polite"></div>
 <button class="primary wide">${state ? 'Atualizar plano' : 'Ver meu plano'}</button></form></div>`;
}
function estimate() {
  const n = makeWeek(draft).filter((x) => x.id != null && x.kind !== 'done');
  $('#estimate').textContent = n.length
    ? `${n.length} ${n.length === 1 ? 'sessão' : 'sessões'} nos próximos 7 dias · ${n.reduce((a, b) => a + b.mins, 0)} min`
    : 'Nenhuma sessão pendente nos próximos sete dias.';
}
function reason(x) {
  return (
    {
      active: 'Você pausou aqui. Seu rascunho está guardado.',
      focus: 'Você escolheu essa matéria como prioridade.',
      review: 'Está na hora de voltar ao assunto que você estudou.',
      mix: 'Uma pausa na matéria principal para variar o estudo.',
      pick: 'Você escolheu esse tema para hoje.',
    }[x.kind] || ''
  );
}
function rows(lines) {
  return lines
    .map(
      (x) =>
        `<button class="line" data-act="slot:${x.d}"><span class="when">${x.d === today() ? 'Hoje' : DAYS[day(x.d)]}<b>${Number(x.d.slice(-2))}</b></span>${x.id != null ? label(x.id) : '<span class="icon off">' + ic('sun') + '</span>'}<span class="name"><strong>${safe(x.topic || (x.kind === 'end' ? 'Após a prova' : 'Dia livre'))}</strong><small>${x.kind === 'done' ? 'Concluído' : x.kind === 'active' ? 'Em andamento' : x.kind === 'review' ? 'Revisão' : x.id != null ? subjects[x.id][0] : x.kind === 'end' ? 'Ajustar objetivo' : 'Adicionar estudo'}</small></span><span class="meta">${x.kind === 'done' ? ic('check') : x.id != null ? x.mins + ' min' : ic('plus')}</span></button>`,
    )
    .join('');
}
function dashboard() {
  const slots = makeWeek(state, today(), 8),
    x = slots[0],
    more = slots.slice(1).filter((y) => y.id != null),
    active = x.kind === 'active',
    finished = x.kind === 'done',
    ready = x.id != null && !finished;
  const review = x.kind === 'review',
    l = lastOf(state, x.id),
    title = ready
      ? x.topic
      : finished
        ? 'Estudo concluído'
        : x.kind === 'end'
          ? 'Hora de escolher uma nova meta'
          : 'Hoje é dia livre';
  const hint = ready
    ? reason(x)
    : finished
      ? 'Você concluiu ' + x.topic + '. Veja suas notas no caderno.'
      : x.kind === 'end'
        ? 'Sua data limite passou. Seu histórico continua disponível.'
        : more.length
          ? 'O próximo estudo ficou para ' + full(more[0].d) + '. Você também pode começar agora.'
          : 'Você decide qual será o próximo passo.';
  return `<div class="wrap space"><div class="bar"><div><small class="over">${safe(state.cfg.goal)} · ${full(today())}</small><h1>Hoje</h1></div>${btn('edit', ic('tune') + ' Editar plano', 'soft')}</div>
 <div class="board"><section><div class="feature"><img class="guide" src="/static/cerebro.svg" alt=""><div class="bar"><span class="tag">${ready ? ic('clock') + x.mins + ' min · ' + (review ? 'Revisão' : subjects[x.id][0]) : finished ? ic('check') + ' Sessão de hoje' : ic('sun') + ' Sem pendências'}</span></div>
 <h2>${safe(title)}</h2><p>${safe(hint)}</p>
 ${
   ready
     ? `<div class="timeline">${parts(x)
         .map(
           ([title, m], i) =>
             `<span class="${i < x.idx ? 'completed' : ''}"><i></i>${title}<small>${m} min</small></span>`,
         )
         .join('')}</div>`
     : ''
 }
 ${btn(ready ? 'begin' : x.kind === 'end' ? 'edit' : finished ? 'progress' : 'addtoday', ready ? ic('play') + (active ? 'Continuar de onde parei' : 'Começar agora') : finished ? 'Ver meu progresso' : x.kind === 'end' ? 'Escolher objetivo' : 'Estudar agora', 'gold')}
 </div>
 <div class="actions">${ready && !active ? btn('slot:' + x.d, ic('tune') + ' Mudar tempo ou tema') + btn('skip:' + x.d, ic('repeat') + ' Hoje não dá') : active ? btn('abandon', 'Descartar sessão') : finished ? btn('addtoday', ic('plus') + ' Estudar mais um pouco') : btn('week', ic('calendar') + ' Ver semana')}</div>
 ${ready && l ? `<div class="note"><b>Da última vez</b><p>${safe(l.notes[3] || l.notes[0] || 'Revise o que mudou desde a última sessão.')}</p></div>` : ''}</section>
 <section class="next"><div class="bar"><h2>Próximos dias</h2>${btn('week', 'Ver semana')}</div>${rows(more.slice(0, 3)) || '<p>Sem outras sessões nos próximos seis dias.</p>'}<div class="bottom">${btn('ics', ic('calendar') + ' Levar para o calendário')}</div></section></div></div>`;
}
// Se hoje encerrou a semana, o próximo dia disponível ainda pode ser exportado.
function calendarSlots() {
  const slots = makeWeek(state, today(), 8);
  return slots.slice(0, slots[0].kind === 'done' ? 8 : 7).filter((x) => x.id != null && x.kind !== 'done');
}
function weekly() {
  const slots = makeWeek(state),
    n = slots.filter((x) => x.id != null && x.kind !== 'done');
  return `<div class="measure"><div class="bar"><h1 class="with-f"><img src="/static/arquivo.svg" width="61" height="48" alt="">Semana</h1>${btn('edit', 'Editar plano', 'soft')}</div>
 <p>${full(today())} a ${full(shift(today(), 6))} · ${n.reduce((v, x) => v + x.mins, 0)} min planejados</p>
 <div class="next">${rows(slots)}</div><div class="actions">${btn('ics', ic('calendar') + ' Baixar agenda (.ics)')}${btn('today', 'Voltar a hoje')}</div></div>`;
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
    (d === today() ? 'Hoje' : short(d)) + ' · ' + full(d),
    `<form id="slot" data-date="${d}" data-extra="${force}"><label>Matéria<select id="choose">${subjects.map((s, i) => opt(i, s[0] + ' · ' + priorityName(state.cfg, i), id === i)).join('')}</select></label><label id="slotCustom" ${id !== 5 ? 'hidden' : ''}>Assunto ou material<input id="slotTopic" maxlength="56" value="${safe(x.id === 5 ? x.topic : state.cfg.custom)}" placeholder="Ex. Química, capítulo 3"></label><label>Tempo<select id="duration">${durations.map((m) => opt(m, m + ' min', m === x.mins)).join('')}</select></label>
 <button class="primary wide">${force ? 'Começar agora' : 'Aplicar neste dia'}</button>${x.id != null && !force ? btn('skip:' + d, 'Deixar o dia livre', 'soft wide') : ''}</form>`,
  );
}
function weekHistory() {
  const days = week(shift(today(), -6));
  const counts = days.map((d) => state.log.filter((x) => x.date === d).length);
  const max = Math.max(...counts, 1);
  return `<div class="history" aria-label="Sessões por dia" role="group">${days.map((d, i) => `<div><b>${counts[i]}</b><span><i style="height:${(100 * counts[i]) / max}%"></i></span><small>${i === 6 ? 'Hoje' : short(d)}</small></div>`).join('')}</div>`;
}
function progress() {
  let all = state.log.slice().reverse(),
    recent = all.filter((x) => x.date >= shift(today(), -6));
  return `<div class="measure"><h1>Seu progresso</h1><p>Nos últimos sete dias</p>
 <div class="stats">${[
   [new Set(recent.map((x) => x.date)).size, 'Dias de estudo'],
   [recent.length, 'Sessões'],
   [recent.filter((x) => x.review).length, 'Revisões'],
 ]
   .map(([n, t]) => `<div><b>${n}</b><small>${t}</small></div>`)
   .join('')}</div>
 ${all.length ? weekHistory() : ''}
 <h2>Caderno</h2><p>${all.length ? 'Abra uma sessão para reler suas notas.' : 'As suas anotações vão aparecer aqui quando você terminar uma sessão.'}</p>
 ${all
   .map(
     (
       x,
       j,
     ) => `<details class="entry"><summary>${safe(x.topic)} · ${full(x.date)}<small>${['Retomar com calma', 'Mais uma revisão', 'Consegui explicar'][x.level]}</small></summary>
 ${Object.keys(x.notes)
   .filter((n) => x.notes[n])
   .map((k) => `<small>${parts(x)[k][0]}</small><p class="written">${safe(x.notes[k])}</p>`)
   .join('')}
 ${x.ok !== null ? `<p>${safe(EXERCISES[x.variant].enunciado)}</p><p>Você marcou <b>${safe(EXERCISES[x.variant].alternativas[x.answer])}</b>. ${safe(EXERCISES[x.variant].explicacao)}</p>` : ''}
 ${!state.active ? btn('redo:' + j, 'Revisar agora') : ''}</details>`,
   )
   .join('')}
 <div class="actions">${btn('today', 'Voltar a hoje', 'primary')}${all.length ? btn('download', 'Baixar caderno') : ''}</div></div>`;
}
function lesson() {
  const a = state.active,
    track = tracks[a.goal] || tracks[state.cfg.goal],
    i = a.idx,
    id = a.id,
    s = subjects[id],
    l = lastOf(state, id),
    p = parts(a),
    q = EXERCISES[a.variant],
    answered = a.answer != null;
  const pad = (text, holder) =>
    `<label>${text}<textarea maxlength="1800" rows="4" id="draft" placeholder="${holder}">${safe(a.notes[i])}</textarea></label>`;
  const alt = [
    'De 50 figurinhas, 20% são repetidas. Restam 80% diferentes. Multiplicando 0,8 por 50, temos 40.',
    'Em “o pátio deve ter sombra porque o sol aquece os bancos”, a primeira parte é a proposta e a segunda explica por quê.',
    'Se uma viagem de 60 km leva 40 minutos na estrada e 20 no posto, o total é uma hora. A média é 60 km/h.',
    'Uma escala de 1 para 20 mil representa 200 metros por centímetro. Com 5 centímetros, temos 1 km.',
    'Se faltam linhas de ônibus à noite, quem trabalha até tarde fica sem acesso à biblioteca. Qual mudança concreta ajudaria?',
  ];
  const prompts = [
    `<h1>${s[4]}</h1>${l?.notes[3] ? `<details><summary>O que anotei da última vez</summary><p>${safe(l.notes[3])}</p></details>` : ''}<p>Antes de abrir o exemplo, tente explicar em voz alta ou escreva aqui.</p>${pad('Rascunho opcional', 'O que eu lembro…')}`,
    `<h1>${id === 5 ? 'Use seu material' : 'Veja um exemplo'}</h1><div class="ex"><p>${a.count % 2 && alt[id] ? alt[id] : s[5]}</p></div><p>${s[6]}</p><div class="note"><b>${safe(a.goal || state.cfg.goal)}</b><p>${track.tip}</p></div>${a.mins >= 15 ? pad('Como você explicaria isso a um colega?', 'Escreva ou responda em voz alta') : ''}`,
    id < 4
      ? `<h1 class="question">${safe(q.enunciado)}</h1>${a.count >= reading.length ? '<small>Você já viu este exercício. Tente resolvê-lo sem consultar a resposta anterior.</small>' : ''}<div class="answers">${q.alternativas.map((v, j) => btn('answer:' + j, `<b>${'ABCD'[j]}</b><span>${safe(v)}</span>`, 'choice ' + (answered ? (q.gabarito === j ? 'correct' : a.answer === j ? 'incorrect' : '') : ''), answered ? 'disabled' : '')).join('')}</div>${answered ? `<div class="ex" id="feedback" tabindex="-1"><b>${a.answer === q.gabarito ? 'Acertou!' : 'Você marcou ' + safe(q.alternativas[a.answer]) + '. A resposta é ' + safe(q.alternativas[q.gabarito]) + '.'}</b><p>${safe(q.explicacao)}</p></div>` : ''}`
      : `<h1>${id === 4 ? writing[a.count % 4] : 'Aplique sem consultar'}</h1><p>${id === 4 ? track.writing : 'Escolha um problema do seu material. Resolva, confira e anote onde teve dúvida.'}</p>${a.mins >= 30 ? '<p>Inclua outro exemplo em uma situação diferente e verifique se a ideia funciona.</p>' : ''}${pad(id === 4 ? 'Seu parágrafo' : 'Sua tentativa', 'Você também pode fazer no papel.')}<details><summary>Conferir meu trabalho</summary><p>${id === 4 ? 'É possível identificar sua posição na primeira frase? O exemplo ajuda a entender o motivo? Revise um trecho genérico.' : 'Compare com o material. Você repetiu o resultado ou consegue justificar cada passo?'}</p></details>`,
    `<h1>O que fica para a próxima?</h1><p>${id < 4 ? q.tarefa : s[7]}</p>${pad('Recado para a próxima sessão', 'Uma ideia, um erro ou uma dúvida…')}<h3>Como foi?</h3><small>Escolha uma opção para concluir e planejar a revisão.</small><div class="answers">${['Ainda tenho dúvida', 'Preciso praticar', 'Consigo explicar'].map((v, j) => btn('finish:' + j, v, 'choice')).join('')}</div>`,
  ];
  return `<div class="measure lesson"><div class="bar"><b>${safe(a.topic)}</b>${btn('timer', ic('clock') + ' <span id="timer"></span><span class="sr" id="timerAction"></span>', 'soft', 'title="Pausar ou retomar cronômetro"')}</div>
 <div class="timeline">${p.map(([v, m], j) => `<span class="${i >= j ? 'completed' : ''}"><i></i>${v}<small>${m} min</small></span>`).join('')}</div>
 ${prompts[i]}${a.mins >= 30 && i === 2 && answered && id < 4 ? `<div class="note"><b>Para aprofundar</b><p>${s[7]} ${a.mins === 45 ? 'Crie um segundo exemplo com outra situação e confira se o raciocínio ainda funciona.' : ''}</p>${pad('Minha explicação', 'Escreva ou use seu caderno')}</div>` : ''}
 <div class="actions">${i > 0 ? btn('prev', 'Voltar', 'soft') : ''}${i < 3 ? btn('next', ['Ver exemplo', 'Praticar', 'Rever e concluir'][i], 'primary', i === 2 && id < 4 && !answered ? 'disabled' : '') : ''}</div></div>`;
}
function result() {
  const l = state.log.at(-1),
    slots = makeWeek(state, today(), 15),
    next = slots.find((x) => x.id != null && x.kind !== 'done'),
    rev = slots.find((x) => x.id === l.id && x.kind === 'review');
  return `<div class="measure"><div class="success">${brain}</div><h1>Sessão concluída!</h1><p>${safe(l.topic)} · ${l.ok === false ? 'O exercício deixou uma dúvida. O tema ganhou prioridade na revisão.' : l.level === 0 ? 'Vamos retomar este assunto em breve.' : 'Seu caderno está atualizado.'}</p>
 ${l.notes[3] ? `<div class="note"><b>Seu recado</b><p class="written">${safe(l.notes[3])}</p></div>` : ''}
 ${next ? `<h3>Próxima sessão</h3>${rows([next])}` : '<p>Você chegou ao fim das datas planejadas. Ajuste a semana para continuar.</p>'}
 ${rev ? `<p>Revisão de ${safe(l.topic)} em ${full(rev.d)}. ${l.level === 0 ? 'Vamos retomar a dúvida em outra situação.' : l.level === 1 ? 'Mais uma chance de praticar.' : 'Tente explicar sem olhar suas notas.'}</p>` : ''}
 <div class="actions">${btn('week', 'Ver minha semana', 'primary')}${btn('progress', 'Abrir caderno')}</div>
 ${persist ? '' : btn('keep', 'Guardar neste navegador', 'soft wide')}
 ${l.review && state.log.length > 1 && $('#contato') ? `<details class="entry"><summary>Quero ajuda na revisão semanal</summary><p>Estamos avaliando um piloto com correção comentada e acompanhamento do plano. Consulte a disponibilidade com a equipe. Não há cobrança aqui.</p><a href="${safe($('#contato').href)}" target="_blank" rel="noopener noreferrer">Perguntar sobre o piloto no Instagram ↗</a></details>` : ''}</div>`;
}
function resources() {
  const links = [
    ['Provas e gabaritos', '/biblioteca'],
    ['Disciplinas e checklists', '/estudar#revisar'],
    ['Oficina de redação', '/estudar/redacao'],
    ['Outros vestibulares', '/estudar/vestibulares'],
  ];
  return `<div class="wrap space"><div class="eyebrow"><i></i>Biblioteca</div><h1>O que você quer revisar?</h1>
 <p>Abra uma matéria para ver um exemplo. Escolha quando praticar.</p>
 <div class="library">${subjects.map((s, i) => `<details><summary>${label(i)}<span>${s[0]}<small>${safe(priorityName(state?.cfg || {}, i))}</small></span></summary><h3>${s[4]}</h3><p>${s[5]}</p>${btn('study:' + i, state ? 'Estudar agora' : 'Montar plano com este tema', 'soft')}</details>`).join('')}</div>
 <h2>Mais recursos</h2><p>Os materiais do Meu Provão abrem em outra aba e precisam de internet.</p>
 <div class="links">${links.map(([label, path]) => `<a href="${portal}${path}" target="_blank" rel="noopener noreferrer">${label} ↗</a>`).join('')}</div>
 <div class="actions">${btn('home', state ? 'Voltar a hoje' : 'Voltar ao início', 'soft')}${btn('treino', 'Diagnóstico da turma')}</div></div>`;
}
function schools() {
  const data = [
    [
      'Porcentagem',
      18,
      9,
      'Mostre que a pergunta pede quem ainda falta. Calcule a parte que já terminou e subtraia do total.',
    ],
    [
      'Interpretação',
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
  return `<div class="wrap space"><div class="board"><section><div class="eyebrow"><i></i>Prepara para escolas</div><h1>Da dúvida à próxima aula.</h1><p>Escolha um assunto, veja uma ação para a turma e leve uma sequência de revisão para a semana.</p>${btn('guide', 'Baixar roteiro de aula', 'primary')}<p><small>Demonstração com uma turma fictícia de 30 alunos.</small></p><div class="actions">${btn('treino', 'Fazer diagnóstico', 'soft')}${btn('turmas', 'Relatório e proposta')}</div></section>
 <section class="next"><small>Exemplo · 30 respostas em cada dia</small><h2>Onde a turma travou?</h2><div class="segments">${['Matemática', 'Português', 'Física', 'Geografia'].map((t, i) => btn('class:' + i, t, 'chip', on(i === teamExample))).join('')}</div>
 <h3>${data[0]}</h3><p>Segunda · ${data[1]} erraram a primeira atividade</p><progress aria-label="Erros na primeira atividade" max="30" value="${data[1]}"></progress><div class="note"><b>Quarta · Oficina</b><p id="intervention">${data[3]}</p></div><p>Sexta · ${data[2]} erraram uma atividade parecida</p><progress aria-label="Erros após a oficina" max="30" value="${data[2]}"></progress><p><small>As atividades são diferentes. O resultado orienta a conversa com a turma.</small></p></section></div></div>`;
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
    (a.since ? '' : 'Pausa · ') + Math.floor(n / 60) + ':' + String(n % 60).padStart(2, '0');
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
    next ? 'Dia livre. Próxima sessão em ' + full(next.d) + '.' : 'Dia livre. Ajuste a semana quando quiser.',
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
          btn('drop', 'Descartar rascunho', 'primary wide') +
          btn('close', 'Cancelar', 'link wide'),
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
            btn('replace', 'Substituir plano salvo', 'primary wide') +
            btn('close', 'Cancelar', 'soft wide'),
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
        '<p>Você pode usar só esta aba ou guardar o plano neste navegador. O Prepara não envia suas respostas, anotações ou datas para um servidor.</p><p>Em um computador compartilhado, use apenas a aba. Ao fechar ou atualizar a página, o plano temporário será perdido.</p>' +
          btn('close', 'Entendi', 'primary wide'),
      );
      break;
    case 'settings':
      pop(
        'Seus dados',
        `<p>${persist ? 'O plano e o caderno ficam neste navegador.' : 'Seu progresso dura até fechar ou atualizar a página.'}</p>${persist ? '' : btn('keep', 'Guardar neste navegador', 'primary wide')}${btn('download', 'Baixar caderno', 'soft wide')}${btn('reset', 'Excluir plano e recomeçar', 'link wide')}`,
      );
      break;
    case 'reset':
      pop(
        'Excluir tudo?',
        '<p>O plano, o histórico e as anotações serão apagados deste navegador.</p>' +
          btn('erase', 'Excluir tudo', 'primary wide') +
          btn('close', 'Manter meus dados', 'link wide'),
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
        `<p>${slots.length} sessões com início às ${state.cfg.hour} no horário do aparelho. O arquivo é uma cópia. Se o plano mudar, substitua os eventos antigos.</p>${btn('export', 'Baixar arquivo .ics', 'primary wide')}${btn('edit', 'Alterar horário', 'link wide')}`,
      );
      break;
    }
    case 'export':
      download(toCalendar(calendarSlots(), state.cfg.hour), 'prepara.ics', 'text/calendar;charset=utf-8');
      modal.close();
      break;
    case 'download':
      download(
        'Meu caderno · Prepara\n\n' +
          state.log
            .map(
              (x) =>
                x.date +
                ' · ' +
                x.topic +
                '\n' +
                Object.entries(x.notes)
                  .map(([k, v]) => parts(x)[k][0] + ' — ' + v)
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
          'Prepara · Roteiro de revisão',
          subjects[teamExample][1],
          'Segunda · Peça que resolvam individualmente.',
          q.enunciado,
          q.alternativas.join(' / '),
          'Quarta · ' + $('#intervention').textContent,
          'Gabarito da primeira atividade · ' + q.alternativas[q.gabarito] + '. ' + q.explicacao,
          'Sexta · Retome com uma nova situação, sem revelar a resposta.',
          r.enunciado,
          r.alternativas.join(' / '),
          'Gabarito da segunda atividade · ' + r.alternativas[r.gabarito] + '. ' + r.explicacao,
          'Registre as dúvidas que ficaram para a próxima semana.',
        ].join('\n\n'),
        'roteiro-prepara.txt',
      );
      break;
    }
  }
}
document.addEventListener('click', (e) => {
  const b = e.target.closest('[data-act]');
  if (!b || b.disabled) return;
  if (b.dataset.act !== 'undo') {
    undo = null;
    $('.toast').classList.remove('seen');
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
