#!/usr/bin/env python3
"""CADENCE — ferramenta mínima (EPC-001, FTR-002 e FTR-003).

Subcomandos:

    cadence id alloc --type <TIPO> [--epic <EPC-NNN>] [--target <dir>]
                                   (ciclo ler-alocar-escrever sob
                                   trava exclusiva de arquivo)
    cadence init [--target <dir>]
    cadence migrate [--dry-run] [--target <dir>]
    cadence reconciliar-legado [--dry-run] [--target <dir>]
    cadence sondar-legado [--json] [--target <dir>]
    cadence uninstall [--confirmar] [--remover-registros]
                       [--remover-perfis-preenchidos]
                       [--dry-run] [--target <dir>]
    cadence sync [--check] [--target <dir>]
    cadence hook install|verify|uninstall [--target <repo>]
    cadence perfis aceitar-nucleo --perfil <nome> --decisao <DEC>
                                   [--target <projeto>]

Formato de ID (reset por Épico, padrão TRAMA — decisão registrada):

    EPC-NNN             Épico, sequência global, sem reset e sem sufixo.
    ADR-NNN             ADR, sequência global, sem reset e sem sufixo.
    EPC-NNN-SPEC-NNN    Uma Spec por Épico (a única); o Épico primeiro,
                        número sequencial dentro dele (001).
    FTR-NNN-EPCNNN      Feature, sequência recomeçada em 001 por Épico.
    DEC-NNN-EPCNNN      Decisão, sequência recomeçada em 001 por Épico.

``--epic`` é obrigatório para SPEC, FTR e DEC e ignorado para EPC e
ADR (que são globais). Alocar ADR reconcilia a numeração prévia fora
do registro (caminhos conhecidos de ADR legada e o diretório
canônico, varredura somente leitura): o próximo número fica acima
do maior ADR já existente em arquivo, sem registrar os legados, e
ambiguidade (mesmo número em dois arquivos, ou legado já registrado)
falha fechada sem escrever. O Épico tem de existir no registro antes de
alocar dentro dele. IDs da EPC-001 no formato global antigo
(``TIPO-NNN`` sem sufixo) são história congelada: continuam válidos,
mas nenhum ID novo nasce nesse formato — ver LEGACY_BARE_IDS.

``init`` é o instalador mínimo (FTR-006-EPC002, sub-decisão 4.3 da
decisão registrada): instala a estrutura completa dentro do projeto-alvo
a partir de ``pacote/``, sem clonar o repositório — ``instancia/``
(cópias byte a byte de ``pacote/metodo/`` e ``pacote/templates/``),
``cadence.lock``, o esqueleto de ``registros/`` com registro de IDs
vazio e válido e o contexto do projeto no caminho canônico
``registros.contexto``, ``registros.assinatura_codigo`` e
``registros.seguranca_conformidade`` do layout — os três perfis
impostos ``project-context``, ``code-signature`` e
``security-compliance``, sem opção de pular nenhum (FTR-004-EPC005),
criados do template para preenchimento só nas áreas locais e
preservados byte a byte nas reexecuções; nome de arquivo de
perfil é canônico e igual ao nome do perfil em qualquer
instalação, sem localização, e cópia ainda no nome legado
traduzido é renomeada pelo init idempotente preservando o
preenchimento (decisão registrada); o gate reprova perfil
ausente, placeholder, ``INCOMPLETO`` e núcleo alterado contra o
original somente leitura e o hash registrado no lock. Idempotente e
não destrutivo: reexecutar preserva registros e IDs do alvo;
conflito (instância editada, lock de outro estado do pacote,
registro corrompido) falha fechado sem escrita
parcial. Na primeira instalação, registros pré-existentes nos
caminhos conhecidos são adotados como histórico
(``registros.historico``, com manifest e proveniência) e a
numeração continua acima deles, sem reiniciar do 1 nem sobrepor
ID antigo (decisão registrada). Termo TRAMA em arquivo Markdown
pré-existente do escopo declarado (.md ou .markdown, extensão sem
distinção de caixa; raiz, ``registros/``, ``docs/`` e registros
identificáveis do método legado em ``.agents/``, em qualquer
componente do caminho ou no conteúdo, fora do histórico e da
instância gerada) é evidência imediata de método legado
(decisão registrada, decisão registrada): sob
``registros/`` e ``docs/`` o arquivo é adotado para o histórico
mesmo sem ID no nome e em ``.agents/`` o registro identificável
(ID canônico no nome, ou termo sob diretório de registros) é
adotado do mesmo modo; na raiz, no contexto canônico, na
orientação inicial pré-existente e em arquivo de integração de
``.agents/`` que não é registro identificável
sem lock ou manifest que prove geração a evidência é declarada
no manifest e na orientação sem mover o arquivo de entrada, e
campo ID afirmado nesses arquivos contabiliza como na raiz. A
instância gerada cita o TRAMA, fica fora do escopo e a
reexecução idempotente, com lock presente, não reclassifica
nada. ID fora do formato canônico em nome ou campo recusa a
instalação sem tocar nada; Handoff/Walkthrough na convenção do
contador por Feature (``Handoff-NNN-FTRNNN`` /
``Walkthrough-NNN-FTRNNN``, sem hífen no FTR) é forma canônica
na adoção e na reconciliação, ao lado da forma com hífen dos
registros vigentes (decisão registrada).
A orientação inicial gerada bifurca por integração local detectada
— usar os caminhos do CADENCE sem automação nova — ou, sem
integração, sugere automação n8n como adaptador opcional fora do
núcleo.
``migrate`` é a migração entre versões do pacote
(FTR-001-EPC005, decisão registrada), que resolve o limite declarado
fora da v1.0 na decisão registrada: detecta a versão instalada pelo
lock, declara o plano antes de escrever, migra só o salto
suportado e provado por fixture (1.0.0 -> 1.4.0,
1.1.0 -> 1.4.0, 1.1.1 -> 1.4.0, 1.2.0 -> 1.4.0,
1.3.0 -> 1.4.0, 1.3.1 -> 1.4.0 e 1.3.2 -> 1.4.0),
preserva byte a byte
registros, histórico,
contexto, perfis preenchidos e arquivos do adotante — só
``instancia/``, ``cadence.lock`` e a renomeação declarada de
perfil com nome legado traduzido ao nome canônico mudam, com
perfil ou pasta ausente criados e declarados —, falha
fechado sem tocar em nada em versão desconhecida ou maior, lock
divergente ou adulterado, gerado editado à mão e ambiguidade, e
restaura o estado anterior se falhar no meio. Mesma versão
íntegra é no-op de versão declarado (``instancia/`` e lock não
reescritos; o hook imperativo ainda é conferido e imposto ao
aplicar, e corrupção em repositório Git falha fechada);
``--dry-run`` declara o plano e não escreve; ``sync`` regenera
cópias geradas só da mesma versão, recusa lock de outra versão
nomeando o ``migrate`` e, rodando de dentro, não ratifica
ferramenta adulterada sem preflight contra o lock.
``sondar-legado`` é a sondagem de legado (decisão registrada):
diagnóstico somente leitura do cenário, antes da instalação
(sem lock) e depois dela, reutilizando a varredura e a
calibração da adoção/reconciliação — famílias e contagens,
formatos de ID, o que seria adotado, declarado ou fora de
escopo com origens, conflitos relatados sem tocar em nada
(exit diferente de zero), próximo ID por escopo e
``core.hooksPath`` declarado ou ausência declarada;
``--json`` emite o relatório estruturado (métricas de
campo). Sondagem não é ``--dry-run``: dry-run declara o
plano de execução de um comando que escreveria; sondagem
retrata o cenário para decidir — sequência: sondar, ler o
relatório, reconciliar (ou instalar).
``uninstall`` é a desinstalação completa (FTR-002-EPC005,
decisão registrada), que resolve o outro limite declarado fora da
v1.0 na decisão registrada: sem ``--confirmar`` só declara o
inventário exato — remover, preservar, divergente e já ausente,
com o destino de cada um dos três perfis impostos
(``project-context``, ``code-signature`` e
``security-compliance``: original/gerado instalado e cópia
preenchida) — e nada é apagado. Com ``--confirmar`` remove os
gerados da ``instancia/``, o ``cadence.lock`` e o hook local com
a configuração local dele, preservando por padrão registros,
histórico, contexto e as cópias preenchidas dos três perfis;
remover registros ou as cópias preenchidas só pelas opções
explícitas e nomeadas ``--remover-registros`` e
``--remover-perfis-preenchidos``, separadas uma da outra e
declaradas no inventário. Divergente — gerado editado à mão,
extra, symlink, lock divergente — é preservado e nomeado no
relatório final, sem apagar nada fora da contenção do alvo;
configuração global e hooks de terceiros intactos. Reexecução
sobre alvo desinstalado é no-op declarado e reinstalar com
``init`` sobre registros preservados continua a numeração.
``id alloc --target`` aloca no registro do projeto-alvo instalado.
``sync`` regenera a instância e reescreve o lock; ``sync --check``
é o verificador executável dos princípios 1, 2 e 9 (FTR-007-EPC002):
verifica a instância e o hash do pacote contra o lock e, além disso,
compara diretamente o espelho instância × pacote
(``instancia/metodo/`` × ``pacote/metodo/`` e
``instancia/templates/`` × ``pacote/templates/``), nomeando o arquivo
divergente e os dois caminhos. O espelho dos papéis do core-team
(``.agents/core-team/*.md`` × ``.github/agents/*.md``) não vive aqui:
ele é governança deste repositório, não do instalador — um
``--target`` externo e um projeto consumidor não têm ``.agents/`` nem
``.github/``. Ele é verificado pelo grupo ``espelhos`` do gate
(``pacote/cadence/gate.py``).

``hook`` é o ciclo de vida do hook de pré-commit por repositório
(FTR-009-EPC002, princípio 10): ``install`` gera o hook canônico
versionado no repositório-alvo e ativa por configuração local
(``core.hooksPath``), nunca global; ``verify`` confere arquivo,
conteúdo, bit executável e configuração sem escrever nada;
``uninstall`` remove só o que é do CADENCE e preserva hook
divergente e hooks de terceiros. Conflito falha fechado nomeando o
que já existia. O hook é controle procedural e contornável; a
autoridade do controle é o gate no CI. Nenhum comando daqui ativa enforcement de
harness de agente.

Este arquivo é só o orquestrador (AUD-04, Frente 2c): CLI,
subcomandos, mensagens, exit codes e reexports dos nomes que a
ferramenta já expunha. Cada responsabilidade vive num submódulo
coeso ao lado deste arquivo — ``_cadence_base.py`` (exceção,
versão do pacote, wrappers sobre a fonte única e nomes de
layout), ``_cadence_ids.py`` (alocação de IDs e trava do
registro), ``_cadence_install.py`` (instalação, lock e
verificação de sync) e ``_cadence_hook.py`` (hook de pré-commit
por repositório). O schema de IDs/registro/layout e as
primitivas de IO/caminho/hash têm fonte única em ``_schema.py``
e ``_primitivas.py`` (AUD-04, Frente 2a), consumidos pela base.
Stdlib apenas.
Caminhos vêm do registro único de layout (pacote/metodo/layout.json, princípio 3):
os nomes lógicos usados são ``registros.ids``,
``registros.contexto``, ``registros.assinatura_codigo``,
``registros.seguranca_conformidade`` e as pastas de
``registros``, ``roots.metodo``, ``roots.templates``,
``roots.instancia``, ``roots.registros``, ``roots.hooks`` e
``lock`` — nenhum caminho é
escrito à mão fora do layout, exceto a âncora de bootstrap do próprio
layout (ver LAYOUT_RELATIVE). Todo caminho derivado do layout é
resolvido (``..`` e symlinks) e contido na raiz antes de qualquer
leitura destrutiva ou escrita (ver ``resolve_contained``): um layout
que aponte para fora da raiz é tratado como corrompido.

Exit codes:
    0 — sucesso (``sync --check`` sem divergência).
    1 — erro de execução: registro ou lock corrompido, fonte ausente,
        ou divergência encontrada por ``sync --check``.
    2 — erro de uso (argumentos inválidos).
"""

