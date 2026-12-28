#!/usr/bin/env python3
"""Pruebas de update_jalisco.py contra un servidor local que imita al Congreso y al Periodico Oficial."""

from __future__ import annotations

import contextlib
import datetime as dt
import functools
import http.server
import io
import json
import sys
import tempfile
import threading
import unittest
import urllib.parse
from pathlib import Path
from unittest import mock

import pymupdf

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import query_normativa  # noqa: E402
import sync_normativa  # noqa: E402
import update_jalisco  # noqa: E402

HOY = dt.date(2026, 12, 21)
PDF_FALSO = b"<!DOCTYPE html PUBLIC '-//W3C//DTD XHTML 1.0'><html><body>Documento no disponible</body></html>"


def pdf_ley(encabezado: str, relleno: int = 40) -> bytes:
    """PDF con texto real, como los que publica el Congreso."""
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((40, 50), encabezado, fontsize=10)
    for i in range(relleno):
        page.insert_text((40, 80 + i * 16), f"Articulo {i + 1}.- Se pagara el impuesto predial conforme a la tarifa.", fontsize=9)
    data = doc.tobytes()
    doc.close()
    return data


def ingresos(nombre: str, ejercicio: int, relleno: int = 40) -> bytes:
    return pdf_ley(f"LEY DE INGRESOS DEL MUNICIPIO DE {nombre.upper()}, JALISCO, EJERCICIO FISCAL {ejercicio}", relleno)


class PortalSimulado:
    """Estado mutable del Congreso (listado y archivos) y del Periodico Oficial (ejemplares)."""

    def __init__(self) -> None:
        self.archivos: dict[str, bytes] = {}
        self.retirados: dict[str, bytes] = {}
        self.ejemplares: list[dict] = []
        self.descargas: list[str] = []
        self.listado_roto = False
        self.enlaces_extra = ""
        self.pdf_periodico = pdf_ley("PERIODICO OFICIAL", 1)
        self.sufijo_etag = ""
        self.host_pdf = ""

    def publicar(self, carpeta: str, nombre: str, data: bytes) -> None:
        self.archivos[f"{carpeta}/{nombre}"] = data

    def reemplazar(self, viejo: str, nuevo: str, data: bytes) -> None:
        """Como el Congreso real: el listado cambia, pero la version vieja sigue en linea."""
        self.retirados[viejo] = self.archivos.pop(viejo)
        self.archivos[nuevo] = data

    def html(self) -> bytes:
        if self.listado_roto:
            return b"<html><body>Error Occurred While Processing Request</body></html>"
        filas = "".join(f'<tr><td><a href="../legislacion/{p}">x</a></td></tr>' for p in self.archivos)
        return f"<html><body><table>{filas}</table>{self.enlaces_extra}</body></html>".encode("iso-8859-1")


class _Handler(http.server.BaseHTTPRequestHandler):
    def __init__(self, portal: PortalSimulado, *args, **kwargs) -> None:
        self.portal = portal
        super().__init__(*args, **kwargs)

    def log_message(self, *args) -> None:
        return

    def _enviar(self, data: bytes, ctype: str, etag: str | None = None) -> None:
        if etag and self.headers.get("If-None-Match") == etag:
            self.send_response(304)
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        if etag:
            self.send_header("ETag", etag)
        self.end_headers()
        if self.command == "GET":
            self.wfile.write(data)

    def do_HEAD(self) -> None:
        self.do_GET()

    def do_GET(self) -> None:
        url = urllib.parse.urlparse(self.path)
        q = {k: v[0] for k, v in urllib.parse.parse_qs(url.query, keep_blank_values=True).items()}
        ruta = urllib.parse.unquote(url.path)
        if ruta.startswith("/bv/listado/"):
            self._enviar(self.portal.html(), "text/html;charset=iso-8859-1")
        elif ruta.startswith("/bv/legislacion/"):
            clave = ruta.removeprefix("/bv/legislacion/")
            data = self.portal.archivos.get(clave) or self.portal.retirados.get(clave)
            if self.command == "GET":
                self.portal.descargas.append(clave)
            if data is None:
                self._enviar(PDF_FALSO, "application/pdf")
            else:
                self._enviar(data, "application/pdf", f'"{sync_normativa.sha256_bytes(data)[:12]}{self.portal.sufijo_etag}"')
        elif ruta == "/api/newspaper/public":
            hits = [e for e in self.portal.ejemplares if e["date_newspaper"] == q["fecha"]]
            self._json({"data": hits, "last_page": 1, "total": len(hits)})
        elif ruta == "/api/newspaper/public/find":
            e = next(x for x in self.portal.ejemplares if str(x["id_newspaper"]) == q["id"])
            host = self.portal.host_pdf or self.headers["Host"]
            self._json(
                {
                    "id": e["id_newspaper"], "description": e["description"], "post_date": e["date_newspaper"],
                    "number": "33", "section": e["section"], "volume": "CDXVIII",
                    "updated_at": e.get("updated_at", "2026-12-19T13:44:16Z"),
                    "link": f"http://{host}/api/pdf/{e['id_newspaper']}.pdf",
                }
            )
        elif ruta.startswith("/api/pdf/"):
            self.portal.descargas.append(ruta)
            self._enviar(self.portal.pdf_periodico, "application/pdf")
        else:
            self.send_error(404)

    def _json(self, result: dict) -> None:
        self._enviar(json.dumps({"errors": False, "result": result}).encode(), "application/json")


