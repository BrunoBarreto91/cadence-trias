<!-- nucleo-fixo:inicio trecho=cabecalho --># Contexto do Projeto — Perfil e Estado Atual

| Campo | Valor |
|---|---|
| Template | `roots.templates`, arquivo de contexto do projeto |
| Uso | Perfil imposto: o instalador cria a cópia preenchível no caminho canônico `registros.contexto` do layout, sem opção de pular; a cópia instalada do template é o original somente leitura e não se edita |
| Revisão do contexto | <!-- nucleo-fixo:fim trecho=cabecalho --><!-- area-local:inicio campo=revisao --><preencher: 1 na criação; incrementar após mudança material confirmada><!-- area-local:fim campo=revisao --><!-- nucleo-fixo:inicio trecho=cabecalho-2 --> |
| Estado | <!-- nucleo-fixo:fim trecho=cabecalho-2 --><!-- area-local:inicio campo=estado -->INCOMPLETO<!-- area-local:fim campo=estado --><!-- nucleo-fixo:inicio trecho=cabecalho-3 --> |
| Última revisão semântica | <!-- nucleo-fixo:fim trecho=cabecalho-3 --><!-- area-local:inicio campo=ultima-revisao --><preencher: data da revisão semântica><!-- area-local:fim campo=ultima-revisao --><!-- nucleo-fixo:inicio trecho=cabecalho-4 --> |
| Revisado por | <!-- nucleo-fixo:fim trecho=cabecalho-4 --><!-- area-local:inicio campo=revisado-por --><preencher: papel responsável><!-- area-local:fim campo=revisado-por --><!-- nucleo-fixo:inicio trecho=cabecalho-5 --> |
| Escopo verificado | <!-- nucleo-fixo:fim trecho=cabecalho-5 --><!-- area-local:inicio campo=escopo-verificado --><preencher: raiz, subprojeto e limites da captura><!-- area-local:fim campo=escopo-verificado --><!-- nucleo-fixo:inicio trecho=cabecalho-6 --> |
| Data da verificação | <!-- nucleo-fixo:fim trecho=cabecalho-6 --><!-- area-local:inicio campo=data-verificacao --><preencher: data da verificação><!-- area-local:fim campo=data-verificacao --><!-- nucleo-fixo:inicio trecho=cabecalho-7 --> |

> **Finalidade e preenchimento:** este perfil imposto é a síntese específica do projeto: objetivo, escopo, fontes de verdade e estado atual. Preencha por captura com evidência e entrevista ao Operador, nunca por inferência nem presunção de fonte única de verdade. Pesquise as fontes e aplique os critérios mínimos abaixo; entreviste o Operador quando houver lacunas ou conflitos. O Método (`roots.metodo`) é a fonte das regras; este perfil registra o estado do projeto, não uma segunda fonte de regras.

Correções editoriais não incrementam a revisão. Timestamp de arquivo, commit ou branch não comprova atualidade.

<!-- nucleo-fixo:fim trecho=cabecalho-7 -->
<!-- nucleo-fixo:inicio trecho=trava -->## Trava do núcleo e bloqueios

O texto entre marcadores `nucleo-fixo` é o núcleo fixo deste perfil: não edite, remova nem enfraqueça trecho algum, e não escreva fora das áreas delimitadas por marcadores `area-local` — agente só escreve nas áreas locais. O gate compara o núcleo do arquivo preenchido contra o template original somente leitura e contra o hash registrado no lock, de forma fail-closed: perfil ausente, placeholder em campo obrigatório, seção ou campo fixo removido, marcador apagado e núcleo alterado reprovam com achado nomeando perfil e trecho. Mudança legítima do núcleo só por nova versão do pacote ou por decisão registrada do Operador do projeto, com o lock atualizado pelo mecanismo declarado na orientação aos agentes; edição silenciosa de agente nunca é mudança legítima. Estado `INCOMPLETO` reprova no gate e bloqueia trabalho dependente de fonte de verdade ainda não determinada, até a captura concluir ou a lacuna ser decidida pelo Operador e registrada neste perfil. O gate verifica presença, estrutura e preenchimento estrutural; não verifica veracidade semântica do conteúdo local.

