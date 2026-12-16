# Adoção do CADENCE — instalação em qualquer projeto

Este documento é o procedimento completo de adoção, de migração
entre versões do pacote e de desinstalação completa (versão do
pacote 1.4.0, atualização minor da fonte única de
normalização de ID legado e da sondagem somente leitura), para
projeto pessoal ou corporativo, sem o autor presente. Ele não exige
clone do repositório do método, publicação central nem conhecimento
fora desta documentação, do guia e do Método 1.0 instalados no
projeto. Exemplos executados dos três perfis — pessoal limpo,
corporativo com integração local e projeto com legado TRAMA — estão
no documento de exemplos (`exemplos.md`, em `roots.docs`).

## 1. O que é instalado, e o que não é

O instalador gera dentro do projeto-alvo, a partir do pacote:

- a instância gerada (`roots.instancia`): Método 1.0, guia,
  orientação aos agentes, fronteira de executor, templates
  agnósticos — incluídos os seis templates da Tríade de
  implantação, um por papel — e a ferramenta completa em
  `roots.ferramenta_instalada`, cópias byte a byte da fonte do
  pacote. A instalação é autossuficiente: depois do `init`,
  operar e verificar (IDs, gate, sync, reconciliação de legado)
  não exige a pasta externa do pacote, caminho literal fora do
  projeto nem autorização fora do repositório;
- `cadence.lock`, com a versão do pacote e o hash de cada arquivo
  instalado;
- o esqueleto de registros (`registros.decisoes`, `registros.adrs`,
  `registros.specs`, `registros.handoffs`, `registros.walkthroughs`,
  `registros.features` e `registros.historico`), o registro único de
  IDs (`registros.ids`), os três perfis impostos criados do template
  para preenchimento obrigatório — `project-context`
  (`registros.contexto`), `code-signature`
  (`registros.assinatura_codigo`) e `security-compliance`
  (`registros.seguranca_conformidade`), sem opção de pular nenhum
  e com nome de arquivo igual ao nome do perfil em qualquer
  instalação, sem localização —
  e a orientação inicial (`registros.orientacao`) gerada a partir do
  que foi detectado no projeto. O `cadence.lock` registra também os
  marcadores e o hash do núcleo fixo de cada perfil.

Automação do repositório de origem **não** é instalada no alvo.
A ferramenta instalada é cópia gerada com hash no lock: não se
edita, e a cópia externa aprovada continua sendo a prova de
procedência e a conferência independente — ferramenta instalada
adulterada que minta sobre o próprio hash é limite declarado. Nenhum código do projeto-alvo sai dele por
esta via, nenhuma configuração global é criada e o instalador não
usa rede: é Python 3.10 ou mais novo, só biblioteca padrão, em
Windows e Linux. O conjunto instalado é agnóstico: nenhum nome de
pessoa, empresa, consumidor ou plataforma específica do autor vaza
para o projeto adotante, e isso é provado por teste automatizado.

## 2. Antes de instalar

1. Obtenha uma cópia aprovada do pacote — o artefato da release ou,
   em projeto interno de empresa, a cópia interna aprovada pelo
   processo da própria empresa, sem publicação central do método e
   sem clone do repositório de origem. A cópia contém o método, os
   templates e a ferramenta; a primeira instalação roda da cópia
   aprovada e instala a ferramenta dentro do alvo, para as
   operações seguintes serem autossuficientes. Confira a procedência da cópia
   pelo canal que a entregou: quem adota sem conferir a origem do
   pacote não tem como distinguir o método de uma cópia adulterada,
   e o lock só prova coerência com a cópia usada na instalação.
2. Faça commit ou cópia de segurança do estado atual do projeto. A
   adoção move registros pré-existentes para o histórico (seção 5);
   o conteúdo nunca é apagado, mas voltar atrás é decisão do
   projeto, não comando do instalador.
3. Procure o termo TRAMA nos arquivos de documentação e registros
   do projeto, incluídos os registros do método anterior guardados
   em `.agents/` (escopo exato na seção 5). Cada ocorrência nesse
   escopo será tratada como evidência de método legado. Se uma
   ocorrência não for legado do método anterior — por exemplo, o
   nome de um produto do próprio projeto — reconcilie antes de
   instalar: a detecção é deliberadamente imediata e não tem
   exceção silenciosa.
4. Verifique se já existem registros com ID no nome ou no campo ID,
   sempre no formato canônico (`DEC-007`, `DEC-007-EPC001`,
   `EPC-001-SPEC-001`). ID duplicado em dois arquivos — duplicidade
   mista como `DEC-007` e `dec-007` incluída —, ID fora do formato
   canônico em nome ou campo (caixa baixa ou mista, número com
   menos de três dígitos, número de Épico fora da largura
   canônica ou separador fora do formato), campo ID divergente do
   nome, campo ID afirmado sem registro que o contabilize e
   destino histórico ocupado fazem a instalação falhar fechada, sem
   tocar nada, nomeando o conflito (seção 5).

## 3. Instalação

Com `<ferramenta>` sendo a pasta da ferramenta dentro da cópia do
pacote obtida e `<projeto>` a raiz do projeto-alvo:

```sh
python <ferramenta>/cadence.py init --target <projeto>
python <ferramenta>/cadence.py sync --check --target <projeto>
# passo obrigatório: preencher os três perfis impostos (seção 3.1)
python <ferramenta>/gate.py --target <projeto>
```

`init` e `sync --check` saem com código 0 na instalação íntegra.
Depois do `init`, os mesmos comandos rodam da ferramenta
instalada dentro do projeto (`roots.ferramenta_instalada`), sem
a pasta externa do pacote. O
`init` instala e declara na saída quantos registros pré-existentes
foram adotados como histórico, se o método legado TRAMA foi
detectado, qual caminho de orientação foi gerado e que os três
perfis impostos aguardam preenchimento. O `sync --check` confere
cópias geradas, hashes e lock, incluindo marcadores e hash do
núcleo dos perfis. O gate confere IDs, sync, topologia, aceite,
perfis e segredos sobre a estrutura instalada — o grupo
`segredos` reprova arquivo `.env` versionado ou não ignorado
pelo Git em qualquer caminho do projeto, exceto o nome exato
`.env.example`; `.env` local ignorado pelo Git passa, e sem
repositório Git a presença de `.env` reprova por falta de prova
de não-versionamento. Entrada do registro de IDs editada à mão
sem `date`/`provenance` reprova no gate e na alocação com a
mesma validação: preencha os dois campos com a data e a
proveniência verdadeiras da entrada, uma única vez. Os grupos
de documentos e
espelhos são do repositório do método e são declarados como
ignorados no alvo. **Antes do preenchimento dos perfis o gate
reprova** — placeholder e estado `INCOMPLETO` são achado
bloqueante nomeando perfil e lacuna — e esse vermelho é o
comportamento esperado da imposição, não defeito da instalação.

