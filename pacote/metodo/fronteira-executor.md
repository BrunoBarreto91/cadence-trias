# Fronteira agnóstica de executor — interface mínima

Este documento define o contrato mínimo que qualquer implementação de
Executor cumpre, qualquer que seja a plataforma que executa. Ele é
parte do Método (`roots.metodo`) e não nomeia plataforma nenhuma: qual
implementação está verificada, e qual está deferida e não verificada,
é decisão registrada do projeto, com evidência — nunca afirmação
deste documento.

A interface é mínima de propósito: só o que uma implementação real já
usa. Capacidade que nenhuma implementação verificada exercita não
entra aqui por antecipação; quando entrar, entra com a evidência da
implementação que a provou.

## Papéis na fronteira

- **Coordenador:** autor do Handoff oficial e da ordem de execução.
  Nenhuma execução começa sem Handoff oficial.
- **Executor:** cumpre um Handoff por vez, em branch própria, e
  entrega com Walkthrough como evidência. Não escreve nem altera o
  próprio Handoff, não revisa a própria entrega e não mergeia.
- **Revisor:** agente distinto do Executor da mesma entrega, com
  artefato próprio de revisão. Quando Executor e Revisor forem da
  mesma família ou modelo, a revisão declara essa limitação
  explicitamente: independência de agente não é independência de
  família.
- **Operador:** dono das permissões do Executor, das exceções e do
  gate de fechamento do Épico.

Papel, nesta fronteira, é contrato escrito versionado no
projeto — este documento, o Método e o template do papel —,
não agente de plataforma: qualquer implementação assume o
papel atribuído pelo Handoff pela duração da tarefa e o
devolve ao entregar. Harness com subagentes faz delegação a subagentes, um
Handoff por papel ou tarefa; harness sem subagentes faz
acumulação sequencial, um papel por vez, com registros
separados por papel. Revisão distinta é obrigatória nos dois casos: acumulação
nunca autoriza o Executor a revisar a própria entrega, e sem
Revisor distinto disponível a entrega não entra em aceite.
Adaptador de plataforma é opcional e fica fora do núcleo:
transporta a ordem e aponta para a entrada única do projeto
(`registros.orientacao`), sem substituir o contrato.

## Entrada

1. **Handoff oficial** é a ordem de trabalho: contexto, escopo dentro
   e fora, entregáveis, critérios de aceite e restrições, no arquivo
   da Feature em `registros.handoffs_por_epico`. Instrução solta fora
   do Handoff não amplia escopo.
2. **Envelope de transporte**, quando a implementação o usa, carrega
   no mínimo: identidade do Handoff, da Feature e da Spec; caminhos
   permitidos (`allowed_paths`); exigência de aprovação; e o vínculo
   verificável com o Handoff oficial (hash do conteúdo oficial).
   Envelope inválido, duplicado em conflito ou sem vínculo conferido
   **para a execução antes de invocar o Executor** — falha fechada,
   sem execução parcial silenciosa.
3. **Escopo permitido** é a lista de caminhos do envelope e do
   Handoff. Fora dela, o Executor não cria, altera nem apaga arquivo
   — nem arquivo de controle da própria implementação.

## Permissões

- As permissões do Executor são escopadas pelo Operador, por regra
  explícita e mínima para o fluxo. Bypass total de permissão é
  proibido em qualquer implementação.
- Ferramenta negada por permissão é **erro distinguível**, nunca
  sucesso: entrega que não executou o que o Handoff pede não é
  entrega concluída, e o estado registrado diz isso.
- Nenhuma implementação presume assinatura ou identidade
  autenticada que não tenha custódia definida e registrada. Sem
  custódia, o registro declara a ausência; não a simula.

## Execução

- Uma execução por Handoff por vez. Reexecução só após erro
  transitório distinguível, sem duplicar efeito já produzido;
  conflito de identidade ou de conteúdo para e espera decisão, não
  sobrescreve.
- Handoff incompleto ou contraditório volta ao Coordenador. O
  Executor não improvisa escopo, critério nem entregável.
- O Executor trabalha em branch própria a partir da base indicada e
  não faz push na branch principal, merge, tag, release nem
  publicação.

## Entrega

- A entrega é: branch com o diff, Walkthrough da Feature em
  `registros.walkthroughs_por_epico` (o que foi feito, comandos e
  saídas de verificação, desvios com motivo, pendências) e pedido de
  revisão ao Coordenador. Entrega sem Walkthrough não entra em
  revisão.
- Sucesso, erro transitório e erro definitivo são estados
  distinguíveis no registro da execução. Execução parcial nunca é
  registrada como sucesso.

## Verificação

- Antes de qualquer merge, Revisor distinto confere o diff entregue
  contra o Handoff oficial e os caminhos permitidos, com o gate
  determinístico e a suíte do projeto verdes.
- Essa conferência é **detectiva, não preventiva**: ela pega o desvio
  antes do merge; não impede o Executor de produzi-lo, nem alcança
  dano local não commitado. Nenhuma implementação declara equivalência
  com controle preventivo que ela não exercitou.
- Controle preventivo (hook ou equivalente) só é declarado ativo
  depois de exercitado no ambiente real da implementação, com
  evidência registrada. Código revisado de controle não é controle
  ligado.

## Implementações

Cada projeto registra as suas implementações nesta forma, em decisão
própria — este documento não as nomeia:

| Implementação | Estado | Evidência |
|---|---|---|
| `<nome da implementação>` | `<verificada \| deferida e não verificada>` | `<piloto, revisão e registros que provam o estado>` |

Implementação deferida não é implementação atendida: nenhum critério
dela muda de avaliação por existir código, desenho ou intenção.
Reativar implementação deferida exige revalidação contra o contrato e
a topologia vigentes à época — deferimento não é pausa com garantia.

## Fora da interface

Orquestração entre agentes, fila ou transporte concreto, formato de
envelope além do mínimo acima, hook preventivo e assinatura de
aprovação são desenho de cada implementação, fora desta fronteira.
Automação de execução é adaptador opcional fora do núcleo do
método: com integração local entre agentes e sistemas, a orientação
é usar os caminhos do método por ela, sem automação nova; sem
integração, o método sugere automação de orquestração reaproveitando
quarentena fail-closed, contrato de transporte, permissões
escopadas e revisão por agente distinto — sugestão registrada na
orientação inicial da instalação, nunca automação instalada ou
declarada provada pelo método. A orientação completa aos agentes
está no documento de orientação, ao lado deste, em `roots.metodo`.
O que a fronteira garante é o contrato: Handoff oficial como ordem,
escopo permitido, permissões escopadas, entrega com evidência e
verificação por agente distinto.
