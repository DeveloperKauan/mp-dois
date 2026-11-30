"""Uso: python gerar_histogramas.py EXPORTACAO_PRIVADA.xlsx --retrato AAAA-MM-DD

Lê somente cinco valores numéricos nas duas abas autorizadas. Nunca inclui
a planilha, endereços, nomes, campos de classificação ou valores individuais
na saída. O arquivo de entrada NÃO deve ir para o Git ou para a parte pública.
"""
import argparse
import json
from math import isfinite
from pathlib import Path

import openpyxl

CAMPOS = (
    "Número de acertos no 1º ano",
    "Número de acertos no 2º ano",
    "Número de acertos no 3º ano",
    "Nota da redação",
    "Qual foi sua pontuação final?",
)
PESOS = (15, 25, 35, 25)
LIMITES = (90, 90, 90, 20, 100)
MINIMO = 10


def nota(x, maximo, inteiro=False):
    if x is None or isinstance(x, bool):
        return None
    try:
        x = float(str(x).strip().replace(",", "."))
    except ValueError:
        return None
    if not isfinite(x) or not 0 <= x <= maximo or (inteiro and not x.is_integer()):
        return None
    return x


def histograma(valores):
    if len(valores) < MINIMO:
        return dict(n=None, faixas=[])
    passos = [0] * 10
    for v in valores:
        passos[min(9, int(v // 10))] += 1
    start = acumulado = 0
    faixas = []
    for fim, n in enumerate(passos, 1):
        acumulado += n
        if acumulado >= MINIMO:
            faixas.append(dict(de=start, ate=fim * 10, n=acumulado))
            start, acumulado = fim * 10, 0
    if start < 100:
        faixas[-1]["ate"] = 100
        faixas[-1]["n"] += acumulado
    assert sum(f["n"] for f in faixas) == len(valores)
    assert all(f["n"] >= MINIMO for f in faixas)
    return dict(n=len(valores), faixas=faixas)


def gerar(fonte, retrato):
    boletim = []
    estimativas = []
    with fonte.open("rb") as arquivo:
        wb = openpyxl.load_workbook(arquivo, read_only=True, data_only=True)
        try:
            if set(wb.sheetnames) != {"1º semestre", "2º semestre"}:
                raise ValueError("Confirme as abas do retrato antes de calcular")
            for aba in wb:
                linhas = iter(aba.values)
                header = next(linhas)
                indices = [header.index(c) for c in CAMPOS]
                for linha in linhas:
                    valores = [nota(linha[j], limite, inteiro=i < 3)
                               for i, (j, limite) in enumerate(zip(indices, LIMITES, strict=True))]
                    if valores[-1] is not None:
                        boletim.append(valores[-1])
                    if None not in valores:
                        estimativas.append(round(sum(x * p / t for x, p, t in zip(valores[:4], PESOS, LIMITES[:4], strict=True)), 1))
        finally:
            wb.close()
    return dict(
        edicao_prova=2025, ano_ingresso=2026, retrato_conferido_em=retrato,
        minimo_por_faixa=MINIMO, intervalos="[de, ate), exceto a última faixa, que inclui 100",
        boletim_relatos=histograma(boletim), calculo_estimativas=histograma(estimativas),
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("exportacao", type=Path)
    p.add_argument("--retrato", required=True)
    args = p.parse_args()
    print(json.dumps(gerar(args.exportacao, args.retrato), ensure_ascii=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
