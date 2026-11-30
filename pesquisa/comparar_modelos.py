"""Compara quatro previsões pontuais no mesmo suporte do teste temporal.

Uso: python pesquisa/comparar_modelos.py 2023.zip 2024.zip 2025.zip
Não reestima, seleciona ou calibra o modelo a partir dos desfechos de 2025.
O relatório contém somente métricas agregadas, sem chaves de aluno.
"""
import argparse
import json

import numpy as np

from prever_acertos import avaliar, extrair
from validar_projecoes import carregar, pares


def descrever(erro):
    absolutos = np.abs(erro)
    return dict(mae=round(float(absolutos.mean()), 2),
                erro_absoluto_mediano=round(float(np.median(absolutos)), 2),
                vies=round(float(erro.mean()), 2))


def comparar(treino, teste):
    previsao = avaliar(treino, teste)
    hist = extrair(teste)
    pontos = previsao["pontos"]
    suporte = teste.total.isin(pontos)
    retido = teste.loc[suporte]
    x = retido.total.to_numpy(dtype=int)
    y = retido.total_seguinte.to_numpy(dtype=int)
    if not len(retido):
        raise ValueError("Nenhum ponto com suporte para comparar")
    me_global = float(np.median(treino.total_seguinte))
    linear = np.polyfit(treino.total, treino.total_seguinte, 1)
    centro = np.array([pontos[p][2] for p in x])
    comparacao = {
        "mediana_por_faixa_de_acertos": centro,
        "mediana_global": np.repeat(me_global, len(x)),
        "repetir_acertos": x,
        "regressao_linear": np.clip(np.polyval(linear, x), 0, 90),
    }
    fora_abaixo = fora_acima = 0
    for p, (_, lo, _, hi, _, _) in pontos.items():
        fora_abaixo += int(hist[p, :lo].sum())
        fora_acima += int(hist[p, hi+1:].sum())
    n = len(x)
    return dict(n_treino=len(treino), teste_no_suporte=n, teste_total=len(teste),
                erros={k: descrever(p-y) for k, p in comparacao.items()},
                fora_abaixo=fora_abaixo, fora_acima=fora_acima,
                dentro=n-fora_abaixo-fora_acima,
                exemplo_30=dict(zip(("n_treino","p10","mediana","p90","n_teste","dentro"), pontos[30]))
                if 30 in pontos else None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("zip", nargs=3)
    args = parser.parse_args()
    anos = [carregar(p, y) for y, p in zip((2023, 2024, 2025), args.zip, strict=True)]
    print(json.dumps({s: comparar(pares(*anos[:2], s), pares(*anos[1:], s))
                      for s in (1, 2)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
