"""CADENCE — hook de pré-commit por repositório (FTR-009-EPC002).

Responsabilidade única: o ciclo de vida do hook do princípio 10 do
Método — ``cadence hook install|verify|uninstall``. O hook é arquivo
versionado do repositório-alvo (``roots.hooks`` do layout, arquivo
``pre-commit``), gerado pela ferramenta a partir do conteúdo
canônico deste módulo, e ativado por configuração **local** do
repositório (``core.hooksPath`` via ``git config --local``). Nenhuma
configuração global é criada, lida como padrão ou exigida.

O arquivo gerado é ponte shell mínima para Python da biblioteca
padrão embutido no próprio hook: o projeto-alvo não tem a ferramenta
instalada (decisão registrada), então a verificação de pré-commit é
autossuficiente e mínima — lock coerente com a instância (conjunto e
hash LF-normalizado, princípios 2 e 9) e registro de IDs legível sem
chave duplicada. É controle procedural e contornável por quem
commita; a autoridade do controle é o gate no CI, não o hook local.
Verificadores por princípio no alvo são a FTR-007-EPC002.

Hook imperativo (EPC-007, FTR-002-EPC007, decisão do Product
Owner em 15/12/2026, 16:28 -03): instalado o CADENCE, ele é a nova
autoridade do repositório. Conflito detectado — ``core.hooksPath``
local apontando para hook legado ou de terceiro, hook divergente
ou symlink no caminho canônico — é removido/substituído pelo hook
canônico sem decisão do Operador, com registro do encontrado,
de onde apontava, do que foi posto no lugar e da proveniência em
``registros.historico`` (``hook-substituicoes.json``); conteúdo
divergente substituído é preservado como evidência não executável
no histórico, nunca apagado em silêncio nem executado. Contrato
do registro (correção após revisão independente reprovada no
PR #83, B1): cada evento tem ``status`` (``em-andamento`` é a
intenção registrada antes de qualquer substituição;
``concluida`` só após hook canônico escrito e configuração
local apontando para ele), ``conflitos`` com ``tipo``,
``caminho``, ``encontrado`` e, conforme o tipo, ``apontava_para``,
``resolvido`` e ``preservado_em``; ``posto_no_lugar`` com
``hook``, ``core_hooks_path`` e ``sha256``; e ``proveniencia``.
Caminho do hook ou do diretório ocupado por não-regular
(diretório, FIFO e afins) não é substituído nem derruba a
ferramenta com exceção crua: falha fechado com
``RegistryCorrupted`` nomeado, sem tocar em nada (B4) — apagar
recursivamente o que pode ser de terceiro não é imperativo, é
destruição sem evidência. Alvo fora de repositório Git, ou
subdiretório dele, é a única exceção declarada
(``HookSemGit``): ``init``/``migrate`` declaram o hook não
instalado com o motivo; conflito ou corrupção em repositório
Git falha fechado nesses comandos, nunca exit 0 com hook
legado ativo (B3). A desinstalação remove só o que é do CADENCE e
preserva hooks de terceiros no mesmo diretório: sair do método
não apaga o que não é dele.

Stdlib apenas. Sem pacote importável: os módulos irmãos são
carregados pelo caminho do arquivo (ver ``_load_sibling``). O Git é
invocado pelo caminho absoluto resolvido via ``shutil.which``
(nunca pelo nome parcial, que buscaria no diretório corrente),
com lista de argumentos fixa e sem shell; sem Git no ``PATH``,
falha fechado. A saída do Git é decodificada como UTF-8 explícito
(é assim que o Git emite caminhos, em qualquer sistema): sem o
``encoding``, o ``text=True`` usa a codificação do locale — no
Windows, a code page ANSI (cp1252) — e a raiz de um repositório
com acento no caminho (``projeto alvo ç``) volta embaralhada e
não casa com o alvo, recusando a própria raiz. A comparação de
raiz continua exata; saída que não é UTF-8 válido falha fechada
com erro nomeado, nunca é corrigida por substituição.
"""

import hashlib
import importlib.util
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path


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
HookSemGit = _base.HookSemGit
layout_names = _base.layout_names
resolve_contained = _base.resolve_contained
has_symlink_component = _base.has_symlink_component
normalize_line_endings = _base.normalize_line_endings
replace_with_retry = _base.replace_with_retry

HOOK_FILENAME = "pre-commit"

