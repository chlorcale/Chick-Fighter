extends CanvasLayer

## Hiệu ứng thời tiết phủ màn hình (game/sim/weather.gd) – dùng cho bản đồ khám phá và sới ngoài trời:
##   • mây/âm u: lớp phủ xám lam mờ – tối và lạnh đi;
##   • sương mù: mảng sương pixel BÁM BẢN ĐỒ (nhiễu theo toạ độ thế giới, trôi rất chậm theo gió);
##   • mưa: vệt mưa xiên + vòng nước bắn lách tách; giông: chớp trắng + tiếng sấm (sfx_thunder);
##   • tiếng mưa: AudioDirector lớp &"rain" (follow_audio).
## Hai chế độ: theo đồng hồ (mặc định – đọc Weather.at() mỗi khung) hoặc cố định (set_fixed, cho trận đấu).
## follow: node mà lớp này ẩn theo (World ẩn khi vào trận/nhà) – CanvasLayer không tự ẩn theo cha.

const Weather := preload("res://game/sim/weather.gd")
const Audio := preload("res://game/audio/audio_director.gd")

const MAX_DROPS: int = 260
const CLOUD_COLOR: Color = Color(0.16, 0.2, 0.28)

var follow: CanvasItem
## Điều khiển tiếng mưa (World: có; trận: có; tắt nếu nơi khác đã lo âm thanh).
var follow_audio: bool = true
## Đêm (0–1) để giảm độ sáng vệt mưa/sương – World gán hàm DayNight.night_factor qua night_source.
var night_source: Callable

var _fixed: Dictionary = {}
var _state: Dictionary = {"rain": 0.0, "fog": 0.0, "cloud": 0.0, "storm": false}
var _cloud: ColorRect
var _fog: ColorRect
var _rain: Control
var _flash: ColorRect
var _drops: PackedVector3Array = PackedVector3Array() # x, y, tốc độ
var _splashes: Array = []                             # [pos, tuổi]
var _rng := RandomNumberGenerator.new()
var _flash_t: float = 0.0
var _thunder_in: float = -1.0
var _next_bolt: float = 6.0
var _time: float = 0.0
var _shown: bool = true


func _ready() -> void:
	layer = 4 # trên bản đồ/sân (canvas 0), dưới HUD (10+) và hội thoại
	_rng.randomize()
	_cloud = ColorRect.new()
	_cloud.set_anchors_preset(Control.PRESET_FULL_RECT)
	_cloud.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_cloud.color = Color(CLOUD_COLOR, 0.0)
	add_child(_cloud)
	_fog = ColorRect.new()
	_fog.set_anchors_preset(Control.PRESET_FULL_RECT)
	_fog.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var sh := ShaderMaterial.new()
	sh.shader = _fog_shader()
	_fog.material = sh
	add_child(_fog)
	_rain = Control.new()
	_rain.set_anchors_preset(Control.PRESET_FULL_RECT)
	_rain.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_rain.draw.connect(_draw_rain)
	add_child(_rain)
	_flash = ColorRect.new()
	_flash.set_anchors_preset(Control.PRESET_FULL_RECT)
	_flash.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_flash.color = Color(0.9, 0.93, 1.0, 0.0)
	add_child(_flash)
	_apply(0.0)


## Trận đấu: giữ cố định một trạng thái (Weather.at() lúc vào trận).
func set_fixed(state: Dictionary) -> void:
	_fixed = state.duplicate()


## Trạng thái đang hiển thị (test đọc).
func state() -> Dictionary:
	return _state


func _process(delta: float) -> void:
	_time += delta
	var shown: bool = follow == null or (is_instance_valid(follow) and follow.is_visible_in_tree())
	if visible != shown:
		visible = shown
	if not shown:
		if _shown and follow_audio:
			Audio.ambience_layer(&"rain", 0.0) # một lần lúc ẩn – nơi khác (trận) có thể đang lo tiếng mưa
		_shown = false
		return
	_shown = true
	var target: Dictionary = _fixed if not _fixed.is_empty() else Weather.at()
	# trôi mượt (giờ nhảy 2 tiếng thì mây/mưa chuyển trong ~2 giây)
	var k: float = minf(1.0, delta * 0.8)
	for key in ["rain", "fog", "cloud"]:
		_state[key] = lerpf(float(_state[key]), float(target.get(key, 0.0)), k)
		if absf(float(_state[key]) - float(target.get(key, 0.0))) < 0.002:
			_state[key] = float(target.get(key, 0.0))
	_state["storm"] = bool(target.get("storm", false))
	_apply(delta)


