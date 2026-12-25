extends CanvasLayer
## Joey HD: "MAS OPCIONES" (las opciones del port del proyecto Joey HD) sobre el port de Shinigamy19.
## Boton arriba a la izquierda en el titulo; F10 lo abre en cualquier pantalla.
## Se guarda en PoC Data/joey_hd.cfg. Las opciones de pantalla, FPS y velocidad usan LauncherSettings
## del port (las mismas que su lanzador).

const FILE := "joey_hd.cfg"
const LANGS := ["spa", "eng", "fra", "ger", "ita"]
const LANG_NAMES := {"spa": "Español", "eng": "English", "fra": "Français", "ger": "Deutsch", "ita": "Italiano"}
const LETTER := {"spa": "s", "eng": "e", "fra": "f", "ger": "g", "ita": "i"}
const VOICE_NAMES := {"s": "Español", "e": "English", "g": "Deutsch", "f": "Français", "i": "Italiano", "j": "日本語"}
const GAME_NAMES := {"yugi": "Yugi", "kaiba": "Kaiba", "joey": "Joey"}
const RES_OPTS := ["1280x720", "1366x768", "1600x900", "1920x1080", "2560x1440", "3840x2160", "1024x768", "1280x960", "1600x1200"]
const GOLD := Color(0.98, 0.84, 0.45)
const GOLD_DIM := Color(0.85, 0.7, 0.4, 0.7)

