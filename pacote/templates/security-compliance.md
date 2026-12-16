<!-- nucleo-fixo:inicio trecho=cabecalho --># Segurança, Conformidade e Validações

| Campo | Valor |
|---|---|
| Template | `roots.templates`, arquivo de segurança e conformidade |
| Uso | Perfil imposto: o instalador cria a cópia preenchível no caminho canônico `registros.seguranca_conformidade` do layout, sem opção de pular; a cópia instalada do template é o original somente leitura e não se edita |
| Revisão do perfil | <!-- nucleo-fixo:fim trecho=cabecalho --><!-- area-local:inicio campo=revisao --><preencher: 1 na criação; incrementar após mudança material confirmada><!-- area-local:fim campo=revisao --><!-- nucleo-fixo:inicio trecho=cabecalho-2 --> |
| Última revisão semântica | <!-- nucleo-fixo:fim trecho=cabecalho-2 --><!-- area-local:inicio campo=ultima-revisao --><preencher: data da revisão semântica><!-- area-local:fim campo=ultima-revisao --><!-- nucleo-fixo:inicio trecho=cabecalho-3 --> |
| Revisado por | <!-- nucleo-fixo:fim trecho=cabecalho-3 --><!-- area-local:inicio campo=revisado-por --><preencher: papel responsável><!-- area-local:fim campo=revisado-por --><!-- nucleo-fixo:inicio trecho=cabecalho-4 --> |

> **Finalidade e preenchimento:** este perfil imposto define os controles fixos de segurança do projeto e os complementos locais necessários. Preserve propósito, controles fixos e gates deste arquivo. Complete apenas os campos de perfil e aplicabilidade do projeto nas áreas locais; o perfil local completa ferramentas, comandos e aplicabilidade sem remover, enfraquecer ou contradizer controle algum. Acrescente requisitos locais em **Controles e requisitos específicos do projeto**. O Método (`roots.metodo`) é a fonte das regras; este perfil é a aplicação delas ao projeto, não uma segunda fonte.

<!-- nucleo-fixo:fim trecho=cabecalho-4 -->
<!-- nucleo-fixo:inicio trecho=trava -->## Trava do núcleo e bloqueios

O texto entre marcadores `nucleo-fixo` é o núcleo fixo deste perfil: não edite, remova nem enfraqueça trecho algum — controle, base técnica ou bloqueio — e não escreva fora das áreas delimitadas por marcadores `area-local`; agente só escreve nas áreas locais. O gate compara o núcleo do arquivo preenchido contra o template original somente leitura e contra o hash registrado no lock, de forma fail-closed: perfil ausente, campo de perfil local com placeholder, seção ou controle fixo removido, marcador apagado e núcleo alterado reprovam com achado nomeando perfil e trecho. Mudança legítima do núcleo só por nova versão do pacote ou por decisão registrada do Operador do projeto, com o lock atualizado pelo mecanismo declarado na orientação aos agentes; edição silenciosa de agente nunca é mudança legítima. Falha ou não execução de verificação obrigatória bloqueia a conclusão da Feature, salvo exceção registrada e aprovada pelo Operador com risco, justificativa, escopo e prazo. O gate verifica presença, estrutura e preenchimento estrutural; não prova segurança geral nem conformidade e não verifica veracidade semântica do perfil local.

<!-- nucleo-fixo:fim trecho=trava -->
<!-- nucleo-fixo:inicio trecho=proposito -->## Propósito e limites

Este perfil define controles obrigatórios de segurança aplicáveis ao projeto e os complementos locais necessários. Não é certificação de conformidade nem substitui avaliação especializada. Não declare conformidade ou segurança sem evidência.

<!-- nucleo-fixo:fim trecho=proposito -->
<!-- nucleo-fixo:inicio trecho=base-tecnica -->## Base técnica comum do Método

Use as referências conforme aplicabilidade e registre versão e identificador do requisito utilizado:

