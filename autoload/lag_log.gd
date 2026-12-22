extends Node
## Registro de tirones para los reportes de errores: PoC Data/rendimiento.txt. Una linea por
## fotograma de mas de 150 ms, con lo que se estaba mostrando y la memoria. Solo queda en el PC
## del jugador. Se empieza de nuevo en cada arranque y se corta a las 400 lineas.

const LIMIT_MS := 150.0
const MAX_LINES := 400

var _last := 0
var _next_state := 0
var _lines := 0
var _slow_from := 0
var _slow_frames := 0
var _next_slow := 0
var _file: FileAccess


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS


func _process(_delta: float) -> void:
	var now := Time.get_ticks_usec()
	var ms := (now - _last) / 1000.0
	var first := _last == 0
	_last = now
	if first or _lines >= MAX_LINES:
		return
	# Lentitud sostenida (menos de 40 FPS durante un segundo), aunque ningun cuadro sea un tiron.
	_slow_frames += 1
	if now - _slow_from >= 1000000:
		var fps := _slow_frames * 1000000.0 / (now - _slow_from)
		_slow_from = now
		_slow_frames = 0
		if fps < 40.0 and now > _next_slow and DisplayServer.window_is_focused():
			_next_slow = now + 3000000
			_write("LENTO %d FPS" % fps)
			return
	if ms > LIMIT_MS:
		_write("TIRON %d ms" % ms)
	elif now >= _next_state:
		_next_state = now + 30000000
		_write("estado %d FPS" % Engine.get_frames_per_second())


func _write(what: String) -> void:
	if _file == null:
		if not DirAccess.dir_exists_absolute(Paths.storage_dir):
			return
		_file = FileAccess.open(Paths.storage_dir.path_join("rendimiento.txt"), FileAccess.WRITE)
		if _file == null:
			_lines = MAX_LINES
			return
		_file.store_line("%s | %s | pantalla %s" % [RenderingServer.get_video_adapter_name(), OS.get_processor_name(), DisplayServer.screen_get_size()])
	var screen: Node = Game._screen
	var where := "-"
	var effect := "-"
	if screen != null and is_instance_valid(screen):
		if screen.get_script() != null:
			where = str(screen.get_script().resource_path).get_file().get_basename()
		var visual: Variant = screen.get("_visual")
		if visual is Object and is_instance_valid(visual) and visual.get("active") is Dictionary:
			effect = "%s/%s" % [visual.active.get("mode", "-"), visual.active.get("kind", "-")]
			for overlay in visual.get("overlays"):
				effect += "+" + str(overlay["event"].get("mode", "?"))
			if not visual.get("_sacrifice").is_empty(): effect += "+marcas%d" % visual.get("_sacrifice").size()
			if not visual.get("_chain").is_empty(): effect += "+cadena%d" % visual.get("_chain").size()
		var duel: Variant = screen.get("_duel")
		if duel is Object and is_instance_valid(duel) and duel.get("dialog_open") is Dictionary:
			if not duel.dialog_open.is_empty(): effect += "+cuadro"
			if not duel.list_open.is_empty(): effect += "+lista"
	# codigo: ms por cuadro de scripts; si es bajo y va lento, lo que tarda es el dibujo (GPU/driver).
	_file.store_line("%7.1fs  %-16s  %s/%s  efecto=%s  codigo=%.1f ms  dibujos=%d  nodos=%d  video=%d MB  ram_libre=%d MB  cartas=%d/%d  cola_hd=%d" % [
		_last / 1000000.0, what, Game.current_game, where, effect,
		Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0,
		int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)),
		int(Performance.get_monitor(Performance.OBJECT_NODE_COUNT)),
		int(Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576),
		int(OS.get_memory_info().get("free", 0) / 1048576),
		CardTextBuilder.done, CardTextBuilder.total, HdLayer._queue.size()])
	_file.flush()
	_lines += 1
