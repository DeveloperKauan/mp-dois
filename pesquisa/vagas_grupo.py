"""Prepara, fora do servidor, os quadros oficiais e a ponte com o catálogo de escolhas.
Não transfere vagas entre ofertas nem calcula concorrência por grupo.
"""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import unicodedata

VERSAO = "b04.3"
PDF_SHA = "639a62596c5b91f952f0360688e0b9ab9f5c019cc26c14c4645ed06d6c4f3b66"
CAT_SHA = "4d1e5584f9986b8ba403e3fbc82fd163afe440c21c0faa17c06d667bcf245adb"
FONTE_PDF = ("https://stcdndev.blob.core.windows.net/lib/SEED2602/"
             "SEED2602---RETIFICAO-DO-EDITAL-N-10_2026-de-04-de-agosto-0f622681333c4cacaafe443228b87469.pdf")
IES = {"USP": (173, 1500), "UNESP": (166, 929), "UNICAMP": (58, 326), "FATEC": (528, 7920)}
# PDF de hash fixo: o anexo XI (Univesp, ingresso 2027/2) fica fora desta ponte.
PAGINAS = {"USP": range(2, 8), "UNESP": range(8, 14), "UNICAMP": range(14, 16), "FATEC": range(97, 114)}


def conferir(condicao, mensagem):
    if not condicao:
        raise ValueError(mensagem)


def conferir_hash(caminho, esperado):
    conferir(sha256(caminho.read_bytes()).hexdigest() == esperado, f"Fonte mudou: {caminho.name}; revisar antes de gerar.")


def oficial(campos, pagina):
    conferir(len(campos) == 17 and all(isinstance(x, str) and x.strip() for x in campos), f"Célula ausente p.{pagina}")
    ies, codigo, curso, area, unidade, turno, municipio = campos[:7]
    conferir(re.fullmatch(r"[0-9]+(?:/[0-9]+)*", codigo), f"Código inválido p.{pagina}")
    conferir(all(re.fullmatch(r"[0-9]+", v) for v in campos[7:]), f"Quantidade inválida {ies} {codigo}")
    total, ep, ppi, a,b,c,d,e,f, total2 = map(int, campos[7:])
    conferir((a+b+c, d+e+f, ep+ppi, total2) == (ep, ppi, total, total), f"Subtotal divergente {ies} {codigo}")
    return {"instituicao": ies, "codigo": codigo, "pagina_pdf": pagina, "curso": curso, "area": area,
            "unidade": unidade, "turno": turno, "municipio": municipio, "total": total,
            "por_reserva": {"EP": dict(zip("ABC", (a,b,c))), "PPI": dict(zip("ABC", (d,e,f)))}}


def extrair(pdf):
    import pymupdf  # dependência somente de pesquisa
    conferir_hash(pdf, PDF_SHA)
    registros = []
    with pymupdf.open(pdf) as doc:
        for ies, paginas in PAGINAS.items():
            for pagina in paginas:
                for tabela in doc[pagina-1].find_tables().tables:
                    for campos in tabela.extract():
                        if campos[0] == ies:
                            registros.append(oficial(campos, pagina))
    for ies,(n,vagas) in IES.items():
        grupo = [r for r in registros if r["instituicao"] == ies]
        conferir(len(grupo) == len({r["codigo"] for r in grupo}) == n and sum(r["total"] for r in grupo) == vagas,
                 f"Não reconciliado: {ies}")
    conferir([sum(r["por_reserva"][s][g] for r in registros for s in ("EP","PPI")) for g in "ABC"]
             == [6776,1565,2334], "Distribuição por grupo diverge")
    return registros


def n(s):
    """Tipografia e espaço de célula; sem stemming, aproximação ou reordenação de palavras."""
    s = ''.join(c for c in unicodedata.normalize("NFKD", s.casefold()) if not unicodedata.combining(c))
    s = s.translate(str.maketrans({"–":"-", "—":"-", "“":'"', "”":'"'}))
    return re.sub(r'\s*([/(),-])\s*', r'\1', " ".join(s.split()))


