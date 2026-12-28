#!/usr/bin/env python3
"""Localiza y mantiene al dia las normas internas de los ayuntamientos de Jalisco desde fuentes oficiales.

Por municipio y tipo de norma toma un documento, en este orden: portal del ayuntamiento, segun el directorio del
Gobierno del Estado; ficha del portal estatal de transparencia; Orden Juridico Nacional. Lo que no aparece se
declara no localizado en knowledge/COBERTURA-MUNICIPAL.md; nunca se suple con la norma de otro municipio.
Las leyes de ingresos y las tablas de valores las lleva scripts/update_jalisco.py.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import dataclasses
import datetime as dt
import functools
import heapq
import html
import http.client
import io
import itertools
import json
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
import xml.etree.ElementTree as ET
import zipfile
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, NamedTuple

import pymupdf

import sync_normativa as sn
from update_jalisco import norm, slug

pymupdf.TOOLS.mupdf_display_errors(False)  # los avisos de PDF defectuosos se mezclaban con la salida
pymupdf.TOOLS.mupdf_display_warnings(False)

DIRECTORIO_URL = "https://transparenciasitgej.jalisco.gob.mx/api/api/portal/transparencia_dependencias/search?search=ayuntamiento"
FICHA_URL = "https://transparencia.info.jalisco.gob.mx/transparencia/municipio/{id}"
FICHA_RE = re.compile(r"transparencia\.info\.jalisco\.gob\.mx/transparencia/municipio/(\d+)")
COMPENDIO_URL = "http://www.ordenjuridico.gob.mx/estatal.php?liberado=no&edo=14"
COMPENDIO_LISTA_URL = "http://www.ordenjuridico.gob.mx/despliegaedo.php?edo=14&idPoder={id}&liberado=No"
COMPENDIO_FICHA_URL = "http://www.ordenjuridico.gob.mx/fichaOrdenamiento.php?idArchivo={id}&ambito=MUNICIPAL"

PAUSA = 1.0  # segundos entre visitas a un mismo servidor; si su robots.txt pide mas, se respeta
MAX_PAGINAS = 70
MAX_PROFUNDIDAD = 5
MAX_SEGUNDOS_PORTAL = 900
MAX_BYTES = 150_000_000
MIN_HOJA = 400  # caracteres para creer que una hoja girada se leyo bien y no son letras al azar
MAX_TRAMOS = 200  # veces que se reanuda una descarga que el servidor corta
MAX_PAGINAS_OCR = 250
MAX_TEXTO = 3_000_000
MAX_INTENTOS = 3  # documentos que se prueban por tipo y por fuente
MIN_TEXTO = 600
HILOS = 64  # casi todos esperan su turno en el servidor; la conversion va de uno en uno
REGLAS = 1  # subirlo al cambiar la clasificacion o los controles: se vuelven a revisar los documentos descartados
MIN_LEGIBLE = 0.33  # proporcion de palabras funcionales; un texto normativo legible en espanol ronda 0.40

ORIGENES = ("compendio-federal", "ficha-estatal", "portal")  # de menor a mayor preferencia
VIGENCIA = (
    "Vigencia no acreditada: es el documento que publica la fuente indicada. "
    "Confirma en la gaceta municipal si fue reformado o abrogado."
)
DOC_RE = re.compile(r"\.(pdf|docx?|xlsx?)(?=$|[?#])", re.IGNORECASE)
DESCARGA_RE = re.compile(r"/download\?id=[\w-]+$|/GetFileObligacionDet/\d+/\d+$")  # archivos que se piden por identificador, sin extension
# El Salto descarga con una pagina de JavaScript: (direccion publicada, su API publica, almacen de los archivos)
DESCARGA_JS = (
    re.compile(r"https://v2\.portal\.elsalto\.gob\.mx/main/download\?id=(\w+)$"),
    "https://api.portal.elsalto.gob.mx/public-normativity/{}/getNormativityDocument",
    "https://el-salto-storage.sfo3.digitaloceanspaces.com/",
)
# Sus paginas /normatividad/<id> tambien se arman con JavaScript: (direccion publicada, su API publica)
PAGINA_JS = (
    re.compile(r"https://transparencia\.elsalto\.gob\.mx/normatividad/(\w+)$"),
    r"https://api.portal.elsalto.gob.mx/public-normativity/\1/getNormativityBlock",
)
# Atengo, Ahualulco, Chimaltitan, Valle de Juarez y Zapotiltic usan un mismo portal que llega vacio y lee de su API publica
API_PORTAL_RE = re.compile(r'apiUrl="(https?://[^"]+/sot-[\w-]+/api/es-MX/)"')
SECCIONES_API = ("8/2/d/28", "8/4/c/45", "8/4/e/47", "8/4/i/51", "8/5/c/57", "8/5/e/61", "15/6/NA/313", "15/6/NA/314")  # articulo/fraccion/inciso/obligacion
APARTADO_RE = re.compile(r'\bRUTA\s*=\s*"(https?://[^"]+/)".*?\bapartado_id\s*=\s*(\d+)', re.DOTALL)
INCRUSTADO_RE = re.compile(r"<iframe[^>]+src=[\"']https?://(?:[^\"'/]*(?:solucionarchivos\.com|onedrive|dropbox|sharepoint)|(?:drive|docs)\.google\.com/(?!viewer|gview))|<div[^>]+class=[\"'][^\"']*drive-explorer", re.IGNORECASE)
ALMACEN_CERRADO_RE = re.compile(r"(?:^|\.)(google\.com|dropbox\.com|1drv\.ms|onedrive\.live\.com|sharepoint\.com|mega\.nz)$")
NO_PAGINA_RE = re.compile(r"\.(jpe?g|png|gif|webp|svg|css|js|mp[34]|zip|rar)$|/feed|wp-json|/tag/|/author/|/login\b|[?&](share|replytocom|print|tmpl)=", re.IGNORECASE)
PALABRAS = (
    "hacienda", "catastro", "comercio", "giros", "licencias", "anuncios", "tianguis", "mercado", "panteon", "cementerio", "rastro", "estacionamiento",
    "aseo", "agua potable", "buen gobierno", "justicia", "presupuesto de egresos", "fondo revolvente", "reglamento de viaticos", "austeridad",
    "reglamento de adquisiciones", "compras", "proveedores", "reglamento de obra", "patrimonio", "almacen", "vehiculos", "plantilla", "tabulador",
    "condiciones generales", "puntualidad", "carrera policial", "administracion publica", "organico", "reglamento interior", "reglamento interno",
    "contraloria", "entrega", "archivo municipal",
)
PRIORIDAD = [
    (re.compile(r"reglamentos? (federales|municipal|vigente)|^reglamentos\b|leyes y reglamentos|marco (juridico|normativo)|normativa|normatividad"), 12),
    (re.compile(r"normativos internos|decretos,? acuerdos|reglamentos internos|bandos? de policia"), 10),
    (re.compile(r"presupuesto de egresos|plantilla|tabulador"), 8),
    (re.compile(r"\bart(iculo|s)?\W*(8|15)\b|transparencia"), 6),
    (re.compile(r"reglament|lineamient|politicas|manuales"), 5),
    (re.compile(r"gaceta|fraccion|informacion fundamental|normas"), 2),
]
DESCENTRALIZADO_RE = re.compile(r"descentralizado|\bopd\b|\bdif\b|desarrollo integral de la familia|\bdeporte|\binstituto municipal|\bs ?i ?a ?p ?a\b")
NOMBRE_NORMA_RE = re.compile(
    r"\b(reglamento|bando|c[oó]digo|lineamientos?|pol[ií]ticas?|manual|presupuesto|plantilla|tabulador|condiciones generales|normas?|disposiciones)\b.*",
    re.IGNORECASE,
)
CLASE_RE = re.compile(r"reglament|\bbando|\bcodigo|lineamient|politica|manual|presupuesto|plantilla|tabulador|condiciones|\bnorma|disposicion")
ABROGADO_RE = re.compile(r"\b(abrogad|derogad|obsolet)[oa]s?\b|\babrogarse\b|\bhistoric[oa]s?\b")
FUNCIONALES = frozenset("de la el en los del las que y a para por al con su se o un una no sus lo como es".split())
GENERICO_RE = re.compile(r"(descarg\w*|vista previa|ver|ver (mas|pdf|documento|archivo)|pdf|word|excel|aqui|(haz )?clic\w*( aqui)?|consult\w*|abrir|documento|archivo|enlace|leer( mas)?|link|[\W\d]*)")
DATOS_PERSONALES_RE = re.compile(r"\b[A-Z]{4}\d{6}[HM][A-Z]{5}[A-Z0-9]\d\b|\b[A-ZÑ&]{4}\d{6}[A-Z0-9]{3}\b")
NOMINAL_RE = re.compile(r"nombre (completo|del (servidor|empleado|trabajador|funcionario|personal))|apellido (paterno|materno)|primer apellido|\bnombre\W+(puesto|cargo|categoria)\b")
PILA_RE = re.compile(
    r"\b(?:maria|jose|juan|luis|francisco|jesus|miguel|carlos|alejandr[oa]|jorge|manuel|ricardo|martha|rosa|ana|laura|patricia|veronica|gabriela|leticia"
    r"|margarita|elizabeth|silvia|claudia|adriana|sandra|gloria|teresa|javier|fernand[oa]|raul|eduardo|sergio|roberto|oscar|rafael|arturo|salvador|ramon"
    r"|ruben|alfredo|enrique|armando|daniel|david|gerardo|hector|cesar|alberto|gustavo|hugo|omar|norma|yolanda|irma|lucia|monica|rocio|araceli|lorena)\b"
)

REGLA = r"\b(reglament\w*|ordenanzas?|lineamientos?|politicas?|normas?|disposiciones|criterios)\b"
MANUAL = rf"{REGLA}|\bmanual(es)?\b"
EXCLUYE = re.compile(
    r"\b(ante)?proyecto|\biniciativas?\b|\bdictamen|\bpropuestas?\b|motivos\b|\bconvocatoria|\bformatos?\b|\bsolicitud|\bactas?\b|\bminuta"
    r"|\binformes?\b|\breportes?\b|\bavances?\b|\bencuesta|\bcurso|\bcapacitacion|\bfe de erratas|\bderogad|\babrogad|\banterior\b|\bhistoric"
    r"|\bantigu|\bpoa\b|\bprograma (anual|operativo)|\breformas? (a|al|del?)\b|^reformas?\b|\b(se|que|y) (reforman?|modifican?|adicionan?|abrogan?|derogan?)\b|^(reforman?|modifica\w*|adiciona\w*)\b"
    r"|\bmanual (de|general de) organizacion|\borganigrama|\b(de|a) la ley\b|\bfederal|\bfederacion|\bestatal|\bpoder (ejecutivo|judicial|legislativo)"
    r"|\bsistema nacional|\bitei\b|\bconac\b|\bnomina\b|\bplan(es)? de trabajo|^politicas publicas|\bcontestacion\b|\boficio\b"
)
INICIATIVA_RE = re.compile(r"\biniciativa de (?:reglamento|ordenamiento|codigo)\b|\bproyecto de reglamento\b")
OTRO_GOBIERNO_RE = re.compile(r"\bfederacion\b|\bpoder ejecutivo\b|\bgobierno del estado\b|\bestado de jalisco\b")
OTRA_MATERIA = "el texto no trata la materia del titulo"
SIN_NOMBRE = "el archivo no escribe el nombre del municipio: se le atribuye por el portal que lo publica"
ES_REFORMA = "es una reforma, no el texto completo de la norma"
REFORMA_RE = re.compile(
    r"\b(?:reform(?:as?|an?|ar)|adicion(?:es|an?|ar)?|modific(?:acion(?:es)?|an?|ar)|derogacion|derog(?:an?|ar))\b.{0,90}\b(?:articulos?|reglamento|bando)\b"
)
ARTICULO_RE = re.compile(r"\bart(?:iculos?|s)?[\s.:,_*~-]{0,4}(?:n[uo]m?(?:ero)?[.\s]{0,2})?(\d{1,3})(?!\d)")
SIN_APROBAR = "el archivo publicado se presenta como iniciativa, proyecto o dictamen: confirma en la gaceta municipal que se aprobo"
ARTICULO_UNO_RE = re.compile(r"(?im)^\W*art[ií]culo\s+(?:1|primero)\s*[°ºo]?\s*[.\-:]")
TITULO_NORMA_RE = re.compile(r"(?m)^\s*((?:REGLAMENTO|BANDO)\s+(?:DE|DEL|PARA|INTERNO|INTERIOR|MUNICIPAL|ORG)\b.{6,60})")
ASUNTO_RE = re.compile(r"\basunto:? (?:contestacion|informacion|el que se indica)|\btengase por recibido\b")
OFICIO_RE = re.compile(r"\bp ?r ?e ?s ?e ?n ?t ?e\W{1,4}por (medio del presente|este (medio|conducto))|hago de su conocimiento|informo que con respecto")


PEGADO_RE = re.compile(
    r"(?=(?:archivo|adquisicion|administracion|agua|anuncio|aseo|austeridad|ayuntamiento|carrera|catastro|cementerio|comercio|compras|contraloria"
    r"|entrega|estacionamiento|gobierno|hacienda|interior|interno|justicia|mercado|obra|organico|panteon|patrimonio|policia|publica|rastro|recepcion"
    r"|tianguis|transparencia|vehiculo|viatico))"
)
NOMBRES_COMUNES = {"canadas", "concepcion", "encarnacion", "lagos", "union", "valle"}  # solos no identifican a un municipio


class Tipo(NamedTuple):
    bloque: str
    titulo: str
    tema: str  # lo que el titulo y el texto deben tratar, ya normalizado
    pilares: tuple[str, ...]
    suple: tuple[str, ...]  # normas del banco que rigen la materia si no hay norma municipal
    clase: str = REGLA
    excluye: str = r"(?!)"
    nucleo: str = ""  # entre varios documentos del tipo, se prefiere el que ademas dice esto


H, P, A, B, R, O = (
    "Hacienda, ingresos y recaudación", "Presupuesto y control del gasto", "Adquisiciones y obra",
    "Patrimonio, almacén y flotilla", "Recursos humanos y nómina", "Estructura orgánica, control y archivo",
)
HACIENDA, GOBIERNO = "jal-ley-hacienda-municipal", "jal-ley-gobierno-admin-municipal"
GASTO, LABORAL = "jal-ley-presupuesto-contabilidad-gasto", "jal-ley-servidores-publicos"
TIPOS: dict[str, Tipo] = {
    "hacienda": Tipo(H, "Reglamento de Hacienda o Tesorería", r"hacienda|tesoreria|recaudacion|finanzas", ("pilar-02", "pilar-06"), (HACIENDA, GOBIERNO)),
    "catastro-reglamento": Tipo(H, "Reglamento de Catastro", r"catastr", ("pilar-02", "pilar-13"), ("jal-ley-catastro", "jal-reglamento-catastro"), excluye=r"consejo"),
    "padron-licencias": Tipo(
        H, "Reglamento de Padrón, Licencias y Giros", r"padron y licencias|licencias|\bgiros\b|comerci|establecimientos|bebidas alcoholicas|actividades economicas",
        ("pilar-02", "pilar-06"), (HACIENDA, GOBIERNO), excluye=r"proveedor|construccion|vialidad|transito|comercio exterior|consejo|comite|comercio ambulante|tortilla",
        nucleo=r"padron|licencias|giros|comerci",
    ),
    "anuncios": Tipo(H, "Reglamento de Anuncios", r"\banuncios", ("pilar-02", "pilar-06"), (HACIENDA, GOBIERNO)),
    "tianguis": Tipo(H, "Reglamento de Tianguis y Vía Pública", r"tianguis|via publica|ambulante|espacios abiertos", ("pilar-02", "pilar-06"), (HACIENDA, GOBIERNO), excluye=r"cultural|estacionamiento|nomenclatura|abandonad"),
    "mercados": Tipo(H, "Reglamento de Mercados", r"mercados?\b|central de abasto", ("pilar-02", "pilar-06"), (HACIENDA, GOBIERNO), nucleo=r"mercados\b"),
    "panteones": Tipo(H, "Reglamento de Panteones", r"panteon|cementerio", ("pilar-02", "pilar-06"), (HACIENDA, GOBIERNO)),
    "rastro": Tipo(H, "Reglamento de Rastro", r"\brastros?\b", ("pilar-02", "pilar-06"), (HACIENDA, GOBIERNO)),
    "estacionamientos": Tipo(H, "Reglamento de Estacionamientos", r"estacionamiento|estacionometro|parquimetro", ("pilar-02", "pilar-06"), (HACIENDA, GOBIERNO)),
    "aseo": Tipo(H, "Reglamento de Aseo Público y Residuos", r"aseo publico|\blimpia\b|residuos|\baseo\b", ("pilar-02", "pilar-06"), (HACIENDA, GOBIERNO), nucleo=r"aseo|limpia"),
    "agua": Tipo(H, "Reglamento de Agua Potable y Alcantarillado", r"agua potable|alcantarillado|servicios? de agua|sistema de agua", ("pilar-02", "pilar-06"), ("jal-ley-agua", "jal-reglamento-agua")),
    "justicia-civica": Tipo(
        H, "Bando de Policía o Reglamento de Justicia Cívica", r"policia y (buen )?gobierno|buen gobierno|justicia (civica|municipal)|justicia administrativa|convivencia",
        ("pilar-02", "pilar-06"), (GOBIERNO,), clase=rf"{REGLA}|\bbandos?\b", excluye=r"consejo|escolar|condomin|comite", nucleo=r"policia|justicia civica",
    ),
    "presupuesto-egresos": Tipo(
        P, "Presupuesto de Egresos", r"presupuesto (\w+ ){0,3}egresos|presupuesto (anual|municipal|ejercicio|20\d\d)",
        ("pilar-02", "pilar-11"), (HACIENDA, GOBIERNO), clase=r"\bpresupuesto\b",
        excluye=r"estado analitico|analitic|estado de jalisco|ciudadano|participativo|ejercido|ejercicio del presupuesto|estado del|clasificador|trimestr|mensual|calendario|modificad|ampliacion|evaluacion|lineamient|manual|guia|adendum|\banexos?\b|\betapa\b|comprometido|devengado|pagado|aprobacion del|gasto publico",
    ),
    "adecuaciones": Tipo(P, "Lineamientos de Adecuaciones y Ejercicio del Gasto", r"(adecuacion|transferencia|traspaso|modificacion)\w* presupuest|gasto publico|ejercicio del gasto", ("pilar-02", "pilar-04"), (HACIENDA, GOBIERNO), clase=MANUAL, nucleo=r"presupuest"),
    "fondos-revolventes": Tipo(P, "Políticas de Fondo Revolvente y Caja Chica", r"fondos? (fijo|revolvente)|caja chica|gastos por comprobar", ("pilar-06", "atipicos"), (HACIENDA, GOBIERNO), clase=MANUAL),
    "viaticos": Tipo(P, "Lineamientos de Viáticos y Representación", r"viatico|gastos de (viaje|representacion)", ("atipicos", "pilar-06"), (HACIENDA, GOBIERNO), clase=rf"{MANUAL}|\btabulador", excluye=r"comprobacion de"),
    "austeridad": Tipo(P, "Lineamientos de Austeridad", r"austeridad|racionalidad|disciplina presupuest|(?<!fondo de )\bahorro\b", ("pilar-02",), ("jal-ley-deuda-disciplina", GOBIERNO), clase=MANUAL),
    "adquisiciones": Tipo(A, "Reglamento de Adquisiciones", r"adquisicion|compras|contratacion de servicios", ("pilar-02",), ("jal-ley-compras",)),
    "padron-proveedores": Tipo(A, "Reglamento del Padrón de Proveedores", r"padron de (proveedores|contratistas)|proveedores y contratistas", ("pilar-02",), ("jal-ley-compras", "jal-ley-obra-publica"), clase=MANUAL),
    "obra-publica": Tipo(A, "Reglamento de Obra Pública", r"obras? publicas?", ("pilar-02", "pilar-12"), ("jal-ley-obra-publica", "jal-reglamento-obra-publica")),
    "patrimonio": Tipo(B, "Reglamento de Patrimonio Municipal", r"patrimonio|bienes (muebles|inmuebles|municipales|propiedad)", ("pilar-13", "pilar-03"), (GOBIERNO,), excluye=r"cultural|histori|edificad|entrega|\bimagen\b|comision (de )?adquisicion"),
    "almacen": Tipo(B, "Manual de Almacén e Inventarios", r"almacen|inventarios?", ("pilar-14",), (GOBIERNO,), clase=MANUAL),
    "vehiculos": Tipo(B, "Reglamento de Vehículos y Combustible", r"vehicul|combustible", ("pilar-03",), (GOBIERNO,), clase=MANUAL, excluye=r"transito|vialidad|estacionamiento|movilidad"),
    "plantilla": Tipo(
        R, "Plantilla de Personal y Tabulador de Sueldos", r"plantilla|tabulador|remuneraciones mensuales por puesto|(tipo|nombre) de (la )?plaza|catalogo de puestos", ("pilar-07",), (LABORAL,),
        clase=r"\b(plantillas?|tabulador(es)?)\b", excluye=r"multas?|infraccion|sancion|viatico|vacante|curricul|transito|cuotas",
    ),
    "condiciones-trabajo": Tipo(R, "Condiciones Generales de Trabajo", r"condiciones (generales )?de trabajo|convenio (colectivo|sindical|laboral)|contrato colectivo", ("pilar-07",), (LABORAL,), clase=rf"{REGLA}|\bcondiciones\b|\bconvenio\b|\bcontrato\b", excluye=r"residencia|posgrado|servicio social"),
    "asistencia": Tipo(R, "Reglamento de Asistencia e Incidencias", r"asistencia y puntualidad|puntualidad|incidencias|control de asistencia|interior de trabajo|recursos humanos|relaciones laborales", ("pilar-07",), (LABORAL,), clase=MANUAL, nucleo=r"asistencia|puntualidad"),
    "carrera-policial": Tipo(R, "Reglamento de Carrera y Seguridad Pública", r"carrera policial|(profesional|civil) de carrera|(de|la) (policia|seguridad publica)\b", ("pilar-07",), (LABORAL,), excluye=r"consejo|buen gobierno|policia y gobierno|transito|comite|subsidio", nucleo=r"carrera"),
    "organico": Tipo(O, "Reglamento Orgánico de la Administración", r"organic[oa]|administracion publica|gobierno y (de )?(la )?administracion|gobierno (del municipio|municipal)|reglamento general del municipio|reglamento (del? )?gobierno\b", ("pilar-09", "pilar-08"), (GOBIERNO,), clase=rf"{REGLA}|\bcodigo de (?=gobierno)", excluye=r"digital|policia|abierto|electronic|residuos|organismo|entrega|carrera|consejo|etica|ecolog|juzgado|trabajador|prestamo", nucleo=r"administracion publica|codigo de gobierno"),
    "interior-ayuntamiento": Tipo(
        O, "Reglamento Interior del Ayuntamiento",
        r"(interior|interno|funcionamiento|organizacion)( y funcionamiento)?( interno| interior)? (del?|para el) (h |honorable )?(ayuntamiento|cabildo|gobierno|municipio)"
        r"|reglamento (municipal )?((del|para el) )?(h |honorable )?(ayuntamiento|cabildo)\b|reglamento (interno |interior |municipal )?de (las )?sesiones",
        ("pilar-09",), (GOBIERNO,), excluye=r"trabajo|servidores|vehicul|informacion|adquisicion|patrimonio|archivo|consejo|comite|personal|\bcontrol\b", nucleo=r"ayuntamiento|cabildo",
    ),
    "contraloria": Tipo(O, "Reglamento de Contraloría u Órgano Interno de Control", r"contraloria|organo interno de control|control interno", ("pilar-08", "pilar-15"), ("jal-ley-responsabilidades-politicas", GOBIERNO), excluye=r"contraloria social|consejo|comite", nucleo=r"contraloria|organo interno"),
    "entrega-recepcion": Tipo(O, "Reglamento de Entrega-Recepción", r"entrega (y )?recepcion", ("pilar-08",), ("jal-ley-entrega-recepcion",), clase=MANUAL),
    "archivo": Tipo(O, "Reglamento de Archivo y Gestión Documental", r"\barchiv|gestion documental|clasificacion archivistica|disposicion documental", ("pilar-16",), ("jal-ley-archivos",), clase=rf"{MANUAL}|\bcuadro\b|\bcatalogo\b"),
}
TABLAS = {"presupuesto-egresos", "plantilla"}  # anuales: se guarda el texto del ejercicio en curso, el siguiente o el anterior. Se leen por renglon y no se aceptan por OCR: confunde los importes


@dataclasses.dataclass(frozen=True)
class Enlace:
    url: str
    texto: str
    contexto: str
    pagina: str
    origen: str


class NoLegible(Exception):
    """El documento existe, pero solo se puede ofrecer su enlace."""


class Descartado(Exception):
    """El documento no es la norma que su titulo promete."""


# --- Titulos ----------------------------------------------------------------------


def plano(texto: str) -> str:
    """Normaliza un titulo o nombre de archivo para compararlo."""
    t = re.sub(r"[\s_+.\-–—]+", " ", norm(texto)).strip()
    return re.sub(r"\breglamento\w{5,}", lambda m: PEGADO_RE.sub(" ", m[0]), t)  # 'reglamentodearchivo'


def nombre_archivo(url: str) -> str:
    base = urllib.parse.unquote(urllib.parse.urlparse(url).path).rsplit("/", 1)[-1]
    return re.sub(r"[\s_+\-]+", " ", DOC_RE.sub("", base)).strip()


def _informa(texto: str) -> bool:
    t = plano(texto)
    return len(re.findall(r"[a-z]{4,}", t)) >= 2 and not GENERICO_RE.fullmatch(t)


def titulo_de(e: Enlace) -> str:
    """El texto del enlace. Si es generico, lo que mejor nombre la norma entre su archivo y su renglon."""
    archivo, texto = nombre_archivo(e.url), urllib.parse.unquote(e.texto)
    renglon = f"{e.contexto} {texto}" if re.search(r"\b(19|20)\d\d\b", texto) else e.contexto
    candidatos = [texto] if _informa(texto) else sorted(filter(_informa, (archivo, renglon)), key=lambda c: not CLASE_RE.search(plano(c)))
    if not candidatos:  # 'Reg.JusticiaCivicaGuadalajara'
        candidatos = [re.sub(r"^reg?[. ]+", "Reglamento ", re.sub(r"(?<=[a-z])(?=[A-Z])", " ", archivo), flags=re.IGNORECASE)]
    return " ".join((DOC_RE.sub("", candidatos[0]) or texto).split())[:220]


@functools.lru_cache(maxsize=8)
def _nombres(municipios: tuple[str, ...]) -> tuple[re.Pattern[str], dict[str, str]]:
    """Patron que halla a los municipios por su nombre completo o corto, y a cual corresponde cada forma."""
    formas = {norm(m): norm(m) for m in municipios}
    primeras = [n.split()[0] for n in formas]
    for largo in list(formas):
        m = re.match(r"(\w{5,}) (?:del?|el|la|los) ", largo)  # Tlajomulco de Zuniga -> tlajomulco, si no hay otro igual
        if m and primeras.count(m.group(1)) == 1 and m.group(1) not in NOMBRES_COMUNES:
            formas[m.group(1)] = largo
    for corto, largo in (("tlaquepaque", "san pedro tlaquepaque"), ("san martin hidalgo", "san martin de hidalgo"), ("union de tvla", "union de tula")):
        if largo in formas:
            formas[corto] = largo
    alternativas = "|".join(re.escape(f) for f in sorted(formas, key=len, reverse=True))
    return re.compile(rf"\b(?:{alternativas})\b"), formas


_REGLAS = {k: (re.compile(t.clase), re.compile(t.tema), re.compile(t.excluye)) for k, t in TIPOS.items()}


def clasificar(titulo: str, municipio: str, municipios: list[str]) -> tuple[str, ...]:
    """Tipos de norma que anuncia un titulo. Vacio si es de otro ambito, de otro municipio o no es la norma en vigor."""
    t = re.sub(r"\bultimas? (reforma|modificacion)\b.*", "", re.sub(r"\bedo\b", "estado", plano(titulo)))
    if EXCLUYE.search(t) or ABROGADO_RE.search(plano(titulo)):
        return ()
    patron, formas = _nombres(tuple(municipios))
    nombrados = {formas[f] for f in patron.findall(t)}
    if nombrados and norm(municipio) not in nombrados:
        return ()
    if "estado de jalisco" in t and "municip" not in t and not nombrados:
        return ()
    tipos = tuple(k for k, (clase, tema, excluye) in _REGLAS.items() if not excluye.search(t) and _trata(clase, tema, t))
    return tuple(k for k in tipos if k == "agua") if DESCENTRALIZADO_RE.search(t) else tipos


def _trata(clase: re.Pattern[str], tema: re.Pattern[str], t: str) -> bool:
    """'Reglamento de mercados' si; 'Reglamento para vigilar la actuacion de los elementos de seguridad publica' no."""
    temas = [m.start() for m in tema.finditer(t)]
    return any(c.start() <= inicio <= c.end() + 56 for c in clase.finditer(t) for inicio in temas)


def _periodos(texto: str, dejar: str) -> str:
    """'2024-2027' es un periodo de gobierno, no un ejercicio."""
    return re.sub(r"(20\d\d)([\W_]{1,3})(20\d\d)", lambda m: dejar.format(m[1]) if int(m[3]) - int(m[1]) == 3 else m[0], texto)


def anio_de(titulo: str, url: str, hoy: dt.date) -> int | None:
    """Ano mas reciente que declara el titulo; si no, el del nombre del archivo o su carpeta."""
    for texto in (titulo, nombre_archivo(url), urllib.parse.urlparse(url).path):
        texto = _periodos(texto, "{}")
        anios = [int(a) for a in re.findall(r"(?<!\d)(?:19[89]\d|20\d\d)(?!\d)", texto) if int(a) <= hoy.year + 1]
        if anios:
            return max(anios)
    return None


def anio_del_texto(texto: str, declarado: int | None, hoy: dt.date) -> int | None:
    """En presupuestos y plantillas manda el ano que dice el documento, no el del enlace."""
    anios = [int(a) for a in re.findall(r"(?<!\d)20\d\d(?!\d)", _periodos(texto[:3000], "")) if int(a) <= hoy.year + 1]
    return declarado if declarado in anios or not anios else max(anios, key=lambda a: (anios.count(a), a))


def preferencia(tipo: str, titulo: str, url: str, origen: str, anio: int | None) -> tuple[int, int, int, int, int]:
    """Orden entre documentos del mismo tipo: fuente, que nombre justo esa materia, clase de norma, ano y formato."""
    t = plano(titulo)
    clase = 1 if re.search(r"\bmanual", t) else 2 if re.search(r"\b(lineamiento|politica|norma|criterio)", t) else 3
    ext = (DOC_RE.search(url) or [""])[0].lower()
    return ORIGENES.index(origen), bool(re.search(TIPOS[tipo].nucleo, t)), clase, anio or 0, {".doc": 0, ".xls": 0}.get(ext, 1)


# --- Red --------------------------------------------------------------------------


def dominio(url: str) -> str:
    return (urllib.parse.urlparse(url).hostname or "").lower().removeprefix("www.")


class Red:
    """Peticiones con pausa por servidor, robots.txt y limite de tamano. Segura entre hilos."""

    def __init__(self, timeout: int, max_retries: int) -> None:
        self.timeout, self.max_retries = timeout, max_retries
        self._candado = threading.Lock()
        self._servidores: dict[str, dict[str, Any]] = {}

    def _servidor(self, url: str) -> dict[str, Any]:
        p = urllib.parse.urlparse(url)
        with self._candado:
            s = self._servidores.setdefault(p.netloc, {"candado": threading.Lock(), "ultimo": 0.0, "robots": None, "pausa": PAUSA})
        with s["candado"]:
            if s["robots"] is None:
                robots = urllib.robotparser.RobotFileParser()
                try:
                    _, hdrs, cuerpo = self._abrir(f"{p.scheme}://{p.netloc}/robots.txt", "GET", 500_000, 1)
                    lineas = cuerpo.decode("utf-8", "replace").splitlines() if "text/plain" in hdrs.get("content-type", "") else []
                except RuntimeError as exc:
                    if not str(exc).startswith("HTTPError"):
                        raise  # sin red no se sabe si hay restriccion: se vuelve a preguntar en la siguiente peticion
                    lineas = []  # sin robots.txt no hay restriccion declarada
                robots.parse(lineas)
                s["robots"] = robots
                s["pausa"] = max(PAUSA, min(float(robots.crawl_delay(sn.USER_AGENT) or 0), 30.0))
        return s

    def permitido(self, url: str) -> bool:
        return self._servidor(url)["robots"].can_fetch(sn.USER_AGENT, url)

    def pedir(
        self, url: str, metodo: str = "GET", solo_html: bool = False, datos: bytes | None = None,
    ) -> tuple[str, dict[str, str], bytes]:
        """Devuelve (url final, encabezados, cuerpo). Con solo_html no baja el cuerpo de otros formatos."""
        s = self._servidor(url)
        if not s["robots"].can_fetch(sn.USER_AGENT, url):
            raise RuntimeError("robots.txt no permite esta direccion")
        with s["candado"]:
            time.sleep(max(0.0, s["ultimo"] + s["pausa"] - time.monotonic()))
            try:
                return self._abrir(url, metodo, MAX_BYTES, self.max_retries, solo_html, datos)
            finally:
                s["ultimo"] = time.monotonic()

    def _abrir(
        self, url: str, metodo: str, limite: int, intentos: int, solo_html: bool = False, datos: bytes | None = None,
    ) -> tuple[str, dict[str, str], bytes]:
        destino = urllib.parse.quote(url, safe=":/?=&%+,;@~'()!*$[]")
        error: Exception | None = None
        for intento in range(max(1, intentos)):
            try:
                req = urllib.request.Request(destino, data=datos, headers={"User-Agent": sn.USER_AGENT}, method=metodo)
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    hdrs = {k.lower(): v for k, v in resp.headers.items()}
                    if metodo == "HEAD" or (solo_html and not re.search("html|json", hdrs.get("content-type", ""))):
                        return resp.url, hdrs, b""
                    cuerpo = resp.read(limite + 1)
                    if len(cuerpo) > limite:
                        raise RuntimeError(f"supera {limite // 1_000_000} MB")
                    return resp.url, hdrs, self._completar(resp.url, hdrs, cuerpo, limite, datos is None)
            except urllib.error.HTTPError as exc:
                exc.close()
                error = exc
                if exc.code < 500:
                    break
            except (OSError, ValueError, http.client.HTTPException) as exc:  # red, tiempo, TLS y direcciones mal formadas
                error = exc
            if intento + 1 < intentos:
                time.sleep(1 + intento)
        raise RuntimeError(f"{type(error).__name__}: {error}"[:200])

    def _completar(self, url: str, hdrs: dict[str, str], cuerpo: bytes, limite: int, reanudable: bool) -> bytes:
        """Pide lo que falta cuando el servidor cierra antes de tiempo: read(n) no avisa y el archivo quedaria a medias."""
        total = int(hdrs.get("content-length") or 0)
        if total > limite:
            raise RuntimeError(f"supera {limite // 1_000_000} MB")
        pausa = self._servidores.get(urllib.parse.urlparse(url).netloc, {}).get("pausa", PAUSA)
        for _ in range(MAX_TRAMOS if reanudable else 0):
            if len(cuerpo) >= total:
                break
            time.sleep(pausa)
            req = urllib.request.Request(url, headers={"User-Agent": sn.USER_AGENT, "Range": f"bytes={len(cuerpo)}-"})
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                sigue = resp.headers.get("Content-Range", "") == f"bytes {len(cuerpo)}-{total - 1}/{total}"
                mas = resp.read(total - len(cuerpo)) if resp.status == 206 and sigue else b""
            if not mas:
                break
            cuerpo += mas
        if len(cuerpo) < total:
            raise OSError(f"descarga incompleta: {len(cuerpo)} de {total} bytes")
        return cuerpo


# --- Lectura de paginas -----------------------------------------------------------


class _Pagina(HTMLParser):
    """Enlaces, marcos y botones de una pagina, cada uno con el encabezado y el texto que lo preceden."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.enlaces: list[tuple[str, str, str]] = []
        self.datos: list[str] = []
        self._href: str | None = None
        self._texto: list[str] = []
        self._seccion = self._previo = ""
        self._en_seccion = self._usado = False
        self._oculto = 0
        self._propios: set[int] = set()  # enlaces a los que ya los precede el nombre de una norma
        self._fila, self._celdas = 0, ""  # primer enlace y texto del renglon de tabla en curso

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = {k: v or "" for k, v in attrs}
        if tag in {"script", "style"}:
            self._oculto += 1
        if a.get("data-page"):
            self.datos.append(a["data-page"])
        if tag == "a" and a.get("href"):
            self._cerrar()
            self._href, self._texto = a["href"], [a["title"] + " "] if a.get("title") else []
        elif tag in {"iframe", "embed", "frame"} and a.get("src"):
            self._agregar(a["src"], a.get("title", ""))
        elif tag not in {"a", "link", "meta", "img", "script"}:  # botones y listas: la direccion va en otro atributo
            for v in a.values():
                if v.startswith(("http", "/")) and DOC_RE.search(v):
                    self._agregar(v, a.get("title", ""))
        if re.fullmatch(r"h[1-6]", tag):
            self._seccion = self._previo = ""
            self._en_seccion = True
        elif tag in {"tr", "li"} and self._href is None:
            self._previo = ""
        if tag == "tr":
            self._fila, self._celdas = len(self.enlaces), ""

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style"} and self._oculto:
            self._oculto -= 1
        if tag == "a":
            self._cerrar()
        elif re.fullmatch(r"h[1-6]", tag):
            self._en_seccion = False
        elif tag == "tr":  # el nombre puede venir en una celda posterior al boton de descarga
            for i, (href, texto, _) in enumerate(self.enlaces[self._fila:], start=self._fila):
                if i not in self._propios and not _informa(texto) and CLASE_RE.search(norm(self._celdas)):
                    self.enlaces[i] = (href, texto, self._celdas[:300])
            self._fila = len(self.enlaces)

    def handle_data(self, data: str) -> None:
        texto = " ".join(data.split())
        if self._oculto or not texto:
            return
        self._celdas = f"{self._celdas} {texto}".strip()
        if self._href is not None:
            self._texto.append(texto + " ")
        elif self._en_seccion:
            self._seccion = f"{self._seccion} {texto}"[-300:].strip()
        else:
            if self._usado:
                if not re.search(r"\w{3}", texto):  # '|' o '(4 MB)' entre enlaces del mismo renglon
                    return
                self._previo, self._usado = "", False
            self._previo = f"{self._previo} {texto}"[-300:].strip()

    def _agregar(self, href: str, texto: str) -> None:
        propio = bool(CLASE_RE.search(norm(self._previo)))
        if propio:
            self._propios.add(len(self.enlaces))
        self.enlaces.append((href, texto, self._previo if propio else f"{self._seccion} {self._previo}".strip()))

    def _cerrar(self) -> None:
        if self._href is not None:
            texto = " ".join("".join(self._texto).split())
            self._agregar(self._href, texto)
            self._href, self._usado = None, True
            if self._en_seccion:
                self._seccion = f"{self._seccion} {texto}"[-300:].strip()


