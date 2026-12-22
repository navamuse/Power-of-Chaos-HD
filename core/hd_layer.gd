class_name HdLayer
extends RefCounted
## Capa HD de Joey HD sobre el port de Shinigamy19.
##
## Cada grafico se sigue pidiendo con su ruta original (Assets.texture). Si existe una version
## HD (Real-ESRGAN, del proyecto Joey HD) se carga esa, con la transparencia del original y con
## el tamano LOGICO del original (set_size_override): el resto del port no nota la diferencia,
## solo se ve con mas detalle porque la ventana se dibuja a su resolucion real.
##
## Carpeta HD (por orden): --hd=RUTA, [hd] dir= en PoC Data/hd.cfg, PoC Data/hd.
##   interfaz_hd/j/...      graficos de Joey (misma ruta que j\ del Data.dat)
##   interfaz_hd/cursor/... cursores
##   cartas_hd/<arte>.png   cartas grandes; tambien se usan reducidas en el campo (decision de
##                          Joey HD: no se usan las minis HD)
##   cartas_texto/<idioma>/<arte>.png  cartas con el texto reescrito (las genera CardTextCache)
## Los graficos con transparencia se procesan una vez y se guardan en <hd>/cache.

static var root := ""
static var _index := {}          # ruta relativa en minusculas -> ruta absoluta
static var _scanned := false
static var cap := 0.0
static var enabled := true
## Pantallas con HD ya revisado (se van agregando de a una). hd.cfg: [hd] todo=true activa todo.
const SCREENS := ["joey/", "yugi/", "kaiba/",
		"common/card/",
		"common/mini/", "common/cursor/"]
## Carpeta de cada juego dentro de interfaz_hd (como en su Data.dat).
const GAME_LETTER := {"joey": "j", "yugi": "y", "kaiba": "k"}

## Graficos cuya version HD se ve peor que el original (revision automatica): se deja el original.
const KEEP_ORIGINAL: Array[String] = []
static var all_screens := false
static var loaded := 0
static var classic := false   # cartas clasicas (estilo anime) de cartas_clasicas


static func setup(storage_dir: String) -> void:
	_scanned = true
	_index.clear()
	root = Paths.cmdline_value("hd")
	if root == "":
		var config := ConfigFile.new()
		if config.load(storage_dir.path_join("hd.cfg")) == OK:
			root = str(config.get_value("hd", "dir", ""))
			enabled = bool(config.get_value("hd", "enabled", true))
			all_screens = bool(config.get_value("hd", "todo", false))
	if root == "":
		root = storage_dir.path_join("hd")
	if Paths.cmdline_value("hd") == "off":
		enabled = false
	enabled = enabled and PortOptions.get_value("quality", "hd") == "hd"
	if not enabled or not DirAccess.dir_exists_absolute(root):
		_title("HD: NO ENCONTRADO (%s)" % (root if enabled else "desactivado"))
		root = ""
		return
	for folder in ["interfaz_hd", "cartas_hd", "cartas_texto", "cartas_clasicas"]:
		_scan(root.path_join(folder), folder)
	cap = cap_for_screen()
	print("HD: %s (%d archivos, hasta %dx)" % [root, _index.size(), int(cap)])
	_title("HD: %d archivos" % _index.size() if _index.size() > 0 else "HD: carpeta sin interfaz_hd ni cartas_hd (%s)" % root)


static func _title(text: String) -> void:
	if DisplayServer.get_name() != "headless":
		DisplayServer.window_set_title("Power of Chaos HD  |  " + text)


## Factor util segun la pantalla (igual que Joey HD): 1080p -> 2, 1440p -> 3, 4K -> 4.
## Archivos HD encontrados (para mostrarlo en MAS OPCIONES).
static func count() -> int:
	return _index.size()


## Carpeta HD configurada (aunque no exista).
static func configured_dir() -> String:
	var config := ConfigFile.new()
	if config.load(Paths.storage_dir.path_join("hd.cfg")) == OK:
		return str(config.get_value("hd", "dir", ""))
	return ""


## Cambia la carpeta HD (MAS OPCIONES): la guarda en hd.cfg y vuelve a buscar los archivos.
static func change_dir(dir: String) -> void:
	var path := Paths.storage_dir.path_join("hd.cfg")
	var config := ConfigFile.new()
	config.load(path)
	config.set_value("hd", "dir", dir.replace("\\", "/"))
	config.save(path)
	_scanned = false
	setup(Paths.storage_dir)
	Assets.refresh_textures()


