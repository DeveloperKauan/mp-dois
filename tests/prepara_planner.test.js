// Executar com node --test tests/prepara_planner.test.js
const { test } = require('node:test');
const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const { join } = require('node:path');
const { runInNewContext } = require('node:vm');
const source = ['conteudo', 'planner']
  .map((file) => readFileSync(join(__dirname, '../static/prepara', file + '.js'), 'utf8'))
  .join('\n');
const { seed, makeWeek, parts, createSession, complete, shift, toCalendar, questions } = runInNewContext(
  source + '\n({seed,makeWeek,parts,createSession,complete,shift,toCalendar,questions:EXERCISES})',
);
const monday = '2026-12-14';
function student() {
  const s = seed();
  s.cfg.days = [1, 3, 5];
  return s;
}

test('blocos e rotação dependem da duração e do objetivo', () => {
  const s = student();
  for (const mins of [5, 15, 30, 45]) {
    s.cfg.time = mins;
    assert.equal(
      parts({ mins, id: 0 }).reduce((total, part) => total + part[1], 0),
      mins,
    );
    assert.equal(makeWeek(s, monday).filter((x) => x.id != null).length, 3);
  }
  assert.equal(makeWeek(s, monday)[2].id, 1);
  s.cfg.goal = 'Enem';
  assert.equal(makeWeek(s, monday)[2].id, 4);
});

test('erro ganha prioridade, redução de tempo é pontual, pausa e falta não duplicam a carga', () => {
  const s = student();
  s.active = createSession(s, makeWeek(s, monday)[0], monday);
  s.active.answer = 0;
  complete(s, s.active, 2, monday);
  const wed = shift(monday, 2),
    fri = shift(monday, 4);
  s.changes[wed] = { time: 5 };
  const w = makeWeek(s, wed);
  assert.equal(w[0].kind, 'review');
  assert.equal(w[0].mins, 5);
  assert.equal(w[2].mins, 15);
  s.skip.push(wed);
  assert.equal(makeWeek(s, wed)[0].kind, 'free');
  assert.equal(makeWeek(s, wed)[2].kind, 'review');
  s.active = createSession(s, w[0], wed);
  s.active.notes[2] = 'Uma dúvida';
  assert.equal(makeWeek(s, fri)[0].notes[2], 'Uma dúvida');
  assert.notEqual(s.active.variant, s.log[0].variant);
});

test('intervalos de 1, 3 e 7 dias respeitam a agenda, alterações e o fim do plano', () => {
  for (const [level, interval] of [
    [0, 1],
    [1, 3],
    [2, 7],
  ]) {
    const s = student();
    s.cfg.days = [0, 1, 2, 3, 4, 5, 6];
    s.active = createSession(s, makeWeek(s, monday)[0], monday);
    s.active.answer = 1;
    complete(s, s.active, level, monday);
    const due = shift(monday, interval);
    assert.equal(makeWeek(s, monday, 15).find((x) => x.kind === 'review').d, due);
    s.changes[due] = { id: 3, time: 5, force: true };
    assert.equal(makeWeek(s, due)[0].id, 3);
    s.cfg.end = due;
    assert.ok(
      makeWeek(s, due)
        .slice(1)
        .every((x) => x.kind === 'end'),
    );
  }
});

test('as alternativas são distintas e a agenda omite notas pessoais e dias livres', () => {
  for (const q of questions) {
    assert.equal(new Set(q.alternativas).size, 4);
    assert.ok(q.alternativas[q.gabarito]);
  }
  const s = student();
  s.cfg.focus = 5;
  s.cfg.only = true;
  s.cfg.custom = 'Capítulo 1, química; revisão';
  s.active = createSession(s, makeWeek(s, monday)[0], monday);
  s.active.notes[0] = 'rascunho privado';
  const ics = toCalendar(makeWeek(s, monday), '18:00');
  assert.equal(ics.match(/BEGIN:VEVENT/g).length, 3);
  assert.ok(!ics.includes('rascunho privado'));
  assert.ok(ics.includes('Capítulo 1\\, química\\; revisão'));
});
