# Método CADENCE 1.0

**Versão:** 1.0
**Status:** vigente — método e templates congelados para a v1.0:
a versão lançada é identificável pela versão do pacote e pelos
hashes de `cadence.lock`; depois do congelamento, mudança só como
correção registrada em decisão, com fonte editada, instância
regenerada por `sync` e lock conferido, nunca edição silenciosa de
cópia gerada
**Fonte única das regras:** este documento. Os demais documentos do projeto são gerados a partir dele e nunca editados como segunda fonte.

## 1. O que é o CADENCE

O CADENCE é um sistema de gestão que governa entregas feitas com IA, do início do projeto até a mudança em produção, com aprovação, evidência e rastreabilidade aplicadas por código.

Ele é duas coisas ao mesmo tempo:

1. **Programa de governança, com fluxo de trabalho entre IAs.** O fluxo garante a devida contextualização para trabalho continuado e auditável: Handoff como ordem de trabalho, Walkthrough como evidência, ADR e decisões com evidência e decisor, um arquivo por registro, IDs alocados pela ferramenta, gate determinístico.
2. **Planejamento de projetos, com fluxo definido dentro dos Épicos.** Épico > Spec > Feature > Tarefa, com gate de fechamento do Épico pelo Operador travando o próximo Épico.

O CADENCE nasce do aprendizado com o TRAMA, método anterior do Operador. No TRAMA, boas intenções teóricas falharam na prática por causa da forma desordenada em que nasceram: fonte e cópia misturadas, caminhos escritos à mão em dezenas de lugares, registros compartilhados que colidiam em todo merge e regras que existiam só como texto. O CADENCE é reescrito do zero. As ideias essenciais são retomadas — entregas com aprovação, evidência e rastreabilidade — e a estrutura do TRAMA não é copiada. Nenhum arquivo do TRAMA é copiado sem revisão.

### Escopo

O CADENCE é utilizável em qualquer projeto, pessoal ou corporativo, sem o autor presente: os projetos do Operador são os primeiros consumidores, e projeto interno de empresa adota pelo instalador — não por clone do repositório. O instalador gera um programa totalmente agnóstico dentro do projeto adotante, sem nome de pessoa, empresa, consumidor ou plataforma específica no conjunto instalado. Nada de código interno sai do projeto por essa via, e nada do método é publicado centralmente para a empresa por esta adoção. O procedimento completo está na documentação de adoção do pacote.

### Operação agêntica

Um projeto com o CADENCE instalado passa a operar de maneira agêntica. Não há modo manual presumido: o trabalho é delegado a agentes, com Handoff como ordem de trabalho, Walkthrough como evidência e gate determinístico antes de qualquer aceite. A implantação segue o rito padrão da Tríade de implantação (§ 8): Initium, Terminus e Trivium enquadram o projeto, as Tríades de Agentes e de Segurança produzem os entregáveis por papel e o dimensionamento Pequeno/Médio/Grande é decidido pela Tríade com evidência.

### O CADENCE sugere o caminho; automação é adaptador opcional

O CADENCE é método e instalador utilizáveis em qualquer projeto, pessoal ou corporativo: ele sugere o caminho aos agentes — papéis, ordem de trabalho, registros e evidência esperada — sem focar em criar ou provar automação própria. Em ambiente corporativo, os sistemas locais já conversam e nenhuma automação nova é necessária. O instalador verifica sinais conhecidos de integração local entre agentes e sistemas no projeto-alvo e gera a orientação inicial em `registros.orientacao`: com integração, a orientação é usar os caminhos do CADENCE diretamente por ela, sem automação nova; sem integração, a orientação sugere automação com n8n como adaptador opcional fora do núcleo, reaproveitando os aprendizados registrados — quarentena fail-closed, contrato de transporte, permissões escopadas e revisão por agente distinto — sem instalar nem declarar provada automação alguma. O desenho completo está no documento de orientação aos agentes, em `roots.metodo`, e o contrato, no documento da fronteira de executor, também em `roots.metodo`. Automação nova de execução não é frente do núcleo: adaptador opcional, agnóstico de plataforma, sempre fora dele.

## 2. Papéis

| Papel | Responsabilidade |
|---|---|
| **Operador** | Dono do projeto e dos produtos. Product Owner (visão de negócio). Delega ao Coordenador. Só entra no fechamento de Épico — com a variável de poder entrar antes se julgar necessário. Operação remota (push, tag, release, publicação), exceção a regra e fechamento de Épico ficam com ele. Só ele mergeia. |
| **Coordenador** | Product Manager (visão de produto). Compreende a solicitação do Operador, traduz em termos técnicos e passa ao Arquiteto. Revisa e aprova Specs, ADRs e gates de Feature dentro do Épico. É o autor do Handoff de continuidade entre Features. |
| **Arquiteto** | Propõe Épico, Spec, Features, Tasks e roadmap. Escreve Spec, Handoff de planejamento e ADR por projeto. |
| **Executor** | Executa uma Feature ou Tarefa a partir de um Handoff, e entrega o trabalho em branch própria, com Walkthrough como evidência. |
| **Revisor** | Revisa a entrega do Executor. É sempre um agente distinto do Executor da mesma entrega. Revisão sem artefato próprio não conta: achado sem texto não existe. |

Regra de separação: quem executa nunca revisa o próprio entregável. Quem revisa produz artefato próprio de revisão, com veredito e evidência. Na implantação, os papéis do rito são os da Tríade (§ 8): Tyché, Kallista e Daedalus na Tríade de Agentes; Argos, Ordo e Themis na Tríade de Segurança — sem renomear os papéis de governança desta tabela.

