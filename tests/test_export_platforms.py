#!/usr/bin/env python3
"""Pruebas unitarias para el exportador multiplataforma (8 entornos IA)."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import export_platforms  # noqa: E402


class TestExportPlatforms(unittest.TestCase):
    def test_exports_all_8_platforms_and_respects_chatgpt_limit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp)
            for platform in export_platforms.PLATFORMS:
                written = export_platforms.export_target(REPO_ROOT, platform, out_dir)
                self.assertTrue(written, f"No se generaron archivos para {platform}")

            # Antigravity
            self.assertTrue((out_dir / "antigravity" / ".agents" / "skills.json").exists())
            # Gemini
            self.assertTrue((out_dir / "gemini" / "GEMINI.md").exists())
            self.assertTrue((out_dir / "gemini" / ".gemini" / "skills" / "contabilidad-gubernamental-jalisco" / "SKILL.md").exists())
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
