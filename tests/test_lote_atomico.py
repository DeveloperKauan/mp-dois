"""B02: arquivos sintéticos locais; jamais escrever no banco ou em static."""
import hashlib
import json
import shutil
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from app import app
from dados_planejamento import PASTA_P2, carregar_versao, lote_ativo, validar_lote
from pesquisa.selecionar_lote import preparar, reverter


ID = "6a1ee0bdb1bc744f"
FICHA = "/ofertas/2026/" + ID
RECORTE = {"grupo_filtro": "A", "reserva_filtro": "exemplo"}
BASE = dict(referencia_id="r", oferta_id=ID, ingresso=2026, semestre=1, grupo="A",
            modalidade_reserva_id="exemplo", modalidade_rotulo="Reserva fictícia",
            publicavel=True, n_publicavel=1, tipo="relato_unico", menor_nota="73.001",
            autorizacao_individual=True, escala_id="boletim_2025_0_100",
            uso=["comparar_mesma_escala"], fonte_id="f")


def escrever(pasta, versao, referencias, **meta):
    pasta.mkdir(exist_ok=True)
    hashes = {}
    for arquivo, itens in {"referencias_oferta.json": referencias, "trajetorias.json": []}.items():
        dados = json.dumps(itens).encode()
        (pasta / arquivo).write_bytes(dados)
        hashes[arquivo] = hashlib.sha256(dados).hexdigest()
    m = dict(schema_version=1, dataset_version=versao, arquivos=hashes,
             fontes=[dict(fonte_id="f", publicavel=True, rotulo="Somente teste")])
    (pasta / "manifesto.json").write_text(json.dumps(dict(m, **meta)))


