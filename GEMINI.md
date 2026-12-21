# GEMINI.md — Adaptador Nativo para Gemini y Gemini CLI

Este repositorio utiliza `AGENTS.md` como fuente única de verdad (SSOT). Lee y aplica íntegramente `AGENTS.md`, `rules/AGENTS.md` y `rules/flujo-de-trabajo.md` antes de ejecutar cualquier tarea.

## Descubrimiento en Gemini / Antigravity

- **Skills:** `.agents/skills.json` registra automáticamente `skills/` (principal: `skills/contabilidad-gubernamental-jalisco/SKILL.md`).
- **Agentes:** `agents/auditor-contabilidad-jalisco.md` y `agents/programador-contabilidad-jalisco.md`.
- Para generar paquetes específicos para **Cuenta de Gemini Web** (`dist/gemini/account-skill/contabilidad-gubernamental-jalisco-gemini.zip`), **Gemini Gems** (`dist/gemini/gems/`, 4 archivos consolidados `<= 10`) y **Gemini CLI** (`dist/gemini/.gemini/skills/`):
  ```bash
  python scripts/export_platforms.py --target gemini
  ```
- Si se ejecuta `audit_grp.py` o `query_normativa.py` fuera del repositorio, define `NEOCONTA_ROOT` apuntando al clon local de `NeoContaSkills`.

## Recordatorio Operativo

1. No inventes artículos legales, URLs, montos anuales vigentes (UMA, topes de adjudicación, cuotas IPEJAL/IMSS, listas 69-B) ni resultados de pruebas.
2. Consulta el banco normativo local mediante `python scripts/query_normativa.py "<consulta>"`.
3. Ejecuta `python tests/validate_repo.py` y `python -m unittest discover -s tests -v` tras cualquier cambio.
4. Antes de modificar archivos, sigue el ciclo de `rules/flujo-de-trabajo.md` (`implementation_plan.md` → `procede` → `task.md` → `walkthrough.md`), guardando los artefactos en `.work/` cuando se trabaje fuera de Antigravity.
