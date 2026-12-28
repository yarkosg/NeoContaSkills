# PROJECT_CONTEXT.md — Contexto Vivo de `NeoContaSkills`

## 1. Resumen Arquitectónico

Repositorio base para autoría, validación, exportación multiplataforma y evaluación de Skills y Agentes de IA, con implementación productiva del dominio **Contabilidad Gubernamental en México (Jalisco)**.

## 2. Mapa de Directorios

- `.agents/`: Descubrimiento nativo (`skills.json`, `plugins.json`).
- `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `rules/AGENTS.md`: Fuente única de verdad (SSOT) de reglas anti-alucinación, anti-slop y límites (`<= 24,000` bytes).
- `rules/flujo-de-trabajo.md`: Protocolo para agentes que modifican el repositorio (plan → `procede` → `task.md` → `walkthrough.md` con propuesta de commit acumulada). Los artefactos van en `.work/`, ignorada por git.
- `design/`: Guía de diseño, plantillas (`SKILL.template.md`, `agent.template.md`, specs) y diagrama [architecture.drawio](./design/diagrams/architecture.drawio).
- `resources/`: Módulos de guardrails (`prompts/`) y esquemas JSON (`schemas/`).
- `skills/contabilidad-gubernamental-jalisco/`: Skill estándar abierto (`SKILL.md`), 12 referencias modulares (16 pilares + municipios de Jalisco + saneamiento + playbooks + arquitectura GRP), checklist operativo y motor `scripts/audit_grp.py` (12 controles `Decimal` con resolución de fuentes verificadas desde `knowledge/manifest.json`).
- `agents/`: `auditor-contabilidad-jalisco.md` (solo lectura) y `programador-contabilidad-jalisco.md` (ingeniería GRP con Matriz de Trazabilidad Normativa) con frontmatter nativo de subagente (`subagent`, `mainAgent`, `tools`); se instalan globalmente en `~/.gemini/config/agents/` junto con la Junction de la skill en `~/.gemini/config/skills/`.
- `knowledge/`: Banco normativo AI-First organizado en **11 categorías temáticas y una por municipio** (`<scope>/<category>/`, `jalisco/municipio-<slug>/`) con índice maestro [CATALOG.md](./knowledge/CATALOG.md) mapeado a los 16 pilares, `sources.json` (**1,646 fuentes oficiales registradas**), `municipios-jalisco.json` (125 municipios; 108 con normas localizadas), `cobertura-municipal.json` y `COBERTURA-MUNICIPAL.md` (estado por municipio y tipo), `manifest.json`, transcripción 1:1 obligatoria en `markdown/`, `images/`, `datasets/params/` e índice `index/normativa.sqlite` (FTS5 insensible a tildes + `--list` + `--read --page` + `--article` con URL oficial y `SHA256`).
- `scripts/`: `new_item.py`, `export_platforms.py` (8 plataformas; para Gemini genera ZIP web en `dist/gemini/account-skill/`, Gems consolidados `<= 10` archivos en `dist/gemini/gems/`, paquete CLI en `dist/gemini/.gemini/skills/` y `INSTALL-GEMINI.md`), `sync_normativa.py` (descarga, OCR del Periódico Oficial, transcripción e índice), `update_jalisco.py` (detecta reformas y ejercicios nuevos en el Congreso de Jalisco y el Periódico Oficial, controla y revierte lo que no pase), `update_municipal.py` (normas de los 125 municipios desde portales y compendio oficial, con validaciones y cobertura por municipio) y `query_normativa.py` (con soporte `NEOCONTA_ROOT` y `AVISO DE VIGENCIA`).
- `.github/workflows/`: `validate.yml` (validación en push y PR) y `actualizar-normativa.yml` (ejecuta `update_jalisco.py` cada lunes y a diario del 1 de diciembre al 10 de febrero, y `update_municipal.py` los miércoles; guarda en `main` si las pruebas pasan y abre un *issue* si algo requiere revisión).
- `tests/`: `validate_repo.py`, fixtures GRP, 32 casos trampa y de verificación de citas en `evals/` y suite `unittest`.

## 3. Reglas Críticas del Proyecto

1. Todo importe financiero en código usa `decimal.Decimal` / `NUMERIC(18,2)` (prohibido `float`).
2. Cero hardcoding de valores anuales variables (UMA, topes de compra, tasas municipales, cuotas IPEJAL/IMSS, lista 69-B); se leen desde `knowledge/datasets/params/` y `--sat-69b`.
3. Sin fuente oficial verificada, no se afirma ni se propone: toda afirmación de auditoría o propuesta contable/técnica se valida vía `scripts/query_normativa.py` (`--article` / FTS5 / `--read`) incluyendo instrumento, precepto exacto, URL oficial, `SHA256`, cita literal breve `«...»` y Matriz de Trazabilidad Normativa (en propuestas); si falta soporte, se declara `[NO VERIFICADO EN FUENTE OFICIAL]`.
4. Todo cambio debe aprobar `python tests/validate_repo.py` y `python -m unittest discover -s tests -v`.
