# `rules/flujo-de-trabajo.md` — Protocolo de Trabajo para Agentes que Modifican el Repositorio

Aplica a Claude Code, Codex, Antigravity y Gemini CLI cuando **crean, modifican o borran archivos** de este repositorio. No aplica a quien solo consulta o usa la skill exportada.

## 1. Ciclo obligatorio

1. **Plan (`.work/implementation_plan.md`):** objetivo, solución, pasos técnicos y lista exacta de archivos a crear o modificar con su porqué. Resumen en el chat y **detenerse** hasta recibir `procede` / `proceed`. Antes de eso solo se permite leer e investigar (incluido `query_normativa.py` y `sync_normativa.py --check-only`).
2. **Cambios al plan:** si el usuario lo corrige, actualizar y volver a esperar `procede`. Si a mitad de ejecución aparecen archivos o pasos no previstos, actualizar el plan y pedir nueva aprobación.
3. **Checklist (`.work/task.md`):** tras el `procede`, una casilla por subtarea (`[ ]` pendiente, `[/]` en progreso, `[x]` completada), actualizada conforme se avanza.
4. **Walkthrough (`.work/walkthrough.md`):** al terminar todo: cambios aplicados, archivos con enlace relativo, verificación ejecutada con su resultado real y lo que quedó sin verificar.
5. **Propuesta de commit:** dentro del walkthrough, Conventional Commits en español (`tipo(alcance): descripción en imperativo`) con *Motivación / Contexto*, *Cambios técnicos clave* e *Impacto normativo / operativo*. Mientras haya cambios sin commit respecto a `HEAD`, la propuesta acumula todo lo pendiente desde el último commit; se reinicia cuando `HEAD` avanza. El agente no hace el commit sin instrucción.

`.work/` está en `.gitignore`: los artefactos no se versionan.

## 2. Verificación mínima antes del walkthrough

```bash
python tests/validate_repo.py
python -m unittest discover -s tests -v
python scripts/export_platforms.py --all --output <carpeta-temporal>   # si cambió SKILL.md, agents/, AGENTS.md o el exportador
```

Si cambió un parámetro de `knowledge/datasets/params/` o un control de `audit_grp.py`, ejecutar además el motor contra `tests/fixtures/` y reportar qué hallazgos y abstenciones produce.

## 3. Documentación viva en cada cambio

En la misma tarea se actualiza lo que el cambio deje desfasado: `PROJECT_CONTEXT.md`, `README.md`, `design/diagrams/architecture.drawio`, `knowledge/README.md` y las referencias de la skill. `knowledge/CATALOG.md` no se edita a mano: lo regenera `sync_normativa.py`.

## 4. Pruebas y descargas sin bloqueos

Toda prueba, descarga o reintento lleva timeout y número máximo de intentos (`sync_normativa.py --timeout` y `--max-retries`). Nada de esperas indefinidas.

## 5. Cambio mínimo completo

Resolver todo lo pedido con el menor código nuevo: reutilizar lo existente, biblioteca estándar antes que dependencias nuevas, sin opciones ni abstracciones que nadie pidió. Se cubren todos los llamadores, pruebas y fixtures que el cambio afecte. Nunca se recortan validaciones, manejo de errores, fundamentación normativa ni la regla `Decimal` para importes.
