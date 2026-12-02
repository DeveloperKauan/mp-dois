"""Núcleo independente do HTTP para a coleta privada de relatos."""
import json
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from decimal import Decimal
from hashlib import sha256
from hmac import digest
from secrets import token_urlsafe
from typing import Literal, Protocol


CONSENTIMENTO = "pesquisa-meu-provao-v1"
SEMESTRES = {"1º semestre": 1, "2º semestre": 2}
CHAMADAS = frozenset(
    [f"{n}ª chamada" for n in range(1, 7)] + [f"{n}ª lista de espera" for n in range(1, 4)]
)
CHAVE = re.compile(r"[A-Za-z0-9_-]{43}")
NOTA = re.compile(r"([0-9]{1,3})(?:[.,]([0-9]{1,13}))?")
ValidadorOferta = Callable[[str, int | None, int | None], bool]
ValidadorReserva = Callable[[str, str], bool]


@dataclass(frozen=True)
class Resultado:
    estado: Literal["confirmado", "invalido", "conflito", "indisponivel", "incerto"]
    recibo: str | None = None
    campos: tuple[str, ...] = ()


class Conflito(Exception):
    """A operação existe com outro conteúdo; não ofereça nem substitua seu recibo."""


class Indisponivel(Exception):
    """Não houve tentativa de commit ou foi confirmado que não houve gravação."""


class Incerto(Exception):
    """O envio pode ter sido gravado, mas não há confirmação."""


class Armazenamento(Protocol):
    def registrar(self, operacao: bytes, assinatura: bytes, conteudo: bytes) -> str:
        """Leia por operação antes de gravar; grave conteúdo e recibo atomicamente."""
        ...


def nova_operacao() -> str:
    return token_urlsafe(32)


def _nota(valor: str) -> str | None:
    m = NOTA.fullmatch(valor)
    if not m:
        return None
    parte, fracao = m.groups()
    texto = str(int(parte)) + ("." + fracao if fracao is not None else "")
    return texto if Decimal(texto) <= 100 else None


def _normalizar(form: Mapping[str, str], oferta_valida: ValidadorOferta,
                reserva_valida: ValidadorReserva):
    """Só lê a lista permitida; não guardar nome, e-mail, texto livre ou carimbo do aluno."""
    def campo(nome):
        valor = form.get(nome, "")
        return valor.strip() if isinstance(valor, str) and len(valor) <= 160 else "\0"

    oferta, grupo, reserva = (campo(x) for x in ("oferta", "grupo", "cota"))
    ano, semestre, chamada = (campo(x) for x in ("ano", "semestre", "chamada"))
    nota = _nota(campo("nota"))
    erros = []
    ingresso = int(ano) if re.fullmatch(r"20[0-9]{2}", ano) else None
    if ano and ingresso is None:
        erros.append("ano")
    if semestre and semestre not in SEMESTRES:
        erros.append("semestre")
    if not oferta or not oferta_valida(oferta, ingresso, SEMESTRES.get(semestre)):
        erros.append("oferta")
    if grupo not in ("A", "B", "C"):
        erros.append("grupo")
    if not reserva or grupo not in ("A", "B", "C") or not reserva_valida(grupo, reserva):
        erros.append("cota")
    if chamada and chamada not in CHAMADAS:
        erros.append("chamada")
    if nota is None:
        erros.append("nota")
    if campo("confirmado") != CONSENTIMENTO:
        erros.append("confirmado")
    if erros:
        return None, tuple(erros)
    return {
        "versao": 1, "oferta_id": oferta, "ano_ingresso": ingresso, "semestre": SEMESTRES.get(semestre),
        "grupo": grupo, "reserva_id": reserva, "chamada": chamada or None,
        "nota_decimal": nota, "consentimento": CONSENTIMENTO,
    }, ()


def enviar(operacao: str, form: Mapping[str, str], *, armazenamento: Armazenamento,
           segredo: bytes, oferta_valida: ValidadorOferta, reserva_valida: ValidadorReserva) -> Resultado:
    """Somente o retorno confirmado do adaptador permite emitir recibo."""
    if not isinstance(operacao, str) or not CHAVE.fullmatch(operacao):
        return Resultado("invalido", campos=("operacao",))
    dados, campos = _normalizar(form, oferta_valida, reserva_valida)
    if campos:
        return Resultado("invalido", campos=campos)
    if len(segredo) < 32:
        return Resultado("indisponivel")
    chave = sha256(operacao.encode("ascii")).digest()
    conteudo = json.dumps(dados, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    # Impede verificar notas por tentativa usando apenas a assinatura armazenada.
    assinatura = digest(segredo, b"meu-provao/relatos/v1\0" + chave + conteudo, "sha256")
    try:
        recibo = armazenamento.registrar(chave, assinatura, conteudo)
    except Conflito:
        return Resultado("conflito")
    except Indisponivel:
        return Resultado("indisponivel")
    except (Incerto, TimeoutError):
        return Resultado("incerto")
    if not isinstance(recibo, str) or not CHAVE.fullmatch(recibo):
        return Resultado("incerto")
    return Resultado("confirmado", recibo=recibo)
