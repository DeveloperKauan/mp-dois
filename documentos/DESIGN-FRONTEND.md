# Front-end do Meu Provão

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
