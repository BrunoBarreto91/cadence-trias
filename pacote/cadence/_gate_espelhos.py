"""CADENCE — grupo ``espelhos`` do gate (AUD-04, Frente 2b).

Identidade do espelho dos papéis do core-team:
``.agents/core-team/*.md`` × ``.github/agents/*.md``, arquivo a
arquivo, por hash. O espelho é por desenho (cada plataforma lê o
papel no seu caminho); o que este grupo impede é o drift
silencioso entre as cópias. O espelho instância × pacote não vive
aqui: ele é invariante do instalador e é verificado pelo
``sync --check`` (grupo sync), que conhece o ``--target``. O dos
papéis é governança deste repositório — ``.agents/`` e
``.github/`` não são instalados nos consumidores —, por isso vive
no gate, não no sync.

Escopo: só os ``*.md`` de papel no topo de
``.agents/core-team/`` têm espelho em ``.github/agents/``.
Exclusões legítimas, declaradas em MIRROR_EXCLUSIONS:
``README.md`` (índice do time) e ``PROTOCOLO-COMUM.md`` (regras
comuns, lidas no caminho do core-team) não são papéis e não têm
espelho. As skills em ``.agents/core-team/skills/`` também não
têm espelho e ficam fora: a comparação é só do topo dos dois
diretórios, nunca recursiva. Um ``*.md`` novo no topo do core-team
sem espelho — ou um órfão em ``.github/agents/`` — é achado:
papel novo nasce com espelho ou com exclusão declarada, nunca em
silêncio. Diretório do espelho ausente também é achado
(fail-closed): pular o grupo em silêncio esconderia justamente o
drift que ele existe para pegar. O hash é o mesmo do lock
(SHA-256 sobre o conteúdo com quebras de linha normalizadas para
LF, ver ``_primitivas.hash_file``): com ``eol=lf`` no
``.gitattributes``, é identidade byte a byte no repositório.

Stdlib apenas. A base comum (hash) vive em ``_gate_base.py``.
"""

import importlib.util
import sys
from pathlib import Path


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

# Espelho dos papéis do core-team, relativos à raiz do repositório.
# Constantes fixas: são governança deste repositório, não conteúdo
# instalado do método, e não entram no layout.
CORE_TEAM_DIR = ".agents/core-team"
GITHUB_AGENTS_DIR = ".github/agents"
# Arquivos do topo do core-team sem espelho, por desenho: não são
# papéis. README.md é o índice do time; PROTOCOLO-COMUM.md são as
# regras comuns, lidas no caminho do core-team. Qualquer outro *.md
# no topo exige espelho em .github/agents/ (ver check_espelhos).
MIRROR_EXCLUSIONS = frozenset({"README.md", "PROTOCOLO-COMUM.md"})


def _mirror_files(root: Path, relative_dir: str, findings: list[str]):
    """Mapa nome -> hash dos ``*.md`` do topo de ``relative_dir``.

    Devolve None (com achado registrado) se o diretório está ausente
    ou é symlink: sem os dois lados não há espelho a provar, e pular
    em silêncio esconderia o drift. Symlink ou entrada não regular
    ``*.md`` nunca é lida e vira achado, como em
    ``_gate_base.collect_md_files``. Subdiretórios ficam fora — em
    particular ``skills/``, que não tem espelho por desenho.
    """
    base = root / relative_dir
    if base.is_symlink():
        findings.append(
            f"espelhos: {relative_dir}: symlink ignorado "
            "(não lido pelo gate)"
        )
        return None
    if not base.is_dir():
        findings.append(
            f"espelhos: diretório do espelho ausente: {relative_dir}"
        )
        return None
    files = {}
    for path in sorted(base.iterdir()):
        if not path.name.endswith(".md"):
            continue
        if path.is_symlink():
            findings.append(
                f"espelhos: {relative_dir}/{path.name}: symlink "
                "ignorado (não lido pelo gate)"
            )
        elif path.is_file():
            files[path.name] = _base.hash_file(path)
        else:
            findings.append(
                f"espelhos: {relative_dir}/{path.name}: não é "
                "arquivo regular — ignorado (não lido pelo gate)"
            )
    return files


def _divergence_findings(
    roles: dict[str, str], github_agents: dict[str, str]
) -> list[str]:
    """Divergências do par de espelhos, nome a nome, em ordem.

    Função pura sobre os mapas nome -> hash: presente num lado e
    ausente no outro é divergência, assim como conteúdo divergente.
    Cada achado nomeia o arquivo e os dois caminhos do par.
    """
    findings = []
    for name in sorted(set(roles) | set(github_agents)):
        if name not in github_agents:
            findings.append(
                f"espelhos: {CORE_TEAM_DIR}/{name} sem espelho em "
                f"{GITHUB_AGENTS_DIR}/{name} "
                f"(arquivo ausente em {GITHUB_AGENTS_DIR}/)"
            )
        elif name not in roles:
            if name in MIRROR_EXCLUSIONS:
                findings.append(
                    f"espelhos: {GITHUB_AGENTS_DIR}/{name} sem papel "
                    f"correspondente em {CORE_TEAM_DIR}/{name} "
                    f"({name} é exclusão declarada do espelho)"
                )
            else:
                findings.append(
                    f"espelhos: {GITHUB_AGENTS_DIR}/{name} sem "
                    f"correspondente em {CORE_TEAM_DIR}/{name} "
                    f"(arquivo ausente em {CORE_TEAM_DIR}/)"
                )
        elif roles[name] != github_agents[name]:
            findings.append(
                f"espelhos: {CORE_TEAM_DIR}/{name} != "
                f"{GITHUB_AGENTS_DIR}/{name} "
                f"(hash {roles[name]} != {github_agents[name]})"
            )
    return findings


def check_espelhos(root: Path) -> list[str]:
    """Identidade do espelho dos papéis: core-team × .github/agents.

    Regra e escopo no docstring do módulo. As únicas ausências
    legítimas são as exclusões declaradas (MIRROR_EXCLUSIONS) e as
    skills, que vivem em subdiretório e não têm espelho.
    """
    findings: list[str] = []
    core_team = _mirror_files(root, CORE_TEAM_DIR, findings)
    github_agents = _mirror_files(root, GITHUB_AGENTS_DIR, findings)
    if core_team is None or github_agents is None:
        return findings
    roles = {
        name: digest
        for name, digest in core_team.items()
        if name not in MIRROR_EXCLUSIONS
    }
    findings.extend(_divergence_findings(roles, github_agents))
    return findings
