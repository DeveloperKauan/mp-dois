"""Calculadora por matéria. As notas chegam só no corpo do POST e nada é guardado no servidor."""
from flask import make_response, redirect, render_template, request, url_for

from analises import analises, ler
import disputa
from metricas_produto import registrar
import nota
from regras_provao import decimal_de_fracao, decimal_valido, regra_informativa_2026
from relatos_de_nota import faixa_da_nota, faixas_de_relatos, texto_faixa

NOMES_ETAPAS = {"1": "1ª série", "2": "2ª série", "3": "3ª série", "red": "Redação"}
EXEMPLOS_AREA = {"exatas": ("cpu", "Engenharia, computação"), "biologicas": ("heart-pulse", "Medicina, enfermagem"),
                 "humanas": ("landmark", "Direito, pedagogia")}
# Endereços e formulários antigos que chegam aqui.
CONCLUSAO_ANTIGA = {"regular_2026": "2026", "regular_2027": "2027", "regular_2028": "2028", "eja_2026": "eja",
                    "eja": "eja", "meta": "2027"}


def projecao_historica(serie, pontos):
    """Acertos na prova seguinte de quem fez pontuação parecida em 2023 e 2024."""
    modelo_serie = ler("previsao.json")[serie]
    faixa = modelo_serie["pontos"].get(str(pontos))
    if not faixa:
        return None
    treino, baixo, mediana, alto, testados, dentro = faixa
    largura = modelo_serie["largura"]
    if largura == "dezenas":
        inicio = pontos // 10 * 10
        fim = min(90, inicio + 9)
    else:
        inicio = max(0, pontos - largura)
        fim = min(90, pontos + largura)
    return dict(
        faixa=dict(n_treino=treino, p10=baixo, mediana=mediana, p90=alto,
                   n_teste=testados, dentro=dentro, cobertura=100 * dentro / testados),
        inicio=inicio, fim=fim, acertos=pontos,
    )


def _curso_e_area(origem):
    curso = disputa.cursos().get(origem.get("curso", ""))
    if curso:
        return curso, curso["area"]
    area = origem.get("area", "")
    return None, area if area in nota.areas_curso() else None


@analises.route("/calculadora", methods=("GET", "POST"))
def calculadora():
    request.max_content_length = 8192
    enviado = request.method == "POST"
    origem = request.form if enviado else request.args
    conclusao = origem.get("conclusao", "2026")
    conclusao = conclusao if conclusao in nota.CONCLUSOES else "2026"
    curso, area = _curso_e_area(origem)
    reg = nota.regime(conclusao)
    pesos = nota.pesos_etapas()[reg]
    resultado = erro = None
    modos = {s: "pendente" if s in nota.A_FAZER[conclusao] else "materias" for s in (1, 2, 3)}
    if enviado:
        try:
            meta = decimal_valido(origem.get("meta", "")) if origem.get("meta", "").strip() else None
            if origem.get("meta", "").strip() and meta is None:
                raise ValueError("Meta: use um número de 0 a 100.")
            series = {s: nota.ler_serie(origem, s) for s in (1, 2, 3) if pesos[s - 1]}
            redacao = nota.ler_redacao(origem)
            if all(acertos is None for _, acertos in series.values()) and redacao is None:
                raise ValueError("Preencha os acertos de pelo menos uma prova.")
            modos.update({s: modo for s, (modo, _) in series.items()})
            resultado = nota.calcular(series, redacao, reg, area, meta)
            registrar("simulacao_resultado", "geral")
        except ValueError as exc:
            erro = str(exc)
            modos.update({s: origem.get(f"s{s}_modo", modos[s]) for s in modos if origem.get(f"s{s}_modo") in ("materias", "total", "pendente")})
    regra = regra_informativa_2026()[2]
    relatos = faixas_de_relatos()
    acertos_iii = next((e["acertos"] for e in resultado["etapas"] if e["chave"] == "3"), None) if resultado else None
    pagina = render_template(
        "calculadora.html", form=origem if enviado else {}, enviado=enviado, conclusao=conclusao, conclusoes=nota.CONCLUSOES,
        curso=curso, area=area, areas=nota.areas_curso(), exemplos=EXEMPLOS_AREA, reg=reg, pesos=pesos, modos=modos,
        materias=nota.MATERIAS, areas_prova=nota.AREAS_PROVA, dias=nota.DIAS, itens=nota.ITENS, nomes=NOMES_ETAPAS,
        valores={a: float(v) for a, v in nota.valor_do_acerto(area, reg).items()}, quadro=regra_informativa_2026()[1],
        contrato=nota.contrato(), resultado=resultado, erro=erro, minimo=regra["minimo"],
        abaixo_do_minimo=(acertos_iii is not None and acertos_iii < regra["minimo"]
                          and (not curso or curso["escola"] in regra["instituicoes"])),
        relatos=relatos, texto_faixa=texto_faixa,
        faixa=faixa_da_nota(resultado["garantidos"], relatos["faixas"]) if resultado and resultado["completa"] and relatos else None)
    if not enviado:
        return pagina
    resposta = make_response(pagina, 400 if erro else 200)
    resposta.headers.update({"Cache-Control": "private, no-store", "X-Robots-Tag": "noindex",
                             "Referrer-Policy": "no-referrer"})
    return resposta


@analises.app_template_filter("pontos")
def pontos(valor, casas=1):
    """Fração, decimal ou número com vírgula, sem arredondar antes da hora."""
    return f"{decimal_de_fracao(valor):.{casas}f}".replace(".", ",")


def _para_calculadora():
    """Leva curso e trajetória dos endereços antigos, nunca acertos ou notas."""
    curso = request.values.get("curso") or request.values.get("oferta_preferida") or ""
    conclusao = CONCLUSAO_ANTIGA.get(request.values.get("coorte") or request.values.get("modo") or "")
    return redirect(url_for("analises.calculadora", curso=curso if curso in disputa.cursos() else None,
                            conclusao=conclusao if conclusao != "2026" else None), 303 if request.method == "POST" else 302)


@analises.route("/planejar", methods=("GET", "POST"))
def planejar():
    return _para_calculadora()


@analises.route("/simular", methods=("GET", "POST"), endpoint="simular")
def simular():
    if request.values.get("modo") == "boletim":
        return redirect(url_for("analises.nota_final"), 303 if request.method == "POST" else 302)
    return _para_calculadora()
