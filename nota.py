"""Nota estimada do Provão Paulista, matéria por matéria.

O edital de 2026 define o peso de cada prova e, na 3ª série, o peso de cada área conforme o curso.
A Vunesp ainda padroniza as notas e não publica a fórmula, nem diz como o peso das áreas se combina
com os 30% da 3ª série. O resultado daqui é uma estimativa feita com a proporção de acertos.
O mesmo cálculo roda no navegador, em static/mp/nota.js, com o contrato gerado por contrato().
"""
from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache

from regras_provao import decimal_valido, regra_informativa_2026


@dataclass(frozen=True)
class Materia:
    nome: str
    area: str
    icone: str


MATERIAS = {
    "lp": Materia("Português", "linguagens", "pen-line"),
    "li": Materia("Inglês", "linguagens", "languages"),
    "mat": Materia("Matemática", "matematica", "pi"),
    "bio": Materia("Biologia", "natureza", "dna"),
    "fis": Materia("Física", "natureza", "atom"),
    "qui": Materia("Química", "natureza", "flask-conical"),
    "his": Materia("História", "humanas", "landmark"),
    "geo": Materia("Geografia", "humanas", "globe"),
    "fil": Materia("Filosofia", "humanas", "brain"),
    "soc": Materia("Sociologia", "humanas", "users"),
}
# A ordem é a dos pesos no Quadro V do edital.
AREAS_PROVA = {"linguagens": "Linguagens", "matematica": "Matemática",
               "humanas": "Ciências Humanas", "natureza": "Ciências da Natureza"}
# Primeiro dia: Linguagens e Natureza. Segundo dia: Matemática e Humanas.
DIAS = (("linguagens", "natureza"), ("matematica", "humanas"))
_COMUNS = dict(lp=18, li=6, mat=18, bio=8, fis=8, qui=8)
ITENS = {
    1: {**_COMUNS, "his": 8, "geo": 8, "fil": 8},
    2: {**_COMUNS, "his": 8, "geo": 8, "soc": 8},
    3: {**_COMUNS, "his": 7, "geo": 7, "fil": 5, "soc": 5},
}
QUESTOES = 90
REDACAO_MAXIMA = 20
CONCLUSOES = {"2026": "Termino em 2026", "2027": "Termino em 2027",
              "2028": "Termino em 2028", "eja": "Faço EJA"}
# Provas que ainda não aconteceram para quem conclui em cada ano (depois de dezembro de 2026).
A_FAZER = {"2026": (), "2027": (3, "red"), "2028": (2, 3, "red"), "eja": ()}


@lru_cache(maxsize=1)
def pesos_etapas():
    composicoes = regra_informativa_2026()[0]
    regular = tuple(peso for _, peso in composicoes["regular"])
    eja = (0, 0, *(peso for _, peso in composicoes["eja"]))
    return {"regular": regular, "eja": eja}


def regime(conclusao):
    return "eja" if conclusao == "eja" else "regular"


def areas_curso():
    return {codigo: rotulo for codigo, (rotulo, _) in regra_informativa_2026()[1].items()}


def itens_por_area(serie):
    total = dict.fromkeys(AREAS_PROVA, 0)
    for materia, quantidade in ITENS[serie].items():
        total[MATERIAS[materia].area] += quantidade
    return total


def valor_do_acerto(area=None, reg="regular"):
    """Quanto um acerto da 3ª série soma na nota final, em cada área da prova."""
    peso_prova = pesos_etapas()[reg][2]
    if not area:
        return dict.fromkeys(AREAS_PROVA, Fraction(peso_prova, QUESTOES))
    pesos = regra_informativa_2026()[1][area][1][:4]
    itens = itens_por_area(3)
    return {a: Fraction(p * peso_prova, sum(pesos) * itens[a]) for a, p in zip(AREAS_PROVA, pesos)}


def pontos_serie(serie, acertos, reg="regular", area=None):
    """acertos: total de 0 a 90 ou acertos por matéria. Só o total supõe acertos espalhados por igual."""
    peso = pesos_etapas()[reg][serie - 1]
    if not isinstance(acertos, dict):
        return Fraction(acertos * peso, QUESTOES)
    if serie < 3 or not area:
        return Fraction(sum(acertos.values()) * peso, QUESTOES)
    valor = valor_do_acerto(area, reg)
    return sum((n * valor[MATERIAS[m].area] for m, n in acertos.items()), Fraction(0))


