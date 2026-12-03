# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Proyecto

Script de Python (solo biblioteca estándar, sin dependencias) que ordena los archivos de una carpeta en subcarpetas por tipo, más una página estática que lo explica. El usuario escribe en español: responde y escribe el código, los mensajes y los commits en español.

## Comandos

```bash
python3 -m unittest -v                                              # todos los tests
python3 -m unittest test_organizar.TestOrganizador.test_deshacer_restaura_todo   # un test
python3 organizar.py demo              # simulación (por defecto, no mueve nada)
python3 organizar.py demo --aplicar    # mover de verdad
python3 organizar.py demo --deshacer   # revertir la última ejecución
python3 organizar.py demo --por-fecha  # agrupar por año-mes (combinable con --aplicar)
touch -d 2025-03-15 demo/x.pdf         # fijar la fecha de un archivo de prueba
```

No hay pytest instalado; los tests usan `unittest` y carpetas de `tempfile`. `demo/` es una carpeta de prueba desechable (ignorada por git): recréala con `touch` cuando haga falta. **No ejecutes nunca `--aplicar` sobre `~/Downloads` real** sin que el usuario lo pida.

## Arquitectura (`organizar.py`)

- `organizar()` usa una función clasificadora `archivo → nombre de subcarpeta`: `categoria_de` (por tipo, por defecto) o `mes_de` (`--por-fecha`, `AAAA-MM` según `st_mtime`). Un nuevo modo de organizar = una nueva función de este tipo; el resto (conflictos, registro, deshacer) ya funciona igual. Las subcarpetas deben ser de un solo nivel, porque `deshacer` solo borra `carpetas_creadas` directas.
- `CATEGORIAS` (nombre de subcarpeta → extensiones en minúsculas) decide la clasificación por tipo; lo que no encaja va a `Otros`. Para añadir un tipo, edita solo ese diccionario.
- `archivos_a_organizar` filtra: solo archivos del primer nivel, sin ocultos, sin symlinks y sin descargas en curso (`EN_CURSO`: `.part`, `.crdownload`…).
- `destino_libre` garantiza que nunca se sobrescribe (`foto.jpg` → `foto (1).jpg`); se usa tanto al organizar como al deshacer.
- **Registro para deshacer:** `.organizador-log.json` dentro de la carpeta organizada es una *lista de ejecuciones* (pila). Cada `--aplicar` añade `{fecha, movimientos[{origen, destino}], carpetas_creadas}` con rutas relativas a la carpeta; cada `--deshacer` saca la última, revierte en orden inverso y borra solo las carpetas que esa ejecución creó y que han quedado vacías. Si la pila queda vacía, se borra el archivo. Cualquier cambio en `organizar()` que mueva archivos debe mantener este formato o `deshacer()` dejará de funcionar.
- La simulación (`aplicar=False`) no debe escribir nada en disco, ni siquiera el registro (lo comprueba un test).

## Publicación

- GitHub: `github.com/gtarriba/organizador` (público, rama `main`). Commits con el email privado de GitHub ya configurado en git.
- Vercel: proyecto `organizador`, conectado al repo de GitHub con **Root Directory = `web`**. Cada push a `main` despliega producción automáticamente: no hace falta desplegar a mano. URL: https://organizador-henna.vercel.app
  Despliegue manual (solo si hace falta), **desde la raíz del repo** (el enlace está en `.vercel/` de la raíz; desplegar desde `web/` rompería la ruta):
  ```bash
  ~/.npm-global/bin/vercel deploy --prod --yes
  ```
  La CLI de Vercel está en `~/.npm-global/bin/` (puede no estar en el `PATH`). Tras desplegar, comprueba con `curl` que la URL de producción da 200: si Root Directory volviera a ser `.`, da 404. `web/index.html` es una página única sin build; si cambian categorías u opciones del script, actualízala también, igual que el `README.md`.
