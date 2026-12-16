"""CADENCE — base comum da ferramenta (AUD-04, Frente 2c).

O ``cadence.py`` virou orquestrador fino (CLI, subcomandos, exit
codes); cada responsabilidade vive num submódulo coeso
(``_cadence_ids``: alocação de IDs e trava do registro;
``_cadence_install``: instalação, lock e verificação de sync) e
todos consomem daqui o que é comum: a exceção da ferramenta, a
versão do pacote, os wrappers sobre a fonte única (``_schema`` /
``_primitivas``) e os nomes lógicos de layout.

Stdlib apenas. Sem pacote importável: os módulos irmãos são
carregados pelo caminho do arquivo (ver ``_load_sibling``) — nada
aqui é instalado.
"""

import importlib.util
import sys
from pathlib import Path
from typing import Any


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


_schema = _load_sibling("_schema")
_primitivas = _load_sibling("_primitivas")

# Fonte única (AUD-04, Frente 2a): schema de IDs/registro/layout em
# _schema.py, primitivas de IO/caminho/hash em _primitivas.py. Os
# nomes abaixo são reexports com a mesma semântica de antes da
# extração — quem importava da ferramenta continua importando daqui
# (via cadence.py) e os submódulos consomem de um lugar só.
schema = _schema
primitivas = _primitivas
VALID_TYPES = _schema.VALID_TYPES
ID_PATTERN = _schema.ID_PATTERN
SPEC_EPIC_PATTERN = _schema.SPEC_EPIC_PATTERN
EPIC_PATTERN = _schema.EPIC_PATTERN
REGISTRY_VERSION = _schema.REGISTRY_VERSION
LEGACY_BARE_IDS = _schema.LEGACY_BARE_IDS
PERFIS_IMPOSTOS = _schema.PERFIS_IMPOSTOS
PERFIL_POR_NOME = _schema.PERFIL_POR_NOME
LEGACY_EPIC_NUM = _schema.LEGACY_EPIC_NUM
LAYOUT_RELATIVE = _schema.LAYOUT_RELATIVE
parse_id = _schema.parse_id
repo_root = _primitivas.repo_root
replace_with_retry = _primitivas.replace_with_retry
write_json_atomic = _primitivas.write_json_atomic
normalize_line_endings = _primitivas.normalize_line_endings
hash_file = _primitivas.hash_file
has_symlink_component = _primitivas.has_symlink_component
_has_symlink_component = has_symlink_component

