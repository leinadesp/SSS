# P6. VS Code e IA for beginners
<!-- etiquetas: VS Code, Python, Flask, IA, API -->

## Objetivo
Montar un entorno de desarrollo con un asistente de IA y crear una API mínima con Flask.

## Cómo funciona
```mermaid
flowchart TB
    subgraph DEV["PC de desarrollo"]
        VS["VS Code +<br/>asistente de IA"] --> VE["entorno virtual<br/>venv"] --> FL["Flask: app.py<br/>puerto 5000"]
    end
    OT["Otra máquina<br/>curl http://IP_DEL_PC:5000/api"] -->|"HTTP"| FL
    FL -->|"JSON o página HTML"| OT
```

El asistente es **agéntico**: lee archivos del proyecto, propone cambios y ejecuta comandos. Se referencia un archivo con `@app.py`.

## Qué hice
1. Repasé los planes de Claude y cómo se factura la API (por millón de tokens).
2. Instalé **VS Code** con la extensión de Python y la de **Claude Code**, e inicié sesión.
3. Creé un **entorno virtual**, instalé Flask y escribí una API con tres rutas.
4. La mejoré con una página de estado que usa una plantilla (**Jinja2**).
5. La consumí desde otras máquinas de la red.

## Comandos y configuración clave
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1            # aparece (venv) en el prompt
pip install flask
python app.py                          # escucha en el puerto 5000; Ctrl+C para parar
curl.exe http://localhost:5000/api
netstat -ano | findstr :5000           # LISTENING en 0.0.0.0
```

Estructura de la API:

```python
from flask import Flask, jsonify, render_template
from datetime import datetime

app = Flask(__name__)

@app.route("/")
def inicio():
    return "API de prácticas"

@app.route("/api")
def api():
    return jsonify(saludo="Hola", hora=datetime.now().strftime("%H:%M:%S"))

@app.route("/info")
def info():
    return render_template("info.html", estado="Activo")   # templates/info.html (Jinja2)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)         # 0.0.0.0: accesible desde la red
```

## Conceptos clave
- **Entorno virtual:** instala las librerías solo para el proyecto, no para todo el sistema.
- **`host="0.0.0.0"`:** escucha en todas las interfaces; con `127.0.0.1` solo sería local.
- **`debug=True`:** cómodo en desarrollo (recarga y muestra errores), pero **nunca** en un servidor accesible desde la red, porque permite ejecutar código. En producción: `debug=False` y un servidor WSGI.
- **Modo del asistente:** en *Auto* aplica los cambios; en *Manual* enseña el cambio y espera. Mientras se aprende, mejor Manual.

## Problemas y soluciones
| Problema | Causa | Solución |
|---|---|---|
| `python` abría la tienda de Microsoft | El alias de ejecución de aplicaciones suplantaba a Python | Desactivar los alias de `python.exe` y `python3.exe` |
| Python «no se encuentra» | No estaba en el PATH | Añadir la carpeta de Python y su subcarpeta `Scripts`, y abrir una terminal nueva |
| `curl` no hacía lo esperado | En PowerShell 5.1 es un alias de `Invoke-WebRequest` | Usar `curl.exe` |
| Los acentos salían mal | PowerShell 5.1 no interpreta la respuesta como UTF-8 | Es un problema de la consola, no de la API |
| 404 en `/favicon.ico` | El navegador lo pide solo y la app no lo tiene | No hace falta arreglarlo |

## Cómo lo comprobé
- `curl.exe` a `/api` desde el propio PC, y desde otra máquina Linux con la IP del PC.
- `netstat` para ver el puerto 5000 en escucha en todas las interfaces.
- Abrir `/info` en el navegador y ver la página renderizada.

## Resultado
Una API que responde en `/`, `/api` (JSON con un saludo y la hora) y `/info` (página HTML), accesible desde otras máquinas de la red.

## Lo aprendido
- Leer y entender el código que genera la IA antes de ejecutarlo.
- Que un servidor de desarrollo no es un servidor de producción.
- Que los problemas con Python en Windows suelen ser de PATH o del alias de la tienda.

## Preguntas que pueden salir
| Pregunta | Respuesta corta |
|---|---|
| ¿Por qué `debug=True` es peligroso en Flask? | Permite ejecutar código desde el navegador si el servidor es accesible por la red. |
| ¿Qué hace `host="0.0.0.0"`? | Escucha en todas las interfaces, por eso se puede consumir desde otras máquinas. Con `127.0.0.1` solo sería local. |
| ¿Para qué sirve un entorno virtual? | Instala las librerías solo para el proyecto, sin tocar las del sistema. |
| ¿Qué diferencia hay entre el modo Auto y el Manual del asistente? | En Auto aplica los cambios directamente; en Manual muestra el cambio y espera a que se acepte o se rechace. |
| ¿Por qué `curl.exe` y no `curl` en PowerShell? | En PowerShell 5.1 `curl` es un alias de `Invoke-WebRequest`; `curl.exe` es el programa real. |
| ¿Por qué la página de estado siempre dice «Activo»? | Si el servidor estuviera caído, la página no cargaría. |

## Fuentes
- [Documentación de Flask](https://flask.palletsprojects.com/) · [Claude Code](https://docs.claude.com/en/docs/claude-code/overview) · [venv](https://docs.python.org/3/library/venv.html)
