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
