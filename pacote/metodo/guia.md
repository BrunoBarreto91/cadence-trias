# Guia de uso do CADENCE

Este guia explica como usar o CADENCE no dia a dia. As regras vigentes estão no Método 1.0; este guia é derivado dele.

## 1. Começo rápido

1. Instale o pacote no projeto com `cadence init --target <projeto>`. O instalador mínimo gera a estrutura dentro do projeto-alvo, a partir do pacote — sem clone do repositório: a instância gerada (Método, este guia, fronteira de executor, templates e a ferramenta em `roots.ferramenta_instalada`), o `cadence.lock` e o esqueleto de registros (`registros.decisoes`, `registros.adrs`, `registros.specs`, `registros.handoffs`, `registros.walkthroughs`, `registros.features`) com o registro de IDs (`registros.ids`) vazio e válido e os três perfis impostos (`project-context` em `registros.contexto`, `code-signature` em `registros.assinatura_codigo` e `security-compliance` em `registros.seguranca_conformidade`) criados a partir dos templates, para preenchimento obrigatório só nas áreas locais; reexecutar preserva os perfis já preenchidos byte a byte e cria o que faltar. O gate reprova antes do preenchimento — placeholder e estado `INCOMPLETO` são achado bloqueante — e aprova depois dele. A ferramenta é instalada dentro do projeto (`roots.ferramenta_instalada`, com hash de cada arquivo no lock): depois do `init`, operar e verificar — IDs, gate, sync, reconciliação de legado — não exige a pasta externa do pacote; automação do repositório de origem não é instalada. Antes de instalar ou reconciliar, `cadence sondar-legado` (com `--json` para o relatório estruturado) diagnostica o cenário somente leitura — famílias, formatos de ID, classificação com origens, conflitos, próximos IDs e hook — antes da instalação, sem lock, e depois dela; sondagem é diagnóstico de cenário e `--dry-run` é plano de execução: sondar, ler o relatório, reconciliar. Legado não adotado na instalação se reconcilia pelo comando oficial `cadence reconciliar-legado` (com `--dry-run`), histórico com manifest e proveniência e numeração continuada sem sobrepor, nunca movendo arquivo nem editando o registro de IDs à mão. Reexecutar o `init` é idempotente e preserva registros e IDs já criados; conflito — cópia editada à mão, lock de outro estado do pacote, registro corrompido — falha sem apagar nada e nomeia o reparo. Na primeira instalação, registros pré-existentes nos caminhos conhecidos são adotados como histórico em `registros.historico`, com manifest em `registros.manifest_historico` e IDs registrados com proveniência: a numeração continua da pré-existente, sem reiniciar do 1 nem sobrepor ID antigo, e ambiguidade falha fechada sem mover nada. O instalador também verifica sinais conhecidos de integração local entre agentes e sistemas e gera a orientação inicial em `registros.orientacao`: com integração, use os caminhos do CADENCE por ela, sem automação nova; sem integração, a orientação sugere automação com n8n como adaptador opcional fora do núcleo. Termo TRAMA em arquivo Markdown pré-existente do escopo declarado — `.md` ou `.markdown`, extensão sem distinção de caixa, na raiz do projeto, nas árvores de registros e de documentação e em registros identificáveis do método legado em `.agents/` (ID canônico no nome, ou termo sob diretório de registros), em qualquer componente do caminho ou no conteúdo, fora do histórico e da instância gerada — é evidência imediata de método legado: sob registros e documentação o arquivo é adotado para o histórico mesmo sem ID no nome e em `.agents/` o registro identificável é adotado do mesmo modo, com manifest, hash e proveniência; na raiz, no contexto canônico, na orientação inicial pré-existente sem prova de geração e em arquivo de integração de `.agents/` que não é registro identificável a evidência é declarada sem mover o arquivo de entrada, e conteúdo legado nunca é vigente sem decisão registrada do projeto. A instância gerada cita o TRAMA, fica fora do escopo e a reexecução idempotente, com lock presente, não reclassifica nada; Handoff/Walkthrough legado na convenção do contador por Feature (`Handoff-NNN-FTRNNN` / `Walkthrough-NNN-FTRNNN`, sem hífen no FTR) é forma canônica na adoção e na reconciliação, ao lado da forma com hífen dos registros vigentes, associando `FTR-NNN[-EPCNNN]`, com escopo do contador Épico+Feature (pasta `EPC-NNN`, sufixo ou campo desambiguam; mesmo nome em Épicos diferentes adota); Spec legada `SPEC-NNN-EPCNNN` adota registrando `EPC-NNN-SPEC-NNN`, evidências e anexos sob `evidences/` e threat model `TM-NNN` adotam como histórico, família sem ID de registro é evidência declarada quando cita TRAMA e fora de escopo quando não cita ou não é Markdown fora de `evidences/`; ID fora do formato canônico em nome ou campo recusa a instalação sem tocar nada. Método e templates da v1.0 estão congelados, identificáveis por versão e hashes do lock; mudança depois do congelamento só como correção registrada, com instância regenerada. Migração entre versões, declarada fora da v1.0, é suportada a partir da 1.1.0 nos saltos provados 1.0.0 -> 1.4.0, 1.1.0 -> 1.4.0, 1.1.1 -> 1.4.0, 1.2.0 -> 1.4.0, 1.3.0 -> 1.4.0, 1.3.1 -> 1.4.0 e 1.3.2 -> 1.4.0: `cadence migrate --dry-run --target <projeto>` declara o plano sem escrever e `cadence migrate --target <projeto>` regenera a instância e o lock e renomeia perfil com nome legado traduzido ao nome canônico sem localização, preservando byte a byte registros, histórico, perfis preenchidos e arquivos do projeto, fail-closed em divergência e com restauração do estado anterior em falha; mesma versão íntegra é no-op de versão declarado (`instancia/` e lock não reescritos; o hook imperativo ainda é conferido e imposto ao aplicar). Desinstalação completa, declarada fora da v1.0, é suportada pelo mesmo instalador: `cadence uninstall --target <projeto>` declara o inventário exato — remover, preservar, divergente e já ausente, com o destino de cada um dos três perfis impostos (original/gerado instalado e cópia preenchida) — sem remover nada, e `cadence uninstall --confirmar --target <projeto>` remove gerados, lock e hook local, preservando por padrão registros, histórico e as cópias preenchidas dos três perfis; remover registros ou as cópias preenchidas só pelas opções explícitas e nomeadas `--remover-registros` e `--remover-perfis-preenchidos`, separadas uma da outra, com fail-closed por item divergente, contenção no alvo, configuração global e hooks de terceiros intactos, no-op na reexecução e reinstalação com numeração continuada sobre registros preservados, com os limites restantes nomeados na documentação de adoção.
2. Leia o Método 1.0 (`roots.metodo`) e este guia.
3. Trabalhe sempre por Épico > Spec > Feature > Tarefa, com Handoff como ordem de trabalho e Walkthrough como evidência.

