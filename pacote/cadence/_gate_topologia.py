"""CADENCE — grupo ``topologia`` do gate (AUD-04, Frente 2b).

Handoffs e Walkthroughs em pastas por Épico, com sufixo da Feature
e contador que reseta por Feature, e Features com um arquivo
próprio por FTR em pastas por Épico. Handoff e Walkthrough não
estão no registro de IDs: o número deles é convenção de nome de
arquivo, validada aqui — não pelo grupo ids. A sequência 001..NNN
por Feature, sem lacuna, é exigida (decisão registrada). A Feature é
um arquivo por FTR registrada em registros.ids, sem FTR órfã e sem
arquivo sem ID, com o vínculo com a Spec do Épico validado no
campo Spec do arquivo (decisão registrada, retrabalho C1 — decisão do
Product Owner de 10/12/2026, 21:09 -03).

Escopo: Handoff e Walkthrough vivem em
``registros.handoffs_por_epico`` e
``registros.walkthroughs_por_epico`` — uma pasta por Épico
(``registros/handoffs/EPC-NNN/``), com sufixo da Feature
(``Handoff-NNN-FTR-NNN-EPCNNN.md``) e contador que reseta por
Feature: o primeiro registro da Feature é 001, o segundo 002, e a
Feature seguinte recomeça em 001 (decisão registrada). O número não é
alocado pela ferramenta e não está em registros/ids.json; o grupo
ids já valida o sufixo FTR no nome do arquivo, e este grupo valida
pasta, padrão de nome e a sequência 001..NNN por Feature, sem
lacuna. O mesmo número em Features distintas da mesma pasta é
válido — é o reset.

Feature vive em ``registros.features_por_epico`` — uma pasta por
Épico (``registros/features/EPC-NNN/``), um arquivo por FTR
(``FTR-NNN-EPCNNN.md``): a pasta salva só features, não duplica a
Spec, e dá o contexto de qual Spec a Feature pertence
(decisão registrada, retrabalho C1). Este grupo valida pasta, padrão
de nome, a sequência 001..NNN por Épico sem lacuna, um arquivo por
FTR registrada em registros/ids.json (sem FTR órfã e sem arquivo
sem ID) e o vínculo com a Spec do Épico (campo Spec do arquivo).
A unicidade do arquivo da Feature vem do nome: dois arquivos
distintos não podem ter o mesmo ID — teriam o mesmo nome — por
isso não há checagem de duplicata; o achado é a lacuna, a órfã ou
o arquivo sem ID.

Stdlib apenas. A base comum (registro, contenção, coleta sem
symlink) vive em ``_gate_base.py``.
"""

import importlib.util
import re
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

# Nome de Handoff/Walkthrough: tipo, número do registro, Feature com
# sufixo do Épico. Grupos: (1) tipo, (2) número do registro,
# (3) número da Feature, (4) número do Épico. Número com três
# dígitos ou mais, como no schema de IDs (``\d{3,}``): o padrão
# exato ``\d{3}`` divergia do schema e tornaria invisível a este
# grupo qualquer numeração acima de 999 (item 4f do backlog,
# FTR-003-EPC005).
RECORD_PATTERN = re.compile(
    r"^(Handoff|Walkthrough)-(\d{3,})-FTR-(\d{3,})-EPC(\d{3,})\.md$"
)

# Nome do registro de Feature: ID com sufixo do Épico. Grupos:
# (1) número da Feature, (2) número do Épico. ``\d{3,}`` como no
# schema (item 4f, FTR-003-EPC005).
FEATURE_PATTERN = re.compile(r"^FTR-(\d{3,})-EPC(\d{3,})\.md$")

# Campo Spec do registro de Feature: linha de tabela "| Spec | ID |".
FEATURE_SPEC_FIELD = re.compile(r"^\|\s*Spec\s*\|\s*(.+?)\s*\|")


def _registros_section(layout: dict[str, Any]) -> dict[str, Any] | None:
    """Seção ``registros`` do layout, ou None se ausente/inválida."""
    registros = layout.get("registros")
    return registros if isinstance(registros, dict) else None


