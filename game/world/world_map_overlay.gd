extends CanvasLayer

## Chỉ đường trên bản đồ lớn:
## - Phím M: bản đồ toàn xã trên giấy dó khung gỗ (ảnh thu nhỏ game/art/world_map/minimap.png): biểu tượng + tên các
##   địa danh (World.PLACES), người chơi, mục tiêu nhấp nháy, đường gợi ý theo đường sá (A* trên lưới 8 px, ưu tiên
##   mặt đường), xe máy đang đậu và vỏ lãi đang neo (nếu World cho biết), chú thích ở chân bản đồ.
##   Phóng to/thu nhỏ: con lăn chuột (quanh con trỏ) hoặc + / −; kéo chuột hoặc WASD / mũi tên để dời; C: về chỗ người
##   chơi; Home: xem cả xã. M hoặc Esc để đóng; khi mở thì người chơi đứng yên.
## - (v7) Bản đồ lớn vẽ bằng ảnh minh hoạ map_illustrated.png (sông rạch, đường sá, cầu, mảng nhà/cây kiểu bản đồ vẽ
##   tay) và MỞ TOÀN BỘ xã: FOG_ENABLED = false tắt sương mù (mọi địa danh hiện tên). Phần dưới mô tả sương khi bật lại.
## - Sương mù kiểu GTA: bản đồ phủ giấy mây cho tới khi người chơi đi tới (đi bộ / xe máy / vỏ lãi) – mỗi khung hình
##   lộ một vòng tròn bán kính REVEAL_RADIUS quanh người chơi. Lưới lộ thô (1 ô = REVEAL_CELL px) nhớ riêng trong
##   user://map_reveal.bin (không nằm trong file lưu game). Địa danh chưa lộ thì ẩn (trừ mục tiêu đang chỉ);
##   người chơi, mục tiêu, đường gợi ý, xe máy, vỏ lãi luôn hiện. Bản đồ nhỏ (N) cũng phủ sương như vậy.
##   World gọi reset_reveal() khi bắt đầu game mới; reveal_at()/is_revealed() dùng được từ bên ngoài.
## - Phím N: bật/tắt bản đồ nhỏ ở góc trái (dưới khung mục tiêu) – MẶC ĐỊNH TẮT, lựa chọn được nhớ trong
##   user://chick_fighter_map.cfg.
## Lưới đường đi dựng một lần trong luồng phụ (WorkerThreadPool) từ game/art/world_map/nav.png.
## Kích thước bản đồ đọc từ World.MAP_SIZE (không cố định 5120×2160).

const MINIMAP: Texture2D = preload("res://game/art/world_map/minimap.png")
## Bản đồ minh hoạ vẽ lại (tools/art/build_illustrated_map.py, 1/2 cỡ bản đồ) cho bản đồ lớn (M). Thiếu thì dùng ảnh
## thu nhỏ MINIMAP như cũ.
const ILLUSTRATED_PATH: String = "res://game/art/world_map/map_illustrated.png"
## Sương mù che vùng chưa tới: TẮT – bản đồ mở toàn xã ngay từ đầu (vẫn ghi lưới lộ cho explored_fraction()).
const FOG_ENABLED: bool = false
const MAP_SCALE: float = 4.0 # 1 px ảnh thu nhỏ = 4 px bản đồ (bản đồ nhỏ góc trái: 1 px màn hình = 4 px bản đồ)
const ROUTE_CELL: int = 8
const MINI_SIZE: Vector2 = Vector2(240, 136)
const MINI_POS: Vector2 = Vector2(14, 100)
const ROAD_WEIGHT: float = 1.0
const OFFROAD_WEIGHT: float = 3.0
const SETTINGS_PATH: String = "user://chick_fighter_map.cfg"
## Sương mù: lưới lộ 1 ô = REVEAL_CELL px bản đồ (40 chia hết 5120, 2160, 2880 và dải 720 px thêm ở mép trên).
const REVEAL_CELL: int = 40
## Bán kính lộ quanh người chơi (~ nửa khung hình ở mức thu phóng mặc định).
const REVEAL_RADIUS: float = 340.0
const REVEAL_PATH: String = "user://map_reveal.bin"
const REVEAL_MAGIC: String = "MRV1"
## Ô có giá trị lộ ≥ ngưỡng này coi như đã khám phá (0..255; mép vòng tròn lộ mờ dần).
const REVEAL_SEEN: int = 110
const REVEAL_SAVE_DELAY: float = 4.0
## Thu phóng bản đồ lớn: 1 = vừa khung (cả xã).
const VIEW_ZOOM_MAX: float = 5.0
const VIEW_ZOOM_STEP: float = 1.25
const VIEW_PAN_SPEED: float = 900.0 # px màn hình / s khi giữ phím
## Biểu tượng địa danh (World.PLACES[..]["icon"]) → biểu tượng UISkin.
const PLACE_ICONS: Dictionary = {
	"home": &"house", "shop": &"coin", "temple": &"temple", "arena": &"fight", "boat": &"boat", "school": &"school",
	"site": &"brick", "market": &"market", "cat": &"cat", "cart": &"jar", "star": &"star",
}
const INK: Color = Color(0.243, 0.153, 0.094)
const PAPER_TEXT: Color = Color(1.0, 0.96, 0.84)

## Sương mù giấy mây: TEXTURE = lưới lộ (L8, lọc tuyến tính); nhiễu theo toạ độ bản đồ nên hoa văn đứng yên khi
## dời/phóng; lượng tử theo ô `block` px bản đồ cho mép sương ra dạng pixel; viền mực + gạch chéo như vẽ tay.
const FOG_SHADER: String = """
shader_type canvas_item;
render_mode unshaded;
uniform vec2 tex_world = vec2(5120.0, 2880.0);
uniform float block = 8.0;
uniform float time = 0.0;
uniform vec4 paper : source_color = vec4(0.87, 0.79, 0.62, 1.0);
uniform vec4 paper_dark : source_color = vec4(0.74, 0.63, 0.46, 1.0);
uniform vec4 cloud : source_color = vec4(0.98, 0.94, 0.85, 1.0);
uniform vec4 ink : source_color = vec4(0.40, 0.27, 0.16, 1.0);

float hash(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}
float vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), u.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), u.x), u.y);
}
float fbm(vec2 p) {
	float v = 0.0;
	float a = 0.5;
	for (int k = 0; k < 4; k++) {
		v += a * vnoise(p);
		p = p * 2.03 + vec2(17.1, 9.7);
		a *= 0.5;
	}
	return v;
}
void fragment() {
	vec2 wp = (floor(UV * tex_world / block) + 0.5) * block;
	float m = texture(TEXTURE, wp / tex_world).r;
	float edge_noise = fbm(wp / 140.0);
	float t = m + (edge_noise - 0.5) * 0.6;
	float fog = 1.0 - step(0.42, t);
	float c = fbm(wp / 300.0 + vec2(time * 0.015, time * 0.006));
	float fib = vnoise(wp / vec2(7.0, 19.0)) * 0.6 + vnoise(wp / vec2(23.0, 9.0)) * 0.4;
	vec3 col = mix(paper_dark.rgb, paper.rgb, smoothstep(0.32, 0.68, c));
	col = mix(col, cloud.rgb, smoothstep(0.6, 0.78, c) * 0.85);
	col *= 0.965 + fib * 0.045;
	float rim = step(0.34, t) * fog;
	float near = smoothstep(0.04, 0.4, m) * fog * (1.0 - rim);
	float hatch = step(0.7, fract((wp.x + wp.y) / (block * 3.0)));
	col = mix(col, paper_dark.rgb * 0.9, near * 0.45);
	col = mix(col, ink.rgb, hatch * near * 0.4);
	col = mix(col, ink.rgb, rim * 0.9);
	COLOR = vec4(col, fog);
}
"""

