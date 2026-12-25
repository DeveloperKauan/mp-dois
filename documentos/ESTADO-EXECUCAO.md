# Meu Provão · Estado da execução

> **Registro histórico.** As telas e os roteiros de navegador citados aqui são de antes do redesenho de 25/12/2026.
> O site de hoje está no [inventário](INVENTARIO.md) e no [sistema visual](SISTEMA-VISUAL.md).

## Complemento de 12/12/2026: escolhas no ENEM-USP 2027

Base: `12e4ff296e3c5d1b4ae8cc19bb98697b2712b134`.
O cartão distingue inscrição (8/1) de pagamento (R$ 50 até 11/1, salvo
isenção) e explica quando manter os cursos e a ordem do vestibular Fuvest
2027, com as duas exceções da [Resolução CoG 9083, arts. 6º e 7º](https://leginf.usp.br/resolucoes/resolucao-cog-no-9083-de-01-de-dezembro-de-2026/).
Mantidos o horário de retirada do aviso e o destino indicado pelo
[Jornal da USP](https://jornal.usp.br/universidade/usp-abre-inscricoes-para-processo-seletivo-que-usa-a-nota-do-enem/).
A Fuvest retornou 503 na verificação local; a inscrição não foi testada.
A busca de cursos volta a ficar antes dos avisos, com a calculadora ainda
como primeira ação. O teste de navegador reproduziu a busca fora da primeira
tela na base; a ordem nova corrige isso sem esconder avisos e sem adicionar CSS ou JS.
Teste: ordem das ações, cartão único, prazos, exceções, link e retirada automática em
`tests/test_avisos_home.py`. Reversão: reverter apenas o lote.

## Complemento de 11/12/2026: recurso de taxa do Unesp-Enem na home

Base: `83b7b88b7156946bc7e7cdb703bd1fa02469debe`.
Em [VNSP2604](https://www.vunesp.com.br/VNSP2604), os dois resultados
aparecem datados de 11/12 em Editais e Documentos; o atalho Recursos leva
à Área do Candidato. O [comunicado Unesp/Vunesp](https://vestibular.unesp.br/sharer.php?post=270)
informa a publicação às 10h. O [Manual, p. 3](https://documento.vunesp.com.br/documento/stream/ODA1MjIwMA%3d%3d#page=3)
e as regras dos benefícios indicam 11 e 12/12 para o recurso de pedidos negados,
sem horário final publicado. A linha só aparece nessa janela editorial,
e sai em 13/12 à meia-noite em Brasília; o cartão de inscrição permanece.
Sem login, dados nominais, mudanças de calendário ou coleta.
Reversão: reverter só este lote; a linha também expira sem deploy.

## Complemento de 10/12/2026: curso gratuito de programação na home

Base: `4c2c5107c8cc923b166c6a2c167c09952e6eff97`.
Aviso da turma de férias Meninas Programadoras (ICMC-USP), após o último
fechamento dos portões da aplicação extra. O [Apolo, edição 26001](https://uspdigital.usp.br/apolo/apoObterCurso?cod_curso=550400627&cod_edicao=26001&numseqofeedi=1)
confirma o prazo de 18/12 às 23h59 em Brasília; o fim do aviso é
19/12 à meia-noite. Link direto para o formulário oficial. Sem mudança
de layout, coleta ou calendário. Se necessário, reverter apenas este lote.

## Complemento de 08/12/2026: avisos oficiais na home

Base: `98086037a4d6d7cf4aeebd7a18086643231fb448`.
A home mostra avisos depois das ações da calculadora. Neste lote: gabaritos
da 3ª série (principal e extra de novembro), ENEM-USP e Unesp-Enem. As
inscrições pelo Enem não fazem parte do Provão. Cada aviso tem fonte e
vigência editorial em `avisos_home.py`, no fuso de Brasília. Um aviso vencido
sai da home sem JavaScript nem novo deploy. A remoção editorial do gabarito
não é prazo de recurso. Sem alterar coleta, dados ou outras páginas.
Testes: suíte local (188), com reconciliação documental e horários-limite.
Para o próximo aviso, confirmar fonte, edição e prazo; reverter só este
lote se necessário.

## Complemento de 03/12/2026: gabarito e folha de respostas

Base: `ed0432d6f93428c7c36abe69b81d6d4d02a70db6` (PR #55).
No calendário, o cartão da prova regular diferencia o gabarito da imagem
da folha individual, prevista junto do resultado no item 15.12 do edital.
O recurso contra questão continua a contar da divulgação do gabarito.
Sem mudar datas, coleta ou fontes. Reversão: reverter apenas este lote.
Teste: `browser_calendario`, por teclado com e sem JavaScript.

## Complemento de 03/12/2026: lista de espera no calendário

Base: `f9a85e9110f9f8191890b23135461fb1799aaac2` (PR #54).
O cartão de 10–14/02/2027 explica que a lista de espera exige uma opção
já registrada na seleção e diferencia não aceitar a oferta de efetivar
a matrícula. As três chamadas e a Nota Final de 2027/1 dão acesso ao
cartão. A regra do [Edital Seduc 10/2026, itens 14.4–14.7](https://stcdndev.blob.core.windows.net/lib/SEED2602/Edital-n-10---Provo-Paulista-2026-d8543432b23b459c88a1a77a19a6b83d.pdf#page=23)
é do Provão; o caso de processos simultâneos da USP permanece separado.
Sem novas datas, envio, coleta ou alteração de dados. Reversão: reverter
apenas este lote. Testes: `test_calendario` e `browser_calendario`.

## Complemento de 03/12/2026: grupo da ficha no acompanhamento

Base: `e0b175513c3f2e765c2c980e54ede5ff02fb93ef` (PR #53).
As duas entradas de Acompanhar na ficha levam o grupo escolhido para
o ingresso 2027/1, sem pedir nota. Da tela Acompanhar, abrir a ficha ou seu
histórico volta com esse grupo, sem copiar modalidade de nota para a
reserva de vagas nem sobrescrever uma escolha feita na própria ficha.
A opção de limpar o grupo continua funcionando. Sem mudança de dados,
prazos ou coleta. Reversão: reverter apenas este lote. Testes:
`test_ingresso_agora` e `browser_ingresso_agora`.

## Complemento de 03/12/2026: chamadas históricas sem perder a oferta

Base: `39c60402ce1a81a37aa2425aa7967578c28bb3db` (PR #52).
Ao abrir as listas históricas na ficha, o site começa no grupo selecionado
e oferece volta ao histórico da mesma ficha. O grupo das chamadas pode ser
mudado sem substituir o filtro de vagas da oferta atual. A ligação exige
instituição, código e semestre conferidos; as listas 4–6 da Fuvest ainda
não distinguem grupo. Sem mudar listas, vagas ou métricas de aprovação.
Sem acertos na URL; o cenário privado só viaja por POST. Vale também sem
JavaScript. As listas abertas diretamente ainda voltam ao catálogo.
Reversão: reverter apenas este lote. Testes: `test_chamadas_ficha` e
`browser_chamadas_ficha` (Bauru, grupo B; cenário com dados sintéticos).

## Complemento de 03/12/2026: referência histórica e escala das provas

Base: `8afc160af488fe01ddda13dfc9fdab39932d0ee4` (PR #51).
A régua de progressão histórica foi treinada com os totais das provas da
Seduc de 2023 e 2024 (90 itens nas etapas I e II). Acertos do Seriado II
de 2025 não entram nessa referência quando a base da edição conta 88
itens. Simulado de 90 questões não alimenta a faixa de progressão.
Mantemos a distribuição da mesma edição quando a entrada é compatível e
a expectativa informada pelo aluno continua independente. Sem alterar
microdados, agregados, fórmula comunitária ou coleta. Reversão: reverter
apenas este lote. Evidência: `test_jornada_acertos` e `test_planejamento`.

## Complemento de 03/12/2026: anos das provas na calculadora

Base: `8808c74a361379d3c196f7033a02ce4074b517b0` (PR #50).
O seletor mostra os anos de I, II e III, além do ano de conclusão.
O [Edital 10/2026, itens 1.6.1 e 1.6.2](https://stcdndev.blob.core.windows.net/lib/SEED2602/Edital-n-10---Provo-Paulista-2026-d8543432b23b459c88a1a77a19a6b83d.pdf#page=2)
prevê que parte dos alunos do ensino médio de quatro anos faça III em 2026
ou 2027, um ano após a sequência padrão da respectiva turma de I e II.
Se os anos não coincidirem, “Outros anos ou não sei” mantém treino e busca
sem aplicar uma edição ou fórmula incorreta. Não houve mudança de cálculo,
dados, coleta ou rotas. Reversão: reverter apenas este lote.

## Complemento de 03/12/2026: aplicação extra, recursos e comprovante

Base: `a6f18d106f02134b10303153b9e8607972ba51e4` (PR #49).
O cartão de 9–10/12 separa problema de aplicação (descumprimento do
edital com comprovação; até um dia útil da data da prova) de recurso
contra questões, que segue a divulgação própria. Fonte: Edital 10/2026,
itens 15.1, 15.4 e 17.1.1. As 24 horas do gabarito regular não mudaram.
O detalhe do cartão explica como pedir comprovante para o trabalho
(Resolução Seduc 58/2026, art. 37 III). A carta da Seduc retornou 403
no teste direto; o segundo link oficial agora vai ao Anexo IV da Resolução,
que traz as datas e turnos da extra. Continua possível salvar os dias
na agenda. Sem mudança de datas ou dados. Próximo passo: revisar produção,
links oficiais e jornadas antes de segunda. Reversão: reverter este lote.

## Complemento de 03/12/2026: acesso ao recurso e documentos escolares

Base: `5d0ef381f52377b68940ef7d20dc8782efb94dbe` (PR #48).
Calendário: acesso oficial visível no cartão de recurso, RA com dígito
para redes de SP indicadas pela Vunesp, CPF para demais inscritos e
alternativa com a secretaria escolar. A consulta de RA redirecionou
para Erro 404 em ambas as formas públicas verificadas; a orientação
não depende do atalho e não recolhe credenciais. Para recorrer, o campo
é Área do Estudante → Recurso; a janela não mudou.
[Login 2026](https://provaopaulistaseriado.vunesp.com.br/aluno) ·
[Seduc: consulta do RA](https://atendimento.educacao.sp.gov.br/knowledgebase/article/SED-06609/pt-br).

Nota Final: orientação de histórico e certificado antes da nota. Regra
excepcional de declaração provisória somente no guia da USP 2027/1,
sem estendê-la às Fatecs. [Seduc: emissão dos documentos](https://atendimento.educacao.sp.gov.br/knowledgebase/article/SED-13870/pt-br) ·
[Resolução CoG 9084, art. 30](https://www.fuvest.br/wp-content/uploads/provao2027-resolucao.pdf#page=10).
Sem alteração da agenda geral, dos dados ou da coleta. Reversão: reverter
apenas este lote. Próximo passo: confirmar a versão servida e revisar as
próximas datas oficiais, sem antecipar a publicação do gabarito.

## Complemento de 03/12/2026: matrícula Fatecs pelo Provão

Base: `38771d75a6327769b890a61cd00cc944f0358e57` (PR #47).
A Nota Final e a ficha de cada chamada dão acesso às orientações de
matrícula por instituição, preservando o endereço da USP. A Fatec tem
três chamadas na Vunesp a partir das 14h de Brasília; a matrícula
ocorre em dias separados, no SIGA. Não foi inventado horário de
matrícula. Vagas remanescentes vão ao Vestibular Fatec em 12/02.
A unidade disponibiliza computador e internet para convocados.
Fonte: [Portaria CEETEPS nº 5477, arts. 7, 10 e 11](https://do-api-publication-pdf.doe.sp.gov.br/v1/publications/f8da1348-612c-4a66-be2c-08df2483973a#page=2),
SHA-256 `dd61041d08d99afa27110273d819c53547dddedae03e34ac7ebd848b9b4d4572`.
O SIGA consta também nas orientações oficiais do CPS e devolveu 403
na verificação externa; o guia orienta procurar a unidade se não abrir.
Agenda geral, dados e coleta inalterados. Reversão: reverter apenas
o merge deste complemento. Próximo passo: conferir os canais das
demais instituições sem publicar cronogramas de outros processos.

## Complemento de 03/12/2026: matrícula USP no Provão de 2026

Base: `f56e116ae0dfccc6a6eb9a36e668bec2388531cf` (PR #46).
A Nota Final aponta, antes da nota, para as duas etapas obrigatórias
no JúpiterWeb, apenas no ingresso USP 2027/1. O Calendário separa três
chamadas regulares, a lista de espera e seus diferentes prazos de
efetivação. A FAQ mantém o endereço anterior e cita a norma específica.
Fonte: [Resolução CoG nº 9084, arts. 5, 14–15, 22–23, 35, 46–48 e Anexo II](https://www.fuvest.br/wp-content/uploads/provao2027-resolucao.pdf#page=20),
PDF SHA-256 `978ff4a712e00cc9f312e760d4f866eb530916bf1dfc306e355c1946659784bb`.
Os dois endereços oficiais do JúpiterWeb retornaram HTTP 200 em 03/12.
Lote `p2-2026-12-01-548528f19d8b7d3e`, agenda geral e coleta inalterados.
Validação: horários com fuso de Brasília, visibilidade por período,
retorno e acesso por teclado no fluxo Nota Final → Calendário. Reversão:
reverter o merge deste complemento. Próximo passo: conferir novas
publicações oficiais, separando vagas, chamadas e matrícula por período.

## Complemento de 03/12/2026: gabarito da prova regular e aplicação extra

Base: `9f7d8334a9f02d6cf6748eda300cd61c388071a6` (PR #45).
Dados: `p2-2026-12-01-548528f19d8b7d3e`, sem alteração. O Início,
Provas e Calendário distinguem o gabarito da aplicação regular da
reposição de 9 e 10/12. As instruções indicam conferir ano, série, dia
e versão do caderno. Não transferem a previsão de 07/12 ou o prazo de
recurso da prova regular para a extra, nem declaram publicação.
Fonte: [Edital nº 10/2026, Anexos I e III](https://stcdndev.blob.core.windows.net/lib/SEED2602/Edital-n-10---Provo-Paulista-2026-d8543432b23b459c88a1a77a19a6b83d.pdf#page=27).

Validação: Provas → evento da aplicação escolhida por teclado, com
e sem JavaScript. Reversão: reverter o merge deste complemento.
Próximo passo: aguardar publicação identificada na Vunesp, sem usar
o acervo de 2025 como prova de divulgação em 2026.

## Complemento de 03/12/2026: próximos passos de recurso

Base: `0843960b3c4aad0bb01821c213fdc38b4585f57b` (PR #44).
Dados: `p2-2026-12-01-548528f19d8b7d3e`, sem alteração. A ficha de
14/12 leva ao portal público da Vunesp para consultar as decisões; a
ficha de 7–8/01 leva à Área do Estudante para contestar o desempenho do
Seriado III. A ajuda sobre recurso de gabarito informa o que acontece
quando uma questão é anulada. Nenhuma data ou publicação foi inferida.
Fonte: [Edital nº 10/2026, itens 15.2.3 a 15.5](https://stcdndev.blob.core.windows.net/lib/SEED2602/Edital-n-10---Provo-Paulista-2026-d8543432b23b459c88a1a77a19a6b83d.pdf#page=24).

Passaram 175 testes e o calendário a 320, 390 e 1.280 px, com e sem
JavaScript, com checagem de âncora, foco, datas e destinos distintos.
Reversão: reverter só este commit. Próximo passo: no dia do gabarito,
confirmar ano, série, aplicação, caderno e horário na fonte oficial;
o cabeçalho de 2026 também lista materiais históricos de 2025.

## Complemento de 03/12/2026: busca por teclado na calculadora

Base: `d5bdcb7c3843a79b58846ed3edd8e03a5ccde3e8` (PR #43).
Destino: `main` e produção atual, com autorização até sexta-feira (04/12,
Brasília). Nenhuma mudança no site antigo ou na coleta de notas. Dados:
`p2-2026-12-01-548528f19d8b7d3e`, sem alteração.

Em `templates/planejar.html` e `static/planejamento.js`, o campo de curso
e os acertos têm envios nativos separados. Enter nos acertos calcula;
Enter no campo de curso e o botão de busca abrem o catálogo por POST,
sem acertos na URL. Sem JavaScript a busca usa o cenário já calculado,
e a tela orienta a atualizar antes de buscar. Com o script, a busca
também leva as edições pendentes nos campos de acertos, com validação.
A ficha e o retorno preservam as etapas, meta de treino e oferta.

Prova: `tests/browser_cenario_oficina.py` percorre 55/56, meta de 62,
oficina, Enter na busca de Medicina/Bauru e retorno à mesma ficha após
editar a meta para 64. Os testes de ingresso e planejamento também
exercitam navegação, busca por botão e Enter para atualizar acertos.
Reversão: reverter só o commit deste complemento. Próximo passo:
revisar os destinos oficiais das duas etapas seguintes de recurso no
calendário, sem antecipar publicação de gabarito ou decisão.

## Complemento de 02/12/2026: lote b17.1 · prazo de recurso

Base: `26d717e5b13d386434561608faf70b8ac303d8b0` (PR #42).
O resumo do Início e do Calendário mantém o acesso à Vunesp no dia 08/12
se não houver hora confirmada, sem prometer um horário de encerramento.
Com a hora oficial, destaca a janela de 24 horas a partir da publicação
e deixa de destacá-la no instante do vencimento em Brasília. A ficha do
evento continua no calendário. Fonte: [Edital nº 10/2026, §15.2 e Anexo I](https://stcdndev.blob.core.windows.net/lib/SEED2602/Edital-n-10---Provo-Paulista-2026-d8543432b23b459c88a1a77a19a6b83d.pdf#page=23).

Validação local por horário sintético: antes da abertura, durante, no
instante do vencimento e em 08/12 sem confirmação, inclusive relógio
em UTC. Chromium: navegação da Home ao calendário, 320/390/1280 px,
com e sem JavaScript; evento e endereço oficial preservados. O pacote
`p2-2026-12-01-548528f19d8b7d3e` continua intacto. Retorno seguro:
reverter apenas este commit e manter a origem dos dados. Próximo passo:
confirmar a publicação efetiva do gabarito na Vunesp, sem inferir hora
pelo edital e sem alterar a coleta de notas.

## Complemento de 02/12/2026: lote b11.1 (candidato, sem publicação)

Base: `5a2e10af02e0482a63c94e769aabc77a0b1da965`. Destino: branch
`faq-usp-2027`, sem integração ou deploy autorizados. Lote de dados
inalterado: `p2-2026-12-01-548528f19d8b7d3e`.

A Nota Final de 2027/1 leva à pergunta sobre pré-matrícula em mais de
uma seleção da USP, no calendário. A resposta separa a perda da vaga
anterior no envio de nova pré-matrícula de curso e período diferentes
da prioridade em chamadas coincidentes para o mesmo curso e período.
Fonte: [Resolução CoG 9008/2026, arts. 18 a 20](https://leginf.usp.br/resolucoes/resolucao-cog-no-9008-de-30-de-julho-de-2026/).
Não altera datas, dados ou regras gerais do Provão.

Validação local: Nota Final → pergunta focada no calendário → abertura
por teclado, em Chromium a 320, 390 e 1280 px, com e sem JavaScript.
O atalho não aparece em 2027/2 nem em 2026. Passaram 174 testes
(incluindo os dois PDFs oficiais), os roteiros de calendário e opções
e os 941 endereços canônicos (zero falhas). Não foi feita pré-matrícula
real nem alterada a produção. Reversão: desfazer o commit do candidato
sem alterar o pacote de dados. Pendência externa: conferir as instruções
específicas de matrícula da USP pelo Provão para 2027/1 quando publicadas.
Próximo: revisar o PR antes de integrar; o teste hospedado da coleta
continua adiado.

## Complemento de 02/12/2026: lote b04.3

O código deste lote prepara `p2-2026-12-01-548528f19d8b7d3e`, com
**925 de 925 ofertas** e **10.675 de 10.675 vagas iniciais por grupo**.
A única inclusão é Física Médica/USP IF/FM em São Paulo, `66001/4`;
as 924 alocações e todos os demais arquivos de dados permanecem iguais.
Detalhes, fontes e reprodução: [VAGAS-GRUPO](../pesquisa/VAGAS-GRUPO.md#revisão-b043-física-médica-usp-iffm).

Base de reversão: `bc6b292d5ea02fc4feade7d555af8d03380aa539` (b04.2).
Validação local: 173 testes, reconciliação do PDF e busca/ficha em cinco
configurações de navegador. Validar o hash do catálogo e os grupos da
ficha pública após a publicação; o registro abaixo descreve o lote anterior.

## Retomada de 02/12/2026

- **Base da manhã:** `965d112` ([PR #29](https://github.com/DeveloperKauan/mp-dois/pull/29)).
- **Última mudança de produto verificada:** `a7f8d7bacbef3404cfbdee7f9118352695ddefb8` ([PR #39](https://github.com/DeveloperKauan/mp-dois/pull/39)). Destino: [produção](https://mp-dois.onrender.com/); conferida por conteúdo servido, não por metadados privados do Render.
- **Dados:** `p2-2026-12-01-3aedc2f71435e61d`. Catálogo SHA256 `63f29b61825c4557c5823b3a6fa2adeedd16a0f86636d99128605f27eb13b5fd`. São 924 de 925 ofertas com vagas por grupo vinculadas; não inferir as quatro vagas da oferta de Física Médica/USP sem confirmar o vínculo.
- **Coleta:** real e homologação hospedada continuam pausadas a pedido de Kauan. O teste local usa um banco temporário com valores sintéticos, não acessa boletins nem comprova gravação hospedada.
- **Release:** a aprovação temporária para integrar e publicar lotes testados termina em 02/12 às 10h de Brasília. Depois disso, por padrão, inspeção e candidato sem publicação até nova autorização. Não altera os limites para dados de alunos, custo, Drive e contato externo.
- **Próximo passo:** conferir a publicação efetiva do gabarito da edição 2026. O edital prevê 07/12 a partir das 20h de Brasília; só anotar hora de publicação e prazo de recurso com evidência oficial. A janela é de 24 horas após a publicação efetiva, não após a previsão.

| Lote | Estado e evidência |
|---|---|
| B04, [#30](https://github.com/DeveloperKauan/mp-dois/pull/30) | Publicado: +20 ofertas e +264 vagas vinculadas por grupo para ingresso 2027/1. |
| B09, [#31](https://github.com/DeveloperKauan/mp-dois/pull/31) | Publicado: InovaSaúde e Inova Saúde encontram as duas ofertas de saúde de Barueri. |
| B07, [#32](https://github.com/DeveloperKauan/mp-dois/pull/32) e [#36](https://github.com/DeveloperKauan/mp-dois/pull/36) | Publicado: treino de 2025 separado da previsão de 2026; 12 cadernos/gabaritos de 2025 responderam como PDF sem login; atalhos do Anexo VII conferidos para cada série. |
| B16, [#33](https://github.com/DeveloperKauan/mp-dois/pull/33) | Publicado: destinos de ajuda por WhatsApp e Discord; formulário individual permanece indisponível sem login. |
| B18, [#34](https://github.com/DeveloperKauan/mp-dois/pull/34) | Teste e documentação: Estudar não baixa PDFs na abertura. Metodologia em [DESEMPENHO](../tests/DESEMPENHO.md). Não muda o site. |
| B17, [#35](https://github.com/DeveloperKauan/mp-dois/pull/35) | Publicado: títulos de Estudar distinguem edição e finalidade; sete páginas canônicas mantidas, filtros fora do índice. |
| Calendário e início, [#37](https://github.com/DeveloperKauan/mp-dois/pull/37) | Publicado: ação de recurso vai à Área do Estudante, testada até a tela pública de RA/CPF. Consulta de gabarito segue na fonte pública. |
| Simulado, [#39](https://github.com/DeveloperKauan/mp-dois/pull/39) | Publicado: avisos dos recursos de 2025 apenas nos dois gabaritos afetados. Sem notas inferidas, alterações nos agregados ou republicação de PDFs nominais. |

**Conferência de 02/12:** 173 testes, incluindo as duas retificações oficiais fora do Git. Em produção, oito páginas responderam 200, incluindo Planejar, Ingresso, a busca e a ficha de Medicina/Bauru, a prova da 2ª série e o calendário; a pausa da coleta e o texto de mais de 200 aprovados permanecem visíveis. O manifesto público coincide com o Git, e os 16 arquivos públicos do lote coincidem com seus SHA256. Não houve POST em produção. Os cinco percursos em 360 px, rede lenta e com/sem JavaScript passaram em laboratório (10 combinações, `python tests/cinco_percursos_rede.py`).

### Pendências e reversão

- **Dados:** a oferta de Física Médica/USP fica sem contagem por grupo até confirmar o vínculo com o campus. O conteúdo de 2025 distingue itens contestados da publicação do gabarito curto; a relação com os denominadores da Seduc não altera o cálculo.
- **Coleta:** sem criação de conta ou aprovação pendente agora. Só retomar a homologação hospedada e decidir a ativação real se Kauan pedir.
- **Reversão do último lote:** o diff em relação ao primeiro pai, entre `66b4cf5` e `a7f8d7b` altera só o aviso do simulado, seu teste e a documentação. Para desfazer, reverter apenas o PR #39 em branch e retestar; a versão dos dados não muda. O ensaio local reproduziu a árvore de `66b4cf5`, com o pacote carregando e a página de provas respondendo 200. Não houve reversão em produção.


## Registro original de 01/12/2026 (histórico, não representa o release acima)

- **Início:** 01/12/2026, horário de Brasília. Plano de Kauan aprovado para implementação em branch.
- **Base fixada:** `DeveloperKauan/mp-dois`, `main` em `b1719787e278dfd1d9c610d67b8a4955d9538d15` (#28, só testes). `Meu-Provao` não é o serviço atual: HEAD `6bef28e23eacbe22895b06986c43cffc8e3bc552`, só README. #27 é a última alteração de produto nessa base.
- **Branch/estado atual:** `execucao-plano-mestre`; o SHA corrente deste registro é o commit que o contém (`git rev-parse HEAD`). Travar o hash candidato na entrega para revisão.
- **Dados:** base/produção observada `p2-2026-12-01-bd0d9321a143d135`; branch local candidata `p2-2026-12-01-e112ac0ee7a4b635` (manifesto v1, 16 hashes, alocações do edital). Nenhum lote novo ativado em produção.
- **Destino:** teste local/candidato. Produção `mp-dois.onrender.com` apenas leitura; não confundir equivalência de respostas com SHA atestado pelo Render.
- **Aprovação em vigor:** mudanças reversíveis em branch; frontend com Astra e aviso antes do protótipo/complexidade. Não inclui deploy, merge em `main`, escrita de dados reais, migração em produção, contato externo ou mudanças em Drive/permissões.
- **Próxima ação:** aguardar autorização para abrir a prévia sem indexação, sem alterar a produção; validar serviço da coleta separadamente antes de ativá-la.


## Acompanhamento

| ID | Estado | Dependência, arquivos/evidência e próxima ação |
|---|---|---|
| B01 | validado | 40 regras Flask, 87 unittest e 16 roteiros Chromium passaram. Seis GETs (Home, Planejar, oferta de Bauru, Estudar, marca.css, manifesto) idênticos em servidor local e produção. SHA do processo Render não disponível. |
| B02 | validado | Dois formatos v1; lote inválido não substitui o anterior. Seleção e rollback ensaiados no CLI local, ficha com fixture e 6 regressões. Núcleo permanece ligado ao build; sem ensaio de cluster/Render. Ver `pesquisa/CONTRATO-LOTES.md`. |
| B03 | validado com lacuna | Conciliação reproduzível; nenhuma nota específica publicável nesta versão. A confirmação de vínculo, modalidade e escopo de uso permanece independente do site. |
| B04 | validado em laboratório | Lote e112ac0ee7a4b635: 904/925 ofertas com alocação verificada, 21 sem confirmação. Uma vaga zero é exibida como zero; sem fonte, fica N/A. Ver pesquisa/VAGAS-GRUPO.md. |
| B05 | validado em laboratório | Protótipo Astra integrado (25cff38): três destinos e home móvel com Calculadora. Não encerra a revisão das sete áreas. |
| B06 | validado em laboratório | Um motor exato de referência comunitária para calculadora/planejador. Quadros informativos, piso 22 e pesos vêm do P2; 69,958… fica abaixo de 70 antes da exibição. Trajetória manual não aplica regra ou nota oficial; confirmar as integrações com catálogo e ficha. |
| B07 | validado em laboratório | Cadastro local, teste e relato em `documentos/B07-RECURSOS-EDITORIAIS.md`. Formulário de dúvidas 401; alternativa confirmada. Integração e nova verificação de acesso em B14–16. |
| B08 | validado em laboratório | Fatia Astra integrada: Home → I 55 / II 56 → meta 62 para III → redação → Medicina Bauru → meta 64 na mesma ficha. JS opcional, storage bloqueado e lote anterior exercitados. Sem nota oficial inferida, sem texto da redação em POST. Trajetória manual passou a 360 px com e sem JS. Retomada só por ação explícita; GET legado da calculadora não lê acertos. Limitação conhecida: com JS desligado, usar o botão Buscar cursos; Enter no campo da busca ainda aciona Atualizar cenário. |
| B09 | validado em laboratório | Astra, commit reunido dbd25b8. Recorte de grupo/reserva, 10 ofertas por página, zero e não confirmado separados; catálogo inicial 25.737 B HTML no teste do lote. Volta à linha/cenário atravessa B10. |
| B10 | validado em laboratório | Astra, e264df1: vagas do grupo primeiro, Bauru × Ribeirão, comparação e retorno ao contexto privado. Nove roteiros Chromium da revisão isolada passaram. Sem nota específica real liberada. |
| B11 | validado em laboratório | Astra, cc4ee0f: datas de ingresso e até quatro opções do período, busca com Enter e volta à ficha sem perder rascunho, inclusive sem JS. Cinco larguras passaram na revisão isolada. |
| B12 | validado em laboratório | Astra, fa537c2: painel e artigo com tabelas equivalentes aos gráficos, 89/90 explicitados, precaução de escala e volta ao cenário/oferta em POST. 155 testes e cinco larguras na revisão isolada. |
| B13 | validado em laboratório; staging pendente | Testes locais com e sem JS confirmaram foco no erro (11c95cc), timeout, recibo repetível sem duplicar e pausa segura sem banco. O candidato não ativa a coleta sem serviço verificado. |
| B14 | validado em laboratório | Temas por série/disciplina/edição e checklists com o cadastro B07 integrados (9260683), com ausência explícita. Testados sem abrir Docs automaticamente; simulado e oficina mantidos. |
| B15 | validado em laboratório | Estrutura de Monitorias, Comunidade e banca integrada (f98a047). Form de dúvidas 401 não anunciado; fallback a WhatsApp/Discord/Sobre. Sem evidência de atendimento ao vivo. |
| B16 | validado em laboratório | Home aponta para Calculadora e boletim na primeira dobra, busca, Estudar, Monitorias, Comunidade e Envie sua nota. Inclui o balanço de 2026 informado pela equipe, conforme autorização mais recente (a330cf8). |
| B17 | validado em laboratório | Calendário aponta para as opções já escolhidas; Sobre usa cobertura dinâmica e fontes em 4969ec5. API legada não repassa falha privada. Grade, ICS e aliases preservados; retestado no candidato final. |
| B18 | validado em laboratório | Orçamentos das entradas medidos em cinco visitas por caso. As contagens opcionais são desligadas por padrão. Sem observação em tráfego real. |
| B19 | validado em laboratório | 168/168 unittest com duas retificações e dependências íntegras. Achado 1: a resposta parcial aplicava piso de 2026 a coorte futura; 5738198 e teste. Achado 2: promoção seguinte perdia o último lote legível; 36f5334 retestou A→B inválido→C→A, inclusive a ficha. Sem banco real. |
| B20 | validado em laboratório | 220 combinações (22 superfícies × 5 larguras × 2 modos), sem overflow da página, perda de main/h1 ou campo visível sem rótulo. 24 roteiros passaram após retestes pontuais: o calendário agora chega às opções (558e729), e o roteiro de provas distingue simulado 90 da base 88 (3bc44f2). Zoom 200%, teclado e árvore semântica exercitados onde indicado; não houve leitor de tela ou celular físico. |
| B21 | validado em laboratório | Cinco percursos × dois modos de JS completos a 360 px, com 150 ms, 1,6 Mb/s e CPU 4×. Reteste de foco nativo (ef0cf3b), série selecionada (50a3240) e erro de nota (11c95cc). Só dados sintéticos, sem alunos e sem tráfego real. |
| B22 | candidato local; publicação não autorizada | Código testado 11c95ccb59ccb5547bd5fc868cff5d0be1fa5a5b; registro de entrega posterior só documental. Lote e112ac0ee7a4b635. Aguardar autorização separada para prévia hospedada e validar staging antes de ligar a coleta. |
| B23 | fora desta execução | Pesquisa offline opcional. Amostra voluntária não permite calibrar probabilidade de aprovação por oferta/campus/grupo; não se publica um modelo sem rótulo, validação temporal e cobertura. |

## Cobertura e decisões

- As 40 regras e aliases têm mapa inicial em `INVENTARIO.md`; a validação cruzará UI e variantes: início, calculadora/regras/nota final, cursos/ficha/chamadas, envio, monitoria, estudo, comunidade, calendário, Sobre, compatibilidade e falhas. Roteiros atuais cobrem amostras; não são aceite final do novo plano.
- 01/12 · Usar `mp-dois` em vez de mesclar branches antigas. Fonte: SHA do remoto e histórico de PRs. Reversível: branch isolada, sem alterar a principal.
- 01/12 · Grupos A/B/C e EP/PPI são vagas iniciais; escolha geral não tem numerador por grupo. Validar Enfermagem/UNESP 51 (B=0 inicial), Medicina USP/Bauru e turnos distintos antes de ligar a base à interface. Preservar vaga zero observada separada de dado ausente.
- 01/12 · O balanço de 2026, informado e aprovado pelo responsável do Meu Provão, declara mais de 200 alunos aprovados que passaram pelas monitorias. A fonte é a equipe, não uma auditoria externa. Sem autorização para depoimentos, nova nota individual ou outras contagens.

## B03 · leitura inicial das planilhas (1/12/2026)

- Ingresso 2025 / prova 2024: `Página1`, cabeçalho A:H. Foram lidas as colunas A:E e H, sem classificação ou chamada. Há 94 linhas preenchidas na projeção mínima; 87 valores da pontuação são numéricos no intervalo 0–100 pela validação inicial. Sete ainda exigem interpretação, não devem virar zero. Campus e turno não têm campos próprios: não atribuir os números a uma oferta por proximidade.
- Ingresso 2026 / prova 2025: `1º semestre` e `2º semestre`, cabeçalho B:O. A leitura mínima foi B:M, excluindo identificadores/carimbo, classificação, chamada e anexos. 164 + 9 = 173 notas dentro do intervalo 0–100; 118 + 8 = 126 vetores completos na escala de auditoria. Uma resposta da primeira aba está sem semestre declarado, seis estão sem campus e uma sem turno. As contagens não confirmam aprovação, precisão de boletim, pessoas distintas ou autorização para expor célula individual.
- B03 ainda não produz referência da oferta. Validar modalidade/categoria na fonte, edição, ambiguidades, duplicação e estabilidade antes de gerar candidato público. O formulário e o banco de produção não foram usados.

## Linha de base de peso e desempenho (preparação B18)

`tests/medir_jornadas.py` foi executado em servidor local, Chromium 360×800, cinco contextos frios por rota, cache desligado, CPU 4× e condição de rede configurada em 1,6 Mb/s com latência de 150 ms. LCP e CLS são laboratoriais; não medimos usuários reais nem INP. O servidor de medição não usa banco e rejeita POST; a renderização habilitada do formulário foi simulada por configuração local.

| Página | HTML descomprimido | Corpos da mesma origem na rede local | LCP mediano / pior | CLS mediano |
|---|---:|---:|---:|---:|
| Home | 14.130 B | 71.147 B | 688 / 724 ms | 0 |
| Planejar | 9.334 B | 93.689 B | 740 / 796 ms | 0 |
| Cursos e vagas | 52.347 B | 130.843 B | 784 / 824 ms | 0 |
| Estudar | 15.208 B | 100.672 B | 760 / 812 ms | 0 |
| Envie sua nota, UI habilitada em simulação | 146.006 B | 219.408 B | 1.300 / 1.520 ms | 0,036 |

Gunicorn local respondeu com `identity`, não gzip. O medidor separa tamanhos decoded, encoded e transferência com headers. Não compare estes bytes de transferência com os comprimidos do Render nem reporte estes tempos como dados de campo. Catálogo e envio ainda excedem os limites de HTML do plano.

- Verificação integrada pré-protótipo: 102 unittest com `MP_VAGAS_PDF` ligado ao PDF oficial, sem contatos nem escrita externa.

- Verificação M1 na árvore `e70ca1a`: **107 unittest**, incluindo o PDF oficial, e **17 roteiros Chromium** passaram. Foi acrescentado `browser_cenario_oficina.py` (320/360/390/768/1280; sem JS, storage bloqueado, troca de trajetória, limpeza). A primeira conferência visual estática não substitui a revisão do produto todo. A revisão independente da fatia M1 é prévia aos três ciclos finais.

- Ensaio de reversão do catálogo candidato, em checkout separado: restituir `catalogo.json` e `manifesto.json` de `b1719787` em conjunto mudou o lote de 904 para a 1 oferta verificada da base. Voltar ambos à árvore candidata restabeleceu 904. Cada leitura, em processo novo, confirmou hashes, Home, Planejar, Estudar, ficha de Bauru e o vetor histórico 55/56/meta 75. A reversão de suplemento B02 e a reversão de núcleo/build B04 não são a mesma operação.

- Medição local da fatia reunida (5 visitas, mesmo procedimento, não é campo): Home 14.302 B HTML, 72.525 B de corpos na origem, LCP mediano 984 ms (pior 1.332 ms), CLS 0; Planejar sem trajetória 5.950 B HTML, LCP 860/988 ms; com conclusão 2027, 10.240 B HTML, LCP 844/1.492 ms, CLS mediano 0 e pior 0,0021. Home foi mais lenta nesta amostra que na anterior (688 ms); ambos abaixo da meta de 3 s, com diferença de ambiente/carga ainda a investigar no B18, sem afirmar ganho de velocidade.

- Pré-catálogo e formulário, revisão da árvore `252f192`/pai: 131 unittest (duas retificações, sem skips) e 19 roteiros Chromium. O catálogo e o formulário reunidos exigem nova execução; não contar estes testes como aceite final deles.

- B09 no integrado `dbd25b8`: catálogo inicial de 52.347 para 26.012 B de HTML (−50,3%) e de 8.482 para 2.793 px de altura em 360×800 (−67,1%). Cinco visitas frias locais: LCP mediano 824 ms, pior 876 ms; CLS 0. Não é medição em campo. Botucatu B retorna 0 observado; Barueri preserva desconhecido. A coleta valida grupo/modalidade reportados sem rejeitar um relato só por 0 vagas iniciais: o remanejamento deve continuar possível.

- Árvore `dbd25b8`, catálogo e formulário reunidos antes do ajuste de vaga inicial zero: 139 unittest com os documentos oficiais e 21 roteiros Chromium passaram. Comparação de duas ofertas ainda não concluída.

- Na árvore com Home/Comunidade (e4452df), 147 unittest com os PDFs reais. No Chromium, o envio simulado falhou após uma troca de política de referência: Origin passou a null. Usei `same-origin` (sem referenciador para terceiros), mantive validação de origem e reexecutei o roteiro de recibo com e sem JS em 1ba4757; ambos passaram. Os demais roteiros da rodada passaram. `python tests/auditar_sitemap.py` confirmou 941 canônicas, zero falhas, sem rede ou banco.

- Prova social, decisão mais recente de 01/12: Kauan informa mais de 200 alunos aprovados em 2026 que passaram pela monitoria e pede preservar o dado. Recolocar com atribuição à equipe, como balanço informado (sem auditoria externa ou testemunhos); prevalece sobre a retirada no lote B15 inicial. Astra integrou em a330cf8; Home 320/360/768/1280 px e sem JS a 360 px passaram.

- Inspeção automatizada preparatória em 4969ec5 com `tests/auditar_superficies.py`: 22 estados iniciais × 5 larguras × com/sem JS, 220 verificações. Sem overflow, falta de rótulo em campos visíveis ou divergência de quantidade de H1/main no escopo. Não equivale a auditoria WCAG, teclado ou teste com pessoas.

- B18, amostra local na árvore 67200f8 (antes de restaurar a frase de impacto), cinco visitas frias a 360×800, CPU 4×, rede emulada: Home 16.520 B de HTML/77.374 B de corpos na origem, LCP mediano 688 ms; Planejar 6.397 B/748 ms; catálogo 26.429 B/832 ms; Estudar 20.215 B/832 ms; formulário habilitado por fixture de leitura 5.652 B/768 ms. CLS 0 nas cinco rotas. Nenhum JS próprio carregado no catálogo/formulário no registro do Resource Timing (scripts inline contam nos bytes de HTML). Codificação `identity`, sem produção ou dados de campo. Formulário e catálogo ficam abaixo das metas de HTML; repetir após ficha e acompanhamento.
- Dependências diretas congeladas nas seis versões instaladas e testadas (Python 3.12.16, `pip check` sem requisitos quebrados); ainda não é lock de transitivas ou matriz de versões. CORS dos consumidores históricos fica inalterado enquanto não houver confirmação de uso; novos envios bloqueiam origem externa e exigem adaptador explícito.

- B18 · Contagens opcionais: `metricas_produto.py` usa apenas dia de Brasília, versão, ação e categorias fixas de busca/cálculo/convite. Desativado por padrão. Não registra entradas, tokens, termo livre ou pessoas. Novo logger não implica implantação; validação local usou captura INFO e entradas sintéticas. Sem denominador de sessões/pessoas, não inferir taxa, conversão, atendimento ou aprovação. Confirmação de envio deve contabilizar gravações únicas após staging, não todo retry; não foi instrumentada.

## Três ciclos e emissão da candidata

Os testes usam o código e agregados da branch, em loopback. As duas conferências documentais usam os PDFs oficiais fora do Git. Os ensaios de coleta usam uma nota sintética e SQLite descartável, não staging ou alunos reais.

- **Cálculo e versões (B19).** Com I=55 e II=56 no exercício histórico: 65 e redação 20,0 dão 75,00; 90 e 12,3 dão 75,10; 73 e 17,5 não atingem 75; 85 é impossível. Na turma futura, III é meta pessoal, não uma nota oficial. Para vagas, 904 de 925 ofertas têm alocação documentada, 21 ainda não. O agregado não contém novas notas individuais. Rollback de dados validado por leitura da ficha depois de falha e recuperação; implantação anterior é a `main` registrada no início (artefato anterior do Render ainda não confirmado por metadado).
- **Interface (B20).** Partes específicas dos roteiros usam teclado, preferências de movimento, zoom ou árvore semântica. A matriz não atesta conformidade integral de acessibilidade. Contraste calculado em pares sólidos representativos: branco/vermelho de ação 6,07:1, link/vitrine branca 7,56:1, tinta/papel 17,78:1, vermelho/papel 5,06:1, tinta/amarelo 10,16:1. Não houve amplitude de teste de leitor de tela, teclado virtual real ou dispositivo físico.
- **SEO e destino (B17/B22).** Sitemap local: 941 URLs canônicas, zero falhas e nenhuma origem antiga. Com `PROVAO_INDEXAVEL=0`, sete páginas conferidas com `X-Robots-Tag: noindex` e sitemap vazio. Não equivale a uma prévia hospedada, SEO de campo ou garantia de recomendações.

### Limites e liberação

1. **Código:** a próxima ação reversível é apresentar o SHA para revisão e, se autorizado, abrir prévia sem indexação. Antes de uma eventual publicação, conferir novamente o remoto e o lote, validar as cinco entradas da prévia, conservar a implantação anterior e checar o que de fato foi servido. Não publicar nem alterar a branch principal a partir deste registro.
2. **Coleta:** está pausada sem conexão verificada. Antes de ativar, validar o serviço em staging, permissões, chaves, limitação de taxa, retenção e processo de correção/retirada com a equipe. Não usar boletim real como teste; decidir separadamente se uma prévia só de leitura basta para este release.
3. **Notas:** confirmar vínculo e modalidade ou autorização editorial adequada antes de liberar um relato, e proteção/estabilidade antes de faixa. Até lá, N/A no recorte exato, sem importar nota de outro campus.
4. **Monitoria:** formulário oficial da equipe retornou 401 sem login. O grupo é alternativa, não confirmação de atendimento. O balanço de 2026 foi informado e autorizado por Kauan; não é uma medição auditada. Depoimentos e eventual agenda de plantão dependem de material e autorização próprios.

### Desempenho de laboratório (B18/B21)

Cinco visitas frias por entrada, 360 × 800 px, RTT de 150 ms, download de 1,6 Mb/s e CPU 4×; Gunicorn na mesma máquina, sem compressão HTTP. HTML é medido sem compressão. LCP é o instante em que aparece o maior conteúdo visível. CSS, fonte, scripts, imagens da origem e cabeçalhos estão incluídos na transferência; não é tráfego real.

| Entrada | HTML (B) | Transferência fria da origem (B, mediana) | LCP frio mediano |
|---|---:|---:|---:|
| Início | 16.766 | 79.638 | 0,772 s |
| Calculadora | 6.397 | 100.471 | 0,816 s |
| Cursos e notas | 26.429 | 117.928 | 0,884 s |
| Ficha Bauru | 19.919 | 102.974 | 0,852 s |
| Acompanhar | 13.324 | 105.072 | 0,852 s |
| Estudar | 20.215 | 114.561 | 0,920 s |
| Formulário pausado | 5.117 | 85.073 | 0,720 s |

CLS mediano 0 em todas as entradas; JS próprio inicial ≤4.649 B sem compressão. Com cache quente, Início transferiu 18.566 B e LCP 0,440 s; catálogo, 28.529 B e 0,444 s. Gzip local nível 6 reduziria o corpo HTML a 5.488 B e 6.390 B, respectivamente; é estimativa, não a transferência medida. Formulário ligado ao SQLite de laboratório: entrada de cerca de 5,7 KB, sem gravação real. Comparação de catálogo na mesma base: HTML inicial de cerca de 52 KB para 26 KB e altura aproximada de 8.482 para 2.793 px a 360 px. Reproduzir com `tests/medir_jornadas.py` e `--cache-quente` para aquecimento. Não há p75 de campo, medição de conversão nem usuários convidados.

**Reprodução de B21:** em Chromium, `python tests/cinco_percursos_rede.py`. São 10 percursos automatizados em loopback. Os testes não substituem uma sessão com estudantes. O arquivo de testes usa valores sintéticos e a contagem confirmada de uma linha após nova tentativa.
