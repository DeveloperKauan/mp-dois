"""Destinos renderizados pelo site; sem requests, cadastro de pessoas ou promessa de atendimento."""
from urllib.parse import urlsplit

from edicao import AREA_ESTUDANTE
from recursos_editoriais import acao_disponivel


def _https(endereco, *, host=None):
    if not isinstance(endereco, str) or not endereco or any(c.isspace() or c == "\\" for c in endereco):
        return None
    try:
        u = urlsplit(endereco)
        # Também valida porta e impede confundir userinfo com o domínio.
        if u.scheme == "https" and u.hostname and not u.username and not u.password and u.port in (None, 443):
            if not host or u.hostname == host and u.path.strip("/"):
                return endereco
    except ValueError:
        pass
    return None


def canais_do_projeto(config):
    bloqueados = set(config.get("CANAIS_EDITORIAIS_INDISPONIVEIS", ()))
    whatsapp = _https(config.get("MONITORIA_WHATSAPP_URL"), host="chat.whatsapp.com")
    if not whatsapp:
        bloqueados.add("whatsapp")

    def destino(chave):
        r = acao_disponivel(chave, indisponiveis=bloqueados)
        if not r:
            return None
        return {"id": r.id, "rotulo": r.acao, "url": whatsapp if r.id == "whatsapp" else r.destino_publico}

    def rede(chave):
        r = destino(chave)
        return r if r and r["id"] == chave else None

    estudo = destino("duvida")
    contato = _https(config.get("MONITORIA_CONTATO_URL"))
    colaborar = ({"id": "contato", "rotulo": "Abrir canal de colaboração da equipe", "url": contato}
                 if contato else destino("voluntariado"))
    return dict(prepara=_https(config.get("PREPARA_URL")) or "/prepara",
                estudo=estudo, discord=rede("discord"), instagram=rede("instagram"),
                threads=rede("threads"), colaboracao=colaborar, area_estudante=AREA_ESTUDANTE)
