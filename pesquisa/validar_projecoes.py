"""Verificação temporal agregada. Uso: python pesquisa/validar_projecoes.py 2023.zip 2024.zip 2025.zip"""
import json
import sys
from zipfile import ZipFile

import numpy as np
import pandas as pd

ID = "CD_ALUNO_ANONIMIZADO"
ACERTOS = ["acertos_"+d for d in "lp li bio fis qui mat geo his fil soc".split()]

def carregar(caminho, ano):
    partes = []
    with ZipFile(caminho) as z:
        nome, = [n for n in z.namelist() if "Ensino Medio PROVAO" in n]
        with z.open(nome) as arq:
            campos = [ID,"SERIE_ANO","particip_lg_cn","particip_mat_ch","status_nota",*ACERTOS]
            for bloco in pd.read_csv(arq, usecols=campos, sep="," if ano==2025 else ";", chunksize=75000):
                b = bloco.dropna(subset=[ID,*ACERTOS]).query("particip_lg_cn==1 and particip_mat_ch==1 and status_nota==1").copy()
                b["total"] = b[ACERTOS].sum(axis=1)
                partes.append(b[[ID,"SERIE_ANO","total"]])
    return pd.concat(partes).drop_duplicates(ID,keep=False).set_index(ID)

def pares(a,b,serie):
    return a[a.SERIE_ANO==f"EM-{serie}ª série"][["total"]].join(
        b[b.SERIE_ANO==f"EM-{serie+1}ª série"][["total"]], how="inner",rsuffix="_seguinte")

def validar():
    anos = [carregar(p,y) for y,p in zip((2023,2024,2025),sys.argv[1:],strict=True)]
    resultados = {}
    for serie in (1,2):
        treino, teste = [pares(a,b,serie) for a,b in zip(anos,anos[1:])]
        r = dict(pares_treino=len(treino), pares_teste=len(teste))
        if len(treino)>=100 and len(teste)>=100:
            faixas = {}
            for inicio in range(0,91,10):
                t = treino[treino.total.between(inicio,inicio+9)].total_seguinte
                v = teste[teste.total.between(inicio,inicio+9)].total_seguinte
                if len(t)<100 or len(v)<100:
                    continue
                baixo, centro, alto = [int(t.quantile(q,interpolation="nearest")) for q in (.1,.5,.9)]
                faixas[inicio] = dict(p10=baixo,mediana=centro,p90=alto,n_treino=len(t),n_teste=len(v),
                    cobertura=round(100*v.between(baixo,alto).mean(),1),
                    vies=round(float((centro-v).mean()),2))
            r["faixas"] = faixas
            coef = np.polyfit(treino.total,treino.total_seguinte,1)
            for nome, pred in (("linear",np.polyval(coef,teste.total)),("repetir_acertos",teste.total)):
                erro = pred-teste.total_seguinte
                r[nome] = dict(erro_absoluto_mediano=float(np.median(abs(erro))),vies=float(erro.mean()))
        resultados[serie] = r
    print(json.dumps(resultados,indent=2))

if __name__ == "__main__":
    validar()