def ejemplar(pid: int, fecha: str, descripcion: str) -> dict:
    return {"id_newspaper": pid, "date_newspaper": fecha, "description": descripcion, "section": "IV"}


LEY_AGUA = "Leyes/Documentos_PDF-Leyes/Ley del Agua para el Estado y sus Municipios-300626.pdf"
ING = "Ingresos/Documentos_PDF-Ingresos"


class UpdateJaliscoTest(unittest.TestCase):
    def setUp(self) -> None:
        self.portal = PortalSimulado()
        self.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Handler, self.portal))
        threading.Thread(target=self.srv.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)
        self.base = f"http://127.0.0.1:{self.srv.server_address[1]}"

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "knowledge").mkdir()
        self._guardar(
            "municipios-jalisco.json",
            {"periodico_desde": "2026-12-15", "municipios": ["Bolaños", "San Martín de Bolaños"]},
        )
        self._guardar(
            "sources.json",
            {
                "schema_version": "1.0.0",
                "sources": [
                    {
                        "id": "jal-ley-agua", "title": "Ley del Agua", "scope": "jalisco",
                        "authority": "Congreso del Estado de Jalisco", "fetch_mode": "pdf", "enabled": True,
                        "url": f"{self.base}/bv/legislacion/{urllib.parse.quote(LEY_AGUA)}",
                        "category": "03-leyes-estatales-jalisco", "pillars": ["pilar-02"],
                    }
                ],
            },
        )
        self.portal.publicar("Leyes/Documentos_PDF-Leyes", LEY_AGUA.split("/")[-1], pdf_ley("LEY DEL AGUA"))
        self.bol = "Ley de Ingresos del Municipio de Bolaños, Jalisco para el ejercicio fiscal 2026-300126.pdf"
        self.smb = "Ley de Ingresos del Municipio de San Martín de Bolaños, Jalisco para el ejercicio fiscal 2026-300126.pdf"
        self.portal.publicar(ING, self.bol, ingresos("Bolaños", 2026))
        self.portal.publicar(ING, self.smb, ingresos("San Martín de Bolaños", 2026))

        for objetivo, valor in (
            ("update_jalisco.LISTADO_URL", f"{self.base}/bv/listado/Listado'2.cfm"),
            ("sync_normativa.PERIODICO_API", f"{self.base}/api/newspaper/public"),
        ):
            p = mock.patch(objetivo, valor)
            p.start()
            self.addCleanup(p.stop)

    def _guardar(self, nombre: str, data: dict) -> None:
        (self.root / "knowledge" / nombre).write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    def _leer(self, nombre: str) -> dict:
        return json.loads((self.root / "knowledge" / nombre).read_text(encoding="utf-8"))

    def fuentes(self) -> dict[str, dict]:
        return {s["id"]: s for s in self._leer("sources.json")["sources"]}

    def md(self, categoria: str, sid: str) -> Path:
        return self.root / "knowledge" / "markdown" / "jalisco" / categoria / f"{sid}.md"

    def correr(self, **kw) -> dict:
        return update_jalisco.update(self.root, hoy=kw.pop("hoy", HOY), timeout=5, max_retries=1, **kw)

    # --- Congreso -----------------------------------------------------------------

    def test_cada_municipio_queda_en_su_propia_carpeta_dentro_de_jalisco(self) -> None:
        r = self.correr()
        self.assertEqual(r["problemas"], [])
        texto = self.md("municipio-bolanos", "mun-bolanos-ingresos-2026").read_text(encoding="utf-8")
        self.assertIn("LEY DE INGRESOS DEL MUNICIPIO DE BOLAÑOS", texto)
        self.assertNotIn("SAN MARTÍN", texto)
        otro = self.md("municipio-san-martin-de-bolanos", "mun-san-martin-de-bolanos-ingresos-2026")
        self.assertIn("SAN MARTÍN DE BOLAÑOS", otro.read_text(encoding="utf-8"))

    def test_reforma_con_url_nueva_se_descarga_aunque_la_vieja_siga_en_linea(self) -> None:
        self.correr()
        nuevo = self.bol.replace("300126", "081226")
        self.portal.reemplazar(f"{ING}/{self.bol}", f"{ING}/{nuevo}", ingresos("Bolaños", 2026) + b"%reforma")
        r = self.correr()
        self.assertEqual(r["actualizadas"], ["mun-bolanos-ingresos-2026"])
        self.assertIn("081226", self.fuentes()["mun-bolanos-ingresos-2026"]["url"])

    def test_reforma_de_ley_estatal_tambien_se_detecta(self) -> None:
        self.correr()
        self.portal.reemplazar(LEY_AGUA, LEY_AGUA.replace("300626", "010127"), pdf_ley("LEY DEL AGUA REFORMADA"))
        self.assertEqual(self.correr()["actualizadas"], ["jal-ley-agua"])

    def test_archivo_corregido_con_el_mismo_nombre_se_detecta(self) -> None:
        self.correr()
        self.portal.archivos[f"{ING}/{self.bol}"] = ingresos("Bolaños", 2026, 41)
        self.assertEqual(self.correr()["actualizadas"], ["mun-bolanos-ingresos-2026"])

    def test_ejercicio_nuevo_se_agrega_y_el_anterior_se_conserva(self) -> None:
        self.correr()
        self.portal.reemplazar(
            f"{ING}/{self.bol}",
            f"{ING}/{self.bol.replace('2026-300126', '2027-300127')}",
            ingresos("Bolaños", 2027),
        )
        r = self.correr()
        self.assertEqual(r["actualizadas"], ["mun-bolanos-ingresos-2027"])
        self.assertEqual(r["problemas"], [])
        self.assertIn("mun-bolanos-ingresos-2026", self.fuentes())
        self.assertTrue(self.md("municipio-bolanos", "mun-bolanos-ingresos-2026").exists())

    def test_segunda_corrida_sin_cambios_no_toca_ningun_archivo(self) -> None:
        self.correr()
        antes = {p: p.read_bytes() for p in (self.root / "knowledge").rglob("*") if p.suffix in {".md", ".json"}}
        self.portal.descargas.clear()
        r = self.correr()
        self.assertEqual(r["actualizadas"], [])
        self.assertEqual(self.portal.descargas, [])
        self.assertEqual(antes, {p: p.read_bytes() for p in antes})

    def test_a_la_semana_se_renueva_la_fecha_de_verificacion(self) -> None:
        self.correr()
        self.correr(hoy=HOY + dt.timedelta(days=7))
        self.assertEqual(self._leer("manifest.json")["jalisco"]["ultima_verificacion"], "2026-12-28")

    def test_solo_revisar_no_escribe_nada(self) -> None:
        r = self.correr(check_only=True)
        self.assertEqual(len(r["pendientes"]), 3)
        self.assertFalse((self.root / "knowledge" / "manifest.json").exists())

    # --- Controles ----------------------------------------------------------------

    def test_pagina_de_error_servida_como_pdf_conserva_la_version_anterior(self) -> None:
        self.correr()
        md = self.md("municipio-bolanos", "mun-bolanos-ingresos-2026")
        antes, fuente = md.read_bytes(), self.fuentes()["mun-bolanos-ingresos-2026"]
        nuevo = self.bol.replace("300126", "081226")
        self.portal.reemplazar(f"{ING}/{self.bol}", f"{ING}/{nuevo}", PDF_FALSO)
        r = self.correr()
        self.assertEqual(r["actualizadas"], [])
        self.assertIn("mun-bolanos-ingresos-2026", r["problemas"][0])
        self.assertEqual(md.read_bytes(), antes)
        self.assertEqual(self.fuentes()["mun-bolanos-ingresos-2026"], fuente)

    def test_ley_de_otro_municipio_en_el_archivo_se_rechaza(self) -> None:
        self.portal.archivos[f"{ING}/{self.bol}"] = ingresos("Zapopan", 2026)
        r = self.correr()
        self.assertNotIn("mun-bolanos-ingresos-2026", self.fuentes())
        self.assertFalse(self.md("municipio-bolanos", "mun-bolanos-ingresos-2026").exists())
        self.assertIn("mun-bolanos-ingresos-2026", r["problemas"][0])

    def test_archivo_de_san_martin_no_pasa_por_bolanos(self) -> None:
        self.portal.archivos[f"{ING}/{self.bol}"] = ingresos("San Martín de Bolaños", 2026)
        self.assertNotIn("mun-bolanos-ingresos-2026", self.correr()["actualizadas"])

    def test_titulo_equivocado_del_congreso_se_corrige_y_el_contenido_manda(self) -> None:
        """Caso real: la ley 2026 de Ahualulco de Mercado se publica con el titulo de 2025."""
        self.portal.reemplazar(f"{ING}/{self.bol}", f"{ING}/{self.bol.replace('2026-', '2025-')}", ingresos("Bolaños", 2026))
        titulo = "ley de ingresos del municipio de bolanos, jalisco para el ejercicio fiscal 202"
        with mock.patch.dict(update_jalisco.TITULOS_ERRONEOS, {titulo + "5": titulo + "6"}):
            self.assertIn("mun-bolanos-ingresos-2026", self.correr()["actualizadas"])
        self.assertNotIn("mun-bolanos-ingresos-2025", self.fuentes())

    def test_texto_reducido_a_menos_de_la_mitad_se_rechaza(self) -> None:
        self.correr()
        captura = self.root / "knowledge/images/jalisco/municipio-bolanos/mun-bolanos-ingresos-2026/captura.png"
        captura.parent.mkdir(parents=True, exist_ok=True)
        captura.write_bytes(b"version vigente")
        nuevo = self.bol.replace("300126", "081226")
        self.portal.reemplazar(f"{ING}/{self.bol}", f"{ING}/{nuevo}", ingresos("Bolaños", 2026, 8))
        r = self.correr()
        self.assertEqual(captura.read_bytes(), b"version vigente")
        self.assertEqual(r["actualizadas"], [])
        self.assertEqual(len(r["problemas"]), 1)

    def test_ley_escaneada_del_congreso_se_lee_por_ocr_y_queda_marcada(self) -> None:
        """Caso real: el PDF 2026 de Jilotlan de los Dolores son imagenes."""
        doc = pymupdf.open()
        doc.new_page()
        self.portal.reemplazar(f"{ING}/{self.bol}", f"{ING}/{self.bol}", doc.tobytes())
        leido = ["LEY DE INGRESOS DEL MUNICIPIO DE BOLAÑOS, JALISCO, EJERCICIO FISCAL 2026. " + "Artículo 1.- Predial $98.03. " * 20]
        with mock.patch("sync_normativa.ocr_pages", return_value=leido) as ocr:
            self.assertIn("mun-bolanos-ingresos-2026", self.correr()["actualizadas"])
            self.assertEqual(self.correr()["actualizadas"], [])
        self.assertEqual(ocr.call_count, 1)
        texto = self.md("municipio-bolanos", "mun-bolanos-ingresos-2026").read_text(encoding="utf-8")
        self.assertIn("$98.03", texto)
        self.assertIn(sync_normativa.OCR_MARK, texto)
        self.assertTrue(self._leer("manifest.json")["sources"]["mun-bolanos-ingresos-2026"]["ocr"])
        nuevo = self.bol.replace("300126", "081226")
        self.portal.reemplazar(f"{ING}/{self.bol}", f"{ING}/{nuevo}", ingresos("Bolaños", 2026))
        self.assertEqual(self.correr()["actualizadas"], ["mun-bolanos-ingresos-2026"])
        self.assertNotIn("ocr", self.fuentes()["mun-bolanos-ingresos-2026"])

    def test_ley_escaneada_de_otro_municipio_se_rechaza(self) -> None:
        doc = pymupdf.open()
        doc.new_page()
        self.portal.reemplazar(f"{ING}/{self.bol}", f"{ING}/{self.bol}", doc.tobytes())
        with mock.patch("sync_normativa.ocr_pages", return_value=["LEY DE INGRESOS DEL MUNICIPIO DE TALA, JALISCO, 2026. " * 20]):
            r = self.correr()
        self.assertNotIn("mun-bolanos-ingresos-2026", self.fuentes())
        self.assertIn("no corresponde a bolanos", r["problemas"][0])

    def test_enlaces_fuera_del_dominio_oficial_se_rechazan(self) -> None:
        self._publicar_2027()
        externo = f"localhost:{self.srv.server_address[1]}"  # mismo servidor, otro nombre de host
        self.portal.host_pdf = externo
        self.portal.enlaces_extra = f'<a href="http://{externo}/legislacion/{ING}/{self.bol.replace("2026-300126", "2028-010128")}">x</a>'
        with mock.patch("sync_normativa.ocr_pages", return_value=["x"]):
            r = self.correr()
        self.assertFalse([s for s in self.fuentes() if s.endswith(("2027", "2028"))])
        self.assertEqual(len(r["problemas"]), 2)

    def test_listado_roto_detiene_la_corrida_sin_marcar_verificacion(self) -> None:
        self.portal.listado_roto = True
        with self.assertRaises(RuntimeError):
            self.correr()
        self.assertFalse((self.root / "knowledge" / "manifest.json").exists())

    def test_ley_estatal_ausente_del_listado_se_reporta(self) -> None:
        self.portal.retirados[LEY_AGUA] = self.portal.archivos.pop(LEY_AGUA)
        self.assertIn("jal-ley-agua", self.correr()["problemas"][0])

    # --- Periodico Oficial --------------------------------------------------------

    def _publicar_2027(self) -> None:
        self.portal.ejemplares = [
            ejemplar(1, "2026-12-15", "DECRETO 30391/LXIV/26 que aprueba la Ley de Ingresos de Bolaños, ejercicio fiscal 2027. - 3 "),
            ejemplar(
                2, "2026-12-16",
                "DECRETO 30336/LXIV/26 que aprueba las Tablas de Valores Unitarios de Suelo y Construcción del "
                "municipio de San Martín de Bolaños, ejercicio 2027, así como los anexos que lo acompañan. Pág. 3",
            ),
            ejemplar(3, "2026-12-16", "DECRETO 30399/LXIV/26 que aprueba la Ley de Ingresos de Cocula, ejercicio fiscal 2027. - 3 "),
        ]

    def test_ley_2027_del_periodico_entra_por_ocr_y_queda_marcada(self) -> None:
        self._publicar_2027()
        with mock.patch("sync_normativa.ocr_pages", return_value=["Artículo 1.- Predial $98.03"]):
            r = self.correr()
        self.assertIn("mun-bolanos-ingresos-2027", r["actualizadas"])
        texto = self.md("municipio-bolanos", "mun-bolanos-ingresos-2027").read_text(encoding="utf-8")
        self.assertIn("$98.03", texto)
        self.assertIn(sync_normativa.OCR_MARK, texto)
        hit = query_normativa.query_index(self.root, "predial", source_id="mun-bolanos-ingresos-2027")[0]
        self.assertIn(sync_normativa.OCR_MARK, hit["citation_line"])
        self.assertFalse(any("cocula" in s for s in self.fuentes()))

    def test_tabla_catastral_se_registra_sin_transcribir_valores(self) -> None:
        self._publicar_2027()
        with mock.patch("sync_normativa.ocr_pages", return_value=["x"]) as ocr:
            self.correr()
        self.assertEqual(ocr.call_count, 1)  # solo la ley, nunca la tabla
        texto = self.md("municipio-san-martin-de-bolanos", "mun-san-martin-de-bolanos-catastro-2027").read_text(encoding="utf-8")
        self.assertIn("30336/LXIV/26", texto)
        self.assertIn("2026-12-16", texto)
        self.assertIn(sync_normativa.SIN_TRANSCRIPCION, texto)
        self.assertFalse(list((self.root / "knowledge").rglob("mun-*-2027.pdf")))

    def test_texto_del_congreso_sustituye_al_ocr(self) -> None:
        self._publicar_2027()
        with mock.patch("sync_normativa.ocr_pages", return_value=["x"]):
            self.correr()
        self.portal.publicar(ING, self.bol.replace("2026-300126", "2027-300127"), ingresos("Bolaños", 2027))
        self.assertEqual(self.correr()["actualizadas"], ["mun-bolanos-ingresos-2027"])
        texto = self.md("municipio-bolanos", "mun-bolanos-ingresos-2027").read_text(encoding="utf-8")
        self.assertNotIn(sync_normativa.OCR_MARK, texto)
        self.assertEqual(self.fuentes()["mun-bolanos-ingresos-2027"]["fetch_mode"], "pdf")

    def test_reforma_publicada_sin_consolidar_se_avisa_hasta_que_el_congreso_la_integra(self) -> None:
        self.portal.ejemplares = [
            ejemplar(
                9, "2026-12-18",
                "DECRETO 30600/LXIV/26 del Congreso del Estado, que adiciona un artículo transitorio a las leyes de "
                "ingresos de los municipios de Zapopan y San Martín de Bolaños, Jalisco, para el ejercicio fiscal 2026. - 3 ",
            )
        ]
        self.correr()
        reformas = self._leer("manifest.json")["jalisco"]["reformas_sin_consolidar"]
        self.assertEqual([r["source_id"] for r in reformas], ["mun-san-martin-de-bolanos-ingresos-2026"])
        aviso = query_normativa.avisos_vigencia(self.root, {"mun-san-martin-de-bolanos-ingresos-2026"}, hoy=HOY)
        self.assertIn("30600/LXIV/26", aviso[0])
        nuevo = self.smb.replace("300126", "050127")
        self.portal.reemplazar(f"{ING}/{self.smb}", f"{ING}/{nuevo}", ingresos("San Martín de Bolaños", 2026, 41))
        self.correr(hoy=dt.date(2027, 1, 6))
        self.assertEqual(self._leer("manifest.json")["jalisco"]["reformas_sin_consolidar"], [])

    def test_nombre_distinto_en_el_periodico_se_une_al_municipio_oficial(self) -> None:
        registro = {**self._leer("municipios-jalisco.json"), "alias": {"Bolaños Viejo": "Bolaños"}}
        self._guardar("municipios-jalisco.json", registro)
        self.portal.ejemplares = [
            ejemplar(1, "2026-12-15", "DECRETO 1/LXIV/26 que aprueba la Ley de Ingresos de Bolaños Viejo, ejercicio fiscal 2027. - 3 "),
            ejemplar(
                2, "2026-12-16",
                "DECRETO 2/LXIV/26 que reforma la ley de ingresos del municipio de Bolaños Viejo, ejercicio fiscal 2027. - 3 ",
            ),
        ]
        with mock.patch("sync_normativa.ocr_pages", return_value=["x"]):
            r = self.correr()
        self.assertIn("mun-bolanos-ingresos-2027", r["actualizadas"])
        self.assertEqual([x["source_id"] for x in r["reformas_sin_consolidar"]], ["mun-bolanos-ingresos-2027"])
        self.assertEqual(r["problemas"], [])

    def test_municipio_agregado_despues_recupera_lo_ya_publicado_con_desde(self) -> None:
        self._publicar_2027()
        self.portal.ejemplares[0]["date_newspaper"] = "2026-12-01"
        with mock.patch("sync_normativa.ocr_pages", return_value=["x"]):
            self.assertNotIn("mun-bolanos-ingresos-2027", self.correr()["actualizadas"])
            self.assertEqual(self.correr(desde=dt.date(2026, 12, 1))["actualizadas"], ["mun-bolanos-ingresos-2027"])

    def test_norma_que_nunca_se_descargo_por_error_se_reintenta(self) -> None:
        self._publicar_2027()
        with mock.patch("sync_normativa.ocr_pages", return_value=["x"]):
            self.correr()
            manifest = self._leer("manifest.json")
            sid = "mun-san-martin-de-bolanos-catastro-2027"
            manifest["sources"][sid] = {"id": sid, "status": "error", "error": "HTTP 500"}
            self._guardar("manifest.json", manifest)
            self.assertEqual(self.correr()["actualizadas"], [sid])

    def test_ejemplar_que_falla_por_semanas_no_se_pierde(self) -> None:
        self._publicar_2027()
        bueno, self.portal.pdf_periodico = self.portal.pdf_periodico, PDF_FALSO
        sid = "mun-san-martin-de-bolanos-catastro-2027"
        with mock.patch("sync_normativa.ocr_pages", return_value=["x"]):
            for semana in range(4):
                r = self.correr(hoy=HOY + dt.timedelta(weeks=semana))
                self.assertTrue(any(sid in p for p in r["problemas"]))
            self.portal.pdf_periodico = bueno
            self.assertIn(sid, self.correr(hoy=HOY + dt.timedelta(weeks=4))["actualizadas"])

    def test_etag_distinto_con_el_mismo_archivo_no_genera_cambios_repetidos(self) -> None:
        self.correr()
        self.portal.sufijo_etag = "-otro-servidor"
        self.assertEqual(self.correr()["actualizadas"], [])
        self.portal.descargas.clear()
        self.correr()
        self.assertEqual(self.portal.descargas, [])

    def test_corrida_interrumpida_conserva_lo_hecho_y_se_completa_en_la_siguiente(self) -> None:
        self._publicar_2027()
        with mock.patch("sync_normativa.ocr_pages", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.correr()
        self.assertIn("mun-bolanos-ingresos-2026", self._leer("manifest.json")["sources"])
        self.assertNotIn("jalisco", self._leer("manifest.json"))
        self.portal.descargas.clear()
        with mock.patch("sync_normativa.ocr_pages", return_value=["x"]):
            r = self.correr()
        self.assertIn("mun-bolanos-ingresos-2027", r["actualizadas"])
        self.assertIn("mun-san-martin-de-bolanos-catastro-2027", r["actualizadas"])
        self.assertFalse([d for d in self.portal.descargas if "Bola" in d and "San" not in d])

    def test_variantes_de_redaccion_del_periodico(self) -> None:
        casos = {
            "DECRETO 30489/LXIV/26 del Congreso del Estado que aprueba la Ley de Ingresos de Villa Corona, ejercicio fiscal 2027. - 3":
                ("30489/LXIV/26", "ingresos", "villa corona", "2027"),
            "DECRETO 30080/LXIV/25 de la Ley de Ingresos del municipio de Tecalitlán, para el ejercicio fiscal 2026. - 3":
                ("30080/LXIV/25", "ingresos", "tecalitlan", "2026"),
            "DECRETO 30063/LXIV/25 que aprueba la Ley de Ingresos San Ignacio Cerro Gordo, ejercicio fiscal 2026. - 3":
                ("30063/LXIV/25", "ingresos", "san ignacio cerro gordo", "2026"),
            "DECRETO 30033/LXIV/25  que aprueba la Ley de Ingresos del Municipio de Huejúcar, ejercicio 2026. - 3":
                ("30033/LXIV/25", "ingresos", "huejucar", "2026"),
        }
        for texto, esperado in casos.items():
            with self.subTest(texto=texto):
                self.assertEqual(update_jalisco.leer_decretos(texto), [esperado])
        reforma = "DECRETO 30157/LXIV/26 del Congreso del Estado que modifica y deroga diversos artículos de la Ley de Ingresos del Municipio de Tlajomulco de Zúñiga, ejercicio fiscal 2026. - 3"
        self.assertEqual(update_jalisco.leer_decretos(reforma), [])

    # --- Aviso de antiguedad y linea de comandos ----------------------------------

    def test_consulta_avisa_si_la_verificacion_es_vieja(self) -> None:
        self.correr()
        ids = {"mun-bolanos-ingresos-2026"}
        self.assertEqual(query_normativa.avisos_vigencia(self.root, ids, hoy=HOY + dt.timedelta(days=10)), [])
        self.assertIn("2026-12-21", query_normativa.avisos_vigencia(self.root, ids, hoy=HOY + dt.timedelta(days=11))[0])
        self.assertEqual(query_normativa.avisos_vigencia(self.root, {"lgcg"}, hoy=HOY + dt.timedelta(days=99)), [])

    def test_codigos_de_salida_para_el_flujo_programado(self) -> None:
        args = ["--root", str(self.root), "--timeout", "5", "--max-retries", "1", "--resumen", str(self.root / "r.md")]
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(update_jalisco.main(args), 0)
            self.portal.archivos[f"{ING}/{self.bol}"] = PDF_FALSO
            self.assertEqual(update_jalisco.main(args), 3)
            self.assertIn("mun-bolanos-ingresos-2026", (self.root / "r.md").read_text(encoding="utf-8"))
            self.portal.listado_roto = True
            self.assertEqual(update_jalisco.main(args), 1)


if __name__ == "__main__":
    unittest.main()
