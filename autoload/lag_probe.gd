extends Node
## Cuando el juego lleva 3 segundos por debajo de 30 FPS en un duelo, busca la causa una sola vez por
## duelo: separa codigo, dibujo y tarjeta grafica, y apaga cada pieza unos cuadros para ver cual la
## devuelve. Escribe en PoC Data/diagnostico_fps.txt. No cambia nada del duelo.
const LIMIT := 30.0
const FRAMES := 6

class Mark extends Node:
	var run: Callable
	func _process(_delta: float) -> void: run.call()

var _slow := 0.0
var _busy := false
var _done_for: Node = null
var _start := 0
var _script_ms := 0.0
var _runs := 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	if DisplayServer.get_name() == "headless" or OS.has_feature("mobile"):
		set_process(false)
		return
	var first := Mark.new()
	first.process_priority = -1000000
	first.process_mode = Node.PROCESS_MODE_ALWAYS
	first.run = func() -> void: _start = Time.get_ticks_usec()
	var last := Mark.new()
	last.process_priority = 1000000
	last.process_mode = Node.PROCESS_MODE_ALWAYS
	last.run = _frame_end
	add_child(first)
	add_child(last)


## PoC Data/consumo.txt: cada 30 segundos, lo que gasta el juego y lo que tiene ocupada la tarjeta en
## total (los demas programas incluidos). Se pregunta en un hilo para no frenar el duelo.
const EVERY := 30.0
var _clock := 25.0
var _use: FileAccess
var _asking := false
var _peak := {"ram": 0, "video": 0}

func _consumption(delta: float) -> void:
	_clock += delta
	if _clock < EVERY or _asking: return
	_clock = 0.0
	_asking = true
	var screen := "-"
	if is_instance_valid(Game._screen) and Game._screen.get_script() != null:
		screen = str(Game._screen.get_script().resource_path).get_file().get_basename()
	var info := {"t": Time.get_ticks_msec() / 1000.0, "fps": Engine.get_frames_per_second(), "where": Game.current_game + "/" + screen,
			"video": int(Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576), "free": int(OS.get_memory_info().get("free", 0) / 1048576),
			"nvidia": RenderingServer.get_video_adapter_name().containsn("nvidia")}
	FpsGuard.ask(_ask_use.bind(info["nvidia"]), func(answer: Dictionary) -> void:
		info.merge(answer)
		_write_use(info))


static func _ask_use(nvidia: bool) -> Dictionary:
	var answer := {"ram": _process_ram()}
	var out := []
	if nvidia and OS.execute("nvidia-smi", ["--query-gpu=memory.used,memory.total,utilization.gpu,temperature.gpu", "--format=csv,noheader,nounits"], out) == 0:
		answer["card"] = str(out[0]).strip_edges().split("\n")[0].split(",")
	return answer


## RAM de este proceso en MB (0 si no se pudo leer).
static func _process_ram() -> int:
	if OS.get_name() == "Windows":
		var out := []
		if OS.execute("tasklist", ["/FI", "PID eq %d" % OS.get_process_id(), "/FO", "CSV", "/NH"], out) != 0 or out.is_empty(): return 0
		# "nombre","pid","sesion","n","812.345 KB": los separadores cambian con el idioma.
		var digits := ""
		for c in str(out[0]).strip_edges().trim_suffix("\"").get_slice(",\"", 4):
			if c >= "0" and c <= "9": digits += c
		return int(digits) / 1024
	var lines := []
	if OS.execute("ps", ["-o", "rss=", "-p", str(OS.get_process_id())], lines) == 0 and not lines.is_empty(): return int(str(lines[0]).strip_edges()) / 1024
	return 0


func _write_use(info: Dictionary) -> void:
	_asking = false
	if _use == null:
		_use = FileAccess.open(Paths.storage_dir.path_join("consumo.txt"), FileAccess.WRITE)
		if _use == null: return
		_use.store_line("Cada 30 s. ram_juego y video_juego: solo Power of Chaos HD. tarjeta: memoria ocupada por TODOS los programas.")
	_peak["ram"] = maxi(_peak["ram"], info["ram"])
	_peak["video"] = maxi(_peak["video"], info["video"])
	var card := ""
	if info.has("card") and info["card"].size() >= 4:
		var c: PackedStringArray = info["card"]
		card = "  tarjeta=%s de %s MB  uso=%s%%  grados=%s" % [c[0].strip_edges(), c[1].strip_edges(), c[2].strip_edges(), c[3].strip_edges()]
	_use.store_line("%7.1fs  %-28s %3d FPS  ram_juego=%d MB  video_juego=%d MB%s  ram_libre=%d MB  (maximos: ram %d, video %d)" % [info["t"], info["where"],
			info["fps"], info["ram"], info["video"], card, info["free"], _peak["ram"], _peak["video"]])
	_use.flush()


