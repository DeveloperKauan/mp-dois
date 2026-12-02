"""B03: identificação histórica offline. Não emite dados de alunos nem publica notas."""
import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import re
import unicodedata

PDF_SHA = "1473c1de26e960bc207bd701d3f7e8e473edc30140bcd614a1f719da69c54dfb"
FONTE = ("https://stcdndev.blob.core.windows.net/lib/SEED2503/"
         "DOE%2029.09.2025%20-%20Executivo%20III%20-%20RETIFICA%C3%87%C3%83O%20DO%20EDITAL"
         "%20SEDUC%20N%C2%BA%204-2025%20-%20PROV%C3%83O%20PAULISTA%20SERIADO.pdf")
PAGINAS = {"USP": range(4, 13), "UNESP": range(13, 19), "UNICAMP": range(19, 21)}
QUADROS = {"USP": (172, 1500), "UNESP": (165, 929), "UNICAMP": (57, 327)}
DIM = ("ingresso", "semestre", "instituicao", "curso", "campus", "turno")


def norm(valor):
    if valor is None:
        return ""
    return " ".join("".join(c for c in unicodedata.normalize("NFD", str(valor).casefold())
                            if not unicodedata.combining(c)).split())


def nota(valor):
    """Número em 0–100, sem arredondamento, agrupador de milhar ou reescala."""
    s = str(valor).strip()
    if not re.fullmatch(r"[0-9]{1,3}(?:[.,][0-9]+)?", s):
        return None
    d = Decimal(s.replace(",", "."))
    return d if 0 <= d <= 100 else None


def chave(linha):
    return tuple(norm(linha.get(c)) for c in DIM)


def catalogo_historico(pdf):
    """Somente quadros históricos documentados; FATEC/UNIVESP não estão nesta ponte."""
    import pymupdf  # usado só para preparar o dicionário histórico, nunca no Flask
    if sha256(pdf.read_bytes()).hexdigest() != PDF_SHA:
        raise ValueError("A versão do PDF mudou; confira os anexos antes de gerar.")
    lote = []
    with pymupdf.open(pdf) as doc:
        for ies, paginas in PAGINAS.items():
            ofertas = []
            for p in paginas:
                for t in doc[p-1].find_tables().tables:
                    for r in t.extract():
                        if r[0] != ies:
                            continue
                        if (len(r) != 18 or not all(r[i] for i in (0,1,2,4,5))
                                or not all(re.fullmatch(r"[0-9]+", x or "") for x in r[6:16])):
                            raise ValueError(f"Esquema de oferta inválido, pág. {p}.")
                        tot, ep, ppi, a,b,c,d,e,f, conf = map(int, r[6:16])
                        ok = (tot, tot, ep, ppi) == (ep+ppi, conf, a+b+c, d+e+f) and r[16] == "Igual"
                        ofertas.append(dict(ingresso=2026, semestre=1, instituicao=ies, codigo=r[1],
                                            curso=r[2], campus=r[3], turno=r[4], municipio=r[5],
                                            total=tot, reservas_conferem=ok, pagina=p))
            if (len({r["codigo"] for r in ofertas}), sum(r["total"] for r in ofertas)) != QUADROS[ies] or len(ofertas) != QUADROS[ies][0]:
                raise ValueError(f"Totais históricos divergentes para {ies}.")
            lote.extend(ofertas)
    if [(r["instituicao"], r["codigo"]) for r in lote if not r["reservas_conferem"]] != [("UNICAMP", "15")]:
        raise ValueError("As divergências do documento não coincidem com o retrato.")
    return lote


@dataclass
class Indice:
    por_chave: dict
    periodos: set
    cursos: set
    cursos_unidades: set
    sem_grau: set


def indice(ofertas):
    por_chave = defaultdict(dict)
    periodos, cursos, cursos_unidades, sem_grau = set(), set(), set(), set()
    for oferta in ofertas:
        k = chave(oferta)
        codigo = oferta["codigo"]
        if not codigo or not all(k[:4]) or not k[5]:
            raise ValueError("Código/descrição oficial inválidos.")
        periodos.add(k[:3])
        cursos.add(k[:4])
        if k[4]:
            cursos_unidades.add(k[:5])
        # Diagnóstico de grafia apenas; esta transformação NÃO participa do vínculo.
        base = re.sub(r" ?(?:\((?:bacharelado|licenciatura)\)|- (?:bacharelado|licenciatura))$", "", k[3])
        if base != k[3]:
            sem_grau.add(k[:3] + (base,))

        if not k[4]:
            continue  # unidade não identificada no PDF; município não preenche campus
        if codigo in por_chave[k]:
            raise ValueError("Oferta histórica incompleta ou código repetido.")
        por_chave[k][codigo] = oferta
    return Indice(dict(por_chave), periodos, cursos, cursos_unidades, sem_grau)


def destino(relato, catalogo):
    """Destino único por linha pré-projetada. Identificação não é autorização."""
    if nota(relato.get("nota")) is None:
        return "nota_ausente_ou_invalida"
    k = chave(relato)
    if not k[0] or k[1] not in {"1", "2"}:
        return "periodo_ausente_ou_invalido"
    if str(relato.get("semestre_aba", "")).strip() not in ("", k[1]):
        return "conflito_de_semestre"
    if not all(k):
        return "identificacao_incompleta"
    if k[:3] not in catalogo.periodos:
        return "sem_catalogo_auditado"
    candidatas = catalogo.por_chave.get(k, {})
    if not candidatas:
        return "sem_correspondencia_literal"
    if len(candidatas) != 1:
        return "oferta_ambigua"
    if not next(iter(candidatas.values()))["reservas_conferem"]:
        return "quadro_documental_divergente"
    if norm(relato.get("grupo")) not in {"a", "b", "c"} or norm(relato.get("reserva")) not in {"ep","ppi"}:
        return "recorte_nao_validado"
    return "identificacao_exata_para_revisao"


