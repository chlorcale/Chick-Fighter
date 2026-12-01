extends Node2D

## ĐÈN BAN ĐÊM của bản đồ thế giới (chỉ trình diễn, không đổi gameplay). DayNight tạo node này khi World có MapView.
## Dữ liệu: game/art/world_map/night.json + night_atlas.png (tools/art/world_map_night.py):
##   • Đèn đường (164 cột, lấy từ layer ẩn "N_quang_sang_den_duong_ban_dem" của tranh v7): quầng sáng vẽ tay (cộng sáng,
##     trên mọi lớp) + PointLight2D vàng ấm chiếu mặt đất quanh cột. Chỉ bật đèn trong tầm camera (giới hạn 16 đèn / vật
##     của renderer 2D) – bật/tắt mượt theo độ tối.
##   • Cửa sổ nhà/quán: mặt kính sáng vàng (cộng sáng) Y-sort ngay sau bức tường (người đứng trước nhà vẫn che kính),
##     thêm quầng hắt nhẹ. Nhà lên đèn lần lượt lúc chạng vạng; khuya (23:30–4:30) khoảng nửa số nhà tắt đèn.
## CanvasModulate tối nhân màu mọi vật → vật cộng sáng được nhân ngược (inv_modulate) để giữ đúng độ sáng.
## Đèn xe (vehicle_actor.gd, player.gd) đọc NightLights.level / NightLights.inv_modulate / headlight_texture().

const DATA_PATH: String = "res://game/art/world_map/night.json"
const ATLAS_PATH: String = "res://game/art/world_map/night_atlas.png"
const LAMP_COLOR: Color = Color(1.0, 0.78, 0.45)
const LAMP_ENERGY: float = 1.15
const LAMP_RADIUS_K: float = 1.25
const HALO_ALPHA: float = 0.75
const WINDOW_ALPHA: float = 0.95
const WINDOW_TINT: Color = Color(1.0, 0.82, 0.55)   # kính xanh nhạt + cộng vàng dễ ra trắng → kéo về vàng cam ấm
const SPILL_ALPHA: float = 0.22
const CULL_MARGIN: float = 160.0
const CULL_INTERVAL: float = 0.25

## 0 = ban ngày … 1 = đêm sâu (theo màu DayNight đang hiển thị). Đèn xe dùng.
static var level: float = 0.0
## 1 / màu CanvasModulate hiện tại – nhân vào modulate của vật cộng sáng.
static var inv_modulate: Color = Color.WHITE
static var _add_material: CanvasItemMaterial
static var _glow_tex: Texture2D
static var _beam_tex: Texture2D

var world: Node
var day_night: Node
var lamp_count: int = 0
var window_count: int = 0

var _atlas: Texture2D
var _halos: Node2D
var _lamps: Array = []      # [PointLight2D, Sprite2D halo, Vector2 pos, float radius]
var _windows: Array = []    # [Node2D holder, float seed]
var _light_tex: Texture2D
var _cull_t: float = 0.0
var _last_level: float = -1.0
var _last_minute: int = -1


static func add_material() -> CanvasItemMaterial:
	if _add_material == null:
		_add_material = CanvasItemMaterial.new()
		_add_material.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	return _add_material


## Quầng tròn mềm (cộng sáng) dùng chung.
static func glow_texture() -> Texture2D:
	if _glow_tex == null:
		var g := Gradient.new()
		g.set_color(0, Color(1, 1, 1, 1))
		g.set_color(1, Color(1, 1, 1, 0))
		g.add_point(0.35, Color(1, 1, 1, 0.55))
		var t := GradientTexture2D.new()
		t.gradient = g
		t.fill = GradientTexture2D.FILL_RADIAL
		t.fill_from = Vector2(0.5, 0.5)
		t.fill_to = Vector2(1.0, 0.5)
		t.width = 64
		t.height = 64
		_glow_tex = t
	return _glow_tex


## Chùm đèn pha hình nón hướng sang phải (+x), gốc ở giữa mép trái ảnh (96×48). Xoay/lật theo hướng xe.
static func headlight_texture() -> Texture2D:
	if _beam_tex == null:
		var w: int = 96
		var h: int = 48
		var img := Image.create(w, h, false, Image.FORMAT_RGBA8)
		for y in range(h):
			for x in range(w):
				var dx: float = float(x) + 0.5
				var dy: float = float(y) + 0.5 - float(h) * 0.5
				var ang: float = absf(atan2(dy, dx))
				var cone: float = 1.0 - smoothstep(0.30, 0.46, ang)
				var dist: float = dx / float(w)
				var fall: float = clampf(1.0 - dist, 0.0, 1.0)
				fall = fall * fall * smoothstep(0.0, 0.08, dist)
				var a: float = cone * fall
				# hạt pixel nhẹ để chùm sáng không trơn quá so với nét pixel
				if (x + y * 3) % 7 == 0:
					a *= 0.85
				img.set_pixel(x, y, Color(1.0, 0.93, 0.75, clampf(a, 0.0, 1.0)))
		_beam_tex = ImageTexture.create_from_image(img)
	return _beam_tex


func _ready() -> void:
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_halos = Node2D.new()
	_halos.name = "Halos"
	_halos.z_index = 60           # trên lớp above (mái, tán cây) của MapView
	add_child(_halos)
	_light_tex = _make_light_texture()
	if not FileAccess.file_exists(DATA_PATH):
		return
	var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(DATA_PATH))
	if typeof(data) != TYPE_DICTIONARY:
		return
	_atlas = load(ATLAS_PATH) as Texture2D
	if _atlas == null:
		return
	for lamp in data.get("lamps", []):
		_add_lamp(lamp)
	var map_view: Node = world.get("map_view") if world != null else null
	for win in data.get("windows", []):
		_add_window(win, map_view)
	lamp_count = _lamps.size()
	window_count = _windows.size()
	_update(true)


