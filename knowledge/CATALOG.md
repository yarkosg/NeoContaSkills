# Catalogo Maestro AI-First del Banco Normativo (`knowledge/`)

> **Fuentes registradas:** 139 | **Ultima actualizacion:** 2026-12-21T05:28:05Z
> Archivo autogenerado por `scripts/sync_normativa.py`. No editar manualmente.

## Flujo Rapido de Consulta para IA / Skill / Agente

```bash
# 1. Listar documentos de un pilar o categoria sin cargar texto completo
python scripts/query_normativa.py --list --pillar pilar-01
python scripts/query_normativa.py --list --category 03-manual-contabilidad-y-matrices

# 2. Buscar terminos (insensible a tildes) filtrando por pilar o categoria
python scripts/query_normativa.py "depreciacion" --pillar pilar-03

# 3. Leer paginas exactas de un documento sin saturar contexto
python scripts/query_normativa.py --read conac-nor-01-07-001 --page 1-2
```

## 1. Mapa Rapido por Pilar

| Pilar | Fuentes | Documentos Clave (`source_id`) | Consulta Rapida |
| :--- | ---: | :--- | :--- |
| **Pilar 1 — Marco Federal (LGCG, CONAC, LDF, LCF)** | 72 | `lgcg`, `ldfefm`, `lcf`, `conac-nor-01-01-003` (+68) | `query_normativa.py --list --pillar pilar-01` |
| **Pilar 2 — Marco Local Jalisco (Fiscalizacion, ASEJ, Hacienda, Obra, Compras)** | 36 | `asej-formato-presupuesto-egresos-2026-asej-v4`, `asej-formato-37-i-flujocontable-avances-estatal-asej`, `asej-instructivo-presupuesto-municipal-asej`, `asej-presupuesto-municipal-base-gestion-financiera-asej` (+32) | `query_normativa.py --list --pillar pilar-02` |
| **Pilar 3 — Fiscal SAT, Control Patrimonial y SEvAC** | 33 | `cff`, `lisr`, `liva`, `conac-nor-01-01-003` (+29) | `query_normativa.py --list --pillar pilar-03` |
| **Pilar 4 — Auditoria Logica GRP, Matrices, EEFF y Cierre** | 25 | `lgcg`, `conac-nor-01-18-001`, `conac-nor-01-01-005`, `conac-nor-01-06-002` (+21) | `query_normativa.py --list --pillar pilar-04` |
| **Pilar 5 — Deuda Publica, RPU y Contingencias** | 18 | `ldfefm`, `conac-nor-01-18-001`, `conac-nor-01-06-001`, `conac-nor-01-08-005` (+14) | `query_normativa.py --list --pillar pilar-05` |
| **Pilar 6 — Tesoreria, Bancos y Reintegros** | 8 | `lcf`, `conac-nor-01-18-001`, `conac-nor-01-06-001`, `conac-nor-01-08-007` (+4) | `query_normativa.py --list --pillar pilar-06` |
| **Pilar 7 — Nomina, Seguridad Social e IPEJAL** | 10 | `lisr`, `conac-nor-01-14-019`, `sat-portal`, `ipejal-portal` (+6) | `query_normativa.py --list --pillar pilar-07` |
| **Pilar 8 — Control Interno, Bitacora y Entrega-Recepcion** | 8 | `lgra`, `conac-nor-01-13-002`, `conac-nor-01-12-002`, `asej-lineamientos-entrega-recepcion-asej` (+4) | `query_normativa.py --list --pillar pilar-08` |
| **Pilar 9 — Tipos de Ente en Jalisco (Municipios, OPDs, Fideicomisos)** | 19 | `conac-nor-01-10-001`, `conac-nor-01-10-002`, `conac-nor-01-04-004`, `conac-nor-01-04-007` (+15) | `query_normativa.py --list --pillar pilar-09` |
| **Pilar 10 — Periodos Contables y Versionado de Catalogos** | 14 | `conac-nor-01-03-001`, `conac-nor-01-02-001`, `conac-nor-01-02-002`, `conac-nor-01-02-003` (+10) | `query_normativa.py --list --pillar pilar-10` |
| **Pilar 11 — PbR, MIR y Evaluacion del Desempeno (SED)** | 10 | `lgcg`, `conac-nor-01-09-004`, `conac-nor-01-02-003`, `conac-nor-01-02-004` (+6) | `query_normativa.py --list --pillar pilar-11` |
| **Pilar 12 — Reglas de Fondos (FAIS, FORTAMUN) y Convenios** | 22 | `ldfefm`, `lcf`, `conac-nor-01-02-007`, `conac-nor-01-14-019` (+18) | `query_normativa.py --list --pillar pilar-12` |
| **Pilar 13 — Bienes Inmuebles, Catastro, Dominio y Bajas** | 8 | `conac-nor-01-08-004`, `conac-nor-01-04-006`, `conac-nor-01-04-005`, `conac-nor-01-13-003` (+4) | `query_normativa.py --list --pillar pilar-13` |
| **Pilar 14 — Almacenes, Inventarios y Costeo** | 3 | `conac-nor-01-04-006`, `conac-nor-01-13-003`, `conac-nor-01-13-004` | `query_normativa.py --list --pillar pilar-14` |
| **Pilar 15 — Responsabilidades (LGRA) y Pliegos ASEJ** | 13 | `lgra`, `asej-calendario-obligaciones-estados-informes-asej`, `asej-instructivo-siea-rendicion-cuentas-asej`, `asej-paaya-2026-asej` (+9) | `query_normativa.py --list --pillar pilar-15` |
| **Pilar 16 — Resguardo Digital (Art. 42-43 LGCG), e.firma y Multi-Ejercicio** | 14 | `lgcg`, `cff`, `conac-nor-01-13-002`, `conac-nor-01-12-002` (+10) | `query_normativa.py --list --pillar pilar-16` |
| **Saneamiento Heredado y Transicion Trienal** | 4 | `conac-nor-01-05-001`, `conac-nor-01-08-003`, `conac-nor-01-08-008`, `asej-lineamientos-entrega-recepcion-asej` | `query_normativa.py --list --pillar saneamiento` |
| **Operaciones Atipicas (Anticipos, Viaticos, Ayudas, Arrendamientos)** | 4 | `cff`, `conac-nor-01-06-002`, `conac-nor-01-06-001`, `conac-nor-01-14-006` | `query_normativa.py --list --pillar atipicos` |

## 2. Inventario Completo por Categoria Tematica

### `federal/01-leyes-federales` (16)