Um projeto com o CADENCE instalado opera de maneira agêntica: o trabalho é delegado a agentes, com gate determinístico antes de qualquer aceite.

## 2. Papéis

- **Operador:** dono do projeto. Product Owner (visão de negócio). Delega ao Coordenador. Só entra no fechamento de Épico — com a variável de poder entrar antes se julgar necessário. Só ele mergeia.
- **Coordenador:** Product Manager (visão de produto). Traduz a demanda do Operador em termos técnicos, passa ao Arquiteto, aprova Specs e gates de Feature dentro do Épico, e escreve o Handoff de continuidade.
- **Arquiteto:** elabora Épico, Spec, Features, Tasks e roadmap.
- **Executor:** executa uma Feature ou Tarefa a partir de um Handoff, em branch própria, com Walkthrough como evidência.
- **Revisor:** agente distinto do Executor, revisa a entrega com artefato próprio. Quem executa nunca revisa o próprio entregável.

## 3. Como elaborar Épico, Spec, Feature e Tarefa

### Épico (EPC-NNN)

1. O Operador delega a demanda ao Coordenador.
2. O Coordenador traduz a demanda e passa ao Arquiteto.
3. O Arquiteto elabora o Épico: objetivo, escopo, Features previstas, riscos e gate de fechamento.
4. O ID do Épico é alocado pela ferramenta: `cadence id alloc --type EPC` (num projeto-alvo instalado, `cadence id alloc --type EPC --target <projeto>`, alocando no registro do alvo). Nunca crie um ID à mão.
5. Um Épico só inicia após a aprovação do Épico anterior pelo Operador.

### Spec (EPC-NNN-SPEC-NNN)

1. O Arquiteto escreve a Spec a partir do template (`roots.templates`, arquivo de Spec): objetivo, escopo, Features, decisões de arquitetura, riscos e critérios de aceite.
2. O ID é alocado pela ferramenta: `cadence id alloc --type SPEC --epic EPC-NNN`. A Spec é `EPC-NNN-SPEC-NNN`: o Épico primeiro, número sequencial dentro dele (`001` para a única Spec). Um Épico tem exatamente uma Spec vigente por vez.
3. A Spec é revisada e aprovada pelo Coordenador antes de qualquer execução. Sem Spec aprovada, não há Feature.
4. A Spec é registrada como um arquivo próprio em `registros.specs`.