def reconciliar(relatos, ofertas):
    catalogo = indice(ofertas)
    # Sem resultados por linha, códigos vinculados, valores ou grupos pequenos por oferta.
    return dict(Counter(destino(r, catalogo) for r in relatos))


TITULOS = {
    (2025, "Página1"): ("Grupo", "Categoria", "Universidade", "Curso", "Pontuação final", "Semestre"),
    (2026, "1º semestre"): ("Qual seu grupo?", "Qual sua L?", "Foi aprovado no primeiro ou segundo semestre?",
                            "Qual curso?", "Qual universidade?", "Qual campus?", "Turno", "Qual foi sua pontuação final?",
                            "Número de acertos no 1º ano", "Número de acertos no 2º ano",
                            "Número de acertos no 3º ano", "Nota da redação"),
}
TITULOS[(2026, "2º semestre")] = TITULOS[(2026, "1º semestre")]


def semestre(valor):
    return {"1": 1, "2": 2, "1º semestre": 1, "2º semestre": 2,
            "primeiro semestre": 1, "segundo semestre": 2}.get(norm(valor))


def auditar_projecao(projecoes, ofertas):
    """Quantidade por destino/edição; não devolve linha, oferta, assinatura ou nota."""
    catalogo = indice(ofertas)
    vistos = set()
    destinos, completos, divergencias = defaultdict(Counter), defaultdict(Counter), defaultdict(Counter)
    for aba in projecoes:
        if set(aba) != {"ingresso", "aba", "cabecalho", "linhas"}:
            raise ValueError("Metadados fora da projeção.")
        ano, titulo = aba["ingresso"], aba["aba"]
        colunas = TITULOS.get((ano, titulo))
        if not colunas or (ano, titulo) in vistos or tuple(aba["cabecalho"]) != colunas:
            raise ValueError("Aba repetida ou cabeçalhos fora do contrato.")
        vistos.add((ano, titulo))
        for row in aba["linhas"]:
            if not isinstance(row, list) or len(row) > len(colunas):
                raise ValueError("Linha fora da projeção permitida.")
            if not any(norm(x) for x in row):
                continue
            v = row + [None] * (len(colunas) - len(row))
            if ano == 2025:
                grupo, reserva, ies, curso, ponto, periodo = v
                campus = turno = None
                aba_sem = ""
            else:
                grupo, reserva, periodo, curso, ies, campus, turno, ponto = v[:8]
                aba_sem = titulo[0]
                if all(norm(x) for x in v):
                    # Assinatura apenas em memória: triagem literal, não identidade.
                    completos[ano][tuple(norm(x) for x in v)] += 1
            relato = dict(ingresso=ano, semestre=semestre(periodo), semestre_aba=aba_sem,
                          grupo=norm(grupo).removeprefix("grupo "), reserva=reserva,
                          instituicao=ies, curso=curso, campus=campus, turno=turno, nota=ponto)
            d = destino(relato, catalogo)
            destinos[ano][d] += 1
            if d == "sem_correspondencia_literal":
                k = chave(relato)
                if k[:4] not in catalogo.cursos:
                    motivo = "titulo_diverge_so_no_sufixo_de_grau" if k[:4] in catalogo.sem_grau else "titulo_diverge"
                elif k[:5] not in catalogo.cursos_unidades:
                    motivo = "unidade_diverge_apos_titulo_exato"
                else:
                    motivo = "turno_diverge_apos_titulo_e_unidade_exatos"
                divergencias[ano][motivo] += 1
    if vistos != set(TITULOS):
        raise ValueError("Faltam abas da auditoria.")
    return {str(ano): {"total": sum(bins.values()), "destinos": dict(bins), "primeira_divergencia_literal": dict(divergencias[ano]),
                       "linhas_para_triagem_literal": sum(completos[ano].values()) if ano == 2026 else None,
                       "repeticoes_literais_excedentes": sum(n-1 for n in completos[ano].values()) if ano == 2026 else None}
            for ano, bins in sorted(destinos.items())}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf_historico", type=Path)
    parser.add_argument("--projecao-restrita", type=Path, help="JSON com projeções mínimas fora do repositório")
    args = parser.parse_args()
    registros = catalogo_historico(args.pdf_historico)
    if args.projecao_restrita:
        if args.projecao_restrita.resolve().is_relative_to(Path(__file__).resolve().parents[1]):
            parser.error("A projeção deve ficar fora do repositório.")
        print(json.dumps(auditar_projecao(json.loads(args.projecao_restrita.read_text(encoding="utf-8")), registros)))
    else:
        print(json.dumps({"versao": "b03.1", "hash_fonte": PDF_SHA, "codigos": len(registros),
                      "por_instituicao": dict(Counter(r["instituicao"] for r in registros)),
                      "quadros_divergentes": sum(not r["reservas_conferem"] for r in registros)}))
