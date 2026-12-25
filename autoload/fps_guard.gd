extends Node
## Proteccion contra el bajon que deja lento todo el PC (24-12-2026): si un duelo que iba bien cae y
## se queda por debajo de 20 FPS, aligera el juego por pasos hasta que se recupera y anota en
## PoC Data/diagnostico_fps.txt que paso lo arreglo y como estaba la tarjeta (memoria, uso, reloj).
## Un equipo que siempre fue lento no la activa: antes tuvo que ir bien en ese mismo duelo.
const HOLD := 2.0        # segundos lento antes de actuar
const SETTLE := 2.5      # segundos para ver si un paso sirvio
const MAX_RUNS := 3
const TEXT := {
	"s": "Tarjeta gráfica saturada: gráficos aligerados",
	"e": "Graphics card overloaded: graphics reduced",
	"f": "Carte graphique saturée : graphismes allégés",
	"g": "Grafikkarte überlastet: Grafik reduziert",
	"i": "Scheda video satura: grafica ridotta",
}
var good_fps := 45.0
var slow_fps := 20.0
var need_focus := true
var busy := false
var runs := 0
var last_fix := ""
var _screen: Node = null
var _good := 0.0
var _slow := 0.0
var _file: FileAccess
var _started := false
var _last := 0
var _undo := []   # [duelo aligerado, formato, si usaba HD]


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	if DisplayServer.get_name() == "headless" or OS.has_feature("mobile"): set_process(false)


func _in_duel() -> bool:
	var screen: Node = Game._screen
	return screen != null and is_instance_valid(screen) and "_visual" in screen and screen._visual != null \
			and not PortOptions.panel_open() and (DisplayServer.window_is_focused() or not need_focus)


func _process(_delta: float) -> void:
	# Reloj real: el delta del motor viene recortado cuando un cuadro tarda mucho.
	var now := Time.get_ticks_usec()
	var real := (now - _last) / 1000000.0
	_last = now
	if not _jobs.is_empty(): _collect()
	if busy: return
	# Al salir del duelo aligerado vuelve la calidad; a la tercera vez se queda asi.
	if not _undo.is_empty() and Game._screen != _undo[0] and runs < MAX_RUNS: _restore(_undo[1], _undo[2])
	if not _in_duel():
		_slow = 0.0
		return
	if Game._screen != _screen:
		_screen = Game._screen
		_good = 0.0
		_slow = 0.0
		if not _started:
			_started = true
			_card("al empezar el primer duelo")
	if real < 1.0 / good_fps: _good += real
	# Un tiron suelto (mas de un segundo) no cuenta como lentitud sostenida.
	if real > 1.0 / slow_fps and real < 1.0: _slow += real
	else: _slow = 0.0
	if _slow > HOLD and _good > 5.0 and runs < MAX_RUNS: _protect()


func _line(text: String) -> void:
	if _file == null: _file = FileAccess.open(Paths.storage_dir.path_join("diagnostico_fps.txt"), FileAccess.WRITE)
	if _file != null:
		_file.store_line("%7.1fs  %s" % [Time.get_ticks_msec() / 1000.0, text])
		_file.flush()


## Preguntas a otros programas, en un hilo propio que siempre se espera: una tarea suelta de
## WorkerThreadPool sin esperar corrompia la memoria al cerrar el juego.
var _jobs: Array = []   # [hilo, a quien avisar]

func ask(work: Callable, done: Callable) -> void:
	var thread := Thread.new()
	if thread.start(work, Thread.PRIORITY_LOW) == OK: _jobs.append([thread, done])


func _collect() -> void:
	for i in range(_jobs.size() - 1, -1, -1):
		if _jobs[i][0].is_alive(): continue
		var job: Array = _jobs[i]
		_jobs.remove_at(i)
		job[1].call(job[0].wait_to_finish())


func _exit_tree() -> void:
	for job: Array in _jobs: job[0].wait_to_finish()
	_jobs.clear()


## Estado de la tarjeta segun el controlador de NVIDIA (nvidia-smi viene con el).
func _card(when: String) -> void:
	if OS.get_name() != "Windows" or not RenderingServer.get_video_adapter_name().containsn("nvidia"): return
	ask(_smi, func(value: String) -> void:
		_line("tarjeta %s: memoria usada, total, uso, reloj, reloj memoria, grados, estado = %s" % [when, value]))


