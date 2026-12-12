"""Descoberta de páginas públicas. Nenhum dado individual é indexado aqui."""
from functools import lru_cache
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

from flask import Response, request, url_for

from ofertas import catalogo

DOMINIO_PADRAO = "https://mp-dois.onrender.com"
PUBLICAS = (
    "guias", "biblioteca", "dados_publicos", "agenda", "prepara", "resultado",
    "index_page", "analises.jornada", "analises.edicao_atual", "analises.painel", "analises.cursos",
    "analises.materia_30", "analises.calculadora", "analises.planejar", "analises.nota_final", "sobre_page",
)
PARAMETROS_DE_USO = {"explorar", "curso", "uni", "turno", "p", "ids", "acertos", "pontos", "ano", "serie", "q", "oferta", "pagina", "materia",
                    "grupo", "semestre", "instituicao", "codigo", "codigo_chamada", "calcular",
                    "p1", "p2", "p3", "red", "ordem", "correcao", "vestibular", "leitura", "secao",
                    "regime", "area", "instituicao_minimo", "acertos_iii",
                    "ling_iii", "mat_iii", "hum_iii", "nat_iii", "faixa_simulada", "coorte", "limpar",
                    "instituicao_filtro", "campus_filtro", "turno_filtro", "grupo_filtro", "reserva_filtro",
                    "ingresso_filtro", "semestre_filtro", "grupo_vagas", "reserva_vagas", "item_lista"}

FILTROS_DE_ESTUDO = {"treino", "disciplina", "edicao", "mes", "de",
                     "r_disciplina", "r_serie", "r_edicao", "r_mes"}


def origem_publica(url):
    u = urlsplit(url)
    if (u.scheme != "https" or not u.hostname or u.username or u.password or u.port not in (None, 443)
            or u.path not in ("", "/") or u.query or u.fragment):
        raise ValueError("PROVAO_URL_PUBLICA deve ser uma origem HTTPS, sem credenciais, caminho ou parâmetros.")
    return f"https://{u.netloc.lower()}"


def configurar_seo(app, dominio, indexavel=True):
    origem = origem_publica(dominio)

    def url_publica(endpoint, **args):
        return origem + url_for(endpoint, **args)

    def noindex():
        ep = request.endpoint or ""
        return (not indexavel or
                bool(PARAMETROS_DE_USO.intersection(request.args)) or
                (ep in ("analises.jornada", "analises.estudar_material") and
                 (request.method == "POST" or bool(FILTROS_DE_ESTUDO.intersection(request.args)))) or
                (ep == "analises.cursos" and request.args.get("aba") == "chamadas") or
                (ep == "analises.calculadora" and request.args.get("modo") not in (None, "oficial")))

    app.add_template_global(url_publica)
    app.add_template_global(noindex)
    app.add_template_global(indexavel, "seo_indexavel")

    @app.after_request
    def marcar_navegacao_sensivel(resposta):
        if resposta.status_code >= 400 or noindex() or request.path.startswith(("/redacao/", "/api/", "/get_")) or request.path in ("/formulario", "/search_supabase"):
            resposta.headers["X-Robots-Tag"] = "noindex"
        return resposta

    @app.get("/robots.txt")
    def robots():
        # As páginas públicas ficam abertas ao OAI-SearchBot e aos buscadores.
        # Prévia usa noindex em vez de bloquear a leitura desse cabeçalho.
        linhas = ["User-agent: *", "Allow: /", "Disallow: /api/", "Disallow: /redacao/",
                  "Disallow: /get_", "Disallow: /search_supabase"]
        if indexavel:
            linhas += ["", f"Sitemap: {url_publica('sitemap')}"]
        return Response("\n".join(linhas) + "\n", content_type="text/plain; charset=utf-8")

    @lru_cache(maxsize=1)
    def xml_publico():
        ns = "http://www.sitemaps.org/schemas/sitemap/0.9"
        raiz = ET.Element("urlset", xmlns=ns)
        if indexavel:
            from jornada import MATERIAIS_ESTUDO

            urls = [url_publica(ep) for ep in PUBLICAS]
            urls.extend(url_publica("analises.estudar_material", material=m) for m in MATERIAIS_ESTUDO)
            urls.extend(url_publica("analises.ficha", codigo=codigo) for codigo in sorted(catalogo()))
            for url in urls:
                ET.SubElement(ET.SubElement(raiz, "url"), "loc").text = url
        return ET.tostring(raiz, encoding="utf-8", xml_declaration=True)

    @app.get("/sitemap.xml")
    def sitemap():
        resposta = Response(xml_publico(), content_type="application/xml; charset=utf-8")
        resposta.add_etag()
        resposta.cache_control.public = True
        resposta.cache_control.max_age = 3600
        return resposta.make_conditional(request)
