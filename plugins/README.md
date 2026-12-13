# Plugins Distribuibles (`plugins/`)

Esta carpeta agrupa paquetes distribuibles que consolidan **Skills**, **Agentes**, **Reglas** y configuraciones **MCP/Hooks** bajo un manifiesto `plugin.json` validado con [plugin.schema.json](../resources/schemas/plugin.schema.json).

## Estructura Estándar de un Plugin

```text
plugins/<nombre-kebab>/
├── plugin.json           # Requerido: metadatos, nombre único kebab-case y prompts sugeridos (máx. 3)
├── README.md             # Documentación orientada a usuario
├── rules/
│   └── AGENTS.md         # Reglas activas mientras el plugin está habilitado (sin frontmatter)
├── skills/               # Skills empaquetados dentro del plugin
├── agents/               # Agentes empaquetados dentro del plugin
├── hooks.json            # Opcional: hooks en la raíz del plugin
└── mcp_config.json       # Opcional: servidores MCP del plugin
```

## Cómo Crear un Nuevo Plugin

```bash
python scripts/new_item.py plugin mi-plugin-contable --description "Describe que hace el plugin y cuando habilitarlo."
```

> Para evitar duplicar código en desarrollo, mantén los skills activos en `skills/` y empaqueta en `plugins/` solo cuando vayas a distribuir una versión cerrada o bundle específico.
