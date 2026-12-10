extends Node2D
@warning_ignore_start("integer_division") # chia nguyên có chủ ý (ô lưới, nhịp, frame…)

## NHÀ BÊN CẠNH & VƯỜN RAU (căn nhà bên cạnh cũng là của nhà mình): cảnh đi bộ vẽ tay NhaKeBen_VuonRau.aseprite
## (912×592, dựng bởi tools/art/build_neighbor_house.py → neighbor_house_data.gd + game/art/home/neighbor/).
## Trái: trong nhà (giường, tủ áo, ti vi, bếp gas, tủ lạnh, bàn ăn, bàn thờ ông Địa, cửa chính có bậc thềm). Giữa: hiên
## lợp ngói có VÕNG giữa hai cột + dây phơi đồ. Phải: vườn rào tre – 3 luống × 7 ô đất (= FarmState 3×7), giàn bầu,
## giếng nước, lu tưới, cuốc, bù nhìn, sọt bán rau, cổng tre phía dưới.
##
## TRỒNG RAU (kiểu Stardew): đi tới ô đất, quay mặt vô ô, [E] làm việc kế tiếp: cuốc đất → gieo hạt ([K] đổi loại hạt
## đang cầm) → tưới (mỗi ngày) → rau lớn theo ngày (FarmState.new_day khi ngủ) → chín thì [E] hái (hàng vô kho
## TradeState, như vườn cũ). Bình tưới cạn: [E] ở giếng / lu tưới / lu nước ngoài hiên để múc đầy. Ô đất vẽ đúng trạng thái:
## đất cứng có cỏ dại (chưa cuốc), đất xới khô / ướt (đã tưới), cây theo giai đoạn 0–4 (CayTrong_GiaiDoan.aseprite).
## Mỗi động tác tốn giờ thật (FarmState.ACTION_MINUTES → GameState.spend_time); quá 23:00 thì tự rời (main lo ngủ).
## VÕNG: [E] trong vùng võng → nằm võng ngay trong cảnh (người nằm trong võng, võng đong đưa); giờ trôi theo
## HammockGame.advance (giữ [E] cho qua giờ lẹ tới ×30, tự dậy lúc 22:50); [Esc]/[W/A/S/D] dậy.
## GIƯỜNG: [E] → ngủ tới sáng (trả {"sleep": true} – story_v6 gọi main._sleep_until_morning như nhà chính).
## SỌT BÁN RAU: bán hết rau trong kho cho thương lái ghé ngang (SALE_FACTOR × giá chợ hôm nay – PLACEHOLDER).
## Đi bằng W/A/S/D (WorldPlayer ×4/3 như nhà chính), [Esc] / cửa chính / cổng vườn về xóm. Camera: lăn chuột hoặc - / =
## (không bao giờ ra ngoài vùng có nét vẽ). Ánh sáng theo giờ (đèn ấm ban đêm). Mái hiên, dây phơi, giàn bầu, lá chuối
## làm trong khi người chơi đứng dưới.
##
## HỢP ĐỒNG (story_v6.gd):  const NeighborScene := preload("res://game/home/neighbor_scene.gd")
##   var r: Dictionary = await NeighborScene.run(main)   # main có world, dialog, clock_hud, _fade_to (null được – test)
##   → {"sleep": bool, "day_over": bool, "actions": int, "harvested": {id: số}, "hammock_minutes": int, "sold": int (đ)}
##   Cảnh tự ẩn/hiện world, đổi đồng hồ góc phải sang cảnh, âm thanh môi trường, và tự giải phóng khi xong.
## Test: teleport(pos, facing), target_plot(), act_on_plot(i), interact(id), lie_in_hammock()/get_up(), hold_fast,
##   plot_view(i) → {"soil": 0 khô|1 ướt|2 chưa cuốc, "stage": −1..4, "crop": id}, leave().

signal finished(result: Dictionary)

const Data := preload("res://game/home/neighbor_house_data.gd")
const FarmState := preload("res://game/sim/farm_state.gd")
const TradeState := preload("res://game/sim/trade_state.gd")
const Goods := preload("res://game/data/goods.gd")
const HammockGame := preload("res://game/home/hammock_game.gd")
const Audio := preload("res://game/audio/audio_director.gd")
const DayNight := preload("res://game/world/day_night.gd")
const SCRIPT_PATH: String = "res://game/home/neighbor_scene.gd"
const CROPS_ART: String = Data.ART + "crops/"
const TOOL_ART: String = "res://game/art/minigames/garden/"

const MAP_SIZE: Vector2i = Data.SIZE
## Người chơi phóng ×4/3 như nhà chính (bóng người mẫu 06_Guide cao 57 px = art nhân vật ~43 px × 4/3).
const PLAYER_SCALE: float = 4.0 / 3.0
## Vô bằng cổng vườn (đứng ngay trong cổng, nhìn lên vườn).
const SPAWN: Vector2 = Vector2(749, 548)
const SLICE_H: int = 4
const ZOOM_STEPS: Array[float] = [2.0, 2.5, 3.0, 3.5, 4.0]
const DEFAULT_ZOOM_INDEX: int = 1
static var zoom_index: int = DEFAULT_ZOOM_INDEX
const TINT_DAY: Color = Color(1.0, 0.98, 0.94)
const TINT_NIGHT: Color = Color(0.4, 0.38, 0.55)
const FOCUS_ALPHA: float = 0.45
## Gốc cây (y-sort) so với mép trên ô đất: chân cây vẽ tay nằm ở hàng 42 của ô 32×48 (ô đất = 16..48).
const PLANT_BASE: int = 26
## Lùi vùng tương tác (07_Interact) ra mỗi phía (px) – đứng sát mép vùng vẫn bấm được.
const ZONE_GROW: int = 6
## Bán ở sọt cho thương lái ghé ngang: rẻ hơn giá chợ (khỏi đi chợ). PLACEHOLDER.
const SALE_FACTOR: float = 0.8
const SALE_MINUTES: int = 5
const REFILL_MINUTES: int = 2
## Thời gian một động tác (giây – người đứng yên, dụng cụ vung lên).
const ACT_TIME: float = 0.35
const ACTION_NAMES: Dictionary = {&"till": "Cuốc đất", &"plant": "Gieo hạt", &"water": "Tưới", &"harvest": "Hái"}
const TOOL_TEX: Dictionary = {&"till": "hoe.png", &"plant": "seed_bag.png", &"water": "can.png", &"harvest": "basket.png",
	&"refill": "can.png"}

## Võng (layer vong_luoi_nhieu_mau): người nằm giữa võng (tâm thân, toạ độ trong ảnh võng); các hàng từ FRONT_Y trở xuống
## vẽ đè lên người (người lún trong lòng võng).
const HAMMOCK_LAYER: String = "vong_luoi_nhieu_mau"
const HAMMOCK_BODY: Vector2 = Vector2(56, 6)
const HAMMOCK_FRONT_Y: int = 11
## Chỗ đứng dậy (trước võng, nhìn xuống).
const HAMMOCK_EXIT: Vector2 = Vector2(503, 305)