<!-- nucleo-fixo:fim trecho=trava -->
<!-- nucleo-fixo:inicio trecho=objetivo -->## Objetivo, usuário e escopo

- **Nome do projeto:** <!-- nucleo-fixo:fim trecho=objetivo --><!-- area-local:inicio campo=nome-projeto --><preencher><!-- area-local:fim campo=nome-projeto --><!-- nucleo-fixo:inicio trecho=objetivo-2 -->
- **Problema e objetivo:** <!-- nucleo-fixo:fim trecho=objetivo-2 --><!-- area-local:inicio campo=problema-objetivo --><preencher: o que resolve e para quem><!-- area-local:fim campo=problema-objetivo --><!-- nucleo-fixo:inicio trecho=objetivo-3 -->
- **Resultado observável de sucesso:** <!-- nucleo-fixo:fim trecho=objetivo-3 --><!-- area-local:inicio campo=resultado-sucesso --><preencher><!-- area-local:fim campo=resultado-sucesso --><!-- nucleo-fixo:inicio trecho=objetivo-4 -->
- **Escopo atual:** <!-- nucleo-fixo:fim trecho=objetivo-4 --><!-- area-local:inicio campo=escopo-atual --><preencher: incluído><!-- area-local:fim campo=escopo-atual --><!-- nucleo-fixo:inicio trecho=objetivo-5 -->
- **Fora do escopo:** <!-- nucleo-fixo:fim trecho=objetivo-5 --><!-- area-local:inicio campo=fora-escopo --><preencher: excluído ou ainda não decidido><!-- area-local:fim campo=fora-escopo --><!-- nucleo-fixo:inicio trecho=objetivo-6 -->
- **Prioridade e próximo resultado esperado:** <!-- nucleo-fixo:fim trecho=objetivo-6 --><!-- area-local:inicio campo=prioridade --><preencher><!-- area-local:fim campo=prioridade --><!-- nucleo-fixo:inicio trecho=objetivo-7 -->
- **Estado das afirmações:** <!-- nucleo-fixo:fim trecho=objetivo-7 --><!-- area-local:inicio campo=estado-afirmacoes --><preencher: declarado, verificado no repositório, verificado no ambiente, aprovado mas não implementado, ou histórico/não verificado><!-- area-local:fim campo=estado-afirmacoes --><!-- nucleo-fixo:inicio trecho=objetivo-8 -->

<!-- nucleo-fixo:fim trecho=objetivo-8 -->
<!-- nucleo-fixo:inicio trecho=fontes -->## Autoridade e fontes de verdade

O Operador é a autoridade final sobre objetivo, escopo, exceções e determinação da fonte de verdade quando os critérios disponíveis não resolverem a questão. Nunca presuma uma fonte única de verdade.

| Assunto | Fonte e caminho | Versão/revisão e aprovação | Responsável | Data da fonte/verificação | Estado e conflitos |
|---|---|---|---|---|---|
| Requisitos | <!-- nucleo-fixo:fim trecho=fontes --><!-- area-local:inicio campo=fonte-requisitos --><fonte e caminho> | <versão/revisão e aprovação> | <responsável> | <data> | <estado e conflitos><!-- area-local:fim campo=fonte-requisitos --><!-- nucleo-fixo:inicio trecho=fontes-2 --> |
| Arquitetura | <!-- nucleo-fixo:fim trecho=fontes-2 --><!-- area-local:inicio campo=fonte-arquitetura --><fonte e caminho> | <versão/revisão e aprovação> | <responsável> | <data> | <estado e conflitos><!-- area-local:fim campo=fonte-arquitetura --><!-- nucleo-fixo:inicio trecho=fontes-3 --> |
| Código/configuração | <!-- nucleo-fixo:fim trecho=fontes-3 --><!-- area-local:inicio campo=fonte-codigo --><fonte e caminho> | <versão/revisão e aprovação> | <responsável> | <data> | <estado e conflitos><!-- area-local:fim campo=fonte-codigo --><!-- nucleo-fixo:inicio trecho=fontes-4 --> |
| Operação/ambientes | <!-- nucleo-fixo:fim trecho=fontes-4 --><!-- area-local:inicio campo=fonte-operacao --><fonte e caminho> | <versão/revisão e aprovação> | <responsável> | <data> | <estado e conflitos><!-- area-local:fim campo=fonte-operacao --><!-- nucleo-fixo:inicio trecho=fontes-5 --> |
| Dados e demais domínios | <!-- nucleo-fixo:fim trecho=fontes-5 --><!-- area-local:inicio campo=fonte-dados --><fonte e caminho> | <versão/revisão e aprovação> | <responsável> | <data> | <estado e conflitos><!-- area-local:fim campo=fonte-dados --><!-- nucleo-fixo:inicio trecho=fontes-6 --> |

