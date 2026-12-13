# Banco Normativo Oficial Actualizable (`knowledge/`)

Repositorio local versionado con copias PDF, transcripciones a Markdown, capturas PNG de tablas/reportes/gráficos e índice de búsqueda SQLite FTS5.

## 1. Comandos de Actualización y Consulta

- **Verificar conectividad y cambios sin sobrescribir:**
  ```bash
  python scripts/sync_normativa.py --check-only
  ```
- **Actualizar toda la normatividad oficial vigente (reutilizando copias locales verificables si coinciden en tamaño remoto):**
  ```bash
  python scripts/sync_normativa.py --all
  # Opcional con semilla local verificada:
  python scripts/sync_normativa.py --all --seed-from "C:/ruta/a/copia_local"
  ```
- **Actualizar un ámbito o norma específica:**
  ```bash
  python scripts/sync_normativa.py --scope federal
  python scripts/sync_normativa.py --id lgcg
  ```
- **Listar documentos por pilar o categoría (sin saturar contexto):**
  ```bash
  python scripts/query_normativa.py --list --pillar pilar-01
  python scripts/query_normativa.py --list --category 03-manual-contabilidad-y-matrices
  ```
- **Buscar texto exacto (insensible a tildes FTS5) y leer páginas puntuales:**
  ```bash
  python scripts/query_normativa.py "depreciacion" --scope federal
  python scripts/query_normativa.py --read conac-nor-01-07-001 --page 1-2
  ```

## 2. Estructura AI-First (11 Categorías Temáticas + `CATALOG.md`)

- `CATALOG.md`: Índice maestro autogenerado por pilar (`pilar-01`..`pilar-16`, `saneamiento`, `atipicos`) y por categoría.
- `sources.json`: Catálogo declarativo de **107 fuentes oficiales verificadas** con `category` y `pillars`.
- `manifest.json`: Trazabilidad de última versión (`ETag`, `Last-Modified`, `SHA-256`, `retrieved_at`, `pages`, `captures_count`, `status`).
- `pdfs/<scope>/<category>/<id>.pdf`: Copia local vigente en PDF (descarga directa o conversión archivística de HTML mediante `pymupdf.Story`).
- `markdown/<scope>/<category>/<id>.md`: **Transcripción 1:1 en Markdown por cada PDF** (paginada `<!-- page: N -->` con tablas extraídas, enlaces a capturas y fichas de plantillas Excel ASEJ). Validada automáticamente por `tests/validate_repo.py` y versionada en Git para lectura offline inmediata.
- `datasets/oficiales/<scope>/<category>/`: Plantillas oficiales binarias (`.xlsx` / `.xls` de ASEJ).
- `images/<scope>/<category>/<id>/`: Capturas PNG (`dpi=150`) de tablas, formatos, reportes de ejemplo y gráficos.
- `archive/<id>/`: Histórico automático inmutable cuando cambia el `SHA-256` de una norma.
- `index/normativa.sqlite`: Banco de búsqueda SQLite FTS5 (`unicode61 remove_diacritics 2`) + tabla `sources_meta`, regenerable con `--rebuild-index`.

## 3. Política de Git y Git LFS

Por defecto `.gitignore` excluye los binarios pesados descargados (`pdfs/**/*.pdf`, `datasets/oficiales/`, `images/**/*.png`, `raw_html/`, `archive/`, `index/*.sqlite`) y **versiona el catálogo (`sources.json`), el manifiesto (`manifest.json`), todas las transcripciones Markdown 1:1 (`markdown/**/*.md`), los parámetros dinámicos (`datasets/params/`) y los scripts de sincronización**.

Si tu equipo desea subir los PDFs y capturas PNG directamente al repositorio remoto, habilita **Git LFS**:
```bash
git lfs track "knowledge/pdfs/**/*.pdf" "knowledge/images/**/*.png"
```
y elimina esas líneas de `.gitignore`.