## Graficos HD u originales (MAS OPCIONES): se cambia al momento en la pantalla actual.
static func set_enabled(value: bool) -> void:
	enabled = value
	_scanned = false
	if not value:
		root = ""
		_scanned = true
	else:
		setup(Paths.storage_dir)
	Assets.refresh_textures()


static func cap_for_screen() -> float:
	var forced := Paths.cmdline_value("hd-cap")
	if forced != "":
		return clampf(forced.to_float(), 1.0, 8.0)
	var s := DisplayServer.screen_get_size()
	if s.x <= 0 or s.y <= 0:
		return 2.0
	return clampf(ceilf(minf(s.x / 800.0, s.y / 600.0)), 2.0, 4.0)


static func _scan(abs_dir: String, rel_dir: String) -> void:
	var dir := DirAccess.open(abs_dir)
	if dir == null:
		return
	dir.list_dir_begin()
	var name := dir.get_next()
	while name != "":
		var abs_path := abs_dir.path_join(name)
		var rel := rel_dir + "/" + name
		if dir.current_is_dir():
			_scan(abs_path, rel)
		elif name.to_lower().ends_with(".png"):
			_index[rel.to_lower()] = abs_path
		name = dir.get_next()


## Ruta HD de un recurso del port (relativa a la carpeta de datos, ya resuelta a .png).
static func source_for(rel: String) -> String:
	if root == "":
		return ""
	rel = rel.to_lower()
	if not all_screens and not SCREENS.any(func(prefix: String) -> bool: return rel.begins_with(prefix)):
		return ""
	if rel in KEEP_ORIGINAL:
		return ""
	var file := rel.get_file()
	if rel.begins_with("common/card/") or rel.begins_with("common/mini/"):
		# Clasicas primero: tambien el reverso chico (mano del rival y cartas boca abajo en el campo).
		if classic and _index.has("cartas_clasicas/" + file):
			return _index["cartas_clasicas/" + file]
		if file == "card_ura.png" and rel.begins_with("common/mini/"):
			return _index.get("cartas_hd/card_ura.png", "")
		var lang := Assets.text_language()
		var composed: String = _index.get("cartas_texto/%s/%s" % [lang, file], "")
		if composed == "":
			composed = CardTextCache.composed_path(lang, file)
		if composed == "" and rel.begins_with("common/card/"):
			CardTextBuilder.pedir(file.get_basename())
		return composed if composed != "" else _index.get("cartas_hd/" + file, "")
	for game in GAME_LETTER:
		if rel.begins_with(game + "/"):
			return _index.get("interfaz_hd/%s/%s" % [GAME_LETTER[game], rel.trim_prefix(game + "/")], "")
	if rel.begins_with("common/cursor/"):
		return _index.get("interfaz_hd/cursor/" + file, "")
	return ""


## Textura para un recurso con version HD, o null si no la tiene. Devuelve al instante una
## textura con el grafico ORIGINAL; la version HD se prepara en hilos de fondo (cargar, reducir,
## transparencia) y reemplaza la imagen de esa misma textura cuando esta lista. Todo lo procesado
## queda en PoC Data/hd_cache, asi la proxima vez solo se lee.
static func texture(rel: String, base: Image, base_path := "") -> Texture2D:
	var tex := ImageTexture.new()
	return tex if retexture(tex, rel, base, base_path) else null


static var _job_id := 0


## Lo mismo sobre una textura que ya existe (MAS OPCIONES en vivo). false si no hay version HD
## (la textura no se toca). Un trabajo viejo de esa textura que termine despues se descarta.
static func retexture(tex: ImageTexture, rel: String, base: Image, base_path := "") -> bool:
	if not _scanned:
		setup(Paths.storage_dir)
	var source := source_for(rel)
	if Paths.cmdline_value("hd-log") == "true":
		print("HD-LOG %s %s" % [rel, "hd" if source != "" else "-"])
	if source == "":
		tex.set_meta("hd_job", -1)
		return false
	var keyed := base.detect_alpha() != Image.ALPHA_NONE
	var shown := base.duplicate() as Image
	if keyed:
		shown.fix_alpha_edges()
	tex.set_image(shown)
	tex.set_size_override(base.get_size())
	# Los sitios que leen pixeles (mascaras, fuentes de numeros) leen el original.
	tex.set_meta("base_image", base)
	tex.set_meta("hd", true)
	_job_id += 1
	tex.set_meta("hd_job", _job_id)
	# La cache depende tambien del ORIGEN (clasica / HD / con texto): si no, al cambiar a cartas
	# clasicas se volvia a cargar la version normal guardada con el mismo nombre.
	var cached := Paths.storage_dir.path_join("hd_cache/graficos").path_join(
			rel.get_basename() + "@%d_%s.png" % [int(cap), source.md5_text().left(8)])
	_enqueue({"tex": tex, "id": _job_id, "source": source, "base": base, "base_path": base_path, "keyed": keyed,
			"cached": cached, "size": base.get_size()})
	return true