| ID | Titulo Oficial | Pilares | Pags. | Capturas | Transcripcion Markdown |
| :--- | :--- | :--- | ---: | ---: | :--- |
| `lgcg` | Ley General de Contabilidad Gubernamental | pilar-01, pilar-04, pilar-11, pilar-16 | 57 | 40 | [lgcg.md](./markdown/federal/01-leyes-federales/lgcg.md) |
| `ldfefm` | Ley de Disciplina Financiera de las Entidades Federativas y los Municipios | pilar-01, pilar-05, pilar-12 | 34 | 10 | [ldfefm.md](./markdown/federal/01-leyes-federales/ldfefm.md) |
| `lcf` | Ley de Coordinacion Fiscal | pilar-01, pilar-06, pilar-12 | 98 | 10 | [lcf.md](./markdown/federal/01-leyes-federales/lcf.md) |
| `lgra` | Ley General de Responsabilidades Administrativas | pilar-08, pilar-15 | 79 | 10 | [lgra.md](./markdown/federal/01-leyes-federales/lgra.md) |
| `cpeum` | Constitucion Politica de los Estados Unidos Mexicanos (arts. 6, 73, 74, 79, 115, 116, 134) | pilar-01, pilar-02, pilar-15 | 416 | 0 | [cpeum.md](./markdown/federal/01-leyes-federales/cpeum.md) |
| `lfrcf` | Ley de Fiscalizacion y Rendicion de Cuentas de la Federacion (ASF) | pilar-01, pilar-02, pilar-15 | 49 | 0 | [lfrcf.md](./markdown/federal/01-leyes-federales/lfrcf.md) |
| `lfprh` | Ley Federal de Presupuesto y Responsabilidad Hacendaria | pilar-01, pilar-11, pilar-12 | 125 | 0 | [lfprh.md](./markdown/federal/01-leyes-federales/lfprh.md) |
| `lgtaip` | Ley General de Transparencia y Acceso a la Informacion Publica | pilar-09, pilar-10 | 64 | 0 | [lgtaip.md](./markdown/federal/01-leyes-federales/lgtaip.md) |
| `lgsna` | Ley General del Sistema Nacional Anticorrupcion | pilar-15, pilar-16 | 27 | 0 | [lgsna.md](./markdown/federal/01-leyes-federales/lgsna.md) |
| `lga` | Ley General de Archivos | pilar-08, pilar-16 | 43 | 0 | [lga.md](./markdown/federal/01-leyes-federales/lga.md) |
| `lft` | Ley Federal del Trabajo | pilar-07 | 457 | 0 | [lft.md](./markdown/federal/01-leyes-federales/lft.md) |
| `lss` | Ley del Seguro Social | pilar-07 | 181 | 0 | [lss.md](./markdown/federal/01-leyes-federales/lss.md) |
| `laassp` | Ley de Adquisiciones, Arrendamientos y Servicios del Sector Publico | pilar-02, pilar-12 | 53 | 0 | [laassp.md](./markdown/federal/01-leyes-federales/laassp.md) |
| `lopsrm` | Ley de Obras Publicas y Servicios Relacionados con las Mismas | pilar-02, pilar-12 | 93 | 0 | [lopsrm.md](./markdown/federal/01-leyes-federales/lopsrm.md) |
| `lifnvt` | Ley del Instituto del Fondo Nacional de la Vivienda para los Trabajadores | pilar-07 | 93 | 0 | [lifnvt.md](./markdown/federal/01-leyes-federales/lifnvt.md) |
| `lgtoc` | Ley General de Títulos y Operaciones de Crédito (cheques: arts. 181 a 192) | pilar-07 | 118 | 0 | [lgtoc.md](./markdown/federal/01-leyes-federales/lgtoc.md) |

### `federal/02-marco-conceptual-y-postulados` (3)

| ID | Titulo Oficial | Pilares | Pags. | Capturas | Transcripcion Markdown |
| :--- | :--- | :--- | ---: | ---: | :--- |
| `conac-nor-01-01-003` | CONAC: Reglas de Operación de los Consejos de Armonización Contable de las Entidades Federativas | pilar-01, pilar-03 | 5 | 0 | [conac-nor-01-01-003.md](./markdown/federal/02-marco-conceptual-y-postulados/conac-nor-01-01-003.md) |
| `conac-nor-01-01-001` | CONAC: Marco conceptual de Contabilidad Gubernamental | pilar-01 | 12 | 1 | [conac-nor-01-01-001.md](./markdown/federal/02-marco-conceptual-y-postulados/conac-nor-01-01-001.md) |
| `conac-nor-01-01-002` | CONAC: Postulados básicos de Contabilidad Gubernamental | pilar-01 | 6 | 1 | [conac-nor-01-01-002.md](./markdown/federal/02-marco-conceptual-y-postulados/conac-nor-01-01-002.md) |

### `federal/03-manual-contabilidad-y-matrices` (29)