import argparse
import importlib.util
import json
import os as os  # reexport intencional: testes acessam cadence.os
import sys
import time as time  # reexport intencional: testes acessam cadence.time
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


_cadence_base = _load_sibling("_cadence_base")
_cadence_ids = _load_sibling("_cadence_ids")
_cadence_install = _load_sibling("_cadence_install")
_cadence_hook = _load_sibling("_cadence_hook")

_schema = _cadence_base.schema
_primitivas = _cadence_base.primitivas

# Reexports (AUD-04, Frente 2c): quem importava da ferramenta
# continua importando daqui, com a mesma identidade de objeto dos
# submódulos — em particular RegistryCorrupted, a mesma classe que
# os submódulos levantam e que os comandos abaixo capturam.
VALID_TYPES = _cadence_base.VALID_TYPES
ID_PATTERN = _cadence_base.ID_PATTERN
SPEC_EPIC_PATTERN = _cadence_base.SPEC_EPIC_PATTERN
EPIC_PATTERN = _cadence_base.EPIC_PATTERN
REGISTRY_VERSION = _cadence_base.REGISTRY_VERSION
LEGACY_BARE_IDS = _cadence_base.LEGACY_BARE_IDS
LEGACY_EPIC_NUM = _cadence_base.LEGACY_EPIC_NUM
LAYOUT_RELATIVE = _cadence_base.LAYOUT_RELATIVE
parse_id = _cadence_base.parse_id
repo_root = _cadence_base.repo_root
replace_with_retry = _cadence_base.replace_with_retry
write_json_atomic = _cadence_base.write_json_atomic
normalize_line_endings = _cadence_base.normalize_line_endings
hash_file = _cadence_base.hash_file
has_symlink_component = _cadence_base.has_symlink_component
_has_symlink_component = has_symlink_component
PACKAGE_VERSION = _cadence_base.PACKAGE_VERSION
MIGRATION_SUPPORTED_FROM = _cadence_base.MIGRATION_SUPPORTED_FROM
RegistryCorrupted = _cadence_base.RegistryCorrupted
load_layout = _cadence_base.load_layout
resolve_contained = _cadence_base.resolve_contained
ids_path = _cadence_base.ids_path
load_registry = _cadence_base.load_registry
write_registry_atomic = _cadence_base.write_registry_atomic
layout_names = _cadence_base.layout_names
_epic_numbers = _cadence_ids._epic_numbers
allocate = _cadence_ids.allocate
legacy_adr_floor = _cadence_ids.legacy_adr_floor
normalize_epic = _cadence_ids.normalize_epic
registry_lock = _cadence_ids.registry_lock
tree_files = _cadence_install.tree_files
package_files = _cadence_install.package_files
package_hash = _cadence_install.package_hash
build_lock = _cadence_install.build_lock
load_lock = _cadence_install.load_lock
_copy_no_symlink = _cadence_install._copy_no_symlink
install = _cadence_install.install
aceitar_nucleo = _cadence_install.aceitar_nucleo
perfis_lock = _cadence_install.perfis_lock
PERFIS_IMPOSTOS = _cadence_base.PERFIS_IMPOSTOS
mirror_divergences = _cadence_install.mirror_divergences
check_sync = _cadence_install.check_sync
migrate = _cadence_install.migrate
migration_plan = _cadence_install.migration_plan
uninstall = _cadence_install.uninstall
reconciliar_legado = _cadence_install.reconciliar_legado
sondar_legado = _cadence_install.sondar_legado
verificar_sem_pendencia_reconciliacao = (
    _cadence_install.verificar_sem_pendencia_reconciliacao
)
uninstall_plan = _cadence_install.uninstall_plan
hook_content = _cadence_hook.hook_content
hook_install = _cadence_hook.hook_install
hook_install_detalhado = _cadence_hook.hook_install_detalhado
hook_verify = _cadence_hook.hook_verify
hook_uninstall = _cadence_hook.hook_uninstall


