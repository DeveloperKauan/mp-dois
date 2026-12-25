# Meu Provão | revisão de produto de 12/12/2026

> **Registro histórico.** As telas e os roteiros de navegador citados aqui são de antes do redesenho de 25/12/2026.
> O site de hoje está no [inventário](INVENTARIO.md) e no [sistema visual](SISTEMA-VISUAL.md).

## O que muda no plano original

O plano reúne dois produtos e um horizonte de seis meses. Para o aluno que chega agora, o problema mais urgente é conseguir chegar de uma dúvida a uma decisão e voltar sem perder o que fez. Este ciclo cobre apenas o mp-dois. Stat of Mind, vendas e novas bancas ficam fora deste lançamento.

A revisão partiu de main em 12e4ff2. O HTML inicial servido pelo Render coincidiu byte a byte com o gerado localmente na auditoria. Isso não comprova o SHA da implantação. Dos 191 testes iniciais, 189 passaram e 2 foram pulados. Já existem calculadora por trajetória, grade de calendário, cadernos, revisão, comparação, área de resultados, links antigos e travas contra publicação de relatos. Uma reescrita de banco e rotas colocaria esses recursos em risco.

O painel visual anexado diverge da descrição de personagens e tipografia do plano. Aplicar MP, Nuno geométrico, Plus Jakarta Sans e Inter, com papel #FFFAF4, tinta #1A1210, vermelho #D90A0A, vinho #8A0B0B e amarelo #F7B500. Dar espaço ao personagem na entrada e às informações nas ferramentas.

## Ordem de execução e critérios de aceite

1. **Chegar ao curso.** Pesquisa na primeira tela, sugestões progressivas, filtros existentes, favoritos no dispositivo e comparação. A busca normal com Enter, inclusive sem JS, deve continuar disponível. A lista salva só precisa de identificadores de ofertas.
2. **Entender os dados.** Manter separação entre edital de ingresso 2027/1, escolhas registradas em novembro e chamadas de 2026. Conferir Medicina em Bauru, troca de campus, retorno ao cenário e consulta de 55 acertos. Sem interpolar regras e sem converter percentil em chance de ingresso.
3. **Agir.** Dar acesso direto às datas, levar o cronograma para a agenda do aluno, aproximar exercícios com correção, materiais, monitoria e próximos passos. A coleta de respostas de treino deve se limitar à correção da sessão.
4. **Validar.** Testes de servidor, navegação por teclado, celular, desktop, rede lenta e sem script. Confirmar links históricos, avisos que expiram, privacidade dos POSTs e conteúdo dos downloads. Publicar com mudanças reversíveis de código e sem migração de dados.

## Evidência e operação

O pacote p2-2026-12-01-548528f19d8b7d3e possui 925 ofertas e 925 identificadores únicos com divisão de vagas, acima das 904 citadas no plano. O catálogo soma 10.675 vagas iniciais por grupo, reconciliadas com o quadro de vagas. O arquivo de referências por oferta está vazio. Os 173 relatos válidos do retrato geral não autorizam atribuir um corte a cada curso. Preservar N/A, contexto temporal e o caminho até a banca. A informação de mais de 200 aprovados é atribuída à equipe, independente da amostra de notas.

O formulário permanece pausado em produção até existir armazenamento privado verificado, consentimento, deduplicação, moderação e política de retenção. A chave anônima do projeto por si só não satisfaz esses critérios. Continuar com consultas abertas e gratuitas.

Medir sucesso por tarefa concluída. Conferir busca com resultado, ficha, comparação, cenário e saída para monitoria, sem enviar nomes, texto livre ou pontuações ao sistema de métricas. Contagem de eventos não permite afirmar quantos estudantes únicos foram aprovados. Validar monetização e desempenho em aparelhos reais separadamente.

## Entrega e verificação

