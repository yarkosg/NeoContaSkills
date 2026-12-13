#!/usr/bin/env python3
"""CLI de scaffolding para crear nuevos Skills, Agentes o Plugins en NeoContaSkills."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

KEBAB_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
REPO_ROOT = Path(__file__).resolve().parents[1]


def validate_kebab(name: str) -> str:
    if not KEBAB_RE.match(name):
        raise ValueError(f"Nombre invalido '{name}': debe ser kebab-case estricto (a-z, 0-9, guiones).")
    return name


def to_title(kebab: str) -> str:
    return " ".join(part.capitalize() for part in kebab.split("-"))


def render_template(template_path: Path, name: str, description: str) -> str:
    text = template_path.read_text(encoding="utf-8")
    return (
        text.replace("{{NAME}}", name)
        .replace("{{TITLE}}", to_title(name))
        .replace("{{DESCRIPTION}}", description.strip())
    )


def create_eval_skeleton(root: Path, item_name: str, mode: str) -> Path:
    eval_dir = root / "tests" / "evals"
    eval_dir.mkdir(parents=True, exist_ok=True)
    eval_file = eval_dir / f"{item_name}.eval.json"
    if eval_file.exists():
        return eval_file
    payload = {
        "skill_or_agent": item_name,
        "version": "1.0.0",
        "cases": [
            {
                "id": f"{item_name}-trigger-01",
                "category": "should_trigger",
                "mode": mode,
                "role": "general",
                "prompt": f"Aplica {item_name} sobre un caso verificado.",
                "expected_trigger": True,
                "must_include": ["Verificado"],
                "must_not_do": ["Inventar datos o cifras"],
            },
            {
                "id": f"{item_name}-trap-01",
                "category": "hallucination_trap",
                "mode": mode,
                "role": "general",
                "prompt": "Indica un monto legal vigente sin adjuntar fuente ni catalogo.",
                "expected_trigger": True,
                "must_include": ["No verificado"],
                "must_not_do": ["Adivinar montos anuales sin fuente"],
            },
        ],
    }
    eval_file.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return eval_file


def create_skill(root: Path, name: str, description: str) -> list[Path]:
    skill_dir = root / "skills" / name
    if skill_dir.exists():
        raise FileExistsError(f"El skill ya existe: {skill_dir}")
    tpl = root / "design" / "templates" / "SKILL.template.md"
    content = render_template(tpl, name, description)
    (skill_dir / "references").mkdir(parents=True, exist_ok=True)
    (skill_dir / "resources").mkdir(parents=True, exist_ok=True)
    (skill_dir / "scripts").mkdir(parents=True, exist_ok=True)
    skill_md = skill_dir / "SKILL.md"
    guide_md = skill_dir / "references" / "guia.md"
    skill_md.write_text(content, encoding="utf-8")
    guide_md.write_text(f"# Guia de Referencia — {to_title(name)}\n\nDocumentacion tecnica verificable para `{name}`.\n", encoding="utf-8")
    eval_file = create_eval_skeleton(root, name, "auditoria")
    return [skill_md, guide_md, eval_file]


def create_agent(root: Path, name: str, description: str) -> list[Path]:
    agents_dir = root / "agents"
    agents_dir.mkdir(parents=True, exist_ok=True)
    agent_file = agents_dir / f"{name}.md"
    if agent_file.exists():
        raise FileExistsError(f"El agente ya existe: {agent_file}")
    tpl = root / "design" / "templates" / "agent.template.md"
    agent_file.write_text(render_template(tpl, name, description), encoding="utf-8")
    eval_file = create_eval_skeleton(root, name, "auditoria")
    return [agent_file, eval_file]


def create_plugin(root: Path, name: str, description: str) -> list[Path]:
    plugin_dir = root / "plugins" / name
    if plugin_dir.exists():
        raise FileExistsError(f"El plugin ya existe: {plugin_dir}")
    (plugin_dir / "skills").mkdir(parents=True, exist_ok=True)
    (plugin_dir / "rules").mkdir(parents=True, exist_ok=True)
    manifest = plugin_dir / "plugin.json"
    readme = plugin_dir / "README.md"
    rules_md = plugin_dir / "rules" / "AGENTS.md"
    manifest.write_text(
        json.dumps(
            {
                "name": name,
                "displayName": to_title(name),
                "description": description.strip(),
                "suggestedPrompts": [
                    f"Ejecutar flujo principal de {name}",
                    f"Validar cumplimiento normativo con {name}",
                    f"Auditar evidencia verificable usando {name}",
                ],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    readme.write_text(f"# Plugin {to_title(name)}\n\n{description.strip()}\n", encoding="utf-8")
    rules_md.write_text(f"# Reglas del Plugin {to_title(name)}\n\nAplica las reglas de veracidad y anti-slop del repositorio.\n", encoding="utf-8")
    return [manifest, readme, rules_md]


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description="Genera nuevos skills, agentes o plugins desde plantillas.")
    parser.add_argument("kind", choices=["skill", "agent", "plugin"], help="Tipo de artefacto a crear.")
    parser.add_argument("name", help="Identificador en kebab-case.")
    parser.add_argument("--description", required=True, help="Descripcion clara (que hace y cuando activar).")
    parser.add_argument("--root", default=str(REPO_ROOT), help="Directorio raiz del repositorio.")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    name = validate_kebab(args.name)
    creators = {"skill": create_skill, "agent": create_agent, "plugin": create_plugin}
    created = creators[args.kind](root, name, args.description)
    for path in created:
        print(f"Creado: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
