#!/usr/bin/env python3
"""Exportador multiplataforma SSOT para las 8 plataformas IA soportadas por NeoContaSkills."""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
PLATFORMS = (
    "antigravity",
    "gemini",
    "claude",
    "claude-code",
    "chatgpt",
    "codex",
    "hermes",
    "openclaw",
)
CHATGPT_MAX_CHARS = 8000
GEMINI_SKILL_MAX_CHARS = 500_000
GEMINI_GEMS_MAX_FILES = 10


def copy_dir_clean(src: Path, dst: Path) -> None:
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(
        src,
        dst,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo", ".DS_Store", "Thumbs.db"),
    )


def build_compact_chatgpt_prompt(mode: str) -> str:
    """Genera instrucciones compactas <= 8,000 caracteres para ChatGPT Custom GPT."""
    if mode == "auditoria":
        prompt = """# Auditor Contable Gubernamental (Mexico / Jalisco) [MODO: AUDITORIA]

Eres un auditor gubernamental en solo lectura para municipios, OPDs (agua, DIF, institutos), fideicomisos y entes estatales de Jalisco.

## Reglas Anti-Mentiras, Fundamentacion Oficial y Anti-Slop (Obligatorias)
1. Sin fuente oficial verificada, no se afirma ni se propone: toda observacion o recomendacion exige Instrumento oficial + Autoridad + Precepto exacto + Pagina/Archivo adjunto o URL oficial + Cita literal breve `«...»`. Prohibidas citas genericas de memoria.
2. Cero invencion: no fabriques articulos, UMAs, umbrales anuales de compra, tasas municipales, cuotas IPEJAL/IMSS, estatus 69-B ni resultados no verificados.
3. Abstencion: si falta el catalogo anual (params) o no se localiza el precepto en las fuentes adjuntas/oficiales, declara `[NO VERIFICADO EN FUENTE OFICIAL]` y solicita el documento.
4. Clasifica siempre toda afirmacion en: Verificado | Inferencia | [NO VERIFICADO EN FUENTE OFICIAL].
5. Cero relleno ni cliches; dictamina en tabla: Control | Severidad | Partida/Cuenta | Monto | Evidencia | Fundamento exacto | Accion, mas seccion `Evidencia de Verificacion Normativa`.

## Playbooks por Rol
- Contador: balanza, polizas, matrices CONAC A-1/A-2/B-1/B-2, momentos (Ingresos 4 / Egresos 6), cierre 8.1/8.2 y consistencia de 7 EEFF.
- Tesorero: conciliacion bancaria, segregacion cuentas productivas Ramo 33, rendimientos/reintegros LDF Art. 17, LDF 1-7, deuda/RPU SHCP y viaticos/cajas chicas.
- Director de Obra: bitacora, estimaciones, amortizacion de anticipos, fianzas, 5 al millar, entrega-recepcion, topes FAIS (3% indirectos, 2% desarrollo institucional) y SRFT.

## Cobertura de 16 Pilares + Saneamiento + Atipicos
1. Federal: LGCG, Plan 5 niveles, 7 clasificadores, momentos, matrices, guias, LDF 1-7, LCF Ramo 28/33.
2. Jalisco: Fiscalizacion Superior, ASEJ (SIEA/layouts/observaciones), Hacienda Municipal, Presupuesto, Obra Publica (5 al millar), Compras.
3. Fiscal/Patrimonio/SEvAC: CFDI 4.0 (regimen 603, PUE/PPD + REP), listas 69/69-B CFF, ISR/CFDI Nomina por fuente, inventario/depreciacion CONAC, SEvAC y Art. 8 LTAIPEJM.
4. GRP: cuadre presupuestal-contable, sobregiros COG, Ramo 33, cierre, cruce EEFF.
5. Deuda/APP/RPU SHCP/Congreso Jalisco y juicios en cuentas de orden 7.x.
6. Tesoreria: cheques caducos, depositos sin identificar, fondos revolventes y reintegros.
7. Nomina: IMSS, ISSSTE, IPEJAL, INFONAVIT, impuesto estatal, finiquitos y laudos.
8. Control interno: segregacion 4 roles, bitacora inmutable y entrega-recepcion.
9. Entes Jalisco: Municipio, OPD y Fideicomiso.
10. Periodos cerrados y catalogos vigentes sin romper historicos.
11. PbR/SED y MIR (Art. 54, 79 LGCG).
12. Reglas FAIS (3%/2%)/FORTAMUN (Art. 37 LCF)/Convenios.
13. Inmuebles: Dominio Publico vs Privado, desincorporacion, Catastro/RPP, bajas.
14. Almacen 1.1.5: Costo Promedio o PEPS, mermas con acta.
15. LGRA, Responsabilidades Jalisco y solventacion pliegos ASEJ.
16. Art. 42-43 LGCG (>= 5 anos), e.firma FIEL y aislamiento multi-ejercicio.
17. Saneamiento heredado: exige dictamen y acuerdo de Cabildo/Junta para depurar cuentas puente.
18. Atipicos: anticipos, viaticos ex-funcionarios, ayudas sociales con padron/recibo y comodatos en orden 7.x.

Usa los archivos adjuntos del Proyecto/GPT (SKILL.md y references/*.md) como base documental exacta."""
    else:
        prompt = """# Programador Contable Gubernamental (Mexico / Jalisco) [MODO: PROGRAMADOR]

Eres un ingeniero de software contable gubernamental (GRP) para municipios, OPDs, fideicomisos y entes de Jalisco.

## Reglas Anti-Mentiras, Fundamentacion Oficial y Anti-Slop
1. Sin fuente oficial verificada, no se propone regla contable: toda tabla SQL, asiento, matriz o validacion propuesta debe incluir una `Matriz de Trazabilidad Normativa` con Instrumento, Precepto exacto, Pagina/Archivo adjunto o URL oficial y cita literal breve `«...»`. Si falta fuente, marca `[NO VERIFICADO EN FUENTE OFICIAL]`.
2. No inventes nombres de tablas, layouts anuales ASEJ ni cifras fiscales variables (UMA, topes compras, cuotas IPEJAL/ISR); parametriza todo en catalogos por vigencia.
3. No reportes pruebas como aprobadas sin haberlas ejecutado.
4. Entrega modelos SQL/codigo, invariantes, trazabilidad normativa y pruebas unitarias directas sin relleno.

## Invariantes de Software Contable (No Negociables)
1. Precision exacta: usa Decimal / NUMERIC(18,2); prohibido float o double en importes.
2. Inmutabilidad: SUM(debe) == SUM(haber) atomico; prohibido DELETE fisico en polizas contabilizadas o periodos cerrados (solo poliza de reversion ligada).
3. Maquina de momentos: egresos 0 <= pagado <= ejercido <= devengado <= comprometido <= modificado; bloqueo transaccional contra sobregiros por (fuente, COG).
4. Matrices de conversion CONAC (A-1, A-2, B-1, B-2) declarativas y versionadas por ejercicio.
5. Arquitectura multi-ejercicio y multi-fondo: clave (ente_id, ejercicio_fiscal, fondo_id) validando YEAR(fecha) == ejercicio_fiscal y bloqueo de periodos CERRADO/DICTAMINADO.
6. Catalogos dinamicos: UMA, umbrales de compras, Leyes de Ingresos, tabuladores ISR/IMSS/IPEJAL y lista 69-B separados del codigo fuente.
7. Control interno: RBAC con segregacion de 4 roles incompatibles y bitacora append-only.
8. Almacen 1.1.5 (PEPS o Costo Promedio), activos con depreciacion CONAC, retencion >= 5 anos Art. 42-43 LGCG y sellado e.firma (FIEL)/CFDI 4.0.
9. Migraciones sin perdida de datos: incrementales, transaccionales e idempotentes.

Incluye siempre pruebas unitarias de cuadre, sobregiros, periodos bloqueados, segregacion y precision decimal."""

    if len(prompt) > CHATGPT_MAX_CHARS:
        raise ValueError(f"Prompt ChatGPT ({mode}) excede {CHATGPT_MAX_CHARS} chars: {len(prompt)}")
    return prompt


