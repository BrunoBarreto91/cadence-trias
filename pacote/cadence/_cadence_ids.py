"""CADENCE — alocação de IDs e trava do registro (AUD-04, Frente 2c).

Responsabilidade única: o próximo ID livre de cada tipo (sequência
global para EPC/ADR, reset por Épico para SPEC/FTR/DEC, história
congelada da EPC-001, reconciliação da numeração de ADR prévia fora
do registro), a normalização de ``--epic`` e a trava
exclusiva de arquivo que serializa o ciclo ler-alocar-escrever do
``id alloc``. A CLI (mensagens e exit codes) fica no orquestrador
``cadence.py``; aqui só regra e trava, com ``RegistryCorrupted``
como canal de erro — comportamento idêntico ao monolito.

Stdlib apenas. Sem pacote importável: os módulos irmãos são
carregados pelo caminho do arquivo (ver ``_load_sibling``).
"""

import contextlib
import errno
import importlib.util
import os
import re
import sys
import time
from datetime import date
from pathlib import Path
from typing import Any

try:
    import fcntl
except ImportError:  # Windows não tem fcntl
    fcntl = None
try:
    import msvcrt
except ImportError:  # POSIX não tem msvcrt
    msvcrt = None


def _load_sibling(name: str):
    """Carrega um módulo irmão deste arquivo pelo caminho.

    ``pacote/cadence/`` não é pacote importável (sem ``__init__.py``,
    nada é instalado): os módulos canônicos vivem ao lado deste
    arquivo e são carregados pelo caminho, sem tocar em
    ``sys.path`` — funciona rodando como script
    (``python pacote/cadence/cadence.py``), importado por caminho em
    teste, e numa cópia da árvore.

    O registro em ``sys.modules`` é sob nome único
    (``_cadence_<nome>``), nunca sob o nome genérico do arquivo
    (``_schema``): um consumidor embutido que já tenha um módulo
    ``_schema`` próprio não é sobrescrito nem passa a enxergar o
    nosso. O registro é necessário para identidade: todos os
    consumidores da mesma cópia têm de compartilhar a mesma
    instância (em particular a classe ``GateError`` e o
    ``repo_root`` de ``_primitivas``, que deriva a raiz do próprio
    ``__file__``). Por isso a reutilização só vale se o módulo
    registrado veio deste mesmo caminho; uma cópia da árvore em
    outro diretório carrega a sua própria instância e substitui o
    registro, como antes. Os dois lados da comparação são
    resolvidos (``path.resolve()`` também no caminho do irmão):
    se o arquivo irmão for um symlink interno para o arquivo
    real, a identidade continua única — sem resolver o caminho
    do irmão, o ``__file__`` resolvido do módulo registrado
    nunca casaria com o caminho do link e cada consumidor
    carregaria uma instância própria (classes ``GateError`` /
    ``RegistryCorrupted`` múltiplas). Se a execução do módulo falhar, o
    registro é removido — nenhum módulo pela metade fica em
    ``sys.modules``.

    Esta função é copiada verbatim nos consumidores que precisam
    dela (``gate.py``, ``cadence.py`` e os submódulos do gate e
    da ferramenta):
    sem pacote importável, não há de onde importá-la antes de
    carregar o primeiro irmão. É a única duplicação deliberada do
    bootstrap, declarada em cada cópia.
    """
    registered = "_cadence_" + name.lstrip("_")
    path = (Path(__file__).resolve().parent / f"{name}.py").resolve()
    cached = sys.modules.get(registered)
    cached_file = getattr(cached, "__file__", None)
    if cached_file and Path(cached_file).resolve() == path:
        return cached
    spec = importlib.util.spec_from_file_location(registered, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[registered] = module
    try:
        spec.loader.exec_module(module)
    except BaseException:
        if sys.modules.get(registered) is module:
            del sys.modules[registered]
        raise
    return module


_base = _load_sibling("_cadence_base")

RegistryCorrupted = _base.RegistryCorrupted
ID_PATTERN = _base.ID_PATTERN
EPIC_PATTERN = _base.EPIC_PATTERN
LEGACY_BARE_IDS = _base.LEGACY_BARE_IDS
LEGACY_EPIC_NUM = _base.LEGACY_EPIC_NUM
parse_id = _base.parse_id


def _epic_numbers(registry: dict[str, Any], id_type: str, epic_num: str) -> list[int]:
    """Números do tipo já usados dentro do Épico ``epic_num``.

    Conta os IDs com sufixo ``-EPC{epic_num}`` e, só para o Épico
    congelado (001), os IDs nus de LEGACY_BARE_IDS — a sequência da
    EPC-001 continua de onde o formato global parou, sem reutilizar
    os números congelados.
    """
    numbers = []
    for identifier in registry["ids"]:
        parsed = parse_id(identifier)
        if parsed is None or parsed[0] != id_type:
            continue
        _id_type, number, suffix_epic = parsed
        if suffix_epic == epic_num:
            numbers.append(int(number))
        elif epic_num == LEGACY_EPIC_NUM and suffix_epic is None and (
            identifier in LEGACY_BARE_IDS
            or (isinstance(registry["ids"][identifier], dict)
            and registry["ids"][identifier].get("historical") is True)
        ):
            # ID nu histórico (congelado ou adotado na instalação)
            # ocupa o número na sequência do Épico 001: alocar o
            # mesmo número com sufixo sobreporia a citação antiga
            # (decisão registrada).
            numbers.append(int(number))
    return numbers


def _global_highest(registry: dict[str, Any], id_type: str) -> int:
    """Maior número já usado na sequência global do tipo (EPC/ADR)."""
    highest = 0
    for identifier in registry["ids"]:
        match = ID_PATTERN.match(identifier)
        if (
            match
            and match.group(1) == id_type
            and match.group(3) is None
        ):
            highest = max(highest, int(match.group(2)))
    return highest


def _spec_id(registry: dict[str, Any], epic_num: str) -> str:
    """ID da única Spec do Épico; falha se ela já existe (qualquer formato).

    O congelamento legado só bloqueia onde ele existe: num projeto
    consumidor recém-instalado, o registro não contém ``SPEC-001`` e
    a Spec do seu EPC-001 aloca normalmente (EPC-003, FTR-001 — o
    piloto no primeiro consumidor pegou a consulta à constante em
    vez do registro, que tornava a Spec do EPC-001 inalocável fora
    deste repositório). Se o consumidor chegou com ``SPEC-001``
    pré-existente adotada como histórico, ela está no registro e
    bloqueia: a Spec nova não sobrepõe a antiga (decisão registrada).
    """
    legacy_spec = f"SPEC-{int(epic_num):03d}"
    if legacy_spec in registry["ids"]:
        raise RegistryCorrupted(
            f"a Spec do Épico EPC-{epic_num} já existe no "
            "formato legado congelado "
            f"(SPEC-{int(epic_num):03d})"
        )
    if _epic_numbers(registry, "SPEC", epic_num):
        raise RegistryCorrupted(
            f"o Épico EPC-{epic_num} já tem uma Spec; cada "
            "Épico tem exatamente uma Spec"
        )
    return f"EPC-{int(epic_num):03d}-SPEC-001"


# Caminhos conhecidos de ADR prévia fora do registro (QA-06c,
# EPC-003): projeto consumidor pode chegar com ADRs numeradas à mão
# (ex.: docs/adr/ADR-001..007) sem nenhum ADR em registros.ids —
# alocar ADR-001 colidiria com a história dele. São convenções
# externas ao CADENCE, não caminhos do layout: o caminho canônico
# (registros.adrs) vem do layout e entra na varredura ao lado
# destes. A varredura é somente leitura, só no topo de cada
# diretório, e nunca registra os IDs legados — só impede a colisão.
LEGACY_ADR_DIRS = ("docs/adr", "docs/adrs")
# ADR adotada como histórico na instalação (decisão registrada): o
# arquivo vive sob registros.historico preservando a origem e o ID
# está registrado como histórico. Entra na varredura para detectar
# duplicidade histórico x canônico/legado, sem exigir reconciliação
# pelo fato de estar registrada — registrar é o desenho da adoção.
HISTORICAL_ADR_DIRS = (
    "registros/historico/docs/adr",
    "registros/historico/docs/adrs",
    "registros/historico/registros/adrs",
)
# Convenção ADR-NNN: três dígitos ou mais, a partir de 001.
# ADR-9 não casa o padrão e ADR-000 é recusado como inválido.
ADR_FILE_PATTERN = re.compile(r"^ADR-(\d{3,})(?:[-_.].*)?\.md$")
# Nome que reivindica número de ADR fora da convenção (item 5c do
# backlog, FTR-003-EPC005), o mesmo do grupo ids do gate:
# ``ADR-<dígito>`` em qualquer caixa fora de ADR_FILE_PATTERN
# (extensão diferente de ``.md``, número curto, sufixo colado).
# Recusado nomeado: alocar por cima do número reivindicado em
# arquivo invisível à varredura seria colisão silenciosa.
# ``ADR-template.md`` e ``README.md`` não reivindicam número.
ADR_CLAIM_PATTERN = re.compile(r"^adr-\d", re.IGNORECASE)


def _symlink_component(root: Path, relative_dir: str) -> str | None:
    """Primeiro componente symlink de ``relative_dir`` sob ``root``.

    Espelho do helper do grupo ids do gate (item 5a,
    FTR-003-EPC005): só os componentes abaixo da raiz contam.
    """
    current = root
    parts = []
    for part in Path(relative_dir).parts:
        if part in ("", "."):
            continue
        parts.append(part)
        current = current / part
        if current.is_symlink():
            return "/".join(parts)
    return None


def legacy_adr_floor(
    root: Path, canonical_dir: str, registered: set[str]
) -> tuple[int, str | None]:
    """Maior número de ADR já usado em arquivo, fora ou dentro do registro.

    Varre ``canonical_dir`` (``registros.adrs`` do layout) e os
    caminhos legados conhecidos (``LEGACY_ADR_DIRS``), somente
    leitura. Devolve ``(piso, evidência)``: o piso é o maior número
    encontrado em arquivo ``ADR-NNN*.md``; a evidência é o caminho
    relativo desse arquivo quando ele supera o maior ADR do
    registro (é a reconciliação que a proveniência registra), e
    ``None`` quando o registro já está à frente.

    Fail-closed em ambiguidade, sem alocar nada: mesmo número em
    dois arquivos distintos, número legado que já consta do
    registro sem arquivo canônico (o registro aponta para o
    arquivo canônico, não para o legado — item 5b do backlog,
    FTR-003-EPC005, com o gate nomeando o mesmo fato), symlink
    em qualquer componente do caminho varrido, inclusive pai
    (``docs/`` symlinkado para fora, item 5a), caminho fora da
    contenção da raiz, arquivo ``ADR-*`` symlinkado ou não
    regular, nome que reivindica número fora da convenção
    ``ADR-NNN*.md`` (item 5c) e caminho conhecido ocupado por
    arquivo. Arquivo que não reivindica número (ex.:
    ``README.md`` do diretório) é ignorado.
    """
    registered_numbers = set()
    for identifier in registered:
        parsed = parse_id(identifier)
        if parsed is not None and parsed[0] == "ADR":
            registered_numbers.add(int(parsed[1]))
    found: dict[int, list[tuple[str, bool, bool]]] = {}
    for relative_dir, canonical, historical in [
        (canonical_dir, True, False),
        *((d, False, False) for d in LEGACY_ADR_DIRS),
        *((d, False, True) for d in HISTORICAL_ADR_DIRS),
    ]:
        base = root / relative_dir
        symlink = _symlink_component(root, relative_dir)
        if symlink is not None:
            raise RegistryCorrupted(
                f"alocação de ADR recusada: {relative_dir} tem "
                f"symlink em {symlink} (não lido pela varredura "
                "de ADR legada; symlink em componente pai não "
                "escapa da contenção)"
            )
        if not base.resolve().is_relative_to(root.resolve()):
            raise RegistryCorrupted(
                f"alocação de ADR recusada: {relative_dir} está "
                "fora da contenção da raiz; reconcilie a "
                "numeração prévia antes de alocar"
            )
        if not base.exists():
            continue
        if not base.is_dir():
            raise RegistryCorrupted(
                f"alocação de ADR recusada: {relative_dir} existe e "
                "não é um diretório; reconcilie a numeração prévia "
                "antes de alocar"
            )
        for path in sorted(base.iterdir()):
            match = ADR_FILE_PATTERN.match(path.name)
            if match is None:
                if ADR_CLAIM_PATTERN.match(path.name):
                    raise RegistryCorrupted(
                        "alocação de ADR recusada: "
                        f"{relative_dir}/{path.name} tem nome fora "
                        "da convenção ADR-NNN*.md e reivindica "
                        "número de ADR invisível à varredura; "
                        "renomeie para a convenção ou remova a "
                        "reivindicação antes de alocar"
                    )
                continue
            relative = f"{relative_dir}/{path.name}"
            if path.is_symlink() or not path.is_file():
                raise RegistryCorrupted(
                    f"alocação de ADR recusada: {relative} não é um "
                    "arquivo regular (não lido pela varredura de "
                    "ADR legada)"
                )
            found.setdefault(int(match.group(1)), []).append(
                (relative, canonical, historical)
            )
    for number, claims in sorted(found.items()):
        if number == 0:
            paths = ", ".join(path for path, _, _ in claims)
            raise RegistryCorrupted(
                "alocação de ADR recusada: ADR-000 não é número "
                f"válido (a numeração começa em 001): {paths}; "
                "reconcilie a numeração prévia antes de alocar"
            )
        if len(claims) > 1:
            paths = ", ".join(path for path, _, _ in claims)
            raise RegistryCorrupted(
                f"alocação de ADR recusada: ADR-{number:03d} é "
                f"reivindicado por mais de um arquivo ({paths}); "
                "reconcilie a numeração prévia antes de alocar"
            )
        relative, canonical, historical = claims[0]
        if (
            not canonical
            and not historical
            and number in registered_numbers
        ):
            raise RegistryCorrupted(
                f"alocação de ADR recusada: ADR-{number:03d} já "
                f"consta do registro e também existe fora dele em "
                f"{relative}; reconcilie a numeração prévia antes "
                "de alocar"
            )
    if not found:
        return 0, None
    floor = max(found)
    if floor > max(registered_numbers, default=0):
        return floor, found[floor][0][0]
    return floor, None


def _next_id(
    registry: dict[str, Any],
    id_type: str,
    epic_num: str | None,
    floor: int = 0,
) -> str:
    """Próximo ID livre do tipo, sem registrar (função pura da regra).

    ``floor`` é o piso de numeração prévia fora do registro (só
    ADR, ver ``legacy_adr_floor``): o próximo número fica acima
    dele e acima do maior registrado, o que for maior.
    """
    if id_type in ("EPC", "ADR"):
        highest = _global_highest(registry, id_type)
        if id_type == "ADR":
            highest = max(highest, floor)
        return f"{id_type}-{highest + 1:03d}"
    if epic_num is None:
        raise RegistryCorrupted(
            f"alocação de {id_type} exige o Épico (--epic EPC-NNN)"
        )
    if id_type == "SPEC":
        return _spec_id(registry, epic_num)
    numbers = _epic_numbers(registry, id_type, epic_num)
    highest = max(numbers) if numbers else 0
    return f"{id_type}-{highest + 1:03d}-EPC{int(epic_num):03d}"


def _register(
    registry: dict[str, Any],
    new_id: str,
    id_type: str,
    provenance: str | None = None,
) -> str:
    """Registra o ID alocado no registro em memória; duplicado falha."""
    if new_id in registry["ids"]:
        raise RegistryCorrupted(
            f"ID {new_id} já existe no registro"
        )
    registry["ids"][new_id] = {
        "type": id_type,
        "date": date.today().isoformat(),
        "provenance": provenance or "alocado por cadence id alloc",
    }
    return new_id


def allocate(
    registry: dict[str, Any],
    id_type: str,
    epic_num: str | None = None,
    *,
    floor: int = 0,
    provenance: str | None = None,
) -> str:
    """Próximo ID livre do tipo, sem reutilização.

    EPC e ADR são globais: o próximo número da sequência do tipo,
    sem sufixo, e ``epic_num`` é ignorado. FTR e DEC alocam dentro
    do Épico informado (``epic_num`` obrigatório, três dígitos ou
    mais): a sequência recomeça em 001 por Épico. SPEC é uma por
    Épico — a Spec é EPC-NNN-SPEC-001 (o Épico primeiro, número
    sequencial dentro dele; veredito C1, decisão registrada); se a Spec
    do Épico já existe, em qualquer formato, a alocação falha em vez
    de criar uma segunda Spec. Para ADR, ``floor`` (numeração
    prévia fora do registro, ``legacy_adr_floor``) eleva o próximo
    número acima dela, sem registrar os IDs legados.
    """
    return _register(
        registry,
        _next_id(registry, id_type, epic_num, floor),
        id_type,
        provenance,
    )


def normalize_epic(epic: str) -> str:
    """Normaliza ``--epic`` (``EPC-002`` ou ``EPC002``) para ``EPC-002``.

    Devolve ``(epic_id, epic_num)``; formato inválido é erro de uso.
    """
    match = EPIC_PATTERN.match(epic)
    if match is None:
        raise ValueError(
            f"Épico inválido: {epic!r} (esperado EPC-NNN)"
        )
    epic_num = f"{int(match.group(1)):03d}"
    return f"EPC-{epic_num}", epic_num


def _lock_windows(fd: int, lock_path: Path) -> None:
    """Trava via ``msvcrt.locking`` com espera sob contenção (Windows).

    LK_LOCK desiste após ~10 s sob contenção; o flock do POSIX
    espera indefinidamente. Loop LK_NBLCK com espera curta e prazo
    generoso iguala a semântica: contenção legítima (allocs
    simultâneos) espera, sem traceback cru.
    """
    deadline = time.monotonic() + 60.0
    delay = 0.05
    while True:
        try:
            os.lseek(fd, 0, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
            return
        except OSError as exc:
            if exc.errno not in (errno.EACCES, errno.EDEADLK):
                raise RegistryCorrupted(
                    "falha ao travar o registro "
                    f"({lock_path}): {exc}"
                ) from exc
            if time.monotonic() >= deadline:
                raise RegistryCorrupted(
                    "trava do registro ocupada por mais de "
                    f"60 s ({lock_path}): {exc}"
                ) from exc
            time.sleep(delay)
            delay = min(delay * 2, 0.5)


def _acquire_lock(fd: int, lock_path: Path) -> None:
    """Adquire a trava exclusiva no mecanismo da plataforma."""
    if fcntl is not None:
        fcntl.flock(fd, fcntl.LOCK_EX)
    elif msvcrt is not None:
        _lock_windows(fd, lock_path)
    else:
        raise RegistryCorrupted(
            "nenhum mecanismo de trava de arquivo disponível "
            "(sem fcntl nem msvcrt)"
        )


def _release_lock(fd: int) -> None:
    """Libera a trava; falha ao destravar no Windows é ignorada."""
    if fcntl is not None:
        fcntl.flock(fd, fcntl.LOCK_UN)
    elif msvcrt is not None:
        try:
            os.lseek(fd, 0, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
        except OSError:
            pass


@contextlib.contextmanager
def registry_lock(lock_path: Path):
    """Trava exclusiva de arquivo ao lado do registro de IDs.

    Serializa o ciclo ler-alocar-escrever do ``id alloc`` entre
    processos (e entre threads): sem ela, dois processos simultâneos
    carregavam o mesmo registro, alocavam o mesmo ID e o segundo
    sobrescrevia o primeiro — alocações perdidas e IDs duplicados.
    Stdlib apenas: ``fcntl.flock`` em POSIX, ``msvcrt.locking`` no
    Windows. O arquivo de trava (``.ids.json.lock`` ao lado do
    registro) persiste — é o ponto de encontro dos processos — e é
    liberado mesmo em exceção.

    Caminho Windows revisado só por leitura de código: não há como
    executá-lo neste ambiente Linux (ver relatório da auditoria).
    """
    try:
        fd = os.open(lock_path, os.O_CREAT | os.O_RDWR, 0o644)
    except OSError as exc:
        raise RegistryCorrupted(
            f"não foi possível abrir a trava do registro {lock_path}: {exc}"
        ) from exc
    locked = False
    try:
        _acquire_lock(fd, lock_path)
        locked = True
        yield
    finally:
        try:
            if locked:
                _release_lock(fd)
        finally:
            os.close(fd)
