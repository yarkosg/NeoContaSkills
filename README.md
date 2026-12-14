# NeoContaSkills

Estructura profesional para **diseño, recursos, desarrollo, empaquetado, exportación multiplataforma y pruebas** de Skills y Agentes de IA, con controles transversales **anti-alucinaciones / anti-mentiras** y **anti-slop**.

Incluye el Skill y Agentes dual-mode de **Contabilidad Gubernamental en México con enfoque en Jalisco** (municipios, OPDs como organismos de agua, DIF municipales, fideicomisos públicos y entes estatales).

## 1. Compatibilidad Multiplataforma (8 Entornos desde 1 Fuente de Verdad)

| Plataforma | Soporte en `NeoContaSkills` |
| :--- | :--- |
| **Antigravity** | `.agents/skills.json`, `.agents/plugins.json`, `AGENTS.md`, `agents/*.md` e instalación global en `~/.gemini/config/{skills,agents}` |
| **Gemini / Gemini CLI / Cuenta Web** | `GEMINI.md` + `scripts/export_platforms.py --target gemini` (ZIP para `gemini.google.com` Skills, Gems `<= 10` archivos y `.gemini/skills/`) |
| **Claude Code** | `CLAUDE.md` + `scripts/export_platforms.py --target claude-code` (`.claude/skills/` y `.claude/agents/`) |
| **Claude (Web / Projects)** | `scripts/export_platforms.py --target claude` |
| **ChatGPT (Custom GPT / Projects)** | `scripts/export_platforms.py --target chatgpt` (instrucciones compactas validadas `<= 8,000` caracteres) |
| **Codex (OpenAI CLI)** | `AGENTS.md` + `.agents/skills/` vía `export_platforms.py --target codex` |
| **Hermes** | Estándar Agent Skills (`SKILL.md` + `AGENTS.md` + `scripts/` + `references/`) |
| **OpenClaw** | Bloque `metadata.openclaw` (`requires.bins`) en `SKILL.md` + `export_platforms.py --target openclaw` |

## 2. Cobertura Contable-Normativa (16 Pilares + Saneamiento + Atípicos)

- **Doble Modo:** **Modo Auditoría Contable** ([auditor-contabilidad-jalisco.md](./agents/auditor-contabilidad-jalisco.md)) en solo lectura + **Modo Programador Contable** ([programador-contabilidad-jalisco.md](./agents/programador-contabilidad-jalisco.md)).
- **Playbooks por Rol:** **Contador**, **Tesorero**, **Director de Obra** y **Desarrollador**.
- **Dominio completo:** LGCG, CONAC (5 niveles, clasificadores, momentos, matrices `A-1/A-2/B-1/B-2`, guías), LDF (Formatos 1–7), LCF (Ramo 28 y Ramo 33 FAIS/FORTAMUN), ASEJ (SIEA/layouts/pliegos), Hacienda/Presupuesto/Obra Pública (5 al millar)/Compras Jalisco, SAT (CFDI 4.0, 69/69-B, ISR/Nómina), Patrimonio/Almacén (`1.1.5` PEPS/Promedio), SEvAC/Art. 8 LTAIPEJM, Deuda Pública/RPU/Juicios, Tesorería/Conciliación, Nómina/IPEJAL, Control Interno/Entrega-Recepción, PbR/MIR/SED, LGRA, Art. 42–43 LGCG (`>= 5` años), e.firma/multi-ejercicio, saneamiento de contabilidades heredadas y operaciones atípicas.

## 3. Comandos Rápidos

```bash
# 1. Validar estructura, anti-slop, placeholders y esquemas JSON
python tests/validate_repo.py

# 2. Ejecutar todas las pruebas unitarias
python -m unittest discover -s tests -v

# 3. Sincronizar las 107 fuentes oficiales (PDF + transcripcion 1:1 Markdown + capturas PNG + SQLite FTS5)
python scripts/sync_normativa.py --all

# 4. Consultar el banco normativo AI-First (indice CATALOG.md, --list por pilar, FTS5 sin tildes, lectura por pagina)
python scripts/query_normativa.py --list --pillar pilar-01
python scripts/query_normativa.py "depreciacion" --pillar pilar-03
python scripts/query_normativa.py --read conac-nor-01-07-001 --page 1-2

# 5. Ejecutar motor determinista de auditoria GRP (12 controles en aritmetica Decimal)
python skills/contabilidad-gubernamental-jalisco/scripts/audit_grp.py --input tests/fixtures/grp_valid.json --params tests/fixtures/params_test_2026.json

# 6. Exportar paquetes listos para las 8 plataformas IA en ./dist
python scripts/export_platforms.py --all

# 7. Crear un nuevo Skill, Agente o Plugin desde plantilla
python scripts/new_item.py skill mi-nuevo-skill --description "Describe que hace y cuando activarlo."
```

Instalación en Cuenta de Gemini Web (`gemini.google.com` → *Customize → Skills → Upload*):

```bash
python scripts/export_platforms.py --target gemini
# Subir: dist/gemini/account-skill/contabilidad-gubernamental-jalisco-gemini.zip
# Ver guia completa (Cuenta Web, Gems y Gemini CLI) en dist/gemini/INSTALL-GEMINI.md
```

Instalación global en Antigravity (Windows PowerShell, manteniendo SSOT en este repositorio para la skill):

```powershell
New-Item -ItemType Junction -Path "$env:USERPROFILE\.gemini\config\skills\contabilidad-gubernamental-jalisco" -Target "$PWD\skills\contabilidad-gubernamental-jalisco"
Copy-Item -Force "$PWD\agents\auditor-contabilidad-jalisco.md", "$PWD\agents\programador-contabilidad-jalisco.md" "$env:USERPROFILE\.gemini\config\agents\"
```

Revisa [PROJECT_CONTEXT.md](./PROJECT_CONTEXT.md) para el mapa detallado de archivos y arquitectura.
