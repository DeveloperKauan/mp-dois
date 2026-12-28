"""As datas do Provão: a grade, a próxima data, a página /agenda e os arquivos de calendário."""
from contextlib import contextmanager
from copy import deepcopy
from datetime import date, datetime, timedelta
import re
import unittest
from unittest.mock import patch

from app import app
from dados_planejamento import pacote_p2
from edicao import BRASILIA, agenda_edicao, calendario_mensal, eventos_ingresso, proxima_data
from guia import caminho_ate_a_vaga


@contextmanager
def no_dia(ano, mes, dia, hora=12, minuto=0):
    agora = datetime(ano, mes, dia, hora, minuto, tzinfo=BRASILIA)
    with patch("edicao.relogio_brasilia", return_value=agora), patch("guia.edicao.relogio_brasilia", return_value=agora), \
            patch("app.relogio_brasilia", return_value=agora), patch("boletim.relogio_brasilia", return_value=agora):
        yield agora


@contextmanager
def com_eventos(mudar):
    pacote = deepcopy(pacote_p2())
    mudar({r["evento_id"]: r for r in pacote["eventos.json"]["eventos"]})
    with patch("edicao.pacote_p2", return_value=pacote):
        yield


def passo(html, ancora):
    return html.split(f'id="{ancora}"', 1)[1].split("</details></li>", 1)[0]


class DatasTest(unittest.TestCase):
    def test_grade_marca_todos_os_dias_de_cada_intervalo(self):
        meses = calendario_mensal()
        self.assertEqual([m["id"] for m in meses], ["mes-2026-12", "mes-2027-01", "mes-2027-02"])
        self.assertTrue(all(len(semana) == 7 for mes in meses for semana in mes["grade"]))
        self.assertIsNone(meses[0]["grade"][0][0])  # dezembro de 2026 começa na terça
        dias = {c["dia"]: [e.ancora for e in c["eventos"]] for m in meses for semana in m["grade"] for c in semana if c}
        self.assertEqual(dias[date(2026, 12, 7)], ["gabarito", "recurso-gabarito"])
        for dia in (9, 10):
            self.assertEqual(dias[date(2026, 12, dia)], ["aplicacao-extra"])
        self.assertEqual(dias[date(2027, 1, 8)], ["recurso-desempenho"])
        for dia in range(10, 15):
            self.assertEqual(dias[date(2027, 2, dia)], ["lista-de-chamada"])
        for dia in (date(2026, 12, 8), date(2027, 2, 9), date(2027, 2, 15)):
            self.assertFalse(dias[dia])

    def test_proxima_data_em_cada_fase(self):
        for dia, ancora in ((date(2026, 11, 30), "gabarito"), (date(2026, 12, 8), "recurso-gabarito"),
                            (date(2026, 12, 25), "resultado-vunesp"), (date(2027, 1, 8), "recurso-desempenho"),
                            (date(2027, 1, 9), "listas-vunesp"), (date(2027, 2, 12), "lista-de-chamada")):
            self.assertEqual(proxima_data(dia).ancora, ancora, dia)
        self.assertIsNone(proxima_data(date(2027, 2, 15)))

    def test_recurso_conta_as_horas_a_partir_da_publicacao(self):
        def publicar(eventos):
            eventos["gabarito"]["publicacao_efetiva"] = "2026-12-07T23:55:00-03:00"
        with com_eventos(publicar):
            for agora, ancora in (("2026-12-07T23:54:59-03:00", "gabarito"), ("2026-12-07T23:55:00-03:00", "recurso-gabarito"),
                                  ("2026-12-09T02:54:59+00:00", "recurso-gabarito"), ("2026-12-09T02:55:00+00:00", "resposta-gabarito")):
                self.assertEqual(proxima_data(datetime.fromisoformat(agora)).ancora, ancora, agora)
            recurso = next(e for e in agenda_edicao()[0] if e.ancora == "recurso-gabarito")
            self.assertEqual(recurso.prazo_vence - recurso.prazo_abre, timedelta(hours=24))
        # Sem publicação confirmada não existe hora para mostrar.
        with com_eventos(lambda eventos: eventos["gabarito"].pop("publicacao_efetiva", None)):
            recurso = next(e for e in agenda_edicao()[0] if e.ancora == "recurso-gabarito")
            self.assertIsNone(recurso.prazo_vence)
            self.assertEqual(recurso.texto, "Confirme o prazo na Vunesp.")

    def test_ingresso_do_primeiro_semestre(self):
        datas, _ = eventos_ingresso(2027, 1, date(2026, 12, 25))
        self.assertEqual([e.ancora for e in datas], ["resultado-vunesp", "recurso-desempenho", "listas-vunesp",
                                                     "segunda-chamada", "terceira-chamada", "lista-de-chamada"])