### Feature (FTR-NNN-EPCNNN)

1. O Arquiteto desdobra a Spec em Features, cada uma com objetivo, entregáveis, dependências e critérios de aceite.
2. O ID é alocado pela ferramenta: `cadence id alloc --type FTR --epic EPC-NNN`. A sequência recomeça em `001` em cada Épico.
3. A Feature ganha seu arquivo próprio na pasta do Épico (`registros.features_por_epico`), a partir do template (`roots.templates`, arquivo de Feature): ID, Épico, Spec a que pertence, status, Handoffs associados e critérios de aceite — derivados da Spec e dos Handoffs, sem duplicar o texto da Spec. A pasta dá o contexto de qual Spec a Feature pertence. Um arquivo por FTR registrada em `registros.ids`: sem FTR órfã e sem arquivo sem ID — o gate valida isso (grupo `topologia`, decisão registrada).
4. O Coordenador emite o Handoff da Feature: é a ordem de trabalho do Executor.
5. O Executor trabalha em branch própria e entrega com Walkthrough.
6. Um Revisor distinto revisa, com artefato próprio.
7. A Feature fecha com o gate de Feature do Coordenador (ver § 6).

### Tarefa

Tarefas são os passos de trabalho dentro de uma Feature. São locais à Feature e não têm ID global: identifique-as como T1, T2, … dentro do Handoff ou do Walkthrough da Feature.

## 4. Handoff — a ordem de trabalho

O Handoff é o documento que o Coordenador entrega ao Executor. Use o template (`roots.templates`, arquivo de Handoff). O arquivo do Handoff vive na pasta do Épico (`registros.handoffs_por_epico`), com o sufixo da Feature no nome. O contador reseta por Feature: o primeiro Handoff da Feature é 001, o segundo é 002, e a Feature seguinte recomeça em 001 (decisão registrada). O número não é alocado pela ferramenta nem registrado em `registros.ids`. Um Handoff contém:

- **Contexto:** de onde vem o trabalho, qual Épico e qual Spec, e o que já existe.
- **Escopo:** o que está dentro e o que está fora.
- **Entregáveis:** a lista exata de arquivos ou artefatos a produzir, com os caminhos lógicos.
- **Critérios de aceite:** como se sabe que o trabalho está pronto, com verificação determinística quando houver.
- **Restrições:** o que não pode ser feito (por exemplo: não tocar em diretórios de outra Feature, não criar arquivos fora da lista, não fazer push).
- **Decisões de arquitetura aplicáveis:** as decisões da Spec que o Executor deve seguir exatamente.

Sem Handoff, não há execução. O Executor segue o Handoff; se ele estiver incompleto ou contraditório, o Executor devolve ao Coordenador em vez de improvisar.

## 5. Walkthrough — a evidência

O Walkthrough é o documento que o Executor entrega junto com o trabalho. Use o template (`roots.templates`, arquivo de Walkthrough). O arquivo do Walkthrough vive na pasta do Épico (`registros.walkthroughs_por_epico`), com o sufixo da Feature no nome, como o Handoff, e o contador reseta por Feature da mesma forma. Um Walkthrough contém:

- **O que foi feito:** a lista de entregáveis, com o caminho lógico de cada um.
- **Como foi verificado:** comandos exatos e saídas — verificação determinística, não afirmação.
- **Desvios:** qualquer desvio da Spec ou do Handoff, com motivo. Desvio sem motivo registrado é defeito.
- **Pendências:** o que ficou aberto, com responsável e próximo passo.

O Revisor usa o Walkthrough como base da revisão. Trabalho sem Walkthrough não entra em revisão.

## 6. Gate de Feature

Cada Feature fecha com gate do Coordenador. O gate verifica:

1. Todos os entregáveis do Handoff estão presentes.
2. Os critérios de aceite da Feature estão atendidos, com evidência.
3. O Walkthrough existe e traz comandos e saídas de verificação.
4. A revisão foi feita por agente distinto do Executor, com artefato próprio.
5. Os IDs usados foram alocados pela ferramenta e constam no registro único de IDs.
6. O gate determinístico está verde (IDs, hashes de cópias, layout).

Se qualquer item falhar, a Feature é reprovada e volta ao Coordenador, que delega o retrabalho. Nenhuma entrega reprovada é mergeada. Feature aprovada segue para PR; o merge é feito só pelo Operador.

## 7. Gate de Épico