## File nhớ bật/tắt bản đồ nhỏ (test đổi sang file tạm).
static var settings_path: String = SETTINGS_PATH
## File nhớ vùng đã khám phá (test đổi sang file tạm).
static var reveal_path: String = REVEAL_PATH
static var _fog_shader: Shader

var world: Node
var open: bool = false
## Bản đồ nhỏ góc trái: mặc định tắt (N bật/tắt, có nhớ).
var minimap_on: bool = false
var route: PackedVector2Array = PackedVector2Array()
## Tự lộ sương quanh người chơi mỗi khung hình (test có thể tắt).
var auto_reveal: bool = true

var _big_frame: Control
var _view: Control
var _big: Control
var _big_fog: Control
var _big_marks: Control
var _big_ui: Control
var _mini_frame: Control
var _mini: Control
var _mini_fog: Control
var _mini_marks: Control
var _font: Font
var _font_bold: Font
var _big_tex: Texture2D
var _time: float = 0.0
var _astar: AStarGrid2D
var _grid_task: int = -1
var _grid_ready: bool = false
var _route_key: String = ""
var _route_timer: float = 0.0
var _froze_player: bool = false
var _world_active: bool = true
# sương mù
var _rev: PackedByteArray = PackedByteArray()
var _rev_cols: int = 0
var _rev_rows: int = 0
var _rev_img: Image
var _rev_tex: ImageTexture
var _rev_tex_dirty: bool = true
var _rev_save_pending: bool = false
var _rev_save_timer: float = 0.0
var _last_reveal: Vector2 = Vector2(INF, INF)
var _explorable: PackedByteArray = PackedByteArray()
var _explorable_total: int = 0
var _explored_cache: float = -1.0
# góc nhìn bản đồ lớn
var view_zoom: float = 1.0
var view_center: Vector2 = Vector2.ZERO
var _dragging: bool = false


func _ready() -> void:
	layer = 12
	_font = DialogBox.make_font(false)
	_font_bold = DialogBox.make_font(true)
	minimap_on = load_minimap_setting()
	_ensure_reveal()
	load_reveal()
	_mini_frame = Control.new()
	_mini_frame.position = MINI_POS - Vector2(10, 10)
	_mini_frame.size = MINI_SIZE + Vector2(20, 20)
	_mini_frame.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_mini_frame.draw.connect(func() -> void: UISkin.draw_panel(_mini_frame, Rect2(Vector2.ZERO, _mini_frame.size), &"dark"))
	UISkin.pixel(_mini_frame)
	add_child(_mini_frame)
	_mini = Control.new()
	_mini.position = MINI_POS
	_mini.size = MINI_SIZE
	_mini.clip_contents = true
	_mini.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_mini.draw.connect(_draw_mini)
	UISkin.pixel(_mini)
	add_child(_mini)
	# bản đồ nhỏ: ảnh (pixel) → sương (lọc mịn, shader) → biểu tượng (pixel), cùng khung cắt của _mini
	_mini_fog = _make_layer(_draw_mini_fog, false, _mini, true)
	_mini_fog.material = _fog_material()
	_mini_marks = _make_layer(_draw_mini_marks, true, _mini, true)
	# Bản đồ lớn: khung (pixel) → [khung nhìn cắt: ảnh bản đồ (lọc mịn) → sương → dấu + chữ (pixel)] → chữ ngoài.
	_big_frame = _make_layer(_draw_big_frame, true, self, false)
	_view = Control.new()
	_view.clip_contents = true
	_view.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_view.visible = false
	add_child(_view)
	_big = _make_layer(_draw_big, false, _view, true)
	_big_fog = _make_layer(_draw_big_fog, false, _view, true)
	_big_fog.material = _fog_material()
	_big_marks = _make_layer(_draw_big_marks, true, _view, true)
	_big_ui = _make_layer(_draw_big_ui, true, self, false)
	var nav: PackedByteArray = world.get("_nav")
	var nav_size: Vector2i = world.call("nav_size")
	_grid_task = WorkerThreadPool.add_task(_build_grid.bind(nav, nav_size), false, "Lưới chỉ đường")


func _make_layer(draw_fn: Callable, pixel: bool, parent: Node, shown: bool) -> Control:
	var c := Control.new()
	c.set_anchors_preset(Control.PRESET_FULL_RECT)
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	c.draw.connect(draw_fn)
	c.visible = shown
	c.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST if pixel else CanvasItem.TEXTURE_FILTER_LINEAR
	parent.add_child(c)
	return c


func _fog_material() -> ShaderMaterial:
	if _fog_shader == null:
		_fog_shader = Shader.new()
		_fog_shader.code = FOG_SHADER
	var mat := ShaderMaterial.new()
	mat.shader = _fog_shader
	return mat


func _exit_tree() -> void:
	wait_grid()
	if _rev_save_pending:
		save_reveal()


## Kích thước bản đồ (px) – đọc từ World.MAP_SIZE.
func map_size() -> Vector2:
	return Vector2(World.MAP_SIZE)


## Đặt mép trên của bản đồ nhỏ (World gọi khi bảng trạng thái đổi chiều cao – bản đồ nhỏ nằm ngay dưới bảng).
func set_mini_top(y: float) -> void:
	var top: float = maxf(MINI_POS.y, roundf(y) + 10.0)
	if _mini == null:
		return
	_mini.position = Vector2(MINI_POS.x, top)
	_mini_frame.position = _mini.position - Vector2(10, 10)


func set_world_active(active: bool) -> void:
	_world_active = active
	visible = active
	if not active and open:
		close_map()


## Đọc lựa chọn bản đồ nhỏ đã nhớ (không có file → tắt).
static func load_minimap_setting() -> bool:
	var cfg := ConfigFile.new()
	if cfg.load(settings_path) != OK:
		return false
	return bool(cfg.get_value("map", "minimap", false))


func set_minimap(on: bool) -> void:
	minimap_on = on
	var cfg := ConfigFile.new()
	cfg.load(settings_path)
	cfg.set_value("map", "minimap", on)
	cfg.save(settings_path)


# ------------------------------------------------------------------ sương mù (vùng đã khám phá)

func _ensure_reveal() -> void:
	var size: Vector2 = map_size()
	var cols: int = ceili(size.x / REVEAL_CELL)
	var rows: int = ceili(size.y / REVEAL_CELL)
	if cols == _rev_cols and rows == _rev_rows and _rev.size() == cols * rows:
		return
	_rev_cols = cols
	_rev_rows = rows
	_rev = PackedByteArray()
	_rev.resize(cols * rows)
	_rev_img = Image.create_from_data(cols, rows, false, Image.FORMAT_L8, _rev)
	_rev_tex = ImageTexture.create_from_image(_rev_img)
	_rev_tex_dirty = false
	_explorable = PackedByteArray()


