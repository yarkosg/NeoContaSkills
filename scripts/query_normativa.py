#!/usr/bin/env python3
"""CLI AI-First de consulta exacta sobre el banco normativo local (SQLite FTS5 + CATALOG)."""

from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
MAX_READ_PAGES = 10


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

    sql = (
        "SELECT source_id, scope, category, pillars, title, pages, captures_count, md_path, status "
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

    return [
        {
            "source_id": r[0],
            "scope": r[1],
            "category": r[2],
            "pillars": [p for p in str(r[3]).split(",") if p],
            "title": r[4],
            "pages": r[5],
            "captures_count": r[6],
            "md_path": r[7],
            "status": r[8],
        }
        for r in rows
    ]


def query_index(
    root: Path,
    query: str,
    scope: str | None = None,
    category: str | None = None,
    pillar: str | None = None,
    source_id: str | None = None,
    limit: int = 5,
) -> list[dict[str, Any]]:
    """Consulta el indice SQLite FTS5 (insensible a tildes) devolviendo citas exactas."""
    db_path = root / "knowledge" / "index" / "normativa.sqlite"
    if not db_path.exists():
        return []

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

    return [
        {
            "source_id": r[0],
            "scope": r[1],
            "category": r[2],
            "pillars": [p for p in str(r[3]).split(",") if p],
            "title": r[4],
            "page": r[5],
            "md_path": r[6],
            "excerpt": r[7],
        }
        for r in rows
    ]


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

    return {
        "source_id": source_id,
        "title": meta["title"],
        "md_path": meta["md_path"],
        "total_pages": meta["pages"],
        "requested": page_spec,
        "pages": selected,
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
    parser.add_argument("--list", action="store_true", help="Lista documentos disponibles segun filtros.")
    parser.add_argument("--read", dest="read_id", help="Lee paginas exactas del source_id indicado.")
    parser.add_argument("--page", default="1", help="Pagina o rango a leer con --read (ej. 5 o 10-12).")
    parser.add_argument("--all-pages", action="store_true", help="Permite leer mas de 10 paginas con --read.")
    parser.add_argument("--limit", type=int, default=5, help="Maximo de resultados en busqueda.")
    parser.add_argument("--format", choices=["text", "json"], default="text", help="Formato de salida.")
    parser.add_argument("--root", default=str(REPO_ROOT), help="Raiz del repositorio.")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    db_path = root / "knowledge" / "index" / "normativa.sqlite"
    if not db_path.exists():
        msg = "Banco normativo no sincronizado aun. Ejecuta: python scripts/sync_normativa.py --all"
        if args.format == "json":
            print(json.dumps({"results": [], "message": msg}, ensure_ascii=False))
        else:
            print(msg)
        return 0

    if args.list:
        items = list_sources(root, scope=args.scope, category=args.category, pillar=args.pillar)
        if args.format == "json":
            print(json.dumps({"count": len(items), "sources": items}, ensure_ascii=False, indent=2))
            return 0
        print(f"Fuentes encontradas: {len(items)}")
        for it in items:
            print(f"- `{it['source_id']}` [{it['scope']}/{it['category']}] ({it['pages']} pags) — {it['title']}")
            print(f"  Pilares: {', '.join(it['pillars'])} | MD: {it['md_path']}")
        return 0

    if args.read_id:
        doc = read_pages(root, args.read_id, page_spec=args.page, allow_all=args.all_pages)
        if args.format == "json":
            print(json.dumps(doc, ensure_ascii=False, indent=2))
            return 0
        print(f"# {doc['title']} (`{doc['source_id']}` — {doc['total_pages']} pags)")
        print(f"Archivo: {doc['md_path']}\n")
        for p in doc["pages"]:
            print(p["content"])
            print()
        return 0

    if not args.query:
        parser.error("Debes proporcionar un termino de busqueda, o usar --list / --read <source_id>.")

    hits = query_index(
        root,
        args.query,
        scope=args.scope,
        category=args.category,
        pillar=args.pillar,
        source_id=args.source_id,
        limit=args.limit,
    )
    if args.format == "json":
        print(json.dumps({"query": args.query, "results": hits}, ensure_ascii=False, indent=2))
        return 0

    if not hits:
        print(f"Sin coincidencias en el banco local para: {args.query}")
        return 0

    for h in hits:
        print(f"- [{h['source_id']} | {h['scope']}/{h['category']} | Pagina {h['page']}] {h['title']}")
        print(f"  Pilares: {', '.join(h['pillars'])} | Archivo: {h['md_path']}")
        print(f"  Cita: {h['excerpt']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
