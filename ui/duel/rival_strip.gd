extends Node2D
## Franja derecha de la vista "Expandida": el rival de cuerpo entero y un cuadro con el turno y las
## cartas de cada lado. Extra del port (pedido 24-12-2026): solo lee el estado que ya muestra la mesa.
## El retrato es el del juego del jugador; aqui no se incluye ninguna imagen.
const ART := {"yugi": "yugi/bust_up/win/win00#.png", "kaiba": "kaiba/bust_up/win/win00#.png", "joey": "joey/bust_up/win/reaction15.png"}
const NAMES := {"yugi": "YUGI", "kaiba": "KAIBA", "joey": "JOEY"}
const GLOW := {"yugi": Color("c99632"), "kaiba": Color("4aa3e0"), "joey": Color("c8603a")}
const TEXT := {
	"s": ["TURNO %d", "Mano", "Deck", "Cem.", "TÚ", "Tu turno", "Turno de %s"],
	"e": ["TURN %d", "Hand", "Deck", "Grave", "YOU", "Your turn", "%s's turn"],
	"f": ["TOUR %d", "Main", "Deck", "Cim.", "TOI", "Ton tour", "Tour de %s"],
	"g": ["ZUG %d", "Hand", "Deck", "Friedh.", "DU", "Dein Zug", "%s ist am Zug"],
	"i": ["TURNO %d", "Mano", "Deck", "Cim.", "TU", "Il tuo turno", "Turno di %s"],
}
const FADE := """
shader_type canvas_item;
void fragment() { COLOR.a *= 1.0 - smoothstep(0.86, 1.0, UV.y); }
"""
const MIN_WIDTH := 170.0
const PORTRAIT_TOP := 88.0
const PORTRAIT_HEIGHT := 304.0
const BOARD := Vector2(226, 152)
const BOARD_TOP := 402.0

var duel: Node
var _area := Rect2()
var _portrait := Sprite2D.new()
var _halo := Sprite2D.new()
var _board := Node2D.new()
var _state := []
var _turns := 0
var _read := 0


## Solo los duelos de verdad: las repeticiones y lecciones usan su propia presentacion.
static func fits(screen: Node) -> bool:
	var script: Script = screen.get_script() if is_instance_valid(screen) else null
	while script != null:
		if script.resource_path.ends_with("ui/duel/normal_duel.gd"): return true
		script = script.get_base_script()
	return false


func _ready() -> void:
	var gradient := Gradient.new()
	gradient.set_color(0, Color(GLOW.get(str(duel.game), Color.WHITE), 0.55))
	gradient.set_color(1, Color(GLOW.get(str(duel.game), Color.WHITE), 0.0))
	var disc := GradientTexture2D.new()
	disc.gradient = gradient
	disc.fill = GradientTexture2D.FILL_RADIAL
	disc.fill_from = Vector2(0.5, 0.5)
	disc.fill_to = Vector2(1.0, 0.5)
	disc.width = 128
	disc.height = 128
	_halo.texture = disc
	add_child(_halo)
	_portrait.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	var material := ShaderMaterial.new()
	material.shader = Shader.new()
	material.shader.code = FADE
	_portrait.material = material
	var path: String = ART.get(str(duel.game), "")
	if Assets.exists(path): _portrait.texture = Assets.texture(path)
	add_child(_portrait)
	_board.draw.connect(_draw_board)
	add_child(_board)


func place(area: Rect2) -> void:
	_area = area
	_update_visible()
	if not visible: return
	var center := area.get_center().x
	if _portrait.texture != null:
		var size := _portrait.texture.get_size()
		var factor := minf((area.size.x - 16.0) / size.x, PORTRAIT_HEIGHT / size.y)
		_portrait.scale = Vector2.ONE * factor
		_portrait.position = Vector2(center, area.position.y + PORTRAIT_TOP + PORTRAIT_HEIGHT - size.y * factor / 2.0)
		_halo.position = _portrait.position
		_halo.scale = Vector2(area.size.x * 0.98, PORTRAIT_HEIGHT * 1.05) / 128.0
	_halo.visible = _portrait.texture != null
	var width := minf(BOARD.x, area.size.x - 14.0)
	_board.position = Vector2(center - width / 2.0, area.position.y + BOARD_TOP)
	_board.set_meta("width", width)
	_board.queue_redraw()


