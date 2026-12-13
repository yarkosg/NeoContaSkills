# Pilar 1 — Marco Normativo Federal (LGCG, CONAC, LDF y LCF)

## 1. Ley General de Contabilidad Gubernamental (LGCG)

Principios obligatorios en todos los entes públicos (federación, estados, municipios, OPDs, fideicomisos):
- **Registro en tiempo real:** Cada evento presupuestario y patrimonial se registra cuando ocurre sin rezagos manuales.
- **Base acumulativa (devengado):** Ingresos y gastos se reconocen al momento en que nace el derecho de cobro o la obligación de pago, con independencia del flujo de efectivo.
- **Dualidad económica e integración automática:** Todo hecho presupuestal con impacto patrimonial genera simultáneamente su póliza contable mediante matrices de conversión.
- **Cuenta Pública:** Emisión anual consolidada con estados contables, presupuestarios, programáticos y notas exigibles (Art. 46–55 LGCG).

## 2. Acuerdos y Manual de Contabilidad Gubernamental (CONAC)

### 2.1 Plan de Cuentas (5 Niveles)
1. **Género** (1 dígito): `1` Activo, `2` Pasivo, `3` Hacienda Pública/Patrimonio, `4` Ingresos y Otros Beneficios, `5` Gastos y Otras Pérdidas, `6` Cuentas de Cierre Contable, `7` Cuentas de Orden Contables, `8` Cuentas de Orden Presupuestarias, `9` Cuentas de Cierre Presupuestario.
2. **Grupo** (2 dígitos), **3. Rubro** (3 dígitos), **4. Cuenta** (4 dígitos), **5. Subcuenta** (nivel analítico del ente manteniendo armonización hasta el 4.º nivel CONAC).

### 2.2 Clasificadores Presupuestarios Obligatorios
1. **CRI** — Clasificador por Rubros de Ingresos.
2. **COG** — Clasificador por Objeto del Gasto (capítulo, concepto, partida genérica, partida específica).
3. **Administrativo** — Unidad responsable / dependencia ejecutora.
4. **Funcional del Gasto** — Finalidad, función y subfunción.
5. **Tipo de Gasto** — `1` Corriente, `2` Capital, `3` Amortización de deuda y disminución de pasivos, `4` Pensiones y jubilaciones, `5` Participaciones.
6. **Fuentes de Financiamiento** — Recursos fiscales/propios, participaciones (Ramo 28), aportaciones (Ramo 33), transferencias, deuda, convenios.
7. **Geográfico** — Entidad federativa y municipio/región de impacto.

### 2.3 Momentos Contables y Secuencia Estricta
- **Ingresos (4 etapas):** `Estimado` -> `Modificado` -> `Devengado` -> `Recaudado`.
  - Regla: En ingresos de ventanilla/liquidación inmediata, Devengado y Recaudado pueden registrarse simultáneamente conforme a guías CONAC; nunca debe existir Recaudado sin Devengado reconocido.
- **Egresos (6 etapas):** `Aprobado` -> `Modificado` -> `Comprometido` -> `Devengado` -> `Ejercido` -> `Pagado`.
  - Invariante de auditoría: `Pagado <= Ejercido <= Devengado <= Comprometido <= Modificado`. Ninguna etapa puede saltarse ni exceder la inmediata anterior.

### 2.4 Matrices de Conversión (Anexo I del Manual CONAC)
- **A-1 Ingresos Devengados:** Vincula `CRI` -> abono a cuenta de ingresos (`4.x`) con cargo a `Cuentas por Cobrar` (`1.1.2.x`).
- **A-2 Ingresos Recaudados:** Vincula `CRI` + cuenta bancaria -> cargo a `Bancos/Efectivo` (`1.1.1.x`) y abono a `Cuentas por Cobrar` (`1.1.2.x`).
- **B-1 Gastos Devengados:** Vincula `COG + Tipo de Gasto` -> cargo a `Gasto` (`5.x`) o `Activo/Obra en Proceso` (`1.2.x`) y abono a `Cuentas por Pagar` (`2.1.1.x`).
- **B-2 Gastos Pagados:** Vincula `COG + Fuente + Banco` -> cargo a `Cuentas por Pagar` (`2.1.1.x`) y abono a `Bancos` (`1.1.1.2`).

### 2.5 Guías Contabilizadoras Críticas
Obra pública (por contrato vs administración directa y traspaso de `1.2.3.5/6` al activo definitivo tras entrega-recepción), bienes muebles/inmuebles, deuda pública, inventarios/almacén (`1.1.5`), depreciación/amortización (`5.5.1` vs `1.2.6`) y fideicomisos públicos.

## 3. Ley de Disciplina Financiera (LDF)

- **Regla de balance:** Balance Presupuestario y Balance Presupuestario de Recursos Disponibles sostenibles (salvo excepciones de inversión productiva/desastres autorizadas).
- **Techo de servicios personales:** Límite anual de crecimiento del capítulo 1000 en presupuesto y cuenta pública (tope constitucional/LDF contra inflación o crecimiento real según regla aplicable).
- **Techo de deuda y obligaciones:** Sistema de Alertas de la SHCP y límites de financiamiento neto / corto plazo (liquidación >= 3 meses antes del término de administración).
- **Formatos LDF 1 al 7:** Estado de Situación Financiera Detallado (LDF-1), Informe Analítico de la Deuda Pública (LDF-2), Informe Analítico de Obligaciones Diferentes de Financiamiento (LDF-3), Balance Presupuestario (LDF-4), Estado Analítico de Ingresos Detallado (LDF-5), Estado Analítico del Ejercicio del Presupuesto de Egresos Detallado (LDF-6a/6b) y Proyecciones/Resultados de Finanzas Públicas (LDF-7).

## 4. Ley de Coordinación Fiscal (LCF)

- **Ramo 28 (Participaciones Federales):** Recursos de libre disposición; se sujetan a presupuesto local y control interno.
- **Ramo 33 (Aportaciones Federales — FAIS y FORTAMUN):** Recursos **etiquetados**. Exigen:
  1. **Cuentas bancarias productivas específicas por fondo y ejercicio** (prohibido mezclar con gasto corriente o Ramo 28).
  2. Registro, comprobación y aplicación conforme al destino específico del fondo (o **reintegro a TESOFE** de recursos no comprometidos/no devengados y sus rendimientos financieros dentro de los plazos del Art. 17 LDF / LCF).

## 5. Vigencia Verificada en Banco Local (`knowledge/`)

- **LGCG:** última reforma DOF `14/05/2026` (`lgcg` / `conac-nor-01-17-001`).
- **LDFEFM:** última reforma DOF `10/05/2022` (`ldfefm`) y Criterios LDF `CLDF_01_01_001.pdf` (DOF `10/12/2025`).
- **CONAC (`conac.gob.mx/es/CONAC/Normatividad_Vigente`):** catálogo completo de **79 documentos oficiales** (`77 NOR_*.pdf` + `CLDF_01_01_001.pdf` + `Manual_MIF_Municipal.pdf`), incluyendo reformas publicadas el **`08/12/2026`** en `NOR_01_18_001.pdf` (Manual CG), `NOR_01_01_006.pdf` (Antecedentes), `NOR_01_01_004.pdf` (Cap. I) y `NOR_01_07_001.pdf` (Matrices de Conversión). Cada PDF cuenta con transcripción 1:1 en `knowledge/markdown/`.
