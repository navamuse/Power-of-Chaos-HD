# Roadmap de la interfaz HD — Joey HD (sobre el port de Shinigamy19)

## Check del 22-12-2026, 22:35

### Falta para publicar la 0.5.1
- [x] Salir desde Quiver ya no aparece como "crashed" (confirmado 22-12, 22:54).
- [x] 0.5.1 publicada por el usuario (22-12, 22:45).
- [ ] Usuario: responder los issues #1 y #2 (dejarlos abiertos).

- [x] Usuario: actualizo con la 0.5.1 publicada su instalacion de Quiver (5:06 la primera vez, 6.031 bien, 0 danadas).
- Quiver espera 48 horas antes de ofrecer una version a todos: la 0.5.1 sale alli cerca del 24-12 en la noche. No reemplazar sus archivos.

### ABIERTO: bajon en Joey (24-12, 20:00). El usuario decidio publicar la 0.5.2 igual (24-12, 23:07); medidor temporal quitado, queda la proteccion
- [ ] rendimiento.txt del usuario: Yugi a 144 FPS; Joey a 11 FPS fijos (89 ms) desde los 20 s de duelo, en cualquier momento y con pocos dibujos. No se reproduce aqui (ni con su ruta Yugi > selector > Joey, ni con cartas clasicas); el codigo solo gasta 2-5 ms. Aqui no se crean sombreadores por cuadro.
- [ ] Sospecha (24-12, 21:04): el usuario tenia Grounded 2 abierto. RAM libre 1,3-2,1 GB con el bajon, unos 8 GB sin el (Joey 6 min a 140-144 FPS, entrando directo). Falta: Yugi > selector > Joey con Grounded 2 cerrado.
- [ ] Tope de memoria (Game.VIDEO_LIMIT_MB = 300): al cambiar de pantalla suelta las imagenes sin uso. Probado aqui con los 3 juegos (143 MB > 66 MB tras el recorrido, capturas sin huecos); falta el usuario.
- [ ] 24-12, 21:22, el usuario: durante el bajon TODO el PC queda a ~5 FPS y se arregla al cerrar el juego con Alt+F4. Apunta a la tarjeta grafica saturada. Causa sin encontrar; revisado sin hallazgos: materiales y shaders por cuadro, lecturas de textura, disco, raton.
- [ ] autoload/fps_guard.gd (se queda): si un duelo que iba bien cae de 20 FPS por 2 s, prueba 30 FPS > sin Expandida > graficos originales, anota cual sirvio y el estado de la tarjeta (nvidia-smi) en diagnostico_fps.txt, y restaura al salir del duelo. Probado solo con bajones simulados. Ventana en segundo plano: tope de 30 FPS.
- [x] Medido aqui (24-12): 12 duelos seguidos de los 3 juegos sin cerrar, 14 min. RAM del proceso 1029 MB > 1402 MB en los primeros duelos y luego plana (aqui la RAM incluye la memoria de video, no hay tarjeta); video maximo 296 MB. Sin fuga en ese recorrido.
- [ ] 24-12, 21:59, el usuario: con el bajon tenia abiertos Grounded 2 y tambien Brave. Pedido: consumo.txt con todo cerrado y otro con los dos abiertos.
- [ ] 60 FPS de fabrica en PC (quien ya guardo otro valor lo conserva); vsync tambien con topes hasta la frecuencia del monitor. Falta el usuario.
- [ ] Cambiar cartas, calidad, nombres o idioma ya no congela: Assets.refresh_textures salta lo que no cambia y reparte el resto (peor cuadro de unos 200 a 58 ms aqui). Los 0,7 s de su registro eran eso (unas 400 imagenes), no abrir el panel. Falta el usuario.
- [x] Corregido: el cierre fallaba tras un duelo en la version de las 21:53 (tarea de WorkerThreadPool sin esperar en el medidor). Ahora FpsGuard.ask usa hilos que se esperan; 18 cierres limpios. NO usar add_task sin esperar.
- [ ] Carpeta HD oculta en MAS OPCIONES salvo que falte; si la anotada en hd.cfg ya no existe usa la que esta junto al juego. Falta el usuario.
- [ ] APK 0.6.6 (codigo 7) enviado el 24-12 a las 22:45 con todo lo de hoy; falta que el usuario lo pruebe. Rehacerlo al quitar lag_probe.gd.
- [x] (usuario, 24-12, 23:21: "funciona bien" en su telefono) Crear para Android > SI: un APK con los juegos dentro (launcher.py apk_completo: assets/bundled_data.pck sin comprimir + firma v2 en Python con una llave por PC, PoC Data/llave_android.json). Verificado con apksigner. La app 0.6.7 lee los juegos del propio APK si existe assets/bundled_data.completo.
- [ ] Launcher: boton "Agregar voces" (PoC Data/voces, la misma carpeta que usa el juego; va tambien al APK) y launcher en ingles la primera vez. El idioma de textos se toma del juego instalado. Falta el usuario.
- [ ] "Crear para Android" sin el juego instalado: instala y sigue solo con el APK. Mientras trabaja solo queda Cancelar (JUGAR y Borrar herramientas apagados). Falta el usuario.
- [x] 24-12, 23:00: en el PC del usuario "Agregar voces" funciono (Kaiba y Yugi en ingles).

