---
name: Session handoff
description: Contexto para empezar la siguiente sesion
type: project
---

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

### Lo siguiente
0b. PENDIENTE (20-12, Quiver): al terminar la instalacion, el launcher debe crear en SU propia carpeta (la que instala Quiver, p. ej. Z:\QuiverLauncher4\data\apps\YuGiOhPowerOfChaos-...) un "Power of Chaos HD.exe" que abra el juego instalado donde el jugador eligio (acceso directo/lanzador), para poder jugar desde Quiver aunque se instale en otra parte.
0. BUG visto por el usuario (19-12): algunos fondos de Joey salen verdes cuando aparece Joey con sus reacciones. Revisar la clave verde (fix_green.py, solo Joey) y como la capa HD aplica la transparencia del original a esas caras/fondos. Hacerlo junto con las reacciones de Joey.
1. Resultados de la prueba: cache ("imagenes repetidas copiadas"), modo rapido (¿traba el PC?), revision final, selector, duelo completo de Kaiba, cartas compartidas, opciones en vivo en un duelo.
2. Crear repositorio propio en GitHub (privado primero, ej. power-of-chaos-hd; el usuario lo crea vacio) y subir joey_hd con historial limpio; luego Release con "Power of Chaos HD (exe).zip".
3. Repo viejo navamuse/joey-the-passion-hd: tiene docs/registro_sonidos_original_07-11.txt con rutas personales (pendiente decision del usuario).
