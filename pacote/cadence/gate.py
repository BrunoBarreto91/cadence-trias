#!/usr/bin/env python3
"""CADENCE — gate determinístico (EPC-001, FTR-004).

Uso:

    python3 pacote/cadence/gate.py                 # todos os grupos
    python3 pacote/cadence/gate.py --only docs     # só documentos
    python3 pacote/cadence/gate.py --only ids      # só IDs
    python3 pacote/cadence/gate.py --only sync     # só sync
    python3 pacote/cadence/gate.py --only topologia  # só topologia
    python3 pacote/cadence/gate.py --only espelhos  # só espelhos
    python3 pacote/cadence/gate.py --only aceite    # só aceite
    python3 pacote/cadence/gate.py --only perfis    # só perfis impostos
    python3 pacote/cadence/gate.py --only segredos  # só guarda .env
    python3 pacote/cadence/gate.py --target <projeto>  # consumidor externo

Grupos de checks (SPEC-001 § 4.5 e § 4.6; decisão registrada), cada um
num submódulo coeso ao lado deste arquivo (AUD-04, Frente 2b) —
regra e escopo detalhados no docstring de cada submódulo:

    docs — documentos vigentes sem "proposto" em português e sem
        caminho literal fora do registro único de layout
        (``_gate_docs.py``).
    ids  — registros/ids.json válido e nenhum ID afirmado como
        existente sem estar no registro (``_gate_ids.py``).
    sync — verificação de sync --check (hashes e lock), delegada
        à ferramenta (``_gate_sync.py``).
    topologia — Handoffs e Walkthroughs em pastas por Épico, com
        sufixo da Feature e contador que reseta por Feature, e
        Features com um arquivo próprio por FTR em pastas por
        Épico (``_gate_topologia.py``).
    espelhos — identidade do espelho dos papéis do core-team:
        ``.agents/core-team/*.md`` × ``.github/agents/*.md``
        (``_gate_espelhos.py``).
    aceite — aceite exige evidência e decisor (princípio 7):
        decisão, ADR ou Spec ``Accepted``/``Rejected`` sem campo
        Decisor ou Evidência preenchidos é achado
        (``_gate_aceite.py``).
    perfis — os três perfis impostos presentes, preenchidos e
        com o núcleo íntegro contra o original somente leitura
        (``_gate_docs.py``).
    segredos — guarda contra ``.env`` versionado, exceto nome
        exato ``.env.example`` (item 3i do backlog,
        FTR-003-EPC005; ``_gate_docs.py``).

Mapa princípio → verificador (Método, princípio 8;
FTR-007-EPC002, decisão registrada): cada achado e a linha de sucesso
declaram o princípio do grupo — ids é o princípio 6, sync os
princípios 1, 2 e 9 (cópia gerada, hash e lock, conferidos pelo
``sync --check`` delegado), topologia o princípio 5, espelhos o
princípio 1 (fonte única dos papéis) e aceite o princípio 7. O
grupo docs não é verificador de princípio da lista e não recebe
rótulo; perfis e segredos são verificadores executáveis de
regra do produto (princípio 8). O mapa completo, com comando, conferência, exit code e
evidência por princípio, vive no Método (princípio 8) e no guia.

Com ``--target <projeto>`` (QA-06a, EPC-003) o gate audita um
consumidor externo instalado, a partir do repo do método: o layout
é o da fonte (como no ``layout_names`` da ferramenta — a cópia do
consumidor é conferida pelo grupo sync) e os grupos aplicáveis ao
alvo são ids, sync, topologia, aceite, perfis e segredos, sobre
os ``registros/`` e
a instância do consumidor. Os grupos docs e espelhos só fazem
sentido no repo do método — docs audita os documentos vigentes do
pacote e espelhos a governança ``.agents/`` × ``.github/``, que o
consumidor não recebe — e são declarados como ignorados na saída,
nunca pulados em silêncio; pedi-los explicitamente com ``--only``
junto de ``--target`` é erro de uso (exit 2), porque nada seria
auditado. Alvo inválido (inexistente, não é diretório, symlink, ou
sem o registro de IDs instalado) falha fechado com achado, sem
auditar grupo nenhum.

A base comum dos grupos (exceção, wrappers sobre a fonte única,
coleta de ``.md`` sem seguir symlinks) vive em ``_gate_base.py``.
Este arquivo é só o orquestrador: CLI, seleção de grupos
(``--only``), ordem dos achados e reexports dos nomes que o gate
já expunha.

Exit codes:
    0 — todos os grupos selecionados passaram, sem achados.
    1 — ao menos um achado; a lista de achados é impressa (evidência
        reproduzível).
    2 — erro de uso (argumentos inválidos).

Segurança (auditoria da EPC-001):
o caminho do registro (``registros.ids``) é resolvido e contido na
raiz (ver ``resolve_contained``), como na ferramenta; os demais
caminhos do gate são constantes fixas nos submódulos (DOCS_FILES,
DOCS_DIRS, CORE_TEAM_DIR, GITHUB_AGENTS_DIR, ``registros/``,
``pacote/cadence/cadence.py``) — os dois diretórios do espelho são
governança deste repositório, não conteúdo do método, e por isso
não entram no layout instalado. Symlinks nunca são seguidos nem
lidos: um .md symlinkado é ignorado e vira achado (ver
``collect_md_files``) — o gate só lê, então a severidade é Baixa,
mas o veredito não pode ser decidido por conteúdo fora do repo. O
grupo sync delega a ``sync --check`` via subprocess com lista de
argumentos fixa e sem shell: não há injeção.

Stdlib apenas (argparse, importlib, sys, pathlib). O schema de
IDs/registro/layout e as primitivas de caminho/hash têm fonte
única em ``_schema.py`` e ``_primitivas.py``, ao lado deste
arquivo (AUD-04); o gate os consome e reexporta os nomes que já
expunha.
Caminhos vêm do registro único de layout (pacote/metodo/layout.json,
princípio 3): os nomes lógicos usados são ``registros.ids`` e
``lock`` — nenhum caminho é escrito à mão fora do layout, exceto a
âncora de bootstrap do próprio layout (ver LAYOUT_RELATIVE).
"""