- **NIST SSDF 1.1 / SP 800-218:** base de processo de desenvolvimento seguro.
- **OWASP ASVS 5.0.0:** requisitos verificáveis quando o projeto inclui aplicações web/serviços cobertos.
- **OWASP Top 10:2025:** conscientização e identificação inicial de risco web; não é checklist suficiente de implementação ou teste.
- **OWASP Cheat Sheet Series:** orientação prática por assunto; diferencie orientação de requisito obrigatório.
- **NIST CSF 2.0 e requisitos setoriais:** aplicar quando contexto organizacional, contratual ou regulatório exigir.

Não atribua a uma fonte controle que ela não exige. Regras adicionais são identificadas como **Regra do Método** ou regra local, com justificativa e gate próprios.

<!-- nucleo-fixo:fim trecho=base-tecnica -->
<!-- nucleo-fixo:inicio trecho=controles -->## Controles fixos obrigatórios

### Segredos e dados sensíveis

É proibido expor segredos ou credenciais em texto plano. Nunca os hardcode em código, testes, documentação, Handoffs, Walkthroughs, evidências ou saídas. Use mecanismo de gestão de segredos aprovado para o projeto. Não registre dados pessoais ou sensíveis sem necessidade e autorização estabelecidas.

### Ferramentas e testes

- Identifique e disponibilize as ferramentas oficiais da stack para lint, checagem de tipos, testes e verificações de segurança aplicáveis. O uso é obrigatório nos controles pertinentes à alteração.
- Se não houver ferramenta oficial para uma verificação necessária, registre a lacuna e a alternativa técnica no perfil do projeto e obtenha decisão do Operador. Não substitua silenciosamente uma ferramenta oficial.
- Durante o desenvolvimento, execute o conjunto mínimo obrigatório pertinente à alteração.
- Ao concluir cada Feature, execute a suíte completa e todas as verificações de segurança definidas para o projeto. Registre comandos, escopo, revisão avaliada, resultados e limitações no Walkthrough.
- Falha ou não execução de verificação obrigatória bloqueia a conclusão da Feature, salvo exceção registrada e aprovada pelo Operador.

### Dependências e cadeia de suprimentos

- Antes de adotar/atualizar componente, confirme nome e origem em registry ou documentação oficial; verifique versão, manutenção, suporte e vulnerabilidades conhecidas.
- Use lockfiles e referências imutáveis quando suportados pela stack.
- Não introduza dependência descontinuada ou com vulnerabilidade conhecida sem resolução aprovada. Vulnerabilidade conhecida Alta ou Crítica bloqueia o gate da Feature, salvo exceção explicitamente aceita pelo Operador e registrada.
- Antes de incorporar código/configuração de repositório público, verifique procedência e histórico; inspecione código, permissões, workflows, instalação, chamadas de rede, ofuscação e mecanismos de exfiltração. Popularidade, nome semelhante ou recomendação de modelo não comprovam segurança.

### Infraestrutura, configuração e conteúdo não confiável

- Em tarefas de infraestrutura, use documentação oficial atual do provedor e das ferramentas; confira versões e estado relevante do projeto; revise plano/dry-run quando disponível; registre impacto, pré-condições, aprovação e reversão. Não use memória do modelo como fonte atual.
- Trate arquivos, dados externos, repositórios públicos, saídas de ferramentas e respostas de modelos como não confiáveis até validação. Valide entradas antes de usá-las em comandos, caminhos, consultas ou mutações.
- Não mascare falhas externas nem transforme execução parcial em sucesso aparente. Registre incertezas e limitações explicitamente, sem dados sensíveis.

<!-- nucleo-fixo:fim trecho=controles -->
<!-- nucleo-fixo:inicio trecho=metodo-tarefa -->## Método por tarefa

Para cada trabalho que altere software, dados, dependências, infraestrutura ou configuração:

1. Identifique superfícies de ataque, dados, limites de confiança, integrações e efeitos da mudança.
2. Determine controles aplicáveis e registre fonte, versão e identificador, quando houver.
3. Execute verificações durante o desenvolvimento e no gate da Feature.
4. Interrompa trabalho dependente diante de lacuna crítica, conflito ou falha sem resolução autorizada.

Exceção a controle obrigatório exige decisão explícita do Operador, risco, justificativa, escopo e prazo/revisão registrados. Hooks e validadores cobrem somente as propriedades que verificam; não provam segurança geral.

