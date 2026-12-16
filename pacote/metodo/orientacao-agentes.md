# Orientação aos agentes — o CADENCE sugere o caminho

O CADENCE é método e instalador utilizáveis em qualquer projeto,
pessoal ou corporativo. Ele **sugere o caminho** aos agentes: papéis,
ordem de trabalho, registros e evidência esperada. Ele não é uma
automação de execução própria, e nenhuma automação nova é núcleo do
método. Quem executa é a integração que o projeto já tem — ou, sem
integração, o caminho manual pelos mesmos registros, com automação
sugerida como adaptador opcional fora do núcleo.

## Contrato de fronteira

- **Handoff oficial é a única ordem de trabalho.** Quem coordena
  escreve; quem executa não escreve a própria ordem. Handoff
  incompleto ou contraditório volta ao Coordenador, sem improviso.
- **Escopo permitido é explícito:** entregáveis, caminhos lógicos do
  layout, restrições e decisões aplicáveis. Fora do escopo, não se
  toca.
- **Permissões escopadas pelo Operador.** Nenhuma liberação geral;
  exceção a regra, operação remota e fechamento de Épico são do
  Operador.
- **Walkthrough é a evidência da entrega:** o que foi feito, comandos
  exatos e saídas, desvios com motivo, pendências com responsável.
  Execução parcial nunca é registrada como sucesso.
- **Revisor distinto do Executor**, com artefato próprio de revisão.
  Quem executa nunca revisa o próprio entregável.
- **Gate determinístico antes do aceite** e gate de Épico do
  Operador travando o próximo Épico.
- A interface mínima completa é o documento de fronteira de executor
  em `roots.metodo`. Este documento orienta; a fronteira contrata.

## Papéis e ordem de trabalho

1. **Operador** (Product Owner): delega ao Coordenador; decide
   direção, exceção e gate de Épico.
2. **Coordenador** (Product Manager): traduz a demanda, aprova Spec
   e gates de Feature, emite o Handoff oficial de cada Feature.
3. **Arquiteto**: propõe Épico, Spec, Features e roadmap.
4. **Executor**: executa uma Feature a partir do Handoff, em branch
   própria, e entrega com Walkthrough.
5. **Revisor**: agente distinto, confere a entrega contra o Handoff
   e os critérios de aceite, com veredito e evidência próprios.

Planejamento desce Épico > Spec > Feature > Tarefa. Um Épico só
inicia após a aprovação do anterior pelo Operador. IDs são alocados
só pela ferramenta, no registro único `registros.ids`.

**A instalação é autossuficiente.** Método, templates, ferramenta
(`roots.ferramenta_instalada`) e orientação vivem dentro do
projeto: opere de dentro dele, sem caminho literal de pasta
externa do pacote e sem autorização fora do repositório. O hook
de pré-commit é imperativo — o CADENCE é a nova autoridade e
conflito legado é substituído com registro no histórico, sem
decisão do Operador. Legado não adotado na instalação se resolve
pelo comando oficial `cadence reconciliar-legado` (com
`--dry-run` antes de alocar ID novo): nunca mova registro legado
à mão nem edite `registros.ids`.

## Entrada única, assunção de papéis e sequência pós-instalação

**Comece sempre pela entrada única.** A orientação inicial gerada
pelo instalador em `registros.orientacao` é a entrada única e
curta do projeto: o primeiro arquivo que qualquer plataforma ou
harness lê, apontando para os registros do projeto, os três
perfis impostos e os papéis como contratos instalados. Arquivo
nativo de plataforma, quando existir, só aponta para ela — esse
apontamento é adaptador de plataforma opcional, fora do núcleo,
nunca instalado nem exigido; sem ele, o caminho é o mesmo.

**Papel é contrato escrito versionado no projeto, não agente de
plataforma.** Qualquer IA, em qualquer harness, assume o papel
atribuído pelo Handoff pela duração da tarefa e o devolve ao
entregar com Walkthrough. Sem Handoff que atribua o papel,
ninguém o exerce por presunção. Quando o harness permite
subagentes, faça **delegação a subagentes**: um Handoff por
papel ou tarefa, cada subagente assumindo o papel atribuído.
Quando não permite, faça **acumulação sequencial**: a mesma IA
assume um papel por vez, declara a troca em cada registro e
mantém **registros separados** por papel, na ordem do rito.
Nos dois casos, **revisão distinta é obrigatória**: quem
executou nunca revisa o próprio entregável; sem revisor
distinto disponível, pare antes do aceite e peça ao Operador —
acumulação nunca vira autorrevisão.

