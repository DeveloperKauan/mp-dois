"""Descoberta de páginas públicas. Nenhum dado individual é indexado aqui."""
from datetime import datetime, time
import os
import re
from email.utils import format_datetime
from functools import lru_cache
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

from flask import Response, request, url_for

from ofertas import catalogo
from tempo import BRASILIA

DOMINIO_PADRAO = "https://mp-dois.onrender.com"
PUBLICAS = (
    "index_page", "analises.calculadora", "analises.cursos", "agenda",
    "analises.painel", "analises.materia_30", "analises.jornada", "monitoria", "novidades", "prepara", "sobre_page",
    "guia_vestibulares", "acervo_vestibulares", "media_enem", "nota_corte", "guia_provao",
)
# Endereço com busca, filtro ou escolha de alguém não entra nos buscadores.
PARAMETROS_DE_USO = {"explorar", "curso", "uni", "turno", "area", "p", "ids", "acertos", "pontos", "nota", "ano", "serie",
                    "q", "oferta", "pagina", "ordem", "grupo", "grupo_vagas", "semestre", "instituicao", "codigo",
                    "ate", "turno_filtro", "p1", "p2", "p3", "red", "conclusao", "meta", "modo", "coorte", "correcao", "vestibular", "secao", "versao"}

FILTROS_DE_ESTUDO = {"treino", "disciplina", "edicao", "mes", "de",
                     "r_disciplina", "r_serie", "r_edicao", "r_mes"}


def consulta_individual():
    # A calculadora envia notas por POST, mas URLs montadas à mão também precisam de proteção.
    return any(chave in {"acertos", "pontos", "nota", "p1", "p2", "p3", "red", "meta", "ids", "oferta_preferida"}
               or chave.startswith(("s1_", "s2_", "s3_")) for chave in request.args)


def origem_publica(url):
    u = urlsplit(url)
    if (u.scheme != "https" or not u.hostname or u.username or u.password or u.port not in (None, 443)
            or u.path not in ("", "/") or u.query or u.fragment):
        raise ValueError("PROVAO_URL_PUBLICA deve ser uma origem HTTPS, sem credenciais, caminho ou parâmetros.")
    return f"https://{u.netloc.lower()}"