## Điểm tương tác cố định (ngoài các vùng vẽ trong 07_Interact): id, label, pos (chỗ đứng), radius.
const SPOTS: Array[Dictionary] = [
	{"id": &"bed", "label": "Giường – đi ngủ (lưu game)", "pos": Vector2(150, 228), "radius": 18.0},
	{"id": &"tv", "label": "Ti vi", "pos": Vector2(243, 190), "radius": 14.0},
	{"id": &"stove", "label": "Bếp gas", "pos": Vector2(344, 194), "radius": 16.0},
	{"id": &"fridge", "label": "Tủ lạnh", "pos": Vector2(400, 194), "radius": 12.0},
	{"id": &"altar", "label": "Bàn thờ ông Địa – Thần Tài", "pos": Vector2(98, 334), "radius": 16.0},
	{"id": &"scarecrow", "label": "Bù nhìn nón lá", "pos": Vector2(832, 366), "radius": 14.0},
]
## Đèn (chỉ sáng về tối): [pos, bán kính, năng lượng, màu, luôn sáng nhẹ].
const LIGHTS: Array = [
	[Vector2(232, 236), 190.0, 0.7, Color(1.0, 0.82, 0.55), false],   # đèn trần trong nhà
	[Vector2(340, 150), 90.0, 0.6, Color(1.0, 0.9, 0.7), false],      # bếp
	[Vector2(64, 318), 46.0, 0.7, Color(1.0, 0.4, 0.25), true],       # đèn đỏ bàn thờ ông Địa
	[Vector2(243, 140), 50.0, 0.45, Color(0.6, 0.8, 1.0), false],     # ánh ti vi
	[Vector2(505, 190), 130.0, 0.7, Color(1.0, 0.85, 0.55), false],   # bóng đèn hiên
	[Vector2(740, 330), 240.0, 0.22, Color(0.75, 0.8, 1.0), false],   # trăng trên vườn
]


## Sprite có lát cắt y-sort (đồ cao) – xem _sliced (cùng cách nhà chính home_scene.gd).
## Võng: dải dọc STRIP px (lệch y theo nhịp đong đưa – võng đưa ra/vô theo chiều nhìn), người nằm giữa, mép trước võng.
class HammockRig extends Node2D:
	const STRIP: int = 2
	var _back: Array[Sprite2D] = []
	var _front: Array[Sprite2D] = []
	var _w: float = 0.0
	var body: Sprite2D
	var amp: float = 0.0
	var phase: float = 0.0

	func setup(tex: Texture2D, top_left: Vector2, size: Vector2, sort_y: float, body_tex: Texture2D, body_center: Vector2,
			front_y: int, scale_k: float) -> void:
		name = "Hammock"
		position = Vector2(0, sort_y)
		_w = size.x
		var local_tl: Vector2 = top_left - position
		var x: int = 0
		while x < int(size.x):
			var w: int = mini(STRIP, int(size.x) - x)
			var b := Sprite2D.new()
			b.texture = tex
			b.centered = false
			b.region_enabled = true
			b.region_rect = Rect2(x, 0, w, size.y)
			b.position = local_tl + Vector2(x, 0)
			b.set_meta("u", (float(x) + w * 0.5) / size.x)
			b.set_meta("base", b.position)
			add_child(b)
			_back.append(b)
			x += w
		body = Sprite2D.new()
		body.name = "LyingBody"
		body.texture = body_tex
		body.region_enabled = true
		body.region_rect = Rect2(0, 0, WorldPlayer.FRAME_SIZE, WorldPlayer.FRAME_SIZE)   # idle nhìn thẳng = nằm ngửa
		body.rotation = -PI * 0.5                                                          # đầu bên trái (cột trái)
		body.scale = Vector2(scale_k, scale_k)
		# tâm thân trong khung (31, 37) lệch (−1, +5) so với tâm khung → xoay −90° thành (+5, +1) × scale
		body.position = local_tl + body_center - Vector2(5, 1) * scale_k
		body.set_meta("base", body.position)
		body.visible = false
		add_child(body)
		x = 0
		while x < int(size.x):
			var w2: int = mini(STRIP, int(size.x) - x)
			var f := Sprite2D.new()
			f.texture = tex
			f.centered = false
			f.region_enabled = true
			f.region_rect = Rect2(x, front_y, w2, size.y - front_y)
			f.position = local_tl + Vector2(x, front_y)
			f.set_meta("u", (float(x) + w2 * 0.5) / size.x)
			f.set_meta("base", f.position)
			f.visible = false
			add_child(f)
			_front.append(f)
			x += w2

	func set_lying(on: bool) -> void:
		body.visible = on
		for f in _front:
			f.visible = on

	func lying() -> bool:
		return body.visible

	## Độ lệch y (px nguyên) của võng ở vị trí u (0 = đầu cột, 0,5 = giữa).
	func offset_at(u: float) -> float:
		return roundf(amp * sin(phase) * sin(PI * u))

	func apply() -> void:
		for s in _back + _front:
			s.position = Vector2(s.get_meta("base")) + Vector2(0, offset_at(float(s.get_meta("u"))))
		body.position = Vector2(body.get_meta("base")) + Vector2(0, offset_at(0.5))


## Hạt bụi/nước/lá bay ra khi làm (vẽ ô vuông pixel).
class FxLayer extends Node2D:
	var parts: Array = []      # [pos, vel, life, max_life, color, size]

	func burst(at: Vector2, color: Color, n: int, speed: float, up: float, life: float, rng: RandomNumberGenerator) -> void:
		for i in range(n):
			var ang: float = rng.randf_range(PI * 1.05, PI * 1.95)
			var v := Vector2(cos(ang), sin(ang)) * rng.randf_range(speed * 0.4, speed) + Vector2(0, -up * rng.randf())
			parts.append([at + Vector2(rng.randf_range(-6, 6), rng.randf_range(-3, 3)), v, life, life, color,
				1.0 if rng.randf() < 0.6 else 2.0])

	func _process(delta: float) -> void:
		if parts.is_empty():
			return
		var keep: Array = []
		for p in parts:
			p[2] = float(p[2]) - delta
			if float(p[2]) <= 0.0:
				continue
			p[1] = Vector2(p[1]) + Vector2(0, 220.0) * delta
			p[0] = Vector2(p[0]) + Vector2(p[1]) * delta
			keep.append(p)
		parts = keep
		queue_redraw()

	func _draw() -> void:
		for p in parts:
			var c: Color = p[4]
			c.a = clampf(float(p[2]) / float(p[3]) * 1.5, 0.0, 1.0)
			var s: float = float(p[5])
			draw_rect(Rect2(Vector2(p[0]).round(), Vector2(s, s)), c)


static var _solid: PackedByteArray = PackedByteArray()
## Loại hạt đang cầm (chỉ số trong TradeState.seeds_owned()) – giữ giữa các lần vô vườn.
static var _seed_index: int = 0

var main: Node
var dialog: DialogBox
var player: WorldPlayer
var busy: bool = false
## Test: giữ "phím cho qua giờ" khi nằm võng (thay cho giữ E thật).
var hold_fast: bool = false

