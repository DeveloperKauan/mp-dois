"""Lê pdftotext -layout das seis chamadas do primeiro semestre de ingresso de 2026.
Uso: python pesquisa/vinculos.py lista1.txt ... lista6.txt > static/pesquisa/vinculos.json
"""
import json
import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

from chamadas import descricoes

# Anexo VIII do edital 04/2025 (ingresso 2026) e retificação do edital
# 10/2026 (ingresso 2027). A lista oficial de chamadas ainda deve confirmar
# o título, turno e a unidade exatos; não reutilize códigos entre edições.
UNIDADE_ICMC = "Instituto de Ciências Matemáticas e de Computação"
ICMC = {
    ("Ciência de Dados (Bacharelado)", "Integral"): "55090/0",
    ("Estatística e Ciência de Dados (Bacharelado)", "Noturno"): "55071/4",
}
EDITAL_2025 = "https://midiasstoragesec.blob.core.windows.net/001/2025/08/edital-004-provo-paulista-seriado-sum.pdf"

def normalizar(s):
    return " ".join(unicodedata.normalize("NFKD", s.casefold()).encode("ascii", "ignore").decode().split())

ofertas = json.loads(Path("static/pesquisa/ofertas.json").read_text())["ofertas"]
documentos = defaultdict(set)
confirmacoes_usp = defaultdict(set)
for arquivo in sys.argv[1:]:
    texto = Path(arquivo).read_text(encoding="utf-8")
    for _, ies, codigo, descricao in descricoes(texto):
        if ies == "USP" and codigo in ICMC.values():
            confirmacoes_usp[codigo].add(normalizar(descricao))
    for linha in texto.splitlines():
        m = re.search(r"\*\*\s+[ABC]\s+UNESP\s+-\s+(\d+)\s+-\s+(.+)", linha)
        if m:
            documentos[m[1]].add(normalizar(m[2]))
resultado = []
for o in ofertas:
    ies, cidade = o["local"].split(" · ", 1)
    if ies == "USP":
        if cidade != "São Carlos" or o["campus"] != "USP São Carlos":
            continue
        turno, _, unidade = o["turno"].partition(" · ")
        codigo = ICMC.get((o["curso"], turno))
        descricao = normalizar(f"{o['curso']} - {turno} - {UNIDADE_ICMC}")
        iguais = [x for x in ofertas if all(x[k] == o[k] for k in ("local","campus","turno","curso"))]
        if unidade == "ICMC" and codigo and descricao in confirmacoes_usp[codigo] and len(iguais) == 1:
            resultado.append(dict(local=o["local"],campus=o["campus"],curso=o["curso"],turno=o["turno"],
                                  instituicao=ies,codigo=codigo,semestre="1",ingresso=2026,
                                  descricao=descricao,fonte_identidade=EDITAL_2025))
        continue
    if ies != "UNESP":
        continue
    inicio = normalizar(o["curso"]+" - "+o["turno"])+" - "
    fim = " - "+normalizar(cidade)
    unidade = normalizar(o["campus"]).split(" do campus de ")[0]
    def corresponde(d):
        return d == inicio + unidade + fim
    candidatos = [c for c, descricoes in documentos.items() if any(
        corresponde(d) for d in descricoes)]
    iguais = [x for x in ofertas if all(x[k] == o[k] for k in ("local","turno","curso"))]
    if len(candidatos)==1 and len(iguais)==1:
        resultado.append(dict(local=o["local"],campus=o["campus"],curso=o["curso"],turno=o["turno"],
                              instituicao=ies,codigo=candidatos[0],semestre="1",ingresso=2026,
                              descricao=next(d for d in sorted(documentos[candidatos[0]]) if corresponde(d))))
print(json.dumps(resultado, ensure_ascii=False,indent=2))
