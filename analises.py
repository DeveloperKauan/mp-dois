import csv
import io
import json
import os
import unicodedata
from bisect import bisect_left
from collections import Counter
from fractions import Fraction
from functools import lru_cache
from itertools import accumulate
from pathlib import Path

from flask import Blueprint, Response, redirect, render_template, request, url_for

analises = Blueprint("analises", __name__)
dados = Path(__file__).resolve().parent / "static" / "pesquisa"
disciplinas = dict(lp="Português", li="Inglês", bio="Biologia", fis="Física", qui="Química",
                   mat="Matemática", geo="Geografia", his="História", fil="Filosofia", soc="Sociologia")
ANOS = ("2023", "2024", "2025")
SERIES = tuple(f"EM-{n}ª série" for n in (1, 2, 3))
EDITAIS = {
    "2023": "https://saresp.vunesp.com.br/sumarioexecutivo.pdf",
    "2024": "https://midiasstoragesec.blob.core.windows.net/001/2024/08/edital-provo-paulista-1_compressed.pdf",
    "2025": "/static/SEED2503_224_20250730141547.pdf",
}
SED = ("https://dados.educacao.sp.gov.br/dataset/microdados-de-alunos-do-sistema-de-avalia"
       "%C3%A7%C3%A3o-de-rendimento-escolar-do-estado-de-s%C3%A3o-paulo")


@analises.record_once
def preparar_navegacao(estado):
    from edicao import EDITAL_2026, RETIFICACAO_2026
    from seo import DOMINIO_PADRAO, configurar_seo
    estado.app.jinja_env.globals.update(edital_provao=EDITAL_2026, retificacao_provao=RETIFICACAO_2026)
    configurar_seo(estado.app, os.environ.get("PROVAO_URL_PUBLICA", DOMINIO_PADRAO),
                   os.environ.get("PROVAO_INDEXAVEL", "1") != "0")


@lru_cache(maxsize=None)
def ler(nome):
    return json.loads((dados / nome).read_text(encoding="utf-8"))


def chave(texto):
    normal = unicodedata.normalize("NFKD", texto.casefold())
    return "".join(c for c in normal if not unicodedata.combining(c))


def texto(campo, limite=160):
    return request.values.get(campo, "").strip()[:limite]


def op(campo, valores, padrao=""):
    raw = texto(campo)
    return raw if raw in valores else padrao


@analises.after_request
def proteger_resultado(resposta):
    # Nenhuma página do site gera endereço com nota. Se alguém montar um à mão, ele não é guardado nem indexado.
    campos_resultado = {"acertos", "pontos", "nota", "p1", "p2", "p3", "red"}
    if request.method == "POST" or campos_resultado.intersection(request.args):
        resposta.headers["Referrer-Policy"] = "no-referrer"
        resposta.headers["Cache-Control"] = "private, no-store"
        resposta.headers["X-Robots-Tag"] = "noindex"
    return resposta


@lru_cache(maxsize=1)
def chamadas():
    with (dados / "chamadas.csv").open(encoding="utf-8", newline="") as arquivo:
        return tuple(csv.DictReader(arquivo))


@lru_cache(maxsize=1)
def indice_chamadas():
    # Índice por semestre + instituição + código. Um código não é global.
    por_oferta = {}
    for r in chamadas():
        k = (r["semestre"], r["instituicao"], r["codigo"])
        if k not in por_oferta:
            descricao = r.get("descricao") or r["curso_primeira_linha"]
            por_oferta[k] = (descricao, chave(" ".join((*k, descricao))), Counter())
        por_oferta[k][2][r["chamada"], r["grupo"]] += int(r["convocacoes"])
    from dados_planejamento import pacote_p2

    suplemento = pacote_p2()["../chamadas_fuvest.json"]
    for lista in suplemento["chamadas"]:
        chamada = str(lista["chamada"])
        for codigo, n in lista["por_codigo"].items():
            k = (str(suplemento["semestre"]), suplemento["instituicao"], codigo)
            if k not in por_oferta:
                descricao = f"Oferta USP {codigo}"
                por_oferta[k] = (descricao, chave(" ".join((*k, descricao))), Counter())
            por_oferta[k][2][chamada, ""] += n
    return por_oferta


@analises.app_template_filter("br")
def numero_br(valor, casas=0):
    return f"{valor:,.{casas}f}".translate(str.maketrans(",.", ".,"))


