# Velocidade das páginas

Medida em laboratório, em 25/12/2026, com o roteiro que está no repositório:

```sh
python tests/medir_jornadas.py http://127.0.0.1:8000 --repeticoes 3
```

Ele abre cada página três vezes sem nada guardado, em uma tela de 360 × 800, com rede de 200 kB/s, 150 ms de espera e um processador quatro vezes mais lento. Use `CHROMIUM_PATH` se o navegador não veio com o Playwright. O servidor local não comprime as respostas: a última coluna mostra quanto o HTML pesaria com gzip.

| Página | Conteúdo principal na tela (mediana) | Pior das três | HTML | HTML com gzip |
| --- | ---: | ---: | ---: | ---: |
| Capa | 1,48 s | 1,54 s | 113 kB | 14 kB |
| Meu curso | 1,11 s | 1,15 s | 61 kB | 10 kB |
| Cursos | 1,24 s | 1,24 s | 71 kB | 11 kB |
| Página de um curso | 1,06 s | 1,12 s | 56 kB | 10 kB |
| Calculadora | 1,39 s | 1,41 s | 106 kB | 14 kB |
| Estudar | 1,13 s | 1,16 s | 75 kB | 11 kB |
| Monitoria | 0,98 s | 1,04 s | 62 kB | 8 kB |

Nenhuma página se mexe depois de aparecer: o deslocamento acumulado (CLS) foi zero em todas, menos em Cursos, com 0,0008. O limite recomendado é 2,5 s para o conteúdo principal e 0,1 para o deslocamento.

Os números não incluem a distância até o servidor nem o tempo que ele leva para acordar.

## O que mantém o site leve

- Os mascotes são desenho dentro do próprio HTML. Não há imagem grande na abertura de nenhuma página.
- As duas famílias de letra são arquivos pequenos, só com os caracteres do português, e vêm do próprio site.
- Cada página carrega só a sua folha de estilos e o seu script, além da base.
- Os PDFs das provas e do edital só baixam quando a pessoa toca neles.
- A lista dos 925 cursos do gráfico de Cursos chega depois que a página já está na tela.

Se uma página passar de 2 s nessa mesma medida, vale procurar o que entrou nela antes de publicar.
