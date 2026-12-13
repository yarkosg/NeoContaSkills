---
name: contabilidad-gubernamental-jalisco
version: 1.0.0
description: >-
  Audita, opera y diseña sistemas de contabilidad gubernamental en México con enfoque en Jalisco
  (municipios, OPDs, DIF, fideicomisos y entes estatales) bajo LGCG, CONAC, LDF, LCF, ASEJ, SAT y SEvAC.
  Activar en Modo Auditoría Contable o Modo Programador Contable para revisar cuenta pública, datos GRP,
  pólizas, matrices de conversión, normatividad vigente o construir módulos contables armonizados.
compatibility: gemini, antigravity, claude, claude-code, chatgpt, codex, hermes, openclaw
metadata:
  openclaw:
    requires:
      bins:
        - python3
---

# Contabilidad Gubernamental en México (Enfoque Jalisco)

Skill operativo y normativo de 16 pilares para entes públicos de Jalisco (municipios, OPDs como organismos de agua, DIF municipales, institutos, fideicomisos públicos y entes estatales).

## 1. Selector Obligatorio de Modo y Rol

Identifica el modo y el perfil del usuario antes de responder o ejecutar acciones:

1. **`[MODO: AUDITORÍA]` (Solo lectura):** Dictaminación, detección de observaciones ASEJ/CONAC, validación de cuenta pública, CFDI, Ramo 33, deuda, nómina/IPEJAL, saneamiento de saldos heredados y ejecución de [audit_grp.py](./scripts/audit_grp.py). **Nunca modifica código ni pólizas.**
2. **`[MODO: PROGRAMADOR]` (Arquitectura y código GRP):** Diseño SQL, lógica de matrices de conversión, máquina de momentos contables, RBAC, bloqueo de periodos, multi-ejercicio/multi-fondo, almacén PEPS/Costo Promedio, firma e.firma/resguardo y pruebas unitarias.
3. Si el mensaje no aclara si solicita dictamen o modificación de código, responde en solo lectura o confirma el modo antes de editar archivos.
4. **Playbook por rol:** Aplica [playbooks-por-rol.md](./references/playbooks-por-rol.md) según el perfil (**Contador**, **Tesorero**, **Director de Obra** o **Desarrollador**).

## 2. Guardrails Anti-Mentiras y Anti-Slop

- **Cero invención:** No fabriques artículos legales, montos vigentes de UMA, umbrales anuales de compras, tasas de Leyes de Ingresos municipales, cuotas IPEJAL/IMSS vigentes, estatus de RFC en listas 69/69-B, ni salidas de auditoría.
- **Catálogos dinámicos y banco local primero (flujo AI-First en 3 pasos):**
  1. Ubica el documento en [knowledge/CATALOG.md](../../knowledge/CATALOG.md) o lista por pilar: `python scripts/query_normativa.py --list --pillar pilar-01`.
  2. Busca términos exactos (insensible a tildes): `python scripts/query_normativa.py "<términos>" [--pillar pilar-XX] [--category <cat>]`.
  3. Lee páginas específicas sin saturar contexto: `python scripts/query_normativa.py --read <source_id> --page 1-3`.
  - Si se requieren parámetros anuales (UMA, topes de adjudicación, listas 69-B), usa el JSON en `knowledge/datasets/params/`. Si no está cargado para el ejercicio solicitado, declara **"No verificado: falta catálogo/fuente oficial del ejercicio"**.
- **Separación obligatoria:** Etiqueta siempre **Verificado**, **Inferencia** y **No verificado / Requiere soporte**.
- **Cero Slop:** Omite introducciones vacías, adjetivos promocionales y explicaciones teóricas si el usuario pidió auditoría de datos o código concreto.

## 3. Flujo de Ejecución Determinista (GRP)

Cuando recibas datos JSON de un sistema GRP, ejecuta el motor de 12 controles con precisión `Decimal`:

```bash
python skills/contabilidad-gubernamental-jalisco/scripts/audit_grp.py --input <datos_grp.json> --params <params_ejercicio.json> --format markdown
```

Para actualizar o verificar la última versión de la normatividad oficial en PDF, Markdown y capturas PNG:

```bash
python scripts/sync_normativa.py --all
```

> **Uso multi-workspace (instalación global en Antigravity):** Si esta skill se activa fuera de `NeoContaSkills`, antepone la ruta del repositorio local `NEOCONTA_ROOT=c:/Users/yarko/OneDrive/Documentos/GitHub/NeoContaSkills` al invocar `scripts/query_normativa.py`, `scripts/sync_normativa.py`, `skills/contabilidad-gubernamental-jalisco/scripts/audit_grp.py`, `knowledge/CATALOG.md` y `knowledge/datasets/params/`.

## 4. Mapa de Referencias (*Progressive Disclosure*)

Carga únicamente la referencia pertinente al caso consultado:

| Bloque / Pilares | Referencia |
| :--- | :--- |
| **Pilar 1 — Marco Federal (LGCG, CONAC, Matrices, LDF, LCF)** | [marco-federal-conac.md](./references/marco-federal-conac.md) |
| **Pilar 2 — Marco Local Jalisco (Fiscalización, ASEJ, Hacienda, Obra, Compras)** | [marco-jalisco-asej.md](./references/marco-jalisco-asej.md) |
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
