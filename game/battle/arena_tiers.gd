class_name ArenaTiers
extends Node2D

## Khán đài nhiều tầng sau hai hàng khán giả lớn: hàng trăm người nhỏ (xa hơn) ngồi kín các bậc ghế.
## Chỉ trình diễn – vẽ bằng MỘT MultiMeshInstance2D + shader (nhún theo nhịp, giơ tay khi hào hứng, nhảy sóng
## lan từ giữa ra khi jump_burst(), chạy tán loạn khi công an tới) nên rẻ dù có cả nghìn người.
## Hình học bậc ghế + bộ kiểu người lấy từ arena_tiers.json (tools/art/build_arena_tiers.py) – khớp ảnh lớp "tiers".
## Ban đêm / Olympic: thêm đèn điện thoại lắc lư và đèn flash máy ảnh lấp lánh trên khán đài.

const ART: String = "res://game/art/arena/"
const PX: float = 2.0
## Độ nhảy tối đa của người nhỏ (px thế giới) – xa hơn nên thấp hơn HOP_MAX của hàng lớn.
const HOP: float = 6.0

const SHADER_CODE: String = """
shader_type canvas_item;
uniform float t_now = 0.0;
uniform float excite = 0.0;
uniform float nervous = 0.0;
uniform float burst_t = -100.0;
uniform float scatter_run = -1.0;
uniform float hop = 6.0;
uniform vec2 cell_uv = vec2(0.02, 0.3333);

void vertex() {
	vec4 c = INSTANCE_CUSTOM;
	float delay = abs(c.w);
	float dir = sign(c.w);
	float ph = c.y * 6.2831853 + t_now * c.z * (1.0 + 0.8 * excite + 2.0 * nervous);
	float lift = (0.5 - 0.5 * cos(ph)) * (1.0 + 2.5 * excite + 2.0 * nervous);
	float pose = 0.0;
	float u = (t_now - burst_t - delay) / 0.5;
	if (u > 0.0 && u < 1.0) {
		lift = hop * 4.0 * u * (1.0 - u);
	}
	if (u > 0.0 && u < 2.4) {
		pose = fract(c.y * 7.0) < 0.55 ? 1.0 : 2.0;
	} else {
		// Hào hứng: một phần khán giả giơ tay / vẫy, đổi người theo từng nhịp ~1,4 s.
		float slot = floor(t_now * 0.7 + c.y * 3.0);
		float pick = fract(sin(slot * 12.9898 + c.y * 78.233) * 43758.5453);
		if (pick < excite * 0.55 + nervous * 0.2) {
			pose = fract(c.y * 5.0) < 0.5 ? 1.0 : 2.0;
		}
	}
	float dx = 0.0;
	if (scatter_run >= 0.0) {
		float run = max(0.0, scatter_run - fract(c.y * 3.0) * 0.4);
		dx = dir * run * (200.0 + 50.0 * c.z);
		lift = abs(sin(run * 14.0 + c.y * 6.2831853)) * hop;
		pose = 1.0;
	}
	VERTEX += vec2(floor(dx * 0.5) * 2.0, -floor(clamp(lift, 0.0, hop) * 0.5) * 2.0);
	UV = (vec2(c.x, pose) + UV) * cell_uv;
}

void fragment() {
	COLOR = texture(TEXTURE, UV) * COLOR;
}
"""

var excitement: float = 0.0
var nervous: float = 0.0
var count: int = 0
var variant: StringName = &"chieu"

var _mm: MultiMeshInstance2D
var _mat: ShaderMaterial
var _time: float = 0.0
var _burst_t: float = -100.0
var _scatter_t0: float = -1.0
var _heads: PackedVector2Array = PackedVector2Array()
var _lights: TierLights


