"""Consultas públicas à estante, sem rede ou perfil individual.

Exemplos são uma leitura, pela equipe, do documento de cada disciplina em B07
(retrato 01/12/2026). Um exemplo por série/edição; a ordem não significa frequência.
"""
from analises import ANOS, chave, disciplinas
from recursos_editoriais import listar_recursos


DISCIPLINAS = {chave(nome): nome for nome in sorted(disciplinas.values())}
EDICOES = (*ANOS, "2026")  # consultar uma edição nova pode dar um recorte vazio
SERIES = ("1", "2", "3")
# Questão da aplicação regular e assunto que o guia atribui a ela.
EXEMPLOS = {
    "matematica": {
        1: {2023: (1, "números na reta"), 2024: (1, "crescimento exponencial"), 2025: (2, "porcentagem")},
        2: {2023: (1, "função afim"), 2024: (3, "probabilidade"), 2025: (2, "progressão aritmética")},
        3: {2023: (1, "média e mediana"), 2024: (1, "gráfico de função afim"), 2025: (1, "área de figuras planas")},
    },
    "fisica": {
        1: {2023: (35, "gravitação"), 2024: (27, "trabalho e energia"), 2025: (25, "cinemática")},
        2: {2023: (35, "dinâmica"), 2024: (29, "calorimetria"), 2025: (25, "termometria")},
        3: {2023: (34, "dinâmica"), 2024: (25, "cinemática"), 2025: (27, "trabalho e energia")},
    },
    "filosofia": {
        1: {2023: (37, "filosofia política de Hobbes"), 2024: (35, "ciência e senso comum"), 2025: (36, "ética")},
        2: {2023: (36, "lógica")},
        3: {2023: (35, "história da filosofia"), 2024: (38, "filosofia política"), 2025: (39, "teoria do conhecimento")},
    },
    "sociologia": {
        1: {2023: (39, "cultura e identidade")},
        2: {2023: (40, "sociologia do trabalho"), 2024: (36, "sociologia do trabalho"), 2025: (36, "cultura e sociedade")},
        3: {2023: (39, "sociologia do trabalho"), 2024: (34, "sociologia clássica"), 2025: (33, "cultura e identidade")},
    },
}


def opcoes_revisao():
    roteiros = listar_recursos("checklist")
    return {"disciplina": DISCIPLINAS, "serie": SERIES, "edicao": EDICOES,
            "mes": tuple(r.periodo for r in roteiros)}, roteiros


def ler_filtros(args, *, prefixo=""):
    opcoes, _ = opcoes_revisao()
    filtros = {}
    erros = set()
    for campo, permitidos in opcoes.items():
        valor = args.get(prefixo + campo, "")
        if valor and valor not in permitidos:
            erros.add(campo)
        elif valor:
            filtros[campo] = valor
    return filtros, erros


def origem_revisao(filtros):
    return {"de": "revisao", **{"r_" + k: valor for k, valor in filtros.items()}}


def estante(args):
    filtros, erros = ler_filtros(args)
    _, roteiros = opcoes_revisao()
    ultimo = next(reversed(roteiros), None)
    roteiro = next((r for r in roteiros if r.periodo == filtros.get("mes")), ultimo)
    if "mes" in erros:
        roteiro = None
    disc = filtros.get("disciplina")
    serie = int(filtros["serie"]) if "serie" in filtros else None
    ano = int(filtros["edicao"]) if "edicao" in filtros else None
    temas = listar_recursos("temas", disciplina=disc, serie=serie, edicao=ano) if disc and not (erros - {"mes"}) else ()
    tema = temas[0] if temas else None
    exemplo = None
    if tema:
        # Quando o aluno deixa um campo em aberto, o exemplo tem seu próprio
        # ano e série visíveis. Não estender uma questão a toda a cobertura.
        for numero, anos in tema.edicoes_por_serie:
            if serie and numero != serie:
                continue
            for edicao in reversed(anos):
                q = EXEMPLOS.get(disc, {}).get(numero, {}).get(edicao)
                if q and (not ano or edicao == ano):
                    exemplo = (numero, edicao, *q)
                    break
            if exemplo:
                break
    return dict(filtros=filtros, erros=erros, materias=DISCIPLINAS, series=SERIES, edicoes=EDICOES,
                roteiros=roteiros, roteiro=roteiro, tema=tema, exemplo=exemplo,
                pesquisou=bool(disc or serie or ano or erros - {"mes"}),
                origem=origem_revisao(filtros))
