extends Node2D

## ĐÈN BAN ĐÊM của bản đồ thế giới (chỉ trình diễn, không đổi gameplay). DayNight tạo node này khi World có MapView.
## Dữ liệu: game/art/world_map/night.json + night_atlas.png (tools/art/world_map_night.py):
##   • Đèn đường (164 cột, lấy từ layer ẩn "N_quang_sang_den_duong_ban_dem" của tranh v7): quầng sáng vẽ tay (cộng sáng,
##     trên mọi lớp) + PointLight2D vàng ấm chiếu mặt đất quanh cột. Chỉ bật đèn trong tầm camera (giới hạn 16 đèn / vật
##     của renderer 2D) – bật/tắt mượt theo độ tối.
##     Dưới mỗi cột: vũng sáng vàng hình elip in trên mặt đường (lớp mặt đất của MapView, dưới người/xe; bậc + dither
##     kiểu pixel-art) – đèn "chiếu xuống" mặt đường.
##   • Cửa sổ nhà/quán: mặt kính sáng vàng (cộng sáng) Y-sort ngay sau bức tường (người đứng trước nhà vẫn che kính),
##     thêm quầng hắt nhẹ. Nhà lên đèn lần lượt lúc chạng vạng, buổi tối mọi nhà sáng; 22:30–0:30 tắt dần, khuya
##     còn ~55% nhà sáng; 4:30–5:30 nhà dậy sớm bật lại (lit_share). Bật/tắt mờ dần, không nhấp nháy.
##   • Nhà không có ô cửa dò được (cửa cuốn, quán mở…): bóng đèn hiên trước cửa + vũng sáng nhỏ dưới chân tường.
##   • Dây đèn LED, lửa đuốc sân Olympia, đèn lồng, đèn pha: game/world/night_decor.gd (con của node này).
## CanvasModulate tối nhân màu mọi vật → vật cộng sáng được nhân ngược (inv_modulate) để giữ đúng độ sáng.
## Đèn xe (vehicle_actor.gd, player.gd) đọc NightLights.level / NightLights.inv_modulate / headlight_texture().

const DATA_PATH: String = "res://game/art/world_map/night.json"
const ATLAS_PATH: String = "res://game/art/world_map/night_atlas.png"
const LAMP_COLOR: Color = Color(1.0, 0.72, 0.38)
const LAMP_ENERGY: float = 1.0
const LAMP_RADIUS_K: float = 1.25
const HALO_ALPHA: float = 0.75
const WINDOW_ALPHA: float = 0.95
const WINDOW_TINT: Color = Color(1.0, 0.82, 0.55)   # kính xanh nhạt + cộng vàng dễ ra trắng → kéo về vàng cam ấm
const SPILL_ALPHA: float = 0.22
const CULL_MARGIN: float = 160.0
const CULL_INTERVAL: float = 0.25
## Vũng sáng dưới đèn đường: màu vàng hổ phách sau CanvasModulate, độ phủ đỉnh, bán trục ngang = bán kính quầng × POOL_K.
## Vẽ kiểu TRỘN (không cộng sáng): mặt đường xanh đêm được thay dần bằng vàng ấm → ra vàng thật, không ngả trắng/hồng
## như cộng màu cam lên nền xanh.
const POOL_COLOR: Color = Color(0.96, 0.72, 0.32)
const POOL_ALPHA: float = 0.5
const POOL_K: float = 1.35
## Bóng đèn hiên (nhà không có ô cửa sáng).
const PORCH_COLOR: Color = Color(1.0, 0.78, 0.45)
## Tốc độ bật/tắt mờ dần của cửa sổ (đơn vị độ sáng / giây).
const WINDOW_FADE: float = 1.5
## Quầng vẽ tay của đèn đường hơi ngả trắng → kéo về vàng ấm.
const HALO_TINT: Color = Color(1.0, 0.86, 0.62)
const NightDecorScript := preload("res://game/world/night_decor.gd")

