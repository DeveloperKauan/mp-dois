# Acompanhar ingresso · B11

Laboratório local, sem boletins reais, alteração de inscrição, conta no portal ou banco de produção. Esta fatia preserva `/nota-final`, `#acompanhamento` e `#titulo-datas`.

| Família / estado | Controle, resultado e retorno | Evidência |
|---|---|---|
| Familiar sem nota | Ao abrir a página, a área da Vunesp é a ação principal. As opções partem de 0/4. O campo de nota fica fechado e não condiciona datas, busca ou ficha. | `browser_opcoes_ingresso`, `browser_comunidade` |
| Próxima data e fonte | Mostrar o dia ou intervalo previsto no edital, horário de Brasília quando publicado, ou apenas o mês se não houver dia. Não chamar uma previsão de resultado divulgado. Calendário e Área do Estudante são links separados; falta de data encaminha à banca. | `test_ingresso_agora`, `browser_ingresso_agora` |
| Ano e semestre | “Ver este período” leva o foco à próxima ação. 2027/2 não mostra opções de 2027/1. Se havia opções, podem ser retomadas por POST de volta ao período original; não atravessam como ofertas disponíveis. A nota permanece no mesmo ano e não é reutilizada em outro. 2026 mostra acesso a chamadas históricas do semestre. | `test_ingresso_agora`, `browser_opcoes_ingresso` |
| Busca / Enter / vazio / limpeza | Nome, campus ou cidade, com acentuação opcional. Enter funciona sem JS. Busca sem correspondência explica o que refinar; se todas já foram adicionadas, diz isso. É possível limpar só a busca. | `browser_opcoes_ingresso`, `browser_percursos_produto` |
| Adicionar / remover | Cada resultado identifica curso, campus, instituição e turno. Um clique adiciona/remover sem etapa intermediária. Contador e mensagem anunciam a mudança. A quinta é recusada no servidor e duplicatas não contam duas vezes. | `test_ingresso_agora`, `browser_opcoes_ingresso` |
| Boletim opcional e filtros | Abrir no teclado ou toque; nota fora do intervalo retorna ao campo com erro e conserva a lista. Zero é válido. Limpar a nota conserva opções e busca. Comparar somente quando houver referência autorizada da mesma oferta, ano, semestre, grupo, reserva e escala; faixa ou relato, nunca aprovação. | `test_ingresso_agora`, `test_planejamento`, `browser_opcoes_ingresso` |
| Abrir ficha ou histórico e voltar | Um só formulário de POST leva nota, grupo/reserva, busca e as escolhas, inclusive valores digitados que ainda não foram aplicados, e devolve a lista. Histórico informa ingresso anterior, não convocação atual. Nenhum valor vai na URL ou para a Vunesp. | `browser_ingresso_agora`, `browser_opcoes_ingresso`, `browser_percursos_produto` |

Para repetir com Chromium e sem credenciais de produção:

```sh
python -m unittest discover -s tests -v
python tests/browser_opcoes_ingresso.py http://127.0.0.1:8000
python tests/browser_ingresso_agora.py http://127.0.0.1:8000
python tests/medir_jornadas.py http://127.0.0.1:8000 --rota /nota-final --repeticoes 5
```

Cobertura em 320/360/390/768/1280 px, com e sem JS. O teste do portal confere a URL; não consulta um boletim. O catálogo operacional ainda só contém 2027/1, e as referências específicas do pacote embarcado ainda não foram liberadas. Cenários com referência usam fixtures privadas. Não há evidência de uso em campo, verificação humana de leitor de tela ou release público nesta fatia.
