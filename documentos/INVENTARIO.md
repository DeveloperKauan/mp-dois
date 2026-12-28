# O que existe no site

Atualizado em 28/12/2026. O visual está em [SISTEMA-VISUAL.md](SISTEMA-VISUAL.md).

## Páginas

| Endereço | A pergunta que responde | Para onde leva |
| --- | --- | --- |
| `/` | O que é o Meu Provão e o que tem no cursinho? Na ordem: capa, atalhos (`#vestibulares`), o projeto (`#projeto`), o boleto (`#simulador`), os cursos (`#cursos`), as datas (`#prazos`) e as dúvidas (`#monitoria`). | Carteirinha da turma, calculadora, cursos, datas |
| `/inicio` | Em que pé eu estou? Curso escolhido, nota, próxima data e cursos salvos (`#salvos`). | Calculadora, página do curso, monitoria |
| `/cursos-e-vagas` | Quanta gente quer cada vaga? Busca, régua da disputa e como ler o número (`#como-ler`). | Página do curso |
| `/cursos-e-vagas?aba=chamadas` | Quantos foram chamados em 2026? | Página do curso |
| `/ofertas/2026/<código>` | Como é a disputa deste curso, neste campus e turno? Pessoas por vaga, vagas e chamados por grupo (`#meu-grupo`), notas relatadas (`#notas`), chamados em 2026 e o mesmo curso em outros lugares. | Mensagem pronta para a monitoria |
| `/calculadora` | Quanto deve dar a minha nota, matéria por matéria? No menu, é a Estimativa. | Página do curso, comparação, monitoria |
| `/analises` | Fui bem? Acertos com a turma toda ou nota do boletim com quem passou (`#boletim`). | Datas, treino, monitoria |
| `/analises/30-acertos-em-2025` | O que significam 30 acertos na 3ª série de 2025? | Comparação e planilha com as contagens |
| `/estudar` | Por onde começo? Quatro rodadas de quatro questões, com correção na hora. | Provas, redação, monitoria |
| `/estudar/provas` | Cadê a minha prova e o gabarito? Achar o caderno pelo código do rodapé e somar os dois dias. | Comparação |
| `/estudar/redacao` | Como escrevo a redação do Provão? O texto fica no aparelho. | Monitoria |
| `/estudar/edital` | Quais são as regras? Pesos, grupos, mínimo, listas e a diferença para Fuvest e Enem (`#vestibulares`). | Datas, calculadora |
| `/prepara` | Quanto tempo eu tenho hoje? Monta o plano da semana e traz um diagnóstico para professores. | Treino |
| `/novidades` | O que abriu e o que mudou nos vestibulares paulistas? | Fonte oficial de cada notícia |
| `/agenda` | O que acontece até a matrícula e o que eu faço em cada caso (`#o-que-fazer`)? | Área do Estudante, matrícula, monitoria |
| `/monitoria` | O que tem no cursinho (`#aulas`, `#questoes`, `#redacao`, `#duvidas`, `#curso`, `#matricula`), como começar (`#mensagem`) e com quem falar (`#contatos`)? | Carteirinha da turma, Instagram, Vunesp |
| `/sobre` | Quem faz o site e de onde vêm os números (`#fontes`)? | Instagram, monitoria |
| `/formulario` | Relato de nota. A coleta está **pausada**: religar envolve dados de menores e é decisão do Kauan. | Monitoria |

O mapa do site (`/sitemap.xml`) lista essas páginas públicas e as 925 páginas de curso. Endereço com busca, filtro ou escolha de alguém recebe `noindex`.

## Endereços antigos

| Endereço | Onde o assunto está hoje |
| --- | --- |
| `/simular`, `/planejar` | `/calculadora` |
| `/nota-final`, `/simular?modo=boletim` | `/analises#boletim` |
| `/meu-resultado`, `/desempenho` | `/analises` |
| `/salvos` | `/inicio#salvos`. Com `?ids=`, mostra a lista dos cursos pedidos. |
| `/dados` | `/sobre#fontes` |
| `/links`, `/estudar/apoio` | `/monitoria` |
| `/blog`, `/estudar/leituras` | `/cursos-e-vagas#como-ler` |
| `/vestibulares`, `/estudar/vestibulares` | `/estudar/edital#vestibulares` |
| `/guias`, `/guia-do-provao` | `/estudar` |
| `/cartilhas`, `/biblioteca` | `/estudar/provas` |
| `/redacoes`, `/visualizador_pdf` | `/estudar/redacao`, `/estudar/edital` |
| `/provao-2026` | `/agenda`. Com `?baixar=ingresso.ics`, baixa o calendário. |
| `/chamadas-anteriores`, `/analises?aba=chamadas` | `/cursos-e-vagas?aba=chamadas` |
| `/?explorar=1`, `/?q=…`, `/?curso=…` | `/cursos-e-vagas` ou a página do curso, com os filtros |

`tests/test_paginas.py` confere todos eles e todos os links e âncoras entre as páginas.

## Serviços

| Endereço | Função |
| --- | --- |
| POST `/api/catalogo` | Sugestões de curso enquanto a pessoa digita |
| GET `/cursos-e-vagas/mapa.json` | Os cursos para a lista e a régua, sem recarregar a página |
| GET `/ofertas/2026/<código>/vaga` | O desenho da disputa de um curso |
| POST `/prepara/corrigir` | Correção de uma questão do treino |
| POST `/eventos/monitoria` | Conta convites vistos e abertos por origem. Não diz quem entrou. |
| GET `/redacao/listar` | Redações marcadas como públicas. Depende do Supabase. |
| POST `/redacao/enviar` e irmãs | Pausadas: respondem 503 |
| `/search_supabase`, `/api/ofertas/<código>/relatos` | Aposentadas: respondem 410, sem dado individual |
| `/get_*` | Listas para clientes antigos. A busca atual não usa. |

## O que é pessoal

Notas e acertos vão no corpo do POST ou nem saem do aparelho. Nunca entram no endereço, não são guardados e a resposta tem `private, no-store`, `noindex` e `no-referrer`. Curso escolhido, cursos salvos, progresso e a nota que a pessoa pede para lembrar ficam no navegador dela, com um botão para apagar tudo no rodapé ("Dados neste aparelho").

Os dados públicos são preparados fora do servidor: [fontes e reprodução](../pesquisa/README.md), [pacote P2 e limites](../pesquisa/PACOTE-P2.md) e [validação das projeções](../pesquisa/VALIDACAO.md).
