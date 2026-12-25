"""Vagas e convocados de 2026 para cada oferta de 2027.

O código de opção do edital de 2025 (ingresso 2026) continua em 2026 (ingresso 2027).
Um curso só é ligado quando código, nome e turno batem nos dois editais e o nome também
bate na lista de chamadas. Vínculos já conferidos em vinculos.json têm prioridade.
As listas 4 a 6 da USP saíram pela Fuvest e estão em chamadas_fuvest.json.

Uso: python pesquisa/historico_vagas.py [edital.pdf] > static/pesquisa/historico_ofertas.json
"""
from collections import Counter, defaultdict
import csv
from difflib import SequenceMatcher
import json
from pathlib import Path
import re
import sys

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from pesquisa.areas_cursos import CODIGO, EDITAL, QUADROS, curso_base, simples  # noqa: E402

DADOS = RAIZ / "static" / "pesquisa"
TURNOS = (("integral", "integral"), ("matutino", "manha"), ("manha", "manha"), ("vespertino", "tarde"),
          ("tarde", "tarde"), ("noturno", "noite"), ("noite", "noite"), ("ead", "ead"))


def turno_base(texto):
    """'1º ao 4º Matutino, 5º e 6º Noturno' começa de manhã; 'Vespertino/Noturno' continua composto."""
    texto = simples(texto)
    achados = sorted((texto.find(termo), valor) for termo, valor in TURNOS if termo in texto)
    if not achados:
        return None
    if re.search(r"vespertino[\W_]{0,3}noturno", texto):
        return "tarde/noite"
    return achados[0][1]


def linhas_2025(caminho):
    """(instituição, código sem zeros, curso, turno, vagas) de cada curso do edital de 2025."""
    import pdfplumber

    instituicao, quadros = None, iter(QUADROS)
    with pdfplumber.open(caminho) as pdf:
        for pagina in pdf.pages:
            for tabela in pagina.extract_tables():
                cabecalho = simples(" ".join(c or "" for c in tabela[0]))
                if cabecalho.startswith("campus codigo cursos"):
                    instituicao = next(quadros)
                elif cabecalho.startswith("cod. opcao"):
                    instituicao = "FATEC"
                elif "humanas exatas" in cabecalho:
                    instituicao = None
                if not instituicao:
                    continue
                for celulas in tabela:
                    linha = _linha(instituicao, [(c or "").strip() for c in celulas])
                    if linha:
                        yield instituicao, *linha


def _linha(instituicao, celulas):
    for i, celula in enumerate(celulas[:3]):
        if not re.fullmatch(CODIGO[instituicao], celula):
            continue
        resto = [c for c in celulas[i + 1:] if c]
        nomes = [c for c in resto if len(simples(c)) > 3]
        coluna = 1 if instituicao == "FATEC" and len(nomes) > 1 else 0
        curso = nomes[coluna] if len(nomes) > coluna else None
        turno = next((t for c in resto[resto.index(curso) + 1:] if (t := turno_base(c))), None) if curso else None
        vagas = next((int(c) for c in resto if re.fullmatch(r"\d{1,3}", c)), None)
        return celula.lstrip("0"), curso, turno, vagas
    return None


def mesmo_nome(outro, nome):
    """Aceita só diferença de digitação, como 'Gerontogia' e 'Gerontologia'."""
    return SequenceMatcher(None, curso_base(outro), nome).ratio() > .92


def convocacoes():
    """Convocados por lista, nome e código publicado de cada curso do 1º semestre."""
    listas, nomes, codigos = defaultdict(Counter), {}, {}
    with open(DADOS / "chamadas.csv", encoding="utf-8") as arquivo:
        for linha in csv.DictReader(arquivo):
            if linha["semestre"] != "1":
                continue
            chave = linha["instituicao"], linha["codigo"].lstrip("0")
            listas[chave][int(linha["chamada"])] += int(linha["convocacoes"])
            nomes[chave] = linha["curso_primeira_linha"]
            codigos[chave] = linha["codigo"]
    for lista in json.loads((DADOS / "chamadas_fuvest.json").read_bytes())["chamadas"]:
        for codigo, quantidade in lista["por_codigo"].items():
            if ("USP", codigo.lstrip("0")) in nomes:
                listas["USP", codigo.lstrip("0")][lista["chamada"]] += quantidade
    return listas, nomes, codigos


def gerar(caminho=EDITAL):
    from pesquisa.vagas_grupo import id_publico

    ofertas = {id_publico(o): o for o in json.loads((DADOS / "ofertas.json").read_bytes())["ofertas"]}
    codigos = json.loads((DADOS / "p2" / "catalogo.json").read_bytes())["vagas_por_grupo_verificadas"]
    conferidos = {(v["local"], v["campus"], v["curso"], v["turno"]): v
                  for v in json.loads((DADOS / "vinculos.json").read_bytes()) if v["semestre"] == "1"}
    edital = {(inst, cod): (curso, turno, vagas) for inst, cod, curso, turno, vagas in linhas_2025(caminho)}
    listas, nomes, publicados = convocacoes()
    saida, motivos = {}, Counter()
    for linha in sorted(codigos, key=lambda v: v["oferta_id"]):
        oferta = ofertas[linha["oferta_id"]]
        vinculo = conferidos.get((oferta["local"], oferta["campus"], oferta["curso"], oferta["turno"]))
        codigo = (vinculo["codigo"] if vinculo else linha["codigo_oficial"]).lstrip("0")
        chave = linha["instituicao_id"], codigo
        curso, turno, vagas = edital.get(chave, (None, None, None))
        nome = curso_base(oferta["curso"])
        if chave not in listas:
            motivos["sem lista em 2026"] += 1
            continue
        if not vinculo:
            # Na Fatec, o próprio código traz unidade, curso e turno.
            if curso is None and chave[0] == "FATEC":
                curso, turno = nomes[chave], turno_base(oferta["turno"])
            if curso is None:
                motivos["código ausente no edital de 2025"] += 1
                continue
            if not mesmo_nome(curso, nome) or not mesmo_nome(nomes[chave], nome):
                motivos["nome diferente"] += 1
                print("nome:", chave, "|", oferta["curso"], "|", curso, "|", nomes[chave], file=sys.stderr)
                continue
            if turno != turno_base(oferta["turno"]):
                motivos["turno diferente"] += 1
                print("turno:", chave, oferta["curso"], "|", oferta["turno"], turno_base(oferta["turno"]), "|", turno,
                      file=sys.stderr)
                continue
        por_lista = listas[chave]
        saida[linha["oferta_id"]] = dict(codigo=publicados[chave], vagas=vagas,
                                       listas=[por_lista.get(i, 0) for i in range(1, max(por_lista) + 1)])
        motivos["conferido antes" if vinculo else "ligado por código, nome e turno"] += 1
    return dict(ingresso=2026, fonte="Listas de convocação do ingresso de 2026 e edital do Provão Paulista 2025",
                ofertas=saida), motivos


if __name__ == "__main__":
    resultado, motivos = gerar(Path(sys.argv[1]) if len(sys.argv) > 1 else EDITAL)
    json.dump(resultado, sys.stdout, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    print(dict(motivos), file=sys.stderr)
