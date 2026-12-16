# Handoff — FTR-NNN-EPCNNN

| Campo | Valor |
|---|---|
| ID da Feature | FTR-NNN-EPCNNN |
| Épico | EPC-NNN — <título do Épico> |
| Spec | EPC-NNN-SPEC-NNN |
| Autor | Coordenador |
| Data | AAAA-MM-DD |
| Destinatário | Executor |
| Papel atribuído | <papel que o destinatário assume pela duração da tarefa; papel é contrato escrito versionado no projeto, não agente de plataforma> |
| Contrato do papel | <Método, orientação aos agentes, fronteira de executor e template do papel, na instância instalada> |
| Modo de execução | <delegação a subagentes, quando o harness permite | acumulação sequencial pela mesma IA, um papel por vez, com registros separados por papel> |
| Revisor designado | Revisor — <agente distinto do Executor> |
| Local | `registros.handoffs_por_epico` — pasta do Épico; com o sufixo da Feature; contador por Feature (Handoff-001-FTR-NNN, Handoff-002-FTR-NNN, Handoff-001-FTR-NNN seguinte); não é alocado pela ferramenta |

## 1. Contexto

<de onde vem o trabalho, o que já existe e o que já foi decidido; referências a registros por ID>

## 2. Escopo

**Dentro do escopo:**

- <item>

**Fora do escopo:**

- <item — o que o Executor não deve tocar nem criar>

## 3. Entregáveis

<lista exata de arquivos ou artefatos a produzir, com os caminhos lógicos>

1. <entregável>
2. <entregável>

Não crie arquivos fora desta lista.

## 4. Critérios de aceite

- [ ] <critério, com verificação determinística quando houver>
- [ ] <critério, com verificação determinística quando houver>

## 5. Restrições

- <restrição — por exemplo: não fazer push, não criar branch, não tocar em diretórios de outra Feature>
- <restrição>

## 6. Decisões de arquitetura aplicáveis

<as decisões da Spec que o Executor deve seguir exatamente, com referência à seção da Spec>

## 7. Ordem de trabalho

1. Comece pela entrada única em `registros.orientacao`, leia a Spec e os registros de base citados no contexto e assuma o papel atribuído acima pela duração da tarefa.
2. Execute os entregáveis do § 3, na ordem listada.
3. Rode as verificações dos critérios de aceite e registre comandos e saídas.
4. Escreva o Walkthrough da entrega.
5. Devolva o resultado ao Coordenador, devolvendo o papel assumido — não entregue direto ao Revisor nem ao Operador. Revisão distinta é obrigatória nos dois modos de execução; sem revisor distinto disponível, o aceite para e aguarda o Operador.

Se este Handoff estiver incompleto ou contraditório, devolva-o ao Coordenador em vez de improvisar.
