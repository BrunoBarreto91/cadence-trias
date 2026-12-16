"""CADENCE — grupo ``ids`` do gate (AUD-04, Frente 2b).

Registros/ids.json válido, sem duplicata, todo ID no formato
vigente (TIPO-NNN global para EPC e ADR; EPC-NNN-SPEC-NNN para
SPEC e TIPO-NNN-EPCNNN com reset por Épico para FTR e DEC; IDs nus
da EPC-001 aceitos só no congelamento — ver LEGACY_BARE_IDS), e
nenhum ID citado onde ele é afirmado como existente sem estar no
registro.

Escopo: o registro é validado por inteiro (JSON válido, version 1,
sem chave duplicada, formato vigente, tipo coerente). A existência
de um ID é verificada onde ela é afirmada: no nome de todo arquivo
de registro e no campo ID de todo registro (registros/), e em texto
corrido nos arquivos de decisão (registros/decisoes/), que afirmam
dependências sobre registros existentes. Uma referência com sufixo
a um ID congelado da EPC-001 (ex.: FTR-001-EPC001, forma exibida
nos nomes de Handoff e Walkthrough da EPC-001) vale como
referência ao ID nu congelado — a história não é reescrita. Citação
a ADR prévia fora do registro (QA-06c, EPC-003) vale somente
quando o arquivo existe num caminho legado conhecido: a
existência é afirmada pelo arquivo, como a alocação reconcilia a
numeração sem registrar os legados. Arquivo no diretório canônico
(``registros.adrs``) nunca dispensa registro — ADR criada à mão
ali sem ``registros.ids`` é achado (princípio 6); o canônico entra
na varredura só para detectar duplicidade canônico × legado.
Specs, ADRs, Handoffs e Walkthroughs citam em texto corrido IDs
planejados (Épicos e Features futuros), IDs legados externos (os
do TRAMA, a revalidar na FTR-005) e exemplos de alocação em cópia
temporária — por isso o texto corrido deles não entra neste check;
o que entra é o nome do arquivo e o campo ID, que afirmam a
identidade do próprio registro. A regra é por tipo de registro,
não por ID.

Stdlib apenas. A base comum (registro, coleta sem symlink) vive
em ``_gate_base.py``; o schema de IDs, em ``_schema.py``.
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

# Campo ID do registro: linha de tabela "| ID | ID |".
ID_FIELD = re.compile(r"^\|\s*ID\s*\|\s*(.+?)\s*\|")

# Caminhos conhecidos de ADR prévia fora do registro, os mesmos da
# reconciliação de alocação (QA-06c; ver _cadence_ids): convenção
# externa ao CADENCE, ao lado do diretório canônico do layout.
LEGACY_ADR_DIRS = ("docs/adr", "docs/adrs")
# ADR adotada como histórico (decisão registrada): registrada, vive sob
# registros.historico; entra só para detectar duplicidade com
# canônico ou legado, nunca dispensa registro.
HISTORICAL_ADR_DIRS = (
    "registros/historico/docs/adr",
    "registros/historico/docs/adrs",
    "registros/historico/registros/adrs",
)
# Convenção ADR-NNN: três dígitos ou mais, a partir de 001.
# ADR-9 não casa o padrão (não prova existência) e ADR-000 é
# número inválido, achado nomeado — sem leniência silenciosa.
ADR_FILE_PATTERN = re.compile(r"^ADR-(\d{3,})(?:[-_.].*)?\.md$")
# Nome que reivindica número de ADR fora da convenção (item 5c do
# backlog, FTR-003-EPC005): ``ADR-<dígito>`` em qualquer caixa que
# não casa ADR_FILE_PATTERN — extensão diferente de ``.md``
# (``ADR-008.txt``, ``ADR-008.MD``, ``ADR-008``), número curto
# (``ADR-08.md``) ou sufixo colado (``ADR-008x.md``). Antes, a
# coleta só ``.md`` no padrão deixava o arquivo invisível a este
# grupo; agora é achado nomeado, sem leniência declarada.
# ``ADR-template.md`` e ``README.md`` não reivindicam número e
# seguem fora da varredura.
ADR_CLAIM_PATTERN = re.compile(r"^adr-\d", re.IGNORECASE)


def _symlink_component(root: Path, relative_dir: str) -> str | None:
    """Primeiro componente symlink de ``relative_dir`` sob ``root``.

    Devolve o caminho relativo do componente (``docs`` em
    ``docs/adr`` com ``docs`` symlinkado), ou ``None``. Só os
    componentes abaixo da raiz contam: a própria raiz pode viver
    sob caminho symlinkado do sistema sem ser achado.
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


