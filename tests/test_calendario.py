import unittest
from copy import deepcopy
from datetime import date, datetime
from unittest.mock import patch

from app import app
from dados_planejamento import pacote_p2
from edicao import agenda_edicao, calendario_mensal, proxima_data


class CalendarioTest(unittest.TestCase):
    def test_grade_e_intervalos(self):
        meses = calendario_mensal()
        self.assertEqual([m["id"] for m in meses], ["mes-2026-12", "mes-2027-01", "mes-2027-02"])
        self.assertTrue(all(len(semana) == 7 for mes in meses for semana in mes["grade"]))
        self.assertIsNone(meses[0]["grade"][0][0])  # dez/2026 começa terça
        self.assertEqual(meses[0]["grade"][0][1]["dia"], date(2026, 12, 1))
        dias = {
            celula["dia"]: [e.ancora for e in celula["eventos"]]
            for m in meses for semana in m["grade"] for celula in semana if celula
        }
        self.assertEqual(dias[date(2026, 12, 7)], ["gabarito", "recurso-gabarito"])
        self.assertFalse(dias[date(2026, 12, 8)])
        for dia in (9, 10):
            self.assertEqual(dias[date(2026, 12, dia)], ["aplicacao-extra"])
        self.assertNotIn("aplicacao-extra", dias[date(2026, 12, 11)])
        self.assertEqual(dias[date(2027, 1, 8)], ["recurso-desempenho"])
        for dia in range(10, 15):
            self.assertEqual(dias[date(2027, 2, dia)], ["lista-de-chamada"])
        self.assertFalse(dias[date(2027, 2, 9)])
        self.assertFalse(dias[date(2027, 2, 15)])

    def test_extra_na_grade_sem_entrar_na_agenda_regular(self):
        client = app.test_client()
        html = client.get("/provao-2026").text
        evento = html.split('<li id="aplicacao-extra"', 1)[1].split("</li>", 1)[0]
        for detalhe in ("convocados da 1ª e 2ª séries", "7h45", "8h", "Brasília",
                        "convocação ou com sua escola", "#page=30",
                        "Resoluo-Seduc-n-58-de-27-de-Maio-de-2026-", ".pdf#page=21"):
            self.assertIn(detalhe, evento)
        for dia in (8, 9, 10, 11):
            self.assertNotEqual(proxima_data(date(2026, 12, dia)).ancora, "aplicacao-extra")
        self.assertNotIn("aplicacao-extra", client.get("/nota-final").text)

    def test_extra_distingue_procedimento_e_gabarito(self):
        html = app.test_client().get("/provao-2026").text
        card = html.split('<li id="aplicacao-extra"', 1)[1].split("</li>", 1)[0]
        self.assertIn("um dia útil a partir da data da prova", card)
        self.assertIn('href="https://provaopaulistaseriado.vunesp.com.br/aluno">Área do Estudante → Recurso', card)
        self.assertIn("comprovante de comparecimento nos dias da prova", card)
        self.assertIn("Não use o calendário da prova regular.", card)
        self.assertNotIn("até 24 horas", card)
        self.assertNotIn("presenca.pdf", card)
        regular = html.split('<li id="recurso-gabarito"', 1)[1].split("</li>", 1)[0]
        self.assertIn("até 24 horas", regular)
        self.assertNotIn("um dia útil", regular)

    def test_recurso_e_prova_extra_no_mesmo_dia(self):
        pacote = deepcopy(pacote_p2())
        gabarito = next(r for r in pacote["eventos.json"]["eventos"] if r["evento_id"] == "gabarito")
        gabarito["publicacao_efetiva"] = "2026-12-08T20:00:00-03:00"
        with patch("edicao.pacote_p2", return_value=pacote):
            html = app.test_client().get("/provao-2026").text
        recurso = html.split('<li id="recurso-gabarito"', 1)[1].split("</li>", 1)[0]
        card = html.split('<li id="gabarito"', 1)[1].split("</li>", 1)[0]
        self.assertIn("Já publicado", card)
        self.assertIn("8/12 às 20h", card)
        self.assertNotIn("Previsão do edital", card)
        self.assertIn('href="#aplicacao-extra"', recurso)
        self.assertIn('Prazo até 09/12 às 20h00', recurso)

    def test_provas_2025_separam_gabarito_2026_e_usam_a_mesma_agenda(self):
        client = app.test_client()

        def aviso():
            html = client.get("/estudar/provas").text
            self.assertIn("Treine com as provas de 2025", html)
            return html.split('id="gabarito-2026"', 1)[1].split('id="provas"', 1)[0]

        previsto = aviso()
        self.assertIn("Gabaritos preliminares", previsto)
        self.assertIn("14/12 (previsão do edital)", previsto)
        self.assertIn('href="/provao-2026#resposta-gabarito"', previsto)
        self.assertIn('href="/provao-2026#gabarito"', previsto)
        self.assertNotIn("Previsão: a partir de", previsto)

        # A data de divulgação das letras não confirma o resultado dos recursos.
        pacote = deepcopy(pacote_p2())
        eventos = {r["evento_id"]: r for r in pacote["eventos.json"]["eventos"]}
        eventos["gabarito"]["publicacao_efetiva"] = "2026-12-08T20:05:00-03:00"
        eventos["resposta-gabarito"]["inicio"] = "2026-12-16"
        with patch("edicao.pacote_p2", return_value=pacote):
            atualizado = aviso()
        self.assertIn("16/12 (previsão do edital)", atualizado)
        self.assertIn("Gabaritos preliminares", atualizado)
        self.assertNotIn("14/12", atualizado)

    def test_alteracao_no_lote_atualiza_grade_e_orientacao(self):
        pacote = deepcopy(pacote_p2())
        registros = pacote["eventos.json"]["eventos"]
        registros.reverse()
        eventos = {r["evento_id"]: r for r in registros}
        eventos["gabarito"]["inicio"] = "2026-12-31T18:30:00-03:00"
        eventos["recurso-gabarito"]["inicio"] = "2026-12-31"
        eventos["recurso-gabarito"]["prazo_relativo"]["horas"] = 48
        with patch("edicao.pacote_p2", return_value=pacote):
            html = app.test_client().get("/provao-2026").text
            self.assertIn("31/12 às 18h30", html)
            self.assertIn("até 48 horas", html)
            self.assertNotIn("2 de janeiro de 2027: Recurso contra o gabarito", html)
            eventos["gabarito"]["publicacao_efetiva"] = "2027-01-01T12:45:00-03:00"
            recurso = proxima_data(date(2027, 1, 3))
            self.assertEqual(recurso.ancora, "recurso-gabarito")
            self.assertEqual(recurso.inicio, date(2027, 1, 1))
            self.assertIn("03/01 às 12h45", recurso.texto)

    def test_exportacao_extra_interoperavel_sem_inventar_hora_de_fim(self):
        resp = app.test_client().get("/provao-2026?baixar=aplicacao-extra.ics")
        self.assertEqual(resp.mimetype, "text/calendar")
        self.assertEqual(resp.headers["X-Robots-Tag"], "noindex")
        self.assertIn("attachment", resp.headers["Content-Disposition"])
        linhas = resp.data.split(b"\r\n")
        self.assertTrue(all(len(linha) <= 75 for linha in linhas))
        self.assertIn(b"DTSTART;VALUE=DATE:20261209", linhas)
        self.assertIn(b"DTEND;VALUE=DATE:20261211", linhas)
        self.assertIn("somente convocados", resp.text)
        self.assertIn("7h45", resp.text)
        self.assertIn("8h (Brasília)", resp.text)

    def test_recurso_sem_publicacao_nao_exibe_prazo_fixo(self):
        html = app.test_client().get("/provao-2026").text
        recurso = html.split('<li id="recurso-gabarito"', 1)[1].split("</li>", 1)[0]
        self.assertIn("Após a publicação", recurso)
        self.assertNotIn("<time ", recurso)
        self.assertIn("até 24 horas", recurso)

    def test_ancoras_e_meses_sem_dia(self):
        r = app.test_client().get("/provao-2026")
        self.assertEqual(r.status_code, 200)
        for ancora in ("gabarito", "resultado-vunesp", "listas-vunesp"):
            self.assertEqual(r.text.count(f'id="{ancora}"'), 1)
            self.assertIn(f'href="#{ancora}"', r.text)
        self.assertEqual(r.text.count('class="cal-grade"'), 3)
        self.assertIn("18 jan 2027", r.text)
        for mes in ("03", "04", "05", "06"):
            self.assertIn(f'datetime="2027-{mes}"', r.text)
            self.assertNotIn(f'datetime="2027-{mes}-01"', r.text)
        self.assertIn("Previsões sem dia definido", r.text)

    def test_fatec_distingue_hora_da_chamada_e_dias_de_matricula(self):
        html = app.test_client().get("/provao-2026").text
        fatec = html.split('aria-labelledby="matricula-fatec-2027"', 1)[1].split("</section>", 1)[0]
        for chamada in ("2027-01-18", "2027-01-26", "2027-02-02"):
            self.assertIn(f'datetime="{chamada}T14:00:00-03:00"', fatec)
        for data in ("2027-01-19", "2027-01-21", "2027-01-27", "2027-01-29",
                     "2027-02-03", "2027-02-05", "2027-02-12"):
            self.assertIn(f'datetime="{data}"', fatec)
            self.assertNotIn(f'datetime="{data}T', fatec)
        self.assertNotIn("JúpiterWeb", fatec)
        self.assertIn("O Vestibular Fatec tem outro calendário.", fatec)

    def test_prazos_usp_nao_alteram_a_agenda_geral(self):
        html = app.test_client().get("/provao-2026").text
        usp = html.split('aria-labelledby="matricula-usp-2027"', 1)[1].split("</section>", 1)[0]
        for data in ("2027-01-18", "2027-01-26", "2027-02-02",
                     "2027-02-10", "2027-02-14", "2027-03-08", "2027-03-15", "2027-03-22"):
            self.assertIn(f'datetime="{data}"', usp)
        for data in ("2027-01-20", "2027-01-28", "2027-02-04", "2027-02-26",
                     "2027-03-10", "2027-03-17", "2027-03-24", "2027-03-30"):
            self.assertIn(f'datetime="{data}T08:00:00-03:00"', usp)
        for data in ("2027-01-21", "2027-01-29", "2027-02-05", "2027-03-03",
                     "2027-03-11", "2027-03-18", "2027-03-25", "2027-04-01"):
            self.assertIn(f'datetime="{data}T12:00:00-03:00"', usp)
        gerais, gerais_sem_dia = agenda_edicao()
        self.assertNotIn(date(2027, 1, 20), {e.inicio for e in gerais})
        self.assertTrue(gerais_sem_dia)

    def assert_orientacao_recurso(self, html):
        self.assertIn("Na aplicação regular, após a divulgação efetiva do gabarito", html)
        self.assertIn("até 24 horas", html)
        self.assertIn("um recurso justificado por questão", html)
        self.assertIn("15.2 e 15.4", html)
        self.assertIn("Área do Estudante → Recurso", html)

    def test_orientacao_no_card_da_proxima_etapa(self):
        for dia, ancora in ((6, "gabarito"), (7, "gabarito"),
                            (8, "recurso-gabarito"), (9, "resposta-gabarito")):
            with self.subTest(dia=dia), patch("app.proxima_data", return_value=proxima_data(date(2026, 12, dia))):
                resposta = app.test_client().get("/")
                self.assertEqual(resposta.status_code, 200)
                card = resposta.text.split('<section class="home-agenda"', 1)[1].split("</section>", 1)[0]
                self.assertIn(f'/provao-2026#{ancora}"', card)
                if dia <= 8:
                    self.assert_orientacao_recurso(card)
                    self.assertIn('href="https://provaopaulistaseriado.vunesp.com.br/aluno"', card)
                else:
                    self.assertNotIn("Área do Estudante → Recurso", card)
                    self.assertNotIn("24 horas", card)
                if dia <= 7:
                    self.assertIn("previsto para 7/12 às 20h, horário de Brasília", card)

    def test_resumos_seguem_publicacao_e_corte_exato_sem_javascript(self):
        pacote = deepcopy(pacote_p2())
        gabarito = next(r for r in pacote["eventos.json"]["eventos"] if r["evento_id"] == "gabarito")
        cliente = app.test_client()
        # Horário sintético, não atesta publicação. A janela atravessa a meia-noite.
        for publicado, agora, destino, texto in (
            (False, "2026-12-08T22:05:00-03:00", "recurso-gabarito", "Confirme o prazo na Vunesp"),
            (True, "2026-12-07T23:54:59-03:00", "gabarito", "Gabarito"),
            (True, "2026-12-07T23:55:00-03:00", "recurso-gabarito", "Prazo até 08/12 às 23h55"),
            (True, "2026-12-09T02:54:59+00:00", "recurso-gabarito", "Prazo até 08/12 às 23h55"),
            (True, "2026-12-09T02:55:00+00:00", "resposta-gabarito", "Resultado dos recursos"),
        ):
            if publicado:
                gabarito["publicacao_efetiva"] = "2026-12-07T23:55:00-03:00"
            momento = datetime.fromisoformat(agora)
            with self.subTest(agora=agora, publicado=publicado), \
                    patch("edicao.pacote_p2", return_value=pacote), \
                    patch("edicao.relogio_brasilia", return_value=momento):
                home = cliente.get("/").text.split('<section class="home-agenda"', 1)[1].split("</section>", 1)[0]
                pagina = cliente.get("/provao-2026").text
                resumo = pagina.split('<div class="cal-resumo">', 1)[1].split("</div>", 1)[0]
                self.assertIn(f'href="/provao-2026#{destino}"', home)
                self.assertIn(f'href="#{destino}"', resumo)
                self.assertIn(texto, home)
                self.assertIn(texto, resumo)
                self.assertIn('id="recurso-gabarito"', pagina)
                if destino == "recurso-gabarito":
                    self.assertIn('href="https://provaopaulistaseriado.vunesp.com.br/aluno"', home)
                if not publicado:
                    self.assertNotIn("Prazo até", home)
                    self.assertNotIn("<time", home)

    def test_orientacao_no_evento_de_recurso(self):
        resposta = app.test_client().get("/provao-2026")
        self.assertEqual(resposta.status_code, 200)
        evento = resposta.text.split('<li id="recurso-gabarito"', 1)[1].split("</li>", 1)[0]
        self.assert_orientacao_recurso(evento)
        self.assertIn('href="https://provaopaulistaseriado.vunesp.com.br/aluno">Abrir Área do Estudante', evento)
        self.assertNotIn("www.vunesp.com.br/SEED2602", evento)
        gabarito = resposta.text.split('<li id="gabarito"', 1)[1].split("</li>", 1)[0]
        self.assertIn('href="https://www.vunesp.com.br/SEED2602">Conferir o gabarito', gabarito)

    def test_lista_de_espera_usa_uma_opcao_anterior_e_diferencia_matricula(self):
        resposta = app.test_client().get("/provao-2026")
        evento = resposta.text.split('<li id="lista-de-chamada"', 1)[1].split("</li>", 1)[0]
        for marcador in ('datetime="2027-02-10"', 'datetime="2027-02-14"',
                         "uma das opções que você já escolheu",
                         "sem garantia de outra convocação",
                         "sai das chamadas posteriores e da lista de espera",
                         'href="https://provaopaulistaseriado.vunesp.com.br/"'):
            self.assertIn(marcador, evento)
        self.assertIn("itens 14.4 a 14.7", evento)
