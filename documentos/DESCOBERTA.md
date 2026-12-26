# Como estudantes encontram o Meu Provão

## Perguntas que orientaram a entrega

Leitura qualitativa de conversas públicas, consultadas em 30/11/2026. Essa amostra não permite medir quantos estudantes têm cada dificuldade. Não armazenamos perfis, nomes ou notas pessoais das publicações.

| Pergunta de estudante | Mudança no site |
|---|---|
| Com meus acertos, dá para saber se passei? | A página de acertos compara a prova com a distribuição real. A calculadora separa pesos oficiais de 2026 e cenários históricos anonimizados. |
| Onde encontro boletim, datas ou convocação? | A página da edição reúne cronograma, respostas curtas e links distintos para área do estudante e portal de chamadas. |
| Qual é meu grupo e o que muda se eu não sair na primeira chamada? | O guia usa as definições do edital. Na ficha do curso, a última aparição é mostrada somente para o vínculo verificado, com o ano e o semestre. |
| A concorrência ou a nota de um aprovado é o corte? | A ficha mostra as escolhas, as vagas e o histórico separadamente. A entrega não publica notas individuais, e listas não substituem nota de corte. |

Referências de escuta: [dúvidas sobre estimativas](https://www.reddit.com/r/ProvaoPaulista/comments/1xt6fz7/site_confi%C3%A1vel_pra_estimativa/), [dúvidas sobre acertos e chamadas](https://www.reddit.com/r/enem/comments/1wsv8gi/passar_na_usp_pelo_prov%C3%A3o_paulista_farm%C3%A1cia_ou/), [acesso ao resultado](https://www.reddit.com/r/ProvaoPaulista/comments/1hv7o18). Regras e datas vêm da [Vunesp](https://provaopaulistaseriado.vunesp.com.br/), não das redes.

Aplicamos “valor primeiro, pedido depois” e “promessa do tamanho da prova” do [Revenue-Centric Design](https://github.com/heliocosta-dev/revenue-centric-design): a busca de vagas, as datas e a comparação são abertas, sem cadastro. Usamos as [diretrizes de Linguagem Simples do gov.br](https://www.gov.br/pt-br/guia-de-edicao-de-servicos-do-gov.br/escrevendo-para-o-seu-usuario) para títulos que parecem perguntas reais e botões que dizem o que acontece.

## Indexação e citação por buscadores e IAs

As páginas principais servem HTML e links sem depender de JavaScript. As páginas canônicas são listadas em `/sitemap.xml`; filtros, resultados pessoais e APIs não são entradas do mapa. O `robots.txt` não bloqueia as páginas públicas para o OAI-SearchBot. Não muda a política do GPTBot, que tem finalidade separada. As datas, fontes, métodos e limitações aparecem no conteúdo para qualquer visitante, também quando o site é lido por um buscador. Metadados Open Graph ajudam o compartilhamento; os dados estruturados descrevem o site e a matéria, sem prometer um tipo de resultado.

- Em produção, confirme `PROVAO_URL_PUBLICA` (origem HTTPS do site, sem caminho, sem relação com o cabeçalho Host). O padrão é `https://mp-dois.onrender.com`.
- Em prévias, use `PROVAO_INDEXAVEL=0` e não encaminhe esse ambiente ao Search Console.
- Depois de confirmar o deploy, envie `/sitemap.xml` no Search Console na propriedade verificada. Inspecione a página da edição, a matéria e uma ficha. Acompanhe erros de rastreamento e páginas indexadas. Nenhum envio garante prazo, ranking ou indicação por uma IA.
- Compartilhe o endereço de uma página útil e específica (calendário, artigo ou ficha), onde a comunidade permite, sem repetição, tráfego comprado ou promessa de aprovação.

[Google sobre recursos de IA](https://developers.google.com/search/docs/appearance/ai-features) · [Google sobre sitemaps](https://developers.google.com/search/docs/crawling-indexing/sitemaps/build-sitemap) · [OpenAI sobre crawlers](https://developers.openai.com/api/docs/bots).

## Atualização de 25/12/2026

A capa dá acesso à nota do Provão, à média do Enem, às provas antigas e às formas de ingresso. O guia de vestibulares compara Sisu, ENEM-USP, Unesp-Enem e Enem-Unicamp. O acervo aponta para organizadores das cinco regiões. O boletim da calculadora do Enem fica no navegador.

As quatro páginas por instituição e as doze por curso usam o catálogo existente. Uma opção identifica uma oferta de curso, local e turno. As comparações mantêm a edição, o semestre, a data da coleta e o denominador junto dos números. Ausência de histórico comparável aparece como N/D. A lista de nomes de cursos em `vestibulares.py` é explícita para manter Medicina e Medicina Veterinária separadas.

### Como reproduzir a auditoria local

Com as dependências do projeto instaladas, rode na raiz do repositório.

```sh
python -m unittest discover -s tests
python tests/auditar_sitemap.py
node --test tests/prepara_planner.test.js
```

Com a aplicação local em execução e o Playwright disponível, rode também `python tests/browser_percurso.py http://127.0.0.1:8000`. O roteiro cobre o exemplo da média ponderada, navegação por teclado, toque e leitura com JavaScript desligado. Para conferir os cartões de compartilhamento, use `python ferramentas/gerar_previa.py` em um diretório de saída separado.

O rastreamento começa em `/` e conta os menores caminhos pelos links HTML que apontam a outras URLs canônicas do mapa. Não executa scripts, não envia formulários e não passa por páginas de filtros ou paginação. A aba pública de chamadas tem URL canônica própria. Os resultados abaixo descrevem a estrutura interna e não medem páginas indexadas pelo Google.

| Medida local | Versão 6113efccf8bf | Versão proposta |
|---|---:|---:|
| Páginas no mapa | 940 | 960 |
| Páginas alcançáveis por esses caminhos | 77 | 960 |
| Fichas alcançáveis por esses caminhos | 62 de 925 | 925 de 925 |
| Descrições com mais de 170 caracteres | 522 | 0 |

A auditoria verifica resposta HTTP, canônica, título, descrição, marcação estruturada, imagem de compartilhamento e distância de até dois links a partir da capa. Os 170 caracteres são uma escolha editorial do projeto. O Google pode montar outra descrição para a consulta.

### Como acompanhar o efeito nos cliques

1. Anote a data do deploy. Confirme o domínio canônico, o mapa e uma amostra das novas páginas na inspeção de URL do Search Console. Confira também uma ficha com acentos, uma página de cada instituição e uma busca filtrada.
2. Em Desempenho, selecione Pesquisa na Web, Brasil e um único período de 28 dias completos. Exporte a aba **Páginas** em CSV. Repita com os mesmos filtros nos 28 dias completos seguintes ao lançamento. Guarde os arquivos fora do Git. Compare também com a mesma fase do calendário anterior quando possível, pois boletins, inscrições e chamadas mudam a procura.
3. Rode `python ferramentas/medir_busca.py antes.csv depois.csv`. A ferramenta lê os CSVs em português ou inglês, soma cliques e impressões por grupo e calcula a CTR pelas somas. O relatório omite URLs individuais. Linhas ausentes não equivalem a zero. A tabela exportada pode ser parcial e a soma por página pode diferir do gráfico por propriedade.
4. Acompanhe cliques de quem ainda não conhece o projeto. Na aba **Consultas**, filtre separadamente termos de marca, Provão, curso e cidade, Enem e Sisu e provas antigas. Compare celular e computador. Comece pelas páginas com muitas impressões e poucos cliques para buscas semelhantes em posições próximas. Confira se o título responde à busca e se o primeiro parágrafo entrega o que ele promete.
5. Revise as fontes de cada seleção ao sair um novo edital. Atualize os anos válidos, datas, links, exemplo, testes e cartões. Altere a data de conferência somente quando revisar o conteúdo. O RSS em `/novidades.xml` acompanha as notícias visíveis. O índice de leitura em `/llms.txt` descreve as fontes e os limites das estimativas.

[Relatório de desempenho da Pesquisa Google](https://support.google.com/webmasters/answer/7576553?hl=pt-BR) · [Como o Google cria snippets](https://developers.google.com/search/docs/appearance/snippet?hl=pt-br).

## Alcance e uso a partir de 26/12/2026

O [painel de alcance](https://mp-dois.onrender.com/alcance) separa a chegada pelo Google do uso das ferramentas. Abra **Explorar exemplo** para testar a interface com dados fictícios. Para consultar a instância em uso, copie a chave privada do painel da seção Environment do serviço mp-dois no Render. Não compartilhe a chave, não a coloque em URL e não a grave no repositório.

- A variável `PROVAO_METRICAS=1` ativa a contagem na origem pública. O valor `0` desliga. A prévia com `PROVAO_INDEXAVEL=0` fica desligada. A opção antiga `PROVAO_CONTAGENS_ATIVAS` continua separada. Não some as duas fontes.
- `PROVAO_METRICAS_TOKEN` é uma chave aleatória de pelo menos 32 caracteres, exclusiva da leitura de totais. O painel a envia por HTTPS em um cabeçalho de autorização, sem cookie ou armazenamento local. Sem chave configurada, a API responde 404. O painel também pode ler arquivos locais.
- A aplicação soma por dia de Brasília, versão, categoria de página, origem, faixa de largura e ação. O evento contém quatro categorias fechadas. Não carrega nome, texto digitado, nota, curso, URL completa, endereço IP ou identificador de aluno. O servidor de hospedagem possui registros técnicos próprios. As contagens são aproximadas e podem incluir automação, recargas ou perdas. DNT, GPC e a preferência em [Privacidade](https://mp-dois.onrender.com/sobre#privacidade) interrompem o envio.
- A cada gravação ou consulta, o banco SQLite descarta dias anteriores à janela de 90 dias. Por padrão ele fica em instance, local à instância. No plano gratuito, reinícios e publicações podem apagar o histórico. Cada evento também produz uma linha categórica `mp_uso_v1` nos logs. Antes de um deploy e regularmente dentro do período de retenção do Render, exporte o CSV e guarde-o em local privado. Importe os logs de um período uma só vez. Não some o CSV do banco e os logs do mesmo intervalo. Se houver disco persistente, `PROVAO_METRICAS_DB` aceita um caminho privado fora de static.
- Uma entrada é uma vista sem referência interna. Uma origem ausente pode ser um app, um acesso direto ou uma referência suprimida. Para medir links em perfis e grupos, use na capa um parâmetro como `?utm_source=instagram`. Também são aceitos `linktree`, `whatsapp`, `tiktok` e `youtube`. Não coloque dados de alunos nesses links. A origem vale para a página atual. Não há identificação entre telas.

### Google e sites anteriores

1. No Search Console cadastre **Prefixo do URL** com `https://mp-dois.onrender.com/`. Escolha tag HTML. Salve o conteúdo do atributo `content` em `GOOGLE_SITE_VERIFICATION` no Render, aplique a configuração e verifique. Mantenha o valor configurado. Envie `sitemap.xml` e inspecione a capa e o guia em `/provao-paulista`.
2. Compare janelas de igual duração, no mesmo país, dispositivo e tipo de busca. Exporte Consultas e Páginas separadamente. Examine “meu provao” e “provão paulista” antes dos outros termos. Verifique a página que apareceu. Uma busca com muitas impressões e poucos cliques pode justificar um teste de título, considerando a posição. Se a página nem aparece, investigue primeiro a indexação e a escolha da URL canônica.
3. Compare cliques e posição da busca com as entradas do site. Totais dessas fontes diferem por cobertura e definição. Confira o passo seguinte por tamanho de tela. Na calculadora, observe inícios e resultados. Na busca por cursos, monitore buscas vazias. Um clique no grupo não confirma participação. Registre a data de cada ajuste e observe outro período comparável.
4. Atualize o link de site do LinkedIn e o atalho de site do Linktree para o endereço atual. Os serviços antigos precisam servir 301 no próprio domínio, com destinos equivalentes e sem propagar dados. O repositório DeveloperKauan/meuprovao contém a regra para provao.onrender.com e meuprovao.onrender.com. Verifique cada host por HTTP após publicar. No desenvolvimento, migre também /links_uteis para /monitoria#contatos, /contato para /monitoria#or-projeto, /blog para /novidades, /redacoes para /estudar/redacao, /vestibulares para /guia-vestibulares e /sobre para /sobre. Preserve as APIs e requisições de escrita.

### Google Analytics 4 opcional

Em um fluxo Web do Meu Provão, copie o ID de medição que começa por `G-`. No Render do mp-dois, salve em `GOOGLE_ANALYTICS_ID` e publique. Remover a variável desativa essa integração. O domínio público e o controle `PROVAO_METRICAS` valem também para o Google. Na propriedade do GA4, deixe a medição otimizada desativada para evitar eventos automáticos adicionais.

Após o aceite de cookies, o site envia uma visualização manual por carregamento e ações como `mp_iniciou`, `mp_resultado`, `mp_busca_vazia` e `mp_clicou_grupo`. Os parâmetros `secao`, `canal` e `faixa_tela` podem ser cadastrados como dimensões personalizadas de evento. Valide no relatório em tempo real. O painel próprio inclui também as contagens permitidas de quem recusou o Google, por isso as fontes podem divergir. A preferência do Google fica em Sobre → Privacidade.

Para o Search Console, `GOOGLE_SITE_VERIFICATION` recebe o atributo content da tag. Alternativamente, `GOOGLE_SITE_VERIFICATION_FILE` recebe o nome completo do arquivo padrão fornecido pelo Google. A rota exata da raiz devolve a linha de verificação e fica fora do sitemap. Mantenha os métodos já verificados.
