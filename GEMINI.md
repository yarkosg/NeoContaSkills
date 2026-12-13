# GEMINI.md — Adaptador Nativo para Gemini y Gemini CLI

Este repositorio utiliza `AGENTS.md` como fuente única de verdad (SSOT). Lee y aplica íntegramente `AGENTS.md` y `rules/AGENTS.md` antes de ejecutar cualquier tarea.

## Descubrimiento en Gemini / Antigravity

- **Skills:** `.agents/skills.json` registra automáticamente `skills/` (principal: `skills/contabilidad-gubernamental-jalisco/SKILL.md`).
- **Agentes:** `agents/auditor-contabilidad-jalisco.md` y `agents/programador-contabilidad-jalisco.md`.
- Para generar paquetes específicos para Gemini CLI (`.gemini/skills/`) y Gemini Gems:
  ```bash
  python scripts/export_platforms.py --target gemini
  ```

## Recordatorio Operativo

1. No inventes artículos legales, URLs, montos anuales vigentes (UMA, topes de adjudicación, cuotas IPEJAL/IMSS, listas 69-B) ni resultados de pruebas.
2. Consulta el banco normativo local mediante `python scripts/query_normativa.py "<consulta>"`.
3. Ejecuta `python tests/validate_repo.py` y `python -m unittest discover -s tests -v` tras cualquier cambio.
