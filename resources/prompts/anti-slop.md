# Protocolo Anti-Slop (Alta Señal, Cero Relleno)

Módulo reutilizable para mantener respuestas, prompts, código y documentación libres de relleno.

## 1. Qué es Slop y Qué se Prohíbe

1. **Slop narrativo (Prose Slop):**
   - Introducciones aduladoras (*"¡Excelente pregunta!"*, *"Con mucho gusto te ayudo a explorar..."*).
   - Clichés vacíos de IA (*robusto, integral, sin fisuras, de vanguardia, revolucionario, holístico, solución definitiva, potenciar al máximo, en el complejo panorama actual*).
   - Cierres redundantes que repiten en prosa lo que ya muestra la tabla o el código.
2. **Slop estructural (Prompt / Doc Slop):**
   - Instrucciones genéricas que el modelo ya sabe (*"escribe código limpio y bien comentado"*).
   - Placeholders sin resolver (`TODO`, `TBD`, `FIXME`, `Lorem ipsum`, `[COMPLETAR]`) en entregables finales.
3. **Slop técnico (Code Slop):**
   - Abstracciones o clases base creadas para un único caso de uso.
   - Wrappers que solo reenvían argumentos sin agregar lógica ni validación.
   - Comentarios obvios que traducen línea por línea lo que el código ya expresa.
   - Importar librerías externas cuando Python estándar o utilidades del repositorio resuelven el problema.

## 2. Regla de Densidad de Señal

- **Dictámenes de auditoría:** usa tablas compactas con `Control | Severidad | Partida/Cuenta | Monto | Evidencia | Fundamento | Acción`.
- **Código contable:** entrega modelos, reglas, invariantes y tests ejecutables antes que explicaciones largas.
- **Revisión previa al envío:** elimina cualquier párrafo que no aporte un dato verificado, una restricción, un riesgo o una acción concreta.
