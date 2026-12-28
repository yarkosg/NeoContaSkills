# Municipios de Jalisco — Leyes de Ingresos, Tesorería, Agua y Catastro

**Cobertura: 125 municipios.** 108 tienen al menos una norma localizada en fuentes oficiales (1,071 normas de 32 tipos). Si una norma no aparece en la matriz [COBERTURA-MUNICIPAL.md](../../../knowledge/COBERTURA-MUNICIPAL.md), declara `[NO VERIFICADO EN FUENTE OFICIAL]`: no se localizó, y eso no prueba que no exista. Los 17 sin norma localizada son Atenguillo, Chiquilistlán, Cuautla, Guachinango, Hostotipaquillo, Jilotlán de los Dolores, Juchitlán, La Barca, La Huerta, Mezquitic, Santa María de los Ángeles, Tapalpa, Teocuitatlán de Corona, Teuchitlán, Tolimán, Tonila y Tuxcacuesco; el motivo de cada uno está en la matriz.

## 1. Regla de Contención por Municipio

1. Identifica **municipio** y **ejercicio fiscal** antes de responder. Si falta alguno, pregúntalo.
2. Consulta solo la categoría de ese municipio (`municipio-<slug>`). Cada una contiene únicamente sus normas, dentro del ámbito `jalisco`.
3. Prohibido trasladar una tasa, cuota, tarifa o artículo de un municipio a otro, o de un ejercicio a otro. La numeración de artículos cambia entre leyes: el predial, el agua o el catastro no están en el mismo artículo en dos municipios.
4. Si el municipio no está en la tabla, declara **`[NO VERIFICADO EN FUENTE OFICIAL]`** y remite al Congreso del Estado de Jalisco. *Bolaños* y *San Martín de Bolaños* son municipios distintos.

| Municipio | Categoría | Quién fija o cobra el agua, según su Ley de Ingresos 2026 |
| :--- | :--- | :--- |
| Bolaños | `municipio-bolanos` | Tarifas en su propia ley |
| Cañadas de Obregón | `municipio-canadas-de-obregon` | Tarifas en su propia ley |
| El Salto | `municipio-el-salto` | Tarifas en su propia ley (SIMAPES); los predios incorporados al SIAPA pagan su resolutivo tarifario (art. 86) |
| Gómez Farías | `municipio-gomez-farias` | Tarifas en su propia ley |
| Guadalajara | `municipio-guadalajara` | SIAPA; su resolutivo tarifario está dentro de la ley |
| Huejúcar | `municipio-huejucar` | Tarifas en su propia ley |
| San Martín de Bolaños | `municipio-san-martin-de-bolanos` | Tarifas en su propia ley |
| San Pedro Tlaquepaque | `municipio-san-pedro-tlaquepaque` | SIAPA y tarifas municipales; ambos dentro de la ley |
| Santa María de los Ángeles | `municipio-santa-maria-de-los-angeles` | Tarifas en su propia ley |
| Tlajomulco de Zúñiga | `municipio-tlajomulco-de-zuniga` | Tarifas en su propia ley; los predios incorporados al SIAPA pagan su resolutivo tarifario (art. 119) |
| Tonalá | `municipio-tonala` | Tarifas en su propia ley; el SIAPA también opera en el municipio |
| Totatiche | `municipio-totatiche` | Tarifas en su propia ley |
| Villa Guerrero | `municipio-villa-guerrero` | Tarifas en su propia ley |
| Zapopan | `municipio-zapopan` | Tarifas en su propia ley; los predios incorporados al SIAPA pagan su resolutivo tarifario (art. 90 Bis) |
| Zapotlanejo | `municipio-zapotlanejo` | Tarifas en su propia ley; el organismo se rige por `mun-zapotlanejo-sistema-agua` |

Los artículos citados son de la versión 2026 consultada el 21/12/2026. Confírmalos con la consulta antes de citarlos.

## 2. Qué Norma Aplica a Cada Materia