@lru_cache(maxsize=4)
def indice_ofertas(ordem):
    from ofertas import texto_busca_oferta

    def razao(o):
        return (o["opcoes"][0] if ordem == "primeira" else sum(o["opcoes"])) / o["vagas"] if o["vagas"] else -1
    ofertas = ler("ofertas.json")["ofertas"]
    if ordem in ("curso", "az"):
        ordenadas = sorted(ofertas, key=lambda o: tuple(chave(o[c]) for c in ("curso", "local", "campus", "turno")))
    else:
        ordenadas = sorted(ofertas, key=razao, reverse=True)
    return tuple((texto_busca_oferta(o), o) for o in ordenadas)


def ranking(ofertas):
    def postos(indice):
        valores = [Fraction(o["opcoes"][0] if indice else sum(o["opcoes"]), o["vagas"]) for o in ofertas]
        ranking = {}
        for posicao, valor in enumerate(sorted(valores, reverse=True), 1):
            ranking.setdefault(valor, posicao)
        return [ranking[valor] for valor in valores]
    linhas = list(zip(ofertas, postos(False), postos(True)))
    return sorted(linhas, key=lambda l: (-abs(l[1] - l[2]), l[1], l[2]))


@lru_cache(maxsize=9)
def distribuicao(ano, serie):
    grupo = ler(ano + ".json")[serie]
    hist = tuple(grupo["hist"].get(str(k), 0) for k in range(91))
    acumulada = (0, *accumulate(hist))
    total = acumulada[-1]
    quartis = tuple(bisect_left(acumulada, Fraction(total * q, 4))-1 for q in (1, 2, 3)) if total else ()
    return grupo, hist, acumulada, total, quartis


def comparacao(nota, hist, acumulada, total):
    if nota is None or not 0 <= nota <= 90 or not total:
        return None
    contagens = (acumulada[nota], hist[nota], total-acumulada[nota+1])
    return [(rotulo, n, 100*n/total) for rotulo, n in zip(("Abaixo", "Empataram", "Acima"), contagens)]


def itens_disciplina(ano, serie):
    if ano == "2023":
        return dict(lp=20, li=4, bio=8, fis=8, qui=8, mat=20, geo=7, his=7, fil=4, soc=4)
    primeira, segunda = serie.startswith("EM-1"), serie.startswith("EM-2")
    humanas = (8, 8, 0) if primeira else (8, 0, 8) if segunda else (7, 5, 5)
    return dict(lp=18, li=6, bio=8, fis=8, qui=8, mat=18,
                geo=humanas[0], his=humanas[0], fil=humanas[1], soc=humanas[2])


def itens_comparaveis(ano, serie):
    itens = itens_disciplina(ano, serie)
    # Edição 2025: porc_* do arquivo publicado usa estes divisores.
    if (ano, serie) == ("2025", "EM-2ª série"):
        itens.update(mat=17, geo=7)
    if (ano, serie) == ("2025", "EM-3ª série"):
        itens.update(bio=6)
    return itens


def dados_chamadas():
    consulta = texto("oferta")
    grupo = op("grupo", ("A","B","C"))
    semestre = op("semestre", ("1","2"))
    ies = texto("instituicao", 15).upper()
    codigo = texto("codigo", 24)
    filtros = chave(consulta).split()
    contagens = Counter()
    identificadas = []
    for (sem, instituicao, id_), (desc, nome, linhas) in indice_chamadas().items():
        if ((semestre and sem != semestre) or (ies and instituicao != ies) or
                (codigo and id_ != codigo) or not all(t in nome for t in filtros)):
            continue
        filtradas = [(ch, n) for (ch, g), n in linhas.items() if not grupo or g == grupo]
        if not filtradas:
            continue
        identificadas.append((sem, instituicao, id_, desc))
        for ch, n in filtradas:
            contagens[sem, ch] += n
    primeira = sum(n for (_, ch), n in contagens.items() if ch == "1")
    n = sum(contagens.values())
    return dict(contagens=sorted(contagens.items()), convocacoes=n, posteriores=n-primeira, consulta=consulta,
                grupo_chamada=grupo, semestre=semestre, ies=ies, codigo=codigo,
                n_ofertas=len(identificadas), identificadas=sorted(identificadas)[:15])


def numero_da_serie(valor):
    """Aceita 1, 2, 3 ou o nome usado nos microdados."""
    if valor in ("1", "2", "3"):
        return int(valor)
    return SERIES.index(valor) + 1 if valor in SERIES else None


