"""Estudar: treino rápido com correção, provas e gabaritos, redação e os textos de orientação."""
from flask import abort, current_app, redirect, render_template, request, url_for

from analises import a_cada_cem, analises, comparacao, numero_da_serie, recorte
from edicao import AREA_ESTUDANTE, PORTAL, agenda_edicao
from estudo_editorial import guias
from metricas_produto import registrar
from nota import ITENS, MATERIAS
from provas_2026 import cadernos_2026
from provas_anteriores import CADERNOS_2025, COMENTADAS, PAGINA_2025, TEMA_DO_SITE, TEMAS_DE_REDACAO
from recursos_editoriais import listar_recursos
from regras_provao import decimal_valido, regra_informativa_2026
from treino import NOMES, RODADAS, corrigir, modo_da_rodada

# Nome curto na navegação, título para a busca, descrição e página em templates/estudo.
MATERIAIS_ESTUDO = {
    "provas": ("Provas e gabaritos", "Provas e gabaritos do Provão Paulista 2025 e 2026",
               "Baixe as provas e os gabaritos de 2026 e 2025 da 1ª, 2ª e 3ª séries. Ache o seu caderno pelo código do rodapé.", "provas.html"),
    "redacao": ("Oficina de redação", "Oficina de redação para o Provão Paulista",
                "Escreva com um tema que já caiu no Provão, veja se o texto tem o tamanho certo e confira os quatro critérios da correção.", "redacao.html"),
    "edital": ("Regras do Provão", "Regras do Provão Paulista 2026: grupos, pesos e mínimo de acertos",
               "Entenda as regras do edital de 2026 em português claro: grupos A, B e C, pesos, mínimo de acertos e lista de espera.", "edital.html"),
    "leituras": ("Entenda o candidato por vaga", "O que o candidato por vaga diz e o que ele não diz",
                 "Veja como ler o número de candidatos por vaga do Provão Paulista e por que ele não é a sua chance de passar.", "leituras.html"),
    "vestibulares": ("Provão, Fuvest ou Enem", "Provão Paulista, Fuvest ou Enem: qual prova fazer?",
                     "Compare Provão Paulista, Fuvest e Enem: quem pode fazer, como é a prova e o que cada nota vale.", "vestibulares.html"),
    "apoio": ("Onde tirar dúvidas", "Onde tirar dúvidas sobre o Provão Paulista",
              "Saiba com quem falar: monitoria gratuita para estudar e Área do Estudante para resultado, recurso e matrícula.", "apoio.html"),
}
SECOES_LEGADAS = {"estudos": "provas", **{s: s for s in MATERIAIS_ESTUDO if s != "provas"}}


def serie_pedida():
    return numero_da_serie(request.values.get("serie"))


def redirecionar_guia(secao):
    """Endereços antigos de estudo. O navegador conserva a âncora sozinho."""
    material = SECOES_LEGADAS[secao]
    estado = {}
    if material == "provas" and (serie := serie_pedida()):
        estado["serie"] = serie
    elif material == "redacao" and request.args.get("vestibular") in {"provao", "fuvest", "enem"}:
        estado["vestibular"] = request.args["vestibular"]
    elif material == "apoio":
        codigo = request.args.get("correcao", "")
        if len(codigo) == 16 and all(c in "0123456789abcdef" for c in codigo):
            estado["correcao"] = codigo
    return redirect(url_for("analises.estudar_material", material=material, **estado), code=301)


@analises.get("/cartilhas")
def cartilhas():
    return redirecionar_guia("estudos")


@analises.get("/guia-do-provao")
def guia_legado():
    secao = request.args.get("secao")
    if secao in SECOES_LEGADAS:
        return redirecionar_guia(secao)
    if "correcao" in request.args:
        return redirecionar_guia("apoio")
    return redirect(url_for("analises.jornada"), code=301)


DISCIPLINAS_DO_TREINO = {"matematica": MATERIAS["mat"], "portugues": MATERIAS["lp"],
                         "fisica": MATERIAS["fis"], "geografia": MATERIAS["geo"]}


