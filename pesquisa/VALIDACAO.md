# O que as projeções acertaram no teste temporal

As projeções de acertos são referências históricas, não probabilidades de ingresso. Os dados deste teste são da Seduc-SP, com pares do mesmo aluno que compareceu aos dois dias de cada edição, tem `status_nota=1`, os dez campos de acertos preenchidos e aparece uma única vez no recorte de cada arquivo. O aluno precisa ter avançado uma série. Essa seleção não representa necessariamente quem faltou ou não tem registro correspondente.

## Prova seguinte

Reproduza com os ZIPs do catálogo (confira `sha256.txt`):

```sh
python pesquisa/comparar_modelos.py 2023_3.zip 2024_5.zip 2025_9.zip
python pesquisa/comparar_faixas.py 2023_3.zip 2024_5.zip 2025_9.zip
```

Os modelos usam 2023→2024 para ajuste; 2024→2025 é avaliação temporal, sem usar os desfechos de 2025 para escolher a janela ou aprender pesos ou margens. A comparação pontual usa o mesmo conjunto de acertos iniciais com suporte para os quatro modelos. Os erros abaixo estão em número de questões, não em pontos da nota oficial:

| Transição | Pares no teste | Mediana entre acertos parecidos | Mediana global | Repetir total | Regressão linear |
|---|---:|---:|---:|---:|---:|
| 1ª → 2ª | 313.703 | 8,10 | 11,02 | 7,59 | 8,09 |
| 2ª → 3ª | 275.026 | 6,59 | 10,30 | 7,25 | 6,66 |

Cada coluna de modelo reporta erro absoluto médio. Para a mediana por acertos próximos, o viés médio (previsão menos observado) foi −6,51 e −1,99 questões, respectivamente. A alternativa com acertos próximos perdeu para repetir o total na primeira transição, mas ganhou na segunda. A mudança de dificuldade é uma possibilidade; os pares não identificam suas causas.

Na avaliação de faixas, separamos por hash três partes no treino: 60% para ajuste inicial, 20% para escolher a janela e 20% reservados para calibração. Reajustamos com os primeiros 80% e calculamos duas margens na reserva: alargar a faixa de percentis locais 10–90 e formar uma faixa ao redor da pontuação anterior. Referência e alternativas são comparadas no mesmo suporte do teste. O suporte de calibração não depende do teste.

| Transição | Faixa atual: cobertura e largura média | Faixa local com margem: cobertura e largura | Repetir com margem: cobertura e largura |
|---|---:|---:|---:|
| 1ª → 2ª | 61,24% / 14,87 acertos | 61,05% / 14,81 acertos | 66,45% / 16 acertos |
| 2ª → 3ª | 74,22% / 16,33 acertos | 74,32% / 16,36 acertos | 74,20% / 18 acertos |

A margem local ficou em zero nas duas transições. A alternativa de repetir foi calibrada em ±8 ou ±9 acertos. Nenhuma alcançou 80% no teste; não se deve promover uma delas como faixa calibrada para 2026 com base nisso. Não há estudantes em comum entre treino e teste dentro de cada transição (a mesma pessoa não pode estar simultaneamente nas duas séries em 2024 após as regras de deduplicação). Há 239.521 alunos comuns entre treino da transição 1ª→2ª e teste da 2ª→3ª; trate os dois resultados separadamente, sem supor independência entre as transições.

Exemplo com 30 acertos na prova anterior: na 1ª→2ª, a faixa 20–36 incluiu 5.242 de 9.015 pares de teste com 30 acertos (58,15%). Na 2ª→3ª, a faixa 23–40 incluiu 6.827 de 9.452 (72,23%). As faixas foram construídas com vizinhança da pontuação no treino, mas esse percentual usa o total inicial exato no teste.

## Próximas pesquisas

- **Próxima prova.** Mantenha o resultado como comparação histórica. Antes de abrir futuros microdados, congele o protocolo de teste em uma nova edição. Compare com repetir os acertos e com a mediana global. Relate erro absoluto, viés, cobertura, tamanho e largura da faixa, por transição e faixa de acertos. Se quiser realmente melhorar a previsão, teste incluir habilidades por área e trajetória anterior; compare com a opção simples usando exatamente as mesmas pessoas e sem cruzar alunos entre treino e teste do mesmo modelo.
- **Meta de estudo.** Hoje já é possível dizer quantos acertos separam a pontuação de um aluno de um referencial histórico (como a mediana da série). A distância não estima progresso nem acesso a uma vaga; serve para escolher um alvo de estudo. Verifique se série, edição e escala dos acertos correspondem.
- **Escolha de curso.** A comparação entre primeiras opções e todas as opções ajuda a entender preferência, e chamadas oficiais mostram até onde a lista consultada chegou. Nem a razão escolhas/vaga nem o número de convocações estima chance de aprovação. Um modelo prospectivo de ingresso precisaria da população elegível, com aprovados e não aprovados, incluindo edição, grupo, curso/campus/turno, escolhas, notas oficiais e resultado de cada chamada. Convocação e matrícula são desfechos diferentes. Mantenha essa pesquisa offline e publique apenas agregados.
