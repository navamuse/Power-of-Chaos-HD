extends Node
## PC: crea el paquete que se importa en el telefono, con los datos del jugador y sus graficos HD ya
## preparados. Uso: "Power of Chaos HD.exe" -- --export-android=RUTA.pck   (lo llama el launcher)
## Es solo para uso personal: contiene material del juego.
const HD_QUALITY := 0.9
const PHONE_CAP := 2.0   # 1600x1200: el alto de un telefono 1080p
const DATA_EXTENSIONS := ["json", "bin", "txt", "png", "webp", "ogg", "wav", "ydr", "ydc"]
const DOWN := "res://data/"

var target := ""
var _label := Label.new()
var _jobs: Array[Dictionary] = []   # {to, base, source} o {to, copy}
var _files := {}                    # ruta en el paquete -> archivo en disco
var _done := 0
var _failed := 0
var _mutex := Mutex.new()
var _temp := ""


func _ready() -> void:
	var back := ColorRect.new()
	back.color = Color(0.08, 0.05, 0.03)
	back.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(back)
	_label.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_label.add_theme_font_size_override("font_size", 40)
	add_child(_label)
	# Ventana chica: que se siga viendo el launcher con su avance.
	var window := get_window()
	window.mode = Window.MODE_WINDOWED
	window.min_size = Vector2i.ZERO
	window.size = Vector2i(400, 300)
	window.position = DisplayServer.screen_get_usable_rect(window.current_screen).position + Vector2i(40, 60)
	_run()


func _say(text: String, fraction := -1.0) -> void:
	_label.text = "Power of Chaos HD - Android\n\n" + text
	if fraction >= 0.0:
		_report("%d" % int(fraction * 100.0))


## El launcher no puede leer la consola del juego en Windows: el avance va tambien a un archivo.
func _report(text: String) -> void:
	print("ANDROID " + text)
	var file := FileAccess.open(target + ".progreso", FileAccess.WRITE)
	if file != null:
		file.store_string(text)


func _run() -> void:
	await get_tree().process_frame
	if not HdLayer._scanned:
		HdLayer.setup(Paths.storage_dir)
	HdLayer.cap = PHONE_CAP
	# Las cartas con texto se dibujan con la tarjeta grafica: primero las que falten.
	CardTextBuilder.fast = true
	while CardTextBuilder.running:
		_say("Cartas con texto / Cards with text\n%d / %d" % [CardTextBuilder.done, CardTextBuilder.total],
				0.3 * CardTextBuilder.done / maxf(1.0, CardTextBuilder.total))
		await get_tree().create_timer(0.5).timeout
	_temp = Paths.storage_dir.path_join("temp/android")
	_remove(_temp)
	DirAccess.make_dir_recursive_absolute(_temp)
	_collect()
	_collect_voices()
	var group := WorkerThreadPool.add_group_task(_work, _jobs.size(), maxi(1, OS.get_processor_count() - 1))
	while not WorkerThreadPool.is_group_task_completed(group):
		_say("Imagenes / Images\n%d / %d" % [_done, _jobs.size()], 0.3 + 0.6 * _done / maxf(1.0, _jobs.size()))
		await get_tree().create_timer(0.3).timeout
	WorkerThreadPool.wait_for_group_task_completion(group)
	_say("Guardando el paquete / Saving the package", 0.92)
	await get_tree().process_frame
	await get_tree().process_frame
	var ok := _pack()
	_remove(_temp)
	print("ANDROID-FIN %s archivos=%d fallos=%d" % ["bien" if ok else "error", _files.size(), _failed])
	_report("fin %s %d %d" % ["bien" if ok else "error", _files.size(), _failed])
	get_tree().quit(0 if ok else 1)


## Mismos nombres que la carpeta HD: HdLayer los encuentra igual que en PC.
func _collect() -> void:
	var data := Paths.data_dir
	for rel: String in _list(data, ""):
		if rel.begins_with(HdLayer.READY_DIR + "/") or rel.get_extension().to_lower() not in DATA_EXTENSIONS:
			continue
		if rel.get_extension().to_lower() == "png":
			_jobs.append({"base": data.path_join(rel), "to": rel})
			var source := _source(rel)
			if source != "":
				_jobs.append({"base": data.path_join(rel), "source": source, "to": _hd_name(rel)})
			if rel.begins_with("common/card/") or rel.begins_with("common/mini/"):
				var classic: String = HdLayer._index.get("cartas_clasicas/" + rel.get_file().to_lower(), "")
				if classic != "" and (rel.begins_with("common/card/") or rel.get_file().to_lower() == "card_ura.png"):
					_jobs.append({"base": data.path_join(rel.replace("common/mini/", "common/card/")), "source": classic,
							"to": "hd/cartas_clasicas/" + rel.get_file().to_lower().get_basename() + ".webp"})
		else:
			_files[DOWN + rel] = data.path_join(rel)