## Lộ một vòng tròn quanh world_pos (toạ độ bản đồ). Mép mờ dần trên ~35% bán kính. Rẻ: chỉ duyệt các ô trong
## hình vuông bao (bán kính 340 px → ~18×18 ô), gọi mỗi khung hình được.
func reveal_at(world_pos: Vector2, radius: float = REVEAL_RADIUS) -> void:
	_ensure_reveal()
	if radius <= 0.0:
		return
	var cell: float = float(REVEAL_CELL)
	var soft: float = maxf(radius * 0.35, cell)
	var x0: int = maxi(0, floori((world_pos.x - radius) / cell))
	var x1: int = mini(_rev_cols - 1, floori((world_pos.x + radius) / cell))
	var y0: int = maxi(0, floori((world_pos.y - radius) / cell))
	var y1: int = mini(_rev_rows - 1, floori((world_pos.y + radius) / cell))
	var changed: bool = false
	for cy in range(y0, y1 + 1):
		var dy: float = (cy + 0.5) * cell - world_pos.y
		var row: int = cy * _rev_cols
		for cx in range(x0, x1 + 1):
			var dx: float = (cx + 0.5) * cell - world_pos.x
			var d: float = sqrt(dx * dx + dy * dy)
			if d >= radius:
				continue
			var v: int = int(clampf((radius - d) / soft, 0.0, 1.0) * 255.0)
			if v > _rev[row + cx]:
				_rev[row + cx] = v
				changed = true
	if changed:
		_rev_tex_dirty = true
		_explored_cache = -1.0
		if not _rev_save_pending:
			_rev_save_pending = true
			_rev_save_timer = REVEAL_SAVE_DELAY


## Mức lộ 0..1 ở một điểm bản đồ.
func reveal_amount(world_pos: Vector2) -> float:
	if _rev.is_empty():
		return 0.0
	var cx: int = floori(world_pos.x / REVEAL_CELL)
	var cy: int = floori(world_pos.y / REVEAL_CELL)
	if cx < 0 or cy < 0 or cx >= _rev_cols or cy >= _rev_rows:
		return 0.0
	return float(_rev[cy * _rev_cols + cx]) / 255.0


func is_revealed(world_pos: Vector2) -> bool:
	return reveal_amount(world_pos) * 255.0 >= float(REVEAL_SEEN)


## Phủ sương lại toàn bộ (game mới) và ghi file ngay.
func reset_reveal() -> void:
	_ensure_reveal()
	_rev.fill(0)
	_rev_tex_dirty = true
	_explored_cache = -1.0
	_last_reveal = Vector2(INF, INF)
	save_reveal()


## Tỉ lệ (0..1) vùng đã khám phá trên những ô đi bộ/đi thuyền được (theo lưới đi của World).
func explored_fraction() -> float:
	if _explored_cache >= 0.0:
		return _explored_cache
	if _explorable.is_empty():
		_build_explorable()
	if _explorable_total <= 0:
		return 0.0
	var seen: int = 0
	for i in range(_rev.size()):
		if _explorable[i] != 0 and _rev[i] >= REVEAL_SEEN:
			seen += 1
	_explored_cache = float(seen) / float(_explorable_total)
	return _explored_cache


func _build_explorable() -> void:
	_explorable = PackedByteArray()
	_explorable.resize(_rev_cols * _rev_rows)
	_explorable_total = 0
	if world == null or not world.has_method("nav_bits"):
		return
	var sub: int = maxi(1, REVEAL_CELL / int(World.NAV_CELL))
	for cy in range(_rev_rows):
		for cx in range(_rev_cols):
			# 4 điểm mẫu trong ô (đủ để bắt đường làng hẹp)
			var any: bool = false
			for s in [Vector2i(1, 1), Vector2i(3, 1), Vector2i(1, 3), Vector2i(3, 3)]:
				var nc := Vector2i(cx * sub + s.x * sub / 4, cy * sub + s.y * sub / 4)
				if (int(world.call("nav_bits", nc)) & 9) != 0:
					any = true
					break
			if any:
				_explorable[cy * _rev_cols + cx] = 1
				_explorable_total += 1


## Ghi lưới lộ: "MRV1" + rộng/cao bản đồ + cỡ ô (u32) + mảng byte (cột × hàng).
func save_reveal() -> void:
	_rev_save_pending = false
	var f := FileAccess.open(reveal_path, FileAccess.WRITE)
	if f == null:
		return
	var size: Vector2i = Vector2i(map_size())
	f.store_buffer(REVEAL_MAGIC.to_ascii_buffer())
	f.store_32(size.x)
	f.store_32(size.y)
	f.store_32(REVEAL_CELL)
	f.store_buffer(_rev)
	f.close()


## Đọc lưới lộ đã nhớ. Bản đồ đã nới cao thêm ở MÉP TRÊN (cùng bề ngang, cùng cỡ ô) → dời dữ liệu cũ xuống.
func load_reveal() -> bool:
	_ensure_reveal()
	if not FileAccess.file_exists(reveal_path):
		return false
	var f := FileAccess.open(reveal_path, FileAccess.READ)
	if f == null or f.get_length() < 16:
		return false
	if f.get_buffer(4).get_string_from_ascii() != REVEAL_MAGIC:
		return false
	var old_w: int = f.get_32()
	var old_h: int = f.get_32()
	var cell: int = f.get_32()
	var size: Vector2i = Vector2i(map_size())
	if cell != REVEAL_CELL or old_w != size.x or old_h > size.y or (size.y - old_h) % REVEAL_CELL != 0:
		return false
	var old_rows: int = ceili(float(old_h) / REVEAL_CELL)
	var data: PackedByteArray = f.get_buffer(_rev_cols * old_rows)
	f.close()
	if data.size() != _rev_cols * old_rows:
		return false
	_rev.fill(0)
	var offset: int = (size.y - old_h) / REVEAL_CELL * _rev_cols
	for i in range(data.size()):
		if offset + i < _rev.size():
			_rev[offset + i] = data[i]
	_rev_tex_dirty = true
	_explored_cache = -1.0
	if offset > 0:
		save_reveal()
	return true


func _sync_reveal_tex() -> void:
	if not _rev_tex_dirty or _rev_img == null:
		return
	_rev_tex_dirty = false
	_rev_img.set_data(_rev_cols, _rev_rows, false, Image.FORMAT_L8, _rev)
	_rev_tex.update(_rev_img)


func _fog_world_size() -> Vector2:
	return Vector2(_rev_cols, _rev_rows) * REVEAL_CELL


## Vị trí người chơi cần lộ sương (đi bộ, xe máy, vỏ lãi – lúc lái vỏ lãi người chơi ngồi trên thuyền).
func _reveal_point() -> Variant:
	if world == null:
		return null
	var player: Node2D = world.get("player")
	if player == null:
		return null
	return player.position


# ------------------------------------------------------------------ lưới chỉ đường

