# Inventário do Meu Provão

Retrato da branch candidata do Plano Mestre iniciada em 1/12/2026. Consulte o registro de execução para a versão em teste; não pressupõe publicação. São 40 regras Flask, excluindo os métodos implícitos HEAD/OPTIONS. A regra `/estudar/<material>` tem seis páginas; a regra de oferta é reutilizada em 925 fichas. O sitemap soma 941 URLs: 16 páginas gerais e as fichas.

## O que o estudante pode fazer

A navegação dá os nomes **Calculadora**, **Cursos e notas** e **Estudar** às três entradas principais. Dentro do percurso, **Meu caminho** reúne Minha prova, Escolher curso e Acompanhar. As etapas têm URLs canônicas próprias para links diretos. A ficha permite simular e retornar à mesma oferta ou abrir o acompanhamento já com ela selecionada (ingresso 2027/1). Cenários pessoais continuam por POST; acertos não se tornam nota de boletim e um cenário de outra turma não é tratado como parte deste ingresso. A outra guia principal, **Estudar**, começa com treino e redação; regras e guias ficam como referência.

| Rota | Tarefa | Como continua |
|---|---|---|
| GET `/` | Encontrar o próximo passo, buscar um curso, iniciar Planejar com a trajetória regular que termina em 2027, ver a próxima data ou chegar à Monitoria e à Comunidade. | Planejar, Cursos, Estudar e Ingresso. O grupo é externo, com apoio conforme disponibilidade. |
| GET/POST `/planejar` | Identificar a trajetória, informar acertos conhecidos de cada etapa, trabalhar uma meta e explorar cenários. A retomada no mesmo aparelho só exibe acertos ao selecionar Retomar. Se a pessoa não souber a edição, pode planejar sem regra ou nota inferida. | Buscar curso com o cenário, abrir a mesma oferta e voltar com os campos preservados por POST. Não é boletim nem chance de aprovação. |
| GET/POST `/cursos-e-vagas` | Buscar e filtrar ofertas; consultar vagas iniciais por grupo e reserva. Sem vínculo confirmado, não mostrar zero. A fonte secundária pode ordenar por procura, com o denominador geral da oferta. | A ficha preserva contexto por POST sem JavaScript. A procura e as chamadas não substituem a alocação do grupo. |
| GET/POST `/cursos-e-vagas?aba=chamadas` | Buscar listas históricas por oferta, instituição, código, semestre e grupo. | Uma ocorrência é uma aparição em lista; não é matrícula nem nota de corte. Leva às datas do ingresso de 2027, distinguindo o processo anterior. |
| GET/POST `/ofertas/2026/<codigo>` | Ver instituição, campus, turno, vagas, concorrência e histórico da mesma oferta. Onde não há referência verificável para o recorte, aparece N/A. | Conferir resultado, consultar chamadas e voltar à origem. Reportar erro leva somente o código público da oferta ao Apoio. |
| GET/POST `/nota-final` | Acompanhar o ingresso e até quatro ofertas; a nota do boletim é opcional. O catálogo disponível cobre 2027/1; outros recortes mantêm as datas e o portal oficial. | Abrir a ficha ou seu histórico e voltar por POST. O erro de nota devolve o foco ao campo, sem descartar o que foi selecionado. |
| GET `/provao-2026` | Ver a grade mensal, as datas do exame e do ingresso, os eventos sem dia definido e os links oficiais. | Aplicação extra em 9–10/12 apenas para convocados da 1ª/2ª séries, com horários separados do texto de elegibilidade. A janela de recurso só começa na publicação efetiva. A aplicação extra não substitui a próxima etapa geral. |
| GET `/estudar` | Escolher série, corrigir os dois dias, filtrar temas por série/disciplina/edição e abrir checklists com autoria e período. | As seis guias abaixo entregam conteúdo antes de enviar o leitor a outra fonte. |
| GET/POST `/estudar/provas` | Abrir os cadernos e gabaritos oficiais de 2025 sob demanda; somar os acertos dos dois dias, ver quantas questões faltaram e por onde revisar. Por série, dois exemplos levam direto à questão no caderno e oferecem dica e resposta explicada, sem inferir a disciplina em que houve dificuldade. A 1ª série também compara o total de 0 a 90. | Na 2ª/3ª, mediana, quartis e distribuição continuam disponíveis. O caderno tem 90 questões e a base tem 88 itens comparáveis inferidos, sem mapa por questão; não há percentil do simulado. |
| GET/POST contextual `/estudar/redacao` | Escrever rascunho privado, revisar pelo checklist, reescrever um trecho com opção de desfazer, baixar e ler trecho comentado. | A galeria pública é opcional e separada. O POST da oficina carrega apenas o cenário para retornar, nunca o rascunho; não solicita correção. |
| GET `/estudar/vestibulares` | Entender Provão, Fuvest e Enem e localizar os portais oficiais. | Próximo passo conforme a prova a fazer. |
| GET `/estudar/edital` | Localizar os documentos da edição, ver grupos A/B/C, pesos e o mínimo de acertos. | `#grupos` recebe links do calendário e das fichas; o edital completo fica na fonte oficial. |
| GET `/estudar/leituras` | Entender escolhas, vagas e chamadas com exemplos e análises. | Abre a ferramenta ou a matéria pertinente sem confundir anos. |
| GET `/estudar/apoio` | Ir ao grupo de estudo ou diretamente à Área do Estudante na Vunesp. Montar mensagem de correção com o código público da oferta, sem enviar pelo site. | Não há chamado gravado no site. O grupo e o Instagram são canais da equipe; a Vunesp é a fonte oficial. |
| GET/POST `/analises` | Explorar acertos por série/edição de 2023–2025, empates, distribuição e cobertura. | Compare apenas resultados na mesma escala. PDFs de simulado e boletim não são intercambiáveis. |
| GET `/analises/30-acertos-em-2025` | Ler a matéria de 30 acertos na 3ª série de 2025, com gráfico e recorte. | Pode abrir o comparador ou baixar as contagens em `/analises/30-acertos-em-2025/distribuicao.csv`. |
| GET/POST `/calculadora` | Consultar o cálculo oficial e o mínimo aplicável, ou os modos históricos realmente cobertos. | Explica a escala e distingue simulação histórica da nota do boletim. |
| POST `/meu-resultado` | Continuar uma consulta privada ou informar uma expectativa na mesma devolutiva. | Não publica resultado em URL; não é uma página de entrada por GET. |
| GET `/sobre` | Entender a equipe, a independência do projeto e as fontes em `#fontes`. | O fichário separa fonte oficial, fonte secundária, relatos voluntários e estimativa, com um próximo passo para cada dado. |
| GET/POST `/formulario` | Contribuir com consentimento por oferta reconhecida em 2027/1 e receber recibo após confirmação. | Sem adaptador verificado, não recebe relatos. O formulário curto foi ensaiado localmente; não grava pelo mecanismo legado nem torna nota automaticamente pública. |

