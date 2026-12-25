---
name: Session handoff
description: Contexto para empezar la siguiente sesion
type: project
---

## CIERRE 24-12-2026, 23:51 (EMPEZAR AQUI)
- PUBLICADA la beta 0.5.2 (Windows y Linux, 23:34). GitHub arma tambien la app de Android sin juegos (tools/armar_apk_base.sh) y va dentro del launcher. No se sube ningun APK a mano.
- Confirmado por el usuario hoy: APK unico con los juegos en su telefono, "Crear para Android" y "Agregar voces" en Windows, Ojos Rojos.
- ABIERTO, lo mas importante: bajon de FPS (todo el PC lento, se arregla con Alt+F4). Sospecha: tarjeta llena con Grounded 2 y Brave. Queda autoload/fps_guard.gd, que aligera y escribe PoC Data/diagnostico_fps.txt. Pedir ese archivo si vuelve.
- Por confirmar en su PC: cambio de cartas sin tiron, idioma en el titulo, voces, Expandida en duelos completos, salidas de la pausa y Continuar, Ojos Azules, invocacion especial en HD, tutorial, ACTUALIZAR con la 0.5.2.
- Esperando: issue #2 (respuesta en ingles ya redactada, la envia el usuario; si falla, pedir diagnostico_yugi.txt). Quiver ofrece la 0.5.2 cerca del 26-12 en la noche; su copia del README estaba vieja (F10, enlace Espanol).
- Siguiente (sin decidir, el usuario cerro antes de contestar): AppImage (issue #1), X roja de Tests, guardar imagenes convertidas para acelerar el APK (700 MB), conversion en el telefono sin PC.
- ApkVision: no recomendado por ahora (la app sin juegos no sirve sola; nunca subir la que los lleva).
- Carpetas del usuario: C:\JOEY HD = pruebas; F:\Juegos port\Yu Gi Oh Power of Chaos = Quiver, no tocar.
- PoC Data/llave_android.json: llave propia de cada PC para firmar el APK; no pedirla ni subirla.
- Reglas: no crear ni publicar releases desde la sesion (403): el usuario corre Build release y publica. WorkerThreadPool.add_task siempre con su espera.

## CIERRE 24-12-2026, 19:12
- Entregado y sin confirmar: APK 0.6.2 (MAS OPCIONES con el dedo, pausa, lupa, cartas clasicas, voces) y launcher con "Crear para Android".
- Confirmado por el usuario: el paquete se crea en su PC y el juego funciona en su telefono (con la 0.6.0).
- 24-12, 19:17: el usuario confirma que la 0.6.2 funciona en Android. Falta probar en PC: launcher nuevo, "Crear para Android" y cambio de idioma.
- Siguiente: 1) esa prueba en PC, 2) corregir, 3) publicar v0.5.2-beta con la lista de docs/ROADMAP_HD.md, 4) issue #2. Pospuesto: AppImage y X roja de Tests.

## ANDROID (24-12)
- APK: preset "Android HD" (com.navamuse.powerofchaoshd, sin gradle). Armar: plantillas de Godot + apt apksigner zipalign adb + SDK falso /tmp/apk/sdk; script /tmp/apk/armar.sh. La clave de firma NO esta en el repo: el usuario tiene Llave_Android_PRIVADA.zip (sin ella no se puede actualizar la app).
- Paquete: core/android_export.gd ("exe" -- --export-android=RUTA). HD a 2x en webp dentro de res://data/hd con listo.json; HdLayer.ready = solo leer.
- Launcher: crear_android() llama al juego instalado con --export-android y lee el avance de <pck>.progreso; deja todo en <salida>/Para el telefono. El APK viaja en android/ del paquete.
- Toques: core/mobile_pointer.gd se queda con todos; PortOptions.takes_touch() aparta los del panel, pausa y lupa (con el panel abierto se activa emulate_mouse_from_touch).
- Voces: core/voice_import.gd + port_options.gd _voice_rows; Assets.add_voices(). Se guardan en PoC Data/voces y van en el paquete de Android.
- Publicar: lista "PARA PUBLICAR LA PROXIMA VERSION" en docs/ROADMAP_HD.md.
- Simular: --platform=android --mobile-controls=true --storage=carpeta con content/bundled_data.pck, --resolution 1600x720.

## 24-12: ISSUE #2 = otra edicion de Yugi (sin deck_y.txt). poc_convert.py deck_exe_json/exe_conocido y launcher.py comprobar_edicion. Esperando sus datos. Notas en docs/notas_beta_0.5.2.md.

