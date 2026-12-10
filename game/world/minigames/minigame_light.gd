extends Node2D

## Lớp ánh sáng của trang mini-game (minigame_light.gdshader): một quad phủ đúng khung 384×216, đọc màn hình đã vẽ
## rồi chỉnh màu / phủ tối / đèn / nắng / tia sáng / nước. minigame.gd tạo sẵn (biến `light`) và nạp bộ thông số
## theo trang (minigame_lighting.gd). Trang có thể đổi động: set_light(i, ...), set_param(name, value).
## enabled = false (tĩnh) thì tắt hẳn cho mọi trang (vd máy yếu).

const SHADER: Shader = preload("res://game/world/minigames/minigame_light.gdshader")
const VIEW: Vector2 = Vector2(384, 216)
const MAX_LIGHTS: int = 12

static var enabled: bool = true

var _mat: ShaderMaterial
var _lights: Array[Vector4] = []
var _cols: Array[Vector4] = []
var _time: float = 0.0


func _ready() -> void:
	_mat = ShaderMaterial.new()
	_mat.shader = SHADER
	material = _mat
	visible = enabled
	_mat.set_shader_parameter("view", VIEW)


func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, VIEW), Color.WHITE)


func _process(delta: float) -> void:
	_time += delta
	if _mat != null:
		_mat.set_shader_parameter("time_s", _time)


## Nạp bộ thông số (khoá = tên uniform; "lights" = [[x, y, bán kính, cường độ, Color, lập loè], ...];
## "water" = [[x, y, w, h, loại], ...] với loại 0 = lấp lánh mặt nước, 1 = sóng sáng dưới nước).
func apply(preset: Dictionary) -> void:
	if _mat == null:
		_ready()
	for key in preset:
		match String(key):
			"lights":
				_lights.clear()
				_cols.clear()
				for l in preset[key]:
					_push_light(l)
				_upload_lights()
			"water":
				var rects: Array[Vector4] = []
				var kinds: Array[float] = []
				for w in preset[key]:
					rects.append(Vector4(float(w[0]), float(w[1]), float(w[2]), float(w[3])))
					kinds.append(float(w[4]) if (w as Array).size() > 4 else 0.0)
				while rects.size() < 4:
					rects.append(Vector4.ZERO)
					kinds.append(0.0)
				_mat.set_shader_parameter("water", rects.slice(0, 4))
				_mat.set_shader_parameter("water_kind", PackedFloat32Array(kinds.slice(0, 4)))
				_mat.set_shader_parameter("water_count", mini((preset[key] as Array).size(), 4))
			_:
				set_param(String(key), preset[key])


func set_param(item_name: String, value: Variant) -> void:
	if value is Color:
		var c: Color = value
		value = Vector3(c.r, c.g, c.b)
	_mat.set_shader_parameter(item_name, value)


## Đặt / thêm đèn thứ i (vd nến vừa thắp). intensity 0 = tắt.
func set_light(i: int, pos: Vector2, radius: float, color: Color, intensity: float = 1.0, flicker: float = 0.0) -> void:
	while _lights.size() <= i and _lights.size() < MAX_LIGHTS:
		_lights.append(Vector4.ZERO)
		_cols.append(Vector4.ZERO)
	if i >= MAX_LIGHTS:
		return
	_lights[i] = Vector4(pos.x, pos.y, radius, intensity)
	_cols[i] = Vector4(color.r, color.g, color.b, flicker)
	_upload_lights()


func light_count() -> int:
	return _lights.size()


func _push_light(l: Array) -> void:
	if _lights.size() >= MAX_LIGHTS:
		return
	var c: Color = l[4] if l.size() > 4 else Color(1.0, 0.8, 0.5)
	_lights.append(Vector4(float(l[0]), float(l[1]), float(l[2]), float(l[3]) if l.size() > 3 else 1.0))
	_cols.append(Vector4(c.r, c.g, c.b, float(l[5]) if l.size() > 5 else 0.0))


func _upload_lights() -> void:
	var a: Array[Vector4] = _lights.duplicate()
	var b: Array[Vector4] = _cols.duplicate()
	while a.size() < MAX_LIGHTS:
		a.append(Vector4.ZERO)
		b.append(Vector4.ZERO)
	_mat.set_shader_parameter("lights", a)
	_mat.set_shader_parameter("light_cols", b)
	_mat.set_shader_parameter("light_count", _lights.size())
