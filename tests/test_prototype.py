import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from pydantic import ValidationError

from src.api.app import Req, do_recommend
from src.kb.kb import SemanticKB

ROOT = Path(__file__).resolve().parents[1]


class PrototypeTests(unittest.TestCase):
    def run_python(self, *args, cwd=ROOT):
        return subprocess.run(
            [sys.executable, *args], cwd=cwd, capture_output=True, text=True
        )

    def test_zero_trials_rejected(self):
        result = self.run_python("main.py", "--trials", "0")
        self.assertEqual(result.returncode, 2)
        self.assertIn("at least 1", result.stderr)

    def test_simulation_from_other_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = self.run_python(str(ROOT / "main.py"), "--trials", "1", cwd=tmp)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("guardrails", json.loads(result.stdout))

    def test_module_cli(self):
        result = self.run_python("-m", "src.cli.kgpt_cli", "recommend", "--workload", "web")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("recommendations", json.loads(result.stdout)["advice"])

    def test_invalid_api_inputs(self):
        for kwargs in (
            {"workload": "other"},
            {"workload": "web", "latency_ms": None},
            {"workload": "web", "io_wait_ms": -1},
            {"workload": "web", "numa_imbalance": 1.1},
        ):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValidationError):
                Req(**kwargs)

    def test_integer_telemetry_rejects_coercion(self):
        for field in ("runqueue_depth", "ctx_switches", "latency_ms", "io_wait_ms"):
            self.assertEqual(getattr(Req(workload="web", **{field: 0}), field), 0)
            for value in (True, "4", 2.4, -0.2):
                with self.subTest(field=field, value=value), self.assertRaises(ValidationError):
                    Req(workload="web", **{field: value})

    def test_default_api_inputs(self):
        self.assertIn("advice", do_recommend(Req(workload="web")))
        self.assertTrue(SemanticKB().tunables)


if __name__ == "__main__":
    unittest.main()
