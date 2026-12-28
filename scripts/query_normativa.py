#!/usr/bin/env python3
"""CLI AI-First de consulta exacta sobre el banco normativo local (SQLite FTS5 + CATALOG)."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sqlite3
import sys
import unicodedata
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]


def _default_root() -> Path:
    env_root = os.environ.get("NEOCONTA_ROOT", "").strip()
    if env_root:
        candidate = Path(env_root).expanduser().resolve()
        if candidate.exists():
            return candidate
    return REPO_ROOT
MAX_READ_PAGES = 10
DEFAULT_ARTICLE_MAX_CHARS = 4000
OCR_MARK = "[OCR: CONFIRMAR CIFRA EN LA IMAGEN OFICIAL]"  # misma marca que sync_normativa.py
MAX_DIAS_SIN_VERIFICAR = 10
ANY_ARTICLE_HDR_RE = re.compile(
    r"^\s*(?:Art[ií]culo|ART[IÍ]CULO|Art\.)\s+\d+[^\n]{0,40}?(?:\.\-|\.-|\.|[-–—:]|\s|$)"
)
SECTION_END_RE = re.compile(r"^\s*(?:TRANSITORIOS|T[IÍ]TULO\s+[IVXLCDM]+|CAP[IÍ]TULO\s+[IVXLCDM]+)\b")


def _load_manifest_map(root: Path) -> dict[str, dict[str, Any]]:
    """Carga el mapa de fuentes desde knowledge/manifest.json si existe."""
    manifest_path = root / "knowledge" / "manifest.json"
    if not manifest_path.exists():
        return {}
    try:
        payload = json.loads(manifest_path.read_text(encoding="utf-8"))
        sources = payload.get("sources", {})
        return sources if isinstance(sources, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def avisos_vigencia(root: Path, source_ids: set[str], hoy: dt.date | None = None) -> list[str]:
    """Avisa si el texto de Jalisco consultado puede no ser el vigente (ver scripts/update_jalisco.py)."""
    try:
        manifest = json.loads((root / "knowledge" / "manifest.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    fuentes = manifest.get("sources", {})
    municipales = [
        f"AVISO DE VIGENCIA: `{sid}` es norma interna publicada por {fuentes[sid]['authority']}. Vigencia no acreditada: "
        f"la publicacion indica {'el ano ' + str(fuentes[sid]['anio']) + ' (puede ser el de su carga en el portal)' if fuentes[sid].get('anio') else 'ningun ano'}; confirma en la gaceta municipal."
        + (f" Ademas, {fuentes[sid]['aviso']}." if fuentes[sid].get("aviso") else "")
        for sid in sorted(source_ids)
        if fuentes.get(sid, {}).get("origen")
    ]
    estado = manifest.get("jalisco") or {}
    ids = {
        sid
        for sid in source_ids
        if re.search(r"/legislacion/|/seccion/periodico/", str(fuentes.get(sid, {}).get("url", "")))
    }
    if not ids or not estado.get("ultima_verificacion"):
        return municipales
    avisos = municipales + [
        f"AVISO DE VIGENCIA: el decreto {r['decreto']} (Periodico Oficial, {r['fecha']}, {r['url']}) modifica "
        f"`{r['source_id']}` y el texto del Congreso todavia no lo integra."
        for r in estado.get("reformas_sin_consolidar", [])
        if r["source_id"] in ids
    ]
    dias = ((hoy or dt.date.today()) - dt.date.fromisoformat(estado["ultima_verificacion"])).days
    if dias > MAX_DIAS_SIN_VERIFICAR:
        avisos.append(
            f"AVISO DE VIGENCIA: la ultima verificacion contra la fuente oficial fue el {estado['ultima_verificacion']} "
            f"(hace {dias} dias). Ejecuta: python scripts/update_jalisco.py"
        )
    return avisos


def cobertura(root: Path, municipio: str) -> dict[str, Any] | None:
    """Que normas de un municipio estan en el banco, cuales solo tienen enlace y que ley estatal rige si no hay."""
    plano = unicodedata.normalize("NFKD", municipio.lower()).encode("ascii", "ignore").decode()
    slug = re.sub(r"[^a-z0-9]+", "-", plano).strip("-").removeprefix("municipio-")
    data = json.loads((root / "knowledge" / "cobertura-municipal.json").read_text(encoding="utf-8"))
    ficha = data["municipios"].get(slug)
    if not ficha:
        return None
    anuales = sorted(k for k in _load_manifest_map(root) if re.fullmatch(rf"mun-{slug}-(ingresos|catastro)-\d{{4}}", k))
    normas = [{"tipo": k, **t, **ficha["normas"].get(k, {"estado": "no-localizado"})} for k, t in data["tipos"].items()]
    return {"municipio": ficha["nombre"], "verificado": data.get("ultima_verificacion"), "portal": ficha["portal"], "anuales": anuales, "normas": normas}


def cobertura_txt(c: dict[str, Any]) -> str:
    lineas = [
        f"# {c['municipio']}: normas en el banco (revision del {c['verificado']})",
        f"- **Ley de ingresos y tablas de valores:** {', '.join(f'`{s}`' for s in c['anuales']) or 'ninguna'}",
    ]
    if c["portal"].get("incrustado"):
        lineas.append(f"- **Consulta manual:** el portal muestra archivos desde un servicio que no permite leerlos: {c['portal']['incrustado']}")
    for n in c["normas"]:
        if n["estado"] == "texto":
            detalle = f"`{n['source_id']}` ({n.get('anio') or 'sin año declarado'})"
        elif n["estado"] == "solo-enlace":
            detalle = f"solo enlace, {n['motivo']}: {n['url']}"
        elif n["estado"] == "abrogado":
            detalle = f"el portal lo marca abrogado: {n['url']}"
        else:
            detalle = "no localizado en las fuentes oficiales revisadas (no significa que no exista)"
        rige = "" if n["estado"] == "texto" else f". Ley aplicable: {', '.join(f'`{s}`' for s in n['suple'])}"
        lineas.append(f"- **{n['titulo']}:** {detalle}{rige}")
        lineas += [f"  - Tambien publicado: {o['titulo']}: {o['url']}" for o in n.get("otros", [])]
    return "\n".join(lineas)


def format_citation_line(meta: dict[str, Any], location: str) -> str:
    """Construye una linea de cita reproducible con procedencia oficial y hash."""
    parts: list[str] = []
    title = str(meta.get("title") or "").strip()
    authority = str(meta.get("authority") or "").strip()
    if title and authority:
        parts.append(f"{title} ({authority}) — {location}")
    elif title:
        parts.append(f"{title} — {location}")
    else:
        parts.append(location)

    sid = str(meta.get("source_id") or "").strip()
    if sid:
        parts.append(f"source_id: `{sid}`")
    md_path = str(meta.get("md_path") or "").strip()
    if md_path:
        parts.append(f"MD: `{md_path}`")
    url = str(meta.get("url") or "").strip()
    if url:
        parts.append(f"URL: {url}")
    sha = str(meta.get("sha256") or "").strip()
    if sha:
        parts.append(f"SHA256: `{sha[:12]}`")
    if meta.get("ocr"):
        parts.append(OCR_MARK)
    return " | ".join(parts)


def list_sources(
    root: Path,
    scope: str | None = None,
    category: str | None = None,
    pillar: str | None = None,
) -> list[dict[str, Any]]:
    """Lista fuentes disponibles filtradas por ambito, categoria o pilar."""
    db_path = root / "knowledge" / "index" / "normativa.sqlite"
    if not db_path.exists():
        return []

    manifest_map = _load_manifest_map(root)

    sql = (
        "SELECT source_id, scope, category, pillars, title, authority, url, "
        "pages, captures_count, md_path, pdf_path, binary_path, status "
        "FROM sources_meta WHERE 1=1"
    )
    params: list[Any] = []
    if scope:
        sql += " AND scope = ?"
        params.append(scope)
    if category:
        sql += " AND category = ?"
        params.append(category)
    if pillar:
        sql += " AND (',' || pillars || ',') LIKE ?"
        params.append(f"%,{pillar},%")
    sql += " ORDER BY scope, category, source_id"

    conn = sqlite3.connect(str(db_path))
    try:
        rows = conn.execute(sql, params).fetchall()
    finally:
        conn.close()

    items: list[dict[str, Any]] = []
    for r in rows:
        sid = r[0]
        m = manifest_map.get(sid, {})
        items.append(
            {
                "source_id": sid,
                "scope": r[1],
                "category": r[2],
                "pillars": [p for p in str(r[3]).split(",") if p],
                "title": r[4],
                "authority": r[5] or m.get("authority", ""),
                "url": r[6] or m.get("url", ""),
                "pages": r[7],
                "captures_count": r[8],
                "md_path": r[9] or m.get("md_path", ""),
                "pdf_path": r[10] or m.get("pdf_path", ""),
                "binary_path": r[11] or m.get("binary_path", ""),
                "status": r[12] or m.get("status", ""),
                "sha256": m.get("sha256", ""),
                "retrieved_at": m.get("retrieved_at", ""),
                "ocr": bool(m.get("ocr")),
            }
        )
    return items


def query_index(
    root: Path,
    query: str,
    scope: str | None = None,
    category: str | None = None,
    pillar: str | None = None,
    source_id: str | None = None,
    limit: int = 5,
) -> list[dict[str, Any]]:
    """Consulta el indice SQLite FTS5 (insensible a tildes) devolviendo citas exactas y procedencia."""
    db_path = root / "knowledge" / "index" / "normativa.sqlite"
    if not db_path.exists():
        return []

    meta_by_id = {s["source_id"]: s for s in list_sources(root)}

    sql = (
        "SELECT source_id, scope, category, pillars, title, page, md_path, "
        "snippet(docs_fts, 7, '[', ']', '...', 24) AS excerpt "
        "FROM docs_fts WHERE docs_fts MATCH ?"
    )
    params: list[Any] = [query]
    if scope:
        sql += " AND scope = ?"
        params.append(scope)
    if category:
        sql += " AND category = ?"
        params.append(category)
    if pillar:
        sql += " AND (',' || pillars || ',') LIKE ?"
        params.append(f"%,{pillar},%")
    if source_id:
        sql += " AND source_id = ?"
        params.append(source_id)
    sql += " ORDER BY bm25(docs_fts) LIMIT ?"
    params.append(limit)

    conn = sqlite3.connect(str(db_path))
    try:
        rows = conn.execute(sql, params).fetchall()
    finally:
        conn.close()

    results: list[dict[str, Any]] = []
    for r in rows:
        sid = r[0]
        m = meta_by_id.get(sid, {})
        page = r[5]
        item = {
            "source_id": sid,
            "scope": r[1],
            "category": r[2],
            "pillars": [p for p in str(r[3]).split(",") if p],
            "title": r[4],
            "page": page,
            "md_path": r[6],
            "authority": m.get("authority", ""),
            "url": m.get("url", ""),
            "pdf_path": m.get("pdf_path", ""),
            "sha256": m.get("sha256", ""),
            "retrieved_at": m.get("retrieved_at", ""),
            "ocr": m.get("ocr", False),
            "excerpt": r[7],
        }
        item["citation_line"] = format_citation_line(item, f"Página {page}")
        results.append(item)
    return results


def parse_page_range(spec: str, max_span: int = MAX_READ_PAGES, allow_all: bool = False) -> tuple[int, int]:
    """Parsea especificacion de pagina ('3' o '1-4') aplicando tope de contexto."""
    spec = spec.strip()
    if "-" in spec:
        a_s, b_s = spec.split("-", 1)
        start, end = int(a_s), int(b_s)
    else:
        start = end = int(spec)
    if start < 1 or end < start:
        raise ValueError(f"Rango de paginas invalido: {spec}")
    if not allow_all and (end - start + 1) > max_span:
        end = start + max_span - 1
    return start, end


def read_pages(
    root: Path,
    source_id: str,
    page_spec: str = "1",
    allow_all: bool = False,
) -> dict[str, Any]:
    """Lee paginas puntuales de un Markdown transcrito sin saturar el contexto."""
    items = [s for s in list_sources(root) if s["source_id"] == source_id]
    if not items:
        raise FileNotFoundError(f"Fuente no encontrada en indice: {source_id}")
    meta = items[0]
    md_abs = root / meta["md_path"]
    if not md_abs.exists():
        raise FileNotFoundError(f"Archivo Markdown no encontrado: {meta['md_path']}")

    raw_md = md_abs.read_text(encoding="utf-8")
    chunks = re.split(r"<!--\s*page:\s*(\d+)\s*-->", raw_md)
    start_p, end_p = parse_page_range(page_spec, allow_all=allow_all)

    selected: list[dict[str, Any]] = []
    if len(chunks) <= 1:
        selected.append({"page": 1, "content": raw_md})
    else:
        for i in range(1, len(chunks), 2):
            pnum = int(chunks[i])
            if start_p <= pnum <= end_p:
                body = chunks[i + 1].strip() if i + 1 < len(chunks) else ""
                selected.append({"page": pnum, "content": body})

    doc = {
        "source_id": source_id,
        "title": meta["title"],
        "authority": meta.get("authority", ""),
        "url": meta.get("url", ""),
        "md_path": meta["md_path"],
        "pdf_path": meta.get("pdf_path", ""),
        "sha256": meta.get("sha256", ""),
        "retrieved_at": meta.get("retrieved_at", ""),
        "ocr": meta.get("ocr", False),
        "total_pages": meta["pages"],
        "requested": page_spec,
        "pages": selected,
    }
    doc["citation_line"] = format_citation_line(doc, f"Páginas {page_spec}")
    return doc


def _build_article_pattern(article_ref: str) -> re.Pattern[str]:
    """Construye un regex estricto para localizar el encabezado exacto de un articulo."""
    cleaned = re.sub(r"^\s*(?:art[ií]culo|art\.?)\s+", "", article_ref.strip(), flags=re.IGNORECASE)
    cleaned = re.sub(r"\s+", " ", cleaned).strip().rstrip(".-:")
    if not cleaned:
        raise ValueError(f"Referencia de articulo invalida: {article_ref!r}")

    m = re.match(r"^(\d+)(?:o\.?|°|º)?(.*)$", cleaned, flags=re.IGNORECASE)
    if m:
        num = re.escape(m.group(1))
        rest = m.group(2).strip()
        ord_opt = r"(?:o\.?|°|º)?"
        if rest:
            # Permite variantes como "4-A" vs "4o.-A" o "69-B Bis"
            rest_norm = re.escape(rest).replace(r"\-", r"\s*-\s*").replace(r"\ ", r"\s+")
            ident_pat = rf"{num}{ord_opt}\s*{rest_norm}"
        else:
            ident_pat = rf"{num}{ord_opt}"
    else:
        ident_pat = re.escape(cleaned).replace(r"\ ", r"\s+")

    # Exige separador de cierre para evitar que "17" coincida con "170" o "17-A", y "69-B" con "69-B Bis".
    return re.compile(
        rf"^\s*(?:Art[ií]culo|ART[IÍ]CULO|Art\.)\s+({ident_pat})(?=\s*(?:\.\-|\.-|\.|[-–—:]|\s|$))(?![A-Za-z0-9ÁÉÍÓÚÑáéíóúñ-])(?:\s*(?:Bis|Ter|Qu[aá]ter|Quinquies|Sexies))?",
        flags=re.IGNORECASE,
    )


def _article_exact_match_check(line: str, base_pattern: re.Pattern[str], requested_has_latin: bool) -> re.Match[str] | None:
    """Valida coincidencia exacta evitando confundir '69-B' con '69-B Bis' cuando no se pidio sufijo latino."""
    m = base_pattern.match(line)
    if not m:
        return None
    tail = line[m.end(1) :]
    if not requested_has_latin and re.match(r"^\s*(?:Bis|Ter|Qu[aá]ter|Quinquies|Sexies)\b", tail, flags=re.IGNORECASE):
        return None
    # Rechaza si tras el identificador sigue inmediatamente un guion + letra/digito (ej. 17 vs 17-A)
    if re.match(r"^\s*[-–—]\s*[A-Za-z0-9]", tail):
        return None
    # Exige puntuacion de cierre de articulo o fin de linea (evita referencias inline en texto)
    if not re.match(r"^(?:\s*(?:\.\-|\.-|\.|[-–—:]|\s*$))", tail):
        return None
    return m


def extract_article(
    root: Path,
    source_id: str,
    article_ref: str,
    max_chars: int = DEFAULT_ARTICLE_MAX_CHARS,
    full: bool = False,
) -> dict[str, Any]:
    """Extrae el texto verbatim de un articulo especifico con pagina, URL y SHA-256."""
    items = [s for s in list_sources(root) if s["source_id"] == source_id]
    if not items:
        raise FileNotFoundError(f"Fuente no encontrada en indice: {source_id}")
    meta = items[0]
    md_abs = root / meta["md_path"]
    if not md_abs.exists():
        raise FileNotFoundError(f"Archivo Markdown no encontrado: {meta['md_path']}")

    raw_md = md_abs.read_text(encoding="utf-8")
    chunks = re.split(r"<!--\s*page:\s*(\d+)\s*-->", raw_md)
    line_records: list[tuple[int, str]] = []
    if len(chunks) <= 1:
        for ln in raw_md.splitlines():
            line_records.append((1, ln))
    else:
        for i in range(1, len(chunks), 2):
            pnum = int(chunks[i])
            body = chunks[i + 1] if i + 1 < len(chunks) else ""
            for ln in body.splitlines():
                line_records.append((pnum, ln))

    base_pat = _build_article_pattern(article_ref)
    has_latin = bool(re.search(r"\b(?:Bis|Ter|Qu[aá]ter|Quinquies|Sexies)\b", article_ref, flags=re.IGNORECASE))

    candidates: list[tuple[int, int, str, list[str], list[int]]] = []
    total_lines = len(line_records)
    for idx, (pnum, line) in enumerate(line_records):
        if line.strip().startswith("## Pagina "):
            continue
        m = _article_exact_match_check(line, base_pat, has_latin)
        if not m:
            continue

        collected: list[str] = [line.rstrip()]
        pages_seen: list[int] = [pnum]
        j = idx + 1
        while j < total_lines:
            jp, jline = line_records[j]
            stripped = jline.strip()
            if stripped.startswith("## Pagina "):
                j += 1
                continue
            if ANY_ARTICLE_HDR_RE.match(jline) or SECTION_END_RE.match(jline):
                break
            collected.append(jline.rstrip())
            if jp not in pages_seen and stripped:
                pages_seen.append(jp)
            j += 1

        body_text = "\n".join(collected).strip()
        body_text = re.sub(r"\n{3,}", "\n\n", body_text)
        # Prioriza coincidencia sustantiva sobre entradas cortas de indice
        candidates.append((len(body_text), idx, line.strip(), collected, pages_seen))

    base_info: dict[str, Any] = {
        "source_id": source_id,
        "title": meta["title"],
        "authority": meta.get("authority", ""),
        "url": meta.get("url", ""),
        "md_path": meta["md_path"],
        "pdf_path": meta.get("pdf_path", ""),
        "sha256": meta.get("sha256", ""),
        "retrieved_at": meta.get("retrieved_at", ""),
        "ocr": meta.get("ocr", False),
        "requested_article": article_ref,
    }

    if not candidates:
        return {
            **base_info,
            "found": False,
            "pages": [],
            "article_header": "",
            "text": "",
            "truncated": False,
            "citation_line": "",
            "message": f"NO ENCONTRADO EN FUENTE OFICIAL LOCAL: Artículo {article_ref} en {source_id}",
        }

    # Elige la primera coincidencia con cuerpo real (>120 chars) o la de mayor contenido
    substantive = [c for c in candidates if c[0] > 120]
    best = substantive[0] if substantive else max(candidates, key=lambda c: c[0])
    _, _, hdr_line, collected_lines, pages_seen = best

    full_text = re.sub(r"\n{3,}", "\n\n", "\n".join(collected_lines).strip())
    truncated = False
    if not full and len(full_text) > max_chars:
        full_text = full_text[:max_chars].rstrip() + "\n... [Extracto truncado; usa --full para ver el texto completo]"
        truncated = True

    p_label = f"Pág. {pages_seen[0]}" if len(pages_seen) == 1 else f"Págs. {pages_seen[0]}-{pages_seen[-1]}"
    short_hdr = hdr_line[:80].rstrip()
    return {
        **base_info,
        "found": True,
        "pages": pages_seen,
        "article_header": short_hdr,
        "text": full_text,
        "truncated": truncated,
        "citation_line": format_citation_line(base_info, f"Artículo {article_ref} ({p_label})"),
    }


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description="Busca y lee normatividad en el banco local SQLite FTS5.")
    parser.add_argument("query", nargs="?", help="Terminos de busqueda FTS5 (insensible a tildes).")
    parser.add_argument("--scope", choices=["federal", "jalisco", "sat", "sevac"], help="Filtrar por ambito.")
    parser.add_argument("--category", help="Filtrar por categoria tematica (ej. 03-manual-contabilidad-y-matrices).")
    parser.add_argument("--pillar", help="Filtrar por pilar (ej. pilar-01, pilar-12, saneamiento, atipicos).")
    parser.add_argument("--source", dest="source_id", help="Filtrar por source_id.")
    parser.add_argument("--cobertura", metavar="MUNICIPIO", help="Que normas de un municipio hay, cuales faltan y que ley rige en su lugar.")
    parser.add_argument("--list", action="store_true", help="Lista documentos disponibles segun filtros.")
    parser.add_argument("--read", dest="read_id", help="Lee paginas exactas del source_id indicado.")
    parser.add_argument("--article", help="Extrae un articulo exacto (ej. 38, 69-B) de la fuente indicada.")
    parser.add_argument("--full", action="store_true", help="Muestra el articulo completo sin truncamiento.")
    parser.add_argument("--strict", action="store_true", help="Devuelve codigo 2 si la consulta o articulo no arroja resultados.")
    parser.add_argument("--page", default="1", help="Pagina o rango a leer con --read (ej. 5 o 10-12).")
    parser.add_argument("--all-pages", action="store_true", help="Permite leer mas de 10 paginas con --read.")
    parser.add_argument("--limit", type=int, default=5, help="Maximo de resultados en busqueda.")
    parser.add_argument("--format", choices=["text", "json"], default="text", help="Formato de salida.")
    parser.add_argument("--root", default=str(_default_root()), help="Raiz del repositorio.")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    if args.cobertura:
        c = cobertura(root, args.cobertura)
        if args.format == "json":
            print(json.dumps(c, ensure_ascii=False, indent=2))
        else:
            print(cobertura_txt(c) if c else f"'{args.cobertura}' no esta entre los municipios revisados: ver knowledge/COBERTURA-MUNICIPAL.md")
        return 2 if args.strict and not c else 0
    db_path = root / "knowledge" / "index" / "normativa.sqlite"
    if not db_path.exists():
        msg = "Banco normativo no sincronizado aun. Ejecuta: python scripts/sync_normativa.py --all"
        if args.format == "json":
            print(json.dumps({"results": [], "message": msg}, ensure_ascii=False))
        else:
            print(msg)
        return 0

    if args.article:
        target_sid = args.source_id or args.read_id
        if not target_sid:
            parser.error("--article requiere --source <source_id> o --read <source_id>.")
        art = extract_article(root, target_sid, args.article, full=args.full)
        art["avisos"] = avisos_vigencia(root, {target_sid})
        if args.format == "json":
            print(json.dumps(art, ensure_ascii=False, indent=2))
            return 2 if (args.strict and not art["found"]) else 0
        if not art["found"]:
            print(art["message"])
            print(f"Fuente consultada: {art['title']} (`{art['source_id']}`) | URL: {art['url']}")
            print(f"Archivo MD: {art['md_path']}")
            for aviso in art["avisos"]:
                print(aviso)
            return 2 if args.strict else 0
        print(f"# {art['title']} — Artículo {art['requested_article']}")
        print(f"- **Cita verificada:** {art['citation_line']}")
        if art.get("pdf_path"):
            print(f"- **PDF local:** `{art['pdf_path']}`")
        print(f"- **Páginas:** {', '.join(str(p) for p in art['pages'])}")
        for aviso in art["avisos"]:
            print(f"- **{aviso}**")
        print()
        print(art["text"])
        return 0

    if args.list:
        items = list_sources(root, scope=args.scope, category=args.category, pillar=args.pillar)
        if args.format == "json":
            print(json.dumps({"count": len(items), "sources": items}, ensure_ascii=False, indent=2))
            return 0
        print(f"Fuentes encontradas: {len(items)}")
        for it in items:
            sha_short = it["sha256"][:12] if it.get("sha256") else "N/D"
            print(f"- `{it['source_id']}` [{it['scope']}/{it['category']}] ({it['pages']} pags) — {it['title']}")
            print(f"  Autoridad: {it.get('authority') or 'N/D'} | URL: {it.get('url') or 'N/D'}")
            print(f"  Pilares: {', '.join(it['pillars'])} | MD: {it['md_path']} | SHA256: {sha_short}")
        return 0

    if args.read_id:
        doc = read_pages(root, args.read_id, page_spec=args.page, allow_all=args.all_pages)
        doc["avisos"] = avisos_vigencia(root, {args.read_id})
        if args.format == "json":
            print(json.dumps(doc, ensure_ascii=False, indent=2))
            return 0
        print(f"# {doc['title']} (`{doc['source_id']}` — {doc['total_pages']} pags)")
        print(f"- **Cita verificada:** {doc['citation_line']}")
        if doc.get("pdf_path"):
            print(f"- **PDF local:** `{doc['pdf_path']}`")
        for aviso in doc["avisos"]:
            print(f"- **{aviso}**")
        print()
        for p in doc["pages"]:
            print(p["content"])
            print()
        return 0

    if not args.query:
        parser.error("Debes proporcionar un termino de busqueda, o usar --list / --read / --article.")

    hits = query_index(
        root,
        args.query,
        scope=args.scope,
        category=args.category,
        pillar=args.pillar,
        source_id=args.source_id,
        limit=args.limit,
    )
    avisos = avisos_vigencia(root, {h["source_id"] for h in hits})
    if args.format == "json":
        print(json.dumps({"query": args.query, "results": hits, "avisos": avisos}, ensure_ascii=False, indent=2))
        return 2 if (args.strict and not hits) else 0

    if not hits:
        print(f"Sin coincidencias en el banco local para: {args.query}")
        return 2 if args.strict else 0

    for h in hits:
        print(f"- [{h['source_id']} | {h['scope']}/{h['category']} | Pagina {h['page']}] {h['title']}")
        print(f"  Autoridad: {h.get('authority') or 'N/D'} | URL: {h.get('url') or 'N/D'}")
        print(f"  Cita verificada: {h['citation_line']}")
        print(f"  Extracto: {h['excerpt']}")
    for aviso in avisos:
        print(aviso)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
