import unittest

from pesquisa.chamadas import agregar


class ExtrairChamadasTest(unittest.TestCase):
    def test_titulo_quebrado_junta_pelo_codigo_e_nao_mostra_candidato(self):
        prefixo = "CANDIDATO ***123** A "
        texto = (
            prefixo + "UNICAMP - 51 - Matemática Aplicada e\n"
            + " " * len(prefixo) + "Computacional - Integral - Campinas\n"
            + prefixo + "UNICAMP - 51 - Matemática Aplicada e\f"
            + " " * len(prefixo) + "Cabeçalho da próxima página"
        )
        self.assertEqual(agregar(texto), [("A", "UNICAMP", "51", "Matemática Aplicada e Computacional", 2)])

    def test_nao_junta_codigos_iguais_de_instituicoes_diferentes(self):
        texto = "CANDIDATO ***123** A FATEC - 1 - Eletrônica\nCANDIDATO ***456** B USP - 1 - Filosofia"
        self.assertEqual(agregar(texto), [("A", "FATEC", "1", "Eletrônica", 1), ("B", "USP", "1", "Filosofia", 1)])

    def test_rejeita_duas_descricoes_inconciliaveis(self):
        texto = "CANDIDATO ***123** A USP - 3 - Química\nCANDIDATO ***456** A USP - 3 - Física"
        with self.assertRaisesRegex(ValueError, "Títulos divergentes para USP 3"):
            agregar(texto)
