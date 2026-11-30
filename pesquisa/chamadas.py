"""Lê arquivos convertidos com pdftotext -layout. Uso: semestre chamada arquivo.txt."""
import csv
import re
import sys
from collections import Counter
from pathlib import Path

REGISTRO = re.compile(r"\*{3}\d")
OFERTA = re.compile(
    r"\*{2}\s+([A-Z]+)\s+(USP|UNESP|UNICAMP|FATEC|UNIVESP)\s*-\s*([^\s]+)\s*-\s*(.*)",
    re.I,
)


def descricoes(texto):
    for pagina in texto.split("\f"):
        linhas = pagina.splitlines()
        for i, linha in enumerate(linhas):
            if not REGISTRO.search(linha):
                continue
            oferta = OFERTA.search(linha)
            if not oferta:
                # Não inclua a linha original na exceção: ela tem identificadores de candidatos.
                raise ValueError("Formato de registro inesperado")
            grupo, ies, codigo, primeira = oferta.groups()
            descricao = [primeira.strip()]
            # pdftotext -layout alinha o restante da descrição ao início da coluna
            # da instituição. Outras colunas e cabeçalhos não pertencem à oferta.
            for j in range(i + 1, len(linhas)):
                proxima = linhas[j]
                cauda = proxima.lstrip(" ")
                if not cauda.strip() or len(proxima) - len(cauda) != oferta.start(2) or REGISTRO.search(proxima):
                    break
                descricao.append(cauda.strip())
            yield grupo.upper(), ies.upper(), codigo, " ".join(descricao)


def registros(texto):
    for grupo, ies, codigo, descricao in descricoes(texto):
        yield grupo, ies, codigo, descricao.split(" - ", 1)[0].strip()


def agregar(texto):
    """Conte uma ocorrência de cada linha elegível, sem números ou nomes de candidatos."""
    contagem = Counter()
    titulos = {}
    for grupo, ies, codigo, titulo in registros(texto):
        chave = (ies, codigo)
        anterior = titulos.get(chave)
        if anterior is None or titulo.startswith(anterior + " "):
            titulos[chave] = titulo
        elif titulo != anterior and not anterior.startswith(titulo + " "):
            raise ValueError(f"Títulos divergentes para {ies} {codigo}")
        contagem[grupo, ies, codigo] += 1
    return [(*chave, titulos[chave[1:]], quantidade) for chave, quantidade in sorted(contagem.items())]


if __name__ == "__main__":
    semestre, chamada, arquivo = sys.argv[1:]
    writer = csv.writer(sys.stdout, lineterminator="\n")
    for linha in agregar(Path(arquivo).read_text(encoding="utf-8")):
        writer.writerow([semestre, chamada, *linha])
