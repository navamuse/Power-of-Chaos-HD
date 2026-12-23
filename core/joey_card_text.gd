class_name CardText
extends Node
# Dibuja el texto de las cartas (nombre, tipo, descripcion, ATK/DEF, codigo) sobre la carta HD
# "base" sin texto (carpeta cartas_base) con las fuentes originales, en el idioma elegido.
# Las posiciones son las de joey_cartas_texto.py (carta de 800x1160).

const W := 800
const H := 1160
const BLACK := Color8(25, 12, 0)
const MAX_CACHE := 48

var base_dir := ""
var name_colors := {}
var cache := {}
var order: Array = []
var fonts := {}

# tipos de monstruo y "Efecto" por idioma (en los demas idiomas se deja el nombre en ingles)
const TIPOS_SPA := {
	"Warrior": "Guerrero", "Fiend": "Demonio", "Spellcaster": "Lanzador de conjuros", "Aqua": "Aqua",
	"Machine": "Máquina", "Beast": "Bestia", "Insect": "Insecto", "Fairy": "Hada", "Dragon": "Dragón",
	"Zombie": "Zombi", "Rock": "Roca", "Winged Beast": "Bestia alada", "Plant": "Planta",
	"Beast-Warrior": "Bestia guerrera", "Fish": "Pez", "Pyro": "Piro", "Thunder": "Trueno",
	"Dinosaur": "Dinosaurio", "Reptile": "Reptil", "Sea Serpent": "Serpiente marina",
}


# Los nombres del juego se guardan cortados a 32 letras; estos son los completos en ingles (verificados con las cartas originales)
const NOMBRES_ENG := {
	"lon077": "The Last Warrior from Another Planet", "mrd124": "Gazelle the King of Mythical Beasts",
	"sdk026": "La Jinn the Mystical Genie of the Lamp", "sdy003": "Winged Dragon, Guardian of the Fortress #1",
	"tp1022": "Winged Dragon, Guardian of the Fortress #2", "zzz024": "Chimera the Flying Mythical Beast",
}


static func full_name(stem: String, card: Dictionary, nlang: String) -> String:
	if nlang == "eng" and NOMBRES_ENG.has(stem):
		return NOMBRES_ENG[stem]
	return card["nombre"][nlang]


# Los nombres de las cartas van siempre en ingles (decision del usuario): en las descripciones de los demas idiomas,
# las cartas citadas entre comillas ("Atasco de resurgimiento") se cambian por su nombre en ingles ("Revival Jam").
# Se aplica una vez al cargar cartas.json. Los nombres del juego vienen cortados a 32 letras: si la cita empieza
# por un nombre cortado, tambien cuenta.
const QUOTE_LANGS := ["spa", "fra", "ger", "ita"]
static var _quote_re: RegEx = null
static var _fus_re: RegEx = null
static var _fus_loc_re: RegEx = null
# citas que el texto del juego escribe distinto al nombre de la carta
const QUOTE_ALIAS := {
	"spa": {"curador sobrenatural": "Numinous Healer", "mensaje de espíritu": "Spirit Message"},
	"fra": {"message spirituel": "Spirit Message", "seigneur des d.": "Lord of D.",
		"gazelle, roi des bêtes mythiques": "Gazelle the King of Mythical Beasts"},
	"ger": {"geisternachricht": "Spirit Message"},
	"ita": {"spirito messaggio": "Spirit Message"},
}
# cartas nombradas en el texto sin comillas (como en el texto en ingles)
const PROSE_NAMES := {
	"spa": [["la Pierna Izquierda/Pierna Derecha/Brazo Izquierdo/Brazo Derecho del Prohibido", "Left Leg/Right Leg/Left Arm/Right Arm of the Forbidden One"]],
	"fra": [["la Jambe Gauche/Jambe Droite/Bras Gauche/Bras Droit de l\u2019Interdit", "Left Leg/Right Leg/Left Arm/Right Arm of the Forbidden One"]],
	"ger": [["den linken Arm, rechten Arm, linkes Bein und rechtes Bein der Verbotenen", "Left Arm, Right Arm, Left Leg und Right Leg of the Forbidden One"]],
	"ita": [["il Braccio Sx, il Braccio Dx, la Gamba Sx e la Gamba Dx del Proibito ", "Left Arm, Right Arm, Left Leg e Right Leg of the Forbidden One"]],
}