import argparse
import importlib.util
import sys
from pathlib import Path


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


_gate_base = _load_sibling("_gate_base")
_gate_docs = _load_sibling("_gate_docs")
_gate_ids = _load_sibling("_gate_ids")
_gate_topologia = _load_sibling("_gate_topologia")
_gate_sync = _load_sibling("_gate_sync")
_gate_espelhos = _load_sibling("_gate_espelhos")
_gate_aceite = _load_sibling("_gate_aceite")

_schema = _gate_base.schema
_primitivas = _gate_base.primitivas

# Fonte única (AUD-04, Frente 2a): schema de IDs/registro/layout em
# _schema.py, primitivas de caminho/hash em _primitivas.py — o gate
# não duplica mais a ferramenta. Os nomes abaixo são reexports com a
# mesma semântica de antes da extração; em particular, ID_PATTERN
# continua sendo o padrão de busca sem âncoras (find_ids) e
# ID_FULL_PATTERN o ancorado, como eram aqui.
VALID_TYPES = _schema.VALID_TYPES
ID_PATTERN = _schema.ID_SEARCH_PATTERN
ID_FULL_PATTERN = _schema.ID_PATTERN
SPEC_EPIC_PATTERN = _schema.SPEC_EPIC_PATTERN
REGISTRY_VERSION = _schema.REGISTRY_VERSION
LEGACY_BARE_IDS = _schema.LEGACY_BARE_IDS
LEGACY_EPIC_NUM = _schema.LEGACY_EPIC_NUM
LAYOUT_RELATIVE = _schema.LAYOUT_RELATIVE
parse_id = _schema.parse_id
find_ids = _schema.find_ids
full_id = _schema.full_id
is_registered = _schema.is_registered
expected_spec_id = _schema.expected_spec_id
repo_root = _primitivas.repo_root
hash_file = _primitivas.hash_file

