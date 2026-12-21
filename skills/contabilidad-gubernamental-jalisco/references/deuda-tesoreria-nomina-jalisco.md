# Pilares 5, 6 y 7 — Deuda Pública, Tesorería y Nómina (Jalisco)

## 1. Pilar 5 — Deuda Pública, Obligaciones Financieras y Contingencias

### 1.1 Registro Contable de Financiamientos y APP
- **Créditos, líneas de crédito y arrendamientos financieros:** Reconocimiento del pasivo a largo/corto plazo (porción circulante traspasada al cierre de ejercicio), registro separado de **amortización de capital** (disminución de pasivo + Tipo de Gasto `3`) vs **intereses/comisiones** (gasto financiero `5.4` + Tipo de Gasto `1`).
- **Asociaciones Público-Privadas (APP):** Contabilizar compromisos de pago por inversión y operación diferenciando componente de inversión/obligación financiera y servicio conforme a guías CONAC y Formatos LDF-2 y LDF-3.

### 1.2 Registro Público Único (RPU) y Congreso de Jalisco
- Toda obligación o financiamiento contratado debe contar con **autorización previa del Congreso del Estado de Jalisco** (y Cabildo/Órgano de Gobierno cuando aplique), **inscripción en el Registro Público Único (RPU)** ante la SHCP y trazabilidad contra ingresos afectados/participaciones en garantía.
- **Deuda de corto plazo (LDF):** Límite respecto a ingresos totales, contratación únicamente para liquidez y liquidación total al menos 3 meses antes de concluir el periodo de gobierno.

### 1.3 Cuentas de Orden por Juicios y Contingencias
- Demandas laborales, fiscales, administrativas o civiles en trámite se registran en **cuentas de orden (`7.x`)** con actualización semestral/anual junto a la Dirección Jurídica.
- Cuando exista sentencia firme/laudo ejecutoriado con obligación exigible, se reconoce el pasivo real en balance (`2.x`) y su afectación presupuestal/patrimonial.

## 2. Pilar 6 — Tesorería, Conciliación Bancaria y Efectivo

### 2.1 Conciliación Contable-Bancaria Mensual
- Debe elaborarse mensualmente por cada cuenta bancaria y firmarse por Tesorero/Contador:
  `Saldo Contable + Cheques en Tránsito - Depósitos No Identificados - Comisiones Bancarias No Registradas + Rendimientos No Registrados = Saldo Estado de Cuenta`.
- **Cheques en tránsito / caducos:** Investigar antigüedad > plazo de caducidad bancaria (el plazo es parámetro anual `cheque_caducidad_dias` en `knowledge/datasets/params/`; sin fuente oficial cargada, `[NO VERIFICADO EN FUENTE OFICIAL]`); si no fueron cobrados o prescribieron, cancelar contablemente conforme a póliza documentada y reintegrar el recurso a disponibilidad o pasivo según corresponda.
- **Depósitos no identificados:** Mantener subcuenta de control transitorio y depurar en <= 30 días mediante aclaración bancaria; prohibido dejarlos acumulados hasta el cierre anual.
- **Comisiones y rendimientos:** Contabilizar en el mes en que ocurren; en cuentas Ramo 33, los rendimientos siguen estrictamente el destino o reintegro del fondo.

### 2.2 Fondos Revolventes y Cajas Chicas
- Monto máximo autorizado por acuerdo administrativo/tesorería, prohibición de **fraccionamiento de compras** para evadir cotizaciones o límites de efectivo, comprobación mediante CFDI 4.0 a nombre del ente (con excepciones menores reguladas), **arqueos sorpresivos** firmados y liquidación total antes del cierre del ejercicio.

### 2.3 Reintegros y Devoluciones
- **Devolución de ingresos cobrados en exceso o improcedentes:** Reversa/disminución de ingreso o afectación presupuestal/contable documentada con resolución administrativa o fiscal y transferencia a cuenta bancaria verificada del contribuyente.
- **Reintegros por economías o recursos federales no devengados:** Registro presupuestario/contable del reintegro a TESOFE o Tesorería Estatal/Fideicomiso dentro de los plazos de LDF Art. 17, conservando línea de captura y comprobante SPEI.

## 3. Pilar 7 — Nómina, Seguridad Social y Relaciones Laborales

### 3.1 Retenciones y Aportaciones Patronales
- Conciliación mensual de nómina timbrada (CFDI) contra enteros y cédulas de determinación ante:
  - **IMSS** e **INFONAVIT** (cuando el ente cotiza en régimen de seguridad social federal).
  - **ISSSTE** (según convenio aplicable).
  - **IPEJAL (Instituto de Pensiones del Estado de Jalisco):** Altamente crítico en municipios, OPDs y entes estatales de Jalisco; validar base salarial de cotización, retención al trabajador, aportación patronal y enteros oportunos (sin omitir registros de adeudos/pasivos por cuotas retenidas no enteradas, observación grave frecuente de ASEJ).
  - **Impuesto Sobre Nóminas (estatal):** Determinación y entero ante la Secretaría de la Hacienda Pública de Jalisco sobre base gravable aplicable.
- *Regla anti-alucinación:* Los porcentajes de cuotas IPEJAL, IMSS o tarifas locales se toman del tabulador vigente cargado en `knowledge/datasets/params/`; nunca se improvisan.

### 3.2 Finiquitos, Laudos y Prestaciones
- Provisión/registro devengado de **aguinaldo**, **prima vacacional**, liquidaciones e indemnizaciones conforme a la Ley para los Servidores Públicos del Estado de Jalisco y sus Municipios.
- Pagos derivados de **laudos laborales** exigen copia certificada del laudo/convenio ratificado ante tribunal laboral, cálculo desglosado, retención de ISR aplicable y verificación de suficiencia presupuestal (partida de sentencias y resoluciones por autoridad competente).
