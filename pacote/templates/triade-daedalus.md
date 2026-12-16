# Entrega da Tríade — Daedalus (Arquiteto de Software)

| Campo | Valor |
|---|---|
| Papel | Daedalus — Arquiteto de Software |
| Tríade | Tríade de Agentes |
| Template | `roots.templates`, arquivo `triade-daedalus.md` — copie como registro do projeto; a cópia instalada é referência somente leitura e não se edita |
| Ferramenta padrão definitiva | Figma/FigJam para diagramas de arquitetura, fluxo e topologia |
| Espelho × SSoT | Diagramas no Figma/FigJam são espelho/interface, versionados junto à decisão que os originou; este relatório e a decisão registrada no repositório são a SSoT |
| Critério de saída | Decisão de stack registrada com alternativas e estimativa, respeitando as restrições de Terminus |
| Status | <Proposed até o aceite com decisor e evidência; Accepted ou Rejected só com os dois> |
| Data | AAAA-MM-DD |
| Autor | <agente ou pessoa que exerce o papel> |
| Revisor | <agente distinto do autor; quem executa nunca revisa o próprio entregável> |

## Entregável exato

- Avaliação de viabilidade técnica do MVP e do roadmap.
- Stack escolhida com alternativas consideradas, motivos e consequências.
- Estimativa de esforço e horas por Épico ou entrega, com premissas declaradas.
- Diagramas de arquitetura, fluxo e topologia no Figma/FigJam, referenciados a partir da decisão.

## Relatório — formato padronizado

Preencha todas as seções. Campo sem resposta se declara como lacuna com responsável e próximo passo, nunca se inventa conteúdo para fechar o formato. Cada afirmação relevante carrega estado declarado: verificado no repositório, verificado no ambiente, declarado pelo Operador, aprovado mas não implementado, ou histórico/não verificado.

### Viabilidade

- Viabilidade do MVP: <viável, viável com restrições, ou inviável, com evidência>
- Restrições de Terminus conferidas: <prazo, custo, regulação e legado contra a solução>

### Stack e alternativas

- Stack escolhida: <linguagens, frameworks, dados, infra e integrações>
- Alternativas consideradas: <cada alternativa, motivo de descarte ou adiamento>
- Consequências da escolha: <custo, risco, operação e evolução>
- Ferramentas oficiais da stack: <lint, tipos, testes e verificações a declarar no perfil de segurança e conformidade>

### Arquitetura e diagramas

- Visão de arquitetura: <componentes, fronteiras e fluxos principais>
- Ferramenta padrão: Figma/FigJam para diagramas de arquitetura, fluxo e topologia
- Referência do espelho: <link ou identificador dos diagramas, versionados junto à decisão>
- Decisões de arquitetura registradas: <identificadores dos registros de decisão>

### Estimativa

- Esforço estimado: <horas ou faixas por Épico ou entrega>
- Premissas: <o que a estimativa assume e o que a invalida>
- Riscos técnicos: <risco, impacto e mitigação>

## Assunção do papel e modo de execução

Este papel é contrato escrito versionado no projeto, não
agente de plataforma: quem preenche assume o papel atribuído
pelo Handoff pela duração da tarefa e o devolve ao entregar.
Comece pela entrada única em `registros.orientacao`.

- Handoff que atribuiu o papel: <referência do Handoff>
- Modo de execução: <delegação a subagentes, quando o harness
  permite | acumulação sequencial pela mesma IA, um papel por
  vez, com a troca declarada neste registro>
- Registro separado deste papel: <este arquivo; um registro
  por papel, mesmo em acumulação sequencial>
- Revisor distinto designado: <agente distinto do autor;
  revisão distinta é obrigatória nos dois modos — sem revisor
  distinto disponível, o aceite para e aguarda o Operador>

## Evidência e estado declarado

- <evidência que sustenta cada conclusão: registro, comando e saída, ou referência do espelho com estado>
- <o que não foi verificado, nomeado como não verificado>

## Limites e riscos

- <limite desta entrega e risco associado, com dono>
- Ferramenta padrão é espelho/interface: divergência entre espelho e registro resolve-se pelo registro, e espelho desatualizado é defeito de governança.
- Troca da ferramenta padrão só por decisão registrada do projeto, mantendo entregável, formato, critério de saída e SSoT.

## Critério de saída

- [ ] Decisão de stack registrada com alternativas e estimativa, respeitando as restrições de Terminus.
- [ ] Relatório completo no formato acima, com estado declarado por item relevante.
- [ ] Revisão por agente distinto do autor, registrada com veredito e evidência.
- [ ] Espelho atualizado a partir deste registro, ou divergência nomeada como defeito com responsável.

## PONTOS A AUDITAR

1. **Entregável contra critério de saída** — checar: cada item do entregável exato presente e o critério de saída conferido por revisor distinto. Risco: papel declarado cumprido sem entrega verificável.
2. **Espelho contra SSoT** — checar: ferramenta padrão apontando para este registro e atualizada a partir dele. Risco: espelho divergindo como fonte alternativa silenciosa.
3. **Estado declarado honesto** — checar: nenhuma afirmação relevante sem estado, e não verificado nomeado como não verificado. Risco: implantação decidida sobre evidência presumida.
