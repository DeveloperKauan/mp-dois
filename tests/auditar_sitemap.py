"""Audita todas as canônicas da aplicação local, sem escrever no banco."""
import sys
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree

# Executável da raiz com: python tests/auditar_sitemap.py
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import app  # noqa: E402


def main():
    ns = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
    with app.test_client() as cliente:
        with cliente.get("/sitemap.xml") as resposta:
            if resposta.status_code != 200:
                raise RuntimeError("Não foi possível obter o sitemap local.")
            urls = [e.text for e in ElementTree.fromstring(resposta.data).iter(ns + "loc")]
        if not urls or len(set(urls)) != len(urls):
            raise RuntimeError("Habilite a indexação apenas no laboratório; o sitemap precisa ser não vazio e sem duplicata.")
        falhas = []
        for url in urls:
            u = urlsplit(url)
            if u.scheme != "https" or not u.netloc or u.fragment:
                falhas.append((url, "url inválida"))
                continue
            with cliente.get(u.path + ("?" + u.query if u.query else "")) as r:
                if (r.status_code != 200 or "noindex" in r.headers.get("X-Robots-Tag", "")
                        or f'rel="canonical" href="{url}"' not in r.text):
                    falhas.append((u.path, r.status_code))
        print(f"{len(urls)} URLs, {len(falhas)} falhas.")
        for falha in falhas[:20]:
            print(*falha)
        return bool(falhas)


if __name__ == "__main__":
    raise SystemExit(main())
