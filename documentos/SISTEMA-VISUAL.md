# Sistema visual do Meu Provão

Para quem vai mexer em uma tela. O que já foi decidido, com o que a tela é montada e o que conferir antes de entregar.

## Para quem e para quê

Quem usa é um adolescente terminando a escola ou a mãe, o pai ou o responsável por ele, quase sempre no celular. Cada tela responde a uma pergunta dessa pessoa e mostra um próximo passo para a **monitoria gratuita**, que é o objetivo do site.

## O que o Kauan já decidiu

- A parte de candidatos por vaga fica em destaque. Os links que circulam (`/?explorar=1…#cursos`, `/inicio#cursos`, `/cursos-e-vagas?…`, `/ofertas/2026/<código>`) não podem quebrar.
- A página anda sempre que a pessoa rola. Nada de tela presa contando história.
- Mascotes sem pernas e braços, todos derivados da nuvem facetada do logo.
- Nada de faixa vermelha comprida atravessando a tela, nem mascote como marcador de barra. Nota é anel ou medidor simples.
- Um mascote nunca cobre outro, nem texto, nem botão.
- Páginas parecidas ficam juntas. Antes de criar uma aba, veja se o assunto cabe em uma que existe.
- O Prepara é um projeto irmão, com repositório próprio. Aqui ele só é apresentado, e só quando `PREPARA_URL` tem um endereço `https`.
- O Duet publica notícias sozinho (`conteudo/LEIA-ME.md`). O resto do site só muda com a validação do Kauan.

## Cores e letras

| Nome | Cor | Onde |
| --- | --- | --- |
| `--pista` e `--vinho` | `#d90a0a`, `#8a0b0b` | Marca, ação principal e sola dos botões |
| `--papel`, `--areia`, `--rosado` | `#fffaf4`, `#f6ebdf`, `#fde9e3` | Fundos |
| `--tinta`, `--apagado` | `#1a1210`, `#6a5850` | Texto |
| `--raio` | `#f7b500` | A próxima data e a 1ª série |
| `--laranja` | `#ff511c` | A 2ª série e a dúvida |
| `--gramado` | `#1e7b4f` | Resposta certa |
| verde do WhatsApp | `#12804a` | Só no botão que abre o grupo |

No anel da nota, cada prova tem sempre a mesma cor: 1ª série amarela, 2ª laranja, 3ª vermelha e redação preta.

Títulos e números grandes usam Montserrat 900 itálica. O texto usa Plus Jakarta Sans. As duas são servidas pelo próprio site, com as licenças em `static/fontes`.

## Peças

| Peça | Arquivos | Para quê |
| --- | --- | --- |
| Base | `mp/base.css`, `mp/app.js`, `base.html` | Botões, abas, janelas, barra do celular, sugestões de curso, favoritos |
| Abas | `partes/abas.html` | As telas irmãs de cada parte do menu |
| Anel da nota | `partes/anel.html`, `mp/anel.css` | 100 pontos em uma volta, divididos pelo que cada prova vale |
| Matéria | `mp/raias.css`, `mp/raias.js` | O nome, o número e uma barra que se toca ou arrasta |
| Vaga | `partes/vaga.html`, `mp/vaga.css`, `mp/vaga.js` | A disputa em salas de 40 alunos: sala ou escola acesa |
| Conversa | `partes/papo.html`, `mp/landing.js` | O celular da capa, com o rótulo "Exemplo de conversa" |
| Mensagem pronta | `partes/monitoria.html`, `mp/levar.js` | Monta a dúvida com o que a pessoa já fez no site, copia e abre o grupo |
| Passos | `partes/trilha.html`, `partes/passos.html`, `mp/caminho.css` | Etapas da calculadora e datas até a matrícula |
| Turma toda | `partes/morro.html`, `mp/cem.css` | Quanta gente fez cada total e "de cada 100 alunos" |
| Cartaz | `mp/cartaz.js` | Imagem para compartilhar, desenhada no aparelho |
| Ícones | `static/icones.svg` | Lucide (licença em `static/LICENSE-lucide.txt`). O do WhatsApp vem do Simple Icons, que é de domínio público (CC0) |

## A turma

`personagem(quem, humor)` em `partes/nuno.html` desenha o Nuno (`nuvem`), o Cérebro (`cerebro`) e o Arquivo (`arquivo`). `rosto()` desenha só a cara. Humores: `aberto`, `feliz`, `riso`, `forca`, `pisca`, `dorme`, `foco`, `pensa`, `raro`, `oculos`, `escuro`.

O Nuno acompanha e reage, o Cérebro explica conta e questão, o Arquivo cuida de data, papel e prova. O humor precisa combinar com o que está escrito ao lado.

Os desenhos originais da marca continuam em `static/` (`nuvem.svg`, `nuno-voo.svg`, `cerebro.svg`, `arquivo.svg`, `mp.svg`, `icone-mp.svg`). O site não usa esses arquivos direto, mas todo desenho novo parte deles.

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
