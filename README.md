# Status Bar

Barras de estado para Claude Code y Codex CLI. Muestran carpeta, rama Git, modelo y porcentaje de contexto. Si el cliente informa cuotas, también muestran el uso de 5 horas y 7 días y la hora local de reinicio de la cuota de 5 horas.

~~~text
mi-proyecto  main  Modelo  ctx ▊▊▊▊▊▊▊▊ 37%  5h ▊▊▊▊▊▊▊▊ 25%  7d ▊▊▊▊▊▊▊▊ 55%  reset 7pm
~~~

En la terminal, el color distingue los bloques llenos y cada barra incluye su porcentaje en texto.

## Descargar

~~~sh
git clone https://github.com/PardoJean/Status_Bar.git
cd Status_Bar
~~~

Conserva el clon en la ruta que configures. Puedes instalar ambas barras o solo una.

## Claude Code

Requiere Bash y jq. En Windows, usa Git Bash y comprueba que `jq --version` funciona desde allí. Agrega o modifica solo la clave `statusLine` de `~/.claude/settings.json`. Sustituye las rutas del ejemplo por las de tu equipo.

**macOS y Linux**

~~~json
{
  "statusLine": {
    "type": "command",
    "command": "bash \"/ruta/absoluta/Status_Bar/claude/statusline.sh\""
  }
}
~~~

**Windows**

~~~json
{
  "statusLine": {
    "type": "command",
    "command": "\"C:/Program Files/Git/bin/bash.exe\" \"C:/ruta/Status_Bar/claude/statusline.sh\""
  }
}
~~~

Abre Claude Code y envía un mensaje. Las cuotas aparecen cuando Claude Code las incluye en los datos de la sesión. Para retirar la barra, restaura el valor previo de `statusLine` o elimina esa clave si la agregaste por primera vez. [Documentación de Claude Code](https://code.claude.com/docs/en/statusline).

## Codex CLI

Requiere Python 3.10 o superior y una versión de Codex CLI que permita seleccionar un proveedor MCP desde `/statusline`. Ejecuta los comandos desde el clon, en el equipo que hospeda el app server de la sesión.

**macOS y Linux**

~~~sh
codex mcp add pardojean-status-bar -- python3 -u "$PWD/codex/statusline.py"
~~~

**Windows con PowerShell**

~~~powershell
$python = (Get-Command python.exe).Source
$script = (Resolve-Path ./codex/statusline.py).Path
codex mcp add pardojean-status-bar -- $python -u $script
~~~

Abre una sesión nueva de Codex. En `/statusline`, elige **Choose a status line provider** y selecciona **Barras de uso y hora de reinicio** bajo `pardojean-status-bar`. Si el selector no aparece, comprueba que tu versión de Codex incluye proveedores de estado y que la configuración no los desactiva.

Para retirar la barra, selecciona **Default status line** en el mismo menú y ejecuta `codex mcp remove pardojean-status-bar`. [Guía del proveedor de Codex](https://github.com/openai/codex/blob/main/codex-rs/skills/src/assets/samples/create-statusline/SKILL.md).

## Pruebas

Desde el clon, ejecuta `python tests/smoke.py` (o `python3 tests/smoke.py` en macOS y Linux). Necesitas Git, Bash, jq y Python. En Windows, indica la ruta de Git Bash con `$env:STATUS_BAR_BASH = 'C:/Program Files/Git/bin/bash.exe'` si no está en PATH.

## Licencias

El código propio de Claude y la documentación se publican bajo [MIT](LICENSE). El proveedor de Codex adapta el [ejemplo de OpenAI Codex](https://github.com/openai/codex/blob/2c3aa99b28a441c46d5ccff3deb0e794d7cef93b/codex-rs/skills/src/assets/samples/create-statusline/assets/statusline.py) y conserva su [licencia Apache 2.0](codex/LICENSE) y [aviso de atribución](codex/NOTICE).
