# Atualização da pesquisa do Meu Provão

Na raiz do repositório, use Python com pandas e beautifulsoup4 para a preparação offline. O servidor usa apenas agregados. Os arquivos de alunos e os PDFs nominais devem ficar fora do Git.

- Catálogo e dicionário: https://dados.educacao.sp.gov.br/dataset/microdados-de-alunos-do-sistema-de-avalia%C3%A7%C3%A3o-de-rendimento-escolar-do-estado-de-s%C3%A3o-paulo . Edições processadas em 30/11/2026: sufixos 2023_3.zip, 2024_5.zip e 2025_9.zip. Para cada arquivo execute: python pesquisa/microdados.py ANO arquivo.zip > resultado.json. Confira se as três séries têm distribuição e substitua static/pesquisa/ANO.json.
- Concorrência: baixe https://alunoon.com.br/provao/ e execute python pesquisa/concorrencia.py pagina.html > ofertas.json. O importador compara três totais da página e confere todas as somas por opção. A página atribui a base à Vunesp. Não foi identificada uma exportação pública idêntica no portal oficial.
- Convocações: pesquisa/fontes-chamadas.txt lista os PDFs da seleção 2025 na ordem: segundo semestre (1 a 3), primeiro semestre (1 a 6). Converta cada um com pdftotext -layout e execute python pesquisa/chamadas.py SEMESTRE CHAMADA arquivo.txt. Concatene os resultados após o cabeçalho do CSV. O extrator recompõe títulos quebrados na coluna da descrição; o cabeçalho legado `curso_primeira_linha` contém o título obtido, sem os demais campos do documento (turno, unidade etc.). A identidade é instituição + código, mantida separadamente por semestre, chamada e grupo. Uma convocação equivale a uma ocorrência em lista, inclusive em chamadas posteriores. As listas consultadas não informam classificação ordinal ou nota.
- Publicação: confira frequências, cobertura e diferenças contra a versão anterior, teste a rota /analises e o download dos agregados. As edições têm regras e composições diferentes. As tabelas não identificam causas de diferenças nem probabilidades individuais de ingresso.

## Interpretação dos recortes

A sequência de cobertura conta registros da série, registros com presença nos dois dias, registros que também têm status_nota = 1 e registros com dez acertos preenchidos. As contagens de disciplina informam a disponibilidade do percentual entre os registros selecionados. A redação usa apenas a terceira série, na unidade numérica do CSV, inclusive zeros preenchidos. O percentil 50 é o menor valor cuja frequência acumulada alcança 50%. As distribuições descrevem cada edição e série separadamente.

A comparação de preferência usa duas razões por oferta: soma das quatro opções dividida pelas vagas e primeiras opções divididas pelas mesmas vagas. Os postos abrangem a lista completa de ofertas com vagas positivas, atribuindo a mesma posição a empates. Os destaques usam a diferença absoluta entre postos. Chamadas posteriores contam ocorrências a partir da segunda lista de cada semestre.

### Transições entre séries e cenários

Execute `python pesquisa/validar_projecoes.py 2023.zip 2024.zip 2025.zip` para gerar `static/pesquisa/transicoes.json`. O pareamento usa identificador anonimizado presente uma única vez entre os registros elegíveis de cada ano, avanço de uma série e acertos completos. Não incorpora alunos sem correspondência. Treino: 2023–24. Avaliação temporal: 2024–25. Comparamos a regressão linear com a repetição dos acertos e calculamos viés como previsto menos observado. Por faixa de dez acertos iniciais, publicamos a mediana e os percentis empíricos 10 e 90 do ano seguinte, com pelo menos 100 pares em cada período. A interface mostra a cobertura efetiva da faixa no teste. As diferenças entre edições incluem composição e dificuldade das provas. Os intervalos descrevem acertos na transição de uma série; não estimam ingresso nem incerteza do número único oficial. Os insumos individuais não saem da preparação offline.

