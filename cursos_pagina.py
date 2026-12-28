"""Página de cursos: candidatos por vaga, com busca, filtros e os links antigos preservados."""
from bisect import bisect_left
from datetime import date
from difflib import get_close_matches
from functools import lru_cache
from math import ceil
from statistics import median

from flask import abort, jsonify, make_response, redirect, render_template, request, url_for

from analises import analises, chave, numero_br
from chamadas import pagina_de_chamadas, panorama as panorama_chamadas
from dados_planejamento import lote_ativo
import disputa
from guia import ESCOLAS, base
from metricas_produto import registrar
import nota
from nota import areas_curso
from ofertas import (area_inferida, buscar_ofertas, catalogo, identificador, relevancia_curso, termos_de_busca)
from regras_provao import regra_informativa_2026
from relatos_de_nota import faixas_de_relatos

POR_PAGINA = 10
# Onde a régua para: cada parada é uma barra do desenho, e a última vale para qualquer disputa.
PARADAS = (1, 1.5, 2, 3, 4, 5, 7, 10, 15, 20, 30, 40, 50, 70, 100, 150, 200, 300, 400, 500, 700, 1000)
MARCAS = (1, 5, 15, 40, 100, 300, 1000)
ATALHOS = ("Medicina", "Direito", "Psicologia", "Enfermagem", "Computação", "Veterinária", "Administração", "Educação Física")
ORDENS = {
    "concorridos": ("Mais disputados", "do mais ao menos disputado"),
    "tranquilos": ("Menos disputados", "do menos ao mais disputado"),
    "procurados": ("Mais procurados", "do mais ao menos procurado"),
    "vagas": ("Mais vagas", "de quem tem mais vagas a quem tem menos"),
    "nome": ("De A a Z", "em ordem alfabética"),
}
PERIODOS = {"Manhã": "De manhã", "Tarde": "À tarde", "Noite": "À noite", "Integral": "Integral",
            "EaD": "A distância", "Misto": "Muda de turno"}
GRUPOS = {"A": "escola estadual", "C": "Etec", "B": "outra escola pública ou EJA"}
CRITERIOS = {
    "concorridos": lambda o: o["posicao"],
    "tranquilos": lambda o: (o["taxa"], -o["vagas"], o["id"]),
    "procurados": lambda o: (-o["primeira"], o["posicao"]),
    "vagas": lambda o: (-o["vagas"], o["posicao"]),
    "nome": lambda o: (chave(o["rotulo"]), o["posicao"]),
}

# Ordem dos links antigos da página inicial (?ordem=0…4) e da antiga página de cursos.
ORDENS_ANTIGAS = ("procurados", "tranquilos", "concorridos", "vagas", "nome")
ORDENS_DO_CATALOGO = {"primeira": "concorridos", "todas": "concorridos", "az": "nome", "curso": ""}
FILTROS_DO_CATALOGO = {"instituicao_filtro", "campus_filtro", "turno_filtro", "reserva_vagas", "pagina",
                       "item_lista", "leitura", "grupo_filtro", "reserva_filtro", "ingresso_filtro", "semestre_filtro"}
PERIODO_ANTIGO = {"matutino": "Manhã", "vespertino": "Tarde", "noturno": "Noite", "noite": "Noite",
                  "integral": "Integral", "manha": "Manhã", "tarde": "Tarde", "ead": "EaD"}


def _endereco(**campos):
    return url_for("analises.cursos", **{k: v for k, v in campos.items() if v})


def endereco_antigo(args):
    """Endereço novo para os links de busca e ficha que já circulavam na página inicial."""
    codigo = args.get("curso", "")
    if codigo in base():
        return url_for("analises.ficha", codigo=codigo)
    ordem, pagina = args.get("ordem", type=int), args.get("p", 1, type=int)
    return _endereco(q=args.get("q", "")[:90].strip(), turno=args.get("turno", ""),
                     uni=args.get("uni", "") if args.get("uni") in ESCOLAS else "",
                     ordem=ORDENS_ANTIGAS[ordem] if ordem in range(1, len(ORDENS_ANTIGAS)) else "",
                     p=pagina if pagina > 1 else "")