A integração inclui a atualização da página inicial do PR 61, em `936ed35`. A busca aparece antes dos avisos e o comunicado do ENEM-USP conserva as exceções e os prazos da revisão.

| Área | Resultado e limite |
| --- | --- |
| Acesso | Cabeçalho, rodapé, atalhos de celular, marca e personagem em SVG. A busca principal abre uma lista sem depender de JS. Sugestões por teclado e toque usam POST em `/api/catalogo`. |
| Ofertas | Buscar Medicina e salvar Bauru e Ribeirão Preto. Reabrir a lista após atualizar e comparar. No aparelho ficam até 24 IDs. Primeiras opções e total de escolhas por vaga aparecem quando a ordenação correspondente está ativa e não há grupo selecionado. |
| Planejamento | Atalhos por ano de conclusão preservam a escolha de EJA e de outras trajetórias. Testar 55 acertos, o retorno à ficha e o caminho para consultar o boletim. |
| Datas | A exportação iCalendar contém sete eventos provisórios com data definida. Importar cria uma cópia. Consultar a banca para eventuais alterações. |
| Estudos | Duas rodadas de quatro questões autorais, correção sem cadastro, orientações por erro e roteiro mensal com três etapas locais. O piloto é gratuito. Limpar os dados do site apaga favoritos e progresso. |
| Comunidade | O convite abriu a página pública “Chat Geral — Meu Provão 2026” em 12/12. Conferência restrita à página de convite. O Discord segue como alternativa. O número de aprovados é um balanço da equipe. |
| Relatos | Envio público pausado. Simulação de perda de resposta e reenvio executada em SQLite temporário. Nenhuma alteração em tabelas ou políticas de produção. |

### Como reproduzir

Com as dependências do projeto, um servidor local em 8000 e Playwright com Chromium instalado, execute os comandos abaixo. As duas variáveis dos PDFs apontam para cópias locais dos originais descritos em [vagas por grupo](../pesquisa/VAGAS-GRUPO.md) e na documentação de reconciliação em pesquisa. Sem esses arquivos, a suíte pula dois testes.

```sh
MP_VAGAS_PDF=/caminho/quadro.pdf MP_B03_PDF=/caminho/retificacao.pdf python -m unittest discover -s tests
python tests/auditar_sitemap.py
python tests/browser_produto.py http://127.0.0.1:8000
python tests/cinco_percursos_rede.py
python tests/medir_jornadas.py http://127.0.0.1:8000 --repeticoes 3
```

Passaram 199 testes com os PDFs, a auditoria de 941 URLs locais e os 26 roteiros de navegador. Os cinco percursos em rede lenta foram exercitados com e sem JavaScript durante o desenvolvimento. A verificação automatizada com axe-core em 390 e 1440 px nas 17 telas e estados selecionados não apontou violações nas regras WCAG 2 A, AA e 2.1 AA executadas. Isso não substitui testes com leitor de tela e aparelhos reais.

Medições locais de LCP em milissegundos, três visitas frias por rota, Chromium 360 × 800, CPU desacelerada em 4×, latência de 150 ms e download de 200.000 bytes/s. CLS zero nas amostras. O teste local não inclui a inicialização do serviço Render.

| Rota | Mediana | Pior |
| --- | ---: | ---: |
| / | 808 | 880 |
| /planejar | 976 | 1008 |
| /cursos-e-vagas | 924 | 932 |
| /estudar | 980 | 1068 |
| /formulario | 896 | 960 |

Inter e Plus Jakarta Sans estão em subconjuntos latinos de peso 400–800, com as licenças OFL em static/fontes. Os ícones têm créditos em static/LICENSE-lucide.txt. Para atualizar a prévia social, execute `python ferramentas/gerar_previa.py http://127.0.0.1:8000` com a página inicial local aberta no servidor.

### Publicação e reversão