| ID | Titulo Oficial | Pilares | Pags. | Capturas | Transcripcion Markdown |
| :--- | :--- | :--- | ---: | ---: | :--- |
| `conac-nor-01-18-001` | CONAC: Manual de Contabilidad Gubernamental | pilar-01, pilar-04, pilar-05, pilar-06 | 918 | 10 | [conac-nor-01-18-001.md](./markdown/federal/03-manual-contabilidad-y-matrices/conac-nor-01-18-001.md) |
| `conac-nor-01-01-006` | CONAC: Antecedentes, Presentación e Introducción | pilar-01 | 6 | 4 | [conac-nor-01-01-006.md](./markdown/federal/03-manual-contabilidad-y-matrices/conac-nor-01-01-006.md) |
| `conac-nor-01-01-004` | CONAC: Capítulo I Aspectos Generales del Sistema de Contabilidad Gubernamental | pilar-01 | 12 | 4 | [conac-nor-01-01-004.md](./markdown/federal/03-manual-contabilidad-y-matrices/conac-nor-01-01-004.md) |
| `conac-nor-01-01-005` | CONAC: Capítulo II Fundamentos Metodológicos de la Integración y Producción Automática de Información Financiera | pilar-01, pilar-04 | 11 | 10 | [conac-nor-01-01-005.md](./markdown/federal/03-manual-contabilidad-y-matrices/conac-nor-01-01-005.md) |
| `conac-nor-01-03-001` | CONAC: Capítulo III Plan de Cuentas | pilar-01, pilar-10 | 43 | 10 | [conac-nor-01-03-001.md](./markdown/federal/03-manual-contabilidad-y-matrices/conac-nor-01-03-001.md) |
| `conac-nor-01-05-001` | CONAC: Capítulo IV Instructivos de Manejo de Cuentas | pilar-01, saneamiento | 371 | 10 | [conac-nor-01-05-001.md](./markdown/federal/03-manual-contabilidad-y-matrices/conac-nor-01-05-001.md) |
| `conac-nor-01-06-002` | CONAC: Capítulo V Modelo de Asientos para el Registro Contable | pilar-01, pilar-04, atipicos | 123 | 10 | [conac-nor-01-06-002.md](./markdown/federal/03-manual-contabilidad-y-matrices/conac-nor-01-06-002.md) |
| `conac-nor-01-06-001` | CONAC: Capítulo VI Guías Contabilizadoras | pilar-01, pilar-05, pilar-06, atipicos | 150 | 10 | [conac-nor-01-06-001.md](./markdown/federal/03-manual-contabilidad-y-matrices/conac-nor-01-06-001.md) |
| `conac-nor-01-08-010` | CONAC: Capítulo VII de los Estados e Informes Contables, Presupuestarios, Programáticos y de los Indicadores de Postura Fiscal | pilar-01, pilar-04 | 56 | 10 | [conac-nor-01-08-010.md](./markdown/federal/03-manual-contabilidad-y-matrices/conac-nor-01-08-010.md) |
| `conac-nor-01-08-012` | CONAC: I. Objetivos y Consideraciones Generales | pilar-01, pilar-04 | 2 | 0 | [conac-nor-01-08-012.md](./markdown/federal/03-manual-contabilidad-y-matrices/conac-nor-01-08-012.md) |
| `conac-nor-01-08-001` | CONAC: a) Estado de Actividades | pilar-01, pilar-04 | 5 | 4 | [conac-nor-01-08-001.md](./markdown/federal/03-manual-contabilidad-y-matrices/conac-nor-01-08-001.md) |
| `conac-nor-01-08-002` | CONAC: b) Estado de Situación Financiera | pilar-01, pilar-04 | 4 | 4 | [conac-nor-01-08-002.md](./markdown/federal/03-manual-contabilidad-y-matrices/conac-nor-01-08-002.md) |
| `conac-nor-01-08-003` | CONAC: c) Estado de Variación en la Hacienda Pública | pilar-01, pilar-04, saneamiento | 4 | 4 | [conac-nor-01-08-003.md](./markdown/federal/03-manual-contabilidad-y-matrices/conac-nor-01-08-003.md) |
| `conac-nor-01-08-006` | CONAC: d) Estado de Cambios en la Situación Financiera | pilar-01, pilar-04 | 4 | 4 | [conac-nor-01-08-006.md](./markdown/federal/03-manual-contabilidad-y-matrices/conac-nor-01-08-006.md) |
| `conac-nor-01-08-007` | CONAC: e) Estado de Flujos de Efectivo | pilar-01, pilar-04, pilar-06 | 5 | 5 | [conac-nor-01-08-007.md](./markdown/federal/03-manual-contabilidad-y-matrices/conac-nor-01-08-007.md) |
| `conac-nor-01-08-004` | CONAC: f) Estado Analítico del Activo | pilar-01, pilar-04, pilar-13 | 3 | 3 | [conac-nor-01-08-004.md](./markdown/federal/03-manual-contabilidad-y-matrices/conac-nor-01-08-004.md) |
| `conac-nor-01-08-005` | CONAC: g) Estado Analítico de la Deuda y Otros Pasivos | pilar-01, pilar-04, pilar-05 | 3 | 3 | [conac-nor-01-08-005.md](./markdown/federal/03-manual-contabilidad-y-matrices/conac-nor-01-08-005.md) |
| `conac-nor-01-08-011` | CONAC: h) Informe sobre Pasivos Contingentes | pilar-01, pilar-05 | 1 | 1 | [conac-nor-01-08-011.md](./markdown/federal/03-manual-contabilidad-y-matrices/conac-nor-01-08-011.md) |
| `conac-nor-01-08-008` | CONAC: i) Notas a los estados financieros | pilar-01, pilar-04, saneamiento | 9 | 8 | [conac-nor-01-08-008.md](./markdown/federal/03-manual-contabilidad-y-matrices/conac-nor-01-08-008.md) |
| `conac-nor-01-04-008` | CONAC: Formato de conciliación entre los ingresos presupuestarios y contables, así como entre los egresos presupuestarios y los gastos contables | pilar-01, pilar-04 | 9 | 8 | [conac-nor-01-04-008.md](./markdown/federal/03-manual-contabilidad-y-matrices/conac-nor-01-04-008.md) |
| `conac-nor-01-09-001` | CONAC: a) Estado Analítico de Ingresos | pilar-01, pilar-04 | 4 | 3 | [conac-nor-01-09-001.md](./markdown/federal/03-manual-contabilidad-y-matrices/conac-nor-01-09-001.md) |
| `conac-nor-01-09-002` | CONAC: b) Estado Analítico del Ejercicio del Presupuesto de Egresos** incluye endeudamiento neto e intereses de la deuda | pilar-01, pilar-04, pilar-05 | 10 | 10 | [conac-nor-01-09-002.md](./markdown/federal/03-manual-contabilidad-y-matrices/conac-nor-01-09-002.md) |
| `conac-nor-01-09-006` | CONAC: c) Endeudamiento Neto | pilar-01, pilar-05 | 2 | 2 | [conac-nor-01-09-006.md](./markdown/federal/03-manual-contabilidad-y-matrices/conac-nor-01-09-006.md) |
| `conac-nor-01-09-007` | CONAC: d) Intereses de la Deuda | pilar-01, pilar-05 | 2 | 2 | [conac-nor-01-09-007.md](./markdown/federal/03-manual-contabilidad-y-matrices/conac-nor-01-09-007.md) |
| `conac-nor-01-09-004` | CONAC: a) Estados e Informes Programáticos | pilar-01, pilar-11 | 3 | 3 | [conac-nor-01-09-004.md](./markdown/federal/03-manual-contabilidad-y-matrices/conac-nor-01-09-004.md) |
| `conac-nor-01-09-005` | CONAC: a) Indicadores de Postura Fiscal | pilar-01, pilar-04 | 3 | 3 | [conac-nor-01-09-005.md](./markdown/federal/03-manual-contabilidad-y-matrices/conac-nor-01-09-005.md) |
| `conac-nor-01-07-001` | CONAC: a) Matrices de Conversión | pilar-01, pilar-04 | 144 | 10 | [conac-nor-01-07-001.md](./markdown/federal/03-manual-contabilidad-y-matrices/conac-nor-01-07-001.md) |
| `conac-nor-01-10-001` | CONAC: Manual de Contabilidad Gubernamental del Sistema Simplificado Básico (SSB) para los Municipios con Menos de Cinco Mil Habitantes | pilar-01, pilar-09 | 7 | 5 | [conac-nor-01-10-001.md](./markdown/federal/03-manual-contabilidad-y-matrices/conac-nor-01-10-001.md) |
| `conac-nor-01-10-002` | CONAC: Manual de Contabilidad Gubernamental del Sistema Simplificado General (SSG) para los Municipios con población de entre cinco mil a veinticinco mil habitantes | pilar-01, pilar-09 | 42 | 10 | [conac-nor-01-10-002.md](./markdown/federal/03-manual-contabilidad-y-matrices/conac-nor-01-10-002.md) |

