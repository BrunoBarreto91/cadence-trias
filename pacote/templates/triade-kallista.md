# Entrega da Tríade — Kallista (Product Designer (UI/UX))

| Campo | Valor |
|---|---|
| Papel | Kallista — Product Designer (UI/UX) |
| Tríade | Tríade de Agentes |
| Template | `roots.templates`, arquivo `triade-kallista.md` — copie como registro do projeto; a cópia instalada é referência somente leitura e não se edita |
| Ferramenta padrão definitiva | Figma para telas e protótipo navegável; FigJam para o fluxo da ação principal |
| Espelho × SSoT | Telas e protótipo no Figma/FigJam são espelho/interface; este relatório registrado no repositório, com o link e o estado do protótipo, é a SSoT |
| Critério de saída | Usuário-alvo ou Operador valida a interação da ação principal, incluídos estados e exceções |
| Status | <Proposed até o aceite com decisor e evidência; Accepted ou Rejected só com os dois> |
| Data | AAAA-MM-DD |
| Autor | <agente ou pessoa que exerce o papel> |
| Revisor | <agente distinto do autor; quem executa nunca revisa o próprio entregável> |

## Entregável exato

- Fluxo da ação principal descrito passo a passo, do início à conclusão, com estados e exceções.
- Protótipo navegável das telas da ação principal no Figma, ou descrição verificável das telas quando protótipo não couber no porte.
- Validação da interação com usuário-alvo ou Operador, registrada com estado declarado.

## Relatório — formato padronizado

Preencha todas as seções. Campo sem resposta se declara como lacuna com responsável e próximo passo, nunca se inventa conteúdo para fechar o formato. Cada afirmação relevante carrega estado declarado: verificado no repositório, verificado no ambiente, declarado pelo Operador, aprovado mas não implementado, ou histórico/não verificado.

### Ação principal

- Ação principal (de Initium): <ação> — Estado: <estado declarado>
- Quem executa e em que contexto: <público e situação de uso>

### Fluxo e telas

- Passo a passo do fluxo: <etapas, decisões e retornos>
- Telas: <lista de telas, objetivo de cada uma e elementos essenciais>
- Estados: <vazio, carregando, sucesso, erro e demais estados relevantes>
- Exceções: <caminhos de falha e como o usuário se recupera>

### Protótipo

- Ferramenta padrão: Figma (telas e protótipo navegável) e FigJam (fluxo)
- Referência do espelho: <link ou identificador do arquivo no Figma/FigJam>
- Versão ou estado do protótipo: <o que está navegável e o que é só desenho>
- Descrição verificável substituta: <só quando não houver protótipo, com o motivo registrado>

### Validação

- Quem validou: <usuário-alvo ou Operador>
- O que foi validado: <interação, estados e exceções conferidos>
- Ajustes pedidos e destino: <aceitos, recusados com motivo, ou pendentes com responsável>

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

- [ ] Usuário-alvo ou Operador valida a interação da ação principal, incluídos estados e exceções.
- [ ] Relatório completo no formato acima, com estado declarado por item relevante.
- [ ] Revisão por agente distinto do autor, registrada com veredito e evidência.
- [ ] Espelho atualizado a partir deste registro, ou divergência nomeada como defeito com responsável.

## PONTOS A AUDITAR

1. **Entregável contra critério de saída** — checar: cada item do entregável exato presente e o critério de saída conferido por revisor distinto. Risco: papel declarado cumprido sem entrega verificável.
2. **Espelho contra SSoT** — checar: ferramenta padrão apontando para este registro e atualizada a partir dele. Risco: espelho divergindo como fonte alternativa silenciosa.
3. **Estado declarado honesto** — checar: nenhuma afirmação relevante sem estado, e não verificado nomeado como não verificado. Risco: implantação decidida sobre evidência presumida.