**Papel é contrato, não agente de plataforma.** Cada papel — de governança ou da Tríade — é um contrato escrito e versionado no projeto cliente: este Método, a orientação aos agentes, a fronteira de executor e o template do papel, instalados na instância e conferidos pelo lock. Nenhum papel é um agente de plataforma, uma conta ou uma capacidade do harness: qualquer IA, em qualquer harness, **assume o papel atribuído pelo Handoff pela duração da tarefa** e o devolve ao entregar com Walkthrough. Sem Handoff que atribua o papel, ninguém o exerce por presunção; Handoff incompleto ou contraditório volta ao Coordenador. Quando o harness permite subagentes, o Coordenador faz **delegação a subagentes**, um Handoff por papel ou tarefa; quando não permite, a mesma IA faz **acumulação sequencial**: um papel por vez, troca de papel declarada e **registros separados** por papel, na ordem do rito. Nos dois casos, **revisão distinta é obrigatória**: quem executou nunca revisa o próprio entregável, e sem revisor distinto disponível o aceite para e aguarda o Operador — acumulação nunca vira autorrevisão. Adaptador de plataforma, quando existir, é opcional e fica fora do núcleo: ele só transporta a ordem e aponta para a entrada única (§ 8.10); o contrato continua sendo o papel escrito no projeto.

## 3. Princípios

Os 12 princípios abaixo são a fundação do CADENCE (ADR-0001). Cada um é uma regra vigente, com o comportamento operacional que a cumpre.

### Princípio 1 — Um autor por conteúdo

Cada conteúdo tem um único autor. Cópias são geradas pela ferramenta e não se editam.

Operacionalmente: a fonte de cada regra, template e documento vive em um só lugar. A instância e os projetos consumidores recebem cópias geradas pela ferramenta (`cadence init` e `cadence sync`). Nenhum consumidor edita cópias. Editar uma cópia é erro de processo. O verificador executável deste princípio é a conferência de fonte única: o `cadence sync --check` acusa cópia gerada divergente da fonte e o grupo `espelhos` do gate acusa espelho divergente do autor, ambos declarando o princípio 1 na evidência — sem segunda implementação da mesma conferência (o hash que os sustenta é o princípio 2).

### Princípio 2 — Cópias são verificadas por hash

`cadence sync --check` falha em qualquer divergência.

Operacionalmente: a ferramenta registra o hash da fonte no momento da geração da cópia. O comando `sync --check` compara o hash de cada cópia com o hash da fonte e retorna exit code diferente de zero em qualquer divergência. Cópia divergente quebra o CI. O reparo é `cadence sync`, que regenera as cópias a partir da fonte — nunca edição manual da cópia.

### Princípio 3 — Caminhos vêm de um único registro de layout

Documentos citam o nome lógico.

Operacionalmente: `pacote/metodo/layout.json` é a única fonte de caminhos do repositório. A ferramenta e os verificadores leem esse arquivo; documentos e verificadores citam o nome lógico (por exemplo, `registros.decisoes`), nunca o caminho escrito à mão. Mudança de layout exige um commit que toque fonte, template e teste juntos. O verificador de documentos falha se encontrar caminho literal fora do registro de layout.

### Princípio 4 — Templates são agnósticos, e isso é testado por código

Operacionalmente: os templates em `roots.templates` não contêm nenhum nome próprio de projeto, pessoa ou empresa — só papéis (Operador, Coordenador, Arquiteto, Executor, Revisor) e campos genéricos. O teste de agnosticidade instala os templates num projeto vazio fictício, com nomes e stack diferentes, e afirma que nenhuma string específica vaza para o projeto instalado. O teste roda no CI; não é prova manual.

### Princípio 5 — Um arquivo por registro

Decisão, ADR, Spec e Walkthrough têm, cada um, seu próprio arquivo. Nada de tabela compartilhada que todos alteram.

Operacionalmente: cada registro vive em seu arquivo, sob o diretório lógico correspondente (`registros.decisoes`, `registros.adrs`, `registros.specs`). Handoff e Walkthrough vivem em pastas por Épico (`registros.handoffs_por_epico`, `registros.walkthroughs_por_epico`), com o sufixo da Feature no nome; o contador reseta por Feature (Handoff-001-FTR001, Handoff-002-FTR001, Handoff-001-FTR002 — decisão registrada); o número não é alocado pela ferramenta e não está em `registros.ids` — é convenção de nome de arquivo, validada pelo gate (grupo `topologia`, decisão registrada), que exige a sequência 001..NNN por Feature, sem lacuna. Feature vive em pasta por Épico (`registros.features_por_epico`), um arquivo por FTR (`FTR-NNN-EPCNNN.md`): a pasta salva só features, não duplica a Spec, e dá o contexto de qual Spec a Feature pertence (decisão registrada, retrabalho C1 — decisão do Product Owner de 10/12/2026, 21:09 -03); o arquivo é o registro da Feature (ID, Épico, Spec, status, Handoffs associados, critérios de aceite), validado pelo gate (grupo `topologia`), que exige um arquivo por FTR registrada em `registros.ids` — sem FTR órfã e sem arquivo sem ID — e o vínculo com a Spec do Épico. Os três perfis impostos do projeto consumidor — `project-context` em `registros.contexto`, `code-signature` em `registros.assinatura_codigo` e `security-compliance` em `registros.seguranca_conformidade` — vivem nos caminhos canônicos do layout, com nome de arquivo igual ao nome do perfil em qualquer instalação, sem localização; cópia de instalação anterior com nome traduzido é renomeada ao nome canônico pelo `init` idempotente ou pela migração, preservando o preenchimento e o hash do núcleo registrado no lock, e os dois nomes presentes ao mesmo tempo são ambiguidade que falha fechada, criados pelo instalador sem opção de pular nenhum, preenchidos só nas áreas locais delimitadas e preservados byte a byte nas reexecuções; não são registros com ID nem cópias geradas. O núcleo fixo de cada perfil é delimitado por marcadores e registrado por hash no lock, e o gate (grupo `perfis`) compara o núcleo preenchido contra o template original somente leitura, fail-closed: perfil ausente, placeholder, estado `INCOMPLETO` do contexto, marcador apagado, escrita fora da área local e núcleo alterado, removido ou enfraquecido reprovam nomeando perfil e trecho. Mudança legítima do núcleo só por nova versão do pacote ou por decisão registrada do Operador do projeto cliente, com o lock atualizado pelo mecanismo declarado na orientação aos agentes. Registros nunca são editados em lote nem fundidos em tabelas. Um registro é imutável depois de aceito: correção posterior é um novo registro, que referencia o anterior.

### Princípio 6 — IDs são alocados pela ferramenta

O CI rejeita número repetido.