## Textos del menu de Joey HD (title_scene.gd), mas los nuevos.
const TXT := {
	"more": {"s": "MÁS OPCIONES", "e": "MORE OPTIONS", "f": "PLUS D'OPTIONS", "g": "WEITERE OPTIONEN", "i": "ALTRE OPZIONI"},
	"title": {"s": "OPCIONES DEL PORT", "e": "PORT OPTIONS", "f": "OPTIONS DU PORT", "g": "PORT-OPTIONEN", "i": "OPZIONI DEL PORT"},
	"tab_game": {"s": "JUEGO", "e": "GAME", "f": "JEU", "g": "SPIEL", "i": "GIOCO"},
	"tab_video": {"s": "IMAGEN", "e": "VIDEO", "f": "IMAGE", "g": "BILD", "i": "IMMAGINE"},
	"tab_sound": {"s": "SONIDO", "e": "SOUND", "f": "SON", "g": "TON", "i": "SUONO"},
	"lang": {"s": "Idioma de textos", "e": "Text language", "f": "Langue des textes", "g": "Textsprache", "i": "Lingua dei testi"},
	"voice": {"s": "Idioma de voces", "e": "Voice language", "f": "Langue des voix", "g": "Sprache der Stimmen", "i": "Lingua delle voci"},
	"names": {"s": "Nombres de cartas", "e": "Card names", "f": "Noms des cartes", "g": "Kartennamen", "i": "Nomi delle carte"},
	"names_eng": {"s": "Inglés", "e": "English", "f": "Anglais", "g": "Englisch", "i": "Inglese"},
	"names_loc": {"s": "Español", "e": "Language", "f": "Français", "g": "Deutsch", "i": "Italiano"},
	"speed": {"s": "Velocidad del duelo", "e": "Duel speed", "f": "Vitesse du duel", "g": "Duell-Tempo", "i": "Velocità del duello"},
	"speed_1.0": {"s": "Normal", "e": "Normal", "f": "Normale", "g": "Normal", "i": "Normale"},
	"speed_2.0": {"s": "Rápida", "e": "Fast", "f": "Rapide", "g": "Schnell", "i": "Veloce"},
	"fast": {"s": "Juego rápido (sin voces en el duelo)", "e": "Fast play (no duel voices)", "f": "Jeu rapide (sans voix)", "g": "Schnelles Spiel (ohne Stimmen)", "i": "Gioco rapido (senza voci)"},
	"winmode": {"s": "Modo de pantalla", "e": "Display mode", "f": "Mode d'affichage", "g": "Anzeigemodus", "i": "Modalità schermo"},
	"winmode_window": {"s": "Ventana", "e": "Window", "f": "Fenêtre", "g": "Fenster", "i": "Finestra"},
	"winmode_borderless": {"s": "Pantalla completa", "e": "Fullscreen", "f": "Plein écran", "g": "Vollbild", "i": "Schermo intero"},
	"winmode_exclusive": {"s": "Completa exclusiva", "e": "Exclusive fullscreen", "f": "Plein écran exclusif", "g": "Exklusives Vollbild", "i": "Schermo intero esclusivo"},
	"res": {"s": "Resolución (ventana)", "e": "Resolution (window)", "f": "Résolution (fenêtre)", "g": "Auflösung (Fenster)", "i": "Risoluzione (finestra)"},
	"fps": {"s": "Límite de FPS", "e": "FPS limit", "f": "Limite d'IPS", "g": "FPS-Limit", "i": "Limite FPS"},
	"monitor": {"s": "Del monitor (V-Sync)", "e": "Monitor (V-Sync)", "f": "Écran (V-Sync)", "g": "Monitor (V-Sync)", "i": "Monitor (V-Sync)"},
	"aspect": {"s": "Imagen", "e": "Picture", "f": "Image", "g": "Bild", "i": "Immagine"},
	"aspect_stretch": {"s": "Expandida", "e": "Expanded", "f": "Étendue", "g": "Erweitert", "i": "Estesa"},
	"aspect_original": {"s": "Original (4:3)", "e": "Original (4:3)", "f": "Originale (4:3)", "g": "Original (4:3)", "i": "Originale (4:3)"},
	"aspect_overlay": {"s": "4:3 con fondo", "e": "4:3 with background", "f": "4:3 avec fond", "g": "4:3 mit Hintergrund", "i": "4:3 con sfondo"},
	"fpsshow": {"s": "Mostrar FPS", "e": "Show FPS", "f": "Afficher les IPS", "g": "FPS anzeigen", "i": "Mostra FPS"},
	"strip": {"s": "Rival y contadores al costado", "e": "Rival and counters at the side", "f": "Rival et compteurs sur le côté", "g": "Rivale und Zähler am Rand", "i": "Rivale e contatori a lato"},
	"quality": {"s": "Gráficos", "e": "Graphics", "f": "Graphismes", "g": "Grafik", "i": "Grafica"},
	"quality_hd": {"s": "HD", "e": "HD", "f": "HD", "g": "HD", "i": "HD"},
	"quality_orig": {"s": "Originales", "e": "Original", "f": "Originaux", "g": "Original", "i": "Originali"},
	"cards": {"s": "Cartas", "e": "Cards", "f": "Cartes", "g": "Karten", "i": "Carte"},
	"cards_default": {"s": "Por defecto", "e": "Default", "f": "Par défaut", "g": "Standard", "i": "Predefinite"},
	"cards_classic": {"s": "Clásicas", "e": "Classic", "f": "Classiques", "g": "Klassisch", "i": "Classiche"},
	"vol_music": {"s": "Música", "e": "Music", "f": "Musique", "g": "Musik", "i": "Musica"},
	"vol_sfx": {"s": "Efectos", "e": "Effects", "f": "Effets", "g": "Effekte", "i": "Effetti"},
	"vol_voice": {"s": "Voces", "e": "Voices", "f": "Voix", "g": "Stimmen", "i": "Voci"},
	"voice_add": {"s": "Agregar voces…", "e": "Add voices…", "f": "Ajouter des voix…", "g": "Stimmen hinzufügen…", "i": "Aggiungi voci…"},
	"voice_more": {"s": "Otro idioma", "e": "Another language", "f": "Autre langue", "g": "Andere Sprache", "i": "Altra lingua"},
	"voice_help": {"s": "Elige el Voice.dat de tu copia en otro idioma.", "e": "Pick the Voice.dat from your copy in another language.", "f": "Choisis le Voice.dat de ta copie dans une autre langue.", "g": "Wähle die Voice.dat deiner Kopie in einer anderen Sprache.", "i": "Scegli il Voice.dat della tua copia in un'altra lingua."},
	"voice_busy": {"s": "Agregando voces… %d %%", "e": "Adding voices… %d %%", "f": "Ajout des voix… %d %%", "g": "Stimmen werden hinzugefügt… %d %%", "i": "Aggiunta voci… %d %%"},
	"voice_done": {"s": "Voces agregadas: ", "e": "Voices added: ", "f": "Voix ajoutées : ", "g": "Stimmen hinzugefügt: ", "i": "Voci aggiunte: "},
	"voice_format": {"s": "Ese archivo no es un Voice.dat de Power of Chaos.", "e": "That file is not a Power of Chaos Voice.dat.", "f": "Ce fichier n'est pas un Voice.dat de Power of Chaos.", "g": "Diese Datei ist keine Voice.dat von Power of Chaos.", "i": "Questo file non è un Voice.dat di Power of Chaos."},
	"voice_open": {"s": "No se pudo abrir el archivo.", "e": "The file could not be opened.", "f": "Impossible d'ouvrir le fichier.", "g": "Die Datei konnte nicht geöffnet werden.", "i": "Impossibile aprire il file."},
	"voice_read": {"s": "El archivo está incompleto o dañado.", "e": "The file is incomplete or damaged.", "f": "Le fichier est incomplet ou endommagé.", "g": "Die Datei ist unvollständig oder beschädigt.", "i": "Il file è incompleto o danneggiato."},
	"voice_space": {"s": "No se pudieron guardar las voces (¿falta espacio?).", "e": "The voices could not be saved (not enough space?).", "f": "Impossible d'enregistrer les voix (espace insuffisant ?).", "g": "Die Stimmen konnten nicht gespeichert werden (zu wenig Speicher?).", "i": "Impossibile salvare le voci (spazio insufficiente?)."},
	"qualnote": {"s": "Los cambios se aplican al momento.", "e": "Changes apply instantly.", "f": "Les changements s'appliquent immédiatement.", "g": "Änderungen gelten sofort.", "i": "Le modifiche si applicano subito."},
	"hddir": {"s": "Carpeta HD", "e": "HD folder", "f": "Dossier HD", "g": "HD-Ordner", "i": "Cartella HD"},
	"hdpick": {"s": "Elegir carpeta…", "e": "Choose folder…", "f": "Choisir un dossier…", "g": "Ordner wählen…", "i": "Scegli cartella…"},
	"hdfound": {"s": "%d archivos HD", "e": "%d HD files", "f": "%d fichiers HD", "g": "%d HD-Dateien", "i": "%d file HD"},
	"hdnone": {"s": "No encontrada", "e": "Not found", "f": "Introuvable", "g": "Nicht gefunden", "i": "Non trovata"},
	"hdhelp": {"s": "La carpeta que tiene interfaz_hd, cartas_hd, cartas_base y cartas.json.", "e": "The folder with interfaz_hd, cartas_hd, cartas_base and cartas.json.", "f": "Le dossier avec interfaz_hd, cartas_hd, cartas_base et cartas.json.", "g": "Der Ordner mit interfaz_hd, cartas_hd, cartas_base und cartas.json.", "i": "La cartella con interfaz_hd, cartas_hd, cartas_base e cartas.json."},
	"paused": {"s": "CONFIGURACIÓN", "e": "SETTINGS", "f": "PARAMÈTRES", "g": "EINSTELLUNGEN", "i": "IMPOSTAZIONI"},
	"to_menu": {"s": "SALIR AL MENÚ", "e": "EXIT TO MENU", "f": "MENU PRINCIPAL", "g": "ZUM MENÜ", "i": "ESCI AL MENU"},
	"to_games": {"s": "SALIR AL SELECTOR DE JUEGO", "e": "EXIT TO GAME SELECT", "f": "CHOIX DU JEU", "g": "ZUR SPIELAUSWAHL", "i": "SCELTA DEL GIOCO"},
	"sure": {"s": "¿SEGURO? PULSA OTRA VEZ", "e": "SURE? PRESS AGAIN", "f": "SÛR ? APPUIE ENCORE", "g": "SICHER? NOCHMAL DRÜCKEN", "i": "SICURO? PREMI ANCORA"},
	"kept": {"s": "El duelo queda guardado: se retoma en el selector, con «Continuar».", "e": "The duel is saved: resume it from the game selector with \"Continue\".", "f": "Le duel est sauvegardé : reprends-le depuis le choix du jeu, avec « Continue ».", "g": "Das Duell wird gespeichert: in der Spielauswahl mit „Continue“ fortsetzen.", "i": "Il duello viene salvato: riprendilo dalla scelta del gioco con «Continue»."},
	"lost": {"s": "Este duelo no se guarda: si sales, se pierde.", "e": "This duel is not saved: it is lost if you leave.", "f": "Ce duel n'est pas sauvegardé : il sera perdu.", "g": "Dieses Duell wird nicht gespeichert und geht verloren.", "i": "Questo duello non viene salvato: uscendo si perde."},
	"resume": {"s": "SEGUIR", "e": "RESUME", "f": "REPRENDRE", "g": "WEITER", "i": "RIPRENDI"},
	"keys": {"s": "Z: lupa · P: pausa en el duelo · F10: opciones", "e": "Z: magnifier · P: pause in duel · F10: options", "f": "Z : loupe · P : pause · F10 : options", "g": "Z: Lupe · P: Pause · F10: Optionen", "i": "Z: lente · P: pausa · F10: opzioni"},
	"back": {"s": "VOLVER", "e": "BACK", "f": "RETOUR", "g": "ZURÜCK", "i": "INDIETRO"},
}

