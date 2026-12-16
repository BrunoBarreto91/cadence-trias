<!-- nucleo-fixo:inicio trecho=cabecalho --># Assinatura de Código

| Campo | Valor |
|---|---|
| Template | `roots.templates`, arquivo de assinatura de código |
| Uso | Perfil imposto: o instalador cria a cópia preenchível no caminho canônico `registros.assinatura_codigo` do layout, sem opção de pular; a cópia instalada do template é o original somente leitura e não se edita |
| Revisão do perfil | <!-- nucleo-fixo:fim trecho=cabecalho --><!-- area-local:inicio campo=revisao --><preencher: 1 na criação; incrementar após mudança material confirmada><!-- area-local:fim campo=revisao --><!-- nucleo-fixo:inicio trecho=cabecalho-2 --> |
| Última revisão semântica | <!-- nucleo-fixo:fim trecho=cabecalho-2 --><!-- area-local:inicio campo=ultima-revisao --><preencher: data da revisão semântica><!-- area-local:fim campo=ultima-revisao --><!-- nucleo-fixo:inicio trecho=cabecalho-3 --> |
| Revisado por | <!-- nucleo-fixo:fim trecho=cabecalho-3 --><!-- area-local:inicio campo=revisado-por --><preencher: papel responsável><!-- area-local:fim campo=revisado-por --><!-- nucleo-fixo:inicio trecho=cabecalho-4 --> |

> **Finalidade e preenchimento:** este perfil imposto é a assinatura de código do projeto: organização previsível, limites de complexidade, separação entre contratos, guardas e execução e convenções de fluxo para facilitar revisão e manutenção. Preserve o Tier 1, o Tier 2 e a ordem dos divisores. Complete o mapeamento de linguagem, stack e ferramentas nas áreas locais; mapeamento local completa o perfil sem remover, enfraquecer ou contradizer o núcleo. Só acrescente regras em **Complementos do projeto**. O Método (`roots.metodo`) é a fonte das regras; este perfil é a aplicação delas ao projeto, não uma segunda fonte.

<!-- nucleo-fixo:fim trecho=cabecalho-4 -->
<!-- nucleo-fixo:inicio trecho=trava -->## Trava do núcleo e bloqueios

O texto entre marcadores `nucleo-fixo` é o núcleo fixo deste perfil: não edite, remova nem enfraqueça trecho algum — limite, divisor ou protocolo — e não escreva fora das áreas delimitadas por marcadores `area-local`; agente só escreve nas áreas locais. O gate compara o núcleo do arquivo preenchido contra o template original somente leitura e contra o hash registrado no lock, de forma fail-closed: perfil ausente, mapeamento local com placeholder, seção ou campo fixo removido, marcador apagado e núcleo alterado reprovam com achado nomeando perfil e trecho. Mudança legítima do núcleo só por nova versão do pacote ou por decisão registrada do Operador do projeto, com o lock atualizado pelo mecanismo declarado na orientação aos agentes; edição silenciosa de agente nunca é mudança legítima. O gate verifica presença, estrutura e preenchimento estrutural do mapeamento; não verifica se cada arquivo de código do projeto obedece à assinatura nem a veracidade semântica do mapeamento local.

<!-- nucleo-fixo:fim trecho=trava -->
<!-- nucleo-fixo:inicio trecho=proposito -->## Propósito e aplicabilidade

Definir organização previsível, limites de complexidade, separação entre contratos, guardas e execução e convenções de fluxo para facilitar revisão e manutenção. Aplica-se ao código-fonte mantido pelo projeto, independentemente da linguagem.

Não force divisores em artefatos gerados, de terceiros, minificados ou formatos nos quais comentários não sejam válidos. Quando a linguagem não oferecer construção literal, use forma equivalente sem alterar a intenção.

<!-- nucleo-fixo:fim trecho=proposito -->
<!-- nucleo-fixo:inicio trecho=tier1 -->## Tier 1 — Núcleo sempre ativo

- Organize código por domínio e responsabilidade; evite agrupamentos genéricos que escondam a função dos arquivos.
- Cada função, método, callback ou unidade executável equivalente tem no máximo **30 linhas físicas no corpo**. Conte comentários e linhas em branco pertencentes ao corpo segundo a sintaxe da linguagem; exclua assinatura e delimitadores explícitos. Se exceder, extraia responsabilidades coesas; não reduza o limite por conveniência.
- Prefira fluxo explícito, validações antecipadas e baixo aninhamento.
- Trate dados externos como não confiáveis até validação; nomes devem tornar a transição clara.
- Prefira nomes e verbos que expressem intenção; evite nomes vagos.
- Valide configurações obrigatórias na inicialização e falhe explicitamente quando ausentes ou inválidas.
- Use identificadores distintos para falhas que exigem diagnóstico ou tratamento diferentes.
- Delegue sintaxe, formatação e verificações básicas de tipos às ferramentas definidas para a linguagem.
- Em cada arquivo de código-fonte mantido pelo projeto, preserve estes divisores visuais obrigatórios e nesta ordem:

```text
// === 1. CONTRACTS ===
// === 2. GUARDS ===
// === 3. EXECUTION ===
```

Use a sintaxe de comentário válida da linguagem, preservando os rótulos e a ordem. Organize contratos, tipos, schemas e interfaces em **CONTRACTS**; validações, autorização, pré-condições e guards em **GUARDS**; operações e efeitos colaterais em **EXECUTION**.

<!-- nucleo-fixo:fim trecho=tier1 -->
<!-- nucleo-fixo:inicio trecho=tier2 -->## Tier 2 — Protocolo por risco

Ative ao criar ou alterar APIs, autenticação, webhooks, integrações externas ou persistência:

1. Confirme identidade e autorização.
2. Valide e sanitize o contrato de entrada.
3. Execute mutações somente após os gates de identidade e contrato.
4. Não mascare falhas externas; registre contexto técnico útil sem dados sensíveis.
5. Torne operações repetíveis seguras quando houver risco de duplicar efeitos.
6. Produza erros acionáveis com identificador, motivo e orientação de correção, sem dados sensíveis.

Sequência obrigatória: **Identidade/Escopo → Contrato/Sanitização → Mutação**. Aplique tipos nominais a identificadores críticos e idempotência quando suportados pela linguagem e necessários ao risco.

<!-- nucleo-fixo:fim trecho=tier2 -->
<!-- nucleo-fixo:inicio trecho=mapeamento -->## Mapeamento específico do projeto

Complete cada campo do mapeamento local; campo com placeholder reprova no gate. O mapeamento traduz o núcleo para a linguagem e as ferramentas do projeto, sem enfraquecê-lo.

- **Linguagens e versões:** <!-- nucleo-fixo:fim trecho=mapeamento --><!-- area-local:inicio campo=mapeamento-linguagens --><preencher><!-- area-local:fim campo=mapeamento-linguagens --><!-- nucleo-fixo:inicio trecho=mapeamento-2 -->
- **Sintaxe de comentário válida para os divisores:** <!-- nucleo-fixo:fim trecho=mapeamento-2 --><!-- area-local:inicio campo=mapeamento-comentario --><preencher: sintaxe local, preservando os três rótulos e a ordem><!-- area-local:fim campo=mapeamento-comentario --><!-- nucleo-fixo:inicio trecho=mapeamento-3 -->
- **Ferramentas oficiais de lint, formatação e checagem de tipos:** <!-- nucleo-fixo:fim trecho=mapeamento-3 --><!-- area-local:inicio campo=mapeamento-ferramentas --><preencher: nome, versão e comandos; alinhado ao perfil de segurança e conformidade do projeto><!-- area-local:fim campo=mapeamento-ferramentas --><!-- nucleo-fixo:inicio trecho=mapeamento-4 -->
- **Arquitetura/organização por domínio:** <!-- nucleo-fixo:fim trecho=mapeamento-4 --><!-- area-local:inicio campo=mapeamento-dominio --><preencher: convenções locais confirmadas><!-- area-local:fim campo=mapeamento-dominio --><!-- nucleo-fixo:inicio trecho=mapeamento-5 -->
- **Unidades geradas, externas ou formatos não comentáveis excluídos:** <!-- nucleo-fixo:fim trecho=mapeamento-5 --><!-- area-local:inicio campo=mapeamento-exclusoes --><preencher: identificar por caminho/padrão e motivo, ou nenhum><!-- area-local:fim campo=mapeamento-exclusoes --><!-- nucleo-fixo:inicio trecho=mapeamento-6 -->
- **Tipos nominais e padrão de erros do projeto:** <!-- nucleo-fixo:fim trecho=mapeamento-6 --><!-- area-local:inicio campo=mapeamento-erros --><preencher quando aplicável, ou não aplicável com justificativa><!-- area-local:fim campo=mapeamento-erros --><!-- nucleo-fixo:inicio trecho=mapeamento-7 -->

<!-- nucleo-fixo:fim trecho=mapeamento-7 -->
<!-- nucleo-fixo:inicio trecho=complementos -->## Complementos do projeto

Inclua na área local abaixo convenções locais necessárias para stack ou arquitetura que não alterem o núcleo. Identifique escopo, justificativa e fonte da decisão. Não duplique controles de segurança definidos no perfil de segurança e conformidade do projeto. Sem complemento necessário, escreva nenhum.

<!-- nucleo-fixo:fim trecho=complementos --><!-- area-local:inicio campo=complementos --><preencher com regras locais do projeto ou escrever: nenhum><!-- area-local:fim campo=complementos --><!-- nucleo-fixo:inicio trecho=complementos-2 -->
<!-- nucleo-fixo:fim trecho=complementos-2 -->