# Conteúdo canônico do hook. Os caminhos da estrutura instalada são
# interpolados a partir dos nomes lógicos do layout da fonte no
# momento da geração (tokens __INSTANCIA__/__LOCK__/__IDS__): se o
# layout mudar, o canônico muda e o ``verify`` acusa a cópia antiga
# como divergente até a remoção manual conferida e novo ``install``
# — cópia gerada não se edita nem é sobrescrita (princípio 1).
_HOOK_TEMPLATE = '''#!/bin/sh
# Hook de pre-commit gerado pela ferramenta do CADENCE.
# Nao edite: o conteudo canonico vive na ferramenta e a divergencia
# e acusada por "cadence hook verify". Para remover, use
# "cadence hook uninstall". Controle procedural: a autoridade do
# controle e o gate no CI, nao este hook local.
# A ponte procura um Python 3 utilizavel (python3, python ou o
# lancador py do Windows) e falha fechada se nao houver nenhum.
if python3 -c "import sys" >/dev/null 2>&1; then
  PY="python3"
elif python -c "import sys" >/dev/null 2>&1; then
  PY="python"
elif py -3 -c "import sys" >/dev/null 2>&1; then
  PY="py -3"
else
  echo "cadence hook: Python 3 nao encontrado; commit bloqueado" >&2
  exit 1
fi
exec $PY - "$@" <<'CADENCE_HOOK_PY'
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

INSTANCIA = __INSTANCIA__
LOCK = __LOCK__
IDS = __IDS__

findings = []


def load_json(path, label):
    def no_duplicates(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError("chave duplicada: " + key)
            obj[key] = value
        return obj

    try:
        with path.open(encoding="utf-8") as handle:
            return json.load(handle, object_pairs_hook=no_duplicates)
    except (OSError, ValueError) as exc:
        findings.append(label + " ilegivel (" + str(path) + "): " + str(exc))
        return None


def repo_root():
    git = shutil.which("git")
    if git is None:
        return Path.cwd()
    try:
        # Git emite caminhos em UTF-8; sem encoding explicito, o
        # text=True usa a code page ANSI no Windows (cp1252) e a
        # raiz com acento no caminho volta embaralhada.
        result = subprocess.run(
            [git, "rev-parse", "--show-toplevel"],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
    except (OSError, UnicodeDecodeError):
        return Path.cwd()
    if result.returncode == 0 and result.stdout.strip():
        return Path(result.stdout.strip())
    return Path.cwd()


def hash_file(path):
    data = path.read_bytes()
    data = data.replace(b"\\r\\n", b"\\n").replace(b"\\r", b"\\n")
    return hashlib.sha256(data).hexdigest()


def installed_files(base):
    files = {}
    for dirpath, dirnames, filenames in os.walk(base):
        current = Path(dirpath)
        kept = []
        for dirname in sorted(dirnames):
            child = current / dirname
            if child.is_symlink():
                findings.append("symlink nao permitido: " + str(child))
            elif dirname == "__pycache__":
                continue
            else:
                kept.append(dirname)
        dirnames[:] = kept
        for filename in sorted(filenames):
            child = current / filename
            if child.is_symlink():
                findings.append("symlink nao permitido: " + str(child))
                continue
            if child.suffix in (".pyc", ".pyo"):
                continue
            relative = child.relative_to(base).as_posix()
            try:
                files[relative] = hash_file(child)
            except OSError as exc:
                findings.append("ilegivel: " + str(child) + " (" + str(exc) + ")")
    return files


def main():
    root = repo_root()
    lock_path = root / LOCK
    instancia = root / INSTANCIA
    ids_path = root / IDS
    for path, label in (
        (lock_path, "cadence.lock"),
        (instancia, "instancia/"),
        (ids_path, "registro de IDs"),
    ):
        if path.is_symlink() or not path.exists():
            findings.append(
                label + " ausente ou symlink em " + str(path)
                + ": estrutura instalada incompleta"
            )
    if findings:
        return report()
    lock = load_json(lock_path, "cadence.lock")
    if isinstance(lock, dict):
        files = lock.get("files")
        pacote_hash = lock.get("pacote_hash")
        if not isinstance(files, dict) or not all(
            isinstance(k, str) and isinstance(v, str)
            for k, v in files.items()
        ):
            findings.append("cadence.lock sem a secao 'files' valida")
            files = None
        elif not isinstance(pacote_hash, str) or not pacote_hash:
            findings.append("cadence.lock sem 'pacote_hash'")
        else:
            digest = hashlib.sha256()
            for relative in sorted(files):
                entry = relative + "\\0" + files[relative] + "\\n"
                digest.update(entry.encode("utf-8"))
            if digest.hexdigest() != pacote_hash:
                findings.append(
                    "pacote_hash do cadence.lock nao confere com a"
                    " secao 'files': lock adulterado ou defasado"
                )
        if files is not None and instancia.is_dir():
            installed = installed_files(instancia)
            for relative in sorted(set(files) | set(installed)):
                if relative not in installed:
                    findings.append(
                        "arquivo ausente na instancia/: " + relative
                    )
                elif relative not in files:
                    findings.append(
                        "arquivo extra na instancia/: " + relative
                    )
                elif installed[relative] != files[relative]:
                    findings.append(
                        "copia gerada divergente do lock: " + relative
                        + " (regenere com cadence sync; nao edite a copia)"
                    )
    elif lock is not None:
        findings.append("cadence.lock nao e um objeto JSON")
    registry = load_json(ids_path, "registro de IDs")
    if registry is not None and (
        not isinstance(registry, dict)
        or not isinstance(registry.get("ids"), dict)
    ):
        findings.append("registro de IDs sem a secao 'ids' valida")
    return report()


def report():
    for finding in findings:
        print("cadence hook: " + finding, file=sys.stderr)
    if findings:
        print(
            "cadence hook: commit bloqueado ("
            + str(len(findings))
            + " achado(s)); o gate no CI e a autoridade do controle",
            file=sys.stderr,
        )
        return 1
    return 0


sys.exit(main())
CADENCE_HOOK_PY
'''