### `federal/04-clasificadores-y-momentos` (11)

| ID | Titulo Oficial | Pilares | Pags. | Capturas | Transcripcion Markdown |
| :--- | :--- | :--- | ---: | ---: | :--- |
| `conac-nor-01-02-001` | CONAC: a) Clasificador por Rubros de Ingresos | pilar-01, pilar-10 | 12 | 1 | [conac-nor-01-02-001.md](./markdown/federal/04-clasificadores-y-momentos/conac-nor-01-02-001.md) |
| `conac-nor-01-02-002` | CONAC: b) Clasificación Administrativa | pilar-01, pilar-10 | 28 | 10 | [conac-nor-01-02-002.md](./markdown/federal/04-clasificadores-y-momentos/conac-nor-01-02-002.md) |
| `conac-nor-01-02-003` | CONAC: c) Clasificación Funcional del Gasto | pilar-01, pilar-10, pilar-11 | 22 | 8 | [conac-nor-01-02-003.md](./markdown/federal/04-clasificadores-y-momentos/conac-nor-01-02-003.md) |
| `conac-nor-01-02-004` | CONAC: d) Clasificación Programática | pilar-01, pilar-10, pilar-11 | 7 | 5 | [conac-nor-01-02-004.md](./markdown/federal/04-clasificadores-y-momentos/conac-nor-01-02-004.md) |
| `conac-nor-01-02-005` | CONAC: e) Clasificador por Tipo de Gasto | pilar-01, pilar-10 | 4 | 2 | [conac-nor-01-02-005.md](./markdown/federal/04-clasificadores-y-momentos/conac-nor-01-02-005.md) |
| `conac-nor-01-02-006` | CONAC: f) Clasificador por Objeto del Gasto | pilar-01, pilar-10 | 60 | 10 | [conac-nor-01-02-006.md](./markdown/federal/04-clasificadores-y-momentos/conac-nor-01-02-006.md) |
| `conac-nor-01-02-007` | CONAC: g) Clasificador por Fuentes de Financiamiento | pilar-01, pilar-10, pilar-12 | 5 | 1 | [conac-nor-01-02-007.md](./markdown/federal/04-clasificadores-y-momentos/conac-nor-01-02-007.md) |
| `conac-nor-01-04-002` | CONAC: a) Normas y Metodología para la Determinación de los Momentos Contables de los Ingresos | pilar-01, pilar-04 | 5 | 2 | [conac-nor-01-04-002.md](./markdown/federal/04-clasificadores-y-momentos/conac-nor-01-04-002.md) |
| `conac-nor-01-04-003` | CONAC: b) Normas y Metodología para la Determinación de los Momentos Contables de los Egresos | pilar-01, pilar-04 | 8 | 4 | [conac-nor-01-04-003.md](./markdown/federal/04-clasificadores-y-momentos/conac-nor-01-04-003.md) |
| `conac-nor-01-13-002` | CONAC: a) Lineamientos Mínimos relativos al Diseño e Integración del Registro en los Libros Diario, Mayor e Inventarios y Balances (Registro Electrónico) | pilar-01, pilar-08, pilar-16 | 11 | 6 | [conac-nor-01-13-002.md](./markdown/federal/04-clasificadores-y-momentos/conac-nor-01-13-002.md) |
| `conac-nor-01-12-001` | CONAC: Clasificación Económica de los Ingresos, de los Gastos y del Financiamiento de los Entes Públicos | pilar-01, pilar-10 | 38 | 10 | [conac-nor-01-12-001.md](./markdown/federal/04-clasificadores-y-momentos/conac-nor-01-12-001.md) |

### `federal/05-patrimonio-inventarios-y-bienes` (7)

| ID | Titulo Oficial | Pilares | Pags. | Capturas | Transcripcion Markdown |
| :--- | :--- | :--- | ---: | ---: | :--- |
| `conac-nor-01-04-006` | CONAC: Reglas de Registro y Valuación del Patrimonio | pilar-01, pilar-03, pilar-13, pilar-14 | 26 | 9 | [conac-nor-01-04-006.md](./markdown/federal/05-patrimonio-inventarios-y-bienes/conac-nor-01-04-006.md) |
| `conac-nor-01-04-005` | CONAC: a) Parámetros de Estimación de Vida Útil | pilar-01, pilar-03, pilar-13 | 3 | 2 | [conac-nor-01-04-005.md](./markdown/federal/05-patrimonio-inventarios-y-bienes/conac-nor-01-04-005.md) |
| `conac-nor-01-13-003` | CONAC: a) Lineamientos para la elaboración del Catálogo de Bienes que permita la interrelación automática con el Clasificador por Objeto del Gasto y la Lista de Cuentas | pilar-03, pilar-13, pilar-14 | 8 | 5 | [conac-nor-01-13-003.md](./markdown/federal/05-patrimonio-inventarios-y-bienes/conac-nor-01-13-003.md) |
| `conac-nor-01-13-004` | CONAC: b) Lineamientos dirigidos a asegurar que el Sistema de Contabilidad Gubernamental facilite el Registro y Control de los Inventarios de los Bienes Muebles e Inmuebles de los Entes Públicos | pilar-03, pilar-13, pilar-14 | 12 | 7 | [conac-nor-01-13-004.md](./markdown/federal/05-patrimonio-inventarios-y-bienes/conac-nor-01-13-004.md) |
| `conac-nor-01-13-005` | CONAC: c) Lineamientos para la Elaboración del Catálogo de Bienes Inmuebles que Permita la Interrelación Automática con el Clasificador por Objeto del Gasto y la Lista de Cuentas | pilar-03, pilar-13 | 20 | 10 | [conac-nor-01-13-005.md](./markdown/federal/05-patrimonio-inventarios-y-bienes/conac-nor-01-13-005.md) |
| `conac-nor-01-04-004` | CONAC: d) Lineamientos que deberán observar los entes públicos para registrar en las cuentas de activo los fideicomisos sin estructura orgánica y contratos análogos, incluyendo mandatos | pilar-01, pilar-09 | 9 | 0 | [conac-nor-01-04-004.md](./markdown/federal/05-patrimonio-inventarios-y-bienes/conac-nor-01-04-004.md) |
| `conac-nor-01-13-001` | CONAC: b) Lineamientos para el Registro Auxiliar Sujeto a Inventario de Bienes Arqueológicos, Artísticos e Históricos Bajo Custodia de los Entes Públicos | pilar-03, pilar-13 | 6 | 4 | [conac-nor-01-13-001.md](./markdown/federal/05-patrimonio-inventarios-y-bienes/conac-nor-01-13-001.md) |