func _frame_end() -> void:
	_script_ms = (Time.get_ticks_usec() - _start) / 1000.0


func _process(delta: float) -> void:
	_consumption(delta / maxf(Engine.time_scale, 0.001))
	if _busy or _runs >= 4 or FpsGuard.busy or FpsGuard.runs == 0 or FpsGuard.last_fix != "": return
	var screen: Node = Game._screen
	if screen == null or not is_instance_valid(screen) or screen == _done_for or not "_visual" in screen \
			or screen._visual == null or PortOptions.panel_open() or not DisplayServer.window_is_focused():
		_slow = 0.0
		return
	var real := delta / maxf(Engine.time_scale, 0.001)
	_slow = _slow + real if real > 1.0 / LIMIT else 0.0
	if _slow > 3.0:
		_done_for = screen
		_slow = 0.0
		_run(screen)


func _line(text: String) -> void:
	FpsGuard._line(text)


func _measure(tag: String) -> float:
	for i in 2: await get_tree().process_frame
	var total := []
	var script := []
	var cpu := []
	var gpu := []
	var views: Array = [get_tree().root.get_viewport_rid()]
	if is_instance_valid(Game._screen_host): views.append(Game._screen_host._viewport.get_viewport_rid())
	for i in FRAMES:
		var t := Time.get_ticks_usec()
		await get_tree().process_frame
		total.append((Time.get_ticks_usec() - t) / 1000.0)
		script.append(_script_ms)
		var c := 0.0
		var g := 0.0
		for view: RID in views:
			c += RenderingServer.viewport_get_measured_render_time_cpu(view)
			g += RenderingServer.viewport_get_measured_render_time_gpu(view)
		cpu.append(c)
		gpu.append(g)
	for list: Array in [total, script, cpu, gpu]: list.sort()
	var m := FRAMES / 2
	_line("%-44s cuadro=%6.1f ms  codigo=%6.1f  dibujo_cpu=%6.1f  tarjeta=%6.1f" % [tag, total[m], script[m], cpu[m], gpu[m]])
	return total[m]


func _run(screen: Node) -> void:
	_busy = true
	_runs += 1
	var views: Array = [get_tree().root.get_viewport_rid()]
	if is_instance_valid(Game._screen_host): views.append(Game._screen_host._viewport.get_viewport_rid())
	for view: RID in views: RenderingServer.viewport_set_measure_render_time(view, true)
	_line("== %s  %s  imagen=%s  calidad=%s  cartas=%s  voz=%s  raton=%d %s  modo=%d  hz=%.0f" % [Game.current_game,
			RenderingServer.get_video_adapter_name(), LauncherSettings.aspect, PortOptions.get_value("quality", "hd"),
			PortOptions.get_value("cards", "default"), Assets.voice_override, Input.mouse_mode, get_viewport().get_mouse_position().round(),
			get_window().mode, DisplayServer.screen_get_refresh_rate()])
	var base := await _measure("todo")
	var pieces: Array = []
	var host: Node = Game._screen_host
	if is_instance_valid(host):
		for item: Array in [["rival", host._strip], ["decoracion", host._decor], ["sombra", host._shade]]:
			if item[1] != null: pieces.append(item)
	pieces.append_array([["contador y botones", PortOptions], ["lupa", Lupa]])
	if is_instance_valid(Game._mobile_pointer): pieces.append(["tactil", Game._mobile_pointer])
	for child in screen.get_children():
		if child is CanvasItem and child.visible:
			var script: Script = child.get_script()
			pieces.append(["mesa: " + (script.resource_path.get_file() if script != null else child.get_class() + " " + str(child.get_index())), child])
	for item: Array in pieces:
		if not is_instance_valid(screen) or screen != Game._screen: break
		if not is_instance_valid(item[1]): continue
		var node: Node = item[1]
		var shown: bool = node.visible
		var processing := node.is_processing()
		node.visible = false
		node.set_process(false)
		var ms := await _measure("sin " + item[0])
		if is_instance_valid(node):
			node.visible = shown
			node.set_process(processing)
		if ms < base * 0.6: _line("   >>> ESTA PIEZA ES LA LENTA: " + str(item[0]))
	if is_instance_valid(screen) and screen == Game._screen:
		screen.set_process(false)
		await _measure("sin codigo del duelo")
		if is_instance_valid(screen): screen.set_process(true)
	await _measure("todo otra vez")
	for view: RID in views: RenderingServer.viewport_set_measure_render_time(view, false)
	_busy = false