def hook_content(names: dict[str, str] | None = None) -> str:
    """Conteúdo canônico do hook para os nomes lógicos do layout."""
    names = names or layout_names()
    return (
        _HOOK_TEMPLATE.replace(
            "__INSTANCIA__", json.dumps(names["instancia"])
        )
        .replace("__LOCK__", json.dumps(names["lock"]))
        .replace("__IDS__", json.dumps(names["ids"]))
    )


def _git(root: Path, *args: str) -> subprocess.CompletedProcess:
    """Git no repositório-alvo, argv fixo e sem shell.

    O executável é o caminho absoluto de ``shutil.which``: o nome
    parcial ``"git"`` faria a busca incluir o diretório corrente
    (bandit B607/CWE-78) — um executável plantado no alvo não pode
    ser o Git invocado. Sem Git no ``PATH``, falha fechada.

    ``encoding="utf-8"`` explícito: o Git emite caminhos em UTF-8
    em qualquer sistema, mas o ``text=True`` sozinho decodifica
    com a codificação do locale — cp1252 no Windows — e a raiz
    com acento (``projeto alvo ç``) voltava embaralhada, sem
    casar com o alvo na comparação exata de ``_repo_root``.
    Saída fora de UTF-8 é erro nomeado e fechado, sem
    substituição de caracteres que pudesse fabricar uma raiz.
    """
    git = shutil.which("git")
    if git is None:
        raise RegistryCorrupted(
            f"git não encontrado para operar o hook em {root}"
        )
    try:
        return subprocess.run(
            [git, "-C", str(root), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
    except UnicodeDecodeError as exc:
        raise RegistryCorrupted(
            f"saída do git não é UTF-8 válido ao operar o hook "
            f"em {root}: {exc}; nada foi alterado"
        ) from exc
    except OSError as exc:
        raise RegistryCorrupted(
            f"git não encontrado para operar o hook em {root}: {exc}"
        ) from exc


def _repo_root(target: Path) -> Path:
    """Raiz do repositório Git do alvo, ou erro nomeado.

    O alvo tem de ser a própria raiz: instalar hook escrevendo no
    pai de um subdiretório declarado seria escrita fora do escopo.
    """
    if not target.is_dir():
        raise HookSemGit(
            f"alvo do hook não é um diretório: {target}"
        )
    result = _git(target, "rev-parse", "--show-toplevel")
    if result.returncode != 0 or not result.stdout.strip():
        raise HookSemGit(
            f"alvo do hook não é um repositório Git: {target} "
            "(o hook é por repositório; nada foi alterado)"
        )
    top = Path(result.stdout.strip()).resolve()
    if os.path.normcase(str(top)) != os.path.normcase(
        str(target.resolve())
    ):
        raise HookSemGit(
            f"alvo do hook não é a raiz do repositório: {target} "
            f"(raiz: {top}); nada foi alterado"
        )
    return top


def _hooks_paths(
    root: Path, names: dict[str, str]
) -> tuple[Path, Path]:
    """Diretório e arquivo do hook, contidos e sem symlink."""
    unresolved = root / names["hooks"]
    if unresolved.is_symlink() or (
        unresolved.exists() and has_symlink_component(unresolved, root)
    ):
        raise RegistryCorrupted(
            f"conflito de hook: {unresolved} é ou atravessa symlink; "
            "nada foi alterado"
        )
    hooks_dir = resolve_contained(
        root, names["hooks"], what="roots.hooks"
    )
    return hooks_dir, hooks_dir / HOOK_FILENAME


def _structure_divergences(
    root: Path, names: dict[str, str]
) -> list[str]:
    """Estrutura instalada ausente: hook sem estrutura não instala."""
    divergences = []
    checks = (
        (names["lock"], "cadence.lock", "file"),
        (names["instancia"], "instancia/", "dir"),
        (names["ids"], "registro de IDs", "file"),
    )
    for relative, label, kind in checks:
        path = root / relative
        ok = path.is_dir() if kind == "dir" else path.is_file()
        if path.is_symlink() or not ok:
            divergences.append(
                f"{label} ausente em {path}: rode cadence init "
                f"--target {root} antes do hook"
            )
    return divergences


def _config_value(root: Path) -> str | None:
    """``core.hooksPath`` local do repositório, ou ``None``."""
    result = _git(root, "config", "--local", "--get", "core.hooksPath")
    if result.returncode == 1:
        return None
    if result.returncode != 0:
        raise RegistryCorrupted(
            "não foi possível ler core.hooksPath local em "
            f"{root}: {result.stderr.strip()}"
        )
    return result.stdout.strip()


def _config_is_ours(
    root: Path, names: dict[str, str], value: str | None
) -> bool:
    """True se o ``core.hooksPath`` local aponta para o nosso hook."""
    if not value:
        return False
    hooks = names["hooks"]
    if value in (hooks, "./" + hooks):
        return True
    candidate = Path(value)
    if not candidate.is_absolute():
        candidate = root / candidate
    return os.path.normcase(str(candidate.resolve())) == os.path.normcase(
        str((root / hooks).resolve())
    )


def _hook_file_state(hook_file: Path, canonical: str) -> str:
    """Estado do arquivo do hook: ausente, canônico ou divergente."""
    if hook_file.is_symlink():
        return "symlink"
    if not hook_file.exists():
        return "ausente"
    if not hook_file.is_file():
        return "nao-regular"
    try:
        content = normalize_line_endings(hook_file.read_bytes())
    except OSError as exc:
        raise RegistryCorrupted(
            f"conflito de hook: {hook_file} ilegível ({exc}); "
            "nada foi alterado"
        ) from exc
    if content == normalize_line_endings(canonical.encode("utf-8")):
        return "canonico"
    return "divergente"


def _write_hook(hook_file: Path, canonical: str) -> None:
    """Escreve o hook canônico (temp + replace) e marca executável."""
    hook_file.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(
        dir=str(hook_file.parent), prefix=".pre-commit.", suffix=".tmp"
    )
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(canonical.encode("utf-8"))
            handle.flush()
            os.fsync(handle.fileno())
        replace_with_retry(temp_name, hook_file)
    except BaseException:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise
    try:
        mode = hook_file.stat().st_mode
        hook_file.chmod(
            mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH
        )
    except OSError:
        # Windows: o bit executável não vive no sistema de arquivos;
        # quem executa o hook é o shell do Git. O verify só cobra o
        # bit onde ele existe (POSIX).
        pass


def _registro_substituicoes(
    root: Path, names: dict[str, str]
) -> tuple[Path, dict]:
    """Registro de substituições imperativas, validado antes de agir.

    Sem registro legível não há substituição: registro é parte da
    decisão do Product Owner (EPC-007), não enfeite posterior.
    Arquivo ausente nasce com a primeira substituição; presente
    com forma desconhecida ou chave duplicada falha fechado sem
    tocar no hook existente.
    """
    historico = resolve_contained(
        root, names["historico"], what="registros.historico"
    )
    path = historico / "hook-substituicoes.json"
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise RegistryCorrupted(
            f"conflito de hook: registro de substituições {path} "
            "não é arquivo regular; nada foi alterado"
        )
    if not path.is_file():
        return path, {
            "version": 1,
            "generated_by": "cadence hook install",
            "substituicoes": [],
        }
    registro = _base.schema.loads_json_no_duplicates(
        path.read_text(encoding="utf-8"),
        RegistryCorrupted,
        rotulo="hook-substituicoes.json",
        path=path,
    )
    if (
        not isinstance(registro, dict)
        or registro.get("version") != 1
        or not isinstance(registro.get("substituicoes"), list)
        or any(
            not isinstance(evento, dict)
            or evento.get("status", "concluida")
            not in ("em-andamento", "concluida")
            or not isinstance(evento.get("conflitos"), list)
            for evento in registro.get("substituicoes") or []
        )
    ):
        raise RegistryCorrupted(
            f"conflito de hook: registro de substituições {path} "
            "com forma desconhecida; nada foi alterado"
        )
    return path, registro


def _preservar_substituido(
    root: Path, names: dict[str, str], data: bytes, rotulo: str
) -> str:
    """Preserva bytes substituídos no histórico, não executáveis.

    Devolve o caminho relativo à raiz. Mesmo conteúdo já preservado
    é reaproveitado; destino com conteúdo diferente do hash no
    nome é divergência fail-closed antes da substituição.
    """
    digest = hashlib.sha256(data).hexdigest()
    historico = resolve_contained(
        root, names["historico"], what="registros.historico"
    )
    destino = historico / "hook-substituido" / f"{digest}-{rotulo}"
    if destino.is_symlink() or (
        destino.exists() and not destino.is_file()
    ):
        raise RegistryCorrupted(
            f"conflito de hook: destino de preservação {destino} "
            "não é arquivo regular; nada foi alterado"
        )
    if destino.is_file():
        if hashlib.sha256(destino.read_bytes()).hexdigest() != digest:
            raise RegistryCorrupted(
                f"conflito de hook: preservação existente {destino} "
                "diverge do hash no nome; nada foi alterado"
            )
        return destino.relative_to(root).as_posix()
    destino.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(
        dir=str(destino.parent), prefix=".preservado.", suffix=".tmp"
    )
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        replace_with_retry(temp_name, destino)
    except BaseException:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise
    try:
        destino.chmod(0o644)
    except OSError:
        pass
    return destino.relative_to(root).as_posix()


def _descrever_hook_encontrado(path: Path) -> dict:
    """O que foi encontrado num caminho de hook, sem executá-lo."""
    if path.is_symlink():
        return {
            "tipo": "symlink",
            "destino_do_link": os.readlink(path),
        }
    if not path.exists():
        return {"tipo": "ausente"}
    if not path.is_file():
        return {"tipo": "nao-regular"}
    try:
        data = path.read_bytes()
    except OSError as exc:
        raise RegistryCorrupted(
            f"conflito de hook: {path} ilegível ({exc}); "
            "nada foi alterado"
        ) from exc
    texto = data.decode("utf-8", errors="replace")
    return {
        "tipo": "arquivo",
        "sha256": hashlib.sha256(data).hexdigest(),
        "bytes": len(data),
        "termo_trama": "TRAMA" in texto.upper(),
    }


def _recusar_nao_regular(root: Path, names: dict[str, str]) -> None:
    """Caminho do hook/diretório não-regular falha fechado (B4).

    Diretório em ``.githooks/pre-commit`` (ou FIFO e afins, no
    arquivo ou no diretório) pode conter trabalho de terceiro:
    o imperativo substitui arquivo, symlink e configuração, mas
    não apaga árvore nem lê FIFO. Erro nomeado, sem tocar em
    nada e sem registro de intenção — a decisão de remover o
    não-regular é do projeto, registrada por ele.
    """
    hooks_dir = root / names["hooks"]
    if (
        hooks_dir.exists()
        and not hooks_dir.is_symlink()
        and not hooks_dir.is_dir()
        and not hooks_dir.is_file()
    ):
        raise RegistryCorrupted(
            f"conflito de hook: {hooks_dir} existe e não é "
            "diretório, arquivo regular nem symlink "
            "(não-regular); nada foi alterado — remova-o por "
            "decisão registrada do projeto e reexecute "
            "cadence hook install"
        )
    if hooks_dir.is_dir() and not hooks_dir.is_symlink():
        hook_file = hooks_dir / HOOK_FILENAME
        if (
            hook_file.exists()
            and not hook_file.is_symlink()
            and not hook_file.is_file()
        ):
            raise RegistryCorrupted(
                f"conflito de hook: {hook_file} existe e não é "
                "arquivo regular nem symlink (não-regular, "
                "ex.: diretório); nada foi alterado — remova-o "
                "por decisão registrada do projeto e reexecute "
                "cadence hook install"
            )


def hook_preflight(target: Path) -> dict:
    """Valida o hook imperativo sem escrever nada (B3/B4).

    Devolve ``{"git": False, "motivo": ...}`` só para a exceção
    declarada (alvo fora de repositório Git ou subdiretório
    dele). Em raiz de repositório Git, registro de substituições
    corrompido, caminho não-regular e configuração local
    ilegível levantam ``RegistryCorrupted`` — quem chama
    (``init``/``migrate``) falha fechado antes de escrever, em
    vez de declarar sucesso com hook legado ativo. Conflito
    substituível (``core.hooksPath`` legado, hook divergente,
    symlink) não é erro aqui: é o que o imperativo resolve.
    """
    names = layout_names()
    try:
        root = _repo_root(target)
    except HookSemGit as exc:
        return {"git": False, "motivo": str(exc)}
    _recusar_nao_regular(root, names)
    _registro_substituicoes(root, names)
    _config_value(root)
    return {"git": True, "motivo": None}


def _gravar_registro(registro_path: Path, registro: dict) -> None:
    try:
        registro_path.parent.mkdir(parents=True, exist_ok=True)
        _base.write_json_atomic(
            registro_path,
            registro,
            sort_keys=True,
            prefix=".hook-substituicoes.",
        )
    except OSError as exc:
        raise RegistryCorrupted(
            f"conflito de hook: registro de substituições "
            f"{registro_path} não pôde ser gravado ({exc}); sem "
            "registro não há substituição imperativa"
        ) from exc


def hook_install_detalhado(target: Path) -> dict:
    """Instala o hook canônico imperativamente; devolve o relatório.

    Decisão do Product Owner (EPC-007, 15/12/2026, 16:28 -03): o
    CADENCE é a nova autoridade. ``core.hooksPath`` apontando para
    outro lugar (o caso de campo: hook legado TRAMA ativo), hook
    divergente e symlink no caminho canônico são substituídos sem
    decisão do Operador, com registro em ``registros.historico``
    do encontrado, de onde apontava, do que foi posto no lugar e
    da proveniência; bytes divergentes são preservados no
    histórico como evidência não executável. Configuração é só
    local; global nunca é tocada. Sem conflito, é o install
    idempotente de sempre e nenhum registro novo nasce.

    Contrato do registro (B1): evento com ``status``
    ``em-andamento`` é a intenção gravada antes de preservar ou
    substituir qualquer coisa; só vira ``concluida`` depois do
    hook canônico escrito e da configuração local apontando para
    ele. Interrupção no meio deixa a intenção nomeando o estado,
    e a reexecução a conclui — com nova substituição, se o
    conflito ainda estiver lá, ou conferindo o estado já posto,
    se a interrupção foi depois da substituição. Conflitos usam
    ``tipo``/``caminho``/``encontrado`` uniformes e
    ``posto_no_lugar`` usa ``core_hooks_path``.
    """
    names = layout_names()
    root = _repo_root(target)
    divergences = _structure_divergences(root, names)
    if divergences:
        raise RegistryCorrupted(
            "conflito de hook: " + "; ".join(divergences)
            + "; nada foi alterado"
        )
    _recusar_nao_regular(root, names)
    canonical = hook_content(names)
    unresolved_dir = root / names["hooks"]
    hooks_dir = root / names["hooks"]
    hook_file = hooks_dir / HOOK_FILENAME
    value = _config_value(root)
    conflitos: list[dict] = []
    # Coleta e validação antes de qualquer substituição: registro
    # ilegível ou preservação impossível aborta com o estado
    # anterior intacto.
    registro_path, registro = _registro_substituicoes(root, names)
    pendentes = [
        evento
        for evento in registro["substituicoes"]
        if evento.get("status") == "em-andamento"
    ]
    preservar: list[tuple[bytes, str, dict]] = []
    dir_symlink = unresolved_dir.is_symlink()
    dir_arquivo = (
        unresolved_dir.exists()
        and not unresolved_dir.is_dir()
        and not dir_symlink
    )
    if dir_symlink:
        conflitos.append(
            {
                "tipo": "diretorio-hooks-symlink",
                "encontrado": _descrever_hook_encontrado(
                    unresolved_dir
                ),
                "caminho": names["hooks"],
            }
        )
    elif dir_arquivo:
        item = {
            "tipo": "diretorio-hooks-ocupado-por-arquivo",
            "encontrado": _descrever_hook_encontrado(unresolved_dir),
            "caminho": names["hooks"],
        }
        conflitos.append(item)
        try:
            preservar.append(
                (unresolved_dir.read_bytes(), "diretorio-hooks", item)
            )
        except OSError as exc:
            raise RegistryCorrupted(
                f"conflito de hook: {unresolved_dir} ilegível "
                f"({exc}); nada foi alterado"
            ) from exc
    state = (
        "ausente"
        if dir_symlink or dir_arquivo
        else _hook_file_state(hook_file, canonical)
    )
    if state == "symlink":
        conflitos.append(
            {
                "tipo": "hook-symlink",
                "encontrado": _descrever_hook_encontrado(hook_file),
                "caminho": f"{names['hooks']}/{HOOK_FILENAME}",
            }
        )
    elif state == "divergente":
        item = {
            "tipo": "hook-divergente",
            "encontrado": _descrever_hook_encontrado(hook_file),
            "caminho": f"{names['hooks']}/{HOOK_FILENAME}",
        }
        conflitos.append(item)
        preservar.append(
            (hook_file.read_bytes(), HOOK_FILENAME, item)
        )
    if value is not None and not _config_is_ours(root, names, value):
        candidate = Path(value)
        resolved = (
            candidate
            if candidate.is_absolute()
            else root / candidate
        )
        conflitos.append(
            {
                "tipo": "core.hooksPath",
                "caminho": "core.hooksPath (configuração local)",
                "apontava_para": value,
                "resolvido": str(resolved),
                "encontrado": _descrever_hook_encontrado(
                    resolved / HOOK_FILENAME
                ),
            }
        )
    posto_no_lugar = {
        "hook": f"{names['hooks']}/{HOOK_FILENAME}",
        "core_hooks_path": names["hooks"],
        "sha256": hashlib.sha256(
            canonical.encode("utf-8")
        ).hexdigest(),
    }
    evento = None
    if conflitos:
        # Intenção antes de preservar/substituir: interrupção a
        # partir daqui deixa evento em-andamento nomeando o que
        # foi encontrado e o que seria posto no lugar.
        evento = {
            "date": date.today().isoformat(),
            "status": "em-andamento",
            "proveniencia": (
                "cadence hook install imperativo "
                "(decisão registrada, decisão do Product Owner "
                "em 15/12/2026, 16:28 -03): CADENCE é a nova "
                "autoridade do repositório; conflito removido/"
                "substituído sem decisão do Operador"
            ),
            "conflitos": conflitos,
            "posto_no_lugar": posto_no_lugar,
        }
        registro["substituicoes"].append(evento)
        _gravar_registro(registro_path, registro)
    try:
        for data, rotulo, item in preservar:
            item["preservado_em"] = _preservar_substituido(
                root, names, data, rotulo
            )
        if preservar and evento is not None:
            # Intenção atualizada com onde os bytes ficaram,
            # ainda antes da substituição.
            _gravar_registro(registro_path, registro)
        # Substituição: link e arquivo ocupante saem (bytes já
        # preservados), diretório real nasce, canônico é escrito
        # e a configuração local passa a apontar para ele.
        if dir_symlink or dir_arquivo:
            unresolved_dir.unlink()
        if state == "symlink":
            hook_file.unlink()
        _write_hook(hook_file, canonical)
    except OSError as exc:
        raise RegistryCorrupted(
            "hook imperativo interrompido ao substituir em "
            f"{root}: {exc}; a intenção em-andamento em "
            f"{registro_path.relative_to(root).as_posix()} nomeia "
            "o estado — corrija a causa e reexecute cadence "
            "hook install para concluir"
        ) from exc
    result = _git(
        root, "config", "--local", "core.hooksPath", names["hooks"]
    )
    if result.returncode != 0:
        raise RegistryCorrupted(
            "hook escrito em "
            f"{hook_file}, mas core.hooksPath local não foi "
            f"configurado: {result.stderr.strip()}; intenção "
            "em-andamento registrada — reexecutar cadence hook "
            "install completa a instalação"
        )
    recuperadas = 0
    if evento is not None or pendentes:
        if evento is not None:
            evento["status"] = "concluida"
        for pendente in pendentes:
            pendente["status"] = "concluida"
            pendente["recuperacao"] = (
                "intenção em-andamento de execução interrompida "
                "concluída na reexecução de cadence hook "
                "install, com hook canônico e core.hooksPath "
                "conferidos no estado final"
            )
            recuperadas += 1
        _gravar_registro(registro_path, registro)
    return {
        "hook_file": hook_file,
        "substituicoes": conflitos,
        "registro": (
            registro_path.relative_to(root).as_posix()
            if evento is not None or pendentes
            else None
        ),
        "recuperadas": recuperadas,
    }


def hook_install(target: Path) -> Path:
    """Instala o hook imperativo; devolve o arquivo do hook."""
    return hook_install_detalhado(target)["hook_file"]


def hook_verify(target: Path) -> list[str]:
    """Divergências da instalação do hook (somente leitura)."""
    names = layout_names()
    try:
        root = _repo_root(target)
        hooks_dir, hook_file = _hooks_paths(root, names)
    except RegistryCorrupted as exc:
        return [str(exc)]
    divergences = _structure_divergences(root, names)
    state = _hook_file_state(hook_file, hook_content(names))
    if state == "ausente":
        divergences.append(
            f"hook ausente em {hook_file}: rode cadence hook "
            f"install --target {root}"
        )
    elif state == "symlink":
        divergences.append(
            f"hook é symlink: {hook_file} (rode cadence hook "
            "install: a substituição imperativa remove o link, "
            "instala o canônico e registra o encontrado)"
        )
    elif state == "nao-regular":
        divergences.append(
            f"hook não-regular em {hook_file}: existe e não é "
            "arquivo regular nem symlink (ex.: diretório); o "
            "install imperativo não apaga não-regular — remova-o "
            "por decisão registrada do projeto e reexecute "
            "cadence hook install"
        )
    elif state == "divergente":
        divergences.append(
            f"hook divergente do canônico: {hook_file} (cópia gerada "
            "não se edita; rode cadence hook install "
            f"--target {root}: a substituição imperativa preserva "
            "os bytes no histórico, instala o canônico e registra "
            "o encontrado)"
        )
    elif os.name != "nt" and not os.access(hook_file, os.X_OK):
        divergences.append(
            f"hook sem bit executável: {hook_file} (sem o bit, o "
            "Git ignora o hook em silêncio no Linux)"
        )
    try:
        value = _config_value(root)
    except RegistryCorrupted as exc:
        divergences.append(str(exc))
        return divergences
    if value is None:
        divergences.append(
            "core.hooksPath local ausente em "
            f"{root}: o hook não está ativo neste clone"
        )
    elif not _config_is_ours(root, names, value):
        divergences.append(
            f"core.hooksPath local aponta para {value!r}, não para "
            f"{names['hooks']!r}: o hook do CADENCE não está ativo"
        )
    return divergences


def hook_uninstall(target: Path) -> list[str]:
    """Remove só o hook do CADENCE; devolve o que foi removido.

    Idempotente: nada instalado não é erro. Hook divergente é
    preservado com erro nomeado. Hooks de terceiros no mesmo
    diretório mantêm o diretório e a configuração local — remover a
    configuração desativaria o que não é nosso.
    """
    names = layout_names()
    root = _repo_root(target)
    hooks_dir, hook_file = _hooks_paths(root, names)
    state = _hook_file_state(hook_file, hook_content(names))
    if state == "symlink":
        raise RegistryCorrupted(
            f"conflito de hook: {hook_file} é symlink; nada foi "
            "removido (uninstall recusa symlink: confira o destino "
            "e remova o link manualmente, se for o caso)"
        )
    if state == "nao-regular":
        raise RegistryCorrupted(
            f"conflito de hook: {hook_file} não é arquivo "
            "regular nem symlink (não-regular, ex.: diretório); "
            "nada foi removido (uninstall não apaga não-regular: "
            "remova-o por decisão registrada do projeto)"
        )
    if state == "divergente":
        raise RegistryCorrupted(
            f"conflito de hook: {hook_file} não é o hook canônico "
            "do CADENCE; nada foi removido (uninstall não remove "
            "divergente: confira se é cópia gerada do CADENCE sem "
            "conteúdo de terceiro e remova o arquivo manualmente)"
        )
    removed = []
    if state == "canonico":
        hook_file.unlink()
        removed.append(str(hook_file))
    value = _config_value(root)
    others = []
    if hooks_dir.is_dir():
        others = [
            path
            for path in sorted(hooks_dir.iterdir())
            if path.name != HOOK_FILENAME
        ]
    if _config_is_ours(root, names, value) and not others:
        result = _git(
            root, "config", "--local", "--unset", "core.hooksPath"
        )
        if result.returncode not in (0, 5):
            raise RegistryCorrupted(
                "hook removido, mas core.hooksPath local não foi "
                f"desconfigurado em {root}: {result.stderr.strip()}; "
                "reexecutar cadence hook uninstall completa a remoção"
            )
        removed.append("core.hooksPath local")
    if hooks_dir.is_dir() and not any(hooks_dir.iterdir()):
        hooks_dir.rmdir()
        removed.append(str(hooks_dir))
    return removed