Operacionalmente: os IDs seguem o formato com reset por Épico
(padrão TRAMA, decisão registrada) — EPC e ADR são globais, sem sufixo
(`EPC-NNN`, `ADR-NNN`, três dígitos com zero à esquerda, sequencial
por tipo, sem reutilização); FTR e DEC carregam o sufixo do
Épico (`FTR-NNN-EPCNNN`, `DEC-NNN-EPCNNN`), com a sequência
recomeçada em `001` em cada Épico, sem reutilização. A Spec é uma
por Épico e carrega o Épico primeiro (`EPC-NNN-SPEC-NNN`), com o
número sequencial dentro do Épico (`001` para a única Spec). A
alocação é feita só por `cadence id alloc --type <TIPO> --epic
<EPC-NNN>` (o `--epic` é obrigatório para SPEC, FTR e DEC e
ignorado para EPC e ADR). O registro único é `registros.ids`, de
propriedade da ferramenta, nunca editado à mão. Cada entrada
carrega `date` e `provenance` não vazios, exigidos pelo gate e
pela ferramenta com a mesma validação: entrada editada à mão
sem os campos reprova nos dois, nomeando o ID e o campo, e a
migração é preencher os dois com a data e a proveniência
verdadeiras da entrada, uma única vez. O CI rejeita ID
duplicado e ID criado à mão fora do registro. A numeração oficial
começa em `001`. Os IDs da EPC-001 no formato global antigo, sem
sufixo, são história congelada: continuam válidos e o gate os
aceita, mas nenhum ID novo nasce nesse formato. Num projeto consumidor
com ADRs numeradas à mão antes da adoção, fora do registro, a
alocação de ADR reconcilia essa numeração prévia por varredura
somente leitura dos caminhos conhecidos: o próximo ADR nasce acima
do maior número já existente em arquivo, os legados não são
registrados nem renumerados, e ambiguidade — mesmo número em dois
arquivos, ou número legado já registrado — falha fechada até o
Operador reconciliar. Citação a ADR legada existente em arquivo é
aceita pelo gate (grupo ids) pela mesma evidência. Na primeira
instalação num projeto que já usa aspectos da metodologia, o
instalador adota os registros pré-existentes dos caminhos conhecidos
como histórico: move-os para `registros.historico` preservando o
caminho de origem, registra os IDs com proveniência em
`registros.ids` e no manifest `registros.manifest_historico`, e a
numeração continua acima do maior número de cada escopo — Épico e
ADR globais, Feature e decisão por Épico contando ID nu histórico no
escopo do primeiro Épico, Spec adotada bloqueando Spec nova no
mesmo Épico. Reiniciar do 1 sobreporia IDs idênticos aos antigos,
mesmo movidos e identificados como histórico: citação ambígua entre
histórico e vigente e um único registro para dois documentos. Por
isso nenhum ID novo nasce sobre número já ocupado, nada é
renumerado nem apagado, e ambiguidade na adoção falha fechada antes
de qualquer escrita. A calibração declarada na orientação inicial é
de numeração e de sinais de integração; o conteúdo histórico não é
interpretado pelo instalador nem tratado como vigente sem decisão
registrada do projeto. Termo TRAMA — token inteiro, qualquer
caixa, em qualquer componente do caminho ou no conteúdo — em
arquivo Markdown pré-existente (.md ou .markdown, extensão sem
distinção de caixa) do escopo declarado na orientação inicial
(raiz do projeto e árvores de registros e de documentação do
layout, fora do histórico e da instância gerada) é evidência
imediata de método legado: sob registros e documentação o arquivo
recebe o tratamento histórico acima mesmo sem ID no nome; na raiz,
no contexto canônico e na orientação inicial pré-existente sem
lock ou manifest que prove geração, arquivos de entrada
preservados, a evidência é declarada no manifest e na orientação
sem movimentação, e campo ID afirmado nesses arquivos
contabiliza como na raiz. A instância gerada cita o TRAMA como
método anterior, fica fora do escopo e a reexecução idempotente,
com lock presente, não reclassifica nada; ID fora do formato
canônico em nome ou campo e demais ambiguidades falham fechadas
sem tocar nada, e conteúdo legado nunca é vigente sem decisão
registrada do projeto adotante.

### Princípio 7 — Aceite exige evidência e decisor

Sem os dois, o status não sai de `Proposed`.

Operacionalmente: todo registro de decisão, ADR e Spec carrega os campos Decisor e Evidência. O status inicial de um registro é `Proposed`. Ele só passa a `Accepted` (ou `Rejected`) quando há decisor identificado e evidência registrada que sustente o veredito. Um registro sem decisor ou sem evidência permanece em `Proposed`, qualquer que seja o texto que o acompanhe. O verificador executável é o grupo `aceite` do gate determinístico: decisão, ADR ou Spec em `Accepted` ou `Rejected` sem campo Decisor ou sem campo Evidência preenchidos falha nomeando registro e campo; em `Proposed`, a ausência dos campos não falha. Na Spec, o campo combinado Aprovação do template (decisor, data e evidência) preenchido satisfaz os dois campos, sem reescrever Spec aceita nesse formato. Campo vazio ou placeholder de template conta como não preenchido, e status fora de `Proposed`/`Accepted`/`Rejected` falha fechado. Registro legado congelado anterior ao formato de campos não é reescrito para satisfazer o verificador: a isenção, quando existe, é nomeada pelo arquivo exato na decisão que a registra, nunca presumida para outro registro — nem para o mesmo ID com outro slug.

### Princípio 8 — Regra que importa vira verificador executável

Texto explica, não garante.

Operacionalmente: cada regra dos princípios 1, 2, 5, 6, 7 e 9 — a imposição dos três perfis de projeto e a guarda contra `.env` versionado — tem um verificador com exit code e evidência reproduzível. O texto do Método explica a regra; o verificador é o que a garante. Uma regra sem verificador correspondente é texto sem garantia, e não conta como cumprida.
O mapa vigente princípio → verificador é este; princípio da lista sem verificador nomeado aqui é achado, não omissão silenciosa. Exit code é o contrato (0 íntegro, diferente de zero em divergência); o texto é a evidência, nomeando princípio, arquivo e divergência, e o sucesso declara o que foi conferido. Cada verificador é provado por teste que planta a divergência da sua regra e afirma o exit vermelho, além do estado íntegro verde — a prova é o plantado, não a afirmação neste texto.

