# Exemplos de adoção do CADENCE

Adoções completas, uma recusa e a correção de campo, seguindo só o
procedimento do documento de adoção (`adocao.md`, em `roots.docs`).
Nomes de projeto são fictícios. Em todos os exemplos,
`<ferramenta>` é a pasta da ferramenta na cópia aprovada do pacote,
`<ferramenta-instalada>` é a ferramenta dentro do projeto
(`roots.ferramenta_instalada`) e `<projeto>` é a raiz do
projeto-alvo; nenhum exemplo clona o repositório do método.

## Exemplo 1 — Projeto pessoal limpo, sem integração local

Projeto novo, só com o arquivo de entrada do próprio projeto, sem
registros pré-existentes e sem sinais de integração entre agentes:

```sh
python <ferramenta>/cadence.py init --target <projeto>
python <ferramenta>/cadence.py sync --check --target <projeto>
# preencher os três perfis impostos (passo obrigatório da adoção)
python <ferramenta>/gate.py --target <projeto>
python <ferramenta>/cadence.py id alloc --type EPC --target <projeto>
```

Saída esperada, em essência: estrutura de registros pronta, zero
registros pré-existentes adotados, nenhuma evidência do método
legado TRAMA, e a orientação sugere automação n8n opcional fora do
núcleo. `sync --check` sai com código 0; o gate reprova antes do preenchimento dos três perfis impostos (`project-context`, `code-signature` e `security-compliance`) e sai com código 0 depois dele. O primeiro Épico
alocado é o EPC-001. A orientação inicial (`registros.orientacao`)
traz a sugestão de automação com quarentena fail-closed, contrato
de transporte, permissões escopadas e revisão por agente distinto —
sugestão, não automação instalada nem provada; o caminho manual
pelos registros é completo sem ela.

## Exemplo 2 — Projeto corporativo limpo, com integração local

Projeto interno que já tem agentes e sistemas conversando — pasta
de agentes do projeto e arquivo de instruções de agentes na raiz —
sem registros pré-existentes:

```sh
python <ferramenta>/cadence.py init --target <projeto>
python <ferramenta>/cadence.py sync --check --target <projeto>
# preencher os três perfis impostos (passo obrigatório da adoção)
python <ferramenta>/gate.py --target <projeto>
python <ferramenta>/cadence.py id alloc --type EPC --target <projeto>
```

Saída esperada, em essência: integração local detectada, orientação
de usar os caminhos do CADENCE sem automação nova, `sync --check` com código 0 e gate com código 0 depois do preenchimento obrigatório dos três perfis impostos, primeiro Épico EPC-001. O programa gerado dentro
do projeto interno é totalmente agnóstico: nenhum nome de pessoa,
empresa ou plataforma do autor no conjunto instalado, nenhum código
interno sai do projeto por esta via e nenhuma publicação central do
método é necessária. Os arquivos de integração do projeto são
preservados byte a byte; confirme os sinais detectados, porque
sinal por existência não prova integração funcionando.

## Exemplo 3 — Projeto com legado TRAMA e numeração prévia

Projeto que usou o método anterior TRAMA e chega com uma decisão
antiga DEC-003 sob `registros.decisoes`, uma ADR-007 sob
`roots.docs`, um guia do método TRAMA sem ID no nome sob
`roots.docs` e o arquivo de entrada da raiz citando o TRAMA:

```sh
python <ferramenta>/cadence.py init --target <projeto>
python <ferramenta>/cadence.py sync --check --target <projeto>
# preencher os três perfis impostos (passo obrigatório da adoção)
python <ferramenta>/gate.py --target <projeto>
python <ferramenta>/cadence.py id alloc --type EPC --target <projeto>
python <ferramenta>/cadence.py id alloc --type DEC --epic EPC-001 --target <projeto>
python <ferramenta>/cadence.py id alloc --type ADR --target <projeto>
```

Saída esperada, em essência: método legado TRAMA detectado, três
arquivos adotados como histórico e uma evidência declarada sem
movimentação. A decisão, a ADR e o guia são movidos para
`registros.historico` preservando o caminho de origem, com manifest
(`registros.manifest_historico`) de origem, destino, hash e
proveniência; o arquivo de entrada da raiz fica onde está, com a
evidência declarada no manifest e na orientação inicial. A
numeração continua sem sobrepor o antigo: o próximo Épico é o
EPC-002 (o primeiro Épico fica ocupado pelo histórico), a próxima
decisão do primeiro Épico é a DEC-004-EPC001 e o próximo ADR é o
ADR-008. `sync --check` sai com código 0 e o gate sai com código 0 sobre a estrutura instalada depois do preenchimento obrigatório dos três perfis impostos. Nada do legado vira vigente sem decisão registrada do
projeto, após leitura e revisão do histórico.

Reexecutar o `init` sobre esta instalação é idempotente: zero
registros adotados de novo, nenhum arquivo gerado reclassificado
como legado — a instância instalada cita o TRAMA como método
anterior — e o conteúdo do projeto permanece byte a byte.

