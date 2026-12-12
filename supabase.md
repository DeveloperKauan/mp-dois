base de dados do provão paulista
`dados_formulario`
* **id**: Tipo `uuid` 
* **nome**: Tipo `text`.
* **tipo_cota**: Tipo `text`.
* **instituicao**: Tipo `text`.
* **curso**: Tipo `text`.
* **numero_unico**: Tipo `float8` 
* **grupo**: Tipo `text`.

## B13: contrato para uma nova coleta privada, ainda não ativado

O bloco anterior é a documentação legada do repositório, **não** uma auditoria
de um banco hospedado. A rota não escreve mais na tabela antiga. O formulário opera apenas quando
o servidor injeta um adaptador verificado e um segredo de no mínimo 32 bytes.
A aplicação não configura isso automaticamente; SQLite é só de laboratório. O ensaio executável abaixo usa PostgreSQL descartável. Permissões no banco hospedado, retenção, correção e política para menores continuam pendentes.

### Fronteiras

- O servidor gera uma chave aleatória por operação (`nova_operacao()`, 32 bytes),
  transportada no campo oculto de formulário. Não usar URL, telemetria, sessão
  analítica ou armazenamento persistente do navegador. Não multiplicar operações
  durante reenvios de resultado incerto. A próxima operação recebe outra chave
  somente quando a anterior terminar ou for conscientemente abandonada.
- Em POST, validar oferta exata e vínculo no período, grupo/reserva, consentimento
  versionado, limites e decimal. A versão inicial guarda apenas IDs de oferta,
  grupo/reserva, período, chamada opcional, string decimal e aceite. Nunca
  recolher nome, e-mail, anexo, texto livre ou timestamps fornecidos pelo aluno
  nessa operação. O conteúdo é privado mesmo sem nome. `null` significa não
  informado, e zero é válido. Aceita vírgula e ponto sem float; `72,340` e
  `072.340` normalizam para o mesmo payload, enquanto `72,34` tem precisão
  diferente. Manter texto decimal canônico e, se útil em consulta interna,
  derivar `numeric` sem voltar ao `float8` da tabela antiga.
- O servidor envia ao adaptador só o digest da chave imprevisível, a assinatura
  HMAC-SHA-256 (sobre domínio, digest e JSON canônico) e o conteúdo privado.
  Usar segredo único de pelo menos 256 bits, igual em todas as instâncias;
  não girar ou mudar a versão canônica enquanto operações ainda forem
  recuperáveis sem uma transição que preserve comparações antigas. Testar também
  que catálogo/consentimento de operações em aberto não perdem
  recuperabilidade ao trocar versão. Não registrar chaves, recibos, HMAC,
  conteúdo, requisições ou falhas do driver com seus parâmetros.
- A resposta pública da aplicação só pode ser gerada por confirmação real:
  apresentar recibo pelo POST com `Cache-Control: private, no-store`, sem
  query, header de redirecionamento nem GET de verificação pública. `GET
  /formulario?enviado=1` deve renderizar formulário normal. Quando precisar
  mudar de página, usar mecanismo autorizado que não coloque nota, recibo
  ou token no URL. Verificar origem da submissão e limitar volume, sem registrar
  campos nem carregar analytics/gravadores no formulário. A futura interface
  precisa oferecer canal verificado para correção ou retirada, com procedimento
  privado, sem recusar pedidos só porque o recibo foi perdido.

### Operação transacional desejada no adaptador PostgreSQL/Supabase

Uma chamada de servidor para um endpoint privado. Corpo da resposta do banco
contém **apenas** status e, se autorizado por igualdade de conteúdo, recibo.
Nunca use uma consulta pública por nota ou uma tabela com política permissiva
para IDs difíceis de adivinhar; remover o poder de quem não é o adaptador,
não apenas esconder a interface.

1. Em uma única transação, localizar o digest em uma tabela privada dedicada
   (unicidade por digest, jamais por oferta/nota/nome). Se existir e a assinatura
   coincidir, responder com o recibo original sem update. Se não coincidir,
   responder conflito sem revelar o recibo antigo. Se não existir, inserir
   conteúdo privado e recibo imprevisível na mesma transação. Checar também
   unicidade do recibo. Numa corrida resolver pelo registro vencedor depois que
   ele estiver confirmado. Uma opção no PostgreSQL em `READ COMMITTED` é
   `INSERT ... ON CONFLICT (operacao) DO NOTHING RETURNING ...`; se não
   retornar linha, ler o vencedor em **outro comando**, com snapshot novo
   na mesma transação. Não juntar a busca ao INSERT em uma CTE com o mesmo
   snapshot, nem usar UPSERT atualizador ou separar as etapas em duas chamadas
   HTTP. Confirmar concorrência e isolamento em staging antes de adotar.
