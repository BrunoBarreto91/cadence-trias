"""CADENCE — grupos ``docs``, ``perfis`` e ``segredos`` do gate.

Documentos vigentes sem "proposto" em português e sem caminho
literal fora do registro único de layout (grupo ``docs``,
AUD-04, Frente 2b), perfis impostos com trava do núcleo
(grupo ``perfis``, FTR-004-EPC005) e guarda contra ``.env``
versionado (grupo ``segredos``, item 3i do backlog,
FTR-003-EPC005, ao fim deste módulo — sem arquivo novo da
ferramenta, para a lista exata do artefato não mudar por
presunção).

Escopo: os documentos vigentes são README.md, docs/, pacote/metodo/
e pacote/templates/. Os registros (registros/) ficam fora: são
arquivo histórico e citam "PROPOSTO" e caminhos literais como
evidência (ex.: a SPEC-001 cita o critério "sem PROPOSTO
restante"). A instancia/ fica fora: são cópias geradas, e a
divergência nelas é verificada pelo grupo sync, não aqui.
O português casado é "proposto" (e flexões: proposta, propostos,
propostas) — nunca o radical inglês: Proposed e Accepted são
vocabulário vigente do princípio 7 e não falham o gate. Um caminho
literal só falha se NÃO estiver presente como valor no layout.json.
Allowlist explícita: o próprio arquivo do layout, menções a
cadence.lock (nome sem caminho) e a árvore de estrutura do
README.md (bloco cercado em README.md, que lista diretórios sem
caminho composto).

Stdlib apenas. A base comum (coleta sem symlink, achados dos
ignorados, valores do layout) vive em ``_gate_base.py``.
"""

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