static func english_quotes(cards: Array) -> int:
	if _quote_re == null:
		_quote_re = RegEx.new()
		_quote_re.compile("([\"\u201c\u201e\u00ab])(\\s*)([^\"\u201d\u201c\u00bb\u201e]+?)(\\s*)([\"\u201d\u201c\u00bb])")
	if _fus_loc_re == null:
		var blk := "[\"\u201e\u00ab]\\s*[^\"\u201c\u201d\u00bb\u201e\u00ab]+?\\s*[\"\u201c\u201d\u00bb]"
		_fus_loc_re = RegEx.new()
		_fus_loc_re.compile("^\\s*(?:(?:" + blk + "\\s*\\+\\s*)+" + blk + "\\s*)+")
	if _fus_re == null:
		_fus_re = RegEx.new()
		_fus_re.compile("^((?:\"[^\"]+\"\\s*\\+\\s*)+\"[^\"]+\")")
	var changed := 0
	for lang in QUOTE_LANGS:
		var exact: Dictionary = QUOTE_ALIAS.get(lang, {}).duplicate()
		var cut := {}
		for c in cards:
			if not (c is Dictionary) or not c.has("nombre"):
				continue
			var n: String = str(c["nombre"].get(lang, ""))
			var nf := fix_cp1252(n)   # "Aqua Ch\u009cur" -> "Aqua Chœur", „I“ de Spirit Message en aleman
			if nf != n:
				n = nf
				c["nombre"][lang] = n
			if n.length() < 2:
				continue
			var eng: String = full_name(str(c.get("archivo", "")), c, "eng")
			var key := n.to_lower()
			if not exact.has(key):
				exact[key] = eng
			if n.length() >= 31:
				cut[key] = eng
		for c in cards:
			if not (c is Dictionary) or not c.has("descripcion"):
				continue
			var t: String = str(c["descripcion"].get(lang, ""))
			if t == "":
				continue
			# fusiones: la primera frase con los materiales ("A + B") viene sin comillas y mal traducida en
			# algunos idiomas; se usa la lista del texto en ingles
			var fm := _fus_re.search(str(c["descripcion"].get("eng", "")))
			if fm != null:
				var dot := _sentence_end(t)   # "B. dragón rojo..." no corta la frase
				var head := t if dot == -1 else t.substr(0, dot)
				if head.contains("+") and not head.contains("\"") and not head.contains("\u201e") and not head.contains("\u00ab") and not head.contains("\u0084"):
					t = fm.get_string(1) + ("" if dot == -1 else t.substr(dot))
					c["descripcion"][lang] = t
					changed += 1
			# caracteres de Windows-1252 sin convertir: comillas alemanas (0x84 / 0x93 / 0x94), apostrofe frances (0x92,
			# se veia "jusquà" en vez de "jusqu’à"), œ/Œ (0x9c / 0x8c), guion (0x96)
			var t2 := fix_cp1252(t)
			if t2 != t:
				t = t2
				c["descripcion"][lang] = t
			var out := ""
			var pos := 0
			for mt in _quote_re.search_all(t):
				var seg: String = mt.get_string(3).to_lower()
				var eng := ""
				if exact.has(seg):
					eng = exact[seg]
				else:
					for k in cut:
						if seg.begins_with(k):
							eng = cut[k]
							break
				if eng == "":
					continue
				out += t.substr(pos, mt.get_start() - pos) + mt.get_string(1) + eng + mt.get_string(5)
				pos = mt.get_end()
				changed += 1
			if pos > 0:
				c["descripcion"][lang] = out + t.substr(pos)
			# nombres citados sin comillas
			for pair in PROSE_NAMES.get(lang, []):
				var d: String = str(c["descripcion"][lang])
				if d.contains(pair[0]):
					c["descripcion"][lang] = d.replace(pair[0], pair[1])
					changed += 1
			# fusiones con los materiales ya entre comillas: algunos textos del juego traen otro material
			# (Kaiser Dragon fra/ger "#2", Marine Beast ita "Aqua Madoor") o la linea repetida / la de otra carta
			# (Thousand Dragon y Punished Eagle en aleman). Queda una sola linea, la del ingles.
			if fm != null:
				var d2: String = str(c["descripcion"][lang])
				var lm := _fus_loc_re.search(d2)
				if lm != null:
					var q0 := "\u201e" if lang == "ger" else "\""
					var q1 := "\u201c" if lang == "ger" else "\""
					var want := fm.get_string(1).replace("\"", "\u0001")
					var parts := want.split("\u0001", true)
					want = ""
					for i in parts.size():
						want += parts[i] + ("" if i == parts.size() - 1 else (q0 if i % 2 == 0 else q1))
					var rest := d2.substr(lm.get_end())
					var nd := want + ((" " + rest.strip_edges(true, false)) if rest.strip_edges() != "" and not rest.begins_with(".") and not rest.begins_with(",") else rest)
					if nd != d2:
						c["descripcion"][lang] = nd
						changed += 1
	return changed


