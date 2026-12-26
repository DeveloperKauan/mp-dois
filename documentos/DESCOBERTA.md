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
