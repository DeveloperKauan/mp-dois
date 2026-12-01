# P2: dados para integração no Work

**Base:** `891f3057722c6099862b1e1643b125987909b1dd`. Este lote não altera a aplicação Flask, a interface, a produção, as planilhas, o CSV anterior nem as URLs atuais. A versão candidata só passa a ser usada quando a aplicação consumir o contrato. Leia `static/pesquisa/p2/manifesto.json` e valide seus hashes antes de adotar a versão; os arquivos fora da pasta apontados com `../` já estão no mesmo diretório de dados.

## Leitura pelo Work

| Artefato | Leitura recomendada |
|---|---|
| `regras.json` | Usar apenas `comunitaria_historica_2025_v1` para cálculo histórico 15/25/35/25. As regras do edital são informativas: acertos brutos não bastam para a nota oficial. Regular 2026, EJA 2026 e as coortes previstas para 2028 são contextos diferentes. Especificidades não mapeadas ficam sem fórmula, não usam pesos emprestados. |
| `trajetorias.json` | Para I=55, a referência de aprovados integra a banda 50–60, n=52, medianas II=54 e III=68. São relatos com as três etapas, redação e nota preenchidas, não pessoas únicas verificadas. A edição da etapa individual permanece desconhecida. Comparação Seduc usa população, escala, edição e cobertura próprias. |
| `projecao_conjunta.json` | **Artefato exploratório: não usar no produto.** A coorte Seduc pareada dá 239.521 trajetórias I/2023→II/2024→III/2025. Na avaliação interna de pessoas separadas, 46.381 de 48.017 ficaram no suporte comum. MAE 5,954 questões com I+II versus 6,303 com II exata (ganho de 0,349); P10–P90 cobriu 82,60% dentro do suporte comum, largura média de 18,04. Nem 40→55 nem 65→55 têm suporte suficiente. Não usar II sozinho como se tivesse usado as duas; mostrar referência univariada separadamente se cabível. Uma nova coorte completa e comparável é necessária para validar fora do tempo. |
| `catalogo.json` e `chamadas_fuvest.json` | A camada atual de ofertas permanece intacta. Combinar apenas pelo código + instituição + ingresso + semestre verificados. Fuvest, USP ingresso 2026/1: 288, 102 e 35 ocorrências nas listas 4–6. Bauru/FMBRU, USP 24010/0: Vunesp 9/1/0 nas listas 1–3; Fuvest 1/0/0 nas listas 4–6. As listas da Fuvest não trazem o grupo: não atribua a ocorrência da 4ª a A/B/C. Mesmo curso em 2027, ID público `6a1ee0bdb1bc744f`, tem **outras** vagas; a retificação foi transcrita para esse caso (EP A3/B1/C1; PPI A2/B1/C1). Não derivar concorrência por grupo do total Alunoon. Não generalizar a disponibilidade dessa linha para o restante do catálogo. |
| `referencias_oferta.json` | Nenhuma nota individual real disponível para publicação. `null` significa sem referência no recorte, não nota zero. A faixa geral de relatos não pertence à oferta. Mantenha a busca por outro campus como alternativa explícita, não transferência de uma nota. Notas e faixas para QA em `tests/fixtures/dados_p2.json` são totalmente fictícias e não podem aparecer em produção. |
| `eventos.json` | `precisao_inicio` distingue hora, dia e mês. Datas previstas não confirmam publicação. O recurso do gabarito depende da divulgação efetiva; não invente uma hora de fechamento. Semestre e ingresso nulos significam que a fonte não os fixa para aquela etapa. |

Use `fonte_id` e a versão do manifesto na devolutiva, preserve edição de prova e ano de ingresso distintos e guarde a precisão antes de arredondar. O histórico institucional é evidência de ocorrência, não classificação individual, nota de corte ou garantia.

## Reprodução

Use Python e as dependências de pesquisa já indicadas no README (NumPy/Pandas para Seduc) mais `pdftotext` para Fuvest. As fontes oficiais e os hashes previstos estão no repositório. A coorte conjunta exige os pares únicos já filtrados e uma partição estável por pessoa. O JSON de chamadas exige o hash e os totais dos três PDFs oficiais. Mantenha ZIPs, PDFs nominais e insumos de planilha em pasta restrita **fora do Git**. Nenhum insumo bruto deve ser carregado pelo servidor.

```sh
python pesquisa/projecao_conjunta.py 2023_3.zip 2024_5.zip 2025_9.zip > /tmp/projecao_conjunta.json
python pesquisa/chamadas_fuvest.py DIRETORIO_DOS_TRES_PDFS > /tmp/chamadas_fuvest.json
python pesquisa/gerar_pacote_p2.py /caminho/restrito/relatos-numericos.json /tmp/pacote-p2 \
  --retrato 2026-12-01 --gerado-em 2026-12-01T00:26:21+00:00
python -m unittest discover -s tests
```

A equipe com acesso à planilha curada recebe a trilha detalhada na auditoria P1. Para reproduzir os relatos, leia apenas I:M das abas `1º semestre` e `2º semestre` na ordem nota final/I/II/III/redação, com chaves pelos nomes das abas. Não inclua anexos, carimbos, respostas livres ou identificadores. Os filtros rejeitam texto e valores fora das escalas, preservam zero e deixam vazio como desconhecido. O denominador completo da trajetória é 126; 173 notas válidas pertencem a outra estatística. O agregado usa bandas I não sobrepostas, mínimo de 20 por banda, só medianas (não extremos), e supressão complementar quando o resíduo permitir reconstruir uma célula pequena.

Confirme byte a byte os arquivos candidatos antes de copiar para uma nova revisão; gere os dois extraídos oficiais antes do manifesto. Para reversão, volte para o último commit de dados compatível e o manifesto correspondente. Não deployar a partir deste PR de dados.