Quando as fontes estiverem ausentes, desatualizadas, conflitantes ou não conclusivas, registre a lacuna e obtenha decisão do Operador. Não escolha fonte por recência, conveniência ou preferência. Assunto sem fonte aplicável é registrado como não aplicável com justificativa na própria linha, nunca deixado em placeholder.

<!-- nucleo-fixo:fim trecho=fontes-6 -->
<!-- nucleo-fixo:inicio trecho=evidencias -->## Evidências da captura

Antes de declarar o perfil suficiente para orientar trabalho, registre os itens aplicáveis marcando `x` na área local de cada item verificado. Se um item não se aplicar (por exemplo, projeto novo sem Git), marque `N/A` e justifique na própria área local; não o marque como verificado.

- [<!-- nucleo-fixo:fim trecho=evidencias --><!-- area-local:inicio campo=evidencia-raiz --><marcar x ou N/A justificado><!-- area-local:fim campo=evidencia-raiz --><!-- nucleo-fixo:inicio trecho=evidencias-2 -->] Raiz e escopo examinados, incluindo subprojeto de monorepo.
- [<!-- nucleo-fixo:fim trecho=evidencias-2 --><!-- area-local:inicio campo=evidencia-git --><marcar x ou N/A justificado><!-- area-local:fim campo=evidencia-git --><!-- nucleo-fixo:inicio trecho=evidencias-3 -->] Estado de Git observado: branch/worktree, alterações locais, arquivos não rastreados e conflitos. Nada preexistente foi descartado ou alterado.
- [<!-- nucleo-fixo:fim trecho=evidencias-3 --><!-- area-local:inicio campo=evidencia-instrucoes --><marcar x ou N/A justificado><!-- area-local:fim campo=evidencia-instrucoes --><!-- nucleo-fixo:inicio trecho=evidencias-4 -->] Instruções, Specs e decisões aprovadas localizadas; versão/revisão, aprovação, responsável e data registrados. Documento sem aprovação verificável não foi tratado como aprovado.
- [<!-- nucleo-fixo:fim trecho=evidencias-4 --><!-- area-local:inicio campo=evidencia-stack --><marcar x ou N/A justificado><!-- area-local:fim campo=evidencia-stack --><!-- nucleo-fixo:inicio trecho=evidencias-5 -->] Stack declarada comparada com manifestos, configurações e código; divergências registradas.
- [<!-- nucleo-fixo:fim trecho=evidencias-5 --><!-- area-local:inicio campo=evidencia-operacao --><marcar x ou N/A justificado><!-- area-local:fim campo=evidencia-operacao --><!-- nucleo-fixo:inicio trecho=evidencias-6 -->] Afirmações sobre implantação/operação sustentadas por evidência direta do ambiente ou declaração identificada do Operador.
- [<!-- nucleo-fixo:fim trecho=evidencias-6 --><!-- area-local:inicio campo=evidencia-historico --><marcar x ou N/A justificado><!-- area-local:fim campo=evidencia-historico --><!-- nucleo-fixo:inicio trecho=evidencias-7 -->] Histórico e registros de mudança usados para proveniência/evolução, não como prova isolada do estado atual ou da fonte de verdade.
- [<!-- nucleo-fixo:fim trecho=evidencias-7 --><!-- area-local:inicio campo=evidencia-fontes --><marcar x ou N/A justificado><!-- area-local:fim campo=evidencia-fontes --><!-- nucleo-fixo:inicio trecho=evidencias-8 -->] Fontes examinadas, data, escopo não examinado e lacunas registrados.