def _enlaces_de_datos(valor: Any, carpeta: str = "") -> list[tuple[str, str, str]]:
    """Enlaces dentro de datos JSON: cada direccion toma el titulo de su propio registro; el HTML incluido se lee como pagina.

    Los nombres de archivo sueltos solo se toman si la semilla declara la carpeta donde estan.
    """
    if isinstance(valor, list):
        return [e for v in valor for e in _enlaces_de_datos(v, carpeta)]
    if not isinstance(valor, dict):
        return []
    enlaces: list[tuple[str, str, str]] = []
    titulo = next((v for k in ("titulo", "title", "nombre", "name") if isinstance(v := valor.get(k), str) and v), "")
    for v in valor.values():
        if not isinstance(v, str):
            enlaces += _enlaces_de_datos(v, carpeta)
        elif "<" in v:
            interna = _Pagina()
            interna.feed(v)
            interna._cerrar()
            enlaces += [(h, t, c or titulo) for h, t, c in interna.enlaces]
        elif v.startswith(("http", "/")) and " " not in v.strip() or DOC_RE.search(v) and v.startswith("http"):
            enlaces.append((v, titulo, ""))
        elif carpeta and v != titulo and DOC_RE.search(v):
            enlaces.append((carpeta + urllib.parse.quote(v), titulo, ""))
    return enlaces