### Correspondência e relatos

Para reconstruir os vínculos, processe com `pesquisa/vinculos.py` os seis arquivos de texto da primeira à sexta chamada do primeiro semestre de ingresso 2026, gerados com `pdftotext -layout`. Verifica curso, cidade, unidade e turno da Unesp, exigindo uma única oferta e um único código nas fontes comparadas. Para Ciência de Dados e Estatística e Ciência de Dados da USP São Carlos, confirma a mesma unidade ICMC e o turno para os códigos históricos 55090/0 e 55071/4 usando o Anexo VIII do [Edital 04/2025](https://midiasstoragesec.blob.core.windows.net/001/2025/08/edital-004-provo-paulista-seriado-sum.pdf), o Anexo VIII retificado de 2026 e a descrição recomposta das listas de ingresso de 2026. Não generaliza a outros códigos USP sem conferência. O vínculo relaciona a mesma formação em duas edições, sem transferir vagas, regras ou classificações entre elas. As demais fichas permitem busca exploratória por nome.

Os novos relatos usam as colunas preexistentes do formulário. O par instituição/curso da oferta inclui local, campus e turno. Registros históricos sem esses discriminadores continuam disponíveis na busca geral. Período desconhecido permanece nulo. Só o número informado pelo contribuinte como confirmado no boletim entra como nota de aprovado. A publicação de relatos depende das permissões já configuradas no Supabase. O aplicativo não executa migrações.

### Medir o uso

Nos logs da aplicação, conte os eventos de ficha aberta (com/sem histórico), busca de ofertas ou relatos (com/sem resultado) e envio de relato (confirmado/erro). Eles medem operações, não pessoas únicas. Para calcular taxas, use o mesmo período e denominador. A conclusão de uma tarefa por um estudante deve ser verificada em sessão de uso observada. A cobertura do catálogo é o número de ofertas com vínculo confirmado dividido pelo total de ofertas na edição.

### Calculadoras para alunos e famílias

As duas consultas estão em /calculadora. Nota final exige três totais inteiros (0–90) e redação (0–20). A fórmula aproximada usa os pesos 15, 25, 35 e 25, sem arredondar parcelas antes da soma. A aplicação não usa essa estimativa como nota oficial ou probabilidade de aprovação.

A planilha comunitária (exportada em 30/11/2026) tem duas abas. Reproduza os agregados com `python pesquisa/validar_nota.py arquivo.xlsx`. São considerados somente os quatro componentes numéricos e a nota final na escala. Descartamos duplicatas exatas de curso/universidade mais vetor de notas; sem identificador único, isso não garante uma pessoa por relato. O ajuste por mínimos quadrados com penalização fixa em torno da referência é comparado deixando um par curso/universidade de fora a cada rodada no primeiro semestre. Exigimos redução de pelo menos 0,5 ponto no erro absoluto médio antes de substituir a referência. O segundo semestre serve para avaliação separada. A fórmula de referência já tinha histórico de uso na comunidade, portanto o primeiro semestre não constitui validação independente dessa fórmula. A seleção voluntária de aprovados limita a generalização. Não distribuímos a planilha, anexos nem respostas abertas.

Para a próxima prova, gere o arquivo agregado com `python pesquisa/prever_acertos.py 2023.zip 2024.zip 2025.zip`. Em cada transição de série, reservamos um quinto dos pares 2023→2024 por hash do identificador para selecionar a janela de acertos (dezenas, ±2, ±4, ±6) pela soma das perdas quantílicas em 0,1, 0,5 e 0,9. Todos os candidatos são comparados no mesmo suporte. Reajustamos as frequências no conjunto de treino integral. No teste temporal 2024→2025, avaliamos a cobertura para cada valor exato de acertos iniciais. Só exibimos uma faixa com pelo menos 100 registros de treino na janela e 100 de teste no ponto. A previsão é de acertos observados entre estudantes com trajetória pareada; não supõe estabilidade de dificuldade entre provas. Os resultados de 2025 não participam do ajuste nem da escolha de janela. Previsão de duas séries à frente não tem uma segunda trajetória completa para teste temporal nestas três edições.

### Auditoria dos recortes e do retrato

Gere os exemplos editoriais com `python pesquisa/auditar_resultados.py > static/pesquisa/auditoria.json`. O script usa apenas os agregados publicados. Compara de novo as razões e os postos em três universos (mínimo de 1, 5 ou 10 vagas, sem pontuar oferta sem vagas). Divide o total de escolhas e as primeiras opções pelo mesmo número de vagas; são perguntas diferentes, sem uma taxa individual de ingresso. Usa razões exatas para detectar empates antes de arredondar os números exibidos.

O [quadro 51 do Sumário Executivo 2023](https://saresp.vunesp.com.br/sumarioexecutivo.pdf) documenta dez disciplinas nas três séries; os anexos IV dos editais [2024](https://midiasstoragesec.blob.core.windows.net/001/2024/08/edital-provo-paulista-1_compressed.pdf) e [2025](https://midiasstoragesec.blob.core.windows.net/001/2025/08/edital-004-provo-paulista-seriado-sum.pdf) indicam que não houve Sociologia na 1ª série e que não houve Filosofia na 2ª série. Nesses campos, 2024 traz percentual ausente e 2025 traz zeros preenchidos. Acertos iguais a zero nos campos não aplicados são marcadores, não desempenho. Entre os presentes nos dois dias com `status_nota=1`, exigir os dez acertos preenchidos não excluiu nenhum registro em nenhuma das nove distribuições do retrato. Na 3ª série de 2025, 64.802 dos 375.116 registros ficaram fora: 59.360 não atenderam ao critério dos dois dias e 5.442 ficaram fora pelo status de nota depois do filtro de presença. Os totais descrevem registros, não uma contagem de pessoas únicas.

O intervalo da próxima prova cobre os percentis 10 a 90 da vizinhança de treino, mas não tem uma garantia de 80% para uma prova futura. A cobertura observada na avaliação 2024→2025, ponderada pelo número de pares de cada valor exibido, foi 61,24% (192.108/313.703) na transição 1ª→2ª e 74,22% (204.119/275.026) na 2ª→3ª. Recalibrar usando 2025 e reavaliar nos mesmos pares seria reaproveitar o teste. Para validar uma faixa melhor, congele a metodologia antes de receber outra edição e compare com referências simples. Veja [o teste completo](VALIDACAO.md), incluindo os resultados ao comparar a mediana global, repetir a pontuação, regressão linear e uma margem aprendida em dados de calibração separados. Um modelo de aprovação exigiria notas ou classificação oficial e dados adequados por oferta, grupo, opção e edição; não pode ser derivado de razões de procura ou listas de convocação isoladas.

A fórmula comunitária 15/25/35/25 é uma referência empírica, não a regra da Seduc. O Anexo V, Quadro II do edital [2025](https://midiasstoragesec.blob.core.windows.net/001/2025/08/edital-004-provo-paulista-seriado-sum.pdf) indica 15/25/40/20 para o ensino médio regular de três anos concluído em 2025; o Quadro II do [edital de 2026](https://stcdndev.blob.core.windows.net/lib/SEED2602/Edital-n-10---Provo-Paulista-2026-d8543432b23b459c88a1a77a19a6b83d.pdf) indica 25/25/30/20 para o mesmo perfil concluído em 2026, com pesos diferenciados por área no Seriado III e referência à padronização das pontuações. Os acertos brutos anuais e a redação da calculadora comunitária não bastam para obter a nota oficial.

#### Denominadores de acertos por disciplina

Rode `python pesquisa/auditar_disciplinas.py ANO arquivo.zip` para cruzar acertos e percentuais no mesmo recorte por edição e série. A tolerância é de 0,51 ponto percentual para admitir arredondamento. Para cada disciplina aplicada, verifica se há um único divisor que reproduz todos os pares acertos/percentual. Esse é um teste de compatibilidade do CSV, não prova de como a banca calculou o boletim.

Em 2023 e 2024 os percentuais das matérias aplicadas são compatíveis com a composição publicada. Em 2025 encontramos três diferenças: na 2ª série os pares de Matemática são compatíveis com 17 (18 previstos no edital) e os de Geografia com 7 (8 previstos); na 3ª, os de Biologia são compatíveis com 6 (8 previstas). O [resultado oficial dos recursos de 2025](https://www.vunesp.com.br/SEED2503), documento “Edital - Recursos contra o gabarito.pdf”, traz decisões para os mesmos recortes. A edição de 2025 continua com 90 itens nominais, mas a soma dos divisores implícitos dos campos objetivos é 88 na 2ª e na 3ª série. Isso não altera a mediana de 30 na 3ª: a distribuição já foi calculada somando os acertos tal como aparecem no CSV. Não recalculamos o percentual usando a composição nominal, nem usamos esses divisores como regra da nota oficial. Comparamos acertos de forma condicional à série e ao ano.

No caderno versão 1 da 2ª série, 2º dia (código 251), as decisões sobre Matemática Q5 e Geografia Q34 estão nas páginas 4 e 6, respectivamente. No caderno versão 1 da 3ª série, 1º dia (código 301), as decisões sobre Biologia Q42 e Q47 estão nas páginas 15 e 10. O gabarito curto ainda traz letras para os quatro itens; não foi localizada uma chave definitiva que caracterize a pontuação dos dois itens de Biologia. A correspondência de série e disciplina pode explicar as diferenças de denominador, mas não demonstra a regra de exportação do CSV. O edital prevê pontos para candidatos presentes quando há anulação; isso não transforma o placar do treino em acertos comparáveis ao microdado. Não republicamos o PDF de recursos, pois ele contém nomes e inscrições.

O dado `redacao` nesta base vai de 0 a 10 nas três edições analisadas. Mantenha explícita a diferença entre a escala numérica do campo Seduc e a escala 0–20 usada na estimativa comunitária histórica. Não converta uma na outra sem fonte sobre a escala e o cálculo.

### Faixas das notas relatadas e das estimativas

`gerar_histogramas_relato.py` lê somente cinco campos numéricos da exportação privada das duas abas da planilha de notas para ingresso em 2026. Use `openpyxl` e rode `python pesquisa/gerar_histogramas_relato.py EXPORTACAO_PRIVADA.xlsx --retrato 2026-11-30` em ambiente autorizado. Não copie a planilha ao Git; somente o JSON agregado em `static/pesquisa/notas_relatadas_faixas.json` pode ser publicado.

A grade de dez pontos é fundida até que cada categoria tenha dez ou mais relatos. Os grupos são não sobrepostos e não permitem filtros por curso. As notas autodeclaradas de boletim e as estimativas feitas pelo Meu Provão ficam em séries distintas; só a segunda é comparada com o cálculo da tela.

### Listas complementares da USP

As listas 4–6 de ingresso 2026 ficam no [acervo da
Fuvest](https://www.fuvest.br/acervo-provao-paulista/). Guarde os três PDFs fora do repositório. Com `pdftotext` instalado, gere o arquivo agregado:

```sh
python pesquisa/chamadas_fuvest.py DIRETORIO_DOS_PDFS > static/pesquisa/chamadas_fuvest.json
```

O agregado guarda apenas código da oferta e ocorrências por lista. Os totais
das listas são 288, 102 e 35. O grupo fica desconhecido, então as ocorrências
entram no total geral e ficam fora dos recortes de grupo. O vínculo
`24010/0` foi conferido no Anexo VIII do edital de 2025 e na retificação
de 2026 para Medicina integral da FMBRU.