2. Mapear confirmação efetivamente persistida para `confirmado`; conflito
   verificado para `conflito`; rejeição de campos antes da escrita para
   `invalido`. Ausência de conexão antes de tentar ou rollback comprovado:
   `indisponivel`. Timeout, conexão perdida após encaminhar o pedido, resposta
   parcial ou erro que não permite provar rollback: `incerto`. Nunca emitir
   recibo nesses últimos estados. No estado incerto, preservar a chave e os
   dados do formulário; o POST idêntico consulta o registro da operação antes
   de inserir. Se voltar conflito, oferecer revisão, não substituição silenciosa.
3. Tabela e corpo da função não ficam disponíveis a anon, authenticated ou
   acesso direto do navegador. Definir acesso mínimo de escrita/leitura
   apenas para a role do adaptador no servidor. Conceder execução de RPC
   explicitamente, sem grant para `PUBLIC`; se usar função com privilégios
   elevados, fixar schema, privilégios e caminho de busca e conferir na
   implantação. Separar publicação de agregados e coleta; confirmar também
   operadores autorizados, retenção e exclusão. Não escrever na tabela legada
   nem promover registros para datasets sem autorização editorial.

Em staging autorizado, rodar concorrência (mesma chave e conteúdo, e conflito),
perda de resposta após commit, operações distintas com mesma nota, replay antes
e depois de rotação/deploy, bloqueio para anon/authenticated, e indisponibilidade
com resultado incerto. Validar por corpus sintético, sem registrar notas
individuais e sem executar contra produção. O reinício da rota com feature flag
deve conseguir manter coleta desligada até essa verificação. Não trocar para o
insert legado como fallback.

### Ensaio reproduzível sem infraestrutura

`python -m unittest discover -s tests -p test_relato_operacao.py -v`

O teste usa arquivo 0600 e notas inventadas; compara quantidade gravada e
recibos após nova conexão. O teste do núcleo usa uma rota descartável. Já o ensaio de interface
`python -m unittest discover -s tests -p test_formulario_relato.py -v`
injeta SQLite temporário na rota do produto, sem usar o Supabase.

O formulário aceita ofertas com grupo e modalidade documentados no edital
de ingresso 2027/1. Boletins de outros períodos/sem período confirmado
têm saída para a equipe, sem serem atribuídos a uma oferta de 2027.
Antes da ativação, a equipe precisa validar canal e procedimento privado
de correção/retirada, retenção, data de abertura e rate limit na borda.
A referência de apoio não confirma que o canal recebe solicitações de
retirada hoje. Falta testar as permissões e o round-trip em staging.

## Ensaio privado do ingresso 2027/1

A migração [relatos_2027.sql](banco/relatos_2027.sql) é específica de um banco novo de teste. Não executá-la com contas do site. Ela cria um esquema privado e três papéis sem login. O processo web usaria apenas a permissão de execução de `mp_ingestao`. A função possui um dono sem login, `mp_registro`, com leitura limitada a três colunas, sem privilégios para alterar ou remover relatos. A moderação em `mp_moderacao` permite consultar a fila, decidir sobre registros pendentes e excluir por recibo após verificar o pedido. Essa decisão não publica dados. A principal defesa é revogar o acesso direto à tabela. RLS forçada também impede que a concessão acidental de SELECT ao papel anônimo exponha linhas.

[RelatosPostgres](relatos_postgres.py) recebe uma fábrica de conexões psycopg 3 sem autocommit. Não há carregamento automático, conexão com o serviço hospedado ou segredo no código. A chave de operação permite repetir uma tentativa após perda de resposta, sem bloquear estudantes diferentes com a mesma nota. Manter o segredo estável durante a janela de repetição. A rotação de segredo, a remoção definitiva e o tratamento de reenvio após exclusão exigem política de retenção antes de habilitar o formulário.

Para repetir localmente com PostgreSQL 16, deixe `initdb` e `pg_ctl` no PATH de um usuário sem privilégios administrativos. O teste cria o próprio cluster em área temporária, usa senha efêmera e escuta somente no loopback. O encerramento do cluster e a remoção dessa área desfazem o ensaio. Nenhum banco existente é migrado.

```sh
python -m pip install 'psycopg[binary]==3.3.10'
PYTHONPATH=. python tests/postgres_privado.py
```

A validação em PostgreSQL 16.2 cobriu dezesseis solicitações da mesma operação concorrendo em oito conexões, recibo estável, conflito, outra operação com nota igual, privilégios, leitura negada mesmo com SELECT acidental, moderação e retirada. O ensaio SQLite continua a simular perda de resposta após o commit. As regras do provedor, restauração de backup e os procedimentos de atendimento precisam ser verificados antes de qualquer coleta real.
