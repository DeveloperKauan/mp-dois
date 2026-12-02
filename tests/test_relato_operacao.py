"""B13: só dados inventados e armazenamento descartável."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import tempfile
from threading import Barrier
import unittest

from flask import Flask, make_response, request

from pesquisa.relatos_sqlite import RelatosSQLite
from relatos_operacoes import CONSENTIMENTO, enviar, nova_operacao


DADOS = dict(oferta="oferta-fixture", grupo="A", cota="reserva-fixture", nota="72,340",
             ano="2026", semestre="1º semestre", confirmado=CONSENTIMENTO,
             nome="Nome fictício que não precisa ser coletado", email="nao-coletar@example.test")


class RelatoOperacaoTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = Path(tmp.name) / "teste.db"
        self.db.touch(mode=0o600)
        self.adapter = RelatosSQLite(self.db)

    def enviar(self, chave, dados=DADOS, storage=None, segredo=b"\x12" * 32):
        return enviar(chave, dados, armazenamento=storage if storage is not None else self.adapter,
                      segredo=segredo, oferta_valida=lambda o, ano, sem: o == "oferta-fixture"
                      and ano in (None, 2026) and sem in (None, 1),
                      reserva_valida=lambda g, r: (g, r) == ("A", "reserva-fixture"))

    def registros(self):
        with closing(sqlite3.connect(self.db)) as c:
            return c.execute("SELECT operacao, assinatura, recibo, conteudo FROM relatorio_privado").fetchall()

    def test_timeout_apos_commit_retorna_mesmo_recibo_apos_reabrir(self):
        teste = self

        class AtrasoDepoisDoCommit:
            def registrar(self, *args):
                self.recibo = teste.adapter.registrar(*args)
                raise TimeoutError("Resposta perdida depois do commit")

        atraso = AtrasoDepoisDoCommit()
        chave = nova_operacao()
        resultado = self.enviar(chave, storage=atraso)
        self.assertEqual((resultado.estado, resultado.recibo), ("incerto", None))
        self.assertEqual(len(self.registros()), 1)
        retomada = self.enviar(chave, storage=RelatosSQLite(self.db))
        self.assertEqual((retomada.estado, retomada.recibo), ("confirmado", atraso.recibo))
        self.assertEqual(len(self.registros()), 1)

    def test_dois_envios_simultaneos_identicos(self):
        pronto = Barrier(2)
        chave = nova_operacao()

        def envio(_):
            pronto.wait(timeout=3)
            return self.enviar(chave)

        with ThreadPoolExecutor(max_workers=2) as executor:
            a, b = executor.map(envio, range(2))
        self.assertEqual(a.estado, "confirmado")
        self.assertEqual(a, b)
        self.assertEqual(len(self.registros()), 1)

    def test_conteudo_diferente_na_mesma_chave_e_conflito(self):
        chave = nova_operacao()
        recebido = self.enviar(chave)
        for nota in ("72,341", "72,34"):  # mudar precisão declarada também muda o conteúdo
            conflitante = self.enviar(chave, dict(DADOS, nota=nota))
            self.assertEqual((conflitante.estado, conflitante.recibo), ("conflito", None))
        self.assertEqual(recebido, self.enviar(chave, dict(DADOS, nota="072.340")))
        self.assertEqual(len(self.registros()), 1)

    def test_dois_envios_simultaneos_diferentes_nao_substituem_o_vencedor(self):
        pronto = Barrier(2)
        chave = nova_operacao()

        def envio(nota):
            pronto.wait(timeout=3)
            return self.enviar(chave, dict(DADOS, nota=nota))

        notas = ["72,340", "82,340"]
        with ThreadPoolExecutor(max_workers=2) as executor:
            a, b = executor.map(envio, notas)
        self.assertEqual({a.estado, b.estado}, {"confirmado", "conflito"})
        resultados = [a, b]
        vencedor = next(i for i, r in enumerate(resultados) if r.estado == "confirmado")
        perda = resultados[1 - vencedor]
        self.assertIsNone(perda.recibo)
        self.assertEqual(len(self.registros()), 1)
        self.assertEqual(json.loads(self.registros()[0][3])["nota_decimal"],
                         notas[vencedor].replace(",", "."))

    def test_operacoes_distintas_com_mesma_nota_sao_duas_linhas(self):
        resultados = [self.enviar(nova_operacao()) for _ in range(2)]
        self.assertTrue(all(r.estado == "confirmado" for r in resultados))
        self.assertNotEqual(resultados[0].recibo, resultados[1].recibo)
        linhas = self.registros()
        self.assertEqual(len(linhas), 2)
        self.assertNotEqual(linhas[0][1], linhas[1][1])
        self.assertEqual(linhas[0][3], linhas[1][3])

    def test_banco_indisponivel_nao_cria_recibo_nem_recria_banco(self):
        self.db.unlink()
        r = self.enviar(nova_operacao())
        self.assertEqual((r.estado, r.recibo), ("indisponivel", None))
        self.assertFalse(self.db.exists())

    def test_validacao_sem_arredondar_nem_aceitar_consentimento_generico(self):
        for nota in ("", "0e1", "NaN", "100,0000000000001", "-0", "0000", "72,3,2"):
            with self.subTest(nota=nota):
                r = self.enviar(nova_operacao(), dict(DADOS, nota=nota))
                self.assertEqual((r.estado, r.campos), ("invalido", ("nota",)))
        for campo, valor in (("confirmado", "on"), ("semestre", "3"), ("grupo", "D"),
                             ("oferta", "desconhecida"), ("ano", "2025")):
            with self.subTest(campo=campo):
                self.assertIn(campo if campo != "ano" else "oferta",
                              self.enviar(nova_operacao(), dict(DADOS, **{campo: valor})).campos)
        self.assertEqual(("operacao",), self.enviar("curta", DADOS).campos)
        self.assertEqual("indisponivel", self.enviar(nova_operacao(), segredo=b"curto").estado)
        self.assertEqual(self.registros(), [])
        for nota in ("0", "99,9999999999999", "100,0000"):
            self.assertEqual(self.enviar(nova_operacao(), dict(DADOS, nota=nota)).estado, "confirmado")

    def test_conteudo_e_chave_brutos_nao_saem_do_nucleo(self):
        chave = nova_operacao()
        r = self.enviar(chave)
        operacao, assinatura, recibo, conteudo = self.registros()[0]
        self.assertNotEqual(chave, recibo)
        self.assertNotIn(chave.encode(), operacao)
        self.assertNotIn(b"72.340", assinatura)
        self.assertNotIn("72.340", repr(r))
        self.assertNotIn(DADOS["nome"].encode(), conteudo)
        self.assertNotIn(DADOS["email"].encode(), conteudo)
        self.assertEqual(json.loads(conteudo)["nota_decimal"], "72.340")

    def test_contrato_http_local_sem_fingir_sucesso_em_get(self):
        # Rota descartável do ensaio; produção continua desligada deste adapter.
        app = Flask(__name__)

        @app.route("/ensaio", methods=("GET", "POST"))
        def ensaio():
            if request.method == "GET":
                return "Formulário", 200
            r = self.enviar(request.form.get("operacao"), request.form)
            ret = make_response(r.recibo or r.estado, 200 if r.recibo else 400)
            ret.cache_control.no_store = True
            return ret

        with app.test_client() as c:
            g = c.get("/ensaio?enviado=1")
            self.assertEqual(g.text, "Formulário")
            self.assertEqual(self.registros(), [])
            p = c.post("/ensaio", data=dict(DADOS, operacao=nova_operacao()))
            self.assertEqual(p.status_code, 200)
            self.assertEqual(p.text, self.registros()[0][2])
            self.assertEqual(p.headers["Cache-Control"], "no-store")
            self.assertNotIn("Location", p.headers)
