# Front-end do Meu Provão

A revisão de 1/12/2026 mantém a direção abaixo: a entrada principal da home é Planejar, com busca disponível na mesma página. Estudar tem seis guias próprias; no desktop, busca e ficha usam a largura disponível, inclusive quando só há uma oferta. O rodapé encerra a página com a mesma marca e destinos específicos, sem repetir o menu. Os relatos de revisões abaixo são históricos. Veja o [inventário atual](INVENTARIO.md).

A versão de **Sobre** indicada pelo projeto é a referência: uma faixa vermelho/vinho, títulos brancos fortes, cantos inferiores largos e dourado pontual. A home leva essa abertura de borda a borda e deixa a busca disponível na primeira tela. Nas ferramentas, o branco é a superfície de leitura; navegação, pergunta e resultado são separados por escala tipográfica e espaço, sem caixas em volta de cada seção.

## Referências aplicadas
- [Frontend Design, Anthropic](https://github.com/anthropics/skills/blob/main/skills/frontend-design/SKILL.md): composição e tipografia específicas da marca. A colagem do megafone vem do vocabulário visual do projeto, não de um banco genérico de ilustrações.
- [Frontend Skill, OpenAI](https://developers.openai.com/blog/designing-delightful-frontends-with-gpt-5-4): uma composição na home, controles funcionais primeiro e revisão em navegador real. Nas ferramentas, usar divisões leves e reservar cor para ações, estados e resultados.
- [unslop-ui](https://github.com/felipebasurto/unslop-ui): sem badges nem enfeites nas tabelas; manter o texto que evita confundir percentil e classificação oficial.
- [Revenue-Centric Design](https://github.com/heliocosta-dev/revenue-centric-design): o aluno encontra o valor primeiro. A home abre com a busca, sem cadastro, e o comparador leva à resposta ao enviar.
- [Incredibly Pretty Websites](https://github.com/badmuriss/incredibly-pretty-websites): testar ritmo, hierarquia e composição nas larguras reais antes de concluir.

A Manrope vem da [família distribuída pelo Google Fonts](https://github.com/google/fonts/tree/main/ofl/manrope) sob SIL OFL. A versão latina é servida pelo próprio site e usada só na tipografia de destaque; o texto corrido usa a fonte do sistema. Não há chamadas externas de fonte nem dependência de JavaScript para buscar ou comparar. A licença acompanha o arquivo em `static/fontes/`.

## Passada de acabamento
Aplicamos “value first” ao que acontece depois do clique: as buscas de cursos e chamadas levam ao resultado, e a matéria mostra os números e a ação de comparar antes da explicação. As áreas de leitura ganharam uma folha pautada, fita e lápis desenhado no próprio site. Resultados, filtros e tabelas ficaram sem textura. A decisão segue a separação entre elementos decorativos e operacionais dos dois guias.

## Terceira revisão: acabamento e verificação
1. **Leitura no celular:** conferimos as oito páginas principais. O guia ganhou quatro pontos de entrada curtos; o calendário destaca gabarito, desempenho e primeira chamada; o resultado de cursos agrupa as métricas por oferta.
2. **Entendimento:** a faixa na ficha é apenas referência histórica, não filtro ou recomendação. O texto da calculadora indica o período coberto e aponta para o edital. As chamadas identificam que a última aparição é entre as listas consultadas.
3. **Funcionamento:** navegação responsiva com e sem JavaScript; confirmação de que a galeria não mostra botões inertes e não mistura uma resposta antiga com o filtro atual.

## Retorno direto e calendário: cinco passagens
1. **Referência.** A versão de desenvolvimento e as capturas indicadas pelo projeto foram usadas para recuperar o retorno dado ao aluno ao consultar um curso. As colagens usam vermelho, papel, recortes escuros e fita pequena, em vez de trazer de volta os números individuais do site antigo.
2. **Hierarquia.** O resultado vem primeiro; os cinco campos entram numa única unidade. As dicas curtas têm ⓘ acessível, e a régua da simulação mostra a escala sem substituir os dados. O calendário é uma grade de mês, com prazos sem dia em separado.
3. **Integridade.** A ficha testa o requisito de 2026 ou compara a nota autodeclarada de 2025 com o agregado da mesma prova. A menor faixa e a faixa que contém a mediana não são cortes por curso. Não há probabilidade inventada. O formulário envia só o necessário por POST, sem guardar resultado ou colocá-lo na URL.
4. **Uso no celular.** Verificamos layout, erros, ícones de informação pelo teclado e percurso com e sem JavaScript. Nenhum calendário ou dica depende de hover.
5. **Regressão.** Repetimos o percurso até as oito páginas principais, links legados, chamada oficial e testes da galeria. A identificação de oferta e os dados de fontes não mudaram.