static func _smi() -> String:
	var out := []
	var code := OS.execute("nvidia-smi", ["--query-gpu=memory.used,memory.total,utilization.gpu,clocks.gr,clocks.mem,temperature.gpu,pstate",
			"--format=csv,noheader"], out)
	return str(out[0]).strip_edges() if code == 0 and not out.is_empty() else "sin datos (%d)" % code


## Milisegundos por cuadro (mediana) despues de dejar que el cambio haga efecto.
func _measure() -> float:
	var until := Time.get_ticks_msec() + int(SETTLE * 1000)
	var list := []
	var last := Time.get_ticks_usec()
	while Time.get_ticks_msec() < until:
		await get_tree().process_frame
		var now := Time.get_ticks_usec()
		list.append((now - last) / 1000.0)
		last = now
	list = list.slice(list.size() / 2)
	list.sort()
	return list[list.size() / 2]


func _protect() -> void:
	busy = true
	runs += 1
	_slow = 0.0
	_good = 0.0
	last_fix = ""
	_line("== BAJON en %s  imagen=%s  video=%d MB  ram_libre=%d MB  raton=%d" % [Game.current_game, LauncherSettings.aspect,
			int(Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576), int(OS.get_memory_info().get("free", 0) / 1048576), Input.mouse_mode])
	_card("durante el bajon")
	var screen: Node = Game._screen
	var aspect := LauncherSettings.aspect
	var had_hd := HdLayer.enabled and HdLayer.root != ""
	var steps := [
		["limite de 30 FPS", func() -> void:
			LauncherSettings.guard_fps = 30
			LauncherSettings.apply_timing()],
		["sin vista expandida", func() -> void:
			if aspect != "original":
				LauncherSettings.guard_aspect = aspect
				LauncherSettings.aspect = "original"
				Game.apply_aspect_live()],
		["graficos originales", func() -> void:
			if had_hd: HdLayer.set_enabled(false)],
	]
	for step: Array in steps:
		step[1].call()
		var ms := await _measure()
		if not is_instance_valid(screen) or screen != Game._screen: break
		_line("%s: %.1f ms por cuadro" % [step[0], ms])
		if ms < 1000.0 / slow_fps * 0.85:
			last_fix = step[0]
			break
	if last_fix != "":
		_line(">>> SE RECUPERO CON: " + last_fix)
		_card("ya recuperado")
		# Si basto con bajar los FPS, se queda en 30 (subirlos lo provocaria otra vez); si no, 60.
		LauncherSettings.guard_fps = 30 if last_fix == steps[0][0] else 60
		_undo = [screen, aspect, had_hd]
		_notice()
	else:
		# Ningun paso sirvio (o se salio del duelo): todo vuelve a como estaba.
		_restore(aspect, had_hd)
		_line("no se recupero con ningun paso")
	LauncherSettings.apply_timing()
	busy = false


## Todo como lo tenia el jugador (al fallar los pasos, o al salir del duelo que se aligero).
func _restore(aspect: String, had_hd: bool) -> void:
	_undo = []
	LauncherSettings.guard_fps = 0
	if LauncherSettings.guard_aspect != "" and LauncherSettings.aspect == "original" and aspect != "original":
		LauncherSettings.aspect = aspect
		Game.apply_aspect_live()
	LauncherSettings.guard_aspect = ""
	if had_hd and not HdLayer.enabled: HdLayer.set_enabled(true)
	LauncherSettings.apply_timing()


func _notice() -> void:
	var layer := CanvasLayer.new()
	layer.layer = 120
	var label := Label.new()
	label.text = TEXT.get(Assets.lang, TEXT["e"])
	label.add_theme_font_size_override("font_size", 16)
	label.add_theme_constant_override("outline_size", 5)
	label.add_theme_color_override("font_outline_color", Color.BLACK)
	label.position = Vector2(12, 8)
	layer.add_child(label)
	get_tree().root.add_child(layer)
	await get_tree().create_timer(6.0, true, false, true).timeout
	layer.queue_free()