## Đèn điện thoại (lắc lư) + flash máy ảnh trên khán đài – vẽ bằng vài ô vuông nhỏ.
class TierLights:
	extends Node2D
	var time: float = 0.0
	var excite: float = 0.0
	var phones: PackedVector3Array = PackedVector3Array() # x, y, pha
	var flashes: PackedVector3Array = PackedVector3Array() # x, y, pha
	var phone_alpha: float = 0.0

	func _draw() -> void:
		if phone_alpha > 0.0:
			for p in phones:
				var sway: float = sin(time * 1.6 + p.z) * (2.0 + 3.0 * excite)
				var a: float = phone_alpha * (0.65 + 0.35 * sin(time * 2.3 + p.z * 3.0))
				var pos := Vector2(roundf(p.x + sway), p.y)
				draw_rect(Rect2(pos - Vector2(5, 5), Vector2(10, 10)), Color(0.75, 0.85, 1.0, a * 0.16))
				draw_rect(Rect2(pos - Vector2(3, 3), Vector2(6, 6)), Color(0.8, 0.9, 1.0, a * 0.3))
				draw_rect(Rect2(pos - Vector2(1, 2), Vector2(3, 4)), Color(0.95, 0.98, 1.0, a))
		for f in flashes:
			var phase: float = fposmod(time * (0.6 + 0.8 * excite) + f.z, 3.1)
			if phase < 0.09:
				var a2: float = 1.0 - phase / 0.09
				draw_rect(Rect2(f.x - 2.0, f.y - 2.0, 4.0, 4.0), Color(1, 1, 1, a2))
				draw_rect(Rect2(f.x - 6.0, f.y - 0.5, 12.0, 1.0), Color(1, 1, 0.9, a2 * 0.7))
				draw_rect(Rect2(f.x - 0.5, f.y - 6.0, 1.0, 12.0), Color(1, 1, 0.9, a2 * 0.5))


## Dựng khán đài cho biến thể sân (toi dùng hình học Ao Làng). Gọi một lần sau khi thêm vào lớp "tiers".
func build(p_variant: StringName, seed_value: int) -> void:
	variant = p_variant
	var text: String = FileAccess.get_file_as_string(ART + "arena_tiers.json")
	var data: Variant = JSON.parse_string(text)
	if not data is Dictionary:
		push_warning("ArenaTiers: thiếu arena_tiers.json")
		return
	var key: String = "chieu" if variant == &"toi" else String(variant)
	if not (data as Dictionary).has(key):
		return
	var cfg: Dictionary = data[key]
	var cell: Array = data["cell"]
	var types: int = int(data["types"])
	var cw: float = float(cell[0]) * PX
	var ch: float = float(cell[1]) * PX
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	var rows: int = int(cfg["rows"])
	var spans: Array = cfg["spans"]
	var pool: Array = cfg["pool"]
	var tint_low: Color = _col(cfg["tint_low"])
	var tint_high: Color = _col(cfg["tint_high"])
	var transforms: Array[Transform2D] = []
	var colors: Array[Color] = []
	var customs: Array[Color] = []
	for r in range(rows - 1, -1, -1):
		var k: float = float(r) / maxf(1.0, float(rows - 1))
		var tint: Color = tint_low.lerp(tint_high, k)
		var x: float = -400.0 + rng.randf() * 8.0
		while x < 1400.0:
			if _in_spans(spans, x - 10.0) and _in_spans(spans, x + 10.0) and rng.randf() > float(cfg["empty"]):
				var feet: float = float(cfg["y0"]) - float(cfg["step"]) * float(r) + float(cfg["curve"]) * pow((x - 500.0) / 610.0, 2.0)
				var t: int = int(pool[rng.randi_range(0, pool.size() - 1)])
				var delay: float = absf(x - 500.0) / 1000.0 * 0.45 + float(r) * 0.03 + rng.randf() * 0.08
				var dir: float = -1.0 if x < 500.0 else 1.0
				transforms.append(Transform2D(0.0, Vector2(roundf(x - cw * 0.5), roundf(feet - ch))))
				colors.append(Color(tint.r * rng.randf_range(0.93, 1.0), tint.g * rng.randf_range(0.93, 1.0), tint.b * rng.randf_range(0.93, 1.0), 1.0))
				customs.append(Color(float(t), rng.randf(), rng.randf_range(1.4, 2.6), dir * (delay + 0.01)))
				_heads.append(Vector2(x, feet - ch * 0.8))
			x += float(cfg["spacing"]) + rng.randf_range(-2.0, 2.0)
	count = transforms.size()
	var mesh := ArrayMesh.new()
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = PackedVector2Array([Vector2(0, 0), Vector2(cw, 0), Vector2(cw, ch), Vector2(0, ch)])
	arrays[Mesh.ARRAY_TEX_UV] = PackedVector2Array([Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)])
	arrays[Mesh.ARRAY_INDEX] = PackedInt32Array([0, 1, 2, 0, 2, 3])
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_2D
	mm.use_colors = true
	mm.use_custom_data = true
	mm.mesh = mesh
	mm.instance_count = count
	for i in range(count):
		mm.set_instance_transform_2d(i, transforms[i])
		mm.set_instance_color(i, colors[i])
		mm.set_instance_custom_data(i, customs[i])
	var shader := Shader.new()
	shader.code = SHADER_CODE
	_mat = ShaderMaterial.new()
	_mat.shader = shader
	_mat.set_shader_parameter("cell_uv", Vector2(1.0 / float(types), 1.0 / 3.0))
	_mat.set_shader_parameter("hop", HOP)
	_mm = MultiMeshInstance2D.new()
	_mm.name = "Crowd"
	_mm.multimesh = mm
	_mm.texture = load(ART + "arena_minicrowd.png")
	_mm.material = _mat
	add_child(_mm)
	_build_lights(rng)


