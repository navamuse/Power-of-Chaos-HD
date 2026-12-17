extends CanvasLayer
## Joey HD: historial del duelo (como el de Joey HD, estilo Hearthstone; no existe en el original).
## Escucha los avisos de presentacion del duelo (JoeyPresentationAdapter._emit) y no toca el motor:
## invocar, colocar, invocacion especial y por fusion, activar, atacar, voltear, cambiar de posicion
## y mandar al cementerio. El dano o la curacion se suma a la jugada que lo causo.
## Columna a la derecha del campo, lo mas nuevo arriba; borde azul = tuyo, rojo = Joey.
## Lo de Joey boca abajo no se revela. Tecla H: mostrar/ocultar. Opcion en MAS OPCIONES.

const MAX := 6
const X := 737.0
const Y0 := 92.0
const W := 60.0
const H := 39.0
const GAP := 3.0
const BLUE := Color(0.35, 0.6, 1.0)
const RED := Color(1.0, 0.35, 0.3)

const SYMBOL := {"summon": "★", "set": "▼", "special": "✪", "fusion": "⊕", "activate": "✦", "attack": "⚔",
		"direct": "⚔", "flip": "↺", "position": "⇄", "grave": "✖", "lp": "♥"}
const TXT := {
	"summon": {"s": "Invoca", "e": "Summons", "f": "Invoque", "g": "Beschwört", "i": "Evoca"},
	"set": {"s": "Coloca boca abajo", "e": "Sets", "f": "Pose face cachée", "g": "Setzt", "i": "Posiziona coperta"},
	"special": {"s": "Invocación especial", "e": "Special Summon", "f": "Invocation spéciale", "g": "Spezialbeschwörung", "i": "Evocazione speciale"},
	"fusion": {"s": "Invocación por fusión", "e": "Fusion Summon", "f": "Invocation par fusion", "g": "Fusionsbeschwörung", "i": "Evocazione per fusione"},
	"activate": {"s": "Activa", "e": "Activates", "f": "Active", "g": "Aktiviert", "i": "Attiva"},
	"attack": {"s": "Ataca a", "e": "Attacks", "f": "Attaque", "g": "Greift an", "i": "Attacca"},
	"direct": {"s": "Ataque directo", "e": "Direct attack", "f": "Attaque directe", "g": "Direkter Angriff", "i": "Attacco diretto"},
	"flip": {"s": "Voltea", "e": "Flips", "f": "Retourne", "g": "Dreht um", "i": "Gira"},
	"position": {"s": "Cambia de posición", "e": "Changes position", "f": "Change de position", "g": "Ändert Position", "i": "Cambia posizione"},
	"grave": {"s": "Va al cementerio", "e": "Sent to the Graveyard", "f": "Envoyé au cimetière", "g": "Auf den Friedhof", "i": "Al cimitero"},
	"lp": {"s": "Puntos de vida", "e": "Life Points", "f": "Points de vie", "g": "Lebenspunkte", "i": "Punti vita"},
	"you": {"s": "Tú", "e": "You", "f": "Vous", "g": "Du", "i": "Tu"},
	"turn": {"s": "Turno", "e": "Turn", "f": "Tour", "g": "Zug", "i": "Turno"},
	"hidden": {"s": "Carta boca abajo", "e": "Face-down card", "f": "Carte face cachée", "g": "Verdeckte Karte", "i": "Carta coperta"},
}

var entries: Array[Dictionary] = []
var shown := true
var _adapter: Object = null
var _turn := 0
var _last_turn_player := -1
var _lp := [8000, 8000]
var _root: Control
var _detail: PanelContainer
var _detail_label: Label
var _detail_cards: HBoxContainer
var _dirty := true


func _ready() -> void:
	layer = 90
	_root = Control.new()
	_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(_root)
	_detail = PanelContainer.new()
	var box := StyleBoxFlat.new()
	box.bg_color = Color(0.06, 0.04, 0.02, 0.93)
	box.border_color = Color(0.85, 0.7, 0.4, 0.8)
	box.set_border_width_all(1)
	box.set_corner_radius_all(6)
	box.set_content_margin_all(8)
	_detail.add_theme_stylebox_override("panel", box)
	_detail.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_detail.visible = false
	var column := VBoxContainer.new()
	_detail.add_child(column)
	_detail_label = Label.new()
	_detail_label.add_theme_font_size_override("font_size", 11)
	_detail_label.add_theme_color_override("font_color", Color(0.98, 0.9, 0.7))
	column.add_child(_detail_label)
	_detail_cards = HBoxContainer.new()
	column.add_child(_detail_cards)
	add_child(_detail)


