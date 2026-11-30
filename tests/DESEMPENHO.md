# Validação da página inicial

Abra o servidor local da revisão que está testando. Com Chromium e Playwright:

```sh
python tests/browser_home.py http://127.0.0.1:8000
```

Use `CHROMIUM_PATH` se o navegador não estiver instalado pelo Playwright. A busca de vagas e o HTML são servidos pelo Flask a partir dos agregados reais.

Para comparar duas revisões, suba dois servidores da aplicação em portas diferentes e use:

```sh
python tests/medir_home.py --antes http://127.0.0.1:8765 --depois http://127.0.0.1:8766 --artefatos /tmp
```

O roteiro abre cinco contextos frios por revisão (360 × 800, latência de 150 ms, download de 20.000 B/s), conta o corpo das respostas da origem registrado no navegador e mede as medianas de primeiro conteúdo visível e DOM pronto. O favicon automático pode ficar fora da contagem. A contagem lista requisições externas separadamente e não inclui seus bytes. Testes locais de rede não substituem medição em produção, onde compressão, cache, rede e estado do Supabase podem mudar os tempos.

Na comparação local da `main` `faab831` com a revisão da home, com o Supabase substituído por resposta fixa, o corpo transferido da origem caiu de **271.348 B para cerca de 29 kB** (aprox. **89% a menos**). As quatro consultas iniciais de sugestões/filtros foram eliminadas; a página inicial agora consulta apenas os agregados ao buscar um curso. O medidor registrou sete requisições da origem antes e quatro depois, mais uma tentativa externa de CSS de fontes antes e nenhuma depois.

Nos links de apoio, os três ícones principais passaram de **1.733.464 B para 12.030 B** (99,3% a menos; 144× menores em conjunto). O navegador só os solicita perto da área visível. O visualizador do edital não pede mais o PDF de 9,6 MB na entrada: oferece o edital e a retificação de 2026 primeiro, e o arquivo de 2025 permanece em seu endereço anterior. Essas jornadas também podem ser conferidas no navegador:

```sh
python tests/browser_recursos.py http://127.0.0.1:8000
```

Na revisão integrada, as três rotas abaixo também foram medidas no servidor local com Flask `test_client`, sem rede e com caches aquecidos (mediana de 60 requisições por rota). A `main` de referência é `faab831`.

| Rota | Antes | Nova revisão |
|---|---:|---:|
| Acertos (2025, 30 acertos) | 4,23 ms | 1,00 ms |
| Ofertas (USP em São Carlos) | 7,15 ms | 2,51 ms |
| Chamadas (USP 55071/4) | 23,93 ms | 2,05 ms |

O painel agora só consulta o conjunto de dados da aba ativa. As chamadas são indexadas por semestre, instituição e código; a página inicial desta entrega não busca nem publica notas individuais.

A página de apoio deixou de carregar os ícones antigos (mais de 1,6 MB no total). O PDF legado de 9.602.213 B continua disponível sob ação explícita; o visualizador já não o solicita na abertura.