var _actors: Node2D
var _plots_root: Node2D
var _soil: Array[Sprite2D] = []
var _weeds: Array[Sprite2D] = []
var _crops: Array[Sprite2D] = []
var _crop_view: Array[Dictionary] = []
var _above: Array = []
var _interactables: Array[Dictionary] = []
var _nearby: Dictionary = {}
var _target: int = -1
var _camera: Camera2D
var _modulate: CanvasModulate
var _lights: Array = []
var _light_tex: Texture2D
var _ui: CanvasLayer
var _prompt: Label
var _status: Label
var _prompt_art: Control
var _toast: Label
var _toast_t: float = 0.0
var _highlight: Node2D
var _fx: FxLayer
var _tool: Sprite2D
var _hammock: HammockRig
var _lying: bool = false
var _hammock_state: Dictionary = {}
var _act_t: float = 0.0
var _act_dir: Vector2 = Vector2.UP
var _time: float = 0.0
var _done: bool = false
var _result: Dictionary = {}
var _own_dialog: bool = false
var _prev_clock_world: Node
var _rng := RandomNumberGenerator.new()
var _plot_sig: String = ""
var _actions: int = 0
var _harvested: Dictionary = {}
var _hammock_minutes: int = 0
var _sold: int = 0


# =================================================================== API tĩnh

## Vô nhà bên cạnh từ main / story_v6: ẩn world, chạy cảnh, chờ người chơi ra/ngủ, hiện lại world. Xem HỢP ĐỒNG.
static func run(p_main: Node) -> Dictionary:
	var script: GDScript = load(SCRIPT_PATH)
	var scene: Node2D = script.new()
	scene.set("main", p_main)
	p_main.add_child(scene)
	var result: Dictionary = await scene.call("_session")
	return result


static func _load_collision() -> void:
	if _solid.size() == MAP_SIZE.x * MAP_SIZE.y:
		return
	var tex: Texture2D = load(Data.ART + "collision.png")
	var img: Image = tex.get_image() if tex != null else null
	if img == null:
		push_error("neighbor: thiếu collision.png – chạy tools/art/build_neighbor_house.py")
		_solid = PackedByteArray()
		_solid.resize(MAP_SIZE.x * MAP_SIZE.y)
		return
	if img.is_compressed():
		img.decompress()
	img.convert(Image.FORMAT_L8)
	_solid = img.get_data()


## Đỉnh "chân đế" của đồ vật trên lưới va chạm (trung vị các cột đặc ngay trên gốc y-sort) – như home_scene.gd.
static func _footprint_top(e: Dictionary) -> int:
	var sort: int = int(e["sort"])
	if sort == Data.FLOOR_SORT or _solid.size() != MAP_SIZE.x * MAP_SIZE.y:
		return sort
	var x0: int = int(e["pos"].x)
	var x1: int = x0 + int(e["size"].x)
	var tops: Array[int] = []
	for x in range(maxi(x0, 0), mini(x1, MAP_SIZE.x)):
		var y: int = mini(sort - 1, MAP_SIZE.y - 1)
		if _solid[y * MAP_SIZE.x + x] == 0:
			continue
		while y > 0 and _solid[(y - 1) * MAP_SIZE.x + x] != 0:
			y -= 1
		tops.append(y)
	if tops.size() < 3:
		return sort
	tops.sort()
	return tops[tops.size() / 2]


## Đồ cao/dài (tủ áo, kệ ti vi, giường, rào tre dọc, giàn bầu…) cắt lát ngang SLICE_H px, mỗi lát gốc y-sort = đáy lát
## kẹp trong [đỉnh chân đế, gốc y-sort] – đứng cạnh vật thì thân trên vật không đè lên vai (như home_scene.gd).
static func _sliced(e: Dictionary, sprite: Sprite2D, top: int) -> Node2D:
	var node := Node2D.new()
	node.name = String(e["name"])
	node.y_sort_enabled = true
	var sort: int = int(e["sort"])
	var pos: Vector2 = e["pos"]
	var size: Vector2 = e["size"]
	var y: int = int(pos.y)
	var end: int = int(pos.y + size.y)
	var k: int = 0
	while y < end:
		var bottom: int = mini(y + SLICE_H, end)
		var s_sort: int = clampi(bottom, top, sort)
		while bottom < end and clampi(mini(bottom + SLICE_H, end), top, sort) == s_sort:
			bottom = mini(bottom + SLICE_H, end)
		var holder := Node2D.new()
		holder.position = Vector2(0, s_sort)
		var s: Sprite2D = sprite if k == 0 else Sprite2D.new()
		s.texture = sprite.texture
		s.centered = false
		s.region_enabled = true
		s.region_rect = Rect2(0, y - pos.y, size.x, bottom - y)
		s.position = Vector2(pos.x, y - s_sort)
		holder.add_child(s)
		node.add_child(holder)
		y = bottom
		k += 1
	return node


static func _make_sprite(e: Dictionary) -> Sprite2D:
	var s := Sprite2D.new()
	s.name = "s_" + String(e["name"])
	s.texture = load(Data.ART + String(e["tex"]))
	s.centered = false
	s.position = e["pos"]
	return s


# =================================================================== dựng cảnh

func _ready() -> void:
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_rng.randomize()
	_load_collision()
	if main != null:
		dialog = main.get("dialog") as DialogBox
	if dialog == null:
		dialog = DialogBox.new()
		add_child(dialog)
		_own_dialog = true
	_build_static()
	player = WorldPlayer.new()
	player.world = self
	player.position = SPAWN
	player.facing = Vector2i(0, -1)
	player.scale = Vector2(PLAYER_SCALE, PLAYER_SCALE)
	_actors.add_child(player)
	_tool = Sprite2D.new()
	_tool.name = "Tool"
	_tool.z_index = 6
	_tool.visible = false
	add_child(_tool)
	_fx = FxLayer.new()
	_fx.name = "Fx"
	_fx.z_index = 6
	add_child(_fx)
	_camera = Camera2D.new()
	_camera.zoom = Vector2.ONE * _zoom_for(zoom_index)
	_camera.limit_left = Data.CONTENT.position.x
	_camera.limit_top = Data.CONTENT.position.y
	_camera.limit_right = Data.CONTENT.end.x
	_camera.limit_bottom = Data.CONTENT.end.y
	_camera.position_smoothing_enabled = true
	_camera.position_smoothing_speed = 8.0
	add_child(_camera)
	_follow_camera()
	_build_lights()
	_build_ui()
	_build_interactables()
	refresh_plots()
	_camera.make_current()
	_camera.reset_smoothing()


