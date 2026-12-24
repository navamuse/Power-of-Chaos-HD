extends Node2D
## Decoracion de los costados en pantallas anchas ("Centrada con decoracion"): el juego queda al
## centro con sus proporciones y a los lados sigue el material de su propio tablero, sin estirar.
## Las texturas salen de los datos del jugador; el marco y las sombras se dibujan aqui.
const STYLE := {
	# patch: trozo liso que se repite en espejo; line/glow: marco junto al juego.
	"yugi": {"patch": ["yugi/duel/detail/detail.png", Rect2(12, 76, 180, 270)],
			"line": Color("c9a24a"), "light": Color("f6e2a0"), "dark": Color("2a1c08"), "tint": Color(1.25, 1.2, 1.15)},
	"kaiba": {"patch": ["kaiba/duel/detail/detail.png", Rect2(12, 78, 180, 270)],
			"line": Color("8fb4d8"), "light": Color("eaf6ff"), "dark": Color("0c2036"), "tint": Color(0.8, 0.85, 0.9)},
	"joey": {"patch": ["joey/duel/field/fie_normal.png", Rect2(190, 320, 58, 78)],
			"line": Color("9aa3ab"), "light": Color("dfe6ea"), "dark": Color("14181c"), "tint": Color(0.8, 0.8, 0.8)},
}
const FRAME := 10.0
## Franjas del tablero que siguen hacia los lados: [altura, trozo, tinte].
const BANDS := {
	"joey": [[0.0, Rect2(100, 0, 150, 75), Color(0.85, 0.85, 0.85)], [522.0, Rect2(100, 522, 150, 78), Color(0.85, 0.85, 0.85)]],
	"kaiba": [[0.0, Rect2(262, 0, 160, 26), Color(1, 1, 1)], [574.0, Rect2(150, 574, 160, 26), Color(1, 1, 1)]],
}

var game := "joey"
var _area := Rect2()
var _inner := Rect2()


func place(area: Rect2, inner: Rect2) -> void:
	if area == _area and inner == _inner: return
	_area = area
	_inner = inner
	queue_redraw()


func _draw() -> void:
	var style: Dictionary = STYLE.get(game, STYLE["joey"])
	draw_rect(_area, style["dark"])
	var left := Rect2(_area.position, Vector2(_inner.position.x - _area.position.x, _area.size.y))
	var right := Rect2(Vector2(_inner.end.x, _area.position.y), Vector2(_area.end.x - _inner.end.x, _area.size.y))
	for side in 2:
		var rect: Rect2 = [left, right][side]
		if rect.size.x < 1.0: continue
		_material(rect, side, style)
		_shade(rect, side)
		_frame(rect, side, style)


## Baldosas desde el borde del juego hacia afuera: los dos lados quedan simetricos.
func _material(rect: Rect2, side: int, style: Dictionary) -> void:
	var texture := Assets.texture(style["patch"][0])
	if texture == null: return
	_tiles(texture, style["patch"][1], rect, side, style["tint"])
	for band: Array in BANDS.get(game, []):
		var source := Assets.texture("%s/duel/field/fie_normal.png" % game)
		if source != null:
			_tiles(source, band[1], Rect2(rect.position.x, _inner.position.y + band[0], rect.size.x, band[1].size.y), side, band[2])


func _tiles(texture: Texture2D, patch: Rect2, rect: Rect2, side: int, tint: Color) -> void:
	var x := 0.0
	var column := 0
	while x < rect.size.x:
		var w := minf(patch.size.x, rect.size.x - x)
		var y := 0.0
		var row := 0
		while y < rect.size.y:
			var h := minf(patch.size.y, rect.size.y - y)
			var flip_x := (column % 2 == 1) != (side == 0)
			var flip_y := row % 2 == 1
			# Cerca del juego empieza siempre el mismo borde del trozo.
			var source := Rect2(patch.end.x - w if column % 2 == 1 else patch.position.x, patch.end.y - h if flip_y else patch.position.y, w, h)
			var at := Vector2(rect.end.x - x - w if side == 0 else rect.position.x + x, rect.position.y + y)
			draw_texture_rect_region(texture, Rect2(at, Vector2(-w if flip_x else w, -h if flip_y else h)), source, tint)
			y += h
			row += 1
		x += w
		column += 1


func _shade(rect: Rect2, side: int) -> void:
	# Mas oscuro hacia afuera: la vista se queda en el juego.
	var near := Color(0, 0, 0, 0.12)
	var far := Color(0, 0, 0, 0.62)
	var a := far if side == 0 else near
	var b := near if side == 0 else far
	draw_polygon(PackedVector2Array([rect.position, Vector2(rect.end.x, rect.position.y), rect.end, Vector2(rect.position.x, rect.end.y)]),
			PackedColorArray([a, b, b, a]))


func _frame(rect: Rect2, side: int, style: Dictionary) -> void:
	var edge := rect.end.x if side == 0 else rect.position.x
	var out := -1.0 if side == 0 else 1.0
	var h := rect.size.y
	var y := rect.position.y
	if game == "yugi":   # cenefa dorada, como el marco de su panel
		for at in [34.0, 560.0]:
			draw_rect(Rect2(rect.position.x, _inner.position.y + at, rect.size.x, 6), style["dark"])
			draw_rect(Rect2(rect.position.x, _inner.position.y + at + 1.5, rect.size.x, 3), (style["line"] as Color).darkened(0.25))
	# sombra que el marco deja sobre la decoracion
	for i in 14:
		draw_rect(Rect2(edge + out * (FRAME + i) - (1.0 if side == 0 else 0.0), y, 1, h), Color(0, 0, 0, 0.45 * (1.0 - i / 14.0)))
	var bar := func(from: float, width: float, color: Color) -> void:
		draw_rect(Rect2(edge + out * from - (width if side == 0 else 0.0), y, width, h), color)
	bar.call(0.0, FRAME, style["dark"])
	bar.call(1.5, FRAME - 3.0, style["line"])
	bar.call(3.0, 1.5, style["light"])
	bar.call(FRAME - 3.5, 1.5, (style["line"] as Color).darkened(0.45))