### `federal/06-cuenta-publica-y-ldf` (5)

| ID | Titulo Oficial | Pilares | Pags. | Capturas | Transcripcion Markdown |
| :--- | :--- | :--- | ---: | ---: | :--- |
| `conac-nor-01-11-002` | CONAC: Acuerdo por el que se armoniza la estructura de las cuentas públicas | pilar-01, pilar-04 | 8 | 4 | [conac-nor-01-11-002.md](./markdown/federal/06-cuenta-publica-y-ldf/conac-nor-01-11-002.md) |
| `conac-nor-01-04-007` | CONAC: Norma en materia de consolidación de Estados Financieros y demás información contable | pilar-01, pilar-09 | 4 | 3 | [conac-nor-01-04-007.md](./markdown/federal/06-cuenta-publica-y-ldf/conac-nor-01-04-007.md) |
| `conac-nor-01-13-006` | CONAC: Norma para establecer la estructura del formato de la relación de bienes que componen el patrimonio del ente público | pilar-03, pilar-13 | 2 | 1 | [conac-nor-01-13-006.md](./markdown/federal/06-cuenta-publica-y-ldf/conac-nor-01-13-006.md) |
| `conac-nor-01-12-002` | CONAC: Disposiciones Generales para el Archivo Contable Gubernamental | pilar-08, pilar-16 | 3 | 1 | [conac-nor-01-12-002.md](./markdown/federal/06-cuenta-publica-y-ldf/conac-nor-01-12-002.md) |
| `conac-cldf-01-01-001` | CONAC: Criterios para la elaboración y presentación homogénea de la información financiera y de los formatos a que hace referencia la Ley de Disciplina Financiera de las Entidades Federativas y los Municipios | pilar-01, pilar-04, pilar-05 | 34 | 10 | [conac-cldf-01-01-001.md](./markdown/federal/06-cuenta-publica-y-ldf/conac-cldf-01-01-001.md) |

### `federal/07-portales-y-lineamientos` (14)

| ID | Titulo Oficial | Pilares | Pags. | Capturas | Transcripcion Markdown |
| :--- | :--- | :--- | ---: | ---: | :--- |
| `conac-nor-01-14-019` | CONAC: e) Lineamientos para el registro presupuestario y contable de los Recursos del Fondo de Aportaciones para la Nómina Educativa y Gasto Operativo | pilar-01, pilar-07, pilar-12 | 3 | 0 | [conac-nor-01-14-019.md](./markdown/federal/07-portales-y-lineamientos/conac-nor-01-14-019.md) |
| `conac-nor-01-14-020` | CONAC: f) Lineamientos para el registro de los Recursos del Fondo de Aportaciones Múltiples para las operaciones derivadas del Programa de Mejoramiento de la Infraestructura Física Educativa (Programa Escuelas al CIEN). | pilar-01, pilar-12 | 5 | 3 | [conac-nor-01-14-020.md](./markdown/federal/07-portales-y-lineamientos/conac-nor-01-14-020.md) |
| `conac-nor-01-15-001` | CONAC: g) Lineamientos sobre los Indicadores para Medir los Avances Físicos y Financieros relacionados con los Recursos Públicos Federales | pilar-11, pilar-12 | 54 | 10 | [conac-nor-01-15-001.md](./markdown/federal/07-portales-y-lineamientos/conac-nor-01-15-001.md) |
| `conac-nor-01-15-002` | CONAC: h) Lineamientos para la construcción y diseño de indicadores de desempeño mediante la Metodología de Marco Lógico | pilar-11 | 4 | 0 | [conac-nor-01-15-002.md](./markdown/federal/07-portales-y-lineamientos/conac-nor-01-15-002.md) |
| `conac-nor-01-11-003` | CONAC: Metodología que permita hacer comparables las cifras presupuestales de los últimos seis ejercicios fiscales del ámbito federal | pilar-01 | 3 | 0 | [conac-nor-01-11-003.md](./markdown/federal/07-portales-y-lineamientos/conac-nor-01-11-003.md) |
| `conac-nor-01-11-001` | CONAC: Marco Metodológico Sobre la Forma y Términos en que Deberá Orientarse el Desarrollo del Análisis de los Componentes de las Finanzas Públicas con Relación a los Objetivos y Prioridades que, en la Materia, Establezca la Planeación del Desarrollo, para su Integración en la Cuenta Pública | pilar-01, pilar-11 | 28 | 10 | [conac-nor-01-11-001.md](./markdown/federal/07-portales-y-lineamientos/conac-nor-01-11-001.md) |
| `conac-nor-01-16-002` | CONAC: Norma de información financiera para precisar los alcances del Acuerdo 1 aprobado por el Consejo Nacional de Armonización Contable, en reunión del 3 de mayo de 2013 y publicado el 16 de mayo de 2013 | pilar-01, pilar-16 | 3 | 1 | [conac-nor-01-16-002.md](./markdown/federal/07-portales-y-lineamientos/conac-nor-01-16-002.md) |
| `conac-portal` | Portal Principal del Consejo Nacional de Armonizacion Contable (CONAC) | pilar-01 | 14 | 4 | [conac-portal.md](./markdown/federal/07-portales-y-lineamientos/conac-portal.md) |
| `conac-normatividad-index` | CONAC — Indice Web de Normatividad Vigente | pilar-01 | 16 | 5 | [conac-normatividad-index.md](./markdown/federal/07-portales-y-lineamientos/conac-normatividad-index.md) |
| `sncf-portal` | Sistema Nacional de Coordinacion Fiscal (SNCF) | pilar-01, pilar-12 | 24 | 10 | [sncf-portal.md](./markdown/federal/07-portales-y-lineamientos/sncf-portal.md) |
| `dof-portal` | Diario Oficial de la Federacion (DOF) | pilar-01, pilar-03 | 7 | 3 | [dof-portal.md](./markdown/federal/07-portales-y-lineamientos/dof-portal.md) |
| `shcp-portal` | Secretaria de Hacienda y Credito Publico (LDF, RPU, SRFT) | pilar-01, pilar-05, pilar-12 | 2 | 0 | [shcp-portal.md](./markdown/federal/07-portales-y-lineamientos/shcp-portal.md) |
| `inegi-uma` | INEGI — Unidad de Medida y Actualizacion (UMA) | pilar-02, pilar-03, pilar-10 | 1 | 0 | [inegi-uma.md](./markdown/federal/07-portales-y-lineamientos/inegi-uma.md) |
| `bienestar-fais` | Secretaria de Bienestar — Lineamientos FAIS (FISE / FISMDF) | pilar-01, pilar-12 | 3 | 0 | [bienestar-fais.md](./markdown/federal/07-portales-y-lineamientos/bienestar-fais.md) |