## Verificação de navegação

- `tests/test_links_publicos.py` verifica links e âncoras locais renderizados nas páginas principais e nos estados de busca e erro, sem consultar serviços externos.
- `tests/browser_percursos_produto.py` percorre as rotas e aliases mais usados com e sem JavaScript em larguras de celular e PC. Exercita o Enter dos formulários, a revisão por série e a ida e volta da ficha sem publicar os valores informados.

## Endereços antigos preservados

| URL antiga | Destino |
|---|---|
| `/guia-do-provao` | `/estudar` ou material selecionado por seção válida. |
| `/cartilhas`, `/redacoes`, `/vestibulares`, `/visualizador_pdf`, `/blog`, `/links` | Respectivamente `/estudar/provas`, `/estudar/redacao`, `/estudar/vestibulares`, `/estudar/edital`, `/estudar/leituras`, `/estudar/apoio`. |
| `/chamadas-anteriores` | `/cursos-e-vagas?aba=chamadas`. |
| `/analises?aba=ofertas` e `?aba=chamadas` | Modos de compatibilidade do comparador, fora do índice quando filtrados. |

Os 301 mantêm filtros públicos válidos nos destinos que os usam; não transportam acertos privados. Páginas 404/500 oferecem recuperação, sem expor detalhes internos.

## Serviços e dados