Cada Épico fecha com gate do Operador. O gate de Épico é um documento autossuficiente: cada item traz contexto, evidências e o que muda se aprovado ou rejeitado, sem exigir que o Operador busque contexto no repositório.

O gate de Épico lista explicitamente todas as decisões de execução inseguras ou contraditórias à arquitetura encontradas durante o Épico. Uma decisão assim, omitida no gate, é tratada como defeito.

O próximo Épico só inicia após a aprovação do Épico anterior. O Operador pode aprovar, aprovar com mudanças ou não aprovar cada item.

## 8. IDs

- Formato com reset por Épico (padrão TRAMA): EPC e ADR são globais
  (`EPC-NNN`, `ADR-NNN`); FTR e DEC carregam o sufixo do Épico
  (`FTR-NNN-EPCNNN`, `DEC-NNN-EPCNNN`) e a Spec carrega o Épico
  primeiro (`EPC-NNN-SPEC-NNN`).
  Três dígitos com zero à esquerda, sequencial por tipo, sem
  reutilização; a sequência de FTR e DEC recomeça em `001`
  em cada Épico. A Spec é uma por Épico: o número dela é sequencial
  dentro do Épico (`001` para a única Spec).
- Tipos: `EPC`, `SPEC`, `FTR`, `ADR`, `DEC`.
- Alocação só por `cadence id alloc --type <TIPO> --epic <EPC-NNN>`
  (o `--epic` é obrigatório para SPEC, FTR e DEC e ignorado para
  EPC e ADR). O Épico tem de existir no registro antes de alocar
  dentro dele.
- O registro único é `registros.ids`, de propriedade da ferramenta,
  nunca editado à mão.
- O CI rejeita ID duplicado e ID criado à mão fora do registro.
- A numeração oficial começa em `001`. Os IDs da EPC-001 no formato
  global antigo, sem sufixo, são história congelada: continuam
  válidos, mas nenhum ID novo nasce nesse formato.
- Projeto com ADRs numeradas à mão antes da adoção, fora do
  registro: a alocação de ADR reconcilia a numeração prévia por
  varredura somente leitura dos caminhos conhecidos e nasce acima
  do maior número já existente em arquivo, sem registrar nem
  renumerar os legados; ambiguidade falha fechada.
- Na primeira instalação, registros pré-existentes de qualquer tipo
  nos caminhos conhecidos são movidos para `registros.historico` e
  registrados como histórico com proveniência: a alocação seguinte
  continua acima do maior número de cada escopo, incluindo ID nu
  histórico no escopo do primeiro Épico. Reiniciar do 1 colidiria
  com ID antigo idêntico, mesmo movido e identificado como
  histórico — por isso não se reinicia.
- Termo TRAMA em documentação Markdown pré-existente do escopo
  declarado — `.md` ou `.markdown`, qualquer caixa da extensão,
  em qualquer componente do caminho ou no conteúdo — é evidência
  de método legado e recebe o mesmo tratamento histórico sob
  registros e documentação, mesmo sem ID no nome; na raiz, no
  contexto canônico e na orientação pré-existente sem prova de
  geração a evidência é declarada sem movimentação, e campo ID
  afirmado nesses arquivos contabiliza como na raiz.
  Ambiguidade — ID duplicado, duplicidade mista incluída, mesmo
  contador de Handoff ou Walkthrough no mesmo Épico+Feature
  em dois arquivos, fontes de Épico divergentes, ID fora
  do formato canônico em nome ou campo, destino ocupado, campo
  ID divergente ou afirmado sem registro adotado ou prévio que o
  contabilize — falha fechada sem tocar nada.

## 9. Um arquivo por registro

Cada decisão, ADR, Spec e Walkthrough vive em seu próprio arquivo, sob o diretório lógico correspondente (`registros.decisoes`, `registros.adrs`, `registros.specs`); Handoffs e Walkthroughs ficam nas pastas por Épico (`registros.handoffs_por_epico`, `registros.walkthroughs_por_epico`); Features ficam nas pastas por Épico (`registros.features_por_epico`), um arquivo por FTR. Nada de tabela compartilhada que todos alteram.