## CIERRE 22-12-2026, 23:12
- Publicada la beta 0.5.1 (Windows y Linux). Confirmado por el usuario: ACTUALIZAR, contador, FPS en los 3 juegos, cementerio, sacrificio, fusion, titulo de Yugi, ATRAS de Kaiba, raton en el selector, salir desde Quiver.
- Por confirmar: cambio de idioma (exe+pck enviado, NO esta en la 0.5.1), Ojos Azules, Ojos Rojos, invocacion especial en HD, tutorial, mano del rival clasica.
- Siguiente (0.5.2): 1) confirmar el idioma, 2) AppImage (issue #1), 3) X roja de Tests, 4) respuesta de mrdeathjr28 en el issue #2. Crear docs/notas_beta_0.5.2.md y apuntar release.yml a ese archivo.
- Quiver ofrece la 0.5.1 cerca del 24-12 en la noche: no reemplazar sus archivos.
- La sesion no puede crear ni publicar releases: lo hace el usuario con Build release.
- Por decidir: filtro "solo cartas de Joey"; cartas con texto al instalar. Mas adelante: 16:9, mas sistemas, online por Steam.

## EMPEZAR AQUI (cierre 22-12-2026, 01:00)
- Estado completo y orden de manana: seccion "Estado al 22-12-2026" al inicio de docs/ROADMAP_HD.md.
- Confirmado: Joey sin tirones (torneo completo), cementerio original en Joey ("va bien").
- Beta 0.5 (Windows y Linux) PUBLICADA por el usuario el 22-12-2026 01:36 (release v0.5-beta, Latest). Para las proximas: el armado deja un borrador y lo publica el usuario; la sesion de Claude no tiene permiso para crear, editar ni borrar releases (403) y no hay que saltarselo. El borrador lo creo el workflow Build release (Actions). Ya no hace falta CONSTRUIR_EXE.bat.
- Probado: Linux aqui (ventana, instalacion con 6 cartas de limite, 24 imagenes de interfaz, los 3 juegos en demo). Windows solo prueba automatica (abre la ventana, el juego arranca); falta una instalacion completa con ese .exe.
- Linux va en tar.gz; el issue #1 pedia AppImage (pendiente). Avisar en el issue: que lo decida/pegue el usuario.
- Primero manana: resultado de Yugi y Kaiba (FPS); despues, ACTUALIZAR SIN MEZCLAS (plan al final de este archivo). Ultima entrega: Actualizar_un_solo_exe.zip del commit aad35e3.
- Las notas de abajo son el historial; si algo se contradice, manda el roadmap.

## Ultima sesion: 2026-12-19 (tarde)

### Hecho (programado; falta que el usuario lo confirme probando)
- Un solo exe "Power of Chaos HD.exe" que abre el selector de Shinigamy (Yugi/Kaiba/Joey).
- MAS OPCIONES: dentro del 4:3, pestañas con deslizador, cambios en tiempo real (HD, cartas, nombres, idioma, formato, velocidad); arreglado el trabado al pasar el mouse.
- Launcher: cache de IA compartida (imagenes identicas entre juegos se escalan una vez, ~28%), modo rapido (tile 256, -j 1:2:2, lotes de 20, activado por defecto), Crimson Text incluido (no descarga), no se cae con "Configuracion local", fix ejecutar(rapido).
- construir_exe.py actualizado (Power of Chaos HD Launcher.exe, icono reverso de carta propio, nunca fuentes TCG).
- Historial de git limpiado (sin fuentes TCG, joey.png, build/, dist/, .pyc, rutas personales ni gmail). Respaldos: respaldo_antes_limpiar.bundle y repo_limpio.bundle.

### Donde quedamos
- El usuario esta probando la instalacion completa con copias limpias de los 3 juegos (con el exe del launcher rearmado tras el fix de 'rapido').

### Tambien hecho (tarde 2026-12-19)
- Repo publico github.com/navamuse/Power-of-Chaos-HD (historial limpio, 817 commits) con README propio de portada (ingles/espanol); el de Shinigamy19 en README_SHINIGAMY19.md.
- Release v0.4-beta publicada (pre-release) con el zip del launcher exe revisado (sha256 4c5bca8a...). Sugerido quitar "Pre-release" para que salga como Latest en la portada.
- Icono propio: monograma J Y K cruzadas + HD, fondo cafe (juego y launcher). Espacio necesario ~9 GB y aviso si falta. Voces: Joey en otros idiomas usa su Voice.dat.

## PARA MAÑANA (anotado 21-12-2026, 00:13)
1. Probar la rotura de cartas en HD: copiar "Power of Chaos HD.exe/.pck" de Actualizar_un_solo_exe.zip y destruir un monstruo en un duelo.
2. Quiver: en "Jugar con > Elegir otro..." elegir el Power of Chaos HD.exe INSTALADO (F:\Juegos port\Yu Gi Oh Power of Chaos), no el JoeyPassionHD.exe de la carpeta juego.
3. Decidir el cambio de escaladores: Real-CUGAN conservador (cartas, fondos, menus, caras) + xBRZ (imagenes muy pequenas). Prueba hecha: CUGAN mas fiel en cartas (33,7 vs 27,6 dB) y ~4x mas rapido que x4plus-anime; xBRZ el mejor en lo pequeno (29,7 vs 22,0) y sin lineas verdes. Si dice que si: launcher descarga CUGAN (MIT) y xBRZ (GPL, se baja al instalar), separa por tamano, y medir el tiempo real en su RTX 2060 (su instalacion actual: 86 min, IA = 81 min).
4. Mandar cartas HD de juegos modernos con la MISMA ilustracion que en Power of Chaos (monstruos con caras/manos, alguna magica o trampa) para medir los modelos solo en la ilustracion (uso privado, no van al launcher ni a GitHub).
5. Sesion de bugs: fondos verdes con las reacciones de Joey; duelo completo de Kaiba; cartas compartidas entre juegos; opciones en vivo en un duelo; lo que reporten en Quiver/GitHub.
6. Beta 0.5 (titulo de ventana "Power of Chaos HD", rotura HD, arreglos de la sesion de bugs) -> nueva Release; opcional quitar "Pre-release".
6b. PARA LA BETA 0.5: boton "ACTUALIZAR" en el launcher: copia el juego nuevo (exe+pck) a la instalacion, aplica los arreglos de datos (p. ej. fix_green) y rehace SOLO las etapas que cambiaron (cada etapa guarda su version en importado.json); si cambia el escalador, avisa y deja elegir si rehacer.
7. Despues de los bugs/beta 0.5: version Linux (AppImage) pedida en el issue #1; luego otros sistemas.
8. Opcional: mensaje a Shinigamy19 (ofrecido, en ingles); repo viejo joey-the-passion-hd con rutas personales (decidir).

### Bugs anotados 21-12 (noche)
- CONFIRMADO por el usuario: rotura de cartas en HD arreglada; escena de Joey antes del duelo sin verde; reaccion de Joey con la mano (sin rectangulo verde).
- Efectos de particulas de SACRIFICIO y FUSION salen con pixeles malos. Pista: el efecto de invocacion especial/sacrificio
  (duel_basic_effects.gd ~linea 54, "special_texture") corta la carta de Assets.image_of (baja resolucion), igual que la
  rotura antes del arreglo -> aplicar el mismo arreglo (cortar de la carta HD con size_override). La fusion
  (duel_special_effects.gd _fusion) usa sprites fusion_uzu/fusion_cir/fu_kira_*: revisar como quedaron en HD (xBRZ/CUGAN).
- Instalacion con Real-CUGAN + xBRZ: ~65 min (antes 86). Pendiente el importado.json para ver tiempos por etapa.
- La MANO DEL RIVAL se ponia clasica y volvia al instante a la normal. Causa: la cache hd_cache/graficos guardaba la version normal y la clasica con el mismo nombre. Arreglado en core/hd_layer.gd (la cache lleva el origen en el nombre). Pendiente: que el usuario lo pruebe.
- Texto de la casilla de descargas aun dice "sin Real-ESRGAN...": cambiar a Real-CUGAN.

### Lo siguiente
0. CAUSA ENCONTRADA (21-12): con el launcher .exe, poc_convert llamaba a fix_green con sys.executable (el propio .exe) y la clave verde de Joey nunca se aplicaba. Arreglado: llamada directa + clave siempre al final de la etapa port. FALTA que el usuario lo confirme. (Antes: algunos fondos de Joey salen verdes cuando aparece Joey con sus reacciones. Revisar la clave verde (fix_green.py, solo Joey) y como la capa HD aplica la transparencia del original a esas caras/fondos. Hacerlo junto con las reacciones de Joey.
1. Resultados de la prueba: cache ("imagenes repetidas copiadas"), modo rapido (¿traba el PC?), revision final, selector, duelo completo de Kaiba, cartas compartidas, opciones en vivo en un duelo.
2. Crear repositorio propio en GitHub (privado primero, ej. power-of-chaos-hd; el usuario lo crea vacio) y subir joey_hd con historial limpio; luego Release con "Power of Chaos HD (exe).zip".
3. Repo viejo navamuse/joey-the-passion-hd: tiene docs/registro_sonidos_original_07-11.txt con rutas personales (pendiente decision del usuario).

- Entrega de arreglos (pedido del usuario): mandar siempre solo dist/Actualizar_un_solo_exe.zip (Power of Chaos HD.exe + .pck, para copiar en C:\JOEY HD). El launcher se manda solo si cambia algo del launcher.

- Raton invisible al volver al selector: arreglado (el raton del sistema vuelve siempre cuando no hay cursor propio). Pendiente que el usuario lo pruebe.
- Bajon de FPS cuando Joey habla tras ganar: no reproducido aqui (en el PC de pruebas la escena no va peor que el duelo). Preguntado al usuario si pasa siempre o solo la primera vez.

- Mano del rival (3 juegos): la causa real era que replay_viewer._card copiaba la imagen ORIGINAL para girarla; ahora gira la textura viva (flip). Visto en pruebas en los 3 juegos al cambiar en vivo. Pendiente que el usuario lo confirme.
- Tiron cuando habla el rival tras el duelo (3 juegos): Game.warm_result_scene precarga la escena durante la pantalla de victoria. Pendiente que el usuario lo confirme.
- Efecto de sacrificio/invocacion especial: la carta se corta de la imagen HD (duel_basic_effects). SIN ver en un duelo. Pendiente: sprites de fusion (fusion_uzu, fusion_cir, fu_kira_*).

- Tirones en el duelo: CardTextBuilder (cartas con texto, ~770 tras una instalacion nueva) trababa el hilo principal; ahora se detiene en res://ui/duel/. Prueba: fotogramas >75 ms de 46 a 3. Pendiente que el usuario lo confirme.
- Congelamiento de TODO el PC: NO reproducido (memoria estable ~400 MB en duelo de 1 min). autoload/lag_log.gd escribe PoC Data/rendimiento.txt; pedirselo al usuario si vuelve a pasar.

- Preparacion previa de graficos HD (idea del usuario, "como compilar pipelines"): ui/launcher/hd_prepare.gd, una vez por juego, deja hd_cache/graficos/*.hdc (ZSTD). HdLayer guarda en cache TODA imagen reducida, no solo las transparentes. Assets.release_unused() suelta texturas al volver al selector. Probado aqui; pendiente que el usuario lo confirme.
- Caso "todo el PC a ~3 FPS": causa sin confirmar. Pedir rendimiento.txt y foto del Administrador de tareas (columna GPU).
- Idea ofrecida, sin respuesta: generar las cartas con texto en el launcher (beta 0.5).

- CONFIRMADO por el usuario (22-12-2026): torneo completo sin los tirones feos con la actualizacion de la preparacion previa. Medido en su PC (R5 3600, RTX 2060, 1080p): 144 FPS / 6,9 ms, GPU 34 %, CPU 8 %, juego ~0,3 GB de video y ~0,8 GB de RAM.
- Falta que confirme: raton al volver al selector, efecto de sacrificio/invocacion especial. Pendiente de hacer: particulas de la fusion, texto del launcher (Real-ESRGAN -> Real-CUGAN).

- Cementerio vacio (3 juegos): duel_graveyard_view.gd tenia invertidos destino y recorte en draw_texture_rect_region (error heredado del port base). Arreglado y visto en pruebas en los 3 juegos. Pendiente que el usuario lo confirme. Se puede avisar a Shinigamy19.

- Particulas con cuadro negro (3 juegos): sacrificio eff_star*_y ahora suma luz como el exe (Yugi 464fa4, vtable +0xb0). Fusion fu_kira_*: el exe las copia opacas (Yugi 43a000, +0x08); aqui suman luz porque la mesa se ve detras (diferencia a proposito). Visto en pruebas. Pendiente que el usuario lo confirme.
- Color clave a la vista en Yugi/Kaiba (HdLayer.load_base lo quita al cargar): marcos waku/wakug del constructor de mazos, globos del tutorial, barra de detalle y jyoga_ryusi de Kaiba. Pendiente que el usuario lo confirme.

- Lentitud en Yugi/Kaiba (rendimiento.txt del usuario, 22-12: Joey 144 FPS estable, normal_duel cae a 12 FPS sin efecto activo). Descartado midiendo aqui: autoguardado, motor/CPU (3 ms por cuadro), acumulacion de nodos, lecturas de GPU (image_of). Causa PROBABLE, no demostrada en duelo: CanvasItemMaterial ADD creado por cuadro -> Godot borra y recompila el shader (prueba aislada: 2,1-2,8 ms -> 5,9-7,9 ms con mesa; con uno guardado vuelve a 2,1-2,4). Arreglo: Assets._keep_additive. Joey usa joey_fx (shader fijo).
- rendimiento.txt ahora anota LENTO (<40 FPS), juego, capas/marcas/cadenas, codigo ms, dibujos y nodos. Si sigue: pedirlo.
- OJO: 'codigo' en rendimiento.txt es TIME_PROCESS e incluye el dibujo; no separa scripts de GPU.

- Cementerio: el usuario pidio la ventana ORIGINAL. Se quito el visor de Shinigamy19 (duel_graveyard_view.gd, commit fc9097f) que atrapaba el clic; ahora el motor abre su lista gravelist (duel_list_window.gd). Visto en pruebas en los 3 juegos (propio y rival en Joey, barra con mas de 5 cartas). Solo responde cuando el motor espera al jugador. Pendiente que el usuario lo confirme.

- Instalar ENCIMA de una version anterior (probado en Linux con datos reales, 6 s): con las 4 casillas HD desmarcadas reemplaza el juego, aplica fix_green y conserva PoC Data/saves. Con las casillas marcadas: las cartas se rehacen, pero la interfaz existente se SALTA (queda la del escalador viejo) -> mezcla. Para el boton ACTUALIZAR: basta exponer esto y ofrecer rehacer la interfaz (--rehacer).
- Sin saber: que hace Quiver con su carpeta al actualizar (borra o mezcla).

## BUGS EN VIDEO 22-12 NOCHE: titulo de Yugi (yugi_title_puzzle.gdshader con graficos HD) y color clave de esquina (hd_layer.gd CORNER_DIRS/CORNER_KEYS). Enviados como exe+pck; falta que el usuario confirme. "Fijar deck" de Joey es asi en el original: preguntado si quiere un filtro extra.

## IDIOMA congelaba el titulo: arreglado y enviado como exe+pck el 22-12; falta confirmacion; no esta en la 0.5.1 publicada.

## SIGUIENTE: ver "Check del 22-12-2026, 22:35" en docs/ROADMAP_HD.md. AppImage (issue #1) va en la 0.5.2. La 0.5.1 ya esta PUBLICADA (22-12, 22:45).

## ISSUE #2 (deck_y.txt): arreglado en poc_convert.py (extraer + marca data_raw.completo); va en la 0.5.1; falta confirmacion de mrdeathjr28

## ACTUALIZAR SIN MEZCLAS: HECHO 22-12 (confirmado por el usuario en Windows: 0:34)
- tools/launcher/launcher.py: VERSIONES por parte (subir el numero al cambiar como se hace), version.txt dentro de cada carpeta de imagenes, interfaz_hd/completa.json (juegos y cantidad), carpeta_trabajo()/cambiar_carpeta() (<nombre>_nueva -> <nombre>), marcar_antiguas() para la beta 0.5 y anteriores, juego_abierto().
- Un juego no elegido conserva su interfaz con marca propia (interfaz_hd/k/version.txt) y se rehace cuando se elija.
- Al rehacer cartas_base se borra PoC Data/hd_cache/cartas_texto. PoC Data/saves nunca se toca.
- Ventana probada con Python de uv (/tmp/vtk, trae Tk): HOME=... /tmp/vtk/bin/python launcher.py con DISPLAY=:99.
- 22-12 21:03: el usuario actualizo en Windows, 6031 bien y 0 danadas. Despues se quito el repaso --reparar de la instalacion normal (solo en Verificar y reparar); ese cambio NO va en el zip de prueba que tiene.
- Notas para publicar: docs/notas_beta_0.5.1.md (el workflow ya las usa).
Publicar: la sesion NO puede crear ni editar releases (403). El workflow "Build release" crea un borrador: que lo ejecute el USUARIO (Actions > Build release > Run workflow, tag v0.5.1-beta), no lanzarlo desde la sesion.