## Botones redondos para el telefono: pausa (P) y lupa (Z).
class TouchButton extends Control:
	var kind := ""
	var on := false:
		set(value):
			if on != value:
				on = value
				queue_redraw()
	func _init(name_kind: String) -> void:
		kind = name_kind
		size = Vector2(56, 56)
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		visible = false
	func _draw() -> void:
		var c := size / 2.0
		var ink := Color.WHITE if on else GOLD
		draw_circle(c, 26, Color(0.5, 0.3, 0.1, 0.9) if on else Color(0.12, 0.07, 0.03, 0.7))
		draw_arc(c, 26, 0, TAU, 48, ink, 2, true)
		if kind == "pause":
			draw_rect(Rect2(c + Vector2(-9, -10), Vector2(6, 20)), ink)
			draw_rect(Rect2(c + Vector2(3, -10), Vector2(6, 20)), ink)
		else:
			draw_arc(c + Vector2(-3, -3), 9, 0, TAU, 32, ink, 3, true)
			draw_line(c + Vector2(4, 4), c + Vector2(12, 12), ink, 4, true)

var _config := ConfigFile.new()
var _touch_pause: TouchButton
var _touch_lens: TouchButton
var _touch_target: Control    # boton pulsado con el dedo
var _touch_finger := -1
var _lens_finger := -1
var _button: Button
var _panel: PanelContainer
var _fps_label: Label
var _lang_changed := false
var _last_tab := 0
var _layout_key := Vector4.ZERO
var _paused: Node = null
var _paused_mode := Node.PROCESS_MODE_INHERIT
var _mouse_mode := Input.MOUSE_MODE_VISIBLE


func _ready() -> void:
	layer = 120
	process_mode = Node.PROCESS_MODE_ALWAYS
	_config.load(Paths.storage_dir.path_join(FILE))
	CardDB.ENGLISH_NAMES = bool(get_value("names_eng", true))
	HdLayer.classic = get_value("cards", "default") == "classic"
	Assets.voice_override = str(get_value("voice", ""))
	_build_button()
	_build_fps()
	_touch_pause = TouchButton.new("pause")
	add_child(_touch_pause)
	if _mobile():
		_touch_lens = TouchButton.new("lens")
		add_child(_touch_lens)
	else:   # en PC se pulsa con el raton; la lupa sigue en la tecla Z
		_touch_pause.mouse_filter = Control.MOUSE_FILTER_STOP
		_touch_pause.mouse_entered.connect(func() -> void: _touch_pause.on = true)
		_touch_pause.mouse_exited.connect(func() -> void: _touch_pause.on = false)
		_touch_pause.gui_input.connect(func(event: InputEvent) -> void:
			if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
				_touch_pause.on = false
				open())
	_apply_volumes.call_deferred()


