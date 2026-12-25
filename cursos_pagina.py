"""Página de cursos: candidatos por vaga, com busca, filtros e links antigos preservados."""
from flask import url_for

from guia import ESCOLAS, base

# Ordem dos links antigos da página inicial (?ordem=0…4).
ORDENS_ANTIGAS = ("procurados", "tranquilos", "concorridos", "vagas", "nome")


def endereco_antigo(args):
    """Endereço novo para os links de busca e ficha que já circulavam na página inicial."""
    codigo = args.get("curso", "")
    if codigo in base():
        return url_for("analises.ficha", codigo=codigo)
    ordem = args.get("ordem", type=int)
    novos = dict(q=args.get("q", "")[:90].strip(), turno=args.get("turno", ""),
                 uni=args.get("uni", "") if args.get("uni") in ESCOLAS else "",
                 ordem=ORDENS_ANTIGAS[ordem] if ordem in range(1, len(ORDENS_ANTIGAS)) else "",
                 p=args.get("p", type=int) if (args.get("p", type=int) or 1) > 1 else "")
    return url_for("analises.cursos", **{k: v for k, v in novos.items() if v})