def cmd_id_alloc(args: argparse.Namespace) -> int:
    root = resolve_target(args)
    if args.type in ("SPEC", "FTR", "DEC") and args.epic is None:
        print(
            f"cadence: erro: alocação de {args.type} exige --epic EPC-NNN",
            file=sys.stderr,
        )
        return 2
    epic_num = None
    epic_id = None
    if args.type in ("SPEC", "FTR", "DEC"):
        try:
            epic_id, epic_num = normalize_epic(args.epic)
        except ValueError as exc:
            print(f"cadence: erro: {exc}", file=sys.stderr)
            return 2
    # Para EPC e ADR, --epic é ignorado por completo: os dois tipos
    # são globais e a alocação não usa o Épico.
    try:
        if getattr(args, "target", None):
            # Alvo instalado: o layout vem da fonte (o alvo não tem
            # pacote/ próprio); o registro é o do projeto-alvo.
            path = resolve_contained(
                root, layout_names()["ids"], what="registros.ids"
            )
            if not path.is_file():
                raise RegistryCorrupted(
                    f"registro de IDs não encontrado em {path}: rode "
                    f"cadence init --target {root} antes de alocar"
                )
        else:
            path = ids_path(root)
        lock_path = path.parent / ("." + path.name + ".lock")
        with registry_lock(lock_path):
            # Reconciliação/adoção interrompida bloqueia a
            # alocação (B2): numeração legada ainda não
            # registrada seria sobreposta pelo ID novo.
            verificar_sem_pendencia_reconciliacao(root)
            registry = load_registry(path)
            if epic_id is not None and epic_id not in registry["ids"]:
                raise RegistryCorrupted(
                    f"Épico {epic_id} não registrado em {path}"
                )
            floor = 0
            provenance = None
            if args.type == "ADR":
                # Numeração prévia fora do registro (QA-06c): o
                # consumidor pode chegar com ADR-001..NNN à mão
                # (ex.: docs/adr/) sem ADR no registro; a varredura
                # somente leitura eleva o piso e a ambiguidade
                # falha fechada antes de qualquer escrita.
                floor, evidence = legacy_adr_floor(
                    root,
                    layout_names()["adrs"],
                    set(registry["ids"]),
                )
                if evidence is not None:
                    provenance = (
                        "alocado por cadence id alloc (numeração "
                        "prévia de ADR reconciliada: maior ADR fora "
                        f"do registro é ADR-{floor:03d} em {evidence})"
                    )
            new_id = allocate(
                registry,
                args.type,
                epic_num,
                floor=floor,
                provenance=provenance,
            )
            write_registry_atomic(path, registry)
    except RegistryCorrupted as exc:
        print(f"cadence: erro: {exc}", file=sys.stderr)
        return 1
    print(new_id)
    return 0