func _t(key: String) -> String:
	var row: Dictionary = TXT.get(key, {})
	return str(row.get(Assets.lang, row.get("e", key)))


func enabled() -> bool:
	return bool(PortOptions.get_value("historial", true))


# --- entrada de avisos ----------------------------------------------------------------------

## Lo llama JoeyPresentationAdapter._emit con cada aviso ya pasado a la vista (p = 0 eres tu).
func observe(data: Dictionary, adapter: Object) -> void:
	if adapter != _adapter:
		_adapter = adapter
		entries.clear()
		_turn = 0
		_last_turn_player = -1
		_lp = [8000, 8000]
		_dirty = true
	var tp: int = adapter.turn_player() if adapter.has_method("turn_player") else 0
	if tp != _last_turn_player:
		_last_turn_player = tp
		_turn += 1
	match str(data.get("kind", "")):
		"move": _on_move(data)
		"card_effect":
			if data.get("native_activation", false):
				_add("activate", int(data.get("p", 0)), int(data.get("card", 0)))
		"cmd":
			if int(data.get("op", 0)) == 0x33 and data.get("native_battle", false):
				_on_attack(data, adapter)
		"fusion": _add("fusion", int(data.get("p", 0)), int(data.get("card", 0)))
		"flip": _add("flip", int(data.get("p", 0)), _card_in_zone(adapter, int(data.get("p", 0)), int(data.get("zone", 0))))
		"change_position":
			_add("position", int(data.get("p", 0)), _card_in_zone(adapter, int(data.get("p", 0)), int(data.get("zone", 0))))
		"lp_set": _on_lp(int(data.get("p", 0)), int(data.get("value", 0)))


func _on_move(d: Dictionary) -> void:
	var from := int(d.get("from", 0))
	var to := int(d.get("to", 0))
	var src := (from >> 1) & 15
	var dst := (to >> 1) & 15
	var p := to & 1
	var card := int(d.get("card", 0))
	var face_up := (to & 0x8000) != 0
	if dst < 5:   # zona de monstruo
		if src == 11:
			_add("summon" if face_up else "set", p, card, not face_up)
		elif src in [12, 13, 14, 15]:
			_add("special", p, card, not face_up)
	elif dst >= 5 and dst < 11:   # magia/trampa (las activadas se anotan con card_effect)
		if src == 11 and not face_up:
			_add("set", p, card, true)
	elif dst == 14 and src < 11:
		_add("grave", from & 1, card)


func _on_attack(d: Dictionary, adapter: Object) -> void:
	var args: Array = d.get("args", [0, 5, 0])
	var p := int(d.get("p", 0))
	var attacker := _card_in_zone(adapter, p, int(args[0]))
	var target := int(args[1])
	if target >= 5:
		_add("direct", p, attacker)
	else:
		var e := _add("attack", p, attacker)
		e["target"] = _card_in_zone(adapter, 1 - p, target)
		e["target_hidden"] = _zone_face_down(adapter, 1 - p, target)


func _on_lp(p: int, value: int) -> void:
	var delta := value - int(_lp[p])
	_lp[p] = value
	if delta == 0:
		return
	if not entries.is_empty() and int(entries[0]["turn"]) == _turn:
		var lp: Dictionary = entries[0].get_or_add("lp", {})
		lp[p] = int(lp.get(p, 0)) + delta
		_dirty = true
	else:
		var e := _add("lp", p, 0)
		e["lp"] = {p: delta}


func _add(kind: String, p: int, card: int, hidden := false) -> Dictionary:
	var e := {"kind": kind, "p": p, "card": card, "turn": _turn, "hidden": hidden and p == 1, "lp": {}}
	entries.push_front(e)
	if entries.size() > 40:
		entries.pop_back()
	_dirty = true
	return e


## Carta (id) en la zona z (0-10) del jugador p, leida del motor nativo de Joey.
func _card_in_zone(adapter: Object, p: int, z: int) -> int:
	if adapter == null or not ("engine" in adapter) or z < 0 or z > 10:
		return 0
	var engine: Object = adapter.engine
	var native: int = adapter._native_player(p) if adapter.has_method("_native_player") else p
	var index: int = engine.m.u32(JoeyMem.zone(native, z)) & 0xfff
	return engine.f4022e0(index) & 0xffff if index != 0 else 0


func _zone_face_down(adapter: Object, p: int, z: int) -> bool:
	if adapter == null or not adapter.has_method("zone_flags"):
		return false
	return (int(adapter.zone_flags(p, z)) & 2) == 0