### 3.1. Preenchimento obrigatório dos três perfis impostos

Logo após o `init`, e antes de alocar o primeiro Épico ou iniciar
trabalho dependente, preencha os três perfis impostos, só nas
áreas delimitadas por marcadores `area-local`:

- **`project-context`** (`registros.contexto`, arquivo `project-context.md`): síntese específica
  do projeto, fontes de verdade e estado, por captura com
  evidência e entrevista ao Operador, nunca por inferência. Só
  declare o estado suficiente para orientar quando a captura
  concluir; estado `INCOMPLETO` reprova no gate e bloqueia
  trabalho dependente de fonte de verdade ainda não determinada,
  até a captura concluir ou a lacuna ser decidida pelo Operador e
  registrada no perfil.
- **`code-signature`** (`registros.assinatura_codigo`, arquivo `code-signature.md`): assinatura
  de código com organização por domínio, divisores
  `CONTRACTS`/`GUARDS`/`EXECUTION` nesta ordem, limite de 30
  linhas por unidade executável e Tier 2 por risco. Complete o
  mapeamento local de linguagem, sintaxe de comentário e
  ferramentas sem remover, enfraquecer ou contradizer o núcleo;
  perfil sem mapeamento preenchido reprova no gate.
- **`security-compliance`** (`registros.seguranca_conformidade`, arquivo `security-compliance.md`):
  controles fixos sobre NIST SSDF e OWASP — segredos e dados
  sensíveis, ferramentas e testes obrigatórios, dependências e
  cadeia de suprimentos, infra, configuração e conteúdo não
  confiável. Complete ferramentas, comandos e aplicabilidade no
  perfil local sem remover controle algum. Falha ou não execução
  de verificação obrigatória bloqueia a conclusão da Feature,
  salvo exceção registrada e aprovada pelo Operador com risco,
  justificativa, escopo e prazo.

**Trava do núcleo.** O texto entre marcadores `nucleo-fixo` é o
núcleo fixo de cada perfil: não edite, remova nem enfraqueça
trecho algum e não escreva fora das áreas locais. O template
original instalado na instância é somente leitura, e o gate
compara o núcleo do arquivo preenchido contra ele e contra o
hash registrado no lock, fail-closed: perfil ausente, placeholder
em campo obrigatório, seção ou campo fixo removido, marcador
apagado, escrita fora da área local e núcleo alterado reprovam
nomeando perfil e trecho. Mudança legítima do núcleo só por nova
versão do pacote ou por decisão registrada do Operador do projeto
cliente, com aceite específico e não reutilizável: aloque o ID
pela ferramenta e registre a decisão como arquivo nomeado pelo
próprio ID em `registros.decisoes`
(`DEC-NNN-EPCNNN-<slug>.md`), com campo ID idêntico ao nome,
`Status` `Accepted`, `Decisor` nomeando o Operador e uma linha
explícita de aceite com o nome do perfil e o SHA-256 do núcleo
aceito — por exemplo `Aceite de núcleo: perfil code-signature,
nucleo_aceito_sha256 <hash>`. O hash é o do núcleo já alterado no
perfil preenchido; núcleo novo exige decisão nova nomeando o hash
novo. Atualize o lock com `cadence perfis aceitar-nucleo --perfil
<nome> --decisao <DEC-NNN-EPCNNN> --target <projeto>`; o gate
reconfere o aceite a cada execução. Citar decisão existente de
outro assunto, decisão `Proposed`/`Rejected` ou decisão alheia —
inclusive editando lock e perfil juntos — reprova: exceção não se
reutiliza. O gate verifica presença, estrutura e preenchimento
estrutural; não verifica veracidade semântica do conteúdo local —
perfil preenchido com texto falso passa na estrutura e continua
sendo responsabilidade de quem preenche e de quem revisa.

Perfil pré-existente no caminho canônico, sem prova de geração,
nunca é sobrescrito nem movido pelo instalador: é preservado byte
a byte, declarado na orientação inicial e no manifest, e o gate
reprova até ele conformar núcleo e preenchimento ao template
imposto. Decisão do Operador, sozinha, não aprova pré-existente
sem marcadores nem com sequência de marcadores divergente: a
exceção de `aceitar-nucleo` cobre só o texto dos trechos do núcleo
de perfil já conforme na sequência de marcadores, nunca marcador
ausente, apagado ou divergente. A saída é o Operador decidir o
destino do conteúdo antigo fora do caminho canônico (por exemplo,
o histórico, com a decisão registrada como evidência dessa
escolha) e o perfil canônico passar a ser a cópia do template
imposto preenchida só nas áreas locais. Destino ocupado por
diretório ou symlink é conflito que falha fechado no `init`,
nomeando o perfil, sem tocar nada.

Em seguida, leia a orientação inicial (`registros.orientacao`),
rode o gate até sair com código 0 e aloque o primeiro Épico — ou
o próximo, se houve adoção de numeração pré-existente — sempre
pela ferramenta, nunca à mão:

```sh
python <ferramenta>/cadence.py id alloc --type EPC --target <projeto>
```

O hook de pré-commit é imperativo e por repositório: o `init` e
o `migrate` já o instalam quando o alvo é a raiz de um
repositório Git, e o comando continua disponível para cada
clone:

```sh
python <ferramenta>/cadence.py hook install --target <projeto>
python <ferramenta>/cadence.py hook verify --target <projeto>
```

Instalado o CADENCE, ele é a nova autoridade (decisão do Product
Owner, decisão registrada): `core.hooksPath` apontando para hook
legado ou de terceiro, hook divergente e symlink no caminho
canônico são removidos/substituídos pelo canônico sem decisão do
Operador, com registro do encontrado, de onde apontava, do que
foi posto no lugar e da proveniência em
`registros.historico` (`hook-substituicoes.json`); bytes
divergentes são preservados no histórico como evidência não
executável. Contrato do registro: cada evento tem `status`
(`em-andamento` é a intenção gravada antes de preservar ou
substituir qualquer coisa; `concluida` só após hook canônico
escrito e configuração local apontando para ele, e interrupção
no meio é concluída na reexecução), `conflitos` com `tipo`,
`caminho` e `encontrado` — mais `apontava_para`/`resolvido` no
conflito `core.hooksPath` e `preservado_em` quando bytes são
preservados —, `posto_no_lugar` com `hook`, `core_hooks_path`
e `sha256`, e `proveniencia`. Caminho do hook ou do diretório
ocupado por não-regular (diretório, FIFO e afins) falha
fechado com erro nomeado, sem tocar em nada: remover
não-regular é decisão registrada do projeto, não substituição
imperativa. Ele ativa só configuração local do repositório,
nunca global, e é controle procedural: a autoridade do controle
continua sendo o gate. Alvo fora de repositório Git, ou
subdiretório dele, declara o hook não instalado, com o motivo,
sem escrever no pai — essa é a única exceção; em raiz de
repositório Git, registro de substituições corrompido,
não-regular ou configuração ilegível faz `init` e `migrate`
falharem fechados antes de escrever, nunca exit 0 com hook
legado ativo.

