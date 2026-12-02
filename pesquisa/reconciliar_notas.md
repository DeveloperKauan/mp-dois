# B03 · Quando uma nota pertence a uma oferta?

**Retrato auditado: 01/12/2026. Resultado desta passagem: nenhuma referência por oferta liberada.** Isso não quer dizer “não há notas” nem “ninguém passou”. A comunidade tem relatos; ligar um relato a uma oferta e poder divulgá-lo são verificações independentes. Não alterar o pacote público com este diagnóstico. O trabalho é parcial: não é um censo dos cursos nem uma lista de aprovados únicos.

## Prova 2024 → ingresso 2025

Planilha da comunidade, aba `Página1`. Consultar apenas Grupo, Categoria, Universidade, Curso, Pontuação final e Semestre (A:E e H). Das 94 linhas, 87 têm pontuação decimal de 0 a 100; 7 têm conteúdo que a regra não aceita. **87 + 7 = 94**. Mesmo as 87 não informam campus e turno em colunas próprias. Não substituir essas dimensões pela cidade ou pela oferta de outro ano. Manter como relatos sem referência específica nesta passagem.

## Prova 2025 → ingresso 2026

Planilha da comunidade, abas `1º semestre` e `2º semestre`. Projeção B:M nas duas abas: grupo, resposta à pergunta “Qual sua L?”, semestre declarado, curso, universidade, campus, turno, nota final e quatro componentes (I/II/III/redação). O título da aba não preenche semestre em branco. São **164 + 9 = 173** notas finais aceitas; são **126**, não 173, os vetores que também passam nos filtros de componentes 90/90/90/20 do P2. São linhas, não pessoas verificadas.

Seis linhas não informam campus, uma não informa turno, uma não declara semestre. Há sobreposição: 166/173 têm os oito campos de identificação e nota preenchidos. Campo preenchido não é sinônimo de vínculo válido.

