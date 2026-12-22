# Power of Chaos HD — Beta 0.5

**English** · [Español](#español)

> Unofficial fan project, made with the help of AI. You need your own copies of the games: nothing from Konami is included.

**Downloads:** `Power.of.Chaos.HD.zip` for Windows · `Power.of.Chaos.HD.Linux.tar.gz` for Linux (64-bit).

**Updating from 0.4 in a few seconds:** open the new launcher, choose the same games folder and the same install folder, **untick the 4 HD boxes** and press INSTALL. The game is replaced, Joey's green backgrounds are fixed, and your cards and saves are kept. To redo the images with the new upscaler, install to a new folder instead.

## What's new since beta 0.4

### Linux
- First Linux version: extract the tar.gz and run `Power of Chaos HD Launcher`. HD upscaling needs a graphics card with Vulkan drivers. It has had little testing, so please report any problem.

### Launcher
- **New upscaler: Real-CUGAN.** Images stay closer to the original art, and the full install is faster (86 → about 65 minutes on an RTX 2060). Real-ESRGAN is kept as a fallback.
- **xBRZ for tiny images** (small icons, numbers, sparks), which AI upscalers tend to distort.
- Fixed Joey's green backgrounds (reactions and the scene before the duel).

### Performance
- **"Preparing HD graphics" screen**, once per game: images are prepared before playing instead of in the middle of a duel.
- Cards with rewritten text are now generated only in the menus; doing it during duels caused constant stutter.
- The scene where your rival talks after a duel is loaded in advance.
- Unused images are released from memory when you return to the game selector.
- Glow effects in Yugi and Kaiba no longer rebuild their shader over and over.

### Fixes in all 3 games
- The graveyard opens in each game's original window again (left click to open, right click to close).
- The rival's hand now uses the HD or classic card back.
- Tribute and fusion sparkles no longer have a black square behind them.
- Destroyed cards and special summons now use the HD card image.
- The mouse pointer should no longer disappear when returning to the game selector.

### Yugi and Kaiba
- Removed leftover green or purple backgrounds: deck editor selection frames (also in Joey), tutorial speech bubbles, and Kaiba's effect for cards removed from play.

### For bug reports
- The game writes `PoC Data/rendimiento.txt` with slowdowns and what was on screen. It stays on your PC; attach it if you report a performance problem.

### Known issues
- Some duels in Yugi and Kaiba could drop to about 12 FPS. This version includes a likely fix that is still being tested.

## Already in beta 0.4
- One exe with a selector for Yugi, Kaiba and Joey.
- HD interface and cards, sharp rewritten card text, and classic (anime style) cards.
- MORE OPTIONS panel (F10) with instant changes; magnifier (Z) and pause (P).
- Launcher as an .exe: finds your games, installs the HD version from your own files, fast mode, disk space warning, and repair tool.

## Credits
Based on [Shinigamy19's port](https://github.com/Shinigamy19/power-of-chaos-port) (MIT). Upscaling: Real-CUGAN (nihui), Real-ESRGAN (xinntao), xBRZ (Zenju). Font: Crimson Text (OFL).

---

## Español

> Proyecto no oficial de fans, hecho con ayuda de IA. Necesitas tus propias copias de los juegos: no se incluye nada de Konami.

**Descargas:** `Power.of.Chaos.HD.zip` para Windows · `Power.of.Chaos.HD.Linux.tar.gz` para Linux (64 bits).

**Actualizar desde la 0.4 en segundos:** abre el launcher nuevo, elige la misma carpeta de los juegos y la misma carpeta de instalación, **desmarca las 4 casillas de HD** y pulsa INSTALAR. Se reemplaza el juego, se corrigen los fondos verdes de Joey y se conservan tus cartas y partidas. Para rehacer las imágenes con el escalador nuevo, instala en una carpeta nueva.

## Novedades desde la beta 0.4

### Linux
- Primera versión para Linux: descomprime el tar.gz y abre `Power of Chaos HD Launcher`. Para pasar las imágenes a HD necesita una tarjeta gráfica con drivers Vulkan. Está poco probada, así que reporta cualquier problema.

### Launcher
- **Nuevo escalador: Real-CUGAN.** Las imágenes quedan más fieles al dibujo original y la instalación completa es más rápida (de 86 a unos 65 minutos en una RTX 2060). Real-ESRGAN queda de respaldo.
- **xBRZ para las imágenes muy pequeñas** (íconos, números, chispas), que la IA suele deformar.
- Arreglados los fondos verdes de Joey (sus reacciones y la escena antes del duelo).

### Rendimiento
- **Pantalla "Preparando gráficos HD"**, una vez por juego: las imágenes se preparan antes de jugar y no en pleno duelo.
- Las cartas con texto ahora se generan solo en los menús; hacerlo en el duelo causaba tirones seguidos.
- La escena en que el rival habla al terminar el duelo se carga por adelantado.
- Las imágenes que ya no se usan se liberan de la memoria al volver al selector de juegos.
- Los brillos de Yugi y Kaiba ya no reconstruyen su shader una y otra vez.

### Arreglos en los 3 juegos
- El cementerio se abre otra vez en la ventana original de cada juego (clic para abrir, clic derecho para cerrar).
- La mano del rival usa el reverso HD o el clásico.
- Las estrellas del sacrificio y la fusión ya no tienen un cuadro negro detrás.
- Las cartas destruidas y las invocaciones especiales usan la imagen HD.
- El mouse ya no debería desaparecer al volver al selector de juegos.

### Yugi y Kaiba
- Quitados restos de fondo verde o morado: marcos de selección del constructor de mazos (también en Joey), globos del tutorial y el efecto de cartas desterradas de Kaiba.

### Para reportar errores
- El juego escribe `PoC Data/rendimiento.txt` con las bajas de rendimiento y lo que había en pantalla. Se queda en tu PC; adjúntalo si reportas un problema de rendimiento.

### Problemas conocidos
- Algunos duelos de Yugi y Kaiba podían bajar a unos 12 FPS. Esta versión trae un arreglo probable que sigue en prueba.

## Ya estaba en la beta 0.4
- Un solo exe con selector para Yugi, Kaiba y Joey.
- Interfaz y cartas en HD, texto de las cartas nítido y cartas clásicas (estilo anime).
- Panel MÁS OPCIONES (F10) con cambios al instante; lupa (Z) y pausa (P).
- Launcher en .exe: encuentra tus juegos, instala la versión HD desde tus propios archivos, modo rápido, aviso de espacio en disco y herramienta para reparar.

## Créditos
Basado en el [port de Shinigamy19](https://github.com/Shinigamy19/power-of-chaos-port) (MIT). Escalado: Real-CUGAN (nihui), Real-ESRGAN (xinntao), xBRZ (Zenju). Fuente: Crimson Text (OFL).
