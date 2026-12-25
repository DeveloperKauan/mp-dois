/* Quem somos: um toque em alguém da turma e o pulo passa pela faixa, de um para o outro. */
(() => {
'use strict';
const turma = MP.$('[data-corrente]');
if (!turma) return;
const quem = MP.$$('.corrente-quem svg', turma);
turma.addEventListener('click', e => {
  if (MP.calmo() || !e.target.closest('.corrente-quem')) return;
  quem.forEach((n, i) => n.animate(
    [{transform: 'none'}, {transform: 'translateY(-38px)', easing: 'cubic-bezier(.4,0,.8,.4)'}, {transform: 'none'}],
    {duration: 480, delay: i * 170, easing: 'cubic-bezier(.2,.7,.4,1)'}));
});
})();
