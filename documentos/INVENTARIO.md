# Inventário funcional do Meu Provão

Retrato do PR da jornada, após a integração do PR #6 (`a149590`). O mapa abaixo vem de `app.url_map` e dos templates, não de suposições sobre o site publicado. São **34 regras do Flask**, incluindo uma regra genérica para arquivos estáticos. Para simplificar, `HEAD` e `OPTIONS` implícitos não foram repetidos. Páginas HTML e links internos foram conferidos pelo cliente de teste local, sem enviar formulários à produção nem consultar registros pessoais.

## Páginas e ferramentas

| Método e rota | O que existe | Como se chega / dependências |
|---|---|---|
| GET `/` | Busca de vagas por curso, cidade ou instituição; atalhos e chamada para a matéria de 30 acertos. | É a entrada. A busca é um formulário GET que funciona sem JavaScript. Não tem mais busca de notas enviadas por aprovados. |
| GET `/provao-2026` | Calendário da edição de 2026 para ingresso em 2027, respostas para dúvidas frequentes e links para área do estudante, edital e retificação. | Link “Calendário” da navegação, home e guias. Datas vêm da tabela editorial em `edicao.py`; não há atualização automática. |
| GET `/analises` | Compara acertos por edição e série de 2023 a 2025. Mostra quantos ficaram abaixo, empataram ou ficaram acima, mediana/quartis, disciplinas, redação quando há dados, cobertura e fontes. | Menu, home e matéria. Também aceita os links legados `?aba=ofertas` e `?aba=chamadas`; sem aba explícita, `q` ou `oferta` selecionam a respectiva ferramenta. Parâmetros de desempenho: `ano`, `serie`, `acertos`, `materia`, `pontos`. |
| GET `/cursos-e-vagas` | Ofertas da edição de 2026, busca `q`, paginação `pagina` e ordenação `ordem=todas\|primeira`. Compara escolhas de primeira opção e todas as opções por vaga, inclusive uma análise de sensibilidade a poucas vagas. | Menu e links do calendário. A busca da home preserva a URL compatível `/analises?aba=ofertas`. Fonte efetiva: retrato do Alunoon, atribuído à Vunesp; escolha por vaga não é probabilidade individual. |
| GET `/chamadas-anteriores` | Alias 301 para `/cursos-e-vagas?aba=chamadas`. Convocações da prova de 2025 para ingresso em 2026 por chamada, semestre e grupo; busca textual `oferta` e filtros `semestre`, `grupo`, `instituicao`, `codigo`. | Menu, home e fichas. O identificador histórico combina semestre, instituição e código. Contagens são ocorrências, não pessoas únicas, matrículas, nota de corte ou classificação ordinal. |
| GET `/ofertas/2026/<codigo>` | Ficha com curso, campus, turno, vagas, escolhas, fonte, cobertura de notas e histórico quando há vínculo confirmado. A ficha conserva o contexto validado do comparador sem tratá-lo como nota oficial. Código do site deriva da identidade da oferta; não é o código da Vunesp. | Lista de ofertas e sitemap. O catálogo local contém 925 fichas e 110 vínculos cadastrados. Vínculo não confirmado é informado como lacuna; há busca por nome nas chamadas. A ficha não carrega relatos individuais. Código desconhecido retorna 404. |
| GET `/analises/30-acertos-em-2025` | Matéria da 3ª série de 2025: compara 30 acertos, explica os empates e o recorte, mostra gráfico e remete à própria consulta do estudante. | Home, análise de desempenho e sitemap. Os 30 acertos são um exemplo, não um cálculo de ingresso. |
| GET `/analises/30-acertos-em-2025/distribuicao.csv` | Download com as 91 pontuações de 0 a 90 e respectivas contagens da 3ª série de 2025. | Link da matéria. CSV com ponto e vírgula, BOM UTF-8, ETag e cache HTTP. |
| GET `/calculadora` | O modo padrão `oficial` explica a nota de 2026 e remete ao boletim/edital; não calcula uma nota oficial personalizada. `modo=final` simula uma nota comunitária histórica de 0 a 100. `modo=proxima` estima acertos da próxima série para faixas históricas com suporte, mostrando amostra e cobertura. | Menu, home, calendário e guia. Os modos históricos usam agregados locais. `calcular` sem modo explícito ainda escolhe a simulação histórica, para compatibilidade. |
| GET `/guia-do-provao` | Guia “Da prova à matrícula”, com caminhos independentes para estudo, acertos/nota, cursos e chamadas. | Home, menu e links de próximo passo. Não pede cadastro. A navegação de progresso só repassa edição, série e quantidade de acertos quando o recorte é válido. |
| GET `/cartilhas` | Trilha de treino com 12 links de prova/gabarito, orientação para corrigir o simulado, redação e decisão de curso. | Menu, home e links úteis. Não é uma biblioteca de apostilas independentes nem hospeda novas provas. |
| GET `/vestibulares` | Guias de Provão Paulista, Fuvest e Enem, com abas e links para as fontes do Provão. | Menu e cartilhas. O HTML traz o conteúdo; JavaScript alterna as abas. |
| GET `/visualizador_pdf` | Links ao edital e à retificação de 2026 e ao acervo da Vunesp; preserva o PDF local de 2025 (~9,6 MB) sob clique, sem iframe. | Cartilhas. A rota mantém o nome antigo, mas agora é um índice de documentos. |
| GET `/redacoes` | Treino autoral e checklist local sem coleta; galeria de exemplos quando disponível, filtro por vestibular e seleção inicial por `vestibular`/`ano` na URL. Mostra tema, nota total, feedback geral quando disponível e link ao arquivo. | Menu, cartilhas e desempenho. JavaScript consulta `/redacao/listar`; não é uma interface para enviar ou corrigir redações. |
| GET `/links` | Portal oficial, guias e perfil público do projeto. Com `correcao=<codigo>` reconhecido, apresenta o contexto da oferta e orienta a não enviar dados de estudantes. | Menu, rodapé e “Comunicar um erro” da ficha. Não grava um chamado de correção nem abre um formulário independente. |
| GET `/sobre` | História, equipe/créditos, objetivo e fontes do projeto independente. | Menu e rodapé. |
| GET `/blog` | Leituras sobre acertos, escolhas por vaga, Medicina e chamadas. Renderizado no servidor, com links diretos às ferramentas e à matéria. | Menu. Os comentários que eram apenas locais foram removidos; o índice não fingia oferecer uma conversa compartilhada. A matéria de 30 acertos não depende desse blog. |
| GET, POST `/formulario` | Recebe um relato voluntário da nota do boletim com oferta, grupo, modalidade e contexto da aprovação. Aceita ofertas do catálogo atual e histórico, valida campos, consulta os vínculos quando necessário e grava em `dados_formulario`. | GET não grava; POST confirmado volta com redirecionamento 303. Entrada em Links úteis quando o banco estiver configurado; nome de conferência não é publicado. Não é um formulário de redação. |

