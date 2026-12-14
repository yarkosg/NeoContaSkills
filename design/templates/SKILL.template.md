---
name: {{NAME}}
version: 1.0.0
description: >-
  {{DESCRIPTION}}
compatibility: gemini, antigravity, claude, claude-code, chatgpt, codex, hermes, openclaw
metadata:
  openclaw:
    requires:
      bins:
        - python3
---

# {{TITLE}}

## Cuándo Usar Este Skill

Describe en 3–5 viñetas los escenarios concretos de activación y qué está fuera de alcance.

## Modos Operativos

- **Modo Solo Lectura / Análisis:** Qué revisa y cómo reporta sin mutar archivos.
- **Modo Ejecución / Desarrollo:** Qué validaciones y pruebas exige antes de aplicar cambios.

## Guardrails Anti-Mentiras y Anti-Slop

1. **Sin fuente oficial verificada, no se afirma ni se propone:** Toda afirmación o propuesta técnica/contable debe respaldarse con fuente oficial verificada en sesión (Instrumento y autoridad, precepto exacto, ubicación/`source_id`/página/URL/`SHA256`, cita literal breve `«...»` y comando ejecutado). Prohibidas citas genéricas de memoria.
2. **Abstención:** Si falta evidencia, versión vigente, precepto verificado o catálogo anual, responde **`[NO VERIFICADO EN FUENTE OFICIAL]`** y solicita la fuente exacta.
3. **Cero Slop:** Omite introducciones vacías, adjetivos promocionales y placeholders.

## Procedimiento Paso a Paso

1. Consulta la documentación detallada en [referencia principal](./references/guia.md).
2. Ejecuta la verificación determinista aplicable.
3. Entrega el resultado estructurado separando **Verificado**, **Inferencia** y **No verificado**.
