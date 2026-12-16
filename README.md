# CADENCE — cadence-trias

**Governança para entregas feitas com IA: aprovação, evidência e rastreabilidade aplicadas por código, do início do projeto até a mudança em produção.**

## O problema

Agentes de IA escrevem código rápido. O que eles não fazem sozinhos:

- **Manter contexto.** Cada sessão começa do zero; decisões tomadas ontem somem, e o agente improvisa onde deveria seguir o combinado.
- **Entregar com evidência.** "Pronto" vira afirmação, não prova. Ninguém sabe o que foi verificado, com quais comandos, nem o que ficou pendente.
- **Respeitar fronteiras.** Sem ordem de trabalho escrita, o executor decide escopo, arquitetura e risco por conta própria — e revisa o próprio trabalho.
- **Deixar rastro auditável.** Meses depois, não há como responder "por que isso mudou, quem aprovou e com base em quê?".

O resultado é velocidade sem governança: retrabalho, regressão silenciosa e um projeto que ninguém — pessoa ou IA — consegue retomar com confiança.

## O que é o CADENCE

O CADENCE é um sistema de gestão que governa entregas feitas com IA. Ele combina um **método escrito** (papéis, fluxo e registros), **templates agnósticos** e uma **ferramenta determinística** que verifica por código se as regras estão sendo cumpridas. Não é um agente, não é um framework de automação e não depende de nenhuma plataforma de IA específica: qualquer IA, em qualquer harness, assume um papel pelo contrato escrito no projeto.

## Como funciona

**Planejamento em ritmo fixo.** O trabalho se organiza em **Épico > Spec > Feature > Tarefa**. Cada Épico tem uma Spec; cada Feature tem critérios de aceite; o próximo Épico só começa após a aprovação do anterior pelo dono do projeto, em um gate de fechamento autossuficiente — contexto, evidências e o que muda se aprovar ou rejeitar, item a item.

**Ordem de trabalho e evidência.** Nenhuma execução começa sem **Handoff**: contexto, escopo, entregáveis, critérios de aceite e restrições, escritos por quem coordena — o executor nunca escreve a própria ordem. Nenhuma entrega entra em revisão sem **Walkthrough**: o que foi feito, como foi verificado (comandos e saídas, não afirmações), desvios e pendências.

**Revisão distinta, sempre.** Quem executa nunca revisa o próprio entregável. O revisor é outro agente — ou outra pessoa — e produz artefato próprio de revisão, com veredito e evidência.

**Gate determinístico.** Regra que importa vira verificador executável. O gate confere IDs, topologia de registros, hashes de cópias geradas, layout, perfis obrigatórios e critérios de aceite estruturais — e falha fechado (*fail-closed*): na dúvida, recusa sem tocar em nada e nomeia o reparo. Nada de "confia que está certo".

**Tríade de implantação.** Ao adotar o CADENCE, um rito padrão enquadra o projeto: papéis de produto, design e arquitetura (Tyché, Kallista, Daedalus) e de segurança, governança e conformidade (Argos, Ordo, Themis) produzem os entregáveis de implantação, com dimensionamento Pequeno/Médio/Grande decidido com evidência. Papel é contrato escrito e versionado, não agente de plataforma.

**Instalador agnóstico.** O `init` gera a estrutura completa dentro do seu projeto — método, templates, ferramenta, registros e lock com hashes — sem clone de repositório e sem nome de pessoa, empresa ou plataforma no conjunto instalado. Registros pré-existentes são adotados como histórico com proveniência, e a numeração continua de onde estava: nunca reinicia do 1, nunca sobrepõe um ID antigo.

**Segurança e conformidade por desenho.** Três perfis são impostos na instalação, sem opção de pular: `project-context`, `code-signature` e `security-compliance`. O núcleo de cada um é travado por hash no lock e conferido pelo gate; placeholder ou núcleo enfraquecido reprova. O preenchimento acontece só nas áreas locais delimitadas do seu projeto.

## Pontos fortes

- **Fail-closed por padrão.** Ambiguidade, conflito ou divergência recusam a operação sem efeito colateral e nomeiam o próximo passo. Improviso em governança é tratado como defeito, não como atalho.
- **Evidência antes de aceite.** Decisão sem evidência e sem decisor não sai do estado proposto. Walkthrough sem verificação executada não entra em revisão.
- **Uma fonte de verdade.** Cada conteúdo tem um autor; cópias são geradas pela ferramenta e conferidas por hash. Cópia editada à mão quebra a verificação — e o reparo é regenerar, nunca editar a cópia.
- **Um arquivo por registro.** Decisão, ADR, Spec, Feature, Handoff e Walkthrough vivem em arquivos próprios, com IDs alocados pela ferramenta. Nada de tabela compartilhada colidindo em todo merge.
- **Agnóstico de plataforma.** O CADENCE sugere o caminho aos agentes — papéis, ordem de trabalho, registros e evidência esperada. Automação de execução, se você quiser, é adaptador opcional fora do núcleo.
- **Sem dependências.** A ferramenta é Python 3.10+ usando só a biblioteca padrão. Roda em Windows e Linux, e a instalação é autossuficiente: depois do `init`, operar e verificar não exige a pasta externa do pacote.