@lru_cache(maxsize=9)
def recorte(ano, numero):
    """Uma prova: quantos alunos fizeram cada total de acertos e a média por matéria."""
    serie = SERIES[numero - 1]
    grupo, hist, acumulada, total, quartis = distribuicao(ano, serie)
    itens = itens_comparaveis(ano, serie)
    limite = sum(itens.values())
    medias = [dict(chave=d, nome=disciplinas[d], itens=itens[d], media=grupo["medias"].get(d), provas=grupo["contagens"].get(d, 0))
              for d in disciplinas if itens[d]]
    redacao = sorted((float(nota), n) for nota, n in grupo.get("redacao", {}).items())
    n_redacao = sum(n for _, n in redacao)
    meio = next((nota for (nota, _), c in zip(redacao, accumulate(n for _, n in redacao)) if c * 2 >= n_redacao), None)
    return dict(ano=ano, numero=numero, serie=serie, hist=hist[:limite + 1], acumulada=acumulada, total=total,
                limite=limite, quartis=quartis, medias=medias, redacao=meio, n_redacao=n_redacao,
                fora=[disciplinas[d] for d, n in itens_disciplina(ano, serie).items() if n > itens[d]])


def a_cada_cem(posicao):
    """Quantos ficaram abaixo, empataram e ficaram acima a cada 100 alunos, somando exatamente 100."""
    exatos = [parte[2] for parte in posicao]
    inteiros = [int(v) for v in exatos]
    for i in sorted(range(3), key=lambda i: inteiros[i] - exatos[i])[:100 - sum(inteiros)]:
        inteiros[i] += 1
    return inteiros


@analises.route("/analises", methods=("GET", "POST"))
def painel():
    origem = request.form if request.method == "POST" else request.args
    if request.method == "GET":
        # Buscas de cursos e de chamadas já moraram nesta página.
        if request.args.get("aba") == "chamadas" or "oferta" in request.args:
            return listas(302)
        if request.args.get("aba") == "ofertas" or "q" in request.args:
            return redirect(url_for("analises.cursos", q=request.args.get("q", "")[:90] or None), 302)
    ano = origem.get("ano", "") if origem.get("ano", "") in ANOS else "2025"
    numero = numero_da_serie(origem.get("serie", "")) or 3
    r = recorte(ano, numero)
    erro = posicao = acertos = None
    if request.method == "POST":
        from regras_provao import decimal_valido
        acertos = decimal_valido(request.form.get("acertos", ""), r["limite"], True)
        if acertos is None:
            erro = f"Use um número inteiro de 0 a {r['limite']}."
        else:
            posicao = comparacao(acertos, r["hist"], r["acumulada"], r["total"])
    pagina = render_template(
        "analises.html", r=r, anos=ANOS, erro=erro, acertos=acertos, posicao=posicao,
        cem=a_cada_cem(posicao) if posicao else None, digitado=request.form.get("acertos", "")[:4],
        provas={a: {n: {k: recorte(a, n)[k] for k in ("hist", "limite", "total", "medias", "fora")} for n in (1, 2, 3)} for a in ANOS},
        sed=SED, edital=EDITAIS[ano])
    return pagina, 400 if erro else 200


@analises.get("/chamadas-anteriores")
def listas(codigo=301):
    filtros = {k: request.args[k] for k in ("oferta", "semestre", "grupo", "instituicao", "codigo") if request.args.get(k)}
    return redirect(url_for("analises.cursos", aba="chamadas", **filtros), codigo)


@analises.get("/analises/30-acertos-em-2025")
def materia_30():
    r = recorte("2025", 3)
    posicao = comparacao(30, r["hist"], r["acumulada"], r["total"])
    return render_template("materia_acertos.html", r=r, posicao=posicao, cem=a_cada_cem(posicao), sed=SED)


@analises.get("/analises/30-acertos-em-2025/distribuicao.csv")
def csv_30():
    _, hist, _, _, _ = distribuicao("2025", "EM-3ª série")
    saida = io.StringIO()
    escritor = csv.writer(saida, delimiter=";", lineterminator="\n")
    escritor.writerow(("edicao", "serie", "acertos", "registros"))
    escritor.writerows((2025, 3, k, n) for k, n in enumerate(hist))
    resposta = Response("\ufeff" + saida.getvalue(), content_type="text/csv; charset=utf-8",
                        headers={"Content-Disposition": "attachment; filename=acertos-2025-3a-serie.csv"})
    resposta.add_etag()
    resposta.cache_control.public = True
    resposta.cache_control.max_age = 3600
    return resposta.make_conditional(request)
