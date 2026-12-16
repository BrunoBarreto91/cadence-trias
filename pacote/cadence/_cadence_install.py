"""CADENCE — instalação, lock e verificação de sync (AUD-04, Frente 2c).

Responsabilidade única: gerar ``instancia/`` a partir de
``pacote/`` (cópias byte a byte de ``metodo/`` e ``templates/``,
symlinks rejeitados, cache de execução fora da distribuição),
escrever e validar ``cadence.lock`` (incluindo a seção ``perfis``
com marcadores e hash do núcleo dos três perfis impostos,
FTR-004-EPC005) e verificar o sync (instância
× lock, ``pacote_hash`` e o espelho instância × pacote nomeando os
dois caminhos). O ``init`` (FTR-006-EPC002, instalador mínimo da
sub-decisão 4.3 da decisão registrada) instala além disso a estrutura
de registros no projeto-alvo, idempotente e sem apagar o que o
projeto já registrou; o ``sync`` só regenera as cópias geradas da
mesma versão. O ``migrate`` (FTR-001-EPC005) é o fluxo de
atualização entre versões: plano declarado, saltos suportados
provados por fixture, preservação byte a byte do projeto
(renomeação declarada de perfil com nome legado traduzido ao
nome canônico incluída, decisão registrada), fail-closed e
reversibilidade por staging com backup (decisão registrada). O ``uninstall``
(FTR-002-EPC005) é o fluxo inverso: inventário exato e confirmação
explícita antes de apagar, remoção do gerado, do lock e do hook
local, preservação por padrão de registros e das cópias
preenchidas dos três perfis impostos — remoção só por opção
explícita e nomeada — e fail-closed por item divergente, sem
apagar nada fora da contenção do alvo (decisão registrada). A CLI
(mensagens e exit
codes) fica no orquestrador ``cadence.py``; aqui só regra, com
``RegistryCorrupted`` como canal de erro e divergências como lista de strings.

Stdlib apenas. Sem pacote importável: os módulos irmãos são
carregados pelo caminho do arquivo (ver ``_load_sibling``).
"""

import contextlib
import hashlib
import importlib.util
import json
import os
import re
import shutil
import sys
import tempfile
from datetime import date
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


_base = _load_sibling("_cadence_base")
# O uninstall completo reutiliza o ciclo de vida do hook local
# (conteúdo canônico, configuração só local, terceiros preservados)
# em vez de duplicar a regra: _cadence_hook só depende da base,
# sem ciclo com este módulo.
_hook = _load_sibling("_cadence_hook")
_ids = _load_sibling("_cadence_ids")

RegistryCorrupted = _base.RegistryCorrupted
PACKAGE_VERSION = _base.PACKAGE_VERSION
MIGRATION_SUPPORTED_FROM = _base.MIGRATION_SUPPORTED_FROM
REGISTRY_VERSION = _base.REGISTRY_VERSION
load_registry = _base.load_registry
repo_root = _base.repo_root
write_json_atomic = _base.write_json_atomic
hash_file = _base.hash_file
has_symlink_component = _base.has_symlink_component
resolve_contained = _base.resolve_contained
layout_names = _base.layout_names
PERFIS_IMPOSTOS = _base.PERFIS_IMPOSTOS
PERFIL_POR_NOME = _base.PERFIL_POR_NOME
_schema = _base.schema


def _is_cache(relative: Path) -> bool:
    """True para cache de execução: ``__pycache__/`` e bytecode."""
    return "__pycache__" in relative.parts or relative.suffix in (
        ".pyc",
        ".pyo",
    )


def tree_files(base: Path) -> dict[str, str]:
    """Mapa caminho-relativo-posix -> sha256 dos arquivos sob ``base``.

    Symlinks são rejeitados (``RegistryCorrupted``), nunca seguidos:
    ``is_file()`` retorna True para symlink apontando para arquivo
    regular, e o conteúdo apontado seria lido, hasheado e copiado —
    um symlink em pacote/ ou instancia/ apontando para fora (ex.:
    ~/.ssh) vazaria conteúdo externo para o lock e para a instância.

    Decisão: rejeitar (erro) em vez de ignorar. Ignorar seria
    silencioso e não determinístico — o arquivo existiria no disco
    sem estar no lock, e o ``install()`` ainda o copiaria via
    ``copytree`` (que segue symlinks com ``symlinks=False``). O erro
    é explícito, reproduzível e obriga a remoção do link. A rejeição
    vale para o próprio ``base``, para o link em si e para links em
    diretórios ancestrais (o ``rglob`` desce em diretório symlinkado).
    """
    if base.is_symlink():
        raise RegistryCorrupted(
            f"symlink não permitido na árvore: {base}"
        )
    files = {}
    for path in sorted(base.rglob("*")):
        if has_symlink_component(path, base):
            raise RegistryCorrupted(
                f"symlink não permitido na árvore: {path}"
            )
        if _is_cache(path.relative_to(base)):
            # Cache de execução não é conteúdo: fora do lock, da
            # instância e da comparação de espelho (filtro de
            # empacotamento da distribuição, FTR-006-EPC002). A
            # rejeição de symlink acima vem antes do filtro: link
            # disfarçado de cache continua erro, não silêncio.
            continue
        if path.is_file():
            files[path.relative_to(base).as_posix()] = hash_file(path)
    return files


# Árvores instaladas na instância do projeto cliente (EPC-007,
# FTR-001-EPC007): método, templates e a própria ferramenta. Sem a
# ferramenta dentro do projeto, operar exigia a pasta externa do
# pacote — caminho literal, autorização fora do repo e cópia
# temporária da árvore, como provou o campo em 15/12/2026.
INSTALLED_TREES = ("metodo", "templates", "ferramenta")


def _source_dir(
    source_root: Path, names: dict[str, str], dirname: str
) -> Path:
    """Diretório-fonte de uma árvore instalada, na fonte ou na instância.

    Rodando do pacote, a fonte é ``pacote/metodo``,
    ``pacote/templates`` e ``pacote/cadence`` (nomes lógicos do
    layout). Rodando da cópia instalada no cliente
    (``roots.ferramenta_instalada``), não há ``pacote/``: a fonte é a
    própria instância gerada — ``instancia/metodo``,
    ``instancia/templates`` e ``instancia/ferramenta`` — conferida
    contra o lock pelo ``sync --check``. É isso que torna a
    instalação autossuficiente sem pasta externa. Ausente nos dois
    lugares é fonte corrompida, fail-closed nomeando os caminhos.
    """
    primary = names[dirname]
    fallback = (
        names["ferramenta_instalada"]
        if dirname == "ferramenta"
        else f"{names['instancia']}/{dirname}"
    )
    for relative in (primary, fallback):
        candidate = resolve_contained(
            source_root, relative, what=f"roots.{dirname}"
        )
        if candidate.is_dir() and not candidate.is_symlink():
            return candidate
    raise RegistryCorrupted(
        f"diretório do pacote não encontrado: {primary} nem "
        f"{fallback} em {source_root}; nada foi alterado"
    )


def package_files(source_root: Path, names: dict[str, str]) -> dict[str, str]:
    """Mapa caminho-relativo-da-instância -> sha256 do conteúdo instalável.

    A árvore do pacote, para fins do lock, é o conteúdo instalável:
    ``metodo/`` + ``templates/`` + ``ferramenta/`` (EPC-007: a
    ferramenta instalada dentro do projeto, operável e verificável
    sem a pasta externa do pacote). O lock registra hash de cada
    arquivo da ferramenta instalada; a cópia externa aprovada
    continua sendo a prova de procedência — ferramenta adulterada
    que minta sobre o próprio hash é limite declarado, e o
    ``sync --check`` a partir da cópia externa é a conferência
    independente. Os hashes são sobre o conteúdo com quebras de
    linha normalizadas para LF (ver ``hash_file``): LF e CRLF do
    mesmo conteúdo têm o mesmo hash.
    """
    files = {}
    for dirname in INSTALLED_TREES:
        base = _source_dir(source_root, names, dirname)
        for relative, digest in tree_files(base).items():
            files[f"{dirname}/{relative}"] = digest
    return files


def package_hash(files: dict[str, str]) -> str:
    """SHA-256 da árvore do pacote: entradas ordenadas por caminho.

    Cada entrada contribui com ``"<caminho>\\0<sha256>\\n"`` (UTF-8).
    """
    digest = hashlib.sha256()
    for relative in sorted(files):
        digest.update(
            f"{relative}\0{files[relative]}\n".encode()
        )
    return digest.hexdigest()


