# Pilar 2 — Marco Normativo y Fiscalización Local (Jalisco y ASEJ)

## 1. Fiscalización Superior y Auditoría Superior del Estado de Jalisco (ASEJ)

- **Marco rector:** Ley de Fiscalización Superior y Rendición de Cuentas del Estado de Jalisco y sus Municipios.
- **Entregas obligatorias ante Congreso del Estado / ASEJ:**
  - Informes de Avance de Gestión Financiera (mensuales/semestrales según calendario vigente emitido por ASEJ).
  - Cuenta Pública anual consolidada (formato impreso/firmado y entrega electrónica en plataforma **SIEA**).
- **Lineamientos Técnicos de Cuenta Pública (ASEJ):**
  - Exigen balanzas de comprobación analíticas a nivel subcuenta, auxiliares contables y presupuestales, estados financieros armonizados, conciliaciones bancarias, relaciones analíticas de deuda, activos y obra pública en estructuras electrónicas homologadas (XML/CSV/TXT según versión vigente del ejercicio publicada en `asej.gob.mx`).
  - *Nota anti-alucinación:* Verifica siempre la versión del layout anual en `knowledge/` o `asej.gob.mx` antes de generar columnas o nombres de archivo exactos.

### Observaciones Recurrentes de la ASEJ en Municipios y OPDs
1. Erogaciones sin soporte documental **comprobatorio** (CFDI XML/PDF válido) ni **justificativo** (contrato, orden de compra, evidencia fotográfica, bitácora, acta de entrega-recepción, lista de asistencia/padrón).
2. Obra pública sin bitácora convencional o electrónica, sin estimaciones autorizadas o sin retención/entero del **5 al millar**.
3. Bienes muebles e inmuebles sin número de inventario, sin resguardo firmado o sin conciliación físico-contable.
4. Saldos antiguos sin depurar en cuentas por cobrar (deudores diversos, anticipos) o cuentas por pagar/puente heredadas de administraciones anteriores.
5. Pagos en efectivo o transferencias desde cuentas etiquetadas (FAIS/FORTAMUN) hacia conceptos no autorizados o cuentas concentradoras.

## 2. Normativa Estatal Complementaria de Jalisco

### 2.1 Hacienda Municipal y Presupuesto
- **Ley de Hacienda Municipal del Estado de Jalisco** y **Leyes de Ingresos Municipales anuales:** Regulan cuotas, tarifas, bases gravables y tasas de predial, transmisiones patrimoniales, derechos de agua/alcantarillado, licencias de giro/construcción, productos y aprovechamientos.
  - *Regla de veracidad:* Cada municipio y cada ejercicio tiene su propia Ley de Ingresos aprobada por el Congreso de Jalisco. Prohibido asumir tasas sin consultar la Ley de Ingresos vigente del municipio y ejercicio. Las leyes de ingresos de los 125 municipios y las tablas catastrales de 123, las normas municipales de los 125 municipios (32 tipos; 108 con al menos una norma) y las normas estatales de agua y catastro están en [municipios-jalisco.md](./municipios-jalisco.md).
- **Ley del Presupuesto, Contabilidad y Gasto Público del Estado de Jalisco:** Rige programación, presupuestación, ejercicio, adecuaciones, disciplina financiera y cierre presupuestal en el ámbito estatal y supletorio municipal.

### 2.2 Obra Pública en Jalisco
- **Ley de Obra Pública del Estado de Jalisco y sus Municipios:**
  - Control de **anticipos** (otorgamiento contra fianza y amortización proporcional en cada estimación).
  - **Estimaciones** de avance físico-financiero validadas por residencia/supervisión y bitácora.
  - **Retención del 5 al millar** (derechos de vigilancia, inspección y control) y su entero oportuno conforme a la ley/convenio aplicable.
  - **Finiquito** (cierre administrativo y contable de saldos) y **acta de entrega-recepción** para capitalizar la obra en proceso hacia bien público o inmueble definitivo.

### 2.3 Compras Gubernamentales, Enajenaciones y Contratación de Servicios
- **Ley de Compras Gubernamentales, Enajenaciones y Contratación de Servicios del Estado de Jalisco y sus Municipios:**
  - Modalidades de contratación según umbrales anuales en UMA o presupuesto autorizado: **Adjudicación directa**, **Invitación a cuando menos tres proveedores** y **Licitación pública**.
  - Exige actas del **Comité de Adquisiciones**, dictámenes de excepción debidamente fundados, investigación de mercado, suficiencia presupuestal previa al Comprometido, contrato y fianzas de cumplimiento/vicios ocultos.
  - *Regla de veracidad:* Los montos límite de cada modalidad dependen del valor vigente de la UMA y del Presupuesto de Egresos aplicable; deben leerse del catálogo dinámico en `knowledge/datasets/params/` y jamás adivinarse.

## 3. Instrumentos Oficiales Vigentes Verificados de ASEJ (`asej.gob.mx`)

El catálogo `knowledge/sources.json` integra los **8 documentos oficiales verificados de la ASEJ** (con copia local, hash `SHA-256` y ficha/transcripción Markdown):
1. `Formato_Presupuesto_Egresos_2026_ASEJ_v4.xlsx` (Plantilla oficial Presupuesto Municipal 2026 v4).
2. `Formato_37_I_FlujoContable_Avances_Estatal_ASEJ.xls` (Flujo Contable de Ingresos y Egresos).
3. `Instructivo_Presupuesto_Municipal_ASEJ.pdf` y `Presupuesto_Municipal_Base_Gestion_Financiera_ASEJ.pdf`.
4. `Calendario_Obligaciones_Estados_Informes_ASEJ.pdf` (Catálogo F1–F23).
5. `Instructivo_SIEA_Rendicion_Cuentas_ASEJ.pdf`.
6. `PAAyA_2026_ASEJ.pdf` (Programa Anual de Actividades y Auditorías 2026).
7. `Lineamientos_Entrega_Recepcion_ASEJ.pdf`.
8. Marco legal local de referencia: **Ley de Fiscalización Superior y Rendición de Cuentas del Estado de Jalisco y sus Municipios** (última reforma: art. 4°, Decreto `30230/LXIV/26`, 19/09/2026; verificado en el texto oficial del Congreso del Estado, `knowledge/markdown/jalisco/03-leyes-estatales-jalisco/jal-ley-fiscalizacion-asej.md`). Antes de aplicarla, confirmar en el Congreso del Estado de Jalisco que no exista una reforma posterior.
