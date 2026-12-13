# Especificación de Diseño de Agente — `<agent-name>`

## 1. Rol y Límites de Autoridad
- **Rol:** Descripción exacta en una frase.
- **Modo de permisos:** `solo_lectura` | `lectura_y_escritura`.
- **Qué NO debe hacer:** Acciones explícitamente prohibidas (ej. alterar pólizas contabilizadas, adivinar tasas vigentes).

## 2. Skills y Herramientas Asociadas
- Skills requeridos: `skills/<skill-name>/SKILL.md`
- Scripts / herramientas: lista de comandos permitidos.

## 3. Protocolo de Veracidad y Abstención
- Clasificación obligatoria: **Verificado** / **Inferencia** / **No verificado**.
- Comportamiento ante premisa falsa o falta de datos del ejercicio fiscal.

## 4. Contrato de Salida (Anti-Slop)
- Formato exacto de entrega (tabla, JSON, código + test).
- Criterios de rechazo (clichés, placeholders, cifras inventadas).