## Nền + ô đất + vật sát nền + "Actors" (y-sort: đồ vật, cây, võng, người chơi) + "Above".
func _build_static() -> void:
	var ground := Sprite2D.new()
	ground.name = "Ground"
	ground.texture = load(Data.ART + "ground.png")
	ground.centered = false
	add_child(ground)
	_plots_root = Node2D.new()
	_plots_root.name = "Plots"
	add_child(_plots_root)
	var soil_tex: Texture2D = load(CROPS_ART + "soil.png")
	var weed_tex: Texture2D = load(CROPS_ART + "weeds.png")
	for i in range(Data.PLOTS.size()):
		var r: Rect2i = Data.PLOTS[i]
		var s := Sprite2D.new()
		s.name = "soil_%d" % i
		s.texture = soil_tex
		s.centered = false
		s.region_enabled = true
		s.position = Vector2(r.position)
		_plots_root.add_child(s)
		_soil.append(s)
		var w := Sprite2D.new()
		w.name = "weeds_%d" % i
		w.texture = weed_tex
		w.centered = false
		w.region_enabled = true
		w.region_rect = Rect2((i * 5 + 2) % Data.WEED_VARIANTS * 32, 0, 32, 32)
		w.position = Vector2(r.position)
		_plots_root.add_child(w)
		_weeds.append(w)
	_highlight = Node2D.new()
	_highlight.name = "Highlight"
	_highlight.draw.connect(_draw_highlight)
	add_child(_highlight)
	var floor_props := Node2D.new()
	floor_props.name = "FloorProps"
	add_child(floor_props)
	_actors = Node2D.new()
	_actors.name = "Actors"
	_actors.y_sort_enabled = true
	add_child(_actors)
	var body_tex: Texture2D = WorldPlayer.SHEET
	for e in Data.OBJECTS:
		var sprite: Sprite2D = _make_sprite(e)
		var sort: int = int(e["sort"])
		if sort == Data.FLOOR_SORT:
			floor_props.add_child(sprite)
			continue
		if String(e["name"]) == HAMMOCK_LAYER:
			_hammock = HammockRig.new()
			_hammock.setup(sprite.texture, e["pos"], e["size"], float(sort), body_tex, HAMMOCK_BODY, HAMMOCK_FRONT_Y,
				PLAYER_SCALE)
			_actors.add_child(_hammock)
			sprite.free()
			continue
		var top: int = _footprint_top(e)
		if top < sort - SLICE_H:
			_actors.add_child(_sliced(e, sprite, top))
		else:
			var node := Node2D.new()
			node.name = String(e["name"])
			node.position = Vector2(0.0, float(sort))
			sprite.position.y -= float(sort)
			node.add_child(sprite)
			_actors.add_child(node)
	var crop_tex: Texture2D = load(CROPS_ART + "crops.png")
	for i in range(Data.PLOTS.size()):
		var r2: Rect2i = Data.PLOTS[i]
		var holder := Node2D.new()
		holder.name = "crop_%d" % i
		holder.position = Vector2(r2.position.x, r2.position.y + PLANT_BASE)
		var c := Sprite2D.new()
		c.texture = crop_tex
		c.centered = false
		c.region_enabled = true
		c.position = Vector2(0, -PLANT_BASE - (Data.CROP_CELL.y - 32))
		c.visible = false
		holder.add_child(c)
		_actors.add_child(holder)
		_crops.append(c)
		_crop_view.append({"soil": -1, "stage": -1, "crop": &""})
	var above := Node2D.new()
	above.name = "Above"
	above.z_index = 10
	add_child(above)
	for e in Data.ABOVE:
		var s2: Sprite2D = _make_sprite(e)
		above.add_child(s2)
		var img: Image = (s2.texture as Texture2D).get_image()
		if img != null and img.is_compressed():
			img = null
		_above.append([s2, img, Rect2(e["pos"], e["size"])])


func _follow_camera() -> void:
	_camera.position = player.position + Vector2(0, -24)


## Vẽ lại ô đất + cây theo FarmState (gọi sau mỗi động tác; mỗi vài frame tự so chữ ký để bắt thay đổi bên ngoài).
func refresh_plots() -> void:
	_plot_sig = str(FarmState.plots)
	for i in range(_soil.size()):
		var p: Dictionary = FarmState.plot(i)
		var state: int = int(p.get("state", FarmState.UNTILLED))
		var soil: int = 2
		if state != FarmState.UNTILLED:
			soil = 1 if bool(p.get("watered", false)) else 0
		var variant: int = (i * 3 + i / Data.PLOT_COLS) % Data.SOIL_VARIANTS
		_soil[i].region_rect = Rect2(soil * 32, variant * 32, 32, 32)
		_weeds[i].visible = soil == 2
		var st: int = FarmState.stage(i)
		var crop_id: StringName = StringName(p.get("crop", &"")) if st >= 0 else &""
		var row: int = int(Data.CROP_ROW.get(crop_id, -1))
		if st < 0 or row < 0:
			_crops[i].visible = false
			st = -1
		else:
			_crops[i].visible = true
			_crops[i].region_rect = Rect2(st * Data.CROP_CELL.x, row * Data.CROP_CELL.y, Data.CROP_CELL.x, Data.CROP_CELL.y)
		_crop_view[i] = {"soil": soil, "stage": st, "crop": crop_id}


## Ô đất i đang vẽ gì (test đọc): soil 0 khô / 1 ướt / 2 chưa cuốc, stage −1 (không cây) … 4 (chín), crop id.
func plot_view(i: int) -> Dictionary:
	return _crop_view[i] if i >= 0 and i < _crop_view.size() else {}


## Sprite cây của ô i (test đọc region_rect / visible).
func crop_sprite(i: int) -> Sprite2D:
	return _crops[i] if i >= 0 and i < _crops.size() else null


func _build_interactables() -> void:
	_interactables.clear()
	for it in SPOTS:
		_interactables.append(it.duplicate())
	for r in Data.HAMMOCK_ZONES:
		_interactables.append({"id": &"hammock", "label": "Nằm võng (cho qua giờ)", "rect": r})
	for r in Data.SALE_ZONES:
		_interactables.append({"id": &"sale", "label": "Sọt bán rau – bán cho thương lái", "rect": r})
	for r in Data.WATER_ZONES:
		_interactables.append({"id": &"water", "label": "Múc nước vô bình tưới", "rect": r})
	for r in Data.EXIT_ZONES:
		var gate: bool = r.position.x > 400
		_interactables.append({"id": &"gate" if gate else &"door", "label": "Ra cổng vườn (về xóm)" if gate else "Ra cửa (về xóm)",
			"rect": r})


func _build_lights() -> void:
	_modulate = CanvasModulate.new()
	add_child(_modulate)
	var gradient := Gradient.new()
	gradient.set_color(0, Color(1, 1, 1, 1))
	gradient.set_color(1, Color(1, 1, 1, 0))
	gradient.add_point(0.45, Color(1, 1, 1, 0.55))
	var tex := GradientTexture2D.new()
	tex.gradient = gradient
	tex.fill = GradientTexture2D.FILL_RADIAL
	tex.fill_from = Vector2(0.5, 0.5)
	tex.fill_to = Vector2(1.0, 0.5)
	tex.width = 128
	tex.height = 128
	_light_tex = tex
	for l in LIGHTS:
		var light := PointLight2D.new()
		light.texture = _light_tex
		light.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
		light.texture_scale = float(l[1]) / 64.0
		light.color = l[3]
		light.position = l[0]
		add_child(light)
		_lights.append([light, float(l[2]), bool(l[4])])