class CaminhoDaCapaTest(unittest.TestCase):
    def test_o_que_ja_passou_sai_e_o_primeiro_diz_quanto_falta(self):
        for dia, quantos, primeiro, falta in (
            (date(2026, 12, 25), 6, "Seu boletim sai", "Faltam 13 dias"), (date(2027, 1, 6), 6, "Seu boletim sai", "É amanhã"),
            (date(2027, 1, 7), 6, "Seu boletim sai", "É hoje"), (date(2027, 1, 8), 6, "Último dia para contestar a nota", "É hoje"),
            (date(2027, 1, 9), 5, "Sai a 1ª chamada", "Faltam 9 dias"),
            (date(2027, 1, 20), 4, "de pré-matrícula na USP", "Vai até 21 de janeiro"),
            (date(2027, 1, 22), 4, "Sai a 2ª chamada", "Faltam 4 dias"),
            (date(2027, 2, 4), 2, "de pré-matrícula na USP", "Vai até 5 de fevereiro"),
            (date(2027, 2, 12), 1, "Abre a lista de espera", "Vai até 14 de fevereiro"),
        ):
            with self.subTest(dia=dia):
                passos = caminho_ate_a_vaga(dia)
                self.assertEqual((len(passos), passos[0]["titulo"], passos[0]["falta"]), (quantos, primeiro, falta))
                self.assertEqual(passos, sorted(passos, key=lambda p: p["inicio"]))
        self.assertEqual(caminho_ate_a_vaga(date(2027, 2, 15)), [])

    def test_com_o_prazo_aberto_a_folha_mostra_o_dia_de_hoje(self):
        for dia in (date(2027, 1, 7), date(2027, 1, 8), date(2027, 1, 20), date(2027, 1, 21), date(2027, 2, 12)):
            with self.subTest(dia=dia):
                primeiro = caminho_ate_a_vaga(dia)[0]
                self.assertEqual((primeiro["dia"], primeiro["mes"]), (dia.day, "jan" if dia.month == 1 else "fev"))

    def test_prazo_de_matricula_acompanha_cada_lista(self):
        c = app.test_client()
        for dia, lista, prazo, na_capa in (
            ((2027, 1, 18), "1ª", "20/1 às 8h até 21/1 às 12h", "20 de janeiro, às 8h, até o dia 21, ao meio-dia"),
            ((2027, 1, 21), "1ª", "20/1 às 8h até 21/1 às 12h", "20 de janeiro, às 8h, até o dia 21, ao meio-dia"),
            ((2027, 1, 26), "2ª", "28/1 às 8h até 29/1 às 12h", "28 de janeiro, às 8h, até o dia 29, ao meio-dia"),
            ((2027, 2, 5), "3ª", "4/2 às 8h até 5/2 às 12h", "4 de fevereiro, às 8h, até o dia 5, ao meio-dia"),
        ):
            with self.subTest(dia=dia), no_dia(*dia):
                for rota in ("/agenda", "/inicio"):
                    aviso = re.sub(r"<[^>]+>", " ", c.get(rota).text.split(f"Foi chamado na {lista} lista?", 1)[1][:220])
                    self.assertRegex(aviso, rf"USP\W.*de {prazo}", rota)
                self.assertIn(na_capa, c.get("/").text)
        # Antes da lista e depois do prazo não existe matrícula aberta para avisar.
        for dia in ((2027, 1, 17), (2027, 1, 22), (2027, 2, 6)):
            with no_dia(*dia):
                self.assertNotIn("Foi chamado na", c.get("/agenda").text, dia)

    def test_capa_nao_mostra_data_depois_do_periodo(self):
        c = app.test_client()
        for dia, tem_data in (((2026, 12, 25), True), ((2027, 2, 15), False)):
            with self.subTest(dia=dia), no_dia(*dia):
                trecho = c.get("/").text.split('id="prazos"', 1)[1].split("</section>", 1)[0]
                self.assertEqual('class="dia-falta"' in trecho, tem_data)
                self.assertEqual("Saiu a sua nota" in trecho, not tem_data)
                self.assertEqual(len(re.findall(r'<li class="dia[ "]', trecho)), 3)