Se um item aplicável não puder ser concluído, mantenha o estado `INCOMPLETO`, apresente a lacuna ao Operador e não inicie trabalho dependente de uma fonte de verdade ainda não determinada. Em projeto novo sem repositório, registre essa condição e marque as respostas da entrevista como declaradas até verificação.

Nunca inclua valores de segredos, tokens ou credenciais em texto plano. Dados pessoais ou sensíveis só entram quando necessários e autorizados; minimize e proteja esses dados.

<!-- nucleo-fixo:fim trecho=evidencias-8 -->
<!-- nucleo-fixo:inicio trecho=hierarquia -->## Hierarquia, IDs e registros — núcleo fixo

A hierarquia obrigatória é **Épico > Spec > Feature > Tarefa**. Nenhum nível ou vínculo pode ser omitido.

- Épico: `EPC-NNN`, sequência global, sem sufixo.
- ADR: `ADR-NNN`, sequência global, sem sufixo.
- Spec: `EPC-NNN-SPEC-NNN` — o Épico primeiro, número sequencial dentro dele; um Épico tem exatamente uma Spec vigente por vez.
- Feature: `FTR-NNN-EPCNNN`, sequência recomeçada em cada Épico; referencia a Spec do Épico e contém tarefas.
- Decisão: `DEC-NNN-EPCNNN`, sequência recomeçada em cada Épico.
- Tarefa: passo de trabalho dentro de uma Feature, sem ID global; identificada localmente (T1, T2, …) no Handoff ou no Walkthrough da Feature.
- Handoff: `Handoff-NNN-FTR-NNN-EPCNNN`, contador por Feature.
- Walkthrough: `Walkthrough-NNN-FTR-NNN-EPCNNN`, contador por Feature.

Três dígitos com zero à esquerda, sequencial por tipo, sem reutilização. IDs de Épico, Spec, Feature, ADR e decisão são alocados só pela ferramenta de alocação de IDs, nunca criados à mão, e constam no registro único de IDs (`registros.ids`), que a ferramenta mantém. O contador de Handoff e Walkthrough não é alocado pela ferramenta nem registrado em `registros.ids`: é convenção de nome de arquivo, validada pelo gate.

Um arquivo por registro: decisões em `registros.decisoes`, ADRs em `registros.adrs`, Specs em `registros.specs`, Features na pasta do Épico (`registros.features_por_epico`), Handoffs e Walkthroughs nas pastas por Épico (`registros.handoffs_por_epico`, `registros.walkthroughs_por_epico`). Documentos citam o nome lógico do layout, nunca o caminho escrito à mão. Registro aceito é imutável: correção posterior é um novo registro, que referencia o anterior. A evidência de uma entrega vive no Walkthrough da Feature; não há tipo de registro separado para evidência.

Status de registro de decisão, ADR, Spec e Feature: `Proposed`, `Accepted` ou `Rejected`. Sem decisor identificado e evidência registrada, o status não sai de `Proposed`. Não use vocabulário de estados de outro esquema neste perfil nem nos registros.

Validadores comprovam apenas estrutura, formato e relações implementadas. Não comprovam veracidade narrativa, qualidade semântica ou satisfação dos critérios reais.

<!-- nucleo-fixo:fim trecho=hierarquia -->
<!-- nucleo-fixo:inicio trecho=panorama -->## Panorama técnico e operacional