def id_publico(r):
    return sha256("\n".join(r[k] for k in ("local","campus","curso","turno")).encode()).hexdigest()[:16]


def publico(r):
    ies, cidade = r["local"].split(" · ", 1)
    turno, _, unidade = r["turno"].partition(" · ")
    return ies, n(r["curso"]), n(cidade), n(r["campus"]), n(unidade), n(turno)


def curso_oficial(r):
    curso = n(r["curso"])
    # A célula específica de Ciências Biológicas da ESALQ tem apenas o
    # parêntese final ausente. Não corrigir pontuação em outras ofertas.
    if (r["instituicao"], r["codigo"], r["unidade"], curso) == (
        "USP", "11070/4", "ESALQ", "ciencias biologicas(bacharelado/licenciatura"
    ):
        return curso + ")"
    return curso


def compativel(r, chave):
    ies, curso, cidade, campus, unidade, turno = chave
    if (ies,curso,turno) != (r["instituicao"],curso_oficial(r),n(r["turno"])):
        return False
    mun, u = n(r["municipio"]), n(r["unidade"])
    if ies == "USP":
        if u != unidade:
            return False
        # As exceções documentadas em VAGAS-GRUPO.md são por unidade
        # acadêmica, não uma equivalência geral entre campi da capital.
        if mun == "sao paulo-quadrilatero saude/direito":
            alvo = {"fm": "usp quadrilatero da saude", "fsp": "usp quadrilatero da saude",
                    "ee": "usp quadrilatero da saude", "fd": "usp largo sao francisco"}.get(u)
            return cidade == "sao paulo" and alvo is not None and campus == alvo
        # Curso interunidades IF/FM, com aulas nos dois endereços (Júpiter/FMUSP).
        # Compatibilidade documentada só para esta oferta e este código.
        if (r["codigo"], mun, u, curso, turno) == (
            "66001/4", "sao paulo/butanta/quadrilater o saude", "if/fm",
            "fisica medica(bacharelado)", "noturno"
        ):
            return (cidade, campus) == ("sao paulo", "usp butanta")
        if mun == "sao paulo/butanta/quadrilater o saude" and u == "fm":
            return (cidade, campus) == ("sao paulo", "usp quadrilatero da saude")
        locais = {
            "sao paulo/butanta": ("sao paulo", "usp butanta"),
            "sao paulo/leste": ("sao paulo", "usp leste(each)"),
            "piracicaba": ("piracicaba", "usp piracicaba(esalq)"),
            "lorena": ("lorena", "usp lorena(eel)"),
            "pirassununga": ("pirassununga", "usp pirassununga(fzea)"),
        }
        return (cidade, campus) == locais.get(mun, (mun, "usp " + mun))
    if ies == "FATEC":
        # Município com bairro declarado não substitui o teste de unidade exata.
        sp = {"sao paulo-" + bairro for bairro in ("ipiranga","itaquera","parque novo mundo","tatuape","zona leste","zona sul")}
        if mun in sp:
            mun = "sao paulo"
        if mun == "sumare(regiao de campinas)":
            mun = "sumare"
        if mun == "mogi mirim" and (cidade, campus) == ("moji mirim", "fatec mogi mirim"):
            cidade = "mogi mirim"
    if mun != cidade:
        return False
    if ies == "UNICAMP":
        return u == unidade and campus == "unicamp " + cidade
    if unidade:
        return False
    if ies == "FATEC":
        # O CPS atribui esses dois cursos à InovaSaúde, não à outra Fatec
        # de Barueri. A exceção não altera a etiqueta original do catálogo.
        if (cidade, u, campus) == ("barueri", "fatec barueri-inovasaude", "fatec barueri"):
            return (r["codigo"], curso) in {
                ("3191733", "ciencia de dados e inteligencia em saude"),
                ("3191823", "gestao estrategica de saude e hospitais"),
            }
        # Só retira o patrono entre aspas, não retira um nome de unidade/bairro.
        if u == n('Fatec Baixada Santista – “Rubens Lara” – Santos') and cidade == "santos":
            u = "fatec baixada santista"
        u = re.sub(r'-"[^"]+"$', '', u)
    return campus == u


