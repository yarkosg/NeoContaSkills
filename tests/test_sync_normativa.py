#!/usr/bin/env python3
"""Pruebas end-to-end para sync_normativa.py y query_normativa.py usando servidor HTTP local."""

from __future__ import annotations

import http.server
import json
import shutil
import socketserver
import sys
import tempfile
import threading
import unittest
import zipfile
from pathlib import Path
from unittest import mock

import pymupdf

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import query_normativa  # noqa: E402
import sync_normativa  # noqa: E402


def build_sample_pdf(version_text: str) -> bytes:
    """Crea un PDF real en memoria con texto, tabla estructurada y grafico vectorial."""
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((50, 50), f"Ley de Prueba CONAC Jalisco - {version_text}", fontsize=14)
    page.insert_text((50, 80), "Formato LDF y Matriz de Conversión B-1 para depreciación y momentos contables.", fontsize=11)

    # Dibuja una tabla real (lineas horizontales y verticales + celdas)
    x0, y0, col_w, row_h = 50, 120, 140, 26
    rows = [["Momento", "Cargo", "Abono"], ["Devengado", "5.1.1.1", "2.1.1.2"], ["Pagado", "2.1.1.2", "1.1.1.2"]]
    for r_idx, row in enumerate(rows):
        for c_idx, val in enumerate(row):
            rect = pymupdf.Rect(x0 + c_idx * col_w, y0 + r_idx * row_h, x0 + (c_idx + 1) * col_w, y0 + (r_idx + 1) * row_h)
            page.draw_rect(rect, color=(0, 0, 0), width=1)
            page.insert_text((rect.x0 + 6, rect.y0 + 17), val, fontsize=10)

    # Dibuja grafico vectorial adicional (>8 dibujos en total)
    for k in range(5):
        bar = pymupdf.Rect(60 + k * 35, 300 - k * 15, 85 + k * 35, 340)
        page.draw_rect(bar, color=(0.1, 0.3, 0.7), fill=(0.4, 0.6, 0.9))

    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


