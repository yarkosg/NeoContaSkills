#!/usr/bin/env python3
"""Validador estructural, anti-slop, anti-placeholder y de integridad JSON para NeoContaSkills."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
KEBAB_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
MAX_RULE_BYTES = 24000
MAX_SKILL_LINES = 300

PLACEHOLDER_RE = re.compile(r"\b(?:TODO|TBD|FIXME)\b|(?i:Lorem\s+ipsum|\[COMPLETAR\])")
SLOP_WORDS_RE = re.compile(
    r"\b(revolucionari[oa]s?|sin\s+fisuras|hol[ií]stic[oa]s?|de\s+vanguardia|clase\s+mundial|potenciar\s+al\s+m[aá]ximo|soluci[oó]n\s+definitiva)\b",
    re.IGNORECASE,
)
FENCED_CODE_RE = re.compile(r"```.*?```", re.DOTALL)
INLINE_CODE_RE = re.compile(r"`[^`\n]+`")
MD_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
LOCAL_USER_PATH_RE = re.compile(r"(?:[A-Za-z]:[/\\](?:Users|Usuarios)[/\\]|/Users/[^/\s]+/)")


def strip_code_segments(markdown_text: str) -> str:
    """Elimina bloques e inline code para evitar falsos positivos en documentacion de reglas."""
    no_fenced = FENCED_CODE_RE.sub("", markdown_text)
    return INLINE_CODE_RE.sub("", no_fenced)


def parse_frontmatter(text: str) -> tuple[dict[str, Any], str] | None:
    """Parser ligero de frontmatter YAML sin dependencias externas."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    end_idx = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end_idx = i
            break
    if end_idx is None:
        return None

    fm_lines = lines[1:end_idx]
    body = "\n".join(lines[end_idx + 1 :])
    meta: dict[str, Any] = {}
    i = 0
    while i < len(fm_lines):
        raw = fm_lines[i]
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            i += 1
            continue
        if raw.startswith(" "):
            i += 1
            continue
        if ":" not in raw:
            i += 1
            continue
        key, val = raw.split(":", 1)
        key = key.strip()
        val = val.strip()
        if val in {">-", "|", ">", "|-"}:
            folded: list[str] = []
            i += 1
            while i < len(fm_lines) and (fm_lines[i].startswith("  ") or fm_lines[i].strip() == ""):
                folded.append(fm_lines[i].strip())
                i += 1
            meta[key] = " ".join(part for part in folded if part).strip()
            continue
        elif val == "":
            nested: list[str] = []
            i += 1
            while i < len(fm_lines) and (fm_lines[i].startswith("  ") or fm_lines[i].strip() == ""):
                nested.append(fm_lines[i])
                i += 1
            meta[key] = "\n".join(nested)
            continue
        else:
            meta[key] = val.strip("'\"")
            i += 1
    return meta, body


