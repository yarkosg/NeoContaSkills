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
- **Actualizar las leyes de Jalisco (estatales y de los municipios del listado del Congreso) contra el listado vigente del Congreso y el Periódico Oficial:**
  ```bash
  python scripts/update_jalisco.py --check-only   # qué cambió, sin escribir
  python scripts/update_jalisco.py                # descarga, controla y registra
  ```
  Termina con código 0 (al día), 3 (alguna norma requiere revisión y conserva su versión anterior) o 1 (no se pudo verificar). Lo ejecuta también el flujo `.github/workflows/actualizar-normativa.yml`.
- **Actualizar las normas municipales de los 125 municipios desde sus portales y el compendio oficial:**
  ```bash
  python scripts/update_municipal.py --resumen <archivo.md>
  python scripts/update_municipal.py --municipio <slug>   # revisa uno
  ```
  Cada portal tiene tiempo límite y reintentos acotados. Solo se guarda texto que nombra al municipio (o avisa cuando no lo hace), trata la materia del título y no es reforma, iniciativa ni lista de personas. Lo ejecuta el flujo de GitHub Actions los miércoles.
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

## 2. Estructura AI-First (11 Categorías Temáticas, una por Municipio y `CATALOG.md`)

- `CATALOG.md`: Índice maestro autogenerado por pilar (`pilar-01`..`pilar-16`, `saneamiento`, `atipicos`) y por categoría.
- `sources.json`: Catálogo declarativo de **1,646 fuentes oficiales registradas** con `category` y `pillars`. Además de los modos de descarga directa admite `periodico` (ejemplar del Periódico Oficial de Jalisco: OCR si es ley, ficha sin cifras si es tabla catastral) y `manual` (transcripción hecha una vez porque la fuente solo publica `.doc`; el sincronizador no la toca).
- `municipios-jalisco.json`: Municipios que mantiene `update_jalisco.py`, con su nombre oficial. Cada uno tiene su propia categoría `jalisco/municipio-<slug>/`. Son 125.
- `cobertura-municipal.json` y `COBERTURA-MUNICIPAL.md`: estado de cada municipio y tipo de norma (texto guardado, solo enlace o no localizado, con motivo). Los genera `update_municipal.py`; no se editan a mano.
- `manifest.json`: Trazabilidad de última versión (`ETag`, `Last-Modified`, `SHA-256`, `retrieved_at`, `pages`, `captures_count`, `status`). La clave `jalisco` guarda la última verificación, hasta qué día se revisó el Periódico Oficial y las reformas que el Congreso aún no consolida.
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
