# Revisão da jornada do estudante

A versão publicada em 1/12/2026 começa com Planejar, Cursos, Estudar ou Ingresso. O [inventário atual](INVENTARIO.md) registra as rotas e critérios de uso; o quadro abaixo preserva o desenho inicial para comparação. Na mesa de estudo, só o simulado da primeira série tem pontuação diretamente comparável. As outras séries mostram a distribuição sem calcular posição com o total bruto.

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

## Mesa de estudo

A entrada /estudar oferece a escolha de série e a próxima ação. Cada material tem endereço próprio, seção atual marcada e conteúdo completo: /estudar/provas, /estudar/redacao, /estudar/vestibulares, /estudar/edital, /estudar/leituras e /estudar/apoio. Os endereços antigos passam para a página equivalente sem descartar filtros válidos. Links com só uma âncora na entrada antiga chegam ao trecho que orienta o material certo.

- Provas: caderno e gabarito oficiais da aplicação principal de 2025, com tamanho antes de abrir. O formulário responde na própria página, distingue mediana de nota de corte e envia os acertos apenas por POST privado.
- Redação: atividade editorial explicitamente não oficial, rascunho que não sai do navegador, checklist e exemplo comentado. A galeria pública só é consultada a pedido.
- Edital e orientação: as páginas respondem à dúvida antes de apontar para os documentos; a edição e o ingresso acompanham as informações. Apoio distingue atendimento oficial de orientação da comunidade.

Confirme com `python -m unittest discover -s tests` e `python tests/browser_estudar.py http://127.0.0.1:8000`: de 320 a 1440 px, com e sem JavaScript, sem PDFs baixados na abertura.
