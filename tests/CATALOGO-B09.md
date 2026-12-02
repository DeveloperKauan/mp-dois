# Cursos e notas · verificação de B09

Somente laboratório local. Fatia visual e SSR iniciada em `5b62a35`; primeiro commit `76a0d14`, reunido em `dbd25b8` com o P2 de 904 vínculos. Não é publicação, pesquisa com alunos nem medição de campo.

## O que cada controle entrega

| Controle / estado anterior | Ação e resposta esperada (inclusive sem JS) | Evidência |
|---|---|---|
| Busca sem nota | Digitar curso/cidade/campus/IES, com ou sem acento. Enviar e focar o resultado. | `browser_analises`, `browser_catalogo` |
| Grupo das vagas / reserva | Sem grupo, não atribuir um total. Grupo B sem reserva em Medicina USP/Bauru: EP 1 e PPI 1. B com PPI: apenas PPI 1. O termo define **qual recorte público consultar**, não guarda uma autodeclaração. | `test_catalogo_grupos`, `browser_catalogo` |
| Zero, desconhecido e Fatec | Enfermagem/Unesp Botucatu B permanece na lista: EP 0, PPI 0, com explicação de remanejamento. Barueri/InovaSaúde: sem número. ADS/Fatec Americana, B/Manhã: EP 2; selecionar PPI identifica a ausência de reserva separada e nomeia o quadro EP, nunca “zero vagas para você”. | `test_catalogo_grupos`; conferência Flask com agregados reais B04 |
| Ajuda / filtros detalhados | Abrir explicação de escola/grupo e EP/PPI; ver edital. Instituição, campus e turno aceitam texto e sugestões nativas. Campo secundário “grupo da referência histórica” altera o recorte da ficha, não o quadro de 2027. | `browser_catalogo`, `test_catalogo_grupos`, `test_links_publicos` |
| Ordenação / filtros ativos | Nome é a ordem inicial. As outras duas ordens usam vagas e escolhas **gerais** da oferta, com fonte e data; não estimam procura por grupo. Retirar um filtro conserva os demais. Limpar todos volta ao campo de busca. | `browser_catalogo`; tabela de mudanças e download continuam abaixo dos resultados |
| Resultado vazio / 10 itens / Próxima e Anterior | Explicar a busca vazia; permitir retirar apenas o campus incompatível ou limpar a consulta. Paginar sem perder grupo/termo. Página fora do limite volta ao extremo existente. | `browser_catalogo`, `test_catalogo_grupos`, `browser_cartaz` |
| Abrir ficha / voltar | Nome e convite visual vão ao mesmo destino; teclado/toque abrem a ficha da oferta. Cenário e acertos passam por um único formulário POST compartilhado entre as linhas. Voltar da ficha preserva consulta. `volta_catalogo_url(codigo)` fornece o foco da linha; se o item não estiver mais na página, retorna aos resultados. A ligação desse helper no botão da ficha pertence a B10. | `browser_retorno`, `browser_jornada_completa`, `test_catalogo_grupos` |
| Conferir meu resultado / erro | Na ficha da própria oferta, não em 10 formulários duplicados. Testes percorrem boletim, acertos, valor inválido e a volta com os valores originais, via POST privado. Para coorte futura/manual, catálogo é exploração de outra edição, sem extrapolar a meta pessoal. | `browser_retorno`, `browser_cartaz`, `browser_ingresso_agora` |

## Medir de novo

Usar servidor **local**, sem credenciais de produção. Com Playwright, indicar `CHROMIUM_PATH` quando necessário:

```sh
python -m unittest discover -s tests -v
python tests/browser_catalogo.py http://127.0.0.1:8000
python tests/browser_retorno.py http://127.0.0.1:8000
python tests/medir_jornadas.py http://127.0.0.1:8000 --rota /cursos-e-vagas --repeticoes 5
```

Em `dbd25b8`: 26.012 B de HTML inicial (referência anterior: 52.347 B) e 2.793 px em 360 × 800 (antes 8.482 px). Sem rolagem horizontal a 320/360/390/768/1280; percurso sem JS em 320, 360 e 768, e reflow a 200% no desktop. Cinco visitas frias, RTT 150 ms, 1,6 Mb/s e CPU 4×: LCP 824 ms mediano, 876 ms máximo; CLS zero nas cinco. Corpos da origem 112.769 B, 114.869 B com cabeçalhos, zero bytes de arquivo JS da origem. O Gunicorn local não comprimiu o HTML (`identity`); estes números não medem a CDN nem a qualidade da rede de um estudante.

A busca não publica notas de outro campus, estima aprovação nem processa microdados. A revisão da comparação de duas ofertas, referências históricas e boletim continua na ficha (B10/B11). Leitor de tela por uma pessoa, validação em campo e produção não foram verificados neste lote.
