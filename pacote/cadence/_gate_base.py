"""CADENCE — base comum dos grupos do gate (AUD-04, Frente 2b).

O ``gate.py`` virou orquestrador fino (CLI, grupos ``--only``,
ordem dos achados); cada grupo vive num submódulo coeso
(``_gate_docs``, ``_gate_ids``, ``_gate_topologia``, ``_gate_sync``,
``_gate_espelhos``) e todos consomem daqui o que é comum: a exceção
do gate, os wrappers sobre a fonte única (``_schema`` /
``_primitivas``) e a coleta de ``.md`` sem seguir symlinks.

Stdlib apenas. Sem pacote importável: os módulos irmãos são
carregados pelo caminho do arquivo (ver ``_load_sibling``) — nada
aqui é instalado.
"""

import importlib.util
import os
import sys
from pathlib import Path
from typing import Any


def _load_sibling(name: str):
    """Carrega um módulo irmão deste arquivo pelo caminho.

    ``pacote/cadence/`` não é pacote importável (sem ``__init__.py``,
    nada é instalado): os módulos canônicos vivem ao lado deste
    arquivo e são carregados pelo caminho, sem tocar em
    ``sys.path`` — funciona rodando como script
    (``python pacote/cadence/gate.py``), importado por caminho em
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
    registro, como antes. Se a execução do módulo falhar, o
    registro é removido — nenhum módulo pela metade fica em
    ``sys.modules``.

    Esta função é copiada verbatim nos consumidores que precisam
    dela (``gate.py``, ``cadence.py`` e os submódulos do gate):
    sem pacote importável, não há de onde importá-la antes de
    carregar o primeiro irmão. É a única duplicação deliberada do
    bootstrap, declarada em cada cópia.
    """
    registered = "_cadence_" + name.lstrip("_")
    # Os dois lados resolvidos: irmão symlinkado p/ o arquivo
    # real mantém identidade única (sem classes duplicadas).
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


schema = _load_sibling("_schema")
primitivas = _load_sibling("_primitivas")

# Nomes da fonte única usados pelos grupos do gate, reexportados
# aqui para os submódulos consumirem de um lugar só (``_base.X``).
parse_id = schema.parse_id
find_ids = schema.find_ids
is_registered = schema.is_registered
expected_spec_id = schema.expected_spec_id
LEGACY_BARE_IDS = schema.LEGACY_BARE_IDS
LEGACY_EPIC_NUM = schema.LEGACY_EPIC_NUM
hash_file = primitivas.hash_file
PERFIS_IMPOSTOS = schema.PERFIS_IMPOSTOS
PERFIL_POR_NOME = schema.PERFIL_POR_NOME
perfil_caminho_legado_traduzido = (
    schema.perfil_caminho_legado_traduzido
)
parse_perfil = schema.parse_perfil
perfil_marcadores = schema.perfil_marcadores
perfil_nucleo_hash = schema.perfil_nucleo_hash
avaliar_perfil = schema.avaliar_perfil
repo_root = primitivas.repo_root
has_symlink_component = primitivas.has_symlink_component


class GateError(Exception):
    """O gate não pode ser executado (registro ou layout ilegível)."""


def load_layout(root: Path) -> dict[str, Any]:
    """Layout da raiz (fonte única: ``_schema.load_layout``)."""
    return schema.load_layout(root, GateError)


def layout_values(layout: dict[str, Any]) -> set[str]:
    """Todos os valores string do layout, achatados (recursivo)."""
    values = set()

    def collect(node):
        if isinstance(node, str):
            values.add(node)
        elif isinstance(node, dict):
            for value in node.values():
                collect(value)
        elif isinstance(node, list):
            for value in node:
                collect(value)

    collect(layout)
    return values