# Reexports dos submódulos (AUD-04, Frente 2b): quem importava do
# gate continua importando daqui, com a mesma semântica — a
# implementação mudou de arquivo, não de contrato.
PROPOSTO_PATTERN = _gate_docs.PROPOSTO_PATTERN
PATH_PATTERN = _gate_docs.PATH_PATTERN
LAYOUT_FILE = _gate_docs.LAYOUT_FILE
DOCS_DIRS = _gate_docs.DOCS_DIRS
DOCS_FILES = _gate_docs.DOCS_FILES
CORE_TEAM_DIR = _gate_espelhos.CORE_TEAM_DIR
GITHUB_AGENTS_DIR = _gate_espelhos.GITHUB_AGENTS_DIR
MIRROR_EXCLUSIONS = _gate_espelhos.MIRROR_EXCLUSIONS
GateError = _gate_base.GateError
load_layout = _gate_base.load_layout
layout_values = _gate_base.layout_values
resolve_contained = _gate_base.resolve_contained
ids_path = _gate_base.ids_path
load_registry = _gate_base.load_registry
collect_md_files = _gate_base.collect_md_files
docs_files = _gate_docs.docs_files
is_readme_tree_block = _gate_docs.is_readme_tree_block
check_docs = _gate_docs.check_docs
check_ids = _gate_ids.check_ids
RECORD_PATTERN = _gate_topologia.RECORD_PATTERN
FEATURE_PATTERN = _gate_topologia.FEATURE_PATTERN
FEATURE_SPEC_FIELD = _gate_topologia.FEATURE_SPEC_FIELD
check_features = _gate_topologia.check_features
check_topologia = _gate_topologia.check_topologia
check_sync = _gate_sync.check_sync
_mirror_files = _gate_espelhos._mirror_files
check_espelhos = _gate_espelhos.check_espelhos
check_aceite = _gate_aceite.check_aceite
check_perfis = _gate_docs.check_perfis
check_segredos = _gate_docs.check_segredos

CHECKS = (
    ("docs", check_docs),
    ("ids", check_ids),
    ("sync", check_sync),
    ("topologia", check_topologia),
    ("espelhos", check_espelhos),
    ("aceite", check_aceite),
    ("perfis", check_perfis),
    ("segredos", check_segredos),
)

# Princípio do Método que cada grupo verifica (princípio 8,
# FTR-007-EPC002): o achado e a linha de sucesso declaram o
# princípio, para a saída ser evidência legível do mapa. ``docs``
# não é verificador de princípio da lista (1, 2, 5, 6, 7, 9) e
# fica sem rótulo.
PRINCIPLE_LABELS = {
    "ids": "princípio 6",
    "sync": "princípios 1, 2 e 9",
    "topologia": "princípio 5",
    "espelhos": "princípio 1",
    "aceite": "princípio 7",
    "perfis": "princípio 8",
    "segredos": "princípio 8",
}


def group_label(name: str) -> str:
    """Nome do grupo com o princípio que ele verifica, se houver."""
    label = PRINCIPLE_LABELS.get(name)
    return f"{name} ({label})" if label else name


def _tagged(name: str, findings: list[str]) -> list[str]:
    """Achados do grupo com o princípio declarado no prefixo.

    O achado nasce ``"<grupo>: ..."`` no submódulo; aqui o prefixo
    vira ``"<grupo> (<princípio>): ..."`` sem tocar no restante da
    evidência. Achado sem o prefixo esperado ganha o rótulo na
    frente, nunca silêncio.
    """
    label = PRINCIPLE_LABELS.get(name)
    if not label:
        return findings
    prefix = f"{name}: "
    tagged = []
    for finding in findings:
        if finding.startswith(prefix):
            tagged.append(
                f"{name} ({label}): {finding[len(prefix):]}"
            )
        else:
            tagged.append(f"{name} ({label}): {finding}")
    return tagged


# Grupos que só fazem sentido no repo do método e, com --target,
# são declarados como ignorados (ver docstring do módulo): docs
# audita os documentos vigentes do pacote; espelhos, a governança
# .agents/ x .github/ que o consumidor não recebe.
TARGET_SKIPPED = {
    "docs": "documentos vigentes do pacote, só no repo do método",
    "espelhos": "governança .agents/ x .github/, só no repo do método",
}
TARGET_GROUPS = tuple(
    name for name, _ in CHECKS if name not in TARGET_SKIPPED
)