Reexecutar o `init` sobre a instalação é idempotente e preserva
registros, IDs, os três perfis preenchidos byte a byte e
orientação, criando o perfil que faltar. Nome de arquivo de
perfil é canônico e igual ao nome do perfil em qualquer
instalação, sem localização: cópia preenchida de instalação
anterior ainda com nome traduzido (`contexto-do-projeto.md`,
`assinatura-de-codigo.md` ou `seguranca-e-conformidade.md`) é
renomeada ao nome canônico pelo `init` idempotente — e pela
migração entre versões, seção 7 — preservando o preenchimento
byte a byte e o hash do núcleo registrado no lock, que registra
template, marcadores e hash do núcleo, não o caminho da cópia.
Os dois nomes presentes ao mesmo tempo são ambiguidade: a
instalação falha fechada sem tocar nada, nomeando os dois
arquivos, porque qual preenchimento vale é decisão do projeto,
nunca presunção do instalador. Conflito — cópia
gerada editada à mão, lock de outro estado do pacote, instância sem
lock, registro de IDs corrompido, caminho da estrutura ocupado —
falha sem apagar nada e nomeia o reparo quando ele existe.

### 3.2. Tríade de implantação: o rito após o `init`

Instalado o CADENCE, a implantação segue o rito padrão da
**Tríade de implantação** (Método, § 8) pela **sequência
pós-instalação determinística** da entrada única: a
orientação inicial gerada (`registros.orientacao`) é a
**entrada única e curta** do projeto — o primeiro arquivo que
qualquer plataforma ou harness lê, apontando para registros,
os três perfis impostos e os papéis — e a saída do próprio
`init` nomeia esse próximo passo, para ninguém depender de
adivinhar onde o rito começa. Papel é contrato escrito
versionado no projeto, não agente de plataforma: a IA assume
o papel atribuído pelo Handoff pela duração da tarefa, por
delegação a subagentes quando o harness permite ou por
acumulação sequencial com registros separados quando não
permite, com revisão distinta obrigatória nos dois casos e
parada registrada, aguardando o Operador, quando não há
revisor distinto. Adaptador de plataforma é opcional e fica
fora do núcleo: arquivo nativo de plataforma, quando existir,
só aponta para a entrada única. A sequência determinística
(Método, § 8.11) executa o rito nesta ordem, sem depender da
compreensão do agente: (1) ler a entrada única e os contratos
apontados; (2) confirmar o estado instalado — `sync --check`
verde e gate vermelho só pelos perfis `INCOMPLETO`; (3)
classificar o Trivium; (4) responder Initium e Terminus com
estado declarado por item; (5) dimensionar e declarar
gatilhos, papéis ativos e modo de execução; (6) emitir um
Handoff por papel ou tarefa antes de executar; (7) executar
os entregáveis na ordem dos papéis, com registro separado e
revisão distinta; (8) sugerir especialistas e aguardar o
provisionamento do Operador; (9) preencher os três perfis só
nas áreas locais, gate verde e hook instalado e verificado;
(10) só então alocar o primeiro Épico pela ferramenta. Um
passo só começa com a saída registrada do anterior; lacuna,
contradição ou achado fora do esperado param a sequência no
passo, com registro e pergunta ao Operador. O resumo
executável do rito é este:

1. **Trivium — classifique a variável:** projeto em
   desenvolvimento (responda por análise do repositório e
   confirme com o negócio), projeto novo (entrevista técnica
   norteada pelas perguntas) ou projeto com método
   anterior/legado (leia o histórico adotado como evidência e
   calibração; legado nunca é vigente sem decisão registrada
   do projeto).
2. **Initium e Terminus — responda com estado declarado por
   item** (verificado no repositório, verificado no ambiente,
   declarado pelo Operador, aprovado mas não implementado, ou
   histórico/não verificado). Initium: qual problema o
   software resolve, quem vai usar, como o usuário faria a
   ação principal na tela. Terminus: Definition of Done,
   restrições inegociáveis e o que ficará de fora.
3. **Dimensione Pequeno, Médio ou Grande:** quem dimensiona é
   a Tríade, com evidência de Initium e Terminus registrada; o
   Operador sugere o tamanho, e divergência dele vira decisão
   registrada assumindo o risco nomeado. Pequeno acumula
   papéis com registros separados; Médio tem a Tríade de
   Agentes completa, Argos e Ordo ativos e Themis sob demanda;
   Grande tem as Tríades por completo, Themis incluída e
   revisão cruzada obrigatória. Em Pequeno e Médio, gatilhos
   declarados — dados pessoais, exposição externa, regulação,
   terceiros, stack que justifique — ativam papéis além do
   nível; em Grande, equipe completa é o padrão, o porte é o
   gatilho, e dispensar papel exige decisão registrada do
   Operador assumindo o risco.
4. **Entregáveis por papel nos templates instalados**, copiados
   como registros do projeto: Tyché, Product Manager
   (`triade-tyche.md`); Kallista, Product Designer
   (`triade-kallista.md`, Figma/FigJam); Daedalus, Arquiteto
   (`triade-daedalus.md`, Figma/FigJam); Argos, Analista de
   Segurança (`triade-argos.md`, verificações oficiais da
   stack declaradas no `security-compliance`); Ordo, Analista
   de Governança (`triade-ordo.md`, Notion como base de
   conhecimento e quadro kanban sob a Governança); Themis,
   Analista de Conformidade (`triade-themis.md`, matriz de
   controles e evidências). Cada template declara entregável
   exato, formato do relatório, ferramenta padrão definitiva e
   critério de saída. Ferramenta padrão é
   **espelho/interface**: a **SSoT continua sendo o
   repositório**, nos registros do Método; espelho
   desatualizado é defeito de governança, nunca fonte
   alternativa, e troca de ferramenta só por decisão
   registrada do projeto.
5. **Especialistas por sugestão e provisionamento:** a Tríade
   sugere agentes especialistas conforme escopo e stack, com
   justificativa registrada; o Operador provisiona orientações
   e SKILLs. Nenhum agente nasce por decisão autônoma de outro
   agente, e o instalador não detecta stack para gerar
   agentes.
6. **Feche a implantação:** três perfis impostos preenchidos
   só nas áreas locais, gate determinístico verde e hook de
   pré-commit instalado e verificado no repositório. Só então
   aloque o primeiro Épico pela ferramenta e comece a operação
   pelo Método.

