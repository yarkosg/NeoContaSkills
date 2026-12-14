#!/usr/bin/env python3
"""Pruebas unitarias para el exportador multiplataforma (8 entornos IA)."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))
sys.path.insert(0, str(REPO_ROOT / "tests"))

import export_platforms  # noqa: E402
import validate_repo  # noqa: E402


class TestExportPlatforms(unittest.TestCase):
    def test_exports_all_8_platforms_and_respects_chatgpt_limit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp)
            for platform in export_platforms.PLATFORMS:
                written = export_platforms.export_target(REPO_ROOT, platform, out_dir)
                self.assertTrue(written, f"No se generaron archivos para {platform}")

            # Ninguna plataforma debe contener __pycache__ ni .pyc
            for p in out_dir.rglob("*"):
                self.assertNotIn("__pycache__", p.parts, f"__pycache__ encontrado en {p}")
                self.assertNotEqual(p.suffix.lower(), ".pyc", f"Archivo .pyc encontrado en {p}")

            # Antigravity
            self.assertTrue((out_dir / "antigravity" / ".agents" / "skills.json").exists())
            # Gemini CLI, Cuenta Web ZIP y Gems
            gemini_dir = out_dir / "gemini"
            self.assertTrue((gemini_dir / "GEMINI.md").exists())
            self.assertTrue((gemini_dir / ".gemini" / "skills" / "contabilidad-gubernamental-jalisco" / "SKILL.md").exists())
            self.assertTrue((gemini_dir / "INSTALL-GEMINI.md").exists())

            zip_path = gemini_dir / "account-skill" / "contabilidad-gubernamental-jalisco-gemini.zip"
            self.assertTrue(zip_path.exists())
            with zipfile.ZipFile(zip_path, "r") as zf:
                names = zf.namelist()
                self.assertIn("SKILL.md", names)
                for entry in names:
                    self.assertFalse(entry.endswith((".pyc", ".py", ".DS_Store")), f"Entrada no permitida en ZIP: {entry}")
                    self.assertNotIn("__pycache__", entry)

                skill_zip_text = zf.read("SKILL.md").decode("utf-8")
                parsed = validate_repo.parse_frontmatter(skill_zip_text)
                self.assertIsNotNone(parsed)
                meta, body = parsed
                self.assertEqual(meta.get("name"), "contabilidad-gubernamental-jalisco")
                self.assertTrue(meta.get("description"))
                self.assertIn('target: "gemini-account"', str(meta.get("metadata", "")))
                self.assertLessEqual(len(body), export_platforms.GEMINI_SKILL_MAX_CHARS)
                self.assertIsNone(validate_repo.LOCAL_USER_PATH_RE.search(skill_zip_text))

                ref_entries = [n for n in names if n.startswith("references/") and n.endswith(".md")]
                self.assertEqual(len(ref_entries), 11)
                self.assertIn("resources/checklist-auditoria-jalisco.md", names)
                self.assertIn("resources/fuentes-oficiales-index.md", names)
                self.assertIn("resources/schemas/grp-audit-input.schema.json", names)
                self.assertIn("resources/schemas/fiscal-params.schema.json", names)

            gems_dir = gemini_dir / "gems"
            for fname in ("gem-instructions-auditoria.md", "gem-instructions-programador.md"):
                g_text = (gems_dir / fname).read_text(encoding="utf-8")
                self.assertFalse(g_text.lstrip().startswith("---"), f"Frontmatter inesperado en {fname}")
                self.assertIsNone(validate_repo.LOCAL_USER_PATH_RE.search(g_text))
            gem_knowledge_files = list((gems_dir / "knowledge").glob("*.md"))
            self.assertEqual(len(gem_knowledge_files), 4)
            self.assertLessEqual(len(gem_knowledge_files), export_platforms.GEMINI_GEMS_MAX_FILES)

            # Claude Code
            self.assertTrue((out_dir / "claude-code" / "CLAUDE.md").exists())
            self.assertTrue((out_dir / "claude-code" / ".claude" / "skills" / "contabilidad-gubernamental-jalisco" / "SKILL.md").exists())
            self.assertTrue((out_dir / "claude-code" / ".claude" / "agents" / "auditor-contabilidad-jalisco.md").exists())
            # Claude Web/Projects
            self.assertTrue((out_dir / "claude" / "project-instructions-auditor-contabilidad-jalisco.md").exists())
            self.assertTrue((out_dir / "claude" / "project-instructions-programador-contabilidad-jalisco.md").exists())
            # ChatGPT <= 8,000 caracteres por modo
            for mode in ("auditoria", "programador"):
                gpt_file = out_dir / "chatgpt" / f"gpt-instructions-{mode}.md"
                self.assertTrue(gpt_file.exists())
                self.assertLessEqual(len(gpt_file.read_text(encoding="utf-8")), 8000)
            # Codex
            self.assertTrue((out_dir / "codex" / ".agents" / "skills" / "contabilidad-gubernamental-jalisco" / "SKILL.md").exists())
            # Hermes
            self.assertTrue((out_dir / "hermes" / "skills" / "contabilidad-gubernamental-jalisco" / "SKILL.md").exists())
            # OpenClaw
            oc_manifest = json.loads((out_dir / "openclaw" / "openclaw-bundle.json").read_text(encoding="utf-8"))
            self.assertEqual(oc_manifest["requires_bins"], ["python3"])


if __name__ == "__main__":
    unittest.main()