- **Arquitetura e componentes:** <!-- nucleo-fixo:fim trecho=panorama --><!-- area-local:inicio campo=panorama-arquitetura --><preencher: componentes, fluxos de dados e integrações relevantes, com fontes><!-- area-local:fim campo=panorama-arquitetura --><!-- nucleo-fixo:inicio trecho=panorama-2 -->
- **Linguagens, frameworks, runtimes e versões:** <!-- nucleo-fixo:fim trecho=panorama-2 --><!-- area-local:inicio campo=panorama-stack --><preencher: separar verificado, declarado e planejado><!-- area-local:fim campo=panorama-stack --><!-- nucleo-fixo:inicio trecho=panorama-3 -->
- **Dependências relevantes:** <!-- nucleo-fixo:fim trecho=panorama-3 --><!-- area-local:inicio campo=panorama-dependencias --><preencher: nome, versão, origem e estado de suporte, quando verificados><!-- area-local:fim campo=panorama-dependencias --><!-- nucleo-fixo:inicio trecho=panorama-4 -->
- **Ambientes:** <!-- nucleo-fixo:fim trecho=panorama-4 --><!-- area-local:inicio campo=panorama-ambientes --><preencher: identificar e distinguir configuração de operação verificada><!-- area-local:fim campo=panorama-ambientes --><!-- nucleo-fixo:inicio trecho=panorama-5 -->
- **Implantação/operação atual:** <!-- nucleo-fixo:fim trecho=panorama-5 --><!-- area-local:inicio campo=panorama-operacao --><preencher: estado, evidência e data, ou não verificado><!-- area-local:fim campo=panorama-operacao --><!-- nucleo-fixo:inicio trecho=panorama-6 -->
- **Qualidade e segurança:** <!-- nucleo-fixo:fim trecho=panorama-6 --><!-- area-local:inicio campo=panorama-qualidade --><preencher: ferramentas oficiais, comandos, políticas e restrições aplicáveis; ver o perfil de segurança e conformidade do projeto><!-- area-local:fim campo=panorama-qualidade --><!-- nucleo-fixo:inicio trecho=panorama-7 -->
- **Restrições e limites de mudança:** <!-- nucleo-fixo:fim trecho=panorama-7 --><!-- area-local:inicio campo=panorama-restricoes --><preencher><!-- area-local:fim campo=panorama-restricoes --><!-- nucleo-fixo:inicio trecho=panorama-8 -->
- **Riscos e pendências:** <!-- nucleo-fixo:fim trecho=panorama-8 --><!-- area-local:inicio campo=panorama-riscos --><preencher: indicar bloqueios e decisão necessária><!-- area-local:fim campo=panorama-riscos --><!-- nucleo-fixo:inicio trecho=panorama-9 -->
- **Caminhos de arquivos relevantes:** <!-- nucleo-fixo:fim trecho=panorama-9 --><!-- area-local:inicio campo=panorama-caminhos --><preencher: nome lógico ou caminho do projeto e propósito><!-- area-local:fim campo=panorama-caminhos --><!-- nucleo-fixo:inicio trecho=panorama-10 -->

<!-- nucleo-fixo:fim trecho=panorama-10 -->
<!-- nucleo-fixo:inicio trecho=trabalho -->## Estado do trabalho e continuidade

