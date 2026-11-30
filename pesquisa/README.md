# Atualização da pesquisa do Meu Provão

Na raiz do repositório, use Python com pandas e beautifulsoup4 para a preparação offline. O servidor usa apenas agregados. Os arquivos de alunos e os PDFs nominais devem ficar fora do Git.

- Catálogo e dicionário: https://dados.educacao.sp.gov.br/dataset/microdados-de-alunos-do-sistema-de-avalia%C3%A7%C3%A3o-de-rendimento-escolar-do-estado-de-s%C3%A3o-paulo . Edições processadas em 30/11/2026: sufixos 2023_3.zip, 2024_5.zip e 2025_9.zip. Para cada arquivo execute: python pesquisa/microdados.py ANO arquivo.zip > resultado.json. Confira se as três séries têm distribuição e substitua static/pesquisa/ANO.json.
- Concorrência: baixe https://alunoon.com.br/provao/ e execute python pesquisa/concorrencia.py pagina.html > ofertas.json. O importador compara três totais da página e confere todas as somas por opção. A página atribui a base à Vunesp. Não foi identificada uma exportação pública idêntica no portal oficial.
- Convocações: pesquisa/fontes-chamadas.txt lista os PDFs da seleção 2025 na ordem: segundo semestre (1 a 3), primeiro semestre (1 a 6). Converta cada um com pdftotext -layout e execute python pesquisa/chamadas.py SEMESTRE CHAMADA arquivo.txt. Concatene os resultados após o cabeçalho do CSV. Os nomes dos cursos usam a primeira linha do PDF e podem estar abreviados. A chave institucional é instituição + código. Uma convocação equivale a uma ocorrência em lista, inclusive em chamadas posteriores. As listas consultadas não informam classificação ordinal ou nota.
- Publicação: confira frequências, cobertura e diferenças contra a versão anterior, teste a rota /analises e o download dos agregados. As edições têm regras e composições diferentes. As tabelas não identificam causas de diferenças nem probabilidades individuais de ingresso.

## Interpretação dos recortes

A sequência de cobertura conta registros da série, registros com presença nos dois dias, registros que também têm status_nota = 1 e registros com dez acertos preenchidos. As contagens de disciplina informam a disponibilidade do percentual entre os registros selecionados. A redação usa apenas a terceira série, na unidade numérica do CSV, inclusive zeros preenchidos. O percentil 50 é o menor valor cuja frequência acumulada alcança 50%. As distribuições descrevem cada edição e série separadamente.

A comparação de preferência usa duas razões por oferta: soma das quatro opções dividida pelas vagas e primeiras opções divididas pelas mesmas vagas. Os postos abrangem a lista completa de ofertas com vagas positivas, atribuindo a mesma posição a empates. Os destaques usam a diferença absoluta entre postos. Chamadas posteriores contam ocorrências a partir da segunda lista de cada semestre.

### Transições entre séries e cenários

Execute `python pesquisa/validar_projecoes.py 2023.zip 2024.zip 2025.zip` para gerar `static/pesquisa/transicoes.json`. O pareamento usa identificador anonimizado presente uma única vez entre os registros elegíveis de cada ano, avanço de uma série e acertos completos. Não incorpora alunos sem correspondência. Treino: 2023–24. Avaliação temporal: 2024–25. Comparamos a regressão linear com a repetição dos acertos e calculamos viés como previsto menos observado. Por faixa de dez acertos iniciais, publicamos a mediana e os percentis empíricos 10 e 90 do ano seguinte, com pelo menos 100 pares em cada período. A interface mostra a cobertura efetiva da faixa no teste. As diferenças entre edições incluem composição e dificuldade das provas. Os intervalos descrevem acertos na transição de uma série; não estimam ingresso nem incerteza do número único oficial. Os insumos individuais não saem da preparação offline.

### Correspondência e relatos

Para reconstruir os vínculos, processe com `pesquisa/vinculos.py` os seis arquivos de texto da primeira à sexta chamada do primeiro semestre de ingresso 2026, gerados com `pdftotext -layout`. Verifica curso, cidade, unidade e turno da Unesp, exigindo uma única oferta e um único código nas fontes comparadas. O vínculo relaciona a mesma formação em duas edições, sem transferir vagas, regras ou classificações entre elas. As demais fichas permitem busca exploratória por nome.

Os novos relatos usam as colunas preexistentes do formulário. O par instituição/curso da oferta inclui local, campus e turno. Registros históricos sem esses discriminadores continuam disponíveis na busca geral. Período desconhecido permanece nulo. Só o número informado pelo contribuinte como confirmado no boletim entra como nota de aprovado. A publicação de relatos depende das permissões já configuradas no Supabase. O aplicativo não executa migrações.

### Medir o uso

Nos logs da aplicação, conte os eventos de ficha aberta (com/sem histórico), busca de ofertas ou relatos (com/sem resultado) e envio de relato (confirmado/erro). Eles medem operações, não pessoas únicas. Para calcular taxas, use o mesmo período e denominador. A conclusão de uma tarefa por um estudante deve ser verificada em sessão de uso observada. A cobertura do catálogo é o número de ofertas com vínculo confirmado dividido pelo total de ofertas na edição.
