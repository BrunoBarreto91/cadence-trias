# Política de segurança

## Como reportar uma vulnerabilidade

**Não abra issue pública para vulnerabilidade.** Reporte de forma privada
para:

> Use o recurso **Private vulnerability reporting** deste repositório no
> GitHub (aba Security → Report a vulnerability). Não há e-mail público de
> segurança.

Inclua, se possível:

- descrição do problema e do impacto;
- versão do pacote afetada (a registrada no `cadence.lock` da instalação);
- passos mínimos de reprodução, sem dados pessoais ou de terceiros;
- qualquer mitigação conhecida.

## O que esperar

- Confirmação de recebimento e triagem do reporte.
- Correção desenvolvida e validada antes de qualquer divulgação pública.
- Crédito ao reportante nas notas da release, se desejado.

## Escopo

Esta política cobre a ferramenta, o instalador, o gate determinístico e os
templates distribuídos neste repositório. Automação de execução de agentes
é adaptador opcional fora do núcleo e não faz parte do escopo suportado.
