# Sistema visual do Meu Provão

Para quem vai mexer em uma tela. O que já foi decidido, com o que a tela é montada e o que conferir antes de entregar.

## Para quem e para quê

Quem usa é um adolescente terminando a escola ou a mãe, o pai ou o responsável por ele, quase sempre no celular. Cada tela responde a uma pergunta dessa pessoa e mostra um próximo passo para a **monitoria**, que é o objetivo do site.

A monitoria é um **cursinho gratuito**: aulas, resolução de questões e apoio até a matrícula, com universitários voluntários. O grupo do WhatsApp é só a porta da turma, não o produto. Tem monitoria de todas as matérias. Os dias e horários são avisados no grupo, então o site diz isso e nunca publica um dia ou uma hora de aula.

## O que o Kauan já decidiu

- A parte de candidatos por vaga fica em destaque. Os links que circulam (`/?explorar=1…#cursos`, `/inicio#cursos`, `/cursos-e-vagas?…`, `/ofertas/2026/<código>`) não podem quebrar.
- A página anda sempre que a pessoa rola. Nada de tela presa contando história.
- Mascotes sem pernas e braços, todos derivados da nuvem facetada do logo.
- Nada de faixa vermelha comprida atravessando a tela, nem mascote como marcador de barra. Nota é anel ou medidor simples.
- Um mascote nunca cobre outro, nem texto, nem botão.
- Um convite só, com o mesmo nome no site inteiro: "Quero estudar de graça". Ele abre a carteirinha, e o botão do grupo só aparece no fim dela. Nada de link de WhatsApp espalhado pela página.
- A capa mostra o que tem no cursinho com ícone e movimento, e logo depois explica o que é o projeto.
- Os alunos contaram que era difícil achar os cursos e a estimativa da nota (28/12/2026). Por isso, no celular, a barra de baixo aparece desde a chegada, e os dois têm o mesmo nome em todo lugar (veja "Um nome para cada lugar").
- A página inicial está aprovada: as partes, a ordem e os textos ficam. Quando algo parece apertado no celular, espalhe o que já existe pela seção. Não tire partes nem crie blocos novos para isso (28/12/2026).
- Na página inicial, o que leva a outra página é um botão ou uma tira. Link sublinhado, só dentro de uma frase. O fim de uma parte também é desenhado: nada de fila de links, lista simples ou aviso em tom pastel (28/12/2026).
- Páginas parecidas ficam juntas. Antes de criar uma aba, veja se o assunto cabe em uma que existe.
- Informação simples ocupa pouco espaço. As medidas estão em "Do tamanho certo".
- O Prepara é outro projeto, com repositório e site próprios. Aqui ele só é apresentado, e só quando `PREPARA_URL` tem um endereço `https`. Diga só o que já existe lá, sem data e sem prometer tutor de inteligência artificial. Para não confundir: a monitoria tem gente e aula no grupo; no Prepara a pessoa estuda sozinha; e `/prepara`, neste site, é o plano da semana.
- O Duet publica notícias sozinho (`conteudo/LEIA-ME.md`). O resto do site só muda com a validação do Kauan.

## Cores e letras

| Nome | Cor | Onde |
| --- | --- | --- |
| `--pista` e `--vinho` | `#d90a0a`, `#8a0b0b` | Marca, ação principal e sola dos botões |
| `--papel`, `--areia`, `--rosado` | `#fffaf4`, `#f6ebdf`, `#fde9e3` | Fundos |
| `--tinta`, `--apagado` | `#1a1210`, `#6a5850` | Texto |
| `--raio` | `#f7b500` | O convite "Quero estudar de graça", a próxima data e a 1ª série |
| `--laranja` | `#ff511c` | A 2ª série e a dúvida |
| `--gramado` | `#1e7b4f` | Resposta certa |
| verde do WhatsApp | `#12804a` | Só no botão que abre o grupo |

No anel da nota, cada prova tem sempre a mesma cor: 1ª série amarela, 2ª laranja, 3ª vermelha e redação preta.

Títulos e números grandes usam Montserrat 900 itálica. O texto usa Plus Jakarta Sans. As duas são servidas pelo próprio site, com as licenças em `static/fontes`.

## Peças