## APIs e rotas de serviço

| Método e rota | Contrato observado | Uso no checkout |
|---|---|---|
| GET `/get_json_categories` | Lista as categorias do catálogo histórico. | Sem consumidor de navegador no checkout; catálogo carregado de `output_multi_sheet.json`. |
| GET `/get_json_institutions?category=…` | Instituições da categoria histórica; categoria inválida ou ausente retorna 400 com lista vazia. | Compatibilidade, sem consumidor interno observado. |
| GET `/get_json_courses?category=…` | Cursos da categoria histórica; categoria inválida ou ausente retorna 400 com lista vazia. | Compatibilidade, sem consumidor interno observado. |
| GET `/get_all_institutions` | Lista ordenada da união entre sugestões antigas e instituições das ofertas atuais. | Compatibilidade; não é a busca SSR da home. |
| GET `/get_all_courses` | Lista ordenada da união entre sugestões antigas e cursos/turnos/campi das ofertas atuais. | Compatibilidade; não é a busca SSR da home. |
| GET `/get_filter_options` | Anos, semestres e chamadas disponíveis na tabela de relatos, consultados no Supabase. | Sem consumidor interno observado. |
| POST `/search_supabase` | Rota de compatibilidade desativada: retorna 410 com aviso e link de cursos, sem consultar registros de aprovados. | Antiga busca de notas individuais, sem consumidor de navegador no checkout. |
| GET `/api/ofertas/<codigo>/relatos` | Rota de compatibilidade desativada: retorna 410 com aviso e link da ficha; se o código não existir, 404. | Antigo resumo textual de relatos por oferta. A resposta aponta para “Notas e corte” na ficha, que não chama a API. |
| GET `/redacao/listar` | JSON de até 50 redações marcadas como públicas; aceita `vestibular`, `ano` e `destaque=1`. Usa Supabase e respeita a marcação da galeria. | Consumido por `/redacoes`; o contrato público se limita aos campos consumidos pela galeria, sem nome de monitor ou nome de arquivo. |
| POST `/redacao/enviar` | Recebia Drive/PDF. Hoje responde 503 sem coletar dados. | Preservada como URL de compatibilidade; sem interface de envio. |
| POST `/redacao/monitor/listar` | Servia uma fila privada com senha compartilhada. Hoje responde 503. | Nenhum painel disponível no checkout. |
| POST `/redacao/corrigir` | Gravava avaliação, feedback e publicação. Hoje responde 503. | Pausada até revisar acesso e consentimento. |
| POST `/redacao/publicar_seed` | Inserção administrativa de exemplos. Hoje responde 503. | Não insere originais ou registros na galeria. |
| GET `/robots.txt` | Informa regras de rastreamento: páginas públicas acessíveis, APIs fora do rastreamento, referência ao sitemap em produção. | `seo.py`. Não é uma barreira de acesso. |
| GET `/sitemap.xml` | Sitemap XML com 8 páginas principais e as fichas do catálogo quando indexável; não inclui filtros, resultados pessoais ou APIs. | `seo.py`; origem de `PROVAO_URL_PUBLICA`, padrão `https://mp-dois.onrender.com`. Definir `PROVAO_INDEXAVEL=0` em prévias. |
| GET `/static/<path:filename>` | Regra do Flask para CSS, imagens, fonte local e licença, PDF de 2025 e arquivos de pesquisa. | Vários consumidores. URL estática acessível não significa presença no sitemap. |