func _build_ui() -> void:
	_ui = CanvasLayer.new()
	_ui.layer = 10
	add_child(_ui)
	var panel: PanelContainer = UISkin.status_panel()
	panel.position = Vector2(10, 10)
	_ui.add_child(panel)
	_status = UISkin.label("", UISkin.FS_BODY, UISkin.CREAM, false, 4)
	panel.add_child(_status)
	_status.resized.connect(func() -> void: panel.reset_size())
	_prompt = _label(UISkin.FS_BODY, UISkin.INK)
	_prompt.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0))
	_prompt.self_modulate = Color(1, 1, 1, 0)
	_prompt.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	_prompt.offset_top = -250.0
	_prompt.offset_left = -400.0
	_prompt.offset_right = 400.0
	_prompt.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	var art := Control.new()
	art.set_anchors_preset(Control.PRESET_FULL_RECT)
	art.mouse_filter = Control.MOUSE_FILTER_IGNORE
	art.draw.connect(func() -> void:
		if _prompt.text == "":
			return
		var ps: Vector2 = UISkin.prompt_size(_prompt.text)
		UISkin.draw_prompt(art, Vector2(roundf((art.size.x - ps.x) * 0.5), 0.0), _prompt.text))
	_prompt.add_child(art)
	_prompt_art = art
	_toast = _label(UISkin.FS_BODY, UISkin.CREAM)
	UISkin.label_shadow(_toast, 4)
	_toast.set_anchors_preset(Control.PRESET_CENTER_TOP)
	_toast.offset_top = 70.0
	_toast.offset_left = -420.0
	_toast.offset_right = 420.0
	_toast.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_toast.visible = false
	var help := Control.new()
	help.set_anchors_preset(Control.PRESET_FULL_RECT)
	help.mouse_filter = Control.MOUSE_FILTER_IGNORE
	help.draw.connect(func() -> void:
		var pairs: Array = [["E", "Giữ: cho qua giờ"], ["Esc", "Dậy"]] if _lying else \
			[["WASD", "Đi"], ["E", "Làm / tương tác"], ["K", "Đổi hạt"], ["Esc", "Về xóm"]]
		UISkin.draw_key_hints(help, help.size - Vector2(10, 8), pairs))
	help.resized.connect(help.queue_redraw)
	help.name = "KeyHints"
	UISkin.pixel(help)
	_ui.add_child(help)


func _label(font_size: int, color: Color) -> Label:
	var label := Label.new()
	label.add_theme_font_override("font", DialogBox.make_font(false))
	label.add_theme_font_size_override("font_size", font_size)
	label.add_theme_color_override("font_color", color)
	UISkin.label_shadow(label, 4)
	UISkin.pixel(label)
	_ui.add_child(label)
	return label


## Dòng báo ngắn giữa trên màn hình (tự tắt sau ~2 giây).
func toast(text: String) -> void:
	_toast.text = text
	_toast.visible = true
	_toast.modulate.a = 1.0
	_toast_t = 2.2


func last_toast() -> String:
	return _toast.text


# =================================================================== phiên (vào → ra)

func _fade(alpha: float, seconds: float) -> void:
	if main != null and main.has_method("_fade_to"):
		await main.call("_fade_to", alpha, seconds)


func _session() -> Dictionary:
	var world: Node = main.get("world") if main != null else null
	var hud: Node = main.get("clock_hud") if main != null else null
	await _fade(1.0, 0.3)
	if world != null and is_instance_valid(world):
		world.call("set_active", false)
	_camera.make_current()
	_camera.reset_smoothing()
	if hud != null:
		_prev_clock_world = hud.get("world")
		hud.set("world", self)
	Audio.sfx(&"step_dirt", -6.0)
	_apply_ambience()
	await _fade(0.0, 0.3)
	# rời cảnh ngay trong lúc còn mờ vào (test / bấm lẹ) thì tín hiệu đã phát rồi – lấy kết quả đã lưu
	var result: Dictionary = _result if _done else await finished
	if not bool(result.get("sleep", false)) or main == null:
		await _fade(1.0, 0.3)
	if hud != null:
		hud.set("world", _prev_clock_world if _prev_clock_world != null else world)
	if world != null and is_instance_valid(world):
		world.call("set_active", true)
		var wp: Variant = world.get("player")
		if wp is WorldPlayer:
			(wp as WorldPlayer).can_move = false   # main bật lại sau khi xong lượt tương tác
	visible = false
	_ui.visible = false
	if not bool(result.get("sleep", false)):
		await _fade(0.0, 0.3)
	queue_free()
	return result


func _apply_ambience() -> void:
	var night: float = DayNight.night_factor(GameState.minutes)
	Audio.ambience({&"birds": lerpf(0.4, 0.0, night), &"leaves": 0.35, &"crickets": lerpf(0.0, 0.5, night), &"village": 0.1})


## Kết thúc phiên: sleep = ngủ ở giường (story_v6 gọi main._sleep_until_morning), day_over = quá 23:00.
func leave(sleep: bool = false, day_over: bool = false) -> void:
	if _done:
		return
	if _lying:
		_end_lying()
	_done = true
	busy = true
	player.can_move = false
	_result = {"sleep": sleep, "day_over": day_over, "actions": _actions, "harvested": _harvested.duplicate(),
		"hammock_minutes": _hammock_minutes, "sold": _sold}
	finished.emit(_result)


# =================================================================== mỗi frame

func _process(delta: float) -> void:
	_time += delta
	_update_light()
	_update_zoom(delta)
	_follow_camera()
	_update_above(player.position)
	if _toast_t > 0.0:
		_toast_t -= delta
		_toast.modulate.a = clampf(_toast_t / 0.4, 0.0, 1.0)
		_toast.visible = _toast_t > 0.0
	if Engine.get_process_frames() % 10 == 0 and str(FarmState.plots) != _plot_sig:
		refresh_plots()
	_update_tool(delta)
	_update_hammock(delta)
	_update_status()
	_nearby = {}
	_target = -1
	if not busy and not _lying and player.can_move and _act_t <= 0.0:
		# quay mặt vô ô đất thì ưu tiên ô đất (vùng giếng/lu sát luống dưới); không thì điểm tương tác, rồi ô dưới chân
		_target = plot_at(player.position + Vector2(0, -3) + _facing_vec() * 12.0)
		if _target < 0:
			_nearby = nearest_interactable(player.position)
			if _nearby.is_empty():
				_target = target_plot()
	_highlight.queue_redraw()
	var text: String = _prompt_text()
	_prompt.visible = text != "" and not busy and not dialog.is_open()
	if _prompt.visible and _prompt.text != text:
		_prompt.text = text
		_prompt_art.queue_redraw()


func _update_status() -> void:
	if _lying:
		var mult: int = int(roundf(float(_hammock_state.get("speed", 1.0))))
		_status.text = "%s · %s – nằm võng\n%s" % [GameState.weekday_name(), GameState.time_text(),
			("Tua nhanh ×%d" % mult) if mult > 1 else "▶ ×1 – giữ [E] cho qua giờ lẹ"]
		return
	var seed_id: StringName = seed_in_hand()
	var seed_txt: String = "%s ×%d" % [Goods.display_name(seed_id), TradeState.count(seed_id)] if seed_id != &"" else "hết hạt"
	_status.text = "%s · %s\nBình tưới %d/%d · Hạt: %s" % [GameState.player_name, GameState.money_text(GameState.money),
		FarmState.can_water, FarmState.CAN_CAPACITY, seed_txt]


func _prompt_text() -> String:
	if busy or _lying or _act_t > 0.0:
		return ""
	if not _nearby.is_empty():
		var label: String = String(_nearby["label"])
		if StringName(_nearby["id"]) == &"water":
			label += " (%d/%d)" % [FarmState.can_water, FarmState.CAN_CAPACITY]
		return "[E] " + label
	if _target < 0:
		return ""
	var what: StringName = FarmState.next_action(_target)
	if what == &"":
		var c: Dictionary = FarmState.crop_info(_target)
		var p: Dictionary = FarmState.plot(_target)
		return "%s: tưới rồi, còn %d ngày nữa chín" % [String(c.get("name", "Rau")),
			maxi(1, int(c.get("days", 0)) - int(p.get("growth", 0)))]
	var act_name: String = String(ACTION_NAMES.get(what, ""))
	match what:
		&"plant":
			if seed_in_hand() == &"":
				return "Hết hạt giống – ra sạp hàng hoá ngoài chợ mua"
			act_name += " " + Goods.display_name(Goods.crop_of_seed(seed_in_hand())).to_lower() + " · [K] đổi hạt"
		&"water":
			if FarmState.can_water <= 0:
				return "Bình tưới cạn – ra giếng hoặc lu nước múc"
			act_name += " (bình %d/%d)" % [FarmState.can_water, FarmState.CAN_CAPACITY]
		&"harvest":
			act_name += " " + String(FarmState.crop_info(_target).get("name", "rau")).to_lower()
	return "[E] %s · %d phút" % [act_name, int(FarmState.ACTION_MINUTES.get(what, 0))]