const CP1252 := {0x80: "\u20ac", 0x82: "\u201a", 0x83: "\u0192", 0x84: "\u201e", 0x85: "\u2026", 0x86: "\u2020", 0x87: "\u2021",
	0x88: "\u02c6", 0x89: "\u2030", 0x8a: "\u0160", 0x8b: "\u2039", 0x8c: "\u0152", 0x8e: "\u017d", 0x91: "\u2018", 0x92: "\u2019",
	0x93: "\u201c", 0x94: "\u201d", 0x95: "\u2022", 0x96: "\u2013", 0x97: "\u2014", 0x98: "\u02dc", 0x99: "\u2122", 0x9a: "\u0161",
	0x9b: "\u203a", 0x9c: "\u0153", 0x9e: "\u017e", 0x9f: "\u0178"}

static func fix_cp1252(t: String) -> String:
	for code in CP1252:
		var ch := char(code)
		if t.contains(ch):
			t = t.replace(ch, CP1252[code])
	return t


# fin de la primera frase: ". " seguido de mayuscula o comilla (no la abreviatura "B. dragón")
static func _sentence_end(t: String) -> int:
	var i := t.find(". ")
	while i != -1:
		var nx := t.substr(i + 2, 1)
		if nx != "" and (nx != nx.to_lower() or "\"„«¿¡".contains(nx)):
			return i
		i = t.find(". ", i + 2)
	return -1


func setup(dir: String) -> void:
	base_dir = dir
	var f := FileAccess.open(dir.path_join("colores_nombre.json"), FileAccess.READ)
	if f != null:
		var d = JSON.parse_string(f.get_as_text())
		if d is Dictionary:
			name_colors = d
	var map := {"name": "Yu-Gi-Oh! Matrix Regular Small Caps 1.ttf", "type": "Yu-Gi-Oh! ITC Stone Serif Small Caps Bold.ttf",
			"stat": "Stone Serif Semibold.ttf", "flavor": "Yu-Gi-Oh! ITC Stone Serif LT Italic.ttf", "atk": "Inter-Bold.otf"}
	for k in map:
		fonts[k] = CartasData.font(map[k])


func available(stem: String) -> bool:
	return base_dir != "" and FileAccess.file_exists(base_dir.path_join(stem + ".png"))


# "Fusion" / "Ritual" / "" segun el color del marco de la carta (morado / azul)
func subtype_of(base: Image) -> String:
	var c := base.get_pixel(40, 600)
	if c.s < 0.2:
		return ""
	var h := c.h * 360.0
	if h >= 255.0 and h <= 300.0:
		return "Fusion"
	if h >= 195.0 and h < 255.0:
		return "Ritual"
	return ""


