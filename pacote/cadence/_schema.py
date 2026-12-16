"""CADENCE — fonte única do schema de IDs, do registro e do layout.

AUD-04 (Frente 2a): antes desta extração, ``cadence.py`` (ferramenta)
e ``gate.py`` (gate) duplicavam de propósito — cada um mínimo e
independente — os padrões de ID, o congelamento da EPC-001, a leitura
e validação de ``registros/ids.json`` (incluindo a rejeição de chave
JSON duplicada) e a leitura do ``layout.json``. Duplicação deliberada
tem custo: toda correção precisava nascer duas vezes e podia divergir
em silêncio (foi assim que a ferramenta aceitou, até o PR #47, um
registro com chave duplicada que o gate já reprovava). Este módulo é
a fonte única dessa responsabilidade; ferramenta e gate consomem
daqui e reexportam os nomes que já expunham.

Stdlib apenas (hashlib, json, re, pathlib). Sem pacote importável: o módulo é
carregado pelo caminho do arquivo, ao lado de quem o consome (ver o
bootstrap em ``cadence.py`` e ``gate.py``) — nada aqui é instalado.

As funções que falham recebem a classe de exceção do consumidor
(``error``): a ferramenta levanta ``RegistryCorrupted`` e o gate
levanta ``GateError``, com as mesmas mensagens de antes. Não há
diferença de validação entre os dois consumidores: desde a
FTR-003-EPC005 (item 4e do backlog, decisão registrada) o gate exige
``date`` e ``provenance`` em cada entrada do registro, como a
ferramenta sempre exigiu — a assimetria histórica, em que o gate
aceitava entrada que a alocação depois recusava, foi encerrada
por decisão registrada, não achatada em silêncio. A leitura de
JSON desta fonte (registro, layout e, pela mesma primitiva, o
lock e o manifest histórico) rejeita chave duplicada em
qualquer nível, nomeando o arquivo (item 3j, decisão registrada).
"""

import hashlib
import json
import re
from pathlib import Path
from typing import Any

VALID_TYPES = ("EPC", "SPEC", "FTR", "ADR", "DEC")
# Formato de ID: TIPO-NNN, com sufixo -EPCNNN obrigatório para os
# tipos com escopo de Épico (FTR, DEC) em registros novos. A Spec é
# a exceção: EPC-NNN-SPEC-NNN, com o Épico primeiro (veredito C1,
# decisão registrada). Grupos: (1) tipo, (2) número, (3) número do
# Épico no sufixo ou None. ID_PATTERN é ancorado (o ID inteiro);
# ID_SEARCH_PATTERN é o mesmo formato sem âncoras, para encontrar
# IDs citados em texto corrido (find_ids). Antes da extração, o
# gate chamava o padrão de busca de ID_PATTERN e o ancorado de
# ID_FULL_PATTERN; os dois nomes continuam reexportados lá com a
# mesma semântica.
ID_PATTERN = re.compile(r"^(EPC|SPEC|FTR|ADR|DEC)-(\d{3,})(?:-EPC(\d{3,}))?$")
ID_SEARCH_PATTERN = re.compile(
    r"(EPC|SPEC|FTR|ADR|DEC)-(\d{3,})(?:-EPC(\d{3,}))?"
)
# Formato da Spec vigente: EPC-NNN-SPEC-NNN. Grupos: (1) número do
# Épico, (2) número da Spec. A forma antiga SPEC-NNN-EPCNNN deixou
# de existir e é rejeitada (ver load_registry).
SPEC_EPIC_PATTERN = re.compile(r"EPC-(\d{3,})-SPEC-(\d{3,})")
# Forma legada da Spec (método anterior, decisão registrada):
# SPEC-NNN-EPCNNN, no nome do arquivo histórico adotado e no
# campo ID dele. A adoção/reconciliação registra a identidade
# vigente EPC-NNN-SPEC-NNN sem renomear o arquivo; o gate lê o
# nome e o campo literais no histórico. A tradução entre as
# duas formas é definida uma vez, aqui (normalize_legacy_id /
# legacy_spec_id), e consumida pelo gate (find_ids /
# is_registered) e pelo adotador/reconciliador
# (_cadence_install): antes da v1.4.0 (decisão registrada) cada um
# normalizava por conta própria, o reconciliador registrava
# EPC-NNN-SPEC-NNN e o gate cobrava SPEC-NNN-EPCNNN literal do
# nome — 6 achados ids no caso de campo, sobre adoção correta.
# O registro de IDs continua recusando SPEC-NNN-EPCNNN como ID
# vigente (load_registry): normalizar é traduzir a afirmação
# histórica, nunca reabrir o schema.
LEGACY_SPEC_PATTERN = re.compile(r"^SPEC-(\d{3,})-EPC(\d{3,})$")
LEGACY_SPEC_SEARCH_PATTERN = re.compile(
    r"SPEC-(\d{3,})-EPC(\d{3,})"
)
# Formato do argumento --epic: EPC-NNN ou a forma compacta EPCNNN.
EPIC_PATTERN = re.compile(r"^EPC-?(\d{3,})$")
REGISTRY_VERSION = 1

