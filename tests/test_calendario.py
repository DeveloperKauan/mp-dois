import unittest
from datetime import date

from app import app
from edicao import calendario_mensal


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
        self.assertEqual(dias[date(2026, 12, 8)], ["recurso-gabarito"])
        self.assertEqual(dias[date(2027, 1, 8)], ["recurso-desempenho"])
        for dia in range(10, 15):
            self.assertEqual(dias[date(2027, 2, dia)], ["lista-de-chamada"])
        self.assertFalse(dias[date(2027, 2, 9)])
        self.assertFalse(dias[date(2027, 2, 15)])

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