- **Decisão:** um arquivo por decisão, com ID, Data, Decisor, Status (`Proposed` / `Accepted` / `Rejected`), Contexto, Decisão, Alternativas consideradas, Consequências e Evidência. Aceite exige evidência e decisor; sem os dois, o status não sai de `Proposed`.
- **ADR:** um arquivo por ADR, com Contexto, Decisão, Consequências e o registro de quem decidiu e com qual evidência.
- **Spec:** um arquivo por Spec, com objetivo, escopo, Features, decisões de arquitetura, riscos e critérios de aceite.
- **Feature:** um arquivo por Feature, na pasta do Épico, com ID, Épico, Spec a que pertence, status, Handoffs associados e critérios de aceite — derivados da Spec e dos Handoffs, sem duplicar o texto da Spec. A pasta dá o contexto de qual Spec a Feature pertence. Lacuna de origem (ex.: Feature sem seção na Spec) é registrada no arquivo, não preenchida com conteúdo inventado.
- **Handoff:** um arquivo por ordem de trabalho, na pasta do Épico, com contexto, escopo, entregáveis, critérios de aceite, restrições e decisões aplicáveis.
- **Walkthrough:** um arquivo por entrega, com o que foi feito, como foi verificado, desvios e pendências.

Um registro aceito é imutável: correção posterior é um novo registro, que referencia o anterior.

## 10. Cópias, sync e lock

- **Um autor por conteúdo.** Cópias são geradas pela ferramenta e não se editam.
- **`cadence sync --check`** é o verificador executável dos princípios 1, 2 e 9: compara o hash de cada cópia com o hash da fonte e com o lock e falha em qualquer divergência, declarando os princípios na saída. Cópia divergente quebra o CI.
- **`cadence sync`** regenera as cópias a partir da fonte. Nunca edite uma cópia à mão para corrigir divergência. O `sync` não cria nem altera a estrutura de registros do projeto: quem instala a estrutura é o `init`, e quem a preserva nas reexecuções também.
- **`cadence.lock`** registra a versão do pacote que a instância usa, com hash de método, templates e ferramenta instalada (`roots.ferramenta_instalada`): a instalação é autossuficiente e a cópia externa aprovada é a conferência independente.

## 11. Caminhos e layout

Todos os caminhos do repositório vêm do registro único de layout (`layout.json`). Documentos citam o nome lógico (por exemplo, `registros.decisoes`), nunca o caminho escrito à mão. Mudança de layout exige um commit que toque fonte, template e teste juntos.

## 12. Templates e fronteira de executor

Os templates instaláveis vivem em `roots.templates` e são agnósticos: nenhum nome próprio de projeto, pessoa ou empresa — só papéis e campos genéricos, com teste executável dessa promessa. A cópia instalada não se edita; copie o template para o projeto e complete o perfil local. Além dos templates de registro (Spec, Feature, Handoff, Walkthrough, decisão e ADR), o pacote traz três perfis de projeto:

Os três perfis de projeto são **impostos** em todo projeto cliente, sem opção de pular nenhum: o `init` cria a cópia preenchível de cada um em caminho canônico do layout, o preenchimento após o `init` é obrigatório e o gate (grupo `perfis`) verifica presença e preenchimento com achado bloqueante nomeando perfil e lacuna.

- **`project-context`** (`registros.contexto`, arquivo `project-context.md` em qualquer instalação, sem localização do nome): síntese específica do projeto, fontes de verdade e estado, por captura com evidência e entrevista ao Operador, nunca por inferência. Estado `INCOMPLETO` reprova no gate e bloqueia trabalho dependente de fonte de verdade ainda não determinada.
- **`code-signature`** (`registros.assinatura_codigo`, arquivo `code-signature.md` em qualquer instalação, sem localização do nome): organização por domínio, divisores `CONTRACTS`/`GUARDS`/`EXECUTION` nesta ordem, limite de 30 linhas por unidade executável e Tier 2 por risco, com mapeamento local de linguagem, sintaxe de comentário e ferramentas sem enfraquecer o núcleo.
- **`security-compliance`** (`registros.seguranca_conformidade`, arquivo `security-compliance.md` em qualquer instalação, sem localização do nome): controles fixos de segurança sobre NIST SSDF e OWASP, com perfil local de ferramentas, comandos e aplicabilidade sem remover controle; falha ou não execução de verificação obrigatória bloqueia a conclusão da Feature, salvo exceção registrada e aprovada pelo Operador com risco, justificativa, escopo e prazo.

O núcleo fixo de cada perfil é delimitado por marcadores `nucleo-fixo` e registrado por hash no lock; agente só escreve nas áreas locais delimitadas por marcadores `area-local`. O gate compara o núcleo preenchido contra o template original somente leitura, fail-closed: núcleo alterado, removido ou enfraquecido, marcador apagado e escrita fora da área local reprovam. Mudança legítima do núcleo só por nova versão do pacote ou por aceite específico do Operador do projeto cliente — decisão `Accepted` em arquivo nomeado pelo próprio ID, com campo ID idêntico, decisor nomeando o Operador e linha explícita com perfil e SHA-256 do núcleo aceito, sem reutilização de decisão de outro assunto — com o lock atualizado pelo comando `cadence perfis aceitar-nucleo`. O gate verifica presença, estrutura e preenchimento estrutural; não verifica veracidade semântica.