Variante do mesmo exemplo: registros do método anterior guardados
em `.agents/` — Épicos, Specs, Handoffs e Walkthroughs com ID no
nome, ou documento com o termo TRAMA sob diretório de registros —
são adotados do mesmo modo, preservando o caminho de origem sob
`.agents/` no histórico e continuando a numeração acima do maior
número adotado. Arquivo de integração em `.agents/` que apenas
cita o TRAMA, sem ser registro identificável, fica onde está com
a evidência declarada no manifest e na orientação inicial.

## Exemplo 4 — Ambiguidade recusada sem tocar nada

Mesmo projeto do exemplo 3, mas com dois arquivos reivindicando o
mesmo ID antigo — duplicidade mista como `DEC-007` e `dec-007`
incluída —, ou com ID fora do formato canônico em nome ou campo,
ou com o destino histórico já ocupado, ou com campo ID divergente
do nome do arquivo:

```sh
python <ferramenta>/cadence.py init --target <projeto>
```

Saída esperada: código de saída 1, mensagem nomeando o conflito e a
reconciliação esperada, e o projeto byte a byte como estava — sem
instalação parcial, sem movimentação e sem ID registrado. Corrija a
ambiguidade na origem e rode o `init` de novo; o instalador nunca
resolve colisão de numeração por presunção.

## Exemplo 5 — Correção de campo: autossuficiente, hook imperativo e reconciliação

Projeto corporativo com legado TRAMA em `.agents/` (Épicos até
006), `core.hooksPath` apontando para o hook legado ativo e uma
instalação anterior que adotou 0 registros. A instalação nova já
nasce autossuficiente e com o hook imperativo; a instalação
anterior se corrige migrando e reconciliando, sem pasta externa
depois do primeiro passo e sem edição manual de registro:

```sh
python <ferramenta>/cadence.py sondar-legado --target <projeto>
python <ferramenta>/cadence.py migrate --dry-run --target <projeto>
python <ferramenta>/cadence.py migrate --target <projeto>
python <ferramenta-instalada>/cadence.py reconciliar-legado --dry-run --target <projeto>
python <ferramenta-instalada>/cadence.py reconciliar-legado --target <projeto>
python <ferramenta-instalada>/cadence.py sync --check --target <projeto>
python <ferramenta-instalada>/gate.py
python <ferramenta-instalada>/cadence.py id alloc --type EPC --target <projeto>
```

Saída esperada, em essência: a sondagem, somente leitura e
antes de qualquer escrita, retrata o cenário — famílias,
formatos de ID, o que seria adotado, declarado ou fora de
escopo com origens, conflitos, próximos IDs e o
`core.hooksPath` legado — e com `--json` emite o mesmo
relatório estruturado (métricas de campo); sondagem é
diagnóstico de cenário, `--dry-run` é plano de execução:
sondar, ler o relatório, reconciliar. A migração regenera a instância com
método, templates e ferramenta, atualiza o lock e substitui o
hook legado pelo canônico com registro no histórico do
encontrado, de onde apontava e do que foi posto no lugar. A
reconciliação adota os registros identificáveis de `.agents/`
para `registros.historico` com manifest, hash e proveniência,
sem mover registro vigente; o próximo Épico alocado é o EPC-007,
acima do maior legado, sem sobrepor. Nenhum passo depois da
migração usa a pasta externa do pacote. Handoff ou Walkthrough
legado na convenção do contador por Feature —
`Handoff-001-FTR001.md`, `Walkthrough-001-FTR001.md`, sem hífen
no FTR — é forma canônica nessa adoção e reconciliação,
associando `FTR-001` e continuando a numeração acima dela; o
mesmo contador no mesmo Épico+Feature em dois arquivos,
inclusive um em cada forma, recusa sem tocar nada. O escopo do
contador é Épico+Feature: `Handoff-001-FTR003.md` sob
`.agents/handoffs/EPC-001/` e sob `.agents/handoffs/EPC-002/`
adotam os dois, registrando `FTR-003-EPC001` e
`FTR-003-EPC002`. No corpus completo do legado — Épicos até
EPC-007, Specs `SPEC-NNN-EPCNNN` registrando
`EPC-NNN-SPEC-NNN`, Features, Handoffs e Walkthroughs por
pasta de Épico, evidências e anexos sob `evidences/`, ADRs de
quatro dígitos e threat model `TM-NNN` — tudo adota como
histórico e o próximo Épico é o EPC-008; docs, knowledge, ux,
method, rules, skills e tools sem ID de registro que citam
TRAMA são evidência declarada sem movimentação, e o restante
sem o termo ou não-Markdown fora de `evidences/` é fora de
escopo, sem travar a reconciliação.

## PONTOS A AUDITAR

1. **Exemplos contra a ferramenta vigente** — checar: comandos e
   saídas essenciais contra uma instalação real em alvo fictício.
   Risco: exemplo que só o autor consegue reproduzir.
2. **Numeração do exemplo legado** — checar: EPC-002, DEC-004-EPC001
   e ADR-008 acima dos maiores adotados. Risco: exemplo ensinando
   sobreposição de ID antigo.
3. **Bifurcação nos dois perfis limpos** — checar: sugestão de n8n
   só sem integração, caminho sem automação nova com integração.
   Risco: automação citada como entregue.
