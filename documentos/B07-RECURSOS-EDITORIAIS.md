# B07 · Destinos de estudo, dúvida e comunidade

Retrato anônimo: **01/12/2026**. Origem primária dos destinos do projeto: [diretório da equipe](https://linktr.ee/contatomeuprovao). Sem conta, ingresso em grupos, reprodução de documento, preenchimento de formulário, envio ou contato. A checagem é evidência de acesso naquela data, não de atendimento. O cadastro é local, sem tráfego externo durante a renderização.

| Uso | O que foi verificado | Decisão editorial |
|---|---|---|
| Dúvida de estudo | O link do Formulário de dúvidas redirecionou para Google Forms e retornou HTTP 401 sem login. | Não disponibilizar formulário. Mostrar a alternativa do grupo, sem prometer resposta individual. Habilitar o formulário só após uma abertura anônima que permita preenchimento e confirmação do atendimento pela equipe. |
| Participar | O WhatsApp carrega convite de **Chat Geral — Meu Provão 2026**. A página e o endpoint público de convite do Discord confirmam o servidor **Meu Provão**; o endpoint não informou vencimento. Nenhum ingresso foi testado. | Rótulo de grupo ou convite e finalidade separada de atendimento. Se WhatsApp deixar de funcionar, oferecer Discord e contato da equipe. Não afirmar que o grupo de 2026 foi renovado. |
| Redes | Instagram e Threads responderam com identidade pública do projeto. O X respondeu 403 para acesso anônimo do teste; o TikTok retornou 200 sem conteúdo suficiente para confirmar o perfil. | Usar Instagram e Threads para publicações. Não confundir leitura anônima com envio de mensagem. TikTok/X ficam como destinos referenciados, não escolhas principais. |
| Colaborar | O Form de voluntariado abriu sem login com título de 2026; não foi confirmado prazo vigente nem recebimento de novos voluntários. | Oferecer contato da equipe, não abrir como inscrição vigente. |
| Estudar | Conteúdo legível sem credenciais em quatro análises por disciplina e em nove checklists (geral e março–outubro), conferido por exportação TXT. Os documentos creditam a autoria e o Linktree marca o geral como em desenvolvimento. | Usar rótulos e períodos do cadastro. Mensais são roteiros de 2026, não agenda nova; cópia para marcar é opcional. Análises são qualitativas, não rankings, estimativas de frequência ou previsões de prova. Filosofia/2ª série e Sociologia/1ª só têm exemplos de 2023 nesses materiais. |
| Banca | [Portal geral da Vunesp](https://provaopaulistaseriado.vunesp.com.br/) e [página da edição 2026](https://www.vunesp.com.br/SEED2602) abriram como páginas oficiais de consulta. | Encaminhar nota oficial, chamada e matrícula à banca. A Área do Estudante pode pedir identificação. |
| Outros atalhos | A URL do calendário externo de vestibulares no diretório tem dois endereços concatenados. Dicas públicas para calouros são material separado para o ingresso de 2026. | Usar o calendário interno para o Provão. Não apresentar o guia de calouros como checklist da prova. A planilha e o formulário de notas não são canais de apoio e ficam fora deste cadastro. |

A apresentação da equipe distingue **166 aprovações** ligadas à comunidade em 2025–26 e **mais de 70 aprovados** em 2024–25. São unidades e ciclos diferentes. Não foram somados para obter o número da home.

**Atualização editorial autorizada por Kauan:** ele confirmou que, em 2026, **mais de 200 alunos que passaram pela monitoria foram aprovados**. A home apresenta o número como balanço informado pelo Meu Provão, não como auditoria externa. Não foram verificadas independentemente a lista, a deduplicação ou a participação. Nenhum depoimento ou dado individual faz parte da publicação.

## Integração e regressão

- `recursos_editoriais.CADASTRO_EDITORIAL`: versão editorial, finalidade, responsável, fonte, data, estado, período e fallback por ID. `listar_recursos("temas", disciplina=..., serie=..., edicao=...)` restringe à cobertura **do material**. Se não houver item, oferecer a prova daquela série, sem afirmar ausência do conteúdo no edital.
- Para CTA, usar `destino_publico` ou `acao_disponivel(id)`, não `endereco`. Preservar o aviso do recurso pedido quando a ação cair no fallback. O cadastro não substitui configuração aprovada de contato nem confirma URLs diferentes da observada.
- Este lote só entrega o cadastro e a checagem; ainda não muda home, apoio, Sobre ou Estudar. B14/B15/B16 fazem a integração visual e testam o percurso no navegador. A segunda revisão editorial pode repetir os GETs; checar novamente convite, formulário e vigência antes de ativar.
- `python -m unittest discover -s tests -p test_recursos_editoriais.py -v`: sem serviços externos ou banco. Confere gating, diferença entre prova e material, cascata de fallbacks e resposta dos destinos locais reais.
