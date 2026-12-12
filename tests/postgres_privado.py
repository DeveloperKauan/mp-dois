"""Exercita apenas um cluster novo em diretório temporário e porta local aleatória."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path
import secrets
import socket
import subprocess
from tempfile import TemporaryDirectory

import psycopg

from relatos_operacoes import enviar, nova_operacao, CONSENTIMENTO
from relatos_postgres import RelatosPostgres


@contextmanager
def banco():
    with TemporaryDirectory() as raiz:
        senha = secrets.token_urlsafe(32)
        arq = Path(raiz) / 'senha'
        arq.write_text(senha)
        pg = str(Path(raiz) / 'dados')
        subprocess.run(['initdb', '-D', pg, '-U', 'postgres', '--locale=C', '-E', 'UTF8',
                        '-A', 'scram-sha-256', '--pwfile', str(arq)], check=True, stdout=subprocess.DEVNULL)
        arq.unlink()
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0))
            porta = sock.getsockname()[1]
        opcoes = f"-h 127.0.0.1 -p {porta} -c unix_socket_directories='' -c log_min_error_statement=panic"
        with (Path(raiz) / 'servidor.log').open('w') as log:
            subprocess.run(['pg_ctl','-D',pg,'-o',opcoes,'-w','start'],stdout=log,stderr=log,check=True)
            try:
                def conectar(papel="postgres"):
                    return psycopg.connect(host='127.0.0.1', port=porta, dbname='postgres', user='postgres',
                                           password=senha, options=f"-c role={papel}", connect_timeout=3)
                yield conectar
            finally:
                subprocess.run(['pg_ctl','-D',pg,'-m','fast','-w','stop'],stdout=log,check=True)


def negado(conectar, papel, consulta):
    try:
        with conectar(papel) as c:
            c.execute(consulta)
    except psycopg.errors.InsufficientPrivilege:
        return
    raise AssertionError(f"Acesso inesperado para {papel}")


def testar(conectar):
    with conectar() as c:
        c.execute("CREATE ROLE anon; CREATE ROLE authenticated")
    with conectar() as c:
        c.autocommit = True
        c.execute(Path("banco/relatos_2027.sql").read_text())
    for papel in ('anon', 'authenticated', 'mp_ingestao'):
        negado(conectar, papel, "SELECT recibo FROM mp_privado.relatos")
        negado(conectar, papel, "DELETE FROM mp_privado.relatos")
        if papel != 'mp_ingestao':
            negado(conectar, papel, "SELECT mp_privado.registrar(NULL,NULL,NULL,NULL)")
    negado(conectar, 'mp_moderacao', "UPDATE mp_privado.relatos SET dados = '{}'::jsonb")
    negado(conectar, 'mp_moderacao', "SELECT assinatura FROM mp_privado.relatos")
    # Mesmo com GRANT de leitura acidental as linhas ficam bloqueadas por RLS.
    with conectar() as c:
        c.execute("GRANT USAGE ON SCHEMA mp_privado TO anon")
        c.execute("GRANT SELECT ON mp_privado.relatos TO anon")
    adapter = RelatosPostgres(lambda: conectar("mp_ingestao"))
    segredo = secrets.token_bytes(32)
    chave = nova_operacao()

    def postar(operacao, nota="71,4"):
        return enviar(operacao, dict(oferta="6a1ee0bdb1bc744f", grupo="A", cota="EP", nota=nota,
                                     ano="2027", semestre="1º semestre", confirmado=CONSENTIMENTO),
                      armazenamento=adapter, segredo=segredo, oferta_valida=lambda *a: True,
                      reserva_valida=lambda *a: True)

    with ThreadPoolExecutor(max_workers=8) as equipe:
        respostas = list(equipe.map(postar, [chave] * 16))
    assert {r.estado for r in respostas} == {"confirmado"}, respostas[0].estado
    recibo = respostas[0].recibo
    assert recibo and {r.recibo for r in respostas} == {recibo}
    conflito = postar(chave, "55")
    assert conflito.estado == "conflito" and not conflito.recibo
    segundo = postar(nova_operacao())
    assert segundo.estado == "confirmado" and segundo.recibo != recibo
    with conectar("anon") as c:
        assert c.execute("SELECT count(*) FROM mp_privado.relatos").fetchone() == (0,)
    with conectar("mp_moderacao") as c:
        assert c.execute("SELECT estado FROM mp_privado.relatos").fetchall() == [('pendente',)] * 2
        for codigo, estado in [(recibo, 'aceito'), (segundo.recibo, 'rejeitado')]:
            assert c.execute("UPDATE mp_privado.relatos SET estado=%s WHERE recibo=%s",
                             (estado, codigo)).rowcount == 1
        assert c.execute("UPDATE mp_privado.relatos SET estado='aceito'").rowcount == 0
    assert postar(chave).recibo == recibo
    with conectar("mp_moderacao") as c:
        assert c.execute("DELETE FROM mp_privado.relatos WHERE recibo=%s", (recibo,)).rowcount == 1
    print("OK · RLS, privilégios, 16 envios concorrentes, conflito, nova operação, moderação e retirada")


if __name__ == '__main__':
    with banco() as abrir:
        testar(abrir)
