"""Endereços de arquivos estáticos com a versão do conteúdo.

O navegador pode guardar o arquivo por um ano: quando ele muda, o endereço muda junto.
"""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path

from flask import request, url_for

UM_ANO = 31_536_000


def configurar(app):
    raiz = Path(app.static_folder)

    @lru_cache(maxsize=256)
    def _resumo(nome, modificado):
        return sha256((raiz / nome).read_bytes()).hexdigest()[:10]

    def versao(nome):
        return _resumo(nome, (raiz / nome).stat().st_mtime_ns)

    @app.template_global()
    def estatico(nome):
        return url_for("static", filename=nome, v=versao(nome))

    @app.after_request
    def guardar_versoes(resposta):
        pedida = request.args.get("v")
        if request.endpoint == "static" and pedida and resposta.status_code in (200, 304):
            try:
                atual = versao(request.view_args["filename"]) == pedida
            except OSError:
                atual = False
            if atual:
                resposta.cache_control.no_cache = None
                resposta.cache_control.public = True
                resposta.cache_control.max_age = UM_ANO
                resposta.cache_control.immutable = True
        return resposta
