"""Preparação local de suplementos. Nunca usada pelo servidor para escrever."""
import argparse
from contextlib import contextmanager
from fcntl import flock, LOCK_EX
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile

from dados_planejamento import DIGEST, EMBARCADO, PASTA_P2, exigir, ler_json, manifesto_v1, validar_lote


@contextmanager
def exclusivo(raiz):
    raiz.mkdir(parents=True, exist_ok=True)
    with (raiz / ".selecao.lock").open("a+b") as arquivo:
        flock(arquivo.fileno(), LOCK_EX)
        yield


def seletor(raiz):
    arquivo = raiz / "ativo.json"
    return ler_json(arquivo.read_bytes()) if arquivo.exists() else {"atual": EMBARCADO, "anterior": None}


def apontar(raiz, atual, anterior):
    # Sob lock; um leitor sem lock vê o seletor antigo ou o novo, nunca o meio.
    with tempfile.NamedTemporaryFile(mode="w", dir=raiz, delete=False) as f:
        json.dump({"atual": atual, "anterior": anterior}, f)
        f.flush()
        os.fsync(f.fileno())
    os.replace(f.name, raiz / "ativo.json")


def preparar(origem, raiz):
    """Somente os arquivos permitidos; nenhum bruto, planilha ou log é copiado."""
    origem, raiz = Path(origem).resolve(), Path(raiz).resolve()
    exigir(not raiz.is_relative_to(PASTA_P2.parents[1]), "Repositório de versões não pode ficar em static.")
    exigir(not (raiz / "manifesto.json").exists(), "Use raiz própria para as versões.")
    with exclusivo(raiz):
        versoes = raiz / "versoes"
        versoes.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=versoes) as temp:
            preparado = Path(temp) / "preparado"
            pasta = preparado / "lote"
            pasta.mkdir(parents=True)
            # A lista de cópia vem do manifesto já copiado, não de uma segunda
            # leitura na origem. A validação final detecta mudanças concorrentes.
            (pasta / "manifesto.json").write_bytes((origem / "manifesto.json").read_bytes())
            _, hashes, _ = manifesto_v1(pasta)
            for nome in hashes:
                (pasta / nome).write_bytes((origem / nome).read_bytes())
            validar_lote(pasta)
            digest = sha256((pasta / "manifesto.json").read_bytes()).hexdigest()
            destino = versoes / digest
            if not destino.exists():
                os.rename(preparado, destino)
            verificar_versao(raiz, digest)
        selecao = seletor(raiz)
        if selecao["atual"] != digest:
            anterior = ultimo_valido(raiz, selecao["atual"], selecao["anterior"], exceto=digest)
            apontar(raiz, digest, anterior)
    return digest


def verificar_versao(raiz, digest):
    exigir(isinstance(digest, str) and DIGEST.fullmatch(digest), "Seletor de versão inválido.")
    pasta = raiz / "versoes" / digest / "lote"
    exigir(sha256((pasta / "manifesto.json").read_bytes()).hexdigest() == digest,
           "Versão não corresponde ao endereço imutável.")
    return validar_lote(pasta)


def ultimo_valido(raiz, *candidatos, exceto):
    """Não guardar no seletor uma versão que já falhou e foi substituída."""
    for digest in (*candidatos, EMBARCADO):
        if digest is None or digest == exceto:
            continue
        if digest == EMBARCADO:
            validar_lote(PASTA_P2)
            return digest
        try:
            verificar_versao(raiz, digest)
        except (OSError, ValueError, KeyError, TypeError):
            continue
        return digest
    return None


def reverter(raiz):
    raiz = Path(raiz).resolve()
    with exclusivo(raiz):
        selecao = seletor(raiz)
        anterior = selecao["anterior"]
        exigir(anterior is not None, "Sem versão anterior no repositório.")
        if anterior == EMBARCADO:
            validar_lote(PASTA_P2)
        else:
            verificar_versao(raiz, anterior)
        futuro = ultimo_valido(raiz, selecao["atual"], exceto=anterior)
        apontar(raiz, anterior, futuro)
        return anterior


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("raiz", type=Path, help="diretório de versões fora da pasta static")
    escolha = p.add_mutually_exclusive_group(required=True)
    escolha.add_argument("--preparar", type=Path, metavar="DIRETORIO")
    escolha.add_argument("--reverter", action="store_true")
    args = p.parse_args()
    print(reverter(args.raiz) if args.reverter else preparar(args.preparar, args.raiz))