## Dựng lưới A* 8 px từ lưới đi 4 px của World: ô đi được nếu một trong 4 ô con đi được bằng chân;
## ô không phải mặt đường nặng gấp OFFROAD_WEIGHT. Chạy trong luồng phụ, chỉ đọc mảng byte.
func _build_grid(nav: PackedByteArray, size: Vector2i) -> void:
	var cols: int = size.x / 2
	var rows: int = size.y / 2
	var astar := AStarGrid2D.new()
	astar.region = Rect2i(0, 0, cols, rows)
	astar.cell_size = Vector2(ROUTE_CELL, ROUTE_CELL)
	astar.offset = Vector2(ROUTE_CELL * 0.5, ROUTE_CELL * 0.5)
	astar.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	astar.default_compute_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	astar.default_estimate_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	astar.update()
	for y in range(rows):
		var run_start: int = 0
		var run_kind: int = -1
		for x in range(cols + 1):
			var kind: int = 0
			if x < cols:
				var b: int = 0
				var i0: int = (y * 2) * size.x + x * 2
				b = nav[i0] | nav[i0 + 1] | nav[i0 + size.x] | nav[i0 + size.x + 1]
				kind = 0 if (b & 1) == 0 else (1 if (b & 4) != 0 else 2)
			if x == cols or kind != run_kind:
				if run_kind == 0 and x > run_start:
					astar.fill_solid_region(Rect2i(run_start, y, x - run_start, 1), true)
				elif run_kind == 2 and x > run_start:
					astar.fill_weight_scale_region(Rect2i(run_start, y, x - run_start, 1), OFFROAD_WEIGHT)
				run_start = x
				run_kind = kind
	_astar = astar
	_grid_ready = true


## Chờ lưới chỉ đường dựng xong (test).
func wait_grid() -> void:
	if _grid_task >= 0:
		WorkerThreadPool.wait_for_task_completion(_grid_task)
		_grid_task = -1


## Đường gợi ý (toạ độ bản đồ) từ from tới to; rỗng nếu lưới chưa sẵn sàng. allow_partial: đi gần nhất có thể.
func compute_route(from: Vector2, to: Vector2) -> PackedVector2Array:
	if not _grid_ready:
		return PackedVector2Array()
	var a: Vector2i = _nearest_open(Vector2i(from / ROUTE_CELL))
	var b: Vector2i = _nearest_open(Vector2i(to / ROUTE_CELL))
	if a.x < 0 or b.x < 0:
		return PackedVector2Array()
	var path: PackedVector2Array = _astar.get_point_path(a, b, true)
	return _simplify(path)


func _nearest_open(c: Vector2i) -> Vector2i:
	var region: Rect2i = _astar.region
	for r in range(0, 8):
		for dy in range(-r, r + 1):
			for dx in range(-r, r + 1):
				if maxi(absi(dx), absi(dy)) != r:
					continue
				var p := c + Vector2i(dx, dy)
				if region.has_point(p) and not _astar.is_point_solid(p):
					return p
	return Vector2i(-1, -1)


## Bỏ điểm thẳng hàng (giữ chỗ rẽ) cho đường vẽ gọn.
func _simplify(path: PackedVector2Array) -> PackedVector2Array:
	if path.size() < 3:
		return path
	var out := PackedVector2Array([path[0]])
	for i in range(1, path.size() - 1):
		var d1: Vector2 = (path[i] - path[i - 1]).normalized()
		var d2: Vector2 = (path[i + 1] - path[i]).normalized()
		if d1.dot(d2) < 0.999:
			out.append(path[i])
	out.append(path[path.size() - 1])
	return out


# ------------------------------------------------------------------ mở / đóng, điều khiển

func toggle_map() -> void:
	if open:
		close_map()
	else:
		open_map()


func open_map() -> void:
	if open or world == null:
		return
	open = true
	for c in [_big_frame, _view, _big_ui]:
		c.visible = true
	_dragging = false
	var r: Rect2 = _map_rect(_screen_size())
	_view.position = r.position
	_view.size = r.size
	view_center = world.player.position
	_clamp_view()
	_route_key = ""
	if world.player.can_move:
		world.player.can_move = false
		_froze_player = true
	_refresh_route(true)
	Achievements.unlock(&"explore_map")


func close_map() -> void:
	if not open:
		return
	open = false
	_dragging = false
	for c in [_big_frame, _view, _big_ui]:
		c.visible = false
	if _froze_player and world != null:
		world.player.can_move = true
	_froze_player = false
	if _rev_save_pending:
		save_reveal()


func _unhandled_input(event: InputEvent) -> void:
	if world == null or not _world_active or not (event is InputEventKey):
		return
	var key := event as InputEventKey
	if not key.pressed or key.echo:
		return
	match key.physical_keycode:
		KEY_M:
			# Mở được cả khi đi bộ/chạy xe lẫn khi đang lái vỏ lãi (lúc lái, can_move = false).
			if open or ((world.player.can_move or bool(world.get("boating"))) and bool(world.interactions_enabled)):
				toggle_map()
				get_viewport().set_input_as_handled()
		KEY_ESCAPE:
			if open:
				close_map()
				get_viewport().set_input_as_handled()
		KEY_N:
			if not open and bool(world.interactions_enabled):
				set_minimap(not minimap_on)
				get_viewport().set_input_as_handled()
		KEY_EQUAL, KEY_KP_ADD, KEY_PAGEUP:
			if open:
				zoom_view(VIEW_ZOOM_STEP)
				get_viewport().set_input_as_handled()
		KEY_MINUS, KEY_KP_SUBTRACT, KEY_PAGEDOWN:
			if open:
				zoom_view(1.0 / VIEW_ZOOM_STEP)
				get_viewport().set_input_as_handled()
		KEY_C:
			if open:
				view_center = world.player.position
				_clamp_view()
				get_viewport().set_input_as_handled()
		KEY_HOME:
			if open:
				view_zoom = 1.0
				_clamp_view()
				get_viewport().set_input_as_handled()


## Chuột (chỉ khi bản đồ lớn đang mở): con lăn phóng quanh con trỏ, kéo (trái/phải/giữa) để dời.
func _input(event: InputEvent) -> void:
	if not open or world == null:
		return
	if event is InputEventMouseButton:
		var mb := event as InputEventMouseButton
		match mb.button_index:
			MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN:
				if mb.pressed:
					zoom_view(VIEW_ZOOM_STEP if mb.button_index == MOUSE_BUTTON_WHEEL_UP else 1.0 / VIEW_ZOOM_STEP, mb.position)
				get_viewport().set_input_as_handled()
			MOUSE_BUTTON_LEFT, MOUSE_BUTTON_RIGHT, MOUSE_BUTTON_MIDDLE:
				_dragging = mb.pressed
				get_viewport().set_input_as_handled()
	elif event is InputEventMouseMotion and _dragging:
		var mm := event as InputEventMouseMotion
		view_center -= mm.relative / _view_scale()
		_clamp_view()
		get_viewport().set_input_as_handled()


## Phóng/thu bản đồ lớn theo hệ số factor, giữ nguyên điểm bản đồ dưới screen_pos (mặc định: tâm khung nhìn).
func zoom_view(factor: float, screen_pos: Variant = null) -> void:
	var r: Rect2 = _map_rect(_screen_size())
	var anchor: Vector2 = r.get_center() if screen_pos == null else Vector2(screen_pos)
	if not r.has_point(anchor):
		anchor = r.get_center()
	var before: Vector2 = _screen_to_world(anchor, r)
	view_zoom = clampf(view_zoom * factor, 1.0, VIEW_ZOOM_MAX)
	var after: Vector2 = _screen_to_world(anchor, r)
	view_center += before - after
	_clamp_view()


func _screen_size() -> Vector2:
	return _big_frame.size if _big_frame != null and _big_frame.size != Vector2.ZERO else get_viewport().get_visible_rect().size


## Px màn hình trên 1 px bản đồ ở mức thu phóng hiện tại.
func _view_scale() -> float:
	var r: Rect2 = _map_rect(_screen_size())
	return r.size.x / map_size().x * view_zoom