### 0.5.2 PUBLICADA por el usuario (24-12, 23:34)
- [ ] Quiver muestra una copia vieja del README (F10 y enlace Espanol roto). En main ya esta corregido; la etiqueta v0.5.2-beta tiene el README sin F10 pero con el enlace viejo.
- El APK que NO se sube: el que crea el launcher, porque lleva los juegos.

### PARA PUBLICAR LA PROXIMA VERSION (anotado 24-12, 19:10)
Notas listas en docs/notas_beta_0.5.2.md (ingles y espanol).
Antes, que el usuario confirme:
- [x] Android con la 0.6.2: "funciona todo correcto" (usuario, 24-12, 19:17).
- [x] Voces: incluidas en esa prueba de Android (en PC, sin confirmar).
- [x] Boton "Crear para Android" en Windows (usuario, 24-12, 23:21).
- [ ] Cambio de idioma en PC sin que se congele el titulo.
Para subirla:
- NO hay que subir ningun APK: GitHub arma la app sin juegos (tools/armar_apk_base.sh) y va dentro del launcher, que le pone los juegos y la firma con la llave de cada PC. NUNCA subir un APK con juegos ni un .pck del telefono.
- [ ] Listo en el codigo (24-12, 23:15): sin medidor, registro del launcher en ingles, APK 0.5.2-beta (codigo 9).
- [ ] El usuario corre Actions > Build release > Run workflow con la etiqueta v0.5.2-beta. Deja un borrador.
- [ ] Claude revisa el borrador; el usuario lo publica.

### ANDROID (prioridad del usuario desde el 24-12)
- [x] Primera prueba: paquete creado en su PC (15.264 archivos, 0 fallos) y el usuario confirma que funciona en su telefono (24-12).
- [x] 0.6.1-alpha (confirmado 24-12): MAS OPCIONES se trababa al abrir una lista; botones tactiles de pausa y lupa; boton atras cierra el panel; cartas clasicas que no se abrian en el telefono.
- [x] 0.6.2-alpha (confirmado en Android 24-12): SONIDO > Idioma de voces y Agregar voces, en PC y telefono (core/voice_import.gd; quedan en PoC Data/voces).
- [ ] Boton "Crear para Android" en el launcher (reemplaza al .bat): hecho, falta que el usuario lo pruebe.
- [ ] Opcion dentro de la app para quien no tenga PC: convertir ahi mismo sus archivos, con graficos originales (sin HD).
- [ ] El APK se firma aqui; para que salga en las releases hay que armarlo en GitHub (la clave, como secreto) o subirlo a mano.
- [ ] Revisar con el dedo: MAS OPCIONES, constructor, duelos completos, importar el .pck.
- [ ] Otros idiomas de cartas (el paquete lleva solo el idioma elegido en PC); bajar el tamano.

