# NeoContaSkills

[![Validate NeoContaSkills](https://github.com/yarkosg/NeoContaSkills/actions/workflows/validate.yml/badge.svg)](https://github.com/yarkosg/NeoContaSkills/actions/workflows/validate.yml)
![Python 3.12](https://img.shields.io/badge/python-3.12-blue)
![Plataformas](https://img.shields.io/badge/plataformas_IA-8-informational)
![Fuentes oficiales](https://img.shields.io/badge/fuentes_oficiales-190%2B-success)

Skill y agentes de IA para **contabilidad gubernamental en México con enfoque en Jalisco** (municipios, OPDs como organismos de agua, DIF municipales, institutos, fideicomisos públicos y entes estatales), construidos sobre un banco normativo local verificable y un motor de auditoría determinista.

El repositorio es además una base reutilizable para diseñar, probar, empaquetar y exportar Skills y Agentes a 8 plataformas de IA desde una sola fuente de verdad.

---

## Contenido

1. [Qué resuelve](#1-qué-resuelve)
2. [Principio rector: sin fuente oficial, no se afirma](#2-principio-rector-sin-fuente-oficial-no-se-afirma)
3. [Componentes](#3-componentes)
4. [Requisitos e instalación](#4-requisitos-e-instalación)
5. [Uso](#5-uso)
6. [Plataformas compatibles](#6-plataformas-compatibles)
7. [Cobertura normativa](#7-cobertura-normativa)
8. [Estructura del repositorio](#8-estructura-del-repositorio)
9. [Calidad y pruebas](#9-calidad-y-pruebas)
10. [Limitaciones conocidas](#10-limitaciones-conocidas)
11. [Contribuir](#11-contribuir)
12. [Aviso](#12-aviso)

---

## 1. Qué resuelve

| Necesidad | Cómo la atiende |
| :--- | :--- |
| Auditar cuenta pública, pólizas o exportaciones de un GRP | Agente **auditor** en solo lectura + motor `audit_grp.py` con 12 controles en aritmética `Decimal` |
| Diseñar o corregir un sistema contable armonizado | Agente **programador** con Matriz de Trazabilidad Normativa por cada regla propuesta |
| Citar la ley o el criterio CONAC exacto | Banco normativo local con transcripción 1:1, búsqueda FTS5 y extracción por artículo o página |
| Usar la misma skill en distintas herramientas de IA | Exportador a 8 plataformas desde un solo `SKILL.md` |

Perfiles atendidos por los playbooks: **Contador**, **Tesorero**, **Director de Obra** y **Desarrollador**.

## 2. Principio rector: sin fuente oficial, no se afirma

Toda observación de auditoría y toda propuesta contable o de código debe apoyarse en una fuente oficial consultada en la sesión. Cada afirmación se documenta con una **Ficha de Fundamentación Oficial**:

| Instrumento y autoridad | Precepto exacto | `source_id`, página, URL oficial, `SHA256` | Cita literal «...» | Comando ejecutado |
| :--- | :--- | :--- | :--- | :--- |

Si el precepto no aparece en el banco local ni en el portal oficial, o falta el parámetro anual en `knowledge/datasets/params/`, la skill y el motor responden **`[NO VERIFICADO EN FUENTE OFICIAL]`** y se abstienen de afirmar o codificar la regla. Las respuestas separan siempre **Verificado**, **Inferencia** y **No verificado**.

Reglas complementarias:

- Importes financieros siempre en `decimal.Decimal` / `NUMERIC(18,2)`; `float` está prohibido.
- Ningún valor anual variable (UMA, topes de compra, tasas municipales, cuotas IPEJAL/IMSS, lista 69-B) se escribe en código: se lee de `knowledge/datasets/params/<ejercicio>.json` o de `--sat-69b`.
- Las reglas completas están en [AGENTS.md](./AGENTS.md) y [rules/AGENTS.md](./rules/AGENTS.md).

## 3. Componentes

### Skill

[`skills/contabilidad-gubernamental-jalisco/`](./skills/contabilidad-gubernamental-jalisco/SKILL.md) — selector de modo, guardrails, 12 referencias modulares (16 pilares, municipios de Jalisco, saneamiento, operaciones atípicas, playbooks por rol y arquitectura GRP), checklist de auditoría y el motor `scripts/audit_grp.py`.

### Agentes

| Agente | Modo | Alcance |
| :--- | :--- | :--- |
| [auditor-contabilidad-jalisco](./agents/auditor-contabilidad-jalisco.md) | `[MODO: AUDITORÍA]` | Dictamen, observaciones ASEJ/CONAC, cuenta pública, CFDI, Ramo 33, deuda, nómina. Nunca modifica código ni pólizas. |
| [programador-contabilidad-jalisco](./agents/programador-contabilidad-jalisco.md) | `[MODO: PROGRAMADOR]` | SQL, matrices de conversión, máquina de momentos contables, RBAC, bloqueo de periodos, multi-ejercicio, almacén PEPS/Costo Promedio, e.firma. |

### Motor de auditoría GRP (`audit_grp.py`)

| Control | Revisa |
| :--- | :--- |
| CTRL-01 | Secuencia de momentos contables y cuadre presupuestal-contable |
| CTRL-02 | Sobregiros presupuestales por fuente y COG |
| CTRL-03 | Segregación bancaria de Ramo 33 y control de rendimientos |
| CTRL-04 | Cancelación de cuentas 8.1/8.2, traspaso de resultado y apertura |
| CTRL-05 | Consistencia cruzada entre estados financieros |
| CTRL-06 | Conciliación bancaria y fondos revolventes |
| CTRL-07 | Deuda pública, RPU SHCP, autorización del Congreso y cuentas de orden |
| CTRL-08 | Segregación de funciones incompatibles y bitácora inmutable |
| CTRL-09 | Bloqueo de periodos cerrados y claves vigentes del ejercicio |
| CTRL-10 | Topes FAIS, destino FORTAMUN y plazos de convenios |
| CTRL-11 | Almacén 1.1.5, conservación documental (6 años, CONAC Archivo Contable) y aislamiento multi-ejercicio |
| CTRL-12 | CFDI cancelado/69-B, anticipos, viáticos, ayudas sociales y cuentas puente heredadas |

Cada hallazgo se liga a las fuentes de `knowledge/manifest.json` que lo sustentan. Con `--strict` el proceso termina con código 1 si hay hallazgos de severidad CRÍTICA o ALTA, lo que permite usarlo en CI.

### Banco normativo (`knowledge/`)

- **1,646 fuentes oficiales** registradas en [`knowledge/sources.json`](./knowledge/sources.json): 145 federales, estatales, de SEvAC y del SAT, y 1,501 municipales (1,071 normas de los 125 municipios desde portales y compendio oficial, y 430 leyes de ingresos, tablas de valores y otras del Congreso). La actualización automática agrega normas; el número exacto está en el catálogo.
- Transcripción a Markdown en `knowledge/markdown/`, organizada en 11 categorías temáticas y una por municipio.
- **125 municipios de Jalisco, cada uno por separado** (`knowledge/markdown/jalisco/municipio-<slug>/`): 1,071 normas de 32 tipos (hacienda, catastro, padrón y licencias, mercados, panteones, rastro, agua, presupuesto, adquisiciones, patrimonio, plantilla, archivo y más) desde portales o el compendio oficial, y la ley de ingresos de los 125 municipios y las tablas de valores de 123, desde el Congreso, por ejercicio. 108 municipios tienen al menos una norma; 17 no se localizaron en fuentes oficiales, con el motivo en la matriz [`knowledge/COBERTURA-MUNICIPAL.md`](./knowledge/COBERTURA-MUNICIPAL.md). La lista está en [`knowledge/municipios-jalisco.json`](./knowledge/municipios-jalisco.json).
- Índice maestro por pilar en [`knowledge/CATALOG.md`](./knowledge/CATALOG.md) (autogenerado).
- Índice SQLite FTS5 insensible a tildes, con extracción por artículo y lectura por página.
- Parámetros anuales con fuente y fecha de consulta en `knowledge/datasets/params/`.

Los PDF, las capturas PNG y el índice SQLite no se versionan: se regeneran con `sync_normativa.py`.

## 4. Requisitos e instalación

- Python 3.12 (la CI usa 3.12).
- [PyMuPDF](https://pypi.org/project/PyMuPDF/) para el pipeline normativo (descarga, transcripción y capturas). El motor de auditoría y el exportador usan solo la biblioteca estándar.

```bash
git clone https://github.com/yarkosg/NeoContaSkills.git
cd NeoContaSkills
python -m pip install pymupdf

# Descarga fuentes oficiales, transcribe, captura y construye el índice FTS5
python scripts/sync_normativa.py --all
```

Opciones útiles de `sync_normativa.py`: `--scope {federal,jalisco,sat,sevac}`, `--id <source_id>`, `--check-only` (detecta cambios sin sobrescribir), `--force` y `--rebuild-index`.

### Actualización automática de Jalisco

El Congreso del Estado cambia la dirección del PDF en cada reforma y deja en línea la versión vieja, así que descargar siempre la misma URL no detecta reformas. [`update_jalisco.py`](./scripts/update_jalisco.py) parte del listado vigente del Congreso y del Periódico Oficial:

```bash
python scripts/update_jalisco.py --check-only   # qué cambió, sin escribir
python scripts/update_jalisco.py                # descarga, controla y registra
```

- **En GitHub:** [`actualizar-normativa.yml`](./.github/workflows/actualizar-normativa.yml) lo ejecuta cada lunes, y a diario del 1 de diciembre al 10 de febrero. Si las pruebas pasan, guarda los cambios en `main`; si algo falla, abre un *issue* con el detalle.
- **Controles:** una descarga que no sea un PDF real, que corresponda a otro municipio o ejercicio, o que pierda más de la mitad del texto se descarta y se conserva la versión anterior.
- **En tu equipo:** `git pull` trae las normas ya revisadas; `python scripts/sync_normativa.py --rebuild-index` regenera el índice de búsqueda. La consulta imprime `AVISO DE VIGENCIA` si pasaron más de 10 días sin verificar o si hay una reforma que el Congreso aún no integra.

Las leyes que solo existen como imagen en el Periódico Oficial se leen con OCR. La primera vez se descarga el idioma español de Tesseract (2.3 MB, con hash fijo) a `~/.cache/neoconta/tessdata`, o a la carpeta que indique `TESSDATA_PREFIX`.

Si usas la skill desde otro directorio de trabajo, define `NEOCONTA_ROOT` con la ruta local del repositorio para que los scripts encuentren `knowledge/`.

## 5. Uso

### Consultar la normatividad

```bash
# Listar documentos de un pilar o categoría
python scripts/query_normativa.py --list --pillar pilar-01

# Buscar términos (FTS5, insensible a tildes)
python scripts/query_normativa.py "depreciacion" --pillar pilar-03

# Extraer un artículo exacto
python scripts/query_normativa.py --source lgcg --article 42 --full

# Normas de un municipio
python scripts/query_normativa.py --list --category municipio-zapopan

# Leer páginas de un manual sin artículos numerados
python scripts/query_normativa.py --read conac-nor-01-07-001 --page 1-2
```

`--strict` devuelve código 2 si la consulta no arroja resultados; `--format json` facilita el consumo desde otros agentes.

### Auditar una exportación GRP

```bash
python skills/contabilidad-gubernamental-jalisco/scripts/audit_grp.py \
  --input tests/fixtures/grp_valid.json \
  --params knowledge/datasets/params/2026.json \
  --format markdown
```

| Opción | Uso |
| :--- | :--- |
| `--input` | JSON exportado del GRP (esquema en `resources/schemas/grp-audit-input.schema.json`) |
| `--params` | Parámetros del ejercicio (esquema en `resources/schemas/fiscal-params.schema.json`) |
| `--sat-69b` | CSV con RFCs de la lista del Art. 69-B CFF |
| `--format` | `markdown` o `json` |
| `--strict` | Código de salida 1 ante hallazgos CRÍTICA o ALTA |

Para un ejercicio nuevo, copia `knowledge/datasets/params/template-ejercicio.json` y llena cada valor con su fuente oficial. Un valor sin fuente se deja vacío: el motor lo reportará como no verificado en lugar de suponerlo.

### Exportar a plataformas de IA

```bash
python scripts/export_platforms.py --all                 # las 8 plataformas en ./dist
python scripts/export_platforms.py --target claude-code --output .
```

### Crear un nuevo Skill, Agente o Plugin

```bash
python scripts/new_item.py skill mi-nuevo-skill --description "Qué hace y cuándo activarlo."
```

Las plantillas y la guía de diseño están en [`design/`](./design/README.md).

## 6. Plataformas compatibles

| Plataforma | Mecanismo |
| :--- | :--- |
| **Antigravity** | `.agents/skills.json`, `.agents/plugins.json`, `AGENTS.md`, `agents/*.md`; instalación global en `~/.gemini/config/{skills,agents}` |
| **Gemini (web, Gems y CLI)** | `GEMINI.md` + `--target gemini`: ZIP para *Customize → Skills*, Gems de hasta 10 archivos y `.gemini/skills/` |
| **Claude Code** | `CLAUDE.md` + `--target claude-code` (`.claude/skills/` y `.claude/agents/`) |
| **Claude (web / Projects)** | `--target claude` |
| **ChatGPT (Custom GPT / Projects)** | `--target chatgpt`; instrucciones compactas validadas a 8,000 caracteres o menos |
| **Codex (OpenAI CLI)** | `AGENTS.md` + `.agents/skills/` vía `--target codex` |
| **Hermes** | Estándar Agent Skills (`SKILL.md`, `AGENTS.md`, `scripts/`, `references/`) |
| **OpenClaw** | `metadata.openclaw` en `SKILL.md` + `--target openclaw` |

<details>
<summary><strong>Gemini web</strong></summary>

```bash
python scripts/export_platforms.py --target gemini
```

Sube `dist/gemini/account-skill/contabilidad-gubernamental-jalisco-gemini.zip` en `gemini.google.com` → *Customize → Skills → Upload*. La guía completa (cuenta web, Gems y CLI) se genera en `dist/gemini/INSTALL-GEMINI.md`.

</details>

<details>
<summary><strong>Antigravity (instalación global en Windows)</strong></summary>

La Junction mantiene la skill apuntando a este repositorio, así que no hay copias que sincronizar:

```powershell
New-Item -ItemType Junction -Path "$env:USERPROFILE\.gemini\config\skills\contabilidad-gubernamental-jalisco" -Target "$PWD\skills\contabilidad-gubernamental-jalisco"
Copy-Item -Force "$PWD\agents\auditor-contabilidad-jalisco.md", "$PWD\agents\programador-contabilidad-jalisco.md" "$env:USERPROFILE\.gemini\config\agents\"
```

</details>

## 7. Cobertura normativa

16 pilares más saneamiento de contabilidades heredadas y operaciones atípicas:

- **Federal:** LGCG; CONAC (plan de cuentas, clasificadores, momentos contables, matrices de conversión, guías); LDF (Formatos 1–7); LCF (Ramo 28 y Ramo 33 FAIS/FORTAMUN); LGRA; SNF.
- **Jalisco:** ASEJ (SIEA, layouts, pliegos, entrega-recepción); Hacienda Municipal; Presupuesto, Contabilidad y Gasto Público; Obra Pública; Compras; IPEJAL; Transparencia (Art. 8 LTAIPEJM); Agua; SIAPA; Catastro.
- **Municipios:** ley de ingresos (con tarifas de agua y servicios de catastro) y tablas de valores catastrales de Bolaños, Cañadas de Obregón, El Salto, Gómez Farías, Guadalajara, Huejúcar, San Martín de Bolaños, San Pedro Tlaquepaque, Santa María de los Ángeles, Tlajomulco de Zúñiga, Tonalá, Totatiche, Villa Guerrero, Zapopan y Zapotlanejo.
- **Fiscal:** CFF (69/69-B), LISR, LIVA, CFDI 4.0, ISR por salarios.
- **Operación:** patrimonio y almacén (1.1.5, PEPS/Costo Promedio), tesorería y conciliación, deuda pública y RPU, juicios y contingencias, control interno, PbR/MIR/SED, SEvAC, e.firma y multi-ejercicio.

El detalle por pilar, con sus `source_id`, está en [`knowledge/CATALOG.md`](./knowledge/CATALOG.md).

## 8. Estructura del repositorio

```text
NeoContaSkills/
├── AGENTS.md, CLAUDE.md, GEMINI.md   # Reglas SSOT y adaptadores por plataforma
├── rules/
│   ├── AGENTS.md                     # Reglas anti-alucinación y anti-slop
│   └── flujo-de-trabajo.md           # Protocolo plan → procede → task → walkthrough
├── .agents/                          # Descubrimiento nativo (skills.json, plugins.json)
├── agents/                           # Agentes auditor y programador
├── skills/contabilidad-gubernamental-jalisco/
│   ├── SKILL.md
│   ├── references/                   # 12 referencias modulares
│   ├── resources/                    # Checklist de auditoría
│   └── scripts/audit_grp.py          # Motor de 12 controles
├── knowledge/                        # Banco normativo (sources, manifest, CATALOG, markdown, params)
├── resources/                        # Prompts de guardrails y esquemas JSON
├── design/                           # Plantillas y diagrama de arquitectura
├── plugins/
├── scripts/                          # sync, update_jalisco, query, export y new_item
└── tests/                            # Validador, pruebas unitarias, fixtures y evals
```

El mapa detallado de archivos y decisiones de arquitectura está en [PROJECT_CONTEXT.md](./PROJECT_CONTEXT.md).

## 9. Calidad y pruebas

```bash
python tests/validate_repo.py              # estructura, anti-slop, placeholders y esquemas JSON
python -m unittest discover -s tests -v    # pruebas unitarias
```

- `validate_repo.py` rechaza marcadores pendientes, rutas locales de usuario, lenguaje promocional en descripciones, reglas de más de 24,000 bytes y `SKILL.md` de más de 300 líneas.
- Las pruebas cubren el motor de auditoría, el exportador, el pipeline normativo y el validador.
- [`tests/evals/`](./tests/evals/README.md) contiene 32 casos de evaluación, incluidos casos trampa que exigen abstenerse y casos de verificación de citas.
- La CI de GitHub Actions ejecuta validación, pruebas y exportación a las 8 plataformas en cada push y pull request a `main`.

## 10. Limitaciones conocidas

Estos puntos dependen del ente auditado o descansan en una lectura que conviene revisar. Cuando falta el dato, el motor y la skill responden `[NO VERIFICADO EN FUENTE OFICIAL]` en lugar de suponer un valor:

| Tema | Situación |
| :--- | :--- |
| Plazo de comprobación de viáticos (días naturales), caducidad interna de cheques y depósitos sin identificar | Son políticas de cada ente, no de una ley general. Se cargan en el archivo de parámetros del ente auditado; mientras falten, los controles CTRL-06 y CTRL-12 se abstienen. Como referencia, `params/2026.json` documenta los plazos legales del cheque (LGTOC arts. 181 y 192), el del Ejecutivo estatal (3 días hábiles) y el de la ASEJ para su propio personal (5 días hábiles preferentes, numeral 31 de su Manual de Viáticos de 2024). |
| Tasas IPEJAL | La tabla del art. 39 de la Ley del IPEJAL termina en 2017 y no se ha reformado; se aplica su último renglón (11.5 % trabajador, 20.5 % patronal), que IPEJAL confirma en su Informe de Actividades 2021. Es una inferencia fundada: no hay publicación de IPEJAL que repita la cifra para 2026. |
| Manual de Viáticos de la ASEJ 2024 | El PDF es imagen escaneada y no entra al índice FTS5; el numeral citado se leyó de la imagen de la página. |
| Tablas de valores catastrales municipales | Se publican como imagen y el OCR confunde importes con números de manzana. El banco registra decreto, fecha, sección, páginas, hash y enlace, sin transcribir valores: se leen en el PDF oficial. |
| Leyes de ingresos leídas por OCR | Llevan la marca `[OCR: CONFIRMAR CIFRA EN LA IMAGEN OFICIAL]` hasta que el Congreso publica el texto y la actualización lo sustituye. |
| Normas municipales cubiertas | Ejercicios 2026 en adelante. No incluye reglamentos internos de los ayuntamientos ni una "ley de tesorería" municipal, que el listado del Congreso no contiene: tesorería se rige por la Ley de Hacienda Municipal y la Ley del Gobierno y la Administración Pública Municipal. |
| Alcance de la actualización automática | Cubre las leyes del Congreso de Jalisco y el Periódico Oficial del Estado. Las fuentes federales, CONAC, SEvAC, SAT y ASEJ se siguen actualizando con `sync_normativa.py`. |
| Vigencia de documentos CONAC | CONAC publica actualizaciones sin calendario fijo. Ejecuta `python scripts/sync_normativa.py --all --check-only` antes de una auditoría (al 20/12/2026 las 128 copias documentales coinciden con su fuente). |

## 11. Contribuir

1. Crea la pieza con `scripts/new_item.py` a partir de las plantillas de `design/templates/`.
2. Respeta las reglas de [AGENTS.md](./AGENTS.md): fundamentación oficial, `Decimal` para importes y cero valores anuales en código.
3. Para agregar una fuente, regístrala en `knowledge/sources.json` con URL oficial, ámbito, categoría y pilares, y ejecuta `sync_normativa.py --id <source_id>`.
4. Si trabajas con un agente (Claude Code, Codex, Antigravity), sigue [rules/flujo-de-trabajo.md](./rules/flujo-de-trabajo.md): plan aprobado con `procede`, checklist y walkthrough con propuesta de commit.
5. Antes de abrir un pull request, `validate_repo.py` y la suite de pruebas deben pasar.

## 12. Aviso

Esta herramienta apoya el trabajo de contadores, auditores y desarrolladores; no sustituye el dictamen de un profesional ni la interpretación oficial de la ASEJ, CONAC, SHCP o el SAT. Verifica siempre la versión vigente de cada instrumento en su fuente oficial antes de emitir una opinión o registrar una operación.
