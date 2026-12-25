class_name HdLayer
extends RefCounted
## Capa HD de Joey HD sobre el port de Shinigamy19.
##
## Cada grafico se sigue pidiendo con su ruta original (Assets.texture). Si existe una version
## HD (Real-ESRGAN, del proyecto Joey HD) se carga esa, con la transparencia del original y con
## el tamano LOGICO del original (set_size_override): el resto del port no nota la diferencia,
## solo se ve con mas detalle porque la ventana se dibuja a su resolucion real.
##
## Carpeta HD (por orden): --hd=RUTA, [hd] dir= en PoC Data/hd.cfg, junto al juego, PoC Data/hd.
##   interfaz_hd/j/...      graficos de Joey (misma ruta que j\ del Data.dat)
##   interfaz_hd/cursor/... cursores
##   cartas_hd/<arte>.png   cartas grandes; tambien se usan reducidas en el campo (decision de
##                          Joey HD: no se usan las minis HD)
##   cartas_texto/<idioma>/<arte>.png  cartas con el texto reescrito (las genera CardTextCache)
## Los graficos con transparencia se procesan una vez y se guardan en <hd>/cache.

static var root := ""
static var _index := {}          # ruta relativa en minusculas -> ruta absoluta
static var _scanned := false
## Paquete para el telefono (core/android_export.gd): los graficos HD ya vienen reducidos y con su
## transparencia, en webp. Solo se leen: sin procesar ni guardar cache.
const READY_DIR := "hd"
static var ready := false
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
	ready = false
	if root == "" and Paths.data_dir != "" and FileAccess.file_exists(Paths.data_dir.path_join(READY_DIR + "/listo.json")):
		root = Paths.data_dir.path_join(READY_DIR)
		ready = true
	if root == "":
		var config := ConfigFile.new()
		if config.load(storage_dir.path_join("hd.cfg")) == OK:
			root = str(config.get_value("hd", "dir", ""))
			enabled = bool(config.get_value("hd", "enabled", true))
			all_screens = bool(config.get_value("hd", "todo", false))
	# La carpeta anotada puede ya no existir (instalacion movida o copiada a otro disco): se usa la que
	# esta junto al juego, sin preguntar.
	if Paths.cmdline_value("hd") == "" and not ready and (root == "" or not DirAccess.dir_exists_absolute(root.path_join("interfaz_hd"))):
		for candidate: String in [storage_dir.get_base_dir(), storage_dir.path_join("hd")]:
			if DirAccess.dir_exists_absolute(candidate.path_join("interfaz_hd")):
				root = candidate
				break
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


## Falta la carpeta HD: solo entonces MAS OPCIONES muestra el boton para elegirla.
static func missing() -> bool:
	return enabled and not ready and (root == "" or _index.is_empty())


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
		elif ready and name.to_lower().ends_with(".webp"):
			_index[rel.to_lower().trim_suffix(".webp") + ".png"] = abs_path
		name = dir.get_next()


## Ruta HD de un recurso del port (relativa a la carpeta de datos, ya resuelta a .png).
static func source_for(rel: String) -> String:
	if root == "":
		return ""
	rel = rel.to_lower()
	if rel.ends_with(".webp"):   # los originales opacos van en webp dentro del paquete
		rel = rel.trim_suffix(".webp") + ".png"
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
	tex.set_meta("hd_source", source)
	_job_id += 1
	tex.set_meta("hd_job", _job_id)
	var cached := _cache_path(rel, source)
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


## Los primeros paquetes traen las cartas clasicas en webp con nombre .png: se mira el contenido.
static func _load_ready(path: String) -> Image:
	var bytes := FileAccess.get_file_as_bytes(path)
	var image := Image.new()
	if bytes.size() > 12 and bytes.slice(0, 4).get_string_from_ascii() == "RIFF":
		return image if image.load_webp_from_buffer(bytes) == OK else null
	return image if image.load_png_from_buffer(bytes) == OK else null


static func _prepare(job: Dictionary) -> Image:
	if ready:
		var done := _load_ready(job["source"])
		if done != null:
			done.generate_mipmaps()
		return done
	var image := _load_cached(job)
	if image == null:
		image = Image.load_from_file(job["source"])
		if image == null:
			return null
		var target := Vector2i(Vector2(job["size"]) * cap)
		var reduced := image.get_width() > target.x or image.get_height() > target.y
		if reduced:
			image.resize(target.x, target.y, Image.INTERPOLATE_LANCZOS)
		if job["keyed"]:
			_apply_alpha(image, job["base"])
		if reduced or job["keyed"]:
			_save_cached(job["cached"], image)
	image.generate_mipmaps()
	return image


## La cache vale si es mas nueva que la version HD y que el original.
static func _cache_valid(cached: String, source: String, base_path: String) -> bool:
	if not FileAccess.file_exists(cached):
		return false
	var time := FileAccess.get_modified_time(cached)
	return time >= FileAccess.get_modified_time(source) \
			and (base_path == "" or time >= FileAccess.get_modified_time(base_path))