func _night() -> float:
	return float(night_source.call()) if night_source.is_valid() else 0.0


func _apply(delta: float) -> void:
	var rain: float = float(_state["rain"])
	var fog: float = float(_state["fog"])
	var cloud: float = float(_state["cloud"])
	var night: float = _night()
	_cloud.color = Color(CLOUD_COLOR, clampf(cloud * 0.26 + rain * 0.12, 0.0, 0.42) * lerpf(1.0, 0.5, night))
	_cloud.visible = _cloud.color.a > 0.004
	_fog.visible = fog > 0.01
	if _fog.visible:
		var mat := _fog.material as ShaderMaterial
		mat.set_shader_parameter("density", fog * lerpf(1.0, 0.6, night))
		# góc màn hình → toạ độ bản đồ (camera của canvas 0) để sương nằm yên trên bản đồ
		if is_inside_tree():
			var vp: Viewport = get_viewport()
			var inv: Transform2D = vp.get_canvas_transform().affine_inverse()
			var vs: Vector2 = vp.get_visible_rect().size
			mat.set_shader_parameter("world_tl", inv * Vector2.ZERO)
			mat.set_shader_parameter("world_br", inv * vs)
	# Vệt mưa
	var want: int = int(MAX_DROPS * rain)
	var size: Vector2 = _rain.size if _rain.size != Vector2.ZERO else Vector2(1152, 648)
	while _drops.size() < want:
		_drops.append(Vector3(_rng.randf_range(-80.0, size.x), _rng.randf_range(-size.y, size.y), _rng.randf_range(620.0, 900.0)))
	if _drops.size() > want:
		_drops.resize(want)
	for i in range(_drops.size()):
		var d: Vector3 = _drops[i]
		d.y += d.z * delta
		d.x += d.z * 0.18 * delta
		if d.y > size.y:
			if _rng.randf() < 0.35:
				_splashes.append([Vector2(d.x, _rng.randf_range(size.y * 0.15, size.y)), 0.0])
			d = Vector3(_rng.randf_range(-80.0, size.x), _rng.randf_range(-60.0, -10.0), _rng.randf_range(620.0, 900.0))
		_drops[i] = d
	for s in _splashes:
		s[1] = float(s[1]) + delta
	_splashes = _splashes.filter(func(s: Array) -> bool: return float(s[1]) < 0.3)
	if _splashes.size() > 80:
		_splashes = _splashes.slice(_splashes.size() - 80)
	_rain.visible = not _drops.is_empty() or not _splashes.is_empty()
	if _rain.visible:
		_rain.queue_redraw()
	# Giông: chớp + sấm
	if bool(_state["storm"]) and delta > 0.0:
		_next_bolt -= delta
		if _next_bolt <= 0.0:
			_next_bolt = _rng.randf_range(7.0, 16.0)
			_flash_t = 0.32
			_thunder_in = _rng.randf_range(0.4, 1.4)
	if _thunder_in >= 0.0:
		_thunder_in -= delta
		if _thunder_in < 0.0 and follow_audio:
			Audio.sfx(&"thunder", -6.0, _rng.randf_range(0.85, 1.1))
	_flash_t = maxf(0.0, _flash_t - delta)
	var flick: float = 0.0
	if _flash_t > 0.0:
		flick = (_flash_t / 0.32) * (0.55 if fmod(_flash_t, 0.1) > 0.04 else 0.25)
	_flash.color.a = flick
	if follow_audio:
		Audio.ambience_layer(&"rain", clampf(rain * 1.2, 0.0, 1.0))