def _load_sibling(name: str):
    """Carrega um módulo irmão pelo caminho, sob nome único.

    Cópia do bootstrap de ``_gate_base.py`` (ver lá o porquê:
    sem pacote importável, registro em ``sys.modules`` sob
    ``_cadence_<nome>`` com reutilização só do mesmo caminho).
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


_base = _load_sibling("_gate_base")

# Português "proposto" e flexões, palavra inteira, sem casar o inglês:
# "Proposed" não tem o "t" depois de "propos" e não casa aqui.
PROPOSTO_PATTERN = re.compile(r"\bpropost[oa]s?\b", re.IGNORECASE)

# Caminho literal: raiz conhecida do repositório seguida de ao menos um
# componente. Nomes lógicos (ex.: registros.decisoes, com ponto) não
# casam; URLs externas também não (nenhuma raiz conhecida nelas).
PATH_PATTERN = re.compile(
    r"(?:pacote|registros|instancia|docs|tests|\.github|workspace)"
    r"(?:/[A-Za-z0-9_.\-]+)+/?"
)

# O próprio arquivo do layout pode ser citado pelo caminho: ele é a
# fonte dos caminhos, não um caminho fora dela (Walkthrough-001).
LAYOUT_FILE = "pacote/metodo/layout.json"

# Diretórios de documentos vigentes, relativos à raiz do repositório.
DOCS_DIRS = ("docs", "pacote/metodo", "pacote/templates")
DOCS_FILES = ("README.md",)


def docs_files(root: Path):
    """Arquivos .md vigentes, em ordem determinística.

    Devolve ``(arquivos, symlinks_ignorados)``: symlinks nunca são
    lidos (ver ``_gate_base.collect_md_files``).
    """
    files = []
    skipped = []
    for relative in DOCS_FILES:
        path = root / relative
        if path.is_symlink():
            skipped.append(path)
        elif path.is_file():
            files.append(path)
    for dirname in DOCS_DIRS:
        dir_files, dir_skipped = _base.collect_md_files(root / dirname)
        files.extend(dir_files)
        skipped.extend(dir_skipped)
    return sorted(files), sorted(skipped)


def is_readme_tree_block(lines: list[str], start: int) -> bool:
    """A cerca que abre o bloco é a árvore de estrutura do README?

    A árvore é o bloco cercado cuja primeira linha de conteúdo é
    ``cadence/`` (a raiz da árvore). Só esse bloco é allowlist.
    """
    if start + 1 >= len(lines):
        return False
    return lines[start + 1].strip() == "cadence/"


def _path_findings(
    line: str, relative: str, lineno: int, allowed_paths: set[str]
) -> list[str]:
    """Caminhos literais da linha fora do layout (allowlist à parte)."""
    findings = []
    for token in PATH_PATTERN.findall(line):
        # Pontuação de frase grudada no caminho (ex.: o ponto
        # final de "Ver registros/ids.json.") não faz parte dele.
        normalized = token.rstrip(".,;:!?)]'\"`").rstrip("/")
        if normalized in allowed_paths:
            continue
        if normalized == LAYOUT_FILE:
            continue
        findings.append(
            f"docs: {relative}:{lineno}: caminho literal "
            f"{normalized!r} fora do layout.json"
        )
    return findings


def _scan_doc(
    path: Path, relative: str, allowed_paths: set[str]
) -> list[str]:
    """Achados de um documento vigente, linha a linha, em ordem."""
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        return [
            f"docs: {relative}: UTF-8 inválido, "
            f"documento ilegível ({exc})"
        ]
    except OSError as exc:
        return [f"docs: {relative}: ilegível ({exc})"]
    findings = []
    lines = text.splitlines()
    in_tree_block = False
    in_fence = False
    for lineno, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith("```"):
            if not in_fence and path.name == "README.md":
                in_tree_block = is_readme_tree_block(lines, lineno - 1)
            in_fence = not in_fence
            if not in_fence:
                in_tree_block = False
            continue
        match = PROPOSTO_PATTERN.search(line)
        if match:
            findings.append(
                f"docs: {relative}:{lineno}: {match.group(0)!r} em "
                "português em documento vigente"
            )
        if in_tree_block:
            continue
        findings.extend(
            _path_findings(line, relative, lineno, allowed_paths)
        )
    return findings


def check_docs(root: Path, layout: dict[str, Any]) -> list[str]:
    """Docs vigentes: sem "proposto" em português, sem caminho fora do layout."""
    allowed_paths = _base.layout_values(layout)
    files, skipped = docs_files(root)
    findings = _base.skipped_findings(root, skipped, "docs")
    for path in files:
        relative = path.relative_to(root).as_posix()
        findings.extend(_scan_doc(path, relative, allowed_paths))
    return findings


# --- Grupo perfis: perfis impostos e trava do núcleo ---
#
# FTR-004-EPC005 (decisão registrada): project-context, code-signature
# e security-compliance são impostos nos projetos clientes. Este
# grupo reprova, com achado bloqueante nomeando perfil e lacuna ou
# trecho, perfil ausente, campo obrigatório com placeholder,
# INCOMPLETO no contexto, seção/campo fixo removido, marcador
# apagado, escrita fora da área local e núcleo alterado,
# removido ou enfraquecido contra o template original somente
# leitura e contra marcadores/hash registrados no lock
# (fail-closed, sem exceção silenciosa). A única exceção é a
# registrada do Operador do cliente no lock pelo comando
# ``cadence perfis aceitar-nucleo``: ela cobre só o texto dos
# trechos do núcleo e é reconferida aqui contra o aceite
# específico — arquivo nomeado pelo ID da decisão, campo ID
# idêntico, Status Accepted, Decisor nomeando o Operador e linha
# explícita com perfil e hash do núcleo aceito. Citar decisão
# existente de outro assunto, decisão rejeitada ou alheia
# editando lock e perfil juntos reprova: exceção não se
# reutiliza. O grupo verifica presença, estrutura e
# preenchimento estrutural; não verifica veracidade semântica do
# conteúdo local, limite declarado na documentação de adoção.


def _perfil_original_path(root: Path, layout, perfil, programa):
    """Template original somente leitura do perfil.

    No repo do programa, a fonte é ``roots.templates``; no
    consumidor, a cópia gerada na instância instalada — conferida
    por hash e espelho pelo grupo sync, nunca editada à mão.
    """
    roots = layout.get("roots") if isinstance(layout, dict) else None
    if not isinstance(roots, dict):
        return None
    base_key = "templates" if programa else "instancia"
    base = roots.get(base_key)
    if not isinstance(base, str) or not base:
        return None
    relative = (
        f"{base}/{perfil['template']}"
        if programa
        else f"{base}/templates/{perfil['template']}"
    )
    try:
        return _base.resolve_contained(
            root, relative, what=f"roots.{base_key}"
        )
    except _base.GateError:
        return None


def _perfil_lock(root: Path, layout):
    """Seção perfis do lock do alvo, ou ``(None, achado)``."""
    relative = layout.get("lock") if isinstance(layout, dict) else None
    if not isinstance(relative, str) or not relative:
        return None, "perfis: layout.json sem o nome lógico 'lock'"
    try:
        lock_path = _base.resolve_contained(
            root, relative, what="lock"
        )
    except _base.GateError as exc:
        return None, f"perfis: {exc}"
    if lock_path.is_symlink() or not lock_path.is_file():
        return None, (
            f"perfis: cadence.lock ausente em {lock_path}: sem "
            "lock não há hash do núcleo a conferir (fail-closed)"
        )
    try:
        # Chave duplicada no lock reprova aqui também (item 3j,
        # FTR-003-EPC005): sem isso, a última ocorrência do hash
        # do núcleo venceria em silêncio neste grupo, mesmo com o
        # load_lock da ferramenta rejeitando o mesmo arquivo.
        lock = _base.schema.loads_json_no_duplicates(
            lock_path.read_text(encoding="utf-8"),
            _base.GateError,
            rotulo="cadence.lock",
            path=lock_path,
        )
    except _base.GateError as exc:
        return None, f"perfis: {exc}"
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return None, f"perfis: cadence.lock ilegível: {exc}"
    perfis = lock.get("perfis") if isinstance(lock, dict) else None
    if not isinstance(perfis, dict):
        return None, (
            "perfis: cadence.lock sem a seção 'perfis' (trava do "
            "núcleo dos perfis impostos): regenere com cadence "
            "sync e crie o que falta com cadence init"
        )
    return perfis, None


def _excecao_valida(root, layout, perfil, entry, filled_hash):
    """Motivo da invalidade da exceção do lock, ou None se válida."""
    excecao = entry.get("excecao_operador")
    if not isinstance(excecao, dict):
        return "sem exceção registrada do Operador no lock"
    if excecao.get("nucleo_aceito_sha256") != filled_hash:
        return (
            "exceção registrada no lock não cobre o núcleo "
            "preenchido atual (hash divergente)"
        )
    registros = layout.get("registros") if isinstance(
        layout, dict
    ) else None
    decisoes = (
        registros.get("decisoes")
        if isinstance(registros, dict)
        else None
    )
    if not isinstance(decisoes, str) or not decisoes:
        return "layout.json sem 'registros.decisoes'"
    try:
        registry = _base.load_registry(_base.ids_path(root, layout))
        registered = set(registry["ids"])
    except _base.GateError as exc:
        return f"registro de IDs ilegível para conferir exceção: {exc}"
    return _base.schema.decisao_excecao_nucleo(
        root,
        decisoes,
        excecao.get("decisao") or "",
        perfil["nome"],
        registered,
        filled_hash or "",
    )


def check_perfis(root: Path, layout, *, programa: bool = False):
    """Presença, preenchimento e trava do núcleo dos três perfis."""
    findings = []
    registros = layout.get("registros") if isinstance(
        layout, dict
    ) else None
    if not isinstance(registros, dict):
        return ["perfis: layout.json sem a seção 'registros'"]
    lock_perfis, lock_finding = _perfil_lock(root, layout)
    if lock_finding:
        findings.append(lock_finding)
    for perfil in _base.PERFIS_IMPOSTOS:
        nome = perfil["nome"]
        key = perfil["layout_key"]
        relative = registros.get(key)
        if not isinstance(relative, str) or not relative:
            findings.append(
                f"perfis: {nome}: layout.json sem o nome lógico "
                f"'registros.{key}'"
            )
            continue
        try:
            destino = _base.resolve_contained(
                root, relative, what=f"registros.{key}"
            )
        except _base.GateError as exc:
            findings.append(f"perfis: {nome}: {exc}")
            continue
        legacy_relative = _base.perfil_caminho_legado_traduzido(
            perfil, relative
        )
        legacy_path = root / legacy_relative
        if destino.is_symlink() or not destino.is_file():
            if legacy_path.is_file() and not (
                legacy_path.is_symlink()
            ):
                findings.append(
                    f"perfis: {nome}: perfil imposto presente "
                    f"só no nome legado traduzido "
                    f"{legacy_relative}, ausente no nome "
                    f"canônico {relative} (registros.{key}): "
                    "nome de perfil é canônico, sem "
                    "localização; rode cadence migrate ou "
                    "cadence init para renomear preservando o "
                    "preenchimento"
                )
            else:
                findings.append(
                    f"perfis: {nome}: perfil imposto ausente em "
                    f"{relative} (registros.{key}): instalação "
                    "sem os três perfis não adota o método; "
                    "rode cadence init e preencha o perfil"
                )
            continue
        if legacy_path.exists() or legacy_path.is_symlink():
            findings.append(
                f"perfis: {nome}: perfil imposto presente nos "
                f"dois nomes — canônico {relative} e legado "
                f"traduzido {legacy_relative}: qual "
                "preenchimento vale é decisão do projeto; "
                "reconcilie os dois arquivos e retire o nome "
                "legado"
            )
        original_path = _perfil_original_path(
            root, layout, perfil, programa
        )
        if (
            original_path is None
            or original_path.is_symlink()
            or not original_path.is_file()
        ):
            findings.append(
                f"perfis: {nome}: template original somente "
                "leitura ausente para conferência do núcleo "
                "(fail-closed)"
            )
            continue
        try:
            original_text = original_path.read_text(
                encoding="utf-8"
            )
            preenchido_text = destino.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            findings.append(
                f"perfis: {nome}: perfil ou original ilegível: {exc}"
            )
            continue
        perfil_findings, filled_hash = _base.avaliar_perfil(
            perfil, original_text, preenchido_text
        )
        original_trechos, _ = _base.parse_perfil(original_text)
        original_hash = _base.perfil_nucleo_hash(original_trechos)
        entry = (
            lock_perfis.get(nome)
            if isinstance(lock_perfis, dict)
            else None
        )
        if not isinstance(entry, dict):
            if lock_perfis is not None:
                findings.append(
                    f"perfis: {nome}: cadence.lock sem "
                    f"perfis.{nome} (marcadores e hash do núcleo "
                    "não registrados; fail-closed)"
                )
        else:
            if entry.get("nucleo_sha256") != original_hash:
                findings.append(
                    f"perfis: {nome}: hash do núcleo do template "
                    "original diverge do registrado no lock "
                    "(original adulterado ou lock defasado; "
                    "regenere com cadence sync)"
                )
            if entry.get("marcadores") != _base.perfil_marcadores(
                original_trechos
            ):
                findings.append(
                    f"perfis: {nome}: marcadores do template "
                    "original divergem dos registrados no lock"
                )
            if entry.get("template") != perfil["template"]:
                findings.append(
                    f"perfis: {nome}: template registrado no lock "
                    f"({entry.get('template')!r}) não é o do perfil"
                )
        # Exceção registrada do Operador cobre só os achados de
        # texto do núcleo alterado; marcador, trecho removido,
        # escrita fora da área local e lacuna de preenchimento
        # continuam reprovando mesmo com exceção válida.
        core_findings = [
            finding
            for finding in perfil_findings
            if ": núcleo alterado no trecho " in finding
        ]
        if core_findings and filled_hash != original_hash:
            reason = (
                _excecao_valida(
                    root, layout, perfil, entry, filled_hash
                )
                if isinstance(entry, dict)
                else "sem entrada do perfil no lock"
            )
            if reason is None:
                perfil_findings = [
                    finding
                    for finding in perfil_findings
                    if finding not in core_findings
                ]
            else:
                perfil_findings.append(
                    f"{nome}: núcleo divergente sem exceção "
                    f"válida do Operador: {reason}"
                )
        findings.extend(
            f"perfis: {finding}" for finding in perfil_findings
        )
    return findings


# --- Guarda contra .env versionado (item 3i, FTR-003-EPC005) ---
#
# Segredo em arquivo .env não vai para o repositório: o gate
# reprova qualquer caminho versionado (índice do Git, incluindo
# staged por ``git add -f``) ou não ignorado pelo Git (prestes a
# versionar num ``git add .``) cujo nome é ``.env`` ou
# ``.env.<algo>``, em qualquer componente do caminho da raiz
# auditada (arquivo ou diretório: ``.env/segredo`` versionado
# reprova no modo Git como na varredura de disco) — exceto o
# nome exato ``.env.example``, o modelo sem segredo. A
# reprovação é insensível à caixa (``.ENV`` é o mesmo arquivo
# num sistema de arquivos insensível a caixa), mas a exceção
# não: só a caixa exata ``.env.example`` passa, e
# ``.ENV.EXAMPLE`` versionado reprova. ``.env`` local ignorado pelo Git
# é o uso legítimo e passa: a guarda é contra versionar, não
# contra existir — varrer o disco sem consultar o Git reprovaria
# o .env local ignorado de quem opera certo. Sem repositório Git
# (ou sem o executável) não há prova de não-versionamento: a
# varredura cai para o disco, fail-closed, nomeando esse fato no
# achado. A variante acoplada à topologia da automação
# (``state/``/``inbox/``) segue rejeitada e fora da guarda
# (decisão registrada). Limite declarado: .env dentro de submódulo ou
# de repositório Git aninhado não aparece no ``ls-files`` da raiz
# auditada e não é conferido por este grupo.
ENV_EXAMPLE = ".env.example"


def _is_env_name(name: str) -> bool:
    """Nome .env reprovado; exceção só na caixa exata do example.

    Reprovação insensível à caixa (``.ENV``, ``.Env.Local`` e
    ``.ENV.EXAMPLE`` reprovam); a exceção é só o nome exato
    ``.env.example``, byte a byte — variante de caixa do modelo
    não herda a permissão.
    """
    if name == ENV_EXAMPLE:
        return False
    lowered = name.lower()
    return lowered == ".env" or lowered.startswith(".env.")


def _git_ls_files(root: Path, git: str, mode: str):
    """Caminhos do ``git ls-files <mode>`` sob ``root``, ou erro.

    Devolve ``(caminhos, erro)``: exatamente um dos dois. O
    executável é o caminho absoluto de ``shutil.which`` (nome
    parcial faria a busca incluir o diretório corrente — um
    executável plantado no alvo não pode ser o Git invocado),
    argv fixo sem shell, ambiente sem ``GIT_*`` (variável herdada
    não redireciona o repositório auditado) e saída em bytes com
    separador NUL (caminho com espaço ou quebra de linha não
    fabrica nem esconde nome).
    """
    env = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith("GIT_")
    }
    try:
        result = subprocess.run(
            [git, "-C", str(root), "ls-files", mode,
             "--exclude-standard", "-z", "--", "."],
            capture_output=True,
            timeout=60,
            env=env,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return None, str(exc)
    if result.returncode != 0:
        detail = result.stderr.decode(
            "utf-8", errors="replace"
        ).strip().splitlines()
        return None, detail[0] if detail else (
            f"git ls-files saiu com exit {result.returncode}"
        )
    paths = [
        raw.decode("utf-8", errors="surrogateescape")
        for raw in result.stdout.split(b"\0")
        if raw
    ]
    return paths, None


def _env_findings(paths, rotulo: str) -> list[str]:
    """Achados dos caminhos .env de uma listagem, em ordem.

    Qualquer componente do caminho conta, não só o nome final:
    diretório ``.env/`` (ou ``.env.<algo>/``) versionado reprova
    no modo Git como já reprovava na varredura de disco, que
    nomeia o diretório. O achado nomeia o caminho até o
    componente ofensor e sai uma vez por componente, mesmo com
    vários arquivos sob o mesmo diretório ``.env/``.
    """
    offenders = set()
    for relative in paths:
        components = relative.split("/")
        for index, component in enumerate(components):
            if _is_env_name(component):
                offenders.add("/".join(components[: index + 1]))
                break
    return [
        f"segredos: {relative}: arquivo .env {rotulo} — "
        "segredo não vai para o repositório; remova do "
        "versionamento, ignore o arquivo local e "
        "rotacione o segredo se já foi exposto; só o "
        "nome exato .env.example é permitido"
        for relative in sorted(offenders)
    ]


def _env_scan_disk(root: Path) -> list[str]:
    """Varredura de disco sem Git: presença é achado fail-closed.

    Sem repositório Git não há como provar que o .env está
    ignorado; presença em qualquer caminho (fora de ``.git/``,
    sem seguir symlink de diretório) reprova nomeando esse fato.
    """
    found = []
    for dirpath, dirnames, filenames in os.walk(
        root, followlinks=False
    ):
        dirnames.sort()
        kept = []
        for dirname in dirnames:
            if dirname == ".git":
                continue
            path = Path(dirpath) / dirname
            if _is_env_name(dirname):
                found.append(path.relative_to(root).as_posix())
                continue
            if not path.is_symlink():
                kept.append(dirname)
        dirnames[:] = kept
        for filename in sorted(filenames):
            if _is_env_name(filename):
                path = Path(dirpath) / filename
                found.append(path.relative_to(root).as_posix())
    return _env_findings(
        found,
        "presente sem repositório Git que prove estar ignorado",
    )


def check_segredos(root: Path, layout: dict[str, Any]) -> list[str]:
    """Guarda contra .env versionado, exceto .env.example (3i).

    Com repositório Git na raiz auditada, confere o índice
    (``--cached``: versionado ou staged, inclusive ``git add
    -f``) e os não rastreados fora do ``.gitignore``
    (``--others --exclude-standard``: prestes a versionar);
    .env local ignorado passa. Sem Git, varredura de disco
    fail-closed (ver ``_env_scan_disk``). Erro do Git depois de
    confirmado o repositório é achado, nunca passe silencioso.
    """
    git = shutil.which("git")
    if git is None:
        return _env_scan_disk(root)
    env = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith("GIT_")
    }
    try:
        probe = subprocess.run(
            [git, "-C", str(root), "rev-parse",
             "--is-inside-work-tree"],
            capture_output=True,
            timeout=60,
            env=env,
        )
    except (OSError, subprocess.TimeoutExpired):
        return _env_scan_disk(root)
    if probe.returncode != 0 or probe.stdout.strip() != b"true":
        return _env_scan_disk(root)
    findings = []
    for mode, rotulo in (
        ("--cached", "versionado"),
        ("--others", "não ignorado pelo Git (prestes a versionar)"),
    ):
        paths, error = _git_ls_files(root, git, mode)
        if error is not None:
            findings.append(
                "segredos: não foi possível conferir .env "
                f"versionado ({mode}): {error} — guarda sem "
                "prova reprova, nunca passa em silêncio"
            )
            continue
        findings.extend(_env_findings(paths, rotulo))
    return findings
