# AGENTS.md — Instrucciones Raíz del Repositorio `NeoContaSkills`

Fuente única de verdad (SSOT) para todo agente o asistente de IA que trabaje en este repositorio o utilice sus Skills.

## 1. Propósito del Repositorio

`NeoContaSkills` organiza el ciclo completo (**diseño → recursos → desarrollo → pruebas → exportación multiplataforma**) de Skills y Agentes de IA, e implementa el Skill, Agentes y motor determinista de auditoría/programación para **Contabilidad Gubernamental en México con enfoque en Jalisco** (16 pilares normativos/técnicos, saneamiento de transición y operaciones atípicas).

## 2. Reglas Obligatorias de Veracidad (Anti-Mentiras / Anti-Alucinaciones)

1. **Cero invención de evidencia:** Prohibido fabricar rutas de archivo, símbolos, artículos legales, URLs oficiales, folios RPU, estatus en listas 69/69-B del SAT o resultados de pruebas no observados directamente en archivos o salidas reales de comandos.
2. **Separación explícita:** Clasifica toda afirmación técnica o normativa como:
   - **Verificado:** Observado directamente en archivo leído, consulta a `knowledge/` o salida real de herramienta.
   - **Inferencia:** Deducción razonada a partir de hechos verificados (marcada explícitamente como inferencia).
   - **No verificado / Requiere soporte:** Dato faltante, vigencia anual no cargada o fuente sin consultar.
3. **Política de abstención obligatoria:** Ante valores que cambian por ejercicio fiscal o ente (UMA vigente, umbrales anuales de compras, Leyes de Ingresos municipales, tabuladores ISR/IMSS/IPEJAL, padrón 69-B del SAT), **abstente de adivinar** y exige el catálogo dinámico del ejercicio o la descarga oficial en `knowledge/`.
4. **Banco normativo primero:** Antes de citar texto normativo o formatos oficiales, consulta el banco local con `python scripts/query_normativa.py "<términos>"`. Si la fuente no está descargada o tiene error en `knowledge/manifest.json`, repórtalo como no verificado localmente.
5. **Honestidad de ejecución:** Nunca reportes un script, validador o prueba como aprobado si no lo ejecutaste tras el último cambio y leíste su salida completa.

## 3. Reglas Anti-Slop (Alta Señal, Cero Relleno)

1. **Prohibido relleno textual:** Sin introducciones aduladoras, sin clichés promocionales (*robusto, integral, sin fisuras, revolucionario, de vanguardia*), ni resúmenes redundantes.
2. **Prohibido relleno técnico:** Sin abstracciones especulativas, wrappers innecesarios, comentarios obvios ni placeholders (`TODO`, `TBD`, `FIXME`, `Lorem ipsum`, `[COMPLETAR]`) en artefactos productivos.
3. **Progressive Disclosure:** Mantén `SKILL.md` conciso (`< 300` líneas) y delega el detalle normativo o técnico en `references/`.

## 4. Doble Modo Operativo y Playbooks (Contabilidad Gubernamental Jalisco)

- **Modo Auditoría Contable (`agents/auditor-contabilidad-jalisco.md`):** Solo lectura sobre contabilidad y código. Ejecuta `audit_grp.py` y entrega dictamen estructurado (`Control | Severidad | Partida/Cuenta | Monto/Diferencia | Evidencia | Fundamento | Acción correctiva`).
- **Modo Programador Contable (`agents/programador-contabilidad-jalisco.md`):** Diseño y código GRP armonizado. Exige aritmética `Decimal`/`NUMERIC(18,2)` (prohibido `float`), inmutabilidad de pólizas, máquina de estados de momentos contables, RBAC con segregación de funciones, bloqueo de periodos, arquitectura multi-ejercicio/multi-fondo, bitácora append-only y pruebas unitarias.
- **Playbooks por rol:** Adapta entradas y salidas al perfil (**Contador**, **Tesorero**, **Director de Obra**, **Desarrollador**).

## 5. Comandos Principales del Repositorio

- Validar estructura, anti-slop y esquemas: `python tests/validate_repo.py`
- Ejecutar suite de pruebas unitarias: `python -m unittest discover -s tests -v`
- Sincronizar banco normativo oficial: `python scripts/sync_normativa.py --all`
- Consultar banco normativo local (FTS5): `python scripts/query_normativa.py "<consulta>"`
- Auditar exportación GRP (12 controles): `python skills/contabilidad-gubernamental-jalisco/scripts/audit_grp.py --input <grp.json> [--params <params.json>] --format markdown`
- Exportar para las 8 plataformas IA: `python scripts/export_platforms.py --all`
- Crear nuevo Skill, Agente o Plugin: `python scripts/new_item.py <skill|agent|plugin> <nombre-kebab> --description "..."`
