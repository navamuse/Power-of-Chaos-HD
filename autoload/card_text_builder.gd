extends Node
## Joey HD: genera en segundo plano las cartas HD con el texto reescrito (CardText del proyecto
## Joey HD: carta base sin texto + fuentes TCG). Nombres y linea de tipo en ingles, descripcion en
## el idioma del juego (decisiones de Joey HD). Las guarda en PoC Data/hd_cache/cartas_texto/<idioma>.
## Mientras una carta no esta lista se ve la de cartas_hd.

const LANGS := ["eng", "spa", "fra", "ger", "ita"]
const PAUSE := 0.15   # segundos entre cartas (solo en menus: en el duelo se detiene)

var running := false
var total := 0
var done := 0
var _ct: CardText
var _cards := {}
var _lang := ""


func _ready() -> void:
	_start.call_deferred()


# --- esperas que se pueden soltar al cerrar -----------------------------------------------------
# Salir mientras se generaba una carta dejaba la tarea esperando un temporizador; el motor la liberaba
# cuando ya habia apagado GDScript y el proceso se caia (Quiver Launcher lo mostraba como "crashed").
signal _wake
var _wake_at := 0
var _stop := false
var fast := false   # exportar para Android: sin pausas entre cartas


func _wait(seconds: float) -> void:
	if _stop:
		return
	if fast:
		seconds = 0.0
	_wake_at = Time.get_ticks_msec() + int(seconds * 1000.0)
	await _wake


func _process(_delta: float) -> void:
	if _wake_at > 0 and Time.get_ticks_msec() >= _wake_at:
		_wake_at = 0
		_wake.emit()


func _exit_tree() -> void:
	_stop = true
	_wake_at = 0
	_wake.emit()


func _start() -> void:
	if not HdLayer._scanned:
		HdLayer.setup(Paths.storage_dir)
	if HdLayer.root == "" or Paths.cmdline_value("card-text") == "off":
		return
	var base := HdLayer.root.path_join("cartas_base")
	if not DirAccess.dir_exists_absolute(base):
		print("HD: sin cartas_base, se usan las cartas de cartas_hd")
		return
	var parsed: Variant = null
	for candidate in [HdLayer.root.path_join("cartas.json"), HdLayer.root.path_join("data/cartas.json")]:
		if FileAccess.file_exists(candidate):
			parsed = JSON.parse_string(FileAccess.get_file_as_string(candidate))
			break
	if not parsed is Array:
		print("HD: sin cartas.json, se usan las cartas de cartas_hd")
		return
	CardText.english_quotes(parsed)
	for card: Dictionary in parsed:
		_cards[str(card.get("archivo", "")).to_lower()] = card
	_ct = CardText.new()
	add_child(_ct)
	_ct.setup(base)
	_run()


## Cartas que se estan mostrando ahora y todavia no tienen su version con texto: van primero.
var _prio: Array = []


## Lo llama HdLayer cuando una carta se muestra sin su version con texto.
func pedir(stem: String) -> void:
	stem = stem.to_lower()
	if _cards.has(stem) and not _prio.has(stem):
		_prio.push_front(stem)


func _nlang() -> String:
	return "eng" if CardDB.ENGLISH_NAMES else _lang


## Vuelve a revisar (cambio de idioma, de nombres o de carpeta HD): genera solo lo que falte.
func restart() -> void:
	if running:
		return
	if _ct != null and _ct.base_dir == HdLayer.root.path_join("cartas_base"):
		_run()
		return
	if _ct != null:
		_ct.queue_free()
		_ct = null
	_cards.clear()
	_start()


func _in_duel() -> bool:
	var screen: Node = Game._screen
	if screen == null or not is_instance_valid(screen) or screen.get_script() == null:
		return false
	return str(screen.get_script().resource_path).begins_with("res://ui/duel/")


func _run() -> void:
	running = true
	while true:
		_lang = Assets.text_language()
		if _lang not in LANGS:
			_lang = "eng"
		var out := CardTextCache.dir(_lang)
		DirAccess.make_dir_recursive_absolute(out)
		var queue: Array = []
		for stem: String in _cards:
			if _ct.available(stem) and not FileAccess.file_exists(out.path_join(stem + ".png")) \
					and _cards[stem].get("clase", "") != "otro":
				queue.append(stem)
		total = queue.size()
		done = 0
		if queue.is_empty():
			break
		print("HD: generando %d cartas con texto (%s)" % [total, _lang])
		while not queue.is_empty():
			# Cada carta lee un PNG grande y la imagen de vuelta de la GPU en el hilo principal: en
			# un duelo eran tirones continuos. Durante el duelo y sus escenas se espera.
			while _in_duel():
				await _wait(1.0)
				if _stop:
					return
			var stem: String = queue[0]
			while not _prio.is_empty():
				var p: String = _prio.pop_front()
				if queue.has(p):
					stem = p
					break
			queue.erase(stem)
			if Assets.text_language() != _lang and Assets.text_language() in LANGS:
				break   # cambio de idioma: se empieza con el nuevo
			if await _ct.prepare(stem, _cards[stem], _lang, _nlang()):
				var image: Image = _ct.compose(stem, _cards[stem], _lang, _nlang())
				if image != null:
					# Guardar el PNG (lento) en un hilo de fondo; despues se avisa a Assets.
					var target := out.path_join(stem + ".png")
					var task := WorkerThreadPool.add_task(func() -> void: image.save_png(target))
					while not WorkerThreadPool.is_task_completed(task):
						await _wait(0.0)
						if _stop:
							break   # la espera de abajo deja el PNG completo antes de cerrar
					WorkerThreadPool.wait_for_task_completion(task)
					if _stop:
						return
					Assets.forget_card(stem + ".png")
			_ct.cache.clear()
			_ct.order.clear()
			done += 1
			await _wait(0.05 if not _prio.is_empty() else PAUSE)
			if _stop:
				return
		if Assets.text_language() == _lang or Assets.text_language() not in LANGS:
			break
	running = false
	print("HD: cartas con texto listas (%s)" % _lang)
