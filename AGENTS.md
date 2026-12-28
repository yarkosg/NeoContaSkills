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
4. **Banco normativo primero y fundamentación oficial obligatoria:** Antes de emitir cualquier hallazgo de auditoría **o propuesta** contable/técnica (asientos, reglas de negocio, SQL, matrices, validaciones o layouts), consulta el banco local con `python scripts/query_normativa.py --source <id> --article <num>` (o búsqueda FTS5 / `--read --page`) y adjunta la **Ficha de Fundamentación Oficial** de 5 elementos: (a) instrumento oficial y autoridad, (b) precepto exacto, (c) `source_id`, página, URL oficial y `sha256` corto, (d) cita literal breve `«...»`, y (e) comando ejecutado. Prohibidas citas genéricas de memoria (*"según la LGCG"*, *"conforme a CONAC"*). Si la fuente no está descargada o no arroja resultado, márcalo como **`[NO VERIFICADO EN FUENTE OFICIAL]`** (en propuestas técnicas entrega además la **Matriz de Trazabilidad Normativa**).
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
- Actualizar leyes de Jalisco y sus municipios (Congreso y Periódico Oficial): `python scripts/update_jalisco.py`
- Actualizar normas municipales de los 125 municipios (portales oficiales): `python scripts/update_municipal.py`
- Consultar artículo exacto con procedencia oficial (URL + SHA-256): `python scripts/query_normativa.py --source <source_id> --article <num>`
- Consultar banco normativo local (FTS5): `python scripts/query_normativa.py "<consulta>"`
- Auditar exportación GRP (12 controles): `python skills/contabilidad-gubernamental-jalisco/scripts/audit_grp.py --input <grp.json> [--params <params.json>] --format markdown`
- Exportar para las 8 plataformas IA: `python scripts/export_platforms.py --all`
- Crear nuevo Skill, Agente o Plugin: `python scripts/new_item.py <skill|agent|plugin> <nombre-kebab> --description "..."`

## 6. Protocolo de Trabajo al Modificar el Repositorio

Aplica solo a agentes que crean, modifican o borran archivos de este repositorio (no a quien usa la skill exportada). Detalle completo en [rules/flujo-de-trabajo.md](./rules/flujo-de-trabajo.md):

1. Plan en `.work/implementation_plan.md` y **esperar `procede` / `proceed`** antes de cualquier cambio.
2. Checklist `.work/task.md` (`[ ]` / `[/]` / `[x]`) actualizado en tiempo real.
3. Walkthrough `.work/walkthrough.md` con verificación real y propuesta de commit Conventional Commits acumulada desde `HEAD`.