# --- dibujo ---------------------------------------------------------------------------------

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_H and _in_duel():
		shown = not shown
		_dirty = true


func _in_duel() -> bool:
	var screen: Node = Game._screen
	if screen == null or not is_instance_valid(screen):
		return false
	var script: Script = screen.get_script()
	while script != null:   # la escena de Joey (joey_native_normal.gd) hereda del duelo normal
		if str(script.resource_path).ends_with("ui/duel/normal_duel.gd"):
			return true
		script = script.get_base_script()
	return false


func _process(_delta: float) -> void:
	var visible_now := enabled() and shown and _in_duel()
	_root.visible = visible_now
	if not visible_now:
		_detail.visible = false
		return
	if _dirty:
		_dirty = false
		_rebuild()
	_hover()


func _rebuild() -> void:
	for child in _root.get_children():
		child.queue_free()
	for i in mini(MAX, entries.size()):
		var e: Dictionary = entries[i]
		var slot := Panel.new()
		var box := StyleBoxFlat.new()
		box.bg_color = Color(0.05, 0.04, 0.03, 0.78)
		box.border_color = BLUE if int(e["p"]) == 0 else RED
		box.set_border_width_all(2)
		box.set_corner_radius_all(4)
		slot.add_theme_stylebox_override("panel", box)
		slot.position = Vector2(X, Y0 + i * (H + GAP))
		slot.size = Vector2(W, H)
		slot.mouse_filter = Control.MOUSE_FILTER_IGNORE
		slot.set_meta("entry", e)
		_root.add_child(slot)
		var art := TextureRect.new()
		art.texture = _texture(int(e["card"]), bool(e["hidden"]))
		art.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		art.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		art.position = Vector2(3, 3)
		art.size = Vector2(24, H - 6)
		art.mouse_filter = Control.MOUSE_FILTER_IGNORE
		slot.add_child(art)
		var symbol := Label.new()
		symbol.text = SYMBOL.get(e["kind"], "•")
		symbol.position = Vector2(29, 2)
		symbol.add_theme_font_size_override("font_size", 16)
		symbol.add_theme_color_override("font_color", Color(1, 0.88, 0.5))
		slot.add_child(symbol)
		var lp: Dictionary = e.get("lp", {})
		if not lp.is_empty():
			var amount := Label.new()
			var total := 0
			for k in lp:
				total += int(lp[k])
			amount.text = ("%+d" % total)
			amount.position = Vector2(28, 21)
			amount.add_theme_font_size_override("font_size", 9)
			amount.add_theme_color_override("font_color", Color(1, 0.45, 0.4) if total < 0 else Color(0.5, 1, 0.5))
			slot.add_child(amount)


func _texture(card: int, hidden: bool) -> Texture2D:
	if hidden or card == 0:
		return Assets.texture("common/mini/card_ura.png")
	return CardDB.card_texture(card, true)


func _hover() -> void:
	var mouse := _root.get_local_mouse_position()
	for slot in _root.get_children():
		if slot is Control and Rect2(slot.position, slot.size).has_point(mouse) and slot.has_meta("entry"):
			_show_detail(slot.get_meta("entry"), slot.position)
			return
	_detail.visible = false


func _show_detail(e: Dictionary, at: Vector2) -> void:
	var who := _t("you") if int(e["p"]) == 0 else "Joey"
	var lines := PackedStringArray(["%s %d · %s" % [_t("turn"), int(e["turn"]), who], _t(str(e["kind"]))])
	if int(e["card"]) != 0:
		lines.append(_t("hidden") if e["hidden"] else CardDB.name_of(int(e["card"])))
	if e.has("target"):
		lines.append("→ " + (_t("hidden") if e.get("target_hidden", false) else CardDB.name_of(int(e["target"]))))
	var lp: Dictionary = e.get("lp", {})
	for k in lp:
		lines.append("%s: %+d LP" % [_t("you") if int(k) == 0 else "Joey", int(lp[k])])
	_detail_label.text = "\n".join(lines)
	for child in _detail_cards.get_children():
		child.queue_free()
	for pair in [[int(e["card"]), bool(e["hidden"])], [int(e.get("target", 0)), bool(e.get("target_hidden", false))]]:
		if int(pair[0]) == 0:
			continue
		var art := TextureRect.new()
		art.texture = _texture(int(pair[0]), bool(pair[1]))
		art.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		art.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		art.custom_minimum_size = Vector2(62, 90)
		_detail_cards.add_child(art)
	_detail.reset_size()
	_detail.visible = true
	_detail.position = Vector2(at.x - _detail.size.x - 6, clampf(at.y, 4, 600 - _detail.size.y - 4))
