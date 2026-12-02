from datetime import date, datetime, timezone
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
import json
import tempfile
import unittest

from pesquisa.gerar_pacote_p2 import descrever_relatos, gerar, numero
from pesquisa.integrar_vagas_p2 import PONTE_SHA, LISTA, COBERTURA
from pesquisa.vagas_grupo import PDF_SHA, id_publico

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "static/pesquisa/p2"


def ler(path):
    return json.loads(path.read_text(encoding="utf-8"))


class PacoteP2Test(unittest.TestCase):
    def test_integridade_de_referencias_e_manifesto(self):
        m = ler(DATA / "manifesto.json")
        self.assertEqual(m["schema_version"], 1)
        self.assertIsNotNone(datetime.fromisoformat(m["gerado_em"]).utcoffset())
        self.assertEqual(sha256((ROOT / "pesquisa/gerar_pacote_p2.py").read_bytes()).hexdigest(),
                         m["revisao_gerador"]["sha256"])
        for relpath, digest in m["arquivos_sha256"].items():
            self.assertEqual(sha256((DATA / relpath).read_bytes()).hexdigest(), digest, relpath)
        b04 = m["revisao_gerador"]["b04_vagas_grupo"]
        self.assertEqual(b04["sha256"], sha256((ROOT / "pesquisa/integrar_vagas_p2.py").read_bytes()).hexdigest())
        self.assertEqual(b04["sha256_ponte_offline"], PONTE_SHA)
        self.assertEqual(m["fontes"]["retificacao_edital_2026"]["sha256_documento"], PDF_SHA)
        base = dict(m["arquivos_sha256"], **{"catalogo.json": b04["sha256_catalogo_base"]})
        for hashes, v in [(base,b04["dataset_version_base"]), (m["arquivos_sha256"],m["dataset_version"])]:
            self.assertEqual(v, "p2-2026-12-01-" + sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest()[:16])
        self.assertEqual(m["fontes"]["alunoon_2026"]["retrato"], "2026-11-28T14:40:00-03:00")
        self.assertNotIn("docs.google", json.dumps(m))
        self.assertEqual(m["fontes"]["relatos_2026_curados"]["totais"],
                         {"linhas_lidas": 173, "notas_validas": 173, "vetores_completos": 126})

    def test_retrato_e_nao_publicacao(self):
        t = ler(DATA / "trajetorias.json")
        a = t["aprovados"]
        r = next(f for f in a["II_e_III_por_I"] if f["I_min"] <= 55 <= f["I_max"])
        self.assertEqual((r["mediana_II"], r["mediana_III"], r["n_publicavel"]), (54, 68, 52))
        self.assertIsNone(a["edicoes_por_etapa"])
        self.assertIsNone(a["III_por_I_e_II"])
        self.assertFalse(t["seduc"]["conjunta_habilitada"])
        self.assertFalse(ler(DATA / t["seduc"]["conjunta"])["habilitado_em_producao"])
        refs = ler(DATA / "referencias_oferta.json")
        self.assertEqual(refs["notas_por_oferta"], [])
        self.assertIsNone(refs["default"]["menor_nota"])
        self.assertFalse(refs["faixas_gerais"]["aplica_a_oferta"])

    def test_privacidade_e_completude_em_dados_sinteticos(self):
        self.assertEqual(numero("0", 20), 0)
        for x in ("", None, True, "NaN", "Infinity", "20,1"):
            self.assertIsNone(numero(x, 20))
        a = [[74, 45, 50, 65, 0]] * 25 + [[80, 55, 58, 70, 19]] * 30
        a += [[75, 75, 76, 77, 18]] * 2 + [[77, 44, 52, 65, None]]
        total, vis = descrever_relatos({"1º semestre": a, "2º semestre": []})
        self.assertEqual(total["notas_validas"], 58)
        self.assertEqual(total["vetores_completos"], 57)
        # A célula 2 não é dedutível por total menos as células visíveis.
        self.assertEqual(sum(f["n_publicavel"] for f in vis), 30)
        self.assertFalse(any(f["I_min"] == 70 for f in vis))

    def test_determinismo_e_fuso(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            src = p / "restrito.json"
            src.write_text(json.dumps({"1º semestre": [], "2º semestre": []}))
            args = (src, p / "a", date(2026, 12, 1))
            with self.assertRaises(ValueError):
                gerar(*args, datetime(2026, 12, 1))
            ts = datetime(2026, 12, 1, tzinfo=timezone.utc)
            gerar(*args, ts)
            gerar(src, p / "b", args[2], ts)
            for f in (p / "a").iterdir():
                self.assertEqual(f.read_bytes(), (p / "b" / f.name).read_bytes())

    def test_cobertura_vagas_por_grupo_por_oferta(self):
        cat = ler(DATA / "catalogo.json")
        escolhas = {id_publico(v): v for v in ler(DATA / cat["ofertas"]["artefato"])["ofertas"]}
        alocacoes = {r["oferta_id"]: r for r in cat[LISTA]}
        c = cat[COBERTURA]
        self.assertEqual(len(cat[LISTA]), len(alocacoes))
        self.assertEqual(len({(r["instituicao_id"], r["codigo_oficial"]) for r in cat[LISTA]}), len(alocacoes))
        self.assertEqual((len(escolhas), len(alocacoes), c["ofertas_sem_vinculo"]), (925, 925, 0))
        self.assertEqual((c["vagas_oficiais"], c["vagas_com_vinculo"], c["vagas_sem_vinculo"]), (10675, 10675, 0))
        self.assertTrue(c["sem_vinculo_nao_equivale_a_zero"])
        self.assertIsNone(c["procura_por_grupo_ou_reserva"])
        self.assertIsNone(cat["ofertas"]["candidatos_unicos"])
        for i, r in alocacoes.items():
            ep = r["por_reserva"]["EP"]
            ppi = r["por_reserva"]["PPI"]
            self.assertEqual(set(r["por_reserva"]), {"EP", "PPI"})
            self.assertEqual(set(ep), set(ppi))
            self.assertEqual(set(ep), set("ABC"))
            self.assertTrue(all(type(n) is int and n >= 0 for n in (*ep.values(), *ppi.values())))
            self.assertEqual(sum(ep.values()) + sum(ppi.values()), r["total"])
            self.assertEqual(escolhas[i]["vagas"], r["total"])
            self.assertEqual(r["instituicao_id"], escolhas[i]["local"].split(" · ", 1)[0])
            self.assertEqual((r["edicao_prova"], r["ano_ingresso"], r["semestre"]), (2026, 2027, 1))
        for ies, contagem in c["instituicoes"].items():
            registros = [r for r in alocacoes.values() if r["instituicao_id"] == ies]
            self.assertEqual(len(registros), contagem["ofertas_com_vinculo"])
            self.assertEqual(sum(r["total"] for r in registros), contagem["vagas_com_vinculo"])
        self.assertEqual(alocacoes["c74ea7fefe2a31a2"]["por_reserva"]["EP"]["B"], 0)
        for i, codigo in {"c4eb0d6fad3253cb": "0040481", "daab1868ad2fbf70": "0040482"}.items():
            self.assertEqual(alocacoes[i]["codigo_oficial"], codigo)
        self.assertIn("9c22090c6a869f08", escolhas)
        self.assertEqual(alocacoes["9c22090c6a869f08"]["codigo_oficial"], "3191733")
        self.assertEqual(set(escolhas), set(alocacoes))
        fisica = alocacoes["f145917b66498242"]
        self.assertEqual(fisica["codigo_oficial"], "66001/4")
        self.assertEqual(fisica["por_reserva"], {"EP": {"A": 1, "B": 0, "C": 1}, "PPI": {"A": 1, "B": 0, "C": 1}})
        self.assertEqual(escolhas["f145917b66498242"]["opcoes"], [49, 73, 46, 45])

    def test_catalogo_eventos_e_limites_da_regra(self):
        cat = ler(DATA / "catalogo.json")
        v = next(v for v in cat[LISTA] if v["oferta_id"] == "6a1ee0bdb1bc744f")
        self.assertEqual((v["codigo_oficial"], v["ano_ingresso"], v["total"]), ("24010/0", 2027, 9))
        self.assertEqual(v["por_reserva"], {"EP": {"A": 3, "B": 1, "C": 1}, "PPI": {"A": 2, "B": 1, "C": 1}})
        extra = ler(DATA / cat["chamadas"]["fuvest"])
        self.assertEqual(extra["ingresso"], 2026)
        self.assertIsNone(extra["grupo"])
        self.assertEqual(sum(x["ocorrencias"] for x in extra["chamadas"]), 425)
        self.assertEqual([x["por_codigo"].get("24010/0", 0) for x in extra["chamadas"]], [1, 0, 0])
        e = {it["evento_id"]: it for it in ler(DATA / "eventos.json")["eventos"]}
        self.assertEqual(e["recurso-gabarito"]["prazo_relativo"]["horas"], 24)
        self.assertIsNone(e["recurso-gabarito"]["fim"])
        self.assertEqual(e["chamada-semestre-2"]["precisao_inicio"], "mes")
        regras = {r["regra_id"]: r for r in ler(DATA / "regras.json")["regras"]}
        reg = regras["edital_2026_regular_quadro_ii"]
        self.assertFalse(reg["nota_oficial_por_acertos_brutos"])
        self.assertEqual([x["peso"] for x in reg["etapas"]], [25,25,30,20])
        self.assertEqual([x["aplicavel"] for x in regras["edital_2026_eja_quadro_iv"]["etapas"]],
                         [False, False, True, True])
        hist = regras["comunitaria_historica_2025_v1"]
        pesos = [e["peso"] for e in hist["etapas"]]
        fx = ler(ROOT / "tests/fixtures/dados_p2.json")["meta_historica"]
        def score(k, r):
            f = (fx["I"], fx["II"], k, r)
            return sum(Fraction(x)*w/n for x,w,n in zip(f,pesos,(90,90,90,20),strict=True))
        for k,r in fx["pares_validos"]:
            self.assertGreaterEqual(score(k,r), Fraction(fx["meta"]))
        self.assertLess(score(*fx["par_invalidado_antes_do_arredondamento"]), Fraction(fx["meta"]))
        unicos = [(k,r) for k in range(91) for r in range(201)
                  if score(k, Fraction(r,10)) >= Fraction(fx["meta_unica"])]
        self.assertEqual(unicos, [(90,200)])
        self.assertLess(score(90,20), Fraction(fx["meta_impossivel"]))