| Princípio | Verificador | O que confere | Exit e evidência |
|---|---|---|---|
| 1 | `cadence sync --check` e gate, grupo `espelhos` | Cópia gerada divergente da fonte; espelho divergente do autor (fonte única) | Divergência sai com exit diferente de zero nomeando princípio, arquivo e os dois lados; sucesso declara os princípios conferidos |
| 2 | `cadence sync --check` (grupo `sync` do gate) | Hash de cada cópia contra a fonte e contra o lock | Exit diferente de zero em qualquer hash divergente, nomeando o arquivo; reparo é `cadence sync`, nunca editar a cópia |
| 5 | Gate, grupo `topologia` | Um arquivo por registro: Handoffs, Walkthroughs e Features em pastas por Épico, um arquivo por FTR, sequência sem lacuna | Exit diferente de zero nomeando o registro fora da topologia, duplicado ou com lacuna |
| 6 | Gate, grupo `ids` | Registro único de IDs válido e nenhum ID afirmado sem registro ou repetido | Exit diferente de zero nomeando o ID sem registro, repetido ou fora do formato vigente |
| 7 | Gate, grupo `aceite` | Decisão, ADR ou Spec `Accepted`/`Rejected` com Decisor e Evidência preenchidos (na Spec, Aprovação combinada) | Exit diferente de zero nomeando registro e campo que falta; `Proposed` sem os campos passa |
| 8 | Gate, grupos `perfis` e `segredos` | Os três perfis impostos presentes, preenchidos sem placeholder nem `INCOMPLETO` e com o núcleo íntegro contra o original somente leitura e o hash do lock; nenhum arquivo `.env` versionado ou não ignorado pelo Git, exceto o nome exato `.env.example` | Exit diferente de zero nomeando perfil e lacuna ou trecho, ou o caminho do `.env`; exceção de núcleo só registrada do Operador, reconferida contra a decisão |
| 9 | `cadence sync --check` (grupo `sync` do gate) | Instância — método, templates e ferramenta instalada — contra a versão e os hashes registrados em `cadence.lock`; a cópia externa aprovada é a conferência independente da ferramenta instalada | Exit diferente de zero nomeando a divergência do lock; sucesso declara cópias, hashes e lock conferidos |


### Princípio 9 — A instância é validada contra a versão registrada em `cadence.lock`

A instalação é autossuficiente: método, templates, ferramenta e orientação vivem dentro do projeto cliente.

Operacionalmente: `cadence.lock` registra a versão do pacote que a instância usa, com `pacote_version`, o hash do pacote e o hash de cada arquivo instalado — método, templates e ferramenta (`roots.ferramenta_instalada`) incluídos. Instalado o projeto, operar e verificar não exige a pasta externa do pacote nem caminho literal fora do repositório: a ferramenta instalada aloca IDs, roda o gate, confere o sync e reconcilia legado de dentro do projeto. A cópia externa aprovada continua sendo a prova de procedência e a conferência independente — ferramenta instalada adulterada que minta sobre o próprio hash é limite declarado, e o `sync --check` a partir da cópia externa é quem a desmascara. O verificador executável é o `cadence sync --check` (grupo `sync` do gate), declarando o princípio 9 na evidência.

### Princípio 10 — Hook é instalado por repositório, com verificação e desinstalação

Nunca configuração global.

Operacionalmente: o hook é instalado por repositório, com os comandos `cadence hook install`, `cadence hook verify` e `cadence hook uninstall`. O hook de pré-commit é arquivo versionado do repositório (`roots.hooks`), gerado pela ferramenta a partir de fonte única e nunca editado à mão, ativado por configuração local do repositório (`core.hooksPath`). Nenhuma configuração global é criada ou exigida. A instalação é imperativa: instalado o CADENCE, ele é a nova autoridade do repositório. Hook existente divergente, symlink no caminho canônico e configuração local apontando para outro lugar — o caso de campo do hook legado ativo — são removidos/substituídos pelo hook canônico sem decisão do Operador, no `init`, no `migrate` e no `cadence hook install`, com registro do encontrado, de onde apontava, do que foi posto no lugar e da proveniência no histórico; bytes divergentes substituídos são preservados no histórico como evidência não executável, nunca apagados em silêncio nem executados. A verificação confere arquivo, conteúdo canônico, bit executável onde o sistema o exige e configuração local, sem escrever nada. A desinstalação remove só o que é do CADENCE e preserva hooks de terceiros. O hook é controle procedural, contornável por quem commita: ele antecipa localmente a divergência entre cópia gerada e lock, e a autoridade do controle continua sendo o gate no CI.

### Princípio 11 — CI em Windows e Linux desde o início

Operacionalmente: a matriz de CI cobre `windows-latest` e `ubuntu-latest` desde o primeiro workflow. Não há macOS: sem demanda e sem runner garantido — decisão explícita, não omissão. Nenhum job do gate roda em um só alvo.

### Princípio 12 — Uma fonte para as regras

Os demais documentos são gerados a partir dela.

Operacionalmente: este documento (`roots.metodo`) é a fonte única das regras. Guias, roadmaps e documentos derivados são gerados a partir dele. Quando a fonte muda, os derivados são regenerados no mesmo commit. Divergência entre fonte e derivado é erro, detectado pelo `sync --check`.

## 4. Fluxo de governança entre IAs

O fluxo de governança garante contextualização para trabalho continuado e auditável. Os passos, em ordem:

1. **O Operador delega ao Coordenador.** A demanda chega como visão de negócio. O Operador não distribui tarefas diretamente a executores.
2. **O Coordenador traduz e passa ao Arquiteto.** O Coordenador compreende a solicitação, traduz em termos técnicos e entrega ao Arquiteto o escopo a planejar.
3. **O Arquiteto elabora Épico, Spec, Features e Tasks.** O Arquiteto escreve a Spec e o Handoff de planejamento, com critérios de aceite e dependências. A Spec é revisada e aprovada pelo Coordenador antes de qualquer execução.
4. **O Coordenador emite o Handoff.** O Handoff é a ordem de trabalho: contexto, escopo, entregáveis, critérios de aceite e restrições. Sem Handoff, não há execução.
5. **O Executor executa.** O Executor trabalha em branch própria, a partir do Handoff, e entrega o trabalho com Walkthrough como evidência: o que foi feito, onde está e como foi verificado.
6. **Um Revisor distinto revisa.** O Revisor é um agente diferente do Executor. A revisão produz artefato próprio, com veredito e evidência. Revisão sem artefato não conta.
7. **O gate determinístico roda.** O gate verifica IDs, hashes de cópias, layout e evidência, com exit code e evidência reproduzível. Gate vermelho bloqueia o aceite.
8. **A entrega segue por PR.** O Executor abre o PR com a entrega. O merge é feito só pelo Operador.
9. **Reprovação volta sempre ao Coordenador.** Uma entrega reprovada — pelo Revisor, pelo gate ou pelo Operador — retorna ao Coordenador, que delega o retrabalho. Nenhuma reprovação é resolvida direto entre Executor e Revisor, e nenhuma entrega reprovada é mergeada.
10. **O Operador só entra no fechamento de Épico.** Durante o Épico, o Coordenador decide. O Operador entra no gate de fechamento do Épico, com a variável de poder entrar antes se julgar necessário.

## 5. Fluxo de planejamento dentro dos Épicos

O planejamento segue a hierarquia **Épico > Spec > Feature > Tarefa**:

- **Épico (EPC-NNN):** o objetivo de um ciclo de trabalho, com escopo, Features e gate de fechamento próprio. Um Épico só inicia após a aprovação do Épico anterior pelo Operador.
- **Spec (EPC-NNN-SPEC-NNN):** o contrato técnico do Épico. Define objetivo, escopo, Features, decisões de arquitetura, riscos e critérios de aceite. A Spec é escrita pelo Arquiteto e aprovada pelo Coordenador antes da execução. Um Épico tem exatamente uma Spec vigente por vez.
- **Feature (FTR-NNN-EPCNNN):** uma unidade de entrega dentro do Épico, com objetivo, entregáveis, dependências e critérios de aceite próprios. Cada Feature é executada por um Executor e revisada por um Revisor distinto.
- **Tarefa:** o passo de trabalho dentro de uma Feature. Tarefas são locais à Feature e não têm ID global.

### Gate de Feature

Cada Feature fecha com gate do Coordenador. O gate de Feature verifica: entregáveis presentes, critérios de aceite atendidos, Walkthrough com evidência, revisão por agente distinto com artefato próprio, IDs alocados pela ferramenta e gate determinístico verde. Feature reprovada volta ao Coordenador, que delega o retrabalho. Feature aprovada segue para PR e merge só pelo Operador.

### Gate de Épico

Cada Épico fecha com gate do Operador. O gate de Épico é um documento autossuficiente: cada item traz contexto, evidências e o que muda se aprovado ou rejeitado, sem exigir que o Operador busque contexto no repositório. O próximo Épico só inicia após a aprovação do Épico anterior. Uma decisão de execução insegura ou contraditória à arquitetura, omitida no gate, é tratada como defeito — por isso o gate lista todas elas explicitamente.

## 6. Registros e rastreabilidade

- **Um arquivo por registro** (princípio 5). Decisões, ADRs, Specs e Walkthroughs vivem em arquivos próprios, sob os diretórios lógicos de `registros`. Handoffs e Walkthroughs ficam nas pastas por Épico (`registros.handoffs_por_epico`, `registros.walkthroughs_por_epico`). Features ficam nas pastas por Épico (`registros.features_por_epico`), um arquivo por FTR.
- **IDs pela ferramenta** (princípio 6). Nenhum ID é criado à mão.
- **Aceite com evidência e decisor** (princípio 7). Sem os dois, o status não sai de `Proposed`.
- **Handoff como ordem de trabalho, Walkthrough como evidência, PR como entrega.** O contrato é o mesmo qualquer que seja a plataforma que executa: o CADENCE não define orquestração multiagente; define o contrato que qualquer plataforma cumpre. A divisão entre plataformas vive fora do Método. A interface mínima desse contrato — entrada, escopo permitido, permissões, entrega e verificação — está no documento da fronteira agnóstica de executor, em `roots.metodo`; qual implementação está verificada, e qual está deferida e não verificada, é decisão registrada de cada projeto, com evidência.
- **Commit a cada encerramento de Feature.** Executor diferente de revisor, por agente distinto previamente designado.

## 7. Estrutura do repositório

A estrutura é definida pelo registro único de layout (`layout.json`). Os diretórios lógicos são:

| Nome lógico | Papel |
|---|---|
| `roots.pacote` | Fonte do método, dos templates e da ferramenta. Tem um único autor. |
| `roots.metodo` | Regras oficiais, fonte única. |
| `roots.templates` | Templates agnósticos, testados. |
| `roots.ferramenta` | Ferramenta: CLI, verificadores, sync, IDs. |
| `roots.ferramenta_instalada` | Ferramenta instalada dentro do projeto cliente: operar e verificar sem pasta externa do pacote. |
| `roots.instancia` | CADENCE usando a si mesmo. Gerada por `cadence init`, versionada e validada contra o lock. |
| `roots.registros` | Decisões, ADRs e Specs, um arquivo por registro; Handoffs, Walkthroughs e Features em pastas por Épico. |
| `roots.docs` | Documentação do projeto. |
| `roots.tests` | Suíte da ferramenta e dos verificadores. |
| `lock` | Versão registrada do pacote que a instância usa. |

Projetos consumidores ficam fora do repositório e recebem o pacote pelo instalador (`cadence init` e `cadence sync`): a instância instalada carrega método, templates e ferramenta, e o projeto opera autossuficiente. Legado não adotado na instalação — por escopo anterior, falha ou chegada posterior — tem comando oficial de reconciliação pós-instalação (`cadence reconciliar-legado`, com `--dry-run`): histórico com manifest, hash e proveniência, numeração continuada sem sobrepor ID vigente, colisão fail-closed e nenhuma edição manual do registro de IDs; registro vigente nunca é movido pela reconciliação. Com um único repositório, uma mudança de regra, de template e de verificador entra no mesmo commit e passa por uma revisão só.

