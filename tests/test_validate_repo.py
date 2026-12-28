#!/usr/bin/env python3
"""Pruebas unitarias para tests/validate_repo.py y scripts/new_item.py."""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "tests"))
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import new_item  # noqa: E402
import validate_repo  # noqa: E402


def _seed_base(root: Path, include_agents_md: bool = True) -> None:
    rels = ["CLAUDE.md", "GEMINI.md", ".agents/skills.json", ".agents/plugins.json"]
    rels += ["knowledge/sources.json", "knowledge/municipios-jalisco.json"]
    if include_agents_md:
        rels.append("AGENTS.md")
    for rel in rels:
        dst = root / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(REPO_ROOT / rel, dst)
    (root / "knowledge" / "cobertura-municipal.json").write_text('{"municipios": {}}\n', encoding="utf-8")
    (root / "knowledge" / "manifest.json").write_text(
        '{"schema_version": "1.0.0", "updated_at": null, "sources": {}}\n', encoding="utf-8"
    )


class TestValidateRepoAndScaffolding(unittest.TestCase):
    def test_real_repo_passes_validation(self) -> None:
        errors = validate_repo.validate_repo(REPO_ROOT)
        self.assertEqual(errors, [], f"Errores inesperados: {errors}")

    def test_norma_municipal_fuera_de_la_carpeta_de_su_municipio_se_rechaza(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _seed_base(root)
            path = root / "knowledge" / "sources.json"
            cfg = json.loads(path.read_text(encoding="utf-8"))
            base = {"title": "x", "scope": "jalisco", "authority": "x", "url": "https://x", "enabled": True, "pillars": ["pilar-02"]}
            cfg["sources"] = [
                {**base, "id": "mun-bolanos-ingresos-2026", "fetch_mode": "pdf", "category": "municipio-bolanos"},
                {**base, "id": "mun-tonala-catastro-2026", "fetch_mode": "periodico", "category": "municipio-tonala"},
                {**base, "id": "mun-zapopan-ingresos-2026", "fetch_mode": "pdf", "category": "municipio-tonala"},
            ]
            path.write_text(json.dumps(cfg), encoding="utf-8")
            errores = [e for e in validate_repo.validate_repo(root) if "mun-" in e]
            self.assertEqual(len(errores), 1)
            self.assertIn("mun-zapopan-ingresos-2026", errores[0])

    def test_norma_tomada_de_un_portal_municipal_declara_de_donde_salio(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _seed_base(root)
            path = root / "knowledge" / "sources.json"
            cfg = json.loads(path.read_text(encoding="utf-8"))
            base = {
                "title": "x", "scope": "jalisco", "authority": "x", "url": "https://x", "enabled": True, "pillars": ["pilar-02"],
                "fetch_mode": "municipal", "category": "municipio-tala",
            }
            cfg["sources"] = [
                {**base, "id": "mun-tala-rastro", "pagina_oficial": "https://tala.gob.mx/reglamentos", "origen": "portal"},
                {**base, "id": "mun-tala-mercados", "origen": "portal"},
                {**base, "id": "mun-tala-aseo", "pagina_oficial": "https://tala.gob.mx/reglamentos", "origen": "buscador"},
            ]
            path.write_text(json.dumps(cfg), encoding="utf-8")
            errores = [e for e in validate_repo.validate_repo(root) if "mun-" in e]
            self.assertEqual(len(errores), 2)
            self.assertIn("mun-tala-mercados", errores[0])
            self.assertIn("mun-tala-aseo", errores[1])

    def test_detects_placeholder_slop_and_broken_link(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _seed_base(root)
            bad_skill = root / "skills" / "bad-skill"
            bad_skill.mkdir(parents=True)
            (bad_skill / "SKILL.md").write_text(
                "---\n"
                "name: bad-skill\n"
                "description: Solucion revolucionaria y sin fisuras para contabilidad.\n"
                "metadata:\n"
                "  openclaw:\n"
                "    requires:\n"
                "      bins:\n"
                "        - python3\n"
                "---\n"
                "Texto con TODO pendiente y [enlace roto](./references/no-existe.md).\n",
                encoding="utf-8",
            )
            errors = validate_repo.validate_repo(root)
            joined = "\n".join(errors)
            self.assertIn("Slop detectado", joined)
            self.assertIn("Placeholder sin resolver", joined)
            self.assertIn("Enlace relativo roto", joined)

    def test_detects_rule_over_24kb_and_agent_without_guardrails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _seed_base(root, include_agents_md=False)
            (root / "AGENTS.md").write_text("X" * 24500, encoding="utf-8")
            shutil.copytree(REPO_ROOT / "skills", root / "skills")
            ag_dir = root / "agents"
            ag_dir.mkdir()
            (ag_dir / "sin-guardrail.md").write_text(
                "---\nname: sin-guardrail\ndescription: Agente valido en descripcion minima para pruebas.\n---\nSin seccion obligatoria.\n",
                encoding="utf-8",
            )
            errors = validate_repo.validate_repo(root)
            joined = "\n".join(errors)
            self.assertIn("excede 24000 bytes", joined)
            self.assertIn("Falta seccion '## Guardrails de Veracidad y Anti-Slop'", joined)

    def test_new_item_scaffolding_creates_valid_skill_agent_plugin(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _seed_base(root)
            shutil.copytree(REPO_ROOT / "design", root / "design")

            new_item.create_skill(root, "auditoria-fideicomisos", "Audita fideicomisos publicos estatales y municipales conforme a CONAC.")
            new_item.create_agent(root, "revisor-fideicomisos", "Revisa patrimonio fideicomitido y consolidacion de cuenta publica.")
            new_item.create_plugin(root, "kit-fideicomisos", "Paquete distribuible para revision de fideicomisos publicos.")

            errors = validate_repo.validate_repo(root)
            self.assertEqual(errors, [], f"Scaffolding invalido: {errors}")

            with self.assertRaises(ValueError):
                new_item.validate_kebab("Nombre_Invalido")

    def test_detects_missing_markdown_and_catalog_errors(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _seed_base(root)
            shutil.copytree(REPO_ROOT / "skills", root / "skills")
            orphan_pdf = root / "knowledge" / "pdfs" / "federal" / "01-leyes-federales" / "sin-transcripcion.pdf"
            orphan_pdf.parent.mkdir(parents=True, exist_ok=True)
            orphan_pdf.write_bytes(b"%PDF-1.4\n%%EOF\n")
            (root / "knowledge" / "manifest.json").write_text(
                json.dumps({"schema_version": "1.0.0", "sources": {"x": {"id": "x"}}}), encoding="utf-8"
            )

            errors = validate_repo.validate_repo(root)
            joined = "\n".join(errors)
            self.assertIn("Falta transcripcion Markdown 1:1", joined)
            self.assertIn("Falta knowledge/CATALOG.md", joined)

    def test_detects_hardcoded_local_user_path(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _seed_base(root)
            bad_skill = root / "skills" / "path-skill"
            bad_skill.mkdir(parents=True)
            (bad_skill / "SKILL.md").write_text(
                "---\n"
                "name: path-skill\n"
                "description: Skill de prueba para detectar rutas locales personales.\n"
                "metadata:\n"
                "  openclaw:\n"
                "    requires:\n"
                "      bins:\n"
                "        - python3\n"
                "---\n"
                "Usa `c:/Users/ejemplo/NeoContaSkills`.\n",
                encoding="utf-8",
            )
            ag_dir = root / "agents"
            ag_dir.mkdir()
            (ag_dir / "path-agent.md").write_text(
                "---\n"
                "name: path-agent\n"
                "description: Agente de prueba para detectar rutas locales personales.\n"
                "---\n"
                "## Guardrails de Veracidad y Anti-Slop\n"
                "Ruta `C:\\Users\\ejemplo\\repo`.\n",
                encoding="utf-8",
            )
            errors = validate_repo.validate_repo(root)
            joined = "\n".join(errors)
            self.assertIn("Ruta local personal hardcodeada en skills", joined)
            self.assertIn("Ruta local personal hardcodeada en agents", joined)


if __name__ == "__main__":
    unittest.main()
