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
var _file: FileAccess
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


func _frame_end() -> void:
	_script_ms = (Time.get_ticks_usec() - _start) / 1000.0


func _process(delta: float) -> void:
	if _busy or _runs >= 4: return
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
	if _file == null:
		_file = FileAccess.open(Paths.storage_dir.path_join("diagnostico_fps.txt"), FileAccess.WRITE)
	if _file != null:
		_file.store_line(text)
		_file.flush()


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
