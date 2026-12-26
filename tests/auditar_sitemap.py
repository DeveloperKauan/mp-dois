"""Percorre as páginas públicas em HTML, sem scripts ou buscas, com o cliente local do Flask."""
from collections import deque
from html.parser import HTMLParser
import json
import sys
from pathlib import Path
from urllib.parse import urldefrag, urljoin, urlsplit
from xml.etree import ElementTree

# Executável da raiz com python tests/auditar_sitemap.py
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import app  # noqa: E402


class Pagina(HTMLParser):
    def __init__(self, url):
        super().__init__()
        self.url = url
        self.canonicas = []
        self.links = set()
        self.titulos = []
        self.dados = []
        self.metas = {}
        self.campo = None
        self.modelo = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "template":
            self.modelo += 1
        if self.modelo:
            return
        if tag == "a" and a.get("href"):
            self.links.add(urldefrag(urljoin(self.url, a["href"])).url)
        if tag == "link" and a.get("rel") == "canonical":
            self.canonicas.append(a.get("href"))
        if tag == "meta":
            chave = a.get("name") or a.get("property")
            self.metas.setdefault(chave, []).append(a.get("content", ""))
        if tag == "title" or (tag == "script" and a.get("type") == "application/ld+json"):
            self.campo = self.titulos if tag == "title" else self.dados
            self.campo.append("")

    def handle_endtag(self, tag):
        if tag == "template":
            self.modelo -= 1
        if tag in {"title", "script"}:
            self.campo = None

    def handle_data(self, trecho):
        if self.campo is not None:
            self.campo[-1] += trecho

    def meta(self, nome):
        valores = self.metas.get(nome, [])
        return valores[0] if len(valores) == 1 else ""


def distancias(links, inicio):
    fila = deque([inicio])
    dist = {inicio: 0}
    while fila:
        url = fila.popleft()
        for v in links.get(url, ()):
            if v in links and v not in dist:
                dist[v] = dist[url] + 1
                fila.append(v)
    return dist


def main():
    ns = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
    with app.test_client() as cliente:
        with cliente.get("/sitemap.xml") as resposta:
            if resposta.status_code != 200:
                raise RuntimeError("Não foi possível obter o sitemap local.")
            urls = [e.text for e in ElementTree.fromstring(resposta.data).iter(ns + "loc")]
        if not urls or len(set(urls)) != len(urls):
            raise RuntimeError("O mapa precisa de URLs distintas. Use uma instância local com indexação habilitada.")
        inicio = urljoin(urls[0], "/")
        falhas, links, titulos, descricoes, imagens = [], {}, set(), set(), set()
        for url in urls:
            u = urlsplit(url)
            if u.scheme != "https" or not u.netloc or u.fragment or urljoin(url, "/") != inicio:
                falhas.append((url, "URL inválida"))
                continue
            with cliente.get(u.path + ("?" + u.query if u.query else "")) as r:
                pagina = Pagina(url)
                pagina.feed(r.text)
                pagina.close()
                links[url] = pagina.links
                if (r.status_code != 200 or "noindex" in r.headers.get("X-Robots-Tag", "")
                        or "noindex" in " ".join(pagina.metas.get("robots", []))
                        or pagina.canonicas != [url] or pagina.meta("og:url") != url):
                    falhas.append((url, "status, indexação ou URL canônica"))
                titulo = pagina.titulos[0].strip() if len(pagina.titulos) == 1 else ""
                descricao = pagina.meta("description").strip()
                if not titulo or titulo in titulos:
                    falhas.append((url, "título ausente ou repetido"))
                if not descricao or descricao in descricoes or len(descricao) > 170:
                    falhas.append((url, "descrição ausente, repetida ou longa"))
                titulos.add(titulo)
                descricoes.add(descricao)
                imagem = pagina.meta("og:image")
                if not imagem.startswith(inicio + "static/") or not pagina.meta("og:image:alt"):
                    falhas.append((url, "imagem de compartilhamento"))
                else:
                    imagens.add(imagem)
                try:
                    if not pagina.dados or not all(json.loads(d).get("@type") for d in pagina.dados):
                        falhas.append((url, "tipo de dados estruturados ausente"))
                except (ValueError, AttributeError):
                    falhas.append((url, "JSON-LD inválido"))
        for imagem in imagens:
            with cliente.get(urlsplit(imagem).path) as r:
                if r.status_code != 200 or r.mimetype != "image/png" or len(r.data) > 300_000:
                    falhas.append((imagem, "imagem indisponível ou acima de 300 kB"))
        dist = distancias(links, inicio)
        for url in urls:
            if url not in dist or dist[url] > 2:
                falhas.append((url, "sem caminho de até dois links HTML a partir da capa"))
        fichas = sum("/ofertas/" in url and passos <= 2 for url, passos in dist.items())
        print(f"{len(urls)} URLs, {len(titulos)} títulos, {len(descricoes)} descrições. "
              f"{len(dist)} alcançáveis pelo HTML, {fichas} fichas em até dois passos. {len(falhas)} falhas.")
        for falha in falhas[:20]:
            print(*falha)
        return bool(falhas)


if __name__ == "__main__":
    raise SystemExit(main())