def _sin_visor(url: str) -> str:
    """Los visores de Office o Google llevan la direccion real como parametro."""
    p = urllib.parse.urlparse(url)
    if re.search(r"officeapps\.live\.com$|docs\.google\.com$|viewer", (p.hostname or "") + p.path.rsplit("/", 1)[-1]) or "viewer" in p.path:
        q = urllib.parse.parse_qs(p.query)
        for k in ("src", "url", "file"):
            if q.get(k, [""])[0].startswith("http"):
                return q[k][0]
    return url


def extraer_enlaces(texto_html: str, base: str, origen: str, carpeta: str = "") -> list[Enlace]:
    pagina = _Pagina()
    if texto_html.lstrip()[:1] in ("{", "["):  # la respuesta es de una API, no una pagina
        pagina.datos.append(texto_html)
    else:
        pagina.feed(texto_html)
        pagina.close()
        pagina._cerrar()
    crudos = list(pagina.enlaces)
    for datos in pagina.datos:  # incluye paginas que llegan como datos (Inertia)
        try:
            crudos += _enlaces_de_datos(json.loads(datos), carpeta)
        except json.JSONDecodeError:
            continue
    vistos: dict[str, Enlace] = {}
    plano_html = texto_html.replace("\\/", "/")
    for m in re.finditer(r"""["'(]((?:https?:)?/[^"'()<>\s\\]+\.(?:pdf|docx?|xlsx?))["')]""", plano_html, re.IGNORECASE):
        registro = re.split(r"[\[{<]", plano_html[max(0, m.start() - 300) : m.start()])[-1]  # ["Decreto de…", "Gaceta…", "/x.pdf"]
        crudos.append((m.group(1), "", " ".join(re.findall(r'"([^"]{8,})"', registro))))
    for href, texto, contexto in crudos:
        try:
            url = _sin_visor(urllib.parse.urldefrag(urllib.parse.urljoin(base, html.unescape(href.strip())))[0])
        except ValueError:
            continue
        if url.startswith("http"):
            _anotar(vistos, Enlace(url, texto, contexto, base, origen))
    return list(vistos.values())


