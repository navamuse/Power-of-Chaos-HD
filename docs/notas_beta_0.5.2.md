# Power of Chaos HD beta 0.5.2

## English

**New: Android version (test build)**
- Play Yugi, Kaiba and Joey in HD on your phone (Android 7 or newer, 64-bit).
- New **Create for Android** button in the launcher: it builds **one APK with your games inside**, from your games. If they are not installed on your PC yet, it installs them first. Install the APK and play.
- Touch controls, with on-screen pause and magnifier buttons in duels.
- The APK is signed with a key made on your own PC. If you installed an earlier test app, uninstall it first (this deletes the saves on the phone).
- You can also get the app and the games (`.pck`) as separate files, to update the published app without losing your saves.
- Both contain your games: they are for you only, do not share them.

**New: voices**
- MORE OPTIONS > SOUND: voice language selector.
- **Add voices**: pick the `Voice.dat` from your copy in another language, on PC or Android. Each `Voice.dat` belongs to one game.
- **Add voices** is also in the launcher: the voices are kept in the install folder and included in your Android APK.

**New: widescreen and pause menu**
- The option that used to stretch the picture is now **Expanded**: in duels the card panel sits at the left edge, the field is in the middle of the screen and the right side is decorated with the material of each game's board. Nothing is stretched. It is the default.
- The right side shows your rival and a board with the turn and the cards each player has in hand, deck and graveyard. You can turn it off in MORE OPTIONS > VIDEO.
- Pause button in duels, now on PC too.
- New in the pause menu: exit to menu and exit to game select. The duel is saved and you can resume it from the game selector.

**Performance**
- The PC version now starts at 60 FPS, which is lighter on the graphics card. Your saved choice is kept, and you can raise it in MORE OPTIONS > VIDEO.
- Changing cards, quality, card names or language in MORE OPTIONS no longer freezes the game for a moment.
- If a duel suddenly becomes very slow, the game lightens its graphics until you leave that duel. In the background it runs at 30 FPS.
- The game now drops images it no longer uses when changing screens, so memory does not pile up.

**Fixed**
- Changing the language in MORE OPTIONS froze the title screen (all 3 games).
- Editions of the games without the `deck_y.txt` file: the starting deck is now read from your own game exe.
- The HD folder row in MORE OPTIONS only shows up when the HD files are not found. If you move the install folder, the game finds them by itself.
- Editions that are not supported yet are detected in seconds, before upscaling anything, and a small report file is created.

**Launcher**
- With less than 9 GB free, INSTALL did nothing: it now warns you and lets you go on.
- It now opens in English the first time, and the log is in English too. Your saved language is kept.

**Known issues**
- With other heavy games open at the same time, the graphics card can fill up and slow the whole PC down. Close them if that happens. The report `PoC Data/diagnostico_fps.txt` helps us find the cause.

**Known limits on Android**
- The text printed on HD cards stays in the language the PC game used when the package was created.

You need your own copies of the original games. No game files are included.

## Español

**Nuevo: versión de Android (de prueba)**
- Juega Yugi, Kaiba y Joey en HD en tu teléfono (Android 7 o más nuevo, de 64 bits).
- Botón nuevo **Crear para Android** en el launcher: arma **un solo APK con tus juegos dentro**, a partir de tus copias. Si aún no están instalados en el PC, primero los instala. Pasas el APK al teléfono y juegas.
- Controles táctiles, con botones de pausa y lupa en los duelos.
- El APK se firma con una llave creada en tu propio PC. Si habías instalado una app de prueba anterior, desinstálala primero (se borran las partidas del teléfono).
- También puedes sacar la app y los juegos (`.pck`) por separado, para actualizar la app publicada sin perder tus partidas.
- Los dos llevan tus juegos: son solo para ti, no los compartas.

**Nuevo: voces**
- MÁS OPCIONES > SONIDO: selector de idioma de voces.
- **Agregar voces**: elige el `Voice.dat` de tu copia en otro idioma, en PC o Android. Cada `Voice.dat` es de un solo juego.
- **Agregar voces** también está en el launcher: las voces quedan en la carpeta de instalación y van dentro de tu APK de Android.

**Nuevo: pantalla ancha y menú de pausa**
- La opción que antes estiraba la imagen ahora es **Expandida**: en los duelos la carta va al borde izquierdo, el campo al medio de la pantalla y la derecha se decora con el material del tablero de cada juego. Nada se deforma. Viene activada.
- A la derecha se ve a tu rival y un cuadro con el turno y las cartas de cada uno en la mano, el mazo y el cementerio. Se puede apagar en MÁS OPCIONES > IMAGEN.
- Botón de pausa en los duelos, ahora también en PC.
- Nuevo en el menú de pausa: salir al menú y salir al selector de juego. El duelo queda guardado y se retoma desde el selector.

**Rendimiento**
- En PC el juego viene a 60 FPS, más liviano para la tarjeta gráfica. Si ya habías elegido otro valor, se conserva; se cambia en MÁS OPCIONES > IMAGEN.
- Cambiar cartas, calidad, nombres o idioma en MÁS OPCIONES ya no congela el juego un momento.
- Si un duelo se pone muy lento de golpe, el juego aligera los gráficos hasta que sales de ese duelo. En segundo plano corre a 30 FPS.
- El juego suelta las imágenes que ya no usa al cambiar de pantalla, para que la memoria no se acumule.

**Arreglado**
- Cambiar el idioma en MÁS OPCIONES congelaba la pantalla del título (los 3 juegos).
- Ediciones de los juegos sin el archivo `deck_y.txt`: el mazo inicial ahora se lee del exe de tu propio juego.
- La fila Carpeta HD de MÁS OPCIONES solo aparece si no se encuentran los archivos HD. Si mueves la carpeta de instalación, el juego los encuentra solo.
- Las ediciones que aún no son compatibles se detectan en segundos, antes de escalar nada, y se crea un pequeño archivo de diagnóstico.

**Launcher**
- Con menos de 9 GB libres, INSTALAR no hacía nada: ahora avisa y deja seguir.
- Ahora abre en inglés la primera vez. Si ya habías elegido un idioma, se conserva.

**Problemas conocidos**
- Con otros juegos pesados abiertos a la vez, la tarjeta gráfica se puede llenar y poner lento todo el PC. Si pasa, ciérralos. El archivo `PoC Data/diagnostico_fps.txt` nos ayuda a encontrar la causa.

**Límites conocidos en Android**
- El texto dibujado en las cartas HD queda en el idioma que tenía el juego de PC al crear el paquete.

Necesitas tus propias copias de los juegos originales. No se incluye ningún archivo de los juegos.