| Materia | Norma del municipio | Norma estatal común (`03-leyes-estatales-jalisco`) |
| :--- | :--- | :--- |
| **Ingresos** (predial, transmisiones, licencias, derechos, productos, aprovechamientos) | `mun-<slug>-ingresos-<año>` | `jal-ley-hacienda-municipal` |
| **Tesorería** (facultades, recaudación, cobro coactivo, manejo de fondos) | Disposiciones de recaudación de su Ley de Ingresos | `jal-ley-gobierno-admin-municipal` (art. 67, competencia del Tesorero o Encargado de la Hacienda Municipal), `jal-ley-hacienda-municipal`, `jal-ley-presupuesto-contabilidad-gasto` |
| **Agua** | Sección de agua de su Ley de Ingresos | `jal-ley-agua`, `jal-reglamento-agua`, `jal-ley-siapa`, `jal-reglamento-comision-tarifaria-siapa` |
| **Catastro** | `mun-<slug>-catastro-<año>` (tablas de valores) y los servicios de catastro de su Ley de Ingresos | `jal-ley-catastro`, `jal-reglamento-catastro` |

El listado del Congreso del Estado no contiene una "ley de tesorería" municipal. Los reglamentos internos de cada ayuntamiento no están en el banco: se consultan en su gaceta municipal.

## 3. Ejercicio sin Ley o sin Tablas Publicadas

- **Ley de ingresos:** la Ley de Hacienda Municipal (art. 15) prevé qué rige cuando no se aprueba la del ejercicio.
- **Tablas de valores:** la misma ley (art. 94, fracción XII) prevé qué rige cuando no se publican las del ejercicio.

Son los únicos supuestos en que se usa una norma de otro ejercicio. Extrae el texto del artículo, comprueba en el Periódico Oficial que la norma nueva no se haya publicado y dilo en la respuesta.

## 4. Consulta

```bash
# Qué normas hay de un municipio, con ejercicio y URL oficial
python scripts/query_normativa.py --list --category municipio-zapopan

# Buscar dentro de ese municipio
python scripts/query_normativa.py "tarifa agua potable cuota fija" --category municipio-totatiche

# Artículo exacto
python scripts/query_normativa.py --source mun-zapopan-ingresos-2026 --article "90 bis" --full
```

Marcas que cambian cómo se responde:

| Marca | Significado | Qué hacer |
| :--- | :--- | :--- |
| `[OCR: CONFIRMAR CIFRA EN LA IMAGEN OFICIAL]` | Ley publicada en el Periódico Oficial como imagen; el Congreso aún no sube el texto | Ningún importe se etiqueta **Verificado** hasta cotejarlo en el PDF oficial enlazado. |
| `[VALORES NO TRANSCRITOS: LEER EN LA IMAGEN OFICIAL]` | Tabla de valores catastrales escaneada | Entrega decreto, fecha, sección y enlace. No des valores por metro cuadrado. |
| `AVISO DE VIGENCIA` | Hay una reforma sin consolidar o la última verificación es antigua | Inclúyelo en la respuesta y consulta el decreto enlazado. |

## 5. Actualización desde las Fuentes Oficiales

```bash
python scripts/update_jalisco.py --check-only   # qué cambió, sin escribir
python scripts/update_jalisco.py                # descarga, controla y registra
```

El flujo `.github/workflows/actualizar-normativa.yml` ejecuta lo mismo cada lunes, y a diario del 1 de diciembre al 10 de febrero. Compara cada norma con el listado del Congreso del Estado y revisa el Periódico Oficial día por día. Una descarga que no pase los controles (PDF real, municipio, ejercicio y extensión) se descarta y se conserva la versión anterior.

Para agregar un municipio: escribe su nombre oficial en `knowledge/municipios-jalisco.json`, ejecuta `python scripts/update_jalisco.py --desde 2025-12-01` y añade su fila a la tabla de esta referencia.