## Dados e rotinas que não são páginas

- `static/pesquisa/{2023,2024,2025}.json`: distribuições, filtros de cobertura e indicadores agregados de desempenho da Seduc-SP.
- `static/pesquisa/ofertas.json`, `chamadas.csv`, `vinculos.json`: retrato de escolhas, contagens das listas da Vunesp e vínculos conferidos. Um vínculo é mais exigente do que compartilhar nome de curso.
- `static/pesquisa/{nota_comunidade,previsao,transicoes,auditoria}.json`: simulação comunitária, faixas preditivas históricas e evidências de validação. Nem todo arquivo tem tela própria.
- `pesquisa/`: importação offline, validações temporal e por disciplina, comparação de modelos e auditoria. [Fontes e passos de reprodução](../pesquisa/README.md) · [Validação das estimativas](../pesquisa/VALIDACAO.md).
- `output_multi_sheet.json` e `static/suggestions_data.json`: insumos de compatibilidade para categorias e sugestões legadas, distintos dos agregados de pesquisa. O primeiro foi reduzido a chaves de categoria, curso e instituição, removendo as notas do arquivo atual; o histórico Git não foi reescrito.
- Supabase: relatos (`dados_formulario`), galeria/monitoria (`redacoes`) e Storage de redações. As funções de comunidade precisam das variáveis do Supabase; rotas privadas de redações não são habilitadas só com credenciais. As análises, calendário, cursos e chamadas usam dados locais. O checkout não verifica as permissões, dados nem configurações do serviço publicado. [Configuração de execução](../README.md) · [Descoberta/SEO](DESCOBERTA.md).

## Pontos órfãos ou incompletos

