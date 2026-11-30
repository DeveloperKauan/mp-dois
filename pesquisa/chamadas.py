"""Lê arquivos convertidos com pdftotext -layout. Uso: semestre chamada arquivo.txt."""
import csv
import re
import sys
from collections import Counter
from pathlib import Path

semestre, chamada, arquivo = sys.argv[1:]
contagem = Counter()
for linha in Path(arquivo).read_text().splitlines():
    if not re.search(r"\*{3}\d", linha):
        continue
    oferta = re.search(r"\*{2}\s+([A-Z]+)\s+(USP|UNESP|UNICAMP|FATEC|UNIVESP)\s*-\s*([^\s]+)\s*-\s*(.*)", linha, re.I)
    if not oferta:
        raise ValueError("Formato de registro inesperado")
    grupo, ies, codigo, descricao = oferta.groups()
    contagem[grupo, ies.upper(), codigo, descricao.split(" - ")[0].strip()] += 1
writer = csv.writer(sys.stdout, lineterminator="\n")
for chave, quantidade in sorted(contagem.items()):
    writer.writerow([semestre, chamada, *chave, quantidade])