def _anotar(enlaces: dict[str, Enlace], e: Enlace) -> None:
    """Guarda el primer enlace a cada archivo, salvo que otro posterior si diga como se llama."""
    if e.url not in enlaces or (_informa(e.texto) and not _informa(enlaces[e.url].texto)):
        enlaces[e.url] = e


def _decodificar(cuerpo: bytes) -> str:
    try:
        return cuerpo.decode("utf-8")
    except UnicodeDecodeError:
        return cuerpo.decode("latin-1")


def es_documento(url: str) -> bool:
    return bool(DOC_RE.search(url) or DESCARGA_RE.search(url) or ALMACEN_CERRADO_RE.search(dominio(url)))


def oficiales_de(urls: list[str]) -> set[str]:
    """Dominios que el directorio reconoce al ayuntamiento, sin el prefijo de su portal de transparencia."""
    return {re.sub(r"^transparencia\d*\.", "", dominio(u)) for u in urls if u} - {""}


def es_oficial(url: str, oficiales: set[str]) -> bool:
    d = dominio(url)
    return d in oficiales or any(o != "jalisco.gob.mx" and d.endswith("." + o) for o in oficiales)


def buscar_en_plataforma(red: Red, pagina: str, fin: float) -> list[Enlace]:
    """Usa el buscador publico de la plataforma que comparten Tecolotlan, Tequila y otros: su lista se arma con JavaScript."""
    hallados = []
    for palabra in PALABRAS:
        base = urllib.parse.urljoin(pagina, f"/api/municipio/search?pattern={urllib.parse.quote(palabra)}&page=")
        numeros, vistos = [1], set()
        while numeros and time.monotonic() < fin:
            num = numeros.pop()
            vistos.add(num)
            try:
                r = json.loads(red.pedir(f"{base}{num}")[2])
                hallados += [Enlace(x["url"], x["title"], "", pagina, "portal") for x in r["data"] if DOC_RE.search(x.get("url") or "")]
                if num == 1:  # va de lo mas antiguo a lo mas reciente: interesan las ultimas
                    ultima = int(r["meta"]["last_page"])
                    numeros = [n for n in range(max(2, ultima - 2), ultima + 1) if n not in vistos]
            except (RuntimeError, ValueError, KeyError, TypeError):
                continue
    return hallados


def leer_api_del_portal(red: Red, pagina_html: str, pagina: str) -> list[Enlace]:
    """Documentos de los portales que solo traen <app-root>: la direccion de su API esta en el programa de la pagina."""
    programa = re.search(r'src="(main[^"]+\.js)"', pagina_html)
    api = API_PORTAL_RE.search(_decodificar(red.pedir(urllib.parse.urljoin(pagina, programa[1]))[2])) if programa else None
    hallados = []
    for seccion in SECCIONES_API if api else ():
        try:
            r = json.loads(red.pedir(f"{api[1]}obligaciones/GetDetalleObligacionWeb/1/LTAIPEJM/{seccion}")[2])
            for x in [*(r.get("obligacionDets") or []), *(r.get("obligacionDetsNormatividades") or [])]:
                if DOC_RE.search(x["tipoArchivo"] or ""):
                    titulo = x["descripcionCorta"] if re.search(r"20\d\d", x["descripcionCorta"]) else f"{x['descripcionCorta']} {x['anio']}"
                    url = f"{api[1]}obligacionDets/GetFileObligacionDet/{x['obligacionId']}/{x['lineaId']}"
                    hallados.append(Enlace(url, titulo, f"{r['nombre']} {x['anio']}", pagina, "portal"))
        except (RuntimeError, ValueError, KeyError, TypeError):
            continue
    return hallados