def resolve_target(args: argparse.Namespace) -> Path:
    """Destino da instalação: --target ou o repo onde a ferramenta está."""
    if getattr(args, "target", None):
        return Path(args.target).expanduser().resolve()
    return repo_root()


def cmd_init(args: argparse.Namespace) -> int:
    target = resolve_target(args)
    try:
        lock = install(target, scaffold=True)
    except RegistryCorrupted as exc:
        print(f"cadence: erro: {exc}", file=sys.stderr)
        return 1
    adocao = lock.get("_adocao", {})
    signals = adocao.get("integration_signals") or []
    legacy = adocao.get("legacy_trama") or {}
    legado = ""
    if legacy.get("detected"):
        legado = (
            "; método legado TRAMA detectado: "
            f"{len(legacy.get('adopted_files') or [])} arquivo(s) "
            "adotado(s) como histórico, "
            f"{len(legacy.get('evidence_not_moved') or [])} "
            "evidência(s) declarada(s) sem movimentação"
        )
    caminho = (
        "integração local detectada ("
        + ", ".join(signals)
        + "): orientação de usar os caminhos do CADENCE sem "
        "automação nova"
        if signals
        else "sem integração local detectada: orientação sugere "
        "automação n8n opcional fora do núcleo"
    )
    preexistentes = adocao.get("perfis_preexistentes") or []
    perfis_msg = (
        "três perfis impostos instalados (project-context, "
        "code-signature, security-compliance): preenchimento "
        "obrigatório só nas áreas locais; o gate reprova até "
        "preencher, sem INCOMPLETO nem placeholder"
    )
    if preexistentes:
        perfis_msg += (
            "; perfil pré-existente sem prova de geração "
            "preservado e declarado: "
            + ", ".join(item["perfil"] for item in preexistentes)
        )
    renomeados = adocao.get("perfis_renomeados") or []
    if renomeados:
        perfis_msg += (
            "; perfil com nome legado traduzido renomeado ao "
            "nome canônico preservando o preenchimento: "
            + ", ".join(
                f"{item['de']} -> {item['para']}"
                for item in renomeados
            )
        )
    reinstalacao = (
        "; reinstalação sobre registros preservados da "
        "desinstalação: registros, histórico, perfis preenchidos "
        "e numeração preservados, sem adoção nova"
        if adocao.get("reinstalacao")
        else ""
    )
    hook_info = adocao.get("hook") or {}
    if hook_info.get("instalado"):
        hook_msg = "; hook de pré-commit imperativo instalado"
        if hook_info.get("substituicoes"):
            detalhes = []
            for item in hook_info["substituicoes"]:
                if item.get("tipo") == "core.hooksPath":
                    detalhes.append(
                        "core.hooksPath apontava para "
                        f"{item.get('apontava_para')!r}"
                    )
                else:
                    detalhes.append(str(item.get("tipo")))
            hook_msg += (
                f" com {len(hook_info['substituicoes'])} "
                "substituição(ões) de conflito legado "
                f"registrada(s) em {hook_info.get('registro')} "
                f"({'; '.join(detalhes)})"
            )
        if hook_info.get("recuperadas"):
            hook_msg += (
                f"; {hook_info['recuperadas']} intenção(ões) "
                "em-andamento concluída(s) na reexecução"
            )
    else:
        hook_msg = (
            "; hook de pré-commit não instalado neste alvo "
            f"({hook_info.get('motivo')}); instale na raiz do "
            "repositório com cadence hook install"
        )
    proximo = (
        "; próximo passo determinístico: leia a entrada "
        f"única em {layout_names()['orientacao']} e execute "
        "a sequência pós-instalação a partir do passo 1, "
        "na ordem"
    )
    print(
        f"init: instancia gerada em {target} "
        f"({len(lock['files'])} arquivos, pacote {lock['pacote_version']}); "
        "estrutura de registros pronta; "
        + perfis_msg
        + "; "
        f"{adocao.get('records', 0)} registro(s) pré-existente(s) "
        "adotado(s) como histórico com numeração continuada"
        + reinstalacao
        + legado
        + hook_msg
        + "; ferramenta instalada em "
        + layout_names()["ferramenta_instalada"]
        + " (autossuficiente, sem pasta externa)"
        + "; "
        + caminho
        + proximo
    )
    return 0


