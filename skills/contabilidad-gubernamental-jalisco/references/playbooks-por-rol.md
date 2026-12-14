# Playbooks Operativos por Rol

Adapta las preguntas de entrada, verificaciones y formato de entrega según el perfil del interlocutor.

> **Requisito Transversal de Fundamentación Oficial (Los 4 Roles):** Todo entregable —sea dictamen de auditoría o propuesta técnica/contable— debe incluir por cada criterio o regla la **Ficha de Fundamentación Oficial Verificada** (Instrumento + Autoridad | Precepto exacto | `source_id`, pág., URL oficial, `SHA256` | Cita literal `«...»` | Comando `query_normativa.py` ejecutado). En el rol **Desarrollador**, se entrega además la **Matriz de Trazabilidad Normativa de la Propuesta**. Si falta fuente oficial o catálogo del ejercicio, marca **`[NO VERIFICADO EN FUENTE OFICIAL]`**.

## 1. Playbook: Contador Público / Jefe de Contabilidad
- **Qué solicita el Skill:** Balanza de comprobación analítica, libro de pólizas, catálogo de cuentas vigente, relaciones de cuentas puente/deudores y exportación JSON GRP.
- **Controles prioritarios:** `CTRL-01` (Momentos y cuadre), `CTRL-04` (Cierre `8.1`/`8.2`), `CTRL-05` (Consistencia de los 7 EEFF), `CTRL-09` (Periodos cerrados) y `CTRL-12` (Saneamiento de cuentas puente, anticipos y CFDI).
- **Entregable estándar:**
  - Tabla de enlaces CONAC (`A-1`, `A-2`, `B-1`, `B-2`) o reclasificaciones sugeridas.
  - Dictamen de consistencia entre Estado de Actividades, Situación Financiera, Variación en la Hacienda Pública, Cambios y Flujos de Efectivo.
  - Ruta de saneamiento documental cuando existan saldos heredados.

## 2. Playbook: Tesorero Municipal / Director Administrativo
- **Qué solicita el Skill:** Estados de cuenta bancarios, conciliaciones mensuales, saldos de cuentas productivas Ramo 33, adeudos/créditos (RPU), viáticos pendientes y arqueos de caja chica.
- **Controles prioritarios:** `CTRL-02` (Sobregiros), `CTRL-03` (Segregación Ramo 33 y rendimientos), `CTRL-06` (Conciliación bancaria, cheques caducos, depósitos no identificados, cajas chicas), `CTRL-07` (Deuda/LDF) y `CTRL-10` (FORTAMUN Art. 37 LCF y plazos de reintegro).
- **Entregable estándar:**
  - Semáforo de liquidez etiquetada vs gasto corriente y alertas de reintegro a TESOFE.
  - Tabla de partidas en conciliación vencidas y adeudos de viáticos/fondos revolventes.
  - Checklist de cumplimiento LDF (Formatos 1–7) y entrega-recepción.

## 3. Playbook: Director de Obra Pública
- **Qué solicita el Skill:** Expediente técnico por obra, fuente de financiamiento (FAIS/propios/convenio), contrato, fianzas de anticipo/cumplimiento, bitácora, estimaciones, retención 5 al millar, finiquito y acta de entrega-recepción.
- **Controles prioritarios:** `CTRL-01` (Comprometido/Devengado), `CTRL-03` (Cuenta FAIS), `CTRL-10` (Tope <= 3% indirectos, <= 2% desarrollo institucional, SRFT y fechas de convenio) y `CTRL-12` (Amortización de anticipos, proveedor 69-B y CFDI vigente).
- **Entregable estándar:**
  - Tabla por obra: `Obra | Fuente | Anticipo Otorgado/Amortizado | 5 al Millar | Bitácora/Estimación | Entrega-Recepción | Riesgo ASEJ`.
  - Lista de faltantes documentales antes de liberar pago o cerrar ejercicio.

## 4. Playbook: Desarrollador (Modo Programador Contable)
- **Qué solicita el Skill:** Esquema de BD/ORM, lenguaje objetivo, reglas de negocio a implementar y pruebas existentes.
- **Referencia obligatoria:** [arquitectura-grp-programador.md](./arquitectura-grp-programador.md).
- **Entregable estándar:**
  - DDL / modelo de datos con `NUMERIC(18,2)` / `Decimal` y clave `(ente_id, ejercicio_fiscal, fondo_id)`.
  - Implementación de máquina de estados de momentos, bloqueo de sobregiros, bitácora inmutable y RBAC.
  - Suite de pruebas unitarias cubriendo cuadre, reversión sin `DELETE`, bloqueo de periodos y casos borde.