Validar o cabeçalho `X-Meu-Provao-Revision` contra os primeiros 12 caracteres do commit servido pelo Render, a página inicial, a busca, uma ficha, os downloads e os atalhos. Se uma jornada crítica quebrar, criar uma branch a partir de main e executar `git revert -m 1 SHA_DO_MERGE` para o merge desta entrega. Revisar o diff, rodar a suíte, integrar e verificar a revisão servida novamente. Não há migração a desfazer. O pacote de dados permanece em p2-2026-12-01-548528f19d8b7d3e.

## Segunda entrega de 12/12/2026

A primeira versão integrada foi a 91d0662. Esta segunda entrega incorpora também as correções de leitura ampliada de 5f69727, base para reversão. A referência visual mais recente tem precedência sobre o texto exploratório. O objetivo é que o aluno chegue a uma decisão com a etapa e a oferta certas. O agrupamento por tarefa evita exigir cadastro ou criar uma rota nova a cada passo.

| Plano | O que conferir |
| --- | --- |
| MP-01 | Código e dados reconciliados na primeira entrega. Repetição dos testes com os dois PDFs e revisão da atualização concorrente de main. Mantido o mesmo pacote de dados. |
| MP-02 | MP e Nuno em SVG, expressões contextuais, geometrias, ícones e cores da prancha. Montserrat 900 itálica nos títulos de impacto, Plus Jakarta Sans nos títulos de apoio e Inter na leitura. Fontes locais com licença. |
| MP-03 | Início com calculadora, boletim, pesquisa e atalhos por série. Buscar por teclado ou toque. Se a sugestão falhar, ainda é possível consultar o catálogo. Uma queda de conexão detectada impede o reenvio automático e mantém o formulário aberto. |
| MP-04 | A ficha destaca vagas e primeiras opções por vaga com data, fonte e abrangência. Favoritar Medicina em Bauru e Ribeirão Preto, comparar e voltar. O recorte geral e os números por grupo permanecem separados. |
| MP-05 | Seleção de trajetória e série, edição e revisão de cenário, retorno à oferta e conferência do boletim. Verificar 55 acertos e acompanhar até quatro opções já feitas. Uma meta pessoal não transforma dado ausente em nota de corte. |
| MP-06 | Calendário por mês, exportação da agenda e ações por dia. Marcar uma etapa registra apenas a leitura. No rodapé, baixar ou apagar os dados deste navegador sem afetar outras aplicações. |
| MP-07 | Apoio gratuito e convite para a comunidade. O balanço de mais de 200 aprovados é da equipe, preservado da versão anterior. Não foi obtida comprovação independente da contagem. A saída para o grupo não comprova adesão. |
| MP-08 | O envio permanece fechado. Há agora um ensaio de ingestão e moderação em PostgreSQL local com RLS, separado do site hospedado. As condições para habilitar a coleta estão no [contrato privado](../supabase.md). |
| MP-09 | Piloto gratuito integrado em Estudar. Duas rodadas de diagnóstico e dois blocos de revisão, com 16 questões autorais distintas ao todo. O aluno que erra recebe questões sobre os assuntos correspondentes. Quem acerta tudo pode praticar o conjunto. O aluno pode guardar só temas e bloco e acompanhar três passos de revisão. Preço, adesão e retorno precisam de teste com alunos. Não há cobrança. |

Os eventos opcionais de servidor passaram a cobrir entrada na ficha com o mesmo cenário, consulta de chamadas, calendário, download e correção dos dois tipos de treino. O modo permanece desligado por padrão. As contagens por dia e versão não permitem medir pessoas únicas, causalidade, retenção individual ou aprovações. Os totais de contribuições válidas dependem de moderação, sem contar reenvios como novos alunos.

### Verificação da segunda entrega