Limites declarados do rito: o gate e os testes verificam
presença, formato e coerência dos templates e da orientação;
não verificam veracidade das respostas, acerto do
dimensionamento nem qualidade dos entregáveis — isso é revisão
por agente distinto e decisão do Operador. Nenhuma integração
com Figma/FigJam ou Notion é instalada, exigida ou declarada
funcionando por esta documentação: o padrão é de entregável e
de espelho. Instalação existente em versão anterior do pacote
não recebe a Tríade por reexecução silenciosa: o caminho é a
migração entre versões da seção 7, nos saltos suportados e
provados, e conteúdo divergente sob a mesma versão falha
fechado nomeando o conflito.

## 4. Bifurcação: integração local ou sugestão de automação

O CADENCE sugere o caminho aos agentes; ele não é uma automação de
execução. Na instalação, o instalador verifica sinais conhecidos de
integração local entre agentes e sistemas — por existência de
caminhos conhecidos, sem ler conteúdo e sem presumir o sistema a
partir do sinal — e a orientação inicial bifurca:

- **Com integração local detectada** (o caso típico corporativo, em
  que os sistemas locais já conversam): use a integração que o
  projeto já tem, **sem automação nova**. Handoff como ordem de
  trabalho, Walkthrough como evidência, registros um arquivo por
  registro, IDs pela ferramenta e gate antes do aceite, tudo pelos
  caminhos do CADENCE dentro da integração existente, agnóstica de
  plataforma. Confirme os sinais detectados no projeto: sinal por
  existência não prova integração funcionando.
- **Sem integração local detectada** (o caso típico pessoal): a
  orientação sugere automação com n8n como **adaptador opcional
  fora do núcleo**, reaproveitando quarentena fail-closed, contrato
  de transporte com o Handoff oficial como única ordem, permissões
  escopadas por prefixo de fluxo, revisão por agente distinto do
  executor e evidência registrada de cada execução. A sugestão não
  instala automação e nenhuma automação é declarada provada por
  esta documentação; sem automação, o caminho manual pelos mesmos
  registros continua válido e completo.

## 5. Registros pré-existentes e legado TRAMA

Projeto que já usa aspectos da metodologia chega com registros e
numeração próprios. Na primeira instalação o instalador adota
automaticamente os pré-existentes dos caminhos conhecidos; o que
escapar — escopo anterior, falha ou chegada posterior — é
reconciliado depois pelo comando oficial da seção 5:

| Origem pré-existente | Tratamento |
|---|---|
| Arquivo de registro com ID no nome, sob `roots.registros` ou `roots.docs` | Movido para `registros.historico` preservando o caminho de origem, com manifest (`registros.manifest_historico`) de origem, destino e hash, e ID registrado como histórico com proveniência em `registros.ids` |
| Arquivo de documentação Markdown (`.md` ou `.markdown`, extensão sem distinção de caixa) com o termo TRAMA em qualquer componente do caminho — diretório ou nome — ou no conteúdo, sob `roots.registros` ou `roots.docs`, mesmo sem ID no nome | Mesmo tratamento histórico: o termo é evidência imediata de método legado, com a evidência na proveniência dos registros adotados |
| Registro identificável do método legado em `.agents/`: arquivo Markdown com ID canônico no nome em qualquer subpasta, ou com o termo TRAMA sob diretório de registros (`specs`, `handoffs`, `walkthroughs`, `features`, `decisoes`, `adrs`, `epicos` e afins) | Mesmo tratamento histórico, preservando o caminho de origem sob `.agents/` no histórico, com manifest, hash, proveniência e numeração continuada |
| Arquivo de integração em `.agents/` que não é registro identificável, contendo o termo TRAMA | Evidência declarada no manifest e na orientação inicial, com hash e motivo, **sem mover** o arquivo: definição de agente que apenas cita o método anterior não é registro legado para movimentar por presunção |
| Arquivo de entrada da raiz do projeto, o contexto canônico (`registros.contexto`) ou a orientação inicial pré-existente (`registros.orientacao`), contendo o termo TRAMA | Evidência declarada no manifest e na orientação inicial, com hash e motivo, **sem mover** o arquivo de entrada do projeto. Orientação pré-existente na primeira instalação não tem lock nem manifest que prove geração: nunca é tratada como gerada excluída nem declarada não-detectada |
| Instância instalada gerada pelo CADENCE e lock | Fora do escopo, nunca disparam detecção: a instância cita o TRAMA como método anterior sem ser legado, e reexecutar o `init` com lock presente não reclassifica a instalação nem a orientação que ela gerou |
| Termo fora do escopo declarado — código-fonte, outras pastas, outros formatos | Não detectado nem presumido; o escopo é declarado na orientação inicial gerada |

Escopo exato da detecção TRAMA: arquivos Markdown pré-existentes
— `.md` ou `.markdown`, extensão sem distinção de caixa — na raiz
do projeto, sob `roots.registros` e `roots.docs` e registros
identificáveis do método legado em `.agents/`, fora de
`registros.historico` e da instância gerada (`roots.instancia`).
Em `.agents/`, registro identificável é arquivo com ID canônico
no nome em qualquer subpasta ou com o termo TRAMA sob diretório
de registros; arquivo de integração fora disso é evidência
declarada sem movimentação. Nada é instalado em `.agents/` e
symlink não é seguido: registro atrás de diretório symlinkado
fora de diretório de registros e sem o termo no caminho não é
detectado, limite declarado do escopo.
O termo é token inteiro, em qualquer caixa, em qualquer
componente do caminho (diretório ou nome, como um diretório
`TRAMA` sob `roots.docs`) ou no conteúdo, e symlinks não são
seguidos. Campo ID ou ID da Feature afirmado em arquivo do
escopo contabiliza do mesmo modo na raiz, no contexto canônico,
na orientação pré-existente e em documento sem ID no nome:
referência a registro adotado ou prévio passa; ID não
contabilizado bloqueia a instalação, para a alocação não
sobrepor o antigo. A orientação inicial declara a detecção, os arquivos
adotados, a evidência declarada sem movimentação e a calibração:
contagens, maiores números por escopo e próximos IDs alocáveis.

**Numeração continuada.** A alocação seguinte continua acima do
maior número adotado de cada escopo — Épico e ADR globais, Feature
e decisão por Épico contando ID antigo sem sufixo no escopo do
primeiro Épico, Spec adotada bloqueando Spec nova no mesmo Épico.
Nada é renumerado e nenhum ID novo reinicia do 1 sobre ID antigo:
reiniciar colidiria em citação, no registro e no gate, mesmo com o
antigo movido e identificado como histórico.