### `federal/08-fiscalizacion-y-control` (2)

| ID | Titulo Oficial | Pilares | Pags. | Capturas | Transcripcion Markdown |
| :--- | :--- | :--- | ---: | ---: | :--- |
| `snf-npasnf` | Normas Profesionales de Auditoría del Sistema Nacional de Fiscalización (NPASNF, niveles 1 a 3, edición 2014) | pilar-15, pilar-16 | 213 | 0 | [snf-npasnf.md](./markdown/federal/08-fiscalizacion-y-control/snf-npasnf.md) |
| `asf-mici` | Marco Integrado de Control Interno para el Sector Público (MICI), SNF - publicado por la ASF | pilar-15, pilar-16 | 51 | 0 | [asf-mici.md](./markdown/federal/08-fiscalizacion-y-control/asf-mici.md) |

### `jalisco/01-asej-formatos-y-lineamientos` (8)

| ID | Titulo Oficial | Pilares | Pags. | Capturas | Transcripcion Markdown |
| :--- | :--- | :--- | ---: | ---: | :--- |
| `asej-formato-presupuesto-egresos-2026-asej-v4` | ASEJ: Plantilla Oficial Presupuesto de Egresos Municipal 2026 v4 (19 hojas) | pilar-02, pilar-09, pilar-10 | 1 | 0 | [asej-formato-presupuesto-egresos-2026-asej-v4.md](./markdown/jalisco/01-asej-formatos-y-lineamientos/asej-formato-presupuesto-egresos-2026-asej-v4.md) |
| `asej-formato-37-i-flujocontable-avances-estatal-asej` | ASEJ: Flujo Contable de Ingresos y Egresos (Avances de Gestión Financiera) | pilar-02, pilar-04, pilar-06 | 1 | 0 | [asej-formato-37-i-flujocontable-avances-estatal-asej.md](./markdown/jalisco/01-asej-formatos-y-lineamientos/asej-formato-37-i-flujocontable-avances-estatal-asej.md) |
| `asej-instructivo-presupuesto-municipal-asej` | ASEJ: Instructivo para el llenado de formatos del presupuesto municipal | pilar-02, pilar-09 | 25 | 10 | [asej-instructivo-presupuesto-municipal-asej.md](./markdown/jalisco/01-asej-formatos-y-lineamientos/asej-instructivo-presupuesto-municipal-asej.md) |
| `asej-presupuesto-municipal-base-gestion-financiera-asej` | ASEJ: Presupuesto Municipal: Base de la gestión financiera | pilar-02, pilar-09 | 12 | 10 | [asej-presupuesto-municipal-base-gestion-financiera-asej.md](./markdown/jalisco/01-asej-formatos-y-lineamientos/asej-presupuesto-municipal-base-gestion-financiera-asej.md) |
| `asej-calendario-obligaciones-estados-informes-asej` | ASEJ: Calendario de Obligaciones y Catálogo de Estados e Informes Financieros (F1-F23) | pilar-02, pilar-10, pilar-15 | 1 | 1 | [asej-calendario-obligaciones-estados-informes-asej.md](./markdown/jalisco/01-asej-formatos-y-lineamientos/asej-calendario-obligaciones-estados-informes-asej.md) |
| `asej-instructivo-siea-rendicion-cuentas-asej` | ASEJ: Instructivo para la descarga, instalación y uso del SIEA Subsistema Rendición de Cuentas | pilar-02, pilar-15, pilar-16 | 21 | 10 | [asej-instructivo-siea-rendicion-cuentas-asej.md](./markdown/jalisco/01-asej-formatos-y-lineamientos/asej-instructivo-siea-rendicion-cuentas-asej.md) |
| `asej-paaya-2026-asej` | ASEJ: Programa Anual de Actividades y Auditorías 2026 | pilar-02, pilar-15 | 22 | 10 | [asej-paaya-2026-asej.md](./markdown/jalisco/01-asej-formatos-y-lineamientos/asej-paaya-2026-asej.md) |
| `asej-lineamientos-entrega-recepcion-asej` | ASEJ: Lineamientos para los Procesos de Entrega-Recepción ASEJ | pilar-02, pilar-08, saneamiento | 11 | 10 | [asej-lineamientos-entrega-recepcion-asej.md](./markdown/jalisco/01-asej-formatos-y-lineamientos/asej-lineamientos-entrega-recepcion-asej.md) |

### `jalisco/02-portales-estatales-e-ipejal` (4)

| ID | Titulo Oficial | Pilares | Pags. | Capturas | Transcripcion Markdown |
| :--- | :--- | :--- | ---: | ---: | :--- |
| `asej-portal` | Auditoria Superior del Estado de Jalisco (ASEJ) | pilar-02, pilar-15 | 1 | 1 | [asej-portal.md](./markdown/jalisco/02-portales-estatales-e-ipejal/asej-portal.md) |
| `congreso-jalisco` | Congreso del Estado de Jalisco — Leyes Vigentes Estatales y Municipales | pilar-02, pilar-05, pilar-08, pilar-09, pilar-15 | 1 | 1 | [congreso-jalisco.md](./markdown/jalisco/02-portales-estatales-e-ipejal/congreso-jalisco.md) |
| `info-jalisco` | Info Jalisco — Normatividad Estatal y Transparencia | pilar-02, pilar-03, pilar-09 | 7 | 1 | [info-jalisco.md](./markdown/jalisco/02-portales-estatales-e-ipejal/info-jalisco.md) |
| `ipejal-portal` | Instituto de Pensiones del Estado de Jalisco (IPEJAL) | pilar-02, pilar-07, pilar-09 | 9 | 4 | [ipejal-portal.md](./markdown/jalisco/02-portales-estatales-e-ipejal/ipejal-portal.md) |

### `jalisco/03-leyes-estatales-jalisco` (18)

