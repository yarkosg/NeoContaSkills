# Pilares 15 y 16 — Responsabilidades Administrativas, Defensa ASEJ e Interoperabilidad

## 1. Pilar 15 — Responsabilidades Administrativas y Defensa ante Auditorías

### 1.1 Marco Sancionador (LGRA y Jalisco)
- **Ley General de Responsabilidades Administrativas (LGRA)** y **Ley de Responsabilidades Políticas y Administrativas del Estado de Jalisco**:
  - **Faltas no graves:** Omisiones de control interno, incumplimiento de plazos de entrega o errores administrativos sin daño patrimonial doloso (investigación y sanción por Órgano Interno de Control / Contraloría).
  - **Faltas graves:** **Desvío de recursos públicos**, **peculado**, **abuso de funciones**, **cohecho**, **encubrimiento** y **contratación indebida** (investigadas por ASEJ/OIC y resueltas por el Tribunal de Justicia Administrativa del Estado de Jalisco).

### 1.2 Flujo de Gestión y Solventación de Pliegos de Observaciones (ASEJ)
1. **Recepción y clasificación del pliego / informe:** Separar observaciones administrativas/control interno de observaciones con probable daño patrimonial.
2. **Etapa de aclaración y solventación:** Integrar expediente certificado con CFDI XML/PDF, pólizas, transferencias SPEI, contratos, bitácoras, estimaciones, resguardos, actas de comité o dictámenes técnicos dentro del plazo legal improrrogable.
3. **Reintegros preventivos:** Cuando exista erogación improcedente o remanente no ejercido de fondo etiquetado, gestionar el reintegro (capital + rendimientos/productos financieros aplicables) antes del vencimiento para acreditar reparación/solventación.
4. **Seguimiento de informes individuales de auditoría:** Registrar cada observación solventada vs no solventada y sus promociones de responsabilidad (PRAS) o denuncias.

## 2. Pilar 16 — Interoperabilidad Técnica, Resguardo Digital y Seguridad

### 2.1 Conservación Documental Obligatoria (Art. 42 y 43 LGCG)
- Toda la documentación **comprobatoria** (CFDI XML/PDF, recibos fiscales, pólizas bancarias) y **justificativa** (contratos, actas, bitácoras, resguardos, padrones) debe conservarse organizada y disponible durante el periodo de guarda de **6 años** que fijan las Disposiciones Generales para el Archivo Contable Gubernamental de CONAC (DOF 11/12/2023, numeral IV, `conac-nor-01-12-002`), contado a partir del año siguiente al cierre del ejercicio en que se generó. Excepciones del mismo numeral: la documentación de inmuebles y de bienes muebles e intangibles se conserva hasta su baja; la aportada en procedimientos, denuncias u observaciones pendientes cuenta su plazo desde que queda firme la resolución o se solventa la observación; las cuentas por cobrar o por pagar siguen la normativa del acto que les da origen. Para efectos fiscales, el CFF art. 30 fija por separado cinco años.

### 2.2 Firma Electrónica y Sellos Digitales
- **e.firma (FIEL) del Tesorero / Director Administrativo / Contador:** Uso en autorizaciones críticas de cierres mensuales, cuenta pública, entrega-recepción y sellado de reportes ante ASEJ/SAT.
- **Certificados de Sello Digital (CSD) y PAC:** Resguardo seguro de llaves privadas y timbrado oportuno de CFDI 4.0 de ingresos y CFDI de Nómina 1.2 con validación de integridad XML.

### 2.3 Arquitectura Multi-Ejercicio y Multi-Fondo
- Un sistema GRP en Jalisco opera frecuentemente **dos ejercicios abiertos al mismo tiempo** (ej. cierre y ajustes de diciembre del ejercicio `N` durante enero–marzo de `N+1` mientras ya opera el ejercicio `N+1`).
- Todo registro, catálogo, cuenta bancaria y póliza debe aislarse estrictamente por clave compuesta `(ente_id, ejercicio_fiscal, fondo_id)` para impedir traspasos involuntarios de saldos o contaminación de clasificadores entre años.