# --- hilos de fondo ----------------------------------------------------------------------------
const WORKERS := 2
static var _queue: Array = []
static var _mutex := Mutex.new()
static var _semaphore := Semaphore.new()
static var _threads: Array[Thread] = []
static var _stop := false


## Al cerrar el juego: termina los hilos de fondo.
static func shutdown() -> void:
	_stop = true
	for i in _threads.size():
		_semaphore.post()
	for thread in _threads:
		thread.wait_to_finish()
	_threads.clear()


static func _enqueue(job: Dictionary) -> void:
	if _threads.is_empty():
		for i in WORKERS:
			var thread := Thread.new()
			thread.start(_worker, Thread.PRIORITY_LOW)
			_threads.append(thread)
	_mutex.lock()
	_queue.append(job)
	_mutex.unlock()
	_semaphore.post()


static func _worker() -> void:
	while true:
		_semaphore.wait()
		if _stop:
			return
		_mutex.lock()
		var job: Dictionary = _queue.pop_front() if not _queue.is_empty() else {}
		_mutex.unlock()
		if job.is_empty():
			continue
		var image := _prepare(job)
		if image != null:
			_finish.call_deferred(job["tex"], image, job["size"], job["id"])


static func _prepare(job: Dictionary) -> Image:
	var cached: String = job["cached"]
	var source: String = job["source"]
	var base_path: String = job["base_path"]
	var keyed: bool = job["keyed"]
	var image: Image = null
	if keyed and FileAccess.file_exists(cached) \
			and FileAccess.get_modified_time(cached) >= FileAccess.get_modified_time(source) \
			and (base_path == "" or FileAccess.get_modified_time(cached) >= FileAccess.get_modified_time(base_path)):
		image = Image.load_from_file(cached)
	if image == null:
		image = Image.load_from_file(source)
		if image == null:
			return null
		var target := Vector2i(Vector2(job["size"]) * cap)
		if image.get_width() > target.x or image.get_height() > target.y:
			image.resize(target.x, target.y, Image.INTERPOLATE_LANCZOS)
		if keyed:
			_apply_alpha(image, job["base"])
			DirAccess.make_dir_recursive_absolute(cached.get_base_dir())
			image.save_png(cached)
	image.generate_mipmaps()
	return image


static func _finish(tex: ImageTexture, image: Image, size: Vector2i, id := -2) -> void:
	if not is_instance_valid(tex) or (id != -2 and int(tex.get_meta("hd_job", id)) != id):
		return
	tex.set_image(image)
	tex.set_size_override(size)
	loaded += 1


## Transparencia del original llevada al tamano HD (bordes suaves) + quita el verde de la clave
## que Real-ESRGAN mezclo en los bordes (misma regla que Joey HD: g >= 170 y g - max(r, b) > 110).
static func _apply_alpha(image: Image, base: Image) -> void:
	image.convert(Image.FORMAT_RGBA8)
	var mask := base.duplicate() as Image
	mask.convert(Image.FORMAT_RGBA8)
	mask.resize(image.get_width(), image.get_height(), Image.INTERPOLATE_BILINEAR)
	var d := image.get_data()
	var m := mask.get_data()
	var i := 0
	var n := d.size()
	while i < n:
		var a: int = m[i + 3]
		if a < 255:
			var r: int = d[i]
			var g: int = d[i + 1]
			var b: int = d[i + 2]
			if a < 8 or (g >= 170 and g - maxi(r, b) > 110):
				a = 0
		if a == 0:
			d[i] = 0
			d[i + 1] = 0
			d[i + 2] = 0
		d[i + 3] = a
		i += 4
	image.set_data(image.get_width(), image.get_height(), false, Image.FORMAT_RGBA8, d)


## Imagen para leer pixeles: la del original si la textura es HD.
static func image_of(tex: Texture2D) -> Image:
	if tex == null:
		return null
	if tex.has_meta("base_image"):
		return tex.get_meta("base_image")
	return tex.get_image()
