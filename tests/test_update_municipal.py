#!/usr/bin/env python3
"""Pruebas de update_municipal.py contra servidores locales que imitan los portales oficiales."""

from __future__ import annotations

import contextlib
import datetime as dt
import functools
import html
import http.server
import io
import json
import re
import sys
import tempfile
import threading
import unittest
import urllib.parse
import zipfile
from pathlib import Path
from unittest import mock

import pymupdf

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import query_normativa  # noqa: E402
import sync_normativa  # noqa: E402
import update_municipal as um  # noqa: E402

HOY = dt.date(2026, 12, 22)
MUNICIPIOS = ["Bolaños", "San Martín de Bolaños", "Tala"]


def pdf(*parrafos: str, paginas: int = 2, desde: int = 1) -> bytes:
    """PDF con texto; `parrafos` abre la primera pagina."""
    doc = pymupdf.open()
    for _ in range(paginas):
        page = doc.new_page()
        for i, linea in enumerate([*parrafos, *(f"Articulo {n}. El Ayuntamiento aplicara esta disposicion hasta por 1,{n:03}.00 pesos." for n in range(desde, 36))]):
            page.insert_text((40, 40 + i * 19), linea, fontsize=9)
    data = doc.tobytes()
    doc.close()
    return data


def pdf_escaneado(capa: str = "", paginas: int = 1) -> bytes:
    """Pagina sin texto; con `capa`, el texto invisible que agregan los escaneres sobre la imagen."""
    doc = pymupdf.open()
    for _ in range(paginas):
        page = doc.new_page()
        for i in range(30 if capa else 0):
            page.insert_text((40, 40 + i * 20), capa, fontsize=9, render_mode=3)
    data = doc.tobytes()
    doc.close()
    return data


def xlsx(filas: list[list[object]], oculta: list[list[object]] | None = None) -> bytes:
    """Libro minimo con textos compartidos y numeros, como los que guarda Excel."""
    textos = sorted({c for f in filas + (oculta or []) for c in f if isinstance(c, str)})

    def celdas(filas: list[list[object]]) -> str:
        return "".join(
            f'<row r="{r}">' + "".join(
                f'<c r="{chr(65 + i)}{r}" t="s"><v>{textos.index(c)}</v></c>' if isinstance(c, str) else f'<c r="{chr(65 + i)}{r}"><v>{c}</v></c>'
                for i, c in enumerate(f) if c is not None
            ) + "</row>"
            for r, f in enumerate(filas, start=1)
        )

    ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    extra = '<sheet name="A" sheetId="2" state="hidden"/>' if oculta else ""
    salida = io.BytesIO()
    with zipfile.ZipFile(salida, "w") as z:
        z.writestr("xl/workbook.xml", f'<workbook {ns}><sheets><sheet name="Plantilla" sheetId="1"/>{extra}</sheets></workbook>')
        z.writestr("xl/sharedStrings.xml", f"<sst {ns}>" + "".join(f"<si><t>{html.escape(t)}</t></si>" for t in textos) + "</sst>")
        z.writestr("xl/worksheets/sheet1.xml", f"<worksheet {ns}><sheetData>{celdas(filas)}</sheetData></worksheet>")
        if oculta:
            z.writestr("xl/worksheets/sheet2.xml", f"<worksheet {ns}><sheetData>{celdas(oculta)}</sheetData></worksheet>")
    return salida.getvalue()


class ClasificarTest(unittest.TestCase):
    """Titulos copiados de los portales de los ayuntamientos."""

    def test_titulos_reales_caen_en_su_tipo(self) -> None:
        casos = {
            "Reglamento de Agua Potable, Alcantarillado y Saneamiento para el Municipio de Acatic, Jalisco": "agua",
            "Reglamento de Giros Restringidos": "padron-licencias",
            "REGLAMENTO DE COMERCIO": "padron-licencias",
            "Reglamento de Cementerios": "panteones",
            "Reglamento del Rastro Municipal": "rastro",
            "Reglamento Municipal de Mercados": "mercados",
            "Reglamento de Estacionamientos y Estacionómetros": "estacionamientos",
            "Reglamento de Aseo Público del Municipio de Acatic, Jalisco": "aseo",
            "Reglamento de Policía y Buen Gobierno": "justicia-civica",
            "Bando de Policía y Gobierno": "justicia-civica",
            "Reglamento de Justicia Cívica": "justicia-civica",
            "Reglamento de Hacienda Municipal": "hacienda",
            "Reglamento Municipal de Catastro": "catastro-reglamento",
            "Presupuesto de Egresos 2026": "presupuesto-egresos",
            "Reglamento General del Municipio de Tala, Jalisco": "organico",
            "atogobmx2427 secretaria general 15 x reglamentodearchivo.2026": "archivo",
            "atogobmx 21 24 reglamentodecarrerapolicial": "carrera-policial",
            "atogobmx2427 reglamento gobierno 2026": "organico",
            "15 vi atogobmx sg reglamento ayuntamiento vigente 2022": "interior-ayuntamiento",
            "PRESUPUESTO_DE_EGRESOS_EJERCICIO_FISCAL_2025.pdf": "presupuesto-egresos",
            "Políticas para el manejo de fondo revolvente y caja chica": "fondos-revolventes",
            "Reglamento de Viáticos y Gastos de Representación": "viaticos",
            "Reglamento de Austeridad y Ahorro del Municipio de Tala": "austeridad",
            "Lineamientos para adecuaciones presupuestales": "adecuaciones",
            "Reglamento de Compras, Enajenaciones y Contratación de Servicios del Municipio de Tototlán": "adquisiciones",
            "Reglamento del Padrón de Proveedores": "padron-proveedores",
            "Reglamento de Obra Pública Municipal": "obra-publica",
            "Reglamento de Patrimonio Municipal": "patrimonio",
            "Manual de operación del almacén general": "almacen",
            "Reglamento para el uso y control de vehículos oficiales": "vehiculos",
            "Plantilla de Personal 2026": "plantilla",
            "Tabulador de sueldos y salarios": "plantilla",
            "Reglamento de las Condiciones Generales de Trabajo de los Servidores Públicos": "condiciones-trabajo",
            "Reglamento de asistencia y puntualidad": "asistencia",
            "Reglamento del Servicio Profesional de Carrera Policial Municipal de Tototlán": "carrera-policial",
            "Reglamento Orgánico de la Administración Pública Municipal": "organico",
            "Reglamento del Gobierno y la Administración Pública Municipal del Municipio de Gómez Farías, Jalisco": "organico",
            "Reglamento Interior del Ayuntamiento": "interior-ayuntamiento",
            "Reglamento de Sesiones": "interior-ayuntamiento",
            "Reglamento Interno de la Contraloría Municipal": "contraloria",
            "Reglamento de Entrega-Recepción del Municipio": "entrega-recepcion",
            "Reglamento del Archivo Municipal": "archivo",
            "Reglamento de Anuncios para el Municipio de Tala": "anuncios",
            "Reglamento de Tianguis y Comercio en Vía Pública": "tianguis",
            "Código de Gobierno del Municipio de Tala": "organico",
            "Reglamento para el Ejercicio del Gasto Público": "adecuaciones",
            "Reglamento para el Control y Uso de los Vehículos Oficiales": "vehiculos",
            "Reglamento Interno de la Contraloría Ciudadana y de los Procesos de Fiscalización del Municipio de Tala": "contraloria",
            "Reglamento de Giros Comerciales Última reforma: 06 Noviembre, 2026": "padron-licencias",
            "Reglamento Orgánico del Organismo Público Descentralizado de Agua Potable de Tala": "agua",
        }
        for titulo, tipo in casos.items():
            with self.subTest(titulo):
                self.assertIn(tipo, um.clasificar(titulo, "Tala", MUNICIPIOS))

    def test_periodo_de_la_administracion_no_es_el_ano_de_la_norma(self) -> None:
        """Caso real: «Reglamento Interno de las Sesiones de Cabildo 2024 2027» de Bolaños quedaba como norma de 2027."""
        hoy = dt.date(2026, 12, 22)
        self.assertEqual(um.anio_de("Reglamento de Sesiones 2024 2027", "https://x.gob.mx/a.pdf", hoy), 2024)
        self.assertEqual(um.anio_de("Reglamento Interno", "https://x.gob.mx/ADMINISTRACION-2018-2021.pdf", hoy), 2018)
        self.assertEqual(um.anio_de("Plantilla de Personal 2020-2021", "https://x.gob.mx/a.pdf", hoy), 2021)
        self.assertEqual(um.anio_de("Presupuesto de Egresos 2027", "https://x.gob.mx/a.pdf", hoy), 2027)

    def test_comercio_ambulante_no_cuenta_como_padron_y_licencias(self) -> None:
        self.assertEqual(um.clasificar("Reglamento para el Comercio Ambulante del Municipio de Tala", "Tala", MUNICIPIOS), ("tianguis",))
        self.assertIn("padron-licencias", um.clasificar("Reglamento de Comercio Establecido, Ambulante y Semifijo", "Tala", MUNICIPIOS))

    def test_obsoletos_y_reformas_sueltas_no_son_la_norma(self) -> None:
        """Casos reales: Zapotlan el Grande marca «(obsoleto)»; Tepatitlan lista las reformas junto a los reglamentos."""
        for titulo in (
            "Reglamento Interior del Ayuntamiento de Tala, Jalisco (obsoleto)",
            "Reformas Art. 24 Reglamento del Gobierno del Municipio de Tala, Jalisco",
            "reformas reglamento compra de bienes y contratación de servicios",
            "Reglamento Para la Administración del Fondo de Ahorro de los Servidores Públicos del Municipio de Tala",
        ):
            with self.subTest(titulo):
                self.assertEqual(um.clasificar(titulo, "Tala", MUNICIPIOS), ())
        self.assertEqual(um.clasificar("Reglamento de Rastro. Última reforma: 11 Marzo, 2021", "Tala", MUNICIPIOS), ("rastro",))

    def test_lo_que_no_es_la_norma_municipal_vigente_se_descarta(self) -> None:
        for titulo in (
            "Reglamento de la Ley de Aguas Nacionales",
            "Reglamento de la Ley de Catastro Municipal del Estado de Jalisco",
            "Presupuesto de Egresos de la Federación 2026",
            "Presupuesto de Egresos del Estado de Jalisco 2026",
            "Estado Analítico del Ejercicio del Presupuesto de Egresos marzo 2026",
            "Proyecto de Reglamento de Mercados",
            "Iniciativa de Reglamento de Policía y Buen Gobierno",
            "Reforma al Reglamento de Comercio",
            "Reglamento de Adquisiciones (abrogado)",
            "Padrón de proveedores 2024",
            "Viáticos enero 2024",
            "Nómina primera quincena 2026",
            "Tabulador de multas de tránsito",
            "Reglamento de Turismo",
            "Manual de Organización de Obras Públicas",
            "Reglamento de Mercados del Municipio de Bolaños",
            # Titulos reales que mencionan el tema, pero regulan otra cosa
            "Reglamento Interno de Sesiones del Consejo Técnico de Catastro Municipal de Tala",
            "Reglamento para la Ejecución del Plan de Ayudas Escolares del Personal de Alto Riesgo al Servicio del Ayuntamiento",
            "Reglamento que Regula la Admisión, Funciones, Condiciones de Trabajo y demás Generalidades del Servicio de Residencia o Posgrado",
            "Reglamento para Vigilar la Actuación de los Elementos de la Dirección General de Seguridad Pública",
            "Disposiciones Reglamentarias de Aplicación General para la Zona de Hortalizas y Similares del Mercado Felipe Ángeles",
            "PRESUPUESTO DE EGRESOS DEL EDO. DE JALISCO 2021",
            "Código de Ética del Gobierno Municipal",
            "POLITICAS PUBLICAS NOVIEMBRE 2026 Hacienda Pública, Presupuesto y Patrimonio",
            "Plan de trabajo Comisiones Edilicias Reglamentos, Hacienda Municipal, Agua Potable",
            "Reglamento de Nomenclatura, Espacios Abiertos Públicos y Monumentos para el Municipio de Tala",
            "Reglamento de Estacionamientos en el Municipio de Tala Última reforma antes de abrogarse: 11 Enero, 2023",
            "2.ª modificación: ampliación del Presupuesto de Egresos 2026",
            "Decreto por el que se reforman, adicionan y derogan diversos artículos del Reglamento de Entrega-Recepción",
            "Adendum Complementario al Anexo XI del Presupuesto de Egresos del Municipio de Tala",
            "B.2.3 Registra la etapa del Presupuesto de Egresos Comprometido",
            "Reglamento de Compras del Organismo Público Descentralizado Consejo Municipal del Deporte",
            "Reglamento Interno de la Contraloría Social",
            "Reglamento Orgánico y de Procedimiento del Juzgado Municipal de Tala",
            "Reglamento de Ecología del Gobierno y Administración Pública de Tala, Jalisco",
        ):
            with self.subTest(titulo):
                self.assertEqual(um.clasificar(titulo, "Tala", MUNICIPIOS), ())

    def test_bolanos_y_san_martin_de_bolanos_no_se_confunden(self) -> None:
        titulo = "Reglamento de Mercados del Municipio de San Martín de Bolaños"
        self.assertEqual(um.clasificar(titulo, "Bolaños", MUNICIPIOS), ())
        self.assertEqual(um.clasificar(titulo, "San Martín de Bolaños", MUNICIPIOS), ("mercados",))

    def test_el_titulo_sale_del_enlace_del_archivo_o_del_renglon(self) -> None:
        base = {"contexto": "", "pagina": "https://x.gob.mx/", "origen": "portal"}
        e = um.Enlace("https://x.gob.mx/a.pdf", "Reglamento de Rastro", **base)
        self.assertEqual(um.titulo_de(e), "Reglamento de Rastro")
        e = um.Enlace("https://x.gob.mx/Reglamento%20de%20Rastro_2.pdf", "Descargar", **base)
        self.assertEqual(um.titulo_de(e), "Reglamento de Rastro 2")
        e = um.Enlace("https://x.gob.mx/1755712438894.pdf", "Ver", **{**base, "contexto": "Reglamento de Rastro 2019"})
        self.assertEqual(um.titulo_de(e), "Reglamento de Rastro 2019")
        e = um.Enlace("https://x.gob.mx/1755712438894.pdf", "2026", **{**base, "contexto": "Presupuesto de Egresos"})
        self.assertEqual(um.titulo_de(e), "Presupuesto de Egresos 2026")
        e = um.Enlace("https://x.gob.mx/Reg.JusticiaCivicaGuadalajara_0.pdf", "", **base)
        self.assertEqual(um.titulo_de(e), "Reglamento Justicia Civica Guadalajara 0")

    def test_cada_enlace_toma_el_texto_que_lo_precede(self) -> None:
        """Renglones como los de Guadalajara (botones con data-u) y Zapotlanejo (archivos con el mismo texto)."""
        pagina = (
            '<div class="row"><h3>Reglamento de Giros</h3><div>Última reforma: <strong>06 Noviembre, 2026</strong></div>'
            '<div><button data-u="/a.pdf">Vista previa</button><button data-u="/a.pdf">Descargar</button></div></div>'
            '<div>Reglamento de Rastro <a href="/b.pdf">archivo/pdf</a> (4 MB)</div>'
            '<div>Reglamento de Panteones <a href="/c.pdf">PDF</a> | <a href="/c.docx">Word</a></div>'
        )
        titulos = {e.url[-6:]: um.titulo_de(e) for e in um.extraer_enlaces(pagina, "https://x.gob.mx/", "portal")}
        self.assertEqual(titulos["/a.pdf"], "Reglamento de Giros Última reforma: 06 Noviembre, 2026")
        self.assertIn("Reglamento de Rastro", titulos["/b.pdf"])
        self.assertNotIn("Giros", titulos["/b.pdf"])
        self.assertEqual((titulos["/c.pdf"], titulos["c.docx"]), ("Reglamento de Panteones",) * 2)

    def test_anio_del_documento(self) -> None:
        self.assertEqual(um.anio_de("Presupuesto de Egresos 2026", "https://x/wp-content/uploads/2025/12/p.pdf", HOY), 2026)
        self.assertEqual(um.anio_de("Reglamento de Rastro", "https://x/wp-content/uploads/2021/05/r.pdf", HOY), 2021)
        self.assertIsNone(um.anio_de("Reglamento 2099", "https://x/r.pdf", HOY))
        self.assertEqual(um.anio_de("Reglamento de Compras", "https://x/2024_2027/GACETA_IV.pdf", HOY), 2024)

    def test_periodo_de_gobierno_no_es_el_ejercicio(self) -> None:
        """Caso real: el tabulador de Ameca de noviembre de 2026 dice «ADMINISTRACION 2024-2027»."""
        self.assertEqual(um.anio_del_texto("TABULADOR SALARIAL. ADMINISTRACION 2024-2027", 2026, HOY), 2026)
        self.assertEqual(um.anio_del_texto("Administración 2024 - 2027. Presupuesto 2025", 2026, HOY), 2025)