## Cache: ancho, alto, formato y los pixeles con ZSTD (se lee mucho mas rapido que un PNG).
static func _load_cached(job: Dictionary) -> Image:
	if not _cache_valid(job["cached"], job["source"], job["base_path"]):
		return null
	var file := FileAccess.open(job["cached"], FileAccess.READ)
	if file == null or file.get_length() < 20 or file.get_32() != CACHE_MAGIC:
		return null
	var w := file.get_32()
	var h := file.get_32()
	var format := file.get_32()
	var size := file.get_32()
	if w == 0 or h == 0 or w > 8192 or h > 8192 or not format in [Image.FORMAT_RGB8, Image.FORMAT_RGBA8] \
			or size != w * h * (4 if format == Image.FORMAT_RGBA8 else 3):
		return null
	var data := file.get_buffer(file.get_length() - 20).decompress(size, FileAccess.COMPRESSION_ZSTD)
	if data.size() != size:
		return null
	return Image.create_from_data(w, h, false, format, data)


static func _save_cached(path: String, image: Image) -> void:
	if not image.get_format() in [Image.FORMAT_RGB8, Image.FORMAT_RGBA8]:
		image.convert(Image.FORMAT_RGBA8)
	DirAccess.make_dir_recursive_absolute(path.get_base_dir())
	# Con otro nombre y renombrar al final: cerrar el juego a medias no deja una cache rota.
	var part := "%s.%d.part" % [path, OS.get_thread_caller_id()]
	var file := FileAccess.open(part, FileAccess.WRITE)
	if file == null:
		return
	var data := image.get_data()
	for value: int in [CACHE_MAGIC, image.get_width(), image.get_height(), image.get_format(), data.size()]:
		file.store_32(value)
	file.store_buffer(data.compress(FileAccess.COMPRESSION_ZSTD))
	var ok := file.get_error() == OK
	file.close()
	if not ok or DirAccess.rename_absolute(part, path) != OK:
		DirAccess.remove_absolute(part)


const CACHE_MAGIC := 0x31434448   # "HDC1"


static func _cache_path(rel: String, source: String) -> String:
	# El nombre depende tambien del ORIGEN (clasica / HD / con texto): si no, al cambiar a cartas
	# clasicas se volvia a cargar la version normal guardada con el mismo nombre.
	# No reutilizar la que tenia el cuadro de color.
	var mark := "k" if _leftover_key("/" + rel) != 0 else ("c" if _corner_key("/" + rel) else "")
	return Paths.storage_dir.path_join("hd_cache/graficos").path_join(
			rel.get_basename() + "@%d_%s%s.hdc" % [int(cap), source.md5_text().left(8), mark])


## Graficos HD de un juego que todavia no estan en la cache (pantalla de preparacion).
static func missing_cache(game: String) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	if root == "" or ready or not GAME_LETTER.has(game):
		return out
	var prefix := "interfaz_hd/%s/" % GAME_LETTER[game]
	for key: String in _index:
		if not key.begins_with(prefix):
			continue
		var rel := game + "/" + key.trim_prefix(prefix)
		var base_path := Paths.resources_path().path_join(rel)
		if source_for(rel) == "" or not FileAccess.file_exists(base_path):
			continue
		var cached := _cache_path(rel, _index[key])
		if not _cache_valid(cached, _index[key], base_path):
			out.append({"source": _index[key], "base_path": base_path, "cached": cached})
	return out


## Prepara uno y lo deja en disco, sin crear la textura. Se llama desde varios hilos.
static func build_cache(item: Dictionary) -> void:
	var base := load_base(item["base_path"])
	if base == null:
		return
	var job := item.duplicate()
	job["base"] = base
	job["size"] = base.get_size()
	job["keyed"] = base.detect_alpha() != Image.ALPHA_NONE
	_prepare(job)


static func _finish(tex: ImageTexture, image: Image, size: Vector2i, id := -2) -> void:
	if not is_instance_valid(tex) or (id != -2 and int(tex.get_meta("hd_job", id)) != id):
		return
	tex.set_image(image)
	tex.set_size_override(size)
	loaded += 1


## Graficos que el importador deja con el color clave a la vista (cuadro verde o morado): carpeta y
## nombre -> clave. Se quita al cargarlos, sin reinstalar. Los que ya vienen bien no cambian.
const KEY_GREEN := ["deck_c/kabegami/waku_", "tutorial/fuki/tutorial_", "duel/detail/scroll_bar", "duel/effect/jyoga_ryusi"]
const KEY_PURPLE := ["deck_c/kabegami/wakug_"]


static func _leftover_key(path: String) -> int:
	var rel := path.replace("\\", "/").to_lower()
	for game: String in GAME_LETTER:
		var at := rel.rfind("/" + game + "/")
		if at < 0:
			continue
		var inside := rel.substr(at + game.length() + 2)
		if KEY_GREEN.any(func(k: String) -> bool: return inside.begins_with(k)): return 1
		if KEY_PURPLE.any(func(k: String) -> bool: return inside.begins_with(k)): return 2
	return 0


