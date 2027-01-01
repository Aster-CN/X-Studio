"""Reproducible gate for the experimental native self-hosting environment patch."""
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

    def test_gate_expectations_met_and_verdict_is_environment_patch_not_self_hosted(self) -> None:
        self.assertTrue(self.report["all_expectations_met"])
        self.assertFalse(self.report["verdict"]["can_current_x_fully_self_host"])
        self.assertEqual(len(self.report["probes"]), 5)
        self.assertEqual(self.report["rejected_ids"], [])
        self.assertEqual(self.report["schema"], "x-selfhost-environment-probe/0.2")
        self.assertEqual(self.report["historical_pre_patch_schema"], "x-selfhost-feasibility-probe/0.1")

    def test_control_recursion_runs_as_native_pe(self) -> None:
        control = self.by_id["recursive_algorithm_computes"]
        self.assertEqual(control["observed"], "accepted")
        self.assertEqual(control["backend"], "native-x64")
        self.assertEqual(control["returncode"], 0)
        self.assertEqual(control["stdout_utf8"], "720\n")
        self.assertGreater(control["exe_bytes"], 0)

    def test_string_byte_index_and_dynamic_list_int_arithmetic_now_run(self) -> None:
        text = self.by_id["string_character_indexing"]
        self.assertEqual((text["observed"], text["returncode"], text["stdout_utf8"]),
                         ("accepted", 0, "97\n"))
        values = self.by_id["integer_list_element_arithmetic"]
        self.assertEqual((values["observed"], values["returncode"], values["stdout_utf8"]),
                         ("accepted", 0, "2\n"))

    def test_raw_file_read_write_roundtrip_and_overwrite_now_run(self) -> None:
        source = self.by_id["source_file_and_binary_output"]
        self.assertEqual(source["observed"], "accepted")
        self.assertEqual(source["backend"], "native-x64")
        self.assertEqual(source["returncode"], 0)
        self.assertEqual(source["stderr_hex"], "")
        self.assertEqual(source["stdout_utf8"], "5\n77\n255\nXY")
        self.assertEqual(source["produced_file_hex"], "58 59")
        self.assertTrue(source["expectation_met"])

    def test_printif_list_is_text_not_raw_byte_serialization(self) -> None:
        raw = self.by_id["raw_byte_list_output"]
        self.assertEqual(raw["observed"], "accepted")
        self.assertEqual(raw["stdout_hex"], "5b 30 2c 20 32 35 35 2c 20 37 37 2c 20 39 30 5d 0a")
        self.assertNotIn("00 ff 4d 5a", raw["stdout_hex"])


if __name__ == "__main__":
    unittest.main()