**Handoff/Walkthrough na convenção do contador por Feature.**
`Handoff-NNN-FTRNNN` e `Walkthrough-NNN-FTRNNN` — sem hífen
entre FTR e o número da Feature, sufixo de Épico opcional
`-EPCNNN` e slug descritivo opcional — são forma canônica na
adoção e na reconciliação, ao lado da forma com hífen dos
registros vigentes (`Handoff-NNN-FTR-NNN-EPCNNN`); as duas
associam o mesmo `FTR-NNN` ou `FTR-NNN-EPCNNN` no registro,
ocupando a numeração da Feature, e o arquivo adotado preserva
o nome de origem no histórico. É a forma do legado TRAMA e do
Método; recusá-la exigindo a forma com hífen foi o defeito de
campo corrigido na v1.3.1 (decisão registrada). O escopo do
contador é **Épico+Feature**, não global: a pasta `EPC-NNN`
do caminho (topologia pasta do tipo > subpasta EPC-XXX), o
sufixo `-EPCNNN` do nome ou o campo ID/ID da Feature com
sufixo desambiguam, conferidos entre si — `Handoff-001-FTR003`
sob `handoffs/EPC-001/` e sob `handoffs/EPC-002/` são
Features distintas e adotam registrando `FTR-003-EPC001` e
`FTR-003-EPC002`; campo com Feature nua confere pelo número.
Fontes de Épico divergentes, pasta de Épico fora da forma
canônica e o mesmo contador no mesmo Épico+Feature em dois
arquivos recusam sem tocar nada (decisão registrada).

**Corpus legado completo, família a família.** Épicos
`.agents/epics/EPC-NNN.md`, Features `FTR-NNN-EPCNNN` sob
`features/EPC-NNN/`, Handoffs/Walkthroughs sob
`handoffs|walkthroughs/EPC-NNN/` e ADRs `ADR-NNNN` sob
o diretório `decisions/` do legado adotam como histórico e a numeração
continua acima do maior de cada escopo (legado até EPC-007:
próximo EPC-008). Spec legada `SPEC-NNN-EPCNNN`, no nome e em
campo ID, adota registrando a identidade vigente
`EPC-NNN-SPEC-NNN`, sem renomear o arquivo; o registro de IDs
segue recusando `SPEC-NNN-EPCNNN` como ID vigente. Evidências
`Evidence-NNN-FTRNNN` e anexos (`.png`/`.mp4` com sufixos)
sob `evidences/` adotam como histórico preservando o
caminho, com o mesmo escopo Épico+Feature; anexo fora de
`evidences/` é fora de escopo. Threat model `TM-NNN` adota
como documento histórico sem ID registrável. Documento sob
diretório de registros sem ID (template e README de
`decisions/`, por exemplo) só adota com o termo TRAMA. Docs,
knowledge, ux, method e rules (inclusive perfis legados em
`.agents/method/` e `.agents/rules/`), skills e tools sem ID
de registro são integração/conhecimento do projeto: Markdown
que cita TRAMA fora de diretório de registros é evidência
declarada sem movimentação, sem o termo é fora de escopo, e
não-Markdown fora de `evidences/` (hooks, testes `.mjs`,
wireframes `.html`, referências de mídia) é fora de escopo.
Nenhuma família legítima do corpus trava; recusa nomeada só
para ambiguidade real.

**Ambiguidade falha fechada, sem tocar nada:** mesmo ID em dois
arquivos, duplicidade mista (`DEC-007` e `dec-007`) incluída,
mesmo contador de Handoff ou Walkthrough no mesmo
Épico+Feature em dois arquivos — inclusive um em cada forma
canônica —, fontes de Épico divergentes entre nome, pasta e
campo, pasta de Épico fora da forma canônica, mesmo número
de threat model em dois arquivos, ID
fora do formato canônico em nome de arquivo ou em campo ID ou ID
da Feature, destino histórico ocupado, campo divergente do nome,
campo ID afirmado sem registro adotado ou prévio que o
contabilize — em documento legado ou comum, na raiz, no contexto
canônico, na orientação pré-existente ou em arquivo de
integração de `.agents/` —, symlink de registro ou sob caminho
com o termo, `.agents/` symlinkado, histórico pré-existente sem
manifest concluída e lock correspondentes, perfil imposto
presente nos dois nomes, canônico e legado traduzido. A mensagem nomeia o conflito e a reconciliação
esperada; corrija e rode o `init` de novo.

**Legado nunca é vigente por inércia.** Conteúdo histórico e
evidência declarada sem movimentação não viram regra, registro ou
conteúdo vigente sem decisão registrada do projeto adotante, após
leitura e revisão. Para promover ou arquivar uma evidência da raiz,
do contexto ou da orientação pré-existente: aloque os IDs pela ferramenta, registre a decisão
do projeto citando o manifest e o hash da evidência, e só então
mova ou promova o arquivo conforme a decisão — sem editar o
manifest, que é o retrato da instalação.

Reexecutar o instalador sobre a instalação existente não move nada
de novo e não reclassifica os arquivos gerados: adoção automática
é da primeira instalação. Legado não adotado — instalação
anterior com escopo defeituoso que adotou 0 registros, legado que
chegou depois ou evidência fora do escopo da época — tem comando
oficial de reconciliação pós-instalação, sem mover arquivo nem
editar o registro de IDs à mão. Antes de instalar ou de
reconciliar, sonde o cenário: a sondagem é diagnóstico
somente leitura, roda antes da instalação (sem lock) e depois
dela, e relata famílias e contagens, formatos de ID, o que
seria adotado, declarado sem mover ou fora do escopo de
adoção com origens, conflitos, próximo ID por escopo e hook
(`core.hooksPath` ou ausência declarada); conflito que a
adoção recusaria é relatado como conflito, com exit diferente
de zero, sem tocar em nada. Sondagem × dry-run: sondagem
diagnostica o cenário para decidir; `--dry-run` declara o
plano de execução de um comando que escreveria. Sequência:
sondar → ler o relatório → reconciliar (ou instalar):

```sh
python <ferramenta>/cadence.py sondar-legado --target <projeto>
python <ferramenta>/cadence.py sondar-legado --json --target <projeto>
python <ferramenta-instalada>/cadence.py reconciliar-legado --dry-run --target <projeto>
python <ferramenta-instalada>/cadence.py reconciliar-legado --target <projeto>
```

A reconciliação roda a mesma varredura da adoção sobre a
instalação vigente, com escopo seguro: registro vigente já
contabilizado nunca é movido, evidência já declarada no manifest
não é redeclarada, orientação e perfis gerados não viram
evidência e colisão com ID vigente falha fechada nomeando a
colisão, sem tocar nada. Adotado vai para `registros.historico`
preservando o caminho de origem, com manifest (origem, destino,
hash), proveniência no registro de IDs como histórico e
numeração continuada acima do maior reconciliado, sem sobrepor.
Sem legado novo é no-op declarado e idempotente; o `--dry-run`
não escreve nada, nem cria o arquivo de trava do registro de
IDs. Execução interrompida deixa entrada `em-andamento` no
manifest: a reexecução a conclui antes de qualquer no-op —
destino e hash conferidos em cada janela (antes de mover,
parcial, copiado sem remover a origem, movido sem registrar
IDs, IDs registrados sem concluir), `adopted_ids` registrados
como histórico e só então a entrada vira `concluida`; estado
mudado desde a interrupção (destino divergente, origem
alterada, conteúdo ausente, colisão com ID vigente) falha
fechado nomeando o item. Enquanto houver entrada
`em-andamento`, `id alloc` recusa alocar: numeração legada
ainda não registrada seria sobreposta. Antes de alocar
ID novo em projeto com legado suspeito, rode o `--dry-run`.

