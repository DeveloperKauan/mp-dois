"""Cadernos públicos da 3ª série no portal da Vunesp, verificados em 12/12/2026.

O manifesto lista apenas nomes originais e SHA-256 dos PDFs. Não são folhas
individuais. Para reconferir, baixe da fonte em pasta temporária e rode ali
`sha256sum -c /caminho/para/pesquisa/cadernos_2026.sha256`. Antes de atualizar,
confira também o código e CAD no rodapé, a versão impressa do gabarito e o
resultado dos recursos (edital 10/2026, item 15.2.2 e anexo I).
"""
from functools import cache
from pathlib import Path
import re


_MANIFESTO = Path(__file__).parent / "pesquisa" / "cadernos_2026.sha256"
_BASE = "https://stcdndev.blob.core.windows.net/lib/SEED2602/"
_NOME = re.compile(r"[a-f0-9]{64}  (SEED2602_(\d{3})_3EM_CAD0([1-4])_(PROVA|GABARITO)-[a-f0-9]{32}\.pdf)")
# Datas impressas nos gabaritos. Tamanhos dos cadernos arredondados em MB decimais.
_DIAS = (
    ("301", "Principal", 1, "04/11", "2,2 MB"),
    ("351", "Principal", 2, "05/11", "1,4 MB"),
    ("311", "Extra", 1, "16/11", "2,2 MB"),
    ("361", "Extra", 2, "17/11", "1,5 MB"),
)


@cache
def cadernos_2026():
    """Cruza por código e versão, nunca pela ordem dos links. Sem rede."""
    try:
        linhas = _MANIFESTO.read_text(encoding="ascii").splitlines()
    except (OSError, UnicodeError):
        return ()
    arquivos = {}
    for linha in linhas:
        correspondencia = _NOME.fullmatch(linha)
        if not correspondencia:
            return ()
        nome, codigo, versao, tipo = correspondencia.groups()
        chave = (codigo, versao, tipo)
        if chave in arquivos:
            return ()
        arquivos[chave] = _BASE + nome

    dias = []
    for codigo, aplicacao, dia, data, tamanho in _DIAS:
        pares = []
        for versao in "1234":
            caderno = arquivos.get((codigo, versao, "PROVA"))
            gabarito = arquivos.get((codigo, versao, "GABARITO"))
            if caderno and gabarito:
                pares.append((versao, caderno, gabarito))
        if pares:
            dias.append(dict(codigo=codigo, aplicacao=aplicacao, dia=dia,
                             data=data, tamanho=tamanho, pares=pares))
    return tuple(dias)
