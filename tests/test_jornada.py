import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import app
from ofertas import catalogo, historicos, identidade

class JornadaTest(unittest.TestCase):
    def setUp(self):
        self.client = app.app.test_client()

    def test_grupo_sozinho_filtra_no_banco(self):
        banco = MagicMock()
        tabela = banco.table.return_value
        consulta = tabela.select.return_value
        consulta.in_.return_value.order.return_value.execute.return_value = SimpleNamespace(data=[], count=0)
        with patch.object(app, "supabase_client", banco):
            resposta = self.client.post("/search_supabase", json={"grupo":"B"})
        self.assertEqual(resposta.status_code, 200)
        consulta.in_.assert_called_once_with("grupo", ["B","Grupo B"])
        self.assertIn("grupo", tabela.select.call_args.args[0])

    def test_ficha_sem_vinculo_explicita_lacuna(self):
        codigo = next(k for k,o in catalogo().items() if identidade(o) not in historicos())
        resposta = self.client.get("/ofertas/2026/"+codigo)
        self.assertIn("Ainda falta confirmar", resposta.get_data(as_text=True))

    def test_limites_e_denominadores(self):
        for ano in ("2023","2024","2025"):
            for g in app.ler(ano+".json").values():
                for h in g["por_disciplina"].values():
                    self.assertEqual(sum(h.values()), g["completos"])
        self.assertIn("0 a 88", self.client.get("/analises?acertos=91").get_data(as_text=True))

if __name__ == "__main__":
    unittest.main()