func _exit_tree() -> void:
	if _voice_thread != null:
		_voice_thread.wait_to_finish()
	HdLayer.shutdown()


func get_value(key: String, default: Variant) -> Variant:
	return _config.get_value("opciones", key, default)


func _save_opt(key: String, value: Variant) -> void:
	_config.set_value("opciones", key, value)
	_config.save(Paths.storage_dir.path_join(FILE))


func _t(key: String) -> String:
	var row: Dictionary = TXT.get(key, {})
	return str(row.get(Assets.lang, row.get("e", key)))


# --- boton y contador ---------------------------------------------------------------------

func _build_button() -> void:
	_button = Button.new()
	_button.position = Vector2(10, 10)
	_style(_button)
	_button.pressed.connect(open)
	_button.visible = false
	add_child(_button)


func _build_fps() -> void:
	_fps_label = Label.new()
	_fps_label.add_theme_color_override("font_color", Color.YELLOW)
	_fps_label.add_theme_color_override("font_outline_color", Color.BLACK)
	_fps_label.add_theme_constant_override("outline_size", 4)
	_fps_label.add_theme_font_size_override("font_size", 18)
	_fps_label.anchor_left = 1.0
	_fps_label.anchor_right = 1.0
	_fps_label.offset_left = -110
	_fps_label.offset_top = 6
	add_child(_fps_label)


static func _mobile() -> bool:
	return OS.has_feature("mobile") or Paths.cmdline_value("mobile-controls") == "true"


func panel_open() -> bool:
	return _panel != null and _panel.visible


## Boton atras de Android. true si se uso para cerrar algo de aqui.
func back() -> bool:
	if panel_open():
		close()
		return true
	if _touch_lens != null and Lupa.touch_on:
		Lupa.set_touch(false)
		return true
	return false


## La capa tactil (core/mobile_pointer.gd) se queda con todos los toques y los convierte en clics
## para la pantalla del juego. Aqui se apartan los del panel, sus botones y la lupa.
## Con el panel abierto el toque llega como raton emulado: sin eso, al abrir una lista desplegable
## (que es otra ventana) ya no respondia nada.
func takes_touch(event: InputEvent) -> bool:
	if not (event is InputEventScreenTouch or event is InputEventScreenDrag):
		return false
	if panel_open():
		return true
	if event is InputEventScreenTouch and event.pressed:
		for button: Control in [_button, _touch_pause, _touch_lens]:
			if button != null and button.visible and button.get_global_rect().grow(6).has_point(event.position):
				_touch_target = button
				_touch_finger = event.index
				get_viewport().set_input_as_handled()
				return true
		if Lupa.touch_on:
			_lens_finger = event.index
			Lupa.touch_at(event.position)
			get_viewport().set_input_as_handled()
			return true
		return false
	if event.index == _touch_finger:
		get_viewport().set_input_as_handled()
		if event is InputEventScreenTouch:
			var target := _touch_target
			_touch_finger = -1
			_touch_target = null
			if target != null and not event.canceled and target.visible \
					and target.get_global_rect().grow(12).has_point(event.position):
				if target == _touch_lens:
					Lupa.set_touch(not Lupa.touch_on)
				else:
					open()
		return true
	if event.index == _lens_finger:
		get_viewport().set_input_as_handled()
		if event is InputEventScreenTouch:
			_lens_finger = -1
			Lupa.touch_end()
		elif Lupa.touch_on:
			Lupa.touch_at(event.position)
		return true
	return false


## Arriba al medio de la franja derecha. Sin franja (4:3), en el telefono van arriba a la izquierda y
## en PC no se muestran: taparian el tablero y la tecla P sigue sirviendo.
func _place_touch_buttons(screen: Node) -> void:
	var path := str(screen.get_script().resource_path) if screen != null and is_instance_valid(screen) and screen.get_script() != null else ""
	var duel := _in_duel()
	var view := get_viewport().get_visible_rect()
	var end := game_rect().end.x
	if is_instance_valid(Game._screen_host) and is_instance_valid(screen) and screen.is_inside_tree():
		end = Game._screen_host._container.position.x + 800.0
	var strip := view.end.x - end
	var x := end + (strip - 56.0) / 2.0 if strip >= 66.0 else view.position.x + 6.0
	_touch_pause.visible = duel and not panel_open() and (strip >= 66.0 or _mobile())
	_touch_pause.position = Vector2(x, view.position.y + 14)
	if _touch_lens == null:
		return
	_touch_lens.visible = (duel or path.ends_with("deck_editor.gd") or path.ends_with("card_list.gd")) and not panel_open()
	if duel and strip >= 150.0:   # las dos en fila: debajo va el retrato del rival
		_touch_pause.position.x = end + strip / 2.0 - 64.0
		_touch_lens.position = Vector2(end + strip / 2.0 + 8.0, view.position.y + 14)
	else:
		_touch_lens.position = Vector2(x, view.position.y + (84 if duel else 14))
	if Lupa.touch_on and not _touch_lens.visible:
		Lupa.set_touch(false)
	_touch_lens.on = Lupa.touch_on