func _region_sprite(region: Array) -> Sprite2D:
	var s := Sprite2D.new()
	s.texture = _atlas
	s.centered = false
	s.region_enabled = true
	s.region_rect = Rect2(region[0], region[1], region[2], region[3])
	s.material = add_material()
	s.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	return s


func _add_lamp(lamp: Dictionary) -> void:
	var pos := Vector2(lamp["pos"][0], lamp["pos"][1])
	var radius: float = float(lamp.get("radius", 40.0))
	var halo: Sprite2D = _region_sprite(lamp["halo"])
	halo.position = Vector2(lamp["at"][0], lamp["at"][1])
	halo.visible = false
	_halos.add_child(halo)
	var light := PointLight2D.new()
	light.texture = _light_tex
	light.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	light.texture_scale = radius * LAMP_RADIUS_K / 64.0
	light.color = LAMP_COLOR
	light.position = pos + Vector2(0, 8)   # tâm vũng sáng hơi lệch xuống mặt đất dưới bóng đèn
	light.energy = 0.0
	light.visible = false
	add_child(light)
	_lamps.append([light, halo, pos, radius])


func _add_window(win: Dictionary, map_view: Node) -> void:
	var at := Vector2(win["at"][0], win["at"][1])
	var sort_y: float = float(win["sort_y"]) + 0.05
	var holder := Node2D.new()
	holder.position = Vector2(at.x, sort_y)
	var glass: Sprite2D = _region_sprite(win["region"])
	glass.position = at - holder.position
	holder.add_child(glass)
	var size := Vector2(win["region"][2], win["region"][3])
	var spill := Sprite2D.new()
	spill.texture = glow_texture()
	spill.material = add_material()
	spill.position = glass.position + size * 0.5
	spill.scale = Vector2(maxf(size.x, 16.0) * 1.8, maxf(size.y, 12.0) * 2.2) / 64.0
	spill.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	spill.name = "Spill"
	holder.add_child(spill)
	holder.visible = false
	if map_view != null and map_view.has_method("add_actor"):
		map_view.add_actor(holder)
	else:
		add_child(holder)
	_windows.append([holder, float(win.get("seed", 0.5)), glass, spill])


func _make_light_texture() -> Texture2D:
	var g := Gradient.new()
	g.set_color(0, Color(1, 1, 1, 1))
	g.set_color(1, Color(1, 1, 1, 0))
	g.add_point(0.5, Color(1, 1, 1, 0.45))
	var t := GradientTexture2D.new()
	t.gradient = g
	t.fill = GradientTexture2D.FILL_RADIAL
	t.fill_from = Vector2(0.5, 0.5)
	t.fill_to = Vector2(1.0, 0.5)
	t.width = 128
	t.height = 128
	return t


func _process(delta: float) -> void:
	_cull_t -= delta
	_update(_cull_t <= 0.0)
	if _cull_t <= 0.0:
		_cull_t = CULL_INTERVAL


func _tint() -> Color:
	if day_night != null and day_night.has_method("current_tint"):
		return day_night.current_tint()
	return Color.WHITE


func _update(cull: bool) -> void:
	var c: Color = _tint()
	var lum: float = 0.299 * c.r + 0.587 * c.g + 0.114 * c.b
	level = clampf((0.82 - lum) / (0.82 - 0.36), 0.0, 1.0)
	inv_modulate = Color(1.0 / maxf(c.r, 0.05), 1.0 / maxf(c.g, 0.05), 1.0 / maxf(c.b, 0.05), 1.0)
	var minute: int = GameState.minutes
	if absf(level - _last_level) < 0.004 and minute == _last_minute and not cull:
		return
	_last_level = level
	_last_minute = minute
	var on: bool = level > 0.02
	var view := Rect2()
	var cam: Camera2D = get_viewport().get_camera_2d() if is_inside_tree() else null
	if cam != null:
		var size: Vector2 = get_viewport_rect().size / cam.zoom
		view = Rect2(cam.get_screen_center_position() - size * 0.5, size).grow(CULL_MARGIN)
	for lamp in _lamps:
		var light: PointLight2D = lamp[0]
		var halo: Sprite2D = lamp[1]
		var near: bool = cam == null or view.has_point(lamp[2])
		light.visible = on and near
		halo.visible = on and near
		if on and near:
			light.energy = LAMP_ENERGY * level
			halo.self_modulate = _scaled(HALO_ALPHA * level)
	var late: bool = minute >= 23 * 60 + 30 or minute < 4 * 60 + 30
	for win in _windows:
		var holder: Node2D = win[0]
		var seed_v: float = win[1]
		# lên đèn lần lượt theo seed khi trời tối dần; khuya nửa số nhà tắt đèn đi ngủ
		var k: float = clampf((level - 0.08 - seed_v * 0.35) / 0.25, 0.0, 1.0)
		if late and seed_v < 0.5:
			k = 0.0
		var vis: bool = k > 0.01 and (cam == null or view.has_point(holder.position))
		holder.visible = vis
		if vis:
			(win[2] as Sprite2D).self_modulate = _scaled(WINDOW_ALPHA * k) * WINDOW_TINT
			(win[3] as Sprite2D).self_modulate = _scaled(SPILL_ALPHA * k) * Color(1.0, 0.8, 0.5, 1.0)


## Màu modulate cho vật cộng sáng: độ sáng mong muốn k, bù CanvasModulate.
static func _scaled(k: float) -> Color:
	return Color(inv_modulate.r * k, inv_modulate.g * k, inv_modulate.b * k, 1.0)