# IDs da EPC-001 no formato global antigo (TIPO-NNN sem sufixo),
# congelados: a EPC-001 é história aprovada e não é reescrita
# (precedente do TRAMA, D-LEGADO: numeração global legada não é
# renomeada; princípio 5 do CADENCE: registro aceito é imutável).
# Só estes IDs nus de SPEC, FTR e DEC são válidos no registro; um
# ID nu novo desses tipos é rejeitado. EPC e ADR são globais por
# regra e não entram aqui. Para a alocação, os IDs congelados contam
# como membros da sequência da EPC-001 (ver cadence.allocate).
LEGACY_BARE_IDS = frozenset(
    ["SPEC-001"]
    + [f"FTR-{n:03d}" for n in range(1, 7)]
    + [f"DEC-{n:03d}" for n in range(1, 8)]
)
# Número do Épico congelado (os IDs de LEGACY_BARE_IDS são dele).
LEGACY_EPIC_NUM = "001"

# Âncora de bootstrap: o layout é o registro único de caminhos; a sua
# própria localização é o ponto de partida fixo da ferramenta e do gate.
# No projeto cliente a ferramenta vive instalada na instância
# (roots.ferramenta_instalada, EPC-007) e o layout é a cópia gerada em
# instancia/metodo/layout.json — mesma profundidade, sem pasta externa.
LAYOUT_RELATIVE = Path("pacote") / "metodo" / "layout.json"
LAYOUT_RELATIVE_INSTALADO = Path("instancia") / "metodo" / "layout.json"


def parse_id(identifier: str) -> tuple[str, str, str | None] | None:
    """(tipo, número, número do Épico) ou None se fora do formato.

    Aceita os dois formatos vigentes: TIPO-NNN[-EPCNNN] (EPC, ADR,
    FTR, DEC) e EPC-NNN-SPEC-NNN (SPEC, com o Épico primeiro).
    """
    match = ID_PATTERN.match(identifier)
    if match is not None:
        return match.group(1), match.group(2), match.group(3)
    match = SPEC_EPIC_PATTERN.fullmatch(identifier)
    if match is not None:
        return "SPEC", match.group(2), match.group(1)
    return None


def normalize_legacy_id(identifier: str) -> str | None:
    """Identidade vigente de um ID legado, ou None se não é legado.

    Fonte única da normalização (decisão registrada): hoje a única
    forma legada com tradução é a Spec do método anterior,
    ``SPEC-NNN-EPCNNN`` -> ``EPC-NNN-SPEC-NNN``, preservando a
    largura do número da Spec (forma canônica do schema, três
    dígitos ou mais) e a do Épico como afirmada — Épico fora da
    largura canônica (``EPC0002``) traduz para forma que não
    está no registro e segue achado, sem leniência. Quem
    afirma ID fora do formato canônico na adoção continua
    recusado pelo adotador antes de qualquer tradução: esta
    função só traduz a forma legada canônica.
    """
    match = LEGACY_SPEC_PATTERN.match(identifier)
    if match is None:
        return None
    return f"EPC-{match.group(2)}-SPEC-{match.group(1)}"


def legacy_spec_id(number: str, epic_num: str) -> str:
    """Forma legada ``SPEC-NNN-EPCNNN`` de números já canônicos.

    Inverso de ``normalize_legacy_id`` para quem precisa nomear
    a forma legada normalizada (recusa de forma fora do
    canônico no adotador, conferência byte a byte do nome):
    a montagem da forma também vive na fonte única, para gate
    e adotador nunca divergirem sobre o que a forma é.
    """
    return f"SPEC-{number}-EPC{epic_num}"


def numeric_id_key(identifier: str) -> str:
    """Chave de equivalência numérica de um ID canônico.

    ``DEC-007`` e ``DEC-0007`` são formas canônicas distintas
    do mesmo número no mesmo escopo (largura maior é forma
    canônica do schema, como ``ADR-0001``): reivindicados por
    dois arquivos são duplicidade, afirmado em campo um
    contabiliza o outro. A chave colapsa a largura pelo valor
    e traduz antes a forma legada da Spec, para
    ``SPEC-002-EPC002`` e ``EPC-002-SPEC-002`` serem a mesma
    identidade também na contabilização. Fonte única
    (decisão registrada): adotador e gate consomem daqui.
    """
    normalized = normalize_legacy_id(identifier) or identifier
    parsed = parse_id(normalized)
    if parsed is None:
        return identifier
    id_type, number, epic_num = parsed
    if id_type == "SPEC" and epic_num is not None:
        return (
            f"EPC-{int(epic_num):03d}"
            f"-SPEC-{int(number):03d}"
        )
    key = f"{id_type}-{int(number):03d}"
    if epic_num is not None:
        key += f"-EPC{int(epic_num):03d}"
    return key


def full_id(match: tuple[str, str, str]) -> str:
    """ID completo a partir dos grupos do padrão (tipo, número, sufixo)."""
    id_type, number, epic_num = match
    if epic_num:
        return f"{id_type}-{number}-EPC{epic_num}"
    return f"{id_type}-{number}"


