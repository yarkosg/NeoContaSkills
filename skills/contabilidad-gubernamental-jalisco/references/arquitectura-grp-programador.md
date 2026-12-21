# Modo Programador Contable — Arquitectura e Invariantes de Software GRP (Jalisco / CONAC)

Reglas obligatorias al diseñar, programar, migrar o probar un sistema de Contabilidad Gubernamental (GRP).

## 1. Invariantes Contables y Financieras (No Negociables)

1. **Aritmética decimal exacta:**
   - Prohibido `float`, `double` o `BINARY_FLOAT` en importes, porcentajes o tasas.
   - Usar `decimal.Decimal` (Python), `decimal` (C#), `BigDecimal` (Java) o `NUMERIC(18,2)` / `DECIMAL(18,4)` (SQL).
2. **Partida doble atómica e inmutabilidad:**
   - Toda póliza contabilizada valida `SUM(debe) == SUM(haber)` dentro de la misma transacción ACID.
   - Prohibido `DELETE` físico o `UPDATE` destructivo sobre pólizas contabilizadas o periodos cerrados. Las correcciones se registran mediante **póliza de reversión/cancelación** enlazada por `poliza_origen_id`.
3. **Máquina de estados de Momentos Contables:**
   - Egresos: validar en backend `0 <= pagado <= ejercido <= devengado <= comprometido <= modificado` por partida `(ejercicio, fuente_id, cog_id)`.
   - Bloquear transaccionalmente cualquier compromiso o devengo que exceda el saldo disponible (evitando condiciones de carrera con `SELECT ... FOR UPDATE` o restricción serializable).
4. **Motor declarativo de Matrices de Conversión (`A-1`, `A-2`, `B-1`, `B-2`):**
   - Implementar tabla de reglas versionada por ejercicio `(evento_presupuestal, tipo_gasto, cri_o_cog_patron) -> (cuenta_cargo, cuenta_abono)` en lugar de `if/elif` dispersos en controladores.

## 2. Arquitectura Multi-Ejercicio, Multi-Fondo y Catálogos Dinámicos

1. **Aislamiento `(ente_id, ejercicio_fiscal, fondo_id)`:**
   - Permite operar simultáneamente el cierre del ejercicio `N` y la apertura/operación de enero del ejercicio `N+1` sin cruzar saldos, pólizas ni catálogos.
   - Toda póliza valida `YEAR(fecha_poliza) == ejercicio_fiscal` del libro contable donde se registra.
2. **Bloqueo de periodos:**
   - Tabla `periodos_contables(ente_id, ejercicio_fiscal, mes, estado)` con estados `ABIERTO | PRE_CIERRE | CERRADO | DICTAMINADO`.
   - Toda inserción contable consulta el estado del periodo dentro de la transacción antes de asignar folio.
3. **Versionado anual de catálogos y parámetros dinámicos:**
   - Plan de Cuentas CONAC, COG, CRI, UMAs, topes de adjudicación de compras, tarifas de Leyes de Ingresos, tabuladores ISR/IMSS/IPEJAL y lista 69-B viven en tablas/JSON parametrizados por vigencia (`vigente_desde`, `vigente_hasta`), nunca hardcodeados en el código fuente.

## 3. Control Interno, Fiscal, Almacén y Resguardo Digital

- **RBAC y Segregación de Funciones:** Impedir que un mismo `usuario_id` firme dos etapas incompatibles de una misma transacción (`solicita_compromete`, `valida_recepcion`, `autoriza_pago`, `registra_concilia`).
- **Bitácora inmutable (Append-Only):** Registrar `usuario_id`, `rol`, `timestamp_utc`, `accion`, `entidad`, `registro_id`, `payload_antes`, `payload_despues` y hash de integridad sin permisos `UPDATE/DELETE` para el usuario aplicacional.
- **Almacenes (`1.1.5`):** Kárdex con método explícito (`COSTO_PROMEDIO` o `PEPS`), bloqueo de existencias negativas y conciliación automática contra cuenta contable `1.1.5`.
- **Resguardo Digital (Art. 42–43 LGCG) y Firma Electrónica:**
  - Almacenar UUID, XML CFDI 4.0, PDF y justificantes con cálculo de hash `SHA-256`, bandera de retención mínima leída de `retencion_archivo_min_anios` (6 años de guarda contable según las Disposiciones Generales para el Archivo Contable Gubernamental de CONAC, DOF 11/12/2023, `conac-nor-01-12-002`; bloqueando borrado si existe auditoría o deuda vigente) y registro de sello/firma `e.firma` (FIEL) en cortes de cierre y autorización de pólizas críticas.
- **Migraciones sin pérdida de datos:** Cero `DROP TABLE` / `DROP COLUMN` sobre datos operativos; migraciones incrementales, transaccionales e idempotentes.

## 4. Pruebas Obligatorias por Cada Módulo Contable

Todo cambio programado debe incluir pruebas unitarias de:
1. Cuadre de partida doble y rechazo de póliza descuadrada.
2. Rechazo de sobregiro presupuestal y rechazo de salto de momento contable.
3. Rechazo de modificación/eliminación en periodo `CERRADO`/`DICTAMINADO` y rechazo de póliza con ejercicio cruzado.
4. Segregación de funciones (mismo usuario en dos roles rechazado).
5. Precisión de centavos (`Decimal`) en amortización de anticipos, retención del 5 al millar, depreciación CONAC y valuación PEPS/Costo Promedio.