@analises.route("/estudar", methods=["GET", "POST"])
def jornada():
    """O treino corre questão por questão no navegador; sem JavaScript, o formulário corrige a rodada inteira."""
    post = request.method == "POST"
    if post:
        request.max_content_length = 4096
    valor = (request.form if post else request.args).get("treino")
    valido = valor in {str(i + 1) for i in range(len(RODADAS))}
    rodada = int(valor) if valido else 1
    correcao = corrigir(request.form, rodada) if post and valido else None
    incompleto = post and correcao is None
    if correcao:
        registrar("treino_corrigido", modo_da_rodada(rodada))
    return render_template("jornada.html", questoes=RODADAS[rodada - 1], rodada=rodada, rodadas=NOMES,
                           disciplinas=DISCIPLINAS_DO_TREINO, correcao=correcao, incompleto=incompleto,
                           provas={n: cadernos_2026(n) for n in (1, 2, 3)}, itens=ITENS, materias=MATERIAS,
                           guias=guias(), roteiros=listar_recursos("checklist")), (400 if incompleto else 200)


def _cadernos_por_codigo():
    """Código do rodapé: série, dia e os arquivos de cada versão."""
    return {d["codigo"]: dict(serie=n, dia=d["dia"], extra=d["aplicacao"] == "Extra", data=d["data"],
                              versoes={v: (prova, gabarito) for v, prova, gabarito in d["pares"]})
            for n in (1, 2, 3) for d in cadernos_2026(n)}


def _conferir_simulado(serie):
    """Soma os dois dias e, quando a escala bate com a dos microdados, mostra a posição na turma de 2025."""
    r = recorte("2025", serie)
    dias = [request.form.get(campo, "").strip()[:4] for campo in ("dia1", "dia2")]
    for numero, (valor, maximo) in enumerate(zip(dias, (48, 42)), 1):
        if decimal_valido(valor, maximo, True) is None:
            return dict(serie=serie, dias=dias, erro=f"{numero}º dia: use um número inteiro de 0 a {maximo}.")
    primeiro, segundo = map(int, dias)
    total = primeiro + segundo
    posicao = comparacao(total, r["hist"], r["acumulada"], r["total"]) if r["limite"] == 90 else None
    return dict(serie=serie, dias=dias, total=total, erradas=(48 - primeiro, 42 - segundo), recorte=r,
                cem=a_cada_cem(posicao) if posicao else None)


@analises.route("/estudar/<material>", methods=["GET", "POST"])
def estudar_material(material):
    if material not in MATERIAIS_ESTUDO:
        abort(404)
    if request.method == "POST" and material != "provas":
        abort(405)
    dados, status = {}, 200
    if material == "provas":
        if request.method == "GET" and "acertos" in request.args:
            return redirect(url_for("analises.estudar_material", material=material, serie=serie_pedida() or 3))
        cadernos = _cadernos_por_codigo()
        codigo = request.args.get("codigo")
        if codigo not in cadernos:
            codigo = next((c for c, d in cadernos.items() if d["serie"] == (serie_pedida() or 3)), None)
        serie = cadernos[codigo]["serie"] if codigo else serie_pedida() or 3
        versao = request.args.get("versao")
        simulado = _conferir_simulado(serie_pedida() or 3) if request.method == "POST" else None
        status = 400 if simulado and simulado.get("erro") else 200
        dados.update(serie=serie, cadernos=cadernos, codigo=codigo,
                     versao=versao if codigo and versao in cadernos[codigo]["versoes"] else None, simulado=simulado,
                     portal=PORTAL, anteriores=CADERNOS_2025, comentadas=COMENTADAS, pagina_2025=PAGINA_2025,
                     materias=MATERIAS, recursos=next((e for e in agenda_edicao()[0] if e.ancora == "resposta-gabarito"), None))
    elif material == "redacao":
        dados.update(temas=TEMAS_DE_REDACAO, tema_do_site=TEMA_DO_SITE)
    elif material == "apoio":
        from ofertas import catalogo
        import disputa
        codigo = request.args.get("correcao", "")
        dados.update(correcao=disputa.cursos().get(codigo) if codigo in catalogo() else None, area_estudante=AREA_ESTUDANTE,
                     relatos_disponiveis=current_app.config.get("PROVAO_RELATOS_DISPONIVEIS", False))
    elif material in ("edital", "leituras"):
        import disputa
        pesos, areas, piso = regra_informativa_2026()
        dados.update(pesos=pesos, areas=areas, minimo=piso["minimo"], exemplo=disputa.comparacoes(("Psicologia",))[0]["campi"])
    nome, titulo, descricao, pagina = MATERIAIS_ESTUDO[material]
    return render_template("estudo/" + pagina, material=material, materiais=MATERIAIS_ESTUDO, nome=nome,
                           titulo_estudo=titulo, descricao_estudo=descricao, **dados), status


@analises.route("/meu-resultado", methods=("GET", "POST"))
def resultado_estudante():
    """Endereço antigo da comparação de acertos. As notas enviadas não seguem no endereço novo."""
    return redirect(url_for("analises.painel"), 303)
