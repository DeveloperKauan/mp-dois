"""Uso: python pesquisa/prever_acertos.py 2023.zip 2024.zip 2025.zip > static/pesquisa/previsao.json"""
import json
import sys

import numpy as np
import pandas as pd

from validar_projecoes import carregar, pares

QUANTIS = np.array([0.1, 0.5, 0.9])

def extrair(pares_ano):
    hist = np.zeros((91, 91), dtype=int)
    np.add.at(hist, (pares_ano.total.astype(int), pares_ano.total_seguinte.astype(int)), 1)
    return hist

def prever(hist, ponto, largura):
    if largura == "dezenas":
        inicio = ponto//10*10
        grupo = hist[inicio:inicio+10].sum(axis=0)
    else:
        grupo = hist[max(0,ponto-largura):ponto+largura+1].sum(axis=0)
    n = int(grupo.sum())
    if n < 100:
        return None
    return n, np.searchsorted(np.cumsum(grupo),np.ceil(n*QUANTIS)).astype(int)

def escolha(treino, validacao):
    candidatos = ["dezenas",2,4,6]
    perdas = dict.fromkeys(candidatos,0.)
    # Mesmo conjunto de pontos para cada candidato.
    for ponto, freq in enumerate(validacao):
        previsoes = [prever(treino,ponto,l) for l in candidatos]
        if any(p is None for p in previsoes):
            continue
        for largura,(_,q) in zip(candidatos,previsoes):
            desvios = np.arange(91)[:,None]-q
            perdas[largura] += (freq[:,None]*np.maximum(QUANTIS*desvios,(QUANTIS-1)*desvios)).sum()
    return min(candidatos,key=perdas.get)

def avaliar(treino,teste):
    mask=pd.util.hash_pandas_object(treino.index,index=False).to_numpy()%5==0
    largura=escolha(extrair(treino[~mask]), extrair(treino[mask]))
    hist, futuro=extrair(treino), extrair(teste)
    pontos={}
    for p,freq in enumerate(futuro):
        pred=prever(hist,p,largura)
        if pred is None or freq.sum()<100: continue
        n,(lo,me,hi)=pred
        pontos[p]=[n,int(lo),int(me),int(hi),int(freq.sum()),int(freq[lo:hi+1].sum())]
    return dict(largura=largura,pontos=pontos)
if __name__ == "__main__":
    anos=[carregar(p,y) for y,p in zip((2023,2024,2025),sys.argv[1:],strict=True)]
    print(json.dumps({serie:avaliar(pares(*anos[:2],serie),pares(*anos[1:],serie)) for serie in (1,2)}))