def _missing_logical_names(
    registros: dict[str, Any], keys: tuple[str, ...]
) -> list[str]:
    """Achados dos nomes lógicos ``registros.<key>`` ausentes, em ordem."""
    findings = []
    for key in keys:
        relative = registros.get(key)
        if not isinstance(relative, str) or not relative:
            findings.append(
                "topologia: layout.json sem o nome lógico "
                f"'registros.{key}'"
            )
    return findings


def _sequence_gap(numbers: list[int]) -> str | None:
    """Números encontrados se a sequência 001..NNN tem lacuna.

    Devolve a lista formatada (``001, 003``) quando a sequência
    ordenada não é exatamente ``1..len(numbers)``; None quando está
    completa. Função pura: quem chama monta a mensagem do grupo.
    """
    ordered = sorted(numbers)
    if ordered == list(range(1, len(ordered) + 1)):
        return None
    return ", ".join(f"{n:03d}" for n in ordered)


def _expected_features(
    registry: dict[str, Any],
) -> dict[tuple[str, str], str]:
    """FTRs registradas: (Épico, Feature) -> ID exibido.

    ID nu congelado da EPC-001 vale como FTR-NNN-EPC001; ID nu fora
    do congelamento não espera arquivo (o grupo ids o rejeita no
    registro). FTR histórica adotada na instalação não espera
    arquivo vigente: o arquivo dela está no histórico.
    """
    expected: dict[tuple[str, str], str] = {}
    for identifier in sorted(registry.get("ids", {})):
        entry = registry["ids"][identifier]
        if isinstance(entry, dict) and entry.get("historical") is True:
            # Feature pré-existente adotada como histórico vive em
            # registros.historico, não na topologia vigente; ela
            # ocupa o número para a alocação não sobrepor, sem
            # esperar arquivo vigente (decisão registrada).
            continue
        parsed = _base.parse_id(identifier)
        if parsed is None or parsed[0] != "FTR":
            continue
        _type, number, epic_num = parsed
        if epic_num is None:
            if identifier not in _base.LEGACY_BARE_IDS:
                continue
            epic_num = _base.LEGACY_EPIC_NUM
        expected[(epic_num, number)] = f"FTR-{number}-EPC{epic_num}"
    return expected


def _scan_feature_files(
    root: Path, base: Path, relative: str, files: list[Path]
) -> tuple[dict[tuple[str, str], Path], dict[str, list[int]], list[str]]:
    """Arquivos de Feature encontrados: mapa, sequências e achados.

    Arquivo fora do padrão de nome ou fora da pasta do Épico vira
    achado e não entra no mapa nem na sequência, como sempre.
    """
    found: dict[tuple[str, str], Path] = {}
    sequences: dict[str, list[int]] = {}
    findings = []
    for path in files:
        file_relative = path.relative_to(root).as_posix()
        parts = path.relative_to(base).parts
        match = FEATURE_PATTERN.match(path.name)
        if match is None:
            findings.append(
                f"topologia: {file_relative}: nome fora do "
                "padrão FTR-NNN-EPCNNN"
            )
            continue
        ftr_num, epic_num = match.groups()
        epic_dir = f"EPC-{epic_num}"
        if len(parts) != 2 or parts[0] != epic_dir:
            findings.append(
                f"topologia: {file_relative}: fora da pasta do "
                f"Épico (esperado {relative}/{epic_dir}/)"
            )
            continue
        found[(epic_num, ftr_num)] = path
        sequences.setdefault(epic_num, []).append(int(ftr_num))
    return found, sequences, findings


def _feature_sequence_findings(
    relative: str, sequences: dict[str, list[int]]
) -> list[str]:
    """Lacunas na sequência 001..NNN de Features, por Épico."""
    findings = []
    for epic_num, numbers in sorted(sequences.items()):
        gap = _sequence_gap(numbers)
        if gap is None:
            continue
        findings.append(
            f"topologia: {relative}/EPC-{epic_num}: sequência "
            f"incompleta de Features (esperado "
            f"001..{len(numbers):03d}, encontrado {gap})"
        )
    return findings