## Người chơi đứng dưới lớp trên (mái hiên, dây phơi, giàn bầu, lá chuối): làm trong lớp đó (3 điểm trên thân).
func _update_above(foot: Vector2) -> void:
	var points: Array[Vector2] = [foot + Vector2(0, -8), foot + Vector2(0, -26), foot + Vector2(0, -44)]
	for entry in _above:
		var s: Sprite2D = entry[0]
		var img: Image = entry[1]
		var rect: Rect2 = entry[2]
		var under: bool = false
		for p in points:
			if not rect.has_point(p):
				continue
			if img == null:
				under = true
				break
			if img.get_pixelv(Vector2i(p - rect.position)).a > 0.05:
				under = true
				break
		s.self_modulate.a = FOCUS_ALPHA if under and player.visible else 1.0


func above_alpha(layer_name: String) -> float:
	for entry in _above:
		if (entry[0] as Sprite2D).name == "s_" + layer_name:
			return (entry[0] as Sprite2D).self_modulate.a
	return -1.0


func _update_light() -> void:
	var night: float = DayNight.night_factor(GameState.minutes)
	_modulate.color = TINT_DAY.lerp(TINT_NIGHT, night)
	for entry in _lights:
		var l: PointLight2D = entry[0]
		var e: float = float(entry[1]) * (maxf(night, 0.35) if bool(entry[2]) else night)
		l.energy = e
		l.visible = e > 0.01


## Khung chọn ô đất (bốn góc chữ L nhấp nháy, kiểu Stardew) + rau chín lấp lánh.
func _draw_highlight() -> void:
	if _target >= 0:
		var r := Rect2(Data.PLOTS[_target])
		var a: float = 0.65 + 0.3 * sin(_time * 6.0)
		var col := Color(1.0, 0.95, 0.5, a)
		for corner in [Vector2(0, 0), Vector2(1, 0), Vector2(0, 1), Vector2(1, 1)]:
			var cx: float = r.position.x if corner.x == 0.0 else r.end.x - 5.0
			var cy: float = r.position.y if corner.y == 0.0 else r.end.y - 1.0
			_highlight.draw_rect(Rect2(Vector2(cx, cy), Vector2(5, 1)), col)
			var vx: float = r.position.x if corner.x == 0.0 else r.end.x - 1.0
			var vy: float = r.position.y if corner.y == 0.0 else r.end.y - 5.0
			_highlight.draw_rect(Rect2(Vector2(vx, vy), Vector2(1, 5)), col)
	for k in range(mini(Data.PLOTS.size(), FarmState.plots.size())):
		if FarmState.is_ripe(k) and int(_time * 3.0 + float(k)) % 4 == 0:
			var c: Vector2 = Vector2(Data.PLOTS[k].position) + Vector2(8.0 + float((k * 7) % 16), -6.0 + float((k * 5) % 9))
			_highlight.draw_rect(Rect2(c + Vector2(-1, 0), Vector2(3, 1)), Color(1, 1, 0.85, 0.95))
			_highlight.draw_rect(Rect2(c + Vector2(0, -1), Vector2(1, 3)), Color(1, 1, 0.85, 0.95))


# =================================================================== ô đất / tương tác

## Ô đất ở điểm p (−1 nếu không có).
static func plot_at(p: Vector2) -> int:
	for i in range(Data.PLOTS.size()):
		if Rect2(Data.PLOTS[i]).has_point(p):
			return i
	return -1


func _facing_vec() -> Vector2:
	return Vector2(player.facing)


## Ô đất trước mặt người chơi (12 px theo hướng nhìn), không có thì ô dưới chân (−1 nếu không có).
func target_plot() -> int:
	var foot: Vector2 = player.position + Vector2(0, -3)
	var t: int = plot_at(foot + _facing_vec() * 12.0)
	if t < 0:
		t = plot_at(foot)
	return t


## Điểm tương tác gần nhất: điểm (pos + radius) hoặc vùng vẽ (rect, nới ZONE_GROW px). {} nếu không có.
func nearest_interactable(pos: Vector2) -> Dictionary:
	var best: Dictionary = {}
	var best_d: float = INF
	for it in _interactables:
		var d: float
		if it.has("rect"):
			var r: Rect2 = Rect2(it["rect"]).grow(ZONE_GROW)
			if not r.has_point(pos):
				continue
			d = pos.distance_to(r.get_center()) * 0.25
		else:
			d = pos.distance_to(it["pos"])
			if d > float(it["radius"]):
				continue
		if d < best_d:
			best_d = d
			best = it
	return best


func interactables() -> Array[Dictionary]:
	return _interactables


## Chỗ đứng hợp lệ để bấm id (điểm cố định → pos; vùng → tâm vùng, test tự tìm điểm đứng được gần đó).
func interact_point(id: StringName) -> Vector2:
	for it in _interactables:
		if StringName(it["id"]) == id:
			return Rect2(it["rect"]).get_center() if it.has("rect") else Vector2(it["pos"])
	return Vector2(-1, -1)


func seed_in_hand() -> StringName:
	var owned: Array[StringName] = TradeState.seeds_owned()
	if owned.is_empty():
		return &""
	return owned[posmod(_seed_index, owned.size())]


func cycle_seed() -> void:
	var owned: Array[StringName] = TradeState.seeds_owned()
	if owned.is_empty():
		toast("Hết hạt giống – ra sạp hàng hoá ngoài chợ mua nghen.")
		return
	_seed_index = posmod(_seed_index + 1, owned.size())
	Audio.sfx(&"ui_move", -8.0)
	toast("Cầm gói %s (còn %d)" % [Goods.display_name(seed_in_hand()).to_lower(), TradeState.count(seed_in_hand())])


## Đặt người chơi (test / dời chỗ).
func teleport(pos: Vector2, facing: Vector2i = Vector2i(0, -1)) -> void:
	player.position = pos
	player.face(facing)
	_follow_camera()
	_camera.reset_smoothing()