func type_line(card: Dictionary, _lang: String, sub := "") -> String:
	# Igual que el original: siempre en ingles y con " / " entre partes, p. ej. [Beast / Fusion / Effect]
	var parts: Array = [card.get("tipo", "")]
	if sub != "":
		parts.append(sub)
	var eff := bool(card.get("efecto", false))
	if not eff and sub == "Fusion":
		# en las fusiones el juego no marca el efecto en los datos: lo tienen si hay texto despues de los materiales
		var d: String = String(card.get("descripcion", {}).get("eng", "")).strip_edges()
		eff = d != "" and not d.ends_with("\"")
	if sub == "Ritual":
		# comprobado en las 8 cartas originales: solo Relinquished lleva "Effect" entre los rituales
		eff = String(card.get("archivo", "")) == "mrl029"
	if eff:
		parts.append("Effect")
	return "[" + " / ".join(parts) + "]"


# Devuelve la carta ya preparada (cache) o null. Se prepara con prepare() (hace falta esperar cuadros).
func compose(stem: String, _card: Dictionary, lang: String, nlang := "") -> Image:
	var key := stem + "|" + lang + "|" + (nlang if nlang != "" else lang)
	if cache.has(key):
		return cache[key].duplicate()
	return null


signal _drawn
var _closing := false


func _on_drawn() -> void:
	_drawn.emit()


## Al cerrar el juego: una espera pendiente se libera cuando el motor ya apago GDScript y se cae.
func _exit_tree() -> void:
	_closing = true
	_drawn.emit()


# Dibuja la carta completa (Image 800x1160) y la guarda en cache. Usar con await.
func prepare(stem: String, card: Dictionary, lang: String, nlang := "") -> bool:
	if nlang == "":
		nlang = lang
	var key := stem + "|" + lang + "|" + nlang
	if cache.has(key):
		return true
	if not available(stem) or card.get("clase", "") == "otro":
		if not available(stem):
			print("[CardText] sin base para ", stem, " en ", base_dir)
		return false
	var base := Image.load_from_file(base_dir.path_join(stem + ".png"))
	if base == null:
		return false
	if base.get_width() != W:
		base.resize(W, H, Image.INTERPOLATE_LANCZOS)
	var vp := SubViewport.new()
	vp.size = Vector2i(W, H)
	vp.transparent_bg = false
	vp.disable_3d = true
	vp.render_target_update_mode = SubViewport.UPDATE_ONCE
	var cv := CardCanvas.new()
	cv.setup(self, base, card, stem, lang, nlang)
	cv.sub = subtype_of(base)
	vp.add_child(cv)
	add_child(vp)
	# Espera propia en vez de `await RenderingServer.frame_post_draw`: asi se puede soltar al cerrar.
	if not RenderingServer.frame_post_draw.is_connected(_on_drawn):
		RenderingServer.frame_post_draw.connect(_on_drawn, CONNECT_ONE_SHOT)
	await _drawn
	if _closing:
		return false
	var im := vp.get_texture().get_image()
	vp.queue_free()
	if im == null or im.is_empty():
		return false
	im.convert(Image.FORMAT_RGBA8)
	cache[key] = im
	order.append(key)
	while order.size() > MAX_CACHE:
		cache.erase(order.pop_front())
	return true