func _process(_delta: float) -> void:
	var screen: Node = Game._screen
	var on_title := screen != null and is_instance_valid(screen) and screen.get_script() != null \
			and str(screen.get_script().resource_path).ends_with("ui/title/title_screen.gd")
	_button.visible = on_title and (_panel == null or not _panel.visible)
	_button.position = game_rect().position + Vector2(10, 10)
	# Solo se recoloca si cambia la ventana o el tamano del panel (rehacerlo cada fotograma lo trababa).
	if _panel != null and _panel.visible:
		var key := Vector4(get_viewport().get_visible_rect().size.x, get_viewport().get_visible_rect().size.y, _panel.size.x, _panel.size.y)
		if key != _layout_key:
			_layout_key = key
			_center()
	_button.text = _t("more")
	_place_touch_buttons(screen)
	if _voice_thread != null:
		_show_voice_status()
	_fps_label.visible = bool(get_value("fpsshow", false))
	if _fps_label.visible:
		_fps_label.text = "%d FPS" % Engine.get_frames_per_second()


## Cuadro 4:3 del juego en coordenadas de pantalla: en "4:3 con fondo" la ventana se ensancha
## (aspecto EXPAND) y el juego queda en el centro; en los otros modos es toda la vista.
func game_rect() -> Rect2:
	var view := get_viewport().get_visible_rect()
	var size := view.size
	if size.x * 3.0 > size.y * 4.0:
		size.x = size.y * 4.0 / 3.0
	else:
		size.y = size.x * 3.0 / 4.0
	return Rect2(view.position + (view.size - size) / 2.0, size)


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


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		var in_duel := _in_duel()
		if (event.keycode == KEY_F10 and not in_duel) or (event.keycode == KEY_P and in_duel):
			if _panel != null and _panel.visible:
				close()
			else:
				open()
			get_viewport().set_input_as_handled()
		elif event.keycode == KEY_ESCAPE and _panel != null and _panel.visible:
			close()
			get_viewport().set_input_as_handled()


# --- panel --------------------------------------------------------------------------------

func open() -> void:
	if _panel != null:
		_panel.queue_free()
	_lang_changed = false
	_panel = PanelContainer.new()
	var box := StyleBoxFlat.new()
	box.bg_color = Color(0.08, 0.05, 0.03, 0.96)
	box.border_color = GOLD_DIM
	box.set_border_width_all(2)
	box.set_corner_radius_all(10)
	box.set_content_margin_all(18)
	_panel.add_theme_stylebox_override("panel", box)
	_panel.set_anchors_preset(Control.PRESET_CENTER)
	_panel.custom_minimum_size = Vector2(620, 0)
	add_child(_panel)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 8)
	_panel.add_child(column)
	var title := Label.new()
	var pausing := _in_duel()
	title.text = _t("paused") if pausing else _t("title")
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.add_theme_color_override("font_color", GOLD)
	title.add_theme_font_size_override("font_size", 24)
	column.add_child(title)
	var tabs := TabContainer.new()
	if _mobile():
		tabs.add_theme_font_size_override("font_size", 22)
	tabs.custom_minimum_size = Vector2(580, 340)   # cabe en 800x600 con titulo, notas y VOLVER
	column.add_child(tabs)
	tabs.add_child(_scroll(_game_tab()))
	tabs.add_child(_scroll(_video_tab()))
	tabs.add_child(_scroll(_sound_tab()))
	if Paths.cmdline_value("panel-tab").is_valid_int():   # pruebas: abrir en una pestana
		_last_tab = Paths.cmdline_value("panel-tab").to_int()
	tabs.current_tab = clampi(_last_tab, 0, 2)
	tabs.tab_changed.connect(func(i: int) -> void: _last_tab = i)
	var note := Label.new()
	note.text = _t("qualnote")
	note.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	note.add_theme_color_override("font_color", GOLD_DIM)
	note.add_theme_font_size_override("font_size", 14)
	column.add_child(note)
	var keys := Label.new()
	keys.text = _t("keys")
	keys.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	keys.add_theme_color_override("font_color", GOLD_DIM)
	keys.add_theme_font_size_override("font_size", 13)
	column.add_child(keys)
	keys.visible = not _mobile()
	var back := Button.new()
	back.text = _t("resume") if pausing else _t("back")
	_style(back)
	back.pressed.connect(close)
	if pausing:
		var exits := HBoxContainer.new()
		exits.alignment = BoxContainer.ALIGNMENT_CENTER
		exits.add_theme_constant_override("separation", 10)
		column.add_child(exits)
		exits.add_child(back)
		back.add_theme_font_size_override("font_size", 16)
		for target: String in ["to_menu", "to_games"]:
			_exit_button(exits, target, note)
	else:
		back.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
		column.add_child(back)
	# La pantalla de abajo queda en pausa: no recibe los clics del panel ni sigue el duelo.
	var screen: Node = Game._screen
	if screen != null and is_instance_valid(screen) and _paused == null and Game.duel_mode != 3:
		# La transicion entre pantallas tambien la detiene: se termina antes. Si no, el panel guardaba
		# "detenida" como estado normal y al cerrarlo quedaba congelada (cambio de idioma).
		if is_instance_valid(Game._scene_wipe):
			Game._scene_wipe.finish()
			Game._scene_wipe = null
		_paused = screen
		_paused_mode = screen.process_mode
		if _paused_mode == Node.PROCESS_MODE_DISABLED:
			_paused_mode = Node.PROCESS_MODE_INHERIT
		screen.process_mode = Node.PROCESS_MODE_DISABLED
	if is_instance_valid(Game._mobile_pointer):
		Game._mobile_pointer.cancel()
		Input.emulate_mouse_from_touch = true
	Lupa.set_touch(false)
	_mouse_mode = Input.mouse_mode
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_center.call_deferred()


