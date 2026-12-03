import unittest

from app import app


class ChamadasFichaTest(unittest.TestCase):
    def test_retorno_somente_com_vinculo_verificado(self):
        cliente = app.test_client()
        filtros = dict(aba="chamadas", codigo="24010/0", instituicao="USP", semestre="1",
                       origem_ficha="6a1ee0bdb1bc744f", grupo="B")
        caminho = "/cursos-e-vagas"
        pagina = cliente.get(caminho, query_string=filtros)
        self.assertIn("Voltar à ficha: Medicina", pagina.text)
        for divergencia in (dict(origem_ficha=""), dict(origem_ficha="https://example.com"),
                            dict(codigo="55071/4"), dict(instituicao="UNESP"), dict(semestre="2")):
            with self.subTest(divergencia=divergencia):
                pagina = cliente.get(caminho, query_string={**filtros, **divergencia})
                self.assertEqual(pagina.status_code, 200)
                self.assertNotIn("Voltar à ficha:", pagina.text)
                self.assertIn("Voltar aos cursos", pagina.text)

    def test_retorno_preserva_campos_da_segunda_oferta_explicitamente_vazios(self):
        filtros = dict(aba="chamadas", codigo="24010/0", instituicao="USP", semestre="1",
                       origem_ficha="6a1ee0bdb1bc744f", grupo_vagas="B", grupo="B")
        opcoes = dict(comparar_grupo="", comparar_reserva="", comparar_grupo_hist="",
                      comparar_reserva_hist="")
        resposta = app.test_client().post("/cursos-e-vagas", query_string=filtros, data=opcoes)
        self.assertEqual(resposta.headers["Cache-Control"], "private, no-store")
        for campo in opcoes:
            self.assertEqual(resposta.text.count(f'name="{campo}" value=""'), 2)