class RevisarTest(unittest.TestCase):
    def test_reglamento_de_otro_municipio_se_rechaza(self) -> None:
        texto = "Reglamento de Mercados del Municipio de Bolaños, Jalisco. " + "En el municipio de Bolaños se vende. " * 80 + " Tala"
        self.assertIn("Bolaños", um.revisar(texto, "mercados", "Tala", MUNICIPIOS))

    def test_municipio_nombrado_por_su_nombre_corto(self) -> None:
        """Caso real: los reglamentos de San Pedro Tlaquepaque dicen «Municipio de Tlaquepaque»."""
        municipios = ["San Pedro Tlaquepaque", "Tlajomulco de Zúñiga", "Zapotlán del Rey", "Zapotlán el Grande", "Tala"]
        cuerpo = "Articulo 1. Los locatarios de los mercados pagaran sus derechos. " * 40
        for municipio, corto in (("San Pedro Tlaquepaque", "Tlaquepaque"), ("Tlajomulco de Zúñiga", "Tlajomulco")):
            with self.subTest(corto):
                texto = f"Reglamento de Mercados del Municipio de {corto}, Jalisco. Rige en el Municipio de {corto}. " + cuerpo
                self.assertIsNone(um.revisar(texto, "mercados", municipio, municipios))
                self.assertIn(municipio, um.revisar(texto + " Tala", "mercados", "Tala", municipios))
                self.assertEqual(um.clasificar(f"Reglamento de Mercados de {corto}", municipio, municipios), ("mercados",))
                self.assertEqual(um.clasificar(f"Reglamento de Mercados de {corto}", "Tala", municipios), ())
        ambiguo = "Reglamento de Mercados del Municipio de Zapotlán. " + cuerpo
        self.assertIn("no nombra", um.revisar(ambiguo, "mercados", "Zapotlán el Grande", municipios))

    def test_texto_que_no_nombra_al_municipio_se_rechaza(self) -> None:
        self.assertIn("no nombra", um.revisar("Reglamento de Mercados. " * 200, "mercados", "Tala", MUNICIPIOS))

    def test_documento_de_otra_materia_se_rechaza(self) -> None:
        self.assertIn("materia", um.revisar("Reglamento de Turismo del Municipio de Tala. " * 100, "mercados", "Tala", MUNICIPIOS))

    def test_mencion_de_paso_no_basta_para_aceptar_la_materia(self) -> None:
        """Caso real: el enlace «Reglamento del Ayuntamiento» de Acatlan de Juarez abre el de Adquisiciones."""
        otro = "Reglamento de Adquisiciones del Municipio de Tala. " + "Articulo 1. El comite de adquisiciones resolvera. " * 60
        texto = otro + "Se turna al Mercado Municipal para su difusion. " + "Articulo 2. El proveedor firmara el contrato. " * 60
        self.assertIn("materia", um.revisar(texto, "mercados", "Tala", MUNICIPIOS))
        self.assertIsNone(um.revisar(texto, "adquisiciones", "Tala", MUNICIPIOS))

    def test_encabezado_con_letras_separadas_se_acepta_si_el_texto_insiste_en_la_materia(self) -> None:
        """Caso real: Autlan de Navarro escribe «R E G L A M E N T O S  D E  M E R C A D O S»."""
        texto = "R E G L A M E N T O. Municipio de Tala. " + "Articulo 1. El administrador del mercado cobrara el derecho. " * 80
        self.assertIsNone(um.revisar(texto, "mercados", "Tala", MUNICIPIOS))

    def test_acta_de_inexistencia_se_rechaza(self) -> None:
        """Caso real: Acatlan de Juarez sube como guia de archivo el acta que dice que no la tiene."""
        texto = "En los archivos de este ayuntamiento de Tala no se localizó la presente información, ni se ha generado. " + "Articulo 86. Guia de archivo documental. " * 80
        self.assertIn("inexistencia", um.revisar(texto, "archivo", "Tala", MUNICIPIOS))

    def test_datos_personales_se_rechazan(self) -> None:
        base = "Plantilla de personal del Municipio de Tala. " * 100
        self.assertIn("personales", um.revisar(base + " CURP GOCA800101HJCRRN09", "plantilla", "Tala", MUNICIPIOS))
        self.assertIn("personales", um.revisar(base + " Nombre del empleado Puesto Sueldo", "plantilla", "Tala", MUNICIPIOS))

    def test_lista_de_personas_se_rechaza_aunque_no_diga_nombre(self) -> None:
        """Caso real: la plantilla de Poncitlan encabeza la columna con «Empleado» y trae nombre y sueldo de cada persona."""
        pila = "Maria Jose Juan Luis Francisco Rosa Ana Laura Patricia Javier Fernando Raul Eduardo Sergio Roberto Oscar Rafael".split()
        filas = " ".join(f"{n} {a} {b} Lopez Auxiliar $1{n:02},916.00" for n, (a, b) in enumerate(zip(pila * 3, pila[5:] * 5), start=10))
        self.assertEqual(um.revisar("Plantilla del personal de Tala. Codigo empleado, puesto y sueldo. " + filas, "plantilla", "Tala", MUNICIPIOS), "contiene datos personales")
        puestos = " ".join(f"{n} Auxiliar administrativo $1{n:02},916.00" for n in range(10, 60))
        self.assertIsNone(um.revisar("Plantilla del personal de Tala. Codigo, puesto y sueldo. " + puestos, "plantilla", "Tala", MUNICIPIOS))

    def test_estado_analitico_no_es_el_presupuesto_aprobado(self) -> None:
        """Caso real: Atotonilco el Alto."""
        importes = " ".join(f"{n} Sueldos 1,{n}.00" for n in range(100, 140))
        texto = "Municipio de Tala. Estado analitico del presupuesto de egresos. Del 1 de abril al 30 de junio 2026. " + importes
        self.assertIn("analitico", um.revisar(texto, "presupuesto-egresos", "Tala", MUNICIPIOS) or "")

    def test_anteproyecto_se_rechaza_aunque_el_titulo_no_lo_diga(self) -> None:
        texto = "Anteproyecto: Modelo de Reglamento de Mercados. Municipio de Tala. " + "Los locatarios pagaran. " * 80
        self.assertIn("proyecto", um.revisar(texto, "mercados", "Tala", MUNICIPIOS))

    def test_norma_correcta_pasa(self) -> None:
        texto = "Reglamento de Mercados del Municipio de Tala, Jalisco. " + "Articulo 1. Los locatarios pagaran sus derechos. " * 80
        self.assertIsNone(um.revisar(texto, "mercados", "Tala", MUNICIPIOS))

    def test_reglamento_sin_articulado_se_rechaza(self) -> None:
        """Caso real: un plan de trabajo de regidores de Cocula paso por reglamento de hacienda."""
        texto = "Comision de Hacienda Municipal de Tala. " + "Hacienda municipal. " * 4 + "Trabajaremos juntos por el municipio. " * 80
        self.assertIn("articulado", um.revisar(texto, "hacienda", "Tala", MUNICIPIOS))

    def test_oficio_de_respuesta_se_rechaza(self) -> None:
        """Caso real: Tecolotlan sube como manual de almacen el oficio que dice que no hubo cambios."""
        texto = (
            "Titular de la Unidad de Transparencia del Municipio de Tala, Jalisco. P r e s e n t e. Por este medio informo que con respecto "
            "al articulo 8 fraccion VI, el manual del almacen no tuvo cambios durante el mes. " + "Sin otro particular, quedo de usted. " * 20
        )
        self.assertIn("oficio", um.revisar(texto, "almacen", "Tala", MUNICIPIOS))
        for real in (  # Cocula, San Ignacio Cerro Gordo y Huejucar
            "Asunto: Contestación artículo 8, fracción XIII. Téngase por recibido lo solicitado. ",
            "A quien corresponda. P r e s e n t e. Asunto: el que se indica. ",
            "No. de oficio 190. Asunto: Información. Anexo el nombramiento del mes de julio. ",
        ):
            with self.subTest(real):
                cuerpo = real + "Manual de almacen. Catalogo del almacen del Municipio de Tala, manual del almacen. " * 60
                self.assertIn("oficio", um.revisar(cuerpo, "almacen", "Tala", MUNICIPIOS))

    def test_gaceta_que_solo_trae_reformas_se_rechaza(self) -> None:
        """Caso real: Ixtlahuacan de los Membrillos enlaza las reformas de 2024 como su reglamento de justicia civica."""
        texto = "Pag. 1 Reformas y Adiciones. Reglamento de Mercados de Tala. " + "Articulo 9. Se reforma. " * 80
        self.assertIn("reforma", um.revisar(texto, "mercados", "Tala", MUNICIPIOS))

    def test_iniciativa_o_decreto_que_solo_reforma_articulos_se_rechaza(self) -> None:
        relleno = " ".join(f"Articulo {n}. El mercado de Tala abre a diario." for n in range(36, 60))
        for real in (  # El Limon, Tlajomulco, Zapopan y Mascota
            "El Ayuntamiento decreta: se reforma el articulo 37 fraccion 1 del Reglamento de Mercados de Tala. ",
            "Iniciativa por la que se reforman y adicionan diversos articulos del Reglamento de Mercados de Tala. ",
            "Gaceta municipal. Se aprueban reformas y adiciones a los articulos 36 y 37 del Reglamento de Mercados de Tala. ",
            "Ordenamiento que tiene por objeto la adicion al Reglamento de Mercados del municipio de Tala. ",
        ):
            with self.subTest(real):
                self.assertEqual(um.revisar(real + relleno, "mercados", "Tala", MUNICIPIOS), um.ES_REFORMA)
        completo = "Ultima reforma al reglamento de mercados de Tala: 2024. " + " ".join(f"Articulo {n}.- El mercado de Tala." for n in range(1, 60))
        self.assertIsNone(um.revisar(completo, "mercados", "Tala", MUNICIPIOS))

    def test_union_de_tula_escrita_con_v(self) -> None:
        """Caso real: el ayuntamiento escribe «Unión de Tvla» y sus reglamentos se descartaban por no nombrarlo."""
        texto = "Reglamento de Mercados para el Municipio de Unión de Tvla, Jalisco. " + "Articulo 1. Los mercados. " * 80
        self.assertIsNone(um.revisar(texto, "mercados", "Unión de Tula", [*MUNICIPIOS, "Unión de Tula"]))

    def test_tabla_que_no_nombra_al_municipio(self) -> None:
        """Casos reales: el presupuesto 2026 de Puerto Vallarta no trae su nombre; Zapotitlan enlaza el de la Federacion."""
        importes = " ".join(f"{n} Sueldos 1,{n}.00" for n in range(100, 140))
        self.assertIsNone(um.revisar("Presupuesto de egresos para el ejercicio fiscal 2026. " + importes, "presupuesto-egresos", "Tala", MUNICIPIOS))
        for ajeno in ("Presupuesto de egresos de la Federacion para el ejercicio fiscal 2026. ", "Presupuesto de egresos 2026 del municipio de Bolaños. "):
            with self.subTest(ajeno):
                self.assertIsNotNone(um.revisar(ajeno + importes, "presupuesto-egresos", "Tala", MUNICIPIOS))
        plazas = "Plantilla 2026. Puesto, clase y plazas. " + importes * 3 + " Delegacion Mismaloya, agencia Bolaños. "  # una localidad que se llama como otro municipio
        self.assertIsNone(um.revisar(plazas + importes, "plantilla", "Tala", MUNICIPIOS))
        self.assertIn("no nombra", um.revisar("Reglamento de Mercados. " + "Articulo 1. Los mercados. " * 80, "mercados", "Tala", MUNICIPIOS))

    def test_plantilla_que_no_usa_esa_palabra(self) -> None:
        """Casos reales: Zapopan y Tecolotlan titulan «Plantilla» un archivo cuyo texto solo trae puestos y plazas."""
        filas = " ".join(f"{n} ABOGADO BASE 1{n}.50" for n in range(500, 540))
        self.assertIsNone(um.revisar("Tala. Nivel 2026 No. puesto Puesto Tipo de plaza 2026 Jerarquia " + filas, "plantilla", "Tala", MUNICIPIOS))

    def test_proyecto_publicado_como_norma_lleva_aviso(self) -> None:
        """Caso real: el reglamento de aseo de Sayula se titula «Proyecto de Reglamento» en el archivo publicado."""
        texto = "Proyecto de Reglamento de Mercados del Municipio de Tala, a consideracion del Pleno. " + "Articulo 1. Los mercados. " * 80
        self.assertIsNone(um.revisar(texto, "mercados", "Tala", MUNICIPIOS))
        self.assertIn(um.SIN_APROBAR, um.aviso_del_texto(texto))

    def test_titulos_que_comparten_palabras_con_otra_norma(self) -> None:
        for titulo, ajeno in (  # Union de Tula, Tonala, Union de San Antonio, Teocaltiche y Tecalitlan
            ("Reglamento de la Comisión de Adquisición de Bienes Muebles y Servicios", "patrimonio"),
            ("Reglamento para el retiro de bienes abandonados de la vía pública", "tianguis"),
            ("Reglamento Comision Adquisicion Bienes Muebles y Servicios", "patrimonio"),
            ("Reglamento Interno para los Trabajadores del Gobierno Municipal", "organico"),
            ("Reglamento de Préstamos para el Personal que Labora en la Administración Pública Municipal", "organico"),
            ("Reglamento de Control Administrativo Interno para el Municipio", "interior-ayuntamiento"),
            ("Reglamento Municipal para regular la Producción y Comercialización de la Tortilla", "padron-licencias"),
        ):
            with self.subTest(titulo):
                self.assertNotIn(ajeno, um.clasificar(titulo, "Tala", MUNICIPIOS))

    def test_norma_del_organismo_de_agua_no_es_la_del_ayuntamiento(self) -> None:
        """Caso real: Ixtlahuacan de los Membrillos enlaza el reglamento de compras de su sistema de agua."""
        texto = "El Sistema Administrativo Municipal de Agua Potable de Tala expide su Reglamento de Adquisiciones. " + "Articulo 1. Compras. " * 80
        self.assertIn("agua", um.revisar(texto, "adquisiciones", "Tala", MUNICIPIOS))

    def test_titulo_codificado_como_direccion_se_traduce(self) -> None:
        """Caso real: el portal de Pihuamo muestra 'Reglamento%20Hacienda%20P%C3%BAblica' como texto del enlace."""
        e = um.Enlace("http://x.mx/r.pdf", "Reglamento%20de%20Hacienda%20P%C3%BAblica", "", "http://x.mx/", "portal")
        self.assertEqual(um.titulo_de(e), "Reglamento de Hacienda Pública")

    def test_proteccion_del_patrimonio_urbano_no_es_el_reglamento_de_bienes(self) -> None:
        """Caso real: Etzatlan."""
        titulo = "Reglamento de Construcción Protección al Patrimonio y Mejoramiento de la Imagen para el Municipio de Tala"
        self.assertEqual(um.clasificar(titulo, "Tala", MUNICIPIOS), ())

    def test_norma_que_el_titulo_atribuye_al_siapa_no_es_la_del_ayuntamiento(self) -> None:
        """Caso real: Zapopan enlaza junto a su reglamento de obra publica el del S.I.A.P.A."""
        self.assertEqual(um.clasificar("Reglamento de Obra Publica y Servicios Relacionados con la Misma del S.I.A.P.A", "Tala", MUNICIPIOS), ())
        self.assertEqual(um.clasificar("Reglamento de Adquisiciones del SIAPA", "Tala", MUNICIPIOS), ())
        self.assertEqual(um.clasificar("Reglamento de Obra Publica de Tala", "Tala", MUNICIPIOS), ("obra-publica",))

    def test_acta_que_solo_aprueba_la_norma_se_rechaza(self) -> None:
        """Caso real: Ojuelos de Jalisco sube el extracto de acta, no el reglamento del padron de proveedores."""
        texto = (
            "Extracto de acta. El Secretario General del Ayuntamiento de Tala certifica: Reglamento del padron de proveedores. "
            + "Articulo 63. Se aprueba por unanimidad el padron de proveedores. " * 20
        )
        self.assertIn("acta", um.revisar(texto, "padron-proveedores", "Tala", MUNICIPIOS))

    def test_presupuesto_sin_importes_se_rechaza(self) -> None:
        texto = "Presupuesto de Egresos del Municipio de Tala. " + "Se cumple con la Ley de Transparencia. " * 80
        self.assertIn("importes", um.revisar(texto, "presupuesto-egresos", "Tala", MUNICIPIOS))


