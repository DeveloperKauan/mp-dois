"""python pesquisa/concorrencia.py snapshot.html > static/pesquisa/ofertas.json"""
import json
import sys
from pathlib import Path
from bs4 import BeautifulSoup

pagina = BeautifulSoup(Path(sys.argv[1]).read_text(), "html.parser")
def numero(texto):
    return int(texto.rsplit(":", 1)[-1].strip().replace(".", ""))

ofertas = []
for linha in pagina.select("tbody tr"):
    celulas = linha.find_all("td", recursive=False)
    if len(celulas) != 5:
        continue
    curso, local, vagas, escolhas, _ = celulas
    opcoes = [numero(b.text) for b in escolhas.select("dt b")]
    total = numero(escolhas.b.get_text(" "))
    if len(opcoes) != 4 or total != sum(opcoes):
        raise ValueError("Opções incompatíveis com o total")
    ofertas.append(dict(curso=curso.b.text, turno=curso.small.text, local=local.b.text,
                        campus=local.small.text, vagas=numero(vagas.text), opcoes=opcoes))
totais = [numero(b.text) for b in pagina.select(".resumo strong")]
assert totais == [len(ofertas), sum(o["vagas"] for o in ofertas), sum(sum(o["opcoes"]) for o in ofertas)]
print(json.dumps(dict(fonte=pagina.select_one(".datas").get_text(strip=True), totais=totais,
                      ofertas=ofertas), ensure_ascii=False))