func _update_visible() -> void:
	visible = LauncherSettings.aspect == "stretch" and _area.size.x >= MIN_WIDTH and bool(PortOptions.get_value("rival_strip", true))


## Comandos 0x01 (inicio de turno, 54bab0) emitidos hasta ahora; se guardan con el duelo, asi que
## al continuar una partida la cuenta sigue bien.
func _count_turns(engine: Object) -> void:
	var recorded: Array = engine.recorded
	if recorded.size() < _read:
		_read = 0
		_turns = 0
	while _read < recorded.size():
		if (int(recorded[_read][0]) & 0x7fff) == 1: _turns += 1
		_read += 1


func _process(_delta: float) -> void:
	_update_visible()
	if not visible or not is_instance_valid(duel) or duel._duel == null or duel._visual == null: return
	_count_turns(duel._duel)
	var table: DuelCardTable = duel._visual.table
	var state := [_turns, int(duel._ph_p), Assets.lang]
	for p in [1, 0]:
		state.append_array([duel._hand_cards[p].size(), int(table.piles[p][DuelMem.LOC_DECK]["count"]), int(table.piles[p][DuelMem.LOC_GRAVE]["count"])])
	if state != _state:
		_state = state
		_board.queue_redraw()


func _draw_board() -> void:
	if _state.is_empty(): return
	var width: float = _board.get_meta("width", BOARD.x)
	var style: Dictionary = preload("res://ui/duel/side_decor.gd").STYLE.get(str(duel.game), {})
	var line: Color = style.get("line", Color.WHITE)
	var light: Color = style.get("light", Color.WHITE)
	var box := StyleBoxFlat.new()
	box.bg_color = Color((style.get("dark", Color.BLACK) as Color).darkened(0.45), 0.93)
	box.border_color = line
	box.set_border_width_all(2)
	box.set_corner_radius_all(7)
	box.anti_aliasing_size = 0.6
	_board.draw_style_box(box, Rect2(0, 0, width, BOARD.y))
	var words: Array = TEXT.get(Assets.lang, TEXT["e"])
	var rival: String = NAMES.get(str(duel.game), "CPU")
	if Lan.active() and Lan.remote_name != "": rival = Lan.remote_name.left(9)
	_text(words[0] % maxi(1, _state[0]), Vector2(width / 2, 17), 17, light)
	_board.draw_line(Vector2(12, 32), Vector2(width - 12, 32), line, 1.0)
	var columns := [width * 0.46, width * 0.67, width * 0.88]
	for i in 3: _text(words[1 + i], Vector2(columns[i], 46), 11, line.lightened(0.25))
	for row in 2:
		var y := 73.0 + 33.0 * row
		var turn: bool = _state[1] == 1 - row
		if turn: _board.draw_rect(Rect2(6, y - 15, width - 12, 30), Color(light, 0.12))
		_text([rival, words[4]][row], Vector2(12, y), 15, [Color("ffaa96"), Color("aad7ff")][row], HORIZONTAL_ALIGNMENT_LEFT, width * 0.36)
		for i in 3: _text(str(_state[3 + row * 3 + i]), Vector2(columns[i], y), 18, Color("f4ecd8"))
	_text(words[5] if _state[1] == 0 else words[6] % rival.capitalize(), Vector2(width / 2, 137), 12, light)


func _text(value: String, at: Vector2, size: int, color: Color, align := HORIZONTAL_ALIGNMENT_CENTER, limit := 0.0) -> void:
	var font := ThemeDB.fallback_font
	while limit > 0.0 and size > 8 and font.get_string_size(value, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x > limit: size -= 1
	var w := font.get_string_size(value, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x
	var origin := Vector2(at.x - (w / 2.0 if align == HORIZONTAL_ALIGNMENT_CENTER else 0.0), at.y + (font.get_ascent(size) - font.get_descent(size)) / 2.0)
	_board.draw_string_outline(font, origin, value, HORIZONTAL_ALIGNMENT_LEFT, -1, size, 3, Color(0, 0, 0, 0.7))
	_board.draw_string(font, origin, value, HORIZONTAL_ALIGNMENT_LEFT, -1, size, color)