class Sitio:
    """Servidor local con paginas y archivos que la prueba cambia a voluntad."""

    def __init__(self, prueba: unittest.TestCase, host: str = "127.0.0.1") -> None:
        self.rutas: dict[str, tuple[str, bytes]] = {}
        self.pedidas: list[str] = []
        self.caido = False
        self.corte = 0  # bytes tras los que el servidor cierra la conexion
        self.reanuda = True
        self.sin_head = False
        sitio = self

        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a) -> None:
                return

            def do_HEAD(self) -> None:
                if sitio.sin_head:
                    self.send_error(405)
                    return
                self.do_GET()

            def do_POST(self) -> None:
                self.path += "?" + self.rfile.read(int(self.headers["Content-Length"])).decode()
                self.do_GET()

            def do_GET(self) -> None:
                ruta = urllib.parse.unquote(self.path)
                sitio.pedidas.append(f"{self.command} {ruta}")
                hit = None if sitio.caido else sitio.rutas.get(ruta)
                if hit and hit[0] == "redirige":
                    self.send_response(302)
                    self.send_header("Location", hit[1].decode())
                    self.end_headers()
                    return
                data = hit[1] if hit else b""
                desde = int((self.headers.get("Range") or "bytes=0-")[6:-1]) if sitio.reanuda else 0
                self.send_response((206 if desde else 200) if hit else (503 if sitio.caido else 404))
                if desde:
                    self.send_header("Content-Range", f"bytes {desde}-{len(data) - 1}/{len(data)}")
                    data = data[desde:]
                self.send_header("Content-Type", hit[0] if hit else "text/html")
                self.send_header("Content-Length", str(len(data)))
                if hit:
                    self.send_header("ETag", f'"{sync_normativa.sha256_bytes(hit[1])[:12]}"')
                self.end_headers()
                if self.command != "HEAD":
                    self.wfile.write(data[: sitio.corte or None])

        srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=srv.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True).start()
        prueba.addCleanup(srv.server_close)
        prueba.addCleanup(srv.shutdown)
        self.url = f"http://{host}:{srv.server_address[1]}"

    def pagina(self, ruta: str, *enlaces: tuple[str, str], extra: str = "") -> None:
        cuerpo = "".join(f'<p><a href="{html.escape(h)}">{t}</a></p>' for h, t in enlaces)
        self.rutas[ruta] = ("text/html; charset=utf-8", f"<html><body>{cuerpo}{extra}</body></html>".encode())

    def archivo(self, ruta: str, data: bytes, tipo: str = "application/pdf") -> None:
        self.rutas[ruta] = (tipo, data)


