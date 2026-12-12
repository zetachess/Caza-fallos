# Caza el fallo · SECURØ de Madrid

Una tiendecita de práctica, **«El Oso y el Madroño»**, con 5 fallos muy fáciles de encontrar. Cada fallo da una flag `SECURØ{...}` que se pega en `/reportar` para que la web diga «¡WEB HACKEADA!».

## Jugar online (móvil)

Versión web estática en GitHub Pages: **https://zetachess.github.io/Caza-fallos/**

No hace falta instalar nada: se abre en el navegador del móvil. El progreso se guarda en el propio móvil.

## Jugar en local (Python)

Necesitas Python 3 (no hay que instalar nada más).

```bash
python3 lab-caza-el-fallo.py                  # solo en tu ordenador
python3 lab-caza-el-fallo.py --host 0.0.0.0   # para que entren móviles de tu wifi
```

Abre `http://127.0.0.1:8094` (o la dirección que imprima la consola, desde el móvil) y sigue las 5 pistas de la página `/pistas`.

## Reglas

Solo en sistemas donde tienes permiso, como esta web de práctica. En una web real, sin permiso, es ilegal.

Todo es una simulación dentro del script: no ejecuta nada del sistema ni toca ficheros.