### 0.5.2
- [ ] Cambiar el idioma desde MAS OPCIONES congelaba el titulo (sin menu, puntero quieto) en los 3 juegos. ARREGLADO en el codigo (port_options.gd open(), game.gd _start_scene_wipe): la transicion y el panel detenian la pantalla a la vez. Reproducido 3 de 3 antes y 0 de 6 despues. Falta que el usuario lo confirme; va en la 0.5.2.
- [ ] AppImage para Linux (issue #1), programado el 26-12: tools/launcher/armar_appimage.sh; ajustes en ~/.config/power-of-chaos-hd; release.yml lo agrega al borrador. Probado aqui: ventana e instalacion de los 3 juegos desde el AppImage montado (sin escalado HD). Falta probarlo en un Linux real; pedirselo a mrdeathjr28. Sale con la 0.5.3.
- [ ] X roja de "Tests" en GitHub: faltan Pillow y numpy en la prueba de Python; revisar por que se cancela la de Godot.
- [ ] Issue #2: mrdeathjr28 probo la 0.5.1 (24-12): NO era una preparacion cortada, su Yugi es otra edicion sin deck_y.txt. Hecho: el mazo inicial se lee del exe (identico al .txt en los 3 juegos) y la edicion se comprueba al empezar. Falta saber si su exe tiene las tablas donde el motor las espera: pedirle lista de archivos y sha256.

### Falta verlo jugando
- [x] Ojos Rojos (Joey): animacion bien (usuario, 24-12, 20:57).
- [ ] Ojos Azules (Kaiba) sin cuadro de color.
- [ ] Carta en HD en una invocacion especial.
- [ ] Tutorial sin bordes verdes.

### Por decidir
- [ ] Filtro "solo cartas de Joey" en el constructor (extra, apagado).
- [ ] Crear las cartas con texto al instalar.

### Mas adelante
- [ ] Partidas online a traves de Steam (pedido 22-12, 23:11). Base: el duelo LAN que ya existe (autoload/lan.gd). Por investigar: Steam pide un identificador de aplicacion propio; ver que permite para un proyecto gratuito de fans y comparar con otras formas de jugar por internet.
- [ ] "Expandida" (24-12, boceto del usuario): en 16:9 la carta va al borde izquierdo, el campo al medio de la pantalla y la decoracion a la derecha; nada se estira ni se mueve de sus posiciones originales (ui/duel/duel_margins.gd _layout, ui/duel/side_decor.gd). Menus centrados. Programado para los 3 juegos; falta que el usuario lo confirme.
- [ ] Franja derecha de la Expandida (24-12, elegida por el usuario): rival de cuerpo entero y cuadro con turno, mano, deck y cementerio, en los 3 juegos (ui/duel/rival_strip.gd; turnos = comandos 0x01 del motor). Interruptor en IMAGEN. Falta que el usuario lo confirme.
- Prueba automatica 24-12: un duelo completo por juego en Expandida (el jugador solo pasa turno), sin errores y con los contadores iguales al motor. Sin cubrir: duelo LAN, efectos grandes (fusion, Exodia, Ojos Azules/Rojos), telefono real.
- [ ] (idea) Que el rival cambie de cara segun el duelo, con las reacciones que ya trae el juego.
- [ ] Pausa: boton tambien en PC (arriba al medio de la franja derecha; la lupa solo en telefono) y salidas "Salir al menu" y "Salir al selector de juego", con doble pulsacion. El duelo queda guardado y se retoma en el selector con Continuar.
- [ ] Mas sistemas; comparar con cartas de juegos modernos.

## Estado al 22-12-2026 (sesión del 21 al 22 de diciembre)

### Confirmado por el usuario
- Rotura de cartas en HD.
- Fondos verdes de Joey: reacciones y escena antes del duelo.
- Tirones en Joey: torneo completo a 144 FPS sin tirones feos.
- Cementerio original en los 3 juegos (22-12, 22:01).
- Yugi y Kaiba sin bajones de FPS: un duelo completo de cada uno (22-12, 21:54 y 22:00).
- Partículas de fusión sin píxeles malos (22-12, 21:56; el mismo efecto sirve a los 3 juegos).
- Sacrificio de monstruo sin píxeles malos en los 3 juegos (22-12, 22:01).
- El mouse vuelve a verse en el selector de juegos (22-12, 21:43).

### Visto en las capturas del usuario
- La mano del rival usa el reverso clásico.

### Hecho hoy, falta que el usuario lo confirme
| Qué | Juegos | Cómo probarlo |
|---|---|---|
| Carta en HD en las invocaciones especiales | Los 3 | Una invocación especial |
| Fondos verdes o morados quitados | Los 3 | Constructor de mazos y tutorial; en Kaiba, además, desterrar una carta |

### Actualizar sin mezclas (22-12): CONFIRMADO por el usuario en Windows (0:34 con la instalación completa, 6.031 bien y 0 dañadas; captura con el contador)
- Botón ACTUALIZAR cuando la carpeta ya tiene el juego. Rehace solo lo que cambió de versión, aparte, y al terminar borra lo viejo.
- Al cambiar cómo se hace una parte hay que subir su número en `VERSIONES` (tools/launcher/launcher.py); si no, la gente conserva lo viejo.
- Probado: instalación vieja, corte a la mitad, un solo juego elegido, sin cambios (3 a 6 s), juego abierto, partidas intactas. Con pocas imágenes y en Linux.
- El usuario actualizó su instalación completa en Windows (22-12, 21:03): terminó con 6.031 imágenes de interfaz bien y 0 dañadas. Falta que confirme sus partidas y una segunda actualización (debe tardar muy poco).
- El repaso imagen por imagen era lo más lento y sobraba (cada imagen ya se comprueba al crearse): queda solo en "Verificar y reparar".

### Errores que mando el usuario en video (22-12, noche): arreglados, falta que los confirme
| Que | Juego | Como probarlo |
|---|---|---|
| Brillo del titulo corrido de lugar | Yugi | Mirar el centro del titulo |
| Cuadro morado en ATRAS al pasar el mouse. Misma causa en 479 graficos (cuadros morados, verdes, rosados y azules) | Los 3 | Constructor de mazos; cementerio de Kaiba; invocar a Ojos Azules (Kaiba) y Ojos Rojos (Joey) |

- CONFIRMADO por el usuario (22-12, 21:42): el brillo del titulo de Yugi y el ATRAS de Kaiba salen bien. El resto de los 479 graficos falta verlo jugando.
- Causa de los cuadros: el original usa como transparente el pixel (0,0) de cada grafico (Kaiba 4854a0, 485eb0, 485c20); el conversor solo conocia unos pocos colores. Dudoso sin tocar: yugi/bust_up/gofu/gofu_#e02 (esquina blanca).
- "Fijar deck" de Joey NO es un error: en el exe esa opcion (a54db4, 11 usos) solo cambia los mazos del rival y el nivel. Por decidir con el usuario: filtro extra "solo cartas de Joey" en el constructor, apagado de fabrica.

- Contador de tiempo en el launcher (pedido 22-12): total y por etapa. Confirmado con su captura.

### Caida al salir desde el selector (22-12, 22:03): CONFIRMADO por el usuario en Quiver (22:54)
- Pasaba si aun se generaban las cartas con texto: la tarea quedaba esperando y el motor la liberaba tras apagar GDScript. Reproducido 4 de 4; con el arreglo, 6 de 6 con Salir y 5 de 5 cerrando la ventana en otras pantallas.
- Archivos: autoload/card_text_builder.gd (_wait/_wake/_stop) y core/joey_card_text.gd (_drawn/_closing). Regla: ninguna tarea larga debe quedar en await al cerrar.

### Issue #2 (22-12): error al preparar Yugi, falta deck_y.txt
- La captura muestra solo Yugi en Linux y fallo en el ultimo paso. Tambien se cubrio que otra edicion guarde Deck_y.txt con mayusculas (solo falla en Linux).
- Reproducido aquí: una extracción cortada se reutilizaba a medias. Arreglado en poc_convert.py (`extraer`). Falta que quien lo reportó lo confirme; también podría ser otra edición de Yugi, y en ese caso ahora el mensaje lo dice.

### También quedó hecho
- Pantalla "Preparando gráficos HD", una vez por juego, con caché rápida en disco.
- Las cartas con texto solo se generan en los menús.
- Se libera memoria al volver al selector.
- `PoC Data/rendimiento.txt` anota tirones y bajas de FPS.
- Launcher (21-12): Real-CUGAN y xBRZ. Instalación completa en unos 65 minutos (antes 86).
- Borrador de las notas de la beta 0.5 (`docs/notas_beta_0.5.md`).

### Mañana, en este orden
1. Probar Yugi y Kaiba. Si vuelve el bajón: `rendimiento.txt` antes de reabrir el juego.
2. Arreglar lo que salga de esas pruebas.
3. Instalación completa con el launcher publicado de la beta 0.5 en Windows.
4. **Actualizar sin mezclas (pedido del usuario, 22-12):** al instalar encima de una versión anterior, lo viejo desaparece y queda solo lo nuevo. Si ya hay una instalación, el botón INSTALAR pasa a decir ACTUALIZAR. Se rehace solo lo que cambió, y las partidas no se tocan.
5. Cambiar en la página de la beta 0.5 las instrucciones para actualizar (texto listo en `docs/notas_beta_0.5.md`).

Beta 0.5 para Windows y Linux publicada por el usuario (22-12-2026), con los textos corregidos.

### Por decidir
- ¿Que el launcher genere las cartas con texto durante la instalación?
- ¿Opción de cartas "Fiel / Nítido"?
- ¿Avisar a Shinigamy19 que su visor de cementerio salía vacío?

### Después de la beta 0.5
- Linux: la beta 0.5 va en tar.gz; falta el AppImage que pide el issue #1. Luego otros sistemas.
- Pantalla ancha 16:9 al estilo de los Yu-Gi-Oh! modernos.

---

Actualizado: 17-12-2026.

## Cómo funciona

- El juego completo (motor, IA, efectos, pantallas) es el port de Shinigamy19. Joey HD solo cambia **cómo se ven** los gráficos.
- Cada gráfico se pide con su ruta original. Si hay versión HD en la carpeta HD (`interfaz_hd`, `cartas_hd`, `cartas_base`), se usa esa, en la misma posición y con el tamaño lógico del original.
- El HD se activa **pantalla por pantalla** (`SCREENS` en `core/hd_layer.gd`). Una pantalla se agrega cuando se revisó con capturas antes y después.
- `hd.cfg` → `todo=true` activa todas las pantallas de una vez (para probar).
- La versión HD se prepara en hilos de fondo y queda guardada en `PoC Data/hd_cache`.

## Inventario de la carpeta de trabajo

Carpeta HD: la carpeta HD del usuario (escaneada el 16-12-2026).

| Carpeta | Archivos | Uso en Joey HD |
|---|---|---|
| `interfaz_hd\j` | 1709 | Interfaz HD. Cubre los 1689 gráficos de Joey que usa el port (100 %). |
| `interfaz_hd\cursor` | 61 | Cursores HD (100 %). |
| `interfaz_hd\mini` | 777 | Minis HD. **No se usan**: en el campo va la carta HD grande reducida (decisión de Joey HD). |
| `cartas_hd` | 778 | Cartas HD con el texto original reescalado. Se ven mientras se generan las de texto TCG. |
| `cartas_base` + `colores_nombre.json` | 778 | Cartas HD sin texto: base de las cartas con texto TCG. |
| `cartas.json` | 1 | Nombres y textos de las cartas para el texto TCG. |
| `cartas_clasicas` | 776 | Cartas clásicas (estilo anime). Opción «Cartas: Clásicas» en MÁS OPCIONES. |
| `launcher\fuentes` | 7 | Fuentes TCG (las mismas que lleva el proyecto). |
| `interfaz_hd\sin_ia.txt` | — | 5 gráficos que no se hicieron con Real-ESRGAN: `doro_bg#`, `select_2`, `font_big`, `font_k_kousyu`, `font_k_star`. |
| `revision_ui` | — | Revisión automática de la interfaz HD (ver abajo). |
| `interfaz_hd_respaldo_antes_del_fix` | — | Respaldo previo a las correcciones. No se usa. |
| `launcher\juego` | 2 | Build anterior de tu port (`JoeyPassionHD.exe/.pck`). No se usa. |

## Revisión automática de la interfaz HD (`revision_ui`)

Revisó **2547 gráficos**: **2487 bien** y **60 marcados** (35 por transparencia, 25 por verde).

| Pantalla | Verde | Transparencia | Gráficos marcados |
|---|---|---|---|
| Cursores | 5 | 0 | `cursor_?_fusion` (los 5 idiomas) |
| Título | 1 | 0 | `joey_op_c03` |
| Lista de Cartas | 1 | 0 | `f_cardlistmoji3` |
| Caras de Joey | 0 | 1 | `kati_kage` |
| Duelo: campos | 6 | 0 | `fie_mori_*` (5), `fie_sougen_fe` |
| Duelo: efectos | 6 | 0 | `jyoga_ryusi1`–`6` |
| Duelo: cartas | 0 | 5 | `pas_eff_suna`, `yaji_ue1/2`, `yaji_sita1/2` |
| Duelo: iconos de lista | 0 | 11 | `list_summon`, `list_grave`, `list_hand`, `list_deck`… |
| Duelo: vidas / torneo | 1 | 1 | `match_waku1`, `match_draw_g` |
| Editor de mazos | 4 | 9 | `cancel_*_2_*`, `font_k_*`, `font_small`, `select_1/2`, `kabegami\bar*` |
| Duelo LAN | 0 | 8 | `wait_conect_*`, `no_user_*` |
| Minis (no se usan) | 1 | 0 | `psv029` |

Notas:
- En Joey HD la transparencia sale de la imagen **original** (llevada a tamaño HD), no del PNG HD. Varios de los marcados por transparencia probablemente ya se ven bien; hay que comprobarlo.
- Los campos de bosque y pradera (`fie_mori`, `fie_sougen`) tienen verde de verdad en el dibujo: pueden ser falsos positivos.

## Estado por pantalla

Leyenda: ✅ confirmado por ti · 🟡 activo y revisado por Claude, falta tu confirmación · ⬜ pendiente (se ve el original)

| # | Pantalla | Carpetas | Gráficos | Estado |
|---|---|---|---|---|
| 1 | Título y menús del título | `title` | 161 | ✅ |
| 2 | Duelo: campo, fases, LP, cartas, ficha | `duel/field`, `duel/phase`, `duel/life`, `duel/card`, `duel/detail` | 131 | ✅ |
| 3 | Cartas con texto TCG (nombres y tipo en inglés) | `cartas_base` + `cartas.json` | 778 | ✅ |
| 4 | Lista de Cartas | `list` | 57 | 🟡 |
| 5 | Piedra, papel o tijera | `janken` | 67 | 🟡 |
| 6 | Caras de Joey (reacciones) | `bust_up` | 160 | 🟡 |
| 7 | Cursores | `cursor` | 74 | 🟡 |
| 8 | Duelo: ventanas y diálogos | `duel/dialog`, `duel/list`, `duel/list_icon` | 85 | 🟡 activo, sin revisar una por una |
| 9 | Duelo: efectos, cadenas, Exodia | `duel/effect`, `duel/chain`, `duel/exodia` | 264 | 🟡 activo, sin revisar una por una |
| 10 | Duelo: nombres de fase, ayuda, cartas ganadas | `duel/phase_name`, `duel/help`, `duel/get` | 321 | 🟡 activo, sin revisar una por una |
| 11 | Duelo: torneo (match) y fuentes de números | `duel/match`, `duel/font` | 56 | 🟡 activo, sin revisar una por una |
| 12 | Editor de mazos (Construcción de Deck) | `deck_c` | 354 | 🟡 activado y revisado completo, falta que lo pruebes |
| 13 | Tutorial | `tutorial` | 10 | ⬜ |
| 14 | Duelo LAN | `lan_duel` | 43 | ⬜ |

## Orden de trabajo

0. **Revisar de nuevo, de forma automática, los 60 gráficos marcados**, pero como los dibuja Joey HD (con la transparencia del original). Corregir solo los que sigan mal.
1. **Editor de mazos** (`deck_c`, 354 gráficos) — HD activado en el parche 10; revisada la vista principal (39 gráficos), faltan las ventanas emergentes: fondos `kabegami`, filtros por idioma, iconos, ventanas de exportar/importar/sobrescribir/aviso, intercambio de cartas. Es la pantalla más grande que queda.
2. **Revisar una por una las partes del duelo ya activas** (filas 8–11): diálogos, ventanas de lista, efectos de cartas, cadenas, Exodia, nombres de fase, ayuda, cartas ganadas y torneo. Revisar con capturas en un duelo real (escenarios del port: `--scenario=`).
3. **Tutorial** (`tutorial`, 10 gráficos).
4. **Duelo LAN** (`lan_duel`, 43 gráficos).

En cada pantalla:
- capturas con y sin HD (`--hd=off`) en la misma posición;
- revisar posición, tamaño, transparencia (bordes verdes) y que los clics caigan donde corresponde;
- agregar la carpeta a `SCREENS` solo cuando esté bien;
- tú la confirmas al jugar, y recién ahí pasa a ✅.

## Pendientes conocidos

- **Caras de Joey:** son imágenes muy grandes; la primera vez que aparece cada reacción puede verse un instante el original antes del HD. Opción: precargarlas al empezar el duelo, como hacía Joey HD.
- **Primera vez de cada pantalla:** se ve el original uno o dos segundos y cambia solo a HD; desde la segunda vez sale de la caché.
- **Funciones de Joey HD ya traídas (falta tu confirmación):** lupa (Z) y pausa en el duelo (P: CONFIGURACIÓN + SEGUIR; en el duelo LAN no congela). Escape y F1–F12 se dejaron al original (cancelar y mensajes rápidos LAN).
- **Historial del duelo:** se probó y se quitó (decisión tuya, 17-12-2026: no sirve).
- **Funciones de Joey HD que faltan:** reportar fallo (F12 no se puede: es del original; buscar otra tecla), saltar logos, V-Sync aparte, mando y teclado como puntero, teclas configurables. De riesgo alto (tocan el motor): trampas preguntar/solas/a mano y reacciones de Joey sí/no; menús al 70 %.
- **Fondos en pantallas anchas:** con la opción «4:3 con fondo», los costados usan el arte del port; falta decidir si llevan fondo HD.
- **Idioma de voces:** solo está la voz en español; falta convertir `voice_eng.dat` para elegir inglés.


## Revisión automática (parche 11)
Se compararon los gráficos HD con los originales tal como los dibuja Joey HD (proporción, contenido, verde visible):
- 526 gráficos revisados: editor de mazos completo (354, con todas sus ventanas), LAN (43), tutorial (10) y los 60 marcados en revision_ui.
- 524 bien. 2 se ven peor que el original y quedan con el original: `title/joey_op_c03` (anillo de otro color) y `lan_duel/no_user_e` (texto con bordes rotos).
- Los 60 marcados de revision_ui ya se ven bien con la transparencia del original.
- HD activado en todas las carpetas de la interfaz: title, janken, duel, bust_up, list, deck_c, lan_duel, tutorial, cursores y cartas.
- Falta que lo pruebes en tu PC (nada se marca terminado hasta que lo confirmes).

## Parche 12
- `title/joey_op_c03` rehecho con Real-ESRGAN modelo animevideov3 (mantiene el color del original, sin borde verde).
- `lan_duel/no_user_e` rehecho con Real-ESRGAN modelo x4plus (texto limpio).
- Ya no queda ningún gráfico forzado al original. Falta que lo pruebes.

## Power of Chaos HD (los 3 juegos) — beta 0.3
Según el plano del usuario (pizarra "Guía del nuevo launcher de Joey HD"):
- El launcher pide una **carpeta con los juegos** (encuentra Yugi_Pc.exe, Kaiba_Pc.exe y Joey_Pc.exe con su Data.dat, hasta 2 niveles adentro) y una carpeta de salida que elige cada persona.
- Pasa a HD con Real-ESRGAN, **desde cero**, la interfaz de los juegos que encuentre (interfaz_hd/y, k, j, cursor).
- Convierte cada juego para el port (`poc_convert.py --game`): Yugi saca su `yugi_image.bin` del exe; Kaiba usa la de Yugi (el formato de `kaiba_image.bin` de Shinigamy19 no se deduce del exe; el port la reemplaza por la de Yugi cuando falta y los duelos de Kaiba corren completos).
- Crea **Yugi.exe, Kaiba.exe y Joey.exe** (cada uno con su .pck); cada exe abre su juego según su nombre y los tres comparten `PoC Data` (colección de cartas compartida, como el system.dat de "Common").
- Los 3 juegos traen lo que tenía Joey HD: HD, lupa (Z), pausa (P), MÁS OPCIONES (F10), cartas con texto TCG.
- La clave verde (fix_green) queda solo para Joey: en Yugi y Kaiba el verde puro es parte del dibujo.
- Probado aquí: conversión de los 3, duelos deterministas completos en Yugi y Kaiba, títulos de Yugi y Kaiba con MÁS OPCIONES, launcher por línea de comandos con los 3 juegos. Falta que el usuario lo pruebe en Windows.

## Power of Chaos HD beta 0.4 (19-12-2026) — por probar
- Un solo exe ("Power of Chaos HD.exe") que abre el selector de Shinigamy (Yugi / Kaiba / Joey + ENTRAR). Un exe con nombre de juego (JoeyPassionHD.exe) sigue abriendo su titulo directo.
- MAS OPCIONES: boton y panel dentro del cuadro 4:3 (tambien en "4:3 con fondo"); cada pestaña con deslizador; VOLVER siempre visible.
- Cambios al momento: graficos HD/originales, cartas normales/clasicas, nombres, idioma (el titulo se redibuja), formato de imagen, velocidad. Las texturas se rehacen en su sitio (Assets.refresh_textures / HdLayer.retexture).

- PENDIENTE (19-12-2026): fondos con verde cuando salen las reacciones de Joey (clave verde en HD). Se arregla junto con las reacciones de Joey.

## Idea a futuro (20-12-2026): pantalla ancha 16:9
- Objetivo: modo 16:9 de verdad, al estilo de los Yu-Gi-Oh! modernos (aprovechar el espacio extra, p. ej. panel lateral con el detalle de la carta y el tablero más amplio), con diseño propio y manteniendo el 4:3 original como opción.
- Fondos ensanchados con IA (outpainting) en la instalación de cada jugador, desde sus archivos; interfaz reacomodada por reglas por pantalla (sin dibujar a mano).
- Orden: menús → resto de pantallas → duelo. Va después de la sesión de bugs.


## Despues de la sesion de bugs y la beta 0.5: mas sistemas (21-12-2026)
- Pedido en GitHub (issue #1, mrdeathjr28): version para Linux en AppImage.
- Juego: exportar Godot para Linux (y empaquetar como AppImage). Launcher: adaptar rutas/nombres de exe y usar las versiones Linux de Real-ESRGAN/Real-CUGAN/xBRZ. Se puede probar directo en el entorno de Claude (es Linux).
- Despues evaluar otros sistemas (p. ej. macOS) segun lo que pida la gente.

- PARA LA BETA 0.5 (21-12-2026): boton "ACTUALIZAR" en el launcher (juego nuevo + arreglos de datos + solo las etapas que cambiaron segun su version en importado.json; si cambia el escalador, avisa y deja elegir).
