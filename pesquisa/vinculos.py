"""Lê pdftotext -layout das seis chamadas do primeiro semestre de ingresso de 2026.
Uso: python pesquisa/vinculos.py lista1.txt ... lista6.txt > static/pesquisa/vinculos.json
"""
import json
import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

def normalizar(s):
    return " ".join(unicodedata.normalize("NFKD", s.casefold()).encode("ascii", "ignore").decode().split())

ofertas = json.loads(Path("static/pesquisa/ofertas.json").read_text())["ofertas"]
documentos = defaultdict(set)
for arquivo in sys.argv[1:]:
    for linha in Path(arquivo).read_text().splitlines():
        m = re.search(r"\*\*\s+[ABC]\s+UNESP\s+-\s+(\d+)\s+-\s+(.+)", linha)
        if m:
            documentos[m[1]].add(normalizar(m[2]))
resultado = []
for o in ofertas:
    ies, cidade = o["local"].split(" · ", 1)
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