## Toạ độ bản đồ → toạ độ trong khung nhìn (_view, gốc ở góc trên-trái khung bản đồ).
func _to_view(p: Vector2) -> Vector2:
	var r: Rect2 = _map_rect(_screen_size())
	return r.size * 0.5 + (p - view_center) * _view_scale()


func _screen_to_world(screen: Vector2, r: Rect2) -> Vector2:
	return view_center + (screen - r.get_center()) / (r.size.x / map_size().x * view_zoom)


func _clamp_view() -> void:
	var r: Rect2 = _map_rect(_screen_size())
	var s: float = r.size.x / map_size().x * view_zoom
	var half: Vector2 = r.size * 0.5 / s
	var size: Vector2 = map_size()
	view_center.x = size.x * 0.5 if half.x * 2.0 >= size.x else clampf(view_center.x, half.x, size.x - half.x)
	view_center.y = size.y * 0.5 if half.y * 2.0 >= size.y else clampf(view_center.y, half.y, size.y - half.y)


## Khung bản đồ nhỏ (kể cả viền gỗ), toạ độ màn hình.
func minimap_rect() -> Rect2:
	return Rect2(_mini_frame.position, _mini_frame.size)


## Bản đồ nhỏ đang hiện trên màn hình không (test).
func minimap_visible() -> bool:
	return _mini.visible


func _process(delta: float) -> void:
	_time += delta
	_mini.visible = minimap_on and not open and _world_active and bool(world.interactions_enabled)
	_mini_frame.visible = _mini.visible
	if auto_reveal and _world_active:
		var p: Variant = _reveal_point()
		if p is Vector2 and (p as Vector2).distance_squared_to(_last_reveal) >= 144.0:
			_last_reveal = p
			reveal_at(p, REVEAL_RADIUS)
	if _rev_save_pending:
		_rev_save_timer -= delta
		if _rev_save_timer <= 0.0:
			save_reveal()
	_route_timer -= delta
	if _route_timer <= 0.0:
		_route_timer = 0.5
		_refresh_route(false)
	if _mini.visible:
		_mini.queue_redraw()
		_mini_fog.queue_redraw()
		_mini_marks.queue_redraw()
	if open:
		_pan_with_keys(delta)
		var r: Rect2 = _map_rect(_screen_size())
		_view.position = r.position
		_view.size = r.size
		_big_frame.queue_redraw()
		_big.queue_redraw()
		_big_fog.queue_redraw()
		_big_marks.queue_redraw()
		_big_ui.queue_redraw()


func _pan_with_keys(delta: float) -> void:
	var dir := Vector2.ZERO
	if _pressed([&"p1_left", &"p2_left"], KEY_LEFT):
		dir.x -= 1.0
	if _pressed([&"p1_right", &"p2_right"], KEY_RIGHT):
		dir.x += 1.0
	if _pressed([&"p1_jump", &"p2_jump"], KEY_UP):
		dir.y -= 1.0
	if _pressed([&"p1_crouch", &"p2_crouch"], KEY_DOWN):
		dir.y += 1.0
	if dir == Vector2.ZERO:
		return
	view_center += dir.normalized() * VIEW_PAN_SPEED * delta / _view_scale()
	_clamp_view()


func _pressed(actions: Array, key: Key) -> bool:
	for a in actions:
		if InputMap.has_action(a) and Input.is_action_pressed(a):
			return true
	return Input.is_physical_key_pressed(key)


func _refresh_route(force: bool) -> void:
	if world == null:
		return
	var target: Variant = world.call("target_position", world.marker_target)
	if target == null:
		route = PackedVector2Array()
		_route_key = ""
		return
	var cell: Vector2i = Vector2i(world.player.position / 32.0)
	var key: String = "%s|%s|%s" % [world.marker_target, cell, target]
	if key == _route_key and not force:
		return
	var path: PackedVector2Array = compute_route(world.player.position, target)
	if path.is_empty() and not _grid_ready:
		return
	route = path
	_route_key = key


# ------------------------------------------------------------------ vẽ

func _frame_rect(view: Vector2) -> Rect2:
	return Rect2(Vector2(24, 46), Vector2(view.x - 48, view.y - 64))


## Khung bản đồ (giữ tỉ lệ World.MAP_SIZE) trong ruột giấy, chừa hai dòng chú thích ở dưới.
func _map_rect(view: Vector2) -> Rect2:
	var inner: Rect2 = _frame_rect(view).grow(-26.0)
	var avail := Vector2(inner.size.x, inner.size.y - 52.0)
	var msize: Vector2 = map_size()
	var s: float = minf(avail.x / msize.x, avail.y / msize.y)
	var size: Vector2 = (msize * s).floor()
	return Rect2((inner.position + Vector2((avail.x - size.x) * 0.5, maxf(4.0, (avail.y - size.y) * 0.5))).round(), size)


func _draw_big_frame() -> void:
	var view: Vector2 = _big_frame.size
	_big_frame.draw_rect(Rect2(Vector2.ZERO, view), Color(0.04, 0.03, 0.02, 0.7))
	UISkin.draw_panel(_big_frame, _frame_rect(view), &"wood")
	var r: Rect2 = _map_rect(view)
	_big_frame.draw_rect(r.grow(4.0), Color(0.42, 0.27, 0.14))
	_big_frame.draw_rect(r.grow(2.0), Color(0.86, 0.74, 0.52))


func _draw_big() -> void:
	var s: float = _view_scale()
	if _big_tex == null:
		_big_tex = load(ILLUSTRATED_PATH) as Texture2D if ResourceLoader.exists(ILLUSTRATED_PATH) else null
		if _big_tex == null:
			_big_tex = MINIMAP
	var tint: Color = Color.WHITE if _big_tex != MINIMAP else Color(1.0, 0.96, 0.86)
	_big.draw_texture_rect(_big_tex, Rect2(_to_view(Vector2.ZERO), map_size() * s), false, tint)


func _draw_big_fog() -> void:
	if not FOG_ENABLED:
		return
	_sync_reveal_tex()
	var s: float = _view_scale()
	var mat := _big_fog.material as ShaderMaterial
	mat.set_shader_parameter(&"tex_world", _fog_world_size())
	mat.set_shader_parameter(&"block", maxf(2.0, 2.0 / s))
	mat.set_shader_parameter(&"time", _time)
	_big_fog.draw_texture_rect(_rev_tex, Rect2(_to_view(Vector2.ZERO), _fog_world_size() * s), false)


## Vị trí xe máy đang đậu (null nếu đang chạy xe / không biết). Khi chó giao xe (dog_courier.gd) đang chở xe tới thì
## dấu xe máy bám theo chú chó.
func bike_marker() -> Variant:
	if world == null:
		return null
	var courier: Node = get_tree().get_first_node_in_group(&"dog_courier") if is_inside_tree() else null
	if courier != null and courier.has_method("carried_bike_pos"):
		var carried: Variant = courier.call("carried_bike_pos")
		if carried is Vector2:
			return carried
	var visible_flag: Variant = world.get("bike_visible")
	var shown: bool = false
	if visible_flag != null:
		shown = bool(visible_flag)
	else:
		var node: Node = world.get("_bike_node")
		shown = node != null and is_instance_valid(node) and bool(node.get("visible"))
	var player: Node = world.get("player")
	if not shown or (player != null and bool(player.get("riding"))):
		return null
	var pos: Variant = world.get("bike_pos")
	return pos if pos is Vector2 else null