def rastrear(red: Red, inicio: list[str], oficiales: set[str]) -> tuple[list[Enlace], dict[str, Any], str]:
    """Recorre un portal de lo mas a lo menos prometedor.

    Devuelve (documentos, datos del portal, ultimo error). Los datos son las paginas leidas, el numero de ficha estatal
    que enlaza y la pagina que muestra sus archivos desde un servicio que no deja leerlos.
    """
    turno = itertools.count()
    # semilla 'https://api…/lista#archivos=/uploads/': carpeta de los nombres de archivo sueltos que trae la lista
    carpetas = {u.split("#")[0]: urllib.parse.urljoin(u, u.split("#archivos=")[1]) for u in inicio if "#archivos=" in u}
    inicio = list(dict.fromkeys(urllib.parse.urldefrag(u)[0] for u in inicio))
    cola = [(-100, next(turno), 0, u, "") for u in inicio]
    heapq.heapify(cola)
    vistas = set(inicio)
    plataformas: set[str] = set()
    documentos: dict[str, Enlace] = {}
    datos: dict[str, Any] = {}
    paginas, error, fin = 0, "", time.monotonic() + MAX_SEGUNDOS_PORTAL
    while cola and paginas < MAX_PAGINAS and time.monotonic() < fin:
        _, _, nivel, url, texto = heapq.heappop(cola)
        try:
            final, hdrs, cuerpo = red.pedir(PAGINA_JS[0].sub(PAGINA_JS[1], url), solo_html=True)
        except RuntimeError as exc:
            error = error or str(exc)
            p = urllib.parse.urlparse(url)
            for otra in (urllib.parse.urlunparse(p._replace(netloc=p.netloc.removeprefix("www."))), f"{p.scheme}://{p.netloc}/"):
                if nivel == 0 and otra not in vistas:  # el directorio trae direcciones que ya cambiaron
                    vistas.add(otra)
                    heapq.heappush(cola, (-90, next(turno), 0, otra, ""))
            continue
        if not es_oficial(final, oficiales):
            error = error or f"redirige a otro dominio: {dominio(final)}"
            continue
        if not cuerpo:
            if re.search(r"pdf|msword|officedocument", hdrs.get("content-type", "")):
                documentos.setdefault(url, Enlace(url, texto, "", url, "portal"))
            continue
        paginas += 1
        pagina_html = _decodificar(cuerpo)
        partes = [urllib.parse.urljoin(final, p) for p in re.findall(r"w3-include-html=[\"']([^\"']+)", pagina_html)]
        for parte in [p for p in partes if es_oficial(p, oficiales)][:5]:  # fragmentos que el navegador inserta en la pagina
            try:
                pagina_html += _decodificar(red.pedir(parte, solo_html=True)[2])
            except RuntimeError as exc:
                error = error or str(exc)
        nuevos = extraer_enlaces(pagina_html, final, "portal", carpetas.get(url, ""))
        if INCRUSTADO_RE.search(pagina_html) and ("incrustado" not in datos or "reglament" in url):
            datos["incrustado"] = final
        if "<main-navbar" in pagina_html and "/js/frontend.js" in pagina_html and dominio(final) not in plataformas:
            plataformas.add(dominio(final))
            nuevos += buscar_en_plataforma(red, final, fin)
        apartado = APARTADO_RE.search(pagina_html)
        if apartado and es_oficial(apartado[1], oficiales):  # Tepatitlan: la pagina pide su lista al servidor
            try:
                consulta = f"opcion=mostrar_contenido&apartado_id={apartado[2]}".encode()
                lista = _decodificar(red.pedir(f"{apartado[1]}views/articulos/php/apartado.ajax.php", "POST", datos=consulta)[2])
                nuevos += extraer_enlaces(lista, final, "portal", apartado[1])
            except RuntimeError as exc:
                error = error or str(exc)
        if "<title>Portal de Transparencia</title>" in pagina_html and "<app-root" in pagina_html:
            try:
                nuevos += leer_api_del_portal(red, pagina_html, final)
            except RuntimeError as exc:
                error = error or str(exc)
        for e in nuevos:
            if es_documento(e.url):
                _anotar(documentos, e)
                continue
            ficha = FICHA_RE.search(e.url)
            if ficha:
                datos.setdefault("ficha", int(ficha.group(1)))
            if e.url in vistas or nivel >= MAX_PROFUNDIDAD or not es_oficial(e.url, oficiales) or NO_PAGINA_RE.search(e.url):
                continue
            pista = plano(f"{e.texto} {urllib.parse.unquote(urllib.parse.urlparse(e.url).path).replace('/', ' ')}")
            puntos = max((p for patron, p in PRIORIDAD if patron.search(pista)), default=0)
            if puntos and any(_trata(clase, tema, pista) for clase, tema, _ in _REGLAS.values()):
                puntos = max(puntos, 11)  # la pagina nombra una norma buscada
            if puntos:
                vistas.add(e.url)
                heapq.heappush(cola, (nivel - puntos, next(turno), nivel + 1, e.url, e.texto))
    if paginas and not documentos and not error:
        error = "sin documentos legibles: el portal arma su contenido con JavaScript o no lo publica"
    return list(documentos.values()), {"paginas": paginas, **datos}, error


# --- Fuentes ----------------------------------------------------------------------


def leer_directorio(red: Red, canonicos: dict[str, str]) -> dict[str, dict[str, str]]:
    """Sitio y portal de transparencia de cada ayuntamiento, segun el Gobierno del Estado."""
    hallados: dict[str, dict[str, str]] = {}

    def visitar(nodo: Any) -> None:
        if isinstance(nodo, list):
            for n in nodo:
                visitar(n)
        elif isinstance(nodo, dict):
            m = re.match(r"ayuntamiento (?:constitucional )?de (.+)$", norm(str(nodo.get("nombre") or "")))
            if m and m.group(1) in canonicos and "sitio_web_oficial" in nodo:
                hallados[slug(canonicos[m.group(1)])] = {
                    "web": nodo.get("sitio_web_oficial") or "", "transparencia": nodo.get("sitio_portal_transparencia") or "",
                    "anterior": nodo.get("sitio_anterior_transparencia") or "",
                }
            for v in nodo.values():
                visitar(v)

    visitar(json.loads(red.pedir(DIRECTORIO_URL)[2]))
    if not hallados:
        raise RuntimeError("la respuesta no trae ayuntamientos")
    return hallados


def leer_compendio(red: Red, canonicos: dict[str, str]) -> dict[str, str]:
    """{slug: identificador} de los municipios en el Orden Juridico Nacional."""
    ids = {}
    for valor, nombre in re.findall(r"<option value=\"(\d+)\"[^>]*>([^<]+)", _decodificar(red.pedir(COMPENDIO_URL)[2]), re.IGNORECASE):
        n = norm(html.unescape(nombre))
        n = re.sub(r"^(.+), (el|la|los|las)$", r"\2 \1", n)  # 'Grullo, El'
        if n in canonicos:
            ids[slug(canonicos[n])] = valor
    if not ids:
        raise RuntimeError("la respuesta no trae municipios")
    return ids


def enlaces_ficha(red: Red, numero: int) -> list[Enlace]:
    final, _, cuerpo = red.pedir(FICHA_URL.format(id=numero))
    mismo = dominio(final)
    return [e for e in extraer_enlaces(_decodificar(cuerpo), final, "ficha-estatal") if es_documento(e.url) and dominio(e.url) == mismo]


def enlaces_compendio(red: Red, numero: str, sirve: Any) -> list[Enlace]:
    """Solo resuelve el archivo de los ordenamientos cuyo titulo sirve: cada uno cuesta una visita."""
    pagina = _decodificar(red.pedir(COMPENDIO_LISTA_URL.format(id=numero))[2])
    enlaces = []
    for fila in re.findall(r"<tr[^>]*>(.*?)</tr>", pagina, re.DOTALL | re.IGNORECASE):
        m = re.search(r"idArchivo=(\d+)&(?:amp;)?ambito=MUNICIPAL[^>]*>(.*?)</a>", fila, re.DOTALL)
        if not m:
            continue
        titulo = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", m.group(2))).split())
        fechas = " ".join(a for a in re.findall(r"\d\d-\d\d-(\d{4})", fila) if a != "0000")
        if not sirve(titulo):
            continue
        ficha = COMPENDIO_FICHA_URL.format(id=m.group(1))
        final, _, cuerpo = red.pedir(ficha)
        for e in extraer_enlaces(_decodificar(cuerpo), final, "compendio-federal"):
            if DOC_RE.search(e.url) and dominio(e.url) == dominio(final):
                enlaces.append(dataclasses.replace(e, texto=f"{titulo} ({fechas})" if fechas else titulo, pagina=ficha))
                break
    return enlaces


# --- Documentos -------------------------------------------------------------------

_CONVERSION = threading.Lock()  # PyMuPDF no admite hilos simultaneos y el OCR ya usa varios procesos


