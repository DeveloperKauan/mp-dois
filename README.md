# Meu Provão

O [Meu Provão](https://provao.onrender.com/) é um projeto educacional para estudantes e famílias acompanharem o Provão Paulista. O projeto é mantido por uma equipe de voluntários.

O site reúne dados públicos agregados: distribuição de acertos, escolhas por vaga, convocações históricas por oferta e calendário oficial. A nota oficial e a classificação são consultadas na Vunesp. Os agregados são gerados fora do servidor; a consulta não baixa nem processa microdados individuais.

## Rodar e revisar a atualização

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python -m unittest discover -s tests -v
gunicorn -b 127.0.0.1:8000 app:app
```

- **Interface:** `tests/browser_home.py`, `tests/browser_analises.py` e `tests/browser_recursos.py` exercitam Chromium em tamanhos de celular e desktop. O percurso de 30 acertos até curso e chamadas usa os agregados reais.
- **Dados:** [fontes e reprodução](pesquisa/README.md) e [validação temporal](pesquisa/VALIDACAO.md). Microdados e PDFs nominais ficam fora do Git.
- **Linguagem e SEO:** [escuta de estudantes, descoberta e publicação](documentos/DESCOBERTA.md).
- **Desempenho:** [procedimento de medição](tests/DESEMPENHO.md). Os números são de laboratório, não de produção.

## Publicação

O serviço Render usa `gunicorn app:app`, com a porta fornecida pela hospedagem. A origem canônica padrão é `https://provao.onrender.com`; só altere `PROVAO_URL_PUBLICA` se houver uma mudança de domínio confirmada. Use `PROVAO_INDEXAVEL=0` em prévias.

Se a monitoria legada estiver habilitada no ambiente, configure `MONITOR_SENHA` como segredo no Render. Não registre segredos no Git. Depois de publicar, confirme na URL pública `/`, `/provao-2026`, `/analises`, `/calculadora`, `/robots.txt`, `/sitemap.xml` e o download do CSV agregado.

Para as funções de comunidade que usam o banco, configure `SUPABASE_URL` e
`SUPABASE_ANON_KEY` no ambiente da hospedagem. As ações privilegiadas de
redação exigem também `SUPABASE_SERVICE_KEY` e `MONITOR_SENHA`. A consulta
de cursos, acertos, calendário e chamadas não depende dessas variáveis.