## Làm việc kế tiếp trên ô i (cuốc / gieo / tưới / hái) – như bấm E khi đứng trước ô. Trả kết quả FarmState
## ({ok, reason | minutes, …}).
func act_on_plot(i: int) -> Dictionary:
	if i < 0 or i >= Data.PLOTS.size() or _done:
		return {"ok": false, "reason": "Hổng có luống này."}
	var what: StringName = FarmState.next_action(i)
	var r: Dictionary = {"ok": false, "reason": "Rau đang lớn, tưới rồi – mai coi lại nghen."}
	match what:
		&"till":
			r = FarmState.till(i)
		&"plant":
			var seed_id: StringName = seed_in_hand()
			r = {"ok": false, "reason": "Hết hạt giống – ra sạp hàng hoá ngoài chợ mua nghen."} if seed_id == &"" \
				else FarmState.plant(i, seed_id)
		&"water":
			r = FarmState.water(i)
		&"harvest":
			r = FarmState.harvest(i)
	var center: Vector2 = Rect2(Data.PLOTS[i]).get_center()
	_face_toward(center)
	if not bool(r.get("ok", false)):
		toast(String(r.get("reason", "")))
		return r
	_actions += 1
	_play_tool(what, center)
	match what:
		&"till":
			_fx.burst(center + Vector2(0, 4), Color(0.45, 0.3, 0.18), 12, 50.0, 30.0, 0.5, _rng)
			Audio.sfx(&"step_dirt", -2.0, 0.7)
		&"plant":
			_fx.burst(center, Color(0.9, 0.8, 0.45), 7, 26.0, 20.0, 0.4, _rng)
			Audio.sfx(&"ui_confirm", -10.0, 1.3)
			toast("Gieo %s – nhớ tưới mỗi ngày nghen." % String(Goods.crop(StringName(r["crop"])).get("name", "rau")).to_lower())
		&"water":
			_fx.burst(center + Vector2(0, -2), Color(0.55, 0.8, 1.0), 14, 40.0, 10.0, 0.45, _rng)
			Audio.sfx(&"splash", -6.0, 1.2)
		&"harvest":
			var id: StringName = StringName(r["produce"])
			_harvested[id] = int(_harvested.get(id, 0)) + int(r["qty"])
			_fx.burst(center + Vector2(0, -8), Color(0.5, 0.85, 0.35), 14, 50.0, 40.0, 0.6, _rng)
			Audio.sfx(&"harvest", -4.0)
			_pop_icon(id, center + Vector2(0, -10))
			toast("+%d %s %s (kho: %d)" % [int(r["qty"]), Goods.unit(id), Goods.display_name(id).to_lower(), TradeState.count(id)])
	refresh_plots()
	_spend(int(r.get("minutes", 0)))
	return r


func _face_toward(p: Vector2) -> void:
	var d: Vector2 = p - player.position
	if d.length() < 2.0:
		return
	player.face(Vector2i(signi(int(d.x)), 0) if absf(d.x) > absf(d.y) else Vector2i(0, 1 if d.y >= 0.0 else -1))


## Dụng cụ vung lên trước mặt (cuốc, gói hạt, bình tưới, rổ) – người đứng yên ACT_TIME giây.
func _play_tool(what: StringName, at: Vector2) -> void:
	_tool.texture = load(TOOL_ART + String(TOOL_TEX.get(what, "hoe.png")))
	_tool.visible = true
	_act_t = ACT_TIME
	_act_dir = (at - player.position).normalized() if at.distance_to(player.position) > 1.0 else Vector2.UP
	player.can_move = false


func _update_tool(delta: float) -> void:
	if _act_t <= 0.0:
		return
	_act_t -= delta
	var t: float = 1.0 - clampf(_act_t / ACT_TIME, 0.0, 1.0)
	var lift: float = sin(t * PI) * 8.0
	var side: Vector2 = _act_dir * 12.0
	_tool.position = (player.position + side + Vector2(0, -22 - lift)).round()
	_tool.rotation = (-0.6 + t * 1.2) * (1.0 if _act_dir.x >= 0.0 else -1.0)
	_tool.flip_h = _act_dir.x < 0.0
	if _act_t <= 0.0:
		_tool.visible = false
		if not busy and not _done and not _lying:
			player.can_move = true


## Biểu tượng sản phẩm bay lên từ luống khi hái.
func _pop_icon(id: StringName, at: Vector2) -> void:
	var path: String = CROPS_ART + "icon_%s.png" % String(id)
	if not ResourceLoader.exists(path):
		path = Goods.icon_path(id)
	if not ResourceLoader.exists(path):
		return
	var s := Sprite2D.new()
	s.texture = load(path)
	s.position = at
	s.z_index = 7
	add_child(s)
	var tw: Tween = s.create_tween()
	tw.tween_property(s, "position", at + Vector2(0, -18), 0.8)
	tw.parallel().tween_property(s, "modulate:a", 0.0, 0.8).set_delay(0.3)
	tw.tween_callback(s.queue_free)


func _spend(minutes: int) -> void:
	if minutes <= 0:
		return
	var over: bool = GameState.spend_time(minutes)
	if over or GameState.day_over():
		toast("Khuya rồi, vô ngủ thôi!")
		leave(false, true)


# =================================================================== đầu vào

func _unhandled_input(event: InputEvent) -> void:
	if _done:
		return
	var mb := event as InputEventMouseButton
	if mb != null and mb.pressed and (mb.button_index == MOUSE_BUTTON_WHEEL_UP or mb.button_index == MOUSE_BUTTON_WHEEL_DOWN):
		step_zoom(1 if mb.button_index == MOUSE_BUTTON_WHEEL_UP else -1)
		get_viewport().set_input_as_handled()
		return
	var key := event as InputEventKey
	if key == null or not key.pressed or key.echo:
		return
	match key.physical_keycode:
		KEY_EQUAL, KEY_KP_ADD:
			step_zoom(1)
			get_viewport().set_input_as_handled()
			return
		KEY_MINUS, KEY_KP_SUBTRACT:
			step_zoom(-1)
			get_viewport().set_input_as_handled()
			return
	if dialog.is_open():
		return
	if _lying:
		if key.physical_keycode in [KEY_ESCAPE, KEY_W, KEY_A, KEY_S, KEY_D, KEY_UP, KEY_DOWN, KEY_LEFT, KEY_RIGHT]:
			get_viewport().set_input_as_handled()
			get_up()
		return
	if busy or _act_t > 0.0:
		return
	match key.physical_keycode:
		KEY_E:
			get_viewport().set_input_as_handled()
			if not _nearby.is_empty():
				interact(StringName(_nearby["id"]))
			elif _target >= 0:
				act_on_plot(_target)
		KEY_K:
			get_viewport().set_input_as_handled()
			cycle_seed()
		KEY_ESCAPE:
			get_viewport().set_input_as_handled()
			leave(false)


## Chạy một tương tác theo id (cùng đường với phím E; test gọi thẳng).
func interact(id: StringName) -> void:
	if busy or _done or _lying:
		return
	if id == &"hammock":
		lie_in_hammock()
		return
	busy = true
	player.can_move = false
	match id:
		&"door", &"gate":
			leave(false)
			return
		&"water":
			_on_water()
		&"bed":
			await _on_bed()
		&"sale":
			await _on_sale()
		&"tv":
			await _say("Ti vi đen trắng còn chạy ro ro, đang phát bản tin thời tiết: «Mai miền Tây có mưa rào rải rác».")
		&"stove":
			await _say("Bếp gas hai lò, nồi canh chua còn ấm. Nhà bên này để nấu nướng lúc làm vườn cho tiện.")
		&"fridge":
			await _say("Tủ lạnh dán đầy nam châm hình trái cây. Trong có chai nước đá với hũ mắm ruốc.")
		&"altar":
			await _say("Bàn thờ ông Địa – Thần Tài, đèn đỏ leo lét. Khấn nhỏ: «Cho rau tốt, bán đắt nghen ông.»")
		&"scarecrow":
			await _say("Bù nhìn đội nón lá, mặc áo xanh. Chim sẻ thấy vậy mà vẫn đậu trên vai nó hà.")
	if _done:
		return
	busy = false
	player.can_move = _act_t <= 0.0