class UpdateMunicipalTest(unittest.TestCase):
    def setUp(self) -> None:
        self.dir = Sitio(self)
        self.portal = Sitio(self)
        self.fichas = Sitio(self)
        self.oj = Sitio(self)
        self.portal.pagina("/", ("/transparencia", "Transparencia"), ("/noticias/1", "Noticias"))
        self.portal.pagina("/transparencia", ("/reglamentos", "d) Los reglamentos federales, estatales y municipales"))
        self.portal.pagina("/reglamentos", ("/docs/mercados.pdf", "Reglamento de Mercados"))
        self.portal.archivo("/docs/mercados.pdf", pdf("Reglamento de Mercados del Municipio de Tala, Jalisco"))
        self.directorio({"Tala": (self.portal.url + "/", self.portal.url + "/transparencia")})
        self.oj.pagina("/estatal", extra='<select><OPTION value="900" title="Tala">Tala</OPTION></select>')
        self.oj.pagina("/lista?id=900")

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "knowledge").mkdir()
        self.guardar("municipios-jalisco.json", {"municipios": ["Tala"], "fichas": {"Tala": 7}})
        self.guardar("sources.json", {"schema_version": "1.0.0", "sources": []})
        for objetivo, valor in (
            ("DIRECTORIO_URL", self.dir.url + "/directorio"),
            ("FICHA_URL", self.fichas.url + "/ficha/{id}"),
            ("COMPENDIO_URL", self.oj.url + "/estatal"),
            ("COMPENDIO_LISTA_URL", self.oj.url + "/lista?id={id}"),
            ("COMPENDIO_FICHA_URL", self.oj.url + "/archivo?id={id}"),
            ("PAUSA", 0.0),
        ):
            p = mock.patch.object(um, objetivo, valor)
            p.start()
            self.addCleanup(p.stop)

    def directorio(self, sitios: dict[str, tuple[str, str]]) -> None:
        grupos = [{"nombre": "Ayuntamientos", "dependencias": [
            {"nombre": f"Ayuntamiento Constitucional de {n}", "sitio_web_oficial": w, "sitio_portal_transparencia": t}
            for n, (w, t) in sitios.items()
        ]}]
        self.dir.rutas["/directorio"] = ("application/json", json.dumps(grupos).encode())

    def guardar(self, nombre: str, data: dict) -> None:
        (self.root / "knowledge" / nombre).write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    def leer(self, nombre: str) -> dict:
        return json.loads((self.root / "knowledge" / nombre).read_text(encoding="utf-8"))

    def fuentes(self) -> dict[str, dict]:
        return {s["id"]: s for s in self.leer("sources.json")["sources"]}

    def celda(self, tipo: str) -> dict:
        return self.leer("cobertura-municipal.json")["municipios"]["tala"]["normas"].get(tipo, {"estado": "no-localizado"})

    def md(self, tipo: str) -> str:
        return (self.root / "knowledge/markdown/jalisco/municipio-tala" / f"mun-tala-{tipo}.md").read_text(encoding="utf-8")

    def correr(self, **kw) -> dict:
        return um.update(self.root, hoy=kw.pop("hoy", HOY), timeout=5, max_retries=1, **kw)

    def test_reglamento_del_portal_queda_en_la_carpeta_del_municipio_con_su_origen(self) -> None:
        r = self.correr()
        self.assertEqual(r["actualizadas"], ["mun-tala-mercados"])
        f = self.fuentes()["mun-tala-mercados"]
        self.assertEqual((f["category"], f["origen"], f["authority"]), ("municipio-tala", "portal", "Ayuntamiento de Tala"))
        self.assertEqual(f["pagina_oficial"], self.portal.url + "/reglamentos")
        texto = self.md("mercados")
        self.assertIn("Reglamento de Mercados del Municipio de Tala", texto)
        self.assertIn(um.VIGENCIA, texto)
        self.assertIn("<!-- page: 2 -->", texto)
        self.assertEqual(self.celda("mercados")["estado"], "texto")
        self.assertEqual(self.celda("rastro")["estado"], "no-localizado")
        self.assertFalse(list((self.root / "knowledge").rglob("*.pdf")))

    def test_la_cita_avisa_que_la_vigencia_no_esta_acreditada(self) -> None:
        self.correr()
        aviso = query_normativa.avisos_vigencia(self.root, {"mun-tala-mercados"}, hoy=HOY)
        self.assertTrue(any("igencia no acreditada" in a for a in aviso))

    def test_consulta_de_cobertura_dice_que_hay_que_falta_y_que_ley_rige(self) -> None:
        self.correr()
        for municipio in ("tala", "Tala"):
            salida = io.StringIO()
            with contextlib.redirect_stdout(salida):
                codigo = query_normativa.main(["--cobertura", municipio, "--root", str(self.root), "--strict"])
            texto = salida.getvalue()
            self.assertEqual(codigo, 0)
            self.assertRegex(texto, r"Reglamento de Mercados.*`mun-tala-mercados`")
            self.assertRegex(texto, r"Rastros?.*[Nn]o localizado.*`jal-ley-")
        salida = io.StringIO()
        with contextlib.redirect_stdout(salida):
            codigo = query_normativa.main(["--cobertura", "Tala de Abajo", "--root", str(self.root), "--strict"])
        self.assertEqual(codigo, 2)
        self.assertIn("no esta entre los municipios revisados", salida.getvalue())

    def test_segunda_corrida_sin_cambios_no_vuelve_a_descargar_ni_escribir(self) -> None:
        self.correr()
        antes = {p: p.read_bytes() for p in (self.root / "knowledge").rglob("*") if p.is_file() and p.suffix != ".sqlite"}
        self.portal.pedidas.clear()
        self.assertEqual(self.correr()["actualizadas"], [])
        self.assertNotIn("GET /docs/mercados.pdf", self.portal.pedidas)
        self.assertEqual(antes, {p: p.read_bytes() for p in antes})

    def test_archivo_corregido_con_la_misma_direccion_se_actualiza(self) -> None:
        self.correr()
        self.portal.archivo("/docs/mercados.pdf", pdf("Reglamento de Mercados del Municipio de Tala, Jalisco", "Texto corregido"))
        self.assertEqual(self.correr()["actualizadas"], ["mun-tala-mercados"])
        self.assertIn("Texto corregido", self.md("mercados"))

    def test_gana_el_mas_reciente_y_no_se_regresa_a_uno_viejo(self) -> None:
        self.portal.pagina(
            "/reglamentos", ("/docs/m2012.pdf", "Reglamento de Mercados 2012"), ("/docs/m2024.pdf", "Reglamento de Mercados 2024"),
        )
        for a in (2012, 2024):
            self.portal.archivo(f"/docs/m{a}.pdf", pdf(f"Reglamento de Mercados del Municipio de Tala, Jalisco {a}"))
        self.correr()
        self.assertEqual(self.fuentes()["mun-tala-mercados"]["anio"], 2024)
        self.portal.pagina("/reglamentos", ("/docs/m2012.pdf", "Reglamento de Mercados 2012"))
        self.assertEqual(self.correr()["actualizadas"], [])
        self.assertIn("Jalisco 2024", self.md("mercados"))

    def test_portal_caido_conserva_lo_registrado_y_se_reporta(self) -> None:
        self.correr()
        antes = self.md("mercados")
        self.portal.caido = True
        r = self.correr()
        self.assertEqual(self.md("mercados"), antes)
        self.assertEqual(self.celda("mercados")["estado"], "texto")
        self.assertTrue(any("Tala" in p for p in r["portales_sin_respuesta"]))

    def test_directorio_caido_usa_el_ultimo_conocido(self) -> None:
        self.correr()
        self.dir.caido = True
        self.portal.pagina("/reglamentos", ("/docs/mercados.pdf", "Reglamento de Mercados"), ("/docs/rastro.pdf", "Reglamento del Rastro"))
        self.portal.archivo("/docs/rastro.pdf", pdf("Reglamento del Rastro del Municipio de Tala, Jalisco"))
        r = self.correr()
        self.assertEqual(r["actualizadas"], ["mun-tala-rastro"])
        self.assertTrue(any("directorio" in p.lower() for p in r["problemas"]))

    def test_portal_que_redirige_a_otro_dominio_no_se_sigue(self) -> None:
        ajeno = Sitio(self, "localhost")
        ajeno.pagina("/", ("/r.pdf", "Reglamento de Rastro"))
        ajeno.archivo("/r.pdf", pdf("Reglamento de Rastro del Municipio de Tala, Jalisco"))
        for ruta in ("/", "/transparencia"):
            self.portal.rutas[ruta] = ("redirige", (ajeno.url + "/").encode())
        r = self.correr()
        self.assertEqual(r["actualizadas"], [])
        self.assertTrue(r["portales_sin_respuesta"])

    def test_archivo_en_otro_almacen_enlazado_por_el_portal_queda_marcado(self) -> None:
        almacen = Sitio(self, "localhost")
        almacen.archivo("/x/7UJfp9PB1o.pdf", pdf("Reglamento del Rastro del Municipio de Tala, Jalisco"))
        self.portal.pagina("/reglamentos", (almacen.url + "/x/7UJfp9PB1o.pdf", "Reglamento del Rastro"))
        self.assertEqual(self.correr()["actualizadas"], ["mun-tala-rastro"])
        self.assertEqual(self.fuentes()["mun-tala-rastro"]["alojado_en"], urllib.parse.urlparse(almacen.url).netloc)
        self.assertIn("Alojado en", self.md("rastro"))
        self.assertIn("- **Año que indica la publicación:** no lo indica", self.md("rastro"))
        self.assertIn("ningun ano", query_normativa.avisos_vigencia(self.root, {"mun-tala-rastro"}, hoy=HOY)[0])

    def test_almacen_que_prohibe_robots_queda_solo_como_enlace(self) -> None:
        almacen = Sitio(self, "localhost")
        almacen.archivo("/robots.txt", b"User-agent: *\nDisallow: /x/\n", "text/plain")
        almacen.archivo("/x/r.pdf", pdf("Reglamento del Rastro del Municipio de Tala, Jalisco"))
        self.portal.pagina("/reglamentos", (almacen.url + "/x/r.pdf", "Reglamento del Rastro"))
        self.assertEqual(self.correr()["actualizadas"], [])
        self.assertNotIn("GET /x/r.pdf", almacen.pedidas)
        c = self.celda("rastro")
        self.assertEqual((c["estado"], c["url"]), ("solo-enlace", almacen.url + "/x/r.pdf"))

    def test_caida_de_red_al_leer_robots_no_se_toma_como_permiso(self) -> None:
        """Caso real: la conexion se corto a media carga y volvio minutos despues."""
        red, url = um.Red(5, 1), "https://x.gob.mx/images/r.pdf"
        with mock.patch.object(red, "_abrir", side_effect=RuntimeError("URLError: getaddrinfo failed")):
            with self.assertRaises(RuntimeError):
                red.permitido(url)
        prohibe = (url, {"content-type": "text/plain"}, b"User-agent: *\nDisallow: /images/\n")
        with mock.patch.object(red, "_abrir", return_value=prohibe):
            self.assertFalse(red.permitido(url))
        with mock.patch.object(red, "_abrir", side_effect=RuntimeError("HTTPError: HTTP Error 404: Not Found")):
            self.assertTrue(red.permitido("https://y.gob.mx/images/r.pdf"))

    def test_titulo_que_no_nombra_la_norma_se_sustituye_por_el_del_tipo(self) -> None:
        """Caso real: el bando de Mexticacan quedaba como «Disposiciones juridicas expedidas por el ayuntamiento»."""
        e = um.Enlace("https://x.gob.mx/regPolicia.pdf", "Disposiciones jurídicas expedidas por el ayuntamiento respectivo; x", "", "https://x.gob.mx/", "portal")
        src = um._fuente("mun-tala-justicia-civica", "Tala", "justicia-civica", e.texto, None, e, None)
        self.assertEqual(src["title"], f"{um.TIPOS['justicia-civica'].titulo} (Municipio de Tala, Jalisco)")

    def test_carpeta_de_google_drive_queda_solo_como_enlace(self) -> None:
        self.portal.pagina("/reglamentos", ("https://drive.google.com/file/d/abc/view", "Reglamento del Rastro"))
        self.assertEqual(self.correr()["actualizadas"], [])
        c = self.celda("rastro")
        self.assertEqual(c["estado"], "solo-enlace")
        self.assertIn("Google", c["motivo"])

    def test_si_el_primero_no_pasa_los_controles_se_prueba_el_siguiente(self) -> None:
        self.portal.pagina(
            "/reglamentos", ("/docs/otro.pdf", "Reglamento de Mercados 2025"), ("/docs/mercados.pdf", "Reglamento de Mercados 2020"),
        )
        self.guardar("municipios-jalisco.json", {"municipios": ["Bolaños", "Tala"], "fichas": {}})
        self.portal.archivo("/docs/otro.pdf", pdf("Reglamento de Mercados del Municipio de Bolaños, Jalisco"))
        self.assertEqual(self.correr()["actualizadas"], ["mun-tala-mercados"])
        self.assertEqual(self.fuentes()["mun-tala-mercados"]["anio"], 2020)
        self.portal.pedidas.clear()
        self.correr()
        self.assertNotIn("GET /docs/otro.pdf", self.portal.pedidas)  # el rechazo se recuerda

    def test_icono_antes_del_titulo_no_borra_el_nombre(self) -> None:
        """Caso real: San Martin de Hidalgo enlaza dos veces cada PDF, primero desde un icono y luego desde el titulo."""
        dos = '<a href="/f/a1.pdf"><i class="icon"></i></a></div><div><a href="/f/a1.pdf"><h5>Reglamento de Cementerios</h5></a>'
        self.assertEqual([um.titulo_de(e) for e in um.extraer_enlaces(dos, "https://tala.gob.mx/", "portal")], ["Reglamento de Cementerios"])
        self.portal.pagina("/reglamentos", ("/docs/a1.pdf", "<i></i>"), ("/uno", "Reglamentos: cementerios"))
        self.portal.pagina("/uno", ("/docs/a1.pdf", "Reglamento de Cementerios"))
        self.portal.archivo("/docs/a1.pdf", pdf("Reglamento de Cementerios del Municipio de Tala, Jalisco"))
        self.assertEqual(self.correr()["actualizadas"], ["mun-tala-panteones"])

    def test_portal_que_pide_su_lista_por_apartado(self) -> None:
        """Caso real: Tepatitlan carga sus 95 reglamentos con una consulta de lectura que hace la propia pagina."""
        raiz = self.portal.url + "/t/"
        programa = f'<script>const RUTA ="{raiz}";</script><a href="/login/">Transparencia</a><script>let apartado_id = 20;</script>'
        self.portal.pagina("/reglamentos", extra=programa + '<script src="/t/views/articulos/script/apartado.js"></script>')
        self.portal.rutas["/t/views/articulos/php/apartado.ajax.php?opcion=mostrar_contenido&apartado_id=20"] = (
            "text/html", json.dumps({"apartado": {"archivos": [{"titulo": "Reglamento de Mercados", "archivo": "documentos/ap-20/1_FD.pdf"}]}}).encode(),
        )
        self.portal.archivo("/t/documentos/ap-20/1_FD.pdf", pdf("Reglamento de Mercados del Municipio de Tala, Jalisco"))
        self.assertEqual(self.correr()["actualizadas"], ["mun-tala-mercados"])
        self.assertEqual(self.fuentes()["mun-tala-mercados"]["url"], raiz + "documentos/ap-20/1_FD.pdf")
        self.assertNotIn("GET /login/", self.portal.pedidas)  # nunca se abren paginas de sesion

    def test_primero_se_leen_las_paginas_que_nombran_una_norma_buscada(self) -> None:
        """Caso real: San Martin de Hidalgo dedica una pagina a cada uno de sus 75 reglamentos y el limite son 70."""
        self.portal.pagina(
            "/reglamentos", *((f"/r/{i}", f"Reglamento de Turismo {i}") for i in range(6)), ("/r/x", "Reglamento del Rastro Municipal"),
        )
        for i in range(6):
            self.portal.pagina(f"/r/{i}")
        self.portal.pagina("/r/x")
        with mock.patch.object(um, "MAX_PAGINAS", 4):
            self.correr()
        self.assertIn("GET /r/x", self.portal.pedidas)

    def test_archivo_excluido_a_mano_no_se_toma(self) -> None:
        """Caso real: el «Bando de Policia» de Arandas contiene el Reglamento de Mercados."""
        url = self.portal.url + "/docs/mercados.pdf"
        self.guardar("municipios-jalisco.json", {"municipios": ["Tala"], "fichas": {}, "excluidos": {url: "contiene otra norma"}})
        self.assertEqual(self.correr()["actualizadas"], [])
        self.assertEqual(self.leer("cobertura-municipal.json")["municipios"]["tala"]["descartados"][url], ["descartado", "contiene otra norma"])

    def test_ficha_estatal_cubre_lo_que_el_portal_no_tiene(self) -> None:
        self.fichas.pagina("/ficha/7", ("/files/rastro.pdf", "Reglamento del Rastro"), ("/files/m.pdf", "Reglamento de Mercados 2026"))
        self.fichas.archivo("/files/rastro.pdf", pdf("Reglamento del Rastro del Municipio de Tala, Jalisco"))
        self.assertEqual(self.correr()["actualizadas"], ["mun-tala-mercados", "mun-tala-rastro"])
        self.assertEqual(self.fuentes()["mun-tala-rastro"]["origen"], "ficha-estatal")
        self.assertEqual(self.fuentes()["mun-tala-mercados"]["origen"], "portal")

    def test_ficha_estatal_con_uno_mas_reciente_reemplaza_al_suyo(self) -> None:
        self.fichas.pagina("/ficha/7", ("/files/r24.pdf", "Reglamento del Rastro 2024"))
        self.fichas.archivo("/files/r24.pdf", pdf("Reglamento del Rastro del Municipio de Tala, Jalisco"))
        self.correr()
        self.fichas.pagina("/ficha/7", ("/files/r24.pdf", "Reglamento del Rastro 2024"), ("/files/r26.pdf", "Reglamento del Rastro 2026"))
        self.fichas.archivo("/files/r26.pdf", pdf("Reglamento del Rastro del Municipio de Tala, Jalisco, reformado"))
        self.assertEqual(self.correr()["actualizadas"], ["mun-tala-rastro"])
        self.assertTrue(self.fuentes()["mun-tala-rastro"]["url"].endswith("/r26.pdf"))

    def test_servidor_que_no_informa_la_version_se_compara_por_contenido(self) -> None:
        """Caso real: www.apiservice.mx responde 405 a HEAD, asi que un archivo corregido pasaba inadvertido."""
        self.portal.sin_head = True
        self.correr()
        self.assertEqual(self.correr()["actualizadas"], [])
        self.portal.archivo("/docs/mercados.pdf", pdf("Reglamento de Mercados del Municipio de Tala, Jalisco, reformado"))
        self.assertEqual(self.correr()["actualizadas"], ["mun-tala-mercados"])

    def test_compendio_federal_es_el_ultimo_recurso(self) -> None:
        fila = (
            '<tr><td><a href=javascript:void(window.open("fichaOrdenamiento.php?idArchivo=55&ambito=MUNICIPAL","","width=4"))>'
            "Reglamento del Rastro de Tala</a></td><td>00-00-0000</td><td>Sin Reforma</td></tr>"
        )
        self.oj.pagina("/lista?id=900", extra=f"<table>{fila}</table>")
        self.oj.pagina("/archivo?id=55", ("./Documentos/wo55.pdf", "Descargar"))
        self.oj.archivo("/Documentos/wo55.pdf", pdf("Reglamento del Rastro del Municipio de Tala, Jalisco"))
        self.assertIn("mun-tala-rastro", self.correr()["actualizadas"])
        self.assertEqual(self.fuentes()["mun-tala-rastro"]["origen"], "compendio-federal")

    def test_descarga_cortada_se_reanuda_y_si_no_se_puede_no_se_acepta(self) -> None:
        """Caso real: el servidor de Zapopan corta cada respuesta a los 165 KB; el PDF a medias perdia paginas y letras."""
        self.portal.corte = 1_500
        self.assertGreater(len(self.portal.rutas["/docs/mercados.pdf"][1]), 2 * self.portal.corte)
        self.portal.rutas["/reglamentos"] = ("text/html", self.portal.rutas["/reglamentos"][1])
        url = self.portal.url + "/docs/mercados.pdf"
        red = um.Red(5, 1)
        self.assertEqual(red.pedir(url)[2], self.portal.rutas["/docs/mercados.pdf"][1])
        self.portal.reanuda = False
        with self.assertRaisesRegex(RuntimeError, "incompleta"):
            red.pedir(url)

    def test_hoja_escaneada_de_lado_se_endereza(self) -> None:
        """Caso real: Atemajac de Brizuela y Ahualulco publican sus reglamentos escaneados de lado."""
        bien = "Articulo 1. Los locatarios de la plaza pagan $98.00 en la caja del Municipio de Tala. " * 30
        derechas = [0, 270, 0, 90]  # Atemajac mezcla orientaciones en un mismo archivo

        def leer(ruta: Path, giro: int = 0, hojas: list[int] | None = None) -> list[str]:
            leidas = ["ANEXO UNO" if giro == 0 else "y de la"] + [bien if giro == g else "h Sh mu Ju dy E K " for g in derechas[1:]]
            return [leidas[i] for i in (range(4) if hojas is None else hojas)]

        with mock.patch("sync_normativa.ocr_pages", side_effect=leer) as lector:
            self.assertEqual(um.convertir(pdf_escaneado(paginas=4)), (["ANEXO UNO"] + [bien.strip()] * 3, True))
        self.assertEqual([c.args[1:] for c in lector.call_args_list], [(), (90, [0, 1, 3]), (270, [0, 1]), (180, [0])])

    def test_escaneado_pasa_por_ocr_y_queda_marcado(self) -> None:
        self.portal.archivo("/docs/mercados.pdf", pdf_escaneado())
        leido = ["Reglamento de Mercados del Municipio de Tala, Jalisco. " + "Articulo 1. Los locatarios de la plaza pagan $98.00 en la caja. " * 80]
        with mock.patch("sync_normativa.ocr_pages", return_value=leido):
            self.assertEqual(self.correr()["actualizadas"], ["mun-tala-mercados"])
        self.assertIn(sync_normativa.OCR_MARK, self.md("mercados"))
        self.assertTrue(self.leer("manifest.json")["sources"]["mun-tala-mercados"]["ocr"])

    def test_texto_invisible_del_escaner_se_vuelve_a_leer_y_queda_marcado(self) -> None:
        """Caso real: Cihuatlan publica 'instaiacion ie tomas rJe asue' como texto de su reglamento de agua."""
        bien = "Articulo 1. Los locatarios de la plaza pagan $98.00 en la caja del Municipio de Tala. "
        mal = "Articuio i Lcs iocatarics ie ia pfaza pagari $gB OO eri ia caia dei Municipic dc Taia "
        with mock.patch("sync_normativa.ocr_pages", return_value=[bien * 30]):
            self.assertEqual(um.convertir(pdf_escaneado(mal)), ([(bien * 30).strip()], True))
        with mock.patch("sync_normativa.ocr_pages", return_value=[mal * 30]):  # se queda la lectura mas legible
            paginas, ocr = um.convertir(pdf_escaneado(bien))
        self.assertIn("$98.00 en la caja", paginas[0])
        self.assertTrue(ocr)
        with mock.patch.object(um, "MAX_PAGINAS_OCR", 1), mock.patch("sync_normativa.ocr_pages") as lector:
            self.assertTrue(um.convertir(pdf_escaneado(bien, paginas=2))[1])
        lector.assert_not_called()
        with self.assertRaisesRegex(um.NoLegible, "tabla escaneada"):
            um.convertir(pdf_escaneado(bien), tabla=True)

    def test_descarte_por_materia_no_bloquea_el_tipo_correcto(self) -> None:
        self.portal.pagina("/reglamentos", ("/docs/mercados.pdf", "Reglamento de Anuncios"))
        self.assertEqual(self.correr()["actualizadas"], [])
        self.portal.pagina("/reglamentos", ("/docs/mercados.pdf", "Reglamento de Mercados"))
        self.assertEqual(self.correr()["actualizadas"], ["mun-tala-mercados"])

    def test_presupuesto_sin_nombre_se_guarda_con_aviso(self) -> None:
        self.portal.pagina("/reglamentos", ("/docs/p.pdf", "Presupuesto de Egresos 2026"))
        self.portal.archivo("/docs/p.pdf", pdf("Presupuesto de egresos para el ejercicio fiscal 2026"))
        self.assertEqual(self.correr()["actualizadas"], ["mun-tala-presupuesto-egresos"])
        self.assertIn(um.SIN_NOMBRE, self.leer("manifest.json")["sources"]["mun-tala-presupuesto-egresos"]["aviso"])

    def test_reforma_suelta_queda_solo_como_enlace(self) -> None:
        self.portal.archivo("/docs/mercados.pdf", pdf("Se reforma el artículo 20 del Reglamento de Mercados del Municipio de Tala, Jalisco", desde=20))
        self.assertEqual(self.correr()["actualizadas"], [])
        norma = self.leer("cobertura-municipal.json")["municipios"]["tala"]["normas"]["mercados"]
        self.assertEqual((norma["estado"], norma["motivo"]), ("solo-enlace", um.ES_REFORMA))

    def test_archivo_con_varias_normas_se_guarda_con_aviso(self) -> None:
        """Caso real: Zacoalco publica un tomo con diez reglamentos; el articulo 4 existe en todos."""
        uno = "REGLAMENTO DE MERCADOS DE TALA\nArticulo 1.- Objeto.\n" + "Regula los puestos del mercado.\n" * 60
        otro = "REGLAMENTO DE PARQUES Y JARDINES\nCAPITULO I\nARTÍCULO 1º.- Objeto.\n"
        self.assertIn("parques y jardines", um.aviso_del_texto(uno + otro))
        self.assertEqual(um.aviso_del_texto(uno + "REGLAMENTO DE MERCADOS\nArticulo 1.- Objeto.\n"), "")  # mismo titulo recortado
        self.assertEqual(um.aviso_del_texto(uno + "REGLAMENTO DE PARQUES Y JARDINES\nEn lo no previsto se aplica.\n"), "")
        self.assertIn("iniciativa", um.aviso_del_texto("Iniciativa de Reglamento de Mercados. " + uno + otro))

    def test_texto_presentado_como_iniciativa_se_guarda_con_aviso(self) -> None:
        """Caso real: Ejutla, Mixtlan y otros publican como reglamento de carrera policial un texto titulado «iniciativa»."""
        self.portal.archivo("/docs/mercados.pdf", pdf("Iniciativa de Reglamento de Mercados del Municipio de Tala, Jalisco"))
        self.assertEqual(self.correr()["actualizadas"], ["mun-tala-mercados"])
        self.assertIn("iniciativa", self.md("mercados").split("<!-- page: 1 -->")[0])
        self.assertIn("iniciativa", query_normativa.avisos_vigencia(self.root, {"mun-tala-mercados"}, hoy=HOY)[0])

    def test_escaneado_ilegible_queda_solo_como_enlace(self) -> None:
        self.portal.archivo("/docs/mercados.pdf", pdf_escaneado())
        leido = ["Reglamento de Mercados del Municipio de Tala " + "OSERESyAEa TAiS PER ESEOS umRN paz ENEE Eda qx " * 60]
        with mock.patch("sync_normativa.ocr_pages", return_value=leido):
            self.assertEqual(self.correr()["actualizadas"], [])
        c = self.celda("mercados")
        self.assertEqual(c["estado"], "solo-enlace")
        self.assertIn("ilegible", c["motivo"])

    def test_pdf_con_letras_separadas_se_vuelve_a_leer_por_ocr(self) -> None:
        """Caso real: los PDF de Zapotlanejo en el compendio traen 'Pr e s id e nt e M u nic ip a l'."""
        roto = [" ".join("Articulo 1. Los locatarios del mercado pagaran sus derechos en la tesoreria") for _ in range(20)]
        self.portal.archivo("/docs/mercados.pdf", pdf("R e g l a m e n t o  d e  M e r c a d o s  d e  T a l a", *roto))
        leido = ["Reglamento de Mercados del Municipio de Tala. " + "Articulo 1. Los locatarios pagan sus derechos en la caja. " * 60]
        with mock.patch("sync_normativa.ocr_pages", return_value=leido):
            self.assertEqual(self.correr()["actualizadas"], ["mun-tala-mercados"])
        self.assertIn(sync_normativa.OCR_MARK, self.md("mercados"))

    def test_fallo_pasajero_del_ocr_se_reintenta_en_la_siguiente_corrida(self) -> None:
        self.portal.archivo("/docs/mercados.pdf", pdf_escaneado())
        with mock.patch("sync_normativa.ocr_pages", side_effect=RuntimeError("proceso interrumpido")):
            self.assertEqual(self.correr()["actualizadas"], [])
        leido = ["Reglamento de Mercados del Municipio de Tala. " + "Articulo 1. Los locatarios pagan sus derechos en la caja. " * 60]
        with mock.patch("sync_normativa.ocr_pages", return_value=leido):
            self.assertEqual(self.correr()["actualizadas"], ["mun-tala-mercados"])

    def test_lo_que_el_portal_marca_abrogado_no_se_toma_de_otra_fuente(self) -> None:
        """Caso real: Guadalajara marca abrogado su Reglamento de Estacionamientos y el compendio federal aun lo ofrece."""
        self.portal.pagina("/reglamentos", ("/docs/r.pdf", "Reglamento del Rastro (Abrogado)"), ("/docs/mercados.pdf", "Reglamento de Mercados"))
        self.fichas.pagina("/ficha/7", ("/files/rastro.pdf", "Reglamento del Rastro"))
        self.fichas.archivo("/files/rastro.pdf", pdf("Reglamento del Rastro del Municipio de Tala, Jalisco"))
        self.assertEqual(self.correr()["actualizadas"], ["mun-tala-mercados"])
        self.assertEqual(self.celda("rastro")["estado"], "abrogado")
        self.assertIn("| A |", (self.root / "knowledge/COBERTURA-MUNICIPAL.md").read_text(encoding="utf-8"))

    def test_patrimonio_historico_no_cuenta_como_abrogado(self) -> None:
        """Caso real: Jesus Maria publica el reglamento estatal de «Valores Artisticos e Historicos»."""
        self.portal.pagina("/reglamentos", ("/docs/r.pdf", "Reglamento de la Dirección del Patrimonio y Valores Artísticos e Históricos"))
        self.correr()
        self.assertEqual(self.celda("patrimonio")["estado"], "no-localizado")

    def test_buscador_publico_de_la_plataforma_compartida(self) -> None:
        """Tecolotlan, Tequila y otros cargan su lista con JavaScript desde /api/<entidad>/search."""
        self.portal.pagina("/transparencia", extra='<script src="/js/frontend.js?id=1"></script><main-navbar></main-navbar>')
        hallado = {"title": "GACETA 1. REGLAMENTO DEL RASTRO MUNICIPAL 2020", "url": self.portal.url + "/s/q1.pdf", "type": "media"}
        self.portal.rutas["/api/municipio/search?pattern=rastro&page=1"] = (
            "application/json", json.dumps({"data": [hallado], "meta": {"last_page": 1}}).encode(),
        )
        self.portal.archivo("/s/q1.pdf", pdf("Reglamento del Rastro del Municipio de Tala, Jalisco"))
        self.assertEqual(self.correr()["actualizadas"], ["mun-tala-rastro"])

    def test_portal_de_transparencia_que_lee_su_api_publica(self) -> None:
        """Caso real: Atengo, Ahualulco, Chimaltitan, Valle de Juarez y Zapotiltic; la pagina llega vacia y la lista viene de la API."""
        self.portal.rutas["/transparencia"] = ("text/html", b'<title>Portal de Transparencia</title><app-root></app-root><script src="main.7c3f.js" type="module"></script>')
        api = self.portal.url + "/sot-tala/api/es-MX/"
        self.portal.rutas["/main.7c3f.js"] = ("application/javascript", f'this.apiUrl="",this.apiUrl="{api}"'.encode())
        base = "/sot-tala/api/es-MX/obligaciones/GetDetalleObligacionWeb/1/LTAIPEJM/"
        docs = [
            {"obligacionId": 28, "lineaId": 14, "anio": "2015", "descripcionCorta": "Reglamento de Rastro Municipal", "tipoArchivo": ".pdf"},
            {"obligacionId": 28, "lineaId": 1, "anio": "2019", "descripcionCorta": "Leyenda", "tipoArchivo": ""},
        ]
        self.portal.rutas[base + "8/2/d/28"] = ("application/json", json.dumps({"nombre": "Reglamentos municipales", "obligacionDets": docs}).encode())
        hoja = [{"obligacionId": 61, "lineaId": 9, "anio": "2026", "descripcionCorta": "_2026", "tipoArchivo": ".xlsx"}]
        self.portal.rutas[base + "8/5/e/61"] = ("application/json", json.dumps({"nombre": "Plantilla de personal", "obligacionDetsNormatividades": hoja}).encode())
        archivo = "/sot-tala/api/es-MX/obligacionDets/GetFileObligacionDet/"
        self.portal.archivo(archivo + "28/14", pdf("Reglamento del Rastro del Municipio de Tala, Jalisco"))
        filas = [["Municipio de Tala, Jalisco. Plantilla de personal"]] + [["Auxiliar", n, 8500.5] for n in range(60)]
        self.portal.archivo(archivo + "61/9", xlsx(filas), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        self.assertEqual(self.correr()["actualizadas"], ["mun-tala-plantilla", "mun-tala-rastro"])
        self.assertEqual((self.celda("rastro")["anio"], self.celda("plantilla")["anio"]), (2015, 2026))

    def test_direccion_del_directorio_que_ya_no_existe_cae_a_la_portada(self) -> None:
        self.directorio({"Tala": ("", self.portal.url + "/ruta/vieja")})
        self.assertEqual(self.correr()["actualizadas"], ["mun-tala-mercados"])

    def test_numero_de_ficha_del_directorio_estatal(self) -> None:
        self.guardar("municipios-jalisco.json", {"municipios": ["Tala"]})
        grupos = json.loads(self.dir.rutas["/directorio"][1])
        grupos[0]["dependencias"][0]["sitio_anterior_transparencia"] = "http://transparencia.info.jalisco.gob.mx/transparencia/municipio/12"
        self.dir.rutas["/directorio"] = ("application/json", json.dumps(grupos).encode())
        self.fichas.pagina("/ficha/12", ("/files/rastro.pdf", "Reglamento del Rastro"))
        self.fichas.archivo("/files/rastro.pdf", pdf("Reglamento del Rastro del Municipio de Tala, Jalisco"))
        self.assertIn("mun-tala-rastro", self.correr()["actualizadas"])

    def test_ficha_estatal_que_enlaza_el_propio_portal(self) -> None:
        """Caso real: la portada de Atenguillo enlaza su ficha 384, que el directorio estatal no registra."""
        self.guardar("municipios-jalisco.json", {"municipios": ["Tala"]})
        self.portal.rutas["/reglamentos"] = ("text/html", (
            b'<a href="https://transparencia.info.jalisco.gob.mx/transparencia/municipio/384">Sitio anterior de Transparencia</a>'))
        self.fichas.pagina("/ficha/384", ("/files/rastro.pdf", "Reglamento del Rastro"))
        self.fichas.archivo("/files/rastro.pdf", pdf("Reglamento del Rastro del Municipio de Tala, Jalisco"))
        self.assertIn("mun-tala-rastro", self.correr()["actualizadas"])
        self.assertEqual(self.leer("cobertura-municipal.json")["municipios"]["tala"]["portal"]["ficha"], 384)

    def test_fragmentos_que_la_pagina_incluye_se_leen_con_ella(self) -> None:
        """Caso real: la lista de reglamentos de Ixtlahuacan de los Membrillos entra con w3-include-html."""
        self.portal.rutas["/reglamentos"] = ("text/html", b'<div w3-include-html="partes/lista_a.html"></div><script>w3IncludeHTML();</script>')
        self.portal.rutas["/partes/lista_a.html"] = ("text/html", b'<a href="/docs/r.pdf">Reglamento del Rastro</a>')
        self.portal.archivo("/docs/r.pdf", pdf("Reglamento del Rastro del Municipio de Tala, Jalisco"))
        self.assertIn("mun-tala-rastro", self.correr()["actualizadas"])

    def test_version_para_imprimir_no_se_visita(self) -> None:
        """Caso real: Atotonilco repite cada pagina con ?tmpl=component&print=1 y agotaba el limite de paginas."""
        self.portal.rutas["/reglamentos"] = ("text/html", b'<a href="/reglamentos/x?tmpl=component&amp;print=1">Imprimir reglamentos</a>')
        self.correr()
        self.assertFalse([p for p in self.portal.pedidas if "print=1" in p])

    def test_visor_de_google_sobre_un_archivo_oficial_no_es_almacen_cerrado(self) -> None:
        self.portal.rutas["/reglamentos"] = ("text/html", (
            b'<iframe src="https://docs.google.com/viewer?url=https%3A%2F%2Ftala.gob.mx%2Fr.pdf&embedded=true"></iframe>'
            b'<iframe src="https://docs.google.com/gview?url=https://tala.gob.mx/r.pdf"></iframe>'
            b'<iframe src="https://drive.google.com/viewerng/viewer?embedded=true&url=https://tala.gob.mx/r.pdf"></iframe>'))
        self.correr()
        self.assertNotIn("incrustado", self.leer("cobertura-municipal.json")["municipios"]["tala"]["portal"])

    def test_archivos_incrustados_desde_un_servicio_cerrado_quedan_declarados(self) -> None:
        """Caso real: Atenguillo y Chiquilistlan muestran sus reglamentos en un recuadro que lee Google Drive."""
        self.portal.rutas["/reglamentos"] = ("text/html", (
            b'<iframe src="https://www.google.com/maps/embed?pb=1"></iframe><iframe src="https://solucionarchivos.com/tala/listing?id=1"></iframe>'))
        self.correr()
        self.assertEqual(self.leer("cobertura-municipal.json")["municipios"]["tala"]["portal"]["incrustado"], self.portal.url + "/reglamentos")
        self.assertIn(self.portal.url + "/reglamentos", (self.root / "knowledge/COBERTURA-MUNICIPAL.md").read_text(encoding="utf-8"))

    def test_explorador_de_drive_dentro_del_portal_es_almacen_cerrado(self) -> None:
        """Caso real: La Huerta lista una carpeta de Google Drive con enlaces firmados que caducan."""
        self.portal.rutas["/reglamentos"] = ("text/html", b'<div class="lh-drive-explorer" data-api="./api/list.php"></div>')
        self.correr()
        self.assertEqual(self.leer("cobertura-municipal.json")["municipios"]["tala"]["portal"]["incrustado"], self.portal.url + "/reglamentos")

    def test_anio_de_un_presupuesto_se_toma_del_documento_si_el_titulo_no_coincide(self) -> None:
        self.portal.pagina("/reglamentos", ("/docs/p.pdf", "Presupuesto de Egresos 2026"))
        self.portal.archivo("/docs/p.pdf", pdf("Municipio de Tala. Presupuesto de Egresos para el ejercicio fiscal 2025"))
        self.correr()
        self.assertEqual(self.fuentes()["mun-tala-presupuesto-egresos"]["anio"], 2025)

    def test_presupuesto_de_un_ejercicio_pasado_solo_deja_su_enlace(self) -> None:
        self.portal.pagina("/reglamentos", ("/docs/p.pdf", "Presupuesto de Egresos 2020"))
        self.portal.archivo("/docs/p.pdf", pdf("Municipio de Tala. Presupuesto de Egresos para el ejercicio fiscal 2020"))
        self.assertNotIn("mun-tala-presupuesto-egresos", self.correr()["actualizadas"])
        norma = self.leer("cobertura-municipal.json")["municipios"]["tala"]["normas"]["presupuesto-egresos"]
        self.assertEqual((norma["estado"], norma["anio"]), ("solo-enlace", 2020))
        self.assertIn("ejercicio 2020", norma["motivo"])
        self.assertNotIn("GET /docs/p.pdf", self.portal.pedidas)

    def test_presupuesto_que_no_dice_su_ejercicio_solo_deja_su_enlace(self) -> None:
        self.portal.pagina("/reglamentos", ("/docs/p.pdf", "Presupuesto de Egresos"))
        self.portal.archivo("/docs/p.pdf", pdf("Municipio de Tala. Presupuesto de Egresos"))
        self.assertNotIn("mun-tala-presupuesto-egresos", self.correr()["actualizadas"])
        norma = self.leer("cobertura-municipal.json")["municipios"]["tala"]["normas"]["presupuesto-egresos"]
        self.assertEqual(norma["estado"], "solo-enlace")
        self.assertIn("no dice de qué ejercicio", norma["motivo"])

    def test_presupuesto_viejo_con_titulo_equivocado_tampoco_entra(self) -> None:
        self.portal.pagina("/reglamentos", ("/docs/p.pdf", "Presupuesto de Egresos 2026"))
        self.portal.archivo("/docs/p.pdf", pdf("Municipio de Tala. Presupuesto de Egresos para el ejercicio fiscal 2021"))
        self.assertNotIn("mun-tala-presupuesto-egresos", self.correr()["actualizadas"])
        self.assertEqual(self.leer("cobertura-municipal.json")["municipios"]["tala"]["normas"]["presupuesto-egresos"]["anio"], 2021)

    def test_archivo_nombrado_dentro_de_un_script_toma_el_texto_que_lo_acompana(self) -> None:
        """Caso real: Guadalajara publica su presupuesto dentro de una gaceta y lo dice en un arreglo de JavaScript."""
        self.portal.rutas["/reglamentos"] = ("text/html", (
            '<script>var DOCS = {"2026":[["modif","1.a modificacion del Presupuesto de Egresos 2026","Gaceta","/docs/GacetaTomoIII.pdf"],'
            '["decreto","Decreto de Presupuesto de Egresos 2026","Gaceta Tomo VI, 19 dic 2025","/docs/GacetaTomoVI-2025.pdf"]]}</script>').encode())
        self.portal.archivo("/docs/GacetaTomoVI-2025.pdf", pdf("Municipio de Tala. Decreto de Presupuesto de Egresos para el ejercicio fiscal 2026"))
        self.assertIn("mun-tala-presupuesto-egresos", self.correr()["actualizadas"])
        self.assertTrue(self.fuentes()["mun-tala-presupuesto-egresos"]["url"].endswith("/docs/GacetaTomoVI-2025.pdf"))

    def test_otros_documentos_del_mismo_tipo_quedan_enlistados(self) -> None:
        self.portal.pagina("/reglamentos", ("/docs/mercados.pdf", "Reglamento de Mercados 2024"), ("/docs/m2.pdf", "Reglamento del Mercado Hidalgo"))
        self.correr()
        self.assertEqual([o["url"] for o in self.celda("mercados")["otros"]], [self.portal.url + "/docs/m2.pdf"])

    def test_libro_de_excel_se_lee_por_celdas(self) -> None:
        self.portal.pagina("/reglamentos", ("/docs/plantilla.xlsx", "Plantilla de Personal 2026"))
        filas = [["Municipio de Tala, Jalisco. Plantilla de personal"], ["Puesto", "Plazas", "Sueldo"]] + [["Auxiliar", n, 8500.5] for n in range(60)]
        self.portal.archivo("/docs/plantilla.xlsx", xlsx(filas), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        self.assertEqual(self.correr()["actualizadas"], ["mun-tala-plantilla"])
        self.assertIn("| Auxiliar | 59 | 8500.5 |", self.md("plantilla"))

    def test_hojas_ocultas_del_libro_no_se_transcriben(self) -> None:
        """Caso real: el formato de presupuesto de la ASEJ oculta catalogos con los 125 municipios y tapaban la hoja de Ayutla."""
        libro = xlsx([["Presupuesto de egresos de Tala, Jalisco"], ["1000", 8500.5]], oculta=[["Acatic", "Municipal"]])
        self.assertEqual(["Acatic" in p for p in um.leer_xlsx(libro)], [False])

    def test_remuneraciones_mensuales_por_puesto_son_el_tabulador(self) -> None:
        """Caso real: el tabulador de Cihuatlan no usa la palabra 'tabulador' dentro del libro."""
        texto = "H. Ayuntamiento Constitucional de Tala, Jalisco. Las remuneraciones mensuales por puesto, incluidas todas las prestaciones " + "Auxiliar 8,500.50 " * 60
        self.assertIsNone(um.revisar(texto, "plantilla", "Tala", ["Tala", "Tonala"]))

    def test_una_norma_que_cubre_dos_tipos_se_guarda_una_vez(self) -> None:
        self.portal.pagina("/reglamentos", ("/docs/mc.pdf", "Reglamento de Mercados y Comercio"))
        self.portal.archivo("/docs/mc.pdf", pdf("Reglamento de Mercados y Comercio del Municipio de Tala, Jalisco"))
        self.assertEqual(len(self.correr()["actualizadas"]), 1)
        self.assertEqual(self.celda("mercados")["source_id"], self.celda("padron-licencias")["source_id"])

    def test_enlaces_dentro_de_datos_o_marcos_tambien_se_siguen(self) -> None:
        self.portal.pagina("/marco", ("/docs/rastro.pdf", "Reglamento del Rastro"))
        self.portal.archivo("/docs/rastro.pdf", pdf("Reglamento del Rastro del Municipio de Tala, Jalisco"))
        datos = json.dumps({"props": {"texto": f'<iframe src="{self.portal.url}/marco" title="Reglamentos municipales"></iframe>'}})
        self.portal.pagina("/reglamentos", extra=f'<div id="app" data-page="{html.escape(datos)}"></div>')
        self.assertEqual(self.correr()["actualizadas"], ["mun-tala-rastro"])

    def test_portal_que_publica_su_lista_como_json(self) -> None:
        """Caso real: Tlaquepaque arma su pagina con JavaScript y entrega los reglamentos en una API publica."""
        self.guardar("municipios-jalisco.json", {"municipios": ["Tala"], "semillas": {"Tala": [self.portal.url + "/api/secciones"]}})
        datos = {"results": [
            {"titulo": "Reglamento del Rastro", "valor": self.portal.url + "/docs/388ed161a99.pdf"},
            {"titulo": "Mercados", "descripcion": '<p><a href="/docs/mercados.pdf">Reglamento de Mercados</a></p>'},
        ]}
        self.portal.rutas["/api/secciones"] = ("application/json; charset=UTF-8", json.dumps(datos).encode())
        self.portal.archivo("/docs/388ed161a99.pdf", pdf("Reglamento del Rastro del Municipio de Tala, Jalisco"))
        self.assertEqual(self.correr()["actualizadas"], ["mun-tala-mercados", "mun-tala-rastro"])

    def test_lista_con_nombres_de_archivo_sueltos_usa_la_carpeta_declarada(self) -> None:
        """Caso real: la API de Tlaquepaque entrega 'REGLAMENTO X.docx' y el sitio lo busca en /uploads/seccion/."""
        lista = self.portal.url + "/api/categoria/47#archivos=/subidos/seccion/"
        self.guardar("municipios-jalisco.json", {"municipios": ["Tala"], "semillas": {"Tala": [lista]}})
        datos = {"results": {"items": [{"titulo": "Reglamento del Rastro", "adjuntos": [{"titulo": "Reglamento del Rastro", "valor": "REGLAMENTO DEL RASTRO.pdf"}]}]}}
        self.portal.rutas["/api/categoria/47"] = ("application/json", json.dumps(datos).encode())
        self.portal.archivo("/subidos/seccion/REGLAMENTO DEL RASTRO.pdf", pdf("Reglamento del Rastro del Municipio de Tala, Jalisco"))
        self.assertIn("mun-tala-rastro", self.correr()["actualizadas"])
        self.assertEqual(self.fuentes()["mun-tala-rastro"]["pagina_oficial"], self.portal.url + "/api/categoria/47")

    def test_materia_escrita_con_guion_en_el_texto(self) -> None:
        self.portal.pagina("/reglamentos", ("/docs/er.pdf", "Reglamento de Entrega Recepción"))
        self.portal.archivo("/docs/er.pdf", pdf("Reglamento de Entrega-Recepción para el Municipio de Tala, Jalisco"))
        self.assertIn("mun-tala-entrega-recepcion", self.correr()["actualizadas"])

    def test_pagina_de_javascript_con_api_publica_se_lee_por_la_api(self) -> None:
        """Caso real: El Salto enlaza /normatividad/<id> por cada ano y el contenido solo esta en su API."""
        self.portal.pagina("/reglamentos", ("/normatividad/696e", "Año 2026"))
        self.portal.rutas["/normatividad/696e"] = ("text/html", b"<html><div id=app></div></html>")
        self.portal.rutas["/api/696e/bloque"] = ("application/json", json.dumps(
            {"text": '<a href="/docs/p.pdf">Presupuesto de Egresos 2026</a>'}).encode())
        self.portal.archivo("/docs/p.pdf", pdf("Municipio de Tala. Presupuesto de Egresos para el ejercicio fiscal 2026"))
        u = self.portal.url
        with mock.patch.object(um, "PAGINA_JS", (re.compile(re.escape(u) + r"/normatividad/(\w+)$"), u + r"/api/\1/bloque"), create=True):
            self.assertIn("mun-tala-presupuesto-egresos", self.correr()["actualizadas"])

    def test_descarga_por_identificador_sin_extension(self) -> None:
        """Caso real: El Salto enlaza /main/download?id=... y el nombre esta en otra celda del renglon."""
        self.portal.rutas["/reglamentos"] = ("text/html", (
            "<h3>REGLAMENTOS DE EL MUNICIPIO DE TALA, JALISCO</h3>"
            '<table><tr><td>01</td><td><a href="/main/download?id=682f8444036b"><img src="/i.png"></a></td>'
            "<td>Reglamento del Rastro Municipal</td><td>16-mayo-2024</td></tr></table>").encode())
        self.portal.archivo("/main/download?id=682f8444036b", pdf("Reglamento del Rastro del Municipio de Tala, Jalisco"))
        self.assertIn("mun-tala-rastro", self.correr()["actualizadas"])
        self.assertTrue(self.fuentes()["mun-tala-rastro"]["title"].startswith("Reglamento del Rastro Municipal"))

    def test_descarga_que_pasa_por_una_pagina_de_javascript_usa_la_api_publica(self) -> None:
        """Caso real: /main/download?id=... de El Salto es una pagina; su API publica dice donde esta el archivo."""
        u = self.portal.url
        self.portal.rutas["/reglamentos"] = ("text/html", (
            '<table><tr><td><a href="/main/download?id=682f"></a></td><td>Reglamento del Rastro Municipal</td></tr></table>').encode())
        self.portal.rutas["/main/download?id=682f"] = ("text/html", b"<html>Preparando descarga...</html>")
        self.portal.rutas["/api/682f"] = ("application/json", b'{"path": "prod/rastro municipal.pdf"}')
        self.portal.archivo("/almacen/prod/rastro municipal.pdf", pdf("Reglamento del Rastro del Municipio de Tala, Jalisco"))
        js = (re.compile(re.escape(u) + r"/main/download\?id=(\w+)$"), u + "/api/{}", u + "/almacen/")
        with mock.patch.object(um, "DESCARGA_JS", js, create=True):
            self.assertIn("mun-tala-rastro", self.correr()["actualizadas"])
            self.portal.pedidas.clear()
            self.assertEqual(self.correr()["actualizadas"], [])
        self.assertNotIn("GET /almacen/prod/rastro municipal.pdf", self.portal.pedidas)

    def test_titulo_registrado_empieza_en_el_nombre_de_la_norma(self) -> None:
        self.portal.pagina("/reglamentos", ("/docs/mercados.pdf", "67 RegistroRegulacion GACETA 1. Reglamento de Mercados del Municipio"))
        self.correr()
        self.assertEqual(self.fuentes()["mun-tala-mercados"]["title"], "Reglamento de Mercados del Municipio (Municipio de Tala, Jalisco)")

    def test_titulo_tomado_del_nombre_del_archivo_se_escribe_con_espacios(self) -> None:
        self.portal.pagina("/reglamentos", ("/docs/mercados.pdf", "reglamento-de-mercados-del-municipio-de-tala"))
        self.correr()
        self.assertEqual(self.fuentes()["mun-tala-mercados"]["title"], "Reglamento de mercados del municipio de tala (Municipio de Tala, Jalisco)")

    def test_matriz_lista_todos_los_tipos_y_la_ley_que_aplica_si_faltan(self) -> None:
        self.correr()
        matriz = (self.root / "knowledge/COBERTURA-MUNICIPAL.md").read_text(encoding="utf-8")
        self.assertIn("Tala", matriz)
        for t in um.TIPOS.values():
            self.assertIn(t.titulo, matriz)
        self.assertIn("jal-ley-hacienda-municipal", matriz)

    def test_corrida_de_un_solo_municipio_no_toca_a_los_demas(self) -> None:
        self.guardar("municipios-jalisco.json", {"municipios": ["Bolaños", "Tala"], "fichas": {}})
        self.correr(solo={"tala"})
        self.assertEqual(list(self.leer("cobertura-municipal.json")["municipios"]), ["tala"])


if __name__ == "__main__":
    unittest.main()