## Salidas del duelo. Piden pulsar dos veces: un toque sin querer no corta la partida.
func _exit_button(row: HBoxContainer, target: String, note: Label) -> void:
	var button := Button.new()
	button.text = _t(target)
	_style(button)
	button.add_theme_font_size_override("font_size", 16)
	button.pressed.connect(func() -> void:
		if not button.has_meta("sure"):
			for other in row.get_children():   # solo una queda a la espera
				if other.has_meta("sure"):
					other.remove_meta("sure")
					other.text = _t(other.get_meta("target"))
			button.set_meta("sure", true)
			button.custom_minimum_size.x = button.size.x
			button.text = _t("sure")
			note.text = _t("kept" if Game._screen.get("checkpoint_enabled") else "lost")
			note.add_theme_color_override("font_color", GOLD)
			return
		_leave_duel(target))
	button.set_meta("target", target)
	row.add_child(button)


func _leave_duel(target: String) -> void:
	var screen: Node = Game._screen
	if screen.has_method("_save_checkpoint"):
		screen._save_checkpoint(true)
	close()
	if Lan.active():
		Lan.close()
	Game.joey_demo = false
	Audio.stop_music()
	if target == "to_games":
		Game.open_launcher()
	else:
		Game.open_title(Game.current_game)


func _center() -> void:
	if _panel == null:
		return
	if _panel.size != _panel.get_combined_minimum_size():
		_panel.reset_size()
	var rect := game_rect()
	_panel.position = (rect.position + (rect.size - _panel.size) / 2.0).round()


## Cada pestana se desliza (rueda o barra) si su contenido no cabe.
func _scroll(tab: VBoxContainer) -> ScrollContainer:
	var scroll := ScrollContainer.new()
	scroll.name = tab.name
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	scroll.vertical_scroll_mode = ScrollContainer.SCROLL_MODE_AUTO
	tab.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scroll.add_child(tab)
	return scroll


func close() -> void:
	if _panel == null:
		return
	_panel.queue_free()
	_panel = null
	if is_instance_valid(Game._mobile_pointer):
		Input.emulate_mouse_from_touch = false
	if _paused != null and is_instance_valid(_paused):
		_paused.process_mode = _paused_mode
	_paused = null
	# La pantalla pudo cambiar con el panel abierto (idioma, salir): el raton se oculta solo si
	# hay un cursor propio del juego dibujandose.
	var cursor_script := load("res://ui/duel/duel_cursor_visual.gd")
	Input.mouse_mode = Input.MOUSE_MODE_HIDDEN if cursor_script._mouse_owners > 0 else Input.MOUSE_MODE_VISIBLE


## Idioma al momento: el titulo se vuelve a dibujar en el idioma nuevo y el panel se reabre
## en la misma pestana; en el resto de pantallas los graficos con idioma cambian en su sitio.
func _relang() -> void:
	var screen: Node = Game._screen
	var on_title := screen != null and is_instance_valid(screen) and screen.get_script() != null \
			and str(screen.get_script().resource_path).ends_with("ui/title/title_screen.gd")
	if on_title and Game.current_game != "":
		close()
		Game.open_title(Game.current_game)
		await get_tree().process_frame
		await get_tree().process_frame
	open()


func _tab(name_key: String) -> VBoxContainer:
	var tab := VBoxContainer.new()
	tab.name = _t(name_key)
	tab.add_theme_constant_override("separation", 10 if _mobile() else 6)   # en PC caben todas sin deslizar
	return tab


func _row(tab: Container, key: String, control: Control) -> void:
	var row := HBoxContainer.new()
	var label := Label.new()
	label.text = _t(key)
	label.custom_minimum_size = Vector2(300, 0)
	label.add_theme_color_override("font_color", GOLD)
	label.add_theme_font_size_override("font_size", 18)
	row.add_child(label)
	control.custom_minimum_size = Vector2(260, 46 if _mobile() else 32)
	row.add_child(control)
	tab.add_child(row)


func _choice(items: Array, labels: Array, current: Variant, on_pick: Callable) -> OptionButton:
	var option := OptionButton.new()
	for i in items.size():
		option.add_item(str(labels[i]), i)
	if _mobile():   # mas grande: se elige con el dedo
		option.add_theme_font_size_override("font_size", 19)
		option.get_popup().add_theme_font_size_override("font_size", 21)
		option.get_popup().add_theme_constant_override("v_separation", 18)
	option.selected = maxi(0, items.find(current))
	option.item_selected.connect(func(i: int) -> void: on_pick.call(items[i]))
	return option


func _game_tab() -> VBoxContainer:
	var tab := _tab("tab_game")
	var langs: Array = LANGS.duplicate()
	_row(tab, "lang", _choice(langs, langs.map(func(l): return LANG_NAMES[l]), Assets.text_language(),
		func(l: String) -> void:
			Assets.remember_language(LETTER[l])
			CardTextBuilder.restart()
			Assets.refresh_textures()
			_relang.call_deferred()))
	_row(tab, "names", _choice([true, false], [_t("names_eng"), _t("names_loc")], CardDB.ENGLISH_NAMES,
		func(v: bool) -> void:
			CardDB.ENGLISH_NAMES = v
			_save_opt("names_eng", v)
			CardTextBuilder.restart()
			Assets.refresh_textures()))
	_row(tab, "speed", _choice([1.0, 2.0], [_t("speed_1.0"), _t("speed_2.0")], LauncherSettings.simulation_speed,
		func(v: float) -> void:
			LauncherSettings.simulation_speed = v
			LauncherSettings.save_preferences()
			Engine.time_scale = v if Game.current_game != "" else 1.0))
	_row(tab, "fast", _choice([false, true], ["No", "Sí" if Assets.lang == "s" else "On"], LauncherSettings.fast_play,
		func(v: bool) -> void:
			LauncherSettings.fast_play = v
			LauncherSettings.save_preferences()))
	return tab