## 6. Método e templates congelados por versão

Método e templates de cada versão estão **congelados** nela: a
versão instalada é identificável pela versão do pacote e pelos
hashes de `cadence.lock`, conferidos pelo `sync --check` contra a
instância instalada e contra a fonte. Cópia gerada não se edita.
Mudança no método ou em template só como nova versão do pacote ou
correção registrada em decisão, com a fonte editada e a instância
regenerada — na mesma versão por `sync`, entre versões por
`migrate` (seção 7) — e o lock conferido; nenhuma edição
silenciosa de cópia gerada, em nenhum projeto adotante.

## 7. Migração entre versões e limites restantes

Migração entre versões do pacote, declarada fora da v1.0, é
procedimento suportado a partir da 1.1.0. Os saltos suportados e
provados por fixture são nomeados: **1.0.0 -> 1.4.0**,
**1.1.0 -> 1.4.0**, **1.1.1 -> 1.4.0**, **1.2.0 -> 1.4.0**,
**1.3.0 -> 1.4.0**, **1.3.1 -> 1.4.0** e **1.3.2 -> 1.4.0**,
para o pacote em execução — a 1.4.0 é atualização minor da
fonte única de normalização de ID legado e da sondagem
somente leitura (decisão registrada) sobre as correções de campo
da EPC-007, sem quebra de contrato com instalações 1.x; tag
e release pré-aprovadas pelo Product Owner em 15/12/2026,
20:11 -03, salvo mudança de escopo ou de semver. A forma
real da
release 1.0.0 é anterior aos perfis impostos: lock sem a seção
`perfis`, `code-signature` e `security-compliance` ausentes e
`project-context` preenchido **sem marcadores**
`nucleo-fixo`/`area-local`, ainda no nome legado traduzido. A
instalação 1.1.0 já tem os três perfis e a trava do núcleo, com
os nomes de arquivo traduzidos que a correção 1.1.1 aposenta.
A instalação 1.1.1 já tem perfis canônicos e ganha, na
instância regenerada, a Tríade de implantação com entrada
única e sequência pós-instalação determinística. Nenhum outro
salto é afirmado.

Procedimento, com a cópia nova do pacote obtida e conferida como
na seção 2 e commit ou cópia de segurança do projeto feita:

```sh
python <ferramenta>/cadence.py migrate --dry-run --target <projeto>
python <ferramenta>/cadence.py migrate --target <projeto>
python <ferramenta>/cadence.py sync --check --target <projeto>
python <ferramenta>/gate.py --target <projeto>
```

O `--dry-run` detecta a versão instalada pelo lock e declara o
plano sem escrever nada: o que será regenerado em `instancia/`, a
atualização do `cadence.lock` (versão, hash e seção `perfis`),
perfil imposto ou pasta de registros ausente que será criado,
perfil com nome legado traduzido que será renomeado ao nome
canônico preservando o preenchimento e o hash do núcleo,
diretório vazio ou cache de execução da `instancia/` atual que
será descartado por não constar do lock — inclusive o
diretório-pai cujo conteúdo inteiro é só descartável, declarado
junto do conteúdo —, perfil presente
divergente da trava e o que será preservado. O `migrate` declara o mesmo plano antes de
escrever e só então aplica: só `instancia/`, `cadence.lock` e a
renomeação declarada de perfil com nome legado traduzido mudam;
registros, `registros/ids.json`, histórico, os três perfis
preenchidos, a orientação inicial existente e todo arquivo do
projeto fora do gerado são preservados byte a byte, e a
numeração continua do registro existente, sem sobrepor ID.
Como a orientação inicial existente é preservada, projeto
migrado encontra a entrada única e a sequência pós-instalação
determinística no Método instalado (§ 8.10 e § 8.11) e na
saída do próprio `migrate`, que nomeia esse próximo passo;
instalação nova já nasce com os dois no topo da orientação
gerada. Exceção do Operador ao núcleo de um
perfil sobrevive se o núcleo original não mudou; se mudou, ela é
aposentada e declarada no plano, e o gate reprova até nova
decisão registrada. Instalação da release 1.0.0 sem os perfis
novos ganha os perfis criados do template, declarados no plano:
preencha-os só nas áreas locais (seção 3.1). O contexto da
release, preenchido sem marcadores, é preservado byte a byte e
declarado no plano como perfil divergente — a migração não o
converte nem o reescreve, e o gate reprova nomeando
`project-context` até o procedimento da seção 3.1: o Operador
decide, com decisão registrada, o destino do conteúdo antigo
fora do caminho canônico (por exemplo, o histórico), roda
`cadence init` para criar a cópia canônica do template imposto
e preenche só as áreas locais, até o gate sair com código 0.
Sem esse passo, instalação migrada da release não fecha o gate:
é limite nomeado do salto, não defeito silencioso. Mesma versão
íntegra é no-op de versão declarado: `instancia/` e
`cadence.lock` não são reescritos, mas o hook imperativo ainda
é conferido e imposto ao aplicar — legado ativo sobre
instalação vigente é substituído com registro, e
conflito/corrupção em repositório Git falha fechado;
reexecutar a migração é idempotente.

**Fail-closed, sem tocar em nada e nomeando a divergência:**
versão instalada desconhecida ou maior que a do pacote
(downgrade não é suportado), salto pulando versão ou fora do
suportado, lock adulterado ou divergente do conteúdo gerado —
incluindo chave duplicada, seção ou campo desconhecido em
`perfis`/exceção do Operador inválida e seção `perfis`
divergente do template instalado —, cópia gerada editada à mão,
ausente ou extra, symlink em `cadence.lock`, `instancia/`,
`registros/` ou `registros/ids.json`, mesmo apontando para
dentro do projeto, registro de IDs ausente ou corrompido
(inclusive binário) e qualquer ambiguidade de origem. Mesma versão com conteúdo
divergente do pacote também recusa: é ambiguidade, e o reparo
nomeado é `sync` seguido de `init`, na mesma versão. O `sync`
recusa lock de outra versão nomeando o `migrate`, e com
`instancia/` presente também recusa `sync` sem cadence.lock
regular, com lock ilegível ou sem versão: apagar o lock não
contorna a migração. Trocar de versão por regeneração
silenciosa não é caminho suportado.

**Reversibilidade.** Se a migração falhar no meio, o estado
anterior é restaurado byte a byte — instância e lock anteriores
ficam em staging (`.cadence-migracao-*`) dentro do projeto até a
verificação final passar e são removidos ao fim; destino de
perfil ou pasta criado pela tentativa é registrado antes da
cópia, para falha no meio dela não deixar resíduo. Se a própria
restauração falhar, ou o staging não puder ser removido, o erro
nomeia o resíduo e o procedimento manual; instalação híbrida
silenciosa não é desfecho declarado em nenhum caminho.

