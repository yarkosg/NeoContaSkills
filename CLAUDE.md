# CLAUDE.md — Adaptador Nativo para Claude Code

Este repositorio utiliza `@AGENTS.md` como fuente única de verdad (SSOT). Lee y aplica íntegramente `AGENTS.md`, `rules/AGENTS.md` y `rules/flujo-de-trabajo.md` antes de operar.

## Descubrimiento en Claude Code

- **Skills:** ubicados en `skills/` (principal: `skills/contabilidad-gubernamental-jalisco/SKILL.md`).
- **Agentes:** ubicados en `agents/` (`auditor-contabilidad-jalisco.md` y `programador-contabilidad-jalisco.md`).
- Para instalar/sincronizar en `.claude/skills/` y `.claude/agents/` sin duplicar mantenimiento manual:
  ```bash
  python scripts/export_platforms.py --target claude-code --output .
  ```

## Recordatorio Operativo

1. Aplica estrictamente las reglas anti-mentiras y anti-slop de `AGENTS.md`.
2. En contabilidad gubernamental, identifica explícitamente si operas en **Modo Auditoría Contable** (solo lectura) o **Modo Programador Contable**.
3. Valida todo cambio antes de entregar con `python tests/validate_repo.py` y `python -m unittest discover -s tests -v`.
4. Antes de modificar archivos, sigue el ciclo de `rules/flujo-de-trabajo.md`: plan en `.work/`, esperar `procede`, `task.md` y `walkthrough.md` con propuesta de commit.
