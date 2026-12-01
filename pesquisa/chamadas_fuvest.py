"""Reprodução offline: python pesquisa/chamadas_fuvest.py PASTA_DOS_PDFS [--saida ARQUIVO].

Baixe provao2026-chamada-{4,5,6}.pdf do acervo citado abaixo fora do Git.
Requer pdftotext (Poppler). Só códigos de curso e contagens saem da extração.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import subprocess

RAIZ = Path(__file__).resolve().parents[1]
ACERVO = "https://www.fuvest.br/acervo-provao-paulista/"
PINS = {
    4: ("2026-03-03", "9dbc7839d7e8b90617aa416f0b3bff4735ea9731009c925466e03d64c161b6ed", 288),
    5: ("2026-03-10", "c0c80178ec64e7f17f971cd1736c4823c556f5e2e46fd46b471760674bcaf7e5", 102),
    6: ("2026-03-17", "62945c55387565888e6f77c3200b8b4a6cf3c17b04536666eaf5d30055637d6b", 35),
}
MARCADOR = re.compile(r"^\s*\d{1,3}\.\d{3}\s+.+?\s+(\d+)/(\d+)\s*$")
CURSO = re.compile(r"^\s*(\d+/\d+)\s+(.+?)\s*$")
BAURU = ("USP · Bauru", "USP Bauru", "Medicina (Bacharelado)", "Integral · FMBRU")


def contar(texto, esperado):
    linhas = texto.splitlines()
    contagem = Counter()
    seq = 0
    for i, linha in enumerate(linhas):
        marcador = MARCADOR.match(linha)
        if not marcador:
            continue
        seq += 1
        curso = CURSO.match(linhas[i + 1]) if i + 1 < len(linhas) else None
        if tuple(map(int, marcador.groups())) != (seq, esperado) or not curso:
            raise ValueError(f"Sequência ou código inválido no registro {seq}")
        codigo, descricao = curso.groups()
        if codigo == "24010/0" and (descricao != "Medicina (Bacharelado) - Integral"
                or linhas[i+2:i+3] != ["Faculdade de Medicina de Bauru"]):
            raise ValueError("Identidade histórica de Medicina/Bauru divergente")
        contagem[codigo] += 1
    if seq != esperado or sum(bool(CURSO.match(l)) for l in linhas) != seq:
        raise ValueError("Cobertura incompleta ou código sem registro")
    return dict(sorted(contagem.items()))


def gerar(pasta):
    ofertas = json.loads((RAIZ/"static/pesquisa/ofertas.json").read_text())["ofertas"]
    campos = ("local", "campus", "curso", "turno")
    if sum(tuple(o[k] for k in campos) == BAURU for o in ofertas) != 1:
        raise ValueError("Oferta atual de Bauru ausente ou ambígua")
    chamadas = []
    for n, (data, pin, total) in PINS.items():
        nome = f"provao2026-chamada-{n}.pdf"
        arquivo = pasta/nome
        if hashlib.sha256(arquivo.read_bytes()).hexdigest() != pin:
            raise ValueError(f"{nome}: versão diferente da auditada")
        txt = subprocess.check_output(["pdftotext", "-layout", "-enc", "UTF-8", str(arquivo), "-"]).decode()
        chamadas.append(dict(chamada=n, data=data, fonte="https://www.fuvest.br/wp-content/uploads/"+nome,
            sha256=pin, ocorrencias=total, por_codigo=contar(txt, total)))
    return dict(instituicao="USP", edicao_prova=2025, ingresso=2026, semestre=1, grupo=None,
        acervo=ACERVO, unidade="ocorrências de convocação (não matrículas, notas ou pessoas únicas)",
        cobertura="Somente listas USP/Fuvest 4 a 6. Código ausente nessas listas completas significa zero naquela chamada; demais chamadas não são cobertas aqui. Grupo não consta.",
        chamadas=chamadas, vinculos_verificados=[dict(codigo_historico="24010/0",
        unidade_historica="Faculdade de Medicina de Bauru", edicao_catalogo=2026, ingresso_catalogo=2027,
        oferta_id=hashlib.sha256("\n".join(BAURU).encode()).hexdigest()[:16], **dict(zip(campos, BAURU)),
        criterio="Mesma instituição, curso, cidade, unidade e turno; referência histórica de outra seleção, sem equivalência de vagas ou grupos.")])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("pasta", type=Path)
    p.add_argument("--saida", type=Path, default=RAIZ/"static/pesquisa/chamadas_fuvest.json")
    args = p.parse_args()
    args.saida.write_text(json.dumps(gerar(args.pasta), ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