**Morte do processo.** Morte do processo no meio da migração
(kill, queda de energia, máquina desligada) não roda a
restauração automática: o staging `.cadence-migracao-*` pode
restar no projeto e o estado pode ser o anterior, o novo ou
parcial, conforme o ponto da interrupção. Não rode `migrate` de
novo antes de inspecionar: confira a versão declarada no
`cadence.lock` e o conteúdo do staging. Para voltar ao estado
anterior, restaure manualmente `instancia-antiga/` do staging
como `instancia/` e `cadence.lock.anterior` como
`cadence.lock`, removendo perfil ou pasta que a tentativa tenha
criado e desfazendo renomeação de perfil com nome legado
traduzido que a tentativa tenha aplicado; para ficar no estado novo, só o faça se lock e
instância já forem os novos e `sync --check` e gate passarem.
Remova o staging só depois dessa conferência. Commit ou cópia
de segurança prévia, como manda o procedimento acima, continua
sendo a rede de proteção desse caso.

**Limites restantes, com nome:**

- **Saltos não suportados:** qualquer salto que não seja
  1.0.0 -> 1.4.0, 1.1.0 -> 1.4.0, 1.1.1 -> 1.4.0,
  1.2.0 -> 1.4.0, 1.3.0 -> 1.4.0, 1.3.1 -> 1.4.0 ou
  1.3.2 -> 1.4.0 — pular
  versão fora dos saltos nomeados, downgrade e versão
  desconhecida recusam.
  Salto futuro só entra como suportado com fixture que o prove
  e esta seção atualizada.
- **Desinstalação completa** não é parte da migração: é o
  procedimento próprio da seção 8, com inventário e confirmação
  explícita. Apagar instância e lock à mão quebra a verificação
  por hash e não é procedimento suportado.
- **Hook imperativo na migração:** ao aplicar, o `migrate`
  instala o hook canônico e substitui conflito legado
  (`core.hooksPath` para outro lugar, hook divergente, symlink)
  com registro no histórico, sem decisão do Operador; o plano
  do `--dry-run` declara isso antes de escrever. Alvo fora de
  repositório Git declara o hook não instalado; registro de
  substituições corrompido ou caminho não-regular em
  repositório Git recusa a migração no plano, antes de
  escrever. `hook uninstall`
  remove só o hook canônico do CADENCE e preserva hooks de
  terceiros.
- **Perfil divergente não é corrigido pela migração:** perfil
  preenchido é preservado como está, inclusive o contexto da
  release 1.0.0 sem marcadores, núcleo divergente ou
  preenchimento incompleto; o plano o declara, quem reprova é
  o gate, e a saída continua sendo a da seção 3.1.
- **Modificação concorrente (TOCTOU):** lock, instância e
  destinos são revalidados imediatamente antes da troca — o lock
  contra os bytes capturados na validação do plano, dos quais
  também sai o backup — e modificação detectada, inclusive
  edição do lock durante a cópia da instância nova, aborta com
  restauração do restante e preserva a edição concorrente do
  lock, nunca a sobrescreve; mas não há
  trava contra outro processo escrevendo no projeto durante a
  migração: rode sem outro agente, editor ou automação tocando
  o alvo, e confira `sync --check` e gate ao fim. Resíduo dessa
  janela é limite declarado, não garantia.
- **Sem rede e sem publicação:** a migração usa só a cópia do
  pacote em execução; obter a cópia nova e conferir a
  procedência dela é passo do adotante, como na seção 2.

Reparos da mesma versão continuam os de antes: `sync` regenera
instância e lock a partir da fonte, `init` idempotente preserva
registros, IDs e perfis preenchidos criando o que faltar, e
`hook uninstall` remove só o hook. Sair do método é a seção 8.

## 8. Desinstalação completa

Desinstalar remove o que o CADENCE instalou — arquivos gerados da
`instancia/`, `cadence.lock` e o hook local com a configuração
local dele — sem apagar por acidente o que é do projeto. Faça
commit ou cópia de segurança antes, como na instalação, e rode
sem outro agente, editor ou automação tocando o alvo.

Procedimento em dois passos, inventário antes de apagar:

```sh
# 1. inventário exato; sem --confirmar, nada é removido
python <ferramenta>/cadence.py uninstall --target <projeto>
# 2. confirmação explícita da remoção inventariada
python <ferramenta>/cadence.py uninstall --confirmar --target <projeto>
```

O inventário lista exatamente o que será **removido**, o que será
**preservado**, os **divergentes** que serão preservados sem
apagar por presunção e o que já está **ausente**, nomeando o
destino de cada um dos três perfis impostos —
`project-context`, `code-signature` e `security-compliance` —:
o original/gerado instalado nos templates da instância
(`roots.instancia`) sai com ela, e a cópia preenchida no caminho canônico de
`registros/` é preservada por padrão. `--dry-run` é o mesmo
inventário sem remoção; `--dry-run` com `--confirmar` é erro de
uso. Sem `--confirmar`, nada é removido, mesmo com as opções
abaixo.

**Preservado por padrão:** registros, histórico, manifest,
registro de IDs, orientação inicial, contexto e as cópias
preenchidas dos três perfis impostos, além de todo arquivo do
adotante fora dos caminhos do CADENCE, hooks de terceiros e a
configuração global do Git, que nunca é tocada. A configuração
local `core.hooksPath` só é removida se apontar para o hook do
CADENCE e não houver hook de terceiro no mesmo diretório que a
remoção desativaria; havendo, arquivo canônico sai e diretório,
terceiro e configuração ficam, nomeados no relatório.

**Remoção só por opção explícita e nomeada**, declarada no
inventário, uma sem arrastar a outra:

| Opção | Remove também | Não remove |
|---|---|---|
| `--remover-registros` | registros, histórico, manifest, registro de IDs e orientação | as cópias preenchidas dos três perfis, que ficam nomeadas |
| `--remover-perfis-preenchidos` | as cópias preenchidas de `project-context`, `code-signature` e `security-compliance` | os demais registros |
| as duas juntas | remoção total do acervo instalado e registrado | arquivos do adotante fora dos caminhos do CADENCE |

Sem `cadence.lock` válido não há prova de instalação e as duas
opções são recusadas nomeadas, com os registros preservados:
apontar a opção para projeto nunca instalado não apaga registro
de ninguém. Instalação de versão anterior conhecida pelo lock —
inclusive a release 1.0.0, sem a seção `perfis` e sem os perfis
novos — desinstala pelo mesmo inventário, sem migrar antes;
perfil ausente é declarado ausente e o contexto preenchido é
preservado por padrão. Cópia ainda no nome legado traduzido é a
cópia preenchida do perfil no inventário, nomeada como tal:
preservada por padrão e removida só por
`--remover-perfis-preenchidos`, nunca arrastada por
`--remover-registros`.