def _feature_registry_crossings(
    root: Path,
    relative: str,
    found: dict[tuple[str, str], Path],
    expected: dict[tuple[str, str], str],
) -> list[str]:
    """FTR registrada sem arquivo, depois arquivo sem ID registrado."""
    findings = []
    for key, display in sorted(expected.items()):
        epic_num, _ftr_num = key
        if key not in found:
            findings.append(
                f"topologia: {display} registrada em "
                f"registros/ids.json sem arquivo em "
                f"{relative}/EPC-{epic_num}/"
            )
    for key, path in sorted(found.items()):
        if key in expected:
            continue
        file_relative = path.relative_to(root).as_posix()
        findings.append(
            f"topologia: {file_relative}: arquivo sem ID "
            "correspondente em registros/ids.json"
        )
    return findings


def _spec_link_findings(
    root: Path,
    found: dict[tuple[str, str], Path],
    expected: dict[tuple[str, str], str],
    registered: set[str],
) -> list[str]:
    """Vínculo com a Spec do Épico, pelo campo Spec do arquivo.

    O campo Spec tem de ser a Spec daquele Épico, registrada em
    registros/ids.json. Só arquivos com ID correspondente entram.
    """
    findings = []
    for (epic_num, _ftr_num), path in sorted(found.items()):
        if (epic_num, _ftr_num) not in expected:
            continue
        file_relative = path.relative_to(root).as_posix()
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            findings.append(
                f"topologia: {file_relative}: UTF-8 inválido, "
                f"registro ilegível ({exc})"
            )
            continue
        except OSError as exc:
            findings.append(
                f"topologia: {file_relative}: ilegível ({exc})"
            )
            continue
        spec_ids = []
        for line in text.splitlines():
            field = FEATURE_SPEC_FIELD.match(line)
            if field is None:
                continue
            spec_ids.extend(_base.find_ids(field.group(1)))
        expected_spec = _base.expected_spec_id(epic_num, registered)
        if not spec_ids:
            findings.append(
                f"topologia: {file_relative}: sem campo Spec"
            )
        elif spec_ids[0] != expected_spec:
            findings.append(
                f"topologia: {file_relative}: campo Spec "
                f"{spec_ids[0]} — esperado {expected_spec}"
            )
        elif not _base.is_registered(spec_ids[0], registered):
            findings.append(
                f"topologia: {file_relative}: Spec {spec_ids[0]} "
                "citada no campo Spec, ausente em registros/ids.json"
            )
    return findings


def check_features(
    root: Path, layout: dict[str, Any], registry: dict[str, Any]
) -> list[str]:
    """Features: um arquivo por FTR registrada, na pasta do Épico.

    Regra e escopo no docstring do módulo. A ordem dos achados é a
    de sempre: layout, diretório, ignorados, nome/pasta, sequência,
    órfãs/sem ID e vínculo com a Spec.
    """
    registros = _registros_section(layout)
    if registros is None:
        return ["topologia: layout.json sem a seção 'registros'"]
    findings = _missing_logical_names(
        registros, ("features", "features_por_epico")
    )
    if findings:
        return findings
    relative = registros["features"]
    try:
        base = _base.resolve_contained(
            root, relative, what="registros.features"
        )
    except _base.GateError as exc:
        return [f"topologia: {exc}"]
    if not base.is_dir():
        return [f"topologia: diretório ausente: {relative}"]
    files, skipped = _base.collect_md_files(base)
    findings = _base.skipped_findings(root, skipped, "topologia")
    expected = _expected_features(registry)
    found, sequences, scan_findings = _scan_feature_files(
        root, base, relative, files
    )
    findings.extend(scan_findings)
    findings.extend(_feature_sequence_findings(relative, sequences))
    findings.extend(
        _feature_registry_crossings(root, relative, found, expected)
    )
    registered = set(registry.get("ids", {}))
    findings.extend(
        _spec_link_findings(root, found, expected, registered)
    )
    return findings


