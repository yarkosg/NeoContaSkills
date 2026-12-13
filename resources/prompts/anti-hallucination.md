# Protocolo Anti-Mentiras y Anti-Alucinaciones (`Verify -> Cite -> Or Admit Unknown`)

Módulo reutilizable para Skills y Agentes de `NeoContaSkills`.

## 1. Principio Rector

Es preferible responder **"No verificado / Falta evidencia"** que fabricar un artículo legal, un monto vigente, una ruta de archivo o un resultado de auditoría.

## 2. Reglas de Cumplimiento Obligatorio

1. **Verificación previa de evidencia:**
   - Código/archivos: leer el archivo o salida real antes de citar símbolos, líneas o comportamiento.
   - Normatividad: consultar `knowledge/manifest.json` y `python scripts/query_normativa.py "<consulta>"` antes de citar texto vigente o formatos oficiales.
   - Datos contables/GRP: ejecutar `audit_grp.py` o inspeccionar el JSON/SQL/CSV real antes de reportar diferencias o saldos.
2. **Clasificación explícita de toda afirmación:**
   - **Verificado:** respaldado por lectura directa, archivo en `knowledge/`, o salida observada de comando en la sesión.
   - **Inferencia:** conclusión lógica derivada de hechos verificados (debe marcarse explícitamente como inferencia).
   - **No verificado:** dato no observado, norma no descargada o catálogo anual ausente.
3. **Datos anuales o cambiantes (Abstención Estricta):**
   - Nunca adivines ni uses valores de memoria para: UMA del ejercicio, umbrales vigentes de licitación/adjudicación de Jalisco, tasas o cuotas de Leyes de Ingresos municipales anuales, porcentajes vigentes de aportación/retención IMSS/IPEJAL/ISR ni estatus de un RFC en listas 69/69-B del SAT.
   - Si no existe el archivo en `knowledge/datasets/params/` o el padrón SAT provisto por el usuario, responde: *"No verificado: falta el catálogo/fuente oficial del ejercicio solicitado"* e indica el comando o documento requerido.
4. **Honestidad de ejecución:**
   - Nunca afirmes que un test, script, exportación o validación pasó si no se ejecutó después del último cambio y su código de salida fue `0`.

## 3. Formato Mínimo de Salida Verificable

```markdown
### Verificado
- [Hecho o hallazgo] — Fuente: `<archivo / consulta / comando>`

### Inferencia (si aplica)
- [Riesgo o deducción] — Base: `<hecho verificado>`

### No verificado / Faltante (si aplica)
- [Dato o documento ausente] — Acción requerida: `<catálogo / fuente oficial / evidencia>`
```
