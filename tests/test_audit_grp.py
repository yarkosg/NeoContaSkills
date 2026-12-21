#!/usr/bin/env python3
"""Pruebas unitarias para los 12 controles deterministas de audit_grp.py."""

from __future__ import annotations

import csv
import json
import os
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from unittest import mock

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

    def test_ctrl09_requires_bitacora_on_closed_period_adjustment(self) -> None:
        case = json.loads(json.dumps(self.valid_data))
        case["polizas"] = [
            {
                "id": "POL-CERRADO-SIN-BITACORA",
                "fecha": "2026-01-15",
                "periodo": "2026-01",
                "clave_contable": "5.1.1.1",
                "estado": "ACTIVA",
                "en_bitacora": False,
                "es_ajuste_autorizado": True,
                "monto": "5000.00",
            }
        ]
        report = audit_grp.run_audit(case, params=self.params)
        ctrl09 = [f for f in report["findings"] if f["control"] == "CTRL-09"]
        self.assertEqual(len(ctrl09), 1)

        case["polizas"][0]["en_bitacora"] = True
        report_ok = audit_grp.run_audit(case, params=self.params)
        ctrl09_ok = [f for f in report_ok["findings"] if f["control"] == "CTRL-09"]
        self.assertEqual(ctrl09_ok, [])

    def test_missing_params_abstain_without_invented_defaults(self) -> None:
        """Sin parametro oficial anual, el motor se abstiene y no usa valores por defecto."""
        params = dict(self.params)
        for key in (
            "cheque_caducidad_dias",
            "deposito_sin_identificar_max_dias",
            "fais_tope_indirectos_pct",
            "fais_tope_desarrollo_institucional_pct",
            "retencion_archivo_min_anios",
            "viaticos_plazo_max_dias",
        ):
            params[key] = None
        report = audit_grp.run_audit(self.bad_data, params=params)
        info = [f for f in report["findings"] if f["severity"] == "INFORMATIVA"]
        self.assertEqual(len(info), 6)
        for f in info:
            self.assertIn("[NO VERIFICADO EN FUENTE OFICIAL]", f["evidence"])
        omitted = {"cheques en transito con", "depositos sin identificar con", "exceden tope", "excede tope", "plazo de retencion", "gasto por comprobar con"}
        for f in report["findings"]:
            if f["severity"] != "INFORMATIVA":
                self.assertFalse(any(o in f["evidence"].lower() for o in omitted), f["evidence"])

    def test_manifest_resolution_via_neoconta_root_env(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "neoconta"
            kdir = root / "knowledge"
            kdir.mkdir(parents=True)
            (kdir / "manifest.json").write_text(
                json.dumps({"sources": {"demo-src": {"title": "Fuente Demo", "url": "https://example.gob.mx"}}}),
                encoding="utf-8",
            )
            isolated_script = Path(tmp) / "external" / "skills" / "demo" / "scripts" / "audit_grp.py"
            with (
                mock.patch.dict(os.environ, {"NEOCONTA_ROOT": str(root)}),
                mock.patch.object(audit_grp, "__file__", str(isolated_script)),
            ):
                sources = audit_grp._load_knowledge_manifest()
                self.assertIn("demo-src", sources)


if __name__ == "__main__":
    unittest.main()
