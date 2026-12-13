from unittest import TestCase
from unittest.mock import patch

from app import app
from metricas_produto import registrar


class MetricasProduto(TestCase):
    def test_fora_do_escopo_ou_desligado_nao_logam(self):
        with app.app_context(), patch.dict(app.config, PROVAO_CONTAGENS_ATIVAS=False):
            with self.assertNoLogs("meuprovao.contagens", "INFO"):
                self.assertFalse(registrar("convite_aberto", "home"))
        with app.app_context(), patch.dict(app.config, PROVAO_CONTAGENS_ATIVAS=True):
            with self.assertNoLogs("meuprovao.contagens", "INFO"):
                self.assertFalse(registrar("convite_aberto", "texto-livre"))
                self.assertFalse(registrar("campo-do-estudante", "home"))

    def test_convites_sem_notas_nem_identificadores(self):
        c = app.test_client()
        for rota in ("/simular", "/inicio", "/sobre", "/planejar"):
            with patch.dict(app.config, PROVAO_CONTAGENS_ATIVAS=False):
                self.assertNotIn("/static/monitoria.js", c.get(rota).text)
            with patch.dict(app.config, PROVAO_CONTAGENS_ATIVAS=True):
                self.assertEqual(c.get(rota).text.count("/static/monitoria.js"), 1)
        with patch.dict(app.config, PROVAO_CONTAGENS_ATIVAS=True):
            with self.assertLogs("meuprovao.contagens", "INFO") as logs:
                for origem in ("capa", "resultado", "rodape"):
                    r = c.post("/eventos/monitoria", data=dict(evento="grupo_aberto", origem=origem, nota="72,69"))
                    self.assertEqual(r.status_code, 204)
                    self.assertIn(f"evento=convite_aberto modo={origem}", logs.output[-1])
                invalido = c.post("/eventos/monitoria", data=dict(evento="grupo_aberto", origem="72,69"))
                self.assertEqual(invalido.status_code, 400)
            self.assertEqual(len(logs.output), 3)
            self.assertNotIn("72,69", str(logs.output))

    def test_busca_e_calculo_emitem_categorias_sem_valores(self):
        with patch.dict(app.config, PROVAO_CONTAGENS_ATIVAS=True, PROVAO_VERSAO_CONTAGENS="candidato-1"):
            c = app.test_client()
            with self.assertLogs("meuprovao.contagens", "INFO") as ls:
                self.assertEqual(c.get("/cursos-e-vagas?q=MARCADOR-LIVRE-SINTETICO").status_code, 200)
                self.assertEqual(c.post("/planejar", data={"coorte": "regular_2027", "p1": "61"}).status_code, 200)
            self.assertEqual(len(ls.output), 2)
            self.assertIn("versao=candidato-1 evento=busca_curso modo=vazia", ls.output[0])
            self.assertIn("evento=simulacao_resultado modo=geral", ls.output[1])
            self.assertNotIn("MARCADOR-LIVRE-SINTETICO", str(ls.output))
            self.assertNotIn("61", ls.output[1].split("versao=", 1)[1])

    def test_guia_sem_identificadores_ou_termos_de_busca(self):
        c = app.test_client()
        with patch.dict(app.config, PROVAO_CONTAGENS_ATIVAS=False):
            self.assertNotIn('/static/monitoria.js', c.get('/').text)
        with patch.dict(app.config, PROVAO_CONTAGENS_ATIVAS=True):
            with self.assertLogs("meuprovao.contagens", "INFO") as logs:
                self.assertIn('/static/monitoria.js', c.get('/?q=MARCADOR-PRIVADO').text)
                c.get('/?curso=6a1ee0bdb1bc744f')
                c.get('/agenda')
                c.post('/prepara/corrigir', data={'item':9,'resposta':1})
            self.assertEqual(len(logs.output), 4)
            self.assertIn('modo=revisao', logs.output[-1])
            self.assertNotIn('MARCADOR-PRIVADO', str(logs.output))
            self.assertNotIn('6a1ee0bdb1bc744f', str(logs.output))