func _video_tab() -> VBoxContainer:
	var tab := _tab("tab_video")
	var window := get_window()
	var mode := "window"
	if window.mode == Window.MODE_EXCLUSIVE_FULLSCREEN:
		mode = "exclusive"
	elif window.mode == Window.MODE_FULLSCREEN:
		mode = "borderless"
	if not _mobile():   # ventana y resolucion no existen en el telefono
		_window_rows(tab, window, mode)
	var rates: Array = LauncherSettings.FRAME_RATES.duplicate()
	_row(tab, "fps", _choice(rates, rates.map(func(r): return _t("monitor") if r == 0 else str(r)), LauncherSettings.frame_rate,
		func(v: int) -> void:
			LauncherSettings.frame_rate = v
			LauncherSettings.save_preferences()))
	var aspects: Array = LauncherSettings.ASPECTS.duplicate()
	_row(tab, "aspect", _choice(aspects, aspects.map(func(a): return _t("aspect_" + a)), LauncherSettings.aspect,
		func(v: String) -> void:
			LauncherSettings.aspect = v
			LauncherSettings.save_preferences()
			Game.apply_aspect_live()))
	_row(tab, "strip", _choice([true, false], ["Sí" if Assets.lang == "s" else "On", "No"], bool(get_value("rival_strip", true)),
		func(v: bool) -> void: _save_opt("rival_strip", v)))
	_row(tab, "fpsshow", _choice([false, true], ["No", "Sí" if Assets.lang == "s" else "On"], bool(get_value("fpsshow", false)),
		func(v: bool) -> void: _save_opt("fpsshow", v)))
	_row(tab, "quality", _choice(["hd", "orig"], [_t("quality_hd"), _t("quality_orig")], str(get_value("quality", "hd")),
		func(v: String) -> void:
			_save_opt("quality", v)
			HdLayer.set_enabled(v == "hd")))
	if not HdLayer._scanned:
		HdLayer.setup(Paths.storage_dir)
	if HdLayer.missing() and not _mobile():   # el launcher ya la deja puesta: solo si no aparece
		_hd_rows(tab)
	_row(tab, "cards", _choice(["default", "classic"], [_t("cards_default"), _t("cards_classic")], str(get_value("cards", "default")),
		func(v: String) -> void:
			_save_opt("cards", v)
			HdLayer.classic = v == "classic"
			Assets.refresh_textures()))
	return tab


func _window_rows(tab: VBoxContainer, window: Window, mode: String) -> void:
	_row(tab, "winmode", _choice(["window", "borderless", "exclusive"],
		[_t("winmode_window"), _t("winmode_borderless"), _t("winmode_exclusive")], mode,
		func(v: String) -> void:
			var target: Window.Mode = {"window": Window.MODE_WINDOWED, "borderless": Window.MODE_FULLSCREEN,
					"exclusive": Window.MODE_EXCLUSIVE_FULLSCREEN}[v]
			LauncherSettings.set_display_mode(window, target)
			var config := ConfigFile.new()
			config.load(Paths.settings_path())
			config.set_value("launcher", "fullscreen_mode", LauncherSettings.fullscreen_mode)
			config.save(Paths.settings_path())))
	_row(tab, "res", _choice(RES_OPTS, RES_OPTS, str(get_value("res", "")),
		func(v: String) -> void:
			_save_opt("res", v)
			if window.mode in [Window.MODE_WINDOWED, Window.MODE_MAXIMIZED]:
				var parts := v.split("x")
				window.mode = Window.MODE_WINDOWED
				window.size = Vector2i(int(parts[0]), int(parts[1]))
				window.move_to_center()))


## Carpeta HD: muestra la actual y cuantos archivos encontro; el boton abre el selector de carpetas.
func _hd_rows(tab: VBoxContainer) -> void:
	var pick := Button.new()
	pick.text = _t("hdpick")
	_style(pick)
	pick.add_theme_font_size_override("font_size", 15)
	_row(tab, "hddir", pick)
	var status := Label.new()
	status.autowrap_mode = TextServer.AUTOWRAP_ARBITRARY
	status.add_theme_font_size_override("font_size", 13)
	tab.add_child(status)
	var refresh := func() -> void:
		var dir := HdLayer.configured_dir()
		var found := HdLayer.root != "" and HdLayer.count() > 0
		status.text = "%s\n%s" % [dir if dir != "" else "—", (_t("hdfound") % HdLayer.count()) if found else _t("hdnone") + ". " + _t("hdhelp")]
		status.add_theme_color_override("font_color", Color(0.6, 1, 0.6) if found else Color(1, 0.55, 0.45))
	refresh.call()
	pick.pressed.connect(func() -> void:
		var dialog := FileDialog.new()
		dialog.file_mode = FileDialog.FILE_MODE_OPEN_DIR
		dialog.access = FileDialog.ACCESS_FILESYSTEM
		dialog.use_native_dialog = true
		dialog.title = _t("hddir")
		var current := HdLayer.configured_dir()
		if current != "" and DirAccess.dir_exists_absolute(current):
			dialog.current_dir = current
		dialog.dir_selected.connect(func(dir: String) -> void:
			HdLayer.change_dir(dir)
			CardTextBuilder.restart()
			refresh.call()
			dialog.queue_free())
		dialog.canceled.connect(dialog.queue_free)
		add_child(dialog)
		dialog.popup_centered(Vector2i(800, 500)))