class LoteAtomico(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.origem, self.repo = Path(tmp.name) / "entrada", Path(tmp.name) / "repo"
        config = patch.dict(app.config, PROVAO_LOTE_PUBLICO=self.repo)
        config.start()
        self.addCleanup(config.stop)
        self.c = app.test_client()

    def test_promocao_leitura_por_requisicao_e_rollback(self):
        escrever(self.origem, "um", [BASE])
        um = preparar(self.origem, self.repo)
        self.assertIn("73,001", self.c.post(FICHA, data=RECORTE).text)
        with app.test_request_context("/planejar"):
            anterior = lote_ativo()
            escrever(self.origem, "dois", [dict(BASE, menor_nota="80.999")])
            dois = preparar(self.origem, self.repo)
            self.assertIs(anterior, lote_ativo())  # request iniciada antes da promoção
        ficha = self.c.post(FICHA, data=RECORTE).text
        self.assertIn("80,999", ficha)
        self.assertNotIn("73,001", ficha)
        self.assertEqual(dois, preparar(self.origem, self.repo))  # idempotente
        self.assertEqual(um, reverter(self.repo))
        self.assertIn("73,001", self.c.post(FICHA, data=RECORTE).text)
        self.assertNotIn("73,001", self.c.post(FICHA, data=dict(RECORTE, grupo_filtro="B")).text)

    def test_rejeicao_sem_tocar_ativo(self):
        escrever(self.origem, "bom", [BASE])
        preparar(self.origem, self.repo)
        antes = (self.repo / "ativo.json").read_bytes()
        for casos in ([dict(BASE, escala_id=None)], [BASE, BASE], [dict(BASE, edicao_prova=2024)],
                      [dict(BASE, menor_nota=73.001)], [dict(BASE, semestre=True)]):
            with self.subTest(casos=casos):
                escrever(self.origem, "ruim", casos)
                with self.assertRaises(ValueError):
                    preparar(self.origem, self.repo)
        escrever(self.origem, "ruim", [BASE])
        (self.origem / "trajetorias.json").write_text(" ")
        with self.assertRaisesRegex(ValueError, "Hash"):
            preparar(self.origem, self.repo)
        escrever(self.origem, "ruim", [BASE])
        m = self.origem / "manifesto.json"
        m.write_text('{"schema_version":1,' + m.read_text()[1:])
        with self.assertRaisesRegex(ValueError, "duplicada"):
            preparar(self.origem, self.repo)
        self.assertEqual(antes, (self.repo / "ativo.json").read_bytes())
        self.assertIn("73,001", self.c.post(FICHA, data=RECORTE).text)

    def test_reversao_apos_promover_nova_versao_durante_fallback(self):
        escrever(self.origem, "a", [BASE])
        a = preparar(self.origem, self.repo)
        escrever(self.origem, "b", [dict(BASE, menor_nota="79.011")])
        b = preparar(self.origem, self.repo)
        (self.repo / "versoes" / b / "lote" / "manifesto.json").write_text("{}")
        carregar_versao.cache_clear()
        self.assertIn("73,001", self.c.post(FICHA, data=RECORTE).text)
        escrever(self.origem, "c", [dict(BASE, menor_nota="80.999")])
        c = preparar(self.origem, self.repo)
        self.assertNotEqual(c, a)
        self.assertIn("80,999", self.c.post(FICHA, data=RECORTE).text)
        self.assertEqual(a, reverter(self.repo))
        self.assertIn("73,001", self.c.post(FICHA, data=RECORTE).text)
        self.assertEqual(c, reverter(self.repo))
        self.assertIn("80,999", self.c.post(FICHA, data=RECORTE).text)

    def test_versao_ilegivel_em_novo_worker_e_opcional_ausente(self):
        # Primeiro nível de retorno: versão válida anterior. Sem ela: núcleo público.
        escrever(self.origem, "um", [BASE])
        um = preparar(self.origem, self.repo)
        escrever(self.origem, "dois", [dict(BASE, menor_nota="80.999")])
        dois = preparar(self.origem, self.repo)
        for digest in (dois, um):
            arq = self.repo / "versoes" / digest / "lote" / "manifesto.json"
            arq.write_text("{}")
            carregar_versao.cache_clear()  # simula outro worker
            if digest == dois:
                self.assertIn("73,001", self.c.post(FICHA, data=RECORTE).text)
        self.assertNotIn("73,001", self.c.post(FICHA, data=RECORTE).text)
        for rota in ("/cursos-e-vagas", "/estudar", "/planejar"):
            self.assertEqual(200, self.c.get(rota, follow_redirects=True).status_code)

    def test_ambos_v1_nao_inventam_projecao_ou_nota(self):
        p2 = validar_lote(PASTA_P2)
        escrever(self.origem, "externo-vazio", [])
        ext = validar_lote(self.origem)
        self.assertEqual({k: v for k, v in ext.items() if k != "versao"},
                         {k: v for k, v in p2.items() if k != "versao"})
        preparar(PASTA_P2, self.repo)
        r = self.c.post("/planejar", data=dict(coorte="historico_2025", p1="55", p2="56", meta="75"))
        self.assertIn("Entre 52 relatos", r.text)
        self.assertNotIn("acertos projetados", r.text)
        self.assertEqual("embarcado", reverter(self.repo))
        with app.test_request_context():
            self.assertEqual(p2["versao"], lote_ativo()["versao"])

    def test_mesma_referencia_publica_nos_dois_formatos(self):
        # Mantém os 16 arquivos do retrato; muda somente a coleção de referências.
        p2 = self.origem / "p2"
        shutil.copytree(PASTA_P2.parent, self.origem)
        arq = p2 / "referencias_oferta.json"
        ref = json.loads(arq.read_bytes())
        ref["notas_por_oferta"] = [BASE]
        arq.write_text(json.dumps(ref))
        m = p2 / "manifesto.json"
        meta = json.loads(m.read_bytes())
        meta["dataset_version"] = "p2-fixture"
        meta["arquivos_sha256"][arq.name] = hashlib.sha256(arq.read_bytes()).hexdigest()
        meta["fontes"]["f"] = {"rotulo": "Somente teste", "publicavel": True}
        m.write_text(json.dumps(meta))
        escrever(self.origem / "externo", "externo", [BASE])
        self.assertEqual(validar_lote(p2)["referencias"],
                         validar_lote(self.origem / "externo")["referencias"])
        preparar(p2, self.repo)
        self.assertIn("73,001", self.c.post(FICHA, data=RECORTE).text)

    def test_protecao_faixa_e_nulos(self):
        item = dict(BASE, tipo="faixa", faixa={"de": "70", "ate": "80"}, n_publicavel=12,
                    estabilidade_validada=True, autorizacao_individual=False)
        for extra, visivel in [({}, False), ({"protecao_validada": True, "n_publicavel": 9}, False),
                               ({"protecao_validada": True}, True)]:
            escrever(self.origem, "faixa", [dict(item, **extra)])
            refs = validar_lote(self.origem)["por_id"]
            self.assertEqual(bool(refs), visivel)
            if visivel:
                self.assertIsNone(refs["r"]["menor_nota"])
                self.assertEqual(refs["r"]["faixa"], item["faixa"])