Qualquer plataforma que execute um Handoff cumpre a mesma interface mínima — entrada, escopo permitido, permissões escopadas pelo Operador, entrega com Walkthrough e verificação por agente distinto — definida no documento da fronteira agnóstica de executor, em `roots.metodo`. Qual implementação está verificada, e qual está deferida e não verificada, o projeto registra em decisão própria, com evidência.

## 13. Hook por repositório

Depois de instalar a estrutura no projeto, instale o hook de pré-commit no repositório:

```sh
cadence hook install --target <projeto>
cadence hook verify --target <projeto>
cadence hook uninstall --target <projeto>
```

O `install` gera o arquivo do hook em `roots.hooks`, versionado com o projeto, e ativa o hook por configuração local do repositório (`core.hooksPath`). Nenhuma configuração global é criada ou exigida, e cada clone instala o seu. Reexecutar o `install` é idempotente sem conflito. Com conflito, o hook é imperativo (decisão do Product Owner, EPC-007): instalado o CADENCE, ele é a nova autoridade — hook divergente, symlink no caminho canônico e configuração local apontando para outro lugar (hook legado ativo) são removidos/substituídos pelo canônico sem decisão do Operador, no `init`, no `migrate` e no `install`, com registro do encontrado, de onde apontava, do que foi posto no lugar e da proveniência no histórico; bytes divergentes são preservados no histórico como evidência não executável. O registro (`hook-substituicoes.json`) grava a intenção `em-andamento` antes da substituição e só conclui depois do canônico ativo; conflitos usam `tipo`/`encontrado`/`apontava_para` e `posto_no_lugar.core_hooks_path`. Alvo fora de repositório Git declara o hook não instalado; registro corrompido ou caminho não-regular em repositório Git falha fechado no `init`/`migrate`/`install`, sem apagar não-regular. O `uninstall` continua removendo só o que é do CADENCE.

O `verify` é somente leitura: confere arquivo presente, conteúdo idêntico ao canônico gerado pela ferramenta, bit executável onde o sistema o exige e configuração local apontando para o hook. Divergência sai com exit diferente de zero, nomeando o que divergiu. Cópia gerada não se edita; hook divergente se corrige reinstalando: o `install` imperativo substitui o conflito, preserva os bytes no histórico e registra o encontrado. O `uninstall` não remove divergente.

O `uninstall` é reversível e idempotente: remove só o arquivo canônico e, sem hooks de terceiros no mesmo diretório, a configuração local do CADENCE. Havendo hooks de terceiros no mesmo diretório, mantém diretório e configuração local — remover a configuração os desativaria — e sai só o arquivo canônico. Hook divergente é preservado com erro nomeado na desinstalação, e desinstalar o que não está instalado não é erro.

Antes de cada commit, o hook confere a estrutura instalada: lock coerente com a instância e registro de IDs legível. Cópia gerada divergente do lock bloqueia o commit localmente, com o achado nomeado. É controle procedural e contornável por quem commita — conveniência local, não barreira. A autoridade do controle é o gate no CI, que roda em todo push e pull request.

## 14. Verificadores executáveis por princípio

Regra que importa vira verificador executável (Método, princípio 8): cada regra dos princípios 1, 2, 5, 6, 7 e 9 — a imposição dos três perfis de projeto e a guarda contra `.env` versionado — tem um verificador com exit code e evidência reproduzível. Rode o gate determinístico (em `roots.ferramenta`) inteiro ou um grupo por vez:

```sh
gate
gate --only aceite
gate --target <projeto>
cadence sync --check
```

Com `--target <projeto>`, o gate audita um consumidor externo instalado a partir do repo do método: ids, sync, topologia, aceite, perfis e segredos sobre os registros e a instância do consumidor. O grupo `segredos` reprova arquivo `.env` versionado ou não ignorado pelo Git em qualquer caminho do projeto, exceto o nome exato `.env.example`; `.env` local ignorado pelo Git é o uso legítimo e passa. Os grupos docs e espelhos só fazem sentido no repo do método e são declarados como ignorados na saída; alvo inexistente ou sem registro instalado falha fechado.

Exit 0 é o estado íntegro, com a saída declarando o que foi conferido; divergência sai com exit diferente de zero nomeando princípio, arquivo e divergência. O mapa vigente é o mesmo do Método (princípio 8):

