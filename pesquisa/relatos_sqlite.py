"""Adaptador de laboratório. Banco e recibos são privados; não usar em produção."""
from contextlib import closing
from hmac import compare_digest
from pathlib import Path
import sqlite3

from relatos_operacoes import Conflito, Incerto, Indisponivel, nova_operacao


class RelatosSQLite:
    def __init__(self, caminho):
        self.caminho = Path(caminho)
        if not self.caminho.exists() or self.caminho.stat().st_mode & 0o077:
            raise ValueError("O banco de laboratório deve existir com permissão 0600.")
        with closing(sqlite3.connect(self.caminho)) as c, c:
            c.execute("""CREATE TABLE IF NOT EXISTS relatorio_privado (
                         operacao BLOB PRIMARY KEY NOT NULL, assinatura BLOB NOT NULL,
                         recibo TEXT NOT NULL UNIQUE, conteudo BLOB NOT NULL)""")

    def registrar(self, operacao, assinatura, conteudo):
        # Uma conexão por POST; o lock de escrita cobre leitura + gravação.
        # mode=rw não recria um banco removido (indisponibilidade real).
        confirmando = False
        try:
            with closing(sqlite3.connect(self.caminho.resolve().as_uri() + "?mode=rw", uri=True)) as c:
                c.execute("BEGIN IMMEDIATE")
                achado = c.execute(
                    "SELECT assinatura, recibo FROM relatorio_privado WHERE operacao = ?", (operacao,)
                ).fetchone()
                if achado is not None:
                    if not compare_digest(achado[0], assinatura):
                        raise Conflito
                    return achado[1]  # Gravação confirmada no passado; não toca no conteúdo.
                recibo = nova_operacao()
                c.execute("INSERT INTO relatorio_privado VALUES (?, ?, ?, ?)",
                          (operacao, assinatura, recibo, conteudo))
                confirmando = True
                c.commit()
                return recibo
        except sqlite3.Error:
            # Não devolver detalhes do driver (podem incluir dados da operação).
            if confirmando:
                raise Incerto from None
            raise Indisponivel from None
