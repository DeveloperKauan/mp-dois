'use strict';
// Datas locais ao meio-dia evitam que a meia-noite UTC troque a data do estudante.
const DAYS = ['Dom', 'Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb'];
const keyOf = (d) =>
  [d.getFullYear(), d.getMonth() + 1, d.getDate()].map((v) => String(v).padStart(2, '0')).join('-');
const today = () => keyOf(new Date()),
  parseDay = (s) => new Date(s + 'T12:00:00');
function shift(s, n) {
  const d = parseDay(s);
  d.setDate(d.getDate() + n);
  return keyOf(d);
}
const day = (s) => parseDay(s).getDay(),
  short = (s) => DAYS[day(s)] + ' ' + Number(s.slice(-2)),
  week = (s) => Array.from({ length: 7 }, (_, i) => shift(s, i)),
  full = (s) => parseDay(s).toLocaleDateString('pt-BR', { day: 'numeric', month: 'short' }).replace('.', '');
const durations = [5, 15, 30, 45];
const subjects = [
  [
    'Matemática',
    'Porcentagem',
    'percent',
    'ribbon',
    'Como achar a parte que sobrou?',
    'Tire do total a parte que saiu. Se 35% dos livros foram vendidos, restam 65%. Para achar 65% de 80, multiplique 80 por 0,65. Sobram 52 livros.',
    'Em dois reajustes, a segunda conta começa no valor atualizado. Se só conhece o valor final, divida pelo fator do último ajuste.',
    'Explique como você sabe qual valor vale 100%.',
  ],
  [
    'Português',
    'Leitura de argumentos',
    'book',
    'peach',
    'Como separar uma opinião do motivo?',
    'Em “a linha precisa de mais ônibus, pois está lotada”, a proposta é aumentar a frota. A lotação é o motivo. Procure o que o autor quer que o leitor aceite.',
    '“Embora” admite uma ideia contrária. “Porque” introduz a razão. Leia a frase sem esses dois trechos para localizar a proposta.',
    'Pegue uma manchete e escreva uma tese e um motivo em duas frases.',
  ],
  [
    'Física',
    'Velocidade média',
    'spark',
    'mint',
    'O tempo parado entra no cálculo?',
    'Divida a distância total pelo tempo total, incluindo paradas. Para 20 km em 30 min, converta 30 min em meia hora. A velocidade média é 40 km/h.',
    'Confira as unidades. Se a velocidade está em km/h, transforme minutos em horas dividindo por 60. Para calcular uma parte da rota, desconte a distância e o tempo já usados.',
    'Invente um trajeto com uma pausa e mostre como ela muda a velocidade média.',
  ],
  [
    'Geografia',
    'Escala cartográfica',
    'globe',
    'sky',
    'O que significa 1 para 100 mil?',
    'Cada centímetro no papel representa 100 mil centímetros no terreno. Isso equivale a 1 km. Um caminho de 3 cm, nessa escala, mede 3 km.',
    'Para ir do mapa ao terreno, multiplique pelo número da escala. Para voltar, divida. Antes de comparar, use a mesma unidade.',
    'Crie uma escala para representar uma rua de 400 m num desenho de 4 cm.',
  ],
  [
    'Redação',
    'Defender uma ideia',
    'pen',
    'peach',
    'Como mostrar por que uma ideia importa?',
    'Uma ideia fica mais clara quando você mostra o efeito de um fato. Exemplo — Quando a biblioteca fecha antes da saída das aulas, quem trabalha de manhã perde o único momento para estudar lá.',
    'Escolha uma proposta, explique o motivo e dê um exemplo concreto. Depois, corte as palavras que apenas repetem a proposta.',
    'Releia o texto. Grife o motivo e troque uma expressão vaga por um exemplo.',
  ],
  [
    'Meu material',
    'Estudo livre',
    'book',
    'mint',
    'O que você já lembra sem consultar o material?',
    'Separe uma página, vídeo ou anotação. Procure uma ideia que você não conseguiu explicar e escreva um exemplo com suas palavras.',
    'Feche o material e refaça o exemplo. Depois compare os passos que faltaram e corrija sua anotação.',
    'Anote uma dúvida concreta para a próxima sessão.',
  ],
];
const writing = [
  'Como melhorar o acesso à leitura no seu bairro?',
  'Por que tantos estudantes têm dificuldade para conciliar trabalho e escola?',
  'Que mudança melhoraria o transporte dos estudantes?',
  'Como reduzir o desperdício de alimentos na escola?',
];
const priorityName = (p, i) => (i === 5 ? p.custom || subjects[i][1] : subjects[i][1]);
function blank(date = today()) {
  return {
    goal: 'Provão Paulista',
    time: 15,
    focus: 0,
    days: [0, 2, 4].map((i) => day(shift(date, i))),
    byDay: {},
    custom: '',
    end: '',
    hour: '18:00',
    start: date,
    only: false,
  };
}
function seed() {
  return { cfg: blank(), log: [], active: null, skip: [], changes: {} };
}
function lastOf(s, i) {
  return s.log.findLast((x) => x.id === i && (i !== 5 || x.topic === priorityName(s.cfg, i)));
}
function pending(s, i) {
  const last = lastOf(s, i);
  return last ? shift(last.date, last.level === 0 ? 1 : last.level === 1 ? 3 : 7) : null;
}
function makeWeek(s, date = today(), length = 7) {
  const cfg = s.cfg,
    unfinished = s.active,
    fixed = new Set(),
    last = {},
    previous = s.log.at(-1);
  for (let i = 0; i < subjects.length; i++) last[i] = lastOf(s, i)?.date || '';
  const order = [cfg.focus, ...(cfg.only ? [] : tracks[cfg.goal].order.filter((i) => i !== cfg.focus))];
  const due = order
    .map((id) => ({ id, date: pending(s, id) }))
    .filter((x) => x.date)
    .sort((a, b) => a.date.localeCompare(b.date));
  let prev = previous?.id;
  return Array.from({ length }, (_, index) => shift(date, index)).map((d) => {
    const taken = s.log.findLast((x) => x.date === d),
      override = s.changes[d] || {},
      mins = override.time ?? cfg.byDay[day(d)] ?? cfg.time;
    const line = { d, mins };
    if (unfinished && d === date) {
      fixed.add(unfinished.id);
      prev = unfinished.id;
      last[prev] = d;
      return { ...line, ...unfinished, d, kind: 'active' };
    }
    if (taken) return { ...line, ...taken, kind: 'done' };
    if (cfg.end && d > cfg.end) return { ...line, kind: 'end' };
    if (s.skip.includes(d) || (!cfg.days.includes(day(d)) && !override.force))
      return { ...line, kind: 'free' };
    const reviews = due.filter((x) => !fixed.has(x.id) && x.date <= d).map((x) => x.id);
    // Intercalar a prioridade com a matéria vista há mais tempo.
    const mix = order.slice(1).sort((a, b) => last[a].localeCompare(last[b]));
    const i = override.id ?? reviews[0] ?? (prev === cfg.focus && mix.length ? mix[0] : cfg.focus);
    const kind = reviews.includes(i)
      ? 'review'
      : override.id != null
        ? 'pick'
        : i === cfg.focus
          ? 'focus'
          : 'mix';
    if (kind === 'review') fixed.add(i);
    last[i] = d;
    prev = i;
    return { ...line, id: i, topic: override.topic || priorityName(cfg, i), kind };
  });
}
function createSession(s, slot, date = today()) {
  const { id, mins, topic } = slot;
  const count = s.log.filter((x) => x.id === id && x.topic === topic).length;
  const variant = 4 * (count % reading.length) + id;
  return {
    date,
    id,
    topic,
    mins,
    variant,
    count,
    goal: s.cfg.goal,
    idx: 0,
    answer: null,
    notes: {},
    elapsed: 0,
    since: null,
    review: slot.kind === 'review',
  };
}
function parts(a) {
  const [warm, work, apply, wrap] = {
    5: [1, 1, 2, 1],
    15: [2, 4, 6, 3],
    30: [4, 8, 12, 6],
    45: [5, 12, 20, 8],
  }[a.mins];
  return [
    ['Lembrar', warm],
    ['Entender', work],
    [a.id === 4 ? 'Escrever' : 'Aplicar', apply],
    ['Rever', wrap],
  ];
}
function complete(s, a, level, d = today()) {
  if (!s.active) return;
  const ok = a.id < 4 && a.answer != null ? a.answer === EXERCISES[a.variant].gabarito : null;
  const adjusted = ok === false ? 0 : level;
  const entry = { ...a, date: d, level: adjusted, ok, feeling: level, since: null };
  s.log.push(entry);
  s.active = null;
  s.skip = s.skip.filter((x) => x !== d);
  delete s.changes[d];
  return entry;
}
function toCalendar(slots, hour) {
  const clean = (str) => str.replace(/[\\;,]/g, (c) => '\\' + c).replace(/[\n\r]+/g, ' ');
  const fmt = (d) => d.toISOString().replace(/[-:]/g, '').split('.')[0] + 'Z';
  const rows = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Prepara//Estudos//PT-BR', 'CALSCALE:GREGORIAN'];
  for (const x of slots.filter((x) => x.id != null && x.kind !== 'done')) {
    const start = new Date(x.d + 'T' + hour);
    rows.push(
      'BEGIN:VEVENT',
      'UID:' + x.d + '-' + x.id + '@agenda.prepara',
      'DTSTAMP:' + fmt(new Date()),
      'DTSTART:' + fmt(start),
      'DTEND:' + fmt(new Date(+start + x.mins * 60000)),
      'SUMMARY:Prepara · ' + clean(x.topic),
      'END:VEVENT',
    );
  }
  return rows.concat('END:VCALENDAR', '').join('\r\n');
}