func _sound_tab() -> VBoxContainer:
	var tab := _tab("tab_sound")
	for pair in [["vol_music", "Musica"], ["vol_sfx", "Efectos"], ["vol_voice", "Voces"]]:
		var slider := HSlider.new()
		slider.min_value = 0
		slider.max_value = 100
		slider.step = 5
		slider.value = float(get_value(pair[0], 100))
		var key: String = pair[0]
		slider.value_changed.connect(func(v: float) -> void:
			_save_opt(key, v)
			_apply_volumes())
		_row(tab, key, slider)
	_voice_rows(tab)
	return tab


# --- voces --------------------------------------------------------------------------------

var _voice_thread: Thread
var _voice_status: Label
var _voice_text := ""
var _voice_ok := true
var _voice_progress := 0.0


func _voice_rows(tab: VBoxContainer) -> void:
	var voices: Array = Assets.voice_languages(Game.current_game)
	if not voices.is_empty():
		var current: String = Assets.voice_override if voices.has(Assets.voice_override) else Assets.voice_language(Game.current_game)
		_row(tab, "voice", _choice(voices, voices.map(func(v): return VOICE_NAMES.get(v, v)), current,
			func(v: String) -> void:
				Assets.voice_override = v
				_save_opt("voice", v)))
	var add := Button.new()
	add.text = _t("voice_add")
	_style(add)
	add.disabled = _voice_thread != null
	add.pressed.connect(_pick_voices)
	_row(tab, "voice_more", add)
	_voice_status = Label.new()
	_voice_status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_voice_status.add_theme_font_size_override("font_size", 14)
	tab.add_child(_voice_status)
	_show_voice_status()


func _show_voice_status() -> void:
	if not is_instance_valid(_voice_status):
		return
	_voice_status.text = _t("voice_busy") % int(_voice_progress * 100.0) if _voice_thread != null \
			else (_voice_text if _voice_text != "" else _t("voice_help"))
	_voice_status.add_theme_color_override("font_color", GOLD_DIM if _voice_text == "" or _voice_thread != null \
			else (Color(0.6, 1, 0.6) if _voice_ok else Color(1, 0.55, 0.45)))


func _pick_voices() -> void:
	var dialog := FileDialog.new()
	dialog.file_mode = FileDialog.FILE_MODE_OPEN_FILE
	dialog.access = FileDialog.ACCESS_FILESYSTEM
	dialog.use_native_dialog = true
	dialog.title = "Voice.dat"
	if not _mobile():   # el selector de Android no conoce los .dat y los dejaria grises
		dialog.filters = PackedStringArray(["*.dat ; Voice.dat"])
	dialog.file_selected.connect(func(path: String) -> void:
		dialog.queue_free()
		add_voices(path))
	dialog.canceled.connect(dialog.queue_free)
	add_child(dialog)
	dialog.popup_centered(Vector2i(760, 480))


## Copia las voces en segundo plano: el panel sigue respondiendo.
func add_voices(path: String) -> void:
	if _voice_thread != null:
		return
	_voice_progress = 0.0
	_voice_thread = Thread.new()
	var storage: String = Paths.storage_dir
	_voice_thread.start(func() -> void:
		var result := Assets.VoiceImport.run(path, storage, func(f: float) -> void: _voice_progress = f)
		_voices_added.call_deferred(result))
	_reopen_sound()


func _voices_added(result: Dictionary) -> void:
	_voice_thread.wait_to_finish()
	_voice_thread = null
	_voice_ok = result["ok"]
	if _voice_ok:
		Assets.add_voices()
		var names := []
		for pair: Array in result["added"]:
			names.append("%s (%s)" % [GAME_NAMES[pair[0]], VOICE_NAMES.get(pair[1], pair[1])])
			# Quedan elegidas al momento: para eso se agregaron.
			Assets.voice_override = pair[1]
			_save_opt("voice", pair[1])
		_voice_text = _t("voice_done") + ", ".join(names)
	else:
		_voice_text = _t("voice_" + str(result["error"]))
	_reopen_sound()


func _reopen_sound() -> void:
	if panel_open() and _last_tab == 2:
		open()


func _apply_volumes() -> void:
	for pair in [["vol_music", "Musica"], ["vol_sfx", "Efectos"], ["vol_voice", "Voces"]]:
		var bus := AudioServer.get_bus_index(pair[1])
		if bus == -1:
			continue
		var v := float(get_value(pair[0], 100)) / 100.0
		AudioServer.set_bus_mute(bus, v <= 0.0)
		AudioServer.set_bus_volume_db(bus, linear_to_db(maxf(v, 0.0001)))


func _style(button: Button) -> void:
	for state in ["normal", "hover", "pressed", "focus"]:
		var box := StyleBoxFlat.new()
		box.bg_color = Color(0.35, 0.2, 0.08, 0.95) if state != "hover" else Color(0.5, 0.3, 0.1, 0.95)
		box.border_color = GOLD
		box.set_border_width_all(2)
		box.set_corner_radius_all(8)
		box.set_content_margin_all(8)
		button.add_theme_stylebox_override(state, box)
	button.add_theme_color_override("font_color", GOLD)
	button.add_theme_color_override("font_hover_color", Color.WHITE)
	button.add_theme_font_size_override("font_size", 18)
