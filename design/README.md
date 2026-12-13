# Diseño de Skills y Agentes (`design/`)

Flujo estándar para diseñar, construir y liberar capacidades en `NeoContaSkills`:

1. **Idea y Especificación:** Completa una especificación desde [skill-spec.template.md](./templates/skill-spec.template.md) o [agent-spec.template.md](./templates/agent-spec.template.md) definiendo fuentes de verdad verificables, política de abstención y criterios de fallo.
2. **Scaffolding:** Genera el directorio o archivo base con `python scripts/new_item.py <skill|agent|plugin> <nombre-kebab> --description "..."`.
3. **Desarrollo Modular (*Progressive Disclosure*):** Mantén `SKILL.md` por debajo de `300` líneas; coloca los manuales y reglas extensas en `references/`, scripts deterministas en `scripts/` y checklists en `resources/`.
4. **Evaluación (Evals):** Agrega casos `should_trigger`, `should_not_trigger`, `hallucination_traps` y `anti_slop_checks` en `tests/evals/<nombre>.eval.json`.
5. **Validación y Exportación Multiplataforma:**
   - `python tests/validate_repo.py`
   - `python -m unittest discover -s tests -v`
   - `python scripts/export_platforms.py --all`

Revisa la vista visual del sistema en [architecture.drawio](./diagrams/architecture.drawio).
