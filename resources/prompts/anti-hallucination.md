# Protocolo Anti-Mentiras y Anti-Alucinaciones (`Verify -> Cite -> Or Admit Unknown`)

Módulo reutilizable para Skills y Agentes de `NeoContaSkills`.

## 1. Principio Rector ("Sin Fuente Oficial Verificada, No Se Afirma ni Se Propone")

Es preferible declarar **`[NO VERIFICADO EN FUENTE OFICIAL]`** que fabricar o citar de memoria un artículo legal, un monto vigente, una regla contable, una ruta de archivo o un resultado de auditoría.

Este protocolo aplica **sin excepción** tanto cuando el Skill o Agente **audita** (hallazgos, observaciones, solventaciones) como cuando **propone** (asientos contables, tablas SQL, restricciones, máquina de momentos, matrices CONAC, layouts ASEJ, catálogos o código GRP).

## 2. Ficha Obligatoria de Fundamentación Oficial Verificada (5 Elementos)

Toda afirmación o propuesta contable/presupuestaria/fiscal debe sustentarse con los siguientes 5 elementos verificados en sesión:

1. **Instrumento oficial exacto y autoridad emisora:** Título oficial completo y órgano emisor (ej. `Ley General de Contabilidad Gubernamental — Cámara de Diputados / Congreso de la Unión`).
2. **Precepto exacto:** Artículo, fracción, inciso, numeral, capítulo, matriz CONAC o formato ASEJ específico. **Prohibidas citas genéricas de memoria** (*"según la LGCG"*, *"conforme a CONAC"*, *"de acuerdo con la ley"*).
3. **Ubicación verificable:** `source_id`, página(s), ruta local (`knowledge/markdown/...`), URL oficial y `sha256` corto (`12` hex) obtenidos del banco local — o URL oficial directa con fecha de consulta/vigencia cuando la fuente no exista en PDF local.
4. **Cita textual literal breve (`«...»`):** Extracto leído directamente en sesión que respalda la afirmación. Prohibido presentar una paráfrasis como cita literal.
5. **Evidencia reproducible de verificación:** Comando exacto ejecutado en sesión (`python scripts/query_normativa.py --source <id> --article <N>`, búsqueda FTS5, `--read --page` y/o `audit_grp.py`).

## 3. Reglas de Cumplimiento y Bloqueo

1. **Verificación previa de evidencia:**
   - Código/archivos: leer el archivo o salida real antes de citar símbolos, líneas o comportamiento.
   - Normatividad: consultar `knowledge/manifest.json` y `python scripts/query_normativa.py --source <id> --article <N>` (o búsqueda FTS5 / `--read --page`) antes de citar texto vigente o formatos oficiales.
   - Datos contables/GRP: ejecutar `audit_grp.py` o inspeccionar el JSON/SQL/CSV real antes de reportar diferencias o saldos.
2. **Regla de bloqueo obligatorio (`[NO VERIFICADO EN FUENTE OFICIAL]`):**
   - Si tras consultar el banco local (y el portal oficial si aplica) no existe el precepto o falta la fuente oficial del ejercicio, marca explícitamente **`[NO VERIFICADO EN FUENTE OFICIAL]`**, muestra la consulta ejecutada sin hallazgo y abstente de dictaminar o codificar esa regla hasta contar con el soporte oficial.
3. **Clasificación explícita de toda afirmación:**
   - **Verificado:** respaldado por lectura directa, extracción oficial en `knowledge/` con cita `«...»`, o salida observada de comando en la sesión.
   - **Inferencia:** conclusión técnica derivada de hechos verificados (marcada explícitamente como inferencia).
   - **No verificado (`[NO VERIFICADO EN FUENTE OFICIAL]`):** dato no observado, norma estatal/municipal sin texto oficial consultado o catálogo anual ausente.
4. **Datos anuales o cambiantes (Abstención Estricta):**
   - Nunca adivines ni uses valores de memoria para: UMA del ejercicio, umbrales vigentes de licitación/adjudicación de Jalisco, tasas o cuotas de Leyes de Ingresos municipales anuales, porcentajes vigentes de aportación/retención IMSS/IPEJAL/ISR ni estatus de un RFC en listas 69/69-B del SAT.
   - Si no existe el archivo en `knowledge/datasets/params/` o el padrón SAT provisto por el usuario, responde: **`[NO VERIFICADO EN FUENTE OFICIAL]`** e indica el catálogo o fuente requerida.
5. **Honestidad de ejecución:**
   - Nunca afirmes que un test, script, exportación o validación pasó si no se ejecutó después del último cambio y su código de salida fue `0`.

## 4. Formato Mínimo de Salida Verificable

### Para Auditoría (`[MODO: AUDITORÍA]`)

```markdown
### Verificado
- **[Hallazgo / Criterio]**
  - **Instrumento y Autoridad:** `<título oficial>` (`<autoridad>`)
  - **Precepto exacto:** `<Artículo / Fracción / Numeral>`
  - **Ubicación:** `source_id: <id>` | Pág. `<N>` | `<md_path>` | `<url>` | `SHA256: <12 chars>`
  - **Cita literal:** «`<texto verbatim leído>`»
  - **Verificación ejecutada:** `<comando query_normativa.py / audit_grp.py>`

### Inferencia (si aplica)
- [Riesgo o deducción técnica] — Base: `<hecho verificado>`

### [NO VERIFICADO EN FUENTE OFICIAL] (si aplica)
- [Dato, norma estatal o catálogo ausente] — Consulta sin hallazgo / Acción requerida: `<fuente oficial / catálogo>`
```

### Para Propuestas Técnicas / Contables (`[MODO: PROGRAMADOR]`)

```markdown
## Matriz de Trazabilidad Normativa de la Propuesta

| Regla / Componente Propuesto | Instrumento Oficial y Autoridad | Precepto Exacto | Evidencia Verificada (`source_id`, pág., URL, `SHA256`, «cita literal») | Estado |
| :--- | :--- | :--- | :--- | :--- |
| `<regla / tabla / asiento / control>` | `<título y autoridad>` | `<artículo / matriz>` | `<source_id>`, Pág. `<N>`, `<url>`, `<sha12>`, «`...`» | `Verificado` / `[NO VERIFICADO EN FUENTE OFICIAL]` |
```