## Vị trí vỏ lãi đang neo (null nếu đang lái / chưa neo / World chưa hỗ trợ).
func boat_marker() -> Variant:
	if world == null or bool(world.get("boating")):
		return null
	if world.has_method("boat_moored_pos"):
		var p: Variant = world.call("boat_moored_pos")
		return p if p is Vector2 else null
	var boat: Node = world.get("player_boat")
	if boat == null or not is_instance_valid(boat) or not bool(boat.get("moored")):
		return null
	var c: Variant = boat.get("center")
	if c is Vector2:
		return c
	return (boat as Node2D).position if boat is Node2D else null


## Dấu trong khung nhìn bản đồ lớn (cắt theo khung): đường gợi ý, địa danh đã lộ, mục tiêu, xe, người chơi.
func _draw_big_marks() -> void:
	var ci: Control = _big_marks
	var area := Rect2(Vector2.ZERO, ci.size)
	if area.size.x < 24.0 or area.size.y < 24.0:
		return # khung nhìn chưa kịp đặt cỡ (khung hình đầu tiên sau khi mở)
	var to_view := func(p: Vector2) -> Vector2: return _to_view(p).round()
	var target_id: StringName = world.marker_target
	if route.size() >= 2:
		var pts := PackedVector2Array()
		for p in route:
			pts.append(_to_view(p))
		ci.draw_polyline(pts, Color(0.2, 0.1, 0.0, 0.85), 6.0)
		ci.draw_polyline(pts, Color(1.0, 0.85, 0.2), 3.0)
	# địa danh đã khám phá (mục tiêu luôn hiện): biểu tượng trước, rồi tên (né chồng chữ: dưới → trên → phải → trái)
	var shown: Array = []
	for id in world.PLACES:
		var place: Dictionary = world.PLACES[id]
		if id == target_id or not FOG_ENABLED or is_revealed(place["pos"]):
			shown.append(id)
	var placed: Array[Rect2] = []
	for id in shown:
		var place: Dictionary = world.PLACES[id]
		var sp: Vector2 = to_view.call(place["pos"])
		if not area.grow(20.0).has_point(sp):
			continue
		if id == target_id:
			var pulse: float = 14.0 + sin(_time * 5.0) * 3.0
			ci.draw_circle(sp, pulse + 3.0, Color(1.0, 0.85, 0.2, 0.3))
			ci.draw_arc(sp, pulse, 0.0, TAU, 28, Color(0.75, 0.2, 0.1), 3.0)
		_place_icon(ci, String(place["icon"]), sp, 0.75)
		placed.append(Rect2(sp - Vector2(10, 10), Vector2(20, 20)))
	# chỗ của dấu "Bạn", xe máy, vỏ lãi (vẽ sau, trên cùng) – tên địa danh né ra
	var bike: Variant = bike_marker()
	var boat: Variant = boat_marker()
	var pp: Vector2 = to_view.call(world.player.position)
	if area.grow(-6.0).has_point(pp):
		placed.append(Rect2(pp + Vector2(-10, -20), Vector2(20, 20)))
		placed.append(_text_box(pp.x, pp.y - 24.0, "Bạn"))
	for m in [[bike, "Xe máy"], [boat, "Vỏ lãi"]]:
		if m[0] != null:
			var mp: Vector2 = to_view.call(m[0])
			placed.append(Rect2(mp - Vector2(12, 12), Vector2(24, 24)))
			placed.append(_text_box(mp.x, mp.y + 26.0, String(m[1])))
	for id in shown:
		var place: Dictionary = world.PLACES[id]
		var sp: Vector2 = to_view.call(place["pos"])
		if not area.grow(20.0).has_point(sp):
			continue
		var is_target: bool = id == target_id
		var text: String = String(place["name"])
		var size: Vector2 = UISkin.text_size(text, UISkin.FS_SMALL, true)
		var best := Rect2()
		var found: bool = false
		for offset in [Vector2(-size.x * 0.5, 12), Vector2(-size.x * 0.5, -12 - size.y), Vector2(13, -size.y * 0.5),
				Vector2(-13 - size.x, -size.y * 0.5), Vector2(10, 8), Vector2(-10 - size.x, 8),
				Vector2(10, -8 - size.y), Vector2(-10 - size.x, -8 - size.y)]:
			var box := Rect2(sp + offset, size)
			box.position = box.position.clamp(Vector2(2, 2), area.end - box.size - Vector2(2, 2))
			if not best.has_area():
				best = box
			var clear: bool = true
			for other in placed:
				if other.intersects(box):
					clear = false
					break
			if clear:
				best = box
				found = true
				break
		# bản đồ mở toàn xã → khu chợ/nhà mình dày địa danh: hết chỗ thì chỉ vẽ biểu tượng (phóng to để đọc tên),
		# trừ mục tiêu đang chỉ đường
		if not found and not is_target:
			continue
		placed.append(best)
		UISkin.draw_text(ci, Vector2(best.position.x, best.position.y + _font_bold.get_ascent(UISkin.FS_SMALL)), text,
			UISkin.FS_SMALL, Color(0.64, 0.16, 0.08) if is_target else INK, true, HORIZONTAL_ALIGNMENT_LEFT, -1, 3,
			PAPER_TEXT)
	# mục tiêu không phải địa danh (NPC, điểm tương tác): vòng nhấp nháy + dấu
	var target: Variant = world.call("target_position", target_id)
	if target != null and not world.PLACES.has(target_id):
		var tp: Vector2 = to_view.call(target)
		var pulse2: float = 12.0 + sin(_time * 5.0) * 3.0
		ci.draw_arc(tp, pulse2, 0.0, TAU, 24, Color(0.75, 0.2, 0.1), 3.0)
		UISkin.draw_icon(ci, &"target", tp, 0.75)
	# xe máy đang đậu, vỏ lãi đang neo
	if bike != null:
		_marker(ci, to_view.call(bike), &"bike", "Xe máy")
	if boat != null:
		_marker(ci, to_view.call(boat), &"boat", "Vỏ lãi")
	# người chơi (ngoài khung nhìn → mũi tên ở mép)
	if area.grow(-6.0).has_point(pp):
		var bob: float = -2.0 if fmod(_time, 0.8) < 0.4 else 0.0
		UISkin.draw_icon(ci, &"you", pp + Vector2(0, -8 + bob), 1.0)
		UISkin.draw_text(ci, pp + Vector2(-40, -24 + bob), "Bạn", UISkin.FS_SMALL, Color(0.7, 0.12, 0.08), true,
			HORIZONTAL_ALIGNMENT_CENTER, 80, 3, PAPER_TEXT)
	else:
		_edge_pointer(ci, area.size, pp, Color(0.85, 0.2, 0.15))
	if target != null:
		_edge_pointer(ci, area.size, to_view.call(target), Color(1.0, 0.85, 0.2))


## Khung chữ nhỏ đậm canh giữa theo x, đường chân chữ ở baseline (để địa danh né).
func _text_box(center_x: float, baseline: float, text: String) -> Rect2:
	var size: Vector2 = UISkin.text_size(text, UISkin.FS_SMALL, true)
	return Rect2(Vector2(center_x - size.x * 0.5, baseline - _font_bold.get_ascent(UISkin.FS_SMALL)), size).grow(2.0)


