#!/usr/bin/env python3
"""Pruebas unitarias para los 12 controles deterministas de audit_grp.py."""

from __future__ import annotations

import csv
import json
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "skills" / "contabilidad-gubernamental-jalisco" / "scripts"))

import audit_grp  # noqa: E402


class TestAuditGrp(unittest.TestCase):
    def setUp(self) -> None:
        self.valid_data = json.loads((REPO_ROOT / "tests" / "fixtures" / "grp_valid.json").read_text(encoding="utf-8"))
        self.bad_data = json.loads((REPO_ROOT / "tests" / "fixtures" / "grp_with_findings.json").read_text(encoding="utf-8"))
        self.params = json.loads((REPO_ROOT / "tests" / "fixtures" / "params_test_2026.json").read_text(encoding="utf-8"))

    def test_valid_grp_has_zero_findings(self) -> None:
        report = audit_grp.run_audit(self.valid_data, params=self.params)
        self.assertEqual(report["total_findings"], 0, f"Hallazgos inesperados: {report['findings']}")

    def test_findings_fixture_triggers_all_12_controls(self) -> None:
        report = audit_grp.run_audit(self.bad_data, params=self.params)
        detected_controls = {f["control"] for f in report["findings"]}
        expected = {f"CTRL-{i:02d}" for i in range(1, 13)}
        self.assertEqual(detected_controls, expected, f"Controles faltantes: {expected - detected_controls}")

    def test_csv_69b_detection_and_decimal_precision(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            csv_path = Path(tmp) / "sat_69b.csv"
            with csv_path.open("w", encoding="utf-8", newline="") as fh:
                writer = csv.writer(fh)
                writer.writerow(["RFC", "ESTATUS"])
                writer.writerow(["PROV800101AAA", "DEFINITIVO"])

            report = audit_grp.run_audit(self.valid_data, params=self.params, sat_69b_path=csv_path)
            self.assertTrue(any(f["control"] == "CTRL-12" and "PROV800101AAA" in f["target"] for f in report["findings"]))

        # Verifica precision exacta Decimal en diferencias de centavos (0.01)
        penny_case = json.loads(json.dumps(self.valid_data))
        penny_case["estados_financieros"]["activo"] = "500000.01"
        report_penny = audit_grp.run_audit(penny_case, params=self.params)
        ctrl05 = [f for f in report_penny["findings"] if f["control"] == "CTRL-05"]
        self.assertEqual(len(ctrl05), 1)
        self.assertEqual(Decimal(ctrl05[0]["amount"]), Decimal("0.01"))

    def test_findings_include_verified_official_sources(self) -> None:
        report = audit_grp.run_audit(self.bad_data, params=self.params)
        self.assertTrue(report["findings"])
        self.assertTrue(report["verified_sources"])
        for finding in report["findings"]:
            sources = finding.get("official_sources", [])
            self.assertTrue(sources, f"Faltan official_sources en {finding['control']}")
            verified = [s for s in sources if s.get("verified_local")]
            self.assertTrue(verified, f"Sin fuente local verificada para {finding['control']}")
            self.assertTrue(str(verified[0].get("url", "")).startswith("http"))
            self.assertTrue(str(verified[0].get("sha256", "")))

        md = audit_grp.render_markdown(report)
        self.assertIn("Fuentes Oficiales Verificadas del Dictamen", md)
        self.assertIn("https://", md)


if __name__ == "__main__":
    unittest.main()