## 0 = ban ngày … 1 = đêm sâu (theo màu DayNight đang hiển thị). Đèn xe dùng.
static var level: float = 0.0
## 1 / màu CanvasModulate hiện tại – nhân vào modulate của vật cộng sáng.
static var inv_modulate: Color = Color.WHITE
## Vùng bản đồ thêm phải bật đèn ngoài khung camera chính (bản đồ nhỏ N vẽ hình thế giới thật rộng hơn màn hình);
## rỗng = không có. world_map_overlay.gd đặt mỗi khung khi bản đồ nhỏ hiện.
static var extra_view: Rect2 = Rect2()
static var _add_material: CanvasItemMaterial
static var _glow_tex: Texture2D
static var _beam_tex: Texture2D
static var _pool_cache: Dictionary = {}
static var _dot_tex: Texture2D

var world: Node
var day_night: Node
var lamp_count: int = 0
var window_count: int = 0
var porch_count: int = 0
## Dây LED / lửa / đèn lồng (night_decor.gd).
var decor: Node2D
## Vùng camera (đã nới CULL_MARGIN) ở lần cập nhật gần nhất; rỗng = không có camera (hiện hết).
var view := Rect2()
var has_view: bool = false

var _atlas: Texture2D
var _halos: Node2D
var _lamps: Array = []      # [PointLight2D, Sprite2D halo, Vector2 pos, float radius, Sprite2D pool]
var _windows: Array = []    # [Node2D holder, float seed, Sprite2D kính, Sprite2D quầng, float độ sáng hiện tại]
var _porches: Array = []    # [Node2D holder, float seed, Sprite2D bóng, Sprite2D quầng, Sprite2D vũng, float độ sáng]
var _fading: bool = false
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


## Vũng sáng elip trên mặt đất (rx × ry px, vẽ 1:1): sáng giữa, tắt dần ra mép theo 5 bậc, chuyển bậc bằng dither
## Bayer 4×4 (kiểu pixel-art, không mịn trơn). Màu trắng – tô màu bằng self_modulate.
static func pool_texture(rx: int, ry: int) -> Texture2D:
	var key := Vector2i(maxi(rx, 2), maxi(ry, 2))
	if _pool_cache.has(key):
		return _pool_cache[key]
	const BAYER: Array[int] = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5]
	const STEPS: float = 5.0
	var img := Image.create(key.x * 2, key.y * 2, false, Image.FORMAT_RGBA8)
	for y in range(key.y * 2):
		for x in range(key.x * 2):
			var dx: float = (float(x) + 0.5 - float(key.x)) / float(key.x)
			var dy: float = (float(y) + 0.5 - float(key.y)) / float(key.y)
			var d: float = sqrt(dx * dx + dy * dy)
			if d >= 1.0:
				continue
			var v: float = pow(1.0 - d, 1.4) * STEPS
			var lo: float = floorf(v)
			var th: float = (float(BAYER[(y % 4) * 4 + x % 4]) + 0.5) / 16.0
			var q: float = (lo + (1.0 if v - lo > th else 0.0)) / STEPS
			if q > 0.0:
				img.set_pixel(x, y, Color(1, 1, 1, q))
	var tex := ImageTexture.create_from_image(img)
	_pool_cache[key] = tex
	return tex


## Ô 1×1 trắng (bóng đèn nhỏ, phóng to bằng scale).
static func dot_texture() -> Texture2D:
	if _dot_tex == null:
		var img := Image.create(1, 1, false, Image.FORMAT_RGBA8)
		img.set_pixel(0, 0, Color.WHITE)
		_dot_tex = ImageTexture.create_from_image(img)
	return _dot_tex


