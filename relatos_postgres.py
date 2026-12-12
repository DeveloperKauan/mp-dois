"""Adaptador opcional de homologação. Nunca instala credenciais ou ativa a coleta."""
from relatos_operacoes import Conflito, Incerto, Indisponivel, nova_operacao


class RelatosPostgres:
    """A fábrica fornece uma nova conexão psycopg com o papel mp_ingestao."""

    def __init__(self, conectar):
        self.conectar = conectar

    def registrar(self, operacao: bytes, assinatura: bytes, conteudo: bytes) -> str:
        encaminhado = False
        try:
            with self.conectar() as db:
                if db.autocommit:
                    raise ValueError("É necessária uma transação.")
                db.execute("SET TRANSACTION ISOLATION LEVEL READ COMMITTED")
                db.execute("SET LOCAL statement_timeout = '4s'")
                encaminhado = True
                recibo, = db.execute(
                    "SELECT mp_privado.registrar(%s, %s, %s::jsonb, %s)",
                    (operacao, assinatura, conteudo.decode('utf-8'), nova_operacao())
                ).fetchone()
            # O contexto da conexão precisa confirmar o COMMIT antes do retorno.
        except Exception:
            if encaminhado:
                raise Incerto from None
            raise Indisponivel from None
        if recibo is None:
            raise Conflito
        return recibo
