# Pilares 8, 9 y 10 — Control Interno, Tipos de Ente en Jalisco y Periodos/Catálogos

## 1. Pilar 8 — Control Interno, Segregación de Funciones y Transición

### 1.1 Segregación de Funciones Incompatibles
En operación y en diseño de GRP, deben existir **cuatro perfiles separados** sin que un mismo usuario ejecute dos fases críticas de la misma operación:
1. **Solicita / Compromete** (Área requirente / Compras / Obra).
2. **Valida recepción del bien o servicio** (Almacén / Supervisión de Obra / Área usuaria).
3. **Autoriza el pago** (Tesorero / Director Administrativo).
4. **Registra póliza y concilia bancos** (Contabilidad).

### 1.2 Bitácora Inmutable de Auditoría
Toda creación, modificación, cancelación o reapertura de pólizas, adecuaciones presupuestales, catálogos o parámetros fiscales debe registrar en bitácora **append-only**: `usuario`, `rol`, `fecha_hora_utc`, `ip_origen`, `entidad`, `id_registro`, `accion`, `valores_antes`, `valores_despues`, `justificacion`.

### 1.3 Entrega-Recepción y Cierres de Administración
- Sujeta a la Ley de Entrega-Recepción del Estado de Jalisco y sus Municipios.
- Requiere cortes exactos a la fecha de entrega de: balanzas de comprobación, conciliaciones bancarias con arqueos de caja, relación analítica de cuentas por cobrar/pagar, deuda pública, inventarios y resguardos de patrimonio, expedientes de obra en proceso, juicios en trámite y respaldo digital íntegro de archivos XML/PDF/BD del sistema contable.

## 2. Pilar 9 — Reglas Específicas por Tipo de Ente en Jalisco

| Tipo de Ente | Autoridad Máxima / Gobierno | Particularidades Contables y de Fiscalización |
| :--- | :--- | :--- |
| **Municipios** | Cabildo / Ayuntamiento, Tesorería, Órgano Interno de Control (Contraloría) | Ley de Ingresos municipal anual, recaudación de predial/derechos/licencias, presupuestos participativos, recepción y ejercicio directo de **Ramo 28** y **Ramo 33 (FAIS/FORTAMUN)**, aprobaciones de Cabildo para adecuaciones, saneamiento y desincorporación de bienes. |
| **OPDs (Agua, DIF, Institutos)** | Junta de Gobierno / Patronato y Dirección General | Patrimonio propio y personalidad jurídica distinta del municipio; ingresos propios por **tarifas de agua**, servicios asistenciales o cuotas; registro estricto de **subsidios y transferencias** recibidas del municipio/estado; emisión masiva de CFDI por servicios y cartera vencida de usuarios (ej. organismos de agua). |
| **Fideicomisos Públicos y Paraestatales** | Comité Técnico y Fiduciario | Registro de aportaciones al **patrimonio fideicomitido** (diferenciando fideicomisos con estructura orgánica vs sin estructura), rendición de cuentas conforme a contratos y reglas CONAC, conciliación con estados de cuenta fiduciarios y consolidación/presentación en la Cuenta Pública del ente fideicomitente. |

## 3. Pilar 10 — Calidad de Datos, Periodos y Versionado de Catálogos

### 3.1 Bloqueo de Periodos Contables
- Estados de periodo: `ABIERTO` → `PRE_CIERRE` → `CERRADO` → `DICTAMINADO`.
- Un periodo `CERRADO` o `DICTAMINADO` **bloquea estrictamente** pólizas retroactivas. Cualquier corrección posterior solo procede en el periodo vigente abierto mediante **póliza de ajuste/reclasificación** documentada o reapertura excepcional firmada y trazada en bitácora.

### 3.2 Catálogos Armonizados y Versiones Vigentes por Ejercicio
- Las actualizaciones anuales del Plan de Cuentas CONAC, COG, CRI, fuentes de financiamiento o layouts ASEJ deben aplicarse con **vigencia por ejercicio fiscal (`ejercicio_desde` / `ejercicio_hasta`)**.
- **Regla anti-corrupción histórica:** Nunca sobrescribir o renombrar claves ya utilizadas en pólizas de ejercicios cerrados; los reportes históricos deben reconstruirse con el catálogo vigente en su ejercicio.