class CardCanvas:
	extends Control
	var ct: CardText
	var tex: ImageTexture
	var card: Dictionary
	var stem := ""
	var lang := "eng"
	var nlang := "eng"
	var sub := ""

	func setup(c: CardText, base: Image, cd: Dictionary, st: String, lg: String, nl := "") -> void:
		nlang = nl if nl != "" else lg
		ct = c
		tex = ImageTexture.create_from_image(base)
		card = cd
		stem = st
		lang = lg
		size = Vector2(CardText.W, CardText.H)

	func _txt(text: String, key: String, px: int, max_w: float, x: float, base_y: float, col: Color,
			align := "l", outline := 0, ocol := Color(0.24, 0.12, 0, 0.55)) -> void:
		var f: Font = ct.fonts[key]
		var w := f.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, px).x
		var sx := 1.0
		if w > max_w and max_w > 0:
			sx = max_w / w
		var wd := w * sx
		var ox := x
		if align == "r":
			ox = x - wd
		draw_set_transform(Vector2(ox, base_y), 0, Vector2(sx, 1))
		if outline > 0:
			draw_string_outline(f, Vector2.ZERO, text, HORIZONTAL_ALIGNMENT_LEFT, -1, px, outline, ocol)
		draw_string(f, Vector2.ZERO, text, HORIZONTAL_ALIGNMENT_LEFT, -1, px, col)
		draw_set_transform(Vector2.ZERO, 0, Vector2.ONE)

	func _wrap(text: String, f: Font, px: int, max_w: float) -> Array:
		var lines: Array = []
		var cur := ""
		for word in text.replace("\n", " ").split(" ", false):
			var t: String = (cur + " " + word).strip_edges()
			if f.get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, px).x <= max_w or cur == "":
				cur = t
			else:
				lines.append(cur)
				cur = word
		if cur != "":
			lines.append(cur)
		return lines

	# rect.position.y = linea base de la primera linea; si span > 0 es la distancia maxima hasta la ultima linea base,
	# si no, se usa la altura total del rectangulo
	func _desc(text: String, key: String, rect: Rect2, start := 22, span := 0.0) -> void:
		var f: Font = ct.fonts[key]
		var px := start
		var lines: Array = []
		var fac := 1.06 if span > 0.0 else 1.08
		while px > 11:
			lines = _wrap(text, f, px, rect.size.x)
			var need: float = (lines.size() - 1) * px * fac if span > 0.0 else lines.size() * px * fac
			if need <= (span if span > 0.0 else rect.size.y):
				break
			px -= 1
		var lh := px * fac
		for i in lines.size():
			_txt(lines[i], key, px, 0, rect.position.x, rect.position.y + i * lh, CardText.BLACK)

	func _draw() -> void:
		draw_texture(tex, Vector2.ZERO)
		var nc = ct.name_colors.get(stem, [255, 255, 255])
		var col := Color8(int(nc[0]), int(nc[1]), int(nc[2]))
		var dark: bool = (col.r8 + col.g8 + col.b8) < 200
		_txt(CardText.full_name(stem, card, nlang), "name", 96, 549, 84, 132, col, "l", 0 if dark else 2)
		var code: String = stem.substr(0, 3).to_upper() + "-" + stem.substr(3)
		_txt(code, "stat", 22, 112, 706, 871, CardText.BLACK, "r")
		_txt("©1996 KAZUKI TAKAHASHI", "stat", 21, 282, 725, 1132, CardText.BLACK, "r")
		if card.get("clase", "") == "monstruo":
			_txt(ct.type_line(card, lang, sub), "type", 29, 360, 80, 917, CardText.BLACK)
			# texto en cursiva solo en las cartas normales; efectos, fusiones y rituales van en letra recta como en el original
			var plain: bool = not card.get("efecto", false) and sub == ""
			var key := "flavor" if plain else "stat"
			_desc(card["descripcion"][lang], key, Rect2(80, 950, 636, 0), 22, 101.0)
			var atk_s := "ATK/" + ("%d" % int(card["atk"]) if card.get("atk") != null else "")
			var def_s := "DEF/" + ("%d" % int(card["def"]) if card.get("def") != null else "")
			_txt(atk_s, "atk", 29, 150, 407, 1088, CardText.BLACK)
			_txt(def_s, "atk", 29, 150, 726, 1088, CardText.BLACK, "r")
		else:
			_desc(card["descripcion"][lang], "stat", Rect2(86, 926, 626, 168), 22)