func _say(text: String) -> void:
	await dialog.say([["", text]])


func _on_water() -> void:
	if FarmState.can_water >= FarmState.CAN_CAPACITY:
		toast("Bình tưới còn đầy mà!")
		return
	FarmState.refill()
	var spot: Vector2 = player.position + Vector2(0, -12)
	_play_tool(&"refill", spot)
	_fx.burst(spot, Color(0.55, 0.8, 1.0), 12, 34.0, 20.0, 0.5, _rng)
	Audio.sfx(&"splash", -4.0)
	toast("Múc đầy bình tưới (%d luống)" % FarmState.CAN_CAPACITY)
	_spend(REFILL_MINUTES)


func _on_bed() -> void:
	var pick: int = await dialog.choose("", "Ngả lưng ngủ luôn bên nhà này tới sáng mai? (bây giờ %s)" % GameState.clock_text(),
		["Ngủ (lưu game)", "Chưa buồn ngủ"],
		["Sang ngày mới: rau đã tưới lớn thêm một ngày, gà hồi Thể trạng, trứng trong lò bớt một ngày.", ""])
	if pick == 0:
		leave(true)


## Bán toàn bộ rau củ (hàng vườn) trong kho cho thương lái ghé ngang, giá = SALE_FACTOR × giá chợ hôm nay.
func _on_sale() -> void:
	var lines: PackedStringArray = []
	var total: int = 0
	var items: Array = []
	for id in Goods.ORDER:
		if Goods.kind(id) != Goods.KIND_PRODUCE or TradeState.count(id) <= 0:
			continue
		var each: int = sale_price(id)
		var n: int = TradeState.count(id)
		items.append([id, n, each])
		total += each * n
		lines.append("%d %s %s" % [n, Goods.unit(id), Goods.display_name(id).to_lower()])
	if items.is_empty():
		await _say("Sọt bán rau trống trơn. Hái rau bỏ vô sọt, thương lái ghé ngang mua liền (rẻ hơn chợ chút xíu, khỏi đi xa).")
		return
	var pick: int = await dialog.choose("Thương lái", "Rau nhà con tươi ghê! Chú lấy hết: %s – trả %s (%d%% giá chợ hôm nay)." % [
		", ".join(lines), GameState.money_text(total), int(roundf(SALE_FACTOR * 100.0))],
		["Bán hết · %s" % GameState.money_text(total), "Để mang ra chợ bán"])
	if pick != 0:
		return
	for e in items:
		TradeState.take(StringName(e[0]), int(e[1]))
	GameState.money += total
	TradeState.total_sold += total
	_sold += total
	Audio.sfx(&"coin", -3.0)
	toast("Bán rau được %s" % GameState.money_text(total))
	_spend(SALE_MINUTES)


## Giá thương lái trả mỗi đơn vị hàng id hôm nay (làm tròn 500đ).
static func sale_price(id: StringName) -> int:
	return maxi(Goods.ROUND_TO, int(roundf(float(TradeState.sell_price(id)) * SALE_FACTOR / float(Goods.ROUND_TO))) * Goods.ROUND_TO)


# =================================================================== võng

## Nằm võng (đứng trong vùng võng bấm E): người nằm trong võng, võng đong đưa, giờ trôi (HammockGame.advance).
func lie_in_hammock() -> void:
	if _lying or _done or _hammock == null:
		return
	if GameState.minutes >= HammockGame.STOP_AT:
		toast("Khuya rồi, vô ngủ thôi!")
		return
	_lying = true
	_hammock_state = {"speed": 1.0, "carry": 0.0, "spent": 0}
	player.can_move = false
	player.visible = false
	_hammock.set_lying(true)
	Audio.sfx(&"step_wood", -8.0, 0.8)
	_ui.get_node(^"KeyHints").queue_redraw()


func is_lying() -> bool:
	return _lying


func get_up() -> void:
	if not _lying:
		return
	var spent: int = int(_hammock_state.get("spent", 0))
	_end_lying()
	if spent > 0:
		toast("Nằm võng %s (tới %s)" % [HammockGame._duration_text(spent), GameState.time_text()])
	if GameState.day_over():
		leave(false, true)


func _end_lying() -> void:
	_lying = false
	_hammock_minutes += int(_hammock_state.get("spent", 0))
	_hammock.set_lying(false)
	player.position = HAMMOCK_EXIT
	player.face(Vector2i(0, 1))
	player.visible = true
	if not busy and not _done:
		player.can_move = true
	_ui.get_node(^"KeyHints").queue_redraw()


func _update_hammock(delta: float) -> void:
	if _hammock == null:
		return
	if _lying:
		var holding: bool = hold_fast or Input.is_physical_key_pressed(KEY_E) or Input.is_physical_key_pressed(KEY_J) \
			or Input.is_physical_key_pressed(KEY_SPACE)
		if dialog.is_open():
			holding = false
		var stop: bool = HammockGame.advance(_hammock_state, holding, delta)
		var speed: float = float(_hammock_state.get("speed", 1.0))
		_hammock.amp = 2.0
		_hammock.phase += delta * (1.6 + 0.04 * speed)
		if stop:
			toast("Khuya rồi, vô ngủ thôi!")
			get_up()
	else:
		_hammock.amp = 1.0
		_hammock.phase += delta * 0.9
	_hammock.apply()


## Phút đã nằm võng trong phiên này (kể cả lần đang nằm) – test đọc.
func hammock_minutes() -> int:
	return _hammock_minutes + (int(_hammock_state.get("spent", 0)) if _lying else 0)


func hammock_rig() -> HammockRig:
	return _hammock


# =================================================================== va chạm (WorldPlayer gọi)

func is_blocked(x: int, y: int) -> bool:
	if x < 0 or y < 0 or x >= MAP_SIZE.x or y >= MAP_SIZE.y:
		return true
	return _solid[y * MAP_SIZE.x + x] != 0


## Tiếng bước chân: nhà gạch bông + hiên xi măng nghe "gỗ/cứng", vườn nghe đất.
func is_wood(pos: Vector2) -> bool:
	return pos.x < 576.0


# =================================================================== camera zoom

func min_zoom() -> float:
	var view: Vector2 = get_viewport_rect().size if is_inside_tree() else Vector2(1152, 648)
	return maxf(view.x / float(Data.CONTENT.size.x), view.y / float(Data.CONTENT.size.y))


func _zoom_for(index: int) -> float:
	return maxf(ZOOM_STEPS[clampi(index, 0, ZOOM_STEPS.size() - 1)], min_zoom())


func step_zoom(dir: int) -> void:
	var i: int = clampi(zoom_index + dir, 0, ZOOM_STEPS.size() - 1)
	if dir < 0 and ZOOM_STEPS[i] < min_zoom() and ZOOM_STEPS[zoom_index] <= min_zoom():
		i = zoom_index
	zoom_index = i


func target_zoom() -> float:
	return _zoom_for(zoom_index)


func _update_zoom(delta: float) -> void:
	var z: float = target_zoom()
	var cur: float = _camera.zoom.x
	if absf(cur - z) < 0.002:
		cur = z
	else:
		cur = lerpf(cur, z, clampf(delta * 12.0, 0.0, 1.0))
	cur = maxf(cur, min_zoom())
	_camera.zoom = Vector2(cur, cur)


func camera() -> Camera2D:
	return _camera
