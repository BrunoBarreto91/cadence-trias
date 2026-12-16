# Entrega da Tríade — Tyché (Product Manager)

| Campo | Valor |
|---|---|
| Papel | Tyché — Product Manager |
| Tríade | Tríade de Agentes |
| Template | `roots.templates`, arquivo `triade-tyche.md` — copie como registro do projeto; a cópia instalada é referência somente leitura e não se edita |
| Ferramenta padrão definitiva | Roadmap, backlog priorizado, critérios de aceite e decisões de produto; ferramenta de gestão do projeto como espelho |
| Espelho × SSoT | Roadmap e backlog na ferramenta de gestão são espelho; o registro deste relatório no repositório é a SSoT |
| Critério de saída | Operador aprova problema, público, MVP, fora de escopo e porte dimensionado |
| Status | <Proposed até o aceite com decisor e evidência; Accepted ou Rejected só com os dois> |
| Data | AAAA-MM-DD |
| Autor | <agente ou pessoa que exerce o papel> |
| Revisor | <agente distinto do autor; quem executa nunca revisa o próprio entregável> |

## Entregável exato

- Respostas de Initium registradas com estado declarado por item: problema que o software resolve, quem vai usar e como o usuário faria a ação principal na tela.
- Respostas de Terminus registradas com estado declarado por item: Definition of Done, restrições inegociáveis (prazo, custo, regulação, legado) e o que ficará de fora.
- Classificação da variável no Trivium (em desenvolvimento, novo ou com método anterior/legado) e modo de captura usado.
- MVP delimitado e roadmap em Épicos, com critérios de aceite do primeiro Épico.
- Dimensionamento Pequeno, Médio ou Grande decidido pela Tríade, com evidência e justificativa; sugestão do Operador e divergência registrada, quando houver, com o risco assumido nomeado.
- Sugestão de agentes especialistas com justificativa registrada, para provisionamento do Operador.

## Relatório — formato padronizado

Preencha todas as seções. Campo sem resposta se declara como lacuna com responsável e próximo passo, nunca se inventa conteúdo para fechar o formato. Cada afirmação relevante carrega estado declarado: verificado no repositório, verificado no ambiente, declarado pelo Operador, aprovado mas não implementado, ou histórico/não verificado.

### Initium — Abertura

- Problema que o software resolve: <resposta> — Estado: <verificado no repositório | verificado no ambiente | declarado pelo Operador | aprovado mas não implementado | histórico/não verificado>
- Quem vai usar: <público-alvo> — Estado: <estado declarado>
- Ação principal na tela: <como o usuário faria> — Estado: <estado declarado>

### Terminus — Fechamento

- Definition of Done: <como saberemos que funcionou, e foi atingido> — Estado: <estado declarado>
- Restrições inegociáveis: <prazo, custo, regulação, legado> — Estado: <estado declarado>
- Fora de escopo: <o que ficará de fora> — Estado: <estado declarado>

### Trivium — variável e captura

- Variável: <em desenvolvimento | novo | com método anterior/legado>
- Modo de captura: <análise do repositório confirmada com o negócio | entrevista técnica | leitura do histórico adotado>
- Legado lido como evidência: <o que o histórico ensinou, sem tratar legado como vigente>

### MVP e roadmap

- MVP delimitado: <menor entrega que resolve o problema para o público>
- Roadmap em Épicos: <Épicos previstos, objetivo de cada um e ordem>
- Critérios de aceite do primeiro Épico: <critérios verificáveis>

### Dimensionamento

- Porte decidido pela Tríade: <Pequeno | Médio | Grande>
- Evidência e justificativa: <fatos de Initium e Terminus que sustentam o porte>
- Sugestão do Operador: <tamanho sugerido, quando houver>
- Divergência registrada: <decisão do Operador assumindo o risco nomeado, ou nenhuma>
- Gatilhos declarados: <dados pessoais, exposição externa, regulação, terceiros, stack — os que ativam papéis além do nível>
- Papéis ativos e acúmulos: <quem exerce cada papel, com registros separados>

### Especialistas sugeridos

- Especialista sugerido: <papel e escopo> — Justificativa: <por que o escopo e a stack pedem>
- Provisionamento: <orientações e SKILLs a cargo do Operador; nenhum agente nasce por decisão autônoma>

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

- [ ] Operador aprova problema, público, MVP, fora de escopo e porte dimensionado.
- [ ] Relatório completo no formato acima, com estado declarado por item relevante.
- [ ] Revisão por agente distinto do autor, registrada com veredito e evidência.
- [ ] Espelho atualizado a partir deste registro, ou divergência nomeada como defeito com responsável.

## PONTOS A AUDITAR

1. **Entregável contra critério de saída** — checar: cada item do entregável exato presente e o critério de saída conferido por revisor distinto. Risco: papel declarado cumprido sem entrega verificável.
2. **Espelho contra SSoT** — checar: ferramenta padrão apontando para este registro e atualizada a partir dele. Risco: espelho divergindo como fonte alternativa silenciosa.
3. **Estado declarado honesto** — checar: nenhuma afirmação relevante sem estado, e não verificado nomeado como não verificado. Risco: implantação decidida sobre evidência presumida.
