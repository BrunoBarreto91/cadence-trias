"""CADENCE — primitivas canônicas de produto (IO, caminho e hash).

AUD-04 (Frente 2a): a contenção de caminho e o hash LF-normalizado
existiam duplicados em ``cadence.py`` (ferramenta) e ``gate.py``
(gate), cada um com a sua cópia "mínima e independente"; a escrita
atômica de JSON vivia só na ferramenta. Este módulo é a fonte única
dessas primitivas genéricas — sem conhecimento de domínio (IDs,
layout e registro são do ``_schema.py``). Ferramenta e gate consomem
daqui e reexportam os nomes que já expunham.

Stdlib apenas (hashlib, json, os, tempfile, time, pathlib). Sem
pacote importável: o módulo é carregado pelo caminho do arquivo, ao
lado de quem o consome (ver o bootstrap em ``cadence.py`` e
``gate.py``) — nada aqui é instalado.

``resolve_contained`` recebe a classe de exceção do consumidor
(``error``): a ferramenta levanta ``RegistryCorrupted`` e o gate
levanta ``GateError``, com as mesmas mensagens de antes.
"""

import hashlib
import json
import os
import tempfile
import time
from pathlib import Path
from typing import Any


def repo_root() -> Path:
    """Raiz do repositório: dois níveis acima deste arquivo.

    Este módulo vive em ``pacote/cadence/`` na fonte e em
    ``instancia/ferramenta/`` no projeto cliente (EPC-007), na mesma
    profundidade de ``cadence.py`` e ``gate.py`` — ``parents[2]`` é a
    raiz do pacote num caso e a raiz do projeto instalado no outro.
    """
    return Path(__file__).resolve().parents[2]


def resolve_contained(
    base: Path, relative: str, *, what: str, error: type[Exception]
) -> Path:
    """Resolve ``relative`` contra ``base``, exigindo contenção em ``base``.

    ``relative`` vem do layout.json — dado externo ao código, não
    constante. Um valor como ``".."``, ``"."`` ou um caminho absoluto
    resolveria para fora da raiz e, numa operação destrutiva (o
    ``install`` da ferramenta remove a instância com
    ``shutil.rmtree``), apagaria o repositório ou o diretório pai;
    no gate, que só lê, faria validar um registro fora do repo. O
    caminho resolvido (``..`` e symlinks resolvidos) tem de estar
    estritamente dentro de ``base`` resolvida; fora disso, o layout
    é tratado como corrompido (``error``), sem nenhuma operação
    destrutiva ou de escrita ter acontecido.
    """
    if os.path.isabs(relative):
        raise error(
            f"layout.json: {what} é caminho absoluto: {relative!r}"
        )
    resolved_base = base.resolve()
    resolved = (resolved_base / relative).resolve()
    if resolved == resolved_base or not resolved.is_relative_to(
        resolved_base
    ):
        raise error(
            f"layout.json: {what} ({relative!r}) resolve para fora da raiz: {resolved}"
        )
    return resolved


def has_symlink_component(path: Path, base: Path) -> bool:
    """True se ``path`` ou algum ancestral entre ``base`` e ``path`` é symlink."""
    try:
        relative = path.relative_to(base)
    except ValueError:
        return True
    current = base
    for part in relative.parts:
        current = current / part
        if current.is_symlink():
            return True
    return False


def replace_with_retry(temp_name: str, path: Path) -> None:
    """``os.replace`` com retry curto só para ``PermissionError``.

    No Windows, o rename atômico pode ser negado momentaneamente
    (WinError 5, acesso negado; WinError 32, violação de
    compartilhamento — ambos chegam como ``PermissionError``) quando
    o destino está aberto por outro processo ou sendo escaneado
    (ex.: antivírus do runner de CI) sob concorrência. Poucas
    tentativas com backoff, teto de poucos segundos; persistindo a
    negação, o erro propaga. Outros erros nunca são retentados.
    """
    deadline = time.monotonic() + 3.0
    delay = 0.05
    while True:
        try:
            os.replace(temp_name, path)
            return
        except PermissionError:
            if time.monotonic() >= deadline:
                raise
            time.sleep(delay)
            delay = min(delay * 2, 0.5)


def write_json_atomic(
    path: Path, payload: dict[str, Any], *, sort_keys=False, prefix=".cadence.json."
) -> None:
    """Grava JSON de forma atômica (temp + fsync + replace com retry)."""
    directory = path.parent
    directory.mkdir(parents=True, exist_ok=True)
    text = json.dumps(
        payload, ensure_ascii=False, indent=2, sort_keys=sort_keys
    ) + "\n"
    fd, temp_name = tempfile.mkstemp(
        dir=str(directory), prefix=prefix, suffix=".tmp"
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        replace_with_retry(temp_name, path)
    except BaseException:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise


def normalize_line_endings(data: bytes) -> bytes:
    """Conteúdo com quebras de linha canônicas (LF).

    CRLF (Windows) e CR isolado (Mac clássico) viram LF: o hash do
    conteúdo não depende da quebra de linha do checkout ou do editor.
    """
    return data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")


def hash_file(path: Path) -> str:
    """SHA-256 hexadecimal do conteúdo do arquivo.

    O hash é calculado sobre o conteúdo com quebras de linha
    normalizadas para LF: o mesmo conteúdo textual tem o mesmo hash
    num checkout LF (Linux) e num checkout CRLF (Windows) — sem isso,
    o checkout do Windows mudava os bytes e o ``sync --check`` falhava
    mesmo sem nenhuma alteração de conteúdo. O lock existente continua
    válido: conteúdo LF normaliza para si mesmo. Com o
    ``.gitattributes`` fixando ``eol=lf``, hash igual é identidade
    byte a byte no repositório.
    """
    return hashlib.sha256(normalize_line_endings(path.read_bytes())).hexdigest()
