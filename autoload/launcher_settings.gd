extends Node
## Preferencias del port, independientes de los recursos y de la partida.
const ASPECTS := ["stretch", "original", "overlay"]
const FRAME_RATES := [30, 60, 90, 120, 144, 240, 0] # 0: frecuencia del monitor actual.
const FULLSCREEN_MODES := [Window.MODE_FULLSCREEN, Window.MODE_EXCLUSIVE_FULLSCREEN]
var aspect := "stretch"
## De fabrica 60 en PC: la tarjeta trabaja bastante menos que a 144 (24-12-2026). Quien ya eligio otro
## valor lo conserva. En el telefono manda la pantalla.
var default_fps := 0 if OS.has_feature("mobile") else 60
var frame_rate := default_fps
var simulation_speed := 1.0
var fast_play := false
var improved_card_texts := false
var fullscreen_mode := Window.MODE_WINDOWED
var windowed_mode := Window.MODE_MAXIMIZED
var _refresh_clock := 0.0

func _ready() -> void:
	reload_preferences()
	apply_timing()

func reload_preferences() -> void:
	var config := ConfigFile.new()
	config.load(Paths.settings_path())
	# "stretch" ya no estira: centra el juego y decora los costados (pedido 24-12-2026).
	aspect = str(config.get_value("launcher", "aspect", "stretch"))
	if aspect not in ASPECTS: aspect = "stretch"
	frame_rate = int(config.get_value("launcher", "fps", default_fps))
	if frame_rate not in FRAME_RATES: frame_rate = default_fps
	simulation_speed = float(config.get_value("launcher", "simulation_speed", 1.0))
	if simulation_speed not in [1.0, 2.0]: simulation_speed = 1.0
	fast_play = bool(config.get_value("launcher", "fast_play", false))
	improved_card_texts = bool(config.get_value("launcher", "improved_card_texts", false))
	fullscreen_mode = int(config.get_value("launcher", "fullscreen_mode", Window.MODE_WINDOWED)) as Window.Mode
	if fullscreen_mode not in [Window.MODE_FULLSCREEN, Window.MODE_EXCLUSIVE_FULLSCREEN]:
		fullscreen_mode = Window.MODE_WINDOWED
	windowed_mode = Window.MODE_WINDOWED if config.get_value("launcher", "windowed_mode", Window.MODE_MAXIMIZED) == Window.MODE_WINDOWED else Window.MODE_MAXIMIZED

func save_preferences() -> void:
	var config := ConfigFile.new()
	config.load(Paths.settings_path())
	# El formato que puso la proteccion contra bajones es solo para esta sesion.
	config.set_value("launcher", "aspect", guard_aspect if guard_aspect != "" and aspect == "original" else aspect)
	config.set_value("launcher", "fps", frame_rate)
	config.set_value("launcher", "simulation_speed", simulation_speed)
	config.set_value("launcher", "fast_play", fast_play)
	config.set_value("launcher", "improved_card_texts", improved_card_texts)
	var error := config.save(Paths.settings_path())
	if error != OK: push_error("No se pudieron guardar los ajustes: " + error_string(error))
	apply_timing()

func toggle_fullscreen(window: Window) -> void:
	if window.mode in FULLSCREEN_MODES:
		set_display_mode(window, windowed_mode)
	else:
		set_display_mode(window, Window.MODE_FULLSCREEN)

func set_display_mode(window: Window, mode: Window.Mode) -> void:
	var fullscreen := mode in FULLSCREEN_MODES
	if fullscreen and window.mode in [Window.MODE_WINDOWED, Window.MODE_MAXIMIZED]:
		windowed_mode = window.mode
	window.mode = mode
	if OS.has_feature("mobile") or DisplayServer.get_name() == "headless":
		return
	fullscreen_mode = mode if fullscreen else Window.MODE_WINDOWED
	var config := ConfigFile.new()
	config.load(Paths.settings_path())
	config.set_value("launcher", "fullscreen_mode", fullscreen_mode)
	config.set_value("launcher", "windowed_mode", windowed_mode)
	var error := config.save(Paths.settings_path())
	if error != OK: push_error("No se pudo guardar el modo de pantalla: " + error_string(error))

func gameplay_aspect() -> int:
	return Window.CONTENT_SCALE_ASPECT_KEEP   # ningun formato deforma la imagen

func display_fps() -> int:
	if DisplayServer.get_name() == "headless": return 60
	var rate := DisplayServer.screen_get_refresh_rate(get_window().current_screen)
	return roundi(rate) if rate > 0.0 else 60

## Tope del modo Display. En moviles solo manda VSync: las pantallas adaptativas (90/120 Hz)
## informan la frecuencia del momento, a menudo 60 al arrancar, y fijar ese tope impedia que el
## sistema subiera a 120 Hz. El renderer GL de Android no vota frecuencia (Swappy es solo Vulkan).
func monitor_fps_cap() -> int:
	return 0 if OS.has_feature("mobile") else display_fps()

## --max-fps en la linea de comandos (cotejos con el original a 30 Hz) manda sobre la
## preferencia del launcher. Godot consume ese argumento (no sale en get_cmdline_args) y el
## proyecto no fija max_fps: si ya vale algo al arrancar, viene de la linea de comandos.
var _cmdline_max_fps := Engine.max_fps

func _cmdline_timing() -> bool:
	return _cmdline_max_fps > 0

## Tope extra: el de la proteccion contra bajones (0 = ninguno) y 30 FPS con la ventana en segundo plano.
var guard_fps := 0
var guard_aspect := ""
var _in_background := false

func fps_cap() -> int:
	var cap := monitor_fps_cap() if frame_rate == 0 else frame_rate
	for limit: int in [guard_fps, 30 if _in_background else 0]:
		if limit > 0: cap = limit if cap <= 0 else mini(cap, limit)
	return cap

func _notification(what: int) -> void:
	if OS.has_feature("mobile") or not what in [NOTIFICATION_APPLICATION_FOCUS_IN, NOTIFICATION_APPLICATION_FOCUS_OUT]: return
	_in_background = what == NOTIFICATION_APPLICATION_FOCUS_OUT
	if is_node_ready() and not _cmdline_timing() and DisplayServer.get_name() != "headless": Engine.max_fps = fps_cap()

func apply_timing() -> void:
	if _cmdline_timing(): return
	Engine.max_fps = fps_cap()
	if DisplayServer.get_name() != "headless":
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_ENABLED if frame_rate <= display_fps() else DisplayServer.VSYNC_DISABLED)

func _process(delta: float) -> void:
	# Cambiar de monitor tambien actualiza el limite del modo Display.
	_refresh_clock += delta
	if _refresh_clock >= 1.0:
		_refresh_clock = 0.0
		if frame_rate == 0 and not _cmdline_timing(): Engine.max_fps = fps_cap()
