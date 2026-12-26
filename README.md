# Yu-Gi-Oh! Power of Chaos HD

**English** · [Español](https://github.com/navamuse/Power-of-Chaos-HD#espa%C3%B1ol)

*Yugi the Destiny*, *Kaiba the Revenge* and *Joey the Passion* in HD, in a single exe with a game selector.
Built on [Shinigamy19's Power of Chaos port](https://github.com/Shinigamy19/power-of-chaos-port) (MIT license), which carries the original duel engine, AI and card effects.

> **Made with the help of AI.** I don't know how to program; this project was built with Claude.

### What it adds
- **HD graphics** for the interface of all 3 games and for the cards, upscaled with Real-CUGAN from *your own* files.
- **Sharp card text**, rewritten with a free font (Crimson Text).
- **One exe** (`Power of Chaos HD.exe`) that opens a selector for Yugi, Kaiba and Joey; unlocked cards are shared, like the original.
- **Android version**: the launcher builds a single APK with your own games inside, with touch controls.
- **Expanded view** for wide screens: the duel fills the screen without stretching, with your rival, the turn and each player's card counters at the side.
- **MORE OPTIONS** panel (button on the title screen): HD/original graphics, normal or classic cards, language, screen format, FPS limit, speed and sound, all applied instantly.
- **Voices in other languages**: add them from your own `Voice.dat` and switch at any time.
- Magnifier (Z) and pause (P or the on-screen button) in duels. From the pause menu you can go back to the menu or the game selector; the duel is saved.
- A **launcher** in English and Spanish that builds everything from your games (no Konami files are distributed).

### How to play
You need **your own copies** of the games.
1. Download the Windows zip, or for Linux the tar.gz or the AppImage (from 0.5.3), from [Releases](https://github.com/navamuse/Power-of-Chaos-HD/releases).
2. Put your games in one folder (each in its own subfolder, with its exe, `Data.dat` and `Voice.dat`).
3. Run `Power of Chaos HD Launcher.exe`, choose the games folder and where to install, and press **INSTALL** (about an hour for all 3 games on an RTX 2060, more on slower cards; about 9 GB). HD steps can be unticked to play with the original graphics right away.
4. Play with `Power of Chaos HD.exe` (Linux: `Power of Chaos HD.x86_64`).

**Android:** press **Create for Android** in the launcher and choose *Yes*. If the games are not installed yet, it installs them first and then goes on by itself. You get a single APK with your games inside, signed with a key made on your own PC. It is for you only: do not share it. Android 7 or newer, 64-bit.

**Voices:** press **Add voices…** in the launcher and pick the `Voice.dat` of another edition you own. Then choose the language in MORE OPTIONS > SOUND.

**Updating:** close the game, open the new launcher, choose the same install folder and press **UPDATE**. It replaces the game and rebuilds only the images that changed; the old ones are deleted at the end and your saves are kept.

### Credits and license
- Original port: Copyright (c) 2026 Shinigamy19, MIT license (see [`LICENSE`](https://github.com/navamuse/Power-of-Chaos-HD/blob/main/LICENSE)). Its original README: [`README_SHINIGAMY19.md`](https://github.com/navamuse/Power-of-Chaos-HD/blob/main/README_SHINIGAMY19.md).
- HD layer, launcher and changes: navamuse, made with the help of AI. Technical notes: [`README_JOEY_HD.md`](https://github.com/navamuse/Power-of-Chaos-HD/blob/main/README_JOEY_HD.md).
- HD upscaling: [Real-CUGAN](https://github.com/nihui/realcugan-ncnn-vulkan) by nihui (MIT) and [Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN) by xinntao (BSD-3-Clause), downloaded by the launcher from their official releases; very small images use [xBRZ](https://sourceforge.net/projects/xbrz/) by Zenju (GPL v3, source in `tools/launcher/xbrz`).
- Crimson Text font: SIL Open Font License 1.1.
- This repository contains **no** data from the original games (images, voices, music, text, executables or the official fonts).
- Yu-Gi-Oh! and Power of Chaos are trademarks of their respective owners. This is an unofficial fan project.

---

## Español

*Yugi the Destiny*, *Kaiba the Revenge* y *Joey the Passion* en HD, en un solo exe con selector de juego.
Hecho sobre el [port de Power of Chaos de Shinigamy19](https://github.com/Shinigamy19/power-of-chaos-port) (licencia MIT), que trae el motor de duelo original, la IA y los efectos de las cartas.

> **Hecho con ayuda de IA.** No sé programar; este proyecto lo hice con Claude.

### Qué agrega
- **Gráficos HD** de la interfaz de los 3 juegos y de las cartas, escalados con Real-CUGAN desde *tus propios* archivos.
- **Texto de las cartas nítido**, reescrito con una fuente libre (Crimson Text).
- **Un solo exe** (`Power of Chaos HD.exe`) que abre un selector con Yugi, Kaiba y Joey; las cartas desbloqueadas se comparten, como en el original.
- **Versión para Android**: el launcher crea un solo APK con tus propios juegos dentro, con controles táctiles.
- **Vista Expandida** para pantallas anchas: el duelo llena la pantalla sin estirarse, con tu rival, el turno y los contadores de cartas de cada uno al costado.
- Panel **MÁS OPCIONES** (botón en el título): gráficos HD u originales, cartas normales o clásicas, idioma, formato de pantalla, límite de FPS, velocidad y sonido, todo al instante.
- **Voces en otros idiomas**: se agregan desde tu propio `Voice.dat` y se cambian cuando quieras.
- Lupa (Z) y pausa (P o el botón en pantalla) en los duelos. Desde la pausa puedes volver al menú o al selector de juego; el duelo queda guardado.
- Un **launcher** en español e inglés que genera todo desde tus juegos (no se reparte nada de Konami).

### Cómo jugar
Necesitas **tus propias copias** de los juegos.
1. Descarga el zip de Windows, o para Linux el tar.gz o el AppImage (desde la 0.5.3), desde [Releases](https://github.com/navamuse/Power-of-Chaos-HD/releases).
2. Pon tus juegos en una carpeta (cada uno en su subcarpeta, con su exe, `Data.dat` y `Voice.dat`).
3. Abre `Power of Chaos HD Launcher.exe`, elige la carpeta de los juegos y dónde instalar, y pulsa **INSTALAR** (cerca de una hora con los 3 juegos en una RTX 2060, más con tarjetas más lentas; unos 9 GB). Puedes desmarcar lo de HD para jugar al tiro con los gráficos originales.
4. Juega con `Power of Chaos HD.exe` (Linux: `Power of Chaos HD.x86_64`).

**Android:** pulsa **Crear para Android** en el launcher y elige *Sí*. Si los juegos aún no están instalados, primero los instala y después sigue solo. Sale un solo APK con tus juegos dentro, firmado con una llave creada en tu propio PC. Es solo para ti: no lo compartas. Android 7 o más nuevo, de 64 bits.

**Voces:** pulsa **Agregar voces…** en el launcher y elige el `Voice.dat` de otra edición que tengas. Después elige el idioma en MÁS OPCIONES > SONIDO.

**Actualizar:** cierra el juego, abre el launcher nuevo, elige la misma carpeta de instalación y pulsa **ACTUALIZAR**. Cambia el juego y rehace solo las imágenes que cambiaron; las viejas se borran al terminar y tus partidas no se tocan.

### Créditos y licencia
- Port original: Copyright (c) 2026 Shinigamy19, licencia MIT (ver [`LICENSE`](https://github.com/navamuse/Power-of-Chaos-HD/blob/main/LICENSE)). Su README original: [`README_SHINIGAMY19.md`](https://github.com/navamuse/Power-of-Chaos-HD/blob/main/README_SHINIGAMY19.md).
- Capa HD, launcher y cambios: navamuse, con ayuda de IA. Notas técnicas: [`README_JOEY_HD.md`](https://github.com/navamuse/Power-of-Chaos-HD/blob/main/README_JOEY_HD.md).
- Escalado HD: [Real-CUGAN](https://github.com/nihui/realcugan-ncnn-vulkan) de nihui (MIT) y [Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN) de xinntao (BSD-3-Clause), que el launcher baja de sus páginas oficiales; las imágenes muy pequeñas usan [xBRZ](https://sourceforge.net/projects/xbrz/) de Zenju (GPL v3, código en `tools/launcher/xbrz`).
- Fuente Crimson Text: SIL Open Font License 1.1.
- Este repositorio **no** contiene datos de los juegos originales (imágenes, voces, música, texto, ejecutables ni las fuentes oficiales).
- Yu-Gi-Oh! y Power of Chaos son marcas de sus respectivos propietarios. Este es un proyecto no oficial hecho por fans.
