# Roadmap de la interfaz HD — Joey HD (sobre el port de Shinigamy19)

Actualizado: 16-12-2026.

## Cómo funciona

- El juego completo (motor, IA, efectos, pantallas) es el port de Shinigamy19. Joey HD solo cambia **cómo se ven** los gráficos.
- Cada gráfico se pide con su ruta original. Si hay versión HD en la carpeta HD (`interfaz_hd`, `cartas_hd`, `cartas_base`), se usa esa, en la misma posición y con el tamaño lógico del original.
- El HD se activa **pantalla por pantalla** (`SCREENS` en `core/hd_layer.gd`). Una pantalla se agrega cuando se revisó con capturas antes y después.
- `hd.cfg` → `todo=true` activa todas las pantallas de una vez (para probar).
- La versión HD se prepara en hilos de fondo y queda guardada en `PoC Data/hd_cache`.

## Cobertura de gráficos HD

Todos los gráficos de Joey tienen versión HD: **1689 de 1689** (carpeta `j` del Data.dat), más las 778 cartas y los cursores.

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
| 12 | Editor de mazos (Construcción de Deck) | `deck_c` | 354 | ⬜ siguiente |
| 13 | Tutorial | `tutorial` | 10 | ⬜ |
| 14 | Duelo LAN | `lan_duel` | 43 | ⬜ |

## Orden de trabajo

1. **Editor de mazos** (`deck_c`, 354 gráficos): fondos `kabegami`, filtros por idioma, iconos, ventanas de exportar/importar/sobrescribir/aviso, intercambio de cartas. Es la pantalla más grande que queda.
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
- **Opciones de Joey HD que faltan en MÁS OPCIONES:** trampas (preguntar / solas / a mano), reacciones de Joey, historial del duelo, saltar logos, reportar fallo, pestañas de Control y Teclas.
- **Fondos en pantallas anchas:** con la opción «4:3 con fondo», los costados usan el arte del port; falta decidir si llevan fondo HD.
- **Idioma de voces:** solo está la voz en español; falta convertir `voice_eng.dat` para elegir inglés.
