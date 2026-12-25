"""Área do conhecimento de cada oferta, para aplicar os pesos do Provão III.

Os anexos VIII, IX, X e XII do edital trazem uma coluna "Área" por curso. O
documento de 2025 está no repositório e usa os mesmos códigos de opção de 2026.
Uma oferta sem código em 2025 herda a área do mesmo curso na mesma instituição
e, na falta dele, em outra. Essas linhas ficam marcadas como inferidas.

Uso: python pesquisa/areas_cursos.py [edital.pdf] > static/pesquisa/areas_cursos.json
"""
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sys
import unicodedata

RAIZ = Path(__file__).resolve().parents[1]
EDITAL = RAIZ / "static" / "SEED2503_224_20250730141547.pdf"
AREAS = (("humanas", "humanas"), ("exatas", "exatas"), ("biologicas", "biologicas"))
CODIGO = {"USP": r"\d{4,5}/\d{1,4}", "UNESP": r"\d{2,3}", "UNICAMP": r"\d{1,3}", "FATEC": r"\d{7}"}
QUADROS = ("USP", "UNESP", "UNICAMP")  # ordem dos anexos VIII, IX e X


def simples(texto):
    normal = unicodedata.normalize("NFKD", (texto or "").casefold())
    limpo = "".join(c for c in normal if not unicodedata.combining(c))
    return " ".join(limpo.replace("ﬁ", "fi").replace("ﬂ", "fl").split())


def curso_base(nome):
    nome = simples(nome)
    nome = re.split(r"\(|\s-\s", nome)[0]
    return re.sub(r"[^a-z0-9 ]", " ", nome).strip()


def area(celula):
    texto = simples(celula)
    return next((chave for termo, chave in AREAS if termo in texto), None)


def linhas_do_edital(caminho):
    """(instituição, código, curso, área) de cada linha com código de opção."""
    import pdfplumber

    instituicao, quadros = None, iter(QUADROS)
    with pdfplumber.open(caminho) as pdf:
        for numero, pagina in enumerate(pdf.pages, 1):
            for tabela in pagina.extract_tables():
                cabecalho = simples(" ".join(c or "" for c in tabela[0]))
                if cabecalho.startswith("campus codigo cursos"):
                    instituicao = next(quadros)
                elif cabecalho.startswith("cod. opcao"):
                    instituicao = "FATEC"
                elif "humanas exatas" in cabecalho:
                    instituicao = None  # o quadro da Univesp não tem área por curso
                if not instituicao:
                    continue
                for celulas in tabela:
                    linha = opcao(instituicao, [c or "" for c in celulas])
                    if linha:
                        yield instituicao, *linha, numero


def opcao(instituicao, celulas):
    """(código, curso, área). Algumas linhas do PDF chegam inteiras em uma só célula."""
    valor = next((a for c in reversed(celulas) if (a := area(c))), None)
    for i, celula in enumerate(celulas[:3]):
        junta = re.match(rf"({CODIGO[instituicao]})\s+([^\d]{{4,}}?)\s+(?:Integral|Matutino|Vespertino|Noturno|EaD)\b",
                         celula.replace("\n", " "), re.I)
        if junta:
            return junta[1], junta[2], valor
        nomes = [c for c in celulas[i + 1:] if len(simples(c)) > 3]
        if nomes and re.fullmatch(CODIGO[instituicao], celula.strip()):
            coluna = 1 if instituicao == "FATEC" and len(nomes) > 1 else 0
            return celula.strip(), nomes[coluna], valor
    return None


def gerar(caminho=EDITAL):
    oficiais, por_curso, por_nome = {}, defaultdict(Counter), defaultdict(Counter)
    for instituicao, codigo, curso, valor, _ in linhas_do_edital(caminho):
        if valor:
            oficiais[instituicao, codigo.lstrip("0")] = valor
            por_curso[instituicao, curso_base(curso)][valor] += 1
            por_nome[curso_base(curso)][valor] += 1
    dados = RAIZ / "static" / "pesquisa"
    sys.path.insert(0, str(RAIZ))
    from pesquisa.vagas_grupo import id_publico

    ofertas = {id_publico(o): o for o in json.loads((dados / "ofertas.json").read_bytes())["ofertas"]}
    vagas = json.loads((dados / "p2" / "catalogo.json").read_bytes())["vagas_por_grupo_verificadas"]
    areas, inferidas, sem_area = {}, [], []
    for linha in sorted(vagas, key=lambda v: v["oferta_id"]):
        id_, instituicao = linha["oferta_id"], linha["instituicao_id"]
        nome = curso_base(ofertas[id_]["curso"])
        valor = oficiais.get((instituicao, linha["codigo_oficial"].lstrip("0")))
        if valor is None:
            candidatas = por_curso.get((instituicao, nome)) or por_nome.get(nome)
            if not candidatas:
                sem_area.append(id_)
                continue
            valor = candidatas.most_common(1)[0][0]
            inferidas.append(id_)
        areas[id_] = valor
    return dict(fonte="Edital do Provão Paulista Seriado 2025, anexos VIII, IX, X e XII",
                arquivo="/static/" + Path(caminho).name, areas=areas, inferidas=inferidas), sem_area


if __name__ == "__main__":
    resultado, faltam = gerar(Path(sys.argv[1]) if len(sys.argv) > 1 else EDITAL)
    json.dump(resultado, sys.stdout, ensure_ascii=False, indent=0, sort_keys=True)
    print(f"{len(resultado['areas'])} ofertas, {len(resultado['inferidas'])} inferidas, {len(faltam)} sem área",
          file=sys.stderr)
    for id_ in faltam:
        print("sem área:", id_, file=sys.stderr)
