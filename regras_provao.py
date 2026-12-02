"""Aritmética exata da referência comunitária, separada do boletim oficial."""
from decimal import Decimal
from fractions import Fraction
from functools import lru_cache

from dados_planejamento import pacote_p2


def decimal_valido(texto, maximo=100, inteiro=False):
    """Conserva zero e decimal original; não admite vazio, expoente ou NaN."""
    texto = str(texto).strip().replace(",", ".")
    partes = texto.split(".")
    if len(texto) > 16 or len(partes) > 2 or not all(p.isascii() and p.isdigit() for p in partes):
        return None
    valor = Decimal(texto)
    if not 0 <= valor <= maximo or (inteiro and valor != valor.to_integral_value()):
        return None
    return int(valor) if inteiro else valor


@lru_cache(maxsize=1)
def fatores_historicos():
    regra = next(r for r in pacote_p2()["regras.json"]["regras"]
                 if r["regra_id"] == "comunitaria_historica_2025_v1")
    return tuple(Fraction(e["peso"], e["maximo"]) for e in regra["etapas"])


def parcelas_historicas(valores):
    if len(valores) != 4:
        raise ValueError("A referência histórica exige três etapas e redação.")
    return tuple(Fraction(v) * fator for v, fator in zip(valores, fatores_historicos()))


def decimal_de_fracao(valor):
    """Somente para apresentação. As decisões comparam a fração original."""
    if isinstance(valor, Fraction):
        return Decimal(valor.numerator) / Decimal(valor.denominator)
    return valor


@lru_cache(maxsize=1)
def regra_informativa_2026():
    """Os quadros informativos usam a mesma fonte da ficha e do guia."""
    contrato = pacote_p2()["regras.json"]
    por_id = {r["regra_id"]: r for r in contrato["regras"]}
    legendas = {"I": "Seriado I", "II": "Seriado II",
                "III": "Seriado III, múltipla escolha", "redacao": "Redação"}
    regimes = {"regular": "edital_2026_regular_quadro_ii", "eja": "edital_2026_eja_quadro_iv"}
    composicoes = {
        regime: tuple((f'{legendas[e["etapa"]]} ({e["edicao_prova"]})', e["peso"])
                      for e in por_id[id_regra]["etapas"] if e["aplicavel"])
        for regime, id_regra in regimes.items()
    }
    areas_fonte = contrato["pesos_area_2026"]
    areas = {
        atalho: (rotulo, tuple(areas_fonte[id_area]))
        for atalho, rotulo, id_area in (
            ("humanas", "Humanas e Artes", "humanas_e_artes"),
            ("exatas", "Exatas e Tecnológicas", "exatas_e_tecnologicas"),
            ("biologicas", "Biológicas e Saúde", "biologicas_e_saude"),
        )
    }
    return composicoes, areas, contrato["piso_objetivo_2026"]