## Tỉ lệ nhà còn sáng đèn theo giờ (0..1) – cố định theo phút nên không nhấp nháy. Buổi tối nhà nào cũng sáng
## (tới 22:30); 22:30 → 0:30 tắt dần còn ~55%; khuya giữ ~55%; 4:30–5:30 nhà dậy sớm (đi chợ) bật lên ~80%.
static func lit_share(minute: int) -> float:
	var m: float = float(posmod(minute, 1440))
	if m >= 22.5 * 60.0:
		return lerpf(1.0, 0.55, (m - 22.5 * 60.0) / 120.0)
	if m < 30.0:
		return lerpf(1.0, 0.55, (m + 90.0) / 120.0)
	if m < 4.5 * 60.0:
		return 0.55
	if m < 5.5 * 60.0:
		return lerpf(0.55, 0.8, (m - 4.5 * 60.0) / 60.0)
	if m < 12.0 * 60.0:
		return 0.8
	return 1.0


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
	for lamp in _lamps:
		_add_pool(lamp, map_view)
	for win in data.get("windows", []):
		_add_window(win, map_view)
	for porch in data.get("porches", []):
		_add_porch(porch, map_view)
	lamp_count = _lamps.size()
	window_count = _windows.size()
	porch_count = _porches.size()
	decor = NightDecorScript.new()
	decor.name = "Decor"
	decor.lights = self
	decor.map_view = map_view
	decor.data = data
	add_child(decor)
	_update(true, 0.0)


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
	light.position = pos + Vector2(0, (radius + 12.0) * 0.5)   # giữa bóng đèn và chân cột → sáng cả mặt đường
	light.energy = 0.0
	light.visible = false
	add_child(light)
	_lamps.append([light, halo, pos, radius, null])


## Vũng sáng vàng trên mặt đường dưới cột đèn: tâm ở chân cột (chân ≈ tâm quầng + bán kính + 12 px – đo trên tranh).
func _add_pool(lamp: Array, map_view: Node) -> void:
	var pos: Vector2 = lamp[2]
	var radius: float = lamp[3]
	var rx: int = int(round(radius * POOL_K))
	var pool := Sprite2D.new()
	pool.texture = pool_texture(rx, int(round(rx * 0.5)))
	pool.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	pool.position = (pos + Vector2(0, radius + 12.0)).round()
	pool.visible = false
	if map_view != null and map_view.has_method("add_ground"):
		map_view.add_ground(pool)
	else:
		add_child(pool)
	lamp[4] = pool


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
	_windows.append([holder, float(win.get("seed", 0.5)), glass, spill, 0.0])


## Bóng đèn hiên: bóng 2×2 sáng + quầng nhỏ (Y-sort sau tường) và vũng sáng dưới chân tường (lớp mặt đất).
func _add_porch(porch: Dictionary, map_view: Node) -> void:
	var at := Vector2(porch["at"][0], porch["at"][1]).round()
	var base := Vector2(porch["base"][0], porch["base"][1]).round()
	var holder := Node2D.new()
	holder.position = Vector2(at.x, float(porch["sort_y"]) + 0.05)
	var bulb := Sprite2D.new()
	bulb.texture = dot_texture()
	bulb.centered = false
	bulb.scale = Vector2(2, 2)
	bulb.material = add_material()
	bulb.position = at - holder.position + Vector2(-1, 0)
	holder.add_child(bulb)
	var glow := Sprite2D.new()
	glow.texture = glow_texture()
	glow.material = add_material()
	glow.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	glow.position = at - holder.position + Vector2(0, 6)
	glow.scale = Vector2(30, 26) / 64.0
	holder.add_child(glow)
	holder.visible = false
	var pool := Sprite2D.new()
	var rx: int = clampi(int(float(porch.get("w", 60)) * 0.3), 14, 30)
	pool.texture = pool_texture(rx, int(rx * 0.45))
	pool.position = base + Vector2(0, 4)
	pool.visible = false
	if map_view != null and map_view.has_method("add_actor"):
		map_view.add_actor(holder)
		map_view.add_ground(pool)
	else:
		add_child(holder)
		add_child(pool)
	_porches.append([holder, float(porch.get("seed", 0.5)), bulb, glow, pool, 0.0])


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
	_update(_cull_t <= 0.0, delta)
	if _cull_t <= 0.0:
		_cull_t = CULL_INTERVAL
	if decor != null:
		decor.call("tick", delta, level, inv_modulate)


func _tint() -> Color:
	if day_night != null and day_night.has_method("current_tint"):
		return day_night.current_tint()
	return Color.WHITE


