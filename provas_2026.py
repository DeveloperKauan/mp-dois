"""Cadernos e gabaritos de 2026 publicados pela Vunesp, ligados por código e versão.

Os manifestos guardam só os nomes originais dos PDFs. Os 32 da 3ª série têm também o SHA-256
conferido em 12/12/2026; os 64 da 1ª e da 2ª foram listados no portal em 25/12/2026. Não são
folhas individuais. Para reconferir a 3ª série, baixe da fonte em pasta temporária e rode ali
`sha256sum -c /caminho/para/pesquisa/cadernos_2026.sha256`. Antes de atualizar, confira o código
e o CAD no rodapé, a versão impressa no gabarito e o resultado dos recursos (edital 10/2026,
item 15.2.2 e anexo I).
"""
from functools import cache
from pathlib import Path
import re

_PASTA = Path(__file__).parent / "pesquisa"
_MANIFESTO = _PASTA / "cadernos_2026.sha256"
_LISTA_1E2 = _PASTA / "cadernos_2026_1e2.txt"
_BASE = "https://stcdndev.blob.core.windows.net/lib/SEED2602/"
_NOME = re.compile(r"(?:[a-f0-9]{64}  )?(SEED2602_(\d{3})_([123])EM_CAD0([1-4])_(PROVA|GABARITO)-[a-f0-9]{32}\.pdf)")
# Código impresso no rodapé: aplicação, dia de prova e data (anexos I e III do edital).
_DIAS = {
    1: (("101", "Principal", 1, "12/11"), ("151", "Principal", 2, "13/11"), ("111", "Extra", 1, "09/12"), ("161", "Extra", 2, "10/12")),
    2: (("201", "Principal", 1, "10/11"), ("251", "Principal", 2, "11/11"), ("211", "Extra", 1, "09/12"), ("261", "Extra", 2, "10/12")),
    3: (("301", "Principal", 1, "04/11"), ("351", "Principal", 2, "05/11"), ("311", "Extra", 1, "16/11"), ("361", "Extra", 2, "17/11")),
}


def _arquivos(serie):
    manifesto = _MANIFESTO if serie == 3 else _LISTA_1E2
    arquivos = {}
    for linha in manifesto.read_text(encoding="ascii").splitlines():
        achado = _NOME.fullmatch(linha)
        if not achado:
            raise ValueError("Nome fora do padrão do portal.")
        nome, codigo, da_serie, versao, tipo = achado.groups()
        if int(da_serie) != serie:
            continue
        if (codigo, versao, tipo) in arquivos:
            raise ValueError("Arquivo repetido.")
        arquivos[codigo, versao, tipo] = _BASE + nome
    return arquivos


@cache
def cadernos_2026(serie=3):
    """Cruza por código e versão, nunca pela ordem dos links. Sem rede."""
    try:
        arquivos = _arquivos(serie)
    except (OSError, ValueError):
        return ()
    dias = []
    for codigo, aplicacao, dia, data in _DIAS[serie]:
        pares = [(v, arquivos[codigo, v, "PROVA"], arquivos[codigo, v, "GABARITO"]) for v in "1234"
                 if (codigo, v, "PROVA") in arquivos and (codigo, v, "GABARITO") in arquivos]
        if pares:
            dias.append(dict(codigo=codigo, aplicacao=aplicacao, dia=dia, data=data, pares=pares))
    return tuple(dias)