| Princípio | Verificador | O que confere | Exit e evidência |
|---|---|---|---|
| 1 | `cadence sync --check` e gate, grupo `espelhos` | Cópia gerada divergente da fonte; espelho divergente do autor (fonte única) | Divergência sai com exit diferente de zero nomeando princípio, arquivo e os dois lados; sucesso declara os princípios conferidos |
| 2 | `cadence sync --check` (grupo `sync` do gate) | Hash de cada cópia contra a fonte e contra o lock | Exit diferente de zero em qualquer hash divergente, nomeando o arquivo; reparo é `cadence sync`, nunca editar a cópia |
| 5 | Gate, grupo `topologia` | Um arquivo por registro: Handoffs, Walkthroughs e Features em pastas por Épico, um arquivo por FTR, sequência sem lacuna | Exit diferente de zero nomeando o registro fora da topologia, duplicado ou com lacuna |
| 6 | Gate, grupo `ids` | Registro único de IDs válido e nenhum ID afirmado sem registro ou repetido | Exit diferente de zero nomeando o ID sem registro, repetido ou fora do formato vigente |
| 7 | Gate, grupo `aceite` | Decisão, ADR ou Spec `Accepted`/`Rejected` com Decisor e Evidência preenchidos (na Spec, Aprovação combinada) | Exit diferente de zero nomeando registro e campo que falta; `Proposed` sem os campos passa |
| 8 | Gate, grupos `perfis` e `segredos` | Os três perfis impostos presentes, preenchidos sem placeholder nem `INCOMPLETO` e com o núcleo íntegro contra o original somente leitura e o hash do lock; nenhum arquivo `.env` versionado ou não ignorado pelo Git, exceto o nome exato `.env.example` | Exit diferente de zero nomeando perfil e lacuna ou trecho, ou o caminho do `.env`; exceção de núcleo só registrada do Operador, reconferida contra a decisão |
| 9 | `cadence sync --check` (grupo `sync` do gate) | Instância — método, templates e ferramenta instalada — contra a versão e os hashes registrados em `cadence.lock`; a cópia externa aprovada é a conferência independente da ferramenta instalada | Exit diferente de zero nomeando a divergência do lock; sucesso declara cópias, hashes e lock conferidos |

Na prática: decisão, ADR ou Spec só sai de `Proposed` com Decisor e Evidência preenchidos — o grupo `aceite` reprova o aceite sem um dos dois, nomeando o campo que falta, e campo vazio ou placeholder de template conta como não preenchido. Na Spec, o campo combinado Aprovação (decisor, data e evidência) preenchido satisfaz os dois. Cada verificador é provado por teste que planta a divergência da sua regra e afirma o exit vermelho, além do estado íntegro verde; princípio sem verificador nomeado no mapa é achado, não omissão silenciosa.

## 15. Orientação aos agentes e automação opcional

O CADENCE sugere o caminho aos agentes; não é automação de execução
própria. O documento de orientação aos agentes, em `roots.metodo`,
traz o contrato de fronteira, os papéis, a ordem de trabalho e a
evidência esperada, agnósticos de plataforma. Na instalação, a
orientação inicial gerada em `registros.orientacao` bifurca pelo que
foi detectado no projeto: com integração local entre agentes e
sistemas, use os caminhos do CADENCE — Handoffs, Walkthroughs e
registros — diretamente por ela, sem automação nova; sem
integração, a sugestão é automação com n8n como adaptador opcional
fora do núcleo, reaproveitando quarentena fail-closed, contrato de
transporte, permissões escopadas e revisão por agente distinto. A
sugestão não instala nem prova automação; o caminho manual pelos
mesmos registros continua válido. A orientação inicial também
declara a calibração da adoção e, havendo, a detecção do método
legado TRAMA: arquivos adotados para o histórico, evidência
declarada sem movimentação, escopo da detecção e a regra de que
conteúdo legado não é vigente sem decisão registrada do projeto.

## 16. Tríade de implantação

Implantar o CADENCE num projeto segue o rito da Tríade de
implantação (Método, § 8). Este guia resume o uso; as regras
vigentes são as do Método.

**As cinco Tríades:**

- **Initium (Abertura):** qual problema o software resolve, quem
  vai usar e como o usuário faria a ação principal na tela.
- **Terminus (Fechamento):** Definition of Done, restrições
  inegociáveis e o que ficará de fora.
- **Trivium (Variáveis):** projeto em desenvolvimento (análise
  do repositório confirmada com o negócio), projeto novo
  (entrevista técnica norteada pelas perguntas) ou projeto com
  método anterior/legado (leitura do histórico como evidência e
  calibração, nunca como vigente sem decisão registrada).