# Versão do pacote registrada em cadence.lock. Vive aqui, como
# constante da ferramenta, e não em arquivo de versão dentro do
# pacote. 1.1.0 foi a versão pós-v1.0 da migração entre versões
# (FTR-001-EPC005, decisão registrada). 1.1.1 é correção de campo
# autorizada pelo Product Owner em 15/12/2026 (decisão registrada):
# adoção de legado identificável em .agents/ e nomes canônicos
# dos três perfis impostos, sem localização do nome de arquivo.
# Sem avançar a versão, instalação 1.1.0 com nomes traduzidos
# continuaria se declarando vigente e a renomeação reparadora
# não teria salto de migração distinguível de "mesma versão".
# Nenhuma tag ou release nasce deste avanço: lançamento é ato do
# gate do Product Owner. 1.2.0 é a atualização minor da Tríade
# de implantação, decidida pelo Product Owner em 15/12/2026,
# 13:07 -03 (decisão registrada): capacidade nova compatível, sem
# quebra de contrato com instalações 1.x. Avançar a versão aqui
# é parte do procedimento vigente de preparação, pelo precedente
# da 1.1.1; tag v1.2.0 e release foram autorizadas pelo
# Product Owner no gate de fechamento da EPC-006 em
# 15/12/2026, 13:46 -03 (decisão registrada), sobre o commit de
# merge do PR de fechamento.
# 1.3.0 é a atualização minor das correções de campo da EPC-007,
# aprovada pelo Product Owner em 15/12/2026, 16:29 -03
# (decisão registrada): instalação autossuficiente (ferramenta dentro
# da instância), hook imperativo e reconciliação de legado
# pós-instalação. Capacidade nova compatível — formato de
# registros, IDs, manifest e perfis inalterado; o lock ganha os
# arquivos da ferramenta instalada —, sem quebra de contrato com
# instalações 1.x; tag e release só no gate do Product Owner.
# 1.3.1 é correção de campo autorizada pelo Product Owner em
# 15/12/2026, 18:22 -03 (decisão registrada): adoção e
# reconciliação reconhecem a convenção canônica
# ``Handoff-NNN-FTRNNN`` / ``Walkthrough-NNN-FTRNNN`` do
# contador por Feature, que a 1.3.0 recusava exigindo a forma
# com hífen. Patch sem comando novo; sem avançar a versão,
# instalação 1.3.0 com o critério defeituoso se declararia
# vigente e a correção não teria salto de migração
# distinguível de "mesma versão". Nenhuma tag ou release nasce
# deste avanço: lançamento é ato do gate do Product Owner.
# 1.3.2 é correção de campo aprovada pelo Product Owner em
# 15/12/2026, 18:49 -03 (decisão registrada): escopo do contador
# Handoff/Walkthrough é Épico+Feature (pasta EPC-NNN, sufixo ou
# campo desambiguam; mesmo nome em Épicos diferentes adota) e
# varredura completa do corpus real do legado TRAMA contra o
# critério de adoção/reconciliação — Spec legada
# SPEC-NNN-EPCNNN, evidências e anexos, threat model e
# classificação das famílias sem ID. Patch sem comando novo;
# sem avançar a versão, instalação 1.3.1 com o critério
# defeituoso se declararia vigente. Nenhuma tag ou release
# nasce deste avanço: lançamento é ato do gate do PO.
# 1.4.0 é atualização minor aprovada pelo Product Owner em
# 15/12/2026, 20:09-20:11 -03 (decisão registrada): fonte única
# de normalização de ID legado (gate e reconciliador traduzem
# SPEC-NNN-EPCNNN pela mesma regra) e comando novo
# sondar-legado, diagnóstico somente leitura antes e depois
# da instalação. Capacidade nova compatível, sem quebra de
# contrato com instalações 1.x; tag e release v1.4.0
# pré-aprovadas pelo PO em 20:11 -03 salvo mudança de
# escopo ou de semver, sobre o commit aprovado.
PACKAGE_VERSION = "1.4.0"

# Saltos de migração suportados e provados por fixture
# (FTR-001-EPC005, C5/C6; decisão registrada; decisão registrada):
# 1.1.1 -> 1.2.0 é o salto da atualização minor da Tríade,
# compatível com instalações 1.x, e 1.0.0 -> 1.2.0 e
# 1.1.0 -> 1.2.0 continuam suportados e provados, para quem
# ainda está numa release anterior não precisar de cópia
# intermediária da ferramenta. Versão fora desta lista e da
# vigente — desconhecida, maior ou salto não provado — falha
# fechada na migração, sem tocar em nada.
# 1.2.0 -> 1.3.0 é o salto das correções de campo da EPC-007
# (decisão registrada); os saltos anteriores continuam suportados e
# provados, agora para a 1.3.0, para quem ainda está numa release
# anterior não precisar de cópia intermediária da ferramenta.
# 1.3.0 -> 1.3.1 é o salto da correção do critério de ID
# Handoff/Walkthrough (decisão registrada); os saltos anteriores
# continuam suportados e provados, agora para a 1.3.1.
# 1.3.1 -> 1.3.2 é o salto da correção do escopo do contador
# e da varredura do corpus legado (decisão registrada); os saltos
# anteriores continuam suportados e provados, agora para a
# 1.3.2.
# 1.3.2 -> 1.4.0 é o salto da atualização minor da fonte
# única e da sondagem (decisão registrada); os saltos anteriores
# continuam suportados e provados, agora para a 1.4.0.
MIGRATION_SUPPORTED_FROM = (
    "1.0.0", "1.1.0", "1.1.1", "1.2.0", "1.3.0", "1.3.1",
    "1.3.2",
)


class RegistryCorrupted(Exception):
    """O registro de IDs não pode ser lido ou é inconsistente."""