def cmd_sync(args: argparse.Namespace) -> int:
    target = resolve_target(args)
    try:
        if args.check:
            divergences = check_sync(target)
            if divergences:
                for item in divergences:
                    print(
                        f"cadence: erro: sync --check (princípios 1, 2 e 9): {item}",
                        file=sys.stderr,
                    )
                return 1
            print(
                "sync --check: ok (princípios 1, 2 e 9 — cópias "
                "geradas, hashes e lock conferidos)"
            )
            return 0
        lock = install(target)
    except RegistryCorrupted as exc:
        print(f"cadence: erro: {exc}", file=sys.stderr)
        return 1
    print(
        f"sync: instancia sincronizada em {target} "
        f"({len(lock['files'])} arquivos, pacote {lock['pacote_version']})"
    )
    return 0


def cmd_migrate(args: argparse.Namespace) -> int:
    target = resolve_target(args)
    try:
        plano = migrate(target, dry_run=args.dry_run, emit=print)
    except RegistryCorrupted as exc:
        print(f"cadence: erro: {exc}", file=sys.stderr)
        return 1
    if plano["dry_run"] and plano["noop"]:
        print(
            "migrate: dry-run — plano declarado acima, "
            "nenhum arquivo foi alterado (no-op de versão; ao "
            "aplicar, o hook imperativo ainda é conferido e "
            "imposto)"
        )
    elif plano["noop"]:
        print(
            f"migrate: no-op de versão declarado em {target} "
            f"(pacote {plano['para']}, instancia/ e lock não "
            "reescritos; hook imperativo conferido acima)"
        )
    elif plano["dry_run"]:
        print(
            "migrate: dry-run — plano declarado acima, "
            "nenhum arquivo foi alterado"
        )
    else:
        print(
            f"migrate: instalação migrada em {target} "
            f"({plano['de']} -> {plano['para']}); registros, "
            "histórico, perfis preenchidos, orientação inicial "
            "existente e arquivos do projeto preservados byte a "
            "byte; confira com sync --check e o gate; próximo "
            "passo determinístico: leia a entrada única e a "
            "sequência pós-instalação no Método instalado "
            "(§ 8.10 e § 8.11) e execute a partir do passo 1, "
            "na ordem"
        )
    return 0