func _edge_pointer(ci: CanvasItem, size: Vector2, p: Vector2, color: Color) -> void:
	var arrow: Array = World.edge_arrow(size, p, 14.0)
	if arrow.is_empty():
		return
	var at: Vector2 = arrow[0]
	var a: float = arrow[1]
	var poly := PackedVector2Array([at + Vector2(10, 0).rotated(a), at + Vector2(-6, 7).rotated(a), at + Vector2(-6, -7).rotated(a)])
	var rim := PackedVector2Array([at + Vector2(13, 0).rotated(a), at + Vector2(-8, 9).rotated(a), at + Vector2(-8, -9).rotated(a)])
	ci.draw_colored_polygon(rim, INK)
	ci.draw_colored_polygon(poly, color)


## Chữ + chú thích ngoài khung nhìn: bảng tên, chú thích, % khám phá, phím điều khiển, mục tiêu.
func _draw_big_ui() -> void:
	var view: Vector2 = _big_ui.size
	var frame: Rect2 = _frame_rect(view)
	var r: Rect2 = _map_rect(view)
	var target_id: StringName = world.marker_target
	# bảng tên trên khung
	var title: String = "BẢN ĐỒ XÃ BÌNH KÊ"
	var tw: float = UISkin.text_size(title, UISkin.FS_BODY, true).x
	var plate := Rect2(Vector2(roundf(view.x * 0.5 - tw * 0.5 - 22.0), frame.position.y - 26.0), Vector2(tw + 44.0, 58.0))
	UISkin.draw_panel(_big_ui, plate, &"plate")
	UISkin.draw_text(_big_ui, Vector2(plate.position.x, UISkin.baseline_in(plate.position.y, plate.size.y, UISkin.FS_BODY, true)),
		title, UISkin.FS_BODY, UISkin.GOLD, true, HORIZONTAL_ALIGNMENT_CENTER, plate.size.x, 4, UISkin.SHADOW)
	# dòng 1: chú thích (trái) + mục tiêu (phải)
	var y: float = r.end.y + 10.0
	var x: float = r.position.x
	for item in [[&"you", "Bạn"], [&"target", "Mục tiêu"], [&"", "Đường gợi ý"], [&"bike", "Xe máy đậu"], [&"boat", "Vỏ lãi neo"]]:
		if item[0] == &"":
			_big_ui.draw_rect(Rect2(x, y + 9.0, 22.0, 6.0), Color(0.2, 0.1, 0.0))
			_big_ui.draw_rect(Rect2(x, y + 10.0, 22.0, 3.0), Color(1.0, 0.85, 0.2))
		else:
			UISkin.draw_icon(_big_ui, item[0], Vector2(x + 11.0, y + 12.0), 0.75)
		UISkin.draw_text(_big_ui, Vector2(x + 28.0, y + 18.0), String(item[1]), UISkin.FS_SMALL, INK, true)
		x += 36.0 + UISkin.text_size(String(item[1]), UISkin.FS_SMALL, true).x + 18.0
	var target: Variant = world.call("target_position", target_id)
	if target != null:
		var goal: String = "Mục tiêu: %s · cách %s" % [world.call("target_name", target_id),
			world.call("format_distance", world.player.position.distance_to(target))]
		UISkin.draw_text(_big_ui, Vector2(r.position.x, y + 18.0), goal, UISkin.FS_SMALL, UISkin.INK_SOFT, true,
			HORIZONTAL_ALIGNMENT_RIGHT, r.size.x)
	# dòng 2: % khám phá (trái) + phím (phải)
	var y2: float = y + 22.0
	if FOG_ENABLED:   # bản đồ mở toàn xã thì % khám phá không còn nghĩa
		UISkin.draw_text(_big_ui, Vector2(r.position.x, y2 + 18.0), "Đã khám phá %d%%" % roundi(explored_fraction() * 100.0),
			UISkin.FS_SMALL, INK, true)
	var keys: String = "Lăn chuột / + −: phóng to · Kéo / WASD: dời · C: về chỗ bạn · M / Esc: đóng · N: bản đồ nhỏ"
	UISkin.draw_text(_big_ui, Vector2(r.position.x, y2 + 18.0), keys, UISkin.FS_SMALL, UISkin.INK_SOFT, true,
		HORIZONTAL_ALIGNMENT_RIGHT, r.size.x)


func _marker(ci: CanvasItem, p: Vector2, icon: StringName, text: String) -> void:
	ci.draw_circle(p + Vector2(0, 9), 6.0, Color(0, 0, 0, 0.25))
	UISkin.draw_icon(ci, icon, p, 1.0)
	UISkin.draw_text(ci, p + Vector2(-50, 26), text, UISkin.FS_SMALL, INK, true, HORIZONTAL_ALIGNMENT_CENTER, 100, 3,
		PAPER_TEXT)


## Biểu tượng địa danh: đĩa giấy viền mực + hình UISkin.
func _place_icon(ci: CanvasItem, kind: String, p: Vector2, k: float) -> void:
	var icon: StringName = PLACE_ICONS.get(kind, &"")
	if icon == &"":
		draw_icon(ci, kind, p, k)
		return
	ci.draw_circle(p, 13.0 * k + 2.0, INK)
	ci.draw_circle(p, 13.0 * k, Color(0.98, 0.93, 0.8))
	UISkin.draw_icon(ci, icon, p, k)


# ------------------------------------------------------------------ bản đồ nhỏ góc trái

## Góc trên-trái (toạ độ bản đồ) của vùng bản đồ nhỏ đang xem quanh người chơi.
func _mini_origin() -> Vector2:
	var half: Vector2 = _mini.size * MAP_SCALE * 0.5
	return (world.player.position - half).clamp(Vector2.ZERO, (map_size() - half * 2.0).max(Vector2.ZERO))


func _draw_mini() -> void:
	var size: Vector2 = _mini.size
	var origin: Vector2 = _mini_origin()
	var tex_scale: float = MINIMAP.get_width() / map_size().x # ảnh thu nhỏ: px ảnh / px bản đồ (≈ 1/4)
	var src := Rect2((origin * tex_scale).round(), size * MAP_SCALE * tex_scale)
	_mini.draw_rect(Rect2(Vector2.ZERO, size), Color(0.1, 0.1, 0.1))
	_mini.draw_texture_rect_region(MINIMAP, Rect2(Vector2.ZERO, size), src)


func _draw_mini_fog() -> void:
	if not FOG_ENABLED:
		return
	_sync_reveal_tex()
	var size: Vector2 = _mini_fog.size
	var origin: Vector2 = _mini_origin()
	var mat := _mini_fog.material as ShaderMaterial
	mat.set_shader_parameter(&"tex_world", _fog_world_size())
	mat.set_shader_parameter(&"block", 2.0 * MAP_SCALE)
	mat.set_shader_parameter(&"time", _time)
	var src := Rect2(origin / REVEAL_CELL, size * MAP_SCALE / REVEAL_CELL)
	_mini_fog.draw_texture_rect_region(_rev_tex, Rect2(Vector2.ZERO, size), src)


