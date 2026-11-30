import csv
import json
import unicodedata
from functools import lru_cache
from pathlib import Path

from flask import Blueprint, render_template, request

analises = Blueprint("analises", __name__)
dados = Path(__file__).resolve().parent / "static" / "pesquisa"
disciplinas = dict(lp="Português", li="Inglês", bio="Biologia", fis="Física", qui="Química",
                   mat="Matemática", geo="Geografia", his="História", fil="Filosofia", soc="Sociologia")

@lru_cache(maxsize=4)
def ler(nome):
    return json.loads((dados / nome).read_text(encoding="utf-8"))

def chave(texto):
    return unicodedata.normalize("NFKD", texto.casefold()).encode("ascii", "ignore").decode()

@lru_cache(maxsize=1)
def chamadas():
    with (dados / "chamadas.csv").open(encoding="utf-8", newline="") as arquivo:
        return list(csv.DictReader(arquivo))

@analises.get("/analises")
def painel():
    ano = request.args.get("ano", "2025")
    if ano not in {"2023", "2024", "2025"}:
        ano = "2025"
    series = ler(ano + ".json")
    serie = request.args.get("serie")
    if serie not in series:
        serie = list(series)[-1]
    grupo = series[serie]
    hist = sorted((int(k), n) for k, n in grupo["hist"].items())
    total = grupo["completos"]
    nota = request.args.get("acertos", type=int)
    posicao = None
    if nota is not None and 0 <= nota and total:
        abaixo = sum(n for k,n in hist if k < nota)
        igual = dict(hist).get(nota, 0)
        posicao = [100*n/total for n in (abaixo, igual, total-abaixo-igual)]
    def quantil(fracao):
        acumulado = 0
        for k,n in hist:
            acumulado += n
            if acumulado >= total*fracao:
                return k
    base = ler("ofertas.json")
    busca = request.args.get("q", "").strip()
    termos = chave(busca).split()
    ofertas = [o for o in base["ofertas"] if all(t in chave(" ".join(o[c] for c in
               ("curso","turno","local","campus"))) for t in termos)]
    pagina = max(1, min(request.args.get("pagina", 1, type=int), (len(ofertas)+24)//25))
    consulta = request.args.get("oferta", "").strip()
    contagens = {}
    for linha in chamadas():
        if consulta and not all(t in chave(" ".join(linha[c] for c in ("codigo","instituicao","curso_primeira_linha"))) for t in chave(consulta).split()):
            continue
        par = (linha["semestre"], linha["chamada"])
        contagens[par] = contagens.get(par, 0) + int(linha["convocacoes"])
    return render_template("analises.html", **dict(ano=ano,series=series,serie=serie,g=grupo,
        hist=hist, maximo=max((n for _,n in hist), default=1), nota=nota,posicao=posicao,
        quartis=[quantil(q) for q in (.25,.5,.75)], disciplinas=disciplinas,base=base,
        ofertas=ofertas[(pagina-1)*25:pagina*25], quantidade=len(ofertas), pagina=pagina,busca=busca, consulta=consulta, contagens=sorted(contagens.items())))