## El original toma como transparente el color del pixel (0,0) de CADA grafico, con igualdad exacta (Kaiba:
## constructor 4854a0 = coordenada 0,0; 485eb0 guarda ese pixel como clave; 485c20 compara). El conversor solo
## reconocia unos pocos colores, y estos quedaban con su cuadro. Carpetas donde pasa y colores de esquina que son clave.
const CORNER_DIRS := {
	"yugi": ["deck_c/card_koukan/font_maisuu", "deck_c/font/font_maisuu", "deck_c/export/bar_", "deck_c/export/select_",
			"deck_c/export/w_", "deck_c/import/bar_", "deck_c/import/w_", "deck_c/overwrite/w_",
			"deck_c/replay_", "deck_c/filter_small_", "deck_c/warning/bar_", "deck_c/warning/w_",
			"duel/dialog/", "duel/effect/vija_skel", "duel/list/scroll_"],
	"kaiba": ["deck_c/card_koukan/r_", "deck_c/card_koukan/wave_", "deck_c/export/select_", "deck_c/font/font_maisuu",
			"deck_c/kabegami/back_", "deck_c/kabegami/yajirusi", "deck_c/warning/", "bust_up/blueeyes/bw_",
			"bust_up/reaction/reaction09_1", "duel/dialog/level", "duel/effect/vija_skel", "duel/list/anm/",
			"duel/match/match_bord", "deck_c/kabegami/export_", "deck_c/kabegami/import_"],
	"joey": ["bust_up/summon/", "lan_duel/no_user", "list/scroll_box"],
}
const CORNER_KEYS := [0xbf11ff, 0xb541ff, 0xb600ff, 0xc600ff, 0xff63e3, 0xff00e7, 0xff00cc, 0xea00ff, 0xed1c24, 0x0000ff,
		0x96ff00, 0x80ff00, 0x13ff00, 0x1aff03, 0x00ff18, 0x009600, 0x00f300, 0x0ee432, 0x46fa51, 0x36a300, 0x3472c9]


static func _corner_key(path: String) -> bool:
	var rel := path.replace("\\", "/").to_lower()
	for game: String in CORNER_DIRS:
		var at := rel.rfind("/" + game + "/")
		if at >= 0:
			var inside := rel.substr(at + game.length() + 2)
			return CORNER_DIRS[game].any(func(k: String) -> bool: return inside.begins_with(k))
	return false


static func _remove_corner_key(image: Image) -> void:
	var corner := image.get_pixel(0, 0)
	if corner.a8 != 255 or not ((corner.r8 << 16) | (corner.g8 << 8) | corner.b8) in CORNER_KEYS:
		return
	image.convert(Image.FORMAT_RGBA8)
	var pixels := image.get_data().to_int32_array()
	var key := pixels[0]
	for i in pixels.size():
		if pixels[i] == key:
			pixels[i] = 0
	image.set_data(image.get_width(), image.get_height(), false, Image.FORMAT_RGBA8, pixels.to_byte_array())
	image.set_meta("corner_key", true)


## Imagen original de un recurso, sin restos de color clave.
static func load_base(path: String) -> Image:
	var image := Image.load_from_file(path)
	var key := _leftover_key(path) if image != null else 0
	if key == 0:
		if image != null and _corner_key(path):
			_remove_corner_key(image)
		return image
	image.convert(Image.FORMAT_RGBA8)
	var d := image.get_data()
	for i in range(0, d.size(), 4):
		var r := d[i]
		var g := d[i + 1]
		var b := d[i + 2]
		var hit := (g >= 170 and g - maxi(r, b) > 110) if key == 1 \
				else (absi(r - 212) <= 20 and absi(g - 39) <= 20 and absi(b - 255) <= 20)
		if hit:
			d[i] = 0
			d[i + 1] = 0
			d[i + 2] = 0
			d[i + 3] = 0
	image.set_data(image.get_width(), image.get_height(), false, Image.FORMAT_RGBA8, d)
	return image


## Transparencia del original llevada al tamano HD (bordes suaves) + quita el verde de la clave
## que Real-ESRGAN mezclo en los bordes (misma regla que Joey HD: g >= 170 y g - max(r, b) > 110).
static func _apply_alpha(image: Image, base: Image) -> void:
	image.convert(Image.FORMAT_RGBA8)
	var mask := base.duplicate() as Image
	mask.convert(Image.FORMAT_RGBA8)
	# Clave de esquina: la IA mezclo ese color en el borde; ahi se usa el color del original sin la clave.
	var recolor := base.has_meta("corner_key")
	if recolor:
		mask.fix_alpha_edges()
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
			if a < 8 or (not recolor and g >= 170 and g - maxi(r, b) > 110):
				a = 0
			elif recolor:
				d[i] = m[i]
				d[i + 1] = m[i + 1]
				d[i + 2] = m[i + 2]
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
