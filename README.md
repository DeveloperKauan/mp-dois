# Meu Provão

O [Meu Provão](https://mp-dois.onrender.com/) é um projeto educacional para estudantes e famílias acompanharem o Provão Paulista. O projeto é mantido por uma equipe de voluntários.

O site reúne dados públicos agregados: distribuição de acertos, escolhas por vaga, convocações históricas por oferta e calendário oficial. A nota oficial e a classificação são consultadas na Vunesp. Os agregados são gerados fora do servidor; a consulta não baixa nem processa microdados individuais.

## Experiência do estudante

A busca inicial aceita curso, cidade e instituição. A ficha leva a `/desempenho`, que envia os acertos por POST para `/planejar` e mantém a oferta escolhida. A página `/salvos` compara até 24 ofertas guardadas no navegador. A central `/guias` também funciona sem JavaScript, com todas as ferramentas à vista.

O roteiro mensal mantém o progresso no dispositivo. O calendário em `/provao-2026?baixar=ingresso.ics` é uma cópia das datas previstas.

O [registro das primeiras versões](documentos/PLANO-PRODUTO.md) documenta a análise dos dados e o plano anterior à reconstrução. Para verificar a interface atual com o servidor local em execução, use `python tests/browser_guia.py http://localhost:5000` em um ambiente com Playwright e Chromium.

## Prepara

A rota `/prepara` abre a aplicação de estudos. Para publicá-la em um serviço separado, use o mesmo repositório e o comando `gunicorn 'prepara_site:criar_app()'`. Configure `PREPARA_URL` no Meu Provão com a URL HTTPS desse serviço. Sem essa variável o portal abre a versão local em outra aba. Cada origem tem seu próprio armazenamento, sem migração automática de rascunhos.

O plano e as anotações só persistem com a opção de salvamento marcada. A prática individual usa exercícios locais e funciona após a instalação do cache em HTTPS ou localhost. O diagnóstico em `/prepara#treino` exige conexão e mantém a correção no servidor. Em `/prepara#turmas`, os professores podem gerar um relatório local e preparar uma mensagem de proposta. O envio é manual e não há cobrança.

Verifique o planejamento com `node --test tests/prepara_planner.test.js`. Para testar o fluxo com Chromium e Playwright, use `python tests/browser_prepara.py http://localhost:8000` com o servidor em execução.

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

O serviço Render usa `gunicorn app:app`, com a porta fornecida pela hospedagem. A origem canônica padrão é `https://mp-dois.onrender.com`; só altere `PROVAO_URL_PUBLICA` se houver uma mudança de domínio confirmada. Use `PROVAO_INDEXAVEL=0` em prévias.

Não registre segredos no Git. Depois de publicar, confirme na URL pública `/`, `/provao-2026`, `/analises`, `/calculadora`, `/robots.txt`, `/sitemap.xml` e o download do CSV agregado.

Para as funções de comunidade que usam o banco, configure `SUPABASE_URL` e
`SUPABASE_ANON_KEY` no ambiente da hospedagem. As rotas de envio e monitoria de redação permanecem pausadas até haver armazenamento privado, controle de acesso e autorização separada para publicação. A consulta
de cursos, acertos, calendário e chamadas não depende dessas variáveis.

## Planejamento seriado e nota final

A entrada pela home leva a `/planejar`. O modo de exercício histórico aceita
acertos de etapas anteriores e uma meta na escala comunitária; a nota oficial
continua no portal da banca. `/nota-final` acompanha boletim, opções escolhidas
e calendário aplicável. Rode `tests/browser_planejamento.py` contra o servidor
local para conferir o percurso com e sem JavaScript.

O catálogo, os comparativos Seduc e o estudo não dependem de um lote opcional.
O P2 validado acompanha a aplicação. Para ensaiar a promoção ou a reversão de
agregados opcionais, veja [o contrato e os comandos de prévia](pesquisa/CONTRATO-LOTES.md).
O site não escreve nesses arquivos e não consulta planilhas ao atender o aluno.

A home usa o convite atual de WhatsApp. Ele pode ser configurado com
`MONITORIA_WHATSAPP_URL`. Preencha `MONITORIA_CONTATO_URL` quando a equipe
confirmar um canal individual. Os eventos de monitoria registram a exibição do
convite e o clique de saída, por origem, sem campos do cenário.