Passaram 204 testes de servidor, 28 roteiros de navegador e 941 URLs do sitemap. Os cinco percursos em rede lenta foram repetidos com e sem JavaScript. O roteiro adicional `python tests/browser_revisao_local.py http://127.0.0.1:8000` verifica revisão, recuperação local, exportação, limpeza e queda de conexão. Nove páginas de prévia responderam com noindex. Em 17 páginas e estados, as verificações automáticas de contraste e acessibilidade em 390 e 1440 px não apontaram violações nas regras executadas. Conferência adicional de largura com fonte a 200%. Falta validação em aparelho físico e com tecnologia assistiva real.

Medições locais com o mesmo perfil anterior e três visitas frias por rota. CLS zero em todas as visitas. As páginas ficaram um pouco mais pesadas com as novas ilustrações e fontes. O maior LCP observado ficou abaixo da meta de 2,5 s no laboratório. Isso não mede o tempo de inicialização da hospedagem.

| Rota | Mediana de LCP em ms | Pior em ms |
| --- | ---: | ---: |
| / | 788 | 796 |
| /planejar | 1.036 | 1.064 |
| /cursos-e-vagas | 1.036 | 1.168 |
| /estudar | 1.100 | 1.124 |
| /formulario | 968 | 1.004 |

A reversão segue o procedimento acima, usando o merge desta segunda entrega. Não há alteração no banco hospedado. Os novos campos locais são opcionais e ignorados pela versão anterior.

## Terceira entrega – entrar, escolher e continuar

A base para reversão é o merge 5f1a12c. O símbolo oficial enviado pelo projeto tem 89 × 95 pixels. O SVG de uso na interface incorpora o PNG fornecido e enquadra a área vermelha. Os personagens de apoio continuam como ilustrações. O ícone para a tela inicial e a imagem de compartilhamento usam a mesma marca. Ampliar o original não cria detalhes novos.

A página inicial oferece seis atalhos e o índice completo em [Todas as ferramentas](https://mp-dois.onrender.com/#mapa). Os 24 destinos são links HTML. No celular, quem usa JavaScript pode escolher uma das três áreas ou buscar nas três ao mesmo tempo. Sem scripts, todos os grupos aparecem ao abrir o índice. O menu leva de volta a ele em qualquer ferramenta.

- O estudante informa a série cursada em 2026 e envia apenas as etapas correspondentes. A segunda série aparece selecionada inicialmente. O acesso principal à calculadora continua permitindo escolher outras trajetórias.
- Com 55 acertos no Seriado I, a faixa histórica do Seriado II aparece ao lado do resultado. A mediana e os percentis vêm de pares de provas. Se já há resultado da terceira prova, uma lacuna anterior não gera previsão retroativa.
- As 173 notas finais de 2025 são relatos de diferentes ofertas. O painel verifica ano, cobertura de 0 a 100, soma e pelo menos dez relatos por intervalo. Células inválidas retiram a distribuição inteira. A comparação digitada no painel só destaca uma faixa no navegador. Não gera registro, requisição ou previsão por curso.
- Cenários, calendário, revisão, último mês com checklist marcado e cursos salvos reaparecem quando há progresso local. A retomada do cenário envia os dados por POST apenas após o clique. A seleção do mês e os filtros por disciplina agora compartilham o mesmo formulário mesmo sem scripts.
- A página inicial consulta a mesma condição de disponibilidade do formulário de relatos. O banco hospedado continua sem alterações. Permanecem os limites de MP-07 e MP-08. O piloto de MP-09 continua gratuito.

A verificação inclui 211 testes de servidor, 941 URLs e 29 roteiros de navegador. O novo teste de entrada pode ser repetido com `python tests/browser_inicio_integrado.py http://127.0.0.1:8000`. Os percursos em rede lenta cobrem as cinco jornadas com e sem JavaScript. As verificações móveis aqui foram por emulação em Chromium. Ainda falta validação em aparelho físico.

No perfil de laboratório da primeira entrega, a mediana da página inicial foi 900 ms e o pior LCP das 15 amostras foi 1.148 ms. O CLS medido foi zero. O ensaio mede as páginas servidas localmente e não estima o tempo de inicialização do Render.