| Peça | Arquivos | Para quê |
| --- | --- | --- |
| Base | `mp/base.css`, `mp/app.js`, `base.html` | Botões, abas, janelas, dobras, barra do celular, sugestões de curso, favoritos |
| Abas | `partes/abas.html` | As telas irmãs de cada parte do menu |
| Anel da nota | `partes/anel.html`, `mp/anel.css` | 100 pontos em uma volta, divididos pelo que cada prova vale |
| Matéria | `mp/raias.css`, `mp/raias.js` | O nome, o número e uma barra que se toca ou arrasta |
| Vaga | `partes/vaga.html`, `mp/vaga.css`, `mp/vaga.js` | A disputa em salas de 40 alunos. O desenho é pequeno e fica ao lado do número de pessoas por vaga |
| Convite | `estudar()` e `convite()` em `partes/monitoria.html` | O botão amarelo com o Nuno e a faixa vermelha no fim das páginas |
| Carteirinha | `partes/turma.html`, `mp/turma.css`, `mp/turma.js` | Dois toques viram a apresentação da pessoa, e no fim aparece a entrada na turma. Fica só no aparelho (`mp.turma.v1`) |
| Lousa | `giz.py`, `partes/lousa.html`, `mp/lousa.css`, `mp/lousa.js` | O giz da capa: uma aula, uma questão, uma redação e o caminho da matrícula, escritos traço por traço |
| Quadrinhos | `partes/quadrinhos.html`, `mp/quadrinhos.css` | O que é o projeto, em quatro cenas. A tira de baixo leva para "Quem somos" e fica só com o nome e uma linha. As datas da página inicial terminam em um quadrinho igual (`.ainda`), com as listas que ainda vêm |
| Folha do calendário | `.folhinha` em `mp/landing.css` | Uma data. A folha do dia anterior cai quando ela aparece. O tamanho sai de `--n` (o número) e `--aba` (a parte vermelha) |
| Tira | `partes/tira.html`, `mp/tira.css` | Uma linha inteira clicável, no traço dos quadrinhos: a cena, o nome com uma frase e a seta. É assim em "Quem somos", no Prepara e no fim dos cursos e das datas, na página inicial |
| Prepara | `partes/irmao.html`, `mp/irmao.css` | A tira do outro projeto, com o Miolo de fone e as cores de lá |
| Boleto | `partes/boleto.html`, `mp/boleto.css`, `mp/boleto.js` | Tudo o que tem no cursinho, a R$ 0,00. É brincadeira e precisa continuar parecendo uma: sem banco, sem número e sem código de pagamento |
| Figuras | `partes/figuras.html`, `mp/figuras.css` | Oito ícones grandes no traço do Nuno: aulas, questões, redação, dúvidas, provas, treino, plano e matrícula. Mexem uma vez quando aparecem |
| Mensagem pronta | `partes/monitoria.html`, `mp/levar.js` | Para quem já tem uma dúvida: monta a pergunta com o que a pessoa fez no site, copia e abre o grupo |
| Passos | `partes/trilha.html`, `partes/passos.html`, `mp/caminho.css` | Etapas da calculadora e datas até a matrícula |
| Turma toda | `partes/morro.html`, `mp/cem.css` | Quanta gente fez cada total e "de cada 100 alunos" |
| Cartaz | `mp/cartaz.js` | Imagem para compartilhar, desenhada no aparelho |
| Ícones | `static/icones.svg` | Lucide (licença em `static/LICENSE-lucide.txt`). O do WhatsApp vem do Simple Icons, que é de domínio público (CC0) |

## Um nome para cada lugar

O nome é o mesmo no menu, na barra do celular, nos atalhos e nos botões. É a palavra que os alunos usam.

- **Cursos** (`/cursos-e-vagas`): candidatos por vaga. O botão do topo diz "Buscar curso" até a pessoa escolher um. Depois ele mostra o curso dela e abre o painel (`/inicio`).
- **Estimativa** (`/calculadora`): a ação é sempre "Estimar minha nota". A Vunesp não divulga como ajusta as notas, então o site não chama o resultado de nota final.
- **Monitoria** (`/monitoria`): a ação é "Quero estudar de graça".
- **Estudar** e **Novidades**.

## A turma

`personagem(quem, humor)` em `partes/nuno.html` desenha o Nuno (`nuvem`), o Cérebro (`cerebro`) e o Arquivo (`arquivo`). `rosto()` desenha só a cara. Humores: `aberto`, `feliz`, `riso`, `forca`, `pisca`, `dorme`, `foco`, `pensa`, `raro`, `oculos`, `escuro`.