| ID | Titulo Oficial | Pilares | Pags. | Capturas | Transcripcion Markdown |
| :--- | :--- | :--- | ---: | ---: | :--- |
| `jal-constitucion` | Constitución Política del Estado de Jalisco | pilar-02, pilar-15 | 93 | 0 | [jal-constitucion.md](./markdown/jalisco/03-leyes-estatales-jalisco/jal-constitucion.md) |
| `jal-ley-archivos` | Ley de Archivos del Estado de Jalisco y sus Municipios | pilar-02, pilar-08, pilar-16 | 41 | 0 | [jal-ley-archivos.md](./markdown/jalisco/03-leyes-estatales-jalisco/jal-ley-archivos.md) |
| `jal-ley-compras` | Ley de Compras Gubernamentales, Enajenaciones y Contratación de Servicios del Estado de Jalisco y sus Municipios | pilar-02, pilar-09 | 58 | 0 | [jal-ley-compras.md](./markdown/jalisco/03-leyes-estatales-jalisco/jal-ley-compras.md) |
| `jal-ley-coordinacion-fiscal` | Ley de Coordinación Fiscal del Estado de Jalisco y sus Municipios | pilar-02, pilar-05 | 20 | 0 | [jal-ley-coordinacion-fiscal.md](./markdown/jalisco/03-leyes-estatales-jalisco/jal-ley-coordinacion-fiscal.md) |
| `jal-ley-deuda-disciplina` | Ley de Deuda Pública y Disciplina Financiera del Estado de Jalisco y sus Municipios | pilar-02, pilar-05, pilar-12 | 25 | 0 | [jal-ley-deuda-disciplina.md](./markdown/jalisco/03-leyes-estatales-jalisco/jal-ley-deuda-disciplina.md) |
| `jal-ley-entrega-recepcion` | Ley de Entrega Recepción del Estado de Jalisco y sus Municipios | pilar-02, pilar-08 | 8 | 0 | [jal-ley-entrega-recepcion.md](./markdown/jalisco/03-leyes-estatales-jalisco/jal-ley-entrega-recepcion.md) |
| `jal-ley-fiscalizacion-asej` | Ley de Fiscalización Superior y Rendición de Cuentas del Estado de Jalisco y sus Municipios | pilar-02, pilar-15, pilar-16 | 39 | 0 | [jal-ley-fiscalizacion-asej.md](./markdown/jalisco/03-leyes-estatales-jalisco/jal-ley-fiscalizacion-asej.md) |
| `jal-ley-hacienda-municipal` | Ley de Hacienda Municipal del Estado de Jalisco | pilar-02, pilar-05 | 82 | 0 | [jal-ley-hacienda-municipal.md](./markdown/jalisco/03-leyes-estatales-jalisco/jal-ley-hacienda-municipal.md) |
| `jal-ley-obra-publica` | Ley de Obra Pública del Estado de Jalisco y sus Municipios | pilar-02, pilar-09 | 82 | 0 | [jal-ley-obra-publica.md](./markdown/jalisco/03-leyes-estatales-jalisco/jal-ley-obra-publica.md) |
| `jal-ley-responsabilidades-politicas` | Ley de Responsabilidades Políticas y Administrativas del Estado de Jalisco | pilar-02, pilar-16 | 29 | 0 | [jal-ley-responsabilidades-politicas.md](./markdown/jalisco/03-leyes-estatales-jalisco/jal-ley-responsabilidades-politicas.md) |
| `jal-ley-transparencia` | Ley de Transparencia y Acceso a la Información Pública del Estado de Jalisco y sus Municipios | pilar-02, pilar-10 | 88 | 0 | [jal-ley-transparencia.md](./markdown/jalisco/03-leyes-estatales-jalisco/jal-ley-transparencia.md) |
| `jal-ley-gobierno-admin-municipal` | Ley del Gobierno y la Administración Pública Municipal del Estado de Jalisco | pilar-02, pilar-05 | 67 | 0 | [jal-ley-gobierno-admin-municipal.md](./markdown/jalisco/03-leyes-estatales-jalisco/jal-ley-gobierno-admin-municipal.md) |
| `jal-ley-ipejal` | Ley del Instituto de Pensiones del Estado de Jalisco | pilar-02, pilar-07 | 48 | 0 | [jal-ley-ipejal.md](./markdown/jalisco/03-leyes-estatales-jalisco/jal-ley-ipejal.md) |
| `jal-ley-presupuesto-contabilidad-gasto` | Ley del Presupuesto, Contabilidad y Gasto Público del Estado de Jalisco | pilar-02, pilar-05, pilar-09 | 37 | 0 | [jal-ley-presupuesto-contabilidad-gasto.md](./markdown/jalisco/03-leyes-estatales-jalisco/jal-ley-presupuesto-contabilidad-gasto.md) |
| `jal-ley-servidores-publicos` | Ley para los Servidores Públicos del Estado de Jalisco y sus Municipios | pilar-02, pilar-07 | 61 | 0 | [jal-ley-servidores-publicos.md](./markdown/jalisco/03-leyes-estatales-jalisco/jal-ley-servidores-publicos.md) |
| `jal-reglamento-compras` | Reglamento de la Ley de Compras Gubernamentales, Enajenación y Contratación de Servicios del Estado de Jalisco y sus Municipios | pilar-02, pilar-09 | 47 | 0 | [jal-reglamento-compras.md](./markdown/jalisco/03-leyes-estatales-jalisco/jal-reglamento-compras.md) |
| `jal-reglamento-obra-publica` | Reglamento de la Ley de Obra Pública del Estado de Jalisco y sus Municipios | pilar-02, pilar-09 | 52 | 0 | [jal-reglamento-obra-publica.md](./markdown/jalisco/03-leyes-estatales-jalisco/jal-reglamento-obra-publica.md) |
| `jal-reglamento-presupuesto` | Reglamento de la Ley del Presupuesto, Contabilidad y Gasto Público | pilar-02, pilar-05, pilar-09 | 8 | 0 | [jal-reglamento-presupuesto.md](./markdown/jalisco/03-leyes-estatales-jalisco/jal-reglamento-presupuesto.md) |

### `sat/01-leyes-fiscales-y-portal` (4)

| ID | Titulo Oficial | Pilares | Pags. | Capturas | Transcripcion Markdown |
| :--- | :--- | :--- | ---: | ---: | :--- |
| `cff` | Codigo Fiscal de la Federacion | pilar-03, pilar-16, atipicos | 377 | 10 | [cff.md](./markdown/sat/01-leyes-fiscales-y-portal/cff.md) |
| `lisr` | Ley del Impuesto Sobre la Renta | pilar-03, pilar-07 | 343 | 10 | [lisr.md](./markdown/sat/01-leyes-fiscales-y-portal/lisr.md) |
| `liva` | Ley del Impuesto al Valor Agregado | pilar-03 | 128 | 10 | [liva.md](./markdown/sat/01-leyes-fiscales-y-portal/liva.md) |
| `sat-portal` | Servicio de Administracion Tributaria (CFDI 4.0, 69-B, Nomina) | pilar-03, pilar-07, pilar-16 | 1 | 0 | [sat-portal.md](./markdown/sat/01-leyes-fiscales-y-portal/sat-portal.md) |