def cmd_reconciliar_legado(args: argparse.Namespace) -> int:
    target = resolve_target(args)
    try:
        plano = reconciliar_legado(
            target, dry_run=args.dry_run, emit=print
        )
    except RegistryCorrupted as exc:
        print(f"cadence: erro: {exc}", file=sys.stderr)
        return 1
    if plano["dry_run"]:
        print(
            "reconciliar-legado: dry-run — plano declarado acima, "
            "nenhum arquivo foi alterado"
        )
    elif plano["noop"]:
        print(
            f"reconciliar-legado: no-op declarado em {target} "
            "(nenhum legado não adotado no escopo; numeração "
            "vigente intacta)"
        )
    else:
        concluidas = plano.get("concluidas_apos_interrupcao") or 0
        extra = (
            f"{concluidas} reconciliação(ões) interrompida(s) "
            "concluída(s) e "
            if concluidas
            else ""
        )
        print(
            f"reconciliar-legado: {extra}"
            f"{len(plano['records'])} "
            "registro(s) adotado(s) como histórico e "
            f"{len(plano['legacy_evidence'])} evidência(s) "
            f"declarada(s) em {target}; IDs históricos com "
            "proveniência no registro, numeração continuada sem "
            "sobrepor; confira com sync --check e o gate antes "
            "de alocar ID novo"
        )
    return 0


def cmd_sondar_legado(args: argparse.Namespace) -> int:
    """Sondagem somente leitura: diagnóstico, nunca plano.

    Sondagem x dry-run (decisão registrada): a sondagem retrata o
    cenário — famílias, formatos, classificação, conflitos,
    próximos IDs e hook — antes da instalação (sem lock) e
    depois dela, sem escrever nada; ``--dry-run`` declara o
    plano de execução de um comando que escreveria. Conflito
    relatado sai com código 1, também em ``--json``.
    """
    target = resolve_target(args)
    relatorio = sondar_legado(target)
    if args.json:
        estruturado = {
            chave: valor
            for chave, valor in relatorio.items()
            if chave != "linhas"
        }
        print(
            json.dumps(
                estruturado,
                ensure_ascii=False,
                indent=2,
                sort_keys=True,
            )
        )
    else:
        for linha in relatorio["linhas"]:
            print(linha)
    return 1 if relatorio["conflitos"] else 0


def cmd_uninstall(args: argparse.Namespace) -> int:
    target = resolve_target(args)
    if args.dry_run and args.confirmar:
        print(
            "cadence: erro: --dry-run e --confirmar são "
            "excludentes: sem --confirmar o uninstall só declara "
            "o inventário e nada é removido",
            file=sys.stderr,
        )
        return 2
    try:
        plano = uninstall(
            target,
            confirmar=args.confirmar,
            remover_registros=args.remover_registros,
            remover_perfis_preenchidos=(
                args.remover_perfis_preenchidos
            ),
            emit=print,
        )
    except RegistryCorrupted as exc:
        print(f"cadence: erro: {exc}", file=sys.stderr)
        return 1
    if plano["noop"]:
        print(
            f"uninstall: no-op declarado em {target} "
            "(nada instalado a remover; preservados nomeados "
            "acima intactos)"
        )
        return 0
    if not args.confirmar:
        print(
            "uninstall: inventário declarado acima e nada foi "
            "removido — confira remover, preservar e divergentes "
            "e confirme explicitamente com --confirmar"
        )
        return 0
    if plano["divergentes"]:
        print(
            "cadence: erro: uninstall parcial em "
            f"{target}: itens conformes removidos e resíduo "
            "divergente preservado e nomeado no relatório "
            "acima; reconcilie o divergente e reexecute",
            file=sys.stderr,
        )
        return 1
    print(
        f"uninstall: desinstalação completa em {target}; "
        "preservados nomeados no relatório acima intactos"
    )
    return 0


def cmd_hook_install(args: argparse.Namespace) -> int:
    target = resolve_target(args)
    try:
        relatorio = hook_install_detalhado(target)
    except RegistryCorrupted as exc:
        print(f"cadence: erro: {exc}", file=sys.stderr)
        return 1
    substituicoes = relatorio["substituicoes"]
    extra = ""
    if substituicoes:
        detalhes = []
        for item in substituicoes:
            if item["tipo"] == "core.hooksPath":
                detalhes.append(
                    "core.hooksPath apontava para "
                    f"{item['apontava_para']!r}"
                )
            else:
                detalhes.append(item["tipo"])
        extra = (
            "; conflito legado substituído imperativamente ("
            + "; ".join(detalhes)
            + f"), registro em {relatorio['registro']}"
        )
    if relatorio.get("recuperadas"):
        extra += (
            f"; {relatorio['recuperadas']} intenção(ões) "
            "em-andamento concluída(s) na reexecução, registro "
            f"em {relatorio['registro']}"
        )
    print(
        f"hook install: {relatorio['hook_file']} gerado e "
        f"core.hooksPath local configurado em {target} "
        "(configuração global intacta)" + extra
    )
    return 0


