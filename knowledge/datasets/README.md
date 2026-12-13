# Catálogos Dinámicos por Ejercicio (`knowledge/datasets/`)

Esta carpeta separa los **valores anuales cambiantes** del código y de las reglas fijas del Skill:

- `params/<ente>_<ejercicio>.json`: Parámetros oficiales vigentes del ejercicio (UMA diaria, umbrales anuales de la Ley de Compras de Jalisco, plazos de viáticos/cheques/depósitos, topes FAIS, tasas IPEJAL y lista RFC Art. 69-B), validados contra [fiscal-params.schema.json](../../resources/schemas/fiscal-params.schema.json).
- `params/template-ejercicio.json`: Plantilla en blanco (sin cifras inventadas) para crear el catálogo de un ejercicio nuevo.

## Uso con el Motor de Auditoría GRP

```bash
python skills/contabilidad-gubernamental-jalisco/scripts/audit_grp.py \
  --input mi_grp_2026.json \
  --params knowledge/datasets/params/mi_municipio_2026.json \
  --sat-69b knowledge/datasets/sat_69b_vigente.csv
```
