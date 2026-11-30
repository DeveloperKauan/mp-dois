import csv
import json
import unicodedata
from functools import lru_cache
from pathlib import Path

from flask import Blueprint, current_app, render_template, request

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

@analises.app_template_filter("br")
def numero_br(valor, casas=0):
    return f"{valor:,.{casas}f}".translate(str.maketrans(",.", ".,"))

@lru_cache(maxsize=1)
def mudancas_preferencia():
    ofertas = [o for o in ler("ofertas.json")["ofertas"] if o["vagas"] > 0]
    def postos(primeira):
        valores = [(o["opcoes"][0] if primeira else sum(o["opcoes"])) / o["vagas"] for o in ofertas]
        ranking = {}
        for posicao, valor in enumerate(sorted(valores, reverse=True), 1):
            ranking.setdefault(valor, posicao)
        return [ranking[valor] for valor in valores]
    linhas = list(zip(ofertas, postos(False), postos(True)))
    return sorted(linhas, key=lambda linha: abs(linha[1] - linha[2]), reverse=True)[:3]

@analises.get("/analises")
def painel():
    aba = request.args.get("aba", "")
    if aba not in {"desempenho", "ofertas", "chamadas"}:
        aba = "chamadas" if "oferta" in request.args else "ofertas" if "q" in request.args else "desempenho"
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
    if nota is not None and 0 <= nota <= 90 and total:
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
    if aba == "ofertas" and busca:
        current_app.logger.info("evento=busca_ofertas vazio=%s", not bool(ofertas))
    ordem = request.args.get("ordem", "todas")
    def razao(oferta):
        escolhas = oferta["opcoes"]
        return (escolhas[0] if ordem == "primeira" else sum(escolhas)) / oferta["vagas"] if oferta["vagas"] else -1
    ofertas.sort(key=razao, reverse=True)
    pagina = max(1, min(request.args.get("pagina", 1, type=int), (len(ofertas)+24)//25))
    consulta = request.args.get("oferta", "").strip()
    contagens = {}
    grupo_chamada = request.args.get("grupo","")
    for linha in chamadas():
        if grupo_chamada in ("A","B","C") and linha["grupo"] != grupo_chamada:
            continue
        if consulta and not all(t in chave(" ".join(linha[c] for c in ("codigo","instituicao","curso_primeira_linha"))) for t in chave(consulta).split()):
            continue
        par = (linha["semestre"], linha["chamada"])
        contagens[par] = contagens.get(par, 0) + int(linha["convocacoes"])
    primeira = sum(n for (_, ch), n in contagens.items() if ch == "1")
    convocacoes = sum(contagens.values())
    hist_redacao = sorted((float(k), v) for k, v in grupo.get("redacao", {}).items())
    n_redacao = sum(v for _, v in hist_redacao)
    acumulado = 0
    mediana_redacao = None
    for valor, n in hist_redacao:
        acumulado += n
        if acumulado * 2 >= n_redacao:
            mediana_redacao = valor
            break
    materia = request.args.get("materia", "mat")
    pontos = request.args.get("pontos", type=int)
    leitura = ""
    if materia in disciplinas and pontos is not None:
        freq = {int(k):v for k,v in grupo["por_disciplina"][materia].items()}
        if max(freq, default=0) == 0:
            leitura = "Esta coluna não permite comparar o desempenho nesta série."
        elif pontos < 0 or pontos > max(freq):
            leitura = f"A faixa observada nesta edição vai de {min(freq)} a {max(freq)} acertos."
        else:
            n = sum(freq.values())
            abaixo = sum(v for k,v in freq.items() if k < pontos)
            leitura = (f"{disciplinas[materia]}: entre {numero_br(n)} registros, "
                       f"{numero_br(100*abaixo/n,1)}% ficaram abaixo de {pontos} acertos "
                       f"e {numero_br(100*freq.get(pontos,0)/n,1)}% empataram.")
    return render_template("analises.html", **dict(grupo_chamada=grupo_chamada,materia=materia,pontos=pontos,leitura=leitura,mudancas=mudancas_preferencia(), aba=aba, ordem=ordem, posteriores=convocacoes-primeira, convocacoes=convocacoes, n_redacao=n_redacao, mediana_redacao=mediana_redacao, ano=ano,series=series,serie=serie,g=grupo,
        hist=hist, maximo=max((n for _,n in hist), default=1), nota=nota,posicao=posicao,
        quartis=[quantil(q) for q in (.25,.5,.75)], disciplinas=disciplinas,base=base,
        ofertas=ofertas[(pagina-1)*25:pagina*25], quantidade=len(ofertas), pagina=pagina,busca=busca, consulta=consulta, contagens=sorted(contagens.items())))
