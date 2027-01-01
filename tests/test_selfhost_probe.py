"""Reproducible current-surface gate for the self-hosting feasibility experiment."""
from __future__ import annotations

from pathlib import Path
import shutil
import unittest
import uuid

from bootstrap.probe_selfhost import run_probes


ROOT = Path(__file__).resolve().parents[1]


class SelfHostProbeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = ROOT / ".testtmp" / ("selfhost-probe-" + uuid.uuid4().hex[:8])
        cls.tmp.mkdir(parents=True, exist_ok=False)
        cls.report = run_probes(cls.tmp)
        cls.by_id = {item["id"]: item for item in cls.report["probes"]}

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_gate_expectations_met_and_verdict_is_experimental_no_go(self) -> None:
        self.assertTrue(self.report["all_expectations_met"])
        self.assertFalse(self.report["verdict"]["can_current_x_fully_self_host"])
        self.assertEqual(len(self.report["probes"]), 5)
        self.assertEqual(
            self.report["rejected_ids"],
            [
                "string_character_indexing",
                "integer_list_element_arithmetic",
                "source_file_and_binary_output",
            ],
        )

    def test_control_recursion_runs_as_native_pe(self) -> None:
        control = self.by_id["recursive_algorithm_computes"]
        self.assertEqual(control["observed"], "accepted")
        self.assertEqual(control["backend"], "native-x64")
        self.assertEqual(control["returncode"], 0)
        self.assertEqual(control["stdout_utf8"], "720\n")
        self.assertGreater(control["exe_bytes"], 0)

    def test_string_index_and_list_arithmetic_gaps_have_structured_diagnostics(self) -> None:
        text = self.by_id["string_character_indexing"]
        self.assertEqual((text["observed"], text["diagnostic"]), ("rejected", "XV3219"))
        self.assertEqual(text["message"], "索引目标必须是 list")
        values = self.by_id["integer_list_element_arithmetic"]
        self.assertEqual((values["observed"], values["diagnostic"]), ("rejected", "XV3211"))
        self.assertIn("只接受数值参数", values["message"])

    def test_file_grammar_gap_is_rejected_before_codegen(self) -> None:
        source = self.by_id["source_file_and_binary_output"]
        self.assertEqual((source["observed"], source["diagnostic"]), ("rejected", "XV2001"))
        self.assertIn("尚不支持", source["message"])
        self.assertNotIn("exe_sha256", source)

    def test_printif_list_is_text_not_raw_byte_serialization(self) -> None:
        raw = self.by_id["raw_byte_list_output"]
        self.assertEqual(raw["observed"], "accepted")
        self.assertEqual(raw["stdout_hex"], "5b 30 2c 20 32 35 35 2c 20 37 37 2c 20 39 30 5d 0a")
        self.assertNotIn("00 ff 4d 5a", raw["stdout_hex"])


if __name__ == "__main__":
    unittest.main()