def _target_findings(target: Path, layout) -> list[str]:
    """Alvo inválido vira achado (fail-closed), sem auditar nada.

    Inválido: symlink (nunca seguido, como no resto do gate),
    inexistente, não é diretório, ou sem o registro de IDs
    instalado no caminho do layout — sem registro não há
    consumidor CADENCE a auditar, e grupo que encontra nada não
    pode passar em silêncio.
    """
    if target.is_symlink():
        return [
            f"gate: alvo inválido: {target} é um symlink "
            "(não seguido pelo gate)"
        ]
    if not target.exists():
        return [f"gate: alvo inválido: {target} não existe"]
    if not target.is_dir():
        return [f"gate: alvo inválido: {target} não é um diretório"]
    try:
        registry = ids_path(target.resolve(), layout)
    except GateError as exc:
        return [f"gate: alvo inválido: {exc}"]
    if registry.is_symlink() or not registry.is_file():
        return [
            "gate: alvo inválido: registro de IDs não encontrado "
            f"em {registry} (consumidor não instalado?)"
        ]
    return []


def run(
    selected: tuple[str, ...],
    root: Path,
    target: Path | None = None,
) -> list[str]:
    """Roda os grupos selecionados; devolve a lista de achados.

    Sem ``target``, audita ``root`` (repo do método). Com
    ``target``, audita o consumidor externo: layout da fonte,
    grupos aplicáveis ao alvo (``TARGET_GROUPS``) sobre a raiz do
    alvo, sync delegado com ``--target`` e os grupos do método
    ignorados — declarados por quem chama, nunca em silêncio.
    """
    findings = []
    try:
        layout = load_layout(root)
    except GateError as exc:
        return [f"gate: {exc}"]
    audit_root = root
    if target is not None:
        invalid = _target_findings(target, layout)
        if invalid:
            return invalid
        audit_root = target.resolve()
    for name, func in CHECKS:
        if name not in selected:
            continue
        if target is not None and name in TARGET_SKIPPED:
            continue
        if name == "sync":
            group_findings = func(
                root, target=audit_root if target else None
            )
        elif name == "perfis":
            group_findings = func(
                audit_root, layout, programa=target is None
            )
        elif name == "espelhos":
            group_findings = func(root)
        else:
            group_findings = func(audit_root, layout)
        findings.extend(_tagged(name, group_findings))
    return findings


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="gate",
        description="Gate determinístico do CADENCE (EPC-001, FTR-004).",
    )
    parser.add_argument(
        "--only",
        default=None,
        choices=[name for name, _ in CHECKS],
        help="roda só um grupo de checks: docs, ids, sync, "
        "topologia, espelhos, aceite, perfis ou segredos",
    )
    parser.add_argument(
        "--target",
        default=None,
        help="audita um consumidor externo instalado neste "
        "diretório (grupos ids, sync, topologia, aceite, "
        "perfis e segredos; docs e "
        "espelhos são do repo do método e são declarados como "
        "ignorados)",
    )
    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    target = Path(args.target).expanduser() if args.target else None
    root = repo_root()
    if target is None and not (
        root / "pacote" / "metodo" / "layout.json"
    ).is_file() and (
        root / "instancia" / "metodo" / "layout.json"
    ).is_file():
        # Rodando da ferramenta instalada no cliente (EPC-007):
        # o projeto auditado é a própria raiz instalada, com os
        # grupos do consumidor — docs e espelhos são do repo do
        # método e são declarados como ignorados, como no
        # --target explícito. Sem pasta externa do pacote.
        target = root
    if target is not None and args.only in TARGET_SKIPPED:
        parser.error(
            f"grupo {args.only} não se aplica a consumidor externo "
            f"(--target): {TARGET_SKIPPED[args.only]}; grupos "
            f"aplicáveis ao alvo: {', '.join(TARGET_GROUPS)}"
        )
    selected = (args.only,) if args.only else tuple(
        name for name, _ in CHECKS
    )
    findings = run(selected, root, target=target)
    audited = [
        name
        for name in selected
        if target is None or name not in TARGET_SKIPPED
    ]
    labels = ", ".join(group_label(name) for name in audited)
    suffix = ""
    if target is not None:
        skipped = ", ".join(
            name for name in selected if name in TARGET_SKIPPED
        )
        suffix = f"; alvo {target}"
        if skipped:
            suffix += (
                f"; ignorados no alvo: {skipped} "
                "(só fazem sentido no repo do método)"
            )
    if findings:
        for finding in findings:
            print(finding)
        print(
            f"gate: FALHOU ({len(findings)} achado(s) em {labels}"
            f"{suffix})"
        )
        return 1
    print(
        f"gate: ok ({labels}: 0 achados{suffix})"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
