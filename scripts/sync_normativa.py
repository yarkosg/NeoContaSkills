#!/usr/bin/env python3
"""Sincronizador oficial de normatividad vigente (PDF + Markdown + PNG + SQLite FTS5).

Descarga normativa desde fuentes oficiales declaradas en knowledge/sources.json,
valida ultimas versiones (ETag, Last-Modified, SHA-256, indice HTML), respalda versiones
previas en knowledge/archive/, conserva copia local en PDF (incluyendo HTML -> PDF via
pymupdf.Story), transcribe a Markdown con tablas, captura PNGs de tablas/reportes/graficos
y reconstruye el indice buscable SQLite FTS5.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import html as html_lib
import http.client
import json
import multiprocessing
import os
import re
import shutil
import sqlite3
import ssl
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

import pymupdf

REPO_ROOT = Path(__file__).resolve().parents[1]
USER_AGENT = "NeoContaSkills-NormativaSync/1.0 (+https://github.com/yarkosg/NeoContaSkills)"
REPORT_KEYWORDS_RE = re.compile(
    r"(formato\s+ldf|matriz\s+de\s+conversi[oó]n|estado\s+de|estado\s+anal[ií]tico|balanza|anexo|cuadro|gr[aá]fica|ejemplo)",
    re.IGNORECASE,
)

# Periodico Oficial "El Estado de Jalisco": sus PDF son imagenes escaneadas de 30 a 220 MB.
PERIODICO_API = "https://apiperiodico.jalisco.gob.mx/api/newspaper/public"
OCR_MARK = "[OCR: CONFIRMAR CIFRA EN LA IMAGEN OFICIAL]"
SIN_TRANSCRIPCION = "[VALORES NO TRANSCRITOS: LEER EN LA IMAGEN OFICIAL]"
OCR_DPI = 300
OCR_MAX_WORKERS = 8
TESSDATA_URL = "https://github.com/tesseract-ocr/tessdata_fast/raw/4.1.0/spa.traineddata"
TESSDATA_SHA256 = "6f2e04d02774a18f01bed44b1111f2cd7f3ba7ac9dc4373cd3f898a40ea6b464"
OCR_MEMBRETE_RE = re.compile(
    r"^(?:(?:GOBIERNO|DE JALISCO|PODER|LEGISLATIVO|SECRETAR[IÍ]A|DEL CONGRESO)\s*)+(?=\s{2}|$)"
)

# Restos del sello pegados antes de un encabezado: "PS ATVO  Artículo 32.- El Municipio..."
OCR_SELLO_RE = re.compile(r"^\S.{0,14}?\s{2}(?=Artículo\s+\d+(?:\s+(?:bis|ter))?\s*[.–-])")


class _AnchorAndTextParser(HTMLParser):
    """Extrae enlaces y texto legible desde HTML oficial."""

    def __init__(self) -> None:
        super().__init__()
        self.links: list[tuple[str, str]] = []
        self.text_parts: list[str] = []
        self._in_a = False
        self._href = ""
        self._a_text: list[str] = []
        self._skip_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        if t in {"script", "style", "noscript"}:
            self._skip_depth += 1
            return
        if self._skip_depth:
            return
        if t in {"p", "br", "div", "li", "tr", "h1", "h2", "h3", "h4"}:
            self.text_parts.append("\n")
        if t == "a":
            self._in_a = True
            self._href = dict(attrs).get("href") or ""
            self._a_text = []

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in {"script", "style", "noscript"} and self._skip_depth > 0:
            self._skip_depth -= 1
            return
        if t == "a" and self._in_a:
            self.links.append((self._href, " ".join(self._a_text).strip()))
            self._in_a = False
        if t in {"p", "div", "li", "tr", "h1", "h2", "h3", "h4"}:
            self.text_parts.append("\n")

    def handle_data(self, data: str) -> None:
        if self._skip_depth:
            return
        clean = " ".join(data.split())
        if clean:
            self.text_parts.append(clean + " ")
            if self._in_a:
                self._a_text.append(clean)


def display_path(path: Path) -> str:
    """Ruta portable (relativa a knowledge/) para fichas Markdown; evita rutas absolutas de la maquina local."""
    posix = path.as_posix()
    idx = posix.rfind("knowledge/")
    return posix[idx:] if idx >= 0 else path.name


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def decode_html_payload(raw_bytes: bytes, content_type: str = "") -> str:
    """Decodifica HTML respetando charset HTTP o meta charset (incluye ISO-8859-1)."""
    match = re.search(r"charset=([A-Za-z0-9_-]+)", content_type, re.IGNORECASE)
    if not match:
        head = raw_bytes[:2048].decode("ascii", errors="ignore")
        match = re.search(r"charset=['\"]?([A-Za-z0-9_-]+)", head, re.IGNORECASE)
    encoding = match.group(1) if match else "utf-8"
    try:
        return raw_bytes.decode(encoding, errors="replace")
    except LookupError:
        return raw_bytes.decode("utf-8", errors="replace")


def http_fetch(
    url: str,
    timeout: int = 30,
    max_retries: int = 3,
    etag: str | None = None,
    last_modified: str | None = None,
    head_only: bool = False,
) -> tuple[int, dict[str, str], bytes]:
    """Ejecuta peticion HTTP(S) con timeouts estrictos y reintentos acotados."""
    ctx = ssl.create_default_context()
    last_exc: Exception | None = None
    for attempt in range(max_retries):
        headers = {"User-Agent": USER_AGENT}
        if etag:
            headers["If-None-Match"] = etag
        if last_modified:
            headers["If-Modified-Since"] = last_modified
        req = urllib.request.Request(url, headers=headers, method="HEAD" if head_only else "GET")
        try:
            with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
                resp_headers = {k.lower(): v for k, v in resp.headers.items()}
                body = b"" if head_only else resp.read()
                return int(resp.status), resp_headers, body
        except urllib.error.HTTPError as err:
            resp_headers = {k.lower(): v for k, v in err.headers.items()} if err.headers else {}
            if err.code == 304:
                return 304, resp_headers, b""
            if err.code == 405 and head_only:
                return http_fetch(url, timeout=timeout, max_retries=1, etag=etag, last_modified=last_modified, head_only=False)
            if err.code in {403, 404, 410}:
                return int(err.code), resp_headers, b""
            last_exc = err
        except (OSError, http.client.HTTPException) as err:  # HTTPException: la conexion se corto a media descarga
            last_exc = err
        if attempt < max_retries - 1:
            time.sleep(0.5 * (attempt + 1))
    raise RuntimeError(f"Fallo HTTP tras {max_retries} intentos para {url}: {last_exc}")


def require_pdf(body: bytes, url: str) -> None:
    """El Congreso responde 200 con una pagina HTML de error cuando falta el archivo: no es una norma."""
    if b"%PDF-" not in body[:1024]:
        raise RuntimeError(f"La respuesta no es un PDF ({len(body)} bytes): {url}")


def discover_pdf_link(base_url: str, html_text: str, link_pattern: str | None = None) -> str | None:
    """Encuentra el enlace PDF mas reciente en una pagina indice HTML."""
    parser = _AnchorAndTextParser()
    parser.feed(html_text)
    regex = re.compile(link_pattern or r"\.pdf(?:$|\?)", re.IGNORECASE)
    candidates: list[str] = []
    for href, _label in parser.links:
        if not href:
            continue
        abs_url = urllib.parse.urljoin(base_url, href.strip())
        if regex.search(abs_url):
            candidates.append(abs_url)
    if not candidates:
        return None
    return candidates[-1]


def html_to_clean_text_and_pdf(html_text: str, title: str, url: str, out_pdf: Path) -> str:
    """Convierte HTML oficial a texto estructurado y genera copia local en PDF con pymupdf.Story."""
    parser = _AnchorAndTextParser()
    parser.feed(html_text)
    raw_text = "\n".join(line.strip() for line in "".join(parser.text_parts).splitlines() if line.strip())
    escaped_title = html_lib.escape(title)
    escaped_url = html_lib.escape(url)
    paragraphs = "".join(f"<p>{html_lib.escape(line)}</p>" for line in raw_text.splitlines()[:400])
    story_html = (
        f"<html><head><meta charset='utf-8'></head><body>"
        f"<h1>{escaped_title}</h1>"
        f"<p><strong>Fuente oficial:</strong> {escaped_url}</p>"
        f"<hr/>{paragraphs or '<p>Sin contenido textual extraible.</p>'}"
        f"</body></html>"
    )
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    try:
        story = pymupdf.Story(html=story_html)
        writer = pymupdf.DocumentWriter(str(out_pdf))
        mediabox = pymupdf.paper_rect("letter")
        where = mediabox + (40, 40, -40, -40)
        more = True
        while more:
            dev = writer.begin_page(mediabox)
            more, _ = story.place(where)
            story.draw(dev, None)
            writer.end_page()
        writer.close()
    except Exception:
        doc = pymupdf.open()
        page = doc.new_page()
        page.insert_text((40, 50), f"{title}\n{url}\n\n{raw_text[:2500]}", fontsize=10)
        doc.save(str(out_pdf))
        doc.close()
    return raw_text


def table_to_markdown(rows: list[list[Any]]) -> str:
    """Convierte filas de una tabla PyMuPDF a tabla Markdown."""
    if not rows:
        return ""
    cleaned = [[(" ".join(str(cell or "").split())).replace("|", "\\|") for cell in row] for row in rows]
    width = max(len(r) for r in cleaned)
    if width == 0:
        return ""
    norm = [r + [""] * (width - len(r)) for r in cleaned]
    header = "| " + " | ".join(norm[0]) + " |"
    sep = "| " + " | ".join(["---"] * width) + " |"
    body = ["| " + " | ".join(r) + " |" for r in norm[1:]]
    return "\n".join([header, sep, *body])


def md_header(source: dict[str, Any], sha256: str, retrieved_at: str, size_line: str) -> list[str]:
    """Frontmatter y encabezado comunes a toda transcripcion del banco."""
    cat = source.get("category") or "00-general"
    pillars_str = ",".join(source.get("pillars", []))
    return [
        "---",
        f"source_id: {source['id']}",
        f"title: {json.dumps(source['title'], ensure_ascii=False)}",
        f"scope: {source['scope']}",
        f"category: {cat}",
        f"pillars: {pillars_str}",
        f"authority: {json.dumps(source['authority'], ensure_ascii=False)}",
        f"url: {source['url']}",
        f"retrieved_at: {retrieved_at}",
        f"sha256: {sha256}",
        size_line,
        "---",
        "",
        f"# {source['title']}",
        "",
        f"- **Fuente oficial:** {source['url']}",
        f"- **Categoria:** `{source['scope']}/{cat}`",
        f"- **Pilares:** `{pillars_str}`",
    ]


def process_pdf_to_md_and_images(
    pdf_path: Path,
    md_path: Path,
    img_dir: Path,
    source: dict[str, Any],
    sha256: str,
    retrieved_at: str,
    max_captures: int = 40,
) -> dict[str, Any]:
    """Transcribe un PDF a Markdown y captura PNGs de tablas, formatos, reportes y graficos."""
    md_path.parent.mkdir(parents=True, exist_ok=True)
    img_dir.mkdir(parents=True, exist_ok=True)
    for old in img_dir.iterdir():  # se conserva la carpeta: OneDrive la marca de solo lectura y no deja borrarla
        old.unlink()

    doc = pymupdf.open(str(pdf_path))
    captured_images: list[str] = []
    pages_count = len(doc)
    cat = source.get("category") or "00-general"
    md_sections = md_header(source, sha256, retrieved_at, f"pages: {pages_count}") + [
        f"- **Copia PDF local:** `{display_path(pdf_path)}`",
        "",
    ]

    leidas = [clean_ocr_text(t) for t in ocr_pages(pdf_path)] if source.get("ocr") else []
    if leidas:  # escaneo: cada pagina ya es una imagen y no hace falta capturarla
        max_captures = 0
        md_sections += [f"> {OCR_MARK} Texto leido por OCR de la imagen publicada.", ""]

    captures_done = 0
    deep_tables = pages_count <= 120
    for idx, page in enumerate(doc, start=1):
        text = leidas[idx - 1] if leidas else page.get_text("text").strip()
        embedded_imgs = page.get_images(full=False)
        drawings = page.get_drawings()
        has_graphics = bool(embedded_imgs) or len(drawings) >= 8
        has_report_kw = bool(REPORT_KEYWORDS_RE.search(text))

        tables_md: list[str] = []
        has_tables = False
        if deep_tables or (captures_done < max_captures and (has_report_kw or has_graphics)):
            try:
                finder = page.find_tables()
                if finder and finder.tables:
                    has_tables = True
                    for tbl in finder.tables:
                        extracted = tbl.extract()
                        t_md = table_to_markdown(extracted)
                        if t_md:
                            tables_md.append(t_md)
            except Exception:
                has_tables = False

        page_captures: list[Path] = []
        if captures_done < max_captures and (has_tables or has_graphics or has_report_kw):
            tag = "table" if has_tables else ("format" if has_report_kw else "graphic")
            png_path = img_dir / f"page_{idx:03d}_{tag}.png"
            pix = page.get_pixmap(dpi=150)
            pix.save(str(png_path))
            page_captures.append(png_path)
            captured_images.append(png_path.as_posix())
            captures_done += 1

        md_sections.append(f"<!-- page: {idx} -->")
        md_sections.append(f"## Pagina {idx}")
        md_sections.append("")
        if text:
            md_sections.append(text)
            md_sections.append("")
        for t_idx, t_md in enumerate(tables_md, start=1):
            md_sections.append(f"### Tabla {t_idx} (Pagina {idx})")
            md_sections.append(t_md)
            md_sections.append("")
        for cap in page_captures:
            rel = Path("..") / ".." / ".." / "images" / source["scope"] / cat / source["id"] / cap.name
            md_sections.append(f"![Captura Pagina {idx}]({rel.as_posix()})")
            md_sections.append("")

    doc.close()
    md_path.write_text("\n".join(md_sections), encoding="utf-8")
    return {"pages": pages_count, "captures": captured_images}


def tessdata_dir() -> str:
    """Carpeta con el idioma espanol de Tesseract; lo descarga una vez, con hash fijo, si falta."""
    env = os.environ.get("TESSDATA_PREFIX", "").strip()
    folder = Path(env) if env else Path.home() / ".cache" / "neoconta" / "tessdata"
    target = folder / "spa.traineddata"
    if not target.exists():
        code, _, body = http_fetch(TESSDATA_URL, timeout=60)
        if code != 200 or sha256_bytes(body) != TESSDATA_SHA256:
            raise RuntimeError(f"Descarga de idioma OCR no valida (HTTP {code}): {TESSDATA_URL}")
        folder.mkdir(parents=True, exist_ok=True)
        target.write_bytes(body)
    return str(folder)


def clean_ocr_text(raw: str) -> str:
    """Quita el membrete lateral del Congreso, los huecos de maquetacion y los renglones sin contenido."""
    lines: list[str] = []
    for line in raw.splitlines():
        line = re.sub(r"\s{2,}", "  ", OCR_MEMBRETE_RE.sub("", line.strip())).strip()
        line = OCR_SELLO_RE.sub("", line)
        if len(re.findall(r"\w", line)) >= 2:
            lines.append(line)
    return "\n".join(lines)


def _ocr_page(job: tuple[str, int, str, int]) -> str:
    pdf_path, index, tessdata, giro = job
    with pymupdf.open(pdf_path) as doc, pymupdf.open() as derecha:
        page = doc[index]
        if page.rotation or giro:  # se vuelve a pintar: en una hoja girada las palabras salen en desorden
            pix = page.get_pixmap(matrix=pymupdf.Matrix(OCR_DPI / 72, OCR_DPI / 72).prerotate(giro))
            page = derecha.new_page(width=pix.width * 72 / OCR_DPI, height=pix.height * 72 / OCR_DPI)
            page.insert_image(page.rect, pixmap=pix)
        text_page = page.get_textpage_ocr(flags=0, language="spa", dpi=OCR_DPI, full=True, tessdata=tessdata)
        return page.get_text(textpage=text_page, sort=True)


def ocr_pages(pdf_path: Path, giro: int = 0, hojas: list[int] | None = None) -> list[str]:
    """Lee por OCR, en paralelo, las hojas pedidas (o todas) de un PDF escaneado, giradas `giro` grados."""
    os.environ.setdefault("OMP_THREAD_LIMIT", "1")  # un hilo por proceso: el paralelismo va por pagina
    tessdata = tessdata_dir()
    with pymupdf.open(pdf_path) as doc:
        jobs = [(str(pdf_path), i, tessdata, giro) for i in (range(len(doc)) if hojas is None else hojas)]
    workers = min(OCR_MAX_WORKERS, os.cpu_count() or 1)
    with concurrent.futures.ProcessPoolExecutor(workers, mp_context=multiprocessing.get_context("spawn")) as pool:
        return list(pool.map(_ocr_page, jobs))


def process_periodico_to_md(
    body: bytes,
    md_path: Path,
    source: dict[str, Any],
    ejemplar: dict[str, Any],
    sha256: str,
    retrieved_at: str,
) -> int:
    """Registra un ejemplar del Periodico Oficial: con OCR si es una ley; sin cifras si son tablas de valores.

    Los planos y tablas catastrales no se transcriben: el OCR confunde importes con numeros de manzana.
    El PDF no se conserva por su tamano; quedan el hash y el enlace oficial.
    """
    descripcion = " ".join(str(ejemplar["description"]).split())
    fd, tmp_name = tempfile.mkstemp(suffix=".pdf")
    try:
        with os.fdopen(fd, "wb") as tmp:
            tmp.write(body)
        with pymupdf.open(tmp_name) as doc:
            pages = len(doc)
        if source.get("ocr"):
            sections = [f"> {OCR_MARK} Texto leido por OCR de la imagen publicada.", ""]
            for num, text in enumerate(ocr_pages(Path(tmp_name)), start=1):
                sections += [f"<!-- page: {num} -->", f"## Pagina {num}", "", clean_ocr_text(text), ""]
        else:
            sections = [
                "<!-- page: 1 -->",
                "## Ficha del decreto",
                "",
                descripcion,
                "",
                f"{SIN_TRANSCRIPCION} El decreto se publico como imagen escaneada de {pages} paginas. "
                "Los valores unitarios de suelo y construccion se leen en el PDF oficial.",
                "",
            ]
    finally:
        os.unlink(tmp_name)
    header = md_header(source, sha256, retrieved_at, f"pages: {pages}") + [
        f"- **PDF oficial:** {ejemplar['link']}",
        f"- **Publicacion:** Periodico Oficial El Estado de Jalisco, {ejemplar['post_date']}, "
        f"tomo {ejemplar['volume']}, numero {ejemplar['number']}, seccion {ejemplar['section']}",
        f"- **Sumario oficial:** {descripcion}",
        "",
    ]
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text("\n".join(header + sections), encoding="utf-8")
    return pages


def build_seed_index(seed_dir: Path | None) -> dict[str, Path]:
    """Construye indice {nombre_archivo_minusculas: Path} desde una carpeta local."""
    if not seed_dir or not seed_dir.exists():
        return {}
    mapping: dict[str, Path] = {}
    for p in seed_dir.rglob("*"):
        if p.is_file():
            mapping[p.name.lower()] = p
    return mapping


def inspect_xlsx_sheets(bin_path: Path) -> list[str]:
    """Extrae nombres de hojas de un .xlsx usando zipfile + XML stdlib."""
    if bin_path.suffix.lower() != ".xlsx":
        return []
    try:
        with zipfile.ZipFile(bin_path, "r") as zf:
            if "xl/workbook.xml" not in zf.namelist():
                return []
            xml_bytes = zf.read("xl/workbook.xml")
        root_xml = ET.fromstring(xml_bytes)
        sheets: list[str] = []
        for elem in root_xml.iter():
            if elem.tag.endswith("sheet") and elem.attrib.get("name"):
                sheets.append(elem.attrib["name"])
        return sheets
    except Exception:
        return []


def process_binary_to_md(
    bin_path: Path,
    md_path: Path,
    source: dict[str, Any],
    sha256: str,
    retrieved_at: str,
    size_bytes: int,
) -> dict[str, Any]:
    """Genera ficha Markdown indexable para binarios oficiales (.xlsx/.xls)."""
    md_path.parent.mkdir(parents=True, exist_ok=True)
    sheets = inspect_xlsx_sheets(bin_path)
    lines = md_header(source, sha256, retrieved_at, f"size_bytes: {size_bytes}") + [
        f"- **Archivo oficial local:** `{display_path(bin_path)}`",
        f"- **Formato:** `{bin_path.suffix.lower()}` ({size_bytes} bytes)",
        "",
        "<!-- page: 1 -->",
        "## Ficha Tecnica de Plantilla Oficial",
        "",
    ]
    if sheets:
        lines.append("### Hojas incluidas en el libro Excel")
        lines.append("")
        for sname in sheets:
            lines.append(f"- {sname}")
        lines.append("")
    else:
        lines.append("Plantilla oficial binaria registrada y validada por SHA-256.")
        lines.append("")
    md_path.write_text("\n".join(lines), encoding="utf-8")
    return {"pages": 1, "captures": [], "sheets": sheets}


PILLAR_NAMES = {
    "pilar-01": "Pilar 1 — Marco Federal (LGCG, CONAC, LDF, LCF)",
    "pilar-02": "Pilar 2 — Marco Local Jalisco (Fiscalizacion, ASEJ, Hacienda, Obra, Compras)",
    "pilar-03": "Pilar 3 — Fiscal SAT, Control Patrimonial y SEvAC",
    "pilar-04": "Pilar 4 — Auditoria Logica GRP, Matrices, EEFF y Cierre",
    "pilar-05": "Pilar 5 — Deuda Publica, RPU y Contingencias",
    "pilar-06": "Pilar 6 — Tesoreria, Bancos y Reintegros",
    "pilar-07": "Pilar 7 — Nomina, Seguridad Social e IPEJAL",
    "pilar-08": "Pilar 8 — Control Interno, Bitacora y Entrega-Recepcion",
    "pilar-09": "Pilar 9 — Tipos de Ente en Jalisco (Municipios, OPDs, Fideicomisos)",
    "pilar-10": "Pilar 10 — Periodos Contables y Versionado de Catalogos",
    "pilar-11": "Pilar 11 — PbR, MIR y Evaluacion del Desempeno (SED)",
    "pilar-12": "Pilar 12 — Reglas de Fondos (FAIS, FORTAMUN) y Convenios",
    "pilar-13": "Pilar 13 — Bienes Inmuebles, Catastro, Dominio y Bajas",
    "pilar-14": "Pilar 14 — Almacenes, Inventarios y Costeo",
    "pilar-15": "Pilar 15 — Responsabilidades (LGRA) y Pliegos ASEJ",
    "pilar-16": "Pilar 16 — Resguardo Digital (Art. 42-43 LGCG), e.firma y Multi-Ejercicio",
    "saneamiento": "Saneamiento Heredado y Transicion Trienal",
    "atipicos": "Operaciones Atipicas (Anticipos, Viaticos, Ayudas, Arrendamientos)",
}


def generate_catalog_md(root: Path, sources_cfg: dict[str, Any], manifest: dict[str, Any]) -> Path:
    """Genera knowledge/CATALOG.md agrupado por pilar y por categoria semantica."""
    catalog_path = root / "knowledge" / "CATALOG.md"
    m_sources = manifest.get("sources", {})
    all_sources = [s for s in sources_cfg.get("sources", []) if s.get("enabled", True)]

    lines = [
        "# Catalogo Maestro AI-First del Banco Normativo (`knowledge/`)",
        "",
        f"> **Fuentes registradas:** {len(all_sources)} | **Ultima actualizacion:** {manifest.get('updated_at') or 'pendiente'}",
        "> Archivo autogenerado por `scripts/sync_normativa.py`. No editar manualmente.",
        "",
        "## Flujo Rapido de Consulta para IA / Skill / Agente",
        "",
        "```bash",
        "# 1. Listar documentos de un pilar o categoria sin cargar texto completo",
        "python scripts/query_normativa.py --list --pillar pilar-01",
        "python scripts/query_normativa.py --list --category 03-manual-contabilidad-y-matrices",
        "",
        "# 2. Buscar terminos (insensible a tildes) filtrando por pilar o categoria",
        "python scripts/query_normativa.py \"depreciacion\" --pillar pilar-03",
        "",
        "# 3. Leer paginas exactas de un documento sin saturar contexto",
        "python scripts/query_normativa.py --read conac-nor-01-07-001 --page 1-2",
        "```",
        "",
        "## 1. Mapa Rapido por Pilar",
        "",
        "| Pilar | Fuentes | Documentos Clave (`source_id`) | Consulta Rapida |",
        "| :--- | ---: | :--- | :--- |",
    ]

    by_pillar: dict[str, list[dict[str, Any]]] = {}
    for s in all_sources:
        for p in s.get("pillars", []):
            by_pillar.setdefault(p, []).append(s)

    ordered_pillars = list(PILLAR_NAMES.keys()) + sorted(k for k in by_pillar if k not in PILLAR_NAMES)
    for p in ordered_pillars:
        items = by_pillar.get(p, [])
        if not items:
            continue
        pname = PILLAR_NAMES.get(p, p)
        sample_ids = ", ".join(f"`{it['id']}`" for it in items[:4])
        if len(items) > 4:
            sample_ids += f" (+{len(items) - 4})"
        lines.append(f"| **{pname}** | {len(items)} | {sample_ids} | `query_normativa.py --list --pillar {p}` |")

    lines.extend(["", "## 2. Inventario Completo por Categoria Tematica", ""])

    grouped: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for s in all_sources:
        key = (s.get("scope", "general"), s.get("category") or "00-general")
        grouped.setdefault(key, []).append(s)

    for (sc, cat) in sorted(grouped.keys()):
        items = grouped[(sc, cat)]
        lines.append(f"### `{sc}/{cat}` ({len(items)})")
        lines.append("")
        lines.append("| ID | Titulo Oficial | Pilares | Pags. | Capturas | Transcripcion Markdown |")
        lines.append("| :--- | :--- | :--- | ---: | ---: | :--- |")
        for it in items:
            sid = it["id"]
            meta = m_sources.get(sid, {})
            pillars_txt = ", ".join(it.get("pillars", []))
            pages = meta.get("pages", "-")
            caps = meta.get("captures_count", "-")
            md_rel = meta.get("md_path") or f"knowledge/markdown/{sc}/{cat}/{sid}.md"
            md_link = "./" + md_rel.removeprefix("knowledge/") if (root / md_rel).exists() else "(pendiente)"
            if md_link.startswith("./"):
                md_cell = f"[{sid}.md]({md_link})"
            else:
                md_cell = md_link
            clean_title = it["title"].replace("|", "/")
            lines.append(f"| `{sid}` | {clean_title} | {pillars_txt} | {pages} | {caps} | {md_cell} |")
        lines.append("")

    catalog_path.write_text("\n".join(lines), encoding="utf-8")
    return catalog_path


def rebuild_fts_index(root: Path, manifest: dict[str, Any], sources_cfg: dict[str, Any] | None = None) -> Path:
    """Reconstruye el banco de busqueda SQLite FTS5 (sin sensibilidad a tildes) y CATALOG.md."""
    if sources_cfg is None:
        sources_cfg = load_json(root / "knowledge" / "sources.json", {"sources": []})
    src_map = {s["id"]: s for s in sources_cfg.get("sources", [])}

    index_path = root / "knowledge" / "index" / "normativa.sqlite"
    index_path.parent.mkdir(parents=True, exist_ok=True)
    if index_path.exists():
        index_path.unlink()

    conn = sqlite3.connect(str(index_path))
    try:
        conn.execute(
            "CREATE TABLE sources_meta ("
            "source_id TEXT PRIMARY KEY, scope TEXT, category TEXT, pillars TEXT, "
            "title TEXT, authority TEXT, url TEXT, pages INTEGER, captures_count INTEGER, "
            "md_path TEXT, pdf_path TEXT, binary_path TEXT, status TEXT)"
        )
        conn.execute(
            "CREATE VIRTUAL TABLE docs_fts USING fts5("
            "source_id, scope, category, pillars, title, page, md_path, content, "
            "tokenize='unicode61 remove_diacritics 2')"
        )
        for src_id, meta in manifest.get("sources", {}).items():
            sdef = src_map.get(src_id, {})
            sc = meta.get("scope") or sdef.get("scope", "")
            cat = meta.get("category") or sdef.get("category", "00-general")
            pillars_list = meta.get("pillars") or sdef.get("pillars", [])
            pillars_str = ",".join(pillars_list) if isinstance(pillars_list, list) else str(pillars_list)
            md_rel = meta.get("md_path")

            conn.execute(
                "INSERT OR REPLACE INTO sources_meta VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    src_id,
                    sc,
                    cat,
                    pillars_str,
                    meta.get("title") or sdef.get("title", ""),
                    meta.get("authority") or sdef.get("authority", ""),
                    meta.get("url") or sdef.get("url", ""),
                    int(meta.get("pages") or 0),
                    int(meta.get("captures_count") or 0),
                    md_rel or "",
                    meta.get("pdf_path") or "",
                    meta.get("binary_path") or "",
                    meta.get("status") or "",
                ),
            )
            if not md_rel:
                continue
            md_abs = root / md_rel
            if not md_abs.exists():
                continue
            raw_md = md_abs.read_text(encoding="utf-8")
            chunks = re.split(r"<!--\s*page:\s*(\d+)\s*-->", raw_md)
            if len(chunks) <= 1:
                conn.execute(
                    "INSERT INTO docs_fts (source_id, scope, category, pillars, title, page, md_path, content) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (src_id, sc, cat, pillars_str, meta.get("title", ""), "1", md_rel, raw_md),
                )
            else:
                for i in range(1, len(chunks), 2):
                    page_num = chunks[i]
                    page_body = chunks[i + 1].strip() if i + 1 < len(chunks) else ""
                    if page_body:
                        conn.execute(
                            "INSERT INTO docs_fts (source_id, scope, category, pillars, title, page, md_path, content) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                            (src_id, sc, cat, pillars_str, meta.get("title", ""), page_num, md_rel, page_body),
                        )
        conn.commit()
    finally:
        conn.close()

    generate_catalog_md(root, sources_cfg, manifest)
    return index_path


def load_json(path: Path, default: dict[str, Any]) -> dict[str, Any]:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sync_sources(
    root: Path,
    scope: str | None = None,
    source_id: str | None = None,
    check_only: bool = False,
    force: bool = False,
    rebuild_index: bool = False,
    timeout: int = 30,
    max_retries: int = 3,
    max_captures: int = 40,
    seed_from: Path | None = None,
    offline_seed: bool = False,
    reindex: bool = True,
) -> dict[str, Any]:
    """Ejecuta la sincronizacion normativa completa sobre las fuentes seleccionadas.

    Con reindex=False el catalogo y el indice quedan a cargo de quien llama (sincroniza varias fuentes seguidas).
    """
    sources_cfg = load_json(root / "knowledge" / "sources.json", {"sources": []})
    manifest = load_json(root / "knowledge" / "manifest.json", {"schema_version": "1.0.0", "updated_at": None, "sources": {}})
    manifest_sources: dict[str, Any] = manifest.setdefault("sources", {})
    seed_index = build_seed_index(seed_from)

    selected = [
        s
        for s in sources_cfg.get("sources", [])
        if s.get("enabled", True)
        and (scope is None or s.get("scope") == scope)
        and (source_id is None or s.get("id") == source_id)
    ]

    results: list[dict[str, Any]] = []
    for src in selected:
        sid = src["id"]
        sc = src["scope"]
        cat = src.get("category") or "00-general"
        pillars = src.get("pillars", [])
        prev = manifest_sources.get(sid, {})
        if src.get("fetch_mode") == "municipal":  # las mantiene update_municipal.py
            results.append({"id": sid, "status": "municipal", "url": src["url"]})
            continue
        now_ts = utc_now_iso()

        pdf_rel = Path("knowledge") / "pdfs" / sc / cat / f"{sid}.pdf"
        md_rel = Path("knowledge") / "markdown" / sc / cat / f"{sid}.md"
        img_rel = Path("knowledge") / "images" / sc / cat / sid
        pdf_abs = root / pdf_rel
        md_abs = root / md_rel
        img_abs = root / img_rel

        if check_only:
            try:
                status_code, hdrs, _ = http_fetch(
                    src["url"],
                    timeout=timeout,
                    max_retries=max_retries,
                    etag=prev.get("etag"),
                    last_modified=prev.get("last_modified"),
                    head_only=True,
                )
                state = "unchanged" if status_code == 304 else ("reachable" if status_code == 200 else f"http_{status_code}")
                results.append({"id": sid, "status": state, "http_status": status_code, "url": src["url"]})
            except Exception as exc:
                results.append({"id": sid, "status": "error", "error": str(exc), "url": src["url"]})
            continue

        try:
            mode = src["fetch_mode"]
            target_url = src["url"]
            etag_arg = None if force else prev.get("etag")
            lm_arg = None if force else prev.get("last_modified")

            if mode == "manual":  # archivo oficial convertido a mano (p. ej. un .doc sin PDF)
                results.append({"id": sid, "status": "manual", "url": target_url})
                continue

            if mode == "periodico":
                find_url = f"{PERIODICO_API}/find?id={target_url.rstrip('/').rsplit('/', 1)[-1]}"
                code, _, body = http_fetch(find_url, timeout=timeout, max_retries=max_retries)
                if code != 200:
                    raise RuntimeError(f"HTTP {code} en {find_url}")
                ejemplar = json.loads(body)["result"]
                if not force and md_abs.exists() and prev.get("version_periodico") == ejemplar["updated_at"]:
                    manifest_sources[sid] = {**prev, "last_checked_at": now_ts, "status": "current"}
                    results.append({"id": sid, "status": "unchanged", "url": target_url})
                    continue
                pdf_url = urllib.parse.quote(ejemplar["link"], safe=":/?=&%")
                if urllib.parse.urlparse(pdf_url).netloc != urllib.parse.urlparse(PERIODICO_API).netloc:
                    raise RuntimeError(f"Enlace fuera del dominio oficial: {pdf_url}")
                code, _, body = http_fetch(pdf_url, timeout=timeout, max_retries=max_retries)
                if code != 200:
                    raise RuntimeError(f"HTTP {code} en {pdf_url}")
                require_pdf(body, pdf_url)
                new_hash = sha256_bytes(body)
                pages = process_periodico_to_md(body, md_abs, src, ejemplar, new_hash, now_ts)
                manifest_sources[sid] = {
                    "id": sid,
                    "scope": sc,
                    "category": cat,
                    "pillars": pillars,
                    "title": src["title"],
                    "authority": src["authority"],
                    "url": target_url,
                    "status": "updated",
                    "version_periodico": ejemplar["updated_at"],
                    "ocr": bool(src.get("ocr")),
                    "sha256": new_hash,
                    "retrieved_at": now_ts,
                    "last_checked_at": now_ts,
                    "pages": pages,
                    "md_path": md_rel.as_posix(),
                    "captures_count": 0,
                }
                results.append({"id": sid, "status": "updated", "pages": pages, "captures": 0})
                continue

            if mode == "html_pdf_index":
                code, hdrs, body = http_fetch(target_url, timeout=timeout, max_retries=max_retries)
                if code != 200:
                    raise RuntimeError(f"HTTP {code} en indice {target_url}")
                html_text = decode_html_payload(body, hdrs.get("content-type", ""))
                raw_path = root / "knowledge" / "raw_html" / sc / f"{sid}_index.html"
                raw_path.parent.mkdir(parents=True, exist_ok=True)
                raw_path.write_text(html_text, encoding="utf-8")
                discovered = discover_pdf_link(target_url, html_text, src.get("link_pattern"))
                if not discovered:
                    manifest_sources[sid] = {
                        **prev,
                        "id": sid,
                        "scope": sc,
                        "title": src["title"],
                        "url": target_url,
                        "status": "manual_required",
                        "last_checked_at": now_ts,
                        "error": "No se encontro enlace PDF automatico en pagina indice",
                    }
                    results.append({"id": sid, "status": "manual_required", "url": target_url})
                    continue
                target_url = discovered
                mode = "pdf"

            out_fname = src.get("output_filename") or Path(urllib.parse.urlparse(target_url).path).name or f"{sid}.bin"
            bin_rel = Path("knowledge") / "datasets" / "oficiales" / sc / cat / out_fname
            bin_abs = root / bin_rel

            # Reutilizacion inteligente de semilla local si coincide con tamano remoto (o modo offline_seed)
            used_seed = False
            seed_name = str(src.get("seed_filename") or Path(urllib.parse.urlparse(target_url).path).name).lower()
            seed_path = seed_index.get(seed_name) if mode in {"pdf", "binary"} else None
            if seed_path and seed_path.exists():
                seed_size = seed_path.stat().st_size
                if offline_seed:
                    code, hdrs, body = 200, {}, seed_path.read_bytes()
                    used_seed = True
                else:
                    h_code, h_hdrs, _ = http_fetch(target_url, timeout=timeout, max_retries=max_retries, head_only=True)
                    remote_cl = h_hdrs.get("content-length")
                    if h_code == 200 and remote_cl and remote_cl.isdigit() and int(remote_cl) == seed_size:
                        code, hdrs, body = 200, h_hdrs, seed_path.read_bytes()
                        used_seed = True

            if not used_seed:
                code, hdrs, body = http_fetch(
                    target_url,
                    timeout=timeout,
                    max_retries=max_retries,
                    etag=etag_arg,
                    last_modified=lm_arg,
                    head_only=False,
                )

            target_local_ok = (bin_abs.exists() if mode == "binary" else pdf_abs.exists()) and md_abs.exists()
            if code == 304 and target_local_ok and not force:
                manifest_sources[sid] = {**prev, "last_checked_at": now_ts, "status": "current"}
                results.append({"id": sid, "status": "unchanged", "url": target_url})
                continue

            if code != 200:
                status_tag = "manual_required" if code == 403 else "error"
                manifest_sources[sid] = {
                    **prev,
                    "id": sid,
                    "scope": sc,
                    "title": src["title"],
                    "url": target_url,
                    "status": status_tag,
                    "http_status": code,
                    "last_checked_at": now_ts,
                }
                results.append({"id": sid, "status": status_tag, "http_status": code, "url": target_url})
                continue

            if mode == "pdf":
                require_pdf(body, target_url)
            new_hash = sha256_bytes(body)
            if not force and prev.get("sha256") == new_hash and target_local_ok:
                manifest_sources[sid] = {
                    **prev,
                    "etag": hdrs.get("etag") or prev.get("etag"),
                    "last_modified": hdrs.get("last-modified") or prev.get("last_modified"),
                    "last_checked_at": now_ts,
                    "status": "current",
                }
                results.append({"id": sid, "status": "unchanged", "url": target_url})
                continue

            # Respaldo historico si existia una version previa diferente
            artifact_abs = bin_abs if mode == "binary" else pdf_abs
            if artifact_abs.exists() and prev.get("sha256") and prev.get("sha256") != new_hash:
                arch_dir = root / "knowledge" / "archive" / sid
                arch_dir.mkdir(parents=True, exist_ok=True)
                stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
                shutil.copy2(artifact_abs, arch_dir / f"{stamp}_{prev['sha256'][:8]}{artifact_abs.suffix}")

            if mode == "binary":
                bin_abs.parent.mkdir(parents=True, exist_ok=True)
                bin_abs.write_bytes(body)
                parsed_info = process_binary_to_md(bin_abs, md_abs, {**src, "url": target_url}, new_hash, now_ts, len(body))
                manifest_sources[sid] = {
                    "id": sid,
                    "scope": sc,
                    "category": cat,
                    "pillars": pillars,
                    "title": src["title"],
                    "authority": src["authority"],
                    "url": target_url,
                    "status": "updated",
                    "etag": hdrs.get("etag"),
                    "last_modified": hdrs.get("last-modified"),
                    "sha256": new_hash,
                    "retrieved_at": now_ts,
                    "last_checked_at": now_ts,
                    "pages": 1,
                    "binary_path": bin_rel.as_posix(),
                    "md_path": md_rel.as_posix(),
                    "captures_count": 0,
                }
                results.append({"id": sid, "status": "updated", "pages": 1, "captures": 0, "seeded": used_seed})
                continue

            pdf_abs.parent.mkdir(parents=True, exist_ok=True)
            if mode == "html":
                html_text = decode_html_payload(body, hdrs.get("content-type", ""))
                raw_path = root / "knowledge" / "raw_html" / sc / f"{sid}.html"
                raw_path.parent.mkdir(parents=True, exist_ok=True)
                raw_path.write_text(html_text, encoding="utf-8")
                html_to_clean_text_and_pdf(html_text, src["title"], target_url, pdf_abs)
            else:
                pdf_abs.write_bytes(body)

            parsed_info = process_pdf_to_md_and_images(
                pdf_abs, md_abs, img_abs, {**src, "url": target_url}, new_hash, now_ts, max_captures=max_captures
            )
            manifest_sources[sid] = {
                "id": sid,
                "scope": sc,
                "category": cat,
                "pillars": pillars,
                "title": src["title"],
                "authority": src["authority"],
                "url": target_url,
                "status": "updated",
                "etag": hdrs.get("etag"),
                "last_modified": hdrs.get("last-modified"),
                "sha256": new_hash,
                "retrieved_at": now_ts,
                "last_checked_at": now_ts,
                "pages": parsed_info["pages"],
                "pdf_path": pdf_rel.as_posix(),
                "md_path": md_rel.as_posix(),
                "captures_count": len(parsed_info["captures"]),
                **({"ocr": True} if src.get("ocr") else {}),
            }
            results.append({"id": sid, "status": "updated", "pages": parsed_info["pages"], "captures": len(parsed_info["captures"]), "seeded": used_seed})

        except Exception as exc:
            manifest_sources[sid] = {
                **prev,
                "id": sid,
                "scope": sc,
                "title": src["title"],
                "url": src["url"],
                "status": "error",
                "last_checked_at": now_ts,
                "error": str(exc),
            }
            results.append({"id": sid, "status": "error", "error": str(exc), "url": src["url"]})

    if not check_only:
        manifest["updated_at"] = utc_now_iso()
        save_json(root / "knowledge" / "manifest.json", manifest)
        if not reindex:
            pass
        elif results or rebuild_index:
            rebuild_fts_index(root, manifest, sources_cfg=sources_cfg)
        else:
            generate_catalog_md(root, sources_cfg, manifest)

    return {"checked": len(selected), "results": results}


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description="Actualiza toda la normatividad oficial en PDF, MD, PNG y SQLite FTS5.")
    parser.add_argument("--all", action="store_true", help="Procesa todas las fuentes habilitadas.")
    parser.add_argument("--scope", choices=["federal", "jalisco", "sat", "sevac"], help="Filtrar por ambito.")
    parser.add_argument("--id", dest="source_id", help="ID especifico de knowledge/sources.json.")
    parser.add_argument("--check-only", action="store_true", help="Solo valida conectividad y cambios sin sobrescribir.")
    parser.add_argument("--force", action="store_true", help="Fuerza re-descarga, transcripcion y capturas.")
    parser.add_argument("--rebuild-index", action="store_true", help="Reconstruye el indice SQLite FTS5.")
    parser.add_argument("--timeout", type=int, default=30, help="Timeout por peticion HTTP en segundos.")
    parser.add_argument("--max-retries", type=int, default=3, help="Reintentos maximos por fuente.")
    parser.add_argument("--max-captures", type=int, default=40, help="Tope maximo de capturas PNG por documento.")
    parser.add_argument("--seed-from", help="Carpeta local para reutilizar archivos oficiales sin re-descargar si coincide tamano remoto.")
    parser.add_argument("--offline-seed", action="store_true", help="Confia en la semilla local sin validar HEAD remoto.")
    parser.add_argument("--root", default=str(REPO_ROOT), help="Raiz del repositorio.")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    seed_dir = Path(args.seed_from).resolve() if args.seed_from else None
    if args.rebuild_index and not (args.all or args.scope or args.source_id):
        manifest = load_json(root / "knowledge" / "manifest.json", {"sources": {}})
        idx = rebuild_fts_index(root, manifest)
        print(f"Indice reconstruido: {idx}")
        return 0

    summary = sync_sources(
        root=root,
        scope=args.scope,
        source_id=args.source_id,
        check_only=args.check_only,
        force=args.force,
        rebuild_index=args.rebuild_index,
        timeout=args.timeout,
        max_retries=args.max_retries,
        max_captures=args.max_captures,
        seed_from=seed_dir,
        offline_seed=args.offline_seed,
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