def build_lock(
    files: dict[str, str], perfis: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Lock a partir do mapa de arquivos do conteúdo instalável.

    Com ``perfis``, registra também a trava do núcleo dos três
    perfis impostos (template, hash do núcleo e sequência de
    marcadores por perfil, FTR-004-EPC005): é contra esse registro
    — e contra o template original somente leitura — que o gate
    compara o núcleo do perfil preenchido, fail-closed.
    """
    lock = {
        "pacote_version": PACKAGE_VERSION,
        "pacote_hash": package_hash(files),
        "files": files,
    }
    if perfis is not None:
        lock["perfis"] = perfis
    return lock


def perfis_lock(
    source_root: Path, names: dict[str, str]
) -> dict[str, Any]:
    """Seção ``perfis`` do lock, a partir dos templates da fonte.

    Template de perfil ausente, symlink ou sem a trava do núcleo
    (marcadores inválidos) é fonte corrompida: falha nomeando o
    perfil antes de qualquer escrita, nunca lock sem trava.
    """
    perfis = {}
    for perfil in PERFIS_IMPOSTOS:
        template = (
            _source_dir(source_root, names, "templates")
            / perfil["template"]
        )
        if template.is_symlink() or not template.is_file():
            raise RegistryCorrupted(
                f"template do perfil imposto {perfil['nome']} "
                f"ausente na fonte: {template}; nada foi alterado"
            )
        try:
            text = template.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise RegistryCorrupted(
                f"template do perfil imposto {perfil['nome']} "
                f"ilegível ({template}): {exc}; nada foi alterado"
            ) from exc
        trechos, erros = _schema.parse_perfil(text)
        if erros:
            raise RegistryCorrupted(
                f"template do perfil imposto {perfil['nome']} sem "
                "trava do núcleo válida: "
                + "; ".join(erros)
                + "; nada foi alterado"
            )
        perfis[perfil["nome"]] = _schema.perfil_lock_entry(
            perfil, trechos
        )
    return perfis


def _validate_perfis_lock(perfis: Any) -> None:
    """Valida a forma da seção ``perfis`` do lock, se presente.

    Lock antigo, sem a seção, continua legível aqui (a ausência é
    divergência nomeada no ``sync --check`` e achado do gate, não
    erro de leitura); seção presente com forma errada é lock
    corrompido, fail-closed.
    """
    if perfis is None:
        return
    if not isinstance(perfis, dict):
        raise RegistryCorrupted(
            "cadence.lock com seção 'perfis' que não é um objeto"
        )
    for nome, entry in perfis.items():
        if not isinstance(entry, dict):
            raise RegistryCorrupted(
                f"cadence.lock: perfis.{nome} não é um objeto"
            )
        for field in ("template", "nucleo_sha256"):
            if not isinstance(entry.get(field), str) or not entry[field]:
                raise RegistryCorrupted(
                    f"cadence.lock: perfis.{nome} sem '{field}'"
                )
        marcadores = entry.get("marcadores")
        if not isinstance(marcadores, list) or not all(
            isinstance(item, str) for item in marcadores
        ):
            raise RegistryCorrupted(
                f"cadence.lock: perfis.{nome} sem 'marcadores'"
            )
        excecao = entry.get("excecao_operador")
        if excecao is not None:
            if not isinstance(excecao, dict) or not all(
                isinstance(excecao.get(field), str)
                and excecao[field]
                for field in ("decisao", "nucleo_aceito_sha256")
            ):
                raise RegistryCorrupted(
                    f"cadence.lock: perfis.{nome}.excecao_operador "
                    "sem 'decisao'/'nucleo_aceito_sha256'"
                )


def _validate_lock(lock: Any) -> dict[str, Any]:
    """Valida a forma do lock lido (``pacote_hash`` e ``files``)."""
    if not isinstance(lock, dict):
        raise RegistryCorrupted("cadence.lock não é um objeto JSON")
    pacote_hash = lock.get("pacote_hash")
    if not isinstance(pacote_hash, str) or not pacote_hash:
        raise RegistryCorrupted("cadence.lock sem 'pacote_hash'")
    files = lock.get("files")
    if not isinstance(files, dict) or not all(
        isinstance(key, str) and isinstance(value, str)
        for key, value in files.items()
    ):
        raise RegistryCorrupted("cadence.lock sem a seção 'files'")
    _validate_perfis_lock(lock.get("perfis"))
    return lock


def load_lock(path: Path) -> dict[str, Any]:
    """Lê e valida o lock; falha com exit 1 se ausente ou corrompido.

    Exige ``pacote_hash`` e ``files``. Não exige nem confere
    ``pacote_version``: a ferramenta nunca valida a própria versão.
    Chave JSON duplicada é rejeitada nomeando o arquivo, com a
    mesma paridade do registro de IDs e do layout (item 3j do
    backlog, FTR-003-EPC005): antes, ``json.load`` padrão fazia a
    última ocorrência vencer em silêncio, inclusive num hash do
    mapa ``files`` ou da seção ``perfis``. Erro de forma também
    nomeia o arquivo.
    """
    lock = _schema.load_json_file_no_duplicates(
        path, RegistryCorrupted, rotulo="cadence.lock"
    )
    try:
        return _validate_lock(lock)
    except RegistryCorrupted as exc:
        raise RegistryCorrupted(f"{exc} ({path})") from None


def _copy_no_symlink(src, dst):
    """``copy_function`` do ``copytree`` que rejeita symlinks.

    Segunda camada da rejeição de symlinks (a primeira é o
    ``tree_files`` em ``package_files``, antes da cópia): se um link
    for criado entre a varredura e a cópia, a cópia do arquivo
    apontado é barrada aqui, em vez de vazar o conteúdo externo para
    a instância. Diretório symlinkado criado nessa mesma janela
    continua sendo um resíduo de TOCTOU (ver relatório da auditoria):
    o ``copytree`` o atravessa, mas o próximo ``sync --check`` ou
    ``init`` rejeita a árvore.
    """
    if os.path.islink(src):
        raise RegistryCorrupted(
            f"symlink não permitido na árvore: {src}"
        )
    return shutil.copy2(src, dst)


def _remove_instancia(instancia: Path) -> None:
    """Remove a instância anterior (arquivo, symlink ou árvore)."""
    if instancia.is_symlink() or instancia.is_file():
        instancia.unlink()
    elif instancia.is_dir():
        try:
            shutil.rmtree(instancia)
        except OSError:
            # Diretório vazio (staging recém-criado) sai por rmdir
            # mesmo se a remoção de árvore falhar.
            instancia.rmdir()


def _copy_instancia(
    source_root: Path, names: dict[str, str], instancia: Path
) -> None:
    """Copia método, templates e ferramenta para a instância.

    A cópia nasce em staging ao lado do destino e só então substitui
    a instância anterior: rodando da ferramenta instalada, a fonte
    é a própria instância (EPC-007) e remover antes de copiar
    apagaria a fonte no meio da operação. Falha na cópia preserva a
    instância anterior byte a byte e remove o staging.
    """
    instancia.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(
        tempfile.mkdtemp(
            dir=str(instancia.parent), prefix=".cadence-instancia-"
        )
    )
    residuo = None
    try:
        nova = staging / "instancia"
        for dirname in INSTALLED_TREES:
            shutil.copytree(
                _source_dir(source_root, names, dirname),
                nova / dirname,
                copy_function=_copy_no_symlink,
                ignore=shutil.ignore_patterns(
                    "__pycache__", "*.pyc", "*.pyo"
                ),
            )
        _remove_instancia(instancia)
        os.rename(nova, instancia)
    finally:
        try:
            shutil.rmtree(staging, ignore_errors=True)
        except OSError:
            # Limpeza do staging não desfaz nem mascara a cópia:
            # resíduo declarado a quem chamou.
            residuo = staging
    return residuo


# Pastas do esqueleto de registros instalado no projeto-alvo, pelos
# nomes lógicos do layout. As pastas por Épico (handoffs_por_epico e
# afins) nascem com o primeiro Épico do projeto, não na instalação:
# esqueleto é a estrutura, não história inventada.
SCAFFOLD_DIRS = (
    "decisoes",
    "adrs",
    "specs",
    "handoffs",
    "walkthroughs",
    "features",
    "historico",
)

# Perfis impostos (FTR-004-EPC005, decisão registrada): o init cria a
# cópia preenchível dos três perfis — project-context,
# code-signature e security-compliance — nos caminhos canônicos do
# layout (registros.contexto, registros.assinatura_codigo e
# registros.seguranca_conformidade), sem opção de pular nenhum.
# Perfil já existente é preservado byte a byte (preenchido ou
# pré-existente sem prova de geração, com tratamento declarado na
# orientação e no manifest); o que falta é criado do template.
# Nome do template é convenção do pacote; destino é nome lógico do
# layout. A definição dos três vive na fonte única (_schema).
CONTEXT_TEMPLATE = "project-context.md"


# --- Adoção de registros pré-existentes e orientação inicial ---
# decisão registrada e decisão registrada (detecção do legado TRAMA,
# diretriz do Product Owner na decisão registrada): projeto que já usa
# aspectos da metodologia chega com registros e numeração
# próprios. Reiniciar a numeração do 1 sobreporia IDs idênticos
# aos antigos (citação ambígua, gate sem distinguir, ids.json com
# uma entrada para dois registros). O init, só na primeira
# instalação (sem cadence.lock), detecta registros pré-existentes
# nos caminhos conhecidos, move-os para registros.historico
# preservando o caminho de origem, registra os IDs como histórico
# com proveniência no manifest e em registros.ids, e a alocação
# continua acima do maior número de cada escopo. Nada é
# renumerado nem apagado; ambiguidade falha fechada antes de
# qualquer escrita.
#
# Termo TRAMA (token inteiro, plural aceito, qualquer caixa, em
# qualquer componente do caminho — diretório ou nome — ou no
# conteúdo) em arquivo Markdown pré-existente (.md ou .markdown,
# extensão sem distinção de caixa) do escopo declarado — raiz do
# projeto, árvores de registros/ e docs/ do layout e registros
# identificáveis do método legado em .agents/, fora do histórico
# e da instância gerada — é evidência imediata de método legado:
# sob registros/ e docs/ o arquivo é adotado para o histórico
# mesmo sem ID no nome; em .agents/ só é adotado o registro
# identificável (ID canônico no nome, ou termo TRAMA sob
# diretório de registros), porque .agents/ também guarda a
# integração vigente do projeto e definição de agente que apenas
# cita o método anterior não é registro legado para mover — nela
# a evidência é declarada sem movimentação, como na raiz, no
# contexto canônico e na orientação inicial pré-existente,
# arquivos de entrada preservados, e nada dela é vigente sem
# decisão registrada do projeto (correção de campo do Product
# Owner, 15/12/2026, decisão registrada: projeto com TRAMA em
# .agents/ — EPC-001/002/006, Specs, Handoffs e Walkthroughs —
# adotou 0 registros porque o escopo parava em registros/+docs/,
# e a numeração antiga ficou livre para sobreposição).
# Orientação pré-existente na primeira instalação não tem lock
# nem manifest que prove ter sido gerada pelo CADENCE:
# excluí-la pelo caminho e declarar no manifest que nada foi
# detectado seria presumir a geração que
# falta provar (correção da revisão da FTR-001-EPC004). Arquivo
# gerado pelo CADENCE nunca dispara a detecção porque a instância
# fica fora do escopo e adoção e detecção só rodam na primeira
# instalação: a reexecução idempotente, com lock presente, não
# reclassifica a própria instalação nem a orientação que ela
# gerou.
#
# ID afirmado fora do formato canônico — caixa baixa ou mista,
# número com menos de três dígitos (DEC-7, DEC-07), número de
# Épico fora da largura canônica (EPC-0001, decisão registrada1),
# separador trocado ou sufixo de Épico malformado — em nome de
# arquivo ou em campo ID / ID da Feature, em qualquer arquivo do
# escopo, é ambiguidade de numeração e recusa a instalação antes
# de qualquer escrita (fail-closed, sem normalizar em silêncio):
# adotar ou ignorar dec-007 deixaria a alocação seguinte livre
# para sobrepor DEC-007. Duplicidade mista (DEC-007 e dec-007)
# recusa pelo mesmo caminho, nomeando a forma normalizada.
#
# Exceção canônica de Handoff/Walkthrough (decisão registrada,
# correção de campo da v1.3.1): a convenção decidida pelo
# Product Owner para o contador por Feature é
# ``Handoff-NNN-FTRNNN`` / ``Walkthrough-NNN-FTRNNN`` — sem
# hífen entre FTR e o número da Feature, sufixo de Épico
# opcional ``-EPCNNN`` e slug descritivo opcional —, a forma do
# legado TRAMA (decisão registrada) e do Método. Adoção e
# reconciliação reconhecem essa forma como canônica, ao lado da
# forma com hífen dos registros vigentes
# (``Handoff-NNN-FTR-NNN-EPCNNN``); o ID associado registrado
# continua ``FTR-NNN`` ou ``FTR-NNN-EPCNNN``, ocupando a
# numeração da Feature. Recusar a forma do campo exigindo
# ``Handoff-001-FTR-001`` foi o defeito: o critério tratava a
# convenção vigente como ambiguidade. Ambiguidade real segue
# fail-closed sem tocar nada: caixa baixa ou mista, separador
# ``_``, número fora da largura canônica ou 000, sufixo de
# Épico malformado ou colado, slug que afirma outro FTR/EPC e
# mesmo contador da mesma Feature reivindicado por dois
# arquivos — inclusive um em cada forma.
#
# Escopo do contador e corpus real do legado
# (decisão registrada, correção de campo da v1.3.2): o escopo do
# contador de Handoff/Walkthrough é Épico + Feature, não
# global. A evidência de campo foi
# ``.agents/handoffs/EPC-001/Handoff-001-FTR003.md`` e
# ``.agents/handoffs/EPC-002/Handoff-001-FTR003.md`` recusados
# como mesmo contador: FTR-003 da EPC-001 e FTR-003 da
# EPC-002 são Features distintas e a pasta do Épico
# (topologia pasta do tipo > subpasta EPC-XXX) desambigua. O
# Épico do escopo vem do sufixo ``-EPCNNN`` do nome, da pasta
# ``EPC-NNN`` do caminho ou do campo ID/ID da Feature com
# sufixo, conferidos entre si: fontes divergentes, pasta de
# Épico fora da forma canônica ou pastas de Épicos distintos
# no mesmo caminho são ambiguidade real fail-closed; campo
# com Feature nua confere pelo número e o escopo é o da pasta
# ou do sufixo. Associado registrado passa a
# ``FTR-NNN-EPCNNN`` quando o Épico é conhecido, ocupando a
# numeração da Feature certa; sem Épico conhecido, o associado
# nu segue no escopo histórico do primeiro Épico. Mesmo nome
# em Épicos diferentes adota; mesmo contador no mesmo
# Épico+Feature reivindicado por dois arquivos — inclusive um
# em cada forma, com slugs distintos ou associado nu contra o
# do primeiro Épico — segue recusando sem tocar nada.
#
# Varredura do corpus real do projeto cliente (decisão registrada)
# contra o critério, família a família, para encerrar a
# sequência de travas arquivo a arquivo: Épicos
# ``.agents/epics/EPC-001..007.md`` adotam e a numeração
# continua acima de EPC-007; Specs legadas
# ``SPEC-NNN-EPCNNN`` (``.agents/specs/SPEC-001-EPC001.md`` ..
# ``SPEC-007-EPC007.md``), no nome e em campo ID, são forma
# canônica do legado e adotam registrando a identidade
# vigente ``EPC-NNN-SPEC-NNN`` — o registro de IDs continua
# recusando ``SPEC-NNN-EPCNNN`` como ID vigente, a adoção é
# que traduz a história sem renomear o arquivo; Features
# ``FTR-NNN-EPCNNN`` sob ``features/EPC-NNN/``, Handoffs e
# Walkthroughs sob ``handoffs|walkthroughs/EPC-NNN/`` e ADRs
# ``ADR-0001..0010`` sob ``docs/decisions/`` adotam, com pasta
# de Épico divergente do sufixo recusando; evidências
# ``.agents/evidences/EPC-NNN/Evidence-NNN-FTRNNN.md`` e os
# anexos (``.png``/``.mp4`` com sufixos) sob ``evidences/``
# adotam como histórico preservando o caminho — anexo fora de
# ``evidences/`` é fora de escopo —, com o mesmo escopo
# Épico+Feature e duplicidade do documento principal no mesmo
# escopo recusando; threat model ``TM-NNN-*.md`` adota como
# documento histórico sem ID registrável (TM não é tipo do
# registro de IDs nem tem alocação), duplicidade de número
# recusando; ``adr-template.md``/``README.md`` sob
# ``decisions/`` e documento sob diretório de registros só
# adotam com o termo TRAMA, como antes; docs, knowledge, ux,
# method, rules (inclusive os perfis legados em
# ``.agents/method/`` e ``.agents/rules/``), skills e tools
# sem ID de registro são integração/conhecimento do projeto:
# Markdown que cita TRAMA fora de diretório de registros é
# evidência declarada sem movimentação, sem o termo é fora de
# escopo, e não-Markdown (hooks, testes ``.mjs``, wireframes
# ``.html``, referências ``.mp4``/``.png``/``.jpg`` fora de
# ``evidences/``) é fora de escopo. Nenhuma família legítima
# do corpus trava; recusa nomeada só para ambiguidade real:
# forma fora do canônico, fontes de Épico divergentes, mesmo
# ID ou mesmo contador no mesmo escopo em dois arquivos,
# campo divergente do nome, colisão com vigente e symlink de
# registro.
ADOPTION_SCAN_ROOTS = ("registros", "docs")
# Raiz de integração onde o método legado também guarda registros
# (decisão registrada). Não é nome lógico do layout: .agents/ é
# convenção de integração do projeto adotante, não topologia do
# CADENCE, e nada é instalado nela.
AGENTS_LEGACY_ROOT = ".agents"
INTEGRATION_SIGNALS = (
    ".agents",
    ".github/agents",
    "AGENTS.md",
    "CLAUDE.md",
    ".cursor",
    ".githooks",
    "n8n",
)
# Extensão Markdown do escopo: .md e .markdown, sem distinção de
# caixa (.MD, .Markdown). A caixa da extensão não é caixa do ID:
# DEC-007.MD afirma o ID canônico; dec-007.md, não.
_MARKDOWN_FILE = re.compile(r"^(.*)\.(?:md|markdown)$", re.IGNORECASE)
# Gramáticas de ID afirmado no nome, tolerantes na captura para
# reconhecer a tentativa (qualquer caixa, separador - ou _ ou
# ausente) e estritas na validação: a forma capturada tem de ser
# byte a byte a forma canônica normalizada, senão é recusa
# nomeada — nunca identidade ignorada nem normalizada em silêncio.
# Sufixo malformado entra na captura (DEC-007-epc001, dígitos
# colados ao EPC; EPC-001-spec-001) e recusa na validação; slug
# descritivo após ID completo ou nu (EPC-002-SPEC-001-epc-002-...,
# SPEC-001-epc-001-fundacao) é slug legítimo: o ID nu ocupa o
# escopo do primeiro Épico e nenhum número fica livre por cima.
_SPEC_FILE = re.compile(
    r"^(epc[-_]?\d+[-_]spec[-_]?\d+)(?:([-_.].*))?$", re.IGNORECASE
)
# Spec legada do TRAMA (decisão registrada): ``SPEC-NNN-EPCNNN``,
# slug descritivo opcional. É forma canônica do legado na
# adoção/reconciliação e registra a identidade vigente
# ``EPC-NNN-SPEC-NNN``; variante fora da forma (caixa,
# separador, largura, Épico com hífen) recusa nomeando a forma
# legada normalizada, como qualquer ID fora do canônico.
_LEGACY_SPEC_FILE = re.compile(
    r"^(spec[-_]?\d+[-_]epc[-_]?\d+)(?:([-_.].*))?$", re.IGNORECASE
)
_LEGACY_SPEC_PREFIX = re.compile(
    r"^spec[-_]?(\d+)[-_]epc[-_]?(\d+)", re.IGNORECASE
)
# Evidência legada (decisão registrada): documento principal
# ``Evidence-NNN-FTRNNN[-EPCNNN]`` e anexos com sufixo e outra
# extensão, mesmo contador por Feature do Handoff. A gramática
# casa o nome inteiro, com a extensão no slug, para o anexo
# ``Evidence-001-FTR001-screenshot.png`` associar a mesma
# Feature sem virar duplicidade do documento principal.
_EVIDENCE_FILE = re.compile(
    r"^(evidence)([-_])(\d+)([-_])"
    r"(ftr[-_]?\d+(?:[-_]epc\d+)?)((?:[-_.].*)?)$",
    re.IGNORECASE,
)
_EVIDENCE_PREFIX = re.compile(
    r"^(evidence)[-_](\d+)[-_]"
    r"ftr([-_]?)(\d+)(?:[-_]?epc(\d+))?",
    re.IGNORECASE,
)
# Threat model legado (decisão registrada): ``TM-NNN-slug`` é
# registro identificável do método legado, sem ID registrável
# no registro de IDs; variante fora da forma recusa nomeando
# a normalizada, duplicidade de número recusa na varredura.
_TM_FILE = re.compile(
    r"^(tm[-_]?\d+)(?:([-_.].*))?$", re.IGNORECASE
)
_TM_PREFIX = re.compile(r"^tm[-_]?(\d+)", re.IGNORECASE)
# Handoff/Walkthrough: os separadores são capturados para a
# validação byte a byte não reconstruí-los em silêncio
# (``Handoff_001-FTR001`` recusa, não vira forma canônica).
_HANDOFF_FILE = re.compile(
    r"^(handoff|walkthrough)([-_])(\d+)([-_])"
    r"(ftr[-_]?\d+(?:[-_]epc\d+)?)(?:([-_.].*))?$",
    re.IGNORECASE,
)
_RECORD_FILE = re.compile(
    r"^((epc|adr|dec|ftr|spec)[-_]?\d+(?:[-_]epc\d+)?)"
    r"(?:([-_.].*))?$",
    re.IGNORECASE,
)
# Prefixo ID-like sem slug válido (DEC-007extra, DEC007x): a
# tentativa de ID continua reconhecida para recusar, em vez de o
# arquivo passar como documento comum e a alocação sobrepor.
_SPEC_PREFIX = re.compile(
    r"^epc[-_]?(\d+)[-_]spec[-_]?(\d+)", re.IGNORECASE
)
# O separador após FTR é capturado: a forma normalizada da
# recusa preserva a convenção afirmada (``FTR001`` colado ou
# ``FTR-001`` com hífen), e Épico colado ao número
# (``FTR001EPC002``) entra na captura para recusar nomeando o
# sufixo, em vez de sumir da forma normalizada.
_HANDOFF_PREFIX = re.compile(
    r"^(handoff|walkthrough)[-_](\d+)[-_]"
    r"ftr([-_]?)(\d+)(?:[-_]?epc(\d+))?",
    re.IGNORECASE,
)
# Slug que afirma outro FTR/EPC (``-EPC-002``, ``-epc002``,
# ``-FTR002``) após o associado é ambiguidade de numeração, não
# descrição: o associado ocuparia um escopo e o slug afirmaria
# outro. Slug descritivo comum segue legítimo.
_HANDOFF_AMBIGUOUS_SLUG = re.compile(
    r"^[-_.](?:epc|ftr)[-_]?(\d)", re.IGNORECASE
)
_RECORD_PREFIX = re.compile(
    r"^(epc|adr|dec|ftr|spec)[-_]?(\d+)"
    r"(?:[-_]epc(\d+))?",
    re.IGNORECASE,
)
# Campo ID / ID da Feature em tabela, rótulo sem distinção de
# caixa; o valor capturado é o primeiro token da célula, sem
# crases nem negrito. Placeholder (DEC-NNN-EPCNNN) e texto que não
# afirma ID de tipo conhecido não casam a gramática de ID e são
# ignorados; valor ID-like fora do formato canônico recusa.
_ID_FIELD = re.compile(
    r"^\|\s*ID\s*\|\s*[`*]*([^\s|`*]+)", re.M | re.IGNORECASE
)
_FEATURE_ID_FIELD = re.compile(
    r"^\|\s*ID da Feature\s*\|\s*[`*]*([^\s|`*]+)",
    re.M | re.IGNORECASE,
)
_CLAIMED_SPEC = re.compile(
    r"^epc[-_]?(\d+)[-_]spec[-_]?(\d+)$", re.IGNORECASE
)
_CLAIMED_RECORD = re.compile(
    r"^(epc|adr|dec|ftr|spec)[-_]?(\d+)"
    r"(?:[-_]epc[-_]?(\d+))?$",
    re.IGNORECASE,
)
# Campo ID na forma legada da Spec (decisão registrada):
# ``SPEC-NNN-EPCNNN`` afirma a identidade vigente
# ``EPC-NNN-SPEC-NNN``; fora da forma legada canônica recusa
# nomeando-a.
_CLAIMED_LEGACY_SPEC = re.compile(
    r"^spec[-_]?(\d+)[-_]epc[-_]?(\d+)$", re.IGNORECASE
)
_RECORD_DIR_NAMES = {
    "adrs", "decisoes", "decisions", "specs", "features",
    "handoffs", "walkthroughs", "registros", "adr",
    "evidences", "evidencias", "threat-models",
}
# Diretórios sob .agents/ que identificam registro do método
# (decisão registrada): documento Markdown com o termo TRAMA sob um
# deles é registro legado adotável mesmo sem ID no nome, como sob
# registros/ e docs/. Fora deles, arquivo de .agents/ é tratado
# como integração vigente: evidência declarada, nunca movimentação
# por presunção. "epicos"/"epics" entram porque o legado guarda
# Épico em pasta própria; os demais são os nomes de registro já
# reconhecidos no restante da adoção.
_AGENTS_RECORD_DIR_NAMES = _RECORD_DIR_NAMES | {"epicos", "epics"}
# Termo do método legado: token inteiro (plural aceito), qualquer
# caixa — "TRAMA", "Trama", o token de nome "migracao-trama.md",
# o componente de diretório "docs/TRAMA/guia.md" e
# "trama_legado" são a mesma evidência; substring colada a letra
# ou dígito dentro de outra palavra ("tramado", "entramar"), não.
_LEGACY_TRAMA_TERM = re.compile(
    r"(?<![A-Za-zÀ-ÿ0-9])TRAMAS?(?![A-Za-zÀ-ÿ0-9])", re.IGNORECASE
)
LEGACY_TRAMA_SCOPE = (
    "arquivos Markdown (.md ou .markdown, extensão sem distinção "
    "de caixa) pré-existentes na raiz do projeto, sob "
    "roots.registros e roots.docs e registros identificáveis do "
    "método legado em .agents/ (ID canônico no nome — inclusive "
    "Spec legada SPEC-NNN-EPCNNN, Handoff/Walkthrough/Evidence "
    "no contador por Feature com escopo Épico+Feature pela pasta "
    "EPC-NNN, pelo sufixo ou pelo campo, e threat model "
    "TM-NNN —, ou termo TRAMA sob diretório de registros), com "
    "o termo TRAMA em qualquer componente do caminho (diretório "
    "ou nome) ou no conteúdo, fora de registros.historico e da "
    "instância gerada (roots.instancia); evidências e anexos sob "
    "evidences/ adotam como histórico preservando o caminho; "
    "arquivo de integração em .agents/ que não é registro "
    "identificável (docs, knowledge, ux, method, rules, skills, "
    "tools sem ID de registro), orientação pré-existente sem "
    "lock ou manifest que prove geração e arquivo de entrada da "
    "raiz são evidência declarada sem movimentação quando citam "
    "TRAMA e fora de escopo quando não citam, nunca gerados "
    "excluídos; não-Markdown fora de evidences/ é fora de "
    "escopo; symlinks não são seguidos"
)


def _is_markdown(filename: str) -> bool:
    """True para extensão Markdown do escopo, qualquer caixa."""
    return bool(_MARKDOWN_FILE.match(filename))


def _canonical_number(number: str, *, epic: bool = False) -> str:
    """Número na forma canônica do schema de IDs.

    Número principal tem três dígitos ou mais (``ADR-0001`` é
    forma canônica do schema, história bootstrap deste método):
    largura maior é preservada e ocupa o número na alocação, que
    conta pelo valor. Número de Épico, ao contrário, é identidade
    normalizada em todo o método (``EPC-NNN``, três dígitos, mais
    só quando o valor exige): ``EPC-0001`` e ``decisão registrada1``
    afirmam o Épico 001 fora da forma canônica e recusam, porque
    registrá-los ao lado de ``EPC-001`` deixaria a alocação do
    escopo sem contar o número antigo.
    """
    if epic:
        return f"{int(number):03d}"
    return number if len(number) >= 3 else f"{int(number):03d}"


def _numeric_id_key(identifier: str) -> str:
    """Chave de equivalência numérica de um ID canônico.

    Fonte única em ``_schema.numeric_id_key``
    (decisão registrada): ``DEC-007`` e ``DEC-0007`` são o mesmo
    número no mesmo escopo, e a Spec legada
    ``SPEC-NNN-EPCNNN`` é a mesma identidade que a vigente
    ``EPC-NNN-SPEC-NNN`` também na contabilização — gate e
    adotador colapsam pela mesma regra, sem divergência.
    """
    return _schema.numeric_id_key(identifier)


def _refuse_noncanonical(
    filename: str, claimed: str, normalized: str
) -> None:
    """Recusa ID afirmado fora do formato canônico, nomeando os dois."""
    raise RegistryCorrupted(
        f"adoção recusada: {filename} afirma {claimed} fora do "
        f"formato canônico de ID (forma normalizada {normalized}); "
        "ID em caixa baixa ou mista, com número fora da largura "
        "canônica ou separador fora do formato, é ambiguidade de "
        "numeração — "
        "reconcilie a numeração prévia antes de instalar; nada "
        "foi alterado"
    )


def _validate_claimed_id(claimed: str, origin: str) -> str | None:
    """ID canônico afirmado em campo, ou None se não afirma ID.

    Valor de tipo conhecido fora do formato canônico (caixa,
    largura canônica, separador, sufixo malformado, número
    000, sufixo em tipo global) recusa nomeando a forma
    normalizada. Spec na forma legada canônica
    ``SPEC-NNN-EPCNNN`` (decisão registrada) afirma a identidade
    vigente ``EPC-NNN-SPEC-NNN`` e é essa que devolve; fora da
    forma legada recusa nomeando-a. Placeholder e texto alheio
    aos tipos do método não afirmam ID e devolvem None.
    """
    match = _CLAIMED_SPEC.match(claimed)
    if match:
        epic_num, number = match.groups()
        normalized = (
            f"EPC-{_canonical_number(epic_num, epic=True)}"
            f"-SPEC-{_canonical_number(number)}"
        )
        if claimed != normalized:
            _refuse_noncanonical(origin, claimed, normalized)
        if int(epic_num) == 0 or int(number) == 0:
            raise RegistryCorrupted(
                f"adoção recusada: {origin} afirma {claimed} com "
                "número 000; reconcilie a numeração prévia antes "
                "de instalar; nada foi alterado"
            )
        return normalized
    match = _CLAIMED_LEGACY_SPEC.match(claimed)
    if match:
        number, epic_num = match.groups()
        normalized_legacy = _schema.legacy_spec_id(
            _canonical_number(number),
            _canonical_number(epic_num, epic=True),
        )
        if claimed != normalized_legacy:
            _refuse_noncanonical(
                origin, claimed, normalized_legacy
            )
        if int(epic_num) == 0 or int(number) == 0:
            raise RegistryCorrupted(
                f"adoção recusada: {origin} afirma {claimed} com "
                "número 000; reconcilie a numeração prévia antes "
                "de instalar; nada foi alterado"
            )
        # Tradução pela fonte única (decisão registrada): a mesma
        # que o gate aplica ao nome e ao campo no histórico.
        return _schema.normalize_legacy_id(normalized_legacy)
    match = _CLAIMED_RECORD.match(claimed)
    if match is None:
        return None
    id_type, number, epic_num = match.groups()
    normalized = (
        f"{id_type.upper()}-"
        f"{_canonical_number(number, epic=id_type.upper() == 'EPC')}"
    )
    if epic_num:
        normalized += (
            f"-EPC{_canonical_number(epic_num, epic=True)}"
        )
    if claimed != normalized:
        _refuse_noncanonical(origin, claimed, normalized)
    if int(number) == 0 or (epic_num and int(epic_num) == 0):
        raise RegistryCorrupted(
            f"adoção recusada: {origin} afirma {claimed} com "
            "número 000; reconcilie a numeração prévia antes de "
            "instalar; nada foi alterado"
        )
    if id_type.upper() in ("EPC", "ADR") and epic_num:
        raise RegistryCorrupted(
            f"adoção recusada: {origin} afirma {claimed} com "
            f"sufixo de Épico, mas {id_type.upper()} é global; "
            "reconcilie a numeração prévia antes de instalar; "
            "nada foi alterado"
        )
    return normalized


def _claimed_ids(text: str, origin: str, pattern) -> list[str]:
    """IDs canônicos afirmados num campo, todos validados.

    Cada ocorrência do campo conta: um segundo campo ID não pode
    esconder afirmação que o primeiro não faz.
    """
    claimed = []
    for match in pattern.finditer(text):
        identifier = _validate_claimed_id(match.group(1), origin)
        if identifier is not None:
            claimed.append(identifier)
    return claimed


def _normalized_handoff_name(kind, counter, ftr_sep, ftr_num, epic_num):
    """Nome canônico de Handoff/Walkthrough/Evidence afirmado.

    ``ftr_sep`` vazio é a convenção do contador por Feature
    (``Handoff-NNN-FTRNNN``, decisão registrada); hífen é a forma
    dos registros vigentes (``Handoff-NNN-FTR-NNN``). Qualquer
    outro separador normaliza para a forma com hífen e recusa
    na comparação byte a byte.
    """
    associated = (
        f"FTR{_canonical_number(ftr_num)}"
        if ftr_sep == ""
        else f"FTR-{_canonical_number(ftr_num)}"
    )
    if epic_num:
        associated += (
            f"-EPC{_canonical_number(epic_num, epic=True)}"
        )
    return (
        f"{kind}-{_canonical_number(counter)}-{associated}"
    )


def _record_identity(filename: str, *, evidence_scope=False):
    """(ID, tipo, associado) do nome de arquivo, ou None.

    Handoff/Walkthrough/Evidence não têm ID próprio no
    registro: o ID da Feature no nome é associado (ocupa a
    numeração dela), não identidade do arquivo. As duas formas
    canônicas do nome — ``Handoff-NNN-FTRNNN`` da convenção do
    contador por Feature e ``Handoff-NNN-FTR-NNN-EPCNNN`` dos
    registros vigentes, idem Walkthrough e Evidence — associam
    o mesmo ``FTR-NNN[-EPCNNN]`` (decisão registrada). Spec legada
    ``SPEC-NNN-EPCNNN`` registra a identidade vigente
    ``EPC-NNN-SPEC-NNN`` e threat model ``TM-NNN`` é documento
    histórico sem ID registrável (decisão registrada). Nome que
    afirma ID fora do formato canônico — caixa baixa ou mista,
    número fora da largura canônica ou separador fora do
    formato, sufixo de Épico malformado — e formato inválido
    para o tipo (sufixo em tipo global, número 000) são erro
    nomeado, não silêncio: ignorar dec-007 deixaria a alocação
    sobrepor DEC-007, e normalizar em silêncio reescreveria a
    história do projeto. A extensão Markdown (.md/.markdown,
    qualquer caixa) não faz parte do ID. Fora de Markdown, só
    o anexo sob ``evidences/`` (``evidence_scope``) tem
    identidade pelo nome; o restante não-Markdown é fora de
    escopo e devolve None sem recusar.
    """
    markdown = _MARKDOWN_FILE.match(filename)
    if markdown is None and not evidence_scope:
        return None
    stem = markdown.group(1) if markdown else filename
    match = _SPEC_FILE.match(stem)
    if match:
        claimed, _slug = match.groups()
        prefix = _SPEC_PREFIX.match(stem)
        normalized = (
            f"EPC-{_canonical_number(prefix.group(1), epic=True)}"
            f"-SPEC-{_canonical_number(prefix.group(2))}"
        )
        if claimed != normalized:
            _refuse_noncanonical(filename, claimed, normalized)
        if int(prefix.group(1)) == 0 or int(prefix.group(2)) == 0:
            raise RegistryCorrupted(
                f"adoção recusada: {filename} tem número 000; "
                "reconcilie a numeração prévia antes de instalar; "
                "nada foi alterado"
            )
        return normalized, "SPEC", None
    match = _HANDOFF_FILE.match(stem)
    if match:
        kind, sep1, counter, sep2, associated, slug = (
            match.groups()
        )
        prefix = _HANDOFF_PREFIX.match(stem)
        canonical_kind = (
            "Handoff"
            if kind.lower() == "handoff"
            else "Walkthrough"
        )
        ftr_sep, ftr_num, epic_num = (
            prefix.group(3),
            prefix.group(4),
            prefix.group(5),
        )
        normalized_associated = (
            f"FTR-{_canonical_number(ftr_num)}"
        )
        if epic_num:
            normalized_associated += (
                f"-EPC{_canonical_number(epic_num, epic=True)}"
            )
        claimed = f"{kind}{sep1}{counter}{sep2}{associated}"
        normalized = _normalized_handoff_name(
            canonical_kind, counter, ftr_sep, ftr_num, epic_num
        )
        if claimed != normalized:
            _refuse_noncanonical(filename, claimed, normalized)
        if slug and _HANDOFF_AMBIGUOUS_SLUG.match(slug):
            # Slug ``-EPC-NNN`` sem sufixo de Épico no associado
            # afirma o Épico na posição errada: a forma
            # normalizada nomeia o sufixo no lugar certo, sem
            # perder o número afirmado.
            slug_epic = re.match(
                r"^[-_.]epc[-_](\d+)", slug, re.IGNORECASE
            )
            if slug_epic and not epic_num:
                normalized += (
                    "-EPC"
                    + _canonical_number(
                        slug_epic.group(1), epic=True
                    )
                )
            _refuse_noncanonical(
                filename, claimed + slug, normalized
            )
        numbers = (counter, ftr_num, epic_num)
        if any(number and int(number) == 0 for number in numbers):
            raise RegistryCorrupted(
                f"adoção recusada: {filename} tem número 000 no "
                "contador ou no ID associado; reconcilie a "
                "numeração prévia antes de instalar; nada foi "
                "alterado"
            )
        return None, canonical_kind, normalized_associated
    if markdown and not re.match(
        r"^SPEC-\d+-epc-\d+-[a-z]", stem
    ):
        # ``SPEC-NNN-epc-NNN-<slug>`` é a Spec vigente de
        # identidade ``SPEC-NNN`` com slug descritivo minúsculo
        # (ex.: a Spec da fundação deste repositório), não a
        # Spec legada: o sufixo legado é colado (``-EPCNNN``) e
        # ``-EPC-NNN`` em caixa alta sem slug segue afirmação
        # fora da forma, recusada abaixo. Sem esta distinção, o
        # critério novo recusaria a instalação no próprio
        # repositório vigente.
        match = _LEGACY_SPEC_FILE.match(stem)
        if match is None and _LEGACY_SPEC_PREFIX.match(stem):
            prefix = _LEGACY_SPEC_PREFIX.match(stem)
            _refuse_noncanonical(
                filename,
                stem,
                _schema.legacy_spec_id(
                    _canonical_number(prefix.group(1)),
                    _canonical_number(
                        prefix.group(2), epic=True
                    ),
                ),
            )
        if match:
            claimed, slug = match.groups()
            prefix = _LEGACY_SPEC_PREFIX.match(stem)
            number, epic_num = prefix.groups()
            normalized_legacy = _schema.legacy_spec_id(
                _canonical_number(number),
                _canonical_number(epic_num, epic=True),
            )
            if claimed != normalized_legacy:
                _refuse_noncanonical(
                    filename, claimed, normalized_legacy
                )
            if slug and _HANDOFF_AMBIGUOUS_SLUG.match(slug):
                _refuse_noncanonical(
                    filename, claimed + slug, normalized_legacy
                )
            if int(number) == 0 or int(epic_num) == 0:
                raise RegistryCorrupted(
                    f"adoção recusada: {filename} tem número 000; "
                    "reconcilie a numeração prévia antes de "
                    "instalar; nada foi alterado"
                )
            # Identidade vigente pela fonte única
            # (decisão registrada), a mesma tradução do gate.
            return (
                _schema.normalize_legacy_id(normalized_legacy),
                "SPEC",
                None,
            )
    match = _EVIDENCE_FILE.match(filename)
    if match and (markdown or evidence_scope):
        kind, sep1, counter, sep2, associated, slug = (
            match.groups()
        )
        # Slug de anexo carrega a extensão e o sufixo
        # descritivo; slug que afirma outro FTR/EPC logo após o
        # associado é ambiguidade, como em Handoff.
        prefix = _EVIDENCE_PREFIX.match(filename)
        ftr_sep, ftr_num, epic_num = (
            prefix.group(3),
            prefix.group(4),
            prefix.group(5),
        )
        normalized_associated = (
            f"FTR-{_canonical_number(ftr_num)}"
        )
        if epic_num:
            normalized_associated += (
                f"-EPC{_canonical_number(epic_num, epic=True)}"
            )
        claimed = f"{kind}{sep1}{counter}{sep2}{associated}"
        normalized = _normalized_handoff_name(
            "Evidence", counter, ftr_sep, ftr_num, epic_num
        )
        if claimed != normalized:
            _refuse_noncanonical(filename, claimed, normalized)
        if slug and _HANDOFF_AMBIGUOUS_SLUG.match(slug):
            _refuse_noncanonical(
                filename, claimed + slug, normalized
            )
        numbers = (counter, ftr_num, epic_num)
        if any(number and int(number) == 0 for number in numbers):
            raise RegistryCorrupted(
                f"adoção recusada: {filename} tem número 000 no "
                "contador ou no ID associado; reconcilie a "
                "numeração prévia antes de instalar; nada foi "
                "alterado"
            )
        return None, "Evidence", normalized_associated
    if markdown:
        match = _TM_FILE.match(stem)
        if match:
            claimed, _slug = match.groups()
            prefix = _TM_PREFIX.match(stem)
            normalized = (
                f"TM-{_canonical_number(prefix.group(1))}"
            )
            if claimed != normalized:
                _refuse_noncanonical(filename, claimed, normalized)
            if int(prefix.group(1)) == 0:
                raise RegistryCorrupted(
                    f"adoção recusada: {filename} tem número 000; "
                    "reconcilie a numeração prévia antes de "
                    "instalar; nada foi alterado"
                )
            return None, "TM", None
    if not markdown:
        prefix = _EVIDENCE_PREFIX.match(filename)
        if prefix:
            _refuse_noncanonical(
                filename,
                filename,
                _normalized_handoff_name(
                    "Evidence",
                    prefix.group(2),
                    prefix.group(3),
                    prefix.group(4),
                    prefix.group(5),
                ),
            )
        return None
    match = _RECORD_FILE.match(stem)
    if match:
        claimed, id_type, _slug = match.groups()
        prefix = _RECORD_PREFIX.match(stem)
        number, epic_num = prefix.group(2), prefix.group(3)
        normalized = (
            f"{id_type.upper()}-"
            f"{_canonical_number(number, epic=id_type.upper() == 'EPC')}"
        )
        if epic_num:
            normalized += (
                f"-EPC{_canonical_number(epic_num, epic=True)}"
            )
        if claimed != normalized:
            _refuse_noncanonical(filename, claimed, normalized)
        if int(number) == 0 or (epic_num and int(epic_num) == 0):
            raise RegistryCorrupted(
                f"adoção recusada: {filename} tem número 000; "
                "reconcilie a numeração prévia antes de instalar; "
                "nada foi alterado"
            )
        if id_type.upper() in ("EPC", "ADR") and epic_num:
            raise RegistryCorrupted(
                f"adoção recusada: {normalized} tem sufixo de "
                f"Épico, mas {id_type.upper()} é global; "
                "reconcilie a numeração prévia antes de instalar; "
                "nada foi alterado"
            )
        return normalized, id_type.upper(), None
    # Sem slug válido, prefixo ID-like continua sendo afirmação de
    # ID fora do formato (DEC-007extra, dec007): recusa nomeada em
    # vez de documento comum ignorado.
    prefix = _SPEC_PREFIX.match(stem)
    if prefix:
        normalized = (
            f"EPC-{_canonical_number(prefix.group(1), epic=True)}"
            f"-SPEC-{_canonical_number(prefix.group(2))}"
        )
        _refuse_noncanonical(filename, stem, normalized)
    prefix = _HANDOFF_PREFIX.match(stem)
    if prefix:
        kind = (
            "Handoff"
            if prefix.group(1).lower() == "handoff"
            else "Walkthrough"
        )
        normalized = _normalized_handoff_name(
            kind,
            prefix.group(2),
            prefix.group(3),
            prefix.group(4),
            prefix.group(5),
        )
        _refuse_noncanonical(filename, stem, normalized)
    prefix = _LEGACY_SPEC_PREFIX.match(stem)
    if prefix:
        normalized = _schema.legacy_spec_id(
            _canonical_number(prefix.group(1)),
            _canonical_number(prefix.group(2), epic=True),
        )
        _refuse_noncanonical(filename, stem, normalized)
    prefix = _EVIDENCE_PREFIX.match(filename)
    if prefix:
        normalized = _normalized_handoff_name(
            "Evidence",
            prefix.group(2),
            prefix.group(3),
            prefix.group(4),
            prefix.group(5),
        )
        _refuse_noncanonical(filename, stem, normalized)
    prefix = _TM_PREFIX.match(stem)
    if prefix:
        normalized = f"TM-{_canonical_number(prefix.group(1))}"
        _refuse_noncanonical(filename, stem, normalized)
    prefix = _RECORD_PREFIX.match(stem)
    if prefix:
        id_type = prefix.group(1).upper()
        normalized = (
            f"{id_type}-"
            f"{_canonical_number(prefix.group(2), epic=id_type == 'EPC')}"
        )
        if prefix.group(3):
            normalized += (
                f"-EPC{_canonical_number(prefix.group(3), epic=True)}"
            )
        _refuse_noncanonical(filename, stem, normalized)
    return None


def _has_trama_term(relative: str, text: str) -> bool:
    """True se o termo TRAMA aparece no caminho ou no conteúdo.

    O caminho é o relativo posix completo: componente de
    diretório (``docs/TRAMA/guia.md``) conta como evidência tanto
    quanto o nome do arquivo.
    """
    return bool(
        _LEGACY_TRAMA_TERM.search(relative)
        or _LEGACY_TRAMA_TERM.search(text)
    )


def _perfil_legacy_paths(names: dict[str, str]) -> dict[str, dict]:
    """Mapa caminho legado traduzido -> perfil imposto.

    Nome de arquivo de perfil é canônico e igual ao nome do
    perfil em qualquer instalação, sem localização
    (decisão registrada). O nome traduzido que instalações anteriores
    geraram é reconhecido só para renomear a cópia preenchida ao
    caminho canônico, preservando o conteúdo byte a byte; nunca
    é destino de instalação nova.
    """
    return {
        _schema.perfil_caminho_legado_traduzido(
            perfil, names[perfil["layout_key"]]
        ): perfil
        for perfil in PERFIS_IMPOSTOS
    }


def _plan_perfil_renames(
    target: Path, names: dict[str, str], *, rotulo: str
) -> list[dict]:
    """Renomeações de perfil com nome traduzido, validadas.

    Só leitura: devolve ``[{perfil, de, para, sha256}]`` para cada
    cópia preenchida ainda no nome legado traduzido e sem cópia
    no caminho canônico. Ambiguidade falha fechada sem tocar em
    nada: canônico e legado presentes ao mesmo tempo (dois
    preenchimentos possíveis, nenhum presumido), legado symlink
    ou não-regular. Renomear preserva o preenchimento byte a
    byte e não toca na trava do núcleo: a seção ``perfis`` do
    lock registra template, marcadores e hash do núcleo, não o
    caminho da cópia preenchida.
    """
    root = target.resolve()
    renames = []
    for legacy, perfil in sorted(
        _perfil_legacy_paths(names).items()
    ):
        canonical = names[perfil["layout_key"]]
        legacy_path = root / legacy
        canonical_path = root / canonical
        if not (legacy_path.exists() or legacy_path.is_symlink()):
            continue
        if legacy_path.is_symlink() or not legacy_path.is_file():
            raise RegistryCorrupted(
                f"{rotulo} recusada: perfil imposto "
                f"{perfil['nome']} no nome legado traduzido "
                f"{legacy} existe e não é um arquivo regular; "
                "reconcilie a estrutura antes de continuar; "
                "nada foi alterado"
            )
        if canonical_path.exists() or canonical_path.is_symlink():
            raise RegistryCorrupted(
                f"{rotulo} recusada: perfil imposto "
                f"{perfil['nome']} presente nos dois nomes — "
                f"canônico {canonical} e legado traduzido "
                f"{legacy}; qual preenchimento vale é decisão "
                "do projeto, nunca presunção do instalador: "
                "reconcilie os dois arquivos (mova o conteúdo "
                "que vale para o nome canônico e retire o "
                "legado) antes de continuar; nada foi alterado"
            )
        resolve_contained(
            target, legacy, what=f"registros.{perfil['layout_key']}"
        )
        resolve_contained(
            target,
            canonical,
            what=f"registros.{perfil['layout_key']}",
        )
        renames.append(
            {
                "perfil": perfil["nome"],
                "de": legacy,
                "para": canonical,
                "sha256": hashlib.sha256(
                    legacy_path.read_bytes()
                ).hexdigest(),
            }
        )
    return renames


def _agents_record_dir(relative: str) -> bool:
    """True se algum diretório do caminho identifica registro.

    Vale para .agents/ (decisão registrada): documento com o termo
    TRAMA sob diretório de registros é registro legado adotável
    mesmo sem ID no nome; fora dele, é integração vigente com
    evidência declarada sem movimentação.
    """
    parts = relative.split("/")[:-1]
    return any(
        part.lower() in _AGENTS_RECORD_DIR_NAMES for part in parts
    )


def _epic_folder_scope(relative: str) -> int | None:
    """Épico afirmado pela pasta ``EPC-NNN`` do caminho, ou None.

    Topologia pasta do tipo > subpasta EPC-XXX (decisão registrada):
    a pasta desambigua o contador por Feature entre Épicos
    (decisão registrada). Pasta ID-like fora da forma canônica
    (``epc-001``, ``EPC001``, ``EPC-01``, ``EPC-0001``,
    ``EPC-000``) ou pastas de Épicos distintos no mesmo caminho
    são ambiguidade real: qual Épico é o escopo não se presume.
    Componente que não é só o ID (``EPC-001-legado``) não afirma
    escopo.
    """
    epics = set()
    for part in relative.split("/")[:-1]:
        if not re.fullmatch(r"(?i)epc[-_]?\d+", part):
            continue
        match = re.fullmatch(r"EPC-(\d+)", part)
        canonical = (
            match is not None
            and int(match.group(1)) > 0
            and part
            == "EPC-"
            + _canonical_number(match.group(1), epic=True)
        )
        if not canonical:
            raise RegistryCorrupted(
                f"adoção recusada: {relative} está sob a pasta "
                f"{part}, fora do formato canônico de pasta de "
                "Épico (EPC-NNN); o escopo do contador não se "
                "presume — reconcilie a numeração prévia antes "
                "de instalar; nada foi alterado"
            )
        epics.add(int(match.group(1)))
    if len(epics) > 1:
        raise RegistryCorrupted(
            f"adoção recusada: {relative} está sob pastas de "
            "Épicos distintos ("
            + ", ".join(f"EPC-{epic:03d}" for epic in sorted(epics))
            + "); o escopo do contador é ambíguo — reconcilie a "
            "numeração prévia antes de instalar; nada foi alterado"
        )
    return epics.pop() if epics else None


def _id_parts(identifier: str):
    """(tipo, número, Épico ou None) de ID canônico já validado."""
    spec = re.fullmatch(r"EPC-(\d+)-SPEC-(\d+)", identifier)
    if spec:
        return "SPEC", spec.group(2), int(spec.group(1))
    match = _CLAIMED_RECORD.match(identifier)
    epic = match.group(3)
    return (
        match.group(1).upper(),
        match.group(2),
        int(epic) if epic else None,
    )


def _resolve_epic_scope(
    relative, identifier, kind, associated, labeled_claims
):
    """Confere campo × nome e resolve o escopo Épico+Feature.

    Fontes do Épico — sufixo do nome, pasta ``EPC-NNN`` do
    caminho e campo ID/ID da Feature com sufixo — têm de
    concordar (decisão registrada): divergência é ambiguidade real
    fail-closed. Campo com Feature/ID nu confere pelo número e
    não afirma Épico; o escopo é o da pasta ou do sufixo.
    Devolve ``(identifier, associated, referencias)`` com o ID
    ou associado enriquecido ``-EPCNNN`` quando o Épico é
    conhecido, e as referências afirmadas em campo que não são
    a identidade do arquivo (contabilização comum).
    """
    references = []
    if kind == "TM":
        # Threat model não tem ID registrável: campo ID é
        # referência afirmada, contabiliza como claim comum.
        return None, None, [claimed for _label, claimed in labeled_claims]
    if associated is not None:
        _type, number, name_epic = _id_parts(associated)
        epics = {name_epic} if name_epic else set()
        folder_epic = _epic_folder_scope(relative)
        if folder_epic:
            epics.add(folder_epic)
        for label, claimed in labeled_claims:
            claimed_type, claimed_number, claimed_epic = _id_parts(
                claimed
            )
            if claimed_type != "FTR" or int(claimed_number) != int(
                number
            ):
                raise RegistryCorrupted(
                    f"adoção recusada: {relative} afirma "
                    f"{associated} no nome e {claimed} no campo "
                    f"{label}; reconcilie a numeração prévia antes "
                    "de instalar; nada foi alterado"
                )
            if claimed_epic:
                epics.add(claimed_epic)
        if len(epics) > 1:
            raise RegistryCorrupted(
                f"adoção recusada: {relative} afirma a Feature "
                f"{associated} com Épicos divergentes entre nome, "
                "pasta e campo ("
                + ", ".join(
                    f"EPC-{epic:03d}" for epic in sorted(epics)
                )
                + "); o escopo do contador é ambíguo — reconcilie "
                "a numeração prévia antes de instalar; nada foi "
                "alterado"
            )
        if epics:
            associated = (
                f"FTR-{_canonical_number(number)}"
                f"-EPC{epics.pop():03d}"
            )
        return identifier, associated, references
    id_type, number, name_epic = _id_parts(identifier)
    epics = {name_epic} if name_epic else set()
    if id_type in ("FTR", "DEC", "SPEC", "EPC"):
        folder_epic = _epic_folder_scope(relative)
        if folder_epic:
            if id_type == "EPC" and folder_epic != int(number):
                raise RegistryCorrupted(
                    f"adoção recusada: {relative} afirma "
                    f"{identifier} no nome sob a pasta "
                    f"EPC-{folder_epic:03d}; nome e pasta afirmam "
                    "Épicos distintos — reconcilie a numeração "
                    "prévia antes de instalar; nada foi alterado"
                )
            if id_type != "EPC":
                epics.add(folder_epic)
    for label, claimed in labeled_claims:
        claimed_type, claimed_number, claimed_epic = _id_parts(claimed)
        if label == "ID da Feature" and not (
            id_type == "FTR"
            and claimed_type == "FTR"
            and int(claimed_number) == int(number)
        ):
            # ID da Feature em registro que não é a própria
            # Feature é referência afirmada, não identidade.
            references.append(claimed)
            continue
        if id_type in ("EPC", "ADR"):
            if claimed != identifier:
                raise RegistryCorrupted(
                    f"adoção recusada: {relative} afirma "
                    f"{identifier} no nome e {claimed} no campo "
                    f"{label}; reconcilie a numeração prévia antes "
                    "de instalar; nada foi alterado"
                )
            continue
        if claimed_type != id_type or int(claimed_number) != int(
            number
        ):
            raise RegistryCorrupted(
                f"adoção recusada: {relative} afirma {identifier} "
                f"no nome e {claimed} no campo {label}; reconcilie "
                "a numeração prévia antes de instalar; nada foi "
                "alterado"
            )
        if claimed_epic:
            epics.add(claimed_epic)
    if len(epics) > 1:
        raise RegistryCorrupted(
            f"adoção recusada: {relative} afirma {identifier} com "
            "Épicos divergentes entre nome, pasta e campo ("
            + ", ".join(f"EPC-{epic:03d}" for epic in sorted(epics))
            + "); o escopo é ambíguo — reconcilie a numeração "
            "prévia antes de instalar; nada foi alterado"
        )
    if epics and id_type in ("FTR", "DEC", "SPEC"):
        epic = epics.pop()
        if id_type == "SPEC":
            identifier = (
                f"EPC-{epic:03d}-SPEC-{_canonical_number(number)}"
            )
        else:
            identifier = (
                f"{id_type}-{_canonical_number(number)}"
                f"-EPC{epic:03d}"
            )
    references = [
        claimed for claimed in references if claimed != identifier
    ]
    return identifier, associated, references


def _scan_preexisting(
    target: Path,
    names: dict[str, str],
    registry_ids=(),
    *,
    reconciliar: bool = False,
    ja_declarados=frozenset(),
) -> dict:
    """Pré-existentes e evidência TRAMA nos caminhos conhecidos.

    Só leitura, só na primeira instalação (quem chama garante, e
    é isso que prova que orientação pré-existente não é gerada:
    sem lock nem manifest concluída, não há geração provada).
    Devolve ``{"records": [...], "legacy_evidence": [...],
    "perfis_preexistentes": [...]}``:
    registros adotáveis sob registros/ e docs/ (nomes lógicos do
    layout) — arquivo Markdown (.md/.markdown, qualquer caixa da
    extensão) cujo nome afirma um ID canônico, ou com o termo
    TRAMA em qualquer componente do caminho ou no conteúdo,
    evidência de método legado mesmo sem ID no nome —, registros
    identificáveis do método legado em .agents/ (ID canônico no
    nome em qualquer subpasta — inclusive Spec legada
    SPEC-NNN-EPCNNN registrando EPC-NNN-SPEC-NNN, contador
    Handoff/Walkthrough/Evidence com escopo Épico+Feature pela
    pasta EPC-NNN, pelo sufixo ou pelo campo, evidências e
    anexos sob evidences/ e threat model TM-NNN sem ID
    registrável; decisão registrada —, ou termo
    TRAMA sob diretório de registros) e evidência TRAMA declarada sem
    movimentação (arquivo Markdown da raiz do projeto, contexto
    canônico, orientação inicial pré-existente e arquivo de
    integração em .agents/ que não é registro identificável,
    arquivos de entrada preservados). O histórico
    e a instância gerada ficam fora: conteúdo prévio no histórico
    é conferido no preflight, nunca ignorado, e a instância cita
    o TRAMA sem ser legado. ID fora do formato canônico em nome
    ou campo, duplicidade de identidade, destino ocupado,
    ancestral do destino que não é diretório, symlink de
    diretório de registros, sob diretório de registros (no modo
    .agents/, conjunto ampliado com epicos/epics) ou sob caminho
    com o termo, arquivo Markdown symlink sob diretório de
    registros, campo ID ou ID da Feature
    divergente do nome ou afirmado sem registro adotado ou prévio
    que o contabilize — no documento adotado, na raiz, no
    contexto e na orientação, do mesmo modo — e arquivo de
    registro ilegível falham fechados nomeando o conflito, antes
    de qualquer escrita.
    """
    root = target.resolve()
    historico = names["historico"]
    orientacao = names["orientacao"]
    # Caminhos canônicos dos três perfis impostos: pré-existente
    # neles é arquivo de entrada preservado, como o contexto já
    # era — nunca adotado para o histórico nem movido; sem prova
    # de geração, é declarado e o gate reprova até conformar
    # núcleo e preenchimento (FTR-004-EPC005, C1).
    perfil_paths = {
        names[perfil["layout_key"]]: perfil
        for perfil in PERFIS_IMPOSTOS
    }
    # Nome legado traduzido do perfil (decisão registrada): cópia
    # preenchida de instalação anterior, ainda sem renomear, é
    # arquivo de entrada preservado como o canônico — nunca
    # adotada para o histórico como documento legado — e o plano
    # de renomeação do preflight a leva ao nome canônico.
    perfil_legacy_paths = _perfil_legacy_paths(names)
    perfis_preexistentes = []
    found = []
    evidence = []
    identities: dict[str, str] = {}
    # Contador reivindicado: (tipo, contador, Feature associada
    # com escopo Épico+Feature resolvido). As duas formas
    # canônicas do nome reivindicam o mesmo contador —
    # ``Handoff-001-FTR001`` e ``Handoff-001-FTR-001`` são o
    # mesmo registro afirmado duas vezes, ambiguidade
    # fail-closed (decisão registrada); o mesmo nome em Épicos
    # diferentes é escopo distinto e adota (decisão registrada).
    # Anexo de evidência não reivindica contador: só o
    # documento principal Markdown reivindica.
    handoff_counters: dict[tuple, str] = {}
    tm_counters: dict[int, str] = {}
    # ID afirmado sem identidade adotada (campo ID ou ID da
    # Feature em documento sem ID no nome, arquivo da raiz,
    # contexto canônico ou orientação pré-existente) pode ser
    # referência a registro adotado ou já registrado — revisão de
    # uma Spec, por exemplo — e não identidade nova. Só é
    # ambiguidade de numeração se o ID afirmado não estiver
    # contabilizado na adoção nem no registro prévio: sem essa
    # contabilização, alocar por cima sobreporia o antigo. A
    # conferência é ao fim da varredura, ainda sem escrita, e vale
    # com ou sem termo TRAMA: o contexto com campo ID contabiliza
    # como a raiz, registra pela adoção de outro arquivo ou
    # bloqueia.
    pending_claims: list[tuple[str, str, str, bool]] = []
    orientacao_ilegivel = False

    def declare_preserved(relative, raw, text, kind, reason):
        """Evidência declarada e claims de arquivo preservado.

        Raiz, contexto e orientação nunca são movidos; termo
        TRAMA neles é evidência declarada com hash e motivo, e ID
        afirmado no nome ou em campo entra na contabilização
        comum (pending_claims), divergência nome × campo recusa.
        """
        nonlocal orientacao_ilegivel
        identity = _record_identity(Path(relative).name)
        id_claims = _claimed_ids(text, relative, _ID_FIELD)
        feature_claims = _claimed_ids(
            text, relative, _FEATURE_ID_FIELD
        )
        legacy_trama = _has_trama_term(relative, text)
        if identity is not None:
            identifier, associated, references = _resolve_epic_scope(
                relative,
                identity[0],
                identity[1],
                identity[2],
                [("ID", claimed) for claimed in id_claims]
                + [
                    ("ID da Feature", claimed)
                    for claimed in feature_claims
                ],
            )
        else:
            identifier, associated = None, None
            references = id_claims + feature_claims
        claimed_identity = identifier or associated
        if claimed_identity is not None:
            pending_claims.append(
                (relative, claimed_identity, kind, legacy_trama)
            )
        for claimed in references:
            pending_claims.append(
                (relative, claimed, kind, legacy_trama)
            )
        if kind == "orientacao":
            try:
                raw.decode("utf-8")
            except UnicodeDecodeError:
                orientacao_ilegivel = True
        if (
            legacy_trama
            and relative not in ja_declarados
            and not (
                reconciliar
                and (kind == "orientacao" or kind.startswith("perfil"))
            )
        ):
            evidence.append(
                {
                    "origin": relative,
                    "sha256": hashlib.sha256(raw).hexdigest(),
                    "legacy_trama": True,
                    "treatment": "declarado-nao-movido",
                    "reason": reason,
                }
            )
        return legacy_trama

    # Raiz do projeto: evidência declarada, nunca movimentação de
    # arquivo de entrada (README, AGENTS e afins).
    if root.is_dir() and not root.is_symlink():
        for path in sorted(root.iterdir()):
            if not _is_markdown(path.name):
                continue
            identity = _record_identity(path.name)
            if path.is_symlink() or not path.is_file():
                if identity is not None or _LEGACY_TRAMA_TERM.search(
                    path.name
                ):
                    raise RegistryCorrupted(
                        f"adoção recusada: {path.name} não é um "
                        "arquivo regular; reconcilie a estrutura "
                        "prévia antes de instalar; nada foi alterado"
                    )
                continue
            raw = path.read_bytes()
            text = raw.decode("utf-8", errors="replace")
            declare_preserved(
                path.name,
                raw,
                text,
                "raiz",
                "arquivo de entrada da raiz do projeto: evidência "
                "de método legado declarada, arquivo preservado "
                "no lugar; tratá-lo como histórico ou como "
                "vigente exige decisão registrada do projeto",
            )
    scan_roots = [(names[key], "adocao") for key in ADOPTION_SCAN_ROOTS]
    scan_roots.append((AGENTS_LEGACY_ROOT, "agents"))
    for base_relative, modo in scan_roots:
        base = root / base_relative
        if base.is_symlink():
            raise RegistryCorrupted(
                f"adoção recusada: {base_relative} é um symlink; "
                "reconcilie a estrutura prévia antes de instalar; "
                "nada foi alterado"
            )
        if not base.exists():
            continue
        if not base.is_dir():
            continue  # conflito de estrutura é do preflight
        # Conjunto de diretórios de registros do modo: em
        # .agents/ ele é o ampliado (epicos/epics incluídos,
        # decisão registrada). Symlink com nome de diretório de
        # registros, sob um deles ou de arquivo Markdown sob um
        # deles recusa fechado: atrás do link pode haver registro
        # legado que a varredura não vê, e ignorá-lo em silêncio
        # deixaria a alocação sobrepor a numeração antiga (B1 da
        # revisão do PR #79: .agents/epicos, .agents/specs/legado
        # e .agents/specs/guia.md symlinkados instalavam com 0
        # adotados e alloc entregava EPC-001 sobre EPC-006).
        record_dir_names = (
            _AGENTS_RECORD_DIR_NAMES
            if modo == "agents"
            else _RECORD_DIR_NAMES
        )

        def sob_diretorio_registros(relative):
            return any(
                part.lower() in record_dir_names
                for part in relative.split("/")[:-1]
            )

        for dirpath, dirnames, filenames in os.walk(base):
            current = Path(dirpath)
            kept = []
            for dirname in sorted(dirnames):
                child = current / dirname
                relative = child.relative_to(root).as_posix()
                if relative == historico or relative.startswith(
                    historico + "/"
                ):
                    continue
                if child.is_symlink():
                    if _LEGACY_TRAMA_TERM.search(relative):
                        raise RegistryCorrupted(
                            f"adoção recusada: {relative} é um "
                            "symlink em caminho com o termo TRAMA "
                            "(evidência de método legado); symlink "
                            "não é seguido nem adotado — reconcilie "
                            "a estrutura prévia antes de instalar; "
                            "nada foi alterado"
                        )
                    if dirname.lower() in record_dir_names or (
                        sob_diretorio_registros(relative)
                    ):
                        raise RegistryCorrupted(
                            f"adoção recusada: {relative} é um "
                            "symlink de diretório de registros ou "
                            "sob um deles; symlink não é seguido "
                            "nem adotado — reconcilie a estrutura "
                            "prévia antes de instalar; nada foi "
                            "alterado"
                        )
                    continue
                kept.append(dirname)
            dirnames[:] = kept
            for filename in sorted(filenames):
                path = current / filename
                relative = path.relative_to(root).as_posix()
                if (
                    path.is_symlink()
                    and filename.lower() in record_dir_names
                ):
                    # Symlink quebrado ou para arquivo com nome de
                    # diretório de registros: o os.walk o lista
                    # entre arquivos, não diretórios; a recusa é a
                    # mesma do symlink de diretório, sem seguir.
                    raise RegistryCorrupted(
                        f"adoção recusada: {relative} é um "
                        "symlink de diretório de registros ou "
                        "sob um deles; symlink não é seguido "
                        "nem adotado — reconcilie a estrutura "
                        "prévia antes de instalar; nada foi "
                        "alterado"
                    )
                markdown = _is_markdown(filename)
                under_evidences = any(
                    part.lower() in ("evidences", "evidencias")
                    for part in relative.split("/")[:-1]
                )
                if not markdown and (
                    not under_evidences
                    or filename.startswith(".")
                ):
                    # Não-Markdown fora de evidences/ é fora de
                    # escopo (hooks, testes .mjs, wireframes,
                    # referências); anexo sob evidences/ adota
                    # com o documento principal (decisão registrada).
                    continue
                identity = _record_identity(
                    filename, evidence_scope=under_evidences
                )
                if (
                    relative in perfil_paths
                    or relative in perfil_legacy_paths
                    or relative == orientacao
                ):
                    # Perfis impostos nos caminhos canônicos e
                    # orientação inicial pré-existente: arquivos
                    # de entrada preservados, como a raiz. Sem
                    # lock nem manifest que prove geração, o termo
                    # neles é evidência declarada, nunca gerado
                    # excluído pelo caminho nem não-detectado no
                    # manifest; perfil pré-existente sem prova de
                    # geração é declarado como tal e o gate
                    # reprova até conformar núcleo e
                    # preenchimento — nunca sobrescrito nem movido.
                    if path.is_symlink() or not path.is_file():
                        raise RegistryCorrupted(
                            f"adoção recusada: {relative} não é "
                            "um arquivo regular; reconcilie a "
                            "estrutura prévia antes de instalar; "
                            "nada foi alterado"
                        )
                    raw = path.read_bytes()
                    text = raw.decode("utf-8", errors="replace")
                    perfil = perfil_paths.get(
                        relative
                    ) or perfil_legacy_paths.get(relative)
                    if perfil is not None:
                        entry = {
                            "perfil": perfil["nome"],
                            "origin": relative,
                            "sha256": hashlib.sha256(
                                raw
                            ).hexdigest(),
                            "treatment": (
                                "preservado-sem-prova-de-geracao"
                            ),
                        }
                        if relative in perfil_legacy_paths:
                            entry["renomear_para"] = names[
                                perfil["layout_key"]
                            ]
                        perfis_preexistentes.append(entry)
                        kind = (
                            "contexto"
                            if perfil["nome"] == "project-context"
                            else f"perfil:{perfil['nome']}"
                        )
                        label = (
                            "contexto canônico do projeto "
                            "(registros.contexto)"
                            if perfil["nome"] == "project-context"
                            else (
                                f"perfil imposto {perfil['nome']} "
                                f"(registros.{perfil['layout_key']})"
                            )
                        )
                        declare_preserved(
                            relative,
                            raw,
                            text,
                            kind,
                            f"{label}: evidência de "
                            "método legado declarada, arquivo "
                            "preservado no lugar; tratá-la como "
                            "histórico ou como vigente exige "
                            "decisão registrada do projeto",
                        )
                    else:
                        declare_preserved(
                            relative,
                            raw,
                            text,
                            "orientacao",
                            "orientação inicial pré-existente "
                            "(registros.orientacao) sem lock ou "
                            "manifest que prove geração pelo "
                            "CADENCE: evidência de método legado "
                            "declarada, arquivo preservado no "
                            "lugar; tratá-la como histórico ou "
                            "como vigente exige decisão registrada "
                            "do projeto",
                        )
                    continue
                if path.is_symlink() or not path.is_file():
                    if (
                        identity is not None
                        or _LEGACY_TRAMA_TERM.search(relative)
                        or sob_diretorio_registros(relative)
                    ):
                        raise RegistryCorrupted(
                            f"adoção recusada: {relative} não é um "
                            "arquivo regular; symlink de registro "
                            "ou sob diretório de registros não é "
                            "seguido nem adotado — reconcilie a "
                            "estrutura prévia antes de instalar; "
                            "nada foi alterado"
                        )
                    continue
                raw = path.read_bytes()
                if markdown:
                    try:
                        text = raw.decode("utf-8")
                    except UnicodeDecodeError as exc:
                        if identity is not None:
                            raise RegistryCorrupted(
                                f"adoção recusada: {relative} ilegível "
                                f"({exc}); nada foi alterado"
                            ) from exc
                        # Documento sem ID no nome: termo e campo ID
                        # são ASCII e sobrevivem à decodificação
                        # tolerante; os bytes originais são os
                        # movidos e hasheados.
                        text = raw.decode("utf-8", errors="replace")
                    legacy_trama = _has_trama_term(relative, text)
                    id_claims = _claimed_ids(
                        text, relative, _ID_FIELD
                    )
                    feature_claims = _claimed_ids(
                        text, relative, _FEATURE_ID_FIELD
                    )
                else:
                    # Anexo binário: campo ID não se lê de bytes
                    # de imagem/vídeo; só o caminho afirma termo.
                    text = ""
                    legacy_trama = bool(
                        _LEGACY_TRAMA_TERM.search(relative)
                    )
                    id_claims = []
                    feature_claims = []
                resolved = None
                if identity is not None:
                    resolved = _resolve_epic_scope(
                        relative,
                        identity[0],
                        identity[1],
                        identity[2],
                        [("ID", claimed) for claimed in id_claims]
                        + [
                            ("ID da Feature", claimed)
                            for claimed in feature_claims
                        ],
                    )
                if reconciliar and identity is not None:
                    identifier_scan = resolved[0]
                    registrado = (
                        identifier_scan in registry_ids
                        if identifier_scan
                        else False
                    )
                    if registrado and modo == "agents":
                        raise RegistryCorrupted(
                            "reconciliação recusada: "
                            f"{relative} afirma {identifier_scan}, "
                            "que já está no registro de IDs; "
                            "registro legado em .agents/ sobre ID "
                            "vigente é colisão de numeração, não "
                            "adoção — reconcilie a colisão com "
                            "decisão registrada antes de alocar ID "
                            "novo; nada foi alterado"
                        )
                    if registrado and modo == "adocao":
                        canonico = any(
                            relative == names[key]
                            or relative.startswith(names[key] + "/")
                            for key in (
                                "decisoes",
                                "adrs",
                                "specs",
                                "features",
                                "handoffs",
                                "walkthroughs",
                            )
                        )
                        entry = (
                            registry_ids.get(identifier_scan)
                            if isinstance(registry_ids, dict)
                            else None
                        )
                        historico_entry = bool(
                            isinstance(entry, dict)
                            and entry.get("historical")
                        )
                        if canonico or not legacy_trama or historico_entry:
                            # Registro vigente já contabilizado:
                            # reconciliação não move o vigente
                            # para o histórico.
                            continue
                        raise RegistryCorrupted(
                            "reconciliação recusada: "
                            f"{relative} é documento legado TRAMA "
                            f"afirmando {identifier_scan}, que já "
                            "está no registro como vigente; "
                            "colisão de numeração não se resolve "
                            "por adoção — decisão registrada do "
                            "projeto antes de alocar ID novo; "
                            "nada foi alterado"
                        )
                if identity is None:
                    if modo == "agents" and not _agents_record_dir(
                        relative
                    ):
                        # Integração vigente em .agents/ que não
                        # é registro identificável: preservada no
                        # lugar; termo TRAMA vira evidência
                        # declarada e ID afirmado em campo entra
                        # na contabilização comum, sem mover
                        # definição de agente por presunção.
                        declare_preserved(
                            relative,
                            raw,
                            text,
                            "agents",
                            "arquivo de integração em .agents/ "
                            "que não é registro identificável do "
                            "método legado: evidência declarada, "
                            "arquivo preservado no lugar; "
                            "tratá-lo como histórico ou como "
                            "vigente exige decisão registrada do "
                            "projeto",
                        )
                        continue
                    identifier, associated = None, None
                    kind = (
                        "documento-legado"
                        if markdown
                        else "anexo-evidencia"
                    )
                    for claimed in id_claims + feature_claims:
                        pending_claims.append(
                            (
                                relative,
                                claimed,
                                "documento",
                                legacy_trama,
                            )
                        )
                    if not legacy_trama and not under_evidences:
                        continue
                else:
                    identifier, associated, references = resolved
                    kind = identity[1]
                    for claimed in references:
                        pending_claims.append(
                            (
                                relative,
                                claimed,
                                "documento",
                                legacy_trama,
                            )
                        )
                if identifier is not None:
                    # Equivalência numérica: DEC-007 e DEC-0007
                    # reivindicam o mesmo número no mesmo escopo.
                    key = _numeric_id_key(identifier)
                    if key in identities:
                        raise RegistryCorrupted(
                            f"adoção recusada: {identifier} é "
                            f"reivindicado por {identities[key]} "
                            f"e por {relative}; mesmo número de ID "
                            "em dois registros é a colisão que a "
                            "adoção existe para evitar — reconcilie "
                            "antes de instalar; nada foi alterado"
                        )
                    identities[key] = relative
                if kind == "TM":
                    tm_number = int(
                        _TM_PREFIX.match(
                            Path(relative).name
                        ).group(1)
                    )
                    if tm_number in tm_counters:
                        raise RegistryCorrupted(
                            f"adoção recusada: TM-{tm_number:03d} é "
                            f"reivindicado por "
                            f"{tm_counters[tm_number]} e por "
                            f"{relative}; mesmo número de threat "
                            "model em dois arquivos é ambiguidade "
                            "de numeração — reconcilie antes de "
                            "instalar; nada foi alterado"
                        )
                    tm_counters[tm_number] = relative
                if kind in ("Handoff", "Walkthrough") or (
                    kind == "Evidence" and markdown
                ):
                    prefix = (
                        _EVIDENCE_PREFIX.match(Path(relative).name)
                        if kind == "Evidence"
                        else _HANDOFF_PREFIX.match(
                            Path(relative).name
                        )
                    )
                    associated_key = _numeric_id_key(associated)
                    if "-EPC" not in associated_key:
                        # Associado nu é do escopo do primeiro
                        # Épico: FTR-001 e FTR-001-EPC001
                        # reivindicam o mesmo contador.
                        associated_key += "-EPC001"
                    counter_key = (
                        kind,
                        int(prefix.group(2)),
                        associated_key,
                    )
                    # Escopo Épico+Feature (decisão registrada): a
                    # chave já carrega o Épico resolvido da pasta,
                    # do sufixo ou do campo; mesmo nome em Épicos
                    # diferentes não colide, mesmo contador no
                    # mesmo Épico+Feature colide.
                    if counter_key in handoff_counters:
                        raise RegistryCorrupted(
                            f"adoção recusada: {kind}-"
                            f"{int(prefix.group(2)):03d} da "
                            f"Feature {associated} é "
                            "reivindicado por "
                            f"{handoff_counters[counter_key]} "
                            f"e por {relative}; mesmo contador "
                            "no mesmo escopo Épico+Feature em dois "
                            "arquivos é ambiguidade de numeração — "
                            "reconcilie antes de instalar; "
                            "nada foi alterado"
                        )
                    handoff_counters[counter_key] = relative
                destination = f"{historico}/{relative}"
                dest_path = root / destination
                if dest_path.exists() or dest_path.is_symlink():
                    raise RegistryCorrupted(
                        f"adoção recusada: o destino histórico "
                        f"{destination} já existe; nada foi alterado"
                    )
                # Ancestrais do destino: arquivo ou symlink no
                # caminho (ex.: registros/historico/docs como
                # arquivo) só explodiria no mkdir da escrita, com
                # instalação parcial. Preflight nomeia aqui.
                ancestor = ""
                for part in destination.split("/")[:-1]:
                    ancestor = f"{ancestor}/{part}" if ancestor else part
                    ancestor_path = root / ancestor
                    if ancestor_path.is_symlink() or (
                        ancestor_path.exists()
                        and not ancestor_path.is_dir()
                    ):
                        raise RegistryCorrupted(
                            f"adoção recusada: o ancestral "
                            f"{ancestor} do destino histórico "
                            f"{destination} existe e não é um "
                            "diretório; reconcilie a estrutura "
                            "prévia antes de instalar; nada foi "
                            "alterado"
                        )
                detection = []
                if identity is not None:
                    detection.append("nome-com-id")
                if under_evidences:
                    detection.append("evidencia-legada")
                if legacy_trama:
                    detection.append("termo-trama")
                if modo == "agents":
                    detection.append("registro-identificavel-agents")
                found.append(
                    {
                        "id": identifier,
                        "kind": kind,
                        "associated_id": associated,
                        "origin": relative,
                        "destination": destination,
                        "sha256": hashlib.sha256(raw).hexdigest(),
                        "legacy_trama": legacy_trama,
                        "detection": detection,
                    }
                )
    if orientacao_ilegivel and (
        evidence
        or any(record.get("legacy_trama") for record in found)
    ):
        # A declaração do legado seria acrescentada à orientação
        # pré-existente na escrita; orientação não-UTF-8 explodiria
        # no meio da instalação. Recusa aqui, sem escrita.
        raise RegistryCorrupted(
            f"adoção recusada: {orientacao} pré-existente não é "
            "UTF-8 legível e há legado TRAMA a declarar nela; "
            "reconcilie o arquivo antes de instalar; nada foi "
            "alterado"
        )
    # Contabilização por equivalência numérica: claim DEC-007
    # referencia registro DEC-0007 adotado ou prévio, e vice-versa
    # — mesmo número, nenhuma alocação nasce sobre ele.
    accounted = {
        _numeric_id_key(identifier) for identifier in registry_ids
    }
    accounted |= {
        _numeric_id_key(identifier)
        for identifier in _adopted_ids(found)
    }
    for relative, claimed, kind, legacy_trama in pending_claims:
        if _numeric_id_key(claimed) in accounted:
            continue
        if kind == "raiz":
            raise RegistryCorrupted(
                f"adoção recusada: {relative} "
                + (
                    "contém o termo TRAMA (evidência de método "
                    "legado) e "
                    if legacy_trama
                    else ""
                )
                + f"afirma {claimed} na raiz do projeto, fora "
                "dos caminhos de adoção e sem registro adotado "
                "ou prévio desse ID; mova o registro para "
                "roots.registros, roots.docs ou caminho de "
                "registro identificável em .agents/ antes de "
                "instalar, ou reconcilie a numeração prévia; "
                "nada foi alterado"
            )
        if kind in ("contexto", "orientacao") or kind.startswith(
            "perfil:"
        ):
            if kind == "contexto":
                label = (
                    "contexto canônico do projeto "
                    "(registros.contexto)"
                )
            elif kind.startswith("perfil:"):
                perfil = PERFIL_POR_NOME[kind.split(":", 1)[1]]
                label = (
                    f"perfil imposto {perfil['nome']} "
                    f"(registros.{perfil['layout_key']})"
                )
            else:
                label = (
                    "orientação inicial pré-existente "
                    "(registros.orientacao)"
                )
            raise RegistryCorrupted(
                f"adoção recusada: {relative} ({label}) "
                + (
                    "contém o termo TRAMA (evidência de método "
                    "legado) e "
                    if legacy_trama
                    else ""
                )
                + f"afirma {claimed} em campo ID, sem registro "
                "adotado ou prévio desse ID; o ID afirmado "
                "contabiliza como na raiz — registre-o pela "
                "adoção de um arquivo em roots.registros ou "
                "roots.docs, ou reconcilie a numeração prévia "
                "antes de instalar; nada foi alterado"
            )
        if kind == "agents":
            raise RegistryCorrupted(
                f"adoção recusada: {relative} "
                + (
                    "contém o termo TRAMA (evidência de método "
                    "legado) e "
                    if legacy_trama
                    else ""
                )
                + f"afirma {claimed} em campo ID em .agents/, "
                "fora de diretório de registros e sem registro "
                "adotado ou prévio desse ID; mova o registro "
                "para diretório de registros em .agents/, "
                "roots.registros ou roots.docs antes de "
                "instalar, ou reconcilie a numeração prévia; "
                "nada foi alterado"
            )
        raise RegistryCorrupted(
            f"adoção recusada: {relative} afirma nenhum ID "
            + (
                "(documento legado TRAMA) "
                if legacy_trama
                else ""
            )
            + f"no nome e {claimed} em campo ID, sem registro "
            "adotado ou prévio desse ID; reconcilie a numeração "
            "prévia antes de instalar; nada foi alterado"
        )
    return {
        "records": sorted(found, key=lambda item: item["origin"]),
        "legacy_evidence": sorted(
            evidence, key=lambda item: item["origin"]
        ),
        "perfis_preexistentes": sorted(
            perfis_preexistentes, key=lambda item: item["origin"]
        ),
    }


def _historico_content(
    target: Path, names: dict[str, str]
) -> list[str]:
    """Conteúdo já presente em registros.historico, só leitura.

    Manifest e ``.gitkeep`` não são conteúdo histórico; qualquer
    outro arquivo ou symlink é. Histórico pré-existente sem
    manifest concluída e lock correspondentes não pode ser
    ignorado: os IDs dele ocupam numeração, e adotar por cima
    sobreporia ID antigo com ID novo.
    """
    root = target.resolve()
    historico = root / names["historico"]
    if historico.is_symlink() or not historico.is_dir():
        return []
    found = []
    for dirpath, dirnames, filenames in os.walk(historico):
        current = Path(dirpath)
        for dirname in dirnames:
            child = current / dirname
            if child.is_symlink():
                found.append(child.relative_to(root).as_posix())
        for filename in filenames:
            if filename == ".gitkeep":
                continue
            relative = (current / filename).relative_to(
                root
            ).as_posix()
            if relative == names["manifest_historico"]:
                continue
            found.append(relative)
    return sorted(found)


def _integration_signals(target: Path) -> list[str]:
    """Sinais de integração local entre agentes/sistemas, por existência.

    Só existência de caminhos conhecidos; conteúdo não é lido e
    nenhum sistema é presumido a partir do sinal — a orientação
    declara o sinal e pede confirmação do projeto.
    """
    root = target.resolve()
    return [
        signal
        for signal in INTEGRATION_SIGNALS
        if (root / signal).exists() or (root / signal).is_symlink()
    ]


def _adopted_ids(plan_records: list[dict]) -> dict[str, str]:
    """IDs que a adoção registra como histórico: ID -> origem.

    Identidades dos arquivos, Feature associada a Handoff/
    Walkthrough e Épico citado por ID com sufixo ou Spec: todos
    ocupam numeração, e a alocação seguinte continua acima deles.
    """
    adopted: dict[str, str] = {}
    for record in plan_records:
        candidates = []
        if record["id"]:
            candidates.append(record["id"])
        if record["associated_id"]:
            candidates.append(record["associated_id"])
        for identifier in candidates:
            adopted.setdefault(identifier, record["origin"])
            match = re.search(r"-EPC(\d{3,})$", identifier)
            spec = re.match(r"EPC-(\d{3,})-SPEC-", identifier)
            epic_num = (
                spec.group(1) if spec else match.group(1) if match else None
            )
            if epic_num:
                adopted.setdefault(
                    f"EPC-{int(epic_num):03d}", record["origin"]
                )
            elif re.match(r"(DEC|FTR|SPEC)-\d{3,}$", identifier):
                # ID nu histórico é do escopo do primeiro Épico:
                # registrá-lo como histórico ocupa o número nesse
                # escopo e exige o Épico no registro.
                adopted.setdefault("EPC-001", record["origin"])
    return adopted


def _calibration(
    registry_ids: dict,
    plan_records: list[dict],
    legacy_evidence: list[dict] | None = None,
) -> dict:
    """Calibração declarada: o que a instalação aprendeu do projeto.

    Contagens e maiores números por escopo, a partir dos IDs já
    registrados e dos adotados. É leitura de numeração e de sinais
    de integração — nenhuma inferência semântica sobre o conteúdo
    dos registros é feita nem declarada.
    """
    adopted = _adopted_ids(plan_records)
    all_ids = sorted(set(registry_ids) | set(adopted))
    counts: dict[str, int] = {}
    highest: dict[str, int] = {}
    for identifier in all_ids:
        spec = re.match(r"EPC-(\d{3,})-SPEC-(\d{3,})$", identifier)
        match = re.match(
            r"(EPC|ADR|DEC|FTR|SPEC)-(\d{3,})(?:-EPC(\d{3,}))?$",
            identifier,
        )
        if spec:
            counts["SPEC"] = counts.get("SPEC", 0) + 1
            key = f"SPEC@EPC-{int(spec.group(1)):03d}"
            highest[key] = max(highest.get(key, 0), int(spec.group(2)))
        elif match:
            id_type, number, epic_num = match.groups()
            counts[id_type] = counts.get(id_type, 0) + 1
            if id_type in ("EPC", "ADR"):
                key = id_type
            elif epic_num:
                key = f"{id_type}@EPC-{int(epic_num):03d}"
            else:
                key = f"{id_type}@EPC-001 (nu histórico)"
            highest[key] = max(highest.get(key, 0), int(number))
    adopted_trama = sorted(
        record["origin"]
        for record in plan_records
        if record.get("legacy_trama")
    )
    evidence_not_moved = sorted(
        item["origin"] for item in (legacy_evidence or [])
    )
    return {
        "adopted_records": len(plan_records),
        "adopted_ids": sorted(adopted),
        "legacy_trama": {
            "detected": bool(adopted_trama or evidence_not_moved),
            "adopted_files": adopted_trama,
            "evidence_not_moved": evidence_not_moved,
            "scope": LEGACY_TRAMA_SCOPE,
        },
        "counts_by_type": dict(sorted(counts.items())),
        "highest_by_scope": dict(sorted(highest.items())),
        "next_epic": f"EPC-{highest.get('EPC', 0) + 1:03d}",
        "next_adr": f"ADR-{highest.get('ADR', 0) + 1:03d}",
    }

def _entry_orientation_inicio(names: dict[str, str]) -> list[str]:
    """Entrada única e curta: o primeiro arquivo de qualquer harness."""
    return [
        "## Entrada única — leia isto primeiro, em qualquer harness",
        "",
        f"Este arquivo (`{names['orientacao']}`) é a **entrada "
        "única** e curta deste projeto: toda plataforma ou "
        "harness começa por ele, antes de qualquer outro "
        "arquivo. Arquivo nativo de plataforma, quando existir, "
        "só aponta para cá — adaptador de plataforma opcional, "
        "fora do núcleo, nunca substituto desta entrada.",
        "",
        f"- **Ferramenta instalada (autossuficiente):** "
        f"`{names['ferramenta_instalada']}` — método, templates e "
        "ferramenta vivem neste projeto, sem pasta externa do "
        "pacote. Opere de dentro dele: "
        f"`python {names['ferramenta_instalada']}/cadence.py "
        "sync --check`, "
        f"`python {names['ferramenta_instalada']}/gate.py`, "
        f"`python {names['ferramenta_instalada']}/cadence.py "
        "id alloc --type EPC` e, havendo legado não adotado, "
        f"`python {names['ferramenta_instalada']}/cadence.py "
        "sondar-legado` para diagnosticar o cenário somente "
        "leitura, ler o relatório e só então "
        "`reconciliar-legado --dry-run` antes de alocar ID "
        "novo (sondagem é diagnóstico de cenário; dry-run é "
        "plano de execução). "
        "O hook de pré-commit é imperativo: o CADENCE é a nova "
        "autoridade e conflito legado é substituído com registro "
        "no histórico, sem decisão do Operador.",
        f"- **Registros (SSoT):** `{names['registros']}` — "
        f"decisões (`{names['decisoes']}`), Specs "
        f"(`{names['specs']}`), Features (`{names['features']}`), "
        f"Handoffs (`{names['handoffs']}`), Walkthroughs "
        f"(`{names['walkthroughs']}`), histórico "
        f"(`{names['historico']}`) e IDs (`{names['ids']}`, "
        "alocados só pela ferramenta).",
    ]


def _entry_orientation_papeis(names: dict[str, str]) -> list[str]:
    """Entrada única: perfis, papéis como contrato e próximo passo."""
    return [
        f"- **Perfis impostos:** project-context "
        f"(`{names['contexto']}`), code-signature "
        f"(`{names['assinatura_codigo']}`) e "
        f"security-compliance (`{names['seguranca_conformidade']}`)"
        " — leitura obrigatória; preencher só nas áreas locais.",
        "- **Papéis (contratos):** Método, orientação aos "
        "agentes e fronteira de executor em instancia/metodo; "
        "templates por papel em instancia/templates "
        "(triade-tyche.md, triade-kallista.md, "
        "triade-daedalus.md, triade-argos.md, triade-ordo.md, "
        "triade-themis.md e handoff.md). Papel é contrato "
        "escrito versionado no projeto, não agente de "
        "plataforma: a IA assume o papel atribuído pelo "
        "Handoff pela duração da tarefa e o devolve ao "
        "entregar com Walkthrough.",
        "- **Próximo passo imediato:** execute a sequência "
        "pós-instalação determinística abaixo a partir do "
        "passo 1, na ordem, sem pular passo e sem depender da "
        "compreensão do agente. Lacuna ou contradição: pare "
        "no passo, registre e pergunte ao Operador.",
        "",
    ]


def _entry_orientation_lines(names: dict[str, str]) -> list[str]:
    """Entrada única completa: apontamentos, papéis e próximo passo."""
    return _entry_orientation_inicio(names) + _entry_orientation_papeis(
        names
    )


def _post_install_sequence_cabecalho() -> list[str]:
    """Cabeçalho da sequência pós-instalação determinística."""
    return [
        "## Sequência pós-instalação determinística",
        "",
        "Executado o instalador, isto é o que fazer, nesta "
        "ordem: um passo só começa com a saída registrada do "
        "anterior, e lacuna, contradição ou achado fora do "
        "esperado param a sequência no passo, com registro e "
        "pergunta ao Operador — nunca improviso.",
        "",
    ]


def _post_install_sequence_inicio() -> list[str]:
    """Passos 1 a 3 da sequência pós-instalação determinística."""
    return [
        "1. **Leia a entrada e os contratos.** Leia este "
        "arquivo inteiro, o Método, a orientação aos agentes e "
        "a fronteira de executor em instancia/metodo e os "
        "três perfis impostos. Saída: leitura completa; "
        "arquivo apontado ausente é instalação incompleta: "
        "pare e reporte, sem começar o rito.",
        "2. **Confirme o estado instalado.** Confira a "
        "calibração e o legado declarados abaixo e o "
        "cadence.lock; rode cadence sync --check (verde) e o "
        "gate determinístico (vermelho esperado somente "
        "pelos perfis ainda INCOMPLETO ou com placeholder). "
        "Saída: comandos e saídas registrados no registro de "
        "Tyché do passo 3; qualquer outro achado para a "
        "sequência, sem contorno. Havendo legado suspeito ou "
        "não adotado, rode cadence sondar-legado (diagnóstico "
        "somente leitura; --json para o relatório "
        "estruturado), leia e registre o relatório e só então "
        "reconcilie: sondar, ler o relatório, reconciliar.",
        "3. **Classifique o Trivium.** Projeto em "
        "desenvolvimento, novo ou com método anterior/legado, "
        "com o modo de captura de cada variável. Saída: "
        "classificação registrada no registro de Tyché, "
        "copiado do template triade-tyche.md instalado; "
        "legado é evidência e calibração, nunca vigente sem "
        "decisão registrada.",
    ]


def _post_install_sequence_rito() -> list[str]:
    """Passos 4 a 6: Initium/Terminus, dimensionamento e Handoffs."""
    return [
        "4. **Responda Initium e Terminus** no registro de "
        "Tyché, com estado declarado por item (verificado no "
        "repositório, verificado no ambiente, declarado pelo "
        "Operador, aprovado mas não implementado, ou "
        "histórico/não verificado). Saída: seis respostas "
        "registradas; item sem evidência é lacuna declarada "
        "com pergunta ao Operador, nunca invenção.",
        "5. **Dimensione e declare o modo de execução.** "
        "Pequeno, Médio ou Grande, decidido pela Tríade com "
        "evidência registrada, com gatilhos e papéis ativos. "
        "Se o harness permite subagentes: delegação a "
        "subagentes, um Handoff por papel ou tarefa. Se não "
        "permite: acumulação sequencial pela mesma IA, um "
        "papel por vez, troca declarada e registros "
        "separados por papel. Saída: porte, gatilhos, papéis "
        "ativos e modo registrados no registro de Tyché.",
        "6. **Emita um Handoff por papel ou tarefa antes de "
        "executar**, atribuindo o papel, o contrato e o "
        "template, o escopo, o entregável, o critério de "
        "saída e o revisor distinto designado. Sem Handoff, "
        "não execute; quem executa não escreve a própria "
        "ordem — na acumulação sequencial vale a exceção "
        "nomeada do Método (§ 8.10): a mesma IA escreve a "
        "ordem no passo do Coordenador, registrada e "
        "separada, declarando a acumulação e a exceção, "
        "antes da troca de papel, e não a altera depois de "
        "assumir o papel executor; a mitigação é a revisão "
        "distinta obrigatória. Saída: Handoffs registrados.",
    ]


def _post_install_sequence_fechamento() -> list[str]:
    """Passos 7 a 10: entregáveis, especialistas e fechamento."""
    return [
        "7. **Execute os entregáveis dos papéis ativos** na "
        "ordem Tyché, Kallista, Daedalus, Argos, Ordo e "
        "Themis, cada um no seu template instalado, com "
        "registro separado, evidência com estado declarado, "
        "revisão distinta obrigatória nos dois modos "
        "(delegação e acumulação) e a aprovação que o "
        "critério de saída do papel exige. Sem revisor "
        "distinto disponível, pare antes do aceite e peça "
        "ao Operador: acumulação nunca vira autorrevisão.",
        "8. **Sugira especialistas** com justificativa "
        "registrada e aguarde o Operador provisionar "
        "orientações e SKILLs. Nenhum agente nasce por "
        "decisão autônoma de outro agente.",
        "9. **Preencha os três perfis impostos** só nas "
        "áreas locais, rode o gate determinístico até verde "
        "e instale e verifique o hook de pré-commit neste "
        "repositório (cadence hook install e cadence hook "
        "verify). Gate vermelho fora dos perfis para a "
        "sequência: registre o achado, não contorne.",
        "10. **Só então aloque o primeiro Épico** pela "
        "ferramenta e comece a operação pelo Método. Antes "
        "dos passos 1 a 9 registrados, a implantação não se "
        "declara concluída.",
        "",
    ]


def _post_install_sequence_lines() -> list[str]:
    """Sequência pós-instalação determinística completa (10 passos)."""
    return (
        _post_install_sequence_cabecalho()
        + _post_install_sequence_inicio()
        + _post_install_sequence_rito()
        + _post_install_sequence_fechamento()
    )



def _triade_orientation_abertura() -> list[str]:
    """Abertura da seção da Tríade: Trivium, Initium e Terminus."""
    return [
        "",
        "## Tríade de implantação",
        "",
        "Implantar o CADENCE neste projeto segue o rito padrão "
        "da Tríade de implantação, definido no Método instalado "
        "(instancia/metodo). Conduza a sequência e registre cada "
        "passo; nada relevante vive só em conversa:",
        "",
        "1. **Trivium — classifique a variável:** projeto em "
        "desenvolvimento (responda por análise do repositório e "
        "confirme com o negócio), projeto novo (entrevista "
        "técnica norteada pelas perguntas) ou projeto com método "
        "anterior/legado (leia o histórico adotado como "
        "evidência e calibração; legado nunca é vigente sem "
        "decisão registrada deste projeto).",
        "2. **Initium e Terminus — responda com estado declarado "
        "por item** (verificado no repositório, verificado no "
        "ambiente, declarado pelo Operador, aprovado mas não "
        "implementado, ou histórico/não verificado). Initium: "
        "qual problema o software resolve, quem vai usar, como o "
        "usuário faria a ação principal na tela. Terminus: "
        "Definition of Done, restrições inegociáveis e o que "
        "ficará de fora.",
    ]


def _triade_orientation_dimensionamento() -> list[str]:
    """Dimensionamento Pequeno/Médio/Grande e exceção do Grande."""
    return [
        "3. **Dimensione Pequeno, Médio ou Grande:** quem "
        "dimensiona é a Tríade, com evidência de Initium e "
        "Terminus registrada; o Operador sugere, e divergência "
        "dele vira decisão registrada assumindo o risco "
        "nomeado. Em Pequeno e Médio, gatilhos declarados (dados "
        "pessoais, exposição externa, regulação, terceiros, "
        "stack que justifique) ativam papéis além do nível; em "
        "Grande, equipe completa é o padrão — o porte é o "
        "gatilho — e dispensar papel exige decisão registrada "
        "do Operador assumindo o risco.",
    ]


def _triade_orientation_papeis() -> list[str]:
    """Entregáveis por papel, templates e espelho contra SSoT."""
    return [
        "4. **Entregáveis por papel nos templates instalados** "
        "(instancia/templates): Tyché, Product Manager "
        "(triade-tyche.md); Kallista, Product Designer "
        "(triade-kallista.md, Figma/FigJam); Daedalus, Arquiteto "
        "(triade-daedalus.md, Figma/FigJam); Argos, Analista de "
        "Segurança (triade-argos.md, verificações oficiais da "
        "stack declaradas no security-compliance); Ordo, "
        "Analista de Governança (triade-ordo.md, Notion e quadro "
        "kanban sob a Governança); Themis, Analista de "
        "Conformidade (triade-themis.md, matriz de controles e "
        "evidências). Copie o template como registro do "
        "projeto; a cópia instalada é referência somente "
        "leitura. Ferramenta padrão definitiva é "
        "espelho/interface: a SSoT continua sendo o "
        "repositório, nos registros do Método, e espelho "
        "desatualizado é defeito de governança, nunca fonte "
        "alternativa. Papel acumulado em porte pequeno registra "
        "cada entrega separada; executor nunca revisa o próprio "
        "entregável.",
    ]


def _triade_orientation_fechamento() -> list[str]:
    """Especialistas por sugestão e fechamento da implantação."""
    return [
        "5. **Especialistas por sugestão e provisionamento:** a "
        "Tríade sugere agentes especialistas com justificativa "
        "registrada e o Operador provisiona orientações e "
        "SKILLs. Nenhum agente nasce por decisão autônoma de "
        "outro agente.",
        "6. **Feche a implantação:** três perfis impostos "
        "preenchidos só nas áreas locais, gate determinístico "
        "verde e hook de pré-commit instalado e verificado "
        "neste repositório (cadence hook install e cadence hook "
        "verify). Só então aloque o primeiro Épico pela "
        "ferramenta e comece a operação pelo Método.",
    ]


def _triade_orientation_lines() -> list[str]:
    """Seção da Tríade de implantação da orientação inicial.

    Conduz o rito do Método a partir do instalado: aponta para
    Método e templates, sem ser segunda fonte de regras
    (decisão registrada, item 4).
    """
    return (
        _triade_orientation_abertura()
        + _triade_orientation_dimensionamento()
        + _triade_orientation_papeis()
        + _triade_orientation_fechamento()
    )


def _orientation_text(plan: dict, names: dict[str, str]) -> str:
    """Orientação inicial gerada na instalação, bifurcada por integração."""
    signals = plan["integration_signals"]
    calibration = plan["calibration"]
    lines = [
        "# Orientação inicial do CADENCE neste projeto",
        "",
        "Gerada pelo instalador a partir do que foi detectado no "
        "projeto; não é cópia gerada do pacote e pode ser editada "
        "pelo projeto. A orientação completa aos agentes está no "
        "documento de orientação da instância instalada "
        "(instancia/metodo).",
        "",
    ]
    lines += _entry_orientation_lines(names)
    lines += _post_install_sequence_lines()
    lines += [
        "## Calibração da instalação",
        "",
        f"- Registros pré-existentes adotados como histórico: "
        f"{calibration['adopted_records']} "
        f"(destino: `{names['historico']}`, manifest: "
        f"`{names['manifest_historico']}`).",
        f"- IDs adotados como histórico: "
        f"{', '.join(calibration['adopted_ids']) or 'nenhum'}.",
        f"- Maiores números por escopo: "
        f"{calibration['highest_by_scope'] or 'nenhum'}.",
        f"- Próximo Épico alocável: {calibration['next_epic']}; "
        f"próximo ADR alocável: {calibration['next_adr']}. A "
        "numeração continua da pré-existente: nenhum ID novo "
        "reinicia do 1 sobre ID antigo nem sobrepõe registro "
        "histórico.",
        "- A calibração é de numeração e de sinais de integração; "
        "o conteúdo dos registros históricos não foi interpretado "
        "pelo instalador. Leia o histórico antes de decidir sobre "
        "o que ele registra.",
        "",
        "## Legado TRAMA",
        "",
    ]
    legacy = calibration.get("legacy_trama") or {}
    if legacy.get("detected"):
        lines += [
            "**Método legado TRAMA detectado** na primeira "
            "instalação: o termo TRAMA, fora dos arquivos gerados "
            "pelo CADENCE, é evidência imediata do método anterior "
            "e recebeu o tratamento histórico, sem renumerar nada "
            "e com a numeração continuada acima do maior número "
            "adotado de cada escopo.",
            "",
            "- Adotados para o histórico "
            f"(`{names['historico']}`, manifest "
            f"`{names['manifest_historico']}` com origem, destino, "
            "hash e proveniência): "
            + (
                ", ".join(
                    f"`{origin}`"
                    for origin in legacy.get("adopted_files") or []
                )
                or "nenhum arquivo"
            )
            + ".",
            "- Evidência declarada sem movimentação (arquivo de "
            "entrada preservado no lugar): "
            + (
                ", ".join(
                    f"`{origin}`"
                    for origin in legacy.get("evidence_not_moved")
                    or []
                )
                or "nenhuma"
            )
            + ".",
            "- Conteúdo legado não é vigente: nada do histórico "
            "nem da evidência declarada vira regra, registro ou "
            "conteúdo vigente sem decisão registrada deste "
            "projeto, após leitura e revisão.",
        ]
    else:
        lines += [
            "Nenhuma evidência do método legado TRAMA foi "
            "detectada na primeira instalação.",
        ]
    lines += [
        "",
        "Escopo da detecção: " + LEGACY_TRAMA_SCOPE + ". Termo "
        "fora desse escopo não é detectado nem presumido; a "
        "instância instalada cita o TRAMA como método anterior e "
        "fica fora do escopo, e reexecutar o instalador sobre "
        "esta instalação, com lock presente, não reclassifica "
        "nada — inclusive esta orientação.",
        "",
    ]
    lines += [
        "",
        "## Perfis impostos obrigatórios",
        "",
        "Três perfis de projeto são impostos nesta instalação, sem "
        "opção de pular nenhum; o instalador criou a cópia "
        "preenchível de cada um no caminho canônico do layout e "
        "preserva byte a byte perfil já preenchido nas "
        "reexecuções:",
        "",
        f"- **project-context** (`{names['contexto']}`): síntese "
        "específica do projeto, fontes de verdade e estado, por "
        "captura com evidência e entrevista ao Operador, nunca por "
        "inferência. Estado INCOMPLETO reprova no gate e bloqueia "
        "trabalho dependente de fonte de verdade ainda não "
        "determinada.",
        f"- **code-signature** (`{names['assinatura_codigo']}`): "
        "assinatura de código com organização por domínio, "
        "divisores CONTRACTS/GUARDS/EXECUTION nesta ordem, limite "
        "de 30 linhas por unidade executável e Tier 2 por risco; "
        "complete o mapeamento local de linguagem, sintaxe de "
        "comentário e ferramentas sem enfraquecer o núcleo.",
        f"- **security-compliance** "
        f"(`{names['seguranca_conformidade']}`): controles fixos "
        "de segurança sobre NIST SSDF e OWASP — segredos e dados "
        "sensíveis, ferramentas e testes obrigatórios, "
        "dependências e cadeia de suprimentos, infra, "
        "configuração e conteúdo não confiável; complete o perfil "
        "local sem remover controle. Falha ou não execução de "
        "verificação obrigatória bloqueia a conclusão da Feature, "
        "salvo exceção registrada e aprovada pelo Operador com "
        "risco, justificativa, escopo e prazo.",
        "",
        "**Preenchimento obrigatório após o init:** preencha os "
        "três perfis só nas áreas delimitadas por marcadores "
        "area-local. O texto entre marcadores nucleo-fixo é o "
        "núcleo fixo: não edite, remova nem enfraqueça trecho "
        "algum e não escreva fora das áreas locais. O template "
        "original instalado é somente leitura e o gate compara o "
        "núcleo do arquivo preenchido contra ele e contra o hash "
        "registrado no lock, fail-closed: perfil ausente, "
        "placeholder, INCOMPLETO, marcador apagado e núcleo "
        "alterado reprovam nomeando perfil e trecho. Antes do "
        "preenchimento o gate reprova — é o comportamento "
        "esperado, não defeito da instalação. Mudança legítima do "
        "núcleo só por nova versão do pacote ou por decisão "
        "registrada do Operador deste projeto, com o lock "
        "atualizado pelo comando cadence perfis aceitar-nucleo; "
        "edição silenciosa de agente nunca é mudança legítima. O "
        "gate verifica presença, estrutura e preenchimento "
        "estrutural; não verifica veracidade semântica.",
    ]
    renomeados = plan.get("perfis_renomear") or []
    if renomeados:
        lines += [
            "",
            "Perfis com nome legado traduzido renomeados para o "
            "nome canônico, sem localização e sem perder "
            "preenchimento (decisão registrada): "
            + ", ".join(
                f"{item['perfil']}: `{item['de']}` -> "
                f"`{item['para']}`"
                for item in renomeados
            )
            + ". O hash do núcleo registrado no lock não muda: "
            "a trava registra template, marcadores e hash do "
            "núcleo, não o caminho da cópia preenchida.",
        ]
    preexistentes = plan.get("perfis_preexistentes") or []
    if preexistentes:
        lines += [
            "",
            "Perfis pré-existentes sem prova de geração, "
            "preservados byte a byte e declarados (não "
            "sobrescritos nem movidos): "
            + ", ".join(
                f"{item['perfil']} em `{item['origin']}`"
                for item in preexistentes
            )
            + ". O gate reprova cada um até conformar núcleo e "
            "preenchimento ao template imposto. Decisão do "
            "Operador, sozinha, não aprova pré-existente sem "
            "marcadores nem com sequência divergente: a exceção "
            "de aceitar-nucleo cobre só o texto dos trechos do "
            "núcleo de perfil já conforme na sequência de "
            "marcadores. A saída é o Operador decidir o destino "
            "do conteúdo antigo fora do caminho canônico (por "
            "exemplo, o histórico) e o perfil canônico passar a "
            "ser a cópia do template imposto preenchida só nas "
            "áreas locais.",
        ]
    lines += _triade_orientation_lines()
    lines += [
        "",
        "## Caminho sugerido aos agentes",
        "",
    ]
    if signals:
        lines += [
            "Integração local detectada (sinais por existência, "
            "confirme no projeto): "
            + ", ".join(f"`{signal}`" for signal in signals)
            + ".",
            "",
            "**Use a integração que o projeto já tem, sem automação "
            "nova.** Os agentes e sistemas locais conversam pelos "
            "caminhos do CADENCE: Handoff como ordem de trabalho, "
            "Walkthrough como evidência, registros um arquivo por "
            "registro nos diretórios do layout, IDs alocados pela "
            "ferramenta e gate determinístico antes do aceite. O "
            "CADENCE sugere o caminho; quem executa é a integração "
            "existente, agnóstica de plataforma.",
        ]
    else:
        lines += [
            "Nenhum sinal conhecido de integração local entre "
            "agentes/sistemas foi detectado.",
            "",
            "**Sugestão, fora do núcleo: automação com n8n como "
            "adaptador opcional.** O CADENCE não instala nem prova "
            "essa automação; ela reaproveita os aprendizados já "
            "registrados no método: quarentena fail-closed para "
            "ordem inválida ou conflitante, contrato de transporte "
            "com Handoff oficial como única ordem, permissões "
            "escopadas por prefixo de fluxo (nunca liberação "
            "geral), revisão por agente distinto do executor e "
            "evidência registrada de cada execução. Sem automação, "
            "o caminho manual pelos mesmos registros continua "
            "válido: Handoff, Walkthrough, IDs pela ferramenta e "
            "gate antes do aceite.",
        ]
    lines += [
        "",
        "## Ordem de trabalho",
        "",
        "1. Operador delega ao Coordenador; Coordenador traduz e "
        "emite o Handoff oficial; Arquiteto propõe Épico, Spec e "
        "Features; Executor entrega em branch própria com "
        "Walkthrough; Revisor distinto revisa com artefato "
        "próprio; gate de Épico do Operador trava o próximo Épico.",
        "2. Evidência esperada: comandos exatos e saídas, desvios "
        "com motivo, pendências com responsável. Execução parcial "
        "nunca é registrada como sucesso.",
        "3. Automação, quando existir, é adaptador opcional fora "
        "do núcleo: o contrato é a fronteira de executor da "
        "instância, não a ferramenta de transporte.",
        "",
    ]
    return "\n".join(lines)


def _check_structure_path(target: Path, relative: str, what: str) -> Path:
    """Valida um caminho da estrutura instalada, sem escrever nada.

    Existente tem de ser diretório de verdade: arquivo ou symlink
    ocupando o caminho é conflito nomeado, nunca sobrescrita nem
    travessia silenciosa. Devolve o caminho contido resolvido.
    """
    unresolved = target.resolve() / relative
    if unresolved.is_symlink() or (
        unresolved.exists() and not unresolved.is_dir()
    ):
        raise RegistryCorrupted(
            f"conflito de instalação: {what} ({unresolved}) existe e "
            "não é um diretório; nada foi alterado"
        )
    return resolve_contained(target, relative, what=what)


def _preflight_init(
    source_root: Path,
    target: Path,
    names: dict[str, str],
    files: dict[str, str],
) -> dict:
    """Confere todos os conflitos do ``init`` antes de qualquer escrita.

    Idempotência não destrutiva (FTR-006-EPC002): reexecutar o
    ``init`` sobre uma instalação íntegra é no-op de conteúdo e
    preserva registros e IDs do projeto-alvo. O que ele nunca faz é
    apagar em silêncio: instância editada à mão, lock de outro
    estado do pacote (atualização é fora desta EPC; regenerar cópias
    é o ``sync``), instância sem lock (estrutura desconhecida),
    registro de IDs corrompido e caminho ocupado falham fechados,
    nomeando o conflito, sem escrita parcial.
    """
    if target.exists() and not target.is_dir():
        raise RegistryCorrupted(
            f"conflito de instalação: o alvo {target} existe e não "
            "é um diretório; nada foi alterado"
        )
    for ancestor in target.resolve().parents:
        if ancestor.exists() and not ancestor.is_dir():
            raise RegistryCorrupted(
                f"conflito de instalação: {ancestor} no caminho do "
                "alvo existe e não é um diretório; nada foi alterado"
            )
    instancia = resolve_contained(
        target, names["instancia"], what="roots.instancia"
    )
    lock_path = resolve_contained(target, names["lock"], what="lock")
    first_install = not (
        lock_path.is_file() and not lock_path.is_symlink()
    )
    if lock_path.is_file() and not lock_path.is_symlink():
        lock = load_lock(lock_path)
        if lock.get("pacote_version") != PACKAGE_VERSION:
            raise RegistryCorrupted(
                "conflito de instalação: o cadence.lock do alvo é "
                f"da versão {lock.get('pacote_version')!r} e o "
                f"pacote em execução é {PACKAGE_VERSION}; "
                "atualização entre versões é cadence migrate "
                "(plano declarado, fail-closed), não init "
                "silencioso; nada foi alterado"
            )
        if lock["pacote_hash"] != package_hash(files):
            raise RegistryCorrupted(
                "conflito de instalação: o cadence.lock do alvo é de "
                "outro estado do pacote; para atualizar instalação "
                "existente entre versões, use cadence migrate "
                "(plano declarado, fail-closed); para regenerar as "
                "cópias geradas da mesma versão, use cadence sync; "
                "nada foi alterado"
            )
        if instancia.exists() and not instancia.is_dir():
            raise RegistryCorrupted(
                f"conflito de instalação: {instancia} existe e não "
                "é um diretório; nada foi alterado"
            )
        if instancia.exists():
            divergences = _lock_file_divergences(
                lock["files"], tree_files(instancia)
            )
            if divergences:
                raise RegistryCorrupted(
                    "conflito de instalação: a instancia/ do alvo "
                    "diverge do lock ("
                    + "; ".join(divergences)
                    + "); o init não apaga edição manual — para "
                    "regenerar as cópias, use cadence sync; nada "
                    "foi alterado"
                )
    elif lock_path.exists() or lock_path.is_symlink():
        raise RegistryCorrupted(
            f"conflito de instalação: {lock_path} existe e não é "
            "um arquivo regular; nada foi alterado"
        )
    elif instancia.exists() or instancia.is_symlink():
        raise RegistryCorrupted(
            f"conflito de instalação: {instancia} existe sem "
            "cadence.lock; estrutura desconhecida não é "
            "sobrescrita pelo init; nada foi alterado"
        )
    _check_structure_path(target, names["registros"], "roots.registros")
    for key in SCAFFOLD_DIRS:
        _check_structure_path(target, names[key], f"registros.{key}")
    # Perfis impostos: destino ocupado por não-regular, destino
    # fora da raiz ou template ausente/sem trava na fonte é
    # conflito fail-closed nomeando o perfil, antes de qualquer
    # escrita — nunca instalação parcial sem um dos três.
    for perfil in PERFIS_IMPOSTOS:
        key = perfil["layout_key"]
        destino = target.resolve() / names[key]
        if destino.is_symlink() or (
            destino.exists() and not destino.is_file()
        ):
            raise RegistryCorrupted(
                f"conflito de instalação: perfil imposto "
                f"{perfil['nome']} em registros.{key} ({destino}) "
                "existe e não é um arquivo regular; nada foi "
                "alterado"
            )
        resolve_contained(target, names[key], what=f"registros.{key}")
    # Nome canônico sem localização (decisão registrada): cópia
    # preenchida ainda no nome legado traduzido é renomeada pelo
    # init idempotente, preservando o conteúdo; canônico e legado
    # juntos, ou legado não-regular, é ambiguidade fail-closed
    # aqui, antes de qualquer escrita. Instalação de versão
    # anterior não chega aqui: lock de outra versão já recusou
    # acima nomeando o migrate, que faz a mesma renomeação no
    # salto suportado.
    perfis_renomear = _plan_perfil_renames(
        target, names, rotulo="instalação"
    )
    perfis_lock(source_root, names)
    ids = target.resolve() / names["ids"]
    if ids.is_symlink() or (ids.exists() and not ids.is_file()):
        raise RegistryCorrupted(
            f"conflito de instalação: registros.ids ({ids}) existe "
            "e não é um arquivo regular; nada foi alterado"
        )
    registry = None
    if ids.is_file():
        # Registro existente é história do projeto-alvo: valida e
        # preserva. Corrompido, o init para aqui, sem tocar em nada.
        registry = load_registry(
            resolve_contained(target, names["ids"], what="registros.ids")
        )
    for key in ("orientacao", "manifest_historico"):
        path = target.resolve() / names[key]
        if path.is_symlink() or (path.exists() and not path.is_file()):
            raise RegistryCorrupted(
                f"conflito de instalação: registros.{key} ({path}) "
                "existe e não é um arquivo regular; nada foi alterado"
            )
        resolve_contained(target, names[key], what=f"registros.{key}")
    manifest_path = target.resolve() / names["manifest_historico"]
    manifest_status = None
    manifest = None
    if manifest_path.is_file():
        try:
            # Mesma primitiva única do registro, do layout e do
            # lock (item 3j): chave duplicada no manifest
            # histórico reprova nomeando chave e arquivo, nunca
            # por última ocorrência em silêncio — um segundo
            # ``status`` não fabrica adoção concluída.
            manifest = _schema.loads_json_no_duplicates(
                manifest_path.read_text(encoding="utf-8"),
                RegistryCorrupted,
                rotulo="manifest histórico",
                path=manifest_path,
            )
        except RegistryCorrupted as exc:
            raise RegistryCorrupted(
                f"conflito de instalação: {exc}; nada foi alterado"
            ) from exc
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise RegistryCorrupted(
                f"conflito de instalação: manifest histórico "
                f"ilegível ({manifest_path}): {exc}; nada foi alterado"
            ) from exc
        if isinstance(manifest, dict):
            manifest_status = manifest.get("status")
    # Reinstalação sobre registros preservados (FTR-002-EPC005,
    # C5): após a desinstalação padrão, lock e instância somem e
    # registros, histórico, manifest concluída, ids válido e
    # perfis preenchidos ficam. Sem reconhecer esse estado, o
    # init recusaria o manifest sem lock e a numeração preservada
    # não teria retorno. O reconhecimento é estrito — manifest
    # concluída gerada por esta ferramenta, registro de IDs
    # válido e instância ausente (instância sem lock já recusou
    # acima) — e não é adoção nova: nada é movido, reclassificado
    # nem renumerado; só o gerado e o lock voltam, criando o que
    # faltar do esqueleto e dos perfis. Manifest sem ids válido
    # continua conflito, como antes.
    reinstalacao = bool(
        first_install
        and isinstance(manifest, dict)
        and manifest_status == "concluida"
        and manifest.get("generated_by") == "cadence init"
        and manifest.get("version") == 1
        and registry is not None
    )
    if manifest_path.is_file() and not (
        manifest_status == "concluida"
        and (not first_install or reinstalacao)
    ):
        raise RegistryCorrupted(
            "conflito de instalação: manifest histórico sem "
            "instalação concluída correspondente "
            f"({manifest_path}); adoção incompleta ou estrutura "
            "desconhecida não é sobrescrita — reconcilie antes "
            "de instalar; nada foi alterado"
        )
    # Adoção só na primeira instalação: com lock presente — ou na
    # reinstalação sobre registros preservados — os registros do
    # alvo já são a estrutura vigente/histórica dele e reexecutar
    # o init não move nada (idempotência).
    scan = (
        _scan_preexisting(
            target, names, (registry or {}).get("ids", {})
        )
        if first_install and not reinstalacao
        else {
            "records": [],
            "legacy_evidence": [],
            "perfis_preexistentes": [],
        }
    )
    records = scan["records"]
    # Histórico já com conteúdo só é legítimo como resultado de
    # adoção concluída desta ferramenta: manifest concluída e
    # cadence.lock correspondentes. Sem os dois, o conteúdo seria
    # ignorado pela varredura e um ID novo poderia sobrepor o ID
    # já arquivado nele — recusa nomeada, antes de qualquer escrita.
    historico_content = _historico_content(target, names)
    if historico_content and (
        (first_install and not reinstalacao)
        or manifest_status != "concluida"
    ):
        extra = (
            f" e mais {len(historico_content) - 1} arquivo(s)"
            if len(historico_content) > 1
            else ""
        )
        raise RegistryCorrupted(
            "conflito de instalação: registros.historico já contém "
            f"{historico_content[0]}{extra} sem manifest histórico "
            "concluída e cadence.lock correspondentes; histórico "
            "pré-existente ignorado sobreporia IDs já usados — "
            "reconcilie a numeração prévia (registre os IDs ou "
            "mova o conteúdo para fora de registros.historico) "
            "antes de instalar; nada foi alterado"
        )
    # Hook imperativo conferido antes de qualquer escrita (B3/
    # B4): em raiz de repositório Git, registro de substituições
    # corrompido ou caminho do hook não-regular recusa o init
    # com o alvo byte a byte como estava; fora de Git é a
    # exceção declarada e o preflight só a nomeia na imposição.
    _hook.hook_preflight(target)
    registry_ids = registry["ids"] if registry else {}
    return {
        # Na reinstalação o scaffold não roda adoção: preserva
        # registros, manifest, ids e perfis como estão.
        "first_install": first_install and not reinstalacao,
        "reinstalacao": reinstalacao,
        "records": records,
        "legacy_evidence": scan["legacy_evidence"],
        "perfis_preexistentes": scan.get("perfis_preexistentes")
        or [],
        "perfis_renomear": perfis_renomear,
        "registry": registry,
        "integration_signals": _integration_signals(target),
        "calibration": _calibration(
            registry_ids, records, scan["legacy_evidence"]
        ),
    }


def _scaffold_registros(
    source_root: Path,
    target: Path,
    names: dict[str, str],
    plan: dict,
) -> None:
    """Cria o esqueleto de registros que ainda não existe no alvo.

    Só cria o que falta: pasta existente, registro de IDs existente
    e perfil imposto já existente — preenchido ou pré-existente sem
    prova de geração — são preservados byte a byte. Pasta vazia
    ganha ``.gitkeep`` para a estrutura sobreviver ao
    versionamento do projeto consumidor; pasta com conteúdo não
    ganha arquivo nenhum. Os três perfis impostos nascem como
    cópia preenchível do template nos caminhos canônicos do
    layout, sem opção de pular nenhum — preenchê-los só nas áreas
    locais é do projeto, e o ``sync`` nunca os cria nem os altera
    (não são cópia gerada; a cópia gerada é o template original
    somente leitura na instância).
    """
    for key in SCAFFOLD_DIRS:
        path = resolve_contained(target, names[key], what=f"registros.{key}")
        path.mkdir(parents=True, exist_ok=True)
        if not any(path.iterdir()):
            (path / ".gitkeep").write_text("", encoding="utf-8")
    # Renomeação reparadora do nome legado traduzido ao canônico
    # (decisão registrada), validada no preflight e reconferida aqui:
    # estado que mudou entre preflight e escrita recusa nomeando
    # o perfil, nunca sobrescreve canônico que surgiu no meio.
    for item in plan.get("perfis_renomear") or []:
        origem = resolve_contained(
            target, item["de"], what="perfil.nome-legado"
        )
        destino = resolve_contained(
            target, item["para"], what="perfil.nome-canonico"
        )
        if (
            origem.is_symlink()
            or not origem.is_file()
            or destino.exists()
            or destino.is_symlink()
        ):
            raise RegistryCorrupted(
                f"renomeação do perfil {item['perfil']} "
                f"interrompida: {item['de']} -> {item['para']} "
                "mudou desde o preflight; reconcilie e rode o "
                "init de novo"
            )
        destino.parent.mkdir(parents=True, exist_ok=True)
        os.rename(origem, destino)
        digest = hashlib.sha256(destino.read_bytes()).hexdigest()
        if digest != item["sha256"]:
            raise RegistryCorrupted(
                f"renomeação do perfil {item['perfil']} "
                f"interrompida: hash divergente em {item['para']} "
                "após renomear de "
                f"{item['de']}; conteúdo preservado no nome "
                "canônico, confira antes de continuar"
            )
    for perfil in PERFIS_IMPOSTOS:
        key = perfil["layout_key"]
        destino = resolve_contained(
            target, names[key], what=f"registros.{key}"
        )
        if not destino.exists():
            destino.parent.mkdir(parents=True, exist_ok=True)
            _copy_no_symlink(
                _source_dir(source_root, names, "templates")
                / perfil["template"],
                destino,
            )
    ids = resolve_contained(target, names["ids"], what="registros.ids")
    records = plan["records"]
    if plan["first_install"]:
        legacy = plan["calibration"].get("legacy_trama") or {}
        manifest = {
            "version": 1,
            "status": "adocao-em-andamento",
            "generated_by": "cadence init",
            "date": date.today().isoformat(),
            "integration_signals": plan["integration_signals"],
            "calibration": plan["calibration"],
            "perfis_preexistentes": plan.get(
                "perfis_preexistentes"
            )
            or [],
            "perfis_renomeados": plan.get("perfis_renomear")
            or [],
            "legacy_trama": {
                "detected": bool(legacy.get("detected")),
                "term": "TRAMA",
                "scope": LEGACY_TRAMA_SCOPE,
                "adopted_files": legacy.get("adopted_files") or [],
                "evidence_not_moved": plan.get("legacy_evidence")
                or [],
                "treatment": (
                    "arquivo sob roots.registros ou roots.docs e "
                    "registro identificável do método legado em "
                    ".agents/ adotados para registros.historico "
                    "com origem, destino, hash e proveniência, "
                    "numeração continuada sem sobrepor ID antigo; "
                    "arquivo de entrada da raiz, contexto "
                    "canônico, orientação inicial pré-existente "
                    "sem prova de geração e arquivo de integração "
                    "em .agents/ que não é registro identificável "
                    "declarados sem movimentação; conteúdo legado "
                    "nunca vigente sem decisão registrada do "
                    "projeto"
                ),
            },
            "records": records,
        }
        manifest_path = resolve_contained(
            target,
            names["manifest_historico"],
            what="registros.manifest_historico",
        )
        write_json_atomic(
            manifest_path, manifest, sort_keys=True, prefix=".manifest."
        )
        # Copia, confere o hash e só então remove a origem: o
        # conteúdo nunca existe em zero lugares durante a adoção.
        for record in records:
            origin = resolve_contained(
                target, record["origin"], what="adocao.origem"
            )
            destination = resolve_contained(
                target, record["destination"], what="adocao.destino"
            )
            destination.parent.mkdir(parents=True, exist_ok=True)
            _copy_no_symlink(origin, destination)
            digest = hashlib.sha256(
                destination.read_bytes()
            ).hexdigest()
            if digest != record["sha256"]:
                raise RegistryCorrupted(
                    "adoção interrompida: hash divergente ao mover "
                    f"{record['origin']} para "
                    f"{record['destination']}; origem preservada e "
                    "manifest em adocao-em-andamento nomeia o estado"
                )
            origin.unlink()
        registry = plan["registry"] or {
            "version": REGISTRY_VERSION,
            "ids": {},
        }
        by_origin = {record["origin"]: record for record in records}
        for identifier, origin in sorted(
            _adopted_ids(records).items()
        ):
            id_type = (
                "SPEC"
                if "-SPEC-" in identifier
                else identifier.split("-", 1)[0]
            )
            destination = f"{names['historico']}/{origin}"
            note = (
                "pré-existente adotado como histórico pelo "
                f"instalador: {origin} -> {destination}; "
                "numeração continua acima do maior adotado, sem "
                "reiniciar nem sobrepor"
            )
            if by_origin.get(origin, {}).get("legacy_trama"):
                note += (
                    "; evidência de método legado TRAMA: termo "
                    "detectado fora dos arquivos gerados pelo "
                    "CADENCE, conteúdo histórico não vigente sem "
                    "decisão registrada do projeto"
                )
            entry = registry["ids"].get(identifier)
            if entry is None:
                registry["ids"][identifier] = {
                    "type": id_type,
                    "date": date.today().isoformat(),
                    "provenance": note,
                    "historical": True,
                }
            else:
                entry["historical"] = True
                if note not in entry.get("provenance", ""):
                    entry["provenance"] = (
                        entry.get("provenance", "") + " | " + note
                    ).strip(" |")
        write_json_atomic(
            ids, registry, sort_keys=True, prefix=".ids.json."
        )
        # Estrutura vazia após a movimentação ganha .gitkeep; o
        # histórico com conteúdo não precisa dele.
        for key in SCAFFOLD_DIRS:
            folder = resolve_contained(
                target, names[key], what=f"registros.{key}"
            )
            keep = folder / ".gitkeep"
            if any(folder.iterdir()):
                if key == "historico" and keep.is_file() and records:
                    keep.unlink()
            else:
                keep.write_text("", encoding="utf-8")
        manifest["status"] = "concluida"
        write_json_atomic(
            manifest_path, manifest, sort_keys=True, prefix=".manifest."
        )
    elif not ids.exists():
        write_json_atomic(
            ids,
            {"version": REGISTRY_VERSION, "ids": {}},
            sort_keys=True,
            prefix=".ids.json.",
        )
    orientacao = resolve_contained(
        target, names["orientacao"], what="registros.orientacao"
    )
    if not orientacao.exists():
        orientacao.parent.mkdir(parents=True, exist_ok=True)
        orientacao.write_text(
            _orientation_text(plan, names), encoding="utf-8"
        )
    elif plan["first_install"]:
        # Orientação pré-existente é preservada, mas não pode
        # silenciar a detecção desta instalação: a declaração do
        # legado é acrescentada ao fim, sem reescrever o texto do
        # projeto. Na reexecução nada é acrescentado de novo.
        legacy = plan["calibration"].get("legacy_trama") or {}
        if legacy.get("detected"):
            current = orientacao.read_text(encoding="utf-8")
            if "Método legado TRAMA detectado" not in current:
                adopted = ", ".join(
                    f"`{origin}`"
                    for origin in legacy.get("adopted_files") or []
                ) or "nenhum arquivo"
                evidence = ", ".join(
                    f"`{origin}`"
                    for origin in legacy.get("evidence_not_moved")
                    or []
                ) or "nenhuma"
                orientacao.write_text(
                    current.rstrip("\n")
                    + "\n\n## Legado TRAMA (declaração da "
                    "instalação)\n\n"
                    "**Método legado TRAMA detectado** na primeira "
                    "instalação, fora dos arquivos gerados pelo "
                    "CADENCE. Adotados para o histórico "
                    f"(`{names['historico']}`): {adopted}. "
                    "Evidência declarada sem movimentação: "
                    f"{evidence}. Conteúdo legado não é vigente "
                    "sem decisão registrada deste projeto. "
                    "Escopo da detecção: "
                    + LEGACY_TRAMA_SCOPE
                    + ".\n",
                    encoding="utf-8",
                )


def _impor_hook(target: Path, *, contexto: str = "init") -> dict:
    """Hook imperativo no init/migrate, quando o alvo é repo Git.

    Decisão do Product Owner (EPC-007): instalado o CADENCE, ele é
    a nova autoridade — ``init`` e ``migrate`` instalam o hook
    canônico e substituem conflito legado com registro, sem
    decisão do Operador. A única exceção declarada é alvo fora de
    repositório Git ou subdiretório dele (``HookSemGit``): o hook
    fica declarado como não instalado, com o motivo, sem escrever
    no pai. Conflito ou corrupção em repositório Git — registro
    de substituições corrompido, caminho não-regular,
    configuração ilegível — propaga ``RegistryCorrupted`` e o
    comando sai com exit diferente de zero (B3): sucesso com
    hook legado ativo é exatamente a falha de campo. O preflight
    (``hook_preflight`` no ``_preflight_init`` e no contexto da
    migração) pega o caso antes de qualquer escrita; o que só
    aparece na imposição nomeia o estado já aplicado e o reparo.
    """
    try:
        relatorio = _hook.hook_install_detalhado(target)
    except _hook.HookSemGit as exc:
        return {"instalado": False, "motivo": str(exc)}
    except RegistryCorrupted as exc:
        raise RegistryCorrupted(
            f"{contexto}: hook imperativo não instalado em "
            f"repositório Git ({exc}); corrija a causa e "
            "reexecute o comando ou cadence hook install — "
            "sucesso sem o hook do CADENCE como autoridade não "
            "é declarado"
        ) from exc
    return {
        "instalado": True,
        "hook": str(relatorio["hook_file"]),
        "substituicoes": relatorio["substituicoes"],
        "registro": relatorio["registro"],
        "recuperadas": relatorio.get("recuperadas", 0),
    }


def install(target: Path, *, scaffold: bool = False) -> dict[str, Any]:
    """Gera ``instancia/`` a partir do pacote e escreve ``cadence.lock``.

    Copia byte a byte ``metodo/``, ``templates/`` e
    ``ferramenta/`` para a instância (EPC-007: instalação
    autossuficiente, operável sem a pasta externa do pacote), via
    staging que substitui a instância anterior só com a cópia
    completa. Automação do repositório de origem nunca é
    instalada no alvo. Devolve o lock escrito.

    Com ``scaffold=True`` (o ``init``) é o instalador mínimo da
    FTR-006-EPC002: preflight fail-closed de todos os conflitos,
    estrutura completa no projeto-alvo (instância, lock e esqueleto
    de registros com registro de IDs vazio e válido) e idempotência
    não destrutiva sobre instalação existente. Sem ``scaffold`` (o
    ``sync``) regenera só as cópias geradas, como sempre fez.
    """
    source_root = repo_root()
    names = layout_names()
    files = package_files(source_root, names)
    plan = None
    if scaffold:
        plan = _preflight_init(source_root, target, names, files)
    instancia = resolve_contained(
        target, names["instancia"], what="roots.instancia"
    )
    perfis = perfis_lock(source_root, names)
    # Exceção do núcleo registrada pelo Operador do cliente
    # sobrevive à regeneração do lock enquanto o núcleo original
    # for o mesmo; pacote novo com núcleo diferente a aposenta —
    # o gate volta a reprovar até nova decisão registrada, nunca
    # exceção herdada em silêncio para núcleo que ela não cobriu.
    existing_lock_path = target.resolve() / names["lock"]
    if existing_lock_path.is_file() and not (
        existing_lock_path.is_symlink()
    ):
        try:
            existing = load_lock(existing_lock_path)
        except RegistryCorrupted:
            existing = {}
        for nome, entry in (existing.get("perfis") or {}).items():
            excecao = (
                entry.get("excecao_operador")
                if isinstance(entry, dict)
                else None
            )
            if (
                excecao
                and nome in perfis
                and entry.get("nucleo_sha256")
                == perfis[nome]["nucleo_sha256"]
            ):
                perfis[nome]["excecao_operador"] = excecao
    instancia_presente = target.resolve() / names["instancia"]
    if not scaffold and (
        instancia_presente.exists() or instancia_presente.is_symlink()
    ):
        # sync regenera cópias da mesma versão; trocar de versão
        # sem plano nem reversibilidade é o bypass que a migração
        # existe para fechar. Com instancia/ presente, lock
        # ausente, symlink, ilegível ou sem versão também fecha:
        # apagar o lock de uma instalação anterior não pode virar
        # atualização silenciosa para a versão em execução.
        # Sync em alvo sem instancia/ continua gerando as cópias
        # (não cria esqueleto de registros; quem instala é o init).
        if (
            existing_lock_path.is_symlink()
            or not existing_lock_path.is_file()
        ):
            raise RegistryCorrupted(
                "sync recusado: instancia/ presente sem "
                "cadence.lock regular: versão instalada "
                "desconhecida, e regenerar seria atualização "
                "silenciosa sem plano nem reversibilidade; "
                "restaure o lock da instalação e use cadence "
                "migrate, ou decida a reinstalação pelo init; "
                "nada foi alterado"
            )
        try:
            versao_existente = load_lock(existing_lock_path).get(
                "pacote_version"
            )
        except RegistryCorrupted as exc:
            raise RegistryCorrupted(
                f"sync recusado: cadence.lock ilegível com "
                f"instancia/ presente ({exc}): versão instalada "
                "desconhecida, e regenerar seria atualização "
                "silenciosa sem plano nem reversibilidade; "
                "restaure o lock da instalação e use cadence "
                "migrate; nada foi alterado"
            ) from exc
        if versao_existente != PACKAGE_VERSION:
            raise RegistryCorrupted(
                f"sync recusado: cadence.lock do alvo é da versão "
                f"{versao_existente!r} e o pacote em execução é "
                f"{PACKAGE_VERSION}; atualização entre versões é "
                "cadence migrate (plano declarado, preservação e "
                "reversibilidade), não sync silencioso; "
                "nada foi alterado"
            )
        # Sync rodando de dentro (fonte é a própria instância do
        # alvo) não ratifica ferramenta adulterada: sem fonte
        # externa, regenerar a partir da cópia divergente e
        # reescrever o lock com o hash dela transformaria
        # adulteração em estado oficial. Preflight contra o lock
        # antes de qualquer escrita; divergência nomeia a cópia
        # externa aprovada como reparo. Sync a partir da cópia
        # externa continua sendo o reparo da instância divergente.
        fonte_de_dentro = any(
            _source_dir(source_root, names, dirname)
            == (target.resolve() / names["instancia"] / dirname).resolve()
            for dirname in INSTALLED_TREES
        )
        if fonte_de_dentro:
            divergencias = check_sync(target)
            if divergencias:
                raise RegistryCorrupted(
                    "sync recusado: rodando da ferramenta "
                    "instalada, a instância diverge do "
                    "cadence.lock ("
                    + "; ".join(divergencias)
                    + "); sync de dentro não ratifica cópia "
                    "adulterada reescrevendo o lock — regenere a "
                    "partir da cópia externa aprovada do pacote; "
                    "nada foi alterado"
                )
    _copy_instancia(source_root, names, instancia)
    lock = build_lock(files, perfis)
    write_json_atomic(
        resolve_contained(target, names["lock"], what="lock"),
        lock,
        sort_keys=True,
        prefix=".cadence.lock.",
    )
    hook_relatorio = None
    if scaffold:
        _scaffold_registros(source_root, target, names, plan)
        hook_relatorio = _impor_hook(target, contexto="init")
        # Resumo da adoção para a CLI; não entra no lock escrito.
        lock = {
            **lock,
            "_adocao": {
                "records": len(plan["records"]),
                "integration_signals": plan["integration_signals"],
                "calibration": plan["calibration"],
                "legacy_trama": plan["calibration"].get(
                    "legacy_trama"
                )
                or {},
                "perfis_preexistentes": plan.get(
                    "perfis_preexistentes"
                )
                or [],
                "perfis_renomeados": plan.get("perfis_renomear")
                or [],
                "reinstalacao": bool(plan.get("reinstalacao")),
                "hook": hook_relatorio,
            },
        }
    return lock


def _mirror_divergence(
    relative: str,
    left_files: dict[str, str],
    right_files: dict[str, str],
    left_label: str,
    right_label: str,
) -> str | None:
    """Divergência de um arquivo do espelho, ou ``None`` se idêntico."""
    if relative not in left_files:
        return (
            f"espelho divergente: {right_label}/{relative} sem "
            f"correspondente em {left_label}/{relative} "
            f"(arquivo ausente em {left_label}/)"
        )
    if relative not in right_files:
        return (
            f"espelho divergente: {left_label}/{relative} sem "
            f"correspondente em {right_label}/{relative} "
            f"(arquivo ausente em {right_label}/)"
        )
    if left_files[relative] != right_files[relative]:
        return (
            f"espelho divergente: {left_label}/{relative} != "
            f"{right_label}/{relative} "
            f"(hash {left_files[relative]} != "
            f"{right_files[relative]})"
        )
    return None


def mirror_divergences(
    left: Path, right: Path, left_label: str, right_label: str
) -> list[str]:
    """Divergências do espelho ``left`` × ``right``, arquivo a arquivo.

    O espelho instância × pacote é por desenho (a instância é a cópia
    instalada do método); o problema é o drift silencioso entre as
    cópias. Esta comparação direta prova a identidade dos dois lados:
    mesmo conjunto de arquivos (presente num lado e ausente no outro
    é divergência) e mesmo hash por arquivo. O hash é o mesmo do lock
    (``hash_file``, SHA-256 sobre o conteúdo com quebras de linha
    normalizadas para LF): com o ``.gitattributes`` fixando ``eol=lf``,
    isso é identidade byte a byte no repositório, e uma diferença só
    de CRLF — editor ou checkout Windows — não é drift de conteúdo
    (decisão auditada no fix do run nº 2 do PR #6; ver ``hash_file``).

    Cada divergência nomeia o arquivo e os dois caminhos do par
    (``left_label``/``right_label`` são os rótulos relativos à raiz,
    ex.: ``instancia/metodo`` × ``pacote/metodo``), para o operador
    saber onde corrigir sem caçar o par. Symlinks são rejeitados por
    ``tree_files``, como no resto da ferramenta.
    """
    left_files = tree_files(left)
    right_files = tree_files(right)
    divergences = []
    for relative in sorted(set(left_files) | set(right_files)):
        divergence = _mirror_divergence(
            relative, left_files, right_files, left_label, right_label
        )
        if divergence is not None:
            divergences.append(divergence)
    return divergences


def _lock_file_divergences(
    lock_files: dict[str, str], installed: dict[str, str]
) -> list[str]:
    """Divergências instância × lock, arquivo a arquivo (conjunto e hash)."""
    divergences = []
    for relative in sorted(set(lock_files) | set(installed)):
        if relative not in installed:
            divergences.append(
                f"arquivo ausente na instancia/: {relative}"
            )
        elif relative not in lock_files:
            divergences.append(
                f"arquivo extra na instancia/: {relative}"
            )
        elif installed[relative] != lock_files[relative]:
            divergences.append(
                f"hash divergente em {relative}: instancia "
                f"{installed[relative]}, lock {lock_files[relative]}"
            )
    return divergences


def _mirror_checks(
    source_root: Path,
    names: dict[str, str],
    instancia: Path,
) -> list[str]:
    """Divergências do espelho instância × fonte (três árvores).

    Na fonte do pacote o espelho é instância × ``pacote/``; rodando
    da ferramenta instalada, a fonte é a própria instância e o
    espelho é identidade — quem confere de verdade nesse caso é o
    lock (conjunto e hash de cada arquivo, ferramenta incluída),
    e a conferência independente é o ``sync --check`` a partir da
    cópia externa aprovada. Limite declarado, não silêncio.
    """
    divergences = []
    for dirname in INSTALLED_TREES:
        installed_dir = instancia / dirname
        if not installed_dir.is_dir():
            divergences.append(
                f"espelho divergente: {names[dirname]}/ sem "
                f"correspondente em {names['instancia']}/{dirname}/ "
                f"(diretório ausente em {names['instancia']}/)"
            )
            continue
        source_dir = _source_dir(source_root, names, dirname)
        divergences.extend(
            mirror_divergences(
                installed_dir,
                source_dir,
                f"{names['instancia']}/{dirname}",
                source_dir.relative_to(
                    source_root.resolve()
                ).as_posix(),
            )
        )
    return divergences


def check_sync(target: Path) -> list[str]:
    """Verifica instância e pacote contra o lock; devolve divergências.

    Checa três coisas: (a) cada arquivo da instância confere com o
    registrado no lock — conjunto igual (falta e extra contam) e hash
    igual; (b) o ``pacote_hash`` do lock é igual ao hash atual da árvore
    do pacote — pacote alterado sem regenerar o lock falha aqui;
    (c) o espelho instância × pacote confere diretamente, arquivo a
    arquivo (``mirror_divergences``) — a divergência nomeia os dois
    caminhos do par, em vez de só o lado da instância contra o lock.
    As checagens do lock ficam: elas pegam o lock adulterado ou
    defasado mesmo quando os dois lados do espelho concordam entre si.
    """
    source_root = repo_root()
    names = layout_names()
    lock = load_lock(
        resolve_contained(target, names["lock"], what="lock")
    )
    divergences = []
    # Trava do núcleo: a seção perfis do lock confere com os
    # templates atuais do pacote (template, hash do núcleo e
    # marcadores); lock sem a seção, perfil ausente nela ou hash
    # divergente é divergência nomeada — lock adulterado não
    # afrouxa a trava em silêncio. A exceção do Operador registrada
    # no lock não é divergência: ela é conferida pelo gate contra
    # a decisão registrada.
    expected_perfis = perfis_lock(source_root, names)
    lock_perfis = lock.get("perfis")
    if not isinstance(lock_perfis, dict):
        divergences.append(
            "cadence.lock sem a seção 'perfis' (trava do núcleo "
            "dos perfis impostos): regenere com cadence sync e "
            "crie o que falta com cadence init"
        )
    else:
        for nome in sorted(expected_perfis):
            entry = lock_perfis.get(nome)
            if not isinstance(entry, dict):
                divergences.append(
                    f"cadence.lock sem perfis.{nome} (trava do "
                    "núcleo do perfil imposto)"
                )
                continue
            for field in ("template", "nucleo_sha256", "marcadores"):
                if entry.get(field) != expected_perfis[nome][field]:
                    divergences.append(
                        f"perfis.{nome}.{field} do lock diverge do "
                        "template atual do pacote: o núcleo do "
                        "perfil mudou sem regenerar o lock"
                    )
        for nome in sorted(set(lock_perfis) - set(expected_perfis)):
            divergences.append(
                f"cadence.lock com perfis.{nome} desconhecido "
                "nesta versão do pacote"
            )
    if lock.get("pacote_version") != PACKAGE_VERSION:
        divergences.append(
            f"pacote_version do lock ({lock.get('pacote_version')!r}) "
            f"difere da versão do pacote em execução "
            f"({PACKAGE_VERSION}): instalação de outra versão; "
            "atualize com cadence migrate"
        )
    current = package_files(source_root, names)
    current_hash = package_hash(current)
    if current_hash != lock["pacote_hash"]:
        divergences.append(
            f"pacote_hash do lock ({lock['pacote_hash']}) difere do hash "
            f"atual da árvore do pacote ({current_hash}): o pacote mudou "
            "sem regenerar o lock"
        )
    instancia = resolve_contained(
        target, names["instancia"], what="roots.instancia"
    )
    if not instancia.is_dir():
        divergences.append(f"instancia/ ausente em {instancia}")
        return divergences
    divergences.extend(
        _lock_file_divergences(lock["files"], tree_files(instancia))
    )
    divergences.extend(_mirror_checks(source_root, names, instancia))
    return divergences


# --- Migração entre versões do pacote (FTR-001-EPC005) ---
#
# Fluxo do instalador vigente (EPC-005-SPEC-001, § 4.1), desenho na
# decisão registrada: comando próprio ``migrate``, plano declarado antes
# de qualquer escrita, saltos suportados provados por fixture
# (``MIGRATION_SUPPORTED_FROM`` -> ``PACKAGE_VERSION``), preservação
# byte a byte de tudo que é do projeto (só ``instancia/``,
# ``cadence.lock`` e a renomeação declarada de perfil com nome
# legado traduzido mudam; perfil ou pasta de registros que faltar
# é criado e declarado no plano), fail-closed em qualquer
# divergência
# e reversibilidade por staging com backup da instância e do lock
# anteriores dentro do próprio alvo, removido ao fim.
_VERSION_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_LOCK_KEYS = {"pacote_version", "pacote_hash", "files", "perfis"}


def _parse_version(value: Any) -> tuple[int, int, int] | None:
    """Versão semântica ``X.Y.Z`` como tupla, ou ``None`` se inválida."""
    if not isinstance(value, str):
        return None
    match = _VERSION_RE.match(value)
    if match is None:
        return None
    return tuple(int(part) for part in match.groups())


def _load_lock_migracao(
    lock_path: Path,
) -> tuple[dict[str, Any], bytes]:
    """Lock lido para migração, com ambiguidade rejeitada.

    Devolve ``(lock, bytes)``: os bytes exatos lidos são o
    baseline do plano — backup e comparação pré-troca partem
    deles, nunca de uma releitura posterior, que tomaria uma
    edição concorrente durante a cópia do staging como estado
    anterior e a perderia em silêncio.

    Além da forma exigida por ``load_lock``, a migração exige
    ``pacote_version`` presente, nenhuma chave desconhecida e
    nenhuma chave JSON duplicada em nível algum: lock que afirma
    duas versões, ou carrega seção que esta versão não conhece, é
    ambiguidade fail-closed, nunca interpretação por última chave.
    """
    try:
        raw = lock_path.read_bytes()
    except OSError as exc:
        raise RegistryCorrupted(
            f"cadence.lock ilegível ({lock_path}): {exc}; "
            "nada foi alterado"
        ) from exc

    def sem_duplicadas(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise RegistryCorrupted(
                    f"cadence.lock com chave duplicada {key!r}: "
                    "ambiguidade de origem; nada foi alterado"
                )
            obj[key] = value
        return obj

    try:
        lock = json.loads(
            raw.decode("utf-8"), object_pairs_hook=sem_duplicadas
        )
    except RegistryCorrupted:
        raise
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RegistryCorrupted(
            f"cadence.lock inválido ({lock_path}): {exc}; "
            "nada foi alterado"
        ) from exc
    lock = _validate_lock(lock)
    unknown = sorted(set(lock) - _LOCK_KEYS)
    if unknown:
        raise RegistryCorrupted(
            "cadence.lock com seção desconhecida nesta versão do "
            f"pacote: {', '.join(unknown)}; nada foi alterado"
        )
    if _parse_version(lock.get("pacote_version")) is None:
        raise RegistryCorrupted(
            "cadence.lock sem 'pacote_version' semântica X.Y.Z "
            f"(encontrado: {lock.get('pacote_version')!r}): versão "
            "instalada desconhecida; nada foi alterado"
        )
    if not _SHA256_RE.match(lock["pacote_hash"]):
        raise RegistryCorrupted(
            "cadence.lock com 'pacote_hash' que não é SHA-256; "
            "nada foi alterado"
        )
    for relative, digest in lock["files"].items():
        parts = relative.split("/")
        if (
            not relative
            or relative.startswith("/")
            or "\\" in relative
            or any(part in ("", ".", "..") for part in parts)
            or not _SHA256_RE.match(digest)
        ):
            raise RegistryCorrupted(
                f"cadence.lock com entrada inválida em 'files': "
                f"{relative!r}; nada foi alterado"
            )
    if lock["pacote_hash"] != package_hash(lock["files"]):
        raise RegistryCorrupted(
            "cadence.lock divergente: 'pacote_hash' não confere com "
            "o mapa 'files' do próprio lock (lock adulterado ou de "
            "outra instalação); nada foi alterado"
        )
    # Campo inventado em perfis/exceção é ambiguidade, não dado a
    # preservar para o lock novo: a migração só carrega a forma
    # conhecida da trava do núcleo e do aceite do Operador.
    for nome, entry in (lock.get("perfis") or {}).items():
        desconhecidos = sorted(
            set(entry)
            - {"template", "nucleo_sha256", "marcadores",
               "excecao_operador"}
        )
        if desconhecidos:
            raise RegistryCorrupted(
                f"cadence.lock com campo desconhecido em "
                f"perfis.{nome}: {', '.join(desconhecidos)}; "
                "nada foi alterado"
            )
        if not _SHA256_RE.match(entry["nucleo_sha256"]) or not all(
            item for item in entry["marcadores"]
        ):
            raise RegistryCorrupted(
                f"cadence.lock com perfis.{nome} inválido "
                "(nucleo_sha256 não é SHA-256 ou marcador vazio); "
                "nada foi alterado"
            )
        excecao = entry.get("excecao_operador")
        if excecao is not None and (
            set(excecao) != {"decisao", "nucleo_aceito_sha256"}
            or not _SHA256_RE.match(excecao["nucleo_aceito_sha256"])
        ):
            raise RegistryCorrupted(
                f"cadence.lock com perfis.{nome}.excecao_operador "
                "inválida (forma conhecida: decisao e "
                "nucleo_aceito_sha256 SHA-256, sem campo a mais); "
                "nada foi alterado"
            )
    return lock, raw


def _refuse_symlink_migracao(
    root: Path, relative: str, what: str
) -> Path:
    """Recusa symlink em qualquer componente do caminho não resolvido.

    ``resolve_contained`` resolve o link antes de devolver o
    caminho, então ``is_symlink()`` sobre o resolvido nunca vê um
    link interno (apontando para dentro do alvo): cadence.lock,
    instancia/, registros/ ou registros/ids.json como symlink
    interno passariam e a troca escreveria no destino do link.
    A checagem é sobre ``root / relative`` sem resolver.
    """
    unresolved = root / relative
    if has_symlink_component(unresolved, root):
        raise RegistryCorrupted(
            f"migração recusada: {what} ({relative}) é symlink "
            "ou está sob symlink: caminho da instalação não pode "
            "ser link, mesmo interno; nada foi alterado"
        )
    return unresolved


def _instancia_descartaveis(instancia: Path) -> list[str]:
    """Vazios e cache da instancia/ que a troca descartaria.

    Diretório vazio e cache de execução (``__pycache__``, ``.pyc``,
    ``.pyo``) não entram no lock nem na comparação de divergência,
    mas existem no disco e somem na troca da instância: o plano os
    declara em vez de apagá-los em silêncio. Diretório-pai cujo
    conteúdo inteiro é só descartável (vazio plantado dentro dele,
    só cache, só subdiretório descartável) também some na troca e
    também é declarado, junto do conteúdo: declarar só o filho
    esconderia o pai. Symlink ou arquivo comum dentro do pai o
    tira da lista — não é descartável conhecido.
    """
    descartaveis: list[str] = []

    def visitar(diretorio: Path) -> bool:
        # True se o diretório inteiro é só-descartável (vazio ou
        # só cache/subdiretório só-descartável): some na troca.
        so_descartavel = True
        for entry in sorted(
            diretorio.iterdir(), key=lambda item: item.name
        ):
            relative = entry.relative_to(instancia).as_posix()
            if entry.name == "__pycache__" and entry.is_dir() and (
                not entry.is_symlink()
            ):
                descartaveis.append(relative)
            elif entry.is_dir() and not entry.is_symlink():
                if not visitar(entry):
                    so_descartavel = False
            elif (
                entry.is_file()
                and not entry.is_symlink()
                and entry.suffix in (".pyc", ".pyo")
            ):
                descartaveis.append(relative)
            else:
                so_descartavel = False
        if diretorio != instancia and so_descartavel:
            descartaveis.append(
                diretorio.relative_to(instancia).as_posix()
            )
        return so_descartavel

    visitar(instancia)
    return sorted(set(descartaveis))


def _migration_context(target: Path) -> tuple[dict, dict]:
    """Valida a instalação e monta o plano, sem escrever nada.

    Devolve ``(plano, contexto)``: o plano é o que a CLI declara
    antes de escrever; o contexto carrega o que a aplicação precisa
    (caminhos contidos, lock novo, criações declaradas). Qualquer
    divergência levanta ``RegistryCorrupted`` nomeando o achado,
    com o alvo byte a byte como estava.
    """
    source_root = repo_root()
    names = layout_names()
    root = target.resolve()
    if target.is_symlink() or not root.is_dir():
        raise RegistryCorrupted(
            f"migração recusada: alvo {target} não é um diretório "
            "de instalação existente; nada foi alterado"
        )
    _refuse_symlink_migracao(root, names["lock"], "cadence.lock")
    lock_path = resolve_contained(root, names["lock"], what="lock")
    if not lock_path.is_file():
        raise RegistryCorrupted(
            f"migração recusada: cadence.lock ausente ou não "
            f"regular em {lock_path}; instalação não detectada, "
            "nada foi alterado"
        )
    lock, lock_bytes = _load_lock_migracao(lock_path)
    instalada = lock["pacote_version"]
    atual = _parse_version(PACKAGE_VERSION)
    if _parse_version(instalada) > atual:
        raise RegistryCorrupted(
            f"migração recusada: versão instalada {instalada} é "
            f"maior que a do pacote em execução {PACKAGE_VERSION}; "
            "downgrade não é suportado; nada foi alterado"
        )
    if instalada != PACKAGE_VERSION and (
        instalada not in MIGRATION_SUPPORTED_FROM
    ):
        raise RegistryCorrupted(
            f"migração recusada: versão instalada {instalada} "
            "desconhecida ou salto não suportado (suportado: "
            + ", ".join(
                f"{origem} -> {PACKAGE_VERSION}"
                for origem in MIGRATION_SUPPORTED_FROM
            )
            + "); nada foi alterado"
        )
    _refuse_symlink_migracao(
        root, names["instancia"], "instancia/"
    )
    instancia = resolve_contained(
        root, names["instancia"], what="roots.instancia"
    )
    if not instancia.is_dir():
        raise RegistryCorrupted(
            f"migração recusada: instancia/ ausente ou não é "
            f"diretório em {instancia}; nada foi alterado"
        )
    divergences = _lock_file_divergences(
        lock["files"], tree_files(instancia)
    )
    if divergences:
        raise RegistryCorrupted(
            "migração recusada: cópia gerada diverge do lock "
            "(editada à mão, ausente ou extra): "
            + "; ".join(divergences)
            + "; nada foi alterado"
        )
    # Seção perfis do lock, quando presente, tem de conferir com os
    # templates instalados na instância: lock coerente com o que
    # foi gerado, não só com a própria forma. Ausente só é forma
    # conhecida na versão anterior aos perfis impostos (1.0.0 da
    # release); na versão vigente é divergência nomeada.
    lock_perfis = lock.get("perfis")
    if lock_perfis is not None:
        if set(lock_perfis) != set(PERFIL_POR_NOME):
            raise RegistryCorrupted(
                "migração recusada: cadence.lock com seção "
                "'perfis' incompleta ou com perfil desconhecido ("
                + ", ".join(sorted(lock_perfis))
                + "); nada foi alterado"
            )
        for perfil in PERFIS_IMPOSTOS:
            entry = lock_perfis[perfil["nome"]]
            if entry["template"] != perfil["template"]:
                raise RegistryCorrupted(
                    f"migração recusada: perfis.{perfil['nome']}"
                    f".template do lock é {entry['template']!r}, "
                    f"esperado {perfil['template']!r}; "
                    "nada foi alterado"
                )
            original = (
                instancia / "templates" / perfil["template"]
            )
            if has_symlink_component(original, root) or (
                not original.is_file()
            ):
                raise RegistryCorrupted(
                    f"migração recusada: template original do "
                    f"perfil {perfil['nome']} ausente na "
                    f"instância: {original}; nada foi alterado"
                )
            try:
                trechos, erros = _schema.parse_perfil(
                    original.read_text(encoding="utf-8")
                )
            except (OSError, UnicodeDecodeError) as exc:
                raise RegistryCorrupted(
                    f"migração recusada: template original do "
                    f"perfil {perfil['nome']} ilegível: {exc}; "
                    "nada foi alterado"
                ) from exc
            if (
                erros
                or _schema.perfil_marcadores(trechos)
                != entry["marcadores"]
                or _schema.perfil_nucleo_hash(trechos)
                != entry["nucleo_sha256"]
            ):
                raise RegistryCorrupted(
                    f"migração recusada: perfis.{perfil['nome']} "
                    "do lock diverge do template instalado na "
                    "instância (lock adulterado ou de outra "
                    "instalação); nada foi alterado"
                )
    # Registro de IDs é história do projeto: tem de existir e ser
    # válido antes; a migração nunca o reescreve, e a numeração
    # continua dele sem sobreposição.
    _refuse_symlink_migracao(root, names["ids"], "registros.ids")
    ids = resolve_contained(root, names["ids"], what="registros.ids")
    if not ids.is_file():
        raise RegistryCorrupted(
            f"migração recusada: registros.ids ausente ou não "
            f"regular em {ids}; nada foi alterado"
        )
    load_registry(ids)
    criar_diretorios = []
    for key in SCAFFOLD_DIRS:
        _refuse_symlink_migracao(
            root, names[key], f"registros.{key}"
        )
        path = root / names[key]
        if path.exists() and not path.is_dir():
            raise RegistryCorrupted(
                f"migração recusada: registros.{key} ({path}) "
                "existe e não é um diretório; nada foi alterado"
            )
        resolve_contained(root, names[key], what=f"registros.{key}")
        if not path.exists():
            criar_diretorios.append(names[key])
    # Nome canônico sem localização (decisão registrada): cópia
    # preenchida no nome legado traduzido é renomeada no salto,
    # preservando preenchimento byte a byte e o hash do núcleo
    # da trava; canônico e legado juntos é ambiguidade
    # fail-closed no plano, sem tocar em nada.
    renomear_perfis = _plan_perfil_renames(
        root, names, rotulo="migração"
    )
    renomear_por_perfil = {
        item["perfil"]: item for item in renomear_perfis
    }
    criar_perfis = []
    for perfil in PERFIS_IMPOSTOS:
        key = perfil["layout_key"]
        _refuse_symlink_migracao(
            root, names[key], f"registros.{key}"
        )
        destino = root / names[key]
        if destino.exists() and not destino.is_file():
            raise RegistryCorrupted(
                f"migração recusada: perfil imposto "
                f"{perfil['nome']} em registros.{key} ({destino}) "
                "existe e não é um arquivo regular; "
                "nada foi alterado"
            )
        resolve_contained(root, names[key], what=f"registros.{key}")
        if not destino.exists() and (
            perfil["nome"] not in renomear_por_perfil
        ):
            criar_perfis.append(perfil["nome"])
    for key in ("orientacao", "manifest_historico"):
        _refuse_symlink_migracao(
            root, names[key], f"registros.{key}"
        )
        path = root / names[key]
        if path.exists() and not path.is_file():
            raise RegistryCorrupted(
                f"migração recusada: registros.{key} ({path}) "
                "existe e não é um arquivo regular; "
                "nada foi alterado"
            )
        resolve_contained(root, names[key], what=f"registros.{key}")
    # Fonte do pacote íntegra antes de qualquer escrita.
    files = package_files(source_root, names)
    perfis = perfis_lock(source_root, names)
    excecoes_preservadas = []
    excecoes_aposentadas = []
    for nome, entry in (lock_perfis or {}).items():
        excecao = entry.get("excecao_operador")
        if not excecao:
            continue
        if entry["nucleo_sha256"] == perfis[nome]["nucleo_sha256"]:
            perfis[nome]["excecao_operador"] = excecao
            excecoes_preservadas.append(nome)
        else:
            excecoes_aposentadas.append(nome)
    # Perfil presente divergente da trava — o caso real da
    # release 1.0.0: contexto preenchido sem marcadores
    # nucleo-fixo/area-local, anterior aos perfis impostos — é
    # preservado byte a byte e declarado no plano; quem reprova
    # é o gate, e a saída é o procedimento da seção 3.1 da
    # adoção, nunca reescrita pela migração. Exceção do Operador
    # cobrindo exatamente o núcleo preenchido não é divergência.
    perfis_divergentes = []
    for perfil in PERFIS_IMPOSTOS:
        nome = perfil["nome"]
        if nome in criar_perfis:
            continue
        destino = root / names[perfil["layout_key"]]
        if nome in renomear_por_perfil:
            destino = root / renomear_por_perfil[nome]["de"]
        try:
            trechos, erros = _schema.parse_perfil(
                destino.read_text(encoding="utf-8")
            )
        except (OSError, UnicodeDecodeError):
            perfis_divergentes.append(nome)
            continue
        if erros or _schema.perfil_marcadores(
            trechos
        ) != perfis[nome]["marcadores"]:
            perfis_divergentes.append(nome)
            continue
        preenchido_hash = _schema.perfil_nucleo_hash(trechos)
        excecao = (lock_perfis or {}).get(nome, {}).get(
            "excecao_operador"
        )
        if preenchido_hash != perfis[nome]["nucleo_sha256"] and not (
            excecao
            and excecao["nucleo_aceito_sha256"] == preenchido_hash
        ):
            perfis_divergentes.append(nome)
    descartar_instancia = _instancia_descartaveis(instancia)
    novo_lock = build_lock(files, perfis)
    noop = instalada == PACKAGE_VERSION
    if noop and (
        lock["pacote_hash"] != novo_lock["pacote_hash"]
        or lock_perfis is None
        or any(
            lock_perfis[nome].get(field) != perfis[nome].get(field)
            for nome in perfis
            for field in ("template", "nucleo_sha256", "marcadores")
        )
        or criar_perfis
        or criar_diretorios
        or renomear_perfis
    ):
        raise RegistryCorrupted(
            f"migração recusada: lock declara a versão vigente "
            f"{PACKAGE_VERSION}, mas o conteúdo instalado diverge "
            "do pacote em execução (hash, seção 'perfis', perfil "
            "ou pasta ausente): mesma versão divergente é "
            "ambiguidade, não atualização silenciosa — repare com "
            "cadence sync e cadence init; nada foi alterado"
        )
    regenerar = sorted(
        relative
        for relative in set(lock["files"]) & set(files)
        if lock["files"][relative] != files[relative]
    )
    adicionar = sorted(set(files) - set(lock["files"]))
    remover = sorted(set(lock["files"]) - set(files))
    linhas = [
        f"migração: plano {instalada} -> {PACKAGE_VERSION} "
        f"em {root}",
    ]
    if noop:
        linhas.append(
            "migração: mesma versão e conteúdo conferido — "
            "no-op de versão declarado: instancia/ e "
            "cadence.lock não serão reescritos; o hook "
            "imperativo abaixo ainda é conferido e imposto ao "
            "aplicar (não no --dry-run)"
        )
        for relative in descartar_instancia:
            linhas.append(
                f"migração:   mantido no no-op, fora do lock: "
                f"instancia/{relative} (diretório vazio ou cache "
                "de execução)"
            )
    else:
        linhas.append(
            "migração: regenerar instancia/ ("
            f"{len(regenerar)} alterado(s), {len(adicionar)} "
            f"novo(s), {len(remover)} removido(s) da cópia gerada)"
        )
        for relative in regenerar + adicionar + remover:
            linhas.append(f"migração:   gerado {relative}")
        linhas.append(
            f"migração: atualizar cadence.lock "
            f"({instalada} -> {PACKAGE_VERSION}, pacote_hash e "
            "seção 'perfis' da trava do núcleo)"
        )
        if lock_perfis is None:
            linhas.append(
                "migração: lock anterior sem seção 'perfis' "
                "(forma da 1.0.0 da release): a trava do núcleo "
                "dos três perfis impostos entra no lock novo"
            )
        for nome in sorted(excecoes_preservadas):
            linhas.append(
                f"migração: exceção do Operador do perfil {nome} "
                "preservada (núcleo original inalterado)"
            )
        for nome in sorted(excecoes_aposentadas):
            linhas.append(
                f"migração: exceção do Operador do perfil {nome} "
                "aposentada (núcleo mudou na versão nova; o gate "
                "reprova até nova decisão registrada do Operador)"
            )
        for nome in criar_perfis:
            linhas.append(
                f"migração: criar perfil imposto ausente {nome} "
                "do template (preenchimento obrigatório; o gate "
                "reprova até preencher)"
            )
        for item in renomear_perfis:
            linhas.append(
                f"migração: renomear perfil imposto "
                f"{item['perfil']} do nome legado traduzido "
                f"{item['de']} para o nome canônico "
                f"{item['para']}, preservando o preenchimento "
                "byte a byte e o hash do núcleo registrado no "
                "lock"
            )
        for relative in criar_diretorios:
            linhas.append(
                f"migração: criar pasta de registros ausente "
                f"{relative}"
            )
        for relative in descartar_instancia:
            linhas.append(
                f"migração: descartar da instancia/ atual, não "
                f"registrado no lock: instancia/{relative} "
                "(diretório vazio ou cache de execução)"
            )
        linhas.append(
            "migração: preservar byte a byte registros, "
            "registros/ids.json, histórico, os três perfis "
            "preenchidos e todo arquivo do projeto fora de "
            "instancia/, cadence.lock e da renomeação declarada "
            "de perfil com nome legado traduzido; numeração "
            "continua do registro existente"
        )
    for nome in perfis_divergentes:
        linhas.append(
            f"migração: perfil imposto {nome} presente "
            "divergente da trava do núcleo (sem marcadores, "
            "como o contexto da release 1.0.0, ou núcleo "
            "alterado): preservado byte a byte, o gate reprova "
            "até o procedimento da seção 3.1 da adoção — "
            "destino do conteúdo antigo fora do caminho "
            "canônico por decisão registrada do Operador, "
            "cadence init cria a cópia do template e o "
            "preenchimento é só nas áreas locais"
        )
    # Hook imperativo conferido no plano, sem escrever (B3/B4):
    # registro de substituições corrompido ou caminho do hook
    # não-regular em repositório Git recusa a migração — e o
    # --dry-run declara a recusa — antes de qualquer escrita.
    _hook.hook_preflight(root)
    linhas.append(
        "migração: hook imperativo — ao aplicar, o hook canônico "
        "é instalado e conflito legado (core.hooksPath apontando "
        "para outro lugar, hook divergente ou symlink) é "
        "substituído com registro no histórico, sem decisão do "
        "Operador (decisão registrada); alvo fora de repositório Git "
        "declara o hook não instalado, e conflito/corrupção em "
        "repositório Git falha fechado com exit diferente de zero"
    )
    plano = {
        "de": instalada,
        "para": PACKAGE_VERSION,
        "noop": noop,
        "regenerar": regenerar,
        "adicionar": adicionar,
        "remover": remover,
        "criar_perfis": criar_perfis,
        "renomear_perfis": renomear_perfis,
        "criar_diretorios": criar_diretorios,
        "excecoes_preservadas": sorted(excecoes_preservadas),
        "excecoes_aposentadas": sorted(excecoes_aposentadas),
        "perfis_divergentes": perfis_divergentes,
        "descartar_instancia": descartar_instancia,
        "linhas": linhas,
    }
    contexto = {
        "root": root,
        "names": names,
        "source_root": source_root,
        "instancia": instancia,
        "lock_path": lock_path,
        "novo_lock": novo_lock,
        "lock_files": lock["files"],
        # Baseline do plano: bytes exatos validados acima. O
        # backup sai deles e a comparação pré-troca é contra
        # eles; reler o lock depois da cópia do staging tomaria
        # edição concorrente como baseline e a perderia.
        "lock_bytes": lock_bytes,
        "renomear_perfis": renomear_perfis,
    }
    return plano, contexto


def migration_plan(target: Path) -> dict[str, Any]:
    """Plano de migração validado, sem escrever nada no alvo."""
    plano, _ = _migration_context(target)
    return plano


def _restore_bytes_atomic(path: Path, data: bytes) -> None:
    """Restaura bytes por temp + replace, sem depender do JSON."""
    fd, temp_name = tempfile.mkstemp(
        dir=str(path.parent), prefix=".cadence-restore.", suffix=".tmp"
    )
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, path)
    except BaseException:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise


def _detalhes_substituicoes(substituicoes: list[dict]) -> str:
    """Detalhe legível dos conflitos substituídos, para a CLI."""
    detalhes = []
    for item in substituicoes:
        if item.get("tipo") == "core.hooksPath":
            detalhes.append(
                "core.hooksPath apontava para "
                f"{item.get('apontava_para')!r}"
            )
        else:
            detalhes.append(str(item.get("tipo")))
    return "; ".join(detalhes)


def _linha_hook_migracao(hook: dict) -> str:
    if not hook.get("instalado"):
        return "migração: hook imperativo não instalado: " + str(
            hook.get("motivo")
        )
    linha = "migração: hook imperativo instalado"
    if hook.get("substituicoes"):
        linha += (
            f" com {len(hook['substituicoes'])} "
            "substituição(ões) registrada(s) em "
            f"{hook['registro']} "
            f"({_detalhes_substituicoes(hook['substituicoes'])})"
        )
    if hook.get("recuperadas"):
        linha += (
            f"; {hook['recuperadas']} intenção(ões) "
            "em-andamento concluída(s) na reexecução"
        )
    return linha


def migrate(
    target: Path, *, dry_run: bool = False, emit=None
) -> dict[str, Any]:
    """Migra a instalação do alvo para a versão do pacote vigente.

    O plano é validado e declarado (``emit``, uma linha por vez)
    antes de qualquer escrita. ``dry_run`` declara o plano e para.
    Mesma versão íntegra é no-op de versão: instancia/ e lock
    não são reescritos, mas o hook imperativo ainda é conferido
    e imposto ao aplicar — legado ativo sobre instalação vigente
    é substituído com registro, e corrupção em repositório Git
    falha fechada.
    Na aplicação, a instância nova é montada em staging dentro do
    alvo, a antiga e o lock anterior ficam como backup no mesmo
    staging até a verificação final (``sync --check`` sobre o
    resultado) passar; falha em qualquer ponto restaura o estado
    anterior byte a byte e remove o staging, ou — se a própria
    restauração falhar — preserva o staging e nomeia o caminho e o
    procedimento manual, nunca instalação híbrida silenciosa.
    Destino de perfil/pasta criado é registrado para a
    restauração antes da cópia/escrita, para falha no meio dela
    não deixar resíduo fora do registro. Antes da troca, lock,
    instância e destinos são revalidados contra o plano — o lock
    contra os bytes capturados na validação do plano, dos quais
    também sai o backup (modificação concorrente entre validação
    e troca, inclusive durante a cópia do staging, aborta e a
    edição concorrente do lock é preservada, nunca sobrescrita
    pela restauração);
    a janela restante de TOCTOU e a morte do processo no meio —
    que não roda restauração e pode deixar o staging — são
    limites declarados na documentação de adoção, seção 7.
    """
    plano, ctx = _migration_context(target)
    if emit is not None:
        for linha in plano["linhas"]:
            emit(linha)
    plano = {**plano, "aplicado": False, "dry_run": dry_run}
    if dry_run:
        return plano
    if plano["noop"]:
        # Mesma versão não reescreve gerado nem lock, mas a
        # autoridade do hook continua imperativa: legado ativo
        # sobre instalação vigente é substituído com registro.
        plano["hook"] = _impor_hook(
            target, contexto="migração (no-op de versão)"
        )
        if emit is not None:
            emit(_linha_hook_migracao(plano["hook"]))
        return plano
    root = ctx["root"]
    names = ctx["names"]
    instancia = ctx["instancia"]
    lock_path = ctx["lock_path"]
    try:
        staging = Path(
            tempfile.mkdtemp(dir=str(root), prefix=".cadence-migracao-")
        )
    except OSError as exc:
        raise RegistryCorrupted(
            f"migração recusada: não foi possível criar staging "
            f"em {root}: {exc}; nada foi alterado"
        ) from exc
    criada_instancia = staging / "instancia-nova"
    antiga_instancia = staging / "instancia-antiga"
    lock_antigo = staging / "cadence.lock.anterior"
    arquivos_criados: list[Path] = []
    diretorios_criados: list[Path] = []
    perfis_renomeados: list[dict] = []
    trocou_instancia = False
    lock_substituido = False
    lock_concorrente = False

    def registrar_diretorios(path: Path) -> None:
        # Registra antes de criar cada ancestral que falta entre
        # a raiz e path (inclusive), para a restauração remover
        # também o que uma falha no meio do mkdir deixar.
        faltantes = []
        current = path
        while current != root and not current.exists():
            faltantes.append(current)
            current = current.parent
        diretorios_criados.extend(reversed(faltantes))

    try:
        criada_instancia.mkdir()
        # Backup a partir dos bytes do plano, antes da cópia: é o
        # estado que o plano validou, não o que estiver no disco
        # quando a cópia terminar.
        lock_bytes = ctx["lock_bytes"]
        lock_antigo.write_bytes(lock_bytes)
        _copy_instancia(ctx["source_root"], names, criada_instancia)
        # Revalidação imediatamente antes da troca: o que mudou
        # desde o plano (lock, gerado, destino que apareceu,
        # symlink plantado) aborta com restauração, em vez de a
        # troca sobrescrever estado que o plano não viu. O lock é
        # comparado aos bytes capturados no plano: edição durante
        # a cópia do staging (exceção do Operador adicionada,
        # pacote_version trocada) diverge do baseline e aborta,
        # em vez de virar baseline relido e sumir na troca.
        for relative, what in (
            (names["lock"], "cadence.lock"),
            (names["instancia"], "instancia/"),
            (names["ids"], "registros.ids"),
        ):
            _refuse_symlink_migracao(root, relative, what)
        if lock_path.read_bytes() != lock_bytes:
            lock_concorrente = True
            raise RegistryCorrupted(
                "cadence.lock mudou durante a migração "
                "(modificação concorrente); abortando sem "
                "sobrescrever a edição concorrente"
            )
        divergences = _lock_file_divergences(
            ctx["lock_files"], tree_files(instancia)
        )
        if divergences:
            raise RegistryCorrupted(
                "instancia/ mudou durante a migração "
                "(modificação concorrente): "
                + "; ".join(divergences)
                + "; abortando"
            )
        for relative in plano["criar_diretorios"]:
            _refuse_symlink_migracao(root, relative, "registros")
            if (root / relative).exists():
                raise RegistryCorrupted(
                    f"destino {relative} surgiu durante a "
                    "migração (modificação concorrente); "
                    "abortando"
                )
        for perfil in PERFIS_IMPOSTOS:
            if perfil["nome"] not in plano["criar_perfis"]:
                continue
            relative = names[perfil["layout_key"]]
            _refuse_symlink_migracao(
                root, relative, f"registros.{perfil['layout_key']}"
            )
            if (root / relative).exists():
                raise RegistryCorrupted(
                    f"perfil {perfil['nome']} surgiu em "
                    f"{relative} durante a migração "
                    "(modificação concorrente); abortando"
                )
        for item in plano["renomear_perfis"]:
            _refuse_symlink_migracao(
                root, item["de"], "perfil.nome-legado"
            )
            _refuse_symlink_migracao(
                root, item["para"], "perfil.nome-canonico"
            )
            origem = root / item["de"]
            if (
                not origem.is_file()
                or (root / item["para"]).exists()
                or hashlib.sha256(
                    origem.read_bytes()
                ).hexdigest()
                != item["sha256"]
            ):
                raise RegistryCorrupted(
                    f"perfil {item['perfil']} no nome legado "
                    f"{item['de']} mudou durante a migração "
                    "(modificação concorrente); abortando sem "
                    "renomear"
                )
        os.rename(instancia, antiga_instancia)
        try:
            os.rename(criada_instancia, instancia)
            trocou_instancia = True
        except BaseException:
            os.rename(antiga_instancia, instancia)
            raise
        lock_substituido = True
        write_json_atomic(
            lock_path,
            ctx["novo_lock"],
            sort_keys=True,
            prefix=".cadence.lock.",
        )
        for relative in plano["criar_diretorios"]:
            path = resolve_contained(
                root, relative, what="registros"
            )
            if path.exists() or path.is_symlink():
                raise RegistryCorrupted(
                    f"destino {relative} surgiu durante a "
                    "migração (modificação concorrente); "
                    "abortando"
                )
            registrar_diretorios(path)
            path.mkdir(parents=True)
            keep = path / ".gitkeep"
            arquivos_criados.append(keep)
            keep.write_text("", encoding="utf-8")
        for perfil in PERFIS_IMPOSTOS:
            if perfil["nome"] not in plano["criar_perfis"]:
                continue
            destino = resolve_contained(
                root,
                names[perfil["layout_key"]],
                what=f"registros.{perfil['layout_key']}",
            )
            if destino.exists() or destino.is_symlink():
                raise RegistryCorrupted(
                    f"perfil {perfil['nome']} surgiu durante a "
                    "migração (modificação concorrente); "
                    "abortando"
                )
            registrar_diretorios(destino.parent)
            destino.parent.mkdir(parents=True, exist_ok=True)
            # Registra o destino antes de copiar: cópia que
            # falha no meio deixa arquivo parcial que a
            # restauração precisa remover, sem alegação falsa
            # de estado restaurado com resíduo no caminho.
            arquivos_criados.append(destino)
            _copy_no_symlink(
                _source_dir(ctx["source_root"], names, "templates")
                / perfil["template"],
                destino,
            )
        for item in plano["renomear_perfis"]:
            origem = resolve_contained(
                root, item["de"], what="perfil.nome-legado"
            )
            destino = resolve_contained(
                root, item["para"], what="perfil.nome-canonico"
            )
            if (
                origem.is_symlink()
                or not origem.is_file()
                or destino.exists()
                or destino.is_symlink()
            ):
                raise RegistryCorrupted(
                    f"perfil {item['perfil']} mudou durante a "
                    "migração (modificação concorrente); "
                    "abortando sem sobrescrever"
                )
            # Registra antes de renomear: falha depois da
            # renomeação restaura o nome legado, sem deixar a
            # instalação híbrida silenciosa.
            perfis_renomeados.append(item)
            os.rename(origem, destino)
            if hashlib.sha256(
                destino.read_bytes()
            ).hexdigest() != item["sha256"]:
                raise RegistryCorrupted(
                    f"hash divergente ao renomear o perfil "
                    f"{item['perfil']} de {item['de']} para "
                    f"{item['para']}; abortando"
                )
        divergences = check_sync(root)
        if divergences:
            raise RegistryCorrupted(
                "verificação pós-migração reprovou: "
                + "; ".join(divergences)
            )
    except BaseException as exc:
        erros_restauracao = []
        for item in reversed(perfis_renomeados):
            try:
                destino = root / item["para"]
                origem = root / item["de"]
                if destino.is_file() and not (
                    origem.exists() or origem.is_symlink()
                ):
                    os.rename(destino, origem)
                elif origem.is_file() and not destino.exists():
                    pass  # renomeação não chegou a acontecer
                else:
                    erros_restauracao.append(
                        f"perfil {item['perfil']}: "
                        f"{item['para']} -> {item['de']} não "
                        "restaurável sem sobrescrever"
                    )
            except OSError as erro:
                erros_restauracao.append(
                    f"perfil {item['perfil']}: {erro}"
                )
        for path in arquivos_criados:
            try:
                path.unlink(missing_ok=True)
            except OSError as erro:
                erros_restauracao.append(f"{path}: {erro}")
        for path in sorted(
            set(diretorios_criados),
            key=lambda item: len(item.parts),
            reverse=True,
        ):
            try:
                path.rmdir()
            except FileNotFoundError:
                pass
            except OSError as erro:
                if path.exists():
                    erros_restauracao.append(f"{path}: {erro}")
        if trocou_instancia or antiga_instancia.exists():
            try:
                if instancia.exists() or instancia.is_symlink():
                    _remove_instancia(instancia)
                os.rename(antiga_instancia, instancia)
            except OSError as erro:
                erros_restauracao.append(f"instancia/: {erro}")
        try:
            # Só restaura o lock se a própria migração o substituiu
            # (ou se ele sumiu): lock ainda no baseline não precisa
            # de restauração, e lock editado concorrentemente antes
            # da troca é preservado — restaurar o backup por cima
            # perderia a edição que o aborto existe para proteger.
            if lock_antigo.is_file() and (
                lock_substituido
                or not lock_path.exists()
                and not lock_path.is_symlink()
            ):
                _restore_bytes_atomic(
                    lock_path, lock_antigo.read_bytes()
                )
        except OSError as erro:
            erros_restauracao.append(f"cadence.lock: {erro}")
        if erros_restauracao:
            raise RegistryCorrupted(
                f"migração interrompida ({exc}) e a restauração "
                "automática falhou ("
                + "; ".join(erros_restauracao)
                + f"); estado parcial declarado recuperável: o "
                f"backup está em {staging} — restaure "
                "instancia-antiga/ como instancia/ e "
                "cadence.lock.anterior como cadence.lock, e só "
                "então remova o staging"
            ) from exc
        try:
            shutil.rmtree(staging, ignore_errors=True)
        except OSError:
            pass
        if staging.exists():
            raise RegistryCorrupted(
                f"migração interrompida e estado anterior "
                f"restaurado byte a byte, mas o staging "
                f"{staging} não pôde ser removido: resíduo "
                f"declarado, remova-o manualmente: {exc}"
            ) from exc
        if isinstance(exc, Exception):
            if lock_concorrente:
                raise RegistryCorrupted(
                    f"migração interrompida, estado anterior "
                    f"restaurado e edição concorrente do "
                    f"cadence.lock preservada: {exc}"
                ) from exc
            raise RegistryCorrupted(
                f"migração interrompida e estado anterior "
                f"restaurado byte a byte: {exc}"
            ) from exc
        raise
    plano["aplicado"] = True
    try:
        shutil.rmtree(staging)
    except OSError as exc:
        # A migração já passou na verificação final: falha ao
        # remover o backup não desfaz nem esconde o resultado,
        # declara o resíduo e o caminho para remoção manual. O
        # staging sai antes do hook: falha do hook imperativo
        # não deixa backup órfão nem desfaz a migração aplicada.
        plano["residuo_staging"] = str(staging)
        if emit is not None:
            emit(
                f"migração: aplicada e verificada, mas o "
                f"staging {staging} não pôde ser removido "
                f"({exc}): resíduo declarado, remova-o "
                "manualmente"
            )
    plano["hook"] = _impor_hook(
        target, contexto="migração aplicada"
    )
    if emit is not None:
        emit(_linha_hook_migracao(plano["hook"]))
    return plano



# --- Desinstalação completa (FTR-002-EPC005) ---
#
# Fluxo do instalador vigente (EPC-005-SPEC-001, § 4.1 e § 4.2),
# desenho na decisão registrada: comando próprio ``uninstall``, na
# mesma superfície de ``init``/``sync``/``migrate``/``hook``,
# reutilizando lock, layout, contenção e o ciclo de vida do hook
# local já provados, sem ferramenta paralela e sem nome lógico
# novo de topologia. "Completa" é remover o que o CADENCE
# instalou — gerados da ``instancia/``, ``cadence.lock`` e hook
# local com a configuração local dele — preservando por padrão o
# acervo do projeto: registros, histórico, contexto, orientação,
# manifest e as cópias preenchidas dos três perfis impostos
# (``project-context``, ``code-signature`` e
# ``security-compliance``). Remover registros ou as cópias
# preenchidas só por opção explícita e nomeada
# (``--remover-registros`` / ``--remover-perfis-preenchidos``,
# opções separadas: uma não arrasta a outra), declarada no
# inventário. Sem ``--confirmar`` o fluxo só declara o inventário
# exato — remover, preservar, divergente e já ausente, com o
# destino de cada perfil imposto — e nada é apagado.
#
# Fail-closed por item divergente (C4): gerado editado à mão,
# arquivo extra, symlink em qualquer componente, lock divergente
# ou estrutura desconhecida interrompem a remoção daquele item,
# nomeado e preservado; os itens conformes são removidos e o
# relatório final nomeia cada resíduo, com exit diferente de
# zero. Nada fora da contenção do alvo é apagado em hipótese
# alguma: symlink é divergência, nunca caminho, e o destino dele
# não é lido, seguido nem removido. Configuração global nunca é
# lida como padrão nem tocada; a local só sai se apontar para o
# hook do CADENCE e não houver hook de terceiro no mesmo
# diretório que ela desativaria. Com divergência no conjunto a
# remover, o lock é retido e nomeado: apagar o lock com gerado
# divergente restante deixaria resíduo sem inventário para a
# reexecução, que é o caminho de retorno após a reconciliação
# manual. Reexecução sobre alvo já desinstalado é no-op
# declarado; reinstalar com ``init`` sobre registros preservados
# continua a numeração (ver ``_preflight_init``).


def _walk_entries(base: Path) -> tuple[list[Path], list[str]]:
    """Entradas sob ``base``, ordenadas, sem seguir symlink algum.

    Diretório symlinkado entra como entrada e não é descido: o
    conteúdo apontado está fora da contenção declarada e não é
    inventariado nem tocado. Diretório ilegível volta como erro
    nomeado: conteúdo não inventariado não pode sumir do
    inventário em silêncio.
    """
    entries: list[Path] = []
    errors: list[str] = []
    pending = [base]
    while pending:
        current = pending.pop()
        try:
            children = sorted(
                current.iterdir(), key=lambda item: item.name
            )
        except OSError as exc:
            errors.append(f"{current}: ilegível ({exc})")
            continue
        for child in children:
            entries.append(child)
            if child.is_dir() and not child.is_symlink():
                pending.append(child)
    entries.sort(
        key=lambda item: item.relative_to(base).as_posix()
    )
    return entries, errors


def _uninstall_context(
    target: Path,
    *,
    remover_registros: bool,
    remover_perfis_preenchidos: bool,
) -> tuple[dict, dict]:
    """Inventário validado da desinstalação, sem apagar nada.

    Devolve ``(plano, contexto)``: o plano é o inventário que a
    CLI declara antes de qualquer remoção; o contexto carrega os
    itens executáveis. Divergência de item não levanta exceção —
    vira item divergente nomeado e preservado no plano. Só alvo
    inválido ou layout fora da contenção recusam o fluxo inteiro.
    """
    names = layout_names()
    root = target.resolve()
    if target.is_symlink() or not root.is_dir():
        raise RegistryCorrupted(
            f"desinstalação recusada: alvo {target} não é um "
            "diretório de projeto existente; nada foi removido"
        )
    known = {
        "instancia": names["instancia"],
        "lock": names["lock"],
        "registros": names["registros"],
        "hooks": names["hooks"],
    }
    for perfil in PERFIS_IMPOSTOS:
        known[f"perfil:{perfil['nome']}"] = names[perfil["layout_key"]]
    for what, relative in known.items():
        parts = Path(relative).parts
        if (
            Path(relative).is_absolute()
            or not parts
            or any(part in ("", ".", "..") for part in parts)
        ):
            raise RegistryCorrupted(
                f"desinstalação recusada: layout.json: {what} "
                f"({relative!r}) fora da contenção do alvo; "
                "nada foi removido"
            )

    remover: list[dict] = []
    preservar: list[str] = []
    divergentes: list[str] = []
    ausentes: list[str] = []

    def rel_of(path: Path) -> str:
        return path.relative_to(root).as_posix()

    def add_file(path: Path, label: str, digest: str) -> None:
        remover.append(
            {
                "kind": "file",
                "path": path,
                "rel": rel_of(path),
                "label": label,
                "hash": digest,
            }
        )

    # --- Lock: a prova do que foi instalado ---
    lock_rel = names["lock"]
    lock_path = root / lock_rel
    lock = None
    lock_bytes = None
    lock_state = "ausente"
    if has_symlink_component(lock_path, root) or (
        lock_path.exists() and not lock_path.is_file()
    ):
        lock_state = "divergente"
        divergentes.append(
            f"{lock_rel}: symlink ou não-regular preservado; sem "
            "lock legível a estrutura instalada não é presumida"
        )
    elif lock_path.is_file():
        try:
            lock, lock_bytes = _load_lock_migracao(lock_path)
            lock_state = "valido"
        except RegistryCorrupted as exc:
            lock_state = "divergente"
            divergentes.append(
                f"{lock_rel}: lock divergente preservado ({exc}); "
                "gerados sem prova de instalação não são apagados "
                "por presunção"
            )
    else:
        ausentes.append(f"{lock_rel}: já ausente")
    lock_files = lock["files"] if lock else {}

    # --- Instância gerada ---
    instancia_rel = names["instancia"]
    instancia = root / instancia_rel
    # Estado de cada gerado do lock, para o destino dos originais
    # dos perfis impostos no inventário.
    gerado_state: dict[str, str] = {}
    if has_symlink_component(instancia, root):
        divergentes.append(
            f"{instancia_rel}/: symlink preservado, destino não "
            "seguido nem apagado"
        )
        gerado_state = {key: "divergente" for key in lock_files}
    elif not instancia.exists():
        ausentes.append(f"{instancia_rel}/: já ausente")
        for key in sorted(lock_files):
            ausentes.append(
                f"{instancia_rel}/{key}: já ausente"
            )
            gerado_state[key] = "ausente"
    elif not instancia.is_dir():
        divergentes.append(
            f"{instancia_rel}: existe e não é diretório; "
            "preservado como estrutura desconhecida"
        )
        gerado_state = {key: "divergente" for key in lock_files}
    else:
        entries, walk_errors = _walk_entries(instancia)
        for error in walk_errors:
            divergentes.append(
                f"{error}; conteúdo não inventariado preservado"
            )
        on_disk = set()
        remaining: set[str] = set()
        dir_entries = []
        for entry in entries:
            rel = rel_of(entry)
            key = entry.relative_to(instancia).as_posix()
            if entry.is_symlink():
                divergentes.append(
                    f"{rel}: symlink preservado, destino não "
                    "seguido nem apagado"
                )
                remaining.add(rel)
                if key in lock_files:
                    gerado_state[key] = "divergente"
                    on_disk.add(key)
            elif entry.is_dir():
                dir_entries.append(entry)
            elif entry.is_file():
                on_disk.add(key)
                if lock_state != "valido":
                    divergentes.append(
                        f"{rel}: preservado sem lock válido que "
                        "prove a geração (estrutura desconhecida)"
                    )
                    remaining.add(rel)
                    gerado_state[key] = "divergente"
                elif key in lock_files:
                    try:
                        digest = hash_file(entry)
                    except OSError as exc:
                        digest = None
                        divergentes.append(
                            f"{rel}: ilegível ({exc}); preservado"
                        )
                        remaining.add(rel)
                        gerado_state[key] = "divergente"
                    if digest is not None:
                        if digest == lock_files[key]:
                            add_file(
                                entry,
                                f"{rel} (gerado, hash confere "
                                "com o lock)",
                                digest,
                            )
                            gerado_state[key] = "remover"
                        else:
                            divergentes.append(
                                f"{rel}: gerado modificado à mão "
                                "(hash diverge do lock); "
                                "preservado, não apagado por "
                                "presunção"
                            )
                            remaining.add(rel)
                            gerado_state[key] = "divergente"
                elif _is_cache(Path(key)):
                    # Cache de execução fora do lock: resíduo
                    # gerado conhecido, removido e declarado —
                    # nunca apagado em silêncio nem confundido
                    # com arquivo do adotante.
                    try:
                        add_file(
                            entry,
                            f"{rel} (cache de execução fora do "
                            "lock, resíduo gerado declarado)",
                            hash_file(entry),
                        )
                    except OSError as exc:
                        divergentes.append(
                            f"{rel}: cache ilegível ({exc}); "
                            "preservado"
                        )
                        remaining.add(rel)
                else:
                    divergentes.append(
                        f"{rel}: arquivo extra fora do lock; "
                        "preservado como conteúdo do projeto"
                    )
                    remaining.add(rel)
            else:
                divergentes.append(
                    f"{rel}: não é arquivo nem diretório "
                    "regular; preservado"
                )
                remaining.add(rel)
                if key in lock_files:
                    gerado_state[key] = "divergente"
                    on_disk.add(key)
        for key in sorted(set(lock_files) - on_disk):
            # Gerado já ausente é o estado desejado da
            # desinstalação, declarado — não divergência que
            # retenha o restante.
            ausentes.append(f"{instancia_rel}/{key}: já ausente")
            gerado_state[key] = "ausente"
        for entry in dir_entries:
            rel = rel_of(entry)
            if any(
                item == rel or item.startswith(rel + "/")
                for item in remaining
            ):
                preservar.append(
                    f"{rel}/: diretório retido pelo item "
                    "divergente preservado dentro dele"
                )
            elif lock_state == "valido":
                remover.append(
                    {
                        "kind": "dir",
                        "path": entry,
                        "rel": rel,
                        "label": f"{rel}/ (diretório gerado, "
                        "removido se vazio após os itens)",
                        "hash": None,
                    }
                )
            else:
                preservar.append(
                    f"{rel}/: diretório preservado sem lock "
                    "válido que prove a geração"
                )
        if remaining:
            preservar.append(
                f"{instancia_rel}/: diretório retido pelos itens "
                "divergentes preservados"
            )
        elif lock_state == "valido":
            remover.append(
                {
                    "kind": "dir",
                    "path": instancia,
                    "rel": instancia_rel,
                    "label": f"{instancia_rel}/ (diretório "
                    "gerado, removido se vazio após os itens)",
                    "hash": None,
                }
            )
        else:
            preservar.append(
                f"{instancia_rel}/: diretório preservado sem "
                "lock válido que prove a geração"
            )

    # --- Hook local e configuração local ---
    hooks_rel = names["hooks"]
    hooks_dir = root / hooks_rel
    hook_file = hooks_dir / _hook.HOOK_FILENAME
    hook_rel = f"{hooks_rel}/{_hook.HOOK_FILENAME}"
    canonical = _hook.hook_content(names)
    git_state = "sem-repo"
    git_top = None
    try:
        result = _hook._git(root, "rev-parse", "--show-toplevel")
        if result.returncode == 0 and result.stdout.strip():
            git_top = Path(result.stdout.strip()).resolve()
            git_state = (
                "raiz"
                if os.path.normcase(str(git_top))
                == os.path.normcase(str(root))
                else "outra-raiz"
            )
    except RegistryCorrupted:
        git_state = "git-indisponivel"
    config_value = None
    config_error = None
    if git_state == "raiz":
        try:
            config_value = _hook._config_value(root)
        except RegistryCorrupted as exc:
            config_error = str(exc)
    config_ours = git_state == "raiz" and _hook._config_is_ours(
        root, names, config_value
    )
    hooks_symlink = has_symlink_component(hooks_dir, root)
    others: list[Path] = []
    if (
        not hooks_symlink
        and hooks_dir.is_dir()
    ):
        others = [
            entry
            for entry in sorted(
                hooks_dir.iterdir(), key=lambda item: item.name
            )
            if entry.name != _hook.HOOK_FILENAME
        ]
    for entry in others:
        preservar.append(
            f"{rel_of(entry)}: hook/arquivo de terceiro "
            "preservado"
        )
    hook_state = "ausente"
    if hooks_symlink:
        hook_state = "divergente"
        divergentes.append(
            f"{hooks_rel}/: symlink preservado, destino não "
            "seguido nem apagado; hook não inventariado através "
            "do link"
        )
    elif hooks_dir.exists() and not hooks_dir.is_dir():
        hook_state = "divergente"
        divergentes.append(
            f"{hooks_rel}: existe e não é diretório; preservado"
        )
    elif git_state == "outra-raiz":
        # O alvo é subdiretório de outro repositório: a
        # configuração local é do pai, fora da contenção do alvo,
        # e hook aqui não é o hook do repositório que a
        # ferramenta instalou (install exige a raiz).
        preservar.append(
            f"core.hooksPath do repositório pai ({git_top}): "
            "fora da contenção do alvo, não tocado; desinstale "
            "a partir da raiz do repositório"
        )
        if hook_file.exists() or hook_file.is_symlink():
            hook_state = "divergente"
            divergentes.append(
                f"{hook_rel}: preservado — alvo não é a raiz do "
                "repositório, proveniência do hook não presumida"
            )
        else:
            ausentes.append(f"{hook_rel}: já ausente")
    else:
        try:
            hook_state = _hook._hook_file_state(
                hook_file, canonical
            )
        except OSError as exc:
            hook_state = "divergente"
            divergentes.append(
                f"{hook_rel}: ilegível ({exc}); preservado"
            )
        if hook_state == "canonico":
            try:
                add_file(
                    hook_file,
                    f"{hook_rel} (hook canônico do CADENCE)",
                    hash_file(hook_file),
                )
            except OSError as exc:
                hook_state = "divergente"
                divergentes.append(
                    f"{hook_rel}: ilegível ({exc}); preservado"
                )
        elif hook_state == "ausente":
            ausentes.append(f"{hook_rel}: já ausente")
        elif hook_state == "symlink":
            divergentes.append(
                f"{hook_rel}: symlink preservado, destino não "
                "seguido nem apagado"
            )
        else:
            divergentes.append(
                f"{hook_rel}: hook divergente do canônico "
                "preservado; conteúdo de terceiro não é apagado "
                "por presunção"
            )
    if git_state == "raiz":
        if config_error is not None:
            divergentes.append(
                f"core.hooksPath local ilegível ({config_error}); "
                "configuração preservada"
            )
        elif config_value is None:
            ausentes.append(
                "core.hooksPath local: já ausente (configuração "
                "global nunca é tocada)"
            )
        elif not config_ours:
            preservar.append(
                f"core.hooksPath local ({config_value!r}): "
                "aponta para fora do hook do CADENCE; "
                "configuração de terceiro preservada"
            )
        elif hook_state == "divergente":
            divergentes.append(
                "core.hooksPath local: preservado junto do hook "
                "divergente — remover a configuração desativaria "
                "o que não foi provado ser do CADENCE"
            )
        elif others:
            preservar.append(
                "core.hooksPath local: preservado porque há "
                f"hook de terceiro em {hooks_rel}/ que a remoção "
                "da configuração desativaria"
            )
        else:
            remover.append(
                {
                    "kind": "config",
                    "path": None,
                    "rel": "core.hooksPath",
                    "label": "core.hooksPath local (só a "
                    "configuração local do hook do CADENCE; "
                    "global intacta)",
                    "hash": None,
                }
            )
    elif git_state == "sem-repo":
        ausentes.append(
            "core.hooksPath local: sem repositório Git no alvo, "
            "nenhuma configuração local a remover (global nunca "
            "é tocada)"
        )
    elif git_state == "git-indisponivel":
        divergentes.append(
            "core.hooksPath local: git indisponível para ler a "
            "configuração local; preservada sem verificação"
        )
    if (
        not hooks_symlink
        and hooks_dir.is_dir()
        and not others
        and hook_state in ("canonico", "ausente")
        and git_state != "outra-raiz"
    ):
        remover.append(
            {
                "kind": "dir",
                "path": hooks_dir,
                "rel": hooks_rel,
                "label": f"{hooks_rel}/ (diretório do hook, "
                "removido se vazio após os itens)",
                "hash": None,
            }
        )
    elif hooks_dir.is_dir() and not hooks_symlink:
        preservar.append(
            f"{hooks_rel}/: diretório preservado com o conteúdo "
            "de terceiro/divergente nomeado acima"
        )

    # --- Registros e cópias preenchidas dos perfis ---
    registros_rel = names["registros"]
    registros = root / registros_rel
    perfil_rels = {
        names[perfil["layout_key"]]: perfil
        for perfil in PERFIS_IMPOSTOS
    }
    # Cópia ainda no nome legado traduzido (decisão registrada) é a
    # cópia preenchida do perfil para o inventário: preservada
    # por padrão e removida só pela opção nomeada, nunca tratada
    # como registro comum que --remover-registros arrastaria.
    perfil_rels.update(_perfil_legacy_paths(names))
    opcao_registros_valida = remover_registros and lock_state == "valido"
    opcao_perfis_valida = (
        remover_perfis_preenchidos and lock_state == "valido"
    )
    if remover_registros and lock_state != "valido":
        divergentes.append(
            "--remover-registros recusada: sem cadence.lock "
            "válido não há prova de instalação, e registros de "
            "projeto nunca instalado não são apagados por opção "
            "presumida; registros preservados"
        )
    if remover_perfis_preenchidos and lock_state != "valido":
        divergentes.append(
            "--remover-perfis-preenchidos recusada: sem "
            "cadence.lock válido não há prova de instalação; "
            "cópias dos perfis preservadas"
        )
    if has_symlink_component(registros, root):
        divergentes.append(
            f"{registros_rel}/: symlink preservado, destino não "
            "seguido nem apagado"
        )
    elif not registros.exists():
        ausentes.append(f"{registros_rel}/: já ausente")
    elif not registros.is_dir():
        divergentes.append(
            f"{registros_rel}: existe e não é diretório; "
            "preservado"
        )
    else:
        entries, walk_errors = _walk_entries(registros)
        for error in walk_errors:
            divergentes.append(
                f"{error}; conteúdo não inventariado preservado"
            )
        remaining_reg: set[str] = set()
        dir_entries = []
        for entry in entries:
            rel = rel_of(entry)
            is_perfil = rel in perfil_rels
            if entry.is_symlink():
                if opcao_registros_valida or (
                    is_perfil and opcao_perfis_valida
                ):
                    divergentes.append(
                        f"{rel}: symlink preservado, destino não "
                        "seguido nem apagado"
                    )
                else:
                    preservar.append(
                        f"{rel}: symlink preservado, destino "
                        "não seguido"
                    )
                remaining_reg.add(rel)
            elif entry.is_dir():
                dir_entries.append(entry)
                if is_perfil and opcao_perfis_valida:
                    divergentes.append(
                        f"{rel}: cópia de perfil imposto ocupada "
                        "por diretório; preservada, não removida "
                        "por presunção"
                    )
                    remaining_reg.add(rel)
            elif entry.is_file():
                remove_file = False
                reason = ""
                if is_perfil and opcao_perfis_valida:
                    remove_file = True
                    reason = (
                        "cópia preenchida de perfil imposto, "
                        "removida só pela opção explícita "
                        "--remover-perfis-preenchidos"
                    )
                elif (
                    opcao_registros_valida
                    and not is_perfil
                ):
                    remove_file = True
                    reason = (
                        "registro removido só pela opção "
                        "explícita --remover-registros"
                    )
                elif is_perfil and opcao_registros_valida:
                    preservar.append(
                        f"{rel}: cópia preenchida de perfil "
                        "imposto preservada — "
                        "--remover-registros não arrasta perfis; "
                        "remoção só com "
                        "--remover-perfis-preenchidos"
                    )
                    remaining_reg.add(rel)
                else:
                    preservar.append(
                        f"{rel}: preservado por padrão"
                        + (
                            " (cópia preenchida de perfil "
                            "imposto; remoção só com "
                            "--remover-perfis-preenchidos)"
                            if is_perfil
                            else ""
                        )
                    )
                    remaining_reg.add(rel)
                if remove_file:
                    try:
                        add_file(
                            entry,
                            f"{rel} ({reason})",
                            hash_file(entry),
                        )
                    except OSError as exc:
                        divergentes.append(
                            f"{rel}: ilegível ({exc}); preservado"
                        )
                        remaining_reg.add(rel)
            else:
                if opcao_registros_valida or (
                    is_perfil and opcao_perfis_valida
                ):
                    divergentes.append(
                        f"{rel}: não é arquivo nem diretório "
                        "regular; preservado"
                    )
                else:
                    preservar.append(
                        f"{rel}: preservado por padrão"
                    )
                remaining_reg.add(rel)
        for entry in dir_entries:
            rel = rel_of(entry)
            if any(
                item == rel or item.startswith(rel + "/")
                for item in remaining_reg
            ):
                preservar.append(
                    f"{rel}/: diretório preservado com o "
                    "conteúdo nomeado acima"
                )
            elif opcao_registros_valida:
                remover.append(
                    {
                        "kind": "dir",
                        "path": entry,
                        "rel": rel,
                        "label": f"{rel}/ (diretório de "
                        "registros, removido se vazio após os "
                        "itens)",
                        "hash": None,
                    }
                )
            else:
                preservar.append(
                    f"{rel}/: diretório de registros preservado "
                    "por padrão"
                )
        if remaining_reg:
            preservar.append(
                f"{registros_rel}/: diretório preservado com o "
                "acervo nomeado acima"
            )
        elif opcao_registros_valida:
            remover.append(
                {
                    "kind": "dir",
                    "path": registros,
                    "rel": registros_rel,
                    "label": f"{registros_rel}/ (diretório de "
                    "registros, removido se vazio após os itens)",
                    "hash": None,
                }
            )
        else:
            preservar.append(
                f"{registros_rel}/: diretório de registros "
                "preservado por padrão"
            )
    # Perfil cujo caminho canônico viva fora de registros/ (layout
    # futuro): a opção nomeada continua valendo, sem depender da
    # varredura de registros.
    for relative, perfil in perfil_rels.items():
        if relative == registros_rel or relative.startswith(
            registros_rel + "/"
        ):
            continue
        path = root / relative
        if (
            opcao_perfis_valida
            and path.is_file()
            and not has_symlink_component(path, root)
        ):
            add_file(
                path,
                f"{relative} (cópia preenchida do perfil "
                f"{perfil['nome']}, removida só pela opção "
                "explícita --remover-perfis-preenchidos)",
                hash_file(path),
            )
        elif path.exists() or path.is_symlink():
            preservar.append(
                f"{relative}: cópia do perfil {perfil['nome']} "
                "preservada"
            )

    # --- Destino nomeado de cada perfil imposto (C1/C3) ---
    perfil_linhas = []
    for perfil in PERFIS_IMPOSTOS:
        original_key = f"templates/{perfil['template']}"
        original_rel = f"{instancia_rel}/{original_key}"
        original_state = gerado_state.get(original_key)
        if original_state is None:
            original_state = (
                "ausente"
                if lock_state == "valido"
                else "sem prova de geração"
            )
        original_destino = {
            "remover": "remover (gerado instalado)",
            "ausente": "já ausente",
            "divergente": "preservar divergente nomeado abaixo",
        }.get(original_state, "preservar sem prova de geração")
        copy_rel = names[perfil["layout_key"]]
        copy_path = root / copy_rel
        legacy_rel = _schema.perfil_caminho_legado_traduzido(
            perfil, copy_rel
        )
        legacy_path = root / legacy_rel
        legacy_note = ""
        if not copy_path.exists() and not copy_path.is_symlink():
            if legacy_path.exists() or legacy_path.is_symlink():
                copy_rel = legacy_rel
                copy_path = legacy_path
                legacy_note = (
                    " (nome legado traduzido; o nome canônico "
                    "sem localização volta com cadence migrate "
                    "ou cadence init)"
                )
        elif legacy_path.exists() or legacy_path.is_symlink():
            legacy_note = (
                f"; também presente no nome legado traduzido "
                f"{legacy_rel}, com o mesmo destino da cópia "
                "preenchida neste inventário — reconcilie os "
                "dois nomes com cadence migrate ou cadence init"
            )
        if has_symlink_component(copy_path, root):
            copy_state = "symlink divergente"
            copy_destino = "preservar divergente nomeado abaixo"
        elif not copy_path.exists():
            copy_state = "ausente"
            copy_destino = "já ausente"
        elif not copy_path.is_file():
            copy_state = "não-regular divergente"
            copy_destino = "preservar divergente nomeado abaixo"
        else:
            try:
                copy_hash = hash_file(copy_path)
            except OSError:
                copy_hash = None
            template_hash = lock_files.get(original_key)
            if copy_hash is not None and copy_hash == template_hash:
                copy_state = "presente, ainda igual ao template"
            elif template_hash is not None:
                copy_state = "presente, preenchida/divergente do template"
            else:
                copy_state = "presente, sem lock que prove a origem"
            if opcao_perfis_valida:
                copy_destino = (
                    "remover só pela opção explícita "
                    "--remover-perfis-preenchidos (ativa)"
                )
            elif remover_perfis_preenchidos:
                copy_destino = (
                    "preservar — opção "
                    "--remover-perfis-preenchidos recusada sem "
                    "lock válido"
                )
            else:
                copy_destino = (
                    "preservar por padrão (remoção só com "
                    "--remover-perfis-preenchidos)"
                )
        perfil_linhas.append(
            f"perfil imposto {perfil['nome']}: "
            f"original/gerado {original_rel} -> "
            f"{original_destino}; cópia preenchida {copy_rel} "
            f"({copy_state}) -> {copy_destino}{legacy_note}"
        )

    # --- Lock por último, retido se houver divergência ---
    if lock_state == "valido":
        if divergentes:
            preservar.append(
                f"{lock_rel}: retido e nomeado porque há item "
                "divergente preservado; reconciliado o "
                "divergente, reexecutar o uninstall completa a "
                "remoção com o mesmo inventário"
            )
        else:
            remover.append(
                {
                    "kind": "lock",
                    "path": lock_path,
                    "rel": lock_rel,
                    "label": f"{lock_rel} (lock da instalação, "
                    "removido por último)",
                    "hash": None,
                }
            )
    preservar.append(
        "arquivos do adotante fora dos caminhos do CADENCE "
        f"({instancia_rel}/, {lock_rel}, {registros_rel}/, "
        f"{hooks_rel}/): não tocados"
    )
    preservar.append(
        "configuração global do Git e hooks de terceiros fora "
        "do diretório do hook: não tocados"
    )

    versao = (
        lock["pacote_version"]
        if lock_state == "valido"
        else "sem lock válido"
    )
    opcoes = (
        "--remover-registros "
        + ("ATIVA" if remover_registros else "inativa")
        + "; --remover-perfis-preenchidos "
        + ("ATIVA" if remover_perfis_preenchidos else "inativa")
    )
    linhas = [
        f"uninstall: inventário de desinstalação em {root} "
        f"(instalação {versao}; opções explícitas: {opcoes})",
        "perfis impostos — destino de cada um:",
    ]
    linhas.extend(f"  - {linha}" for linha in perfil_linhas)
    linhas.append("remover:")
    linhas.extend(
        f"  - {item['label']}" for item in remover
    ) if remover else linhas.append("  - (nada)")
    linhas.append("preservar:")
    linhas.extend(f"  - {item}" for item in preservar)
    linhas.append(
        "divergentes — preservados, não apagados por presunção:"
    )
    linhas.extend(
        f"  - {item}" for item in divergentes
    ) if divergentes else linhas.append("  - (nenhum)")
    linhas.append("já ausentes:")
    linhas.extend(
        f"  - {item}" for item in ausentes
    ) if ausentes else linhas.append("  - (nenhum)")

    plano = {
        "linhas": linhas,
        "remover": [item["label"] for item in remover],
        "preservar": preservar,
        "divergentes": divergentes,
        "ausentes": ausentes,
        "perfis": perfil_linhas,
        "versao_instalada": versao,
        "noop": not remover and not divergentes,
        "aplicado": False,
        "removidos": [],
    }
    ctx = {
        "root": root,
        "names": names,
        "items": remover,
        "lock_bytes": lock_bytes,
        "lock_path": lock_path,
    }
    return plano, ctx


def uninstall_plan(
    target: Path,
    *,
    remover_registros: bool = False,
    remover_perfis_preenchidos: bool = False,
) -> dict[str, Any]:
    """Inventário de desinstalação validado, sem apagar nada."""
    plano, _ = _uninstall_context(
        target,
        remover_registros=remover_registros,
        remover_perfis_preenchidos=remover_perfis_preenchidos,
    )
    return plano


def uninstall(
    target: Path,
    *,
    confirmar: bool = False,
    remover_registros: bool = False,
    remover_perfis_preenchidos: bool = False,
    emit=None,
) -> dict[str, Any]:
    """Desinstala o CADENCE do alvo, com inventário e confirmação.

    O inventário exato é declarado (``emit``, uma linha por vez)
    antes de qualquer remoção. Sem ``confirmar`` nada é apagado:
    o inventário é o resultado. Com confirmação explícita, cada
    item é revalidado imediatamente antes de apagar — symlink
    plantado, conteúdo alterado desde o inventário ou caminho
    fora da contenção viram divergente preservado e nomeado, sem
    interromper os itens conformes nem apagar fora do alvo. O
    lock sai por último e só sem divergência: resíduo divergente
    retém o lock para a reexecução completar após a
    reconciliação manual. O plano devolvido traz ``removidos`` e
    ``divergentes`` finais; divergente final é resíduo nomeado,
    nunca sucesso silencioso. A janela de modificação concorrente
    entre inventário e remoção é limite declarado na adoção:
    rode sem outro processo tocando o alvo.
    """
    plano, ctx = _uninstall_context(
        target,
        remover_registros=remover_registros,
        remover_perfis_preenchidos=remover_perfis_preenchidos,
    )
    if emit is not None:
        for linha in plano["linhas"]:
            emit(linha)
    if not confirmar or plano["noop"]:
        return plano
    root = ctx["root"]
    names = ctx["names"]
    removidos: list[str] = []
    divergentes_execucao: list[str] = []
    order = {"file": 0, "config": 1, "dir": 2, "lock": 3}
    items = sorted(
        ctx["items"],
        key=lambda item: (
            order[item["kind"]],
            -len(Path(item["rel"]).parts)
            if item["kind"] == "dir"
            else 0,
            item["rel"],
        ),
    )
    for item in items:
        label = item["label"]
        try:
            if item["kind"] == "file":
                path = item["path"]
                if not path.exists() and not path.is_symlink():
                    removidos.append(
                        f"{label} (já ausente na execução)"
                    )
                    continue
                if has_symlink_component(path, root):
                    raise RegistryCorrupted(
                        "symlink no caminho na execução; "
                        "preservado, destino não seguido"
                    )
                if not path.is_file():
                    raise RegistryCorrupted(
                        "não é arquivo regular na execução; "
                        "preservado"
                    )
                if hash_file(path) != item["hash"]:
                    raise RegistryCorrupted(
                        "conteúdo alterado desde o inventário; "
                        "preservado, não apagado por presunção"
                    )
                path.unlink()
                removidos.append(label)
            elif item["kind"] == "config":
                value = _hook._config_value(root)
                if value is None:
                    removidos.append(
                        f"{label} (já ausente na execução)"
                    )
                    continue
                if not _hook._config_is_ours(root, names, value):
                    raise RegistryCorrupted(
                        "core.hooksPath local mudou desde o "
                        f"inventário ({value!r}); preservado"
                    )
                hooks_dir = root / names["hooks"]
                others = []
                if hooks_dir.is_dir() and not hooks_dir.is_symlink():
                    others = [
                        entry
                        for entry in hooks_dir.iterdir()
                        if entry.name != _hook.HOOK_FILENAME
                    ]
                if others:
                    raise RegistryCorrupted(
                        "hook de terceiro surgiu no diretório "
                        "desde o inventário; configuração "
                        "preservada para não desativá-lo"
                    )
                result = _hook._git(
                    root,
                    "config",
                    "--local",
                    "--unset",
                    "core.hooksPath",
                )
                if result.returncode not in (0, 5):
                    raise RegistryCorrupted(
                        "core.hooksPath local não foi "
                        f"desconfigurado: {result.stderr.strip()}"
                    )
                removidos.append(label)
            elif item["kind"] == "dir":
                path = item["path"]
                if not path.exists() and not path.is_symlink():
                    removidos.append(
                        f"{label} (já ausente na execução)"
                    )
                    continue
                if path.is_symlink() or not path.is_dir():
                    raise RegistryCorrupted(
                        "diretório virou symlink ou não-diretório "
                        "desde o inventário; preservado"
                    )
                try:
                    path.rmdir()
                except OSError as exc:
                    raise RegistryCorrupted(
                        f"diretório não vazio ou ilegível "
                        f"({exc}); resíduo preservado e nomeado"
                    ) from exc
                removidos.append(label)
            elif item["kind"] == "lock":
                if divergentes_execucao:
                    divergentes_execucao.append(
                        f"{item['rel']}: retido porque item "
                        "divergiu na execução; reconciliado o "
                        "divergente, reexecutar o uninstall "
                        "completa a remoção"
                    )
                    continue
                path = item["path"]
                if has_symlink_component(path, root) or (
                    not path.is_file()
                ):
                    raise RegistryCorrupted(
                        "lock virou symlink ou não-regular desde "
                        "o inventário; preservado"
                    )
                if path.read_bytes() != ctx["lock_bytes"]:
                    raise RegistryCorrupted(
                        "lock alterado desde o inventário; "
                        "preservado"
                    )
                path.unlink()
                removidos.append(label)
        except (RegistryCorrupted, OSError) as exc:
            divergentes_execucao.append(f"{label}: {exc}")
    plano = {
        **plano,
        "aplicado": True,
        "removidos": removidos,
        "divergentes": plano["divergentes"]
        + divergentes_execucao,
    }
    if emit is not None:
        emit("uninstall: relatório final")
        emit("removidos:")
        if removidos:
            for item in removidos:
                emit(f"  - {item}")
        else:
            emit("  - (nada)")
        emit("preservados:")
        for item in plano["preservar"]:
            emit(f"  - {item}")
        emit("resíduos divergentes nomeados:")
        if plano["divergentes"]:
            for item in plano["divergentes"]:
                emit(f"  - {item}")
        else:
            emit("  - (nenhum)")
    return plano


def _validar_entrada_reconciliacao(
    entrada: Any, names: dict[str, str], manifest_path: Path
) -> tuple[list[dict], list[dict], dict[str, str]]:
    """Forma de uma entrada de reconciliação, ou erro nomeado.

    Entrada ``em-andamento`` é estado de interrupção, não dado
    confiável por fé: records, evidências e ``adopted_ids`` são
    reconferidos contra o disco e recalculados antes de concluir
    qualquer coisa (B2). Forma desconhecida falha fechada.
    """
    def recusar(motivo: str):
        raise RegistryCorrupted(
            "reconciliação recusada: manifest histórico "
            f"({manifest_path}) com entrada de reconciliação "
            f"inválida: {motivo}; nada foi alterado"
        )

    if not isinstance(entrada, dict):
        recusar("entrada não é um objeto")
    if entrada.get("status") not in ("em-andamento", "concluida"):
        recusar(f"status desconhecido {entrada.get('status')!r}")
    records = entrada.get("records")
    evidence = entrada.get("legacy_evidence")
    adopted_ids = entrada.get("adopted_ids")
    if not isinstance(records, list) or not isinstance(
        evidence, list
    ) or not isinstance(adopted_ids, list) or not all(
        isinstance(item, str) for item in adopted_ids
    ):
        recusar("records/legacy_evidence/adopted_ids sem a forma")
    origens = set()
    for record in records:
        if not isinstance(record, dict):
            recusar("record não é um objeto")
        origin = record.get("origin")
        destination = record.get("destination")
        sha256 = record.get("sha256")
        if (
            not isinstance(origin, str)
            or not origin
            or destination != f"{names['historico']}/{origin}"
            or not isinstance(sha256, str)
            or not _SHA256_RE.match(sha256)
            or not (
                record.get("id") is None
                or isinstance(record.get("id"), str)
            )
            or not (
                record.get("associated_id") is None
                or isinstance(record.get("associated_id"), str)
            )
        ):
            recusar(f"record inválido para origem {origin!r}")
        if origin in origens:
            recusar(f"origem duplicada {origin!r}")
        origens.add(origin)
    for item in evidence:
        if (
            not isinstance(item, dict)
            or not isinstance(item.get("origin"), str)
            or not item.get("origin")
            or not isinstance(item.get("sha256"), str)
            or not _SHA256_RE.match(item["sha256"])
        ):
            recusar("evidência declarada inválida")
    adopted = _adopted_ids(records)
    if set(adopted_ids) != set(adopted):
        recusar(
            "adopted_ids diverge dos IDs recalculados dos "
            f"records ({sorted(adopted_ids)} != "
            f"{sorted(adopted)})"
        )
    return records, evidence, adopted


def _conferir_pendencia_reconciliacao(
    root: Path,
    names: dict[str, str],
    manifest_path: Path,
    entrada: dict,
    registry: dict,
) -> dict:
    """Estado no disco de uma entrada em-andamento, só leitura.

    Cada janela de interrupção tem estado conferível: origem
    intacta sem destino (mover), origem e destino com o hash do
    manifest (remover a origem), só destino com o hash
    (concluído no disco, falta registrar). Destino divergente,
    origem alterada, não-regular/symlink, origem e destino
    ausentes e colisão com ID vigente falham fechados nomeando
    o item — concluir por cima de estado mudado fabricaria
    histórico.
    """
    records, evidence, adopted = _validar_entrada_reconciliacao(
        entrada, names, manifest_path
    )
    acoes = []
    for record in records:
        origin = resolve_contained(
            root, record["origin"], what="reconciliacao.origem"
        )
        destination = resolve_contained(
            root, record["destination"],
            what="reconciliacao.destino",
        )
        for path, rotulo in (
            (origin, "origem"),
            (destination, "destino"),
        ):
            if path.is_symlink() or (
                path.exists() and not path.is_file()
            ):
                raise RegistryCorrupted(
                    "reconciliação interrompida não concluível: "
                    f"{rotulo} {path} não é arquivo regular; "
                    "nada foi alterado — reconcilie o estado "
                    "por decisão registrada do projeto"
                )
        origem_hash = (
            hashlib.sha256(origin.read_bytes()).hexdigest()
            if origin.is_file()
            else None
        )
        destino_hash = (
            hashlib.sha256(destination.read_bytes()).hexdigest()
            if destination.is_file()
            else None
        )
        if origem_hash is not None and (
            origem_hash != record["sha256"]
        ):
            raise RegistryCorrupted(
                "reconciliação interrompida não concluível: "
                f"origem {record['origin']} mudou desde a "
                "interrupção (hash diverge do manifest); nada "
                "foi alterado — reconcilie o estado por "
                "decisão registrada do projeto"
            )
        if destino_hash is not None and (
            destino_hash != record["sha256"]
        ):
            raise RegistryCorrupted(
                "reconciliação interrompida não concluível: "
                f"destino {record['destination']} diverge do "
                "hash do manifest; nada foi alterado — "
                "reconcilie o estado por decisão registrada "
                "do projeto"
            )
        if origem_hash is None and destino_hash is None:
            raise RegistryCorrupted(
                "reconciliação interrompida não concluível: "
                f"{record['origin']} e {record['destination']} "
                "ausentes (conteúdo perdido desde a "
                "interrupção); nada foi alterado — restaure o "
                "conteúdo ou decida registrado o destino da "
                "numeração antes de alocar ID novo"
            )
        acoes.append(
            {
                "record": record,
                "mover": destino_hash is None,
                "remover_origem": origem_hash is not None,
            }
        )
    for item in evidence:
        path = resolve_contained(
            root, item["origin"], what="reconciliacao.evidencia"
        )
        if (
            path.is_symlink()
            or not path.is_file()
            or hashlib.sha256(path.read_bytes()).hexdigest()
            != item["sha256"]
        ):
            raise RegistryCorrupted(
                "reconciliação interrompida não concluível: "
                f"evidência declarada {item['origin']} ausente, "
                "não-regular ou com hash divergente do "
                "manifest; nada foi alterado — reconcilie o "
                "estado por decisão registrada do projeto"
            )
    for identifier, origin in sorted(adopted.items()):
        entry = registry["ids"].get(identifier)
        if entry is not None and not entry.get("historical"):
            raise RegistryCorrupted(
                "reconciliação interrompida não concluível: "
                f"{origin} ocuparia {identifier}, que já está "
                "no registro como vigente; colisão de "
                "numeração não se resolve por conclusão — "
                "decisão registrada do projeto antes de alocar "
                "ID novo; nada foi alterado"
            )
    return {
        "entrada": entrada,
        "records": records,
        "legacy_evidence": evidence,
        "adopted": adopted,
        "acoes": acoes,
    }


def _registrar_ids_reconciliados(
    registry: dict,
    adopted: dict[str, str],
    records: list[dict],
    names: dict[str, str],
) -> None:
    """IDs históricos com proveniência, sem edição manual."""
    by_origin = {record["origin"]: record for record in records}
    for identifier, origin in sorted(adopted.items()):
        id_type = (
            "SPEC"
            if "-SPEC-" in identifier
            else identifier.split("-", 1)[0]
        )
        destination = f"{names['historico']}/{origin}"
        note = (
            "legado reconciliado pós-instalação por cadence "
            f"reconciliar-legado: {origin} -> {destination}; "
            "numeração continua acima do maior reconciliado, "
            "sem reiniciar nem sobrepor"
        )
        if by_origin.get(origin, {}).get("legacy_trama"):
            note += (
                "; evidência de método legado TRAMA, conteúdo "
                "histórico não vigente sem decisão registrada "
                "do projeto"
            )
        entry = registry["ids"].get(identifier)
        if entry is None:
            registry["ids"][identifier] = {
                "type": id_type,
                "date": date.today().isoformat(),
                "provenance": note,
                "historical": True,
            }
        else:
            entry["historical"] = True
            if note not in entry.get("provenance", ""):
                entry["provenance"] = (
                    entry.get("provenance", "") + " | " + note
                ).strip(" |")


def _declarar_orientacao_reconciliacao(
    root: Path,
    names: dict[str, str],
    records: list[dict],
    evidence: list[dict],
) -> None:
    orientacao = resolve_contained(
        root, names["orientacao"], what="registros.orientacao"
    )
    if orientacao.is_file() and not orientacao.is_symlink():
        current = orientacao.read_text(encoding="utf-8")
        if "Reconciliação de legado pós-instalação" not in current:
            adotados = ", ".join(
                f"`{record['origin']}`" for record in records
            ) or "nenhum arquivo"
            evidencias = ", ".join(
                f"`{item['origin']}`" for item in evidence
            ) or "nenhuma"
            orientacao.write_text(
                current.rstrip("\n")
                + "\n\n## Reconciliação de legado "
                "pós-instalação\n\n"
                "Legado não adotado na instalação foi "
                "reconciliado pelo comando oficial "
                "`cadence reconciliar-legado` "
                "(decisão registrada). Adotados para o histórico "
                f"(`{names['historico']}`): {adotados}. "
                "Evidência declarada sem movimentação: "
                f"{evidencias}. Numeração continuada acima "
                "do maior reconciliado; conteúdo legado não "
                "é vigente sem decisão registrada deste "
                "projeto.\n",
                encoding="utf-8",
            )


def _concluir_pendencias_reconciliacao(
    root: Path,
    names: dict[str, str],
    manifest: dict,
    manifest_path: Path,
    registry: dict,
    ids_path: Path,
    *,
    dry_run: bool,
) -> list[dict]:
    """Conclui entradas em-andamento antes de qualquer no-op (B2).

    Valida todas as pendências contra o disco antes de mutar
    qualquer uma; ``dry_run`` só declara. Aplicando: move o que
    falta conferindo hash, registra ``adopted_ids`` como
    histórico, declara na orientação e só então marca a entrada
    ``concluida`` — interrupção durante a própria conclusão
    volta para cá na reexecução, em qualquer janela.
    """
    pendentes = [
        entrada
        for entrada in manifest.get("reconciliacoes") or []
        if isinstance(entrada, dict)
        and entrada.get("status") == "em-andamento"
    ]
    if not pendentes:
        return []
    conferidas = [
        _conferir_pendencia_reconciliacao(
            root, names, manifest_path, entrada, registry
        )
        for entrada in pendentes
    ]
    if dry_run:
        return conferidas
    for conferida in conferidas:
        for acao in conferida["acoes"]:
            record = acao["record"]
            origin = resolve_contained(
                root, record["origin"],
                what="reconciliacao.origem",
            )
            destination = resolve_contained(
                root, record["destination"],
                what="reconciliacao.destino",
            )
            if acao["mover"]:
                destination.parent.mkdir(
                    parents=True, exist_ok=True
                )
                _copy_no_symlink(origin, destination)
                digest = hashlib.sha256(
                    destination.read_bytes()
                ).hexdigest()
                if digest != record["sha256"]:
                    raise RegistryCorrupted(
                        "reconciliação interrompida: hash "
                        f"divergente ao mover {record['origin']} "
                        f"para {record['destination']}; origem "
                        "preservada e manifest em em-andamento "
                        "nomeia o estado"
                    )
            if acao["remover_origem"]:
                origin.unlink()
        _registrar_ids_reconciliados(
            registry, conferida["adopted"],
            conferida["records"], names,
        )
    write_json_atomic(
        ids_path, registry, sort_keys=True, prefix=".ids.json."
    )
    for conferida in conferidas:
        _declarar_orientacao_reconciliacao(
            root, names, conferida["records"],
            conferida["legacy_evidence"],
        )
        conferida["entrada"]["status"] = "concluida"
        conferida["entrada"]["recuperacao"] = (
            "entrada em-andamento de execução interrompida "
            "concluída na reexecução de cadence "
            "reconciliar-legado, com destino e hash conferidos "
            "e adopted_ids registrados como histórico"
        )
    write_json_atomic(
        manifest_path, manifest, sort_keys=True,
        prefix=".manifest.",
    )
    return conferidas


def verificar_sem_pendencia_reconciliacao(root: Path) -> None:
    """Bloqueia alocação com reconciliação/adoção interrompida.

    Manifest com entrada ``em-andamento`` (ou adoção do init em
    ``adocao-em-andamento``) significa numeração legada ainda
    não registrada: alocar por cima sobreporia o ID legado —
    o caso B2 devolvia EPC-001 com EPC-006 já no histórico.
    Sem manifest, nada a bloquear; manifest ilegível ou com
    forma desconhecida falha fechado nomeando o reparo.
    """
    names = layout_names()
    manifest_path = root.resolve() / names["manifest_historico"]
    if not manifest_path.exists() and not (
        manifest_path.is_symlink()
    ):
        return
    if manifest_path.is_symlink() or not manifest_path.is_file():
        raise RegistryCorrupted(
            "alocação recusada: manifest histórico não é "
            f"arquivo regular em {manifest_path}; reconcilie "
            "a instalação antes de alocar ID novo"
        )
    manifest = _schema.loads_json_no_duplicates(
        manifest_path.read_text(encoding="utf-8"),
        RegistryCorrupted,
        rotulo="manifest histórico",
        path=manifest_path,
    )
    if not isinstance(manifest, dict) or manifest.get(
        "version"
    ) != 1:
        raise RegistryCorrupted(
            "alocação recusada: manifest histórico com forma "
            f"desconhecida ({manifest_path}); reconcilie a "
            "instalação antes de alocar ID novo"
        )
    if manifest.get("status") != "concluida":
        raise RegistryCorrupted(
            "alocação recusada: manifest histórico em "
            f"{manifest.get('status')!r} ({manifest_path}) — "
            "adoção interrompida com numeração legada ainda "
            "não registrada; reconcilie a instalação antes de "
            "alocar ID novo"
        )
    reconciliacoes = manifest.get("reconciliacoes") or []
    if not isinstance(reconciliacoes, list) or any(
        not isinstance(entrada, dict)
        or entrada.get("status")
        not in ("em-andamento", "concluida")
        for entrada in reconciliacoes
    ):
        raise RegistryCorrupted(
            "alocação recusada: manifest histórico com "
            f"reconciliações em forma desconhecida "
            f"({manifest_path}); reconcilie a instalação "
            "antes de alocar ID novo"
        )
    if any(
        entrada.get("status") == "em-andamento"
        for entrada in reconciliacoes
    ):
        raise RegistryCorrupted(
            "alocação recusada: reconciliação de legado "
            "interrompida (entrada em-andamento no manifest "
            f"{manifest_path}) com numeração legada ainda não "
            "registrada; rode cadence reconciliar-legado "
            "para concluir antes de alocar ID novo"
        )


def reconciliar_legado(
    target: Path, *, dry_run: bool = False, emit=None
) -> dict[str, Any]:
    """Reconcilia legado não adotado em instalação existente.

    Comando oficial pós-instalação (EPC-007, FTR-003-EPC007): o
    caso de campo foi instalação que adotou 0 registros com legado
    TRAMA em ``.agents/`` (EPC até 006) e nenhum caminho automático
    — a saída proposta era mover arquivos e editar ``ids.json`` à
    mão, reprovada pelo Product Owner. Aqui a mesma varredura da
    primeira instalação roda sobre a instalação vigente, com
    escopo seguro: registro vigente já contabilizado nunca é
    movido, colisão com ID vigente falha fechada, evidência já
    declarada no manifest não é redeclarada e orientação/perfis
    gerados não viram evidência. Adotado vai para
    ``registros.historico`` preservando o caminho de origem, com
    manifest (origem, destino, hash), proveniência no registro de
    IDs como histórico e numeração continuada acima do maior
    adotado — sem edição manual de ``ids.json`` e sem sobrepor ID.
    ``--dry-run`` declara o plano e não escreve nada, nem o
    arquivo de trava do registro; sem legado novo é no-op
    declarado e idempotente.

    Entrada ``em-andamento`` de execução interrompida é concluída
    antes de qualquer no-op ou varredura nova (B2): destino e
    hash conferidos janela a janela, ``adopted_ids`` registrados
    como histórico e só então a entrada vira ``concluida``;
    estado mudado desde a interrupção falha fechado nomeando o
    item. Enquanto houver pendência, ``id alloc`` também recusa.
    """
    names = layout_names()
    root = target.resolve()
    if target.is_symlink() or not root.is_dir():
        raise RegistryCorrupted(
            f"reconciliação recusada: alvo {target} não é um "
            "diretório de instalação existente; nada foi alterado"
        )
    lock_path = resolve_contained(root, names["lock"], what="lock")
    if lock_path.is_symlink() or not lock_path.is_file():
        raise RegistryCorrupted(
            "reconciliação recusada: cadence.lock ausente em "
            f"{lock_path}; reconciliação é pós-instalação — rode "
            "cadence init antes; nada foi alterado"
        )
    lock = load_lock(lock_path)
    versao = lock.get("pacote_version")
    if versao != PACKAGE_VERSION and (
        versao not in MIGRATION_SUPPORTED_FROM
    ):
        raise RegistryCorrupted(
            f"reconciliação recusada: versão instalada {versao!r} "
            "desconhecida; atualize com cadence migrate antes de "
            "reconciliar; nada foi alterado"
        )
    instancia = resolve_contained(
        root, names["instancia"], what="roots.instancia"
    )
    if instancia.is_symlink() or not instancia.is_dir():
        raise RegistryCorrupted(
            f"reconciliação recusada: instancia/ ausente em "
            f"{instancia}; nada foi alterado"
        )
    ids_path = resolve_contained(root, names["ids"], what="registros.ids")
    if ids_path.is_symlink() or not ids_path.is_file():
        raise RegistryCorrupted(
            f"reconciliação recusada: registros.ids ausente em "
            f"{ids_path}; nada foi alterado"
        )
    manifest_path = resolve_contained(
        root, names["manifest_historico"],
        what="registros.manifest_historico",
    )
    if manifest_path.is_symlink() or (
        manifest_path.exists() and not manifest_path.is_file()
    ):
        raise RegistryCorrupted(
            "reconciliação recusada: manifest histórico não é "
            f"arquivo regular em {manifest_path}; nada foi alterado"
        )
    manifest = None
    if manifest_path.is_file():
        manifest = _schema.loads_json_no_duplicates(
            manifest_path.read_text(encoding="utf-8"),
            RegistryCorrupted,
            rotulo="manifest histórico",
            path=manifest_path,
        )
        if (
            not isinstance(manifest, dict)
            or manifest.get("version") != 1
            or manifest.get("status") != "concluida"
        ):
            raise RegistryCorrupted(
                "reconciliação recusada: manifest histórico sem "
                "adoção concluída correspondente "
                f"({manifest_path}); reconcilie o estado da "
                "instalação antes; nada foi alterado"
            )
        reconciliacoes = manifest.get("reconciliacoes") or []
        if not isinstance(reconciliacoes, list):
            raise RegistryCorrupted(
                "reconciliação recusada: manifest histórico com "
                f"reconciliações em forma desconhecida "
                f"({manifest_path}); nada foi alterado"
            )
        for entrada in reconciliacoes:
            _validar_entrada_reconciliacao(
                entrada, names, manifest_path
            )
    ja_declarados = set()
    if manifest:
        for item in manifest.get("records") or []:
            if isinstance(item, dict) and item.get("origin"):
                ja_declarados.add(item["origin"])
        legacy = manifest.get("legacy_trama") or {}
        for item in legacy.get("evidence_not_moved") or []:
            if isinstance(item, dict) and item.get("origin"):
                ja_declarados.add(item["origin"])
        for reconciliacao in manifest.get("reconciliacoes") or []:
            # Só entrada concluída declara: origem de entrada
            # em-andamento não é "já declarada" para virar no-op
            # (B2) — ela é concluída antes da varredura.
            if reconciliacao.get("status") != "concluida":
                continue
            for chave in ("records", "legacy_evidence"):
                for item in reconciliacao.get(chave) or []:
                    if isinstance(item, dict) and item.get("origin"):
                        ja_declarados.add(item["origin"])
    lock_file = ids_path.parent / ("." + ids_path.name + ".lock")
    # Dry-run não escreve nada, nem cria o arquivo de trava do
    # registro: plano é leitura; a trava só serializa aplicação.
    trava = (
        contextlib.nullcontext()
        if dry_run
        else _ids.registry_lock(lock_file)
    )
    with trava:
        registry = load_registry(ids_path)
        concluidas = []
        if manifest is not None:
            concluidas = _concluir_pendencias_reconciliacao(
                root, names, manifest, manifest_path, registry,
                ids_path, dry_run=dry_run,
            )
            if concluidas and not dry_run:
                # Origens concluídas agora são declaradas: a
                # varredura nova não as redescobre.
                for conferida in concluidas:
                    for record in conferida["records"]:
                        ja_declarados.add(record["origin"])
                    for item in conferida["legacy_evidence"]:
                        ja_declarados.add(item["origin"])
        if concluidas and dry_run:
            # Plano de conclusão é o plano: varrer legado novo
            # sobre estado ainda interrompido declararia plano
            # que a aplicação não executaria nesta ordem.
            linhas = [
                "reconciliar-legado: plano em "
                f"{root} (concluir {len(concluidas)} "
                "reconciliação(ões) interrompida(s) "
                "em-andamento antes de qualquer no-op)"
            ]
            for conferida in concluidas:
                for acao in conferida["acoes"]:
                    record = acao["record"]
                    linhas.append(
                        "reconciliar-legado:   concluir "
                        f"{record['origin']} -> "
                        f"{record['destination']} "
                        f"(sha256 {record['sha256']})"
                    )
                if conferida["adopted"]:
                    linhas.append(
                        "reconciliar-legado:   IDs históricos "
                        "a registrar com proveniência: "
                        + ", ".join(
                            sorted(conferida["adopted"])
                        )
                    )
            plano = {
                "records": [],
                "legacy_evidence": [],
                "adopted_ids": sorted(
                    identifier
                    for conferida in concluidas
                    for identifier in conferida["adopted"]
                ),
                "concluidas_apos_interrupcao": len(concluidas),
                "dry_run": True,
                "noop": False,
                "aplicado": False,
                "linhas": linhas,
            }
            if emit is not None:
                for linha in linhas:
                    emit(linha)
            return plano
        scan = _scan_preexisting(
            root,
            names,
            registry["ids"],
            reconciliar=True,
            ja_declarados=frozenset(ja_declarados),
        )
        records = scan["records"]
        evidence = [
            item
            for item in scan["legacy_evidence"]
            if item["origin"] not in ja_declarados
        ]
        adopted = _adopted_ids(records)
        for identifier, origin in sorted(adopted.items()):
            entry = registry["ids"].get(identifier)
            if entry is not None and not entry.get("historical"):
                raise RegistryCorrupted(
                    "reconciliação recusada: "
                    f"{origin} ocuparia {identifier}, que já está "
                    "no registro como vigente; colisão de "
                    "numeração não se resolve por adoção — "
                    "decisão registrada do projeto antes de "
                    "alocar ID novo; nada foi alterado"
                )
        calibration = _calibration(registry["ids"], records, evidence)
        linhas = []
        if concluidas:
            linhas.append(
                "reconciliar-legado: "
                f"{len(concluidas)} reconciliação(ões) "
                "interrompida(s) concluída(s) antes da "
                "varredura (destino/hash conferidos e "
                "adopted_ids registrados como histórico)"
            )
        linhas.append(
            f"reconciliar-legado: plano em {root} "
            f"({len(records)} registro(s) a adotar como histórico, "
            f"{len(evidence)} evidência(s) a declarar sem mover)"
        )
        for record in records:
            linhas.append(
                "reconciliar-legado:   adotar "
                f"{record['origin']} -> {record['destination']} "
                f"(sha256 {record['sha256']})"
            )
        for item in evidence:
            linhas.append(
                "reconciliar-legado:   evidência declarada sem "
                f"mover: {item['origin']} (sha256 {item['sha256']})"
            )
        if adopted:
            linhas.append(
                "reconciliar-legado:   IDs históricos a registrar "
                "com proveniência: " + ", ".join(sorted(adopted))
                + f"; próximo Épico alocável "
                f"{calibration['next_epic']}, sem sobrepor o legado"
            )
        plano = {
            "records": records,
            "legacy_evidence": evidence,
            "adopted_ids": sorted(adopted),
            "calibration": calibration,
            "concluidas_apos_interrupcao": len(concluidas),
            "dry_run": dry_run,
            "noop": not records and not evidence and not concluidas,
            "aplicado": bool(concluidas),
            "linhas": linhas,
        }
        if emit is not None:
            for linha in linhas:
                emit(linha)
        if dry_run or (not records and not evidence):
            return plano
        if manifest is None:
            manifest = {
                "version": 1,
                "status": "concluida",
                "generated_by": "cadence init",
                "date": date.today().isoformat(),
                "records": [],
                "legacy_trama": {
                    "detected": False,
                    "term": "TRAMA",
                    "scope": LEGACY_TRAMA_SCOPE,
                    "adopted_files": [],
                    "evidence_not_moved": [],
                },
            }
        entrada = {
            "date": date.today().isoformat(),
            "generated_by": "cadence reconciliar-legado",
            "status": "em-andamento",
            "proveniencia": (
                "reconciliação oficial pós-instalação "
                "(decisão registrada): legado não adotado na "
                "instalação, adotado como histórico com manifest, "
                "hash e proveniência, numeração continuada sem "
                "sobrepor e sem edição manual de registros.ids"
            ),
            "records": records,
            "legacy_evidence": evidence,
            "adopted_ids": sorted(adopted),
            "calibration": calibration,
        }
        manifest.setdefault("reconciliacoes", []).append(entrada)
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        write_json_atomic(
            manifest_path, manifest, sort_keys=True,
            prefix=".manifest.",
        )
        for record in records:
            origin = resolve_contained(
                root, record["origin"], what="reconciliacao.origem"
            )
            destination = resolve_contained(
                root, record["destination"],
                what="reconciliacao.destino",
            )
            destination.parent.mkdir(parents=True, exist_ok=True)
            _copy_no_symlink(origin, destination)
            digest = hashlib.sha256(
                destination.read_bytes()
            ).hexdigest()
            if digest != record["sha256"]:
                raise RegistryCorrupted(
                    "reconciliação interrompida: hash divergente "
                    f"ao mover {record['origin']} para "
                    f"{record['destination']}; origem preservada "
                    "e manifest em em-andamento nomeia o estado"
                )
            origin.unlink()
        _registrar_ids_reconciliados(
            registry, adopted, records, names
        )
        write_json_atomic(
            ids_path, registry, sort_keys=True, prefix=".ids.json."
        )
        _declarar_orientacao_reconciliacao(
            root, names, records, evidence
        )
        entrada["status"] = "concluida"
        write_json_atomic(
            manifest_path, manifest, sort_keys=True,
            prefix=".manifest.",
        )
        plano["aplicado"] = True
        return plano


# --- Sondagem de legado (decisão registrada, v1.4.0) ---
#
# Comando novo ``cadence sondar-legado``: diagnóstico de
# cenário, somente leitura, antes da instalação (sem lock,
# sem instancia/, sem registro) e depois dela. Reutiliza a
# mesma varredura da adoção/reconciliação
# (_scan_preexisting) e a mesma calibração (_calibration) —
# sondar não é um segundo critério, é o retrato do critério
# vigente sobre o alvo como ele está. Distinção declarada:
# sondagem diagnostica o cenário (famílias, formatos,
# classificação, conflitos, próximos IDs, hook) sem plano de
# escrita; ``--dry-run`` de init/migrate/reconciliar-legado
# declara o plano de execução de um comando que escreveria.
# Conflito que a adoção recusaria (RegistryCorrupted da
# varredura, lock/registro/manifest ilegível, colisão com
# vigente) é capturado e relatado como conflito no relatório,
# com exit diferente de zero na CLI, sem tocar em nada —
# sondar nunca escreve, nem arquivo de trava.

def _hook_sem_declaracao(git: bool, declaracao: str) -> dict:
    """Declaração de hook ausente/não legível, sem presumir."""
    return {
        "git": git,
        "hooks_path": None,
        "declaracao": declaracao,
    }


def _hook_config_texto(root: Path):
    """(texto, declaração) de ``.git/config``, só leitura."""
    git = root / ".git"
    if git.is_symlink() or not git.exists():
        return None, _hook_sem_declaracao(
            False,
            "sem .git no alvo: hook de pré-commit não "
            "aplicável neste diretório",
        )
    config = git / "config"
    if not git.is_dir() or config.is_symlink() or (
        not config.is_file()
    ):
        return None, _hook_sem_declaracao(
            True,
            ".git/config ausente ou não regular: "
            "core.hooksPath não declarado",
        )
    try:
        return config.read_text(encoding="utf-8"), None
    except (OSError, UnicodeDecodeError) as exc:
        return None, _hook_sem_declaracao(
            True, f".git/config ilegível: {exc}"
        )


def _hook_sondagem(root: Path) -> dict:
    """``core.hooksPath`` de ``.git/config``; ausência declarada."""
    text, declaracao = _hook_config_texto(root)
    if text is None:
        return declaracao
    section = None
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("[") and "]" in stripped:
            section = stripped[1:stripped.index("]")].strip()
            continue
        if section != "core" or "=" not in stripped:
            continue
        key, _, value = stripped.partition("=")
        if key.strip().lower() == "hookspath":
            hooks_path = value.strip().strip('"')
            return {
                "git": True,
                "hooks_path": hooks_path,
                "declaracao": (
                    f"core.hooksPath = {hooks_path!r} "
                    "em .git/config"
                ),
            }
    return _hook_sem_declaracao(
        True,
        "core.hooksPath ausente em .git/config "
        "(vale o diretório de hooks padrão do Git)",
    )


_FORMATOS_ID = (
    (r"^SPEC-\d+-EPC\d+", "SPEC-NNN-EPCNNN (Spec legada)"),
    (r"^EPC-\d+-SPEC-\d+", "EPC-NNN-SPEC-NNN"),
    (
        r"^(Handoff|Walkthrough)-\d+-FTR\d+",
        "Handoff/Walkthrough-NNN-FTRNNN (contador por Feature)",
    ),
    (
        r"^(Handoff|Walkthrough)-\d+-FTR-\d+",
        "Handoff/Walkthrough-NNN-FTR-NNN[-EPCNNN]",
    ),
    (r"^Evidence-\d+-FTR\d+", "Evidence-NNN-FTRNNN"),
    (r"^Evidence-\d+-FTR-\d+", "Evidence-NNN-FTR-NNN[-EPCNNN]"),
    (r"^TM-\d+", "TM-NNN (threat model, sem ID registrável)"),
    (r"^ADR-\d{4,}", "ADR-NNNN (quatro dígitos ou mais)"),
    (r"^ADR-\d+", "ADR-NNN"),
    (r"^FTR-\d+-EPC\d+", "FTR-NNN-EPCNNN"),
    (r"^DEC-\d+-EPC\d+", "DEC-NNN-EPCNNN"),
    (r"^EPC-\d+", "EPC-NNN"),
    (
        r"^(FTR|DEC|SPEC)-\d+",
        "ID nu (escopo pela pasta ou pelo campo)",
    ),
)


def _formato_registro(record: dict) -> str:
    """Formato de ID afirmado no nome do registro sondado."""
    name = Path(record["origin"]).name
    for pattern, rotulo in _FORMATOS_ID:
        if re.match(pattern, name):
            return rotulo
    return "sem ID no nome (documento ou anexo)"


def _contagens(valores) -> dict:
    """Contagens por valor, ordenadas por chave."""
    counts: dict[str, int] = {}
    for valor in valores:
        counts[valor] = counts.get(valor, 0) + 1
    return dict(sorted(counts.items()))


def _proximos_ids(calibration: dict) -> dict:
    """Próximo ID alocável por escopo, da calibração vigente."""
    proximos = {
        "EPC": calibration["next_epic"],
        "ADR": calibration["next_adr"],
    }
    for key, highest in calibration["highest_by_scope"].items():
        if "@" not in key:
            continue
        tipo, escopo = key.split("@", 1)
        epic = escopo.split()[0]
        numero = highest + 1
        proximos[key] = (
            f"{epic}-SPEC-{numero:03d}"
            if tipo == "SPEC"
            else f"{tipo}-{numero:03d}-EPC{epic[4:]}"
        )
    return dict(sorted(proximos.items()))


def _origens_declaradas(items) -> set:
    """Origens de uma lista de itens de manifest, se houver."""
    return {
        item["origin"]
        for item in items or []
        if isinstance(item, dict) and item.get("origin")
    }


def _ja_declarados_manifest(manifest) -> set:
    """Origens já declaradas no manifest histórico, se houver."""
    if not isinstance(manifest, dict):
        return set()
    declarados = _origens_declaradas(manifest.get("records"))
    legacy = manifest.get("legacy_trama") or {}
    declarados |= _origens_declaradas(
        legacy.get("evidence_not_moved")
    )
    for reconciliacao in manifest.get("reconciliacoes") or []:
        if not isinstance(reconciliacao, dict):
            continue
        if reconciliacao.get("status") != "concluida":
            continue
        for chave in ("records", "legacy_evidence"):
            declarados |= _origens_declaradas(
                reconciliacao.get(chave)
            )
    return declarados


def _candidatos_residuo(root, names) -> list:
    """Arquivos do escopo varrido, sem seguir symlink de pasta."""
    historico = names["historico"]
    candidates = []
    if root.is_dir() and not root.is_symlink():
        candidates.extend(
            path.name
            for path in sorted(root.iterdir())
            if _is_markdown(path.name)
        )
    for base_relative in (
        names["registros"], names["docs"], AGENTS_LEGACY_ROOT
    ):
        base = root / base_relative
        if base.is_symlink() or not base.is_dir():
            continue
        for dirpath, dirnames, filenames in os.walk(base):
            current = Path(dirpath)
            dirnames[:] = [
                dirname
                for dirname in sorted(dirnames)
                if not (current / dirname).is_symlink()
                and (current / dirname).relative_to(
                    root
                ).as_posix() != historico
            ]
            candidates.extend(
                (current / filename).relative_to(root).as_posix()
                for filename in sorted(filenames)
            )
    return sorted(set(candidates))


def _residuo_sondagem(root, names, accounted, registry_ids):
    """(fora de escopo, já registrados) no escopo varrido.

    Residual da classificação: arquivo que a varredura não
    adotaria nem declararia é fora do escopo de adoção;
    arquivo cujo ID já está no registro é vigente
    contabilizado, nunca fora nem movido. Histórico e
    instância gerada ficam fora da enumeração.
    """
    fora = []
    ja_registrados = []
    historico = names["historico"]
    for relative in _candidatos_residuo(root, names):
        if relative in accounted or relative == historico or (
            relative.startswith(historico + "/")
        ):
            continue
        under_evidences = any(
            part.lower() in ("evidences", "evidencias")
            for part in relative.split("/")[:-1]
        )
        try:
            identity = _record_identity(
                Path(relative).name,
                evidence_scope=under_evidences,
            )
        except RegistryCorrupted:
            identity = None
        if identity is not None and identity[0] in registry_ids:
            ja_registrados.append(relative)
        else:
            fora.append(relative)
    return fora, ja_registrados


def _sondagem_lock(root, names, conflitos):
    """(instalado, versão) do lock, se legível."""
    lock_path = root / names["lock"]
    if lock_path.is_symlink():
        conflitos.append(
            f"cadence.lock é symlink em {lock_path}: "
            "instalação não declarada como íntegra"
        )
        return False, None
    if not lock_path.is_file():
        return False, None
    try:
        return True, load_lock(lock_path).get("pacote_version")
    except RegistryCorrupted as exc:
        conflitos.append(f"cadence.lock ilegível: {exc}")
        return True, None


def _sondagem_registro(root, names, conflitos) -> dict:
    """IDs registrados, se o registro existir e for legível."""
    ids_path = root / names["ids"]
    if ids_path.is_symlink():
        conflitos.append(
            f"registro de IDs é symlink em {ids_path}"
        )
        return {}
    if not ids_path.is_file():
        return {}
    try:
        return load_registry(ids_path)["ids"]
    except RegistryCorrupted as exc:
        conflitos.append(f"registro de IDs ilegível: {exc}")
        return {}


def _sondagem_manifest(root, names, conflitos) -> set:
    """Origens já declaradas no manifest, se legível."""
    manifest_path = root / names["manifest_historico"]
    if manifest_path.is_symlink() or not manifest_path.is_file():
        return set()
    try:
        manifest = _schema.loads_json_no_duplicates(
            manifest_path.read_text(encoding="utf-8"),
            RegistryCorrupted,
            rotulo="manifest histórico",
            path=manifest_path,
        )
    except (RegistryCorrupted, OSError,
            UnicodeDecodeError) as exc:
        conflitos.append(f"manifest histórico ilegível: {exc}")
        return set()
    return _ja_declarados_manifest(manifest)


def _sondagem_estado(root, names, conflitos):
    """(instalado, versão, registry_ids, ja_declarados)."""
    instalado, versao = _sondagem_lock(root, names, conflitos)
    registry_ids = _sondagem_registro(root, names, conflitos)
    ja_declarados = _sondagem_manifest(root, names, conflitos)
    return instalado, versao, registry_ids, ja_declarados


def _sondagem_varredura(root, names, estado, conflitos):
    """(records, evidence, perfis) da varredura vigente."""
    instalado, _versao, registry_ids, ja_declarados = estado
    if conflitos:
        return [], [], []
    try:
        scan = _scan_preexisting(
            root,
            names,
            registry_ids,
            reconciliar=instalado,
            ja_declarados=frozenset(ja_declarados),
        )
    except RegistryCorrupted as exc:
        conflitos.append(str(exc))
        return [], [], []
    evidence = [
        item
        for item in scan["legacy_evidence"]
        if item["origin"] not in ja_declarados
    ]
    return scan["records"], evidence, scan["perfis_preexistentes"]


def _sondagem_colisoes(adopted, registry_ids, conflitos):
    """Colisão de adotado com ID vigente vira conflito relatado."""
    for identifier, origin in sorted(adopted.items()):
        entry = registry_ids.get(identifier)
        if entry is not None and not entry.get("historical"):
            conflitos.append(
                f"{origin} ocuparia {identifier}, que já está "
                "no registro como vigente; colisão de "
                "numeração não se resolve por adoção"
            )


def _sondagem_contabilizados(names, records, evidence, perfis):
    """Origens já classificadas ou geradas, fora do residual."""
    return (
        {record["origin"] for record in records}
        | {item["origin"] for item in evidence}
        | {item["origin"] for item in perfis}
        | {
            names["ids"],
            names["manifest_historico"],
            names["orientacao"],
            names["lock"],
        }
        | set(_perfil_legacy_paths(names))
        | {
            names[perfil["layout_key"]]
            for perfil in PERFIS_IMPOSTOS
        }
    )


def _sondagem_classificacao(records, evidence):
    """Listas estruturadas de adotado/declarado do relatório."""
    adotado = [
        {
            "origem": record["origin"],
            "destino": record["destination"],
            "id": record["id"],
            "id_associado": record["associated_id"],
            "familia": record["kind"],
            "legado_trama": record["legacy_trama"],
        }
        for record in records
    ]
    declarado = [
        {"origem": item["origin"], "motivo": item["reason"]}
        for item in evidence
    ]
    return adotado, declarado


def sondar_legado(target: Path) -> dict:
    """Diagnóstico somente leitura do legado no alvo.

    Funciona antes da instalação (sem lock) e depois dela, sem
    escrever nada. Devolve o relatório estruturado (métricas
    de campo em ``metricas`` e nas listas por classificação);
    conflito que a adoção/reconciliação recusaria aparece em
    ``conflitos`` em vez de exceção, para a CLI relatar e sair
    com código diferente de zero sem tocar no alvo.
    """
    names = layout_names()
    conflitos: list[str] = []
    root = target.resolve()
    if target.is_symlink() or not root.is_dir():
        conflitos.append(
            f"alvo {target} não é um diretório sondável; "
            "nada foi alterado"
        )
    estado = (
        _sondagem_estado(root, names, conflitos)
        if root.is_dir()
        else (False, None, {}, set())
    )
    instalado, versao, registry_ids, _declarados = estado
    records, evidence, perfis = (
        _sondagem_varredura(root, names, estado, conflitos)
        if root.is_dir()
        else ([], [], [])
    )
    adopted = _adopted_ids(records)
    _sondagem_colisoes(adopted, registry_ids, conflitos)
    calibration = _calibration(registry_ids, records, evidence)
    accounted = _sondagem_contabilizados(
        names, records, evidence, perfis
    )
    fora, ja_registrados = (
        _residuo_sondagem(root, names, accounted, registry_ids)
        if root.is_dir()
        else ([], [])
    )
    historico = (
        _historico_content(root, names) if root.is_dir() else []
    )
    adotado, declarado = _sondagem_classificacao(
        records, evidence
    )
    relatorio = {
        "alvo": str(root),
        "instalado": instalado,
        "versao_instalada": versao,
        "pacote_ferramenta": PACKAGE_VERSION,
        "familias": _contagens(
            record["kind"] for record in records
        ),
        "formatos_id": _contagens(
            _formato_registro(record) for record in records
        ),
        "seria_adotado": adotado,
        "seria_declarado": declarado,
        "fora_de_escopo": fora,
        "ja_registrados": ja_registrados,
        "historico_existente": historico,
        "perfis_preexistentes": perfis,
        "ids_adotados": sorted(adopted),
        "calibracao": calibration,
        "proximos_ids": _proximos_ids(calibration),
        "hook": _hook_sondagem(root),
        "sinais_integracao": (
            _integration_signals(root) if root.is_dir() else []
        ),
        "conflitos": conflitos,
        "metricas": {
            "seria_adotado": len(records),
            "seria_declarado": len(evidence),
            "fora_de_escopo": len(fora),
            "ja_registrados": len(ja_registrados),
            "historico_existente": len(historico),
            "conflitos": len(conflitos),
            "legado_trama_adotado": sum(
                1 for record in records if record["legacy_trama"]
            ),
        },
    }
    relatorio["linhas"] = _sondagem_linhas(relatorio)
    return relatorio


def _sondagem_cabecalho(relatorio: dict) -> list[str]:
    """Cabeçalho, famílias e formatos do relatório em texto."""
    estado = (
        f"instalado, pacote {relatorio['versao_instalada']}"
        if relatorio["instalado"]
        else "sem instalação (sem cadence.lock)"
    )
    return [
        "sondar-legado: diagnóstico somente leitura em "
        f"{relatorio['alvo']} ({estado}; nenhum arquivo foi "
        "alterado)",
        "sondagem x dry-run: sondagem diagnostica o cenário "
        "antes ou depois da instalação, sem plano de escrita; "
        "--dry-run declara o plano de execução de um comando "
        "que escreveria (init, migrate, reconciliar-legado)",
        "famílias encontradas: "
        + (
            ", ".join(
                f"{familia}={total}"
                for familia, total in relatorio["familias"].items()
            )
            or "nenhuma"
        ),
        "formatos de ID: "
        + (
            ", ".join(
                f"{formato}={total}"
                for formato, total in relatorio[
                    "formatos_id"
                ].items()
            )
            or "nenhum"
        ),
    ]


def _sondagem_listas(relatorio: dict) -> list[str]:
    """Classificação com origens do relatório em texto."""
    linhas = [
        "seria adotado como histórico: "
        f"{len(relatorio['seria_adotado'])} registro(s)"
    ]
    for item in relatorio["seria_adotado"]:
        identidade = (
            item["id"] or item["id_associado"] or item["familia"]
        )
        linhas.append(
            f"  adotar {item['origem']} -> {item['destino']} "
            f"({identidade})"
        )
    linhas.append(
        "seria declarado sem mover: "
        f"{len(relatorio['seria_declarado'])} evidência(s)"
    )
    linhas.extend(
        f"  declarar {item['origem']}"
        for item in relatorio["seria_declarado"]
    )
    linhas.append(
        "fora do escopo de adoção (não seria adotado nem "
        f"declarado): {len(relatorio['fora_de_escopo'])} "
        "arquivo(s)"
    )
    linhas.extend(
        f"  fora {origem}" for origem in relatorio["fora_de_escopo"]
    )
    return linhas


def _sondagem_fechamento(relatorio: dict) -> list[str]:
    """Próximos IDs, hook, sinais e conflitos em texto."""
    linhas = [
        "já registrados/vigentes não movidos: "
        f"{len(relatorio['ja_registrados'])}; histórico já "
        f"existente: {len(relatorio['historico_existente'])} "
        "arquivo(s)",
        "próximos IDs por escopo: "
        + ", ".join(
            f"{escopo}={proximo}"
            for escopo, proximo in relatorio[
                "proximos_ids"
            ].items()
        ),
        f"hook: {relatorio['hook']['declaracao']}",
        "sinais de integração local: "
        + (", ".join(relatorio["sinais_integracao"]) or "nenhum"),
    ]
    if relatorio["conflitos"]:
        linhas.extend(
            f"CONFLITO: {conflito}"
            for conflito in relatorio["conflitos"]
        )
        linhas.append(
            "sondar-legado: conflito relatado sem tocar em "
            "nada; reconcilie o cenário antes de instalar ou "
            "reconciliar"
        )
    else:
        linhas.append(
            "conflitos: nenhum; próximo passo: ler este "
            "relatório e, havendo legado, reconciliar com "
            "reconciliar-legado --dry-run e depois sem "
            "--dry-run (ou init, se ainda não instalado)"
        )
    return linhas


def _sondagem_linhas(relatorio: dict) -> list[str]:
    """Relatório da sondagem em texto, uma afirmação por linha."""
    return (
        _sondagem_cabecalho(relatorio)
        + _sondagem_listas(relatorio)
        + _sondagem_fechamento(relatorio)
    )


def aceitar_nucleo(
    target: Path, perfil_nome: str, decisao: str
) -> dict[str, Any]:
    """Registra no lock a exceção do Operador ao núcleo de um perfil.

    Mecanismo declarado da mudança legítima do núcleo por decisão
    registrada do Operador do projeto cliente (decisão registrada):
    o aceite é específico e não reutilizável — a decisão precisa
    estar registrada em ``registros.ids``, existir como arquivo
    nomeado pelo próprio ID em ``registros.decisoes`` com campo ID
    idêntico, Status Accepted, Decisor nomeando o Operador e linha
    explícita com o perfil e o SHA-256 do núcleo aceito (o hash do
    núcleo preenchido atual); citar decisão de outro assunto,
    rejeitada ou alheia recusa. O perfil preenchido precisa manter
    a sequência de marcadores
    do original (exceção cobre o texto dos trechos do núcleo,
    nunca marcador apagado, trecho removido ou escrita fora da
    área local) e divergir de fato do núcleo original. Sem isso,
    recusa nomeada e lock intacto — agente não afrouxa a própria
    trava editando o lock à mão, porque o gate reconfere a
    decisão a cada execução.
    """
    names = layout_names()
    perfil = PERFIL_POR_NOME.get(perfil_nome)
    if perfil is None:
        raise RegistryCorrupted(
            f"perfil desconhecido: {perfil_nome!r} (esperado um de "
            + ", ".join(sorted(PERFIL_POR_NOME))
            + ")"
        )
    root = target.resolve()
    lock_path = resolve_contained(root, names["lock"], what="lock")
    lock = load_lock(lock_path)
    entry = (lock.get("perfis") or {}).get(perfil_nome)
    if not isinstance(entry, dict):
        raise RegistryCorrupted(
            f"cadence.lock sem perfis.{perfil_nome}: rode cadence "
            "sync e cadence init antes de registrar exceção"
        )
    ids = resolve_contained(root, names["ids"], what="registros.ids")
    registry = _base.load_registry(ids)
    original_path = resolve_contained(
        root,
        f"{names['instancia']}/templates/{perfil['template']}",
        what="roots.instancia",
    )
    if original_path.is_symlink() or not original_path.is_file():
        raise RegistryCorrupted(
            f"template original do perfil {perfil_nome} ausente "
            f"na instância: {original_path}; lock intacto"
        )
    destino = resolve_contained(
        root,
        names[perfil["layout_key"]],
        what=f"registros.{perfil['layout_key']}",
    )
    if destino.is_symlink() or not destino.is_file():
        legacy = target.resolve() / (
            _schema.perfil_caminho_legado_traduzido(
                perfil, names[perfil["layout_key"]]
            )
        )
        if legacy.is_file() and not legacy.is_symlink():
            raise RegistryCorrupted(
                f"perfil {perfil_nome} presente só no nome "
                f"legado traduzido {legacy}; rode cadence "
                "migrate ou cadence init para renomear ao nome "
                f"canônico {destino} antes do aceite; "
                "lock intacto"
            )
        raise RegistryCorrupted(
            f"perfil {perfil_nome} ausente em {destino}; "
            "lock intacto"
        )
    try:
        original_text = original_path.read_text(encoding="utf-8")
        preenchido_text = destino.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise RegistryCorrupted(
            f"perfil {perfil_nome} ilegível: {exc}; lock intacto"
        ) from exc
    original, original_errors = _schema.parse_perfil(original_text)
    if original_errors:
        raise RegistryCorrupted(
            f"template original do perfil {perfil_nome} inválido: "
            + "; ".join(original_errors)
            + "; lock intacto"
        )
    if _schema.perfil_nucleo_hash(original) != entry["nucleo_sha256"]:
        raise RegistryCorrupted(
            f"núcleo do template original de {perfil_nome} diverge "
            "do hash registrado no lock: regenere com cadence "
            "sync antes de registrar exceção; lock intacto"
        )
    preenchido, parse_errors = _schema.parse_perfil(preenchido_text)
    if parse_errors:
        raise RegistryCorrupted(
            f"perfil {perfil_nome} com marcadores inválidos: "
            + "; ".join(parse_errors)
            + "; lock intacto"
        )
    if _schema.perfil_marcadores(
        preenchido
    ) != _schema.perfil_marcadores(original):
        raise RegistryCorrupted(
            f"perfil {perfil_nome} com sequência de marcadores "
            "divergente do original: exceção cobre o texto dos "
            "trechos do núcleo, nunca marcador apagado ou trecho "
            "removido; lock intacto"
        )
    filled_hash = _schema.perfil_nucleo_hash(preenchido)
    if filled_hash == entry["nucleo_sha256"]:
        raise RegistryCorrupted(
            f"perfil {perfil_nome} sem divergência de núcleo: "
            "exceção desnecessária; lock intacto"
        )
    # Aceite específico conferido contra o hash atual: decisão de
    # outro assunto, rejeitada, alheia ou sem a linha com perfil e
    # este hash recusa, sem tocar o lock.
    reason = _schema.decisao_excecao_nucleo(
        root,
        names["decisoes"],
        decisao,
        perfil_nome,
        set(registry["ids"]),
        filled_hash,
    )
    if reason is not None:
        raise RegistryCorrupted(
            f"exceção do núcleo recusada: {reason}; lock intacto"
        )
    entry["excecao_operador"] = {
        "decisao": decisao,
        "nucleo_aceito_sha256": filled_hash,
    }
    write_json_atomic(
        lock_path, lock, sort_keys=True, prefix=".cadence.lock."
    )
    return entry["excecao_operador"]
