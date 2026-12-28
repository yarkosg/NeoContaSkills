#!/usr/bin/env python3
"""Mantiene al dia las leyes estatales y municipales de Jalisco desde sus fuentes oficiales.

Congreso del Estado: el listado de la Biblioteca Virtual dice cual es la version vigente. La URL de cada PDF
termina en la fecha de la version y las versiones viejas siguen en linea, asi que una reforma solo se nota ahi.
Periodico Oficial: publica las leyes de ingresos antes que el Congreso su texto, y las tablas de valores
catastrales. Los municipios se declaran en knowledge/municipios-jalisco.json.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import datetime as dt
import json
import re
import sys
import unicodedata
import urllib.parse
from pathlib import Path
from typing import Any

import pymupdf

import sync_normativa as sn

LISTADO_URL = "https://congresoweb.congresojal.gob.mx/BibliotecaVirtual/busquedasleyes/Listado'2.cfm"
EJEMPLAR_URL = "https://periodicooficial.jalisco.gob.mx/seccion/periodico/{id}"
CONGRESO_RE = re.compile(r"/legislacion/", re.IGNORECASE)
DIAS_TRASLAPE = 7  # el Periodico Oficial puede subir un ejemplar despues de su fecha
DIAS_REGISTRO = 6  # sin cambios, la fecha de verificacion se renueva una vez por semana
ESCANEADO = "el PDF no trae texto suficiente (posible escaneo)"
MIN_CARACTERES_PAGINA = 200
MAX_HILOS = 5

INGRESOS_RE = re.compile(
    r"^ley de ingresos del municipio de (.+?)(?:,? jalisco)?,? para el ejercicio fiscal (\d{4})$"
)
DECRETO_RE = re.compile(
    r"^decreto (\d+/\w+/\d+) (?:del congreso del estado )?(?:que aprueba (?:la |las )?|de la )"
    r"(ley de ingresos|tablas de valores unitarios de suelo y construccion)(?: de(?:l municipio de)?)? "
    r"(.+?)(?:, jalisco)?,? (?:para el )?ejercicio(?: fiscal)?(?: de)? (\d{4})"
)
# El Congreso publico tres leyes 2026 con el titulo de 2025 (comprobado contra el contenido el 22/12/2026).
# Si las corrige, `revisar_texto` rechaza el archivo cuyo contenido no sea 2026 y el titulo correcto entra solo.
TITULOS_ERRONEOS = {
    f"ley de ingresos del municipio de {m}, jalisco para el ejercicio fiscal 2025":
        f"ley de ingresos del municipio de {m}, jalisco para el ejercicio fiscal 2026"
    for m in ("ahualulco de mercado", "amacueca", "cocula")
}
PILARES = {"ingresos": ["pilar-02", "pilar-05", "pilar-06"], "catastro": ["pilar-02", "pilar-05", "pilar-13"]}


def norm(text: str) -> str:
    """Minusculas, sin tildes y con espacios simples, para comparar nombres oficiales."""
    plain = "".join(c for c in unicodedata.normalize("NFD", text.lower()) if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", plain).strip()


def slug(nombre: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", norm(nombre)).strip("-")


def clave_y_version(url: str) -> tuple[str, dt.date | None]:
    """'.../Ley del Agua...-300626.pdf' -> ('ley del agua...', 2026-06-30)."""
    stem = urllib.parse.unquote(urllib.parse.urlparse(url).path).rsplit("/", 1)[-1].rsplit(".", 1)[0]
    m = re.match(r"^(.*?)\s*-\s*(\d{6})$", stem)
    if not m:
        return norm(stem), None
    try:
        clave = norm(m.group(1))
        return TITULOS_ERRONEOS.get(clave, clave), dt.datetime.strptime(m.group(2), "%d%m%y").date()
    except ValueError:
        return norm(stem), None


def leer_listado(timeout: int, max_retries: int) -> dict[tuple[str, str], str]:
    """Devuelve {(extension, clave): url vigente} del listado oficial del Congreso."""
    code, hdrs, body = sn.http_fetch(LISTADO_URL, timeout=timeout, max_retries=max_retries)
    parser = sn._AnchorAndTextParser()
    parser.feed(sn.decode_html_payload(body, hdrs.get("content-type", "")))
    vigentes: dict[tuple[str, str], str] = {}
    for href, _ in parser.links:
        ext = href.rsplit(".", 1)[-1].lower()
        if CONGRESO_RE.search(href) and ext in {"pdf", "doc"}:
            url = urllib.parse.urljoin(LISTADO_URL, urllib.parse.quote(urllib.parse.unquote(href), safe=":/"))
            if urllib.parse.urlparse(url).netloc == urllib.parse.urlparse(LISTADO_URL).netloc:
                vigentes[(ext, clave_y_version(url)[0])] = url
    if code != 200 or not any(k.startswith("ley de ingresos del municipio") for _, k in vigentes):
        raise RuntimeError(f"El listado del Congreso no trae leyes de ingresos municipales (HTTP {code}): {LISTADO_URL}")
    return vigentes


def leer_periodico(desde: dt.date, hasta: dt.date, timeout: int, max_retries: int) -> list[dict[str, Any]]:
    """Ejemplares publicados entre dos fechas. Se consulta por dia: la busqueda por texto omite resultados."""

    def dia(fecha: dt.date) -> list[dict[str, Any]]:
        hits: list[dict[str, Any]] = []
        page = last = 1
        while page <= last:
            query = urllib.parse.urlencode({"fecha": fecha.isoformat(), "search": "", "page": page, "perPage": 100})
            code, _, body = sn.http_fetch(f"{sn.PERIODICO_API}?{query}", timeout=timeout, max_retries=max_retries)
            if code != 200:
                raise RuntimeError(f"HTTP {code} en el Periodico Oficial para {fecha}")
            result = json.loads(body)["result"]
            hits += result["data"]
            last = min(int(result["last_page"]), 20)
            page += 1
        return hits

    fechas = [desde + dt.timedelta(days=i) for i in range((hasta - desde).days + 1)]
    with concurrent.futures.ThreadPoolExecutor(MAX_HILOS) as pool:
        ejemplares = [e for hits in pool.map(dia, fechas) for e in hits]
    return sorted(ejemplares, key=lambda e: (e["date_newspaper"], e["id_newspaper"]))


def segmentos(descripcion: str) -> list[str]:
    """Separa el sumario de un ejemplar en sus decretos."""
    return [s.strip() for s in re.split(r"(?=decreto \d+/)", norm(descripcion)) if s.strip()]


def leer_decretos(descripcion: str) -> list[tuple[str, str, str, str]]:
    """Decretos que aprueban una ley de ingresos o tablas de valores: (decreto, materia, municipio, ejercicio)."""
    hallados = []
    for seg in segmentos(descripcion):
        m = DECRETO_RE.match(seg)
        if m:
            materia = "ingresos" if m.group(2).startswith("ley") else "catastro"
            hallados.append((m.group(1).upper(), materia, m.group(3), m.group(4)))
    return hallados


def leer_reformas(descripcion: str, municipios: dict[str, str]) -> list[tuple[str, str, str]]:
    """Decretos o fe de erratas que tocan una ley o tabla ya aprobada: (decreto, municipio, 'materia-ejercicio')."""
    hallados = []
    for seg in segmentos(descripcion):
        materia = re.search(r"ley(?:es)? de ingresos|tablas? de valores", seg)
        if not materia or DECRETO_RE.match(seg):
            continue
        ejercicio = re.search(r"ejercicio(?: fiscal)?(?: de)? (\d{4})", seg)
        decreto = re.search(r"decreto (\d+/\w+/\d+)", seg)
        if not ejercicio or not decreto:
            continue
        tipo = "ingresos" if materia.group(0).startswith("ley") else "catastro"
        resto = seg
        for clave in sorted(municipios, key=len, reverse=True):  # 'san martin de bolanos' antes que 'bolanos'
            if re.search(rf"\b{re.escape(clave)}\b", resto):
                resto = resto.replace(clave, " ")
                hallados.append((decreto.group(1).upper(), clave, f"{tipo}-{ejercicio.group(1)}"))
    return hallados


def fuente_municipal(nombre: str, materia: str, ejercicio: str, **campos: Any) -> dict[str, Any]:
    titulo = {
        "ingresos": f"Ley de Ingresos del Municipio de {nombre}, Jalisco, para el ejercicio fiscal {ejercicio}",
        "catastro": f"Tablas de Valores Unitarios de Suelo y Construcción del Municipio de {nombre}, ejercicio {ejercicio}",
    }[materia]
    return {
        "id": f"mun-{slug(nombre)}-{materia}-{ejercicio}",
        "title": titulo,
        "scope": "jalisco",
        "authority": "Congreso del Estado de Jalisco",
        **campos,
        "topics": [materia, "municipio"],
        "enabled": True,
        "category": f"municipio-{slug(nombre)}",
        "pillars": PILARES[materia],
    }


def archivo_cambio(url: str, prev: dict[str, Any], timeout: int, max_retries: int) -> bool:
    """El mismo nombre de archivo puede traer contenido corregido: lo delatan ETag o Last-Modified."""
    code, hdrs, _ = sn.http_fetch(url, timeout=timeout, max_retries=max_retries, etag=prev.get("etag"), head_only=True)
    if code == 304:
        return False
    if code != 200:
        raise RuntimeError(f"HTTP {code} en {url}")
    actual = hdrs.get("etag") or hdrs.get("last-modified")
    return bool(actual) and actual != (prev.get("etag") or prev.get("last_modified"))


def revisar_texto(root: Path, src: dict[str, Any], meta: dict[str, Any], md_anterior: bytes | None) -> str | None:
    """Controles sobre lo recien descargado. Devuelve el motivo de rechazo o None."""
    md = (root / meta["md_path"]).read_bytes()
    if md_anterior and src["fetch_mode"] == "pdf" and len(md) * 2 < len(md_anterior):
        return f"el texto se redujo de {len(md_anterior)} a {len(md)} bytes"
    if src["fetch_mode"] != "pdf":
        return None
    if src.get("ocr"):
        paginas = md.decode("utf-8").split("<!-- page: ")[1:]
    else:
        with pymupdf.open(root / meta["pdf_path"]) as doc:
            paginas = [p.get_text() for p in doc]
    if sum(map(len, paginas)) < MIN_CARACTERES_PAGINA * len(paginas):
        return ESCANEADO
    m = INGRESOS_RE.match(clave_y_version(src["url"])[0])
    if m:
        inicio = norm(" ".join(paginas[:3]))
        if not re.search(rf"municipio de {re.escape(m.group(1))}\b", inicio) or m.group(2) not in inicio:
            return f"el contenido no corresponde a {m.group(1)}, ejercicio {m.group(2)}"
    return None


def update(
    root: Path,
    hoy: dt.date | None = None,
    check_only: bool = False,
    timeout: int = 30,
    max_retries: int = 3,
    desde: dt.date | None = None,
) -> dict[str, Any]:
    """Detecta versiones y ejercicios nuevos, descarga solo lo que cambio y descarta lo que no pase los controles."""
    hoy = hoy or dt.date.today()
    know = root / "knowledge"
    registro = sn.load_json(know / "municipios-jalisco.json", {})
    municipios = {norm(n): n for n in registro["municipios"]}
    municipios.update({norm(alias): n for alias, n in registro.get("alias", {}).items()})
    cfg = sn.load_json(know / "sources.json", {"schema_version": "1.0.0", "sources": []})
    manifest = sn.load_json(know / "manifest.json", {"sources": {}})
    metas = manifest.get("sources", {})
    estado = manifest.get("jalisco", {})
    fuentes: dict[str, dict[str, Any]] = {s["id"]: s for s in cfg["sources"]}
    originales = dict(fuentes)
    problemas: list[str] = []

    # 1. Congreso: ejercicios nuevos y versiones nuevas de lo ya registrado.
    vigentes = leer_listado(timeout, max_retries)
    con_ley: set[str] = set()
    for (ext, clave), url in vigentes.items():
        m = INGRESOS_RE.match(clave)
        if ext != "pdf" or not m or m.group(1) not in municipios:
            continue
        nueva = fuente_municipal(municipios[m.group(1)], "ingresos", m.group(2), fetch_mode="pdf", url=url)
        con_ley.add(municipios[m.group(1)])
        if fuentes.get(nueva["id"], {}).get("fetch_mode") != "pdf":  # nueva, o sustituye al texto por OCR
            fuentes[nueva["id"]] = nueva
    problemas += [f"{n}: sin ley de ingresos en el listado del Congreso" for n in registro["municipios"] if n not in con_ley]

    por_revisar: list[str] = []
    for sid, src in list(fuentes.items()):
        if not CONGRESO_RE.search(src["url"]) or not src.get("enabled", True):
            continue
        clave = clave_y_version(src["url"])[0]
        url = vigentes.get((src["url"].rsplit(".", 1)[-1].lower(), clave))
        if url is None:
            if not INGRESOS_RE.match(clave):  # una ley de ingresos sale del listado al llegar la del ano siguiente
                problemas.append(f"{sid}: ya no aparece en el listado del Congreso (posible abrogacion o cambio de nombre)")
        elif urllib.parse.unquote(url).lower() == urllib.parse.unquote(src["url"]).lower():
            if metas.get(sid, {}).get("sha256") and src["fetch_mode"] == "pdf":
                por_revisar.append(sid)
        elif src["fetch_mode"] == "manual":
            problemas.append(f"{sid}: hay version nueva y requiere conversion manual: {url}")
        else:
            fuentes[sid] = {**{k: v for k, v in src.items() if k != "ocr"}, "url": url}  # la version nueva puede traer texto

    corregidos: set[str] = set()
    with concurrent.futures.ThreadPoolExecutor(MAX_HILOS) as pool:
        tareas = {sid: pool.submit(archivo_cambio, fuentes[sid]["url"], metas[sid], timeout, max_retries) for sid in por_revisar}
    for sid, tarea in tareas.items():
        try:
            if tarea.result():
                corregidos.add(sid)
        except RuntimeError as exc:
            problemas.append(f"{sid}: {exc}")

    # 2. Periodico Oficial: tablas de valores, leyes aun sin texto en el Congreso y reformas.
    if desde is None:
        desde = dt.date.fromisoformat(registro["periodico_desde"])
        if estado.get("periodico_revisado_hasta"):
            revisado = dt.date.fromisoformat(estado["periodico_revisado_hasta"])
            desde = max(desde, revisado - dt.timedelta(days=DIAS_TRASLAPE))
    reformas = {(r["decreto"], r["source_id"]): r for r in estado.get("reformas_sin_consolidar", [])}
    for e in leer_periodico(desde, hoy, timeout, max_retries):
        enlace = EJEMPLAR_URL.format(id=e["id_newspaper"])
        for _, materia, clave, ejercicio in leer_decretos(e["description"]):
            if clave not in municipios:
                continue
            extra = {"ocr": True} if materia == "ingresos" else {}
            nueva = fuente_municipal(
                municipios[clave], materia, ejercicio,
                fetch_mode="periodico", url=enlace, fecha_publicacion=e["date_newspaper"], **extra,
            )
            actual = fuentes.get(nueva["id"])
            if not actual or (actual["fetch_mode"] == "periodico" and actual["fecha_publicacion"] <= e["date_newspaper"]):
                fuentes[nueva["id"]] = nueva
        for decreto, clave, sufijo in leer_reformas(e["description"], municipios):
            sid = f"mun-{slug(municipios[clave])}-{sufijo}"
            reformas[(decreto, sid)] = {
                "source_id": sid, "decreto": decreto, "fecha": e["date_newspaper"], "url": enlace,
            }

    cambiadas = corregidos | {
        sid for sid, src in fuentes.items()
        if src != originales.get(sid) or (not metas.get(sid, {}).get("sha256") and _es_automatica(src))  # nueva o de una corrida cortada
    }
    if check_only:
        return {"pendientes": sorted(cambiadas), "problemas": problemas}

    # 3. Descarga y controles, norma por norma: una corrida interrumpida conserva lo ya registrado.
    actualizadas: list[str] = []
    revisado_hasta = hoy.isoformat()
    registradas = dict(originales)
    try:
        for num, sid in enumerate(sorted(cambiadas), start=1):
            print(f"[{num}/{len(cambiadas)}] {sid}", file=sys.stderr, flush=True)
            src = fuentes[sid]
            respaldo = {p: p.read_bytes() for p in _archivos(know, src)}
            registradas[sid] = src
            sn.save_json(know / "sources.json", {**cfg, "sources": list(registradas.values())})
            r = sn.sync_sources(root, source_id=sid, timeout=timeout, max_retries=max_retries, reindex=False)["results"][0]
            manifest = sn.load_json(know / "manifest.json", {"sources": {}})
            if r["status"] == "unchanged":
                continue
            motivo = r.get("error") or r["status"]
            if r["status"] == "updated":
                motivo = revisar_texto(root, src, manifest["sources"][sid], respaldo.get(_ruta_md(know, src)))
                if motivo == ESCANEADO and not src.get("ocr"):
                    src = registradas[sid] = {**src, "ocr": True}
                    sn.save_json(know / "sources.json", {**cfg, "sources": list(registradas.values())})
                    r = sn.sync_sources(root, source_id=sid, force=True, timeout=timeout, max_retries=max_retries, reindex=False)["results"][0]
                    manifest = sn.load_json(know / "manifest.json", {"sources": {}})
                    motivo = r.get("error") or revisar_texto(root, src, manifest["sources"][sid], respaldo.get(_ruta_md(know, src)))
                if motivo is None:
                    actualizadas.append(sid)
                    continue
            problemas.append(f"{sid}: {motivo}")
            if src["fetch_mode"] == "periodico":  # la siguiente corrida vuelve a leer desde ese ejemplar
                revisado_hasta = min(revisado_hasta, src["fecha_publicacion"])
            print(f"  rechazada: {motivo}", file=sys.stderr, flush=True)
            for path in _archivos(know, src):
                path.unlink()
            for path, data in respaldo.items():
                path.write_bytes(data)
            for destino, previo in ((registradas, originales.get(sid)), (manifest["sources"], metas.get(sid))):
                if previo is None:
                    destino.pop(sid, None)
                else:
                    destino[sid] = previo
            sn.save_json(know / "sources.json", {**cfg, "sources": list(registradas.values())})
            sn.save_json(know / "manifest.json", manifest)
    finally:
        if cambiadas:
            sn.rebuild_fts_index(root, manifest)

    # 4. Constancia de la verificacion.
    pendientes = [r for r in reformas.values() if r["source_id"] in registradas and not _consolidada(r, registradas[r["source_id"]])]
    ultima = estado.get("ultima_verificacion")
    vencida = not ultima or (hoy - dt.date.fromisoformat(ultima)).days >= DIAS_REGISTRO
    if actualizadas or vencida or pendientes != estado.get("reformas_sin_consolidar", []):
        manifest["jalisco"] = {
            "ultima_verificacion": hoy.isoformat(),
            "periodico_revisado_hasta": revisado_hasta,
            "reformas_sin_consolidar": pendientes,
        }
        sn.save_json(know / "manifest.json", manifest)
    return {"actualizadas": sorted(actualizadas), "problemas": problemas, "reformas_sin_consolidar": pendientes}


def _ruta_md(know: Path, src: dict[str, Any]) -> Path:
    return know / "markdown" / src["scope"] / src["category"] / f"{src['id']}.md"


def _archivos(know: Path, src: dict[str, Any]) -> list[Path]:
    """Transcripcion, PDF y capturas de una norma que existen ahora en disco."""
    rel = Path(src["scope"]) / src["category"]
    rutas = [_ruta_md(know, src), know / "pdfs" / rel / f"{src['id']}.pdf", *(know / "images" / rel / src["id"]).glob("*")]
    return [p for p in rutas if p.exists()]


def _es_automatica(src: dict[str, Any]) -> bool:
    return src["fetch_mode"] == "periodico" or (src["fetch_mode"] == "pdf" and bool(CONGRESO_RE.search(src["url"])))


def _consolidada(reforma: dict[str, str], src: dict[str, Any]) -> bool:
    """Una reforma deja de estar pendiente cuando la version vigente es posterior a su publicacion."""
    version = clave_y_version(src["url"])[1]
    if version is None and src.get("fecha_publicacion"):
        version = dt.date.fromisoformat(src["fecha_publicacion"])
    return version is not None and version > dt.date.fromisoformat(reforma["fecha"])


def resumen_md(r: dict[str, Any]) -> str:
    """Resumen para el mensaje de commit y el aviso del flujo programado."""
    partes = []
    for titulo, items in (
        ("Normas actualizadas", r.get("actualizadas", [])),
        ("Requieren revision", r.get("problemas", [])),
        (
            "Reformas publicadas que el Congreso aun no consolida",
            [f"{x['source_id']}: decreto {x['decreto']} del {x['fecha']} {x['url']}" for x in r.get("reformas_sin_consolidar", [])],
        ),
    ):
        if items:
            partes += [f"## {titulo}", "", *(f"- {i}" for i in items), ""]
    return "\n".join(partes) or "Sin cambios en las fuentes oficiales.\n"


def main(argv: list[str] | None = None) -> int:
    """Codigos de salida: 0 al dia, 1 no se pudo verificar, 3 alguna norma requiere revision."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Actualiza leyes estatales y municipales de Jalisco desde fuentes oficiales.")
    parser.add_argument("--check-only", action="store_true", help="Lista lo que cambio sin escribir nada.")
    parser.add_argument(
        "--desde",
        type=dt.date.fromisoformat,
        help="Relee el Periodico Oficial desde esta fecha AAAA-MM-DD (usar al agregar un municipio).",
    )
    parser.add_argument("--timeout", type=int, default=30, help="Timeout por peticion HTTP en segundos.")
    parser.add_argument("--max-retries", type=int, default=3, help="Reintentos maximos por peticion.")
    parser.add_argument("--resumen", help="Archivo Markdown donde escribir el resumen.")
    parser.add_argument("--root", default=str(sn.REPO_ROOT), help="Raiz del repositorio.")
    args = parser.parse_args(argv)
    try:
        r = update(
            Path(args.root).resolve(),
            check_only=args.check_only,
            timeout=args.timeout,
            max_retries=args.max_retries,
            desde=args.desde,
        )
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