func _build_lights(rng: RandomNumberGenerator) -> void:
	if not variant in [&"toi", &"olympic", &"lien_tinh"] or _heads.is_empty():
		return
	_lights = TierLights.new()
	_lights.name = "Lights"
	_lights.z_index = 1
	if variant in [&"toi", &"olympic"]:
		_lights.phone_alpha = 0.85 if variant == &"olympic" else 0.6
		for i in range(70 if variant == &"olympic" else 34):
			var h: Vector2 = _heads[rng.randi_range(0, _heads.size() - 1)]
			_lights.phones.append(Vector3(h.x + 7.0, h.y - 4.0, rng.randf() * TAU))
	if variant in [&"olympic", &"lien_tinh"]:
		for i in range(40 if variant == &"olympic" else 14):
			var h2: Vector2 = _heads[rng.randi_range(0, _heads.size() - 1)]
			_lights.flashes.append(Vector3(h2.x, h2.y, rng.randf() * 10.0))
	add_child(_lights)


static func _col(a: Array) -> Color:
	return Color8(int(a[0]), int(a[1]), int(a[2]))


static func _in_spans(spans: Array, x: float) -> bool:
	for s in spans:
		if x >= float(s[0]) and x < float(s[1]):
			return true
	return false


## Sóng reo hò lan từ giữa ra hai bên (cùng lúc với hàng khán giả lớn).
func burst(now: float) -> void:
	_burst_t = now


func scatter(now: float) -> void:
	_scatter_t0 = now


## Gọi mỗi khung từ BattleArena với đồng hồ trình diễn của sân.
func update(now: float, p_excitement: float, p_nervous: float) -> void:
	_time = now
	excitement = p_excitement
	nervous = p_nervous
	if _mat == null:
		return
	_mat.set_shader_parameter("t_now", now)
	_mat.set_shader_parameter("excite", p_excitement)
	_mat.set_shader_parameter("nervous", p_nervous)
	_mat.set_shader_parameter("burst_t", _burst_t)
	_mat.set_shader_parameter("scatter_run", now - _scatter_t0 if _scatter_t0 >= 0.0 else -1.0)
	if _lights != null:
		_lights.time = now
		_lights.excite = p_excitement
		_lights.visible = _scatter_t0 < 0.0
		_lights.queue_redraw()
