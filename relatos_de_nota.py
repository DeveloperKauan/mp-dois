"""Notas de boletim contadas por quem foi aprovado, sempre em faixas com pelo menos dez relatos."""
from datetime import date

from analises import ler

MINIMO = 10


def _validas(faixas, total, minimo):
    inicio, linhas = 0, []
    for faixa in faixas:
        de, ate, n = faixa["de"], faixa["ate"], faixa["n"]
        if not all(type(x) is int for x in (de, ate, n)) or de != inicio or not de < ate <= 100 or n < minimo:
            return None
        linhas.append(dict(de=de, ate=ate, n=n))
        inicio = ate
    return linhas if inicio == 100 and sum(f["n"] for f in linhas) == total else None


def faixas_de_relatos():
    """Só a distribuição de boletins de 2025, para ingresso em 2026. Qualquer falha esconde o bloco."""
    try:
        dados = ler("notas_relatadas_faixas.json")
        relatos = dados["boletim_relatos"]
        if (dados["edicao_prova"], dados["ano_ingresso"]) != (2025, 2026):
            return None
        linhas = _validas(relatos["faixas"], relatos["n"], max(MINIMO, dados["minimo_por_faixa"]))
        if not linhas:
            return None
        return dict(n=relatos["n"], faixas=linhas, pico=max(f["n"] for f in linhas),
                    data=date.fromisoformat(dados["retrato_conferido_em"]).strftime("%d/%m/%Y"))
    except (OSError, ValueError, KeyError, TypeError):
        return None


def faixa_da_nota(nota, faixas):
    """A fronteira pertence à faixa seguinte; a última inclui 100."""
    return next((i for i, f in enumerate(faixas) if f["de"] <= nota < f["ate"] or nota == f["ate"] == 100), None)


def texto_faixa(faixa):
    if faixa["de"] == 0:
        return f"Menos de {faixa['ate']}"
    return f"{faixa['de']} ou mais" if faixa["ate"] == 100 else f"De {faixa['de']} a {faixa['ate']}"
