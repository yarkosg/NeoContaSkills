# Pilar 4+ — Validaciones Lógicas GRP (12 Controles de `audit_grp.py`)

Especificación formal de los 12 controles deterministas ejecutados por [audit_grp.py](../scripts/audit_grp.py) con aritmética exacta `decimal.Decimal`.

| Código | Control | Regla / Invariante Exacta | Severidad | Fundamento Base |
| :--- | :--- | :--- | :--- | :--- |
| **CTRL-01** | Cuadre Presupuestal-Contable y Momentos | Egresos: `0 <= pagado <= ejercido <= devengado <= comprometido`. Ingresos: `recaudado <= devengado` (salvo `devengo_simultaneo=true`). `SUM(pagado) == salidas_efectivo_egresos` y `SUM(devengado - pagado) == cuentas_por_pagar_presupuestales`. | `CRITICA` | LGCG Art. 38, 40; CONAC Momentos |
| **CTRL-02** | Sobregiros Presupuestales | Por cada `(fuente_financiamiento, cog)`: `comprometido <= modificado` y `devengado <= modificado`. | `CRITICA` | LGCG / LDF / Presupuesto Egresos |
| **CTRL-03** | Cuentas Bancarias Etiquetadas | Cuentas con `etiquetado=true` (Ramo 33) solo pueden recibir `1` fondo; prohíbe mezcla con gasto corriente/Ramo 28; `rendimientos_generados > 0` exige `rendimientos_registrados == rendimientos_generados` y aplicación/reintegro válido. | `CRITICA` | LCF Art. 25, 33, 49; LDF Art. 17 |
| **CTRL-04** | Cierre del Ejercicio y Cuentas de Orden | `cuenta_8_1_saldo_cierre == 0`, `cuenta_8_2_saldo_cierre == 0`, `resultado_ejercicio == resultado_traspasado_patrimonio`, `saldo_inicial_apertura == saldo_cierre_anterior`. | `CRITICA` | Manual CONAC Cap. III / IV y Cierre |
| **CTRL-05** | Consistencia Cruzada EEFF Dictaminables | `activo == pasivo + hacienda_publica`; `resultado_actividades == resultado_situacion_financiera == resultado_variacion_hacienda`; `efectivo_final_flujos == efectivo_situacion_financiera`; `variacion_efectivo_cambios == variacion_efectivo_flujos`; `ingresos_analitico_devengado == ingresos_actividades`; `egresos_analitico_devengado == gastos_actividades + inversion_capitalizable`. | `CRITICA` | LGCG Art. 46; Normas EEFF CONAC |
| **CTRL-06** | Conciliación Bancaria y Cajas Chicas | `saldo_contable + cheques_transito - depositos_no_identificados - comisiones_no_registradas + rendimientos_no_registrados == saldo_estado_cuenta` *(el motor conserva `- depositos_no_identificados` por compatibilidad de esquema con fixtures)*. Cheques `> cheque_caducidad_dias`; depósitos sin identificar `> deposito_sin_identificar_max_dias`; fondos revolventes `> limite_caja` o fraccionamiento. | `ALTA` / `MEDIA` | Control Interno Tesorería / ASEJ |
| **CTRL-07** | Deuda Pública, RPU y Contingencias | Financiamiento/APP vigente sin `folio_rpu` o sin `autorizacion_congreso=true`; `saldo_inicial + disposiciones - amortizaciones != saldo_final`; juicios activos sin `registrado_cuentas_orden=true`. | `CRITICA` / `ALTA` | LDF Art. 22–53; LGCG Cuentas Orden |
| **CTRL-08** | Segregación de Funciones y Bitácora | Mismo usuario en `>= 2` roles incompatibles (`solicita_compromete`, `valida_recepcion`, `autoriza_pago`, `registra_concilia`); pólizas modificadas/canceladas sin `en_bitacora=true`. | `ALTA` | Control Interno / LGRA |
| **CTRL-09** | Periodos Cerrados y Versionado Catálogos | Pólizas en periodo `CERRADO` o `DICTAMINADO` sin `es_ajuste_autorizado=true` y bitácora; claves fuera de `catalogo_claves_vigentes`. | `CRITICA` / `ALTA` | LGCG / Integridad de Cierre |
| **CTRL-10** | Reglas de Fondos y Convenios | FAIS: `indirectos / monto_fondo <= 0.03` y `desarrollo_institucional / monto_fondo <= 0.02`; FORTAMUN: `destino_autorizado=true` (Art. 37 LCF); convenios dentro de `fecha_limite_compromiso` y `fecha_limite_devengo`. | `CRITICA` / `ALTA` | LCF Art. 33, 37; Lineamientos FAIS |
| **CTRL-11** | Almacén `1.1.5`, Resguardo y Multi-Ejercicio | `existencia >= 0` y `valor_fisico == valor_contable`; soporte XML/PDF presente y `anios_retencion >= retencion_archivo_min_anios` (6 en `params/2026.json`; sin purga con auditoría/deuda abierta); pólizas con `anio_fecha == ejercicio_libro`. | `CRITICA` / `ALTA` | LGCG Art. 42, 43; CONAC Archivo Contable (num. IV); CONAC Inventarios |
| **CTRL-12** | Atípicos, SAT (CFDI/69-B) y Saneamiento | CFDI `CANCELADO` pagado; proveedor en `lista_69b`; anticipo vencido con `saldo_por_amortizar > 0`; viático vencido o de ex-funcionario con `saldo_pendiente > 0`; ayuda social sin padrón/recibo; cuenta puente `> 365` días sin acuerdo de depuración. | `CRITICA` / `ALTA` | CFF Art. 69-B; LGCG; ASEJ |

## Formato de Entrada y Parámetros Dinámicos

- Esquema de entrada GRP: `resources/schemas/grp-audit-input.schema.json`
- Esquema de catálogo anual dinámico: `resources/schemas/fiscal-params.schema.json`
- Ejecución con parámetros dinámicos y padrón 69-B:
  ```bash
  python skills/contabilidad-gubernamental-jalisco/scripts/audit_grp.py --input datos.json --params params_2026.json --sat-69b lista_69b.csv --strict
  ```