def endereco_do_catalogo(args):
    """Links antigos desta mesma página: filtros de texto livre viram busca e período."""
    if not (args.keys() & FILTROS_DO_CATALOGO or args.get("ordem") in ORDENS_DO_CATALOGO):
        return None
    turno = args.get("turno_filtro", "")
    periodo = PERIODO_ANTIGO.get(chave(turno).split(" ")[0], "")
    textos = (args.get("q", ""), args.get("instituicao_filtro", ""), args.get("campus_filtro", ""),
              "" if periodo else turno)
    grupo = args.get("grupo_vagas", "")
    return _endereco(q=" ".join(" ".join(textos).split())[:90], turno=periodo or args.get("turno", ""),
                     uni=args.get("uni", ""), area=args.get("area", ""),
                     grupo_vagas=grupo if grupo in GRUPOS else "",
                     ordem=ORDENS_DO_CATALOGO.get(args.get("ordem"), args.get("ordem", "")))


SEM_FILTROS = dict(q="", uni="", area="", turno="", grupo_vagas="", ordem="concorridos", ate="")


def consulta():
    def escolhido(campo, permitidos, padrao=""):
        valor = request.args.get(campo, "")
        return valor if valor in permitidos else padrao
    return dict(q=" ".join(request.args.get("q", "")[:90].split()), uni=escolhido("uni", ESCOLAS),
                area=escolhido("area", areas_curso()), turno=escolhido("turno", PERIODOS),
                grupo_vagas=escolhido("grupo_vagas", GRUPOS), ordem=escolhido("ordem", ORDENS, "concorridos"),
                ate=escolhido("ate", {f"{p:g}" for p in PARADAS[:-1]}))


def vagas_do_grupo(oferta, grupo):
    """Vagas iniciais de um grupo: todas, e quantas são reservadas a pretos, pardos e indígenas."""
    celulas = oferta["grupo"]["por_reserva"]
    ppi = celulas.get("PPI", {}).get(grupo) or 0
    return dict(total=(celulas["EP"].get(grupo) or 0) + ppi, ppi=ppi)


def _parada(taxa):
    """Em qual barra da régua o curso cai. Conta com uma casa, como a página mostra."""
    return min(bisect_left(PARADAS, round(taxa, 1)), len(PARADAS) - 1)


def barras(ofertas):
    """Quantos cursos há até cada parada da régua."""
    contagem = [0] * len(PARADAS)
    for o in ofertas:
        contagem[_parada(o["taxa"])] += 1
    return contagem


def procurar(c):
    """Tudo o que combina com a busca e os filtros, sem olhar o limite da régua."""
    termos = termos_de_busca(c["q"])
    lista = [o for o in disputa.cursos().values()
             if (not c["uni"] or o["escola"] == c["uni"]) and (not c["area"] or o["area"] == c["area"])
             and (not c["turno"] or o["periodo"] == c["turno"])
             and (not c["grupo_vagas"] or vagas_do_grupo(o, c["grupo_vagas"])["total"])
             and all(t in o["busca"] for t in termos)]
    lista.sort(key=CRITERIOS[c["ordem"]])
    if termos and c["ordem"] != "nome":
        lista.sort(key=lambda o: relevancia_curso(o["nome"], termos))
    return lista


@lru_cache(maxsize=1)
def _vocabulario():
    palavras = {}
    for o in base().values():
        for palavra in f"{o['nome']} {o['cidade']}".replace("/", " ").split():
            if len(palavra) > 3:
                palavras.setdefault(chave(palavra), palavra.lower())
    return palavras