def _legacy_adr_numbers(
    root: Path,
    layout: dict[str, Any],
    registered_numbers: set[int] | None = None,
) -> tuple[set[int], list[str]]:
    """Números de ADR legada que dispensam registro, e achados.

    Somente leitura, só o topo de cada diretório legado conhecido
    e do canônico (``registros.adrs`` do layout), sem seguir
    symlink em componente algum do caminho: symlink no diretório
    final ou num componente pai (``docs/`` symlinkado para fora,
    item 5a do backlog, FTR-003-EPC005) vira achado nomeando o
    componente, não prova existência nem dispensa citação, e a
    varredura não escapa da contenção da raiz — o mesmo vale
    para caminho canônico do layout que resolve para fora dela.
    Arquivo ``ADR-*`` symlinkado ou não regular vira achado e não
    prova existência; nome que reivindica número fora da
    convenção ``ADR-NNN*.md`` (item 5c) é achado nomeado, nunca
    invisível; mesmo número em dois arquivos (inclusive canônico
    × legado) é achado de ambiguidade, como na alocação. Só
    reivindicação única em caminho legado dispensa registro:
    arquivo no canônico exige registro sempre (princípio 6) e
    entra aqui apenas para a detecção de duplicidade. Número já
    registrado cuja única reivindicação é legada, sem arquivo
    canônico, reprova nomeando o mesmo fato que a alocação
    recusa (item 5b): gate e alocação alinhados, sem o gate
    aprovar o que a próxima alocação falha fechada.
    """
    registros = layout.get("registros")
    canonical = (
        registros.get("adrs") if isinstance(registros, dict) else None
    )
    dirs = [
        (d, d == canonical, False)
        for d in (canonical, *LEGACY_ADR_DIRS)
        if isinstance(d, str)
    ] + [(d, False, True) for d in HISTORICAL_ADR_DIRS]
    found: dict[int, list[tuple[str, bool, bool]]] = {}
    findings = []
    for relative_dir, is_canonical, is_historical in dirs:
        base = root / relative_dir
        symlink = _symlink_component(root, relative_dir)
        if symlink is not None:
            findings.append(
                f"ids: {relative_dir}: symlink em {symlink} "
                "ignorado (não lido pelo gate; symlink em "
                "componente pai não dispensa citação nem escapa "
                "da contenção)"
            )
            continue
        if not base.resolve().is_relative_to(root.resolve()):
            findings.append(
                f"ids: {relative_dir}: caminho fora da contenção "
                "da raiz auditada — ignorado (não lido pelo gate)"
            )
            continue
        if not base.is_dir():
            continue
        for path in sorted(base.iterdir()):
            match = ADR_FILE_PATTERN.match(path.name)
            if match is None:
                if ADR_CLAIM_PATTERN.match(path.name):
                    findings.append(
                        f"ids: {relative_dir}/{path.name}: nome "
                        "fora da convenção ADR-NNN*.md — arquivo "
                        "que reivindica número de ADR não passa "
                        "invisível ao grupo ids; renomeie para a "
                        "convenção ou remova a reivindicação"
                    )
                continue
            relative = f"{relative_dir}/{path.name}"
            if path.is_symlink() or not path.is_file():
                findings.append(
                    f"ids: {relative}: não é arquivo regular — "
                    "ignorado (não lido pelo gate)"
                )
                continue
            found.setdefault(int(match.group(1)), []).append(
                (relative, is_canonical, is_historical)
            )
    numbers = set()
    for number, claims in sorted(found.items()):
        if number == 0:
            findings.append(
                "ids: ADR-000 não é número válido (a numeração "
                f"começa em 001): {', '.join(c for c, _, _ in claims)}"
            )
        elif len(claims) > 1:
            findings.append(
                f"ids: ADR-{number:03d} reivindicado por mais de "
                f"um arquivo ({', '.join(c for c, _, _ in claims)}); "
                "reconcilie a numeração prévia"
            )
        elif not claims[0][1] and not claims[0][2]:
            if (
                registered_numbers
                and number in registered_numbers
            ):
                # Item 5b: registrado sem arquivo canônico, só
                # legado — o mesmo fato que a alocação recusa
                # (legacy_adr_floor), com a mesma nomeação.
                findings.append(
                    f"ids: ADR-{number:03d} já consta do registro "
                    f"e também existe fora dele em {claims[0][0]}; "
                    "reconcilie a numeração prévia"
                )
            else:
                # Reivindicação única em caminho legado: dispensa
                # registro. No canônico, nunca dispensa.
                numbers.add(number)
    return numbers, findings


