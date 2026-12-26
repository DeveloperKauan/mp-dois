const test = require('node:test');
const assert = require('node:assert/strict');
const d = require('../static/mp/alcance-dados.js');

test('Consultas não confundem a marca, o nome do exame e pesquisas de outras intenções', () => {
  const arquivo = d.gsc('\ufeffPrincipais consultas;Cliques;Impressões;CTR;Posição\nMeu Provao;3;10;30%;1,5\nprovão paulista;2;1.000;0,2%;15,8\n"nota, provão";1;20;5%;8');
  const grupos = d.resumo(arquivo);
  assert.equal(grupos[0].nome,'Provão Paulista · termo exato');
  assert.equal(grupos[2].nome,'Meu Provão · termo exato');
  assert.equal(grupos[1].nome,'Notas e calculadoras');
  assert.equal(d.totais(arquivo.dados).imp,1030);
  assert.equal(d.totais(arquivo.dados).cliques,6);
});
test('URLs são agrupadas sem mostrar consulta, posição ponderada por impressões', () => {
  const arquivo = d.gsc('Top pages,Clicks,Impressions,Position\nhttps://mp-dois.onrender.com/ofertas/2026/a?nota=1,2,10,2\nhttps://mp-dois.onrender.com/ofertas/2026/b,2,30,6\nhttps://provao.onrender.com/,1,2,2');
  assert.equal(d.resumo(arquivo)[0].pos,5);
  assert.equal(d.resumo(arquivo)[1].nome,'Domínio antigo');
  assert.ok(!JSON.stringify(arquivo).includes('nota=1'));
  assert.throws(()=>d.gsc('Top pages,Clicks,Impressions,Position\nhttps://outro.invalid/,2,10,2'));
});
test('CSV incompleto, comparação embutida ou linhas repetidas não viram métricas', () => {
  const cab = 'Top queries,Clicks,Impressions,Position\n';
  for (const invalido of [cab, cab+'teste,21,1,3',cab+'teste,1,2,3\nteste,1,2,3','abc,abc\n1,2']) {
    assert.throws(()=>d.gsc(invalido));
  }
});
test('Registros com prefixos do Render mantêm apenas contadores e permitem reimportação', () => {
  const linha = 'mp_uso_v1 2026-12-26 aabbccddeeff capa google pequena vista';
  const r = d.uso('outro log\n[INFO] '+linha+'\n{"message":"'+linha+'"}');
  const exportado = d.csvUso(r);
  assert.equal(d.uso(exportado)[0].n,2);
  assert.ok(!exportado.includes('message'));
  assert.throws(()=>d.uso(linha.replace('google','livre')));
  assert.throws(()=>d.uso('sem contagem'));
});