A [retificação SEDUC de 29/09/2025](https://stcdndev.blob.core.windows.net/lib/SEED2503/DOE%2029.09.2025%20-%20Executivo%20III%20-%20RETIFICA%C3%87%C3%83O%20DO%20EDITAL%20SEDUC%20N%C2%BA%204-2025%20-%20PROV%C3%83O%20PAULISTA%20SERIADO.pdf) tem códigos, unidade/localidade, turno, município, EP/PPI e grupos. O conciliador lê as páginas físicas 4–20 **para 2026/1**: USP 172 códigos (1.500 vagas declaradas), Unesp 165 (929), Unicamp 57 (327). Não usou IDs do catálogo de 2027, não atribui 2026/1 a 2026/2 e não cobre Fatec/Univesp. Em 22 linhas da USP o campo oficial de unidade está vazio na extração; o município não o substitui. O [Anexo I da resolução USP](https://leginf.usp.br/resolucoes/resolucao-cog-no-8872-de-22-de-outubro-de-2025/) é fonte de segunda leitura para essas unidades, não autorização automática para mapear nomes livres.

**Conferência documental:** USP 24010/0 é Medicina (Bacharelado), Faculdade de Medicina de Bauru, integral, na p. 10. USP 17051/0, em Ribeirão Preto, é **outro** código. Na p. 19, Medicina Unicamp, código 15, tem 11 vagas declaradas, soma das seis células de grupo 10 e o próprio PDF informa “Diferente”. Conservar a divergência; não decidir qual distribuição está certa.

### Destino único das 173 linhas

Conferência independente em memória sobre as projeções: comparar ano, semestre, universidade, nome do curso, unidade e turno como textos normalizados (acentos, espaços e caixa; sem aproximação ou equivalência entre campus e cidade). Exigir grupo A/B/C e reserva EP/PPI explícita na etapa final. Semestre declarado ausente precede identificação incompleta, que precede verificação do catálogo. A distribuição abaixo é do **método literal parcial**, não o limite da cobertura possível após curadoria.

| Destino | Linhas |
|---|---:|
| Semestre declarado ausente | 1 |
| Outra dimensão obrigatória ausente | 6 |
| Sem catálogo histórico auditado para a instituição/período declarado | 30 |
| Sem correspondência literal no catálogo auditado | 123 |
| Correspondência de oferta, quadro oficial com divergência | 1 |
| Correspondência de oferta, modalidade do relato não validada | 12 |
| Identificação e recorte exatos para segunda leitura | 0 |
| **Total** | **173** |

**As 123 sem correspondência, por primeira dimensão que diverge:** 107 não têm o mesmo título de curso na instituição; em 87 dessas 107 o título passa a coincidir ao desconsiderar apenas o sufixo de grau (bacharelado/licenciatura), nas outras 20 não. Nas 16 restantes o curso coincide, mas a unidade não. Nenhuma chega a divergir apenas em turno. A contagem é sequencial: não significa que os 87 já concordem em campus, turno, habilitação e modalidade. Não remover o grau na chave: bacharelados e licenciaturas podem ser ofertas diferentes. Curar primeiro os pares com código, instituição, unidade e documento do mesmo ingresso que comprovem o grau. Para as unidades, conferir nome por extenso e sigla no anexo oficial; município sozinho não é um alias de campus.

Nenhuma nota, nome ou vínculo individual integra o relatório. Em 168 respostas a modalidade começa por uma categoria numerada “L”; nas demais cinco, EP/PPI está escrito literalmente. **Não inferir de L1, L2 etc. a modalidade de ingresso.** Mesmo uma opção de concorrência declarada pode não ser a modalidade efetiva de aprovação. Os 12 casos são linhas com a oferta identificada, não 12 ofertas distintas nem 12 notas liberadas.

**Repetição:** em 128 linhas há conteúdo nos 12 campos da projeção (critérios de *presença*, não de escala). Nenhuma assinatura completa repetiu literalmente depois de harmonizar espaços, caixa e acentos. Contagem de assinaturas com/sem a remoção hipotética de repetições: 128/128; as 45 restantes não foram submetidas à triagem. Não é possível concluir que todas as respostas são de pessoas diferentes. Não remover envios apenas por notas coincidentes. Para ingresso 2025 não há vetor equivalente para essa análise.

## Reprodução e entrega ao produto

`reconciliar_notas.py` v. b03.1 lê somente o PDF de SHA-256 `1473c1de26e960bc207bd701d3f7e8e473edc30140bcd614a1f719da69c54dfb` (extração testada com PyMuPDF 1.26.6) e, opcionalmente, as três projeções mínimas locais. Manter os insumos restritos fora do Git. O JSON de projeções é uma lista de objetos `{ingresso, aba, cabecalho, linhas}`, com títulos e colunas exatos de `TITULOS`; listas de células em ordem, sem carimbo, identificação, anexos ou comentários. Manter numéricos não formatados e textos originais; leitura sem preenchimento de células em falta. Não colocar a projeção nem assinaturas em sites, relatórios, logs, issues ou no Git. O comando só imprime contagens. Não é um importador para o Flask.

```sh
python pesquisa/reconciliar_notas.py /caminho/retificacao-2025.pdf
python pesquisa/reconciliar_notas.py /caminho/retificacao-2025.pdf --projecao-restrita /restrito/projecoes-minimas.json
python -m unittest discover -s tests -p 'test_reconciliar_notas.py' -v
```

**Próximo passo:** curar aliases *por edição e instituição*, com evidência para cada unidade e habilitação; incluir os demais quadros e as versões finais do segundo semestre; documentar as modalidades da coleta com o responsável autorizado. Refazer e revisar os totais. Até lá, exibir “sem nota relatada para este recorte”; oferecer consulta explícita a outra oferta sem transferir a nota. Antes de publicar, mesmo com vínculo exato: 1 relato exige consentimento específico; 2–9 suprimir; 10+ só com estabilidade e proteção contra reconstrução no conjunto de divulgações. Nem identificação, nem estabilidade estatística, nem a presença em uma planilha substituem autorização.