class HookSemGit(RegistryCorrupted):
    """Alvo sem hook Git aplicável: exceção declarada, não conflito.

    Só duas situações: o alvo não é repositório Git, ou é
    subdiretório de um repositório (o hook é da raiz; escrever no
    pai seria fora do escopo declarado). ``init``/``migrate``
    declaram o hook não instalado com o motivo e seguem — é a
    única exceção legítima ao hook imperativo. Qualquer outro
    ``RegistryCorrupted`` do hook em repositório Git (registro de
    substituições corrompido, caminho não-regular, configuração
    ilegível) falha fechado: exit diferente de zero, nunca sucesso
    com hook legado ativo (correção EPC-007 após revisão
    independente reprovada no PR #83, bloqueante B3).
    """


def load_layout(root: Path) -> dict[str, Any]:
    """Layout da raiz (fonte única: ``_schema.load_layout``)."""
    return _schema.load_layout(root, RegistryCorrupted)


def resolve_contained(base: Path, relative: str, *, what: str) -> Path:
    """Contenção na raiz (fonte única: ``_primitivas.resolve_contained``).

    Um caminho do layout que resolve para fora da raiz é layout
    corrompido (``RegistryCorrupted``, exit 1), antes de qualquer
    leitura destrutiva ou escrita.
    """
    return _primitivas.resolve_contained(
        base, relative, what=what, error=RegistryCorrupted
    )


def ids_path(root: Path) -> Path:
    """Caminho do registro de IDs, lido do layout pelo nome lógico."""
    layout = load_layout(root)
    relative = _schema.ids_relative(layout, RegistryCorrupted)
    return resolve_contained(root, relative, what="registros.ids")


def load_registry(path: Path) -> dict[str, Any]:
    """Lê e valida o registro de IDs; falha com exit 1 se corrompido.

    Fonte única: ``_schema.load_registry`` — a mesma validação do
    gate, incluindo ``date`` e ``provenance`` em cada entrada
    (assimetria encerrada na FTR-003-EPC005, item 4e,
    decisão registrada). Chave JSON duplicada é rejeitada, como no
    gate (PR #47).
    """
    return _schema.load_registry(path, RegistryCorrupted)


def write_registry_atomic(path: Path, registry: dict[str, Any]) -> None:
    """Grava o registro de forma atômica (temp + replace)."""
    write_json_atomic(path, registry, prefix=".ids.json.")


def _layout_name(layout: dict[str, Any], section: str, key: str) -> str:
    """Um nome lógico do layout (``roots.<key>`` ou ``lock``), validado."""
    if section:
        container = layout.get(section)
        if not isinstance(container, dict):
            raise RegistryCorrupted(
                f"layout.json sem a seção '{section}'"
            )
        value = container.get(key)
        logical = f"{section}.{key}"
    else:
        value = layout.get(key)
        logical = key
    if not isinstance(value, str) or not value:
        raise RegistryCorrupted(
            f"layout.json sem o nome lógico '{logical}'"
        )
    return value


def layout_names() -> dict[str, str]:
    """Nomes lógicos de layout lidos da fonte (repo da ferramenta).

    O layout é lido da raiz onde a ferramenta está — o repo do
    pacote ou, rodando da cópia instalada (EPC-007), o próprio
    projeto cliente, cuja instância carrega o layout gerado.
    """
    layout = load_layout(repo_root())
    names = {
        key: _layout_name(layout, "roots", key)
        for key in (
            "metodo",
            "templates",
            "ferramenta",
            "ferramenta_instalada",
            "instancia",
            "registros",
            "docs",
            "hooks",
        )
    }
    # Estrutura de registros do projeto-alvo (FTR-006-EPC002): o
    # instalador cria o esqueleto e o `id alloc --target` aloca no
    # registro do alvo; os caminhos vêm do layout da fonte, como os
    # demais — o alvo não tem layout próprio antes de instalado.
    for key in (
        "ids",
        "contexto",
        "assinatura_codigo",
        "seguranca_conformidade",
        "decisoes",
        "adrs",
        "specs",
        "handoffs",
        "walkthroughs",
        "features",
        "historico",
        "manifest_historico",
        "orientacao",
    ):
        names[key] = _layout_name(layout, "registros", key)
    names["lock"] = _layout_name(layout, "", "lock")
    return names
