extends CanvasLayer
## Joey HD: lupa. Manten pulsada Z y un recuadro junto al puntero amplia lo que hay debajo
## (la pantalla ya dibujada, con los graficos HD). Rueda del raton con Z pulsada: aumento 2x a 6x.
## Shader de la lupa de Joey HD (lens.gd). Solo dibuja encima: no toca el juego.

const SIZE := 220.0
const SHADER := """
shader_type canvas_item;
uniform sampler2D scr : hint_screen_texture, filter_linear_mipmap;
uniform vec2 center_uv;
uniform vec2 half_uv;
uniform float zoom;
void fragment() {
	vec2 d = (UV - vec2(0.5)) * 2.0;
	vec2 uv = center_uv + d * half_uv / zoom;
	vec4 c = textureLod(scr, uv, 0.0);
	float edge = max(abs(d.x), abs(d.y));
	float ring = smoothstep(0.965, 1.0, edge);
	COLOR = vec4(mix(c.rgb, vec3(1.0, 0.85, 0.2), ring), 1.0);
}
"""

var zoom := 3.0
var touch_on := false      # telefono: encendida con su boton, sigue al dedo
var _finger := Vector2.ZERO
var _box: ColorRect
var _mat: ShaderMaterial


func _ready() -> void:
	layer = 110
	process_mode = Node.PROCESS_MODE_ALWAYS
	var shader := Shader.new()
	shader.code = SHADER
	_mat = ShaderMaterial.new()
	_mat.shader = shader
	_box = ColorRect.new()
	_box.size = Vector2(SIZE, SIZE)
	_box.material = _mat
	_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_box.visible = false
	add_child(_box)


func _input(event: InputEvent) -> void:
	if event is InputEventKey and event.keycode == KEY_Z and not event.echo:
		if get_viewport().gui_get_focus_owner() is LineEdit:
			return
		_box.visible = event.pressed
		if event.pressed:
			_update()
	elif event is InputEventMouseButton and _box.visible and event.pressed:
		if event.button_index == MOUSE_BUTTON_WHEEL_UP:
			zoom = minf(zoom + 0.5, 6.0)
			get_viewport().set_input_as_handled()
		elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			zoom = maxf(zoom - 0.5, 2.0)
			get_viewport().set_input_as_handled()


func set_touch(on: bool) -> void:
	touch_on = on
	_box.visible = false


func touch_at(point: Vector2) -> void:
	_finger = point
	_box.visible = true
	_update()


func touch_end() -> void:
	_box.visible = false


func _process(_delta: float) -> void:
	if _box.visible:
		_update()


func _update() -> void:
	var viewport := get_viewport()
	var mouse := _finger if touch_on else viewport.get_mouse_position()
	var size := viewport.get_visible_rect().size
	var box := Vector2(SIZE, SIZE)
	var corner := mouse - box * 0.5
	if touch_on:   # al lado del dedo, para que no la tape
		corner.y = mouse.y - box.y - 40.0
		if corner.y < 0.0:
			corner = Vector2(mouse.x + 60.0 if mouse.x + 60.0 + box.x < size.x else mouse.x - box.x - 60.0, 0.0)
	_box.position = corner.clamp(Vector2.ZERO, size - box)
	# Coordenadas de la textura de pantalla (0..1) del centro y del medio lado del recuadro.
	_mat.set_shader_parameter("center_uv", mouse / size)
	_mat.set_shader_parameter("half_uv", box * 0.5 / size)
	_mat.set_shader_parameter("zoom", zoom)
