import json
import re
import unittest
from unittest.mock import MagicMock, patch
from types import SimpleNamespace

import app
from ofertas import catalogo, historicos, identidade


class JornadaTest(unittest.TestCase):
    def setUp(self):
        self.client = app.app.test_client()

    def test_busca_nominal_aposentada_sem_consultar_banco(self):
        banco = MagicMock()
        codigo = next(iter(catalogo()))
        with patch.object(app, "supabase_client", banco):
            busca = self.client.post("/search_supabase", json={"grupo": "B"})
            ficha = self.client.get(f"/api/ofertas/{codigo}/relatos")
            self.assertEqual(self.client.get("/api/ofertas/inexistente/relatos").status_code, 404)
        self.assertEqual(busca.status_code, 410)
        self.assertEqual(ficha.status_code, 410)
        self.assertEqual(busca.json["cursos"], "/cursos-e-vagas")
        self.assertTrue(ficha.json["ficha"].endswith("#notas"))
        self.assertEqual(busca.headers["X-Robots-Tag"], "noindex")
        self.assertEqual(ficha.headers["X-Robots-Tag"], "noindex")
        banco.table.assert_not_called()
        for entradas in app.json_data_for_suggestions.values():
            self.assertTrue(all(set(linha) == {"Instituição", "Curso"} for linha in entradas))

    def test_ficha_sem_vinculo_explicita_lacuna(self):
        codigo = next(k for k,o in catalogo().items() if identidade(o) not in historicos())
        resposta = self.client.get("/ofertas/2026/"+codigo)
        self.assertIn("Ainda falta confirmar", resposta.text)
        self.assertIn("Não temos nota de corte oficial verificada", resposta.text)

    def test_da_prova_a_ficha_sem_misturar_escalas(self):
        codigo = next(k for k, o in catalogo().items() if 'Estatística e Ciência de Dados' in o['curso'])
        filtros = {"ano": "2025", "serie": "EM-3ª série", "acertos": 30}
        prova = self.client.post("/analises", data=filtros)
        self.assertNotIn('acertos=30', prova.text)
        self.assertIn('name="acertos" value="30"', prova.text)
        r = self.client.post("/ofertas/2026/"+codigo, data=filtros)
        self.assertEqual(r.headers["Cache-Control"], "private, no-store")
        self.assertIn("30 acertos", r.text)
        self.assertIn("3ª série de 2025", r.text)
        self.assertIn("Esse total não é a nota do boletim", r.text)
        self.assertIn("Conferir meu resultado", r.text)
        self.assertIn("55071/4", r.text)
        self.assertIn("Ver datas e portal da Vunesp", r.text)
        self.assertEqual(r.headers["X-Robots-Tag"], "noindex")
        self.assertNotIn("Você trouxe", self.client.get("/ofertas/2026/"+codigo, query_string={**filtros, "acertos": 89}).text)
        dados = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', r.text).group(1))
        self.assertEqual(dados["@type"], "BreadcrumbList")
        self.assertEqual([o["position"] for o in dados["itemListElement"]], [1, 2, 3])
        self.assertTrue(all("?" not in o["item"] for o in dados["itemListElement"]))

    def test_guia_e_ligacoes(self):
        guia = self.client.get("/estudar")
        for rota in ("/estudar/provas", "/estudar/redacao", "/estudar/edital",
                     "/estudar/vestibulares", "/estudar/leituras", "/estudar/apoio"):
            self.assertIn(f'="{rota}"', guia.text)
        self.assertIn('id="guias-de-estudo"', guia.text)
        provas = self.client.get("/estudar/provas?serie=1")
        self.assertEqual(provas.text.count('stcdndev.blob.core.windows.net/lib/SEED2503/ProvasGabaritos/'), 12)
        self.assertEqual(self.client.get("/guia-do-provao?secao=estudos&serie=2").location,
                         "/estudar/provas?serie=2")
        self.assertEqual(self.client.get("/estudar/material-inexistente").status_code, 404)
        self.assertEqual(self.client.post("/estudar/redacao").status_code, 405)
        self.assertIn("/estudar/provas", self.client.get("/sitemap.xml").text)
        for rota in ("/cartilhas", "/calculadora", "/links", "/vestibulares", "/blog", "/redacoes", "/formulario", "/visualizador_pdf", "/sobre"):
            r = self.client.get(rota, follow_redirects=True)
            self.assertEqual(r.status_code, 200, rota)
            self.assertIn("mp-rodape", r.text, rota)

    def test_galeria_so_pede_campos_publicos_exibidos(self):
        banco = MagicMock()
        consulta = banco.table.return_value.select.return_value
        filtrada = consulta.eq.return_value.order.return_value.order.return_value
        filtrada.eq.return_value.eq.return_value.limit.return_value.execute.return_value = SimpleNamespace(data=[])
        with patch.object(app, "supabase_client", banco):
            r = self.client.get("/redacao/listar?vestibular=provao&ano=2025")
            self.assertEqual(r.status_code, 200)
        campos = banco.table.return_value.select.call_args.args[0]
        self.assertNotIn("monitor_nome", campos)
        self.assertNotIn("arquivo_nome", campos)
        consulta.eq.assert_called_once_with("publica", True)
        with patch.object(app, "supabase_client", None):
            self.assertEqual(self.client.get("/redacao/listar").status_code, 503)
            self.assertEqual(self.client.get("/redacao/listar?ano=inválido").status_code, 400)

    def test_redacao_sem_coletar_dados_e_com_checklist(self):
        banco = MagicMock()
        with patch.object(app, "supabase_client", banco):
            for rota in ("/redacao/enviar", "/redacao/monitor/listar", "/redacao/corrigir", "/redacao/publicar_seed"):
                r = self.client.post(rota, json={"texto": "marcador sintético"})
                self.assertEqual(r.status_code, 503)
                self.assertNotIn("marcador sintético", r.text)
                self.assertEqual(r.json["guia"], "/estudar/redacao")
            banco.table.assert_not_called()
        pagina = self.client.get("/estudar/redacao")
        self.assertIn("Abrir checklist de revisão", pagina.text)
        self.assertNotIn("noindex", pagina.headers.get("X-Robots-Tag", ""))
        filtro = self.client.get("/redacoes?vestibular=provao", follow_redirects=True)
        self.assertEqual(filtro.headers["X-Robots-Tag"], "noindex")

    def test_simulado_responde_na_propria_mesa_sem_publicar_acertos(self):
        url = "/estudar/provas"
        antiga = self.client.get(url + "?serie=2&acertos=50")
        self.assertEqual(antiga.location, url + "?serie=2")
        self.assertEqual(antiga.headers["Cache-Control"], "private, no-store")
        for serie, n in ((2, "351.270"), (3, "310.314")):
            for bruto in ("", "30", "50", "88", "90"):
                dados = {"serie": f"EM-{serie}ª série", "ano": "2025", "acertos": bruto}
                with self.subTest(serie=serie, bruto=bruto), patch("jornada.comparacao") as comparar:
                    resposta = self.client.post(url, data=dados)
                    comparar.assert_not_called()
                    self.assertEqual(resposta.status_code, 200)
                    self.assertEqual(resposta.headers["Cache-Control"], "private, no-store")
                    self.assertIn(n + " provas", resposta.text)
                    self.assertNotIn('class="posicoes"', resposta.text)
                    self.assertNotRegex(resposta.text, r'name="acertos"[^>]*value="[0-9]')
                    self.assertNotIn("acertos=", resposta.text)
        for pontos in (0, 30, 90):
            resposta = self.client.post(url, data={"serie": "EM-1ª série", "acertos": pontos})
            self.assertIn('class="posicoes"', resposta.text)
            self.assertEqual(resposta.headers["Cache-Control"], "private, no-store")
        for nota in ("91", "-1", "30.5", "３０"):
            erro = self.client.post(url, data={"serie": "EM-1ª série", "acertos": nota})
            self.assertEqual(erro.status_code, 400)

    def test_correcao_da_ficha_privada_so_leva_codigo_publico(self):
        codigo = next(iter(catalogo()))
        resposta = self.client.post(f"/ofertas/2026/{codigo}", data={
            "tipo_resultado": "acertos_2025", "valor_resultado": "30",
        })
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.headers["Cache-Control"], "private, no-store")
        self.assertEqual(resposta.headers["Referrer-Policy"], "no-referrer")
        self.assertEqual(resposta.headers["X-Robots-Tag"], "noindex")
        self.assertEqual(re.findall(r'href="([^"]*correcao=[^"]*)"', resposta.text),
                         [f"/estudar/apoio?correcao={codigo}#or-corrigir"])
        apoio = self.client.get("/estudar/apoio?correcao=inexistente")
        self.assertNotIn('id="or-corrigir"', apoio.text)
        self.assertIn('id="or-projeto"', apoio.text)

    def test_erro_na_ferramenta_preserva_acao_de_recuperacao(self):
        from werkzeug.exceptions import InternalServerError
        with patch.dict(app.app.view_functions, {"analises.painel": MagicMock(side_effect=InternalServerError)}):
            erro = self.client.get("/analises")
        self.assertEqual(erro.status_code, 500)
        self.assertEqual(erro.text.count("<footer"), 1)
        self.assertNotIn('class="mp-continuacao"', erro.text)
        self.assertIn("Voltar ao início", erro.text)

    def test_limites_e_denominadores(self):
        for ano in ("2023","2024","2025"):
            for g in app.ler(ano+".json").values():
                for h in g["por_disciplina"].values():
                    self.assertEqual(sum(h.values()), g["completos"])
        self.assertIn("0 a 88", self.client.get("/analises?acertos=91").text)


if __name__ == "__main__":
    unittest.main()
