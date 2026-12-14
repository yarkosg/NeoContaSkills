#!/usr/bin/env python3
"""Exportador multiplataforma SSOT para las 8 plataformas IA soportadas por NeoContaSkills."""

from __future__ import annotations

import argparse
import json
import shutil
import sys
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


def copy_dir_clean(src: Path, dst: Path) -> None:
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)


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
        copy_dir_clean(skill_src, base / ".gemini" / "skills" / "contabilidad-gubernamental-jalisco")
        gems_dir = base / "gems"
        gems_dir.mkdir(parents=True, exist_ok=True)
        for ag in agents_src:
            shutil.copy2(ag, gems_dir / ag.name)
        written.extend([base / "GEMINI.md", base / ".gemini" / "skills" / "contabilidad-gubernamental-jalisco" / "SKILL.md"])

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