def _epic_hint(relative: str) -> str | None:
    """Épico afirmado pela pasta ``EPC-NNN`` do caminho, ou None.

    Topologia pasta do tipo > subpasta EPC-XXX (decisão registrada):
    registro nu de FTR, DEC ou SPEC sob pasta de Épico foi
    adotado registrando a identidade com escopo
    (decisão registrada, item 1), e o gate resolve o nu pelo mesmo
    escopo (decisão registrada). Pastas de Épicos distintos no
    mesmo caminho não afirmam escopo único: sem dica, o nu só
    resolve se um único escopo estiver registrado.
    """
    epics = {
        part[4:]
        for part in relative.split("/")[:-1]
        if re.fullmatch(r"EPC-\d{3,}", part)
    }
    return epics.pop() if len(epics) == 1 else None


def _absent_findings(
    identifiers: list[str],
    registered: set[str],
    relative: str,
    where: str,
    legacy_adr: set[int] | None = None,
) -> list[str]:
    """IDs afirmados em ``where`` e ausentes do registro, em ordem.

    ADR prévia existente em arquivo (``legacy_adr``, QA-06c) não é
    ausência: o arquivo afirma a existência e o legado não é
    registrado nem renumerado. A tradução da forma legada e a
    equivalência numérica são da fonte única
    (``_schema.is_registered``, decisão registrada), com a pasta
    ``EPC-NNN`` do caminho como escopo do ID nu.
    """
    findings = []
    hint = _epic_hint(relative)
    for identifier in identifiers:
        if _base.is_registered(identifier, registered, hint):
            continue
        parsed = _base.parse_id(identifier)
        if (
            legacy_adr
            and parsed is not None
            and parsed[0] == "ADR"
            and int(parsed[1]) in legacy_adr
        ):
            continue
        findings.append(
            f"ids: {relative}: ID {identifier} {where}, "
            "ausente em registros/ids.json"
        )
    return findings


def _record_findings(
    path: Path,
    relative: str,
    registered: set[str],
    decisoes_base: Path,
    legacy_adr: set[int] | None = None,
) -> list[str]:
    """Achados de um arquivo de registro: nome, campo ID, decisões."""
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        return [
            f"ids: {relative}: UTF-8 inválido, "
            f"registro ilegível ({exc})"
        ]
    except OSError as exc:
        return [f"ids: {relative}: ilegível ({exc})"]
    findings = []
    # Identidade do próprio registro: nome do arquivo e campo ID.
    findings.extend(
        _absent_findings(
            _base.find_ids(path.name),
            registered,
            relative,
            "no nome do arquivo",
            legacy_adr,
        )
    )
    for line in text.splitlines():
        header = ID_FIELD.match(line)
        if header is None:
            continue
        findings.extend(
            _absent_findings(
                _base.find_ids(header.group(1)),
                registered,
                relative,
                "no campo ID",
                legacy_adr,
            )
        )
    # Texto corrido só nos arquivos de decisão: eles afirmam
    # dependências sobre registros existentes.
    if path.is_relative_to(decisoes_base):
        findings.extend(
            _absent_findings(
                _base.find_ids(text),
                registered,
                relative,
                "citado em arquivo de decisão",
                legacy_adr,
            )
        )
    return findings


def check_ids(root: Path, layout: dict[str, Any]) -> list[str]:
    """Registro de IDs válido e IDs afirmados como existentes no registro."""
    try:
        registry = _base.load_registry(_base.ids_path(root, layout))
    except _base.GateError as exc:
        return [f"ids: {exc}"]
    registered = set(registry["ids"])
    registros_base = root / "registros"
    if registros_base.is_symlink():
        return ["ids: registros/ é um symlink (não lido pelo gate)"]
    if not registros_base.is_dir():
        return [f"ids: registros/ ausente em {registros_base}"]
    record_files, skipped = _base.collect_md_files(registros_base)
    findings = _base.skipped_findings(root, skipped, "ids")
    registered_numbers = {
        int(parsed[1])
        for identifier in registered
        if (parsed := _base.parse_id(identifier)) is not None
        and parsed[0] == "ADR"
    }
    legacy_adr, legacy_findings = _legacy_adr_numbers(
        root, layout, registered_numbers
    )
    findings.extend(legacy_findings)
    decisoes_base = registros_base / "decisoes"
    for path in record_files:
        relative = path.relative_to(root).as_posix()
        findings.extend(
            _record_findings(
                path, relative, registered, decisoes_base, legacy_adr
            )
        )
    return findings