### `sevac/01-transparencia-y-evaluacion` (18)

| ID | Titulo Oficial | Pilares | Pags. | Capturas | Transcripcion Markdown |
| :--- | :--- | :--- | ---: | ---: | :--- |
| `conac-nor-01-14-001` | CONAC: a) Norma para armonizar la presentación de la información adicional a la iniciativa de la Ley de Ingresos | pilar-01, pilar-03 | 4 | 3 | [conac-nor-01-14-001.md](./markdown/sevac/01-transparencia-y-evaluacion/conac-nor-01-14-001.md) |
| `conac-nor-01-14-002` | CONAC: b) Norma para armonizar la presentación de la información adicional del Proyecto del Presupuesto de Egresos | pilar-01, pilar-03 | 5 | 4 | [conac-nor-01-14-002.md](./markdown/sevac/01-transparencia-y-evaluacion/conac-nor-01-14-002.md) |
| `conac-nor-01-14-003` | CONAC: c) Norma para la difusión a la ciudadanía de la Ley de Ingresos y del Presupuesto de Egresos | pilar-03 | 3 | 2 | [conac-nor-01-14-003.md](./markdown/sevac/01-transparencia-y-evaluacion/conac-nor-01-14-003.md) |
| `conac-nor-01-14-004` | CONAC: d) Norma para establecer la estructura del Calendario de Ingresos base mensual | pilar-03, pilar-06 | 4 | 3 | [conac-nor-01-14-004.md](./markdown/sevac/01-transparencia-y-evaluacion/conac-nor-01-14-004.md) |
| `conac-nor-01-14-010` | CONAC: e) Norma para establecer la estructura de información de la relación de las cuentas bancarias productivas específicas que se presentan en la cuenta pública, en las cuales se depositen los recursos federales transferidos | pilar-01, pilar-03, pilar-04, pilar-06 | 2 | 1 | [conac-nor-01-14-010.md](./markdown/sevac/01-transparencia-y-evaluacion/conac-nor-01-14-010.md) |
| `conac-nor-01-14-005` | CONAC: f) Norma para establecer la estructura del Calendario del Presupuesto de Egresos base mensual | pilar-03 | 3 | 3 | [conac-nor-01-14-005.md](./markdown/sevac/01-transparencia-y-evaluacion/conac-nor-01-14-005.md) |
| `conac-nor-01-14-007` | CONAC: Normas para establecer la estructura de información del formato del ejercicio y destino de gasto federalizado y reintegros | pilar-01, pilar-03, pilar-06, pilar-12 | 1 | 1 | [conac-nor-01-14-007.md](./markdown/sevac/01-transparencia-y-evaluacion/conac-nor-01-14-007.md) |
| `conac-nor-01-14-006` | CONAC: a) Norma para establecer la estructura de información de montos pagados por ayudas y subsidios | pilar-03, atipicos | 3 | 1 | [conac-nor-01-14-006.md](./markdown/sevac/01-transparencia-y-evaluacion/conac-nor-01-14-006.md) |
| `conac-nor-01-14-008` | CONAC: b) Norma para establecer la estructura de los formatos de información de obligaciones pagadas o garantizadas con fondos federales | pilar-03, pilar-05, pilar-12 | 2 | 2 | [conac-nor-01-14-008.md](./markdown/sevac/01-transparencia-y-evaluacion/conac-nor-01-14-008.md) |
| `conac-nor-01-14-009` | CONAC: c) Norma para establecer la estructura de información del formato de programas con recursos federales por orden de gobierno | pilar-03, pilar-11, pilar-12 | 2 | 1 | [conac-nor-01-14-009.md](./markdown/sevac/01-transparencia-y-evaluacion/conac-nor-01-14-009.md) |
| `conac-nor-01-14-017` | CONAC: d) Norma para establecer la estructura de la información que las entidades federativas deberán presentar respecto al Fondo de Aportaciones para la Educación Tecnológica y de Adultos, y los formatos de presentación | pilar-03, pilar-12 | 10 | 8 | [conac-nor-01-14-017.md](./markdown/sevac/01-transparencia-y-evaluacion/conac-nor-01-14-017.md) |
| `conac-nor-01-14-013` | CONAC: e ) Norma para establecer la estructura de la información que las entidades federativas deberán presentar relativa a las aportaciones federales en materia de salud y los formatos de presentación | pilar-03, pilar-12 | 5 | 5 | [conac-nor-01-14-013.md](./markdown/sevac/01-transparencia-y-evaluacion/conac-nor-01-14-013.md) |
| `conac-nor-01-14-014` | CONAC: f) Normas y modelo de estructura de información relativa a los Fondos de Ayuda Federal para la Seguridad Pública | pilar-03, pilar-12 | 5 | 3 | [conac-nor-01-14-014.md](./markdown/sevac/01-transparencia-y-evaluacion/conac-nor-01-14-014.md) |
| `conac-nor-01-14-015` | CONAC: g) Norma para establecer la estructura de información del formato de aplicación de recursos del Fondo de Aportaciones para el Fortalecimiento de los Municipios y de las Demarcaciones Territoriales del Distrito Federal (FORTAMUN) | pilar-01, pilar-03, pilar-12 | 1 | 1 | [conac-nor-01-14-015.md](./markdown/sevac/01-transparencia-y-evaluacion/conac-nor-01-14-015.md) |
| `conac-nor-01-14-018` | CONAC: h) Lineamientos de información pública financiera para el Fondo de Aportaciones para la Infraestructura Social | pilar-01, pilar-03, pilar-12 | 2 | 1 | [conac-nor-01-14-018.md](./markdown/sevac/01-transparencia-y-evaluacion/conac-nor-01-14-018.md) |
| `conac-nor-01-14-011` | CONAC: a) Norma para establecer el formato para la difusión de los resultados de las evaluaciones de los recursos federales ministrados a las entidades federativas | pilar-03, pilar-11, pilar-12 | 9 | 4 | [conac-nor-01-14-011.md](./markdown/sevac/01-transparencia-y-evaluacion/conac-nor-01-14-011.md) |
| `conac-manual-mif-municipal` | CONAC: Instructivo para el Uso del Módulo de Información Financiera Municipal (SEvAC) | pilar-03, pilar-09 | 27 | 10 | [conac-manual-mif-municipal.md](./markdown/sevac/01-transparencia-y-evaluacion/conac-manual-mif-municipal.md) |
| `itei-jalisco` | ITEI Jalisco — Obligaciones de Transparencia Art. 8 LTAIPEJM | pilar-02, pilar-03, pilar-09 | 5 | 4 | [itei-jalisco.md](./markdown/sevac/01-transparencia-y-evaluacion/itei-jalisco.md) |