## Início rápido

Requisito: Python 3.10 ou superior.

```bash
# 1. Instale o CADENCE no seu projeto
python pacote/cadence/cadence.py init --target /caminho/do/seu/projeto

# 2. Leia a orientação inicial gerada e siga a sequência pós-instalação
#    registros/orientacao-inicial.md

# 3. Preencha os três perfis impostos nas áreas locais delimitadas
#    registros/project-context.md
#    registros/code-signature.md
#    registros/security-compliance.md

# 4. Aloque o primeiro Épico (IDs nunca são criados à mão)
python pacote/cadence/cadence.py id alloc --type EPC --target /caminho/do/seu/projeto
```

O `init` é idempotente: reexecutar preserva registros, IDs e perfis preenchidos, e cria o que faltar. Conflito falha sem apagar nada. Migração entre versões (`migrate`, com `--dry-run` para declarar o plano antes de escrever) e desinstalação completa (`uninstall`, com inventário exato antes de remover) fazem parte do mesmo instalador.

Documentação: [adoção](docs/adocao.md) · [exemplos](docs/exemplos.md) · [método](pacote/metodo/metodo.md) · [guia de uso](pacote/metodo/guia.md) · [changelog](CHANGELOG.md)

## Evidências

Números verificáveis deste repositório e do histórico de releases:

- **8 releases publicadas** em sequência (1.0.0 a 1.4.0), cada uma com
  artefato e checksum SHA-256, sem quebra de contrato entre instalações 1.x.
- **Migração provada entre todas as versões 1.x** para a 1.4.0
  (1.0.0, 1.1.0, 1.1.1, 1.2.0, 1.3.0, 1.3.1 e 1.3.2 → 1.4.0), com plano
  declarado antes de escrever e preservação byte a byte dos registros.
- **Correções nascidas de campo:** as versões 1.1.1 a 1.4.0 são, em sua
  maioria, correções de defeitos encontrados em instalações reais de
  projetos com registros pré-existentes — incluindo adoção de corpora com
  centenas de registros legados, reconciliação de numeração sem
  sobreposição e gate conferindo identidade histórica sem cobrar o literal
  antigo.
- **Suíte pública neste repositório:** testes standalone do instalador,
  da alocação de IDs e do gate, rodando em CI em Windows e Linux a cada
  push e pull request.
- **Zero dependências de runtime:** Python 3.10+ só com biblioteca padrão.

## Maturidade

A versão mais recente publicada é a **v1.4.0**, e o desenvolvimento segue ativo, com correções de campo frequentes a partir de uso real em projetos pessoais e corporativos. O método e os templates são versionados e identificáveis pelos hashes do lock de cada instalação. Limites conhecidos são declarados nas notas de cada release — o CADENCE prefere nomear o que não faz a prometer o que não prova.

## O que o CADENCE não é

- **Não é um agente de IA** nem substitui o seu: ele governa o trabalho dos agentes que você já usa.
- **Não é automação de pipeline.** Ele sugere o caminho e verifica o resultado; executar agentes em sequência é adaptador opcional, fora do núcleo.
- **Não é um gerenciador de tarefas genérico.** O foco é governança de entregas com IA: aprovação, evidência e rastreabilidade.
- **Não verifica verdade semântica.** O gate prova estrutura, presença, hash e critérios formais. Julgamento de conteúdo continua sendo de quem revisa — por isso a revisão distinta é obrigatória, não opcional.

## Licença

Copyright 2026 Bruno César Pereira Barreto.

Licenciado sob a [Apache License, Version 2.0](LICENSE). Você pode usar,
copiar, modificar e redistribuir, inclusive comercialmente, mantendo os
avisos de copyright e de licença.

O nome **CADENCE**, o nome **cadence-trias** e a identidade da Tríade não
são licenciados: a licença cobre o código, o método e os templates, não a
marca. Uso do nome para descrever a origem de um trabalho derivado é
permitido de forma razoável e costumeira, conforme a seção 6 da licença.
