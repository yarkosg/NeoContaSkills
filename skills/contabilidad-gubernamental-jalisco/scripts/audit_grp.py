#!/usr/bin/env python3
"""Motor determinista de auditoria GRP para Contabilidad Gubernamental (Jalisco / CONAC).

Ejecuta 12 controles logicos, financieros, fiscales y de control interno usando
aritmetica exacta decimal.Decimal (sin errores de coma flotante).
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from collections import defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

ZERO = Decimal("0.00")
TOLERANCE = Decimal("0.00")

CONTROL_OFFICIAL_SOURCES: dict[str, tuple[str, ...]] = {
    "CTRL-01": ("lgcg", "conac-nor-01-04-002", "conac-nor-01-04-003", "conac-nor-01-07-001"),
    "CTRL-02": ("lgcg", "ldfefm", "asej-presupuesto-municipal-base-gestion-financiera-asej"),
    "CTRL-03": ("lcf", "ldfefm"),
    "CTRL-04": ("lgcg", "conac-nor-01-05-001", "conac-nor-01-06-002"),
    "CTRL-05": ("lgcg", "conac-nor-01-08-010", "conac-nor-01-07-001"),
    "CTRL-06": ("lgcg", "conac-nor-01-06-001", "asej-calendario-obligaciones-estados-informes-asej"),
    "CTRL-07": ("ldfefm", "lgcg", "conac-cldf-01-01-001", "conac-nor-01-08-011"),
    "CTRL-08": ("lgcg", "lgra", "conac-nor-01-13-002"),
    "CTRL-09": ("lgcg", "conac-nor-01-03-001", "asej-calendario-obligaciones-estados-informes-asej"),
    "CTRL-10": ("lcf", "ldfefm", "bienestar-fais"),
    "CTRL-11": ("lgcg", "conac-nor-01-05-001", "conac-nor-01-13-004", "conac-nor-01-12-002"),
    "CTRL-12": ("cff", "lgcg", "lgra", "conac-nor-01-08-008", "asej-lineamientos-entrega-recepcion-asej"),
}

CONTROL_EXTERNAL_NOTES: dict[str, str] = {
    "CTRL-02": "Disposiciones locales de presupuesto Jalisco y Ley de Compras: verificar texto vigente en portal `congreso-jalisco` antes de citar articulo estatal literal.",
    "CTRL-06": "Reglas internas de cajas chicas/caducidad de cheques y Ley de Compras Jalisco: verificar reglamento interno del ente o `congreso-jalisco`.",
    "CTRL-07": "Autorizacion del Congreso de Jalisco y Constitucion local: verificar decreto especifico y texto vigente en `congreso-jalisco`.",
    "CTRL-12": "Ley de Obra Publica para el Estado de Jalisco y sus Municipios: verificar precepto exacto vigente en `congreso-jalisco` antes de citar articulo estatal.",
}


def _load_knowledge_manifest(knowledge_root: Path | None = None) -> dict[str, dict[str, Any]]:
    """Carga el mapa de fuentes verificadas desde knowledge/manifest.json."""
    candidates: list[Path] = []
    if knowledge_root is not None:
        candidates.append(knowledge_root)
    else:
        candidates.append(Path(__file__).resolve().parents[3])
        env_root = os.environ.get("NEOCONTA_ROOT", "").strip()
        if env_root:
            candidates.append(Path(env_root).expanduser().resolve())

    manifest_path = next(
        (cand / "knowledge" / "manifest.json" for cand in candidates if (cand / "knowledge" / "manifest.json").exists()),
        None,
    )
    if manifest_path is None:
        return {}
    try:
        payload = json.loads(manifest_path.read_text(encoding="utf-8"))
        sources = payload.get("sources", {})
        return sources if isinstance(sources, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def _resolve_sources_for_control(
    control: str, manifest_sources: dict[str, dict[str, Any]]
) -> list[dict[str, Any]]:
    """Resuelve los source_id del control contra el manifiesto oficial verificado."""
    resolved: list[dict[str, Any]] = []
    for sid in CONTROL_OFFICIAL_SOURCES.get(control, ()):
        meta = manifest_sources.get(sid)
        if meta:
            resolved.append(
                {
                    "source_id": sid,
                    "title": meta.get("title", ""),
                    "authority": meta.get("authority", ""),
                    "url": meta.get("url", ""),
                    "md_path": meta.get("md_path", ""),
                    "sha256": meta.get("sha256", ""),
                    "verified_local": True,
                }
            )
        else:
            resolved.append({"source_id": sid, "verified_local": False})
    return resolved


NO_VERIFICADO = "[NO VERIFICADO EN FUENTE OFICIAL]"


def require_param(
    params: dict[str, Any],
    key: str,
    control: str,
    findings: list[dict[str, Any]],
    descripcion: str,
) -> Any | None:
    """Devuelve el parametro anual o None; si falta, registra abstencion (sin valores por defecto inventados)."""
    value = params.get(key)
    if value is None or (isinstance(value, str) and not value.strip()):
        findings.append(
            {
                "control": control,
                "severity": "INFORMATIVA",
                "target": f"Parametro {key}",
                "amount": "0.00",
                "evidence": f"{NO_VERIFICADO}: falta '{key}' ({descripcion}) en knowledge/datasets/params/; el control parcial no se ejecuta.",
                "law_ref": "Cargar el valor desde la fuente oficial del ejercicio",
            }
        )
        return None
    return value


def to_dec(value: Any, default: str = "0.00") -> Decimal:
    """Convierte valores numericos o string a Decimal exacto."""
    if value is None or value == "":
        return Decimal(default)
    if isinstance(value, bool):
        raise ValueError(f"Valor booleano invalido como importe: {value}")
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"Importe decimal invalido: {value!r}") from exc


def add_finding(
    findings: list[dict[str, Any]],
    control: str,
    severity: str,
    target: str,
    amount: Decimal | str,
    evidence: str,
    law_ref: str,
) -> None:
    """Registra un hallazgo estructurado."""
    amt_str = f"{amount:.2f}" if isinstance(amount, Decimal) else str(amount)
    findings.append(
        {
            "control": control,
            "severity": severity,
            "target": target,
            "amount": amt_str,
            "evidence": evidence,
            "law_ref": law_ref,
        }
    )


def load_sat_69b(csv_path: Path | None, params: dict[str, Any]) -> set[str]:
    """Carga RFCs del listado 69-B desde parametros dinamicos y/o archivo CSV."""
    rfcs = {str(r).strip().upper() for r in params.get("lista_69b_rfcs", []) if str(r).strip()}
    if csv_path and csv_path.exists():
        with csv_path.open("r", encoding="utf-8", errors="replace", newline="") as fh:
            reader = csv.reader(fh)
            for row in reader:
                if not row:
                    continue
                candidate = row[0].strip().upper()
                if candidate and candidate != "RFC":
                    rfcs.add(candidate)
    return rfcs


def check_ctrl_01_cuadre_momentos(data: dict[str, Any], findings: list[dict[str, Any]]) -> None:
    """CTRL-01: Secuencia estricta de momentos y cuadre presupuestal-contable."""
    for p in data.get("ingresos_partidas", []):
        cri = p.get("cri", "SIN-CRI")
        est = to_dec(p.get("estimado"))
        mod = to_dec(p.get("modificado", est))
        dev = to_dec(p.get("devengado"))
        rec = to_dec(p.get("recaudado"))
        simultaneous = bool(p.get("devengo_simultaneo", False))
        if min(est, mod, dev, rec) < ZERO:
            add_finding(findings, "CTRL-01", "CRITICA", f"Ingreso CRI {cri}", rec, "Momento de ingreso negativo.", "LGCG Art. 38; CONAC Momentos")
        if rec > dev and not simultaneous:
            add_finding(
                findings,
                "CTRL-01",
                "CRITICA",
                f"Ingreso CRI {cri}",
                rec - dev,
                f"Recaudado ({rec:.2f}) excede Devengado ({dev:.2f}) sin devengo simultaneo.",
                "LGCG Art. 38; Manual CONAC Ingresos",
            )

    total_pagado = ZERO
    total_cxp_pres = ZERO
    for p in data.get("egresos_partidas", []):
        cog = p.get("cog", "SIN-COG")
        fuente = p.get("fuente", "SIN-FUENTE")
        comp = to_dec(p.get("comprometido"))
        dev = to_dec(p.get("devengado"))
        eje = to_dec(p.get("ejercido"))
        pag = to_dec(p.get("pagado"))
        target = f"Egreso {fuente}/{cog}"
        if min(comp, dev, eje, pag) < ZERO:
            add_finding(findings, "CTRL-01", "CRITICA", target, pag, "Momento de egreso negativo.", "LGCG Art. 38")
        if not (pag <= eje <= dev <= comp):
            add_finding(
                findings,
                "CTRL-01",
                "CRITICA",
                target,
                max(pag - eje, eje - dev, dev - comp, ZERO),
                f"Salto de momento contable (comp={comp:.2f}, dev={dev:.2f}, eje={eje:.2f}, pag={pag:.2f}).",
                "LGCG Art. 38 y 40; CONAC Egresos",
            )
        total_pagado += pag
        total_cxp_pres += dev - pag

    resumen = data.get("resumen_presupuestal_contable")
    if resumen:
        salidas_ef = to_dec(resumen.get("salidas_efectivo_egresos"))
        cxp_cont = to_dec(resumen.get("cuentas_por_pagar_presupuestales"))
        if abs(total_pagado - salidas_ef) > TOLERANCE:
            add_finding(
                findings,
                "CTRL-01",
                "CRITICA",
                "Cuadre Pagado vs Flujo Efectivo",
                total_pagado - salidas_ef,
                f"Pagado presupuestal ({total_pagado:.2f}) != salidas efectivo ({salidas_ef:.2f}).",
                "LGCG Art. 40; Matriz B-2",
            )
        if abs(total_cxp_pres - cxp_cont) > TOLERANCE:
            add_finding(
                findings,
                "CTRL-01",
                "CRITICA",
                "Cuadre Devengado-Pagado vs CxP",
                total_cxp_pres - cxp_cont,
                f"Devengado por pagar ({total_cxp_pres:.2f}) != CxP contable ({cxp_cont:.2f}).",
                "LGCG Art. 40; Matriz B-1",
            )


def check_ctrl_02_sobregiros(data: dict[str, Any], findings: list[dict[str, Any]]) -> None:
    """CTRL-02: Sobregiros presupuestales por fuente y COG."""
    for p in data.get("egresos_partidas", []):
        cog = p.get("cog", "SIN-COG")
        fuente = p.get("fuente", "SIN-FUENTE")
        mod = to_dec(p.get("modificado"))
        comp = to_dec(p.get("comprometido"))
        dev = to_dec(p.get("devengado"))
        if comp > mod:
            add_finding(
                findings,
                "CTRL-02",
                "CRITICA",
                f"Sobregiro Comprometido {fuente}/{cog}",
                comp - mod,
                f"Comprometido ({comp:.2f}) > Modificado ({mod:.2f}).",
                "LGCG Art. 38; LDF; Ley Presupuesto Jalisco",
            )
        if dev > mod:
            add_finding(
                findings,
                "CTRL-02",
                "CRITICA",
                f"Sobregiro Devengado {fuente}/{cog}",
                dev - mod,
                f"Devengado ({dev:.2f}) > Modificado ({mod:.2f}).",
                "LGCG Art. 38; LDF; Ley Presupuesto Jalisco",
            )


def check_ctrl_03_cuentas_etiquetadas(data: dict[str, Any], findings: list[dict[str, Any]]) -> None:
    """CTRL-03: Segregacion bancaria Ramo 33 y control de rendimientos."""
    for cta in data.get("cuentas_bancarias", []):
        num = cta.get("cuenta", "SIN-CUENTA")
        etiquetado = bool(cta.get("etiquetado", False))
        fondos = list(cta.get("fondos_operados", []))
        if etiquetado and len(set(fondos)) > 1:
            add_finding(
                findings,
                "CTRL-03",
                "CRITICA",
                f"Cuenta {num}",
                to_dec(cta.get("saldo_cierre")),
                f"Mezcla de fondos en cuenta etiquetada: {', '.join(fondos)}.",
                "LCF Art. 25, 33 y 49; LDF Art. 17",
            )
        rend_gen = to_dec(cta.get("rendimientos_generados"))
        rend_reg = to_dec(cta.get("rendimientos_registrados"))
        if etiquetado and rend_gen > ZERO:
            if rend_reg != rend_gen:
                add_finding(
                    findings,
                    "CTRL-03",
                    "ALTA",
                    f"Cuenta {num} Rendimientos",
                    rend_gen - rend_reg,
                    f"Rendimientos generados ({rend_gen:.2f}) != registrados ({rend_reg:.2f}).",
                    "LCF; LDF Art. 17",
                )
            elif not bool(cta.get("rendimientos_aplicados_o_reintegrados", True)):
                add_finding(
                    findings,
                    "CTRL-03",
                    "ALTA",
                    f"Cuenta {num} Rendimientos",
                    rend_gen,
                    "Rendimientos etiquetados sin aplicacion autorizada ni reintegro a TESOFE.",
                    "LDF Art. 17; LCF",
                )


def check_ctrl_04_cierre_y_orden(data: dict[str, Any], findings: list[dict[str, Any]]) -> None:
    """CTRL-04: Cancelacion de cuentas presupuestarias 8.1/8.2, traspaso de resultado y apertura."""
    cierre = data.get("cierre_ejercicio")
    if not cierre:
        return
    c81 = to_dec(cierre.get("cuenta_8_1_saldo_cierre"))
    c82 = to_dec(cierre.get("cuenta_8_2_saldo_cierre"))
    if c81 != ZERO:
        add_finding(findings, "CTRL-04", "CRITICA", "Cuenta 8.1 Ley de Ingresos", c81, "Cuenta 8.1 no cancelada en cero al cierre.", "Manual CONAC Cuentas 8.x")
    if c82 != ZERO:
        add_finding(findings, "CTRL-04", "CRITICA", "Cuenta 8.2 Presupuesto Egresos", c82, "Cuenta 8.2 no cancelada en cero al cierre.", "Manual CONAC Cuentas 8.x")
    res_ej = to_dec(cierre.get("resultado_ejercicio"))
    res_trasp = to_dec(cierre.get("resultado_traspasado_patrimonio"))
    if res_ej != res_trasp:
        add_finding(
            findings,
            "CTRL-04",
            "CRITICA",
            "Traspaso Resultado del Ejercicio",
            res_ej - res_trasp,
            f"Resultado ejercicio ({res_ej:.2f}) != traspasado a patrimonio ({res_trasp:.2f}).",
            "Manual CONAC Cierre del Ejercicio",
        )
    s_ini = to_dec(cierre.get("saldo_inicial_apertura"))
    s_prev = to_dec(cierre.get("saldo_cierre_anterior"))
    if s_ini != s_prev:
        add_finding(
            findings,
            "CTRL-04",
            "CRITICA",
            "Apertura vs Cierre Anterior",
            s_ini - s_prev,
            f"Saldo inicial apertura ({s_ini:.2f}) != cierre ejercicio previo ({s_prev:.2f}).",
            "LGCG; ASEJ Saldos Iniciales",
        )


def check_ctrl_05_consistencia_eeff(data: dict[str, Any], findings: list[dict[str, Any]]) -> None:
    """CTRL-05: Consistencia cruzada entre Estados Financieros Dictaminables."""
    eeff = data.get("estados_financieros")
    if not eeff:
        return
    activo = to_dec(eeff.get("activo"))
    pasivo = to_dec(eeff.get("pasivo"))
    hacienda = to_dec(eeff.get("hacienda_publica"))
    if activo != (pasivo + hacienda):
        add_finding(
            findings,
            "CTRL-05",
            "CRITICA",
            "Ecuacion Contable Situacion Financiera",
            activo - (pasivo + hacienda),
            f"Activo ({activo:.2f}) != Pasivo + Hacienda ({(pasivo + hacienda):.2f}).",
            "LGCG Art. 46; Normas CONAC",
        )
    r_act = to_dec(eeff.get("resultado_actividades"))
    r_esf = to_dec(eeff.get("resultado_situacion_financiera"))
    r_var = to_dec(eeff.get("resultado_variacion_hacienda"))
    if not (r_act == r_esf == r_var):
        add_finding(
            findings,
            "CTRL-05",
            "CRITICA",
            "Cruce Resultado del Ejercicio (Actividades/ESF/Variacion)",
            max(abs(r_act - r_esf), abs(r_act - r_var)),
            f"Descuadre entre resultados: Actividades={r_act:.2f}, ESF={r_esf:.2f}, Variacion={r_var:.2f}.",
            "Normas EEFF CONAC",
        )
    ef_flujo = to_dec(eeff.get("efectivo_final_flujos"))
    ef_esf = to_dec(eeff.get("efectivo_situacion_financiera"))
    if ef_flujo != ef_esf:
        add_finding(
            findings,
            "CTRL-05",
            "CRITICA",
            "Cruce Efectivo Flujos vs Situacion Financiera",
            ef_flujo - ef_esf,
            f"Efectivo final Flujos ({ef_flujo:.2f}) != Efectivo ESF ({ef_esf:.2f}).",
            "Normas EEFF CONAC",
        )
    var_cambios = to_dec(eeff.get("variacion_efectivo_cambios"))
    var_flujos = to_dec(eeff.get("variacion_efectivo_flujos"))
    if var_cambios != var_flujos:
        add_finding(
            findings,
            "CTRL-05",
            "ALTA",
            "Cruce Cambios Situacion Financiera vs Flujos",
            var_cambios - var_flujos,
            f"Variacion efectivo Cambios ({var_cambios:.2f}) != Flujos ({var_flujos:.2f}).",
            "Normas EEFF CONAC",
        )
    ing_ana = to_dec(eeff.get("ingresos_analitico_devengado"))
    ing_act = to_dec(eeff.get("ingresos_actividades"))
    if ing_ana != ing_act:
        add_finding(
            findings,
            "CTRL-05",
            "ALTA",
            "Cruce Analitico Ingresos vs Estado Actividades",
            ing_ana - ing_act,
            f"Ingresos Analitico ({ing_ana:.2f}) != Actividades ({ing_act:.2f}).",
            "LGCG Art. 46; Matriz A-1",
        )
    egr_ana = to_dec(eeff.get("egresos_analitico_devengado"))
    gastos_act = to_dec(eeff.get("gastos_actividades"))
    inv_cap = to_dec(eeff.get("inversion_capitalizable"))
    if egr_ana != (gastos_act + inv_cap):
        add_finding(
            findings,
            "CTRL-05",
            "ALTA",
            "Cruce Analitico Egresos vs Actividades + Inversion",
            egr_ana - (gastos_act + inv_cap),
            f"Egresos Analitico ({egr_ana:.2f}) != Gastos+Inversion ({(gastos_act + inv_cap):.2f}).",
            "LGCG Art. 46; Matriz B-1",
        )


def check_ctrl_06_conciliacion_cajas(data: dict[str, Any], params: dict[str, Any], findings: list[dict[str, Any]]) -> None:
    """CTRL-06: Conciliacion bancaria y control de fondos revolventes."""
    _chq = require_param(params, "cheque_caducidad_dias", "CTRL-06", findings, "dias de caducidad de cheques")
    _dep = require_param(params, "deposito_sin_identificar_max_dias", "CTRL-06", findings, "plazo maximo para depositos sin identificar")
    max_cheque_dias = int(_chq) if _chq is not None else None
    max_dep_dias = int(_dep) if _dep is not None else None

    for c in data.get("conciliaciones_bancarias", []):
        num = c.get("cuenta", "SIN-CUENTA")
        s_cont = to_dec(c.get("saldo_contable"))
        chq_tr = to_dec(c.get("cheques_transito"))
        dep_ni = to_dec(c.get("depositos_no_identificados"))
        com_nr = to_dec(c.get("comisiones_no_registradas"))
        ren_nr = to_dec(c.get("rendimientos_no_registrados"))
        s_banco = to_dec(c.get("saldo_estado_cuenta"))
        calc = s_cont + chq_tr - dep_ni - com_nr + ren_nr
        if calc != s_banco:
            add_finding(
                findings,
                "CTRL-06",
                "CRITICA",
                f"Conciliacion Bancaria {num}",
                calc - s_banco,
                f"Saldo conciliado ({calc:.2f}) != estado de cuenta ({s_banco:.2f}).",
                "Control Interno Tesoreria; ASEJ",
            )
        ant_chq = int(c.get("cheque_mas_antiguo_dias") or 0)
        if max_cheque_dias is not None and chq_tr > ZERO and ant_chq > max_cheque_dias:
            add_finding(
                findings,
                "CTRL-06",
                "MEDIA",
                f"Cheques Caducos Cuenta {num}",
                chq_tr,
                f"Cheques en transito con {ant_chq} dias (> {max_cheque_dias} dias).",
                "Control Interno Tesoreria",
            )
        ant_dep = int(c.get("deposito_mas_antiguo_dias") or 0)
        if max_dep_dias is not None and dep_ni > ZERO and ant_dep > max_dep_dias:
            add_finding(
                findings,
                "CTRL-06",
                "ALTA",
                f"Depositos No Identificados {num}",
                dep_ni,
                f"Depositos sin identificar con {ant_dep} dias (> {max_dep_dias} dias).",
                "Control Interno Tesoreria; ASEJ",
            )

    for fr in data.get("fondos_revolventes", []):
        fid = fr.get("fondo", "CAJA-CHICA")
        autorizado = to_dec(fr.get("monto_autorizado"))
        ejercido = to_dec(fr.get("monto_comprobado_o_ejercido"))
        if ejercido > autorizado:
            add_finding(
                findings,
                "CTRL-06",
                "ALTA",
                f"Fondo Revolvente {fid}",
                ejercido - autorizado,
                f"Monto ejercido/asignado ({ejercido:.2f}) excede limite autorizado ({autorizado:.2f}).",
                "Control Interno Cajas Chicas",
            )
        if bool(fr.get("fraccionamiento_detectado", False)):
            add_finding(
                findings,
                "CTRL-06",
                "ALTA",
                f"Fraccionamiento Fondo {fid}",
                ejercido,
                "Fraccionamiento de comprobantes detectado en fondo revolvente.",
                "Ley de Compras Jalisco; Control Interno",
            )


def check_ctrl_07_deuda_rpu_juicios(data: dict[str, Any], findings: list[dict[str, Any]]) -> None:
    """CTRL-07: Deuda publica, RPU SHCP, autorizacion Congreso Jalisco y cuentas de orden."""
    for d in data.get("deuda_publica", []):
        did = d.get("instrumento", "CREDITO")
        s_ini = to_dec(d.get("saldo_inicial"))
        disp = to_dec(d.get("disposiciones"))
        amort = to_dec(d.get("amortizaciones"))
        s_fin = to_dec(d.get("saldo_final"))
        if not str(d.get("folio_rpu", "")).strip():
            add_finding(findings, "CTRL-07", "CRITICA", f"Deuda {did}", s_fin, "Financiamiento sin folio RPU (SHCP).", "LDF Art. 49–53")
        if not bool(d.get("autorizacion_congreso", False)):
            add_finding(findings, "CTRL-07", "CRITICA", f"Deuda {did}", s_fin, "Sin autorizacion registrada del Congreso de Jalisco.", "LDF; Constitucion Jalisco")
        calc = s_ini + disp - amort
        if calc != s_fin:
            add_finding(
                findings,
                "CTRL-07",
                "CRITICA",
                f"Cuadre Deuda {did}",
                calc - s_fin,
                f"Saldo calculado ({calc:.2f}) != saldo final ({s_fin:.2f}).",
                "Manual CONAC Deuda Publica; LDF-2",
            )

    for j in data.get("juicios_contingencias", []):
        jid = j.get("expediente", "JUICIO")
        monto = to_dec(j.get("monto_estimado"))
        if str(j.get("estatus", "ACTIVO")).upper() == "ACTIVO" and not bool(j.get("registrado_cuentas_orden", False)):
            add_finding(
                findings,
                "CTRL-07",
                "ALTA",
                f"Contingencia {jid}",
                monto,
                "Juicio activo omitido en cuentas de orden contables (7.x).",
                "LGCG; Manual CONAC Cuentas de Orden 7.x",
            )


def check_ctrl_08_segregacion_bitacora(data: dict[str, Any], findings: list[dict[str, Any]]) -> None:
    """CTRL-08: Segregacion de funciones incompatibles y bitacora inmutable."""
    incompat_roles = {"solicita_compromete", "valida_recepcion", "autoriza_pago", "registra_concilia"}
    for op in data.get("operaciones_segregacion", []):
        op_id = op.get("operacion_id", "OP")
        user_roles: dict[str, set[str]] = defaultdict(set)
        for role_name in incompat_roles:
            usr = str(op.get(role_name, "")).strip()
            if usr:
                user_roles[usr].add(role_name)
        for usr, roles in user_roles.items():
            if len(roles) >= 2:
                add_finding(
                    findings,
                    "CTRL-08",
                    "ALTA",
                    f"Operacion {op_id} Usuario {usr}",
                    to_dec(op.get("monto")),
                    f"Conflicto de segregacion: mismo usuario ejecuto {', '.join(sorted(roles))}.",
                    "Control Interno; LGRA",
                )

    for pol in data.get("polizas", []):
        pid = pol.get("id", "POLIZA")
        estado = str(pol.get("estado", "ACTIVA")).upper()
        if estado in {"MODIFICADA", "CANCELADA", "REABIERTA"} and not bool(pol.get("en_bitacora", False)):
            add_finding(
                findings,
                "CTRL-08",
                "CRITICA",
                f"Poliza {pid}",
                to_dec(pol.get("monto")),
                f"Poliza en estado {estado} sin registro en bitacora inmutable.",
                "LGCG; Control Interno Trazabilidad",
            )


def check_ctrl_09_periodos_catalogos(data: dict[str, Any], findings: list[dict[str, Any]]) -> None:
    """CTRL-09: Bloqueo de periodos cerrados/dictaminados y claves vigentes del ejercicio."""
    periodos = {str(k): str(v).upper() for k, v in data.get("periodos", {}).items()}
    claves_validas = {str(c) for c in data.get("catalogo_claves_vigentes", [])}

    for pol in data.get("polizas", []):
        pid = pol.get("id", "POLIZA")
        periodo = str(pol.get("periodo", ""))
        estado_per = periodos.get(periodo, "ABIERTO")
        if estado_per in {"CERRADO", "DICTAMINADO"} and not (
            bool(pol.get("es_ajuste_autorizado", False)) and bool(pol.get("en_bitacora", False))
        ):
            add_finding(
                findings,
                "CTRL-09",
                "CRITICA",
                f"Poliza {pid} Periodo {periodo}",
                to_dec(pol.get("monto")),
                f"Afectacion retroactiva en periodo {estado_per} sin autorizacion formal y bitacora.",
                "Control Interno Cierres; LGCG",
            )
        clave = str(pol.get("clave_contable", "")).strip()
        if claves_validas and clave and clave not in claves_validas:
            add_finding(
                findings,
                "CTRL-09",
                "ALTA",
                f"Poliza {pid} Clave {clave}",
                to_dec(pol.get("monto")),
                f"Clave contable {clave} ausente del catalogo vigente del ejercicio.",
                "CONAC Plan de Cuentas; ASEJ",
            )


def check_ctrl_10_fondos_convenios(data: dict[str, Any], params: dict[str, Any], findings: list[dict[str, Any]]) -> None:
    """CTRL-10: Topes FAIS (3%/2%), destino FORTAMUN Art. 37 LCF y plazos de convenios."""
    _ti = require_param(params, "fais_tope_indirectos_pct", "CTRL-10", findings, "tope de gastos indirectos FAIS")
    _td = require_param(params, "fais_tope_desarrollo_institucional_pct", "CTRL-10", findings, "tope de desarrollo institucional FAIS")
    tope_ind = Decimal(str(_ti)) if _ti is not None else None
    tope_di = Decimal(str(_td)) if _td is not None else None

    for f in data.get("fondos_especiales", []):
        tipo = str(f.get("fondo", "")).upper()
        monto = to_dec(f.get("monto_fondo"))
        if tipo in {"FAIS", "FISMDF", "FISE"} and monto > ZERO:
            ind = to_dec(f.get("gastos_indirectos"))
            di = to_dec(f.get("desarrollo_institucional"))
            if tope_ind is not None and (ind / monto) > tope_ind:
                add_finding(
                    findings,
                    "CTRL-10",
                    "CRITICA",
                    f"{tipo} Gastos Indirectos",
                    ind - (monto * tope_ind),
                    f"Indirectos ({ind:.2f}) exceden tope {(tope_ind * 100):.2f}% de {monto:.2f}.",
                    "Lineamientos FAIS (Bienestar); LCF",
                )
            if tope_di is not None and (di / monto) > tope_di:
                add_finding(
                    findings,
                    "CTRL-10",
                    "CRITICA",
                    f"{tipo} Desarrollo Institucional",
                    di - (monto * tope_di),
                    f"Desarrollo institucional ({di:.2f}) excede tope {(tope_di * 100):.2f}%.",
                    "Lineamientos FAIS (Bienestar); LCF",
                )
        if tipo == "FORTAMUN" and not bool(f.get("destino_autorizado", True)):
            add_finding(
                findings,
                "CTRL-10",
                "CRITICA",
                "FORTAMUN Destino del Gasto",
                monto,
                "Erogacion FORTAMUN fuera de destinos permitidos (seguridad, agua, deuda, saneamiento).",
                "LCF Art. 37",
            )

    for conv in data.get("convenios", []):
        cid = conv.get("convenio_id", "CONVENIO")
        monto = to_dec(conv.get("monto"))
        f_comp = conv.get("fecha_compromiso")
        lim_comp = conv.get("fecha_limite_compromiso")
        f_dev = conv.get("fecha_devengo")
        lim_dev = conv.get("fecha_limite_devengo")
        if f_comp and lim_comp and str(f_comp) > str(lim_comp):
            add_finding(
                findings,
                "CTRL-10",
                "ALTA",
                f"Convenio {cid} Compromiso",
                monto,
                f"Fecha compromiso ({f_comp}) posterior al limite ({lim_comp}).",
                "Reglas del Convenio; LDF Art. 17",
            )
        if f_dev and lim_dev and str(f_dev) > str(lim_dev):
            add_finding(
                findings,
                "CTRL-10",
                "ALTA",
                f"Convenio {cid} Devengo",
                monto,
                f"Fecha devengo ({f_dev}) posterior al limite ({lim_dev}).",
                "Reglas del Convenio; LDF Art. 17",
            )


def check_ctrl_11_almacen_resguardo_multiejercicio(
    data: dict[str, Any], params: dict[str, Any], findings: list[dict[str, Any]]
) -> None:
    """CTRL-11: Almacen 1.1.5, conservacion Art. 42-43 LGCG y CONAC Archivo Contable (6 anos) y aislamiento multi-ejercicio."""
    _ret = require_param(params, "retencion_archivo_min_anios", "CTRL-11", findings, "anios minimos de conservacion documental")
    min_ret = int(_ret) if _ret is not None else None
    ejercicio_libro = int(data.get("ejercicio", 0))

    for item in data.get("almacen", []):
        sku = item.get("clave", "INSUMO")
        exist = to_dec(item.get("existencia"))
        v_fis = to_dec(item.get("valor_fisico"))
        v_cont = to_dec(item.get("valor_contable"))
        if exist < ZERO:
            add_finding(findings, "CTRL-11", "CRITICA", f"Almacen {sku}", exist, "Existencia negativa en almacen 1.1.5.", "Manual CONAC Inventarios")
        if v_fis != v_cont:
            add_finding(
                findings,
                "CTRL-11",
                "ALTA",
                f"Almacen {sku} Conciliacion",
                v_fis - v_cont,
                f"Valor fisico ({v_fis:.2f}) != contable 1.1.5 ({v_cont:.2f}).",
                "CONAC Almacen y Costeo",
            )

    for doc in data.get("resguardo_documental", []):
        did = doc.get("documento_id", "DOC")
        if not bool(doc.get("tiene_soporte_xml_pdf", True)):
            add_finding(findings, "CTRL-11", "ALTA", f"Resguardo {did}", ZERO, "Falta soporte digital XML/PDF.", "LGCG Art. 42 y 43")
        anios = int(doc.get("anios_retencion") or 0)
        if min_ret is not None and anios < min_ret:
            add_finding(
                findings,
                "CTRL-11",
                "ALTA",
                f"Retencion {did}",
                ZERO,
                f"Plazo de retencion ({anios} anos) inferior al minimo legal ({min_ret} anos).",
                "LGCG Art. 43; CONAC Disposiciones Generales para el Archivo Contable Gubernamental, num. IV",
            )
        if bool(doc.get("marcado_purga", False)) and bool(doc.get("auditoria_o_deuda_vigente", False)):
            add_finding(
                findings,
                "CTRL-11",
                "CRITICA",
                f"Purga Prohibida {did}",
                ZERO,
                "Intento de depuracion documental con auditoria o deuda vigente.",
                "LGCG Art. 42 y 43",
            )

    for pol in data.get("polizas", []):
        pid = pol.get("id", "POLIZA")
        fecha = str(pol.get("fecha", ""))
        if len(fecha) >= 4 and fecha[:4].isdigit() and ejercicio_libro:
            anio_fecha = int(fecha[:4])
            if anio_fecha != ejercicio_libro:
                add_finding(
                    findings,
                    "CTRL-11",
                    "CRITICA",
                    f"Cruce Multi-Ejercicio {pid}",
                    to_dec(pol.get("monto")),
                    f"Poliza fechada en {anio_fecha} registrada dentro del libro {ejercicio_libro}.",
                    "Aislamiento Multi-Ejercicio; LGCG",
                )


def check_ctrl_12_atipicos_sat_saneamiento(
    data: dict[str, Any], params: dict[str, Any], rfcs_69b: set[str], findings: list[dict[str, Any]]
) -> None:
    """CTRL-12: CFDI cancelado/69-B, anticipos, viaticos, ayudas sociales y cuentas puente heredadas."""
    _viat = require_param(params, "viaticos_plazo_max_dias", "CTRL-12", findings, "plazo maximo de comprobacion de viaticos")
    plazo_viat = int(_viat) if _viat is not None else None

    for op in data.get("operaciones_fiscales", []):
        oid = op.get("referencia", "CFDI")
        rfc = str(op.get("rfc_proveedor", "")).strip().upper()
        monto = to_dec(op.get("monto"))
        estatus = str(op.get("estatus_cfdi", "VIGENTE")).upper()
        pagado = bool(op.get("pagado", False))
        if estatus == "CANCELADO" and pagado:
            add_finding(findings, "CTRL-12", "CRITICA", f"CFDI Cancelado {oid}", monto, "Erogacion pagada con CFDI cancelado ante SAT.", "CFF; ASEJ Comprobacion")
        if bool(op.get("en_lista_69b", False)) or (rfc and rfc in rfcs_69b):
            add_finding(findings, "CTRL-12", "CRITICA", f"Proveedor 69-B {rfc or oid}", monto, "Proveedor ubicado en lista Art. 69-B del CFF.", "CFF Art. 69-B")

    for ant in data.get("anticipos_obra_proveedores", []):
        aid = ant.get("contrato", "ANTICIPO")
        saldo = to_dec(ant.get("saldo_por_amortizar"))
        if saldo > ZERO and (bool(ant.get("finiquito_emitido", False)) or bool(ant.get("vencido", False))):
            add_finding(
                findings,
                "CTRL-12",
                "CRITICA",
                f"Anticipo sin Amortizar {aid}",
                saldo,
                f"Saldo pendiente por amortizar ({saldo:.2f}) en contrato vencido o finiquitado.",
                "Ley de Obra Publica Jalisco; CONAC",
            )

    for gpc in data.get("gastos_por_comprobar", []):
        gid = gpc.get("folio", "VIATICO")
        saldo = to_dec(gpc.get("saldo_pendiente"))
        dias = int(gpc.get("dias_sin_comprobar") or 0)
        ex_func = bool(gpc.get("es_exfuncionario", False))
        if saldo > ZERO and ex_func:
            add_finding(
                findings,
                "CTRL-12",
                "CRITICA",
                f"Viatico Ex-Funcionario {gid}",
                saldo,
                f"Ex-servidor publico mantiene saldo por comprobar ({saldo:.2f}).",
                "Entrega-Recepcion Jalisco; LGRA",
            )
        elif plazo_viat is not None and saldo > ZERO and dias > plazo_viat:
            add_finding(
                findings,
                "CTRL-12",
                "ALTA",
                f"Viatico Vencido {gid}",
                saldo,
                f"Gasto por comprobar con {dias} dias (> {plazo_viat} dias).",
                "Control Interno Viaticos; ASEJ",
            )

    for ay in data.get("ayudas_sociales", []):
        ayid = ay.get("programa", "AYUDA")
        monto = to_dec(ay.get("monto"))
        if bool(ay.get("requiere_padron", True)) and (
            not bool(ay.get("tiene_padron", False)) or not bool(ay.get("tiene_recibo_firmado", False))
        ):
            add_finding(
                findings,
                "CTRL-12",
                "CRITICA",
                f"Ayuda Social {ayid}",
                monto,
                "Apoyo social sin padron de beneficiarios o sin recibo firmado.",
                "LGCG; ASEJ Ayudas y Subsidios",
            )

    for cp in data.get("cuentas_puente_heredadas", []):
        cid = cp.get("cuenta", "PUENTE")
        monto = to_dec(cp.get("saldo"))
        dias = int(cp.get("antiguedad_dias") or 0)
        if monto != ZERO and dias > 365 and not bool(cp.get("tiene_acuerdo_depuracion", False)):
            add_finding(
                findings,
                "CTRL-12",
                "ALTA",
                f"Cuenta Puente Heredada {cid}",
                monto,
                f"Saldo heredado ({dias} dias) sin dictamen ni acuerdo de Cabildo/Junta.",
                "ASEJ Saneamiento; CONAC Notas EEFF",
            )


def run_audit(
    data: dict[str, Any],
    params: dict[str, Any] | None = None,
    sat_69b_path: Path | None = None,
    knowledge_root: Path | None = None,
) -> dict[str, Any]:
    """Ejecuta los 12 controles deterministas sobre una exportacion GRP."""
    cfg = params or {}
    rfcs_69b = load_sat_69b(sat_69b_path, cfg)
    manifest_sources = _load_knowledge_manifest(knowledge_root)
    findings: list[dict[str, Any]] = []

    check_ctrl_01_cuadre_momentos(data, findings)
    check_ctrl_02_sobregiros(data, findings)
    check_ctrl_03_cuentas_etiquetadas(data, findings)
    check_ctrl_04_cierre_y_orden(data, findings)
    check_ctrl_05_consistencia_eeff(data, findings)
    check_ctrl_06_conciliacion_cajas(data, cfg, findings)
    check_ctrl_07_deuda_rpu_juicios(data, findings)
    check_ctrl_08_segregacion_bitacora(data, findings)
    check_ctrl_09_periodos_catalogos(data, findings)
    check_ctrl_10_fondos_convenios(data, cfg, findings)
    check_ctrl_11_almacen_resguardo_multiejercicio(data, cfg, findings)
    check_ctrl_12_atipicos_sat_saneamiento(data, cfg, rfcs_69b, findings)

    counts = {"CRITICA": 0, "ALTA": 0, "MEDIA": 0, "INFORMATIVA": 0}
    verified_by_id: dict[str, dict[str, Any]] = {}
    external_notes: list[dict[str, str]] = []
    seen_notes: set[str] = set()

    for f in findings:
        counts[f["severity"]] = counts.get(f["severity"], 0) + 1
        ctrl = f["control"]
        resolved = _resolve_sources_for_control(ctrl, manifest_sources)
        f["official_sources"] = resolved
        for src in resolved:
            if src.get("verified_local"):
                verified_by_id[src["source_id"]] = src
        if ctrl in CONTROL_EXTERNAL_NOTES and ctrl not in seen_notes:
            seen_notes.add(ctrl)
            external_notes.append({"control": ctrl, "note": CONTROL_EXTERNAL_NOTES[ctrl]})

    verified_sources = [verified_by_id[sid] for sid in sorted(verified_by_id)]

    return {
        "ente": data.get("ente", "NO_ESPECIFICADO"),
        "tipo_ente": data.get("tipo_ente", "NO_ESPECIFICADO"),
        "ejercicio": data.get("ejercicio"),
        "total_findings": len(findings),
        "severity_counts": counts,
        "findings": findings,
        "verified_sources": verified_sources,
        "external_verification_notes": external_notes,
    }


def render_markdown(report: dict[str, Any]) -> str:
    """Formatea el dictamen de auditoria en Markdown compacto sin slop."""
    lines = [
        f"# Dictamen de Auditoria GRP — {report['ente']} ({report['ejercicio']})",
        "",
        f"- **Tipo de ente:** {report['tipo_ente']}",
        f"- **Total hallazgos:** {report['total_findings']} "
        f"(CRITICA={report['severity_counts']['CRITICA']}, "
        f"ALTA={report['severity_counts']['ALTA']}, "
        f"MEDIA={report['severity_counts']['MEDIA']}, "
        f"INFORMATIVA={report['severity_counts']['INFORMATIVA']})",
        "",
    ]
    if not report["findings"]:
        lines.append("Sin hallazgos en los 12 controles verificados.")
        return "\n".join(lines)

    lines.extend(
        [
            "| Control | Severidad | Partida/Cuenta | Monto/Dif. | Evidencia | Fundamento | Fuentes (`source_id`) |",
            "| :--- | :--- | :--- | ---: | :--- | :--- | :--- |",
        ]
    )
    for f in report["findings"]:
        src_tags = ", ".join(
            f"`{s['source_id']}`" for s in f.get("official_sources", []) if s.get("source_id")
        ) or "N/D"
        lines.append(
            f"| {f['control']} | {f['severity']} | {f['target']} | {f['amount']} | {f['evidence']} | {f['law_ref']} | {src_tags} |"
        )

    verified_sources = report.get("verified_sources", [])
    if verified_sources:
        lines.extend(
            [
                "",
                "## Fuentes Oficiales Verificadas del Dictamen",
                "",
                "| `source_id` | Instrumento Oficial | Autoridad | URL Oficial | Archivo MD / SHA256 |",
                "| :--- | :--- | :--- | :--- | :--- |",
            ]
        )
        for s in verified_sources:
            sha_short = str(s.get("sha256", ""))[:12] or "N/D"
            lines.append(
                f"| `{s['source_id']}` | {s.get('title', '')} | {s.get('authority', '')} | {s.get('url', '')} | `{s.get('md_path', '')}` (`{sha_short}`) |"
            )
        lines.extend(
            [
                "",
                "Para extraer cita literal exacta de un precepto: `python scripts/query_normativa.py --source <source_id> --article <N>`.",
            ]
        )

    ext_notes = report.get("external_verification_notes", [])
    if ext_notes:
        lines.extend(["", "## Notas de Verificación Estatal / Reglamentaria Adicional", ""])
        for item in ext_notes:
            lines.append(f"- **{item['control']}:** {item['note']}")

    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description="Motor determinista de auditoria GRP (12 controles CONAC/ASEJ).")
    parser.add_argument("--input", required=True, help="Ruta al archivo JSON exportado del GRP.")
    parser.add_argument("--params", help="Ruta opcional al catalogo dinamico anual JSON.")
    parser.add_argument("--sat-69b", help="Ruta opcional a CSV de RFCs Art. 69-B.")
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown", help="Formato de salida.")
    parser.add_argument("--strict", action="store_true", help="Devuelve codigo 1 si existen hallazgos CRITICA o ALTA.")
    args = parser.parse_args(argv)

    data = json.loads(Path(args.input).read_text(encoding="utf-8"))
    params = json.loads(Path(args.params).read_text(encoding="utf-8")) if args.params else None
    sat_path = Path(args.sat_69b) if args.sat_69b else None

    report = run_audit(data, params=params, sat_69b_path=sat_path)
    if args.format == "json":
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(render_markdown(report))

    if args.strict and (report["severity_counts"]["CRITICA"] > 0 or report["severity_counts"]["ALTA"] > 0):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