def quis_dizer(texto):
    """Corrige a digitação palavra por palavra, só quando a correção encontra algum curso."""
    vocabulario, novas = _vocabulario(), []
    for termo in termos_de_busca(texto):
        if any(termo in o["busca"] for o in base().values()):
            novas.append(vocabulario.get(termo, termo))
            continue
        parecida = get_close_matches(termo, vocabulario, n=1, cutoff=0.72)
        if not parecida:
            return None
        novas.append(vocabulario[parecida[0]])
    sugestao = " ".join(novas)
    termos = termos_de_busca(sugestao)
    return sugestao if termos and any(all(t in o["busca"] for t in termos) for o in base().values()) else None


def _resumo_dos_filtros(c):
    """Frase curta com o recorte escolhido, para o título da lista e para o leitor de tela."""
    partes = []
    if c["area"]:
        partes.append("de " + areas_curso()[c["area"]].split(" e ")[0].lower())
    if c["uni"]:
        partes.append(("na " if c["uni"] != "FATEC" else "nas ") + disputa.NOMES[c["uni"]] + ("s" if c["uni"] == "FATEC" else ""))
    if c["turno"]:
        partes.append(PERIODOS[c["turno"]][0].lower() + PERIODOS[c["turno"]][1:])
    if c["grupo_vagas"]:
        partes.append("com vaga para " + GRUPOS[c["grupo_vagas"]])
    if c["ate"]:
        partes.append(f"com até {c['ate'].replace('.', ',')} por vaga")
    if c["q"]:
        partes.append(f"para “{c['q']}”")
    return " ".join(partes)


def _por_que_vazio(c, achados):
    """O que explicar quando nada combina: o limite da régua, os filtros ou a digitação."""
    if achados:
        return dict(menor=min(o["taxa"] for o in achados), total=len(achados))
    if c["q"] and procurar({**SEM_FILTROS, "q": c["q"]}):
        return dict(so_a_busca=True)
    return dict(sugestao=quis_dizer(c["q"]) if c["q"] else None)


def pagina_de_cursos():
    c = consulta()
    achados = procurar(c)
    parada = PARADAS.index(float(c["ate"])) if c["ate"] else len(PARADAS) - 1
    lista = [o for o in achados if _parada(o["taxa"]) <= parada]
    filtrada = any(c[k] for k in ("q", "uni", "area", "turno", "grupo_vagas", "ate"))
    paginas = max(1, ceil(len(lista) / POR_PAGINA))
    p = min(paginas, max(1, request.args.get("p", 1, type=int)))
    if c["q"]:
        registrar("busca_curso", "com_resultado" if lista else "vazia")

    def link(**mudar):
        campos = {**c, **mudar}
        if campos["ordem"] == "concorridos":
            campos["ordem"] = ""
        return _endereco(**campos)

    return render_template(
        "cursos.html", c=c, lista=lista[(p - 1) * POR_PAGINA:p * POR_PAGINA], total=len(lista), p=p, paginas=paginas,
        filtrada=filtrada, link=link, ordens=[(k, nome) for k, (nome, _) in ORDENS.items()], periodos=PERIODOS, grupos=GRUPOS, areas=areas_curso(),
        escolas=disputa.NOMES, resumo=_resumo_dos_filtros(c), panorama=disputa.panorama(), listas=panorama_chamadas(), atalhos=ATALHOS,
        paradas=PARADAS, limites=[(f"{x:g}", f"Até {x:g} por vaga".replace(".", ",")) for x in PARADAS[:-1]],
        marcas=[(PARADAS.index(m), m) for m in MARCAS], barras=barras(achados), parada=parada,
        vazio=None if lista else _por_que_vazio(c, achados), vagas_do_grupo=vagas_do_grupo,
        exemplo=disputa.comparacoes(("Psicologia",))[0]["campi"],
        data=date.fromisoformat(disputa.fonte()).strftime("%d/%m/%Y"))


@analises.get("/cursos-e-vagas", endpoint="cursos")
def cursos():
    if request.args.get("aba") == "chamadas":
        if request.method != "HEAD":
            registrar("chamadas_consultadas", "geral")
        return render_template("chamadas.html", **pagina_de_chamadas())
    antigo = endereco_do_catalogo(request.args)
    return redirect(antigo, 302) if antigo else pagina_de_cursos()


