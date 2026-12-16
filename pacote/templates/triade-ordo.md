# Entrega da Tríade — Ordo (Analista de Governança)

| Campo | Valor |
|---|---|
| Papel | Ordo — Analista de Governança |
| Tríade | Tríade de Segurança |
| Template | `roots.templates`, arquivo `triade-ordo.md` — copie como registro do projeto; a cópia instalada é referência somente leitura e não se edita |
| Ferramenta padrão definitiva | Notion como base de conhecimento e quadro kanban sob a Governança |
| Espelho × SSoT | Base de conhecimento e quadro no Notion são espelho legível; os registros do Método no repositório são a SSoT, e espelho desatualizado é defeito de governança |
| Critério de saída | Cada entregável da implantação tem dono nomeado e registro localizável no repositório, com espelhos atualizados a partir dos registros |
| Status | <Proposed até o aceite com decisor e evidência; Accepted ou Rejected só com os dois> |
| Data | AAAA-MM-DD |
| Autor | <agente ou pessoa que exerce o papel> |
| Revisor | <agente distinto do autor; quem executa nunca revisa o próprio entregável> |

## Entregável exato

- Donos, regras e processo da implantação definidos e registrados.
- Rastreabilidade: cada entregável com dono, registro e estado localizáveis.
- Base de conhecimento e quadro kanban no Notion mantidos como espelho dos registros.
- Desempenho e riscos da implantação monitorados, com achados registrados.

## Relatório — formato padronizado

Preencha todas as seções. Campo sem resposta se declara como lacuna com responsável e próximo passo, nunca se inventa conteúdo para fechar o formato. Cada afirmação relevante carrega estado declarado: verificado no repositório, verificado no ambiente, declarado pelo Operador, aprovado mas não implementado, ou histórico/não verificado.

### Donos e regras

- Dono por entregável: <entregável e papel ou pessoa responsável>
- Regras do processo: <como se decide, se revisa e se aceita, sem regra só em conversa>
- Exceções vigentes: <exceção, decisão que a registra e prazo>

### Rastreabilidade

- Registro de cada entregável: <onde vive no repositório, um arquivo por registro>
- Histórico e legado: <o que foi adotado como histórico e onde está o manifest>
- Estado de cada frente: <em andamento, aguardando decisão, concluída, com evidência>

### Espelhos sob a Governança

- Ferramenta padrão: Notion como base de conhecimento e quadro kanban
- Referência do espelho: <link ou identificador da base e do quadro>
- Atualização do espelho: <quando foi atualizado a partir dos registros e por quem>
- Divergência espelho contra registro: <nenhuma, ou defeito nomeado com correção e responsável>

### Desempenho e riscos

- Indicadores acompanhados: <o que se mede da implantação e do processo>
- Riscos monitorados: <risco, dono e mitigação>
- Achados de governança: <achado, severidade e destino registrado>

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

- [ ] Cada entregável da implantação tem dono nomeado e registro localizável no repositório, com espelhos atualizados a partir dos registros.
- [ ] Relatório completo no formato acima, com estado declarado por item relevante.
- [ ] Revisão por agente distinto do autor, registrada com veredito e evidência.
- [ ] Espelho atualizado a partir deste registro, ou divergência nomeada como defeito com responsável.

## PONTOS A AUDITAR

1. **Entregável contra critério de saída** — checar: cada item do entregável exato presente e o critério de saída conferido por revisor distinto. Risco: papel declarado cumprido sem entrega verificável.
2. **Espelho contra SSoT** — checar: ferramenta padrão apontando para este registro e atualizada a partir dele. Risco: espelho divergindo como fonte alternativa silenciosa.
3. **Estado declarado honesto** — checar: nenhuma afirmação relevante sem estado, e não verificado nomeado como não verificado. Risco: implantação decidida sobre evidência presumida.
