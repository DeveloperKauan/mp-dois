"""Experimento de faixas com calibração separada e teste temporal.

Uso: python pesquisa/comparar_faixas.py 2023.zip 2024.zip 2025.zip
Não adote a alternativa selecionando pelo teste: use uma nova edição.
"""
import argparse
import json
from math import ceil

import numpy as np
import pandas as pd

from prever_acertos import avaliar, escolha, extrair, prever
from validar_projecoes import carregar, pares


def margem(residuos, cobertura=0.8):
    """Quantil corrigido de calibração, mantendo a faixa original se já for larga."""
    n = len(residuos)
    k = ceil((n + 1) * cobertura)
    if not 0 < k <= n:
        raise ValueError("Calibração insuficiente")
    return max(0, int(np.partition(residuos, k-1)[k-1]))


def indicadores(lo, hi, y):
    lo, hi = np.maximum(0, lo), np.minimum(90, hi)
    abaixo, acima = int(sum(y < lo)), int(sum(y > hi))
    n = len(y)
    return dict(n=n, cobertura=round(100*(n-abaixo-acima)/n, 2),
                abaixo=abaixo, acima=acima, largura_media=round(float(np.mean(hi-lo)), 2))


def comparar(treino, teste):
    if len(treino.index.intersection(teste.index)):
        raise ValueError("A mesma pessoa ficou no treino e teste da mesma transição")
    # Partes 0 a 1: escolha da janela; 2 a 3: calibração; 4 a 9: ajuste inicial.
    particao = pd.util.hash_pandas_object(treino.index, index=False).to_numpy() % 10
    calibracao = (particao == 2) | (particao == 3)
    largura = escolha(extrair(treino[particao >= 4]), extrair(treino[particao <= 1]))
    hist = extrair(treino[~calibracao])
    q = {p: pred[1] for p in range(91) if (pred := prever(hist, p, largura)) is not None}
    referencia = avaliar(treino, teste)["pontos"]
    pontos = sorted(set(q) & set(referencia))

    def arrays(base, pontos):
        base = base[base.total.isin(pontos)]
        return base.total.to_numpy(dtype=int), base.total_seguinte.to_numpy(dtype=int)

    # O suporte da calibração é decidido só pelo treino. O suporte de
    # avaliação exige dados suficientes também para a referência publicada.
    xc, yc = arrays(treino[calibracao], q.keys())
    x, y = arrays(teste, pontos)
    lo_cal, _, hi_cal = np.array([q[p] for p in xc]).T
    lo, _, hi = np.array([q[p] for p in x]).T
    lo_ref, hi_ref = np.array([(referencia[p][1], referencia[p][3]) for p in x]).T
    q_extra = margem(np.maximum(lo_cal-yc, yc-hi_cal))
    q_repetir = margem(np.abs(xc-yc))
    return dict(
        treino_sem_calibracao=int(sum(~calibracao)), calibracao_no_suporte=len(yc),
        sobreposicao_treino_teste=0,
        referencia=indicadores(lo_ref, hi_ref, y),
        faixa_local_na_nova_particao=indicadores(lo, hi, y),
        faixa_local_com_margem=dict(acrescimo=q_extra, **indicadores(lo-q_extra, hi+q_extra, y)),
        repetir_com_margem=dict(margem=q_repetir, **indicadores(x-q_repetir, x+q_repetir, y)),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("zip", nargs=3)
    args = parser.parse_args()
    anos = [carregar(p,y) for y,p in zip((2023,2024,2025),args.zip,strict=True)]
    treino = {s: pares(*anos[:2],s) for s in (1,2)}
    teste = {s: pares(*anos[1:],s) for s in (1,2)}
    resultados = {s: comparar(treino[s],teste[s]) for s in (1,2)}
    # A transição seguinte pode reutilizar pessoas, mas os modelos são separados.
    resultados["intersecao_treino_1_teste_2"] = len(treino[1].index.intersection(teste[2].index))
    print(json.dumps(resultados,ensure_ascii=False,indent=2))


if __name__ == "__main__":
    main()
