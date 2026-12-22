---
name: Session handoff
description: Contexto para empezar la siguiente sesion
type: project
---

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

## MANANA: ACTUALIZAR SIN MEZCLAS (pedido 22-12, 01:45; NADA programado todavia)
Pedido: "quiero que lo viejo desaparezca y vaya quedando lo nuevo cada que actualicemos".
Plan (tools/launcher/launcher.py):
- Guardar en importado.json la version y el motor (cugan/esrgan/sin-ia) con que se hizo cada etapa; constante VERSION por etapa.
- Interfaz: hoy SALTA los PNG existentes (joey_upscale_ui.py sin --rehacer) y por eso se mezcla. Si la version cambio: generar en interfaz_hd_nueva (se puede cancelar y continuar), y al terminar cambiarla por la vieja y borrar la vieja.
- Cartas: hoy se rehacen siempre. Si la version es la misma: joey_upscale.py --saltar y no repetir cartas_base/clasicas/glosario.
- Al rehacer cartas_base: borrar PoC Data/hd_cache/cartas_texto (CardTextCache solo mira si el archivo existe y quedarian las viejas).
- Port ("ya convertido"): reconvertir si cambia la version de poc_convert.
- Juego: comparar por contenido (hash), no por tamano. Nunca tocar PoC Data/saves.
- Instalaciones sin version: la interfaz es de Real-CUGAN solo si descargas.realcugan existe Y etapas.interfaz.segundos > 300 (si fue mas rapido, se salto y es la vieja).
- Boton: INSTALAR -> ACTUALIZAR si existe importado.json en la carpeta elegida (def revisar), textos es/en y "prev".
- Probar aqui: vieja con ESRGAN -> nueva, cancelar a la mitad, segunda vez sin cambios (debe tardar segundos), partidas intactas.
Publicar: la sesion NO puede crear ni editar releases (403). El workflow "Build release" crea un borrador: que lo ejecute el USUARIO (Actions > Build release > Run workflow, tag v0.5.1-beta), no lanzarlo desde la sesion.