def find_ids(text: str) -> list[str]:
    """IDs citados em ``text``, no formato vigente, sem sobreposição.

    A forma nova da Spec (EPC-NNN-SPEC-NNN) é casada primeiro: sem
    isso, o padrão antigo a partiria em dois IDs (EPC-002 e
    SPEC-001), e a citação passaria sem validar a Spec como unidade.
    A forma legada (SPEC-NNN-EPCNNN, nome e campo ID do arquivo
    histórico adotado) é casada em seguida e devolvida já
    traduzida pela fonte única (normalize_legacy_id,
    decisão registrada): quem valida existência confere a
    identidade vigente registrada na adoção, não o literal
    histórico. Slug descritivo minúsculo após SPEC-NNN
    (SPEC-001-epc-001-fundacao, a Spec da fundação) não casa a
    forma legada — o sufixo legado é colado e em caixa alta — e
    segue afirmando o ID nu.
    """
    found = []
    spans = []
    for match in SPEC_EPIC_PATTERN.finditer(text):
        found.append(f"EPC-{match.group(1)}-SPEC-{match.group(2)}")
        spans.append(match.span())
    for match in LEGACY_SPEC_SEARCH_PATTERN.finditer(text):
        span = match.span()
        if any(
            start <= span[0] and span[1] <= end for start, end in spans
        ):
            continue
        found.append(normalize_legacy_id(match.group(0)))
        spans.append(span)
    for match in ID_SEARCH_PATTERN.finditer(text):
        span = match.span()
        if any(
            start <= span[0] and span[1] <= end for start, end in spans
        ):
            continue
        found.append(full_id(match.groups()))
    return found


def _bare_scope_keys(
    id_type: str, number: str, registered: set[str]
) -> set[str]:
    """Chaves numéricas registradas do mesmo tipo e número.

    Para ID nu de FTR, DEC ou SPEC: cada escopo registrado do
    mesmo número é uma chave distinta. Uma só chave resolve o
    nu sem ambiguidade; duas ou mais são ambiguidade real e o
    nu não resolve por presunção (fail-closed).
    """
    keys = set()
    for candidate in registered:
        parsed = parse_id(candidate)
        if (
            parsed is not None
            and parsed[0] == id_type
            and int(parsed[1]) == int(number)
        ):
            keys.add(numeric_id_key(candidate))
    return keys


def _is_registered_scoped(parsed, candidate, registered) -> bool:
    """ID com escopo de Épico: congelado ou equivalência numérica."""
    id_type, number, epic_num = parsed
    bare = f"{id_type}-{number}"
    # Forma exibida com sufixo do Épico 001 resolve para o ID
    # nu registrado: congelamento deste repositório e ID nu
    # pré-existente adotado como histórico num consumidor
    # (decisão registrada). Sem o ID nu no registro, não resolve.
    if epic_num == LEGACY_EPIC_NUM and (
        bare in LEGACY_BARE_IDS or bare in registered
    ):
        return True
    if epic_num != f"{int(epic_num):03d}":
        return False
    key = numeric_id_key(candidate)
    return any(numeric_id_key(reg) == key for reg in registered)


def _is_registered_bare(parsed, candidate, registered, hint) -> bool:
    """ID nu: ADR por equivalência; FTR/DEC/SPEC por escopo único."""
    id_type, number, _epic_num = parsed
    if id_type == "EPC":
        return False
    if id_type == "ADR":
        key = numeric_id_key(candidate)
        return any(
            numeric_id_key(reg) == key for reg in registered
        )
    if hint is not None:
        scoped = (
            f"EPC-{hint}-SPEC-{number}"
            if id_type == "SPEC"
            else f"{id_type}-{number}-EPC{hint}"
        )
        return is_registered(scoped, registered)
    return len(_bare_scope_keys(id_type, number, registered)) == 1


def is_registered(
    identifier: str,
    registered: set[str],
    epic_hint: str | None = None,
) -> bool:
    """True se o ID citado existe no registro.

    A afirmação é traduzida pela fonte única antes de conferir
    (decisão registrada): Spec legada ``SPEC-NNN-EPCNNN`` resolve
    para a identidade vigente registrada na adoção. Largura
    maior do número resolve por equivalência numérica
    (``DEC-0007-EPC002`` x ``DEC-007-EPC002``; ``ADR-0001`` x
    ``ADR-001``), como o adotador contabiliza; número de
    Épico fora da largura canônica não resolve. ID nu de FTR,
    DEC ou SPEC adotado sob pasta de Épico resolve pela pasta
    (``epic_hint``) ou, sem pasta, só com um único escopo
    registrado — ambiguidade real e ID ausente seguem
    fail-closed.
    """
    if identifier in registered:
        return True
    normalized = normalize_legacy_id(identifier)
    if normalized is not None and normalized in registered:
        return True
    candidate = normalized or identifier
    parsed = parse_id(candidate)
    if parsed is None:
        return False
    if parsed[2] is not None:
        return _is_registered_scoped(parsed, candidate, registered)
    return _is_registered_bare(
        parsed, candidate, registered, epic_hint
    )


def expected_spec_id(
    epic_num: str, registered: set[str] | None = None
) -> str:
    """Spec do Épico: SPEC-001 congelada na EPC-001, EPC-NNN-SPEC-NNN depois.

    O congelamento só vale onde ele existe: num consumidor, o
    registro não contém ``SPEC-001`` e a Spec do EPC-001 dele é
    ``EPC-001-SPEC-001`` (mesma correção da alocação, EPC-003).
    Sem ``registered``, mantém o comportamento histórico.
    """
    if epic_num == LEGACY_EPIC_NUM and (
        registered is None or "SPEC-001" in registered
    ):
        return "SPEC-001"
    return f"EPC-{epic_num}-SPEC-001"