class TestSyncNormativaPipeline(unittest.TestCase):
    def test_end_to_end_pdf_html_archive_png_fts5(self) -> None:
        state = {
            "pdf_v": "v1",
            "pdf_bytes": build_sample_pdf("VERSION UNO"),
            "etag": '"etag-v1"',
            "fail_pdf": False,
        }

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, fmt: str, *args: object) -> None:
                return

            def do_HEAD(self) -> None:
                self.send_response(200)
                self.send_header("ETag", state["etag"])
                self.end_headers()

            def do_GET(self) -> None:
                if self.path == "/index.html":
                    html = "<html><body><a href='/doc_actual.pdf'>Descarga PDF Vigente</a></body></html>".encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.end_headers()
                    self.wfile.write(html)
                elif self.path == "/doc_actual.pdf":
                    if state["fail_pdf"]:
                        self.send_response(404)
                        self.end_headers()
                        return
                    if self.headers.get("If-None-Match") == state["etag"]:
                        self.send_response(304)
                        self.end_headers()
                        return
                    self.send_response(200)
                    self.send_header("Content-Type", "application/pdf")
                    self.send_header("ETag", state["etag"])
                    self.end_headers()
                    self.wfile.write(state["pdf_bytes"])
                elif self.path == "/articulo.html":
                    body = (
                        "<html><head><meta charset='ISO-8859-1'></head>"
                        "<body><h1>Lineamientos ASEJ</h1><p>Entrega de Cuenta Publica y Ramo 33.</p></body></html>"
                    ).encode("iso-8859-1")
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html; charset=ISO-8859-1")
                    self.end_headers()
                    self.wfile.write(body)
                else:
                    self.send_response(404)
                    self.end_headers()

        with socketserver.TCPServer(("127.0.0.1", 0), Handler) as httpd:
            port = httpd.server_address[1]
            thread = threading.Thread(target=httpd.serve_forever, daemon=True)
            thread.start()
            try:
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    (root / "knowledge").mkdir(parents=True)
                    sources = {
                        "schema_version": "1.0.0",
                        "sources": [
                            {
                                "id": "norma-pdf-indice",
                                "title": "Norma Prueba PDF",
                                "scope": "federal",
                                "category": "03-manual-contabilidad-y-matrices",
                                "pillars": ["pilar-01", "pilar-04"],
                                "authority": "CONAC Prueba",
                                "fetch_mode": "html_pdf_index",
                                "url": f"http://127.0.0.1:{port}/index.html",
                                "link_pattern": "doc_actual\\.pdf",
                                "enabled": True,
                            },
                            {
                                "id": "articulo-html",
                                "title": "Lineamientos ASEJ HTML",
                                "scope": "jalisco",
                                "category": "02-portales-estatales-e-ipejal",
                                "pillars": ["pilar-02"],
                                "authority": "ASEJ Prueba",
                                "fetch_mode": "html",
                                "url": f"http://127.0.0.1:{port}/articulo.html",
                                "enabled": True,
                            },
                        ],
                    }
                    (root / "knowledge" / "sources.json").write_text(json.dumps(sources), encoding="utf-8")

                    # 1. Primera sincronizacion: PDF local + HTML->PDF + MD + capturas PNG + CATALOG.md + FTS5
                    res1 = sync_normativa.sync_sources(root)
                    self.assertEqual(res1["checked"], 2)
                    pdf1 = root / "knowledge" / "pdfs" / "federal" / "03-manual-contabilidad-y-matrices" / "norma-pdf-indice.pdf"
                    md1 = root / "knowledge" / "markdown" / "federal" / "03-manual-contabilidad-y-matrices" / "norma-pdf-indice.md"
                    png_dir = root / "knowledge" / "images" / "federal" / "03-manual-contabilidad-y-matrices" / "norma-pdf-indice"
                    pdf_html = root / "knowledge" / "pdfs" / "jalisco" / "02-portales-estatales-e-ipejal" / "articulo-html.pdf"
                    catalog_md = root / "knowledge" / "CATALOG.md"
                    self.assertTrue(pdf1.exists())
                    self.assertTrue(md1.exists())
                    self.assertTrue(pdf_html.exists())
                    self.assertTrue(catalog_md.exists())
                    self.assertTrue(any(png_dir.glob("*.png")), "Debe capturar PNG de tabla/grafico")
                    md_text = md1.read_text(encoding="utf-8")
                    self.assertIn("Matriz de Conversión B-1", md_text)
                    self.assertIn(".png)", md_text)

                    # Consulta FTS5 insensible a tildes + filtros por pilar/categoria + list + read
                    hits = query_normativa.query_index(root, "conversion depreciacion", pillar="pilar-04", category="03-manual-contabilidad-y-matrices")
                    self.assertTrue(hits)
                    self.assertEqual(hits[0]["source_id"], "norma-pdf-indice")
                    listed = query_normativa.list_sources(root, pillar="pilar-02")
                    self.assertEqual([x["source_id"] for x in listed], ["articulo-html"])
                    page_read = query_normativa.read_pages(root, "norma-pdf-indice", "1")
                    self.assertEqual(len(page_read["pages"]), 1)
                    self.assertIn("Conversión", page_read["pages"][0]["content"])

                    # 2. Segunda ejecucion sin cambios (304 unchanged)
                    res2 = sync_normativa.sync_sources(root)
                    statuses = {r["id"]: r["status"] for r in res2["results"]}
                    self.assertEqual(statuses["norma-pdf-indice"], "unchanged")

                    # 3. Nueva version PDF: archiva v1 en knowledge/archive/
                    state["etag"] = '"etag-v2"'
                    state["pdf_bytes"] = build_sample_pdf("VERSION DOS ACTUALIZADA")
                    res3 = sync_normativa.sync_sources(root)
                    statuses3 = {r["id"]: r["status"] for r in res3["results"]}
                    self.assertEqual(statuses3["norma-pdf-indice"], "updated")
                    archived = list((root / "knowledge" / "archive" / "norma-pdf-indice").glob("*.pdf"))
                    self.assertEqual(len(archived), 1)
                    self.assertIn("VERSION DOS ACTUALIZADA", md1.read_text(encoding="utf-8"))

                    # 4. Error HTTP 404 conserva copia local previa
                    state["fail_pdf"] = True
                    res4 = sync_normativa.sync_sources(root, force=True)
                    statuses4 = {r["id"]: r["status"] for r in res4["results"]}
                    self.assertEqual(statuses4["norma-pdf-indice"], "error")
                    self.assertTrue(pdf1.exists())
            finally:
                httpd.shutdown()

    def test_binary_xlsx_and_offline_seed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            seed_dir = Path(tmp) / "seed"
            root.mkdir(parents=True)
            seed_dir.mkdir(parents=True)
            (root / "knowledge").mkdir(parents=True)

            # Crea un PDF semilla y un XLSX semilla validos en seed_dir
            (seed_dir / "ley_semilla.pdf").write_bytes(build_sample_pdf("SEMILLA LOCAL"))
            xlsx_seed = seed_dir / "formato_asej.xlsx"
            with zipfile.ZipFile(xlsx_seed, "w") as zf:
                zf.writestr(
                    "xl/workbook.xml",
                    '<?xml version="1.0" encoding="UTF-8"?><workbook><sheets><sheet name="Resumen_2026" sheetId="1"/></sheets></workbook>',
                )

            sources = {
                "schema_version": "1.0.0",
                "sources": [
                    {
                        "id": "pdf-semilla",
                        "title": "Ley desde Semilla",
                        "scope": "federal",
                        "category": "01-leyes-federales",
                        "pillars": ["pilar-01"],
                        "authority": "CONAC",
                        "fetch_mode": "pdf",
                        "url": "https://example.invalid/ley_semilla.pdf",
                        "seed_filename": "ley_semilla.pdf",
                        "enabled": True,
                    },
                    {
                        "id": "excel-asej",
                        "title": "Plantilla Excel ASEJ",
                        "scope": "jalisco",
                        "category": "01-asej-formatos-y-lineamientos",
                        "pillars": ["pilar-02"],
                        "authority": "ASEJ",
                        "fetch_mode": "binary",
                        "url": "https://example.invalid/formato_asej.xlsx",
                        "seed_filename": "formato_asej.xlsx",
                        "output_filename": "formato_asej.xlsx",
                        "enabled": True,
                    },
                ],
            }
            (root / "knowledge" / "sources.json").write_text(json.dumps(sources), encoding="utf-8")

            res = sync_normativa.sync_sources(root, seed_from=seed_dir, offline_seed=True)
            self.assertEqual(res["checked"], 2)
            self.assertTrue((root / "knowledge" / "pdfs" / "federal" / "01-leyes-federales" / "pdf-semilla.pdf").exists())
            self.assertTrue((root / "knowledge" / "markdown" / "federal" / "01-leyes-federales" / "pdf-semilla.md").exists())
            excel_md = root / "knowledge" / "markdown" / "jalisco" / "01-asej-formatos-y-lineamientos" / "excel-asej.md"
            self.assertTrue(excel_md.exists())
            self.assertIn("Resumen_2026", excel_md.read_text(encoding="utf-8"))
            self.assertTrue((root / "knowledge" / "datasets" / "oficiales" / "jalisco" / "01-asej-formatos-y-lineamientos" / "formato_asej.xlsx").exists())

    def test_extract_article_and_official_provenance(self) -> None:
        doc = pymupdf.open()
        p1 = doc.new_page()
        y = 50
        lines = [
            "LEY DE PRUEBA PARA EXTRACCION EXACTA",
            "Artículo 1o.- Disposición general de prueba para entes públicos.",
            "Artículo 17.- Reintegro de recursos etiquetados a más tardar el 15 de enero.",
            "Artículo 17-A.- Actualización de montos conforme al índice oficial aplicable.",
            "Artículo 170.- Disposición distinta para validar que 17 no coincide con 170.",
            "Artículo 69-B.- Presunción de operaciones inexistentes sin capacidad material.",
            "Artículo 69-B Bis.- Transmisión indebida de pérdidas fiscales.",
        ]
        for ln in lines:
            p1.insert_text((45, y), ln, fontsize=10)
            y += 28
        pdf_bytes = doc.tobytes()
        doc.close()

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            seed_dir = Path(tmp) / "seed"
            root.mkdir(parents=True)
            seed_dir.mkdir(parents=True)
            (root / "knowledge").mkdir(parents=True)
            (seed_dir / "ley_articulos.pdf").write_bytes(pdf_bytes)

            sources = {
                "schema_version": "1.0.0",
                "sources": [
                    {
                        "id": "ley-articulos",
                        "title": "Ley Oficial de Prueba",
                        "scope": "federal",
                        "category": "01-leyes-federales",
                        "pillars": ["pilar-01"],
                        "authority": "Congreso de la Union",
                        "fetch_mode": "pdf",
                        "url": "https://example.invalid/ley_articulos.pdf",
                        "seed_filename": "ley_articulos.pdf",
                        "enabled": True,
                    }
                ],
            }
            (root / "knowledge" / "sources.json").write_text(json.dumps(sources), encoding="utf-8")
            sync_normativa.sync_sources(root, seed_from=seed_dir, offline_seed=True)

            listed = query_normativa.list_sources(root)
            self.assertEqual(len(listed), 1)
            self.assertEqual(listed[0]["authority"], "Congreso de la Union")
            self.assertEqual(listed[0]["url"], "https://example.invalid/ley_articulos.pdf")
            self.assertTrue(listed[0]["sha256"])

            hits = query_normativa.query_index(root, "Reintegro etiquetados")
            self.assertTrue(hits)
            self.assertEqual(hits[0]["url"], "https://example.invalid/ley_articulos.pdf")
            self.assertIn("SHA256", hits[0]["citation_line"])

            art1 = query_normativa.extract_article(root, "ley-articulos", "1")
            self.assertTrue(art1["found"])
            self.assertIn("Disposición general de prueba", art1["text"])
            self.assertEqual(art1["pages"], [1])

            art17 = query_normativa.extract_article(root, "ley-articulos", "17")
            self.assertTrue(art17["found"])
            self.assertIn("Reintegro de recursos etiquetados", art17["text"])
            self.assertNotIn("Artículo 17-A", art17["text"])
            self.assertNotIn("Artículo 170", art17["text"])

            art17a = query_normativa.extract_article(root, "ley-articulos", "17-A")
            self.assertTrue(art17a["found"])
            self.assertIn("Actualización de montos", art17a["text"])

            art69b = query_normativa.extract_article(root, "ley-articulos", "69-B")
            self.assertTrue(art69b["found"])
            self.assertIn("operaciones inexistentes", art69b["text"])
            self.assertNotIn("69-B Bis", art69b["text"])

            art999 = query_normativa.extract_article(root, "ley-articulos", "999")
            self.assertFalse(art999["found"])
            self.assertIn("NO ENCONTRADO EN FUENTE OFICIAL LOCAL", art999["message"])