def leer_xlsx(cuerpo: bytes) -> list[str]:
    """Texto por hoja visible, una fila por renglon. No calcula formulas: usa el ultimo valor guardado."""
    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    rel = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
    with zipfile.ZipFile(io.BytesIO(cuerpo)) as z:
        if sum(i.file_size for i in z.infolist()) > 2 * MAX_BYTES:
            raise NoLegible("libro de Excel demasiado grande")
        archivos = set(z.namelist())
        textos = []
        if "xl/sharedStrings.xml" in archivos:
            textos = ["".join(t.text or "" for t in si.iter(f"{ns}t")) for si in ET.fromstring(z.read("xl/sharedStrings.xml")).iter(f"{ns}si")]
        destinos = {}
        if "xl/_rels/workbook.xml.rels" in archivos:
            destinos = {r.get("Id"): r.get("Target", "") for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
        hojas = []
        for num, hoja in enumerate(ET.fromstring(z.read("xl/workbook.xml")).iter(f"{ns}sheet"), start=1):
            destino = destinos.get(hoja.get(rel)) or f"worksheets/sheet{num}.xml"
            ruta = destino.lstrip("/") if destino.startswith("/") else f"xl/{destino}"
            if ruta not in archivos or hoja.get("state", "visible") != "visible":
                continue
            filas = [f"Hoja: {hoja.get('name')}", ""]
            for fila in ET.fromstring(z.read(ruta)).iter(f"{ns}row"):
                celdas: dict[int, str] = {}
                for c in fila.iter(f"{ns}c"):
                    letras = re.sub(r"\d", "", c.get("r", "")) or "A"
                    col = 0
                    for letra in letras:
                        col = col * 26 + ord(letra) - 64
                    v = c.find(f"{ns}v")
                    valor = "".join(t.text or "" for t in c.iter(f"{ns}t")) if v is None else v.text or ""
                    if c.get("t") == "s" and valor.isdigit() and int(valor) < len(textos):
                        valor = textos[int(valor)]
                    celdas[col] = " ".join(valor.split()).replace("|", "/")
                if any(celdas.values()):
                    filas.append("| " + " | ".join(celdas.get(i, "") for i in range(min(celdas), max(celdas) + 1)) + " |")
            hojas.append("\n".join(filas))
    return hojas


def legibilidad(texto: str) -> float:
    palabras = re.findall(r"[a-z]+", norm(texto))
    return sum(p in FUNCIONALES for p in palabras) / max(1, len(palabras))


def _letras_sueltas(texto: str) -> bool:
    """Capa de texto danada: 'Pr e s id e nt e M u nic ip a l'."""
    palabras = re.findall(r"[^\W\d_]+", texto)
    return len(palabras) > 200 and sum(len(p) == 1 for p in palabras) > 0.3 * len(palabras)


def _capa_de_escaner(pagina: pymupdf.Page) -> bool:
    """Los escaneres ponen texto invisible sobre la imagen: es OCR ajeno, no el texto de la norma."""
    letras = [(t["type"] == 3, len(t["chars"])) for t in pagina.get_texttrace()]
    return 2 * sum(n for invisible, n in letras if invisible) > sum(n for _, n in letras)


def convertir(cuerpo: bytes, tabla: bool = False) -> tuple[list[str], bool]:
    """Devuelve (texto por pagina, si se leyo por OCR). Las tablas escaneadas no se transcriben."""
    if cuerpo[:4] == b"\xd0\xcf\x11\xe0":  # Word o Excel anteriores a 2007
        return [_leer_doc(cuerpo)], False
    es_zip = cuerpo[:2] == b"PK"
    if not es_zip and b"%PDF-" not in cuerpo[:1024]:
        raise Descartado("la direccion no entrega un documento")
    with _CONVERSION:
        try:
            if es_zip:
                with zipfile.ZipFile(io.BytesIO(cuerpo)) as z:
                    if "xl/workbook.xml" in z.namelist():
                        return leer_xlsx(cuerpo), False
            with pymupdf.open(stream=cuerpo, filetype="docx" if es_zip else "pdf") as doc:
                if doc.needs_pass:
                    raise NoLegible("documento protegido con contrasena")
                paginas = [p.get_text(sort=tabla) for p in doc]
                escaner = not es_zip and 2 * sum(map(_capa_de_escaner, doc)) > len(paginas)
        except (RuntimeError, ValueError, KeyError, ET.ParseError, zipfile.BadZipFile) as exc:
            raise NoLegible(f"archivo danado: {type(exc).__name__}") from exc
        con_texto = sum(len(p.strip()) >= 100 for p in paginas) >= 0.7 * len(paginas)
        if es_zip or (con_texto and not escaner and not _letras_sueltas("\n".join(paginas))):
            return paginas, False
        if tabla:
            raise NoLegible("tabla escaneada: el OCR confunde los importes")
        capa = paginas if con_texto and escaner else []
        if len(paginas) <= MAX_PAGINAS_OCR:
            with tempfile.TemporaryDirectory() as tmp:
                ruta = Path(tmp) / "doc.pdf"
                ruta.write_bytes(cuerpo)
                paginas = [sn.clean_ocr_text(t) for t in sn.ocr_pages(ruta)]
                for giro in (90, 270, 180):  # hojas escaneadas de lado o de cabeza
                    malas = [i for i, p in enumerate(paginas) if legibilidad(p) < MIN_LEGIBLE]
                    if not malas:
                        break
                    for i, t in zip(malas, map(sn.clean_ocr_text, sn.ocr_pages(ruta, giro, malas))):
                        if len(t) >= MIN_HOJA and legibilidad(t) >= MIN_LEGIBLE:
                            paginas[i] = t
        elif not capa:
            raise NoLegible(f"escaneado de {len(paginas)} paginas")
        if capa and legibilidad("\n".join(capa)) > legibilidad("\n".join(paginas)):
            paginas = capa
    if legibilidad("\n".join(paginas)) < MIN_LEGIBLE:
        raise NoLegible("escaneado ilegible para el OCR")
    return paginas, True


def _leer_doc(cuerpo: bytes) -> str:
    programa = shutil.which("antiword")
    if not programa:
        raise NoLegible("formato de Word anterior a 2007 y falta antiword")
    with tempfile.TemporaryDirectory() as tmp:
        ruta = Path(tmp) / "doc.doc"
        ruta.write_bytes(cuerpo)
        try:
            r = subprocess.run([programa, "-m", "UTF-8.txt", "-w", "0", str(ruta)], capture_output=True, timeout=60, check=False)
        except subprocess.TimeoutExpired as exc:
            raise NoLegible("antiword no termino en 60 segundos") from exc
    texto = r.stdout.decode("utf-8", "replace")
    if r.returncode or not texto.strip():
        raise NoLegible("formato de Office anterior a 2007")
    return texto


def revisar(texto: str, tipo: str, municipio: str, municipios: list[str]) -> str | None:
    """Motivo para no aceptar el texto como la norma de ese municipio, o None."""
    t = re.sub(r"\s+", " ", norm(texto))
    if len(t) < MIN_TEXTO:
        return "el documento casi no trae texto"
    if re.search(r"\banteproyecto\b|\bmodelo de reglamento", t[:600]):
        return "es un proyecto, no la norma aprobada"
    if (len(t) < 5_000 and OFICIO_RE.search(t[:1_500])) or (len(t) < 8_000 and ASUNTO_RE.search(t[:600])):
        return "es un oficio de respuesta, no la norma"
    if tipo != "agua" and re.search(r"\b(?:sistema|organismo)\b.{0,40}\bagua potable", t[:700]):
        return "es del organismo de agua, no del ayuntamiento"
    if re.search(r"\bno se (?:localizo|encontro) la (?:presente )?informacion|\bacta .{0,80}\binexistencia\b", t[:1_500]):
        return "es una declaracion de inexistencia, no la norma"
    if tipo not in TABLAS and REFORMA_RE.search(t[:3_000]) and len({int(n) for n in ARTICULO_RE.findall(t)} & set(range(1, 11))) < 6:
        return ES_REFORMA  # anuncia una reforma y no trae los primeros articulos
    if len(t) < 5_000 and "extracto de acta" in t[:600]:
        return "es el acta que aprueba la norma, no su texto"
    pila = PILA_RE.findall(t)
    lista = len(set(pila)) >= 15 and len(pila) * 40 > len(t.split())  # la firma de un cabildo no llega a esa densidad
    if lista or DATOS_PERSONALES_RE.search(texto) or (tipo == "plantilla" and NOMINAL_RE.search(t)):
        return "contiene datos personales"
    if tipo == "presupuesto-egresos" and "estado analitico" in t[:300]:
        return "es el estado analitico del ejercicio, no el presupuesto aprobado"
    patron, formas = _nombres(tuple(municipios))
    propio = norm(municipio)
    menciones = sum(formas[f] == propio for f in patron.findall(t))
    if not menciones and (tipo not in TABLAS or patron.search(t[:1_500]) or OTRO_GOBIERNO_RE.search(t[:3_000])):
        return "el texto no nombra al municipio"
    ajenos: dict[str, int] = {}
    for m in re.finditer(r"\b(?:municipio|ayuntamiento)(?: constitucional)? de ", t):
        hallado = patron.match(t, m.end())
        otro = formas[hallado.group(0)] if hallado else propio
        if otro != propio:
            ajenos[otro] = ajenos.get(otro, 0) + 1
    if ajenos and max(ajenos.values()) > menciones:
        culpable = max(ajenos, key=ajenos.__getitem__)
        return f"el texto corresponde a {next(n for n in municipios if norm(n) == culpable)}"
    clase, tema, _ = _REGLAS[tipo]
    inicio = plano(t[:12_000])
    if tipo in TABLAS:
        trata = bool(tema.search(inicio))
    else:  # lo dice su encabezado o el texto insiste; una cita de paso no basta
        trata = _trata(clase, tema, inicio) or len(tema.findall(inicio[:5_000])) >= 4
    if not trata:
        return OTRA_MATERIA
    if tipo in TABLAS:
        if len(re.findall(r"\d,\d{3}\b|\d\.\d\d\b|\b\d{4,}\b", t)) < 20:
            return "la tabla no trae importes"
    elif "manual" not in TIPOS[tipo].clase and len(re.findall(r"\b(?:art(?:iculos?)?|clausulas?)\b", t)) < 5:
        return "el documento no trae articulado"
    return None


# --- Actualizacion ----------------------------------------------------------------


def _exigir_reciente(anio: int | None, hoy: dt.date) -> None:
    if anio and anio < hoy.year - 1:
        raise NoLegible(f"es del ejercicio {anio}; el banco guarda el texto desde {hoy.year - 1}")


def _procesar(red: Red, nombre: str, ctx: dict[str, Any]) -> dict[str, Any]:
    """Busca las normas de un municipio. No escribe: devuelve lo hallado para que el hilo principal lo registre."""
    sl, hoy, municipios = slug(nombre), ctx["hoy"], ctx["municipios"]
    previo = ctx["cobertura"].get(sl, {})
    normas: dict[str, dict[str, Any]] = {k: dict(v) for k, v in previo.get("normas", {}).items()}
    otros: dict[str, dict[str, dict[str, Any]]] = {}
    abrogados: dict[str, Enlace] = {}
    descartados: dict[str, list[str]] = dict(previo.get("descartados", {}))
    portal = {"web": "", "transparencia": "", "anterior": "", **ctx["portales"].get(sl, {}), "revisado": hoy.isoformat()}
    documentos: list[dict[str, Any]] = []
    vivos: set[str] = set()

    def probar(tipo: str, enlaces: list[Enlace]) -> None:
        sid = f"mun-{sl}-{tipo}"
        registrada = normas.get(tipo, {}).get("source_id", sid)  # un mismo documento puede cubrir dos tipos
        actual, meta = ctx["fuentes"].get(registrada), ctx["metas"].get(registrada, {})
        candidatos = []
        for e in enlaces:
            titulo = titulo_de(e)
            anio = anio_de(titulo, e.url, hoy)
            candidatos.append((preferencia(tipo, titulo, e.url, e.origen, anio), anio, titulo, e))
        candidatos.sort(key=lambda c: (c[0], c[3].url), reverse=True)
        if tipo not in TABLAS:
            for _, _, titulo, e in candidatos:
                otros.setdefault(tipo, {}).setdefault(plano(titulo), {"titulo": titulo, "url": e.url, "origen": e.origen})
        intentos = 0
        for pref, anio, titulo, e in candidatos:
            if actual:
                if e.url == actual["url"]:
                    if e.origen == "portal" and _cambio(red, e.url, meta):
                        actual = None  # mismo enlace, archivo nuevo: se vuelve a leer
                    else:
                        return
                elif pref <= preferencia(tipo, actual["title"], actual["url"], actual["origen"], actual.get("anio")):
                    return
            if e.url in ctx["excluidos"]:
                descartados[e.url] = ["descartado", ctx["excluidos"][e.url]]
            previo_d = descartados.get(e.url)
            if previo_d and (previo_d[1] != OTRA_MATERIA or tipo in previo_d[2:]):  # con otro titulo puede ser la norma correcta
                estado, motivo = previo_d[:2]
            else:
                if intentos >= MAX_INTENTOS:
                    break
                intentos += 1
                repetido = next((d for d in documentos if d["src"]["url"] == e.url), None)
                try:
                    if repetido:
                        motivo = revisar("\n".join(repetido["paginas"]), tipo, nombre, municipios)
                        if motivo:
                            raise Descartado(motivo)
                        normas[tipo] = {**normas[repetido["tipo"]]}
                        return
                    if tipo in TABLAS:
                        _exigir_reciente(anio_de(titulo, "", hoy), hoy)
                    doc = _obtener(red, e, tipo, nombre, municipios, ctx["oficiales"].get(sl, set()))
                    if tipo in TABLAS:
                        anio = anio_del_texto("\n".join(doc["paginas"]), anio, hoy)
                        if not anio:
                            raise NoLegible("no dice de qué ejercicio es")
                        _exigir_reciente(anio, hoy)
                    documentos.append({**doc, "tipo": tipo, "src": _fuente(sid, nombre, tipo, titulo, anio, e, doc.pop("alojado_en"))})
                    normas[tipo] = {"estado": "texto", "source_id": sid, "origen": e.origen, "anio": anio, "url": e.url}
                    return
                except RuntimeError as exc:  # red: se reintenta en la siguiente corrida
                    estado, motivo = "solo-enlace", f"no se pudo leer: {exc}"
                except NoLegible as exc:
                    estado, motivo = descartados[e.url] = ["solo-enlace", str(exc)]
                except Descartado as exc:
                    estado, motivo = "descartado", str(exc)
                    descartados[e.url] = [estado, motivo, *(sorted({*(previo_d or [])[2:], tipo}) if motivo == OTRA_MATERIA else ())]
            if estado == "solo-enlace" and normas.get(tipo, {}).get("estado") != "texto" and tipo not in vivos:
                normas[tipo] = {"estado": estado, "origen": e.origen, "anio": anio, "url": e.url, "titulo": titulo, "motivo": motivo}
                vivos.add(tipo)

    def repartir(enlaces: list[Enlace], solo_faltantes: bool) -> None:
        por_tipo: dict[str, list[Enlace]] = {}
        for e in enlaces:
            titulo = titulo_de(e)
            vigente = ABROGADO_RE.sub(" ", norm(titulo))
            if e.origen == "portal" and vigente != norm(titulo):
                for tipo in clasificar(vigente, nombre, municipios):
                    if not _REGLAS[tipo][2].search(plano(titulo)):  # «valores historicos» no es una norma historica
                        abrogados.setdefault(tipo, e)
            for tipo in clasificar(titulo, nombre, municipios):
                por_tipo.setdefault(tipo, []).append(e)
        for tipo in TIPOS:
            cubierto = normas.get(tipo, {}).get("estado") in ("texto", "abrogado") and normas[tipo]["origen"] not in {e.origen for e in enlaces}
            if tipo in por_tipo and not (solo_faltantes and cubierto):  # lo que vino de esta misma fuente se compara con lo que ofrece hoy
                probar(tipo, por_tipo[tipo])

    anterior = "" if FICHA_RE.search(portal["anterior"]) else portal["anterior"]
    inicio = [u for u in (*ctx["semillas"].get(nombre, []), portal["transparencia"], portal["web"], anterior) if u.startswith("http")]
    if inicio:
        enlaces, datos, error = rastrear(red, inicio, ctx["oficiales"][sl])
        portal |= datos
        portal["estado"] = "leido" if enlaces else "sin-respuesta"
        if error and not enlaces:
            portal["detalle"] = error
        if enlaces:  # un enlace sin texto que ya no esta en el portal deja de ofrecerse
            normas = {k: v for k, v in normas.items() if v["estado"] == "texto"}
        repartir(enlaces, solo_faltantes=False)
        for tipo, e in abrogados.items():  # si el portal lo marca abrogado y no ofrece otro, no se toma de otra fuente
            if tipo not in normas:
                titulo = titulo_de(e)
                normas[tipo] = {"estado": "abrogado", "origen": "portal", "anio": anio_de(titulo, e.url, hoy), "url": e.url, "titulo": titulo}
    else:
        portal["estado"] = "sin-portal"
    faltan = lambda: [t for t in TIPOS if normas.get(t, {}).get("estado") not in ("texto", "abrogado")]  # noqa: E731
    errores = []
    ficha = ctx["fichas"].get(nombre) or portal.get("ficha") or previo.get("portal", {}).get("ficha")
    if faltan() and ficha:
        portal["ficha"] = ficha
        try:
            repartir(enlaces_ficha(red, ficha), solo_faltantes=True)
        except RuntimeError as exc:
            errores.append(f"{nombre}: ficha estatal: {exc}")
    if faltan() and sl in ctx["compendio"]:
        pendientes = set(faltan())
        sirve = lambda t: bool(pendientes & set(clasificar(t, nombre, municipios)))  # noqa: E731
        try:
            repartir(enlaces_compendio(red, ctx["compendio"][sl], sirve), solo_faltantes=True)
        except RuntimeError as exc:
            errores.append(f"{nombre}: Orden Jurídico Nacional: {exc}")
    nuevas = {d["src"]["id"]: d["src"]["url"] for d in documentos}
    normas = {k: v for k, v in normas.items() if nuevas.get(v.get("source_id"), v["url"]) == v["url"]}  # su documento cambio: se busca otro
    for tipo, lista in otros.items():
        if tipo in normas:
            resto = [o for o in lista.values() if o["url"] != normas[tipo]["url"] and descartados.get(o["url"], [""])[0] != "descartado"]
            normas[tipo] = {**{k: v for k, v in normas[tipo].items() if k != "otros"}, **({"otros": resto[:5]} if resto else {})}
    ficha = {"nombre": nombre, "portal": portal, "normas": dict(sorted(normas.items())), "descartados": dict(sorted(descartados.items()))}
    return {"slug": sl, "ficha": ficha, "documentos": documentos, "errores": errores}


def _direccion(red: Red, url: str) -> str:
    """Direccion del archivo cuando la publicada solo es la pagina que lo descarga."""
    m = DESCARGA_JS[0].match(url)
    if not m:
        return url
    try:
        return DESCARGA_JS[2] + urllib.parse.quote(json.loads(red.pedir(DESCARGA_JS[1].format(m.group(1)))[2])["path"])
    except (ValueError, KeyError, TypeError) as exc:
        raise RuntimeError(f"la API del portal no dio la direccion del archivo: {type(exc).__name__}") from exc


def _cambio(red: Red, url: str, meta: dict[str, Any]) -> bool:
    try:
        url = _direccion(red, url)
        try:
            hdrs = red.pedir(url, "HEAD")[1]
        except RuntimeError as exc:
            if "HTTP Error 405" not in str(exc):
                raise
            hdrs = {}
        actual = hdrs.get("etag") or hdrs.get("last-modified")
        if actual:
            return actual != meta.get("version")
        return sn.sha256_bytes(red.pedir(url)[2]) != meta.get("sha256")  # el servidor no dice la version: se compara el archivo
    except RuntimeError:
        return False  # no se pudo comprobar: se conserva lo registrado


def _obtener(red: Red, e: Enlace, tipo: str, nombre: str, municipios: list[str], oficiales: set[str]) -> dict[str, Any]:
    if ALMACEN_CERRADO_RE.search(dominio(e.url)):
        servicio = "Google Drive" if "google" in dominio(e.url) else dominio(e.url)
        raise NoLegible(f"alojado en {servicio}, que no permite la descarga automatica")
    url = _direccion(red, e.url)
    if not red.permitido(url):
        raise NoLegible(f"{dominio(url)} no permite la descarga automatica (robots.txt)")
    final, hdrs, cuerpo = red.pedir(url)
    paginas, ocr = convertir(cuerpo, tipo in TABLAS)
    texto = "\n".join(paginas)
    motivo = revisar(texto, tipo, nombre, municipios)
    if motivo in ("contiene datos personales", ES_REFORMA):
        raise NoLegible(motivo)
    if motivo:
        raise Descartado(motivo)
    if len(texto) > MAX_TEXTO:
        raise NoLegible(f"texto de {len(texto) // 1_000_000} MB")
    ajeno = e.origen == "portal" and not (es_oficial(e.url, oficiales) and es_oficial(final, oficiales))
    return {
        "paginas": paginas, "ocr": ocr, "sha256": sn.sha256_bytes(cuerpo),
        "version": hdrs.get("etag") or hdrs.get("last-modified"),
        "alojado_en": urllib.parse.urlparse(final).netloc if ajeno else None,
        "sin_nombre": not _nombres(tuple(municipios))[0].search(norm(texto)),
    }


def _fuente(sid: str, nombre: str, tipo: str, titulo: str, anio: int | None, e: Enlace, alojado_en: str | None) -> dict[str, Any]:
    m = NOMBRE_NORMA_RE.search(titulo)  # sin '67 RegistroRegulacion' ni 'GACETA 1.' por delante
    limpio = re.sub(r"[`|<>\[\]]", " ", m.group(0) if m else titulo).strip()
    if " " not in limpio:
        limpio = re.sub(r"[-_]+", " ", limpio)
    limpio = limpio[:1].upper() + limpio[1:]
    if not _trata(*_REGLAS[tipo][:2], plano(limpio)):  # el portal repite el texto de la ley de transparencia
        limpio = TIPOS[tipo].titulo
    return {
        "id": sid, "title": " ".join(f"{limpio} (Municipio de {nombre}, Jalisco)".split()), "scope": "jalisco",
        "authority": f"Ayuntamiento de {nombre}", "fetch_mode": "municipal", "url": e.url, "pagina_oficial": e.pagina,
        "origen": e.origen, **({"anio": anio} if anio else {}), **({"alojado_en": alojado_en} if alojado_en else {}),
        "topics": [tipo, "municipio"], "enabled": True, "category": f"municipio-{slug(nombre)}", "pillars": list(TIPOS[tipo].pilares),
    }


def aviso_del_texto(texto: str) -> str:
    """Lo que debe saber quien cite el archivo: que no consta aprobado o que reune varias normas."""
    inicio, avisos = " ".join(norm(texto[:2_000]).split()), []
    if INICIATIVA_RE.search(inicio[:1_500]) or re.search(r"\bdictamen\b", inicio[:200]):
        avisos.append(SIN_APROBAR)
    normas: list[str] = []
    for m in ARTICULO_UNO_RE.finditer(texto):  # cada norma del tomo tiene su titulo y su propio articulo 1
        titulos = TITULO_NORMA_RE.findall(texto, max(0, m.start() - 1_500), m.start())
        titulo = " ".join(re.sub(r"\W+", " ", plano(titulos[-1])).split()) if titulos else ""
        if titulo and not any(titulo.startswith(n) or n.startswith(titulo) for n in normas):
            normas.append(titulo)
    if len(normas) > 1:
        avisos.append(f"el archivo reune varias normas ({'; '.join(normas)}): comprueba a cual pertenece el articulo")
    return "; ademas, ".join(avisos)


def _escribir_norma(root: Path, d: dict[str, Any]) -> dict[str, Any]:
    src, ahora = d["src"], sn.utc_now_iso()
    lineas = sn.md_header(src, d["sha256"], ahora, f"pages: {len(d['paginas'])}")
    origen = {
        "portal": "portal del ayuntamiento", "ficha-estatal": "portal estatal de transparencia",
        "compendio-federal": "Orden Jurídico Nacional, Secretaría de Gobernación",
    }[src["origen"]]
    lineas += [f"- **Publicado en:** {src['pagina_oficial']} ({origen})"]
    if src.get("alojado_en"):
        lineas += [f"- **Alojado en:** {src['alojado_en']}, enlazado desde el portal oficial"]
    lineas += [f"- **Año que indica la publicación:** {src.get('anio') or 'no lo indica'}", f"- **{VIGENCIA}**", ""]
    aviso = "; ademas, ".join(filter(None, [aviso_del_texto("\n".join(d["paginas"])), SIN_NOMBRE if d["sin_nombre"] else ""]))
    if aviso:
        lineas += [f"> Aviso: {aviso}.", ""]
    if d["ocr"]:
        lineas += [f"> {sn.OCR_MARK} Texto leído por OCR de la imagen publicada.", ""]
    for num, texto in enumerate(d["paginas"], start=1):
        lineas += [f"<!-- page: {num} -->", f"## Pagina {num}", "", texto.strip(), ""]
    rel = Path("knowledge") / "markdown" / src["scope"] / src["category"] / f"{src['id']}.md"
    (root / rel).parent.mkdir(parents=True, exist_ok=True)
    (root / rel).write_text("\n".join(lineas), encoding="utf-8")
    return {
        **{k: src[k] for k in ("id", "scope", "category", "pillars", "title", "authority", "url", "origen")},
        "anio": src.get("anio"), "status": "updated", "sha256": d["sha256"], "version": d["version"], "ocr": d["ocr"],
        **({"aviso": aviso} if aviso else {}),
        "retrieved_at": ahora, "last_checked_at": ahora, "pages": len(d["paginas"]), "md_path": rel.as_posix(), "captures_count": 0,
    }


def update(
    root: Path, hoy: dt.date | None = None, timeout: int = 30, max_retries: int = 2, solo: set[str] | None = None,
) -> dict[str, Any]:
    """Revisa los municipios registrados y guarda solo lo nuevo o cambiado, municipio por municipio."""
    hoy = hoy or dt.date.today()
    know = root / "knowledge"
    registro = sn.load_json(know / "municipios-jalisco.json", {})
    municipios: list[str] = registro["municipios"]
    canonicos = {norm(n): n for n in municipios} | {norm(a): n for a, n in registro.get("alias", {}).items()}
    cfg = sn.load_json(know / "sources.json", {"schema_version": "1.0.0", "sources": []})
    manifest = sn.load_json(know / "manifest.json", {"schema_version": "1.0.0", "sources": {}})
    estado = sn.load_json(know / "cobertura-municipal.json", {"schema_version": "1.0.0", "municipios": {}})
    if estado.get("reglas") != REGLAS:
        for ficha in estado["municipios"].values():
            ficha["descartados"] = {}
        estado["reglas"] = REGLAS
    estado["tipos"] = {k: {"titulo": t.titulo, "bloque": t.bloque, "suple": list(t.suple)} for k, t in TIPOS.items()}
    fuentes = {s["id"]: s for s in cfg["sources"]}
    red = Red(timeout, max_retries)
    problemas: list[str] = []

    portales = {k: {c: v["portal"].get(c, "") for c in ("web", "transparencia", "anterior")} for k, v in estado["municipios"].items()}
    try:
        portales |= leer_directorio(red, canonicos)
    except (RuntimeError, ValueError) as exc:
        problemas.append(f"Directorio estatal de ayuntamientos: {exc}. Se usa el ultimo conocido.")
    compendio: dict[str, str] = {}
    try:
        compendio = leer_compendio(red, canonicos)
    except RuntimeError as exc:
        problemas.append(f"Orden Jurídico Nacional: {exc}")
    semillas = registro.get("semillas", {})
    fichas = dict(registro.get("fichas", {}))
    for n in municipios:
        m = FICHA_RE.search(portales.get(slug(n), {}).get("anterior", ""))
        if m:
            fichas[n] = int(m.group(1))
    ctx = {
        "hoy": hoy, "municipios": municipios, "cobertura": estado["municipios"], "portales": portales, "compendio": compendio,
        "fichas": fichas, "semillas": semillas, "excluidos": registro.get("excluidos", {}), "fuentes": fuentes, "metas": manifest["sources"],
        "oficiales": {slug(n): oficiales_de([*portales.get(slug(n), {}).values(), *semillas.get(n, [])]) for n in municipios},
    }
    elegidos = [n for n in municipios if solo is None or slug(n) in solo]
    actualizadas: list[str] = []
    sin_respuesta: list[str] = []
    try:
        with concurrent.futures.ThreadPoolExecutor(HILOS) as pool:
            tareas = {pool.submit(_procesar, red, n, ctx): n for n in elegidos}
            for num, tarea in enumerate(concurrent.futures.as_completed(tareas), start=1):
                try:
                    r = tarea.result()
                except Exception as exc:  # un portal con contenido inesperado no detiene a los demas
                    problemas.append(f"{tareas[tarea]}: {type(exc).__name__}: {exc}")
                    continue
                problemas += r["errores"]
                nuevas = []
                for d in r["documentos"]:
                    sid = d["src"]["id"]
                    previo = manifest["sources"].get(sid, {})
                    if previo.get("sha256") == d["sha256"] and previo.get("url") == d["src"]["url"]:
                        previo["version"] = d["version"]  # mismo archivo con otra etiqueta
                        continue
                    manifest["sources"][sid] = _escribir_norma(root, d)
                    fuentes[sid] = d["src"]
                    nuevas.append(sid)
                actualizadas += nuevas
                estado["municipios"][r["slug"]] = r["ficha"]
                portal = r["ficha"]["portal"]
                if portal["estado"] != "leido":
                    sin_respuesta.append(f"{r['ficha']['nombre']}: {portal.get('detalle') or 'sin portal en el directorio estatal'}")
                textos = sum(v["estado"] == "texto" for v in r["ficha"]["normas"].values())
                print(f"[{num}/{len(elegidos)}] {r['slug']}: {textos} de {len(TIPOS)} con texto, {len(nuevas)} nuevas", file=sys.stderr, flush=True)
                _guardar(root, cfg, fuentes, manifest, estado)
    finally:
        if actualizadas:
            sn.rebuild_fts_index(root, manifest)
    estado["ultima_verificacion"] = hoy.isoformat()
    _guardar(root, cfg, fuentes, manifest, estado)
    (know / "COBERTURA-MUNICIPAL.md").write_text(matriz_md(estado, municipios, fuentes), encoding="utf-8")
    return {"actualizadas": sorted(actualizadas), "problemas": problemas, "portales_sin_respuesta": sorted(sin_respuesta)}


def _guardar(root: Path, cfg: dict[str, Any], fuentes: dict[str, Any], manifest: dict[str, Any], estado: dict[str, Any]) -> None:
    know = root / "knowledge"
    estado["municipios"] = dict(sorted(estado["municipios"].items()))
    for nombre, data in (
        ("sources.json", {**cfg, "sources": list(fuentes.values())}), ("manifest.json", manifest), ("cobertura-municipal.json", estado),
    ):
        ruta = know / nombre
        if not ruta.exists() or sn.load_json(ruta, {}) != data:
            sn.save_json(ruta, data)


def matriz_md(estado: dict[str, Any], municipios: list[str], fuentes: dict[str, Any]) -> str:
    """Matriz legible: que norma hay por municipio, de que ano, y que ley estatal rige la materia si falta."""
    claves = list(TIPOS)
    codigo = {k: f"{'ABCDEF'[[H, P, A, B, R, O].index(t.bloque)]}{1 + [c for c in claves if TIPOS[c].bloque == t.bloque].index(k)}" for k, t in TIPOS.items()}
    celdas = [estado["municipios"].get(slug(n), {}).get("normas", {}) for n in municipios]
    lineas = [
        "# Cobertura de normas por municipio de Jalisco", "",
        f"Generado por `scripts/update_municipal.py`. Última verificación: {estado.get('ultima_verificacion', 'pendiente')}. No se edita a mano.", "",
        "- **Año o T:** el texto está en el banco. El año sale del título, del texto o de la dirección del archivo, y puede ser el de su publicación en el portal; T, que no lo indica.",
        "- **E:** se localizó, pero solo se registra el enlace. El motivo y la dirección están en `cobertura-municipal.json`.",
        "- **A:** el portal del ayuntamiento lo marca abrogado y no ofrece el que lo sustituye.",
        "- **—:** no localizado en las fuentes oficiales revisadas. No significa que el municipio no la tenga.", "",
        "## Tipos de norma y ley que rige si no hay norma municipal", "",
        "| Código | Tipo | Bloque | Con texto | Solo enlace | Ley aplicable en el banco |", "| :--- | :--- | :--- | ---: | ---: | :--- |",
    ]
    for k, t in TIPOS.items():
        cuenta = [sum(c.get(k, {}).get("estado") == e for c in celdas) for e in ("texto", "solo-enlace")]
        lineas.append(f"| {codigo[k]} | {t.titulo} (`{k}`) | {t.bloque} | {cuenta[0]} | {cuenta[1]} | {', '.join(f'`{s}`' for s in t.suple)} |")
    lineas += [
        "", "## Matriz", "", "| Municipio | Ley de ingresos | Tablas de valores | " + " | ".join(codigo.values()) + " |",
        "| :--- | :--- | :--- |" + " :---: |" * len(claves),
    ]
    for n, normas in zip(municipios, celdas):
        anuales = [
            ", ".join(sorted(i.rsplit("-", 1)[-1] for i in fuentes if re.fullmatch(rf"mun-{slug(n)}-{materia}-\d{{4}}", i))) or "—"
            for materia in ("ingresos", "catastro")
        ]
        fila = [
            {"texto": str(normas[k].get("anio") or "T"), "solo-enlace": "E", "abrogado": "A"}[normas[k]["estado"]] if k in normas else "—" for k in claves
        ]
        lineas.append(f"| {n} | " + " | ".join([*anuales, *fila]) + " |")
    caidos = [f for f in estado["municipios"].values() if f["portal"].get("estado") != "leido"]
    if caidos:
        lineas += ["", "## Portales que no entregaron documentos en la última revisión", ""]
        lineas += [f"- **{f['nombre']}:** {f['portal'].get('detalle') or 'el directorio estatal no registra su portal'}" for f in caidos]
    cerrados = [f for f in estado["municipios"].values() if f["portal"].get("incrustado")]
    if cerrados:
        lineas += ["", "## Portales que muestran archivos desde un servicio que no permite leerlos", "", "Hay que consultarlos a mano en su página oficial.", ""]
        lineas += [f"- **{f['nombre']}:** {f['portal']['incrustado']}" for f in cerrados]
    return "\n".join(lineas) + "\n"


def resumen_md(r: dict[str, Any]) -> str:
    partes = []
    for titulo, items in (
        ("Normas municipales nuevas o actualizadas", r.get("actualizadas", [])), ("Requieren revisión", r.get("problemas", [])),
        ("Portales sin documentos en esta corrida", r.get("portales_sin_respuesta", [])),
    ):
        if items:
            partes += [f"## {titulo}", "", *(f"- {i}" for i in items), ""]
    return "\n".join(partes) or "Sin cambios en los portales municipales.\n"


def main(argv: list[str] | None = None) -> int:
    """Codigos de salida: 0 al dia, 1 no se pudo verificar, 3 alguna fuente requiere revision."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Actualiza reglamentos y normas internas de los municipios de Jalisco.")
    parser.add_argument("--municipio", action="append", help="Revisa solo este municipio (slug, por ejemplo san-gabriel). Se puede repetir.")
    parser.add_argument("--timeout", type=int, default=30, help="Timeout por peticion HTTP en segundos.")
    parser.add_argument("--max-retries", type=int, default=2, help="Intentos maximos por peticion.")
    parser.add_argument("--resumen", help="Archivo Markdown donde escribir el resumen.")
    parser.add_argument("--root", default=str(sn.REPO_ROOT), help="Raiz del repositorio.")
    args = parser.parse_args(argv)
    try:
        r = update(Path(args.root).resolve(), timeout=args.timeout, max_retries=args.max_retries, solo=set(args.municipio) if args.municipio else None)
        code = 3 if r["problemas"] else 0
    except (RuntimeError, OSError, ValueError, KeyError) as exc:
        r = {"problemas": [f"No se pudo verificar: {type(exc).__name__}: {exc}"]}
        code = 1
    if args.resumen:
        Path(args.resumen).write_text(resumen_md(r), encoding="utf-8")
    print(json.dumps(r, ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