def _no_duplicates_hook(error, rotulo: str, path: Path):
    """``object_pairs_hook`` que rejeita chave JSON duplicada.

    Sem isso, a última ocorrência vencia em silêncio, inclusive
    para um ID duplicado com proveniência distinta — e a
    ferramenta regravava o registro apagando a primeira
    ocorrência (PR #47). A mesma rejeição vale para todo JSON
    lido pela fonte única — registro, layout, lock e manifest
    histórico (item 3j do
    backlog, FTR-003-EPC005): duplicata em qualquer nível de
    objeto falha nomeando a chave e o arquivo, nunca por última
    chave. O manifest histórico da instalação consome a mesma
    primitiva: segundo ``status`` não fabrica adoção concluída.
    """

    def no_duplicates(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise error(
                    f"{rotulo} com chave duplicada: {key!r} ({path})"
                )
            obj[key] = value
        return obj

    return no_duplicates


def loads_json_no_duplicates(
    text: str, error: type[Exception], *, rotulo: str, path: Path
) -> Any:
    """Parse de JSON já lido, rejeitando chave duplicada (3j)."""
    return json.loads(
        text,
        object_pairs_hook=_no_duplicates_hook(error, rotulo, path),
    )


def load_json_file_no_duplicates(
    path: Path, error: type[Exception], *, rotulo: str
) -> Any:
    """Lê e parseia o JSON de ``path``, sem chave duplicada (3j).

    Falha com ``error`` nomeando o arquivo: ausente, inválido
    (JSON ou UTF-8) ou ilegível são erros distintos, como os
    consumidores já distinguiam para o registro e o lock.
    """
    try:
        with path.open(encoding="utf-8") as handle:
            return json.load(
                handle,
                object_pairs_hook=_no_duplicates_hook(
                    error, rotulo, path
                ),
            )
    except FileNotFoundError:
        raise error(f"{rotulo} não encontrado em {path}") from None
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise error(f"{rotulo} inválido ({path}): {exc}") from exc
    except OSError as exc:
        raise error(f"{rotulo} ilegível ({path}): {exc}") from exc


def load_layout(root: Path, error: type[Exception]) -> dict[str, Any]:
    """Lê o layout.json da raiz; falha com ``error`` se ilegível.

    Chave JSON duplicada é rejeitada nomeando o arquivo, com a
    mesma paridade do registro de IDs (item 3j, FTR-003-EPC005):
    antes, ``json.load`` padrão fazia a última ocorrência vencer
    em silêncio, inclusive num nome lógico do layout.
    """
    layout_path = root / LAYOUT_RELATIVE
    if not layout_path.is_file():
        instalado = root / LAYOUT_RELATIVE_INSTALADO
        if instalado.is_file():
            layout_path = instalado
    layout = load_json_file_no_duplicates(
        layout_path, error, rotulo="layout.json"
    )
    if not isinstance(layout, dict):
        raise error(
            f"layout.json não é um objeto JSON ({layout_path})"
        )
    return layout


def ids_relative(layout: dict[str, Any], error: type[Exception]) -> str:
    """Valor do nome lógico ``registros.ids`` no layout, validado.

    Devolve só o caminho relativo: quem resolve e contém o caminho
    na raiz é o consumidor, com a primitiva de contenção
    (``_primitivas.resolve_contained``) — este módulo não conhece
    contenção de caminho, e o de primitivas não conhece o schema.
    """
    registros = layout.get("registros")
    if not isinstance(registros, dict):
        raise error("layout.json sem a seção 'registros'")
    relative = registros.get("ids")
    if not isinstance(relative, str) or not relative:
        raise error(
            "layout.json sem o nome lógico 'registros.ids'"
        )
    return relative


def load_registry(
    path: Path,
    error: type[Exception],
) -> dict[str, Any]:
    """Lê e valida o registro de IDs; falha com ``error`` se corrompido.

    JSON com chave duplicada é rejeitado nomeando o arquivo
    (``load_json_file_no_duplicates``): sem isso, a última
    ocorrência vencia em silêncio, inclusive para um ID duplicado
    com proveniência distinta — e a ferramenta regravava o
    registro apagando a primeira ocorrência (PR #47).

    Os campos ``date`` e ``provenance`` não vazios são exigidos
    em cada entrada, nos dois consumidores: a ferramenta sempre
    os exigiu e o gate passou a exigi-los na FTR-003-EPC005
    (item 4e, decisão registrada), encerrando a assimetria em que o
    gate aprovava registro que a próxima alocação recusava.
    Entrada editada à mão sem os campos reprova nomeando o ID e
    o campo; a migração declarada é preencher os dois com a data
    e a proveniência verdadeiras da entrada, uma única vez.
    """
    registry = load_json_file_no_duplicates(
        path, error, rotulo="registro de IDs"
    )
    if not isinstance(registry, dict):
        raise error("registro de IDs não é um objeto JSON")
    if registry.get("version") != REGISTRY_VERSION:
        raise error(
            f"registro de IDs com version inesperada: {registry.get('version')!r}"
        )
    ids = registry.get("ids")
    if not isinstance(ids, dict):
        raise error("registro de IDs sem a seção 'ids'")
    for identifier, entry in ids.items():
        parsed = parse_id(identifier)
        if parsed is None:
            raise error(
                f"ID fora do formato no registro: {identifier!r} "
                "(esperado TIPO-NNN, TIPO-NNN-EPCNNN para FTR e "
                "DEC, ou EPC-NNN-SPEC-NNN para SPEC)"
            )
        id_type, _number, epic_num = parsed
        if (
            id_type == "SPEC"
            and epic_num is not None
            and SPEC_EPIC_PATTERN.fullmatch(identifier) is None
        ):
            raise error(
                f"ID {identifier} no formato antigo de Spec "
                "(SPEC-NNN-EPCNNN): a Spec vigente é "
                "EPC-NNN-SPEC-NNN (veredito C1, decisão registrada)"
            )
        if id_type in ("EPC", "ADR"):
            # Tipos globais: sem sufixo de Épico, sem reset.
            if epic_num is not None:
                raise error(
                    f"ID {identifier} com sufixo de Épico: {id_type} "
                    "é global e não carrega sufixo"
                )
        elif epic_num is None:
            # SPEC, FTR e DEC nus só valem como história: o
            # congelamento da EPC-001 deste repositório ou registro
            # pré-existente adotado como histórico pelo instalador
            # num consumidor (entrada com "historical": true e
            # proveniência da adoção, decisão registrada). ID nu novo,
            # sem essa marca, continua rejeitado.
            entry_preview = ids[identifier]
            adopted = (
                isinstance(entry_preview, dict)
                and entry_preview.get("historical") is True
            )
            if identifier not in LEGACY_BARE_IDS and not adopted:
                expected = (
                    "EPC-NNN-SPEC-NNN"
                    if id_type == "SPEC"
                    else f"{id_type}-NNN-EPCNNN"
                )
                raise error(
                    f"ID {identifier} no formato global antigo, fora "
                    "do congelamento da EPC-001: registros novos de "
                    f"{id_type} usam o formato {expected}"
                )
        elif f"EPC-{epic_num}" not in ids:
            raise error(
                f"ID {identifier} cita o Épico EPC-{epic_num}, "
                "ausente no registro"
            )
        if not isinstance(entry, dict):
            raise error(
                f"entrada do ID {identifier} não é um objeto"
            )
        if entry.get("type") != id_type:
            raise error(
                f"ID {identifier} com tipo inconsistente: {entry.get('type')!r}"
            )
        if "historical" in entry and not isinstance(
            entry["historical"], bool
        ):
            raise error(
                f"ID {identifier} com campo 'historical' não booleano: "
                f"{entry['historical']!r}"
            )
        for field in ("date", "provenance"):
            if not isinstance(entry.get(field), str) or not entry[field]:
                raise error(
                    f"ID {identifier} sem o campo {field!r}"
                )
    return registry


# --- Perfis impostos e trava do núcleo (FTR-004-EPC005) ---
#
# Os três perfis de projeto são arquitetura imposta, não templates
# opcionais (decisão registrada): o instalador cria a cópia preenchível
# de cada um no caminho canônico do layout, sem opção de pular, e o
# gate verifica presença, preenchimento e integridade do núcleo.
# A trava contra variação de agentes é estrutural: o template
# original permanece versionado e somente leitura como referência
# (cópia gerada na instância, conferida por hash/`sync --check`);
# o núcleo fixo de cada perfil é delimitado por marcadores
# ``nucleo-fixo`` e as áreas locais de preenchimento por marcadores
# ``area-local`` — o agente só escreve nas áreas locais. Texto fora
# de qualquer trecho, marcador apagado ou alterado, trecho do
# núcleo editado, removido ou enfraquecido e sequência de trechos
# divergente do original reprovam no gate, nomeando perfil e
# trecho (fail-closed, sem exceção silenciosa). O hash do núcleo
# original e a sequência de marcadores ficam registrados no lock
# (seção ``perfis``); mudança legítima do núcleo só por nova versão
# do pacote (``sync`` regenera instância e lock) ou por decisão
# registrada do Operador do projeto cliente, com o lock atualizado
# pelo comando ``cadence perfis aceitar-nucleo`` (decisão registrada).
# O gate verifica presença, estrutura e preenchimento estrutural —
# não veracidade semântica do conteúdo local.
# Nome de arquivo do perfil é canônico e igual ao nome do perfil
# em qualquer instalação, sem localização (correção de campo do
# Product Owner, 15/12/2026, decisão registrada): o caminho canônico
# do layout termina em ``<nome>.md``. ``arquivo_legado_traduzido``
# é só o nome traduzido que instalações anteriores geraram no
# mesmo diretório de registros; ele existe para o instalador
# reconhecer e renomear a cópia preenchida sem perder conteúdo,
# nunca como destino de instalação nova.
PERFIS_IMPOSTOS = (
    {
        "nome": "project-context",
        "template": "project-context.md",
        "layout_key": "contexto",
        "rotulo": "contexto do projeto",
        "arquivo_legado_traduzido": "contexto-do-projeto.md",
    },
    {
        "nome": "code-signature",
        "template": "code-signature.md",
        "layout_key": "assinatura_codigo",
        "rotulo": "assinatura de código",
        "arquivo_legado_traduzido": "assinatura-de-codigo.md",
    },
    {
        "nome": "security-compliance",
        "template": "security-compliance.md",
        "layout_key": "seguranca_conformidade",
        "rotulo": "segurança e conformidade",
        "arquivo_legado_traduzido": "seguranca-e-conformidade.md",
    },
)
PERFIL_POR_NOME = {perfil["nome"]: perfil for perfil in PERFIS_IMPOSTOS}


def perfil_caminho_legado_traduzido(perfil: dict, canonico: str) -> str:
    """Caminho do nome traduzido legado, irmão do caminho canônico.

    Instalações anteriores geraram a cópia preenchível com nome
    traduzido no mesmo diretório do caminho canônico do layout.
    A derivação é só troca do nome do arquivo: diretório vem do
    layout vigente, nunca de caminho presumido.
    """
    diretorio, _, _ = canonico.rpartition("/")
    legado = perfil["arquivo_legado_traduzido"]
    return f"{diretorio}/{legado}" if diretorio else legado

# Marcador de trecho do perfil: comentário Markdown com tipo
# (nucleo-fixo/area-local), abertura/fechamento e nome do trecho ou
# campo em slug ASCII. O marcador faz parte da trava: apagá-lo ou
# renomeá-lo muda a sequência conferida contra o original e o lock.
PERFIL_MARCADOR = re.compile(
    r"<!--\s*(nucleo-fixo|area-local):(inicio|fim)\s+"
    r"(?:trecho|campo)=([a-z0-9][a-z0-9-]*)\s*-->"
)
# Placeholder de template em área local: texto entre ``<...>``,
# inclusive multilinha (``<preencher:\n detalhe>``) — quebrar o
# placeholder em linhas não o transforma em preenchimento.
# Preenchimento local não usa essa forma (declarado na orientação);
# placeholder restante é lacuna bloqueante, não preenchimento.
PERFIL_PLACEHOLDER = re.compile(r"<[^<>]+>")
# Estado do contexto que libera trabalho dependente de fonte de
# verdade; qualquer outro valor — INCOMPLETO incluído — bloqueia.
PERFIL_ESTADO_SUFICIENTE = "SUFICIENTE PARA ORIENTAR"


def parse_perfil(text: str):
    """Trechos de um perfil: ``(trechos, erros)``.

    Cada trecho é ``{"tipo": "nucleo"|"local", "nome": slug,
    "conteudo": texto}`` na ordem do arquivo, com quebras de linha
    normalizadas para LF (checkout CRLF não é divergência). Texto
    não-branco fora de qualquer trecho é escrita fora da área
    local e vira erro nomeado; marcador sem fechamento, fechamento
    sem abertura, aninhamento, tipo/nome divergente no fechamento
    e trecho duplicado também são erros — nunca parse parcial
    silencioso.
    """
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    trechos = []
    erros = []
    seen = set()
    open_segment = None
    position = 0
    for match in PERFIL_MARCADOR.finditer(normalized):
        between = normalized[position:match.start()]
        kind, action, name = match.groups()
        tipo = "nucleo" if kind == "nucleo-fixo" else "local"
        if action == "inicio":
            if open_segment is not None:
                erros.append(
                    f"marcador de abertura {kind}:{name} dentro do "
                    f"trecho {open_segment['tipo']}:"
                    f"{open_segment['nome']} ainda aberto "
                    "(aninhamento não permitido)"
                )
            elif between.strip():
                erros.append(
                    "texto fora de trecho do núcleo e de área "
                    f"local: {between.strip()[:80]!r} "
                    "(agente só escreve nas áreas locais)"
                )
            if (tipo, name) in seen:
                erros.append(f"trecho duplicado: {tipo}:{name}")
            seen.add((tipo, name))
            open_segment = {
                "tipo": tipo,
                "nome": name,
                "inicio": match.end(),
            }
        else:
            if open_segment is None:
                erros.append(
                    f"marcador de fechamento {kind}:{name} sem "
                    "abertura correspondente"
                )
            elif (
                open_segment["tipo"] != tipo
                or open_segment["nome"] != name
            ):
                erros.append(
                    f"fechamento {kind}:{name} não corresponde à "
                    f"abertura {open_segment['tipo']}:"
                    f"{open_segment['nome']}"
                )
                open_segment = None
            else:
                trechos.append(
                    {
                        "tipo": tipo,
                        "nome": name,
                        "conteudo": normalized[
                            open_segment["inicio"]:match.start()
                        ],
                    }
                )
                open_segment = None
        position = match.end()
    tail = normalized[position:]
    if open_segment is not None:
        erros.append(
            f"trecho {open_segment['tipo']}:{open_segment['nome']} "
            "sem marcador de fechamento"
        )
    elif tail.strip():
        erros.append(
            "texto fora de trecho do núcleo e de área local: "
            f"{tail.strip()[:80]!r} "
            "(agente só escreve nas áreas locais)"
        )
    if not trechos and not erros:
        erros.append(
            "nenhum marcador de núcleo/área local encontrado "
            "(perfil sem a trava do núcleo)"
        )
    return trechos, erros


def perfil_marcadores(trechos) -> list[str]:
    """Sequência de marcadores do perfil, na ordem do arquivo."""
    return [f"{trecho['tipo']}:{trecho['nome']}" for trecho in trechos]


def perfil_nucleo_hash(trechos) -> str:
    """SHA-256 do núcleo fixo: trechos do núcleo, nome e conteúdo.

    Só os trechos ``nucleo`` entram, na ordem; área local
    preenchida não muda o hash, e qualquer edição, remoção ou
    enfraquecimento de texto fixo muda.
    """
    digest = hashlib.sha256()
    for trecho in trechos:
        if trecho["tipo"] != "nucleo":
            continue
        digest.update(
            f"{trecho['nome']}\0{trecho['conteudo']}\0".encode()
        )
    return digest.hexdigest()


def perfil_lock_entry(perfil: dict, trechos) -> dict[str, Any]:
    """Entrada do lock para um perfil: template, hash e marcadores."""
    return {
        "template": perfil["template"],
        "nucleo_sha256": perfil_nucleo_hash(trechos),
        "marcadores": perfil_marcadores(trechos),
    }


def _perfil_local_findings(perfil: dict, original, preenchido):
    """Lacunas de preenchimento das áreas locais, campo a campo."""
    nome = perfil["nome"]
    findings = []
    filled_by_name = {
        trecho["nome"]: trecho["conteudo"]
        for trecho in preenchido
        if trecho["tipo"] == "local"
    }
    for trecho in original:
        if trecho["tipo"] != "local":
            continue
        campo = trecho["nome"]
        conteudo = filled_by_name.get(campo, "")
        valor = conteudo.strip()
        if campo == "estado":
            if valor != PERFIL_ESTADO_SUFICIENTE:
                findings.append(
                    f"{nome}: campo estado está {valor!r}, não "
                    f"{PERFIL_ESTADO_SUFICIENTE!r}: INCOMPLETO ou "
                    "estado não declarado reprova e bloqueia "
                    "trabalho dependente de fonte de verdade ainda "
                    "não determinada, até a captura concluir ou a "
                    "lacuna ser decidida pelo Operador e registrada "
                    "no perfil"
                )
            continue
        if not valor:
            findings.append(
                f"{nome}: área local campo={campo} vazia "
                "(preenchimento obrigatório)"
            )
            continue
        if PERFIL_PLACEHOLDER.search(conteudo):
            findings.append(
                f"{nome}: área local campo={campo} com placeholder "
                "do template não preenchido"
            )
            continue
        if conteudo == trecho["conteudo"]:
            findings.append(
                f"{nome}: área local campo={campo} igual ao "
                "template, sem preenchimento local"
            )
            continue
        if campo.startswith("evidencia-"):
            lowered = valor.lower()
            if lowered != "x":
                # N/A só vale justificado na própria área local:
                # "N/A" seco (ou com pontuação) é lacuna, não
                # justificativa. Exige texto após o N/A, com ao
                # menos duas palavras ("N/A — projeto novo sem
                # Git"); a frase do template ("N/A justificado")
                # não justifica nada.
                justificativa = re.sub(
                    r"^n/a[\s:;,.\-—–]*", "", lowered
                )
                if not lowered.startswith("n/a") or len(
                    justificativa.split()
                ) < 2:
                    findings.append(
                        f"{nome}: evidência campo={campo} não "
                        "marcada: marque x quando verificada ou "
                        "N/A seguido de justificativa na própria "
                        "área local (N/A sem justificativa não "
                        "vale); item aplicável não concluído "
                        "mantém o contexto INCOMPLETO"
                    )
        # Linhas de tabela preenchidas nas áreas locais mantêm as
        # células declaradas no template: fonte (5 células),
        # entrevista (6) e histórico (4) não viram texto solto.
        min_pipes = None
        if campo.startswith("fonte-"):
            min_pipes = 4
        elif campo.startswith("entrevista"):
            min_pipes = 5
        elif campo.startswith("historico"):
            min_pipes = 3
        if min_pipes is not None and valor.count("|") < min_pipes:
            findings.append(
                f"{nome}: área local campo={campo} sem as células "
                "da tabela do template "
                f"(esperados ao menos {min_pipes} separadores '|')"
            )
    return findings


def avaliar_perfil(perfil: dict, original_text: str, preenchido_text: str):
    """Achados de um perfil preenchido contra o original.

    Devolve ``(findings, nucleo_preenchido_hash)``: findings nomeiam
    perfil e trecho/campo de cada lacuna ou adulteração (sequência
    de marcadores divergente, trecho do núcleo alterado/removido,
    escrita fora da área local, placeholder, INCOMPLETO). O hash do
    núcleo preenchido volta à parte para o gate conferir a exceção
    registrada do Operador, que cobre só o texto dos trechos do
    núcleo — nunca marcador apagado, trecho removido ou escrita
    fora da área local.
    """
    nome = perfil["nome"]
    original, original_errors = parse_perfil(original_text)
    if original_errors:
        return (
            [
                f"{nome}: template original inválido: {erro}"
                for erro in original_errors
            ],
            None,
        )
    preenchido, parse_errors = parse_perfil(preenchido_text)
    findings = [f"{nome}: {erro}" for erro in parse_errors]
    expected = perfil_marcadores(original)
    actual = perfil_marcadores(preenchido)
    if actual != expected:
        divergent = next(
            (
                pair
                for pair in zip(expected, actual)
                if pair[0] != pair[1]
            ),
            None,
        )
        detail = (
            f"primeira divergência: esperado {divergent[0]}, "
            f"encontrado {divergent[1]}"
            if divergent
            else (
                f"esperados {len(expected)} trechos, "
                f"encontrados {len(actual)}"
            )
        )
        findings.append(
            f"{nome}: sequência de marcadores divergente do "
            f"original ({detail}); marcador apagado, trecho "
            "removido ou área fora do desenho reprova"
        )
    original_core = {
        trecho["nome"]: trecho["conteudo"]
        for trecho in original
        if trecho["tipo"] == "nucleo"
    }
    for trecho in preenchido:
        if trecho["tipo"] != "nucleo":
            continue
        expected_content = original_core.get(trecho["nome"])
        if expected_content is None:
            findings.append(
                f"{nome}: trecho do núcleo {trecho['nome']} não "
                "existe no original"
            )
        elif trecho["conteudo"] != expected_content:
            findings.append(
                f"{nome}: núcleo alterado no trecho "
                f"{trecho['nome']} (texto fixo editado, removido "
                "ou enfraquecido contra o original somente "
                "leitura; mudança legítima só por nova versão do "
                "pacote ou decisão registrada do Operador)"
            )
    findings.extend(
        _perfil_local_findings(perfil, original, preenchido)
    )
    return findings, perfil_nucleo_hash(preenchido)


# Decisão do Operador que aceita núcleo divergente: exceção
# vinculada ao aceite específico, nunca reutilizável. A decisão
# precisa (a) estar registrada em registros.ids; (b) existir como
# arquivo nomeado pelo próprio ID em registros.decisoes
# (``DEC-NNN-EPCNNN.md`` ou ``DEC-NNN-EPCNNN-<slug>.md``, único);
# (c) declarar no campo ID da tabela o mesmo ID do nome; (d) ter
# Status Accepted (Proposed/Rejected não aceitam núcleo algum) e
# Decisor nomeando o Operador, sem placeholder; e (e) trazer linha
# explícita de aceite com o nome do perfil e o SHA-256 exato do
# núcleo aceito (``nucleo_aceito_sha256``). Sem os cinco, a exceção
# gravada no lock não vale: citar decisão existente de outro
# assunto (ex.: a que desenhou a trava), decisão rejeitada ou
# decisão alheia editando lock e perfil juntos reprova no gate —
# o aceite é do hash específico, e núcleo novo exige decisão nova
# nomeando o hash novo.
PERFIL_DECISAO_PATTERN = re.compile(r"^DEC-\d{3,}-EPC\d{3,}$")
_PERFIL_HASH_PATTERN = re.compile(r"^[0-9a-f]{64}$")
_PERFIL_CAMPO_PATTERN = re.compile(
    r"^\|\s*([^|]+?)\s*\|\s*([^|]*?)\s*\|\s*$"
)


def _decisao_campos(text: str) -> dict[str, str] | None:
    """Campos ``| Campo | Valor |`` da tabela inicial da decisão.

    Só a primeira tabela contígua conta (tabela posterior no corpo
    não redefine ID/Status/Decisor); campo repetido com valor
    divergente na tabela inicial é ambiguidade e devolve ``None``.
    """
    campos = {}
    for line in text.splitlines():
        stripped = line.strip()
        match = _PERFIL_CAMPO_PATTERN.match(stripped)
        if match is None:
            if campos:
                break
            continue
        campo = match.group(1).strip().lower()
        valor = match.group(2).strip()
        if campo == "campo" or set(valor) <= {"-", ":"}:
            continue
        if campo in campos and campos[campo] != valor:
            return None
        campos[campo] = valor
    return campos


def decisao_excecao_nucleo(
    root: Path,
    decisoes_relative: str,
    decisao: str,
    perfil_nome: str,
    registered_ids,
    nucleo_aceito_sha256: str,
) -> str | None:
    """``None`` se a exceção é válida; senão, o motivo da recusa."""
    if not PERFIL_DECISAO_PATTERN.match(decisao or ""):
        return (
            f"decisão {decisao!r} fora do formato DEC-NNN-EPCNNN"
        )
    if not _PERFIL_HASH_PATTERN.match(nucleo_aceito_sha256 or ""):
        return (
            "hash do núcleo aceito ausente ou fora do formato "
            "SHA-256: exceção sem aceite específico não vale"
        )
    if decisao not in registered_ids:
        return (
            f"decisão {decisao} não registrada em registros.ids"
        )
    base = root / decisoes_relative
    if base.is_symlink() or not base.is_dir():
        return (
            f"diretório de decisões {decisoes_relative} ausente "
            "ou symlink"
        )
    candidatos = [
        path
        for path in sorted(base.glob("*.md"))
        if path.name == f"{decisao}.md"
        or path.name.startswith(f"{decisao}-")
    ]
    if not candidatos:
        return (
            f"nenhum arquivo nomeado pela decisão {decisao} em "
            f"{decisoes_relative}: exceção exige o arquivo da "
            "própria decisão, não citação em arquivo alheio"
        )
    if len(candidatos) > 1:
        return (
            f"mais de um arquivo nomeado pela decisão {decisao} "
            f"em {decisoes_relative}: aceite ambíguo não vale"
        )
    path = candidatos[0]
    if path.is_symlink() or not path.is_file():
        return f"arquivo da decisão {decisao} é symlink ou não é arquivo"
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return f"arquivo da decisão {decisao} ilegível: {exc}"
    campos = _decisao_campos(text)
    if campos is None:
        return (
            f"tabela inicial da decisão {decisao} com campo "
            "repetido e valor divergente: aceite ambíguo não vale"
        )
    if campos.get("id") != decisao:
        return (
            f"campo ID do arquivo {path.name} é "
            f"{campos.get('id')!r}, não {decisao}: decisão alheia "
            "não aceita núcleo"
        )
    status = campos.get("status", "")
    if not re.match(r"^Accepted(\s|—|-|$)", status):
        return (
            f"decisão {decisao} com Status {status!r}: só decisão "
            "Accepted do Operador aceita núcleo divergente "
            "(Proposed/Rejected não valem)"
        )
    decisor = campos.get("decisor", "")
    if (
        "operador" not in decisor.lower()
        or PERFIL_PLACEHOLDER.search(decisor)
    ):
        return (
            f"decisão {decisao} com Decisor {decisor!r}: o aceite "
            "do núcleo é do Operador do projeto cliente, nomeado "
            "no campo Decisor"
        )
    for line in text.splitlines():
        lowered = line.lower()
        if (
            perfil_nome in line
            and nucleo_aceito_sha256 in line
            and ("núcleo" in lowered or "nucleo" in lowered)
        ):
            return None
    return (
        f"decisão {decisao} sem linha explícita de aceite do "
        f"perfil {perfil_nome} com o hash do núcleo aceito "
        f"({nucleo_aceito_sha256}): exceção não se reutiliza de "
        "decisão de outro assunto nem cobre hash não nomeado"
    )