def regra_exata(r, o):
    ies = o["instituicao"]
    if ies == "USP":
        return "USP: curso, turno, unidade, município e campus (mapa explícito)"
    if ies == "UNICAMP":
        return "UNICAMP: curso, turno, município, unidade composta e campus"
    if ies == "UNESP":
        return "UNESP: curso, turno, município e unidade"
    tags = []
    if n(r["local"].split(" · ",1)[1]) != n(o["municipio"]):
        tags.append("bairro/região")
    if n(r["campus"]) != n(o["unidade"]):
        tags.append("patrono")
    return "FATEC: curso, turno, município e unidade" + ("; " + ", ".join(tags) if tags else "")


def vincular(publicas, oficiais):
    por_curso = defaultdict(list)
    for o in oficiais:
        por_curso[o["instituicao"], curso_oficial(o)].append(o)
    itens, usos = [], Counter()
    for r in publicas:
        chave = publico(r)
        possiveis = por_curso[chave[:2]]
        candidatos = [o for o in possiveis if compativel(o, chave)]
        for o in candidatos:
            usos[chave[0], o["codigo"]] += 1
        itens.append((r,candidatos,possiveis))
    resultado = {}
    for r, candidatos, possiveis in itens:
        i = id_publico(r)
        conferir(i not in resultado, "ID público duplicado: " + i)
        ies = publico(r)[0]
        codigos = [o["codigo"] for o in candidatos]
        status, motivo = "ausente", "sem curso de mesmo nome na instituição"
        if candidatos:
            status, motivo = "ambiguo", "identidade não é um para um"
            if len(candidatos) == 1 and usos[ies,codigos[0]] == 1:
                if candidatos[0]["total"] == r["vagas"]:
                    status, motivo = "exato", "identidade e total conferidos"
                else:
                    motivo = "identidade compatível, totais divergentes"
        elif possiveis:
            status, motivo = "ambiguo", "curso localizado; campus, município, unidade ou turno sem confirmação"
        resultado[i] = {"instituicao": ies, "status": status, "motivo": motivo,
                        "codigo": codigos[0] if status == "exato" else None,
                        "regra_identidade": regra_exata(r,candidatos[0]) if status == "exato" else None}
    return resultado


def gerar(pdf, catalogo):
    conferir_hash(catalogo, CAT_SHA)
    cat = json.loads(catalogo.read_bytes())
    pub = cat["ofertas"]
    conferir(all(len(r["opcoes"]) == 4 and all(type(x) is int and x >= 0 for x in r["opcoes"]) for r in pub),
             "Opções inválidas")
    conferir([len(pub),sum(r["vagas"] for r in pub),sum(sum(r["opcoes"]) for r in pub)]
             == cat["totais"] == [925,10675,1063217], "Totais do Aluno ON divergiram")
    off = extrair(pdf)
    vinculos = vincular(pub,off)
    return {"versao_gerador": VERSAO, "prova": 2026, "ingresso": 2027, "semestre": 1,
            "fontes": {"vagas": {"url": FONTE_PDF, "data": "2026-09-29", "sha256": PDF_SHA},
                       "escolhas": {"url":"https://alunoon.com.br/provao/", "retrato":cat["fonte"], "sha256_catalogo":CAT_SHA}},
            "oficiais":off, "vinculos":vinculos,
            "cobertura": {ies:dict(Counter(v["status"] for v in vinculos.values() if v["instituicao"] == ies)) for ies in IES}}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("pdf", type=Path)
    p.add_argument("catalogo", type=Path)
    p.add_argument("saida", type=Path, help="Novo JSON de pesquisa; não substitui pacote ativo.")
    a = p.parse_args()
    pacote = gerar(a.pdf,a.catalogo)
    with a.saida.open("x", encoding="utf-8") as fp:
        json.dump(pacote, fp, ensure_ascii=False, sort_keys=True, separators=(",",":"))
        fp.write("\n")
    print(json.dumps(pacote["cobertura"], ensure_ascii=False, sort_keys=True))
