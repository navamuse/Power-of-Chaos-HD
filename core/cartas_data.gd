class_name CartasData
extends RefCounted
## Fuentes de las cartas de Joey HD (las mismas que el proyecto original): res://fonts o, en una
## instalacion, <carpeta HD>/fuentes. Si falta una, Inter-Bold.

static func font(file: String) -> Font:
	for dir in [HdLayer.root.path_join("fuentes") if HdLayer.root != "" else "", "res://fonts"]:
		if dir == "":
			continue
		var p: String = dir.path_join(file)
		if p.begins_with("res://"):
			if ResourceLoader.exists(p):
				return load(p)
		elif FileAccess.file_exists(p):
			var ff := FontFile.new()
			ff.load_dynamic_font(p)
			ff.antialiasing = TextServer.FONT_ANTIALIASING_GRAY
			ff.hinting = TextServer.HINTING_LIGHT
			ff.subpixel_positioning = TextServer.SUBPIXEL_POSITIONING_AUTO
			return ff
	return load("res://fonts/Inter-Bold.otf")
