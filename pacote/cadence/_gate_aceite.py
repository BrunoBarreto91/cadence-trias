"""CADENCE — grupo ``aceite`` do gate (FTR-007-EPC002).

Verificador executável do princípio 7 do Método (aceite exige
evidência e decisor): registro de decisão, ADR ou Spec com status
``Accepted`` ou ``Rejected`` sem campo Decisor ou sem campo
Evidência preenchidos é achado, nomeando registro e campo; registro
em ``Proposed`` sem os campos não falha por isso — é exatamente o
estado em que ele deve ficar até haver decisor e evidência.

Escopo e leitura, declarados (decisão registrada):

- Os registros lidos são os vigentes pelo layout
  (``registros.decisoes``, ``registros.adrs``, ``registros.specs``),
  reconhecidos pelo padrão de nome do tipo (``DEC-...``,
  ``ADR-...``, ``SPEC-...`` / ``EPC-NNN-SPEC-NNN-...``). Arquivo
  fora do padrão não é registro daquele tipo — por exemplo, o
  artefato de revisão que vive ao lado das Specs — e não entra
  neste grupo; ID afirmado sem registro continua sendo do grupo
  ``ids``.
- Os campos vêm da tabela de cabeçalho do registro (antes do
  primeiro título de seção), primeira ocorrência de cada campo.
  Status também é lido na forma corrida legada (``Status: ...`` no
  cabeçalho), que é como a ADR-0001 o declara. Status fora de
  ``Proposed`` / ``Accepted`` / ``Rejected`` — ou ausente — é
  achado: sem status legível não há como provar que o registro
  continua em ``Proposed`` (fail-closed).
- Campo preenchido é campo com valor real: vazio, traço, ``N/A`` ou
  placeholder de template (``<...>``) conta como não preenchido.
- Spec carrega o campo combinado ``Aprovação`` no template
  vigente ("decisor, data e evidência da aprovação"): Aprovação
  preenchida satisfaz Decisor e Evidência da Spec, sem reescrever
  as Specs aceitas nesse formato. Spec com os campos separados é
  conferida campo a campo.
- Resíduo legado nomeado: a ADR-0001, registro fundador congelado
  anterior ao formato de tabela, declara ``Accepted`` na forma
  corrida sem os campos Decisor e Evidência. Ela é a única isenção
  (``LEGACY_SEM_CAMPOS``), pelo nome de arquivo exato
  ``ADR-0001-fundacao-cadence.md``, registrada na decisão registrada;
  outro slug com o mesmo ID, ou qualquer outro registro no mesmo
  estado, falha.
  Registro aceito não é reescrito para satisfazer o verificador.

Symlinks nunca são seguidos nem lidos, como nos demais grupos
(``_gate_base.collect_md_files``): o symlink ignorado vira achado.

Stdlib apenas (importlib, re, sys, pathlib). A base comum
(layout, coleta sem symlink) vive em ``_gate_base.py``.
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

# Tipos de registro conferidos: (nome lógico no layout, padrão de
# nome do arquivo, rótulo do tipo). O padrão ancora o ID do tipo no
# início do nome; o restante do nome é o slug livre do registro.
# Número com três dígitos ou mais, como no schema de IDs
# (``\d{3,}``): o exato ``\d{3}`` escondia deste grupo registro
# com numeração acima de 999 (item 4f do backlog,
# FTR-003-EPC005). A ADR mantém ``\d+``, mais estrito que o
# schema — ADR-0001 vigente já é de quatro dígitos e nome curto
# fora da convenção continua conferido, não invisível.
RECORD_KINDS = (
    (
        "decisoes",
        re.compile(r"^DEC-\d{3,}(?:-EPC\d{3,})?(?:-.*)?\.md$"),
        "decisão",
    ),
    (
        "adrs",
        re.compile(r"^ADR-\d+(?:-.*)?\.md$"),
        "ADR",
    ),
    (
        "specs",
        re.compile(
            r"^(?:EPC-\d{3,}-SPEC-\d{3,}|SPEC-\d{3,})(?:-.*)?\.md$"
        ),
        "Spec",
    ),
)

# Linha da tabela de cabeçalho: "| Campo | Valor |".
FIELD_PATTERN = re.compile(r"^\|\s*([^|]+?)\s*\|\s*(.*?)\s*\|\s*$")
# Status na forma corrida legada, no cabeçalho: "Status: Accepted".
INLINE_STATUS_PATTERN = re.compile(r"^Status:\s*(.+?)\s*$")
# Status vigente: a primeira palavra do valor decide o estado; o
# restante é a ressalva registrada (ex.: "Proposed — vigente
# somente após revisão...").
STATUS_PATTERN = re.compile(r"^(Proposed|Accepted|Rejected)\b")

# Valores que contam como campo não preenchido, além do vazio e do
# placeholder de template entre <...>.
UNFILLED_VALUES = frozenset({"-", "—", "–", "n/a", "todo", "tbd"})

# Resíduo legado nomeado (decisão registrada): nome de arquivo exato
# -> motivo. Só dispensa os campos Decisor/Evidência; o status
# continua conferido. Mesmo ID com outro slug não herda a isenção.
LEGACY_SEM_CAMPOS = {
    "ADR-0001-fundacao-cadence.md": (
        "registro fundador congelado, anterior ao formato de "
        "tabela, com aceite declarado na forma corrida; não é "
        "reescrito para satisfazer o verificador"
    ),
}


def header_fields(text: str) -> dict[str, str]:
    """Campos do cabeçalho do registro, primeira ocorrência.

    O cabeçalho é o trecho antes do primeiro título de seção
    (``## ``): tabela no corpo do registro não preenche campo do
    cabeçalho. O Status na forma corrida legada entra como campo
    ``Status`` quando a tabela não o traz.
    """
    fields: dict[str, str] = {}
    for line in text.splitlines():
        if line.startswith("## "):
            break
        match = FIELD_PATTERN.match(line)
        if match is not None:
            name = match.group(1).strip()
            if name not in fields and name not in ("Campo", "---"):
                fields[name] = match.group(2).strip()
            continue
        inline = INLINE_STATUS_PATTERN.match(line)
        if inline is not None and "Status" not in fields:
            fields["Status"] = inline.group(1).strip()
    return fields


def _is_filled(value: str | None) -> bool:
    """Valor real de campo: não vazio, não placeholder, não traço."""
    if value is None:
        return False
    cleaned = value.strip().strip("*`").strip()
    if not cleaned or cleaned.lower() in UNFILLED_VALUES:
        return False
    return not (cleaned.startswith("<") and cleaned.endswith(">"))


def _status_of(fields: dict[str, str]) -> str | None:
    """Status vigente do registro, ou None se ilegível/ausente."""
    raw = fields.get("Status", "").strip().strip("*`").strip()
    match = STATUS_PATTERN.match(raw)
    return match.group(1) if match is not None else None


def record_findings(
    relative: str, kind_label: str, text: str, filename: str
) -> list[str]:
    """Achados do princípio 7 para um registro já lido.

    Função pura sobre o texto: status ilegível é achado;
    ``Proposed`` passa sem os campos; ``Accepted``/``Rejected``
    exige Decisor e Evidência preenchidos (na Spec, o campo
    combinado Aprovação preenchido satisfaz os dois), salvo o
    resíduo legado nomeado pelo arquivo exato.
    """
    fields = header_fields(text)
    status = _status_of(fields)
    if status is None:
        raw = fields.get("Status", "").strip()
        shown = f"'{raw}'" if raw else "ausente"
        return [
            f"aceite: {relative}: status {shown} não é Proposed, "
            "Accepted ou Rejected legível — sem status legível não "
            "há prova de que o registro continua em Proposed "
            "(princípio 7)"
        ]
    if status == "Proposed":
        return []
    if kind_label == "ADR" and filename in LEGACY_SEM_CAMPOS:
        return []
    combined = kind_label == "Spec" and _is_filled(
        fields.get("Aprovação")
    )
    findings = []
    for field in ("Decisor", "Evidência"):
        if combined or _is_filled(fields.get(field)):
            continue
        findings.append(
            f"aceite: {relative}: status {status} sem campo "
            f"{field} preenchido (princípio 7: aceite exige "
            "evidência e decisor; sem os dois, o status não sai "
            "de Proposed)"
        )
    return findings


def _check_kind(
    root: Path,
    key: str,
    pattern: re.Pattern[str],
    kind_label: str,
    relative: str,
) -> list[str]:
    """Um diretório de registros: coleta sem symlink e confere."""
    try:
        base = _base.resolve_contained(
            root, relative, what=f"registros.{key}"
        )
    except _base.GateError as exc:
        return [f"aceite: {exc}"]
    if not base.is_dir():
        return [f"aceite: diretório ausente: {relative}"]
    files, skipped = _base.collect_md_files(base)
    findings = _base.skipped_findings(root, skipped, "aceite")
    for path in files:
        if pattern.match(path.name) is None:
            continue
        file_relative = path.relative_to(root).as_posix()
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            findings.append(
                f"aceite: {file_relative}: UTF-8 inválido, "
                f"registro ilegível ({exc})"
            )
            continue
        except OSError as exc:
            findings.append(
                f"aceite: {file_relative}: ilegível ({exc})"
            )
            continue
        findings.extend(
            record_findings(
                file_relative, kind_label, text, path.name
            )
        )
    return findings


def check_aceite(root: Path, layout: dict[str, Any]) -> list[str]:
    """Princípio 7: aceite exige evidência e decisor.

    Regra e escopo no docstring do módulo. A ordem dos achados é a
    dos tipos: decisões, ADRs, Specs; dentro de cada diretório, a
    ordem ordenada da coleta.
    """
    registros = layout.get("registros")
    if not isinstance(registros, dict):
        return ["aceite: layout.json sem a seção 'registros'"]
    findings = []
    for key, pattern, kind_label in RECORD_KINDS:
        relative = registros.get(key)
        if not isinstance(relative, str) or not relative:
            findings.append(
                "aceite: layout.json sem o nome lógico "
                f"'registros.{key}'"
            )
            continue
        findings.extend(
            _check_kind(root, key, pattern, kind_label, relative)
        )
    return findings
