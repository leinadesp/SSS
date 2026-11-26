# P6. VS Code e IA for beginners

## Objetivo
Montar un entorno de desarrollo con un asistente de IA y crear una API mínima con Flask.

## Qué hice
- Repasé los planes de Claude y cómo se factura la API (por millón de tokens).
- Instalé VS Code con la extensión de Python y la de Claude Code.
- Creé un **entorno virtual**, instalé Flask y escribí una API con tres rutas.
- La mejoré con una página de estado que usa una plantilla (Jinja2).

## Comandos clave (PowerShell)
```
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install flask
python app.py                 # escucha en el puerto 5000
curl.exe http://localhost:5000/api
```

## Conceptos clave
- **Entorno virtual:** instala las librerías solo para el proyecto, no para todo el sistema.
- **`host="0.0.0.0"`:** escucha en todas las interfaces; con `127.0.0.1` solo sería local.
- **`debug=True`:** útil en desarrollo, pero **nunca** en un servidor accesible desde la red.
- **Asistente agéntico:** lee archivos, propone cambios y ejecuta comandos. En modo manual se acepta o rechaza cada cambio, que es lo recomendable al aprender.
- En PowerShell `curl` es un alias de otra orden; el real es `curl.exe`.

## Resultado
Una API que responde en `/`, `/api` (JSON con un saludo y la hora) y `/info` (página HTML), accesible desde otras máquinas de la red.

## Lo aprendido
- Leer y entender el código que genera la IA antes de ejecutarlo.
- Que un servidor de desarrollo no es un servidor de producción.
- Que los problemas con Python en Windows suelen ser de PATH o del alias de la tienda.

## Fuentes
- [Documentación de Flask](https://flask.palletsprojects.com/) · [Claude Code](https://docs.claude.com/en/docs/claude-code/overview)
