/* A conta de nota.py no navegador. Pesos e questões vêm do contrato escrito na página pelo servidor. */
(raiz => {
'use strict';
const soma = acertos => Object.values(acertos).reduce((a, b) => a + b, 0);
const itensPorArea = (c, serie) => {
  const total = Object.fromEntries(Object.keys(c.areasProva).map(a => [a, 0]));
  for (const [m, n] of Object.entries(c.itens[serie])) total[c.materias[m].area] += n;
  return total;
};
/* Quanto um acerto da 3ª série soma na nota final, em cada área da prova. */
const valorDoAcerto = (c, area, regime = 'regular') => {
  const peso = c.pesos[regime][2], areas = Object.keys(c.areasProva);
  if (!area) return Object.fromEntries(areas.map(a => [a, peso / c.questoes]));
  const pesos = c.areas[area].pesos, total = areas.reduce((t, a) => t + pesos[a], 0), itens = itensPorArea(c, 3);
  return Object.fromEntries(areas.map(a => [a, pesos[a] * peso / (total * itens[a])]));
};
const pontosSerie = (c, serie, acertos, regime = 'regular', area = null) => {
  const peso = c.pesos[regime][serie - 1];
  if (typeof acertos === 'number') return acertos * peso / c.questoes;
  if (serie < 3 || !area) return soma(acertos) * peso / c.questoes;
  const valor = valorDoAcerto(c, area, regime);
  return Object.entries(acertos).reduce((t, [m, n]) => t + n * valor[c.materias[m].area], 0);
};
/* series: {1: acertos por matéria, total ou null}. Etapa sem resultado entra como o que ainda dá para somar. */
const calcular = (c, series, redacao, regime = 'regular', area = null) => {
  const pesos = c.pesos[regime], etapas = [];
  for (const s of [1, 2, 3]) {
    if (!pesos[s - 1]) continue;
    const a = series[s] ?? null;
    etapas.push({chave: String(s), maximo: pesos[s - 1], acertos: a === null ? null : typeof a === 'number' ? a : soma(a),
      pontos: a === null ? null : pontosSerie(c, s, a, regime, area)});
  }
  etapas.push({chave: 'red', maximo: pesos[3], acertos: null, pontos: redacao ?? null});
  const garantidos = etapas.reduce((t, e) => t + (e.pontos ?? 0), 0);
  const aberto = etapas.reduce((t, e) => t + (e.pontos === null ? e.maximo : 0), 0);
  return {etapas, garantidos, aberto, maximo: garantidos + aberto, completa: !aberto};
};
/* Combinações de redação e acertos da 3ª série que alcançam a meta. */
const caminhos = (c, falta, regime, redacoes = [10, 12, 14, 16, 18, 20], minimo = 0) => {
  const porAcerto = c.pesos[regime][2] / c.questoes;
  return redacoes.map(r => {
    const n = Math.max(minimo, Math.ceil((falta - r) / porAcerto - 1e-9));
    return {redacao: r, acertos: n <= c.questoes ? n : null};
  });
};
raiz.Nota = {soma, itensPorArea, valorDoAcerto, pontosSerie, calcular, caminhos};
})(typeof module === 'object' && module.exports ? module.exports : window);