O Nuno acompanha e reage, o Cérebro explica conta e questão, o Arquivo cuida de data, papel e prova. O humor precisa combinar com o que está escrito ao lado. Com `capelo=true`, o Nuno guarda um capelo que só aparece dentro de `.formado`.

Os desenhos originais da marca continuam em `static/` (`nuvem.svg`, `nuno-voo.svg`, `cerebro.svg`, `arquivo.svg`, `mp.svg`, `icone-mp.svg`). O site não usa esses arquivos direto, mas todo desenho novo parte deles.

## Do tamanho certo

Quem chega pelo celular não rola sete telas para achar um número. Cada informação ocupa o espaço que merece, sem que nada suma do site.

- No celular, o desenho fica ao lado do título ou do número e ocupa até um terço da largura. Sozinho na linha, só na capa e nos quadrinhos.
- Uma informação, uma linha: o nome, o número e, embaixo, uma explicação miúda. Cartão só quando a pessoa precisa escolher.
- Explicação longa, fonte e exceção vão para uma `.dobra`, com a pergunta escrita na linha de abrir.
- Lista comprida mostra as primeiras e termina em um "Ver mais" que diz o que vem.
- `<details class="dobra" data-dobra-celular open>` fica aberto no computador e fechado no celular. Sem JavaScript, fica aberto nos dois. É assim no mapa do rodapé e no calendário de `/agenda`.
- `<p class="desliza">` é a fileira de atalhos que, no celular, corre para o lado em uma linha só.
- Página com mais de seis alturas de celular tem algo repetido. A exceção é a página inicial.
- Enxuto não é apertado. No celular, três colunas pequenas viram uma informação por linha, os atalhos viram quadros grandes e o botão principal tem a largura da tela. O bloco `@media (max-width:699px)` no fim de `mp/landing.css` faz isso na página inicial sem mudar o HTML.
- Na página inicial, o convite e a barra de baixo cabem na primeira tela de 390 por 664, com o aviso de cookies aberto.

## Telas pequenas e celulares antigos

- Título grande tem teto pela largura: `min(clamp(…), 12vw)`. Assim ele não parte palavra no meio quando a pessoa aumenta a letra do celular.
- Coluna que precisa caber em 320 px usa medida em `rem` com `auto-fit` ou `flex-wrap`, para descer de linha sozinha. Largura fixa em `px` só para desenho.
- Muita gente usa iPhone parado no iOS 15. Antes de `overflow: clip` vem `overflow: hidden`, antes de `cqw` vem um tamanho em `rem`, e função nova de JavaScript é chamada com `?.`.

## Movimento

O movimento mostra o que mudou, nunca segura a leitura. O conteúdo já está na página quando ela abre: sem JavaScript, impresso ou com movimento reduzido, tudo aparece inteiro.

- `.surge`: a peça desliza alguns pixels quando entra na tela. Ela nunca fica invisível.
- `.nivel`: a barra se enche quando aparece, uma depois da outra.
- `[data-conta]`: o número conta até o valor. O leitor de tela recebe o número pronto.
- `.capa-pula`: os mascotes do topo pousam ao abrir. `MP.pula()` dá um pulinho com peso.
- Janelas (`.folha`) sobem por onde vão sair.
- Moldura que fica parada em cima de outra coisa enquanto espera a animação leva `pointer-events:none`. Senão ela não aparece, mas engole o toque do link que está embaixo.
- Todo movimento fica dentro de `@media (prefers-reduced-motion:no-preference)`, e todo `:hover`, dentro de `@media (hover:hover)`.

## Texto

- Português simples, em frases curtas, com um verbo no botão que diz o que acontece.
- Sem termo de edital sem explicação, sem travessão no meio da frase, sem palavra toda em maiúsculas e sem etiqueta em cima de título.
- Conta do site é **estimativa**. Quem dá nota, chamada e matrícula é a Vunesp e a universidade.
- Nada inventado: nem depoimento, nem número, nem "últimas vagas". O balanço de aprovados aparece com a fonte ("Segundo o balanço informado pelo Meu Provão").
- Nunca pedir RG, CPF, boletim ou senha.

## Antes de entregar uma tela

1. Olhe em 320, 390, 820 e 1280 px, e com a letra do celular em 200%.
2. Use só o teclado: o foco aparece, a janela prende o foco e devolve ao fechar.
3. Desligue o JavaScript: o conteúdo e os links continuam.
4. Rode `python -m unittest discover -s tests` e, com o servidor local aberto, `python tests/browser_percurso.py http://127.0.0.1:8000`.