## 8. Tríade de implantação

Implantar o CADENCE num projeto — pessoal ou corporativo, novo,
em desenvolvimento ou com método anterior — segue um rito padrão,
a **Tríade de implantação**: cinco Tríades nomeadas, com
perguntas, papéis, entregáveis, ferramentas padrão e critérios
de saída definidos neste Método. Implantação sem o rito é
improviso dependente da compreensão dos agentes envolvidos, e
improviso não é padrão. O rito garante três coisas: a
implantação tem sucesso verificável, a equipe de agentes
especialistas nasce conforme escopo e stack do projeto, e o
desenvolvimento do projeto cliente começa enquadrado pelo
Método. Os nomes da Tríade são vocabulário do Método e valem em
qualquer instalação, sem localização.

As Tríades são **rito, não organograma**: perguntas, entregáveis
e critérios de saída são sempre os mesmos; o que escala com o
porte é quantos agentes distintos executam. Porte pequeno acumula
papéis com registros separados por papel; porte grande usa
agentes distintos com revisão cruzada. O gate confere
entregável, não quantidade de agentes. Quem executa nunca revisa
o próprio entregável, em qualquer porte. A Tríade não renomeia
nem substitui os papéis de governança da § 2: ela é o rito de
implantação e de enquadramento do projeto, e o fluxo Épico >
Spec > Feature > Tarefa, o Handoff como ordem e o gate de Épico
do Operador seguem vigentes depois dela.

### 8.1 Initium — Tríade de Abertura

Três perguntas essenciais, respondidas e registradas antes de
qualquer construção:

1. Qual problema o software resolve?
2. Quem vai usar?
3. Como você imagina que o usuário faria a ação principal na
   tela?

### 8.2 Terminus — Tríade de Fechamento

Três perguntas de limite, respondidas e registradas junto com o
Initium:

1. Definition of Done: como saberemos que funcionou, e foi
   atingido?
2. Quais são as restrições inegociáveis — prazo, custo,
   regulação, legado?
3. O que ficará de fora?

Cada resposta de Initium e de Terminus carrega **estado
declarado por item**: verificado no repositório, verificado no
ambiente, declarado pelo Operador, aprovado mas não
implementado, ou histórico/não verificado. Resposta sem estado é
afirmação sem evidência e não fecha o passo.

### 8.3 Trivium — Tríade de Variáveis

A primeira classificação da implantação é a variável do projeto,
que define como Initium e Terminus são respondidos:

1. **Projeto em desenvolvimento** — a Tríade responde às
   perguntas por análise do repositório e confirma a compreensão
   com o negócio.
2. **Projeto novo** — a Tríade conduz entrevista técnica
   norteada pelas perguntas.
3. **Projeto com método anterior ou legado** — leitura do
   histórico adotado, aprendendo com ele na calibração, sem
   tratar legado como vigente: conteúdo histórico é evidência,
   e promovê-lo exige decisão registrada do projeto.

### 8.4 Tríade de Agentes

| Papel | Escopo | Entregável exato | Ferramenta padrão definitiva | Critério de saída |
|---|---|---|---|---|
| **Tyché** — Product Manager | Elo entre negócio/idealizador não técnico e tecnologia; refina a ideia, define público-alvo, prioriza o MVP, cria o roadmap, dimensiona o porte e sugere especialistas | Respostas de Initium e Terminus registradas com estado por item; MVP delimitado; roadmap em Épicos; dimensionamento com evidência; sugestão de especialistas justificada | Roadmap, backlog priorizado, critérios de aceite e decisões de produto; ferramenta de gestão do projeto como espelho | Operador aprova problema, público, MVP, fora de escopo e porte |
| **Kallista** — Product Designer (UI/UX) | Transforma a ideia abstrata em telas navegáveis e protótipos visuais; valida a interação do usuário | Fluxo da ação principal e protótipo navegável, ou descrição verificável das telas, com estados e exceções | Figma (telas e protótipo); FigJam para fluxo | Usuário-alvo ou Operador valida a interação |
| **Daedalus** — Arquiteto de Software | Avalia viabilidade técnica, escolhe tecnologias e estima esforço e horas | Viabilidade, stack escolhida com alternativas consideradas e estimativa de esforço; diagramas de arquitetura, fluxo e topologia | Figma/FigJam, diagramas versionados junto à decisão que os originou | Decisão registrada; restrições do Terminus respeitadas |

Tyché exerce na implantação a visão de produto do Coordenador e
Daedalus, a visão de arquitetura do Arquiteto (§ 2), sem apagar
a separação entre quem ordena, quem executa e quem revisa.

### 8.5 Tríade de Segurança

| Papel | Escopo | Entregável exato | Ferramenta padrão definitiva | Critério de saída |
|---|---|---|---|---|
| **Argos** — Analista de Segurança | Monitora ameaças, identifica vulnerabilidades, implementa proteções, responde a incidentes e conscientiza a equipe | Superfícies de ataque, vulnerabilidades e proteções do escopo, com modelagem de ameaças | Verificações oficiais da stack declaradas no `security-compliance` — lint, tipos, testes e varreduras; ferramenta fora da lista não substitui a oficial em silêncio | Controles do `security-compliance` atendidos ou exceção registrada do Operador |
| **Ordo** — Analista de Governança | Padroniza processos, monitora desempenho e riscos, define donos e regras, garante qualidade e rastreabilidade; dono de documentação, registro histórico, quadro e base de conhecimento | Donos, regras, processo e rastreabilidade da implantação; base de conhecimento e quadro atualizados a partir dos registros | Notion como base de conhecimento e quadro kanban sob a Governança, como espelho legível dos registros | Cada entregável tem dono e registro localizável no repositório |
| **Themis** — Analista de Conformidade | Privacidade e proteção de dados, conformidade com o framework do Método, compliance by design, gestão de auditoria e evidências, avaliação de fornecedores (Third-Party Risk) | Adequação a privacidade, framework do Método e terceiros, com matriz de controles e evidências e trilha de auditoria | Matriz de controles e evidências registrada no repositório | Auditoria possível a partir dos registros, sem fonte externa |

