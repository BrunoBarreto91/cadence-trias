# Entrega da Tríade — Argos (Analista de Segurança)

| Campo | Valor |
|---|---|
| Papel | Argos — Analista de Segurança |
| Tríade | Tríade de Segurança |
| Template | `roots.templates`, arquivo `triade-argos.md` — copie como registro do projeto; a cópia instalada é referência somente leitura e não se edita |
| Ferramenta padrão definitiva | Verificações oficiais da stack declaradas no `security-compliance` (lint, tipos, testes e varreduras) |
| Espelho × SSoT | Saída de varredura e painel de ferramenta são espelho; este relatório registrado no repositório, com comandos e resultados, é a SSoT |
| Critério de saída | Controles do `security-compliance` atendidos no escopo, ou exceção registrada do Operador com risco, justificativa, escopo e prazo |
| Status | <Proposed até o aceite com decisor e evidência; Accepted ou Rejected só com os dois> |
| Data | AAAA-MM-DD |
| Autor | <agente ou pessoa que exerce o papel> |
| Revisor | <agente distinto do autor; quem executa nunca revisa o próprio entregável> |

## Entregável exato

- Superfícies de ataque do escopo, com modelagem de ameaças.
- Vulnerabilidades identificadas e proteções implementadas ou exigidas.
- Verificações oficiais da stack executadas, com comandos e resultados registrados.
- Conscientização da equipe e resposta a incidentes enquadradas para o porte.

## Relatório — formato padronizado

Preencha todas as seções. Campo sem resposta se declara como lacuna com responsável e próximo passo, nunca se inventa conteúdo para fechar o formato. Cada afirmação relevante carrega estado declarado: verificado no repositório, verificado no ambiente, declarado pelo Operador, aprovado mas não implementado, ou histórico/não verificado.

### Superfícies e ameaças

- Superfícies de ataque: <entradas, integrações, dados e exposição externa>
- Modelagem de ameaças: <atores, vetores e impacto por superfície>
- Gatilhos de segurança declarados: <dados pessoais, exposição externa, regulação, terceiros>

### Vulnerabilidades e proteções

- Vulnerabilidade: <achado, severidade e evidência> — Proteção: <controle aplicado ou exigido>
- Segredos e dados sensíveis: <onde vivem, quem acessa e como são protegidos; segredo só em vault>
- Dependências e cadeia de suprimentos: <origem, atualização e verificação>

### Verificações oficiais

- Ferramentas oficiais da stack: <as declaradas no `security-compliance`; fora da lista não substitui a oficial em silêncio>
- Comandos executados e resultados: <comando exato e saída resumida>
- Falha ou não execução: <bloqueia a conclusão, salvo exceção registrada do Operador com risco, justificativa, escopo e prazo>

### Operação de segurança

- Monitoramento e resposta a incidentes: <como ameaça e incidente são detectados e tratados no porte>
- Conscientização da equipe: <orientações registradas para quem constrói e opera>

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

- [ ] Controles do `security-compliance` atendidos no escopo, ou exceção registrada do Operador com risco, justificativa, escopo e prazo.
- [ ] Relatório completo no formato acima, com estado declarado por item relevante.
- [ ] Revisão por agente distinto do autor, registrada com veredito e evidência.
- [ ] Espelho atualizado a partir deste registro, ou divergência nomeada como defeito com responsável.

## PONTOS A AUDITAR

1. **Entregável contra critério de saída** — checar: cada item do entregável exato presente e o critério de saída conferido por revisor distinto. Risco: papel declarado cumprido sem entrega verificável.
2. **Espelho contra SSoT** — checar: ferramenta padrão apontando para este registro e atualizada a partir dele. Risco: espelho divergindo como fonte alternativa silenciosa.
3. **Estado declarado honesto** — checar: nenhuma afirmação relevante sem estado, e não verificado nomeado como não verificado. Risco: implantação decidida sobre evidência presumida.