func _update(cull: bool, delta: float) -> void:
	var c: Color = _tint()
	var lum: float = 0.299 * c.r + 0.587 * c.g + 0.114 * c.b
	level = clampf((0.82 - lum) / (0.82 - 0.36), 0.0, 1.0)
	inv_modulate = Color(1.0 / maxf(c.r, 0.05), 1.0 / maxf(c.g, 0.05), 1.0 / maxf(c.b, 0.05), 1.0)
	var minute: int = GameState.minutes
	if absf(level - _last_level) < 0.004 and minute == _last_minute and not cull and not _fading:
		return
	_last_level = level
	_last_minute = minute
	var on: bool = level > 0.02
	var cam: Camera2D = get_viewport().get_camera_2d() if is_inside_tree() else null
	has_view = cam != null
	if cam != null:
		var size: Vector2 = get_viewport_rect().size / cam.zoom
		view = Rect2(cam.get_screen_center_position() - size * 0.5, size).grow(CULL_MARGIN)
		if extra_view.has_area():
			view = view.merge(extra_view.grow(CULL_MARGIN * 0.5))
	for lamp in _lamps:
		var light: PointLight2D = lamp[0]
		var halo: Sprite2D = lamp[1]
		var pool: Sprite2D = lamp[4]
		var near: bool = cam == null or view.has_point(lamp[2])
		light.visible = on and near
		halo.visible = on and near
		if pool != null:
			pool.visible = on and near
		if on and near:
			light.energy = LAMP_ENERGY * level
			halo.self_modulate = _scaled(HALO_ALPHA * level) * HALO_TINT
			if pool != null:
				pool.self_modulate = mixed(POOL_COLOR, POOL_ALPHA * level)
	# Nhà lên đèn lần lượt theo seed khi trời tối dần; còn sáng hay đã đi ngủ theo lit_share(giờ) – nhà có hash
	# (seed × 7,31) nhỏ thức khuya nhất. Độ sáng đuổi theo đích từ từ (WINDOW_FADE) → bật/tắt mờ, không giật.
	var share: float = lit_share(minute)
	var step: float = WINDOW_FADE * delta if delta > 0.0 else 1.0
	_fading = false
	for win in _windows:
		var k: float = _light_step(win, 4, win[1], share, step)
		var holder: Node2D = win[0]
		var vis: bool = k > 0.01 and (cam == null or view.has_point(holder.position))
		holder.visible = vis
		if vis:
			(win[2] as Sprite2D).self_modulate = _scaled(WINDOW_ALPHA * k) * WINDOW_TINT
			(win[3] as Sprite2D).self_modulate = _scaled(SPILL_ALPHA * k) * Color(1.0, 0.8, 0.5, 1.0)
	for porch in _porches:
		var k: float = _light_step(porch, 5, porch[1], share, step)
		var holder: Node2D = porch[0]
		var pool: Sprite2D = porch[4]
		var vis: bool = k > 0.01 and (cam == null or view.has_point(holder.position))
		holder.visible = vis
		pool.visible = vis
		if vis:
			(porch[2] as Sprite2D).self_modulate = _scaled(1.0 * k) * Color(1.0, 0.92, 0.7, 1.0)
			(porch[3] as Sprite2D).self_modulate = _scaled(0.45 * k) * PORCH_COLOR
			pool.self_modulate = mixed(POOL_COLOR, 0.38 * k)


## Độ sáng một cửa sổ / đèn hiên (entry[idx]) đuổi theo đích: lên đèn theo seed lúc chạng vạng × còn thức theo share.
func _light_step(entry: Array, idx: int, seed_v: float, share: float, step: float) -> float:
	var ramp: float = clampf((level - 0.05 - seed_v * 0.25) / 0.2, 0.0, 1.0)
	var awake: bool = fposmod(seed_v * 7.31 + 0.17, 1.0) < share
	var target: float = ramp if awake else 0.0
	var k: float = move_toward(float(entry[idx]), target, step)
	entry[idx] = k
	if absf(k - target) > 0.001:
		_fading = true
	return k


## Màu modulate cho vật vẽ TRỘN (alpha blend) muốn hiện đúng màu c sau CanvasModulate, độ phủ a.
static func mixed(c: Color, a: float) -> Color:
	return Color(c.r * inv_modulate.r, c.g * inv_modulate.g, c.b * inv_modulate.b, clampf(a, 0.0, 1.0))


## Màu modulate cho vật cộng sáng: độ sáng mong muốn k, bù CanvasModulate.
static func _scaled(k: float) -> Color:
	return Color(inv_modulate.r * k, inv_modulate.g * k, inv_modulate.b * k, 1.0)