class TestSyncRechazaPdfFalso(unittest.TestCase):
    def test_html_de_error_servido_como_pdf_no_pisa_la_norma(self) -> None:
        with self.assertRaises(RuntimeError):
            sync_normativa.require_pdf(b"<!DOCTYPE html><html>Documento no disponible</html>", "http://x/ley.pdf")
        sync_normativa.require_pdf(build_sample_pdf("v1"), "http://x/ley.pdf")

    def test_descarga_cortada_se_reintenta(self) -> None:
        pedidas: list[str] = []

        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a) -> None:
                return

            def do_GET(self) -> None:
                pedidas.append(self.path)
                self.send_response(200)
                self.send_header("Content-Length", "10")
                self.end_headers()
                self.wfile.write(b"0123456789" if len(pedidas) > 1 else b"0123")

        with http.server.HTTPServer(("127.0.0.1", 0), H) as srv:
            threading.Thread(target=srv.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True).start()
            try:
                _, _, body = sync_normativa.http_fetch(f"http://127.0.0.1:{srv.server_address[1]}/x", timeout=5, max_retries=2)
            finally:
                srv.shutdown()
        self.assertEqual((body, len(pedidas)), (b"0123456789", 2))

    def test_ocr_lee_en_orden_la_hoja_que_el_pdf_declara_girada(self) -> None:
        """Con /Rotate, las palabras salian agrupadas por columna: 'caja. caja. caja. la la la'."""
        lineas = [f"Articulo {i}. Los locatarios pagan la cuota en la caja." for i in range(1, 6)]
        with pymupdf.open() as recto, pymupdf.open() as girado, tempfile.TemporaryDirectory() as tmp:
            hoja = recto.new_page()
            for i, linea in enumerate(lineas):
                hoja.insert_text((72, 90 + i * 30), linea, fontsize=12)
            foto = hoja.get_pixmap(matrix=pymupdf.Matrix(3, 3).prerotate(270))
            for rotacion in (90, 0):
                pagina = girado.new_page(width=842, height=595)
                pagina.insert_image(pagina.rect, pixmap=foto)
                pagina.set_rotation(rotacion)
            ruta = Path(tmp) / "g.pdf"
            girado.save(ruta)
            with mock.patch.object(sync_normativa, "OCR_MAX_WORKERS", 2):
                declarada, _ = sync_normativa.ocr_pages(ruta)
                [enderezada] = sync_normativa.ocr_pages(ruta, 90, [1])
        for texto in (declarada, enderezada):
            self.assertEqual([" ".join(x.split()) for x in texto.splitlines() if x.strip()], lineas)

    def test_limpieza_de_ocr_libera_encabezados_de_articulo(self) -> None:
        limpia = {
            "PS ATVO    Artículo 32.- El Municipio percibirá": "Artículo 32.- El Municipio percibirá",
            "ÑGOBIERNO   Artículo 8. El funcionario": "Artículo 8. El funcionario",
            "AS X¿z   Artículo  56.-  Los derechos": "Artículo  56.-  Los derechos",
            "precisan en el artículo 10-A de la Ley": "precisan en el artículo 10-A de la Ley",
            "conforme al   Artículo 12 de esta Ley": "conforme al  Artículo 12 de esta Ley",
        }
        for crudo, esperado in limpia.items():
            with self.subTest(crudo=crudo):
                self.assertEqual(sync_normativa.clean_ocr_text(crudo), esperado)

    def test_retranscribe_aunque_no_se_pueda_borrar_la_carpeta_de_capturas(self) -> None:
        """OneDrive marca las carpetas como solo lectura y Windows niega rmdir."""
        with tempfile.TemporaryDirectory() as tmp:
            pdf, md, imgs = Path(tmp) / "a.pdf", Path(tmp) / "a.md", Path(tmp) / "img"
            pdf.write_bytes(build_sample_pdf("v2"))
            imgs.mkdir()
            (imgs / "vieja.png").write_bytes(b"x")
            src = {"id": "a", "title": "A", "scope": "jalisco", "authority": "x", "url": "https://x"}
            with mock.patch("os.rmdir", side_effect=PermissionError(5, "Acceso denegado")):
                sync_normativa.process_pdf_to_md_and_images(pdf, md, imgs, src, "0" * 64, "2026-12-22T00:00:00Z")
            self.assertTrue(md.exists())
            self.assertFalse((imgs / "vieja.png").exists())

    def test_normas_de_portales_municipales_no_se_piden_desde_aqui(self) -> None:
        """update_municipal.py las revisa con robots.txt y pausa por servidor; aqui no se toca su servidor."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "knowledge").mkdir()
            src = {
                "id": "mun-tala-rastro", "title": "Rastro", "scope": "jalisco", "category": "municipio-tala", "pillars": ["pilar-02"],
                "authority": "x", "fetch_mode": "municipal", "url": "https://tala.gob.mx/rastro.pdf", "enabled": True,
            }
            (root / "knowledge" / "sources.json").write_text(json.dumps({"schema_version": "1.0.0", "sources": [src]}), encoding="utf-8")
            with mock.patch("sync_normativa.http_fetch", side_effect=AssertionError("no debe pedirse")):
                for solo_revisar in (True, False):
                    r = sync_normativa.sync_sources(root, check_only=solo_revisar, reindex=False)
                    self.assertEqual([x["status"] for x in r["results"]], ["municipal"])

    def test_hash_del_idioma_ocr_tiene_forma_valida(self) -> None:
        self.assertRegex(sync_normativa.TESSDATA_SHA256, r"^[0-9a-f]{64}$")

    def test_limpieza_de_ocr_quita_membrete_y_huecos(self) -> None:
        crudo = "GOBIERNO        c) Plurifamiliar vertical:                      $5.71\n   \n LEGISLATIVOPODER    4.- Concreto:    $95.38\n |\n"
        self.assertEqual(sync_normativa.clean_ocr_text(crudo), "c) Plurifamiliar vertical:  $5.71\n4.- Concreto:  $95.38")


if __name__ == "__main__":
    unittest.main()
