import unittest
from datetime import date
from urllib.parse import urlsplit

from app import app
from recursos_editoriais import (
    CADASTRO_EDITORIAL, ESTADOS, RETRATO_EDITORIAL, acao_disponivel, listar_recursos,
)


class CadastroEditorialTest(unittest.TestCase):
    def test_home_preserva_balanco_de_monitorias_atribuido_a_equipe(self):
        pagina = app.test_client().get("/")
        linha = "Em 2026, mais de 200 alunos que passaram pela nossa monitoria foram aprovados."
        self.assertEqual(pagina.text.count(linha), 1)
        self.assertIn("Segundo o balanço informado pelo Meu Provão.", pagina.text)

    def test_cadastro_acionavel_e_proveniencia(self):
        dominios = {
            "chat.whatsapp.com", "discord.gg", "docs.google.com",
            "www.instagram.com", "www.threads.com", "provaopaulistaseriado.vunesp.com.br",
        }
        self.assertEqual(date.fromisoformat(RETRATO_EDITORIAL).isoformat(), RETRATO_EDITORIAL)
        for id_recurso, recurso in CADASTRO_EDITORIAL.items():
            with self.subTest(recurso=id_recurso):
                self.assertEqual(id_recurso, recurso.id)
                self.assertIn(recurso.estado, ESTADOS)
                self.assertTrue(all((
                    recurso.titulo, recurso.finalidade, recurso.observacao, recurso.acao,
                    recurso.responsavel, recurso.fonte, recurso.verificado_em,
                )))
                self.assertLessEqual(date.fromisoformat(recurso.verificado_em),
                                     date.fromisoformat(RETRATO_EDITORIAL))
                if recurso.fallback_id is not None:
                    self.assertIn(recurso.fallback_id, CADASTRO_EDITORIAL)
                    self.assertNotEqual(id_recurso, recurso.fallback_id)
                destino = urlsplit(recurso.destino_publico or "")
                if destino.netloc:
                    self.assertEqual(destino.scheme, "https")
                    self.assertIn(destino.hostname, dominios)
                    self.assertIsNone(destino.username)
                    self.assertIsNone(destino.password)
                    self.assertFalse(destino.query)
                    self.assertFalse(destino.fragment)

    def test_bloqueios_e_queda_de_convite_tem_fallback(self):
        cadastro = CADASTRO_EDITORIAL
        self.assertEqual(cadastro["duvida"].estado, "indisponivel")
        self.assertIsNone(cadastro["duvida"].destino_publico)
        self.assertIsNone(cadastro["voluntariado"].destino_publico)
        self.assertEqual(acao_disponivel("duvida").id, "whatsapp")
        self.assertEqual(acao_disponivel("duvida", indisponiveis=["whatsapp"]).id, "discord")
        self.assertEqual(acao_disponivel(
            "duvida", indisponiveis=["whatsapp", "discord"]).id, "sobre")
        self.assertIsNone(acao_disponivel("nao-cadastrado"))
        self.assertEqual(acao_disponivel("voluntariado").id, "instagram")
        self.assertEqual(acao_disponivel("banca").id, "banca")

    def test_publica_apenas_checklists_mensais_e_respeita_cobertura_por_serie(self):
        self.assertEqual([item.periodo for item in listar_recursos("checklist")],
                         [f"2026-{mes:02}" for mes in range(3, 11)])
        geral = listar_recursos("checklist", apenas_acionaveis=False)[0]
        self.assertEqual(geral.estado, "em_desenvolvimento")
        self.assertIsNone(geral.destino_publico)
        self.assertEqual(acao_disponivel(geral.id).id, "checklist-10-2026")
        self.assertEqual(len(listar_recursos("temas")), 4)
        self.assertEqual(listar_recursos("temas", disciplina="matematica", serie=3, edicao=2025)[0].id,
                         "temas-matematica")
        self.assertEqual(listar_recursos("temas", disciplina="filosofia", serie=2, edicao=2025), ())
        self.assertEqual(listar_recursos("temas", disciplina="sociologia", serie=1, edicao=2025), ())
        self.assertEqual(listar_recursos("temas", edicao=2026), ())
        self.assertTrue(listar_recursos("temas", disciplina="filosofia", serie=2, edicao=2023))

    def test_destinos_locais_chegam_ao_estudo_apoio_e_calendario(self):
        with app.test_client() as cliente:
            for recurso, impedimentos, ancora in (
                ("temas-matematica", ["temas-matematica"], b'id="provas"'),
                ("duvida", ["whatsapp", "discord"], b'id="colaborar"'),
                ("banca", ["banca"], b'id="titulo-calendario"'),
            ):
                with self.subTest(recurso=recurso):
                    destino = acao_disponivel(recurso, indisponiveis=impedimentos).destino_publico
                    resposta = cliente.get(urlsplit(destino).path)
                    self.assertEqual(resposta.status_code, 200)
                    self.assertIn(ancora, resposta.data)
