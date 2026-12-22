extends CanvasLayer
## "Preparando graficos HD": una sola vez por juego (o si cambian los graficos o la resolucion) deja
## en disco todas las imagenes HD ya reducidas y con su transparencia, como los emuladores con los
## shaders. Asi en el duelo solo se leen. Se puede saltar: lo que falte se prepara al mostrarse.

const MIN_ITEMS := 12   # con menos no vale la pena mostrar la pantalla
const TEXTS := {
	"s": ["Preparando gráficos HD", "Solo la primera vez. Así el duelo no se traba.", "Saltar"],
	"e": ["Preparing HD graphics", "Only the first time. It keeps duels smooth.", "Skip"],
	"f": ["Préparation des graphismes HD", "Seulement la première fois.", "Passer"],
	"g": ["HD-Grafiken werden vorbereitet", "Nur beim ersten Mal.", "Überspringen"],
	"i": ["Preparazione della grafica HD", "Solo la prima volta.", "Salta"],
}
static var _checked := {}

var _items: Array[Dictionary] = []
var _bar := ProgressBar.new()
var _count := Label.new()
var _next := 0
var _done := 0
var _skip := false
var _mutex := Mutex.new()
var _threads: Array[Thread] = []


static func start(game: String) -> void:
	if _checked.has(game) or DisplayServer.get_name() == "headless":
		return
	if not HdLayer._scanned:
		HdLayer.setup(Paths.storage_dir)
	if not HdLayer.enabled or HdLayer.root == "":
		return
	_checked[game] = true
	var items := HdLayer.missing_cache(game)
	if items.size() < MIN_ITEMS:
		return
	var screen: CanvasLayer = load("res://ui/launcher/hd_prepare.gd").new()
	screen._items = items
	Game.get_tree().root.add_child.call_deferred(screen)


func _ready() -> void:
	layer = 120
	process_mode = Node.PROCESS_MODE_ALWAYS
	get_tree().paused = true   # que no arranque la demostracion por debajo
	var text: Array = TEXTS.get(Assets.lang, TEXTS["e"])
	var back := ColorRect.new()
	back.color = Color(0.05, 0.035, 0.03)
	back.set_anchors_preset(Control.PRESET_FULL_RECT)
	back.mouse_filter = Control.MOUSE_FILTER_STOP
	add_child(back)
	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(center)
	var column := VBoxContainer.new()
	column.custom_minimum_size = Vector2(460, 0)
	column.add_theme_constant_override("separation", 14)
	center.add_child(column)
	for i in 2:
		var label := Label.new()
		label.text = text[i]
		label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		label.add_theme_font_size_override("font_size", 26 if i == 0 else 16)
		label.add_theme_color_override("font_color", Color(1, 0.76, 0.38) if i == 0 else Color(0.85, 0.8, 0.74))
		column.add_child(label)
	_bar.max_value = _items.size()
	_bar.custom_minimum_size = Vector2(0, 26)
	column.add_child(_bar)
	_count.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	column.add_child(_count)
	var button := Button.new()
	button.text = text[2]
	button.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	button.pressed.connect(func() -> void: _skip = true)
	column.add_child(button)
	_remove_old(Paths.storage_dir.path_join("hd_cache/graficos"))
	# La mitad de los nucleos: el resto del PC sigue respondiendo.
	for i in clampi(OS.get_processor_count() / 2, 1, 6):
		var thread := Thread.new()
		thread.start(_work, Thread.PRIORITY_LOW)
		_threads.append(thread)


## La cache de versiones anteriores (PNG) ya no se lee.
static func _remove_old(path: String) -> void:
	for file in DirAccess.get_files_at(path):
		if file.ends_with(".png") or file.ends_with(".part"):
			DirAccess.remove_absolute(path.path_join(file))
	for folder in DirAccess.get_directories_at(path):
		_remove_old(path.path_join(folder))


func _work() -> void:
	while not _skip:
		_mutex.lock()
		var index := _next
		_next += 1
		_mutex.unlock()
		if index >= _items.size():
			return
		HdLayer.build_cache(_items[index])
		_mutex.lock()
		_done += 1
		_mutex.unlock()


func _process(_delta: float) -> void:
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_bar.value = _done
	_count.text = "%d / %d" % [_done, _items.size()]
	for thread in _threads:
		if thread.is_alive():
			return
	queue_free()


func _input(event: InputEvent) -> void:
	# El titulo de abajo no recibe teclas mientras tanto (los clics los para el fondo).
	if event is InputEventKey or event is InputEventJoypadButton:
		get_viewport().set_input_as_handled()


func _exit_tree() -> void:
	_skip = true
	get_tree().paused = false
	for thread in _threads:
		if thread.is_started():
			thread.wait_to_finish()
	_threads.clear()
	if load("res://ui/duel/duel_cursor_visual.gd")._mouse_owners > 0:
		Input.mouse_mode = Input.MOUSE_MODE_HIDDEN
