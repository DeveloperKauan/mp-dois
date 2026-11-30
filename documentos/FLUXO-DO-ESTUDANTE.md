# Revisão da jornada do estudante

A interface começa pelo que o estudante pode fazer agora, não por um catálogo de páginas. As superfícies usam a linguagem de cartaz do Meu Provão: vermelho e branco para estrutura, recortes monocromáticos e papel pautado; dourado só em detalhes.

| Quando o estudante quer… | Onde começa | O que recebe ali |
| --- | --- | --- |
| Escolher um curso | Busca da home | Campus, turno, vagas para 2027, escolhas por vaga e última lista conhecida de 2026. |
| Entender se seu resultado ajuda | “Conferir meu resultado” na própria oferta | Mínimo de 2026 quando aplicável; ou distribuição de acertos de 2025; ou comparação do boletim com relatos gerais de 2025. A ficha completa é a opção sem JavaScript. |
| Entender a chamada de um curso | Resultado da própria oferta | Contagem das ocorrências por rodada quando há vínculo confirmado. A busca avançada por grupo e código continua disponível. |
| Comparar só seus acertos | Formulário na home | Resultados de 2023–2025. Da 3ª série de 2025, pode levar a pontuação ao curso sem digitá-la outra vez. |
| Estudar | Mesa de provas do guia | Uma série por vez, caderno e gabarito do mesmo dia e uma revisão marcável; sem baixar PDFs na abertura. |
| Praticar redação ou consultar regras | Recursos do guia | Exercício/redação, documentos e apoio abrem no contexto, preservando os endereços legados. |
| Saber a próxima data | Data do edital na home | Próximo evento datado e acesso direto ao dia na grade mensal. |
| Contribuir ou corrigir uma informação | Sobre e apoio | Fontes no Sobre, canais do projeto e formulário com recusa antes de digitar se o envio estiver indisponível. |
| Recuperar-se de um erro | No ponto onde ocorreu | Ação de retorno na tela 404/500 e na busca vazia, sem fingir que não houve convocação. |

A pesquisa continua usando exclusivamente agregados. Resultado informado na oferta via POST recebe resposta privada sem cache, sem alterar o endereço no modo com JavaScript. A edição da prova e o semestre de ingresso acompanham os indicadores; relatórios da comunidade não são cortes, escolhas por vaga não são chances e a última lista observada não é o limite de classificação.

## Reproduzir

`python -m unittest discover -s tests` e, com Flask executando, `python tests/browser_cartaz.py http://127.0.0.1:8000`. O roteiro novo passa por home, curso, devolutiva, cadernos, busca vazia e 404 (320, 390 e 1.280 px, com e sem JavaScript conforme a etapa).
