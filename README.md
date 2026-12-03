# Organizador de descargas

Script en Python (sin dependencias) que ordena los archivos de una carpeta en
subcarpetas según su tipo: Imágenes, Documentos, Audio, Video, Comprimidos,
Instaladores y Otros.

## Uso

```bash
# 1. Simulación: muestra qué haría, no mueve nada
python3 organizar.py ~/Downloads

# 2. Organizar de verdad
python3 organizar.py ~/Downloads --aplicar

# 3. ¿No te gustó? Deshacer la última organización
python3 organizar.py ~/Downloads --deshacer
```

### Organizar por fecha

Con `--por-fecha`, en vez de agrupar por tipo agrupa por el año y mes en que
se modificó cada archivo (`2025-03/`, `2026-12/`…). Se combina con la
simulación y con `--aplicar`, y se deshace igual:

```bash
python3 organizar.py ~/Downloads --por-fecha            # simulación
python3 organizar.py ~/Downloads --por-fecha --aplicar
```

## Qué hace (y qué no)

- Solo mueve archivos del primer nivel; no entra en subcarpetas ni mueve carpetas.
- Ignora archivos ocultos y descargas a medias (`.part`, `.crdownload`, `.tmp`).
- Nunca sobrescribe: si ya existe `foto.jpg` en el destino, guarda `foto (1).jpg`.
- Guarda un registro en `.organizador-log.json` para poder deshacer
  (cada `--deshacer` revierte una ejecución, de la más reciente a la más antigua).

## Tests

```bash
python3 -m unittest -v
```
