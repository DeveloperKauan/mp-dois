import json
import re
import unittest
from unittest.mock import MagicMock, patch
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit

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
        prova = self.client.get("/analises", query_string=filtros)
        links = re.findall(r'href="([^"]+)"', prova.text)
        destino = next(u for u in links if '/cursos-e-vagas?' in u and 'acertos=30' in u)
        qs = parse_qs(urlsplit(destino.replace("&amp;", "&")).query)
        self.assertEqual(qs["ano"], ["2025"])
        r = self.client.get("/ofertas/2026/"+codigo, query_string=filtros)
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
        guia = self.client.get("/guia-do-provao")
        for rota in ("/analises", "/calculadora", "/cursos-e-vagas", "/provao-2026"):
            self.assertIn(f'href="{rota}"', guia.text)
        self.assertIn('id="guias-de-estudo"', guia.text)
        self.assertNotIn('class="guia-escolhas"', guia.text)
        self.assertEqual(guia.text.count('stcdndev.blob.core.windows.net/lib/SEED2503/ProvasGabaritos/'), 12)
        self.assertIn("/guia-do-provao", self.client.get("/sitemap.xml").text)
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
                self.assertEqual(r.json["guia"], "/guia-do-provao#redacao")
            banco.table.assert_not_called()
        pagina = self.client.get("/guia-do-provao")
        self.assertIn("Abrir checklist de revisão", pagina.text)
        self.assertNotIn("noindex", pagina.headers.get("X-Robots-Tag", ""))
        filtro = self.client.get("/redacoes?vestibular=provao", follow_redirects=True)
        self.assertEqual(filtro.headers["X-Robots-Tag"], "noindex")

    def test_limites_e_denominadores(self):
        for ano in ("2023","2024","2025"):
            for g in app.ler(ano+".json").values():
                for h in g["por_disciplina"].values():
                    self.assertEqual(sum(h.values()), g["completos"])
        self.assertIn("0 a 88", self.client.get("/analises?acertos=91").text)


if __name__ == "__main__":
    unittest.main()