def cartao(serie=3, materia="lp"):
    """O cartão-resposta da página inicial: uma matéria e quanto cada acerto soma, antes dos pesos do curso."""
    valor = Fraction(pesos_etapas()["regular"][serie - 1], QUESTOES)
    return {"campo": f"s{serie}_{materia}", "serie": serie, "materia": MATERIAS[materia].nome,
            "questoes": ITENS[serie][materia], "valor": float(valor), "por_ponto": int(1 / valor)}


@lru_cache(maxsize=1)
def contrato():
    """Os números que o navegador usa. Nada é repetido à mão no JavaScript."""
    areas = regra_informativa_2026()[1]
    return {
        "pesos": {r: list(p) for r, p in pesos_etapas().items()},
        "areas": {a: {"nome": nome, "pesos": dict(zip(AREAS_PROVA, pesos))}
                  for a, (nome, pesos) in areas.items()},
        "areasProva": AREAS_PROVA,
        "materias": {m: {"nome": x.nome, "area": x.area} for m, x in MATERIAS.items()},
        "itens": {str(s): i for s, i in ITENS.items()},
        "questoes": QUESTOES, "redacao": REDACAO_MAXIMA,
        "minimo": regra_informativa_2026()[2]["minimo"],
        "comMinimo": regra_informativa_2026()[2]["instituicoes"],
        "aFazer": {c: [str(e) for e in etapas] for c, etapas in A_FAZER.items()},
    }


def ler_serie(form, serie):
    """Devolve (modo, acertos). Erro de preenchimento vira ValueError com a matéria no texto."""
    modo = form.get(f"s{serie}_modo", "")
    if modo == "pendente":
        return modo, None
    if modo == "total" or form.get(f"s{serie}_total", "").strip():
        bruto = form.get(f"s{serie}_total", "").strip()
        if not bruto:
            return "pendente", None
        total = decimal_valido(bruto, QUESTOES, True)
        if total is None:
            raise ValueError(f"{serie}ª série: use um total de 0 a {QUESTOES} acertos.")
        return "total", total
    acertos, preenchidas = {}, 0
    for materia, limite in ITENS[serie].items():
        bruto = form.get(f"s{serie}_{materia}", "").strip()
        if not bruto:
            acertos[materia] = 0
            continue
        valor = decimal_valido(bruto, limite, True)
        if valor is None:
            raise ValueError(f"{MATERIAS[materia].nome}, {serie}ª série: use de 0 a {limite} acertos.")
        acertos[materia] = valor
        preenchidas += 1
    return ("materias", acertos) if preenchidas else ("pendente", None)


def ler_redacao(form):
    bruto = form.get("red", "").strip()
    if not bruto:
        return None
    valor = decimal_valido(bruto, REDACAO_MAXIMA)
    if valor is None:
        raise ValueError(f"Redação: use uma nota de 0 a {REDACAO_MAXIMA}.")
    return valor


def calcular(series, redacao, reg="regular", area=None, meta=None):
    """series: {1: (modo, acertos), …}. Etapas pendentes entram como o que ainda dá para somar."""
    pesos = pesos_etapas()[reg]
    etapas = []
    for serie in (1, 2, 3):
        if not pesos[serie - 1]:
            continue
        modo, acertos = series.get(serie, ("pendente", None))
        soma = sum(acertos.values()) if isinstance(acertos, dict) else acertos
        etapas.append(dict(chave=str(serie), nome=f"{serie}ª série" if reg == "regular" else "Prova da EJA",
                           maximo=pesos[serie - 1], modo=modo, acertos=soma,
                           pontos=None if acertos is None else pontos_serie(serie, acertos, reg, area)))
    etapas.append(dict(chave="red", nome="Redação", maximo=pesos[3],
                       modo="pendente" if redacao is None else "total", acertos=None,
                       pontos=None if redacao is None else Fraction(redacao)))
    garantidos = sum((e["pontos"] for e in etapas if e["pontos"] is not None), Fraction(0))
    aberto = sum(e["maximo"] for e in etapas if e["pontos"] is None)
    resposta = dict(etapas=etapas, garantidos=garantidos, aberto=aberto, maximo=garantidos + aberto,
                    completa=not aberto)
    if meta is not None:
        falta = Fraction(meta) - garantidos
        resposta["meta"] = dict(
            valor=meta, falta=falta, alcancada=falta <= 0, possivel=falta <= aberto,
            ritmo=falta / aberto if aberto and 0 < falta <= aberto else None)
    return resposta