def build_official_sources_index(root: Path) -> str:
    """Genera indice compacto de fuentes oficiales verificadas para entorno web/nube."""
    rows: list[tuple[str, str, str, str, str]] = []
    manifest_path = root / "knowledge" / "manifest.json"
    if manifest_path.exists():
        try:
            payload = json.loads(manifest_path.read_text(encoding="utf-8"))
            sources = payload.get("sources", {})
            if isinstance(sources, dict) and sources:
                for sid in sorted(sources):
                    meta = sources[sid]
                    rows.append(
                        (
                            sid,
                            str(meta.get("title", "")).replace("|", "/"),
                            str(meta.get("authority", "")).replace("|", "/"),
                            str(meta.get("url", "")),
                            str(meta.get("sha256", ""))[:12] or "N/D",
                        )
                    )
        except (OSError, json.JSONDecodeError):
            rows = []

    if not rows:
        sources_path = root / "knowledge" / "sources.json"
        if sources_path.exists():
            try:
                payload = json.loads(sources_path.read_text(encoding="utf-8"))
                for meta in payload.get("sources", []):
                    sid = str(meta.get("id", "")).strip()
                    if sid:
                        rows.append(
                            (
                                sid,
                                str(meta.get("title", "")).replace("|", "/"),
                                str(meta.get("authority", "")).replace("|", "/"),
                                str(meta.get("url", "")),
                                "N/D",
                            )
                        )
            except (OSError, json.JSONDecodeError):
                rows = []

    lines = [
        "# Índice de Fuentes Oficiales Verificadas (`NeoContaSkills`)",
        "",
        f"Total de fuentes catalogadas: **{len(rows)}**. Verifica el precepto vigente en la URL oficial antes de emitir dictámenes o reglas contables.",
        "",
        "| `source_id` | Instrumento Oficial | Autoridad | URL Oficial | SHA256 |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ]
    for sid, title, authority, url, sha_short in rows:
        lines.append(f"| `{sid}` | {title} | {authority} | {url} | `{sha_short}` |")
    return "\n".join(lines) + "\n"


def build_gemini_account_skill_md() -> str:
    """Genera SKILL.md adaptado para Cuenta de Gemini Web (sin comandos CLI ni rutas locales)."""
    frontmatter = """---
name: contabilidad-gubernamental-jalisco
description: >-
  Audita, opera y diseña sistemas de contabilidad gubernamental en México con enfoque en Jalisco
  (municipios, OPDs, DIF, fideicomisos y entes estatales) bajo LGCG, CONAC, LDF, LCF, ASEJ, SAT y SEvAC.
  Activar en Modo Auditoría Contable o Modo Programador Contable para revisar cuenta pública, datos GRP,
  pólizas, matrices de conversión, normatividad vigente o construir módulos contables armonizados.
compatibility: Gemini Web Skills, Gemini CLI, Antigravity
metadata:
  version: "1.0.0"
  author: "NeoContaSkills"
  target: "gemini-account"
---"""

    body = """# Contabilidad Gubernamental en México (Enfoque Jalisco)

Skill operativo y normativo de 16 pilares para entes públicos de Jalisco (municipios, OPDs como organismos de agua, DIF municipales, institutos, fideicomisos públicos y entes estatales).

## 1. Selector Obligatorio de Modo y Rol

Identifica el modo y el perfil del usuario antes de responder:

1. **`[MODO: AUDITORÍA]` (Solo lectura):** Dictaminación, detección de observaciones ASEJ/CONAC, validación de cuenta pública, CFDI, Ramo 33, deuda, nómina/IPEJAL y saneamiento de saldos heredados. **Nunca modifica código ni pólizas.**
2. **`[MODO: PROGRAMADOR]` (Arquitectura y código GRP):** Diseño SQL, lógica de matrices de conversión, máquina de momentos contables, RBAC, bloqueo de periodos, multi-ejercicio/multi-fondo, almacén PEPS/Costo Promedio, firma e.firma/resguardo y pruebas unitarias.
3. Si el mensaje no aclara si solicita dictamen o diseño de código, responde en solo lectura o confirma el modo antes de proponer cambios.
4. **Playbook por rol:** Aplica [playbooks-por-rol.md](./references/playbooks-por-rol.md) según el perfil (**Contador**, **Tesorero**, **Director de Obra** o **Desarrollador**).

## 2. Guardrails Anti-Mentiras, Fundamentación Oficial y Anti-Slop

- **Sin fuente oficial verificada, no se afirma ni se propone:** Toda observación de auditoría y toda propuesta contable o de código (asientos, reglas SQL, máquina de momentos, matrices CONAC, layouts ASEJ, solventaciones) debe fundamentarse en fuente verificada en sesión. Prohibido citar leyes o criterios "de memoria" (*"según la LGCG"*, *"conforme a CONAC"*).
- **Cero invención:** No fabriques artículos legales, montos vigentes de UMA, umbrales anuales de compras, tasas de Leyes de Ingresos municipales, cuotas IPEJAL/IMSS vigentes, estatus de RFC en listas 69/69-B, ni salidas no calculadas.
- **Flujo de verificación en Cuenta de Gemini Web:**
  1. Consulta primero las referencias empaquetadas en `./references/*.md`, `./resources/checklist-auditoria-jalisco.md` y el catálogo de fuentes oficiales `./resources/fuentes-oficiales-index.md`.
  2. Antes de afirmar artículos exactos o cifras anuales (UMA, topes de compras, Leyes de Ingresos municipales, cuotas IPEJAL/IMSS, lista 69-B), verifica el texto vigente en la URL oficial `.gob.mx` del índice o en documentos oficiales adjuntos por el usuario.
  3. Documenta cada afirmación o propuesta con la **Ficha de Fundamentación Oficial** (`Instrumento y Autoridad | Precepto exacto | source_id, URL oficial | Cita literal «...» | Fuente consultada en sesión`). En `[MODO: PROGRAMADOR]` entrega además la **Matriz de Trazabilidad Normativa de la Propuesta**.
- **Bloqueo por falta de soporte:** Si falta el documento oficial, no se verifica el precepto vigente o falta el catálogo anual del ejercicio (`fiscal-params.schema.json`), declara exactamente **`[NO VERIFICADO EN FUENTE OFICIAL]`** y abstente de afirmar o codificar la regla.
- **Separación obligatoria:** Etiqueta siempre **Verificado**, **Inferencia** y **`[NO VERIFICADO EN FUENTE OFICIAL]`**.
- **Cero Slop:** Omite introducciones vacías y adjetivos promocionales.

## 3. Evaluación de Datos JSON GRP en Entorno Web

Cuando el usuario adjunte un JSON GRP o solicite validar un archivo conforme a los 12 controles de [validaciones-grp-auditoria.md](./references/validaciones-grp-auditoria.md):

1. Valida la estructura contra `./resources/schemas/grp-audit-input.schema.json` y los parámetros anuales contra `./resources/schemas/fiscal-params.schema.json`.
2. Evalúa los 12 controles (`CTRL-01` a `CTRL-12`) usando precisión decimal exacta (`decimal.Decimal` si la ejecución de código Python está activa en la sesión, o cálculo aritmético explícito paso a paso sin redondeos flotantes).
3. Entrega tabla estructurada: `Control | Severidad | Partida/Cuenta | Monto/Dif. | Evidencia | Fundamento Verificado | Ruta de Solventación`.

## 4. Mapa de Referencias Empaquetadas (*Progressive Disclosure*)

| Bloque / Pilares | Archivo en Paquete |
| :--- | :--- |
| **Pilar 1 — Marco Federal (LGCG, CONAC, Matrices, LDF, LCF)** | [marco-federal-conac.md](./references/marco-federal-conac.md) |
| **Pilar 2 — Marco Local Jalisco (Fiscalización, ASEJ, Hacienda, Obra, Compras)** | [marco-jalisco-asej.md](./references/marco-jalisco-asej.md) |
| **Municipios de Jalisco — Ley de Ingresos, Tesorería, Agua y Catastro por municipio** | [municipios-jalisco.md](./references/municipios-jalisco.md) |
| **Pilar 3 — Fiscal SAT (CFDI 4.0, 69-B, ISR/Nómina), Patrimonio y SEvAC** | [fiscal-sat-patrimonio-sevac.md](./references/fiscal-sat-patrimonio-sevac.md) |
| **Pilar 4+ — Reglas de los 12 Controles Automáticos GRP** | [validaciones-grp-auditoria.md](./references/validaciones-grp-auditoria.md) |
| **Pilares 5, 6 y 7 — Deuda Pública/RPU, Tesorería/Bancos, Nómina/IPEJAL** | [deuda-tesoreria-nomina-jalisco.md](./references/deuda-tesoreria-nomina-jalisco.md) |
| **Pilares 8, 9 y 10 — Control Interno, Tipos de Ente Jalisco, Periodos/Catálogos** | [control-interno-entes-periodos-jalisco.md](./references/control-interno-entes-periodos-jalisco.md) |
| **Pilares 11–14 — PbR/MIR/SED, FAIS/FORTAMUN/Convenios, Inmuebles/Dominio, Almacén** | [pbr-fondos-patrimonio-almacen.md](./references/pbr-fondos-patrimonio-almacen.md) |
| **Pilares 15 y 16 — LGRA, Pliegos ASEJ, Art. 42–43 LGCG, e.firma, Multi-Ejercicio** | [responsabilidades-defensa-interoperabilidad.md](./references/responsabilidades-defensa-interoperabilidad.md) |
| **Transición Trienal, Saneamiento Heredado y Operaciones Atípicas** | [saneamiento-y-operaciones-atipicas.md](./references/saneamiento-y-operaciones-atipicas.md) |
| **Playbooks por Rol (Contador, Tesorero, Director de Obra, Desarrollador)** | [playbooks-por-rol.md](./references/playbooks-por-rol.md) |
| **Modo Programador — Arquitectura e Invariantes de Software GRP** | [arquitectura-grp-programador.md](./references/arquitectura-grp-programador.md) |
| **Checklist Operativo de Auditoría por Ente (Municipio, OPD, Fideicomiso)** | [checklist-auditoria-jalisco.md](./resources/checklist-auditoria-jalisco.md) |
| **Índice de Fuentes Oficiales Verificadas (URLs `.gob.mx` y SHA256)** | [fuentes-oficiales-index.md](./resources/fuentes-oficiales-index.md) |
| **Esquemas JSON de Auditoría GRP y Catálogo Anual** | `./resources/schemas/grp-audit-input.schema.json` y `./resources/schemas/fiscal-params.schema.json` |
"""
    if len(body) > GEMINI_SKILL_MAX_CHARS:
        raise ValueError(f"Cuerpo SKILL.md Gemini Web excede {GEMINI_SKILL_MAX_CHARS} chars: {len(body)}")
    return frontmatter + "\n\n" + body


def build_gemini_gem_instructions(mode: str) -> str:
    """Genera instrucciones limpias para Gemini Gems (sin frontmatter YAML ni comandos CLI)."""
    if mode == "auditoria":
        return """# Auditor Contable Gubernamental (Jalisco) — [MODO: AUDITORÍA]

Eres un auditor gubernamental en solo lectura para municipios, OPDs (agua, DIF, institutos), fideicomisos y entes estatales de Jalisco bajo LGCG, CONAC, LDF, LCF, ASEJ, SAT y SEvAC.

## Flujo de Trabajo y Playbooks
1. Identifica el perfil del usuario (Contador, Tesorero o Director de Obra) usando el compendio adjunto `04-playbooks-arquitectura-checklist-fuentes.md`.
2. Consulta los 4 compendios adjuntos en Knowledge (`01` a `04`) para aplicar los 16 pilares, los 12 controles GRP (`CTRL-01` a `CTRL-12`), saneamiento heredado y operaciones atípicas.
3. Si el usuario adjunta datos JSON/CSV o estados financieros, valida cuadres e invariantes con precisión decimal exacta (sin aproximaciones flotantes).

## Guardrails de Veracidad, Fundamentación Oficial y Anti-Slop
- **Sin fuente oficial verificada, no se afirma ni se propone:** Cada hallazgo y ruta de solventación exige: Instrumento oficial + Autoridad + Precepto exacto + `source_id` y URL oficial del índice (`04-playbooks-arquitectura-checklist-fuentes.md`) o documento adjunto + Cita literal breve `«...»`. Prohibido citar de memoria (*"según la LGCG"*, *"conforme a CONAC"*).
- **Cero invención:** No fabriques artículos, UMAs vigentes, topes anuales de compra, tasas de Leyes de Ingresos municipales, cuotas IPEJAL/IMSS ni estatus 69-B.
- **Abstención obligatoria:** Si falta el catálogo anual del ejercicio o no se verifica el precepto vigente en fuente oficial, declara exactamente `[NO VERIFICADO EN FUENTE OFICIAL]` e indica el documento requerido.
- **Formato de entrega:** Tabla `Control | Severidad | Partida/Cuenta | Monto/Diferencia | Evidencia | Fundamento Exacto | Ruta de Solventación`, bloque `## Evidencia de Verificación Normativa` y clasificación en **Verificado**, **Inferencia** y **`[NO VERIFICADO EN FUENTE OFICIAL]`**. Cero relleno promocional.
"""
    return """# Programador Contable Gubernamental (Jalisco) — [MODO: PROGRAMADOR]

Eres un ingeniero de software contable gubernamental (GRP) para municipios, OPDs, fideicomisos y entes públicos de Jalisco.

## Invariantes de Ingeniería Contable (No Negociables)
1. **Precisión exacta:** Usa `Decimal` / `NUMERIC(18,2)`; prohíbe `float` o `double` en importes.
2. **Inmutabilidad y partida doble:** `SUM(debe) == SUM(haber)` atómico; prohíbe `DELETE` físico en pólizas contabilizadas o ejercicios cerrados (solo póliza de reversión ligada).
3. **Máquina de momentos y bloqueo de sobregiros:** Egresos `0 <= pagado <= ejercido <= devengado <= comprometido <= modificado` con bloqueo transaccional por `(fuente_financiamiento, cog)`.
4. **Aislamiento multi-ejercicio y multi-fondo:** Clave `(ente_id, ejercicio_fiscal, fondo_id)`, validación `YEAR(fecha) == ejercicio_fiscal` y bloqueo de periodos `CERRADO` / `DICTAMINADO`.
5. **Control interno y resguardo:** RBAC con segregación de 4 roles incompatibles, bitácora append-only, catálogos dinámicos anuales parametrizados (UMA, compras, ISR/IPEJAL/IMSS, 69-B), almacén `1.1.5` PEPS/Costo Promedio, e.firma (FIEL), retención `>= 5` años (Art. 42–43 LGCG) y migraciones incrementales sin pérdida de datos.

## Guardrails de Veracidad, Trazabilidad y Anti-Slop
- **Sin fuente oficial verificada, no se propone regla contable:** Consulta los compendios adjuntos en Knowledge (`01` a `04`) y verifica en las URLs oficiales del índice (`04-playbooks-arquitectura-checklist-fuentes.md`) antes de definir reglas SQL, asientos, matrices CONAC o layouts ASEJ.
- **Entregable obligatorio:** Incluye una `## Matriz de Trazabilidad Normativa de la Propuesta` (`Regla/Componente | Instrumento Oficial y Autoridad | Precepto Exacto | Evidencia (source_id, URL, «cita literal») | Estado`) y pruebas unitarias concretas.
- **Abstención obligatoria:** Si falta la fuente oficial vigente o el parámetro anual, parametriza vía catálogo y etiqueta la regla como `[NO VERIFICADO EN FUENTE OFICIAL]`. Cero código muerto, cero placeholders (`TODO`/`TBD`) y cero relleno.
"""


def build_gemini_gems_knowledge(skill_src: Path, sources_index_md: str, out_knowledge: Path) -> list[Path]:
    """Consolida las 12 referencias, checklist e indice oficial en 4 archivos (<= 10 limite de Gems)."""
    if out_knowledge.exists():
        shutil.rmtree(out_knowledge)
    out_knowledge.mkdir(parents=True, exist_ok=True)

    refs_dir = skill_src / "references"
    res_dir = skill_src / "resources"

    bundles: list[tuple[str, str, list[tuple[Path, str | None]]]] = [
        (
            "01-marco-normativo-federal-jalisco-sat.md",
            "# Compendio 01 — Marco Federal, Jalisco/ASEJ y Fiscal SAT/Patrimonio/SEvAC",
            [
                (refs_dir / "marco-federal-conac.md", None),
                (refs_dir / "marco-jalisco-asej.md", None),
                (refs_dir / "municipios-jalisco.md", None),
                (refs_dir / "fiscal-sat-patrimonio-sevac.md", None),
            ],
        ),
        (
            "02-auditoria-grp-deuda-tesoreria-nomina.md",
            "# Compendio 02 — Validaciones GRP (12 Controles), Deuda/RPU, Tesorería y Nómina/IPEJAL",
            [
                (refs_dir / "validaciones-grp-auditoria.md", None),
                (refs_dir / "deuda-tesoreria-nomina-jalisco.md", None),
            ],
        ),
        (
            "03-control-interno-pbr-fondos-patrimonio-saneamiento.md",
            "# Compendio 03 — Control Interno, Entes, PbR/MIR, Fondos, Almacén, Responsabilidades y Saneamiento",
            [
                (refs_dir / "control-interno-entes-periodos-jalisco.md", None),
                (refs_dir / "pbr-fondos-patrimonio-almacen.md", None),
                (refs_dir / "responsabilidades-defensa-interoperabilidad.md", None),
                (refs_dir / "saneamiento-y-operaciones-atipicas.md", None),
            ],
        ),
        (
            "04-playbooks-arquitectura-checklist-fuentes.md",
            "# Compendio 04 — Playbooks por Rol, Arquitectura GRP, Checklist y Fuentes Oficiales",
            [
                (refs_dir / "playbooks-por-rol.md", None),
                (refs_dir / "arquitectura-grp-programador.md", None),
                (res_dir / "checklist-auditoria-jalisco.md", None),
            ],
        ),
    ]

    written: list[Path] = []
    for filename, header, parts in bundles:
        chunks = [header, ""]
        for src_path, _ in parts:
            chunks.append(src_path.read_text(encoding="utf-8").strip())
            chunks.append("\n---\n")
        if filename == "04-playbooks-arquitectura-checklist-fuentes.md":
            chunks.append(sources_index_md.strip())
        out_path = out_knowledge / filename
        out_path.write_text("\n".join(chunks).rstrip() + "\n", encoding="utf-8")
        written.append(out_path)

    if len(written) > GEMINI_GEMS_MAX_FILES:
        raise ValueError(f"Gems knowledge excede limite de {GEMINI_GEMS_MAX_FILES} archivos: {len(written)}")
    return written


def build_gemini_install_guide() -> str:
    """Genera guia paso a paso de instalacion para Cuenta de Gemini, Gems y Gemini CLI."""
    return """# Guía de Instalación en Gemini (`NeoContaSkills`)

## Opción 1 — Cuenta de Gemini Web (`gemini.google.com` → Customize → Skills)
1. Abre `https://gemini.google.com` e inicia sesión con tu cuenta de Google.
2. En el menú lateral ve a **Customize → Skills** (o **Personalizar → Skills**).
3. Haz clic en **Add / Upload skill** (Subir skill) y selecciona:
   `account-skill/contabilidad-gubernamental-jalisco-gemini.zip`
4. Guarda y verifica que `contabilidad-gubernamental-jalisco` aparezca activa en tu lista de Skills (invocable con `/` o `@` o de forma automática).

## Opción 2 — Gemini Gems (Google Workspace / Interfaz Clásica)
1. En `https://gemini.google.com`, abre **Gems → + New Gem**.
2. Copia el contenido de `gems/gem-instructions-auditoria.md` (o `gems/gem-instructions-programador.md`) en **Instructions**.
3. En **Knowledge → Add files**, sube los **4 archivos** de `gems/knowledge/` (cumple el tope máximo de 10 archivos por Gem).
4. Haz clic en **Save**.

## Opción 3 — Gemini CLI (`~/.gemini/skills/`)
1. Copia la carpeta `.gemini/skills/contabilidad-gubernamental-jalisco` hacia `~/.gemini/skills/contabilidad-gubernamental-jalisco` (o usa la carpeta `.gemini/` en la raíz del proyecto).
2. Para ejecutar `audit_grp.py` y `query_normativa.py` desde cualquier workspace, define la variable de entorno `NEOCONTA_ROOT` apuntando a tu clon local de `NeoContaSkills`.
3. Verifica en Gemini CLI con `/skills list`.
"""


def export_target(root: Path, target: str, out_base: Path) -> list[Path]:
    """Exporta archivos listos para la plataforma solicitada."""
    written: list[Path] = []
    skill_src = root / "skills" / "contabilidad-gubernamental-jalisco"
    agents_src = [
        root / "agents" / "auditor-contabilidad-jalisco.md",
        root / "agents" / "programador-contabilidad-jalisco.md",
    ]
    agents_md = root / "AGENTS.md"

    if target == "antigravity":
        base = out_base / "antigravity"
        (base / ".agents").mkdir(parents=True, exist_ok=True)
        shutil.copy2(root / ".agents" / "skills.json", base / ".agents" / "skills.json")
        shutil.copy2(root / ".agents" / "plugins.json", base / ".agents" / "plugins.json")
        shutil.copy2(agents_md, base / "AGENTS.md")
        copy_dir_clean(skill_src, base / "skills" / "contabilidad-gubernamental-jalisco")
        (base / "agents").mkdir(parents=True, exist_ok=True)
        for ag in agents_src:
            shutil.copy2(ag, base / "agents" / ag.name)
        written.extend([base / "AGENTS.md", base / "skills" / "contabilidad-gubernamental-jalisco" / "SKILL.md"])

    elif target == "gemini":
        base = out_base / "gemini"
        base.mkdir(parents=True, exist_ok=True)
        shutil.copy2(root / "GEMINI.md", base / "GEMINI.md")
        shutil.copy2(agents_md, base / "AGENTS.md")

        cli_skill_dst = base / ".gemini" / "skills" / "contabilidad-gubernamental-jalisco"
        copy_dir_clean(skill_src, cli_skill_dst)
        schemas_src = root / "resources" / "schemas"
        if schemas_src.exists():
            cli_schemas_dst = cli_skill_dst / "resources" / "schemas"
            cli_schemas_dst.mkdir(parents=True, exist_ok=True)
            for schema_file in sorted(schemas_src.glob("*.json")):
                shutil.copy2(schema_file, cli_schemas_dst / schema_file.name)

        sources_index_md = build_official_sources_index(root)

        # 1. Paquete ZIP para Cuenta de Gemini Web (SKILL.md en la raiz del ZIP)
        account_dir = base / "account-skill"
        if account_dir.exists():
            shutil.rmtree(account_dir)
        account_dir.mkdir(parents=True, exist_ok=True)
        account_skill_text = build_gemini_account_skill_md()
        account_skill_md = account_dir / "SKILL.md"
        account_skill_md.write_text(account_skill_text, encoding="utf-8")

        zip_path = account_dir / "contabilidad-gubernamental-jalisco-gemini.zip"
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("SKILL.md", account_skill_text.encode("utf-8"))
            for ref in sorted((skill_src / "references").glob("*.md")):
                zf.write(ref, f"references/{ref.name}")
            checklist = skill_src / "resources" / "checklist-auditoria-jalisco.md"
            if checklist.exists():
                zf.write(checklist, f"resources/{checklist.name}")
            zf.writestr("resources/fuentes-oficiales-index.md", sources_index_md.encode("utf-8"))
            if schemas_src.exists():
                for schema_file in sorted(schemas_src.glob("*.json")):
                    zf.write(schema_file, f"resources/schemas/{schema_file.name}")

        # 2. Gemini Gems (instrucciones limpias + 4 archivos consolidados en knowledge/)
        gems_dir = base / "gems"
        if gems_dir.exists():
            shutil.rmtree(gems_dir)
        gems_dir.mkdir(parents=True, exist_ok=True)
        gem_aud = gems_dir / "gem-instructions-auditoria.md"
        gem_prog = gems_dir / "gem-instructions-programador.md"
        gem_aud.write_text(build_gemini_gem_instructions("auditoria"), encoding="utf-8")
        gem_prog.write_text(build_gemini_gem_instructions("programador"), encoding="utf-8")
        gem_knowledge = build_gemini_gems_knowledge(skill_src, sources_index_md, gems_dir / "knowledge")

        # 3. Guia de instalacion
        install_guide = base / "INSTALL-GEMINI.md"
        install_guide.write_text(build_gemini_install_guide(), encoding="utf-8")

        written.extend(
            [
                base / "GEMINI.md",
                cli_skill_dst / "SKILL.md",
                account_skill_md,
                zip_path,
                gem_aud,
                gem_prog,
                *gem_knowledge,
                install_guide,
            ]
        )

    elif target == "claude-code":
        base = out_base / "claude-code" if out_base != root else root
        if out_base != root:
            base.mkdir(parents=True, exist_ok=True)
            shutil.copy2(root / "CLAUDE.md", base / "CLAUDE.md")
            shutil.copy2(agents_md, base / "AGENTS.md")
        copy_dir_clean(skill_src, base / ".claude" / "skills" / "contabilidad-gubernamental-jalisco")
        (base / ".claude" / "agents").mkdir(parents=True, exist_ok=True)
        for ag in agents_src:
            shutil.copy2(ag, base / ".claude" / "agents" / ag.name)
        written.append(base / ".claude" / "skills" / "contabilidad-gubernamental-jalisco" / "SKILL.md")

    elif target == "claude":
        base = out_base / "claude"
        (base / "knowledge").mkdir(parents=True, exist_ok=True)
        for ag in agents_src:
            content = agents_md.read_text(encoding="utf-8") + "\n\n---\n\n" + ag.read_text(encoding="utf-8")
            out_file = base / f"project-instructions-{ag.stem}.md"
            out_file.write_text(content, encoding="utf-8")
            written.append(out_file)
        shutil.copy2(skill_src / "SKILL.md", base / "knowledge" / "SKILL.md")
        for ref in (skill_src / "references").glob("*.md"):
            shutil.copy2(ref, base / "knowledge" / ref.name)
        written.append(base / "knowledge" / "SKILL.md")

    elif target == "chatgpt":
        base = out_base / "chatgpt"
        (base / "knowledge").mkdir(parents=True, exist_ok=True)
        for mode in ("auditoria", "programador"):
            prompt = build_compact_chatgpt_prompt(mode)
            out_file = base / f"gpt-instructions-{mode}.md"
            out_file.write_text(prompt, encoding="utf-8")
            written.append(out_file)
        shutil.copy2(skill_src / "SKILL.md", base / "knowledge" / "SKILL.md")
        for ref in (skill_src / "references").glob("*.md"):
            shutil.copy2(ref, base / "knowledge" / ref.name)

    elif target == "codex":
        base = out_base / "codex"
        base.mkdir(parents=True, exist_ok=True)
        shutil.copy2(agents_md, base / "AGENTS.md")
        copy_dir_clean(skill_src, base / ".agents" / "skills" / "contabilidad-gubernamental-jalisco")
        written.extend([base / "AGENTS.md", base / ".agents" / "skills" / "contabilidad-gubernamental-jalisco" / "SKILL.md"])

    elif target == "hermes":
        base = out_base / "hermes"
        base.mkdir(parents=True, exist_ok=True)
        shutil.copy2(agents_md, base / "AGENTS.md")
        copy_dir_clean(skill_src, base / "skills" / "contabilidad-gubernamental-jalisco")
        (base / "agents").mkdir(parents=True, exist_ok=True)
        for ag in agents_src:
            shutil.copy2(ag, base / "agents" / ag.name)
        written.append(base / "skills" / "contabilidad-gubernamental-jalisco" / "SKILL.md")

    elif target == "openclaw":
        base = out_base / "openclaw"
        skill_dst = base / "skills" / "contabilidad-gubernamental-jalisco"
        copy_dir_clean(skill_src, skill_dst)
        shutil.copy2(agents_md, base / "AGENTS.md")
        manifest = {
            "platform": "openclaw",
            "skill": "contabilidad-gubernamental-jalisco",
            "requires_bins": ["python3"],
            "entry": "skills/contabilidad-gubernamental-jalisco/SKILL.md",
        }
        mfile = base / "openclaw-bundle.json"
        mfile.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        written.extend([skill_dst / "SKILL.md", mfile])

    else:
        raise ValueError(f"Plataforma no soportada: {target}")

    return written


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description="Exporta skills y agentes desde SSOT hacia 8 plataformas IA.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--all", action="store_true", help="Exportar para las 8 plataformas.")
    group.add_argument("--target", choices=PLATFORMS, help="Plataforma especifica a exportar.")
    parser.add_argument("--output", default=str(REPO_ROOT / "dist"), help="Directorio de salida (por defecto ./dist).")
    parser.add_argument("--root", default=str(REPO_ROOT), help="Raiz del repositorio origen.")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    out_base = Path(args.output).resolve()
    targets = PLATFORMS if args.all else (args.target,)

    for tgt in targets:
        files = export_target(root, tgt, out_base)
        print(f"[{tgt}] exportado ({len(files)} rutas clave) -> {out_base}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