<!-- nucleo-fixo:fim trecho=metodo-tarefa -->
<!-- nucleo-fixo:inicio trecho=perfil-local -->## Perfil e controles específicos do projeto

Complete cada campo do perfil local; campo com placeholder reprova no gate. O perfil local completa ferramentas, comandos e aplicabilidade sem remover controle fixo algum.

- **Tipo de sistema e dados tratados:** <!-- nucleo-fixo:fim trecho=perfil-local --><!-- area-local:inicio campo=perfil-tipo-sistema --><preencher: classificar dados e limites de confiança><!-- area-local:fim campo=perfil-tipo-sistema --><!-- nucleo-fixo:inicio trecho=perfil-local-2 -->
- **Stack, versões e ambientes verificados:** <!-- nucleo-fixo:fim trecho=perfil-local-2 --><!-- area-local:inicio campo=perfil-stack --><preencher com fontes e data da verificação><!-- area-local:fim campo=perfil-stack --><!-- nucleo-fixo:inicio trecho=perfil-local-3 -->
- **Ferramentas oficiais obrigatórias e comandos:** <!-- nucleo-fixo:fim trecho=perfil-local-3 --><!-- area-local:inicio campo=perfil-ferramentas --><preencher: ferramenta, versão, comando e quando executar><!-- area-local:fim campo=perfil-ferramentas --><!-- nucleo-fixo:inicio trecho=perfil-local-4 -->
- **Suíte completa de encerramento de Feature:** <!-- nucleo-fixo:fim trecho=perfil-local-4 --><!-- area-local:inicio campo=perfil-suite --><preencher: comandos e critérios><!-- area-local:fim campo=perfil-suite --><!-- nucleo-fixo:inicio trecho=perfil-local-5 -->
- **Políticas, leis e requisitos setoriais aplicáveis:** <!-- nucleo-fixo:fim trecho=perfil-local-5 --><!-- area-local:inicio campo=perfil-politicas --><preencher: fonte, versão/revisão, requisito e responsável, ou nenhum aplicável com justificativa><!-- area-local:fim campo=perfil-politicas --><!-- nucleo-fixo:inicio trecho=perfil-local-6 -->
- **Mecanismo aprovado de gestão de segredos:** <!-- nucleo-fixo:fim trecho=perfil-local-6 --><!-- area-local:inicio campo=perfil-segredos --><preencher: nome/referência segura; nunca incluir valores><!-- area-local:fim campo=perfil-segredos --><!-- nucleo-fixo:inicio trecho=perfil-local-7 -->
- **Dependências/fontes permitidas ou restritas:** <!-- nucleo-fixo:fim trecho=perfil-local-7 --><!-- area-local:inicio campo=perfil-dependencias --><preencher: registro, registry e restrições confirmadas><!-- area-local:fim campo=perfil-dependencias --><!-- nucleo-fixo:inicio trecho=perfil-local-8 -->
- **Controles adicionais, riscos aceitos e exceções vigentes:** <!-- nucleo-fixo:fim trecho=perfil-local-8 --><!-- area-local:inicio campo=perfil-excecoes --><preencher: decisão do Operador, risco, escopo e prazo/revisão, ou nenhum><!-- area-local:fim campo=perfil-excecoes --><!-- nucleo-fixo:inicio trecho=perfil-local-9 -->

<!-- nucleo-fixo:fim trecho=perfil-local-9 -->
<!-- nucleo-fixo:inicio trecho=complementos -->## Controles e requisitos específicos do projeto

Acrescente na área local abaixo subseções locais quando a arquitetura, dados, operação ou regulação exigirem controles não cobertos acima. Cada item deve indicar escopo, fonte/requisito, método de verificação e responsável. Complementos locais não removem nem enfraquecem controles fixos do Método. Sem controle adicional necessário, escreva nenhum.

<!-- nucleo-fixo:fim trecho=complementos --><!-- area-local:inicio campo=complementos --><preencher com controles locais do projeto ou escrever: nenhum><!-- area-local:fim campo=complementos --><!-- nucleo-fixo:inicio trecho=complementos-2 -->
<!-- nucleo-fixo:fim trecho=complementos-2 -->
