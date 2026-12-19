# Power of Chaos HD (sobre el port de Shinigamy19)

Versión de la trilogía **Yu-Gi-Oh! Power of Chaos** (Yugi the Destiny, Kaiba the Revenge y Joey the Passion) en un solo exe con selector, que junta:

- el **port de Shinigamy19** ([power-of-chaos-port](https://github.com/Shinigamy19/power-of-chaos-port), licencia MIT): motor de duelo traducido del ejecutable original, IA del rival, efectos de cartas, menús, editor de mazos y lista de cartas;
- los **gráficos HD**: interfaz de los 3 juegos reescalada con Real-ESRGAN (`interfaz_hd`), cartas HD (`cartas_hd`) y cartas con el texto reescrito con las fuentes TCG (`cartas_base` + `CardText`), con los nombres y la línea de tipo en inglés y la descripción en el idioma elegido.

Este proyecto se hizo con ayuda de IA (Claude): no sé programar.

**Para jugar:** descarga el zip de la sección *Releases*, abre `Power of Chaos HD Launcher.exe`, elige la carpeta con tus juegos originales y pulsa INSTALAR. El launcher genera todo (HD incluido) desde tus propios archivos; no se reparte nada de Konami.

## Qué se cambió respecto del port de Shinigamy19

- `core/hd_layer.gd`: cada gráfico se sigue pidiendo con su ruta original; si existe la versión HD se carga esa, con la transparencia del original y con el tamaño lógico del original (`set_size_override`).
- `autoload/assets.gd`: engancha la capa HD; `image_of()` para que las máscaras y fuentes de números lean la imagen original.
- `autoload/card_text_builder.gd`, `core/joey_card_text.gd`, `core/cartas_data.gd`: generan en segundo plano las cartas con texto (código de Joey HD).
- `autoload/card_db.gd`: nombres y tipo de las cartas siempre en inglés (`ENGLISH_NAMES`).
- `autoload/updates.gd`: sin actualizaciones automáticas desde las releases de Shinigamy19.
- `tools/joey_hd/poc_convert.py`: convierte tu copia del juego (Data.dat, Voice.dat, Joey_Pc.exe) a `PoC Data/resources`, porque el importador `pocx` del port original no es público.

## Carpetas

```
<carpeta>/
  joey_hd/            este proyecto (abrir project.godot con Godot 4.7)
  PoC Data/
    resources/        datos convertidos de tu copia del juego (poc_convert.py)
    hd.cfg            [hd] dir="ruta a la carpeta con interfaz_hd, cartas_hd, cartas_base y cartas.json"
    hd_cache/         se crea solo (gráficos HD procesados y cartas con texto)
```

Opciones de línea de comandos: `--hd=off` (sin HD), `--hd=RUTA`, `--hd-cap=N` (resolución máxima, 2 a 4), `--card-text=off`.

## Créditos y licencia

Port original: Copyright (c) 2026 Shinigamy19, licencia MIT (ver `LICENSE`). Joey HD: gráficos HD y texto de cartas.
No se distribuye nada de los juegos originales: ni imágenes, ni voces, ni texto, ni ejecutables, ni las fuentes de Yu-Gi-Oh!.
Yu-Gi-Oh! y Power of Chaos son marcas de sus respectivos propietarios.

## Launcher (instalador para jugadores)

`tools/launcher/` es el launcher de Joey HD (el de siempre), adaptado a esta versión:

1. comprobar · 2 tablas (`cartas.json`) · 3 fuentes · 4 cartas HD · 5 clásicas · 6 interfaz HD (Real-ESRGAN) · 7 glosario · 8 voz y ajustes
2. **9 datos del juego (nuevo):** convierte `Data.dat`, `Voice.dat` (español y/o inglés) y `joey_pc.exe` a `PoC Data/resources` con `poc_convert.py` y el extractor `pocextract` del port de Shinigamy19, y deja `PoC Data/hd.cfg` apuntando a la carpeta de instalación. El idioma de texto elegido queda como idioma del juego.

Armar el paquete (en Windows, con las plantillas de exportación de Godot 4.7 instaladas):

```
py tools\empaquetar.py --godot "C:\ruta\Godot_v4.7.2-stable_win64.exe"
tools\launcher\CONSTRUIR_EXE.bat
```

`empaquetar.py` exporta el juego con el preset «Windows Desktop» (`JoeyPassionHD.exe` + `.pck`) y comprueba que el `.pck` no lleve fuentes de Yu-Gi-Oh!, `cartas.json` ni datos del juego.

## Versión

Basado en el port de Shinigamy19 0.1.0-alpha.98.