| Rota | Função |
|---|---|
| GET `/get_json_categories`, `/get_json_institutions`, `/get_json_courses`, `/get_all_institutions`, `/get_all_courses` | Categorias, instituições, cursos e sugestões para clientes antigos; a busca atual não depende delas. |
| GET `/get_filter_options` | Opções legadas se o Supabase estiver configurado; em falha, JSON estável sem dado da exceção. Não é a busca da home. |
| POST `/search_supabase`; GET `/api/ofertas/<codigo>/relatos` | A antiga busca nominal e a API de notas por oferta não retornam dados individuais. Respondem 410 (404 para oferta desconhecida). |
| GET `/redacao/listar` | Galeria de exemplos marcados públicos, acionada sob demanda. Depende do Supabase. |
| POST `/redacao/enviar`, `/redacao/monitor/listar`, `/redacao/corrigir`, `/redacao/publicar_seed` | Compatibilidade; pausadas, retornam 503. Não há painel ativo ou envio privado com correção. |
| POST `/eventos/monitoria` | Contagens de visualização/saída do convite por origem. Não comprovam inscrição, atendimento, pessoas únicas ou aprovação. |
| GET `/robots.txt`, `/sitemap.xml`, `/static/<path:filename>` | Rastreamento e arquivos públicos. Sitemap usa `PROVAO_URL_PUBLICA` e exclui consultas pessoais; robots não é controle de acesso. |

O preparo dos dados é offline. [Fontes e reprodução](../pesquisa/README.md) · [Pacote P2 e limites](../pesquisa/PACOTE-P2.md) · [Validação das projeções](../pesquisa/VALIDACAO.md). Não há referências individuais por oferta prontas para publicação no pacote público, nem chance individual de aprovação validada. O candidato apresenta o balanço de 2026 informado pelo Meu Provão: mais de 200 alunos que passaram pela monitoria foram aprovados. A atribuição não implica auditoria independente.

## Controles e estados da revisão

O roteiro de cada família está em `tests/browser_<roteiro>.py`. O inventário de superfície conta links, botões, inputs, selects, textareas e disclosures visíveis. As assertivas dos roteiros conferem comportamento, não só a presença.

| Lote e família (páginas) | Ação, retorno e condição de falha | Evidência |
|---|---|---|
| B05/B16/B17 · navegação comum e Home | Logo, menu, pular para conteúdo, CTA e rodapé. Menu abre por teclado; Escape restaura o foco com JS; o menu nativo continua sem JS. Sair deliberadamente para um canal não simula visita completa. | home, identidade, rodape, comunidade |
| B08 · trajetória, campos e ações (Calculadora/Planejar) | Selecionar trajetória, editar número/origem/meta, limpar ou retomar; o resultado no mesmo POST preserva os dados válidos. Ausência, zero e outra coorte têm saídas distintas. Rascunho local só após ação explícita. Busca sem JS usa o botão dedicado. | planejamento, cenario_manual, cenario_oficina |
| B09/B10 · filtros, paginação, pesquisa e comparação (Cursos/Ficha) | Aplicar e limpar recorte; voltar ao item/página. Adicionar, trocar e remover segunda oferta com POST; foco no comparativo/seleção. Recorte sem vínculo e zero oficial são distinguíveis. Consultar notas, procura ou chamadas abre detalhes, não troca edição em silêncio. | catalogo, ficha_comparar, retorno |
| B11/B17 · calendário, opções e boletim | Mês/dia, ICS, fonte e Minhas opções. Histórico/mês sem dia é explícito. Buscar/adicionar 1–4, remover e trocar período; erro foca nota opcional sem apagar opções; voltar da ficha preserva rascunho por POST. | opcoes_ingresso, calendario, ingresso_agora |
| B12 · série, origem, nota, tabela e CSV | O total incompatível mostra a distribuição sem posição. Ajuste explícito de origem; conteúdo e contagens equivalentes por tabela e gráfico. Volta à edição correta. CSV não contém microdados. | analises, jornada_completa, cartaz |
| B13 · busca, campos, consentimento e recibo | Selecionar oferta antes de preencher; erro de campo identificado, sem recibo falso. Repetir a mesma tentativa após timeout recupera o recibo; sem banco, voltar ao catálogo ou apoio. Sem JS pelo mesmo POST. | formulario_relato; `test_relato_operacao.py` |
| B14 · estudo (Estudar e materiais) | Filtros públicos guardam recorte no retorno; simulado de dois dias; checklist, galeria/PDF opcionais. Redação para treino, revisão e download locais; recursos de edição/persistência do rascunho dependem de JS. | estudar, temas, recursos, oficina_reescrita |
| B15/B16 · Monitorias, Comunidade e fontes | Disclosures de finalidade, canal alternativo de dúvidas, apoio ao familiar e contribuição. Sem pedir login automaticamente e sem criar chamado. | comunidade, sobre |
| B17 · legados, vazios e erros | Alias abre a seção compatível; resultado sem correspondência não vira zero. Erro HTML/JSON separa recuperação do detalhe técnico. | percursos_produto, revisao_final, `test_links_publicos.py` |
