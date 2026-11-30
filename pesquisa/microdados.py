"""python pesquisa/microdados.py ANO ARQUIVO.zip > static/pesquisa/ANO.json"""
import json
import sys
from collections import Counter, defaultdict
from zipfile import ZipFile

import pandas as pd

ano, caminho = sys.argv[1:]
disciplinas = "lp li bio fis qui mat geo his fil soc".split()
acertos = ["acertos_" + d for d in disciplinas]
percentuais = ["porc_" + d for d in disciplinas]
campos = ["SERIE_ANO", "NOMEDEP", "particip_lg_cn", "particip_mat_ch", "status_nota"]
grupos = defaultdict(lambda: dict(registros=0, completos=0, hist=Counter(), redes=Counter(),
                                  somas=Counter(), contagens=Counter()))
with ZipFile(caminho) as z:
    nome, = [n for n in z.namelist() if "Ensino Medio PROVAO" in n]
    with z.open(nome) as arquivo:
        for bloco in pd.read_csv(arquivo, sep="," if ano == "2025" else ";", decimal=",",
                                 usecols=campos+acertos+percentuais, chunksize=60000):
            for serie, linhas in bloco.groupby("SERIE_ANO", dropna=False):
                g = grupos[str(serie)]
                g["registros"] += len(linhas)
                g["redes"].update(linhas.NOMEDEP.fillna("Sem informação").value_counts().to_dict())
                validas = linhas[(linhas.particip_lg_cn == 1) & (linhas.particip_mat_ch == 1)
                                 & (linhas.status_nota == 1)].dropna(subset=acertos)
                g["completos"] += len(validas)
                g["hist"].update(validas[acertos].sum(axis=1).astype(int).value_counts().to_dict())
                for d in disciplinas:
                    valores = pd.to_numeric(validas["porc_"+d].dropna().astype(str).str.replace(",", "."), errors="raise").dropna()
                    if not valores.between(0, 100).all():
                        raise ValueError("Percentual fora da escala")
                    g["somas"][d] += float(valores.sum())
                    g["contagens"][d] += len(valores)
for g in grupos.values():
    assert sum(g["hist"].values()) == g["completos"]
    g["medias"] = {d: round(g["somas"][d]/n, 2) for d,n in g["contagens"].items() if n}
    del g["somas"], g["contagens"]
print(json.dumps(dict(sorted(grupos.items())), ensure_ascii=False))
