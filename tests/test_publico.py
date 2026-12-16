"""Suíte pública enxuta do CADENCE.

Testa apenas o que este repositório distribui: o pacote (ferramenta,
método e templates) instalado em diretório temporário limpo. Não depende
de registros, instância ou hooks de nenhum repositório de origem.
"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CADENCE = ROOT / "pacote" / "cadence" / "cadence.py"
GATE = ROOT / "pacote" / "cadence" / "gate.py"


def run(*args):
    return subprocess.run(
        [sys.executable, *map(str, args)],
        capture_output=True, text=True, timeout=120,
    )


class PacoteTest(unittest.TestCase):
    def test_ferramenta_responde_help(self):
        r = run(CADENCE, "--help")
        self.assertEqual(r.returncode, 0, r.stderr)
        for comando in ("init", "migrate", "sondar-legado", "hook"):
            self.assertIn(comando, r.stdout)

    def test_templates_e_metodo_presentes(self):
        templates = sorted((ROOT / "pacote" / "templates").glob("*.md"))
        self.assertEqual(len(templates), 15)
        nomes = {p.name for p in templates}
        for esperado in ("handoff.md", "walkthrough.md", "spec.md",
                         "triade-tyche.md", "project-context.md",
                         "code-signature.md", "security-compliance.md"):
            self.assertIn(esperado, nomes)

    def test_layout_json_valido(self):
        layout = json.loads(
            (ROOT / "pacote" / "metodo" / "layout.json").read_text("utf-8"))
        self.assertIsInstance(layout, dict)
        self.assertTrue(layout)


class InstalacaoTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.alvo = Path(self.tmp.name) / "projeto"
        r = run(CADENCE, "init", "--target", self.alvo)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.saida_init = r.stdout

    def tearDown(self):
        self.tmp.cleanup()

    def test_init_gera_estrutura_e_lock_140(self):
        self.assertIn("pacote 1.4.0", self.saida_init)
        lock = json.loads((self.alvo / "cadence.lock").read_text("utf-8"))
        self.assertEqual(lock.get("pacote_version"), "1.4.0")
        for perfil in ("project-context.md", "code-signature.md",
                       "security-compliance.md"):
            self.assertTrue((self.alvo / "registros" / perfil).is_file(), perfil)
        self.assertTrue(
            (self.alvo / "instancia" / "ferramenta" / "cadence.py").is_file())
        self.assertTrue((self.alvo / "registros" / "ids.json").is_file())

    def test_init_idempotente(self):
        r = run(CADENCE, "init", "--target", self.alvo)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_gate_reprova_perfis_nao_preenchidos(self):
        r = run(GATE, "--target", self.alvo)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("perfis", r.stdout + r.stderr)

    def test_sondar_legado_json_somente_leitura(self):
        antes = sorted(str(p) for p in self.alvo.rglob("*"))
        r = run(CADENCE, "sondar-legado", "--json", "--target", self.alvo)
        self.assertIn(r.returncode, (0, 1), r.stdout + r.stderr)
        json.loads(r.stdout[r.stdout.index("{"):])
        depois = sorted(str(p) for p in self.alvo.rglob("*"))
        self.assertEqual(antes, depois)


if __name__ == "__main__":
    unittest.main()
