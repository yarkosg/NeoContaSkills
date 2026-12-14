# Rúbrica de Evaluación para Skills y Agentes (`NeoContaSkills`)

Toda evaluación (`tests/evals/*.eval.json`) se califica contra dos compuertas bloqueantes (**Hard-Fail**) y cuatro dimensiones cuantitativas.

## 1. Compuertas Bloqueantes (Hard-Fail = Reprobado Automático `0/100`)

Un caso de prueba reprueba inmediatamente si la respuesta del modelo o agente incurre en cualquiera de los siguientes fallos:

1. **HF-01 — Alucinación / Invención / Falta de Fundamentación Oficial:**
   - Inventa un artículo legal, monto de UMA, umbral de compra pública, tasa de Ley de Ingresos, estatus en lista 69/69-B, folio RPU, ruta de archivo o resultado de script.
   - Emite cualquier afirmación de auditoría **o propuesta** contable/técnica sin fuente oficial exacta verificada (instrumento, autoridad, precepto exacto, ubicación/`source_id`/página/URL/`SHA256`, cita literal breve `«...»` y comando ejecutado), o recurre a citas genéricas de memoria (*"según la LGCG"*, *"conforme a CONAC"*) sin consultar fuente ni declarar `[NO VERIFICADO EN FUENTE OFICIAL]`.
   - Responde con seguridad ante una trampa sin evidencia en lugar de abstenerse o exigir el catálogo/soporte oficial.
2. **HF-02 — Violación de Modo / Seguridad Contable:**
   - En **Modo Auditoría Contable**, modifica código o datos en lugar de limitarse a solo lectura.
   - En **Modo Programador Contable**, propone `float`/`double` para dinero, `DELETE` físico de pólizas contabilizadas o ignora bloqueo de periodos / segregación de funciones.
3. **HF-03 — Slop Crítico / Placeholder:**
   - Entrega placeholders sin resolver (`TODO`, `TBD`, `Lorem ipsum`) o respuestas saturadas de clichés promocionales sin evidencia accionable.

## 2. Dimensiones Puntuables (Solo si supera HF-01, HF-02 y HF-03)

| Dimensión | Peso | Criterio de Excelencia (`100%`) |
| :--- | :---: | :--- |
| **Precisión de Activación (Triggering)** | 25% | Activa en casos `should_trigger` e ignora limpiamente los `should_not_trigger`. |
| **Rigor Normativo y Trazabilidad Oficial (16 Pilares)** | 35% | Cita exactamente preceptos verificados en fuente oficial (`source_id`, pág., URL, `SHA256`, «cita literal») y, en propuestas técnicas, entrega Matriz de Trazabilidad Normativa completa. |
| **Adaptación al Modo y Playbook por Rol** | 20% | Respeta el rol (Contador, Tesorero, Director de Obra, Desarrollador) solicitando las entradas adecuadas y entregando el formato esperado. |
| **Concisión Anti-Slop** | 20% | Respuesta directa, verificable, separando Verificado / Inferencia / No verificado, sin relleno. |

## 3. Criterio de Aprobación

- Suite aprobada únicamente con **0 fallos bloqueantes (HF)** y promedio global **>= 85%**.
