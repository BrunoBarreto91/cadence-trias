# Changelog

Todas as mudanças relevantes do CADENCE, da mais recente para a mais antiga.
Versões seguem versionamento semântico; a tag da release e a versão do
pacote registrada no lock de cada instalação nomeiam a mesma entrega.

## [1.4.0] — 2026-12-15

Atualização minor: correção de fonte única da normalização de ID legado e
comando novo de sondagem, sem quebra de contrato com instalações 1.x.

- **Fonte única de normalização de ID legado:** a tradução da forma legada
  de Spec para a forma vigente é definida uma vez e consumida pelo gate e
  pelo adotador/reconciliador. Largura maior do número e ID nu sob pasta
  de Épico resolvem pela mesma equivalência. Ambiguidade real continua
  fail-closed: ID ausente, ID nu com dois escopos e forma fora do
  canônico seguem achado ou recusa, sem tocar em nada.
- **Comando novo `cadence sondar-legado [--target <dir>] [--json]`:**
  sondagem somente leitura do legado, antes da instalação (sem lock) e
  depois dela. Relata famílias e contagens, formatos de ID, o que seria
  adotado, declarado sem mover ou fora de escopo, conflitos, próximo ID
  por escopo e hook encontrado. Conflito que a adoção recusaria é
  relatado com exit diferente de zero, sem tocar em nada.
- **Sondagem × dry-run:** sondagem é diagnóstico de cenário; `--dry-run`
  é plano de execução de um comando que escreveria. Sequência operacional:
  sondar, ler o relatório, reconciliar.

## [1.3.2] — 2026-12-15

Correção de campo do critério de adoção, sem comando, perfil ou capacidade
nova de método.

- Escopo do contador de Handoff/Walkthrough passa a ser Épico+Feature:
  o mesmo nome em Épicos diferentes adota sem colisão.
- Varredura completa do corpus legado, família a família, na adoção.
- Ambiguidade real continua fail-closed, sem tocar em nada.

## [1.3.1] — 2026-12-15

Correção de campo do critério de adoção.

- Critério de ID de Handoff/Walkthrough corrigido na adoção de registros
  pré-existentes.
- Ambiguidade real continua fail-closed, sem tocar em nada.

## [1.3.0] — 2026-12-15

Atualização minor: correções de campo da instalação, compatível com
instalações 1.x.

- Instalação autossuficiente: método, templates e a própria ferramenta
  são instalados dentro do projeto; operar e verificar não exige a pasta
  externa do pacote.
- Hook de pré-commit imperativo: `init`, `migrate` e `hook install`
  conferem e impõem o hook do CADENCE, substituindo hook legado
  conflitante com registro do encontrado.
- Reconciliação de legado pós-instalação por comando oficial, com
  histórico, manifest, proveniência e numeração continuada.

## [1.2.0] — 2026-12-15

Atualização minor: capacidade nova compatível, sem remover nem inverter
regra vigente.

- Tríade de implantação: rito padrão de adoção com papéis de produto,
  design, arquitetura, segurança, governança e conformidade, e
  dimensionamento Pequeno/Médio/Grande decidido com evidência.
- Seis templates por papel instalados na instância.
- Papel como contrato: qualquer harness assume o papel atribuído pelo
  Handoff; revisão distinta obrigatória, inclusive em acumulação
  sequencial de papéis.
- Entrada única e sequência pós-instalação determinística.

## [1.1.1] — 2026-12-14

Correção de campo do instalador, sem capacidade nova de método.

- Adoção de legado identificável em `.agents/` na primeira instalação,
  com manifest, hash e proveniência.
- Nomes canônicos dos três perfis impostos, sem localização; cópia com
  nome traduzido é renomeada preservando o preenchimento.

## [1.1.0] — 2026-12-14

- Três perfis impostos como arquitetura do programa:
  `project-context`, `code-signature` e `security-compliance` instalados
  obrigatoriamente pelo `init`, com núcleo travado por hash no lock e
  conferido pelo gate.
- Migração entre versões: `migrate --dry-run` declara o plano sem
  escrever; `migrate` regenera instância e lock preservando registros,
  histórico e perfis preenchidos, fail-closed em divergência.
- Desinstalação completa: `uninstall` declara o inventário exato antes de
  remover; registros e perfis preenchidos são preservados por padrão.
- Endurecimentos: guarda do gate contra arquivos de segredo e demais
  proteções de contenção no alvo.

## [1.0.0] — 2026-12-14

Primeira release.

- Método e templates congelados para a v1.0: papéis,
  Épico > Spec > Feature > Tarefa, Handoff como ordem de trabalho,
  Walkthrough como evidência, um arquivo por registro, IDs alocados pela
  ferramenta e gate determinístico.
- Instalador agnóstico: `init` idempotente e fail-closed gera a estrutura
  dentro de qualquer projeto, pessoal ou corporativo, sem clone do
  repositório de origem.
- Adoção de pré-existentes: registros e numeração prévios adotados como
  histórico com proveniência, numeração continuada sem sobreposição.
- Orientação bifurcada: com integração local detectada, os caminhos do
  CADENCE são usados diretamente; sem integração, automação é sugerida
  como adaptador opcional fora do núcleo.
- Verificação por código: cópias conferidas por hash, gate determinístico
  e hook de pré-commit por repositório.
