"""Compara dois CSVs de páginas do Search Console localmente, sem exibir URLs ou consultas."""
import argparse
import csv
from pathlib import Path
import re
from urllib.parse import urlsplit


def grupo(caminho):
    if caminho.startswith("/ofertas/2026/"):
        return "Fichas do Provão"
    if caminho.startswith("/cursos-e-vagas/"):
        return "Comparações"
    return {
        "/": "Página inicial",
        "/provao-paulista": "Guia do Provão",
        "/cursos-e-vagas": "Busca e chamadas",
        "/calculadora": "Nota do Provão",
        "/calculadora/enem-sisu": "Enem e Sisu",
        "/provas-anteriores": "Acervo nacional",
        "/guia-vestibulares": "Guia de ingresso",
        "/nota-de-corte-provao-paulista": "Nota de corte",
        "/agenda": "Agenda e notícias",
        "/novidades": "Agenda e notícias",
    }.get(caminho, "Demais páginas")


def contagem(texto):
    valor = texto.strip()
    if not re.fullmatch(r"\d+|\d{1,3}([., \u00a0]\d{3})+", valor):
        raise ValueError("Esperava contagens inteiras nas colunas de cliques e impressões.")
    return int(re.sub(r"\D", "", valor))


def ler(arquivo):
    totais = {}
    urls = set()
    with arquivo.open(encoding="utf-8-sig", newline="") as f:
        separador = ";" if ";" in f.readline() else ","
        f.seek(0)
        linhas = csv.reader(f, delimiter=separador)
        nomes = [c.strip().casefold() for c in next(linhas, [])]
        try:
            url, cliques, impressoes = [next(i for i, nome in enumerate(nomes) if nome in opcoes)
                                       for opcoes in ({"páginas principais", "principais páginas", "página", "páginas",
                                                       "page", "pages", "top pages", "url"},
                                                      {"cliques", "clicks"}, {"impressões", "impressions"})]
        except StopIteration:
            raise ValueError("Use o CSV da aba Páginas de um único período, com cliques e impressões.") from None
        for linha in linhas:
            if not linha:
                continue
            if len(linha) != len(nomes):
                raise ValueError(f"Quantidade inesperada de campos na linha {linhas.line_num}.")
            endereco = linha[url].strip()
            u = urlsplit(endereco)
            if u.scheme != "https" or u.netloc != "mp-dois.onrender.com" or endereco in urls:
                raise ValueError(f"URL repetida ou de outra propriedade na linha {linhas.line_num}.")
            urls.add(endereco)
            chave = grupo(u.path.rstrip("/") or "/")
            c, i = totais.get(chave, (0, 0))
            totais[chave] = c + contagem(linha[cliques]), i + contagem(linha[impressoes])
    if not urls:
        raise ValueError("A tabela não contém páginas.")
    return totais


def resumo(valores):
    if valores is None:
        return "sem linha"
    c, i = valores
    ctr = f"{100 * c / i:.2f}%".replace(".", ",") if i else "—"
    return f"{c} / {i} / {ctr}"


def comparar(antes, depois):
    print("Cliques / impressões / CTR por grupo nas linhas exportadas")
    print(f"{'Páginas':<22} {'Antes':>26} {'Depois':>26} {'Δ cliques':>12}")
    for chave in sorted(antes.keys() | depois.keys(), key=lambda g: (-depois.get(g, (0, 0))[1], g)):
        a, d = antes.get(chave), depois.get(chave)
        delta = f"{d[0] - a[0]:+d}" if a and d else "—"
        print(f"{chave:<22} {resumo(a):>26} {resumo(d):>26} {delta:>12}")
    print("Uma página ausente da exportação pode ter ficado fora do limite de linhas.")


if __name__ == "__main__":
    programa = argparse.ArgumentParser(description=__doc__)
    programa.add_argument("antes", type=Path)
    programa.add_argument("depois", type=Path)
    args = programa.parse_args()
    try:
        comparar(ler(args.antes), ler(args.depois))
    except (OSError, ValueError, csv.Error) as erro:
        programa.error(str(erro))