func _draw_rain() -> void:
	var night: float = _night()
	var col := Color(0.78, 0.85, 1.0, lerpf(0.42, 0.26, night))
	for d in _drops:
		var p := Vector2(d.x, d.y)
		_rain.draw_line(p, p + Vector2(0.18, 1.0) * (d.z * 0.028), col, 1.0)
	for s in _splashes:
		var age: float = float(s[1]) / 0.3
		_rain.draw_arc(s[0], 2.0 + age * 5.0, PI, TAU, 8, Color(col.r, col.g, col.b, col.a * (1.0 - age)), 1.0)


## Sương mù BÁM BẢN ĐỒ (chủ dự án 2026-12-15: sương cũ "như dính lên màn hình"): nhiễu tính theo toạ độ thế giới
## (world_tl / world_br = góc màn hình trên bản đồ, cập nhật mỗi khung theo camera) nên đi tới đâu sương nằm yên chỗ đó,
## chỉ trôi rất chậm theo gió. Pixel hoá: lượng tử toạ độ theo ô `pix` điểm ảnh bản đồ + 4 bậc đậm nhạt hoà bằng ma trận
## Bayer 4×4 – ra mảng sương lốm đốm kiểu pixel art thay vì lớp mờ trơn.
static func _fog_shader() -> Shader:
	var s := Shader.new()
	s.code = """
shader_type canvas_item;
uniform float density = 0.0;
uniform vec2 world_tl = vec2(0.0);
uniform vec2 world_br = vec2(1152.0, 648.0);
uniform float pix = 3.0;
uniform vec3 fog_light = vec3(0.9, 0.92, 0.94);
uniform vec3 fog_shade = vec3(0.72, 0.78, 0.84);
// băm số nguyên (không dùng sin): sin(số lớn) trên GPU thiếu chính xác → nhiễu đóng cục thành ô vuông ở chỗ xa
// trên bản đồ (lỗi chủ dự án báo 2026-12-15). Đỉnh lưới nhiễu luôn là số nguyên nên băm nguyên cho kết quả đúng.
float hash(vec2 p) {
	uvec2 q = uvec2(ivec2(p));
	uint h = (q.x * 1597334673u) ^ (q.y * 3812015801u);
	h = (h ^ (h >> 16u)) * 2246822519u;
	h = (h ^ (h >> 13u)) * 3266489917u;
	h ^= h >> 16u;
	return float(h) * (1.0 / 4294967295.0);
}
float noise(vec2 p) {
	vec2 i = floor(p); vec2 f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), u.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), u.x), u.y);
}
float fbm(vec2 p) {
	// mỗi tầng xoay ~37° để mảng sương không ra hình chữ nhật theo lưới nhiễu
	mat2 rot = mat2(vec2(0.8, 0.6), vec2(-0.6, 0.8));
	float v = 0.0; float a = 0.5;
	for (int i = 0; i < 5; i++) { v += a * noise(p); p = rot * p * 2.03 + vec2(17.0, 9.0); a *= 0.5; }
	return v;
}
float bayer4(vec2 c) {
	int x = int(mod(c.x, 4.0));
	int y = int(mod(c.y, 4.0));
	int m[16] = int[](0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5);
	return (float(m[y * 4 + x]) + 0.5) / 16.0;
}
void fragment() {
	vec2 world = mix(world_tl, world_br, SCREEN_UV);
	vec2 cell = floor(world / pix);
	vec2 p = cell * pix;
	float t = mod(TIME, 7200.0) * 4.0; // giới hạn để toạ độ nhiễu không phình to khi game chạy lâu
	// dải sương lớn trôi chậm theo gió + gợn nhỏ
	float n = fbm(p / 300.0 + vec2(t / 300.0, t / 900.0)) * 0.7 + fbm(p / 110.0 - vec2(t / 160.0, 0.0)) * 0.3;
	float a = density * smoothstep(0.28, 0.66, n);
	// 4 bậc đặc; chấm Bayer chỉ ở dải chuyển giữa hai bậc (viền mảng sương lốm đốm, lòng mảng mịn)
	float lv = a * 4.0;
	float edge = smoothstep(0.25, 0.75, fract(lv));
	float q = clamp((floor(lv) + step(bayer4(cell), edge)) / 4.0, 0.0, 1.0);
	vec3 col = mix(fog_shade, fog_light, step(0.5, q));
	COLOR = vec4(col, q * 0.8);
}
"""
	return s
