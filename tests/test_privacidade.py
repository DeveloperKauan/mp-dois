"""O que é de aluno não aparece: busca por nome aposentada, coleta parada e só números agrupados."""
from copy import deepcopy
import os
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

import app as aplicacao
import relatos_de_nota
from analises import ler
from ofertas import catalogo

CURSO = "6a1ee0bdb1bc744f"


class PrivacidadeTest(unittest.TestCase):
    def setUp(self):
        self.c = aplicacao.app.test_client()

    def test_notas_individuais_nao_sao_mais_consultadas(self):
        banco = MagicMock()
        with patch.object(aplicacao, "supabase_client", banco):
            busca = self.c.post("/search_supabase", json={"grupo": "B"})
            relatos = self.c.get(f"/api/ofertas/{CURSO}/relatos")
            self.assertEqual(self.c.get("/api/ofertas/inexistente/relatos").status_code, 404)
        for r in (busca, relatos):
            self.assertEqual((r.status_code, r.headers["X-Robots-Tag"]), (410, "noindex"))
        self.assertEqual(self.c.get(relatos.json["ficha"]).status_code, 200)
        self.assertEqual(self.c.get(busca.json["cursos"]).status_code, 200)
        banco.table.assert_not_called()
        for entradas in aplicacao.json_data_for_suggestions.values():
            self.assertTrue(all(set(linha) == {"Instituição", "Curso"} for linha in entradas))

    def test_paginas_nao_chamam_o_que_foi_aposentado(self):
        for rota in ("/", "/monitoria", "/analises", "/ofertas/2026/" + CURSO):
            for antigo in ("/search_supabase", "/api/ofertas/", "forms.gle", "wa.me/"):
                self.assertNotIn(antigo, self.c.get(rota).text, rota)

    def test_galeria_so_pede_campos_publicos(self):
        banco = MagicMock()
        consulta = banco.table.return_value.select.return_value
        ordenada = consulta.eq.return_value.order.return_value.order.return_value
        ordenada.eq.return_value.limit.return_value.execute.return_value = SimpleNamespace(data=[])
        with patch.object(aplicacao, "supabase_client", banco):
            self.assertEqual(self.c.get("/redacao/listar?vestibular=provao").status_code, 200)
        campos = banco.table.return_value.select.call_args.args[0]
        for particular in ("monitor_nome", "arquivo_nome", "email", "aluno"):
            self.assertNotIn(particular, campos)
        consulta.eq.assert_called_once_with("publica", True)
        with patch.object(aplicacao, "supabase_client", None):
            self.assertEqual(self.c.get("/redacao/listar").status_code, 503)
            self.assertEqual(self.c.get("/redacao/listar?ano=inválido").status_code, 400)

    def test_envie_sua_nota_segue_parado(self):
        with patch.dict(aplicacao.app.config, {"PROVAO_RELATOS_DISPONIVEIS": True}):  # a chave antiga não religa nada
            pagina = self.c.get("/formulario?enviado=1")
            self.assertEqual(pagina.status_code, 200)
            self.assertIn("A coleta está pausada", pagina.text)
            self.assertNotIn("<form method=\"post\"", pagina.text)
            self.assertIn("no-store", pagina.headers["Cache-Control"])
            self.assertEqual(self.c.post("/formulario").status_code, 503)

    def test_notas_contadas_so_em_faixas_com_gente_suficiente(self):
        relatos = relatos_de_nota.faixas_de_relatos()
        self.assertEqual([f["n"] for f in relatos["faixas"]], [13, 57, 78, 25])
        self.assertEqual(set(relatos["faixas"][0]), {"de", "ate", "n"})

        def ano(d): d["edicao_prova"] = 2024
        def intervalo(d): d["boletim_relatos"]["faixas"][1]["de"] += 1
        def fim(d): d["boletim_relatos"]["faixas"][-1]["ate"] = 99
        def total(d): d["boletim_relatos"]["n"] += 1
        def ausente(d): del d["boletim_relatos"]

        def pouca_gente(d):
            d["boletim_relatos"]["faixas"][0]["n"] = 9
            d["boletim_relatos"]["n"] = sum(f["n"] for f in d["boletim_relatos"]["faixas"])
        for estragar in (ano, intervalo, fim, total, ausente, pouca_gente):
            copia = deepcopy(ler("notas_relatadas_faixas.json"))
            estragar(copia)
            with patch.object(relatos_de_nota, "ler", return_value=copia):
                self.assertIsNone(relatos_de_nota.faixas_de_relatos(), estragar.__name__)
                for rota in ("/analises", "/agenda", "/sobre"):
                    self.assertEqual(self.c.get(rota).status_code, 200, rota)

    def test_versao_no_cabecalho_so_quando_e_um_commit(self):
        for valor, esperado in (("b" * 40, "b" * 12), ("invalida", None)):
            with patch.dict(os.environ, RENDER_GIT_COMMIT=valor):
                self.assertEqual(self.c.get("/").headers.get("X-Meu-Provao-Revision"), esperado)


if __name__ == "__main__":
    unittest.main()