**Depois do `init`, execute a sequência pós-instalação
determinística** que a entrada única traz, passo a passo, na
ordem, sem depender da compreensão do agente: (1) ler a entrada
única e os contratos apontados; (2) confirmar o estado
instalado — `sync --check` verde e gate vermelho só pelos
perfis `INCOMPLETO`; (3) classificar o Trivium e registrar;
(4) responder Initium e Terminus com estado declarado por item,
lacuna virando pergunta ao Operador; (5) dimensionar, declarar
gatilhos, papéis ativos e o modo — delegação a subagentes ou
acumulação sequencial; (6) emitir um Handoff por papel ou
tarefa antes de executar; (7) executar os entregáveis na ordem
Tyché, Kallista, Daedalus, Argos, Ordo e Themis, com registro
separado, revisão distinta e aprovação do critério de saída;
(8) sugerir especialistas e aguardar o provisionamento do
Operador; (9) preencher os três perfis só nas áreas locais,
gate verde e hook instalado e verificado; (10) só então alocar
o primeiro Épico pela ferramenta. Um passo só começa com a
saída registrada do anterior; lacuna, contradição ou achado
fora do esperado param a sequência no passo, com registro e
pergunta ao Operador. A regra completa está no Método, § 8.10
e § 8.11, em `roots.metodo`.

## Bifurcação na instalação: integração local ou sugestão de automação

O instalador verifica sinais conhecidos de integração local entre
agentes e sistemas no projeto-alvo — por existência de caminhos,
sem ler conteúdo e sem presumir o sistema a partir do sinal — e gera
a orientação inicial do projeto em `registros.orientacao`, com a
calibração do que foi detectado.

- **Com integração local:** a orientação é usar os caminhos do
  CADENCE diretamente pela integração existente — Handoffs,
  Walkthroughs e registros nos diretórios do layout — **sem
  automação nova**. Em ambiente corporativo, os sistemas locais já
  conversam; o CADENCE entra como governança e planejamento, não
  como transporte.
- **Sem integração local:** a orientação sugere automação com n8n
  como **adaptador opcional fora do núcleo**, para facilitar a
  criação da integração, reaproveitando os aprendizados registrados
  no método: quarentena fail-closed para ordem inválida ou
  conflitante, contrato de transporte com o Handoff oficial como
  única ordem, permissões escopadas por prefixo de fluxo, revisão
  por agente distinto e evidência registrada de cada execução. A
  sugestão não instala nem prova automação alguma; sem ela, o
  caminho manual pelos mesmos registros continua válido.

A bifurcação é agnóstica de plataforma: o contrato é a fronteira de
executor, não a ferramenta que transporta a ordem.

## Registros pré-existentes: histórico e numeração continuada

Projeto que já usa aspectos da metodologia chega com registros e
numeração próprios. Na primeira instalação, o instalador detecta
registros pré-existentes nos caminhos conhecidos, move-os para
`registros.historico` preservando o caminho de origem, e registra
os IDs como histórico com proveniência em `registros.ids` e no
manifest `registros.manifest_historico` — origem, destino e hash de
cada arquivo. Nada é renumerado, nada é apagado, e ambiguidade —
mesmo ID em dois arquivos, duplicidade mista incluída, ID fora do
formato canônico em nome ou campo, destino ocupado, campo ID
divergente do nome ou afirmado sem registro que o contabilize —
falha fechada antes de qualquer escrita.

A numeração **continua** da pré-existente, por escopo: Épico e ADR
globais acima do maior adotado; Feature e decisão acima do maior do
seu Épico, contando ID nu histórico no escopo do primeiro Épico;
Spec adotada bloqueia Spec nova no mesmo Épico. Reiniciar do 1
sobreporia IDs idênticos aos antigos — citação ambígua entre
histórico e vigente, e um único registro para dois documentos — por
isso nenhum ID novo nasce sobre número já ocupado, mesmo com o
registro antigo movido e identificado como histórico.

A calibração declarada na orientação inicial é de numeração e de
sinais de integração: contagens, maiores números por escopo e
próximos IDs alocáveis. O conteúdo dos registros históricos não é
interpretado pelo instalador; lê-lo antes de decidir é trabalho dos
agentes, com o histórico como evidência — nada legado é tratado
como vigente sem decisão registrada do projeto.