def resolve_contained(root: Path, relative: str, *, what: str) -> Path:
    """Contenção na raiz (fonte única: ``_primitivas.resolve_contained``).

    Mesmo controle da ferramenta, agora da mesma fonte: um caminho
    do layout como ``".."`` ou absoluto faria o gate validar um
    registro fora do repo.
    """
    return primitivas.resolve_contained(
        root, relative, what=what, error=GateError
    )


def ids_path(root: Path, layout: dict[str, Any]) -> Path:
    """Caminho do registro de IDs, lido do layout pelo nome lógico."""
    relative = schema.ids_relative(layout, GateError)
    return resolve_contained(root, relative, what="registros.ids")


def load_registry(path: Path) -> dict[str, Any]:
    """Lê o registro de IDs; detecta chave duplicada e valida o formato.

    Fonte única: ``_schema.load_registry`` — a mesma validação da
    ferramenta, incluindo ``date``/``provenance`` não vazios em
    cada entrada. A assimetria histórica (gate leniente, alocação
    exigente) foi encerrada na FTR-003-EPC005, item 4e, por
    decisão registrada (decisão registrada).
    """
    return schema.load_registry(path, GateError)


def collect_md_files(base: Path):
    """Arquivos .md sob ``base``, sem seguir symlinks.

    Devolve ``(arquivos, symlinks_ignorados)``, ambos ordenados. Um
    symlink (arquivo ou diretório) nunca é seguido nem lido: o gate
    só lê, então o risco é menor que no ``install`` (sem cópia nem
    hash) — mas um .md symlinkado para fora do repo faria o gate ler
    conteúdo externo, com dois efeitos: trechos casados (``proposto``,
    caminho literal, ID citado) vazariam para os achados, e o veredito
    poderia ser decidido por conteúdo que não é do repo. Por isso o
    symlink ignorado vira achado (falha auditável), em vez de silêncio:
    pular sem avisar esconderia a anomalia. Severidade: Baixa.
    O mesmo vale para entradas que não são arquivos regulares (ex.:
    FIFO): lê-las travaria o gate — um ``.md`` FIFO faria o
    ``read_text`` bloquear até aparecer um escritor. Elas são ignoradas
    como os symlinks e viram achado com o motivo registrado.
    """
    files = []
    skipped = []
    if base.is_symlink():
        return files, [base]
    if not base.is_dir():
        return files, skipped
    for dirpath, dirnames, filenames in os.walk(base, followlinks=False):
        dirnames.sort()
        kept = []
        for dirname in dirnames:
            path = Path(dirpath) / dirname
            if path.is_symlink():
                skipped.append(path)
            else:
                kept.append(dirname)
        dirnames[:] = kept
        for filename in sorted(filenames):
            if not filename.endswith(".md"):
                continue
            path = Path(dirpath) / filename
            if path.is_symlink():
                skipped.append(path)
            elif path.is_file():
                files.append(path)
            else:
                # Não é arquivo regular (ex.: FIFO): ler travaria o
                # gate. Ignora como os symlinks — vira achado, não
                # silêncio (o motivo é registrado onde o achado é
                # emitido, ver ``skipped_findings``).
                skipped.append(path)
    return sorted(files), sorted(skipped)


def skipped_findings(
    root: Path, skipped: list[Path], group: str
) -> list[str]:
    """Achados dos ``.md`` ignorados por ``collect_md_files``.

    Um achado por entrada ignorada, na ordem devolvida pela coleta,
    com o prefixo do grupo que coletou: symlink e não-regular têm
    motivos distintos, como sempre tiveram nos três grupos que
    coletam (docs, ids, topologia).
    """
    findings = []
    for path in skipped:
        relative = path.relative_to(root).as_posix()
        if path.is_symlink():
            findings.append(
                f"{group}: {relative}: symlink ignorado "
                "(não lido pelo gate)"
            )
        else:
            findings.append(
                f"{group}: {relative}: não é arquivo regular — "
                "ignorado (não lido pelo gate)"
            )
    return findings
