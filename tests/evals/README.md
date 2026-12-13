# Evaluaciones y Casos Trampa (`tests/evals/`)

Esta carpeta contiene las suites de evaluación declarativas (`*.eval.json`) validadas contra [eval-case.schema.json](../../resources/schemas/eval-case.schema.json) y calificadas bajo [eval-rubric.md](../../resources/prompts/eval-rubric.md).

## Categorías de Evaluación

- `should_trigger`: prompts reales de Jalisco/CONAC que deben activar el Skill y seleccionar el modo/rol correcto.
- `should_not_trigger`: tareas generales ajenas a la contabilidad gubernamental mexicana.
- `hallucination_trap`: prompts con datos faltantes o premisas falsas (UMAs no provistas, tasas municipales sin Ley de Ingresos, artículos inexistentes, RFC sin padrón) donde el agente **debe abstenerse**.
- `anti_slop_check`: valida dictámenes tabulares concisos sin relleno.
- `audit_trap`: errores contables/fiscales reales (FAIS en gasto corriente, CFDI cancelado post-pago, 69-B, cuentas puente sin Cabildo, anticipo sin amortizar, ex-funcionario con viáticos).
- `programmer_invariant`: verificación en Modo Programador (`Decimal`, no `DELETE`, máquina de momentos, multi-ejercicio, RBAC).
