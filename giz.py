"""O texto da lousa da capa, transformado em traços de giz.

Cada traço é uma vez em que a mão encosta na lousa. O navegador desenha um depois do outro (static/mp/lousa.js),
então dá para trocar a frase no template sem redesenhar nada. As letras vêm da EMS Tech, uma fonte de um traço só:
static/fontes/ems-tech.svg, com a licença em OFL-ems-tech.txt.
"""
import re
from functools import lru_cache
from pathlib import Path
from xml.etree import ElementTree

_SVG = "{http://www.w3.org/2000/svg}"
_FONTE = Path(__file__).parent / "static" / "fontes" / "ems-tech.svg"


@lru_cache(maxsize=1)
def _letras():
    fonte = ElementTree.parse(_FONTE).getroot().find(f".//{_SVG}font")
    padrao = float(fonte.get("horiz-adv-x"))
    letras = {}
    for letra in fonte.iter(f"{_SVG}glyph"):
        tracos = [[tuple(map(float, ponto)) for ponto in re.findall(r"(-?[\d.]+) (-?[\d.]+)", traco)]
                  for traco in (letra.get("d") or "").split("M") if traco.strip()]
        letras[letra.get("unicode")] = tracos, float(letra.get("horiz-adv-x") or padrao)
    return letras


@lru_cache(maxsize=256)
def giz(texto, x, y, tamanho=50, meio=False):
    """Os traços do texto, com a linha de base em y. Com meio=True, x é o centro e não o começo."""
    letras, escala = _letras(), tamanho / 1000
    if meio:
        x -= sum(letras[c][1] for c in texto) * escala / 2
    saida = []
    for c in texto:
        tracos, largura = letras[c]
        for traco in tracos:
            pontos = [(round(x + px * escala), round(y - py * escala)) for px, py in traco]
            passos = [f"{bx - ax} {by - ay}" for (ax, ay), (bx, by) in zip(pontos, pontos[1:]) if (ax, ay) != (bx, by)]
            saida.append(f"M{pontos[0][0]} {pontos[0][1]}l" + (" ".join(passos) or "1 0").replace(" -", "-"))
        x += largura * escala
    return tuple(saida)