@lru_cache(maxsize=1)
def _linhas():
    """Uma linha por curso, do mais ao menos disputado, com o que a lista precisa para responder sem ir ao servidor."""
    linhas = []
    for o in disputa.cursos().values():
        visivel = chave(f"{o['rotulo']} {o['universidade']} {o['onde']} {o['quando']}")
        # Só o que a busca encontra e o rótulo não mostra: bairro, sigla da faculdade, grau.
        extra = " ".join(dict.fromkeys(t for t in o["busca"].split() if t not in visivel and len(t) > 1))
        linhas.append([o["id"], o["rotulo"], o["escola"], o["onde"], o["quando"], o["vagas"], o["primeira"],
                       o["area"] or "", o["periodo"], o["chamados"]["total"] if o["chamados"] else 0,
                       *(vagas_do_grupo(o, g)["total"] for g in GRUPOS), extra])
    return linhas


@analises.get("/cursos-e-vagas/mapa.json", endpoint="mapa_cursos")
def mapa():
    resposta = jsonify(_linhas())
    resposta.add_etag()
    resposta.cache_control.public = True
    resposta.cache_control.max_age = 86400
    return resposta.make_conditional(request)


analises.add_app_template_global(disputa.frase_da_vaga)


def referencias_relatadas(codigo):
    """Notas relatadas do lote ativo, quando houver alguma para este curso."""
    return sorted((r for r in lote_ativo()["referencias"].values() if r.get("oferta_id") == codigo),
                  key=lambda r: (-r["ingresso"], r["semestre"], r["grupo"], r["modalidade_rotulo"]))


def parecidos(oferta, limite=4):
    """O mesmo curso em outros lugares ou, se ele for único, a mesma área na mesma cidade."""
    iguais = disputa.mesmo_curso(oferta)
    if len(iguais) > 1:
        escolhidos = iguais[:limite]
        if oferta["id"] not in {o["id"] for o in escolhidos}:
            escolhidos = [*iguais[:limite - 1], next(o for o in iguais if o["id"] == oferta["id"])]
        return dict(tipo="curso", lista=escolhidos, total=len(iguais))
    vizinhos = sorted((o for o in disputa.cursos().values() if o["cidade"] == oferta["cidade"]
                       and o["area"] == oferta["area"] and o["id"] != oferta["id"]), key=lambda o: (o["taxa"], o["id"]))
    return dict(tipo="cidade", lista=vizinhos[:limite], total=len(vizinhos))


def titulo_oferta(o):
    """Preserva o curso, o campus e o turno. O H1 mantém o nome por extenso."""
    nome = o["rotulo"]
    if nome.startswith("Curso 51:"):
        nome = "Curso 51 de Exatas"
    elif len(nome) > 50:
        nome = nome.partition(", ")[0].partition(" com Ênfase")[0]
    if nome == "Tecnologia em Análise e Desenvolvimento de Sistemas":
        nome = "Análise e Desenvolvimento de Sistemas"
    oferta = f"{nome} · {o['universidade']} {o['onde']}, {o['quando']}"
    taxa = numero_br(o["taxa"], 1).removesuffix(",0")
    com_procura = f"{oferta} · {taxa} por vaga | Provão 2026"
    if len(com_procura) <= 66:
        return com_procura
    return oferta + (" | Provão Paulista 2026" if len(oferta) <= 50 else " | Provão 2026")


def resumo_oferta(o):
    """Distingue edição e ingresso e evita repetir cidade, campus e sigla."""
    local = f"{o['universidade']} {o['onde']}, {o['quando']}"
    vaga = "vaga" if o["vagas"] == 1 else "vagas"
    procura = f"{numero_br(o['taxa'], 1)} por vaga"
    dados = f"{numero_br(o['primeira'])} em 1ª opção para {o['vagas']} {vaga} em 2027"
    texto = f"{o['rotulo']} ({local}). Provão Paulista 2026, {procura}. {dados}. Veja vagas por grupo e chamadas."
    if len(texto) > 165:
        texto = f"{o['rotulo']} ({local}). {dados}. {procura} no Provão 2026."
    if len(texto) > 165:
        texto = f"{local}. Provão Paulista 2026, código {o['grupo']['codigo_oficial']}. {dados}. {procura}."
    return texto