**Fail-closed por item divergente, com contenção.** Gerado
editado à mão, arquivo extra na `instancia/`, symlink em
qualquer componente do caminho, hook divergente, lock divergente
ou estrutura sem lock que prove a geração interrompem a remoção
daquele item: ele é preservado e nomeado no relatório final, os
itens conformes são removidos, o comando sai com código
diferente de zero e nenhum resíduo fica sem nome. Nada fora da
contenção do projeto-alvo é apagado em hipótese alguma: symlink
é divergência, nunca caminho, e o destino dele não é seguido nem
removido. Com divergência no conjunto a remover, o
`cadence.lock` é retido e nomeado para a reexecução completar
após a reconciliação manual do divergente — conferir se é cópia
gerada sem conteúdo de terceiro e remover ou restaurar o item à
mão, com decisão do projeto, e rodar o `uninstall` de novo.
Cache de execução fora do lock (`__pycache__`, bytecode) é
resíduo gerado conhecido: removido e declarado no inventário,
nunca em silêncio.

**Idempotência e retorno.** Desinstalar de novo sobre alvo já
desinstalado é no-op declarado, com os preservados nomeados.
Reinstalar depois com `init` funciona sobre os registros
preservados — manifest concluída, registro de IDs válido e
perfis preenchidos reconhecidos como reinstalação, sem adoção
nova nem movimentação — e a numeração continua acima dos IDs
preservados, sem sobrepor ID existente. Após a remoção total
(as duas opções), o `init` volta a ser primeira instalação.

**Limites restantes, com nome:**

- **Alvo que não é a raiz do repositório Git:** a configuração
  local é do repositório pai, fora da contenção do alvo, e não é
  tocada; hook no subdiretório é preservado divergente nomeado.
  Desinstale a partir da raiz do repositório. Sem repositório
  Git, não há configuração local a remover e o arquivo canônico
  do hook, se presente, sai pelo inventário.
- **Lock de forma desconhecida ou divergente:** seção
  desconhecida, chave duplicada, `pacote_hash` incoerente ou
  entrada inválida tornam o lock divergente preservado e os
  gerados estrutura desconhecida preservada; o hook canônico
  ainda sai. Reconcilie o lock ou decida a remoção manual
  registrada pelo projeto — apagar à mão não é procedimento
  suportado.
- **Modificação concorrente e morte do processo:** cada item é
  revalidado imediatamente antes de apagar e conteúdo alterado
  desde o inventário vira divergente preservado, mas não há
  trava contra outro processo escrevendo durante a
  desinstalação, e morte do processo no meio pode deixar remoção
  parcial. O estado parcial é nomeado pela reexecução do
  inventário; commit ou cópia de segurança prévia continua sendo
  a rede de proteção.
- **Registros criados enquanto desinstalado:** a reinstalação
  preserva o acervo como está, sem adoção nova; registro
  adicionado no período sem entrada no registro de IDs é
  divergência que o gate nomeia, não numeração presumida.
- **Sem rede e sem publicação:** a desinstalação usa só a cópia
  do pacote em execução; obter a cópia e conferir a procedência
  dela é passo do adotante, como na seção 2.

## 9. Problemas frequentes

| Sintoma | Leitura e reparo |
|---|---|
| Instalação recusada nomeando conflito | Nada foi alterado. Reconcilie o que a mensagem nomeia — ID duplicado, destino ocupado, campo divergente, estrutura desconhecida — e rode o `init` de novo |
| Legado TRAMA detectado sem o projeto esperar | Confira os arquivos listados na orientação inicial e no manifest; ocorrência fora do método anterior deve ser reconciliada antes da primeira instalação, como na seção 2 |
| Instalação anterior adotou 0 registros e há legado em `.agents/` | Rode o comando oficial `cadence reconciliar-legado --dry-run` e depois sem `--dry-run`, antes de alocar ID novo: ele adota o legado identificável para `registros.historico` com manifest, hash e proveniência, registra os IDs como histórico e continua a numeração sem sobrepor, fail-closed em colisão. Nunca mova arquivo nem edite `registros.ids` à mão. Confira com `sync --check` e o gate; só então aloque |
| `sync --check` vermelho | Cópia gerada divergiu da fonte ou do lock. Não edite a cópia: corrija a fonte, se for o caso, e rode `sync` |
| Gate vermelho no alvo | A saída nomeia grupo, arquivo e divergência. Perfil imposto ausente, com placeholder, `INCOMPLETO` ou núcleo alterado é o caso esperado antes do preenchimento (seção 3.1); registro aceito sem decisor ou evidência, ID sem registro e quebra de topologia são os demais casos comuns |
| Integração detectada que o projeto não reconhece | Sinais são por existência de caminho. Confirme no projeto e ajuste a orientação inicial, que é do projeto e pode ser editada |
| Lock de outro estado do pacote | A cópia do pacote difere da que instalou. Para atualizar entre versões, `migrate --dry-run` declara o plano e `migrate` aplica o salto suportado (seção 7); não force com edição manual do lock nem com `sync` de outra versão |
| `uninstall` parcial com resíduo nomeado | Item divergente foi preservado de propósito e o lock retido. Reconciliado o item nomeado, reexecute o inventário e confirme de novo (seção 8) |

## PONTOS A AUDITAR

1. **Procedência da cópia do pacote** — checar: canal de entrega e
   coerência do lock após instalar. Risco: método adulterado
   adotado como vigente.
2. **Escopo da detecção TRAMA** — checar: orientação inicial e
   manifest contra os arquivos do projeto. Risco: legado fora do
   escopo declarado tratado como vigente, ou ocorrência alheia ao
   método anterior adotada como histórico.
3. **Numeração continuada** — checar: primeiros IDs alocados acima
   dos maiores adotados por escopo. Risco: colisão de citação com
   registro antigo.
4. **Bifurcação de integração** — checar: sinais declarados contra
   a integração real do projeto. Risco: automação presumida onde
   não existe, ou integração existente ignorada.
5. **Salto suportado, desinstalação e limites restantes** —
   checar: só 1.0.0 -> 1.4.0, 1.1.0 -> 1.4.0, 1.1.1 -> 1.4.0,
   1.2.0 -> 1.4.0, 1.3.0 -> 1.4.0, 1.3.1 -> 1.4.0 e
   1.3.2 -> 1.4.0 citados como migração suportada,
   downgrade e salto pulando versão nomeados como fora;
   desinstalação só pelo inventário com `--confirmar`, registros
   e perfis preenchidos preservados por padrão e remoção só
   pelas opções nomeadas. Risco: adoção ou saída planejada sobre
   promessa que o pacote não faz, ou acervo apagado por
   presunção.
