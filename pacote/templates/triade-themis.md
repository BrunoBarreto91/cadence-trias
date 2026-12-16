# Entrega da Tríade — Themis (Analista de Conformidade)

| Campo | Valor |
|---|---|
| Papel | Themis — Analista de Conformidade |
| Tríade | Tríade de Segurança |
| Template | `roots.templates`, arquivo `triade-themis.md` — copie como registro do projeto; a cópia instalada é referência somente leitura e não se edita |
| Ferramenta padrão definitiva | Matriz de controles e evidências registrada no repositório, com trilha de auditoria |
| Espelho × SSoT | Planilha ou painel externo de controles é espelho; a matriz registrada no repositório, com evidência por controle, é a SSoT |
| Critério de saída | Auditoria possível a partir dos registros, sem fonte externa: cada controle com evidência ou exceção registrada |
| Status | <Proposed até o aceite com decisor e evidência; Accepted ou Rejected só com os dois> |
| Data | AAAA-MM-DD |
| Autor | <agente ou pessoa que exerce o papel> |
| Revisor | <agente distinto do autor; quem executa nunca revisa o próprio entregável> |

## Entregável exato

- Adequação a privacidade e proteção de dados do escopo.
- Conformidade com o framework do Método e compliance by design.
- Avaliação de fornecedores e terceiros (Third-Party Risk).
- Matriz de controles e evidências com trilha de auditoria completa.

## Relatório — formato padronizado

Preencha todas as seções. Campo sem resposta se declara como lacuna com responsável e próximo passo, nunca se inventa conteúdo para fechar o formato. Cada afirmação relevante carrega estado declarado: verificado no repositório, verificado no ambiente, declarado pelo Operador, aprovado mas não implementado, ou histórico/não verificado.

### Privacidade e dados

- Dados pessoais tratados: <quais, finalidade, base e retenção>
- Proteção de dados: <controles de acesso, minimização e descarte>
- Direitos e canais: <como o titular exerce direitos, quando aplicável>

### Conformidade com o Método

- Framework conferido: <regras do Método aplicáveis e estado de cada uma>
- Compliance by design: <decisões de desenho que nascem conformes, com registro>
- Desvios: <desvio, decisão que o registra ou correção com responsável e prazo>

### Terceiros

- Fornecedor ou terceiro: <serviço, dados compartilhados e finalidade>
- Avaliação de risco: <risco, evidência conferida e aceite registrado>
- Contrato e saída: <compromissos de proteção e plano de saída>

### Matriz de controles e evidências

- Controle: <controle exigido> — Evidência: <registro que prova> — Estado: <atendido, exceção registrada ou pendente com responsável>
- Trilha de auditoria: <como um auditor reconstrói decisão e evidência só dos registros>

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

- [ ] Auditoria possível a partir dos registros, sem fonte externa: cada controle com evidência ou exceção registrada.
- [ ] Relatório completo no formato acima, com estado declarado por item relevante.
- [ ] Revisão por agente distinto do autor, registrada com veredito e evidência.
- [ ] Espelho atualizado a partir deste registro, ou divergência nomeada como defeito com responsável.

## PONTOS A AUDITAR

1. **Entregável contra critério de saída** — checar: cada item do entregável exato presente e o critério de saída conferido por revisor distinto. Risco: papel declarado cumprido sem entrega verificável.
2. **Espelho contra SSoT** — checar: ferramenta padrão apontando para este registro e atualizada a partir dele. Risco: espelho divergindo como fonte alternativa silenciosa.
3. **Estado declarado honesto** — checar: nenhuma afirmação relevante sem estado, e não verificado nomeado como não verificado. Risco: implantação decidida sobre evidência presumida.