- **Tríade de Agentes:** Tyché (Product Manager — Initium,
  Terminus, MVP, roadmap, dimensionamento e sugestão de
  especialistas), Kallista (Product Designer — fluxo da ação
  principal e protótipo no Figma) e Daedalus (Arquiteto —
  viabilidade, stack com alternativas, estimativa e diagramas
  Figma/FigJam).
- **Tríade de Segurança:** Argos (segurança — superfícies,
  vulnerabilidades, proteções e verificações oficiais da stack
  declaradas no `security-compliance`), Ordo (governança —
  donos, regras, rastreabilidade, Notion e quadro kanban como
  espelho) e Themis (conformidade — privacidade, framework do
  Método, terceiros, matriz de controles e evidências).

**Sequência:** classifique a variável no Trivium; capture
evidência ou entreviste conforme a variável; responda Initium e
Terminus com estado declarado por item; a Tríade dimensiona
porte e risco com justificativa registrada; produza os
entregáveis por papel conforme o porte e colha a aprovação do
Operador; a Tríade sugere especialistas e o Operador provisiona
orientações e SKILLs; preencha os três perfis impostos, rode o
gate até verde e ative o hook. Implantação concluída, a operação
pelo Método começa.

**Dimensionamento:** quem dimensiona é a Tríade, com evidência —
o Operador sugere, e divergência dele vira decisão registrada
assumindo o risco nomeado. **Pequeno:** um agente acumula papéis
com registros separados, um olhar de segurança registrado;
critério típico de poucos usuários, sem dados pessoais, sem
exposição externa e sem regulação. **Médio:** Tríade de Agentes
completa, Argos e Ordo ativos, Themis sob demanda; usuários
reais, dados que importam, terceiros ou legado. **Grande:**
Tríades por completo, Themis incluída e revisão cruzada
obrigatória; exposição pública, regulação, múltiplas equipes ou
risco reputacional. Em Pequeno e Médio, gatilhos declarados —
dados pessoais, exposição externa, regulação, terceiros, stack
que justifique — ativam papéis além do nível. Em Grande, equipe
completa é o padrão: o porte é o gatilho, e dispensar papel
exige decisão registrada do Operador assumindo o risco. O nível
é revisável quando o projeto crescer, e executor nunca revisa o
próprio entregável em porte algum.

**Entrada única, papéis e pós-instalação:** a orientação
inicial gerada em `registros.orientacao` é a entrada única e
curta do projeto — o primeiro arquivo que qualquer plataforma
ou harness lê, apontando para registros, os três perfis
impostos e os papéis. Papel é contrato escrito versionado no
projeto, não agente de plataforma: a IA assume o papel
atribuído pelo Handoff pela duração da tarefa. Harness com
subagentes: delegação a subagentes, um Handoff por papel ou
tarefa. Sem subagentes: acumulação sequencial pela mesma IA,
um papel por vez, troca declarada e registros separados por
papel. Revisão distinta é obrigatória nos dois casos; sem
revisor distinto, o aceite para e aguarda o Operador.
Adaptador de plataforma é opcional e fica fora do núcleo: no
máximo, o arquivo nativo da plataforma aponta para a entrada
única. Executado o `init`, a própria saída do instalador
nomeia o próximo passo e a entrada única traz a sequência
pós-instalação determinística em dez passos — ler a entrada e
os contratos; confirmar o estado instalado; classificar o
Trivium; responder Initium e Terminus com estado declarado;
dimensionar e declarar gatilhos, papéis ativos e modo de
execução; emitir Handoff por papel antes de executar;
executar os entregáveis na ordem dos papéis com revisão
distinta; sugerir especialistas e aguardar provisionamento;
preencher os perfis, gate verde e hook verificado; só então
alocar o primeiro Épico — executada na ordem, sem depender da
compreensão do agente, com parada registrada em lacuna ou
contradição (Método, § 8.10 e § 8.11).

**Entregas e ferramentas:** cada papel entrega no formato do seu
template em `roots.templates` (`triade-tyche.md`,
`triade-kallista.md`, `triade-daedalus.md`, `triade-argos.md`,
`triade-ordo.md`, `triade-themis.md`), copiado como registro do
projeto — a cópia instalada é referência somente leitura.
Figma/FigJam, Notion, quadro kanban e ferramenta de gestão são
ferramentas padrão definitivas como **espelho/interface**: a
**SSoT continua sendo o repositório**, nos registros do Método.
Espelho desatualizado é defeito de governança de Ordo, nunca
fonte alternativa. Especialista só nasce por sugestão
justificada da Tríade e provisionamento do Operador: nenhum
agente nasce por decisão autônoma.