def configurar_seo(app, dominio, indexavel=True):
    origem = origem_publica(dominio)

    # O Search Console fornece o valor público do atributo content, sem a tag HTML.
    verificacao = os.environ.get("GOOGLE_SITE_VERIFICATION", "").strip()
    if not indexavel or not re.fullmatch(r"[A-Za-z0-9_-]{12,180}", verificacao):
        verificacao = ""
    app.add_template_global(verificacao, "verificacao_google")

    def url_publica(endpoint, **args):
        return origem + url_for(endpoint, **args)

    def noindex():
        ep = request.endpoint or ""
        return (not indexavel or request.method not in {"GET", "HEAD"} or
                ep in {"inicio_page", "salvos", "formulario_page", "analises.mapa_cursos", "analises.vaga"} or
                consulta_individual() or bool(PARAMETROS_DE_USO.intersection(request.args)) or
                (ep in ("analises.jornada", "analises.estudar_material") and
                 bool(FILTROS_DE_ESTUDO.intersection(request.args))))

    def dados_seo(titulo, descricao, canonica, canais):
        """Só descreve conteúdo editorial, nunca consultas ou resultados de alunos."""
        if not canonica or noindex():
            return []
        from analises import SED
        from edicao import RETIFICACAO_2026

        ep = request.endpoint
        home = url_publica("index_page")
        projeto = {"@type": "Organization", "@id": home + "#organizacao", "name": "Meu Provão",
                   "url": home, "logo": url_publica("static", filename="icone-nuno.png")}
        perfis = ["https://linktr.ee/contatomeuprovao", "https://www.linkedin.com/company/meu-prov%C3%A3o/"]
        if canais.get("instagram"):
            perfis.insert(0, canais["instagram"]["url"])
        projeto.update(sameAs=perfis, alternateName="MeuProvao")
        site = {"@type": "WebSite", "@id": home + "#site", "name": "Meu Provão",
                "alternateName": ["Meu Provao", "MeuProvao"], "url": home, "inLanguage": "pt-BR"}
        comum = {"@context": "https://schema.org", "inLanguage": "pt-BR", "description": str(descricao),
                 "url": str(canonica), "publisher": projeto}
        if ep == "index_page":
            return [{**comum, **site}]
        tipos = {"sobre_page": "AboutPage", "analises.cursos": "CollectionPage", "comparar_cursos": "CollectionPage",
                 "novidades": "CollectionPage", "acervo_vestibulares": "CollectionPage", "analises.materia_30": "Article"}
        pagina = {**comum, "@type": tipos.get(ep, "WebPage"), "@id": canonica + "#pagina",
                  "name": str(titulo), "isPartOf": site}
        if ep in {"guia_vestibulares", "nota_corte", "media_enem", "acervo_vestibulares"}:
            from vestibulares import REVISAO_GUIAS
            pagina.update(author=projeto, dateModified=REVISAO_GUIAS.isoformat())
        if ep == "guia_provao":
            from edicao import EDITAL_2026, PORTAL
            from vestibulares import REVISAO_PROVAO
            pagina.update(author=projeto, dateModified=REVISAO_PROVAO.isoformat(),
                          about={"@type": "Thing", "name": "Provão Paulista Seriado", "url": PORTAL},
                          citation=[EDITAL_2026, RETIFICACAO_2026])
        if ep in {"media_enem", "analises.calculadora", "prepara", "analises.painel"}:
            pagina["mainEntity"] = {"@type": "WebApplication", "name": str(titulo), "url": str(canonica),
                                    "applicationCategory": "EducationalApplication", "operatingSystem": "Web",
                                    "inLanguage": "pt-BR", "isAccessibleForFree": True}
        if ep in {"analises.ficha", "comparar_cursos"}:
            pagina["citation"] = ["https://alunoon.com.br/provao/", RETIFICACAO_2026]
        if ep == "sobre_page":
            pagina["mainEntity"] = {"@id": projeto["@id"]}
        if ep == "analises.materia_30":
            pagina.update(headline="Fiz 30 acertos. Isso é bom?", author=projeto, citation=SED,
                          mainEntityOfPage=str(canonica), about={"@id": canonica + "#distribuicao"})
            dados = {"@context": "https://schema.org", "@type": "Dataset", "@id": canonica + "#distribuicao",
                     "name": "Distribuição dos acertos na 3ª série do Provão Paulista 2025",
                     "description": "Quantidade de registros por total de acertos entre estudantes com os dois dias de prova e acertos completos nos microdados da Seduc-SP.",
                     "url": canonica + "#distribuicao", "creator": projeto, "isBasedOn": SED,
                     "temporalCoverage": "2025", "variableMeasured": ["Acertos", "Registros"],
                     "distribution": {"@type": "DataDownload", "encodingFormat": "text/csv",
                                      "contentUrl": url_publica("analises.csv_30")}}
            return [pagina, dados]
        return [pagina]

    app.add_template_global(dados_seo)
    app.add_template_global(url_publica)
    app.add_template_global(noindex)
    app.add_template_global(indexavel, "seo_indexavel")

    @app.after_request
    def marcar_navegacao_sensivel(resposta):
        if consulta_individual():
            resposta.headers["Cache-Control"] = "private, no-store"
            resposta.headers["Referrer-Policy"] = "no-referrer"
        if resposta.status_code >= 500:
            resposta.headers["Cache-Control"] = "private, no-store"
        if 400 <= resposta.status_code < 500 or noindex() or request.path.startswith(("/redacao/", "/api/", "/get_")) or request.path in ("/formulario", "/search_supabase"):
            resposta.headers["X-Robots-Tag"] = "noindex"
        return resposta

    # O Google pede o arquivo na raiz, com o mesmo nome e conteúdo fornecidos.
    arquivo_google = os.environ.get("GOOGLE_SITE_VERIFICATION_FILE", "").strip()
    if indexavel and re.fullmatch(r"google[0-9a-f]{16}\.html", arquivo_google):
        @app.get("/" + arquivo_google)
        def verificacao_arquivo_google():
            return Response("google-site-verification: " + arquivo_google, mimetype="text/html",
                            headers={"X-Robots-Tag": "noindex", "Cache-Control": "no-store"})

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
            from vestibulares import INSTITUICOES, CURSOS

            urls = [url_publica(ep) for ep in PUBLICAS] + [url_publica("analises.cursos", aba="chamadas")]
            urls.extend(url_publica("analises.estudar_material", material=m) for m in MATERIAIS_ESTUDO)
            urls.extend(url_publica("comparar_cursos", slug=s) for s in (*INSTITUICOES, *CURSOS))
            urls.extend(url_publica("analises.ficha", codigo=codigo) for codigo in sorted(catalogo()))
            for url in urls:
                ET.SubElement(ET.SubElement(raiz, "url"), "loc").text = url
        return ET.tostring(raiz, encoding="utf-8", xml_declaration=True)

    def publicar(conteudo, tipo, segundos=3600):
        resposta = Response(conteudo, content_type=tipo + "; charset=utf-8")
        resposta.add_etag()
        resposta.cache_control.public = True
        resposta.cache_control.max_age = segundos
        return resposta.make_conditional(request)

    @app.get("/sitemap.xml")
    def sitemap():
        return publicar(xml_publico(), "application/xml")

    @app.get("/novidades.xml")
    def rss():
        from novidades import visiveis

        raiz = ET.Element("rss", version="2.0")
        canal = ET.SubElement(raiz, "channel")
        ET.SubElement(canal, "title").text = "Meu Provão | Novidades dos vestibulares"
        ET.SubElement(canal, "link").text = url_publica("novidades")
        ET.SubElement(canal, "description").text = "Prazos, resultados e chamadas com fontes oficiais."
        ET.SubElement(canal, "language").text = "pt-BR"
        for n in visiveis()[:30] if indexavel else ():
            item = ET.SubElement(canal, "item")
            link = url_publica("novidades", _anchor=n.id)
            ET.SubElement(item, "title").text = n.titulo
            ET.SubElement(item, "link").text = link
            ET.SubElement(item, "guid", isPermaLink="true").text = link
            ET.SubElement(item, "description").text = n.resumo
            ET.SubElement(item, "category").text = n.vestibular
            ET.SubElement(item, "pubDate").text = format_datetime(datetime.combine(n.data, time(), BRASILIA))
        return publicar(ET.tostring(raiz, encoding="utf-8", xml_declaration=True), "application/rss+xml", 900)

    @app.get("/llms.txt")
    def indice_leitura():
        from vestibulares import INSTITUICOES, CURSOS

        linhas = ["# Meu Provão", "", "> Projeto independente de universitários voluntários. Cursinho gratuito, dados do Provão Paulista e orientação para vestibulandos."]
        if indexavel:
            linhas += ["", "## Vestibulares e estudo", ""]
            for nome, ep in [("Como entrar nas universidades públicas", "guia_vestibulares"),
                             ("Provas anteriores e gabaritos oficiais", "acervo_vestibulares"),
                             ("Média do Enem com pesos do Sisu 2027", "media_enem"),
                             ("Monitoria gratuita", "monitoria"), ("Novidades dos vestibulares", "novidades")]:
                linhas.append(f"- [{nome}]({url_publica(ep)})")
            linhas += ["", "## Provão Paulista 2026", "",
                       "As vagas de 1º semestre são para ingresso em 2027. A procura considera a primeira opção por vaga, sem separar grupos. Convocações de 2026 são históricas. Estimativas e relatos não são notas de corte.", ""]
            for nome, ep in [("Como funciona o Provão Paulista Seriado", "guia_provao"), ("Calendário e resultado", "agenda"), ("Candidatos por vaga", "analises.cursos"),
                             ("Nota de corte e mínimo de acertos", "nota_corte"), ("Estimativa de nota por matéria", "analises.calculadora"), ("Acertos por série", "analises.painel"),
                             ("Análise de 30 acertos em 2025", "analises.materia_30"), ("Quem somos e fontes", "sobre_page")]:
                linhas.append(f"- [{nome}]({url_publica(ep)})")
            linhas.append(f"- [Chamadas anteriores]({url_publica('analises.cursos', aba='chamadas')})")
            for slug, nome in (("edital", "Regras e grupos"), ("provas", "Cadernos e gabaritos"), ("redacao", "Redação")):
                linhas.append(f"- [{nome}]({url_publica('analises.estudar_material', material=slug)})")
            linhas += ["", "## Comparações por instituição e curso", ""]
            for slug, nome in [(s, v[1]) for s, v in INSTITUICOES.items()] + list(CURSOS.items()):
                linhas.append(f"- [{nome}]({url_publica('comparar_cursos', slug=slug)})")
        return publicar("\n".join(linhas) + "\n", "text/plain")
