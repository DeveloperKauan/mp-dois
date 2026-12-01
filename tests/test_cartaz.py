import unittest
from datetime import date
from unittest.mock import patch

from app import app
from edicao import proxima_data
from ofertas import catalogo


class CartazTest(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_erro_tem_marca_status_corretos_e_retomada(self):
        for caminho in ("/endereco-errado", "/ofertas/2026/errada"):
            resposta = self.client.get(caminho)
            self.assertEqual(resposta.status_code, 404)
            self.assertEqual(resposta.headers["X-Robots-Tag"], "noindex")
            self.assertIn("no-store", resposta.headers["Cache-Control"])
            self.assertIn("Não encontramos essa página", resposta.text)
            self.assertIn("Encontrar meu curso", resposta.text)
        erro_api = self.client.get("/api/nao-existe")
        self.assertEqual(erro_api.status_code, 404)
        self.assertTrue(erro_api.is_json)

    def test_relato_indisponivel_nao_coleta_dados(self):
        with patch.dict(app.config, {"PROVAO_RELATOS_DISPONIVEIS": False}):
            get = self.client.get("/formulario?enviado=1")
            self.assertEqual(get.status_code, 200)
            self.assertIn("Envio indisponível", get.text)
            self.assertNotIn('id="dataForm"', get.text)
            self.assertNotIn("Relato enviado", get.text)
            self.assertIn("no-store", get.headers["Cache-Control"])
            self.assertEqual(self.client.post("/formulario").status_code, 503)

    def test_relato_ativo_preserva_formulario_e_mostra_validacao(self):
        with patch.dict(app.config, {"PROVAO_RELATOS_DISPONIVEIS": True}):
            get = self.client.get("/formulario")
            self.assertIn('id="dataForm"', get.text)
            resposta = self.client.post("/formulario", data={"nota": "999", "nome": "Aluna de teste"})
            self.assertEqual(resposta.status_code, 400)
            self.assertIn("Confira a oferta", resposta.text)
            self.assertIn("no-store", resposta.headers["Cache-Control"])

    def test_resultado_junto_do_curso_sem_nova_url(self):
        codigo = next(c for c, o in catalogo().items() if "Estatística e Ciência de Dados" in o["curso"])
        rota = f"/ofertas/2026/{codigo}"
        resposta = self.client.post(rota, headers={"X-Meu-Provao": "retorno"},
                                    data={"tipo_resultado": "acertos_2025", "valor_resultado": "30"})
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.headers["Cache-Control"], "private, no-store")
        self.assertEqual(resposta.headers["X-Robots-Tag"], "noindex")
        self.assertNotIn("<html", resposta.text)
        for texto in ("47,45%", "2,99%", "49,56%", "310.314", "Sem dados para prever"):
            self.assertIn(texto, resposta.text)
        invalida = self.client.post(rota, headers={"X-Meu-Provao": "retorno"},
                                  data={"tipo_resultado": "acertos_2025", "valor_resultado": "89"})
        self.assertIn("0 a 88", invalida.text)
        self.assertNotIn("47,45%", invalida.text)

    def test_home_usa_proximo_evento_com_prazo(self):
        self.assertEqual(proxima_data(date(2026, 11, 30)).ancora, "gabarito")
        self.assertEqual(proxima_data(date(2026, 12, 8)).ancora, "resposta-gabarito")
        self.assertIsNone(proxima_data(date(2027, 2, 15)))