### 8.6 Ferramentas padrão definitivas: espelho e SSoT

Formato, ferramenta padrão e critério de saída são do Método,
independentes de projeto pessoal ou corporativo; o que varia por
projeto é o conteúdo. As ferramentas profissionais de cada papel
— Figma/FigJam para Daedalus e Kallista, Notion e quadro kanban
sob Ordo, ferramenta de gestão como espelho de Tyché,
verificações oficiais da stack para Argos, matriz de controles
de Themis — são **espelho/interface**: a **SSoT (fonte única de
verdade) continua sendo o repositório**, nos registros do
Método. Nada relevante vive só em conversa nem só na ferramenta:
Handoff é ordem, Walkthrough é evidência, DEC é decisão, gate é
autoridade. Espelho desatualizado é defeito de governança, nunca
fonte alternativa; divergência entre espelho e registro
resolve-se pelo registro, e o espelho é atualizado a partir
dele. Ambiente que imponha outra ferramenta só a troca por
decisão registrada do projeto, mantendo entregável, formato,
critério de saída e SSoT.

Ferramentas padrão de todos os papéis, sem exceção de porte:

- **Registros do Método** como única superfície de trabalho, um
  arquivo por registro, IDs alocados pela ferramenta.
- **Os três perfis impostos** — `project-context`,
  `code-signature` e `security-compliance` — como leitura
  obrigatória antes de trabalhar, preenchidos só nas áreas
  locais delimitadas.
- **Evidência declarada por estado** em toda entrega.
- **Executor diferente de revisor**, com revisão registrada.
- **Ferramentas oficiais da stack** declaradas no
  `security-compliance`: são as únicas oficiais.

Cada papel entrega no formato do seu template em
`roots.templates` (`triade-tyche.md`, `triade-kallista.md`,
`triade-daedalus.md`, `triade-argos.md`, `triade-ordo.md` e
`triade-themis.md`, nomes canônicos sem localização), copiado
como registro do projeto: a cópia instalada do template é
referência somente leitura e não se edita.

### 8.7 Sequência de implantação

1. Classificar a variável no Trivium: existente, novo ou legado.
2. Capturar evidência ou entrevistar, conforme a variável.
3. Responder Initium e Terminus com estado declarado por item.
4. A Tríade dimensiona porte e risco, com justificativa
   registrada.
5. Entregáveis dos papéis conforme o porte; o Operador aprova.
6. A Tríade sugere especialistas; o Operador provisiona
   orientações e SKILLs.
7. Perfis preenchidos, gate verde, hook ativo: implantação
   concluída e operação pelo Método começa.

### 8.8 Dimensionamento Pequeno, Médio e Grande

**Quem dimensiona é a Tríade, não o usuário.** O usuário é o
negócio: pode sugerir o tamanho, mas a decisão de porte e risco
é da Tríade, tomada no reconhecimento do projeto existente ou
após a compreensão do projeto novo, registrada com
evidência de Initium e Terminus e revisável quando o projeto
crescer. Divergência do Operador vira decisão registrada dele,
assumindo o risco nomeado — nunca presunção silenciosa de
nenhum dos lados. O nível define o rito:

- **Pequeno** — um agente acumula papéis com registros
  separados: Initium, Terminus, MVP e roadmap enxutos, fluxo da
  ação principal descrito, stack declarada, um olhar de
  segurança registrado. Critério típico: poucos usuários, sem
  dados pessoais, sem exposição externa, sem regulação.
- **Médio** — Tríade de Agentes completa, distinta ou acumulada
  com revisão cruzada; Argos e Ordo ativos, Themis sob demanda;
  executores especializados conforme a stack. Critério típico:
  usuários reais, dados que importam, terceiros ou legado.
- **Grande** — Tríades por completo, Themis incluída, revisão
  cruzada obrigatória. Critério típico: exposição pública,
  regulação, múltiplas equipes ou risco reputacional.

**Ativação por gatilho:** em projeto Pequeno e Médio, papéis
além do nível só entram com gatilho declarado — dados pessoais,
exposição externa, regulação, terceiros, stack que justifique.
Sem gatilho, um olhar registrado basta. **Exceção do Grande:**
em projeto Grande, equipe completa é o padrão — o porte é o
gatilho. Dispensar papel em projeto Grande exige decisão
registrada do Operador assumindo o risco nomeado.

### 8.9 Especialistas: sugestão da Tríade, provisionamento do Operador

A Tríade de Agentes **sugere** os agentes especialistas
necessários conforme escopo e stack do projeto, com
justificativa registrada. O provisionamento de orientações e
SKILLs é do usuário/Operador. **Nenhum agente nasce por decisão
autônoma de outro agente**, e o Método não detecta stack para
gerar agentes nem monta subagentes no projeto cliente: sugere
com justificativa, e o Operador provisiona. Especialista
provisionado trabalha sob o mesmo contrato de fronteira —
Handoff como ordem, Walkthrough como evidência, revisão por
agente distinto e gate antes do aceite.

### 8.10 Entrada única e assunção de papéis em qualquer harness

Todo projeto instalado tem uma **entrada única e curta**:
a orientação inicial gerada pelo instalador em
`registros.orientacao`. É o primeiro arquivo que qualquer
plataforma ou harness lê ao chegar ao projeto — antes de
qualquer outro — e ela aponta, sem ser segunda fonte de
regras, para os três conjuntos que governam o trabalho: os
**registros** do projeto (decisões, Specs, Features, Handoffs,
Walkthroughs, histórico e o registro de IDs), os **três
perfis impostos** (`project-context`, `code-signature` e
`security-compliance`) e os **papéis** como contratos
instalados (Método, orientação aos agentes, fronteira de
executor e templates por papel). Arquivo nativo de plataforma
que o projeto já tenha ou venha a ter não substitui a entrada
única: no máximo, aponta para ela com uma linha. Esse
apontamento é adaptador de plataforma — opcional, fora do
núcleo, nunca instalado nem exigido pelo Método; sem ele, o
caminho é o mesmo, começando pela entrada única.