- **Épico ativo:** <!-- nucleo-fixo:fim trecho=trabalho --><!-- area-local:inicio campo=trabalho-epico --><preencher: ID e status, ou nenhum><!-- area-local:fim campo=trabalho-epico --><!-- nucleo-fixo:inicio trecho=trabalho-2 -->
- **Spec ativa aprovada:** <!-- nucleo-fixo:fim trecho=trabalho-2 --><!-- area-local:inicio campo=trabalho-spec --><preencher: ID, revisão exata e status, ou nenhuma><!-- area-local:fim campo=trabalho-spec --><!-- nucleo-fixo:inicio trecho=trabalho-3 -->
- **Feature ativa:** <!-- nucleo-fixo:fim trecho=trabalho-3 --><!-- area-local:inicio campo=trabalho-feature --><preencher: ID e status, ou nenhuma><!-- area-local:fim campo=trabalho-feature --><!-- nucleo-fixo:inicio trecho=trabalho-4 -->
- **Tarefa/ação atual:** <!-- nucleo-fixo:fim trecho=trabalho-4 --><!-- area-local:inicio campo=trabalho-tarefa --><preencher: identificação local e objetivo, ou nenhuma><!-- area-local:fim campo=trabalho-tarefa --><!-- nucleo-fixo:inicio trecho=trabalho-5 -->
- **Concluído:** <!-- nucleo-fixo:fim trecho=trabalho-5 --><!-- area-local:inicio campo=trabalho-concluido --><preencher: fatos confirmados><!-- area-local:fim campo=trabalho-concluido --><!-- nucleo-fixo:inicio trecho=trabalho-6 -->
- **Falta fazer:** <!-- nucleo-fixo:fim trecho=trabalho-6 --><!-- area-local:inicio campo=trabalho-falta --><preencher: itens><!-- area-local:fim campo=trabalho-falta --><!-- nucleo-fixo:inicio trecho=trabalho-7 -->
- **Bloqueios/decisões pendentes:** <!-- nucleo-fixo:fim trecho=trabalho-7 --><!-- area-local:inicio campo=trabalho-bloqueios --><preencher: responsável e próximo passo><!-- area-local:fim campo=trabalho-bloqueios --><!-- nucleo-fixo:inicio trecho=trabalho-8 -->
- **Handoff vigente:** <!-- nucleo-fixo:fim trecho=trabalho-8 --><!-- area-local:inicio campo=trabalho-handoff --><preencher: nome lógico e arquivo, ou nenhum><!-- area-local:fim campo=trabalho-handoff --><!-- nucleo-fixo:inicio trecho=trabalho-9 -->

<!-- nucleo-fixo:fim trecho=trabalho-9 -->
<!-- nucleo-fixo:inicio trecho=entrevistas -->## Entrevistas e declarações

Registre somente respostas necessárias para resolver lacunas ou conflitos. A entrevista complementa a busca, não a substitui. Sem lacuna a registrar, preencha a linha declarando nenhuma entrevista necessária, com respondente, data e classificação.

| Pergunta/lacuna | Resposta | Respondente e papel | Data | Classificação | Evidência/decisão pendente |
|---|---|---|---|---|---|
| <!-- nucleo-fixo:fim trecho=entrevistas --><!-- area-local:inicio campo=entrevista-1 --><pergunta/lacuna> | <resposta> | <respondente e papel> | <data> | <declarada/verificada/aprovada não implementada> | <evidência/decisão pendente><!-- area-local:fim campo=entrevista-1 --><!-- nucleo-fixo:inicio trecho=entrevistas-2 --> |

Ao encerrar a captura, apresente ao Operador uma síntese curta de fatos confirmados, declarações, divergências, lacunas bloqueantes e decisões atribuídas a ele. Mantenha as questões não resolvidas explicitamente pendentes.

<!-- nucleo-fixo:fim trecho=entrevistas-2 -->
<!-- nucleo-fixo:inicio trecho=historico -->## Histórico semântico do perfil

Registre mudanças materiais confirmadas e seus porquês em histórico Git e/ou Walkthroughs, sem transformar esta síntese em log extenso. Preserve fonte e data que sustentem o estado atual.

| Revisão | Data | Mudança material | Motivo/fonte | Responsável |
|---|---|---|---|---|
| 1 | <!-- nucleo-fixo:fim trecho=historico --><!-- area-local:inicio campo=historico-1 --><data> | <linha de base inicial> | <fontes/entrevista> | <responsável><!-- area-local:fim campo=historico-1 --><!-- nucleo-fixo:inicio trecho=historico-2 --> |

<!-- nucleo-fixo:fim trecho=historico-2 -->
<!-- nucleo-fixo:inicio trecho=complementos -->## Complementos locais do projeto

Acrescente seções específicas na área local abaixo quando houver informação relevante não coberta pelo esqueleto. Dê a cada seção propósito claro e mantenha fonte, estado, responsável e datas. Não duplique dados sem apontar a fonte canônica. Sem complemento necessário, escreva nenhum.

<!-- nucleo-fixo:fim trecho=complementos --><!-- area-local:inicio campo=complementos --><preencher com complementos locais do projeto ou escrever: nenhum><!-- area-local:fim campo=complementos --><!-- nucleo-fixo:inicio trecho=complementos-2 -->
<!-- nucleo-fixo:fim trecho=complementos-2 -->
