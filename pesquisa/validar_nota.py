"""python pesquisa/validar_nota.py exportacao.xlsx > static/pesquisa/nota_comunidade.json"""
import json
import sys
from collections import Counter
from math import isfinite

import numpy as np
import openpyxl
from scipy.optimize import lsq_linear

CAMPOS = ["Número de acertos no 1º ano", "Número de acertos no 2º ano", "Número de acertos no 3º ano", "Nota da redação", "Qual foi sua pontuação final?"]
ESCALAS = np.array([90, 90, 90, 20.])
PESOS = np.array([15, 25, 35, 25.])

def ler(path):
    vistos = set()
    lotes = []
    auditoria = {}
    for aba in openpyxl.load_workbook(path, read_only=True, data_only=True):
        rows = iter(aba.values)
        header = next(rows)
        ids = [header.index(c) for c in CAMPOS]
        lote = []
        contagem = Counter()
        for row in rows:
            if row[ids[-1]] is None:
                continue
            contagem["com_nota"] += 1
            try:
                vals = tuple(float(str(row[i]).strip().replace(",", ".")) for i in ids)
            except ValueError:
                contagem["incompleto_ou_texto"] += 1
                continue
            if not all(isfinite(v) and 0<=v<=lim for v,lim in zip(vals, [90,90,90,20,100])) or any(not x.is_integer() for x in vals[:3]):
                contagem["fora_da_escala"] += 1
                continue
            curso = tuple(str(row[header.index(k)]).strip().casefold() for k in ("Qual universidade?", "Qual curso?"))
            chave = (curso, vals)
            if chave in vistos:
                contagem["repetido"] += 1
                continue
            vistos.add(chave)
            lote.append((vals, curso))
        contagem["utilizados"] = len(lote)
        auditoria[aba.title]=dict(contagem)
        lotes.append(lote)
    return lotes, auditoria

def ajustar(x,y):
    # Penalização fixa: quatro exemplos nos eixos básicos com a ponderação de referência.
    return lsq_linear(np.vstack([x,2*np.eye(4)]), np.r_[y,2*PESOS], bounds=(0,100)).x

def resumo(prev,y):
    erro=prev-y
    return dict(n=len(y),mae=round(float(np.abs(erro).mean()),2),
                mediana_absoluta=round(float(np.median(abs(erro))),2),
                vies=round(float(erro.mean()),2), dentro_de_5=int((abs(erro)<=5).sum()))

def matriz(lote):
    arr=np.array([row for row,_ in lote])
    return arr[:,:4]/ESCALAS,arr[:,4]

def analisar(path):
    (treino,teste),audit=ler(path)
    x,y=matriz(treino)
    xv,yv=matriz(teste)
    pred=np.empty(len(y))
    grupos=[g for _,g in treino]
    for g in set(grupos):
        mask=np.array([k==g for k in grupos])
        pred[mask]=x[mask]@ajustar(x[~mask],y[~mask])
    base=resumo(x@PESOS,y)
    cv=resumo(pred,y)
    usar=cv['mae']+0.5<base['mae']
    pesos=ajustar(x,y) if usar else PESOS
    final=np.clip(xv@pesos,0,100)
    return dict(auditoria=audit,grupos_validacao=len(set(grupos)),validacao_por_curso=dict(referencia=base,ajuste=cv),
                modelo="ajuste" if usar else "referencia",pesos=pesos.tolist(),
                segundo_semestre=resumo(final,yv),referencia_segundo_semestre=resumo(xv@PESOS,yv))
if __name__=="__main__":
    print(json.dumps(analisar(sys.argv[1]),ensure_ascii=False,indent=2))
