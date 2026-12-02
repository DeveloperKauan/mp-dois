# B02 · Contrato de leitura e seleção de lote

Há três versões independentes: `schema_version` define a estrutura;
`dataset_version` identifica o retrato anunciado ao aluno (a identidade imutável
do conteúdo no repositório de versões é o SHA-256 do manifesto);
`meu-provao.cenario.v1` é a chave de estado no navegador, não uma escala.

| Domínio | Origem e destino no leitor | Limite |
|---|---|---|
| Proveniência | P2 v1: `arquivos_sha256`, `fontes` por ID, unidades, retrato, gerador e limites. Externo v1: `arquivos` e lista de fontes com ID, rótulo, permissão e URL pública opcional. | Hash de **cada** arquivo; JSON com chave duplicada, hash divergente, nome extra ou versão desconhecida não é ativado. Retrato, gerador, data, revisão, cobertura e reconciliação ausentes no v1 externo não são inferidos. Registrar na preparação editorial. |
| Regra e trajetória | P2 `regras.json`: ano do ingresso, coorte, aplicabilidade, etapa, edição, peso, máximo, resolução, fonte, uso e escala; `trajetorias.json` separa bandas históricas e modelos Seduc. Trajetórias externas: coorte reconhecida, vetor observado I/II/III (null não é zero), etapa alvo, valor em acertos, n, fonte e habilitação. | Banda por I não preenche II/III como projeção individual. A unidade implícita do v1 externo é acertos 0–90 e a edição vem da coorte/etapa; valor explícito conflitante é erro. Projeção não é boletim. Redações de escalas diferentes permanecem separadas. |
| Ofertas e vagas | Índices do build: `ofertas.json`, `vinculos.json`, P2 `catalogo.json`, chamadas CSV/Fuvest. Identidade do catálogo, instituição/código histórico, período e cobertura do vínculo são distintos. | Escolhas, primeiras opções, convocações e matrículas não são intercambiáveis. Vinculação, pesos, catálogo e eventos só mudam com o build que consome esses arquivos, não por um suplemento. |
| Nota de uma oferta | Externo: lista `referencias_oferta.json`; P2: lista `notas_por_oferta` no documento homônimo. Chave: ID conhecido da oferta + ingresso + semestre + grupo + reserva. ID de referência único, escala de boletim por edição ou exercício comunitário de 2025, usos compatíveis, fonte autorizada, string decimal canônica 0–100, preservada sem arredondar. No v1 a edição ausente segue a convenção documentada ingresso menos um; edição explícita divergente bloqueia. | 1 exige autorização individual e chave exata. 2–9 nunca saem. Faixa ≥10 exige `estabilidade_validada: true` **e** `protecao_validada: true` (revisão contra reconstrução, feita fora do site). Sem autorização de extremo, a faixa não informa menor nota. Com zero relatos ou recorte sem vínculo publicável, não se cria nota. Fonte sem permissão não é consumida. |
| Agenda e conteúdo | P2 `eventos.json`: período, precisão, status, fonte e prazos relativos. Recursos, canais, depoimentos e impacto seguem revisão editorial separada. | Calendário não inventa dia. Formulário, métricas, consentimento, preços ou arquivos originais não fazem parte deste suplemento. |

O adaptador não cria fonte ou escala equivalente por semelhança de números.
O P2 completo incorpora o retrato de regras e dos índices usados pelo build.
Só suas referências por oferta podem ser suplementadas no mesmo build, com
fontes publicáveis explícitas. Exigir que o restante coincida com o manifesto
embarcado evita servir uma regra antiga com um catálogo ou trajetória novos.

## Ensaio offline, sem escrita do servidor

1. Em ambiente local Linux com as dependências da aplicação, escolha uma
   **pasta nova e privada**, fora de `static`, acessível a todos os workers.
   Use lotes **já curados e liberados**. Não coloque dados brutos nesse diretório.
2. Na raiz do projeto, prepare a versão: `python -m pesquisa.selecionar_lote /caminho/versoes-preview --preparar /caminho/lote-curado`.
   Só os arquivos permitidos são copiados para um diretório temporário. O leitor
   valida a cópia, preserva o snapshot anterior e troca `ativo.json` por rename
   atômico no mesmo filesystem. Escritores locais usam lock. Repetir o mesmo
   candidato é idempotente. O comando imprime o digest, nunca a nota.
3. Inicie a aplicação **local** com `PROVAO_LOTE_PUBLICO=/caminho/versoes-preview`.
   O seletor é lido uma vez por requisição; workers não misturam versões na
   resposta. A pasta imutável do formato antigo ainda funciona, sem promoção a quente.
4. Reverter: `python -m pesquisa.selecionar_lote /caminho/versoes-preview --reverter`.
   A primeira promoção pode voltar ao P2 embarcado. Se a versão selecionada
   não puder ser lida por um novo worker, ele tenta a anterior; se ambas falharem,
   mostra o núcleo embarcado sem a referência opcional. Preparar outro lote
   durante essa recuperação mantém como reversão o último lote **válido**,
   não o apontamento que já falhou. Não editar snapshots.
5. Reproduzir com `python -m unittest discover -s tests -p test_lote_atomico.py -v`.
   Os exemplos são locais, sintéticos, sem logs pessoais e sem banco. Os testes
   verificam recortes e retorno pela ficha e pela calculadora Flask, sem JS.

Isto não é uma autorização de publicação nem uma migração de banco. O procedimento
requer filesystem com rename atômico; hosts com discos isolados precisam receber
o mesmo snapshot e seleção por um processo coordenado de release.
