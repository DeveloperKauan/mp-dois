# B04 • Vagas iniciais por grupo, seleção de 2026

**Histórico b04.1 (publicado no PR #29).** Para o candidato atualizado, veja a revisão b04.2 abaixo. 925 ofertas oficiais, 10.675 vagas de **ingresso em 2027/1**. Em 904 ofertas do catálogo, o vínculo é unívoco nos dois sentidos e o total confere (10.407 vagas); 21 ficam sem desdobramento público (268 vagas). Não preencher desconhecido com zero. Não confundir esta seleção com a prova de 2025 e as chamadas para 2026.

## Reproduzir

1. Baixar a [retificação do edital 10/2026, de 29/09/2026](https://stcdndev.blob.core.windows.net/lib/SEED2602/SEED2602---RETIFICAO-DO-EDITAL-N-10_2026-de-04-de-agosto-0f622681333c4cacaafe443228b87469.pdf) do [projeto Vunesp](https://www.vunesp.com.br/SEED2602). SHA-256: `639a62596c5b91f952f0360688e0b9ab9f5c019cc26c14c4645ed06d6c4f3b66`. A capa substitui os anexos VIII a XII. Alguns cabeçalhos dizem “2026-1”; os itens 6.2.1–2 do edital original (SHA `6c6337c983c676f801afdab906d987be2792f308b92aeeb516ca05de82b921a1`) e o anexo da Fatec identificam o ingresso do primeiro semestre de 2027. Não misturar o quadro da Univesp para o segundo semestre.
2. O catálogo da base já contém o retrato do [Aluno ON](https://alunoon.com.br/provao/), que atribui a informação à Vunesp: 28/11/2026, 14h40. Reprodução independente do HTML (SHA `6d8327d1100947ca64f6440fbc3f028a6371fa2547f33a500e93677180186f15`) com `python pesquisa/concorrencia.py snapshot.html`: mesmo JSON byte a byte (`4d1e5584f9986b8ba403e3fbc82fd163afe440c21c0faa17c06d667bcf245adb`). O extrator confere as quatro opções de cada linha e os totais: **925 ofertas, 10.675 vagas, 1.063.217 escolhas**. O HTML público pode mudar; nesse caso não usá-lo como reprodução deste retrato.
3. Python 3.12 e `PyMuPDF==1.26.6` em ambiente de **pesquisa**; para o passo opcional do HTML, `beautifulsoup4==4.15.0`. Nenhuma dependência nova no servidor.

```sh
python pesquisa/vagas_grupo.py retificacao.pdf static/pesquisa/ofertas.json /tmp/ponte-nova.json
MP_VAGAS_PDF="$PWD/retificacao.pdf" python -m unittest discover -s tests -p test_vagas_grupo.py -v
```

Na revisão histórica `b04.1`, a saída tinha SHA-256 `6e5e0eb991873c616405d672bb8cbea7d36d8eb65c0c113bc1a2d75330bb2205`. Usar saída inexistente; não substituir lote ativo. O programa recusa outro hash de entrada, código repetido, célula ou subtotal inválido e totais divergentes. As linhas são reconstruídas pelas células físicas (inclusive quebras), não por proximidade do texto ao código. Código é **texto**, inclusive zeros iniciais. Os campos originais da retificação e a página física ficam em `oficiais`. O ID público existente continua sendo o hash de local/campus/curso/turno, **sem normalizar**; o catálogo de escolhas conserva os rótulos originais.

## Cobertura e decisão por oferta

| Instituição | Quadro oficial (ofertas / vagas) | Vínculos confirmados / vagas | A conferir |
|---|---:|---:|---:|
| USP | 173 / 1.500 | 161 / 1.367 | 12 |
| Unesp | 166 / 929 | 166 / 929 | 0 |
| Unicamp | 58 / 326 | 58 / 326 | 0 |
| Fatec | 528 / 7.920 | 519 / 7.785 | 9 |

**Identidade, depois quantidade.** Curso, turno completo, instituição e localidade precisam corresponder; cada instituição tem sua própria estrutura de unidade. Para comparar texto, normalizam-se acentos, caixa, aspas, travessões, espaços e quebras; preservam-se palavras, ordinais, turno composto e ordem. Não há busca aproximada, desempate por quantidade de vagas, nem transferência por código de outro ano.

- Unesp (166): município e nome de unidade completos. Unicamp (58): município, campus público e unidade composta (local/unidade/campus) no turno.
- USP (161): sigla da unidade no turno, município e campus. Butantã, Leste/EACH, Piracicaba/ESALQ, Lorena/EEL e Pirassununga/FZEA usam o mapa explícito do gerador. Os demais aceitos são coincidências diretas do município e campus. Não transformar campus composto da capital em um campus simples.
- Fatec (519): 193 sem alias; 275 com patrono; 17 com complemento municipal de bairro/região; 34 com ambos. Só se retira patrono entre aspas e a forma completa explicitamente conferida da Baixada Santista. Não abreviar bairros/unidades para “São Paulo”. Não usar unidade com nome apenas parecido.
- O JSON distingue `exato` (identidade sob as regras acima, em relação 1:1, com total conciliado), `ambiguo` (há um curso, mas falta comprovar algum campo, existe colisão ou o total conflita) e `ausente` (nenhum curso de mesmo nome na instituição). Aqui foram **904 / 21 / 0**. Só o primeiro recebe código. A regra fica junto de cada vínculo; não são 904 revisões humanas. Casos abaixo foram confrontados individualmente com as células do PDF.

**Os 21 sem vínculo, agrupados por divergência** (IDs públicos, para repetir a conferência):
- USP, localidade “Butantã/Quadrilátero Saúde” contra campus único (4): `3eb196eb3ca0aec9`, `18dc5e122989ab2b`, `76a6595ed9768bfc`, `f145917b66498242`.
- USP, “Quadrilátero Saúde/Direito” contra Quadrilátero da Saúde ou Largo São Francisco (7): `1fea96b5c924fedc`, `76d20da4b4cbef66`, `29ab5a4c09e68f8b`, `6b5cff63265a3c56`, `54f8274501b82d1e`, `a7eba20b4a7edfa2`, `864dfe15ebf6bd71`.
- USP, Ciências Biológicas ESALQ com parêntese não fechado no título extraído (1): `76aadaf3e5343375`. Não flexibilizar globalmente.
- Fatec, cidade “Moji Mirim” no catálogo e “Mogi Mirim” no quadro (7): `3422555912dd8c4d`, `14551056dcdf84e3`, `3885b3f2011ab887`, `83e32544db1a2200`, `f5d036da5d9f3301`, `1090f3ec493c7aa6`, `4de1d6640beaa910`.
- Fatec, unidade específica “Barueri – InovaSaúde” contra “Fatec Barueri” (2): `9c22090c6a869f08`, `6f311c6eef99593f`. Não remover sufixo de unidade como se fosse patrono.

## O que pode chegar à ficha

No quadro oficial, EP A/B/C + PPI A/B/C recompõem cada oferta. Soma dos dois blocos por grupo em todo o quadro: A **6.776**, B **1.565**, C **2.334**. São **vagas iniciais**, não convocações, notas, remanejamento ou chance. Para quem informou grupo e reserva, priorizar a célula correspondente. Sem reserva, mostrar as duas células nomeadas; se somadas, identificar “EP + PPI”, nunca como vagas a que qualquer pessoa do grupo obrigatoriamente concorre. Com vínculo ambíguo/ausente, mostrar “não há vagas confirmadas para este recorte”.

| Caso verificado | Código; página física do PDF | EP A/B/C | PPI A/B/C |
|---|---|---|---|
| Medicina, USP Bauru/FMBRU, integral | 24010/0; 6 | 3/1/1 | 2/1/1 |
| Enfermagem, Unesp Botucatu, integral | 51; 10 | 1/0/1 | 1/0/0 |
| Medicina Veterinária, Unesp Botucatu, integral | 135; 10 | 2/1/1 | 1/0/1 |
| ADS, Fatec Americana, manhã | 0040481; 97 | 10/2/3 | 0/0/0 |
| ADS, Fatec Americana, 1º–4º tarde, 5º–6º noite | 0040482; 97 | 10/2/3 | 0/0/0 |

Em Medicina/Bauru (`6a1ee0bdb1bc744f`), quem escolheu grupo B vê **1 EP e 1 PPI**. No Aluno ON há 702 primeiras, 590 segundas, 684 terceiras e 610 quartas escolhas. Para *todos os grupos*, 702/9 = 78 primeiras por vaga; 2.586/9 ≈ 287,3 escolhas por vaga. Não são candidatos únicos. **Não há numerador por grupo/reserva**; nunca dividir 702 ou 2.586 pelas vagas do aluno. Sem denominador positivo ou sem numerador compatível, não calcular.

Separadamente, para **prova 2025, ingresso 2026/1**, a ponte histórica de Bauru já conferida entre fontes dá 9, 1 e 0 ocorrências nas chamadas 1–3 da [Vunesp](fontes-chamadas.txt), depois 1, 0 e 0 nas listas 4–6 do [acervo Fuvest](https://www.fuvest.br/acervo-provao-paulista/). As listas Fuvest não informam grupo. Zero aqui requer lista completa coberta e identidade verificada. Sem ponte histórica ou em outro semestre, **não extrapolar**. As listas Vunesp incluem também chamadas de outras instituições/semestres; não somar as duas séries como se fossem matrículas. Nenhum vínculo desta pesquisa autoriza por si só reaproveitar códigos entre anos.

## Integração reproduzível no P2

O extrato do PDF e a ponte completa continuam offline. A partir do P2 anterior
(`p2-2026-12-01-bd0d9321a143d135`, catálogo de SHA-256
`a8a0c83be09854a3565abfe5a18d1c677a1eba700accad544929247b5ac25f50`):

```sh
python pesquisa/integrar_vagas_p2.py CAMINHO_P2_BASE /tmp/ponte-nova.json /tmp/candidato-b04
```

O caminho base deve ter `catalogo.json` e `manifesto.json`, com o respectivo
`ofertas.json` no diretório imediatamente acima. O comando cria somente
`catalogo.json` e `manifesto.json` em um diretório novo. O gerador P2 de relatos
continua intacto. Não é preciso acessar a planilha original nem instalar o
extrator de PDF no servidor para aplicar esta etapa.

O candidato é `p2-2026-12-01-e112ac0ee7a4b635`, com SHA-256 do catálogo
`316cf46a61d709c03b765e5637d911295f1c429c9284772d0bb9ee81713bf087`.
O manifesto mantém o retrato do Aluno ON, os outros hashes e a versão anterior,
junto do hash da ponte e da retificação. A lista antiga é ampliada apenas para
os vínculos unívocos; o total oficial/conciliado e os ausentes são publicados
como metadados de cobertura. EP e PPI são os nomes das colunas da retificação,
inclusive quando todos os seus valores são zero; não definem elegibilidade.

## Revisão b04.2: 20 vínculos adicionais

Mesmo PDF, mesmo retrato, mesmos critérios de relação 1:1 e mesmo total oficial.
Os comandos acima, no código atualizado para `b04.2`, reproduzem a ponte SHA-256
`a5606bab9f55f241d1165d06d42ecb1fdaa193c99a1e7a6ef8470483adb13171` e,
a partir do mesmo P2 anterior à integração B04, o lote candidato
`p2-2026-12-01-3aedc2f71435e61d`. SHA-256 do catálogo:
`63f29b61825c4557c5823b3a6fa2adeedd16a0f86636d99128605f27eb13b5fd`.
São **924 de 925 ofertas, 10.671 de 10.675 vagas**. Nenhuma das 904
alocações previamente publicadas foi alterada.

- **USP, São Paulo (10):** [Júpiter Web da Faculdade de Medicina](https://uspdigital.usp.br/jupiterweb/jupCursoLista?codcg=5&tipo=N)
  identifica Fisioterapia, Fonoaudiologia, Terapia Ocupacional e Medicina
  no Quadrilátero da Saúde. A [USP explica a denominação administrativa
  Quadrilátero da Saúde/Direito](https://www5.usp.br/institucional/a-usp/historia/linha-do-tempo/campi/sao-paulo/);
  o [guia oficial](https://fm.usp.br/fmusp/conteudo/guia_localizacao_FMUSP_web_21_12_2020.pdf#page=11)
  e a [Faculdade de Direito](https://www.direito.usp.br/) distinguem FM, FSP,
  EE e o Largo São Francisco. Compara-se turno completo e sigla da unidade;
  não se equiparam todos os campi da capital.
- **USP, ESALQ (1):** a célula oficial do código `11070/4` omite apenas o
  parêntese final. A [página do curso da ESALQ](https://www.esalq.usp.br/graduacao/cursos/ciencias-biologicas/)
  confirma a denominação e o período noturno. Ajuste restrito a esse código.
- **Fatec Mogi Mirim (7):** o retrato informa “Moji Mirim” para a cidade,
  mas já traz “Fatec Mogi Mirim” como campus. O
  [Centro Paula Souza](https://www.cps.sp.gov.br/fatecs/fatec-mogi-mirim-arthur-de-azevedo/)
  confirma a unidade e os cursos. Turnos distintos de ADS seguem distintos.
- **Fatec Barueri (2):** os dois cursos noturnos dos códigos `3191733`
  e `3191823` pertencem à [InovaSaúde](https://www.cps.sp.gov.br/fatecs/fatec-barueri-inovasaude/),
  não à [outra unidade de Barueri](https://www.cps.sp.gov.br/municipios/barueri/).
  O vínculo é restrito a curso, turno e códigos, sem equiparar os campi.

**Mantido sem vínculo:** Física Médica, USP São Paulo (`f145917b66498242`,
4 vagas totais). O [curso é conjunto IF/FM](https://portal.if.usp.br/cg/fisica-medica),
o edital indica campus composto e o catálogo rotula apenas Butantã. A ficha
continua sem divisão confirmada, não mostra zero como substituto. Não foi
alterada nenhuma nota, chamada, escolha por vaga ou configuração de coleta.

## Revisão b04.3: Física Médica, USP IF/FM

A exceção vale apenas para o código USP `66001/4`, noturno, São Paulo,
curso conjunto IF/FM. O [Júpiter Web](https://uspdigital.usp.br/jupiterweb/listarGradeCurricular?codcg=66&codcur=66001&codhab=4&tipo=N)
registra o curso na Cidade Universitária e a [FMUSP](https://www.fm.usp.br/graduacao/curso-de-graduacao-em-fisica-medica---if-e-fm-da-universidade-de-sao-paulo/curso-de-graduacao-em-fisica-medica)
explica que há aulas na Cidade Universitária e em Pinheiros. Isso sustenta
a correspondência específica entre “USP Butantã” no retrato do Aluno ON
e “Butantã/Quadrilátero Saúde” no Anexo VIII (p. 5). Ribeirão Preto tem
outra oferta, integral, código `59041/0`. Nenhuma equivalência geral de campi.

São quatro vagas iniciais: EP A/B/C = 1/0/1 e PPI A/B/C = 1/0/1.
As contagens gerais de 49 primeiras opções e 213 escolhas não mudam e
não são divididas por vagas de um grupo. Todas as 924 alocações anteriores
permanecem idênticas. O novo vínculo fecha **925 de 925 ofertas e 10.675 de 10.675 vagas**.

Os mesmos comandos reproduzem a ponte
`7912305b8984d20be3b8f49e17d99588ba080132b1f8ea4a907960050664c3e6`
e o lote `p2-2026-12-01-548528f19d8b7d3e` (catálogo SHA-256
`73b26d80ddce58e08eb4630fad5ce6da343a7075b529437de17815385869d07c`).