@analises.get("/ofertas/2026/<codigo>", endpoint="ficha")
def ficha(codigo):
    o = disputa.cursos().get(codigo)
    if o is None:
        abort(404)
    registrar("ficha_aberta", "geral")
    listas = dict(oferta=f"{o['escola']} {o['nome']}")
    if o["chamados"]:
        listas = dict(instituicao=o["escola"], codigo=o["chamados"]["codigo"], semestre="1")
    area, regra = o["area"], regra_informativa_2026()[2]
    valores = nota.valor_do_acerto(area) if area else {}
    return render_template(
        "curso.html", o=o, panorama=disputa.panorama(), resumo_oferta=resumo_oferta(o), titulo_oferta=titulo_oferta(o),
        data=date.fromisoformat(disputa.fonte()).strftime("%d/%m/%Y"),
        endereco_listas=url_for("analises.cursos", aba="chamadas", _anchor="resultado-chamadas", **listas),
        area=areas_curso().get(area), area_inferida=area_inferida(codigo),
        valores=sorted(((a, float(v)) for a, v in valores.items()), key=lambda x: -x[1]),
        minimo=regra["minimo"] if o["escola"] in regra["instituicoes"] else None,
        parecidos=parecidos(o), relatos=faixas_de_relatos(), referencias=referencias_relatadas(codigo), por_grupo=disputa.chamados_por_grupo(o),
        parte=disputa.parte_por_grupo())


@analises.get("/ofertas/2026/<codigo>/vaga", endpoint="vaga")
def vaga(codigo):
    """O quadro da disputa de um curso, para trocar sem recarregar a página."""
    o = disputa.cursos().get(codigo)
    if o is None:
        abort(404)
    resposta = make_response(render_template("vaga.html", o=o, outros=disputa.em_outros_lugares(o)))
    resposta.headers["X-Robots-Tag"] = "noindex"
    resposta.add_etag()
    resposta.cache_control.public = True
    resposta.cache_control.max_age = 3600
    return resposta.make_conditional(request)


def cartao_publico(oferta, detalhes=False):
    codigo = identificador(oferta)
    cartao = dict({campo: oferta[campo] for campo in ("curso", "local", "campus", "turno")},
                  id=codigo, url=url_for("analises.ficha", codigo=codigo))
    if detalhes:
        o = disputa.cursos()[codigo]
        cartao.update(nome=o["rotulo"], lugar=f'{o["universidade"]} {o["onde"]}, {o["quando"]}',
                      area=o["area"], escola=o["escola"], taxa=o["taxa"], frase=disputa.frase_da_vaga(o["taxa"]))
    return cartao


@analises.post("/api/catalogo")
def consulta_rapida():
    """Sugestões de curso e restauração dos salvos, sem perfil nem notas no endereço."""
    request.max_content_length = 4096
    if request.mimetype != "application/x-www-form-urlencoded":
        return jsonify(erro="Formato inválido"), 415
    detalhes = request.form.get("detalhes") == "disputa"
    if "id" in request.form:
        codigos = list(dict.fromkeys(request.form.getlist("id")))
        if len(codigos) > 24 or any(len(codigo) != 16 for codigo in codigos):
            return jsonify(erro="Lista inválida"), 400
        return jsonify(itens=[cartao_publico(catalogo()[k], detalhes) for k in codigos if k in catalogo()])
    termo = request.form.get("q", "").strip()[:120]
    achados = buscar_ofertas(termo, "curso") if len(termo) >= 2 else []
    return jsonify(total=len(achados), itens=[cartao_publico(o, detalhes) for o in achados[:6 if detalhes else 5]])
