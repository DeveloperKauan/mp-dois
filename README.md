# Meu Provão

O [Meu Provão](https://mp-dois.onrender.com/) é um projeto educacional para estudantes e famílias acompanharem o Provão Paulista. O projeto é mantido por uma equipe de voluntários.

O site reúne dados públicos agregados: distribuição de acertos, escolhas por vaga, convocações históricas por oferta e calendário oficial. A nota oficial e a classificação são consultadas na Vunesp. Os agregados são gerados fora do servidor; a consulta não baixa nem processa microdados individuais.

## O que tem no site

Tudo leva para a monitoria, que é um cursinho gratuito: universitários voluntários dão aula, resolvem questões e tiram dúvidas até a matrícula. O convite é um só em todo o site ("Quero estudar de graça"): a pessoa faz a carteirinha em dois toques e, no fim dela, entra no grupo da turma.

- **Cursos:** quantas pessoas querem cada vaga em 925 cursos, em salas de 40 alunos, e quantos foram chamados em 2026.
- **Nota:** a calculadora por matéria, com o peso que o edital dá a cada área conforme o curso, e a comparação com a turma toda ou com quem passou.
- **Estudar:** treino com correção na hora, provas e gabaritos oficiais, redação e as regras em português claro.
- **Novidades:** notícias dos vestibulares paulistas e as datas do Provão até a matrícula.
- **Meu curso:** o curso escolhido, a nota, a próxima data e os cursos salvos, guardados só no aparelho.

As telas e os endereços estão no [inventário](documentos/INVENTARIO.md); o visual, os mascotes e o movimento, no [sistema visual](documentos/SISTEMA-VISUAL.md). Para publicar uma notícia, mude só o `conteudo/novidades.json`, como explica o [guia das novidades](conteudo/LEIA-ME.md). O [plano](documentos/PLANO-PRODUTO.md) e o [registro de execução](documentos/ESTADO-EXECUCAO.md) guardam a história das versões anteriores.

## Prepara

A rota `/prepara` abre a aplicação de estudos. Para publicá-la em um serviço separado, use o mesmo repositório e o comando `gunicorn 'prepara_site:criar_app()'`. Cada origem tem seu próprio armazenamento, sem migração automática de rascunhos.

O cursinho digital [Prepara](https://github.com/DeveloperKauan/to-do-list-ai) é outro projeto, com repositório e site próprios. Aqui já está pronto o lugar dele: a tira com o Miolo na página inicial e em `/estudar`, o link no fim de cada rodada do treino e os links dos rodapés. Tudo aparece junto quando `PREPARA_URL` tem o endereço HTTPS dele, no painel do Render, em *Environment*. Sem essa variável, nada é mostrado, e o plano da semana continua em `/prepara`.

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

- **Interface:** com o servidor aberto, `python tests/browser_percurso.py http://127.0.0.1:8000` anda pelo site como um aluno (carteirinha, curso, nota e mensagem para o grupo), confere o teclado, vê se nada fica por cima de um link ou botão e abre todas as telas em onze combinações de aparelho, tamanho de letra e JavaScript, do celular pequeno ao computador e com a letra em 200%. Nenhum pedido sai para fora do site.
- **Dados:** [fontes e reprodução](pesquisa/README.md) e [validação temporal](pesquisa/VALIDACAO.md). Microdados e PDFs nominais ficam fora do Git.
- **Linguagem e SEO:** [escuta de estudantes, descoberta e publicação](documentos/DESCOBERTA.md).
- **Desempenho:** [procedimento de medição](tests/DESEMPENHO.md). Os números são de laboratório, não de produção.

## Publicação

O serviço Render usa `gunicorn app:app`, com a porta fornecida pela hospedagem. A origem canônica padrão é `https://mp-dois.onrender.com`; só altere `PROVAO_URL_PUBLICA` se houver uma mudança de domínio confirmada. Use `PROVAO_INDEXAVEL=0` em prévias.

Não registre segredos no Git. Depois de publicar, confirme na URL pública `/`, `/cursos-e-vagas`, `/agenda`, `/analises`, `/calculadora`, `/robots.txt`, `/sitemap.xml` e o download do CSV agregado.

Para as funções de comunidade que usam o banco, configure `SUPABASE_URL` e
`SUPABASE_ANON_KEY` no ambiente da hospedagem. As rotas de envio e monitoria de redação permanecem pausadas até haver armazenamento privado, controle de acesso e autorização separada para publicação. A consulta
de cursos, acertos, calendário e chamadas não depende dessas variáveis.

## Nota, dados e convites

A calculadora faz uma estimativa. A Vunesp não publica como padroniza os acertos,
e a nota que vale é a do boletim. Notas e acertos nunca entram no endereço nem são
guardados no servidor. A coleta de relatos em `/formulario` está pausada e só volta
por decisão da equipe, porque envolve dados de menores de idade.

O catálogo, os comparativos Seduc e o estudo não dependem de um lote opcional.
O P2 validado acompanha a aplicação. Para ensaiar a promoção ou a reversão de
agregados opcionais, veja [o contrato e os comandos de prévia](pesquisa/CONTRATO-LOTES.md).
O site não escreve nesses arquivos e não consulta planilhas ao atender o aluno.

O convite do WhatsApp pode ser trocado com `MONITORIA_WHATSAPP_URL`. Sem ele, o
site oferece o Discord; sem os dois, mostra como falar com a equipe. Preencha `MONITORIA_CONTATO_URL` quando a equipe
confirmar um canal individual. Os eventos de monitoria registram a exibição do
convite e o clique de saída, por origem, sem campos do cenário.