class AgendaTest(unittest.TestCase):
    def setUp(self):
        self.c = app.test_client()

    def test_abre_no_passo_de_hoje_e_guarda_o_que_passou(self):
        for dia, titulo, ancora in (((2026, 12, 25), "Faltam 13 dias para o seu boletim", "resultado-vunesp"),
                                    ((2027, 1, 7), "É hoje: o seu boletim", "resultado-vunesp"),
                                    ((2027, 1, 17), "Falta 1 dia para a 1ª chamada", "listas-vunesp")):
            with self.subTest(dia=dia), no_dia(*dia):
                html = self.c.get("/agenda").text
                self.assertIn(titulo, html)
                self.assertRegex(html, rf'<details name="rota" id="{ancora}"[^>]* open>')
        with no_dia(2027, 3, 1):
            html = self.c.get("/agenda").text
            self.assertIn("As datas de 2026 já passaram", html)
            self.assertRegex(html, r'id="meses-sem-dia"[^>]* open>')

    def test_cada_data_explica_o_que_fazer(self):
        with no_dia(2026, 12, 25):
            html = self.c.get("/agenda").text
        for ancora, textos in {
            "recurso-desempenho": ("estes dois dias", "provaopaulistaseriado.vunesp.com.br/aluno"),
            "lista-de-chamada": ("um só curso", "sem garantia de ser chamado de novo", "sai de todas as listas seguintes", "itens 14.4 a 14"),
            "aplicacao-extra": ("Só para quem foi convocado", "7h45", "8h", "aplicacao-extra.ics"),
            "recurso-gabarito": ("até 24 horas", "15.2 e 15.4"),
        }.items():
            for texto in textos:
                self.assertIn(texto, passo(html, ancora), ancora)

    def test_mes_sem_dia_definido_nao_ganha_um_dia(self):
        html = self.c.get("/agenda").text
        for mes in ("03", "04", "05", "06"):
            self.assertIn(f'datetime="2027-{mes}"', html)
            self.assertNotIn(f'datetime="2027-{mes}-01"', html)

    def test_matricula_da_usp_e_da_fatec_nao_se_misturam(self):
        html = self.c.get("/agenda").text
        usp = html.split('id="matricula-usp-2027"', 1)[1].split('id="matricula-fatec-2027"', 1)[0]
        fatec = html.split('id="matricula-fatec-2027"', 1)[1].split('id="matricula-outras-2027"', 1)[0]
        for prazo in ("20/1 às 8h até 21/1 às 12h", "28/1 às 8h até 29/1 às 12h", "4/2 às 8h até 5/2 às 12h", "26/2 às 8h até 3/3 às 12h"):
            self.assertIn(prazo, usp)
        for prazo in ("19/1 até 21/1", "27/1 até 29/1", "3/2 até 5/2"):
            self.assertIn(prazo, fatec)
        self.assertNotIn("jupiterweb", fatec)
        self.assertNotIn("siga.cps", usp)
        self.assertIn("O Vestibular Fatec tem outro calendário.", fatec)

    def test_mudanca_no_pacote_muda_a_pagina(self):
        def adiar(eventos):
            eventos["resultado-vunesp"]["inicio"] = "2027-01-11"
            eventos["recurso-desempenho"].update(inicio="2027-01-11", fim="2027-01-12")
        with no_dia(2026, 12, 25), com_eventos(adiar):
            self.assertIn("Faltam 17 dias para o seu boletim", self.c.get("/agenda").text)


class ArquivoDeCalendarioTest(unittest.TestCase):
    def setUp(self):
        self.c = app.test_client()

    def test_ingresso_so_tem_dias_do_edital_e_todos_previstos(self):
        r = self.c.get("/provao-2026?baixar=ingresso.ics")
        self.assertEqual(r.mimetype, "text/calendar")
        self.assertIn("attachment", r.headers["Content-Disposition"])
        self.assertEqual(r.headers["X-Robots-Tag"], "noindex")
        self.assertTrue(all(len(linha) <= 75 for linha in r.data.split(b"\r\n")))
        ics = r.text.replace("\r\n ", "")
        self.assertEqual((ics.count("BEGIN:VEVENT"), ics.count("STATUS:TENTATIVE")), (7, 7))
        self.assertNotIn("recurso-gabarito@", ics)
        self.assertNotIn("chamada-semestre-2@", ics)
        self.assertIn("DTSTART;VALUE=DATE:20270210\r\nDTEND;VALUE=DATE:20270215", ics)  # o fim não conta

    def test_prova_extra_so_para_convocados(self):
        r = self.c.get("/provao-2026?baixar=aplicacao-extra.ics")
        linhas = r.data.split(b"\r\n")
        self.assertTrue(all(len(linha) <= 75 for linha in linhas))
        self.assertIn(b"DTSTART;VALUE=DATE:20261209", linhas)
        self.assertIn(b"DTEND;VALUE=DATE:20261211", linhas)
        self.assertIn("somente convocados", r.text)

    def test_endereco_antigo_da_agenda(self):
        r = self.c.get("/provao-2026")
        self.assertEqual((r.status_code, r.location), (301, "/agenda"))
        ids = set(re.findall(r' id="([^"]+)"', self.c.get("/agenda").text))
        # Âncoras que já circulavam: o navegador as reaproveita depois do redirecionamento.
        self.assertLessEqual({"gabarito", "recurso-gabarito", "aplicacao-extra", "resposta-gabarito", "resultado-vunesp",
                              "recurso-desempenho", "listas-vunesp", "segunda-chamada", "terceira-chamada", "lista-de-chamada",
                              "matricula-usp-2027", "matricula-fatec-2027"}, ids)


if __name__ == "__main__":
    unittest.main()
