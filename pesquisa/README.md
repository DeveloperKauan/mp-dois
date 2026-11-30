# Atualização da pesquisa do Meu Provão

Na raiz do repositório, use Python com pandas e beautifulsoup4 para a preparação offline. O servidor usa apenas agregados. Os arquivos de alunos e os PDFs nominais devem ficar fora do Git.

- Catálogo e dicionário: https://dados.educacao.sp.gov.br/dataset/microdados-de-alunos-do-sistema-de-avalia%C3%A7%C3%A3o-de-rendimento-escolar-do-estado-de-s%C3%A3o-paulo . Edições processadas em 30/11/2026: sufixos 2023_3.zip, 2024_5.zip e 2025_9.zip. Para cada arquivo execute: python pesquisa/microdados.py ANO arquivo.zip > resultado.json. Confira se as três séries têm distribuição e substitua static/pesquisa/ANO.json.
- Concorrência: baixe https://alunoon.com.br/provao/ e execute python pesquisa/concorrencia.py pagina.html > ofertas.json. O importador compara três totais da página e confere todas as somas por opção. A página atribui a base à Vunesp. Não foi identificada uma exportação pública idêntica no portal oficial.
- Convocações: pesquisa/fontes-chamadas.txt lista os PDFs da seleção 2025 na ordem: segundo semestre (1 a 3), primeiro semestre (1 a 6). Converta cada um com pdftotext -layout e execute python pesquisa/chamadas.py SEMESTRE CHAMADA arquivo.txt. Concatene os resultados após o cabeçalho do CSV. Os nomes dos cursos usam a primeira linha do PDF e podem estar abreviados. A chave institucional é instituição + código. Uma convocação equivale a uma ocorrência em lista, inclusive em chamadas posteriores. As listas consultadas não informam classificação ordinal ou nota.
- Publicação: confira frequências, cobertura e diferenças contra a versão anterior, teste a rota /analises e o download dos agregados. As edições têm regras e composições diferentes. As tabelas não identificam causas de diferenças nem probabilidades individuais de ingresso.

## Interpretação dos recortes

A sequência de cobertura conta registros da série, registros com presença nos dois dias, registros que também têm status_nota = 1 e registros com dez acertos preenchidos. As contagens de disciplina informam a disponibilidade do percentual entre os registros selecionados. A redação usa apenas a terceira série, na unidade numérica do CSV, inclusive zeros preenchidos. O percentil 50 é o menor valor cuja frequência acumulada alcança 50%. As distribuições descrevem cada edição e série separadamente.

A comparação de preferência usa duas razões por oferta: soma das quatro opções dividida pelas vagas e primeiras opções divididas pelas mesmas vagas. Os postos abrangem a lista completa de ofertas com vagas positivas, atribuindo a mesma posição a empates. Os destaques usam a diferença absoluta entre postos. Chamadas posteriores contam ocorrências a partir da segunda lista de cada semestre.
