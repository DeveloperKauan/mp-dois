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

from flask import Blueprint, Response, current_app, redirect, render_template, request, url_for

analises = Blueprint("analises", __name__)
dados = Path(__file__).resolve().parent / "static" / "pesquisa"
disciplinas = dict(lp="Português", li="Inglês", bio="Biologia", fis="Física", qui="Química",
                   mat="Matemática", geo="Geografia", his="História", fil="Filosofia", soc="Sociologia")
ANOS = ("2023", "2024", "2025")
ORIGENS_ACERTOS = ("prova", "simulado")
ABAS = ("desempenho", "ofertas", "chamadas")
ENDPOINT_ABAS = {"desempenho": "analises.painel", "ofertas": "analises.cursos", "chamadas": "analises.cursos"}
CAMPOS = ("ano", "serie", "acertos", "materia", "pontos", "q", "ordem", "pagina", "oferta", "grupo",
          "semestre", "instituicao", "codigo", "faixa_simulada", "instituicao_filtro",
          "campus_filtro", "turno_filtro", "grupo_filtro", "reserva_filtro", "ingresso_filtro", "semestre_filtro",
          "grupo_vagas", "reserva_vagas", "item_lista")
EDITAIS = {
    "2023": "https://saresp.vunesp.com.br/sumarioexecutivo.pdf",
    "2024": "https://midiasstoragesec.blob.core.windows.net/001/2024/08/edital-provo-paulista-1_compressed.pdf",
    "2025": "https://midiasstoragesec.blob.core.windows.net/001/2025/08/edital-004-provo-paulista-seriado-sum.pdf",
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


def estado_view(**mudancas):
    estado = {k: texto(k) for k in CAMPOS if texto(k)}
    estado.update(mudancas)
    return {k: v for k, v in estado.items() if v not in ("", None)}


def estado_publico(**mudancas):
    return {k: v for k, v in estado_view(**mudancas).items()
            if k not in ("acertos", "pontos", "faixa_simulada")}


@analises.after_request
def proteger_resultado(resposta):
    campos_resultado = {"acertos", "pontos", "faixa_simulada", "acertos_iii", "ling_iii",
                        "mat_iii", "hum_iii", "nat_iii", "p1", "p2", "p3", "red"}
    if request.method == "POST" or campos_resultado.intersection(request.args):
        resposta.headers["Referrer-Policy"] = "no-referrer"
        resposta.headers["Cache-Control"] = "private, no-store"
        resposta.headers["X-Robots-Tag"] = "noindex"
    return resposta


def painel_url(aba, **mudancas):
    return url_for(ENDPOINT_ABAS[aba], **estado_publico(item_lista=None, **mudancas), **({"aba": "chamadas"} if aba == "chamadas" else {}))


analises.add_app_template_global(painel_url)

def ficha_url(codigo, da_lista=False):
    estado = estado_publico(codigo=None, codigo_chamada=texto("codigo", 24))
    if da_lista and estado:
        estado["item_lista"] = codigo
    return url_for("analises.ficha", codigo=codigo, **estado)


@analises.app_template_global()
def volta_catalogo_url(codigo):
    from ofertas import buscar_ofertas, identificador

    # A primeira página do catálogo aponta para permalinks limpos. Filtro
    # antigo ou marcador inválido deve voltar a resultados, não a âncora vazia.
    origem = texto("item_lista") or (codigo if not estado_publico() else "")
    if origem and len(origem) == 16:
        busca, ordem, filtros = consulta_catalogo()
        _, _, recorte = pagina_catalogo(buscar_ofertas(busca, ordem, filtros))
        if any(identificador(o) == origem for o in recorte):
            return painel_url("ofertas") + "#oferta-" + origem
    return painel_url("ofertas") + "#resultado-ofertas"


analises.add_app_template_global(ficha_url)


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


@lru_cache(maxsize=1)
def mudancas_preferencia():
    ofertas = [o for o in ler("ofertas.json")["ofertas"] if o["vagas"] > 0]
    completo = ranking(ofertas)
    robusto = ranking([o for o in ofertas if o["vagas"] >= 5])
    return dict(n=len(completo), n5=len(robusto), poucas=len(completo)-len(robusto),
                extremas=completo[:3], robustas=robusto[:3])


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


def dados_desempenho():
    ano_pedido = texto("ano", 8)
    ano = ano_pedido if ano_pedido in ANOS else "2025"
    series = ler(ano + ".json")
    serie_pedida = texto("serie", 25)
    serie = serie_pedida if serie_pedida in series else list(series)[-1]
    grupo, hist, acumulada, total, quartis = distribuicao(ano, serie)
    nota = request.values.get("acertos", type=int)
    nota_raw = texto("acertos", 8)
    origem_pedida = texto("origem_acertos", 12)
    origem = origem_pedida if origem_pedida in ORIGENS_ACERTOS else "prova"
    itens_nominais = itens_disciplina(ano, serie)
    itens = itens_comparaveis(ano, serie)
    max_base = sum(itens.values())
    recorte_valido = True
    posicao = erro = aviso_escala = None
    campo_erro = None
    if ano_pedido and ano_pedido not in ANOS:
        erro = "Não há distribuição publicada aqui para a edição informada. Escolha 2023, 2024 ou 2025."
        campo_erro, recorte_valido = "ano-acertos", False
    elif serie_pedida and serie_pedida not in series:
        erro = "Escolha uma série do ensino médio para consultar o recorte."
        campo_erro, recorte_valido = "serie-acertos", False
    elif nota_raw:
        limite_entrada = 90 if origem == "simulado" else max_base
        if origem_pedida and origem_pedida not in ORIGENS_ACERTOS:
            erro = "Informe se o total veio do resultado da prova ou de um simulado."
            campo_erro = "origem-acertos"
        elif nota is None or not 0 <= nota <= limite_entrada:
            erro = f"Informe um número inteiro de 0 a {limite_entrada} acertos para esta série."
            campo_erro = "acertos-entrada"
        elif origem == "simulado" and max_base < 90:
            aviso_escala = (f"Seu simulado tem {nota} acertos de 90. Não calculamos sua posição: "
                            f"a base desta série contabiliza {max_base} itens, sem mapa para converter o total.")
        elif total:
            posicao = comparacao(nota, hist, acumulada, total)

    cenario = {}
    if request.form.get("retorno_analises") == "planejamento":
        from planejamento import TRAJETORIAS, estado_cenario

        if request.form.get("coorte") in TRAJETORIAS:
            cenario = estado_cenario(request.form)
    campos_painel = estado_view(ano=None, serie=None, acertos=None, materia=None, pontos=None)
    if cenario:
        campos_painel.update(cenario, retorno_analises="planejamento")
    materia = op("materia", disciplinas, "mat")
    pontos = request.values.get("pontos", type=int)
    leitura = ""
    if texto("pontos"):
        if not itens[materia]:
            leitura = "Essa disciplina não teve questões nessa série."
        elif pontos is None or not 0 <= pontos <= itens[materia]:
            leitura = f"Informe de 0 a {itens[materia]} acertos em {disciplinas[materia]}."
        else:
            freq = {int(k): v for k, v in grupo["por_disciplina"][materia].items()}
            n = sum(freq.values())
            if n:
                baixo = sum(v for k, v in freq.items() if k < pontos)
                igual = freq.get(pontos, 0)
                leitura = (f"{disciplinas[materia]}: em {numero_br(n)} provas, "
                           f"{numero_br(100*baixo/n,1)}% ficaram abaixo de {pontos}, "
                           f"{numero_br(100*igual/n,1)}% empataram e "
                           f"{numero_br(100*(n-baixo-igual)/n,1)}% ficaram acima.")
            else:
                leitura = "Não há provas comparáveis para essa disciplina."
    redacao = sorted((float(k), n) for k, n in grupo.get("redacao", {}).items())
    n_redacao = sum(n for _, n in redacao)
    cumul = accumulate(n for _, n in redacao)
    mediana_redacao = next((v for (v, _), c in zip(redacao, cumul) if c*2 >= n_redacao), None)
    medias = [(d, itens[d], grupo["medias"].get(d) if itens[d] else None,
               grupo["contagens"].get(d, 0) if itens[d] else 0) for d in disciplinas]
    destaque = nota if posicao else quartis[1] if quartis else None
    rotulo_destaque = ("seu simulado" if origem == "simulado" else "seu total") if posicao else "mediana"
    return dict(ano=ano, anos=ANOS, series=series, serie=serie, g=grupo, total=total, nota=nota,
                nota_raw=nota_raw, origem=origem, posicao=posicao, quartis=quartis, itens=itens,
                disciplinas=disciplinas, recorte_valido=recorte_valido, erro_acertos=erro,
                campo_erro=campo_erro, aviso_escala=aviso_escala, campos_painel=campos_painel, cenario_analise=cenario,
                max_base=max_base, itens_reduzidos=[disciplinas[d] for d in itens if itens[d] < itens_nominais[d]],
                visual_distribuicao=visual_distribuicao(hist, max_base, destaque, rotulo_destaque),
                materia=materia, pontos_raw=texto("pontos", 8), leitura=leitura, medias=medias,
                mediana_redacao=mediana_redacao, n_redacao=n_redacao, edital=EDITAIS[ano], sed=SED)


POR_PAGINA = 10
GRUPOS_VAGAS = ("A", "B", "C")
RESERVAS_VAGAS = ("EP", "PPI")


def recorte_vagas(linha, grupo, reserva):
    """Células confirmadas do edital 2026 (ingresso 2027/1), sem estimar vagas."""
    if not grupo:
        return None
    if not linha or (linha["edicao_prova"], linha["ano_ingresso"], linha["semestre"]) != (2026, 2027, 1):
        return {"conhecido": False}
    fatec = linha["instituicao_id"] == "FATEC"
    tipos = ("EP",) if fatec else (reserva,) if reserva else RESERVAS_VAGAS
    celulas = [(t, linha["por_reserva"].get(t, {}).get(grupo)) for t in tipos]
    if not all(type(n) is int and n >= 0 for _, n in celulas):
        return {"conhecido": False}
    return {"conhecido": True, "fatec": fatec, "celulas": celulas}


def consulta_catalogo():
    filtros = {campo: texto(parametro, 100) for parametro, campo in (
        ("instituicao_filtro", "local"), ("campus_filtro", "campus"), ("turno_filtro", "turno"))
        if texto(parametro, 100)}
    return texto("q"), op("ordem", ("curso", "todas", "primeira", "az"), "curso"), filtros


def pagina_catalogo(ofertas):
    ultima = max(1, (len(ofertas) + POR_PAGINA - 1) // POR_PAGINA)
    pagina = max(1, min(request.values.get("pagina", 1, type=int), ultima))
    return pagina, ultima, ofertas[(pagina-1)*POR_PAGINA:pagina*POR_PAGINA]


def dados_ofertas():
    from dados_planejamento import lote_ativo, pacote_p2
    from ofertas import buscar_ofertas, contexto_da_consulta, identificador
    from planejamento import estado_cenario

    busca, ordem, filtros = consulta_catalogo()
    grupo, reserva = op("grupo_vagas", GRUPOS_VAGAS), op("reserva_vagas", RESERVAS_VAGAS)
    ofertas = buscar_ofertas(busca, ordem, filtros)
    if busca:
        from metricas_produto import registrar

        registrar("busca_curso", "com_resultado" if ofertas else "vazia")
    pagina, ultima, recorte = pagina_catalogo(ofertas)
    verificadas = pacote_p2()["catalogo.json"]["vagas_por_grupo_verificadas"]
    por_id = {v["oferta_id"]: v for v in verificadas} if grupo else {}
    linhas = []
    for oferta in recorte:
        codigo = identificador(oferta)
        linhas.append((oferta, codigo, recorte_vagas(por_id.get(codigo), grupo, reserva)))

    privado, _ = contexto_da_consulta()
    if request.form.get("coorte"):
        cenario = estado_cenario(request.form)
        privado.update({k: v for k, v in cenario.items() if k not in ("q", "ordem")})
        # A volta para editar o cenário usa POST; salvar o recorte público que
        # está de fato na tela (inclusive quando o estudante remove um filtro).
        for k in ("grupo_vagas", "reserva_vagas", "pagina", "instituicao_filtro", "campus_filtro", "turno_filtro",
                  "grupo_filtro", "reserva_filtro", "ingresso_filtro", "semestre_filtro"):
            if texto(k):
                privado[k] = texto(k)
            else:
                privado.pop(k, None)
        privado["voltou_catalogo"] = "1"
    catalogo_atual = ler("ofertas.json")
    sugestoes = {nome: sorted({o[campo].split(" · ")[0] for o in catalogo_atual["ofertas"]}, key=chave)
                 for nome, campo in (("instituicao", "local"), ("campus", "campus"), ("turno", "turno"))}
    modalidades = lote_ativo()["modalidades"]
    # Todos estes são recortes públicos da fonte; grupo e reserva de anos distintos
    # nunca são reaproveitados implicitamente como atributos pessoais.
    candidatos = (("q", "Busca", busca), ("instituicao_filtro", "Instituição", filtros.get("local")),
                  ("campus_filtro", "Campus", filtros.get("campus")), ("turno_filtro", "Turno", filtros.get("turno")),
                  ("grupo_vagas", "Grupo", grupo), ("reserva_vagas", "Reserva", reserva),
                  ("grupo_filtro", "Grupo histórico", op("grupo_filtro", GRUPOS_VAGAS)),
                  ("reserva_filtro", "Reserva histórica", modalidades.get(texto("reserva_filtro"))))
    ativos = [(rotulo, v, painel_url("ofertas", pagina=None, **{campo: None}) + "#resultado-ofertas")
              for campo, rotulo, v in candidatos if v]
    return dict(sugestoes_filtro=sugestoes, filtros=filtros, filtros_ativos=ativos, grupo_vagas=grupo,
                vagas_confirmadas=len(verificadas), reserva_vagas=reserva, privado=privado, modalidades=modalidades, base=catalogo_atual,
                data_procura=catalogo_atual["fonte"].partition("última atualização ")[2].rstrip("."),
                ha_zero=any(n == 0 for _, _, v in linhas if v and v["conhecido"] for _, n in v["celulas"]),
                busca=busca, ordem=ordem, linhas_catalogo=linhas, quantidade=len(ofertas),
                pagina=pagina, ultima=ultima, mudancas=mudancas_preferencia())


def retorno_lista_historica(ies, codigo, semestre):
    """Só associe a ficha do catálogo ao código/documento efetivamente conferido."""
    from ofertas import CAMPOS_SEGUNDA, FILTROS_LISTA, catalogo, historico_da_oferta
    from planejamento import CAMPOS_CENARIO, origem_acompanhamento

    origem = texto("origem_ficha", 32)
    oferta = catalogo().get(origem)
    if not oferta:
        return None
    vinculo, _ = historico_da_oferta(oferta)
    if not vinculo or (vinculo["instituicao"], vinculo["codigo"], str(vinculo["semestre"])) != (ies, codigo, semestre):
        return None
    filtros = {k: v for k, v in estado_publico().items() if k in FILTROS_LISTA}
    permitidos = (set(CAMPOS_CENARIO) | set(CAMPOS_SEGUNDA) |
                  {"tipo_resultado", "valor_resultado", "ano", "serie", "acertos", "faixa_simulada", "comparar_busca"})
    # Uma opção da comparação deixada em branco é diferente de herdar a
    # seleção da primeira oferta. Preserve essa decisão no POST de volta.
    vazios_explicitos = set(CAMPOS_SEGUNDA) - {"segunda"}
    campos = [(k, v[:160]) for k, v in request.form.items()
              if k in permitidos and k not in FILTROS_LISTA and (v or k in vazios_explicitos)]
    acompanhar, ids = origem_acompanhamento(request.form, origem)
    if acompanhar:
        campos += [("acompanhar_" + k, v) for k, v in acompanhar.items()]
        campos += [("acompanhar_oferta", id_) for id_ in ids]
    return dict(id=origem, curso=oferta["curso"], campus=oferta["campus"], campos=campos,
                destino=url_for("analises.ficha", codigo=origem, _anchor="historico", **filtros))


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
                retorno_ficha=retorno_lista_historica(ies, codigo, semestre),
                n_ofertas=len(identificadas), identificadas=sorted(identificadas)[:15])


@analises.route("/cursos-e-vagas", methods=("GET", "POST"), defaults={"aba_fixa": "ofertas"}, endpoint="cursos")
@analises.route("/analises", methods=("GET", "POST"))
def painel(aba_fixa=None):
    aba = "chamadas" if aba_fixa == "ofertas" and op("aba", ABAS) == "chamadas" else (aba_fixa or op("aba", ABAS))
    if not aba:
        aba = "chamadas" if "oferta" in request.args else "ofertas" if "q" in request.args else "desempenho"
    contexto = dict(desempenho=dados_desempenho, ofertas=dados_ofertas, chamadas=dados_chamadas)[aba]()
    if aba == "chamadas" and request.method != "HEAD":
        from metricas_produto import registrar
        registrar("chamadas_consultadas", "geral")
    return render_template("analises.html", aba=aba, estado=estado_view(), pagina_canonica=ENDPOINT_ABAS[aba], **contexto)


@analises.get("/chamadas-anteriores")
def listas():
    return redirect(painel_url("chamadas"), code=301)


def visual_distribuicao(hist, limite, destaque, rotulo):
    """Uma única série ordenada para desenhar as barras e ler as contagens."""
    linhas = tuple(enumerate(hist[:limite + 1]))
    pico = max((n for _, n in linhas), default=0)
    unidade = max(1, 10 ** (len(str(pico)) - 1) // 2)
    intervalo = 2 * unidade
    topo = max(intervalo, (pico + intervalo - 1) // intervalo * intervalo)
    barras = " ".join(f"M{k + .5} 48v-{48 * n / topo:.2f}" for k, n in linhas if n)
    marcador = f"M{destaque + .5} 0V48" if destaque is not None else ""
    return dict(linhas=linhas, limite=limite, destaque=destaque, rotulo=rotulo, topo=topo,
                barras=barras, marcador=marcador, marcas=(0, 30, 60, limite))


@analises.get("/analises/30-acertos-em-2025")
def materia_30():
    ano, serie = "2025", "EM-3ª série"
    g, hist, acumulada, total, quartis = distribuicao(ano, serie)
    limite = sum(itens_comparaveis(ano, serie).values())
    return render_template("materia_acertos.html", ano=ano, serie=serie, g=g, total=total,
                           mediana=quartis[1] if quartis else None,
                           posicao=comparacao(30, hist, acumulada, total),
                           visual_distribuicao=visual_distribuicao(hist, limite, 30, "exemplo"), sed=SED)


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