func _draw_mini_marks() -> void:
	var ci: Control = _mini_marks
	var size: Vector2 = ci.size
	var center: Vector2 = world.player.position
	var origin: Vector2 = _mini_origin()
	var to_mini := func(p: Vector2) -> Vector2: return ((p - origin) / MAP_SCALE).round()
	if route.size() >= 2:
		var pts := PackedVector2Array()
		for p in route:
			pts.append(to_mini.call(p))
		ci.draw_polyline(pts, Color(0.1, 0.05, 0.0, 0.8), 4.0)
		ci.draw_polyline(pts, Color(1.0, 0.85, 0.2), 2.0)
	for id in world.PLACES:
		var place: Dictionary = world.PLACES[id]
		if FOG_ENABLED and id != world.marker_target and not is_revealed(place["pos"]):
			continue
		var mp: Vector2 = to_mini.call(place["pos"])
		if Rect2(Vector2(-10, -10), size + Vector2(20, 20)).has_point(mp):
			_place_icon(ci, String(place["icon"]), mp, 0.5)
	var bike: Variant = bike_marker()
	if bike != null:
		UISkin.draw_icon(ci, &"bike", to_mini.call(bike), 0.5)
	var boat: Variant = boat_marker()
	if boat != null:
		UISkin.draw_icon(ci, &"boat", to_mini.call(boat), 0.5)
	var target: Variant = world.call("target_position", world.marker_target)
	if target != null:
		var tp: Vector2 = to_mini.call(target)
		var inner := Rect2(Vector2(8, 8), (size - Vector2(16, 16)).max(Vector2.ZERO))
		if inner.has_point(tp):
			ci.draw_arc(tp, 7.0 + sin(_time * 5.0) * 2.0, 0.0, TAU, 20, Color(1.0, 0.85, 0.2), 2.0)
		else:
			var arrow: Array = World.edge_arrow(size, tp, 10.0)
			if not arrow.is_empty():
				var p: Vector2 = arrow[0]
				var a: float = arrow[1]
				var poly := PackedVector2Array([p + Vector2(9, 0).rotated(a), p + Vector2(-5, 6).rotated(a),
					p + Vector2(-5, -6).rotated(a)])
				ci.draw_colored_polygon(poly, Color(1.0, 0.85, 0.2))
	var pp: Vector2 = to_mini.call(center)
	ci.draw_circle(pp, 4.0, Color(0, 0, 0, 0.7))
	ci.draw_circle(pp, 3.0, Color(1.0, 0.25, 0.2))
	UISkin.draw_text(ci, Vector2(6, size.y - 6), "N: ẩn · M: bản đồ", UISkin.FS_SMALL, UISkin.CREAM, true,
		HORIZONTAL_ALIGNMENT_LEFT, -1, 3, UISkin.SHADOW)


## Biểu tượng địa danh vẽ bằng hình khối (không dùng ảnh): nền tròn + hình đặc trưng.
static func draw_icon(ci: CanvasItem, kind: String, p: Vector2, k: float) -> void:
	var r: float = 10.0 * k
	var bg: Color = {"home": Color(0.85, 0.35, 0.25), "shop": Color(0.9, 0.55, 0.2), "temple": Color(0.75, 0.2, 0.2),
		"arena": Color(0.8, 0.15, 0.15), "boat": Color(0.2, 0.45, 0.8), "school": Color(0.2, 0.55, 0.35),
		"site": Color(0.6, 0.5, 0.3), "market": Color(0.95, 0.6, 0.1), "cat": Color(0.95, 0.75, 0.45), "cart": Color(0.55, 0.62, 0.6),
		"star": Color(0.95, 0.75, 0.1)}.get(kind, Color(0.5, 0.5, 0.5))
	ci.draw_circle(p, r + 2.0 * k, Color(0.1, 0.06, 0.02))
	ci.draw_circle(p, r, bg)
	var w := Color(1, 1, 1)
	match kind:
		"home":
			ci.draw_colored_polygon(PackedVector2Array([p + Vector2(-6, -1) * k, p + Vector2(0, -7) * k, p + Vector2(6, -1) * k]), w)
			ci.draw_rect(Rect2(p + Vector2(-4, -1) * k, Vector2(8, 6) * k), w)
		"shop", "market":
			ci.draw_rect(Rect2(p + Vector2(-6, -5) * k, Vector2(12, 4) * k), w)
			ci.draw_rect(Rect2(p + Vector2(-5, -1) * k, Vector2(10, 6) * k), Color(1, 1, 1, 0.8))
		"temple":
			ci.draw_colored_polygon(PackedVector2Array([p + Vector2(-7, -2) * k, p + Vector2(0, -7) * k, p + Vector2(7, -2) * k]), w)
			ci.draw_rect(Rect2(p + Vector2(-4, -2) * k, Vector2(8, 7) * k), w)
		"arena":
			ci.draw_arc(p, 5.5 * k, 0.0, TAU, 16, w, 2.0 * k)
			ci.draw_circle(p, 2.0 * k, w)
		"boat":
			ci.draw_colored_polygon(PackedVector2Array([p + Vector2(-7, 0) * k, p + Vector2(7, 0) * k, p + Vector2(4, 4) * k, p + Vector2(-4, 4) * k]), w)
			ci.draw_line(p + Vector2(0, 0) * k, p + Vector2(0, -7) * k, w, 1.5 * k)
		"school":
			ci.draw_line(p + Vector2(-3, 6) * k, p + Vector2(-3, -6) * k, w, 1.5 * k)
			ci.draw_rect(Rect2(p + Vector2(-3, -6) * k, Vector2(8, 5) * k), Color(1.0, 0.3, 0.3))
		"site":
			ci.draw_rect(Rect2(p + Vector2(-6, 0) * k, Vector2(5, 4) * k), w)
			ci.draw_rect(Rect2(p + Vector2(1, 0) * k, Vector2(5, 4) * k), w)
			ci.draw_rect(Rect2(p + Vector2(-3, -5) * k, Vector2(6, 4) * k), w)
		"cat":
			ci.draw_circle(p + Vector2(0, 1) * k, 5.0 * k, w)
			ci.draw_colored_polygon(PackedVector2Array([p + Vector2(-5, -1) * k, p + Vector2(-4, -7) * k, p + Vector2(-1, -3) * k]), w)
			ci.draw_colored_polygon(PackedVector2Array([p + Vector2(5, -1) * k, p + Vector2(4, -7) * k, p + Vector2(1, -3) * k]), w)
		"cart":
			# xe khô gà Lão Gà Khô: hũ khô gà (nắp đỏ, thân cam) trên mặt xe, hai bánh
			ci.draw_rect(Rect2(p + Vector2(-3, -7) * k, Vector2(6, 2) * k), Color(0.85, 0.2, 0.15))
			ci.draw_rect(Rect2(p + Vector2(-3, -5) * k, Vector2(6, 5) * k), Color(0.95, 0.62, 0.2))
			ci.draw_rect(Rect2(p + Vector2(-1, -4) * k, Vector2(2, 2) * k), w)
			ci.draw_rect(Rect2(p + Vector2(-7, 0) * k, Vector2(14, 3) * k), w)
			ci.draw_circle(p + Vector2(-4, 5) * k, 1.8 * k, w)
			ci.draw_circle(p + Vector2(4, 5) * k, 1.8 * k, w)
		"star":
			var pts := PackedVector2Array()
			for i in range(10):
				var rr: float = (7.0 if i % 2 == 0 else 3.0) * k
				pts.append(p + Vector2(0, -rr).rotated(TAU * i / 10.0))
			ci.draw_colored_polygon(pts, w)
		_:
			ci.draw_circle(p, 3.0 * k, w)
