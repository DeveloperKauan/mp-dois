-- Piloto privado para um banco novo de homologação. Nada no schema public.
-- Sem concessões a contas de serviço ou usuários da aplicação por padrão.
BEGIN;
CREATE ROLE mp_ingestao NOLOGIN NOBYPASSRLS;
CREATE ROLE mp_registro NOLOGIN NOBYPASSRLS;
CREATE ROLE mp_moderacao NOLOGIN NOBYPASSRLS;
CREATE SCHEMA mp_privado;
REVOKE ALL ON SCHEMA mp_privado FROM PUBLIC;
GRANT USAGE ON SCHEMA mp_privado TO mp_ingestao, mp_registro, mp_moderacao;

CREATE TABLE mp_privado.relatos (
    operacao bytea PRIMARY KEY CHECK (octet_length(operacao) = 32),
    assinatura bytea NOT NULL CHECK (octet_length(assinatura) = 32),
    recibo text NOT NULL UNIQUE CHECK (recibo ~ '^[A-Za-z0-9_-]{43}$'),
    dados jsonb NOT NULL,
    criado_em timestamptz NOT NULL DEFAULT now(),
    estado text NOT NULL DEFAULT 'pendente' CHECK (estado IN ('pendente', 'aceito', 'rejeitado')),
    CHECK (jsonb_typeof(dados) = 'object' AND
           dados ?& ARRAY['versao','ano_ingresso','semestre','oferta_id','grupo','reserva_id','chamada','nota_decimal','consentimento'] AND
           dados - ARRAY['versao','ano_ingresso','semestre','oferta_id','grupo','reserva_id','chamada','nota_decimal','consentimento'] = '{}'::jsonb),
    CHECK (dados @> '{"versao":1,"ano_ingresso":2027,"semestre":1,"consentimento":"pesquisa-meu-provao-v1"}'),
    CHECK ((dados->>'grupo' IN ('A','B','C') AND dados->>'reserva_id' IN ('EP','PPI')
            AND dados->>'oferta_id' ~ '^[0-9a-f]{16}$'
            AND jsonb_typeof(dados->'nota_decimal') = 'string'
            AND dados->>'nota_decimal' ~ '^[0-9]{1,3}([.][0-9]{1,13})?$'
            AND (dados->>'nota_decimal')::numeric BETWEEN 0 AND 100
            AND (dados->'chamada' = 'null'::jsonb OR dados->>'chamada' ~ '^([1-6]ª chamada|[1-3]ª lista de espera)$')) IS TRUE)
);
REVOKE ALL ON mp_privado.relatos FROM PUBLIC;
ALTER TABLE mp_privado.relatos ENABLE ROW LEVEL SECURITY;
ALTER TABLE mp_privado.relatos FORCE ROW LEVEL SECURITY;

-- O adaptador chama uma única operação. Não recebe leitura da tabela.
GRANT INSERT (operacao, assinatura, recibo, dados), SELECT (operacao, assinatura, recibo)
    ON mp_privado.relatos TO mp_registro;
CREATE POLICY gravar ON mp_privado.relatos FOR INSERT TO mp_registro WITH CHECK (estado = 'pendente');
CREATE POLICY conferir ON mp_privado.relatos FOR SELECT TO mp_registro USING (true);

-- O operador não pode modificar notas, consentimento ou recibos. Nenhum
-- resultado de moderação é automaticamente liberado para a área pública.
GRANT SELECT (recibo, dados, estado, criado_em), UPDATE (estado), DELETE ON mp_privado.relatos TO mp_moderacao;
CREATE POLICY conferir_fila ON mp_privado.relatos FOR SELECT TO mp_moderacao USING (true);
CREATE POLICY decidir ON mp_privado.relatos FOR UPDATE TO mp_moderacao
    USING (estado = 'pendente') WITH CHECK (estado IN ('aceito','rejeitado'));
CREATE POLICY retirar ON mp_privado.relatos FOR DELETE TO mp_moderacao USING (true);

CREATE FUNCTION mp_privado.registrar(chave bytea, selo bytea, corpo jsonb, novo_recibo text)
RETURNS text LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp
AS $$
DECLARE
    anterior bytea;
    comprovante text;
BEGIN
    SELECT assinatura, recibo INTO anterior, comprovante
        FROM mp_privado.relatos WHERE operacao = chave;
    IF NOT FOUND THEN
        INSERT INTO mp_privado.relatos (operacao, assinatura, recibo, dados)
            VALUES (chave, selo, novo_recibo, corpo)
            ON CONFLICT (operacao) DO NOTHING RETURNING recibo INTO comprovante;
        IF FOUND THEN RETURN comprovante; END IF;
        -- Novo snapshot após a confirmação da requisição concorrente.
        SELECT assinatura, recibo INTO STRICT anterior, comprovante
            FROM mp_privado.relatos WHERE operacao = chave;
    END IF;
    IF anterior = selo THEN RETURN comprovante; END IF;
    RETURN NULL;
END;
$$;
REVOKE ALL ON FUNCTION mp_privado.registrar(bytea, bytea, jsonb, text) FROM PUBLIC;
GRANT CREATE ON SCHEMA mp_privado TO mp_registro;
ALTER FUNCTION mp_privado.registrar(bytea, bytea, jsonb, text) OWNER TO mp_registro;
REVOKE CREATE ON SCHEMA mp_privado FROM mp_registro;
GRANT EXECUTE ON FUNCTION mp_privado.registrar(bytea, bytea, jsonb, text) TO mp_ingestao;
COMMIT;