1. **Relatos de notas:** o formulário segue ativo via endereço direto ou Links úteis quando o serviço estiver configurado. A home e as fichas não exibem notas individuais; o formulário fica nos canais de apoio quando o banco está configurado. As antigas APIs de busca e de notas por oferta agora retornam 410; seis APIs de opções/sugestões não têm consumidor de navegador no checkout. Antes de manter a coleta ou reintroduzir um caminho para o formulário, confirme o uso e as regras de publicação, sem voltar a expor notas individuais.
2. **Redações:** o guia tem treino, checklist que não grava marcações e galeria quando configurada. As quatro rotas de envio/monitoria foram pausadas com 503 porque o fluxo anterior não garantia arquivos privados e autorização separada para publicar.
3. **Leituras:** substitui o blog de modais por um índice HTML que remete às próprias análises; não mantém comentários locais que pareciam públicos.
4. **Correções:** a ficha leva a um contexto e aos canais gerais do projeto, mas não existe fila ou confirmação de pedido de correção no site.
5. **Resíduos visuais:** `templates/atalhos.html` não tem inclusão nos templates atuais. Os PNGs sociais antigos (`Instagramlogo.png`, `discordlogo.png`, `whatslogo.png`) e `forms.jpg` seguem acessíveis como arquivos estáticos, sem referência atual nas páginas. `logo.png` ainda tem uso no Open Graph; não confundir com um ativo órfão.
6. **Compatibilidade e indexação:** as abas antigas de `/analises` ainda funcionam, e alguns links internos as usam. O sitemap prefere `/cursos-e-vagas` e `/chamadas-anteriores`. Estudos, vestibulares, edital, redação, leituras e apoio foram consolidados no guia, com redirecionamentos 301. As chamadas ficam no painel de cursos. Consultas com filtros ficam fora do índice. A ficha traz trilha de navegação também em dados estruturados.

## Notas antigas e critérios de publicação

A auditoria encontrou 248 linhas no arquivo legado. Dos 112 pares de instituição e curso, 65 tinham só um relato. Nenhum cruzamento de instituição, curso, grupo e modalidade chegou a 10 registros; a edição, o semestre e a escala não estavam identificados com confiança. As listas oficiais auditadas informam convocações, sem nota de corte. Por isso a ficha não exibe “menor nota”, não estima aprovação e não compara acertos brutos com notas do boletim. Se houver base verificada no futuro, publicar só faixas agregadas com edição, oferta, modalidade e escala verificáveis, limites de amostra e revisão de risco de divulgação.

A planilha de notas indicada pelo projeto indica a prova de 2025, para ingresso em 2026: 173 relatos com nota numérica (164 e 9 nas duas abas). Separando as ofertas por instituição, curso, campus, turno e semestre, a maior célula tem seis relatos no primeiro semestre e um no segundo. A ficha lê apenas esse agregado geral; a planilha nominal não integra o repositório. As cartilhas consultadas misturam material de orientação com dados de relatos; nenhum PDF original foi incorporado.

## Revisão da ficha, da calculadora e dos endereços

- O card do curso resume notas aproximadas, escolhas por vaga, chamadas anteriores e a indisponibilidade de uma estimativa de chances. Edição e semestre continuam identificados. Fontes e detalhes ficam em `/sobre#fontes`.
- A simulação histórica destaca a faixa do usuário entre 126 resultados da mesma fórmula. Um gráfico separado mostra as faixas de 173 notas de boletim autodeclaradas. Nenhum valor individual ou faixa por curso é publicado. Ao abrir um curso, leva-se somente a faixa simulada, não as entradas do formulário.
- No modo de 2026, a ferramenta mostra pesos por trajetória e por área, soma os acertos objetivos do Seriado III e confere o piso do edital. Ela não produz a nota oficial nem supõe escala de redação.
- As 15 canônicas gerais foram reduzidas para 8. Seis caminhos migraram para o guia e o caminho de chamadas para a aba de cursos. Redirecionamentos preservam favoritos e parâmetros úteis; as 925 fichas ainda têm links próprios.