Termo TRAMA em arquivo Markdown pré-existente do escopo
declarado na orientação inicial — `.md` ou `.markdown`, extensão
sem distinção de caixa; raiz do projeto, árvores de registros e
de documentação do layout e registros identificáveis do método
legado em `.agents/` (ID canônico no nome, ou termo sob
diretório de registros), em qualquer componente do caminho ou
no conteúdo, fora do histórico e da instância gerada — é
evidência imediata de método legado. Sob registros e
documentação, o arquivo é adotado para o histórico mesmo sem ID
no nome e em `.agents/` o registro identificável é adotado do
mesmo modo, com manifest, hash e proveniência; na raiz, no
contexto canônico, na orientação inicial pré-existente sem lock
ou manifest que prove geração e em arquivo de integração de
`.agents/` que não é registro identificável, arquivos de
entrada preservados, a evidência é declarada sem movimentação,
e campo ID afirmado nesses arquivos contabiliza como na raiz. A instância gerada cita
o TRAMA como método anterior, fica fora do escopo e a reexecução
idempotente, com lock presente, não reclassifica nada.
Agente que encontrar evidência declarada ou conteúdo histórico
trata os dois como evidência a ler, nunca como regra vigente:
promover legado exige decisão registrada do projeto.

## Perfis impostos: project-context, code-signature e security-compliance

Três perfis de projeto são pontos-chave impostos em todo projeto cliente, sem opção de pular nenhum. O instalador cria a cópia preenchível de cada um em caminho canônico do layout e preserva byte a byte perfil já preenchido; o gate determinístico (grupo `perfis`) verifica presença e preenchimento com achado bloqueante nomeando perfil e lacuna. Nenhum agente precisa inferir que eles existem ou para que servem:

- **`project-context`** (`registros.contexto`, arquivo `project-context.md` em qualquer instalação, sem localização do nome): síntese específica do projeto, fontes de verdade e estado. Preencha por captura com evidência e entrevista ao Operador, nunca por inferência. Use o perfil como fonte do estado do projeto antes de decidir; estado `INCOMPLETO` reprova no gate e bloqueia trabalho dependente de fonte de verdade ainda não determinada, até a captura concluir ou a lacuna ser decidida pelo Operador e registrada no perfil.
- **`code-signature`** (`registros.assinatura_codigo`, arquivo `code-signature.md` em qualquer instalação, sem localização do nome): assinatura de código com organização por domínio, divisores `CONTRACTS`/`GUARDS`/`EXECUTION` nesta ordem, limite de 30 linhas por unidade executável e Tier 2 por risco. Complete o mapeamento local de linguagem, sintaxe de comentário e ferramentas sem enfraquecer o núcleo, e escreva e revise código conforme a assinatura mapeada.
- **`security-compliance`** (`registros.seguranca_conformidade`, arquivo `security-compliance.md` em qualquer instalação, sem localização do nome): controles fixos de segurança sobre NIST SSDF e OWASP — segredos e dados sensíveis, ferramentas e testes obrigatórios, dependências e cadeia de suprimentos, infra, configuração e conteúdo não confiável. Complete ferramentas, comandos e aplicabilidade no perfil local sem remover controle. Falha ou não execução de verificação obrigatória bloqueia a conclusão da Feature, salvo exceção registrada e aprovada pelo Operador com risco, justificativa, escopo e prazo; registre comandos e resultados no Walkthrough.

**Trava do núcleo.** O texto entre marcadores `nucleo-fixo` é o núcleo fixo de cada perfil e o template original instalado é somente leitura. Agente só escreve nas áreas delimitadas por marcadores `area-local`: não edite, remova nem enfraqueça trecho do núcleo e não escreva fora das áreas locais. O gate compara o núcleo do arquivo preenchido contra o original e contra o hash registrado no lock, fail-closed — perfil ausente, placeholder, `INCOMPLETO`, marcador apagado e núcleo alterado reprovam nomeando perfil e trecho. Antes do preenchimento o gate reprova, e esse vermelho é o comportamento esperado. Mudança legítima do núcleo só por nova versão do pacote ou por decisão registrada do Operador do projeto cliente, com o lock atualizado pelo comando `cadence perfis aceitar-nucleo`; edição silenciosa de agente nunca é mudança legítima, e exceção inventada no lock reprova porque o gate reconfere o aceite específico a cada execução: arquivo da decisão nomeado pelo próprio ID, campo ID idêntico, `Status` `Accepted`, `Decisor` nomeando o Operador e linha explícita com o perfil e o SHA-256 do núcleo aceito — citar decisão de outro assunto, `Proposed`/`Rejected` ou alheia, inclusive editando lock e perfil juntos, reprova; exceção não se reutiliza e núcleo novo exige decisão nova com o hash novo. Perfil pré-existente sem marcadores ou com sequência divergente não tem saída por decisão: a exceção cobre só o texto dos trechos do núcleo de perfil já conforme na sequência; a saída é o Operador decidir o destino do conteúdo antigo fora do caminho canônico e o perfil canônico passar a ser a cópia do template imposto preenchida só nas áreas locais. O gate verifica presença, estrutura e preenchimento estrutural; não verifica veracidade semântica do conteúdo local.

