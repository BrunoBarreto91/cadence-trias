"""CADENCE — grupo ``sync`` do gate (AUD-04, Frente 2b).

Verificador dos princípios 1, 2 e 9 (FTR-007-EPC002): cópia
gerada divergente da fonte (princípio 1), hash divergente
(princípio 2) e instância divergente do lock (princípio 9).
Verificação de sync --check (hashes e lock), delegada à
ferramenta: o espelho instância × pacote é invariante do
instalador e é verificado pelo ``sync --check``, que conhece o
``--target`` — o gate só traduz a divergência em achado.

Segurança (auditoria da EPC-001): delegação via subprocess com
lista de argumentos fixa e sem shell: não há injeção.

Stdlib apenas (subprocess, sys, pathlib).
"""

import subprocess
import sys
from pathlib import Path


def check_sync(root: Path, target: Path | None = None) -> list[str]:
    """Roda a verificação de sync --check; divergência vira achado.

    Sem ``target``, audita a própria raiz (repo do método). Com
    ``target`` (consumidor externo, QA-06a), a ferramenta continua
    sendo a da fonte (``root``) e o ``sync --check --target``
    confere a instância e o lock do consumidor contra o pacote da
    fonte — é a mesma delegação, com o alvo explícito.
    """
    # Na fonte a ferramenta é pacote/cadence; no cliente ela vive
    # instalada na instância (EPC-007) e é ela que confere o lock.
    tool = root / "pacote" / "cadence" / "cadence.py"
    if not tool.is_file():
        tool = root / "instancia" / "ferramenta" / "cadence.py"
    argv = [sys.executable, str(tool), "sync", "--check"]
    if target is not None:
        argv += ["--target", str(target)]
    result = subprocess.run(
        argv,
        capture_output=True,
        text=True,
        cwd=str(root),
    )
    if result.returncode == 0:
        return []
    findings = []
    output = (result.stdout + result.stderr).strip()
    if output:
        for line in output.splitlines():
            line = line.strip()
            prefix = "cadence: erro: sync --check (princípios 1, 2 e 9): "
            if line.startswith(prefix):
                line = line[len(prefix):]
            elif line.startswith("cadence: erro: "):
                line = line[len("cadence: erro: "):]
            findings.append(f"sync: {line}")
    else:
        findings.append(
            f"sync: sync --check falhou (exit {result.returncode}) sem saída"
        )
    return findings
