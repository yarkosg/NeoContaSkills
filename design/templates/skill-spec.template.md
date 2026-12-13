# Especificación de Diseño de Skill — `<skill-name>`

## 1. Problema y Alcance
- **Objetivo concreto:** Qué resuelve este Skill.
- **Cuándo se activa (`should_trigger`):** 3–5 ejemplos reales de prompts del usuario.
- **Cuándo NO se activa (`should_not_trigger`):** Casos frontera que pertenecen a otro Skill.

## 2. Fuentes de Verdad y Política Anti-Alucinación
- **Fuentes autorizadas:** (ej. `knowledge/index/normativa.sqlite`, archivos del workspace, JSON GRP).
- **Datos que cambian periódicamente (no hardcodear):** UMAs, tasas anuales, listas externas.
- **Condición de abstención obligatoria:** Qué debe responder el Skill cuando falte evidencia o catálogo.

## 3. Modos Operativos y Playbooks
- **Modos soportados:** (ej. Auditoría / Solo Lectura vs Programación / Escritura).
- **Perfiles / Roles:** Qué entradas pide y qué formato entrega a cada perfil.

## 4. Arquitectura Interna (*Progressive Disclosure*)
- `SKILL.md`: routing, reglas críticas y enlaces relativos.
- `references/`: documentos técnicos bajo demanda.
- `scripts/`: validaciones o cálculos deterministas (Python stdlib, `Decimal` si hay dinero).
- `resources/`: plantillas, checklists.

## 5. Criterios de Verificación y Casos Trampa
- Casos en `tests/evals/<skill-name>.eval.json` (incluyendo mínimo 2 trampas de alucinación y 1 check anti-slop).
- Pruebas unitarias en `tests/` para cualquier script incluido.