def validate_repo(root: Path) -> list[str]:
    """Valida toda la estructura del repositorio y devuelve lista de errores."""
    errors: list[str] = []

    # 1. Reglas y limite de 24,000 bytes
    rule_files = [root / "AGENTS.md", root / "CLAUDE.md", root / "GEMINI.md"]
    rules_dir = root / "rules"
    if rules_dir.exists():
        rule_files.extend(sorted(rules_dir.glob("*.md")))

    for rf in rule_files:
        if not rf.exists():
            errors.append(f"Falta archivo de regla obligatorio: {rf.relative_to(root)}")
            continue
        size = rf.stat().st_size
        if size > MAX_RULE_BYTES:
            errors.append(f"Regla excede {MAX_RULE_BYTES} bytes ({size}): {rf.relative_to(root)}")

    # 2. Configuracion .agents/
    for cfg_name in ("skills.json", "plugins.json"):
        cfg_path = root / ".agents" / cfg_name
        if not cfg_path.exists():
            errors.append(f"Falta configuracion .agents/{cfg_name}")
        else:
            try:
                cfg_data = json.loads(cfg_path.read_text(encoding="utf-8"))
                if not isinstance(cfg_data.get("entries"), list):
                    errors.append(f".agents/{cfg_name} debe definir 'entries' como lista")
            except json.JSONDecodeError as exc:
                errors.append(f"JSON invalido en .agents/{cfg_name}: {exc}")

    # 3. Skills en skills/*/SKILL.md
    skills_dir = root / "skills"
    if not skills_dir.exists() or not any(skills_dir.iterdir()):
        errors.append("La carpeta skills/ debe contener al menos un skill.")
    else:
        for sdir in sorted(p for p in skills_dir.iterdir() if p.is_dir()):
            if not KEBAB_RE.match(sdir.name):
                errors.append(f"Directorio de skill invalido (no kebab-case): {sdir.name}")
            skill_md = sdir / "SKILL.md"
            if not skill_md.exists():
                errors.append(f"Falta SKILL.md en skills/{sdir.name}")
                continue
            raw_text = skill_md.read_text(encoding="utf-8")
            line_count = len(raw_text.splitlines())
            if line_count > MAX_SKILL_LINES:
                errors.append(f"SKILL.md excede {MAX_SKILL_LINES} lineas ({line_count}): {sdir.name}")
            parsed = parse_frontmatter(raw_text)
            if not parsed:
                errors.append(f"Frontmatter YAML invalido en skills/{sdir.name}/SKILL.md")
                continue
            meta, body = parsed
            if meta.get("name") != sdir.name:
                errors.append(f"Frontmatter 'name' ({meta.get('name')}) != carpeta ({sdir.name})")
            desc = str(meta.get("description", "")).strip()
            if len(desc) < 20:
                errors.append(f"Frontmatter 'description' insuficiente en skills/{sdir.name}/SKILL.md")
            if SLOP_WORDS_RE.search(desc):
                errors.append(f"Slop detectado en description de skills/{sdir.name}/SKILL.md")
            if "metadata" not in meta or "openclaw" not in str(meta.get("metadata", "")):
                errors.append(f"Falta bloque metadata.openclaw en skills/{sdir.name}/SKILL.md")

            if meta.get("name") == "contabilidad-gubernamental-jalisco":
                for required_token in ("query_normativa.py", "NO VERIFICADO EN FUENTE OFICIAL"):
                    if required_token not in body:
                        errors.append(
                            f"Falta requisito obligatorio '{required_token}' en skills/{sdir.name}/SKILL.md"
                        )

            # Placeholders fuera de codigo en SKILL.md y references/
            files_to_scan = [skill_md]
            if (sdir / "references").exists():
                files_to_scan.extend(sorted((sdir / "references").glob("*.md")))
            if (sdir / "resources").exists():
                files_to_scan.extend(sorted((sdir / "resources").glob("*.md")))
            for md_file in files_to_scan:
                md_text = md_file.read_text(encoding="utf-8")
                if LOCAL_USER_PATH_RE.search(md_text):
                    errors.append(f"Ruta local personal hardcodeada en {md_file.relative_to(root)}")
                prose = strip_code_segments(md_text)
                if PLACEHOLDER_RE.search(prose):
                    errors.append(f"Placeholder sin resolver en {md_file.relative_to(root)}")
                for target_link in MD_LINK_RE.findall(md_text):
                    if target_link.startswith(("http://", "https://", "#", "mailto:", "file://")):
                        continue
                    clean_link = target_link.split("#", 1)[0]
                    resolved = (md_file.parent / clean_link).resolve()
                    if not resolved.exists():
                        errors.append(f"Enlace relativo roto '{target_link}' en {md_file.relative_to(root)}")

    # 4. Agentes en agents/*.md
    agents_dir = root / "agents"
    if agents_dir.exists():
        for ag_file in sorted(agents_dir.glob("*.md")):
            if not KEBAB_RE.match(ag_file.stem):
                errors.append(f"Nombre de agente invalido (no kebab-case): {ag_file.name}")
            raw_ag = ag_file.read_text(encoding="utf-8")
            parsed = parse_frontmatter(raw_ag)
            if not parsed:
                errors.append(f"Frontmatter YAML invalido en agents/{ag_file.name}")
                continue
            meta, body = parsed
            if meta.get("name") != ag_file.stem:
                errors.append(f"Frontmatter 'name' ({meta.get('name')}) != archivo ({ag_file.stem})")
            desc = str(meta.get("description", "")).strip()
            if len(desc) < 20:
                errors.append(f"Frontmatter 'description' insuficiente en agents/{ag_file.name}")
            if SLOP_WORDS_RE.search(desc):
                errors.append(f"Slop detectado en description de agents/{ag_file.name}")
            if "## Guardrails de Veracidad y Anti-Slop" not in body:
                errors.append(f"Falta seccion '## Guardrails de Veracidad y Anti-Slop' en agents/{ag_file.name}")
            if meta.get("name") in {"auditor-contabilidad-jalisco", "programador-contabilidad-jalisco"}:
                for required_token in ("query_normativa.py", "NO VERIFICADO EN FUENTE OFICIAL"):
                    if required_token not in body:
                        errors.append(
                            f"Falta requisito obligatorio '{required_token}' en agents/{ag_file.name}"
                        )
            if PLACEHOLDER_RE.search(strip_code_segments(body)):
                errors.append(f"Placeholder sin resolver en agents/{ag_file.name}")
            if LOCAL_USER_PATH_RE.search(raw_ag):
                errors.append(f"Ruta local personal hardcodeada en agents/{ag_file.name}")

    # 5. Plugins (si existen)
    plugins_dir = root / "plugins"
    if plugins_dir.exists():
        for pdir in sorted(p for p in plugins_dir.iterdir() if p.is_dir()):
            if not KEBAB_RE.match(pdir.name):
                errors.append(f"Directorio de plugin invalido (no kebab-case): {pdir.name}")
            manifest_path = pdir / "plugin.json"
            if not manifest_path.exists():
                errors.append(f"Falta plugin.json en plugins/{pdir.name}")
                continue
            try:
                pmeta = json.loads(manifest_path.read_text(encoding="utf-8"))
                if pmeta.get("name") and pmeta.get("name") != pdir.name:
                    errors.append(f"plugin.json name ({pmeta.get('name')}) != directorio ({pdir.name})")
            except json.JSONDecodeError as exc:
                errors.append(f"JSON invalido en plugins/{pdir.name}/plugin.json: {exc}")

    # 6. JSONs de knowledge, schemas y evals
    json_dirs = [
        root / "resources" / "schemas",
        root / "knowledge" / "datasets" / "params",
        root / "tests" / "evals",
        root / "tests" / "fixtures",
    ]
    explicit_jsons = [
        root / "knowledge" / "sources.json",
        root / "knowledge" / "manifest.json",
        root / "knowledge" / "municipios-jalisco.json",
        root / "knowledge" / "cobertura-municipal.json",
    ]
    for jd in json_dirs:
        if jd.exists():
            explicit_jsons.extend(sorted(jd.glob("*.json")))

    for jf in explicit_jsons:
        if not jf.exists():
            errors.append(f"Falta archivo JSON esperado: {jf.relative_to(root)}")
            continue
        try:
            payload = json.loads(jf.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"JSON invalido en {jf.relative_to(root)}: {exc}")
            continue

        if jf.name == "sources.json":
            sources = payload.get("sources", [])
            if not sources:
                errors.append("knowledge/sources.json debe contener fuentes.")
            for s in sources:
                if not KEBAB_RE.match(str(s.get("id", ""))):
                    errors.append(f"ID de fuente invalido en sources.json: {s.get('id')}")
                if s.get("fetch_mode") not in {"pdf", "html_pdf_index", "html", "binary", "periodico", "manual", "municipal"}:
                    errors.append(f"fetch_mode invalido en sources.json para {s.get('id')}")
                if s.get("fetch_mode") == "municipal" and not (
                    str(s.get("pagina_oficial", "")).startswith("http") and s.get("origen") in {"portal", "ficha-estatal", "compendio-federal"}
                ):
                    errors.append(f"Norma municipal sin pagina oficial u origen en sources.json: {s.get('id')}")
                if not KEBAB_RE.match(str(s.get("category", ""))):
                    errors.append(f"Categoria invalida o faltante en sources.json para {s.get('id')}")
                if str(s.get("id", "")).startswith("mun-"):
                    municipio = str(s.get("category", "")).removeprefix("municipio-")
                    if s.get("scope") != "jalisco" or not s["id"].startswith(f"mun-{municipio}-"):
                        errors.append(f"Norma municipal fuera de la carpeta de su municipio en sources.json: {s['id']}")
                if not isinstance(s.get("pillars"), list) or not s.get("pillars"):
                    errors.append(f"Lista 'pillars' faltante o vacia en sources.json para {s.get('id')}")
        elif jf.name == "manifest.json":
            if payload.get("sources"):
                cat_md = root / "knowledge" / "CATALOG.md"
                if not cat_md.exists():
                    errors.append("Falta knowledge/CATALOG.md para manifiesto poblado.")
                else:
                    cat_txt = cat_md.read_text(encoding="utf-8")
                    for target_link in MD_LINK_RE.findall(cat_txt):
                        if target_link.startswith(("http://", "https://", "#")):
                            continue
                        clean_link = target_link.split("#", 1)[0]
                        if not (cat_md.parent / clean_link).resolve().exists():
                            errors.append(f"Enlace roto en knowledge/CATALOG.md: {target_link}")
        elif jf.name.endswith(".eval.json"):
            cases = payload.get("cases", [])
            if not cases:
                errors.append(f"Eval vacio en {jf.relative_to(root)}")
            for c in cases:
                for req in ("id", "category", "mode", "role", "prompt", "expected_trigger"):
                    if req not in c:
                        errors.append(f"Caso eval sin campo '{req}' en {jf.name}")

    # 7. Garantia 1:1 PDF -> Markdown en knowledge/
    pdfs_dir = root / "knowledge" / "pdfs"
    md_dir = root / "knowledge" / "markdown"
    if pdfs_dir.exists():
        for pdf_file in sorted(pdfs_dir.rglob("*.pdf")):
            rel = pdf_file.relative_to(pdfs_dir)
            expected_md = md_dir / rel.with_suffix(".md")
            if not expected_md.exists():
                errors.append(f"Falta transcripcion Markdown 1:1 para PDF: knowledge/pdfs/{rel.as_posix()}")
            elif expected_md.stat().st_size <= 50:
                errors.append(f"Transcripcion Markdown vacia o insuficiente para PDF: knowledge/markdown/{rel.with_suffix('.md').as_posix()}")

    return errors


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description="Valida estructura, guardrails y JSONs del repositorio.")
    parser.add_argument("--root", default=str(REPO_ROOT), help="Raiz del repositorio a validar.")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    errors = validate_repo(root)
    if errors:
        print(f"Validacion FALLIDA ({len(errors)} errores):")
        for err in errors:
            print(f"- {err}")
        return 1
    print(f"Validacion OK: {root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