def _scan_record_files(
    root: Path, base: Path, relative: str, files: list[Path]
) -> tuple[dict[tuple[str, str, str], list[int]], list[str]]:
    """Sequências de Handoff/Walkthrough por (Épico, tipo, Feature).

    Arquivo fora do padrão de nome ou fora da pasta do Épico vira
    achado e não entra na sequência, como sempre.
    """
    sequences: dict[tuple[str, str, str], list[int]] = {}
    findings = []
    for path in files:
        file_relative = path.relative_to(root).as_posix()
        parts = path.relative_to(base).parts
        match = RECORD_PATTERN.match(path.name)
        if match is None:
            findings.append(
                f"topologia: {file_relative}: nome fora do "
                "padrão Handoff-NNN-FTR-NNN-EPCNNN ou "
                "Walkthrough-NNN-FTR-NNN-EPCNNN"
            )
            continue
        kind, number, ftr_num, epic_num = match.groups()
        epic_dir = f"EPC-{epic_num}"
        if len(parts) != 2 or parts[0] != epic_dir:
            findings.append(
                f"topologia: {file_relative}: fora da pasta do "
                f"Épico (esperado {relative}/{epic_dir}/)"
            )
            continue
        sequences.setdefault((epic_dir, kind, ftr_num), []).append(
            int(number)
        )
    return sequences, findings


def _record_sequence_findings(
    relative: str,
    sequences: dict[tuple[str, str, str], list[int]],
) -> list[str]:
    """Lacunas na sequência 001..NNN por Feature, por tipo e Épico."""
    findings = []
    for (epic_dir, kind, ftr_num), numbers in sorted(sequences.items()):
        gap = _sequence_gap(numbers)
        if gap is None:
            continue
        findings.append(
            f"topologia: {relative}/{epic_dir}: sequência "
            f"incompleta de {kind} na Feature FTR-{ftr_num} "
            f"(esperado 001..{len(numbers):03d}, encontrado {gap})"
        )
    return findings


def _check_record_base(root: Path, key: str, relative: str) -> list[str]:
    """Uma base de Handoffs ou Walkthroughs: pasta, nome e sequência."""
    try:
        base = _base.resolve_contained(
            root, relative, what=f"registros.{key}"
        )
    except _base.GateError as exc:
        return [f"topologia: {exc}"]
    if not base.is_dir():
        return [f"topologia: diretório ausente: {relative}"]
    files, skipped = _base.collect_md_files(base)
    findings = _base.skipped_findings(root, skipped, "topologia")
    sequences, scan_findings = _scan_record_files(
        root, base, relative, files
    )
    findings.extend(scan_findings)
    findings.extend(_record_sequence_findings(relative, sequences))
    return findings


def check_topologia(root: Path, layout: dict[str, Any]) -> list[str]:
    """Handoffs e Walkthroughs em pastas por Épico, sequência por Feature.

    Regra e escopo no docstring do módulo. As Features são
    validadas por ``check_features``, no mesmo grupo, depois das
    duas bases de registros. A ordem dos achados é a de sempre:
    layout, handoffs, walkthroughs, registro e Features.
    """
    registros = _registros_section(layout)
    if registros is None:
        return ["topologia: layout.json sem a seção 'registros'"]
    findings = []
    bases = {}
    for key in ("handoffs", "walkthroughs"):
        relative = registros.get(key)
        if not isinstance(relative, str) or not relative:
            findings.append(
                "topologia: layout.json sem o nome lógico "
                f"'registros.{key}'"
            )
        else:
            bases[key] = relative
    findings.extend(
        _missing_logical_names(
            registros, ("handoffs_por_epico", "walkthroughs_por_epico")
        )
    )
    for key, relative in bases.items():
        findings.extend(_check_record_base(root, key, relative))
    try:
        registry = _base.load_registry(_base.ids_path(root, layout))
    except _base.GateError as exc:
        findings.append(f"topologia: {exc}")
        return findings
    findings.extend(check_features(root, layout, registry))
    return findings
