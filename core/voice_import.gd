extends RefCounted
## Agrega voces de otro idioma desde el Voice.dat del jugador (SONIDO > Agregar voces).
## Formato KCEJYUGI, el mismo que lee tools/launcher/pocextract/dat.py: cabecera de 12 bytes, fichas de
## 268 (nombre de 256 con los nibbles cambiados, posicion, tamano, tamano comprimido) y los datos.
## Dentro: <juego>\<idioma>\internal|stream\<sonido>.wav
## Se guardan en <PoC Data>/voces/<juego>/voice/<letra>/..., aparte de los datos convertidos.
const FOLDER := "voces"
const LETTERS := {"spanish": "s", "english": "e", "german": "g", "french": "f", "italian": "i", "japanese": "j"}
const GAMES := ["yugi", "kaiba", "joey"]


static func root(storage: String) -> String:
	return storage.path_join(FOLDER)


## Lista de sonidos: [{game, letter, kind, file, offset, size, packed}]. Vacia si no es un Voice.dat.
static func index(file: FileAccess) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var length := file.get_length()
	if length < 12 or file.get_buffer(8).get_string_from_ascii() != "KCEJYUGI":
		return out
	var count := file.get_32()
	if count < 1 or count > 20000 or 12 + count * 268 > length:
		return out
	var table := file.get_buffer(count * 268)
	for i in count:
		var name := PackedByteArray()
		for j in 256:
			var b := table[i * 268 + j]
			if b == 0:
				break
			name.append(((b << 4) | (b >> 4)) & 0xff)
		var parts := name.get_string_from_ascii().to_lower().replace("\\", "/").split("/")
		# Solo nombres simples: nada puede salir de la carpeta de voces.
		if parts.size() != 4 or parts[0] not in GAMES or parts[2] not in ["internal", "stream"] \
				or parts[3].get_extension() != "wav" or not parts[3].is_valid_filename():
			continue
		var letter: String = LETTERS.get(parts[1], "")
		var offset := table.decode_u32(i * 268 + 256)
		var size := table.decode_u32(i * 268 + 260)
		var packed := table.decode_u32(i * 268 + 264)
		if letter == "" or size > 256 * 1024 * 1024:
			continue
		out.append({"game": parts[0], "letter": letter, "kind": parts[2], "file": parts[3],
				"offset": offset, "size": size, "packed": packed})
	out.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.offset < b.offset)
	return out


## progress.call(fraccion) desde el hilo. Devuelve {ok, error, added: [[juego, letra]]}.
static func run(source: String, storage: String, progress: Callable) -> Dictionary:
	var file := FileAccess.open(source, FileAccess.READ)
	if file == null:
		return {"ok": false, "error": "open"}
	var entries := index(file)
	if entries.is_empty():
		return {"ok": false, "error": "format"}
	# Copia cortada: se rechaza entera antes de guardar nada.
	var last := entries[-1]
	if int(last.offset) + mini(last.size, last.packed) > file.get_length():
		return {"ok": false, "error": "read"}
	var temp := root(storage) + ".nuevo"
	_remove(temp)
	var added := []
	for i in entries.size():
		var e := entries[i]
		if file.get_position() != e.offset:
			file.seek(e.offset)
		var data := file.get_buffer(e.packed if e.packed != e.size else e.size)
		if e.packed != e.size:
			data = _unpack(data, e.size)
		var dir := temp.path_join("%s/voice/%s/%s" % [e.game, e.letter, e.kind])
		DirAccess.make_dir_recursive_absolute(dir)
		var out := FileAccess.open(dir.path_join(e.file), FileAccess.WRITE)
		if data.size() != e.size or out == null or not out.store_buffer(data):
			if out != null: out.close()
			_remove(temp)
			return {"ok": false, "error": "read" if data.size() != e.size else "space"}
		out.close()
		if [e.game, e.letter] not in added:
			added.append([e.game, e.letter])
		progress.call(float(i + 1) / entries.size())
	# Recien ahora se cambia la carpeta de verdad: un corte a medias no deja voces incompletas.
	for pair: Array in added:
		var rel := "%s/voice/%s" % pair
		var target := root(storage).path_join(rel)
		_remove(target)
		DirAccess.make_dir_recursive_absolute(target.get_base_dir())
		if DirAccess.rename_absolute(temp.path_join(rel), target) != OK:
			_remove(temp)
			return {"ok": false, "error": "space"}
	_remove(temp)
	return {"ok": true, "added": added}


## LZSS del formato (pocextract/lzss.py). Los Voice.dat conocidos van sin comprimir.
static func _unpack(data: PackedByteArray, size: int) -> PackedByteArray:
	var window := PackedByteArray()
	window.resize(4096)
	var cursor := 0xfee
	var out := PackedByteArray()
	out.resize(size)
	var n := 0
	var pos := 0
	while n < size and pos < data.size():
		var flags := data[pos]
		pos += 1
		for bit in 8:
			if n >= size or pos >= data.size(): break
			if (flags >> bit) & 1:
				out[n] = data[pos]
				window[cursor] = data[pos]
				cursor = (cursor + 1) & 4095
				n += 1
				pos += 1
			else:
				if pos + 1 >= data.size(): return PackedByteArray()
				var from := data[pos] | ((data[pos + 1] & 0xf0) << 4)
				var count := (data[pos + 1] & 15) + 3
				pos += 2
				for k in count:
					if n >= size: break
					var value := window[(from + k) & 4095]
					out[n] = value
					window[cursor] = value
					cursor = (cursor + 1) & 4095
					n += 1
	return out if n == size else PackedByteArray()


static func _remove(path: String) -> void:
	var dir := DirAccess.open(path)
	if dir == null: return
	for name in dir.get_files(): dir.remove(name)
	for name in dir.get_directories(): _remove(path.path_join(name))
	DirAccess.remove_absolute(path)