A assunção de papéis segue a § 2 também no rito: papel da
Tríade é contrato escrito versionado no projeto cliente, não
agente de plataforma. A IA assume o papel atribuído pelo
Handoff pela duração da tarefa — Tyché, Kallista, Daedalus,
Argos, Ordo ou Themis —, entrega no template do papel com
registro separado e devolve o papel ao entregar. Com
subagentes disponíveis no harness, delegação a subagentes com
um Handoff por papel ou tarefa; sem subagentes, acumulação
sequencial pela mesma IA, um papel por vez, com a troca
declarada em cada registro. Revisão distinta é obrigatória
nos dois casos, inclusive em porte Pequeno: acúmulo dispensa
agentes distintos para executar, nunca para revisar.

**Exceção nomeada — Handoff na acumulação sequencial.** A
regra vigente é que quem executa não escreve a própria
ordem: o Handoff é do Coordenador. Na acumulação
sequencial, sem subagentes, a mesma IA escreve o Handoff no
passo do Coordenador, antes da troca declarada para o papel
executor — em identidade, é a mesma IA escrevendo a ordem
que ela mesma executará. Isso é exceção explícita e
delimitada a essa regra, não leitura nova dela, e só vale
sob estas condições cumulativas: o Handoff fica registrado
e separado, concluído antes da troca de papel, declarando
a acumulação e esta exceção; escopo, entregável, critério
de saída e revisor distinto designado ficam fixados nele
antes da execução; assumido o papel executor, a IA não
altera a própria ordem — mudança de escopo ou de critério
exige voltar ao passo do Coordenador, com registro novo e
troca declarada, nunca edição silenciosa durante a
execução. A mitigação obrigatória é a **revisão distinta**:
quem acumulou Coordenador e Executor nunca revisa o próprio
entregável, e sem revisor distinto disponível o aceite
para e aguarda o Operador. Fora da acumulação — havendo
subagentes ou executor distinto — a exceção não se aplica:
quem executa não escreve a própria ordem, sem exceção.

### 8.11 Sequência pós-instalação determinística

Executado o instalador, o CADENCE sabe exatamente o que
fazer: a entrada única gerada traz a **sequência
pós-instalação determinística**, passo a passo, na ordem,
sem depender da compreensão do agente. Cada passo declara a
ação, a saída registrada que o fecha e a condição de parada;
um passo só começa com a saída do anterior registrada, e
lacuna, contradição ou achado fora do esperado param a
sequência no passo, com registro e pergunta ao Operador —
nunca improviso, nunca salto silencioso. A sequência é a
ordem operacional que executa o rito da § 8.7 depois do
`init`:

1. Ler a entrada única inteira e os contratos que ela aponta
   (Método, orientação aos agentes, fronteira de executor e
   os três perfis); arquivo apontado ausente é instalação
   incompleta e para a sequência.
2. Confirmar o estado instalado na calibração e no legado
   declarados na entrada: `sync --check` verde e gate
   vermelho somente pelos perfis ainda `INCOMPLETO` — o
   vermelho esperado; qualquer outro achado para a sequência.
   Havendo legado suspeito ou não adotado, sondar antes de
   reconciliar: `cadence sondar-legado` (com `--json` para o
   relatório estruturado) diagnostica o cenário somente
   leitura e o relatório é lido e registrado antes de
   qualquer reconciliação.
3. Classificar a variável no Trivium e registrar a
   classificação e o modo de captura no registro de Tyché.
4. Responder Initium e Terminus com estado declarado por
   item no mesmo registro; item sem evidência é lacuna
   declarada com pergunta ao Operador, nunca invenção.
5. Dimensionar Pequeno, Médio ou Grande com evidência,
   declarar gatilhos e papéis ativos e declarar o modo de
   execução: delegação a subagentes ou acumulação sequencial.
6. Emitir um Handoff por papel ou tarefa antes de executar,
   atribuindo o papel, o contrato e o template, o escopo, o
   entregável, o critério de saída e o revisor distinto
   designado; sem Handoff, não se executa.
7. Executar os entregáveis dos papéis ativos na ordem
   Tyché, Kallista, Daedalus, Argos, Ordo e Themis, cada um
   com registro separado, evidência, revisão distinta e a
   aprovação que o critério de saída do papel exige.
8. Sugerir especialistas com justificativa registrada e
   aguardar o provisionamento do Operador; nenhum agente
   nasce por decisão autônoma.
9. Preencher os três perfis impostos só nas áreas locais,
   rodar o gate até verde e instalar e verificar o hook de
   pré-commit neste repositório.
10. Só então alocar o primeiro Épico pela ferramenta e
    começar a operação pelo Método; antes disso, implantação
    não se declara concluída.

**Sondagem × dry-run.** A sondagem (`cadence sondar-legado`)
é diagnóstico de cenário: somente leitura, antes da
instalação (sem lock) e depois dela, retrata famílias,
formatos de ID, classificação do legado com origens,
conflitos, próximos IDs e hook, com `--json` estruturado
para métricas de campo. O `--dry-run` de `init`, `migrate`
ou `reconciliar-legado` é plano de execução: declara o que
um comando que escreveria faria, nas pré-condições dele. A
sequência operacional é sondar → ler o relatório →
reconciliar (ou instalar, se ainda não instalado); o dry-run
continua sendo a conferência do plano imediatamente antes de
aplicar, nunca substituto do diagnóstico.

A saída do próprio `init` nomeia o próximo passo
determinístico — ler a entrada única e executar a sequência
a partir do passo 1 — para que quem instalou não dependa de
adivinhar onde o rito começa. O limite da § 8.12 continua
valendo: a sequência torna a ordem determinística e
verificável por presença e formato; veracidade das respostas
e qualidade dos entregáveis seguem com revisão distinta e
Operador.

### 8.12 Limite declarado do rito

O gate determinístico e os testes verificam presença, formato,
agnosticidade e coerência de cópias dos templates e da
orientação; não verificam veracidade das respostas de Initium e
Terminus, acerto do dimensionamento nem qualidade dos
entregáveis num projeto cliente. Isso é conferido por revisão
distinta, pelo gate de Épico e pelo Operador. Rito cumprido não
se declara por presença de arquivo.