## Voces agregadas en PC (SONIDO > Agregar voces): viajan como si vinieran con el juego.
func _collect_voices() -> void:
	var root := Assets.VoiceImport.root(Paths.storage_dir)
	for rel in _list(root, ""):
		if rel.get_extension().to_lower() == "wav":
			_files[DOWN + rel] = root.path_join(rel)
	if not Assets._voice_packs.is_empty():
		var path := _temp.path_join("voice_manifest.json")
		var out := FileAccess.open(path, FileAccess.WRITE)
		out.store_string(JSON.stringify({"games": Assets._voice_packs}))
		out.close()
		_files[DOWN + "voice_manifest.json"] = path


func _source(rel: String) -> String:
	if rel.begins_with("common/mini/"):
		return ""   # en el campo se usa la carta grande reducida, con su mismo archivo
	var was := HdLayer.classic
	HdLayer.classic = false
	var source := HdLayer.source_for(rel)
	HdLayer.classic = was
	return source


func _hd_name(rel: String) -> String:
	var file := rel.to_lower().get_basename() + ".webp"
	if rel.begins_with("common/card/"):
		return "hd/cartas_hd/" + file.get_file()
	if rel.begins_with("common/cursor/"):
		return "hd/interfaz_hd/cursor/" + file.get_file()
	for game: String in HdLayer.GAME_LETTER:
		if file.begins_with(game + "/"):
			return "hd/interfaz_hd/%s/%s" % [HdLayer.GAME_LETTER[game], file.trim_prefix(game + "/")]
	return "hd/" + file


func _work(index: int) -> void:
	var job := _jobs[index]
	var to: String = job["to"]
	var base := HdLayer.load_base(job["base"])
	var out := ""
	if base != null and not job.has("source"):
		# Original: sin perdida. Con transparencia queda en su PNG, byte a byte.
		if base.detect_alpha() == Image.ALPHA_NONE and base.get_width() * base.get_height() > 4096:
			to = to.get_basename() + ".webp"
			out = _temp.path_join("%d.webp" % index)
			if base.save_webp(out, false) != OK: out = ""
		else:
			out = job["base"]
	elif base != null:
		var keyed := base.detect_alpha() != Image.ALPHA_NONE
		var image := Image.load_from_file(job["source"])
		if image != null:
			var size := Vector2i(Vector2(base.get_size()) * PHONE_CAP)
			if image.get_width() > size.x or image.get_height() > size.y:
				image.resize(size.x, size.y, Image.INTERPOLATE_LANCZOS)
			if keyed:
				HdLayer._apply_alpha(image, base)
			out = _temp.path_join("%d.webp" % index)
			if image.save_webp(out, true, HD_QUALITY) != OK: out = ""
	_mutex.lock()
	_done += 1
	if out == "": _failed += 1
	else: _files[DOWN + to] = out
	_mutex.unlock()


func _pack() -> bool:
	var ready_path := _temp.path_join("listo.json")
	var info := FileAccess.open(ready_path, FileAccess.WRITE)
	info.store_string(JSON.stringify({"version": 1, "cap": PHONE_CAP, "lang": Assets.text_language()}))
	info.close()
	_files[DOWN + "hd/listo.json"] = ready_path
	DirAccess.make_dir_recursive_absolute(target.get_base_dir())
	var part := target + ".part"
	var packer := PCKPacker.new()
	if packer.pck_start(part) != OK: return false
	var names := _files.keys()
	names.sort()
	for name: String in names:
		if packer.add_file(name, _files[name]) != OK:
			push_error("ANDROID: " + name)
			return false
	if packer.flush() != OK: return false
	packer = null
	var checked: Dictionary = load("res://core/android_content_pack.gd").validate_pack(part)
	print("ANDROID-REVISION ", {"ok": checked.get("ok"), "error": checked.get("error", "")})
	if not checked.get("ok", false): return false
	if FileAccess.file_exists(target): DirAccess.remove_absolute(target)
	return DirAccess.rename_absolute(part, target) == OK


func _list(dir_path: String, rel: String) -> PackedStringArray:
	var out := PackedStringArray()
	var dir := DirAccess.open(dir_path.path_join(rel) if rel != "" else dir_path)
	if dir == null: return out
	for name in dir.get_files(): out.append(rel.path_join(name) if rel != "" else name)
	for name in dir.get_directories(): out.append_array(_list(dir_path, rel.path_join(name) if rel != "" else name))
	return out


func _remove(path: String) -> void:
	var dir := DirAccess.open(path)
	if dir == null: return
	for name in dir.get_files(): dir.remove(name)
	for name in dir.get_directories(): _remove(path.path_join(name))
	DirAccess.remove_absolute(path)
