---
name: Session handoff
description: Contexto para empezar la siguiente sesion
type: project
---

## Ultima sesion: 2026-12-19

### Hecho (programado; falta que el usuario lo confirme probando)
- Un solo exe "Power of Chaos HD.exe" que abre el selector de Shinigamy (Yugi/Kaiba/Joey).
- MAS OPCIONES: dentro del 4:3, pestañas con deslizador, cambios en tiempo real (HD, cartas, nombres, idioma, formato, velocidad); arreglado el trabado al pasar el mouse.
- Launcher: cache de IA compartida (imagenes identicas entre juegos se escalan una vez, ~28%), modo rapido (tile 256, -j 1:2:2, lotes de 20, activado por defecto), Crimson Text incluido (no descarga), no se cae con "Configuracion local", fix ejecutar(rapido).
- construir_exe.py actualizado (Power of Chaos HD Launcher.exe, icono reverso de carta propio, nunca fuentes TCG).
- Historial de git limpiado (sin fuentes TCG, joey.png, build/, dist/, .pyc, rutas personales ni gmail). Respaldos: respaldo_antes_limpiar.bundle y repo_limpio.bundle.

### Donde quedamos
- El usuario esta probando la instalacion completa con copias limpias de los 3 juegos (con el exe del launcher rearmado tras el fix de 'rapido').

### Lo siguiente
1. Resultados de la prueba: cache ("imagenes repetidas copiadas"), modo rapido (¿traba el PC?), revision final, selector, duelo completo de Kaiba, cartas compartidas, opciones en vivo en un duelo.
2. Crear repositorio propio en GitHub (privado primero, ej. power-of-chaos-hd; el usuario lo crea vacio) y subir joey_hd con historial limpio; luego Release con "Power of Chaos HD (exe).zip".
3. Repo viejo navamuse/joey-the-passion-hd: tiene docs/registro_sonidos_original_07-11.txt con rutas personales (pendiente decision del usuario).
