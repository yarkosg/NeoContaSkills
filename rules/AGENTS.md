# `rules/AGENTS.md` — Estándares de Autoría, Veracidad y Calidad

Aplica a toda creación o modificación de Skills, Agentes, Reglas, Prompts y Plugins en `NeoContaSkills`.

## 1. Convenciones Estructurales y Límites de Contexto

1. **Identificadores en `kebab-case` estricto:** Todo directorio en `skills/` o `plugins/` y todo archivo en `agents/` debe cumplir `^[a-z0-9]+(?:-[a-z0-9]+)*$` y coincidir exactamente con `name` en su frontmatter o manifiesto.
2. **Límite de tamaño en reglas (`<= 24,000` bytes):** Ningún archivo `AGENTS.md`, `CLAUDE.md`, `GEMINI.md` ni `rules/*.md` debe exceder `24,000` bytes para no activar degradación/truncamiento en el presupuesto de reglas.
3. **Progressive Disclosure en `SKILL.md`:** Mantén `SKILL.md` por debajo de `300` líneas. Delega marcos legales, tablas extensas y guías técnicas en `references/` y enlázalos con rutas relativas válidas (`./references/...`).
4. **Compatibilidad multiplataforma:** Todo `SKILL.md` debe incluir `name`, `version`, `description`, `compatibility` y el bloque `metadata.openclaw` (`requires.bins`).

## 2. Reglas Anti-Mentiras y Anti-Alucinaciones

- No inventes números de artículo, fracciones, montos vigentes (UMA, umbrales anuales de licitación, tasas municipales, cuotas IMSS/IPEJAL), RFCs en listas 69-B, ni rutas/símbolos inexistentes.
- No cites contenido de `knowledge/` sin haberlo consultado mediante `scripts/query_normativa.py` o leído el Markdown/PDF correspondiente.
- Todo dato dependiente del ejercicio fiscal sin catálogo cargado en `knowledge/datasets/params/` debe marcarse como **No verificado / Requiere catálogo del ejercicio**.
- Toda afirmación en respuestas o reportes debe distinguirse como **Verificado**, **Inferencia** o **No verificado**.

## 3. Reglas Anti-Slop y Anti-Placeholder

- **Cero relleno en `description`:** Prohibido usar términos promocionales vacíos (*robusto, integral, sin fisuras, revolucionario, de clase mundial, potenciar al máximo, solución definitiva*) porque degradan el enrutamiento semántico del Skill.
- **Cero placeholders entregados:** Ningún archivo fuera de `design/templates/` puede contener `TODO`, `TBD`, `FIXME`, `Lorem ipsum` ni `[COMPLETAR]`.
- **Sección obligatoria en Agentes:** Todo archivo en `agents/*.md` debe declarar explícitamente la sección `## Guardrails de Veracidad y Anti-Slop`.
- **Cero abstracciones especulativas:** No agregues dependencias externas, wrappers o archivos que no resuelvan un requisito inmediato.

## 4. Verificación Obligatoria

Ninguna edición en `skills/`, `agents/`, `knowledge/`, `scripts/` o `resources/` se considera terminada hasta que pasen sin errores:
- `python tests/validate_repo.py`
- `python -m unittest discover -s tests -v`
