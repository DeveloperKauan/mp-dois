"""Contagens opcionais: só categorias, nunca o que a pessoa digitou ou escolheu."""
from unittest import TestCase
from unittest.mock import patch

from app import app
from metricas_produto import registrar

CURSO = "6a1ee0bdb1bc744f"


class MetricasProduto(TestCase):
    def setUp(self):
        self.c = app.test_client()

    def test_fora_do_escopo_ou_desligado_nao_logam(self):
        with app.app_context(), patch.dict(app.config, PROVAO_CONTAGENS_ATIVAS=False):
            with self.assertNoLogs("meuprovao.contagens", "INFO"):
                self.assertFalse(registrar("convite_aberto", "home"))
        with app.app_context(), patch.dict(app.config, PROVAO_CONTAGENS_ATIVAS=True):
            with self.assertNoLogs("meuprovao.contagens", "INFO"):
                self.assertFalse(registrar("convite_aberto", "texto-livre"))
                self.assertFalse(registrar("campo-do-estudante", "home"))

    def test_o_programa_de_contagem_so_carrega_quando_ligado(self):
        for rota in ("/", "/inicio", "/calculadora", "/monitoria", "/sobre"):
            for ligado in (False, True):
                with patch.dict(app.config, PROVAO_CONTAGENS_ATIVAS=ligado):
                    self.assertEqual(self.c.get(rota).text.count("/static/monitoria.js"), int(ligado), rota)

    def test_convites_sem_notas_nem_identificadores(self):
        with patch.dict(app.config, PROVAO_CONTAGENS_ATIVAS=True):
            with self.assertLogs("meuprovao.contagens", "INFO") as logs:
                for origem in ("capa", "resultado", "rodape", "curso", "painel"):
                    r = self.c.post("/eventos/monitoria", data=dict(evento="grupo_aberto", origem=origem, nota="72,69"))
                    self.assertEqual(r.status_code, 204)
                    self.assertIn(f"evento=convite_aberto modo={origem}", logs.output[-1])
                invalido = self.c.post("/eventos/monitoria", data=dict(evento="grupo_aberto", origem="72,69"))
                self.assertEqual(invalido.status_code, 400)
            self.assertEqual(len(logs.output), 5)
            self.assertNotIn("72,69", str(logs.output))

    def test_uso_das_ferramentas_vira_categoria(self):
        usos = (
            (lambda: self.c.get("/cursos-e-vagas?q=MARCADOR-LIVRE-SINTETICO"), "busca_curso modo=vazia"),
            (lambda: self.c.get("/cursos-e-vagas?q=medicina"), "busca_curso modo=com_resultado"),
            (lambda: self.c.get("/ofertas/2026/" + CURSO), "ficha_aberta modo=geral"),
            (lambda: self.c.post("/calculadora", data={"calcular": "1", "s1_mat": "17", "curso": CURSO}), "simulacao_resultado modo=geral"),
            (lambda: self.c.get("/agenda"), "agenda_consultada modo=pagina"),
            (lambda: self.c.post("/prepara/corrigir", data={"item": 9, "resposta": 1}), "treino_corrigido modo=revisao"),
        )
        with patch.dict(app.config, PROVAO_CONTAGENS_ATIVAS=True, PROVAO_VERSAO_CONTAGENS="candidato-1"):
            for usar, esperado in usos:
                with self.assertLogs("meuprovao.contagens", "INFO") as logs:
                    self.assertEqual(usar().status_code, 200, esperado)
                self.assertEqual(len(logs.output), 1, esperado)
                self.assertIn("versao=candidato-1 evento=" + esperado, logs.output[0])
                for particular in ("MARCADOR-LIVRE-SINTETICO", "medicina", CURSO, "17"):
                    self.assertNotIn(particular, logs.output[0].split("versao=", 1)[1])