def cmd_hook_verify(args: argparse.Namespace) -> int:
    target = resolve_target(args)
    divergences = hook_verify(target)
    if divergences:
        for item in divergences:
            print(
                f"cadence: erro: hook verify: {item}",
                file=sys.stderr,
            )
        return 1
    print("hook verify: ok")
    return 0


def cmd_hook_uninstall(args: argparse.Namespace) -> int:
    target = resolve_target(args)
    try:
        removed = hook_uninstall(target)
    except RegistryCorrupted as exc:
        print(f"cadence: erro: {exc}", file=sys.stderr)
        return 1
    if removed:
        print(
            "hook uninstall: removido "
            + ", ".join(removed)
            + f" de {target}"
        )
    else:
        print(f"hook uninstall: nada a remover em {target}")
    return 0


def cmd_perfis_aceitar_nucleo(args: argparse.Namespace) -> int:
    target = resolve_target(args)
    try:
        excecao = aceitar_nucleo(target, args.perfil, args.decisao)
    except RegistryCorrupted as exc:
        print(f"cadence: erro: {exc}", file=sys.stderr)
        return 1
    print(
        f"perfis aceitar-nucleo: exceção do Operador registrada "
        f"no lock para {args.perfil} pela decisão "
        f"{excecao['decisao']} (núcleo aceito "
        f"{excecao['nucleo_aceito_sha256']}); o gate reconfere a "
        "decisão registrada a cada execução"
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cadence",
        description="Ferramenta do CADENCE (EPC-001, FTR-002 e FTR-003).",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    id_parser = subparsers.add_parser("id", help="alocação de IDs")
    id_subparsers = id_parser.add_subparsers(dest="id_command", required=True)
    alloc_parser = id_subparsers.add_parser(
        "alloc", help="aloca o próximo ID do tipo informado"
    )
    alloc_parser.add_argument(
        "--type",
        required=True,
        choices=VALID_TYPES,
        help="tipo do ID: EPC, SPEC, FTR, ADR ou DEC",
    )
    alloc_parser.add_argument(
        "--target",
        default=None,
        help="projeto-alvo instalado onde alocar (padrão: o repo "
        "onde a ferramenta está)",
    )
    alloc_parser.add_argument(
        "--epic",
        default=None,
        help="Épico do ID (EPC-NNN ou EPCNNN); obrigatório para "
        "SPEC, FTR e DEC, ignorado para EPC e ADR (globais)",
    )
    alloc_parser.set_defaults(func=cmd_id_alloc)

    init_parser = subparsers.add_parser(
        "init",
        help="instala a estrutura no projeto-alvo (instancia/, "
        "cadence.lock e esqueleto de registros), idempotente",
    )
    init_parser.add_argument(
        "--target",
        default=None,
        help="diretório de destino (padrão: o repo onde a ferramenta está)",
    )
    init_parser.set_defaults(func=cmd_init)

    migrate_parser = subparsers.add_parser(
        "migrate",
        help="migra instalação existente entre versões do pacote "
        "(saltos suportados 1.0.0 -> 1.4.0, 1.1.0 -> 1.4.0, "
        "1.1.1 -> 1.4.0, 1.2.0 -> 1.4.0, 1.3.0 -> 1.4.0, "
        "1.3.1 -> 1.4.0 e 1.3.2 -> 1.4.0), "
        "com plano declarado "
        "antes de escrever, preservação byte a byte do projeto, "
        "fail-closed em divergência e reversibilidade em falha",
    )
    migrate_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="declara o plano de migração sem alterar arquivo algum",
    )
    migrate_parser.add_argument(
        "--target",
        default=None,
        help="projeto-alvo instalado (padrão: o repo onde a "
        "ferramenta está)",
    )
    migrate_parser.set_defaults(func=cmd_migrate)

    reconciliar_parser = subparsers.add_parser(
        "reconciliar-legado",
        help="reconcilia legado não adotado em instalação "
        "existente: histórico com manifest e proveniência, "
        "numeração continuada sem sobrepor, fail-closed em "
        "colisão, sem edição manual do registro de IDs",
    )
    reconciliar_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="declara o plano de reconciliação sem alterar "
        "arquivo algum",
    )
    reconciliar_parser.add_argument(
        "--target",
        default=None,
        help="projeto-alvo instalado (padrão: o repo onde a "
        "ferramenta está)",
    )
    reconciliar_parser.set_defaults(func=cmd_reconciliar_legado)

    sondar_parser = subparsers.add_parser(
        "sondar-legado",
        description="Sondagem somente leitura do legado: "
        "diagnóstico de cenário antes da instalação, sem "
        "lock, e depois dela. Sondagem não é dry-run: "
        "dry-run declara o plano de execução de um comando "
        "que escreveria; sondagem retrata o cenário para "
        "decidir — sondar, ler o relatório, reconciliar.",
        help="sondagem somente leitura do legado: diagnóstico "
        "de cenário (famílias, formatos de ID, o que seria "
        "adotado/declarado/fora de escopo, conflitos, próximos "
        "IDs e hook), antes da instalação sem lock e depois "
        "dela, sem alterar nada; sondagem não é dry-run — "
        "dry-run declara o plano de execução de um comando "
        "que escreveria, sondagem retrata o cenário para "
        "decidir",
    )
    sondar_parser.add_argument(
        "--json",
        action="store_true",
        help="emite o relatório estruturado em JSON (métricas "
        "de campo), sem as linhas de texto",
    )
    sondar_parser.add_argument(
        "--target",
        default=None,
        help="projeto-alvo, instalado ou não (padrão: o repo "
        "onde a ferramenta está)",
    )
    sondar_parser.set_defaults(func=cmd_sondar_legado)

    uninstall_parser = subparsers.add_parser(
        "uninstall",
        help="desinstalação completa: inventário exato e, só com "
        "--confirmar, remoção de gerados, lock e hook local, "
        "preservando registros e cópias preenchidas dos três "
        "perfis impostos por padrão",
    )
    uninstall_parser.add_argument(
        "--confirmar",
        action="store_true",
        help="confirmação explícita da remoção declarada no "
        "inventário; sem ela, nada é removido",
    )
    uninstall_parser.add_argument(
        "--remover-registros",
        action="store_true",
        help="opção explícita e nomeada: remove também os "
        "registros (histórico, ids, orientação, manifest), sem "
        "arrastar as cópias preenchidas dos perfis impostos",
    )
    uninstall_parser.add_argument(
        "--remover-perfis-preenchidos",
        action="store_true",
        help="opção explícita e nomeada: remove também as "
        "cópias preenchidas de project-context, code-signature "
        "e security-compliance",
    )
    uninstall_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="só declara o inventário, sem remover nada "
        "(comportamento padrão sem --confirmar)",
    )
    uninstall_parser.add_argument(
        "--target",
        default=None,
        help="projeto-alvo instalado (padrão: o repo onde a "
        "ferramenta está)",
    )
    uninstall_parser.set_defaults(func=cmd_uninstall)


    perfis_parser = subparsers.add_parser(
        "perfis",
        help="perfis impostos: exceção registrada do Operador ao "
        "núcleo de um perfil",
    )
    perfis_subparsers = perfis_parser.add_subparsers(
        dest="perfis_command", required=True
    )
    aceitar_parser = perfis_subparsers.add_parser(
        "aceitar-nucleo",
        help="registra no lock a exceção do Operador ao núcleo "
        "divergente de um perfil, citando a decisão registrada "
        "do projeto cliente",
    )
    aceitar_parser.add_argument(
        "--perfil",
        required=True,
        choices=[perfil["nome"] for perfil in PERFIS_IMPOSTOS],
        help="perfil imposto: project-context, code-signature ou "
        "security-compliance",
    )
    aceitar_parser.add_argument(
        "--decisao",
        required=True,
        help="ID da decisão registrada do Operador "
        "(DEC-NNN-EPCNNN) que aceita o núcleo divergente",
    )
    aceitar_parser.add_argument(
        "--target",
        default=None,
        help="projeto-alvo instalado (padrão: o repo onde a "
        "ferramenta está)",
    )
    aceitar_parser.set_defaults(func=cmd_perfis_aceitar_nucleo)

    sync_parser = subparsers.add_parser(
        "sync", help="regenera instancia/ e o lock, ou verifica com --check"
    )
    sync_parser.add_argument(
        "--check",
        action="store_true",
        help="verifica instancia/ e pacote contra cadence.lock, sem alterar nada",
    )
    sync_parser.add_argument(
        "--target",
        default=None,
        help="diretório de destino (padrão: o repo onde a ferramenta está)",
    )
    sync_parser.set_defaults(func=cmd_sync)

    hook_parser = subparsers.add_parser(
        "hook",
        help="hook de pré-commit por repositório: install, verify "
        "e uninstall (configuração só local, nunca global)",
    )
    hook_subparsers = hook_parser.add_subparsers(
        dest="hook_command", required=True
    )
    for name, func, help_text in (
        (
            "install",
            cmd_hook_install,
            "gera o hook canônico no repositório-alvo e ativa por "
            "core.hooksPath local, idempotente",
        ),
        (
            "verify",
            cmd_hook_verify,
            "verifica arquivo, conteúdo, bit executável e "
            "configuração local do hook, sem alterar nada",
        ),
        (
            "uninstall",
            cmd_hook_uninstall,
            "remove só o hook do CADENCE e a configuração local "
            "dele, preservando hooks de terceiros",
        ),
    ):
        sub = hook_subparsers.add_parser(name, help=help_text)
        sub.add_argument(
            "--target",
            default=None,
            help="raiz do repositório-alvo (padrão: o repo onde a "
            "ferramenta está)",
        )
        sub.set_defaults(func=func)
    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)

if __name__ == "__main__":
    sys.exit(main())