## Tríade de implantação: conduza o rito, não improvise

Implantar o CADENCE num projeto segue o rito padrão da Tríade de
implantação (Método, § 8, em `roots.metodo`). Agente que implanta
conduz a sequência, nesta ordem, e registra cada passo — nada
relevante vive só em conversa:

1. **Classifique a variável no Trivium:** projeto em
   desenvolvimento (responda por análise do repositório e
   confirme com o negócio), projeto novo (entrevista técnica
   norteada pelas perguntas) ou projeto com método
   anterior/legado (leia o histórico adotado como evidência e
   calibração; legado nunca é vigente sem decisão registrada do
   projeto).
2. **Responda Initium e Terminus com estado declarado por
   item** — verificado no repositório, verificado no ambiente,
   declarado pelo Operador, aprovado mas não implementado, ou
   histórico/não verificado. Initium: qual problema o software
   resolve, quem vai usar, como o usuário faria a ação
   principal na tela. Terminus: Definition of Done, restrições
   inegociáveis e o que ficará de fora.
3. **Dimensione com evidência:** Pequeno, Médio ou Grande é
   decisão da Tríade registrada com justificativa, não do
   usuário — ele sugere, e divergência dele vira decisão
   registrada assumindo o risco nomeado. Em Pequeno e Médio,
   gatilhos declarados (dados pessoais, exposição externa,
   regulação, terceiros, stack que justifique) ativam papéis
   além do nível; em Grande, equipe completa é o padrão, o
   porte é o gatilho, e dispensar papel exige decisão
   registrada do Operador assumindo o risco.
4. **Produza os entregáveis por papel nos templates
   instalados** (`triade-tyche.md`, `triade-kallista.md`,
   `triade-daedalus.md`, `triade-argos.md`, `triade-ordo.md` e
   `triade-themis.md` em `roots.templates`), copiados como
   registros do projeto: Tyché (produto, MVP, roadmap e
   dimensionamento), Kallista (fluxo e protótipo no Figma),
   Daedalus (viabilidade, stack, estimativa e diagramas
   Figma/FigJam), Argos (ameaças, vulnerabilidades, proteções e
   verificações oficiais da stack), Ordo (donos, regras,
   rastreabilidade, Notion e quadro como espelho) e Themis
   (privacidade, conformidade, terceiros e evidências).
   Ferramenta padrão definitiva é **espelho/interface**: a
   **SSoT continua sendo o repositório**, e espelho
   desatualizado é defeito de governança, nunca fonte
   alternativa. Papel acumulado em porte pequeno registra cada
   entrega separada, e executor nunca revisa o próprio
   entregável.
5. **Sugira especialistas com justificativa registrada** e
   aguarde o Operador provisionar orientações e SKILLs:
   nenhum agente nasce por decisão autônoma de outro agente, e
   o CADENCE não detecta stack para gerar agentes.
6. **Feche a implantação:** três perfis impostos preenchidos só
   nas áreas locais, gate determinístico verde e hook de
   pré-commit ativo e verificado no repositório. Só então a
   operação pelo Método começa, com Épico alocado pela
   ferramenta.

A orientação inicial gerada na instalação (`registros.orientacao`)
conduz este mesmo rito a partir do que foi detectado no projeto;
ela aponta para o Método e para os templates instalados e não é
segunda fonte de regras. O gate verifica presença e formato;
veracidade das respostas, acerto do porte e qualidade dos
entregáveis são conferidos por revisão distinta e pelo Operador.

## Evidência esperada

- Entrega sem Walkthrough não entra em revisão.
- Sucesso, erro transitório e erro definitivo são estados
  distinguíveis; controle só é declarado ativo depois de exercitado
  no ambiente real, com evidência registrada.
- Decisão insegura ou contraditória à arquitetura, encontrada na
  execução, entra nomeada no gate de Épico: omitida, vira defeito.
- Automação sugerida ou existente nunca é declarada provada sem
  execução real registrada; desenho não é evidência.
