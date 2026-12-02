"""Rodar com MP_VAGAS_PDF para incluir a verificação dos 925 vínculos/casos."""
from collections import Counter
import csv
import json
import os
from pathlib import Path
import unittest

from pesquisa import vagas_grupo as vg


ROOT = Path(__file__).resolve().parents[1]
CAT = ROOT / "static/pesquisa/ofertas.json"
MED = {"local":"USP · Bauru","campus":"USP Bauru","curso":"Medicina (Bacharelado)",
       "turno":"Integral · FMBRU","vagas":9}
MED_CELULAS = ["USP","24010/0","Medicina (Bacharelado)","Biológicas","FMBRU","Integral","Bauru",
               "9","5","4","3","1","1","2","1","1","9"]


class ContratoVagas(unittest.TestCase):
    def test_bauru_sete_identificadores_e_zero_real(self):
        r = vg.oficial(MED_CELULAS,6)
        self.assertEqual(vg.id_publico(MED),"6a1ee0bdb1bc744f")
        self.assertEqual(vg.vincular([MED],[r])[vg.id_publico(MED)]["codigo"],"24010/0")
        for chave,valor in [("campus","USP Ribeirão Preto"),("local","USP · Ribeirão Preto"),
                            ("turno","Noturno · FMBRU"),("turno","Integral · FMRP"),
                            ("curso","Medicina Veterinária"),("local","UNESP · Bauru"),("vagas",8)]:
            oferta = {**MED,chave:valor}
            with self.subTest(chave=chave,valor=valor):
                self.assertIsNone(vg.vincular([oferta],[r])[vg.id_publico(oferta)]["codigo"])
        linha = MED_CELULAS.copy()
        linha[10] = "0"  # rompe a soma EP
        with self.assertRaises(ValueError):
            vg.oficial(linha,6)
        linha[10] = None
        with self.assertRaises(ValueError):
            vg.oficial(linha,6)

    def test_recusa_empates_e_id_repetido(self):
        r = vg.oficial(MED_CELULAS,6)
        i = vg.id_publico(MED)
        self.assertEqual(vg.vincular([MED],[r,{**r,"codigo":"777"}])[i]["status"], "ambiguo")
        equivalente = {**MED,"curso":MED["curso"].upper()}
        v = vg.vincular([MED,equivalente],[r])
        self.assertTrue(all(x["codigo"] is None for x in v.values()))
        with self.assertRaises(ValueError):
            vg.vincular([MED,MED],[r])
        self.assertEqual(vg.vincular([MED],[])[i]["status"], "ausente")

    def test_chamadas_bauru_outra_edicao_e_cobertura(self):
        h = ROOT/"static/pesquisa"
        su = json.loads((h/"chamadas_fuvest.json").read_bytes())
        fonte = next(x for x in su["vinculos_verificados"] if x["oferta_id"] == vg.id_publico(MED))
        self.assertEqual((su["edicao_prova"],su["ingresso"],su["semestre"],su["grupo"]), (2025,2026,1,None))
        with (h/"chamadas.csv").open(encoding="utf-8",newline="") as f:
            c = Counter()
            for r in csv.DictReader(f):
                if (r["semestre"],r["instituicao"],r["codigo"]) == ("1","USP",fonte["codigo_historico"]):
                    c[int(r["chamada"])] += int(r["convocacoes"])
        self.assertEqual([c[i] for i in (1,2,3)], [9,1,0])
        self.assertEqual([(v["chamada"],v["por_codigo"].get(fonte["codigo_historico"],0)) for v in su["chamadas"]],
                         [(4,1),(5,0),(6,0)])
        self.assertFalse(any(r.get("semestre")==2 for r in su["vinculos_verificados"]))

    @unittest.skipUnless(os.environ.get("MP_VAGAS_PDF"),"informe MP_VAGAS_PDF para a reconciliação com o documento")
    def test_reconciliacao_documental(self):
        d = vg.gerar(Path(os.environ["MP_VAGAS_PDF"]),CAT)
        self.assertEqual(d["cobertura"],{"USP":{"exato":173},"UNESP":{"exato":166},
                         "UNICAMP":{"exato":58},"FATEC":{"exato":528}})
        index = {(r["instituicao"],r["codigo"]):r for r in d["oficiais"]}
        for i,c,p,ep,ppi in [
            ("6a1ee0bdb1bc744f","24010/0",6,[3,1,1],[2,1,1]),
            ("f145917b66498242","66001/4",5,[1,0,1],[1,0,1]),
            ("c74ea7fefe2a31a2","51",10,[1,0,1],[1,0,0]),
            ("7c1c337656427d04","135",10,[2,1,1],[1,0,1]),
            ("daab1868ad2fbf70","0040482",97,[10,2,3],[0,0,0]),
            ("c4eb0d6fad3253cb","0040481",97,[10,2,3],[0,0,0])]:
            with self.subTest(id=i):
                v = d["vinculos"][i]
                self.assertEqual(v["codigo"],c)
                r = index[v["instituicao"],v["codigo"]]
                self.assertEqual((r["pagina_pdf"],list(r["por_reserva"]["EP"].values()),list(r["por_reserva"]["PPI"].values())),(p,ep,ppi))
        for i, c in {
            "3eb196eb3ca0aec9": "5052/0", "76aadaf3e5343375": "11070/4",
            "3422555912dd8c4d": "1631693", "9c22090c6a869f08": "3191733",
            "6f311c6eef99593f": "3191823", "54f8274501b82d1e": "2014/104",
            "6b5cff63265a3c56": "2014/102",
        }.items():
            self.assertEqual(d["vinculos"][i]["codigo"], c)
        fisica = index["USP", "66001/4"]
        rp = index["USP", "59041/0"]
        catalogo = json.loads(CAT.read_bytes())["ofertas"]
        conjunta = next(r for r in catalogo if vg.id_publico(r) == "f145917b66498242")
        self.assertFalse(vg.compativel(rp, vg.publico(conjunta)))
        self.assertFalse(vg.compativel(fisica, vg.publico({**conjunta, "campus": "USP Ribeirão Preto"})))
        self.assertFalse(vg.compativel({**fisica, "codigo": "66002/4"}, vg.publico(conjunta)))
        barueri = index["FATEC", "3191733"]
        catalogo = json.loads(CAT.read_bytes())["ofertas"]
        original = next(r for r in catalogo if vg.id_publico(r) == "9c22090c6a869f08")
        outro_campus = {**original, "campus": "Fatec Barueri - Padre Danilo José de Oliveira Ohl"}
        self.assertIsNone(vg.vincular([outro_campus], [barueri])[vg.id_publico(outro_campus)]["codigo"])
        self.assertNotIn("UNIVESP",{r["instituicao"] for r in d["oficiais"]})
