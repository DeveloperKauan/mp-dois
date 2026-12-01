"""Agrega as listas USP 4–6 do ingresso 2026 sem copiar campos nominais.

Uso: python pesquisa/chamadas_fuvest.py chamada-4.txt chamada-5.txt chamada-6.txt
Os textos são gerados localmente com pdftotext -layout e ficam fora do Git.
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path


def gerar(arquivos):
    listas = {}
    for chamada, arquivo in enumerate(arquivos, 4):
        texto = Path(arquivo).read_text(encoding="utf-8")
        if "Provão Paulista Seriado 2025/2026" not in texto:
            raise ValueError(f"Lista {chamada}: ingresso inesperado.")
        chamada_escrita = ("primeira", "segunda", "terceira")[chamada - 4]
        if f"Lista de Espera: Chamados para a {chamada_escrita} matrícula" not in texto:
            raise ValueError(f"Lista {chamada}: título inesperado.")
        codigos = re.findall(r"^\s*(\d{3,6}/\d{1,5})[ \t]+", texto, re.MULTILINE)
        ordinais = re.findall(r"[ \t](\d+)/(\d+)[ \t]*$", texto, re.MULTILINE)
        if not ordinais or len(codigos) != len(ordinais) or any(
            (int(indice), int(total)) != (i, len(codigos))
            for i, (indice, total) in enumerate(ordinais, 1)
        ):
            raise ValueError(f"Lista {chamada}: contagem ou sequência incompleta.")
        listas[str(chamada)] = dict(sorted(Counter(codigos).items()))
    return {
        "instituicao": "USP", "ingresso": 2026, "semestre": "1",
        "fonte": "https://www.fuvest.br/acervo-provao-paulista/",
        "grupo_disponivel": False, "listas": listas,
    }


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    print(json.dumps(gerar(sys.argv[1:]), ensure_ascii=False, indent=2))
