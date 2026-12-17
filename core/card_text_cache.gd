class_name CardTextCache
extends RefCounted
## Cartas HD con el texto reescrito con las fuentes TCG (las genera el autoload CardTextBuilder).
## Se guardan en PoC Data/hd_cache/cartas_texto/<idioma>/<arte>.png.

static func dir(lang: String) -> String:
	return Paths.storage_dir.path_join("hd_cache/cartas_texto").path_join(lang + ("" if CardDB.ENGLISH_NAMES else "_nombres"))


static func composed_path(lang: String, file: String) -> String:
	if HdLayer.root == "":
		return ""
	var p := dir(lang).path_join(file)
	return p if FileAccess.file_exists(p) else ""
