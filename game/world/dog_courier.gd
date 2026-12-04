class_name DogCourier
extends Node2D
@warning_ignore_start("integer_division") # chia nguyên có chủ ý (ô lưới, nhịp, frame…)

## Easter egg "2311" – chó giao xe. Đang khám phá mà gõ liên tiếp 2-3-1-1 (hàng số hoặc bàn phím số):
## - Xe máy đang đậu xa người chơi (> FAR_DISTANCE): xe đậu biến mất, một chú chó vàng quàng khăn lái chính chiếc xe
##   đó chạy theo đường xe máy (lưới nav bit1 của World, A* 8 px trong luồng phụ, ưu tiên mặt đường) tới đậu ngay cạnh
##   người chơi; lúc ngoài khung hình thì chạy vọt (khỏi bắt người chơi chờ). Tới nơi: đậu xe (World.set_bike_parked_at),
##   nhảy xuống, sủa "Xe của cậu nè! Gâu!", rồi gắn chong chóng tre lên đầu bay vút lên khỏi màn hình.
##   Người chơi đi chỗ khác trong lúc chờ → chó tìm đường lại (tối đa MAX_REPATH lần). Không có đường → chó chạy vào từ
##   một điểm nối được cách ~300 px; vẫn không được thì xe "xuất hiện" ngay chỗ đậu.
## - Xe đang ở gần / đang chạy xe / đang lái vỏ lãi / không thấy xe: chó bay chong chóng tre xuống, nói một câu đùa, bay đi.
## Không đụng tới điều khiển, camera, thao tác lên/xuống xe của người chơi; xe chỉ bị ẩn trong lúc chó chở và luôn hiện
## lại (kể cả khi node này bị xoá giữa chừng). World thêm node này làm con (xem hook trong báo cáo):
##     var dog := DogCourier.new(); dog.world = self; add_child(dog)
## Node tự nghe phím (listen_keys); hoặc World gọi DogCourier.feed_key(event) rồi trigger(self).
## Hình: game/art/world_map/dog/*.png (tools/art/build_dog_courier.py).

const RIDE_SIDE: Texture2D = preload("res://game/art/world_map/dog/dog_ride_side.png")
const RIDE_FRONT: Texture2D = preload("res://game/art/world_map/dog/dog_ride_front.png")
const RIDE_BACK: Texture2D = preload("res://game/art/world_map/dog/dog_ride_back.png")
const STAND: Texture2D = preload("res://game/art/world_map/dog/dog_stand.png")
const FLY: Texture2D = preload("res://game/art/world_map/dog/dog_fly.png")
const Audio := preload("res://game/audio/audio_director.gd")

const CODE: String = "2311"
## Gõ chậm hơn chừng này giữa hai số thì tính lại từ đầu.
const CODE_TIMEOUT_MS: int = 2500
const FAR_DISTANCE: float = 400.0
const DRIVE_SPEED: float = 190.0
## Tốc độ khi đang ngoài khung hình (người chơi không thấy) – để chuyến giao xe dài cũng chỉ mất vài giây.
const RUSH_SPEED: float = 1500.0
const SCREEN_MARGIN: float = 90.0
const PATH_CELL: int = 8
const PATH_MARGIN: int = 50
const MAX_REPATH: int = 3
const MAX_DRIVE_TIME: float = 30.0
const REPATH_DISTANCE: float = 80.0

const LINES_DELIVER: Array[String] = ["Xe của cậu nè! Gâu!", "Giao xe tận nơi, khỏi boa! Gâu gâu!",
	"Xe tới rồi nè! Nhớ đổ xăng giùm tui nha! Gâu!"]
const LINES_BYE: Array[String] = ["Tui bay đây! Gâu gâu!", "Hẹn gặp lại nha! Gâu!"]
const LINES_NEAR: Array[String] = ["Xe ngay bên cạnh mà cũng gọi tui! Gâu!", "Đi bộ vài bước là tới xe rồi! Gâu gâu!"]
const LINES_RIDING: Array[String] = ["Cậu đang chạy xe mà còn gọi tui hả? Gâu!"]
const LINES_BOAT: Array[String] = ["Đang đi vỏ lãi mà! Tui hổng biết bơi đâu! Gâu!"]
const LINES_NO_BIKE: Array[String] = ["Xe đâu mất tiêu rồi? Tui tìm hổng ra! Gâu?"]
const LINES_STUCK: Array[String] = ["Chỗ này chật quá, tui hổng đậu xe được! Gâu..."]
const LINE_FAR_BARK: String = "Gâu gâu! (có tiếng chó sủa xa xa...)"

enum Phase { IDLE, PATHING, DRIVE, HOP, TALK, FLY_IN, HOVER, LIFTOFF }

static var _typed: String = ""
static var _typed_ms: int = -100000

var world: Node
## Tự nghe phím 2-3-1-1 trong _unhandled_input (tắt nếu World tự gọi feed_key + trigger).
var listen_keys: bool = true
var phase: int = Phase.IDLE

var _rng := RandomNumberGenerator.new()
var _rider: Node2D           # trong MapView (Y-sort): xe + chó lái, chó đứng
var _ride_sprite: Sprite2D
var _stand_sprite: Sprite2D
var _flyer: Node2D           # chó bay (vẽ trên mọi thứ)
var _fly_sprite: Sprite2D
var _bubble: Label
var _bubble_anchor: Callable = Callable()
var _bubble_time: float = 0.0
var _engine: AudioStreamPlayer2D
var _hid_bike: bool = false
var _expected_bike_pos: Vector2 = Vector2.ZERO
var _pos: Vector2 = Vector2.ZERO
var _drop: Vector2 = Vector2.ZERO
var _path: PackedVector2Array = PackedVector2Array()
var _path_i: int = 0
var _path_task: int = -1
var _path_result: PackedVector2Array = PackedVector2Array()
var _repaths: int = 0
var _drive_time: float = 0.0
var _anim_t: float = 0.0
var _t: float = 0.0
var _ride_kind: String = "side"
var _face_left: bool = false
var _from: Vector2 = Vector2.ZERO
var _to: Vector2 = Vector2.ZERO
var _vel: Vector2 = Vector2.ZERO
var _line: String = ""


func _ready() -> void:
	add_to_group(&"dog_courier")
	_rng.randomize()
	_rider = Node2D.new()
	_rider.name = "DogCourierRider"
	_rider.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_rider.visible = false
	_ride_sprite = _make_sprite(RIDE_SIDE, 2)
	_rider.add_child(_ride_sprite)
	_stand_sprite = _make_sprite(STAND, 4)
	_stand_sprite.position = Vector2(-16, -26)
	_rider.add_child(_stand_sprite)
	var map_view: Node = world.get("map_view") if world != null else null
	if map_view != null and map_view.has_method("add_actor"):
		map_view.call("add_actor", _rider)
	else:
		add_child(_rider)
	_flyer = Node2D.new()
	_flyer.name = "DogCourierFlyer"
	_flyer.z_index = 45
	_flyer.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_flyer.visible = false
	_fly_sprite = _make_sprite(FLY, 4)
	_fly_sprite.position = Vector2(-16, -46)
	_flyer.add_child(_fly_sprite)
	add_child(_flyer)
	_bubble = Label.new()
	_bubble.add_theme_font_override("font", DialogBox.make_font(false))
	_bubble.add_theme_font_size_override("font_size", UISkin.FS_BODY)
	_bubble.add_theme_color_override("font_color", UISkin.INK)
	_bubble.add_theme_stylebox_override("normal", UISkin.panel_style(&"tooltip", 4.0))
	_bubble.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_bubble.visible = false
	UISkin.pixel(_bubble)
	var ui: Node = world.get("_ui") if world != null else null
	if ui is CanvasLayer:
		ui.add_child(_bubble) # lớp HUD của World: tự ẩn khi World tắt (trận đấu, nhà...)
	else:
		var layer := CanvasLayer.new()
		layer.layer = 9
		add_child(layer)
		layer.add_child(_bubble)


func _make_sprite(tex: Texture2D, frames: int) -> Sprite2D:
	var s := Sprite2D.new()
	s.texture = tex
	s.hframes = frames
	s.centered = false
	s.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	s.visible = false
	return s


func _exit_tree() -> void:
	if _path_task >= 0:
		WorkerThreadPool.wait_for_task_completion(_path_task)
		_path_task = -1
	_restore_bike()
	for n in [_rider, _bubble]:
		if n != null and is_instance_valid(n) and not n.is_queued_for_deletion() and n.get_parent() != self:
			n.queue_free()


# ------------------------------------------------------------------ mã bí mật

## Bộ dò mã: đưa mọi sự kiện phím vào; trả về true đúng lúc vừa gõ xong 2-3-1-1. Phím không phải số thì bỏ qua
## (vẫn đi WASD trong lúc gõ được), số sai thì chuỗi tự trượt; ngừng quá CODE_TIMEOUT_MS thì tính lại.
static func feed_key(event: InputEvent) -> bool:
	if not (event is InputEventKey):
		return false
	var key := event as InputEventKey
	if not key.pressed or key.echo:
		return false
	var digit: String = digit_of(key)
	if digit == "":
		return false
	var now: int = Time.get_ticks_msec()
	if now - _typed_ms > CODE_TIMEOUT_MS:
		_typed = ""
	_typed_ms = now
	_typed = (_typed + digit).right(CODE.length())
	if _typed == CODE:
		_typed = ""
		return true
	return false


static func digit_of(key: InputEventKey) -> String:
	for code in [key.keycode, key.physical_keycode]:
		if code >= KEY_0 and code <= KEY_9:
			return str(code - KEY_0)
		if code >= KEY_KP_0 and code <= KEY_KP_9:
			return str(code - KEY_KP_0)
	if key.unicode >= 48 and key.unicode <= 57:
		return char(key.unicode)
	return ""


static func reset_code() -> void:
	_typed = ""


func _unhandled_input(event: InputEvent) -> void:
	if not listen_keys or not (event is InputEventKey):
		return
	if feed_key(event) and can_trigger():
		trigger()
		get_viewport().set_input_as_handled()


## Lúc này gọi chó được không: World đang chạy, người chơi đang tự do khám phá (hoặc lái vỏ lãi), không mở bản đồ.
func can_trigger() -> bool:
	if world == null or not is_instance_valid(world) or not world.is_inside_tree() or is_active():
		return false
	if not (world as CanvasItem).is_visible_in_tree() or not world.can_process():
		return false
	if not bool(world.get("interactions_enabled")) or bool(world.get("ferry_moving")):
		return false
	var player: Node = world.get("player")
	if player == null or not (bool(player.get("can_move")) or bool(world.get("boating"))):
		return false
	var overlay: Node = world.get("map_overlay")
	if overlay != null and bool(overlay.get("open")):
		return false
	return true


func is_active() -> bool:
	return phase != Phase.IDLE


## Vị trí xe máy khi chó đang chở (bản đồ M vẽ dấu xe ở đây); null nếu không chở.
func carried_bike_pos() -> Variant:
	if _hid_bike and (phase == Phase.PATHING or phase == Phase.DRIVE):
		return _pos
	return null


# ------------------------------------------------------------------ bắt đầu

## Gọi chó. Trả về true nếu có chuyện xảy ra (giao xe hoặc câu đùa).
func trigger(w: Node = null) -> bool:
	if w != null:
		world = w
	if world == null or is_active():
		return false
	var player: Node2D = world.get("player")
	if player == null:
		return false
	if bool(world.get("boating")):
		return _start_joke(LINES_BOAT)
	if bool(player.get("riding")):
		return _start_joke(LINES_RIDING)
	var bike_node: Node2D = world.get("_bike_node")
	var bike_pos: Variant = world.get("bike_pos")
	if bike_node == null or not bike_node.visible or not (bike_pos is Vector2) or not bool(world.get("bike_parked")):
		return _start_joke(LINES_NO_BIKE)
	if player.position.distance_to(bike_pos) <= FAR_DISTANCE:
		return _start_joke(LINES_NEAR)
	var drop: Variant = find_drop_spot(player.position)
	if drop == null:
		return _start_joke(LINES_STUCK)
	_start_delivery(bike_pos, drop)
	return true


func _start_delivery(bike_pos: Vector2, drop: Vector2) -> void:
	var bike_node: Node2D = world.get("_bike_node")
	bike_node.visible = false
	_hid_bike = true
	_expected_bike_pos = bike_pos
	_emit_vehicles_changed()
	_pos = bike_pos
	_drop = drop
	_repaths = 0
	_drive_time = 0.0
	_face_left = bike_node.scale.x < 0.0
	_ride_kind = "side"
	_rider.position = _pos.round()
	_show(&"ride")
	_apply_ride_frame(false)
	_say(LINE_FAR_BARK, _player_head, 2.2)
	if _on_screen(_pos):
		Audio.sfx(&"bike_start", -6.0)
	_engine = Audio.make_emitter(&"npc_bike", 260.0, -4.0)
	_rider.add_child(_engine)
	_request_path(_pos, _drop)


func _start_joke(lines: Array[String]) -> bool:
	var player: Node2D = world.get("player")
	var view: Rect2 = _view_rect()
	_from = Vector2(player.position.x + 40.0, view.position.y - 40.0)
	_to = _hover_point()
	_flyer.position = _from
	_line = lines[_rng.randi_range(0, lines.size() - 1)]
	_show(&"fly")
	phase = Phase.FLY_IN
	_t = 0.0
	Audio.sfx(&"ui_confirm", -8.0, 1.3)
	return true


# ------------------------------------------------------------------ chỗ đậu cạnh người chơi

## Chỗ đậu xe cạnh người chơi: ô xe máy chạy được (nav bit1) và thân xe không đụng vật cản. null nếu không có.
func find_drop_spot(player_pos: Vector2) -> Variant:
	for off in [Vector2(-32, 0), Vector2(32, 0), Vector2(-32, 10), Vector2(32, 10), Vector2(0, 26), Vector2(-32, -10),
			Vector2(32, -10), Vector2(0, -22), Vector2(-46, 0), Vector2(46, 0), Vector2(0, 38), Vector2(-60, 0), Vector2(60, 0)]:
		var p: Vector2 = (player_pos + off).round()
		if spot_ok(p):
			return p
	var c := Vector2i(player_pos / 4.0)
	for r in range(5, 22):
		for dy in range(-r, r + 1):
			for dx in range(-r, r + 1):
				if maxi(absi(dx), absi(dy)) != r:
					continue
				var p := Vector2(c + Vector2i(dx, dy)) * 4.0 + Vector2(2, 2)
				if spot_ok(p):
					return p
	return null


func spot_ok(p: Vector2) -> bool:
	if world == null or (int(world.call("nav_bits", Vector2i(p / 4.0))) & 2) == 0:
		return false
	for o in [Vector2(-14, 0), Vector2(-7, 0), Vector2(0, 0), Vector2(7, 0), Vector2(14, 0), Vector2(-10, -4), Vector2(10, -4)]:
		if bool(world.call("is_blocked", int(p.x + o.x), int(p.y + o.y))):
			return false
	return true


# ------------------------------------------------------------------ tìm đường (luồng phụ)

func _request_path(from: Vector2, to: Vector2) -> void:
	phase = Phase.PATHING
	_path_result = PackedVector2Array()
	var nav: PackedByteArray = world.get("_nav")
	var nav_size: Vector2i = world.call("nav_size")
	_path_task = WorkerThreadPool.add_task(_compute_path.bind(nav, nav_size, from, to), false, "Chó giao xe tìm đường")


## A* trên lưới 8 px (ô = 2×2 ô nav 4 px) trong hình chữ nhật bao hai đầu + lề PATH_MARGIN ô. Chỉ đọc mảng byte.
func _compute_path(nav: PackedByteArray, size: Vector2i, from: Vector2, to: Vector2) -> void:
	var cols: int = size.x / 2
	var rows: int = size.y / 2
	var all := Rect2i(0, 0, cols, rows)
	var a := Vector2i(from / PATH_CELL)
	var b := Vector2i(to / PATH_CELL)
	var lo := Vector2i(mini(a.x, b.x), mini(a.y, b.y)) - Vector2i(PATH_MARGIN, PATH_MARGIN)
	var hi := Vector2i(maxi(a.x, b.x), maxi(a.y, b.y)) + Vector2i(PATH_MARGIN, PATH_MARGIN)
	var region := Rect2i(lo, hi - lo + Vector2i.ONE).intersection(all)
	var path := PackedVector2Array()
	if region.has_area():
		path = _grid_path(_make_grid(nav, size, region), a, b)
	if path.size() < 2 or path[path.size() - 1].distance_to(to) > 40.0:
		# không có đường từ chỗ xe đậu → chạy vào từ một điểm nối được cách ~300 px quanh chỗ đậu
		path = PackedVector2Array()
		var local := Rect2i(b - Vector2i(48, 48), Vector2i(97, 97)).intersection(all)
		if local.has_area():
			var astar: AStarGrid2D = _make_grid(nav, size, local)
			var start_angle: float = (Vector2(a - b)).angle()
			for i in range(16):
				var ang: float = start_angle + (i + 1) / 2 * (TAU / 16.0) * (1.0 if i % 2 == 0 else -1.0)
				var cand: Vector2i = b + Vector2i((Vector2(38, 0).rotated(ang)).round())
				var p: PackedVector2Array = _grid_path(astar, cand, b)
				if p.size() >= 2 and p[p.size() - 1].distance_to(to) <= 40.0 and p[0].distance_to(to) > 200.0:
					path = p
					break
	_path_result = path


static func _make_grid(nav: PackedByteArray, size: Vector2i, region: Rect2i) -> AStarGrid2D:
	var astar := AStarGrid2D.new()
	astar.region = region
	astar.cell_size = Vector2(PATH_CELL, PATH_CELL)
	astar.offset = Vector2(PATH_CELL * 0.5, PATH_CELL * 0.5)
	astar.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	astar.default_compute_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	astar.default_estimate_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	astar.update()
	for y in range(region.position.y, region.end.y):
		var run_start: int = region.position.x
		var run_kind: int = -1
		for x in range(region.position.x, region.end.x + 1):
			var kind: int = -2
			if x < region.end.x:
				var i0: int = (y * 2) * size.x + x * 2
				var b_or: int = nav[i0] | nav[i0 + 1] | nav[i0 + size.x] | nav[i0 + size.x + 1]
				var b_and: int = nav[i0] & nav[i0 + 1] & nav[i0 + size.x] & nav[i0 + size.x + 1]
				# 0 = xe không chạy được, 1 = mặt đường trọn ô, 2 = chạy được nhưng không phải đường / mép
				kind = 0 if (b_or & 2) == 0 else (1 if (b_and & 2) != 0 and (b_or & 4) != 0 else 2)
			if kind != run_kind:
				if run_kind == 0 and x > run_start:
					astar.fill_solid_region(Rect2i(run_start, y, x - run_start, 1), true)
				elif run_kind == 2 and x > run_start:
					astar.fill_weight_scale_region(Rect2i(run_start, y, x - run_start, 1), 3.0)
				run_start = x
				run_kind = kind
	return astar


static func _grid_path(astar: AStarGrid2D, a: Vector2i, b: Vector2i) -> PackedVector2Array:
	var aa: Vector2i = _nearest_open(astar, a)
	var bb: Vector2i = _nearest_open(astar, b)
	if aa.x < 0 or bb.x < 0:
		return PackedVector2Array()
	var path: PackedVector2Array = astar.get_point_path(aa, bb, true)
	if path.size() < 3:
		return path
	var out := PackedVector2Array([path[0]])
	for i in range(1, path.size() - 1):
		if (path[i] - path[i - 1]).normalized().dot((path[i + 1] - path[i]).normalized()) < 0.999:
			out.append(path[i])
	out.append(path[path.size() - 1])
	return out


static func _nearest_open(astar: AStarGrid2D, c: Vector2i) -> Vector2i:
	for r in range(0, 6):
		for dy in range(-r, r + 1):
			for dx in range(-r, r + 1):
				if maxi(absi(dx), absi(dy)) != r:
					continue
				var p := c + Vector2i(dx, dy)
				if astar.region.has_point(p) and not astar.is_point_solid(p):
					return p
	return Vector2i(-1, -1)


# ------------------------------------------------------------------ mỗi khung hình

func _process(delta: float) -> void:
	if phase == Phase.IDLE:
		return
	if world == null or not is_instance_valid(world):
		_finish()
		return
	_anim_t += delta
	_update_bubble(delta)
	match phase:
		Phase.PATHING:
			if not _delivery_still_valid():
				_abort()
			elif _path_task >= 0 and WorkerThreadPool.is_task_completed(_path_task):
				WorkerThreadPool.wait_for_task_completion(_path_task)
				_path_task = -1
				_begin_drive(_path_result)
		Phase.DRIVE:
			if not _delivery_still_valid():
				_abort()
			else:
				_drive(delta)
		Phase.HOP:
			_t += delta
			var k: float = clampf(_t / 0.35, 0.0, 1.0)
			_rider.position = _from.lerp(_to, k).round()
			_stand_sprite.position = Vector2(-16, -26 - roundf(sin(k * PI) * 10.0))
			if k >= 1.0:
				phase = Phase.TALK
				_t = 0.0
				_rider.position = _to.round()
				_stand_sprite.position = Vector2(-16, -26)
				_say(LINES_DELIVER[_rng.randi_range(0, LINES_DELIVER.size() - 1)], _stand_head, 2.4)
				Audio.sfx(&"dialog_blip", -4.0, 1.2)
		Phase.TALK:
			_t += delta
			_face_player_on_ground()
			var barking: bool = _t < 1.1
			_stand_sprite.frame = (2 if barking else 0) + int(_anim_t / (0.16 if barking else 0.22)) % 2
			if _t >= 2.4:
				_lift_off(_rider.position)
		Phase.FLY_IN:
			_t += delta
			var k2: float = clampf(_t / 1.1, 0.0, 1.0)
			_to = _hover_point()
			_flyer.position = _from.lerp(_to, 1.0 - pow(1.0 - k2, 3.0)).round()
			_spin_copter()
			if k2 >= 1.0:
				phase = Phase.HOVER
				_t = 0.0
				_say(_line, _fly_head, 2.6)
				Audio.sfx(&"dialog_blip", -4.0, 1.2)
		Phase.HOVER:
			_t += delta
			var goal: Vector2 = _hover_point() + Vector2(0, roundf(sin(_anim_t * 4.0) * 2.0))
			_flyer.position = _flyer.position.lerp(goal, clampf(delta * 6.0, 0.0, 1.0)).round()
			_spin_copter()
			if _t >= 2.6:
				_lift_off(_flyer.position)
		Phase.LIFTOFF:
			_t += delta
			_spin_copter()
			if _t < 0.5:
				_vel = Vector2(0, -24)
			else:
				_vel.y -= 420.0 * delta
				_vel.x = 40.0 if not _face_left else -40.0
			_flyer.position += _vel * delta
			var view: Rect2 = _view_rect()
			if _flyer.position.y < view.position.y - 70.0 or _t > 5.0:
				_finish()


func _begin_drive(path: PackedVector2Array) -> void:
	if path.size() < 2:
		# không tìm được đường nào: xe "xuất hiện" ngay chỗ đậu (hiếm – vd. người chơi đứng trên cầu ván)
		path = PackedVector2Array([_drop + Vector2(0, -1), _drop])
		_pos = path[0]
	var near_start: bool = path[0].distance_to(_pos) <= 24.0
	if not near_start:
		_pos = path[0] # đường vào dự phòng: bắt đầu từ điểm nối được ngoài màn hình
	else:
		path[0] = _pos
	if path[path.size() - 1].distance_to(_drop) > 0.5:
		path.append(_drop)
	_path = path
	_path_i = 1
	phase = Phase.DRIVE
	_rider.position = _pos.round()


func _drive(delta: float) -> void:
	_drive_time += delta
	if _drive_time > MAX_DRIVE_TIME:
		_pos = _drop
		_path_i = _path.size()
	var speed: float = DRIVE_SPEED if _on_screen(_pos) else RUSH_SPEED
	var budget: float = speed * delta
	var moved: Vector2 = Vector2.ZERO
	while budget > 0.0 and _path_i < _path.size():
		var target: Vector2 = _path[_path_i]
		var d: float = _pos.distance_to(target)
		if d <= budget:
			moved += target - _pos
			_pos = target
			budget -= d
			_path_i += 1
		else:
			var step: Vector2 = (target - _pos) / d * budget
			moved += step
			_pos += step
			budget = 0.0
	if _path_i < _path.size():
		_set_heading(_path[_path_i] - _pos)
	elif moved != Vector2.ZERO:
		_set_heading(moved)
	_rider.position = _pos.round()
	_apply_ride_frame(true)
	if _path_i >= _path.size():
		var player: Node2D = world.get("player")
		if player.position.distance_to(_drop) > REPATH_DISTANCE and _repaths < MAX_REPATH:
			var drop: Variant = find_drop_spot(player.position)
			if drop != null:
				_repaths += 1
				_drop = drop
				_request_path(_pos, _drop)
				return
		_arrive()


func _set_heading(v: Vector2) -> void:
	if v.length() < 0.01:
		return
	if absf(v.x) > absf(v.y) * 1.2:
		_ride_kind = "side"
		_face_left = v.x < 0.0
	elif absf(v.y) > absf(v.x) * 1.2:
		_ride_kind = "front" if v.y > 0.0 else "back"
		if absf(v.x) > 0.5:
			_face_left = v.x < 0.0


func _apply_ride_frame(moving: bool) -> void:
	match _ride_kind:
		"side":
			_ride_sprite.texture = RIDE_SIDE
			_ride_sprite.flip_h = _face_left
			_ride_sprite.position = Vector2(-34, -60)
			_ride_sprite.frame = int(_anim_t / 0.06) % 2 if moving else 0
		"front":
			_ride_sprite.texture = RIDE_FRONT
			_ride_sprite.flip_h = false
			_ride_sprite.position = Vector2(-15, -60)
			_ride_sprite.frame = int(_anim_t / 0.15) % 2
		_:
			_ride_sprite.texture = RIDE_BACK
			_ride_sprite.flip_h = false
			_ride_sprite.position = Vector2(-15, -60)
			_ride_sprite.frame = int(_anim_t / 0.15) % 2


## Tới chỗ đậu: trả xe (đậu ngay đây, quay theo hướng vừa chạy), chó nhảy xuống đứng giữa xe và người chơi.
func _arrive() -> void:
	_stop_engine()
	_pos = _drop
	if world.has_method("set_bike_parked_at"):
		world.call("set_bike_parked_at", _drop)
	else:
		world.set("bike_pos", _drop)
	var bike_node: Node2D = world.get("_bike_node")
	if bike_node != null:
		bike_node.position = _drop
		bike_node.scale.x = -1.0 if _face_left else 1.0
		bike_node.visible = true
	_hid_bike = false
	_emit_vehicles_changed()
	if _on_screen(_drop):
		Audio.sfx(&"bike_horn", -8.0, 1.15)
	var player: Node2D = world.get("player")
	var side: float = signf(player.position.x - _drop.x)
	if side == 0.0:
		side = 1.0
	_from = _drop + Vector2(0, -2)
	_to = _drop + Vector2(side * 20.0, 6.0)
	if _to.distance_to(player.position) < 12.0:
		_to = _drop + Vector2(-side * 22.0, 6.0)
	_face_left = player.position.x < _to.x
	_stand_sprite.flip_h = _face_left
	_stand_sprite.frame = 0
	_show(&"stand")
	phase = Phase.HOP
	_t = 0.0


func _face_player_on_ground() -> void:
	var player: Node2D = world.get("player")
	if absf(player.position.x - _rider.position.x) > 4.0:
		_face_left = player.position.x < _rider.position.x
	_stand_sprite.flip_h = _face_left


func _lift_off(at: Vector2) -> void:
	_flyer.position = at.round()
	_show(&"fly")
	phase = Phase.LIFTOFF
	_t = 0.0
	_vel = Vector2.ZERO
	_say(LINES_BYE[_rng.randi_range(0, LINES_BYE.size() - 1)], _fly_head, 2.0)
	Audio.sfx(&"ui_confirm", -8.0, 1.4)


func _spin_copter() -> void:
	_fly_sprite.frame = int(_anim_t / 0.05) % 4


func _hover_point() -> Vector2:
	var player: Node2D = world.get("player")
	return player.position + Vector2(30, -30)


## Còn giao xe được không: không ai dời xe (tải game / cốt truyện) và người chơi không lên xe khác.
func _delivery_still_valid() -> bool:
	var bike_pos: Variant = world.get("bike_pos")
	var player: Node = world.get("player")
	if not (bike_pos is Vector2) or (bike_pos as Vector2).distance_to(_expected_bike_pos) > 0.5:
		return false
	return player != null and not bool(player.get("riding"))


func _abort() -> void:
	_finish()


## Dọn dẹp: hiện lại xe (nếu còn ẩn), giấu chó + bong bóng, về IDLE.
func _finish() -> void:
	if _path_task >= 0:
		WorkerThreadPool.wait_for_task_completion(_path_task)
		_path_task = -1
	_stop_engine()
	_restore_bike()
	_show(&"")
	if _bubble != null:
		_bubble.visible = false
	_bubble_anchor = Callable()
	_path = PackedVector2Array()
	phase = Phase.IDLE


func _restore_bike() -> void:
	if not _hid_bike:
		return
	_hid_bike = false
	if world == null or not is_instance_valid(world):
		return
	var bike_node: Node2D = world.get("_bike_node")
	var player: Node = world.get("player")
	if bike_node != null and is_instance_valid(bike_node) and not (player != null and bool(player.get("riding"))):
		bike_node.visible = true
	_emit_vehicles_changed()


func _stop_engine() -> void:
	if _engine != null and is_instance_valid(_engine):
		_engine.queue_free()
	_engine = null


func _emit_vehicles_changed() -> void:
	if world != null and world.has_signal(&"vehicles_changed"):
		world.emit_signal(&"vehicles_changed")


## Hiện đúng một hình: &"ride" (chó lái xe), &"stand" (chó đứng), &"fly" (chó bay), &"" (ẩn hết).
func _show(which: StringName) -> void:
	_rider.visible = which == &"ride" or which == &"stand"
	_ride_sprite.visible = which == &"ride"
	_stand_sprite.visible = which == &"stand"
	_flyer.visible = which == &"fly"
	_fly_sprite.visible = which == &"fly"


# ------------------------------------------------------------------ bong bóng thoại

func _say(text: String, anchor: Callable, seconds: float) -> void:
	_bubble.text = text
	_bubble.visible = true
	_bubble_anchor = anchor
	_bubble_time = seconds
	_bubble.reset_size()
	_update_bubble(0.0)


func _update_bubble(delta: float) -> void:
	if _bubble == null or not _bubble.visible:
		return
	_bubble_time -= delta
	if _bubble_time <= 0.0 or not _bubble_anchor.is_valid():
		_bubble.visible = false
		return
	_bubble.reset_size()
	var p: Vector2 = _bubble_anchor.call()
	var sp: Vector2 = world.call("map_to_screen", p) if world.has_method("map_to_screen") else p
	var screen: Vector2 = _bubble.get_viewport_rect().size
	var pos: Vector2 = sp - Vector2(_bubble.size.x * 0.5, _bubble.size.y + 6.0)
	_bubble.position = pos.clamp(Vector2(6, 6), (screen - _bubble.size - Vector2(6, 6)).max(Vector2(6, 6))).round()


func _player_head() -> Vector2:
	var player: Node2D = world.get("player")
	return player.position + Vector2(0, -50)


func _stand_head() -> Vector2:
	return _rider.position + Vector2(0, -30)


func _fly_head() -> Vector2:
	return _flyer.position + Vector2(0, -50)


# ------------------------------------------------------------------ camera

func _view_rect() -> Rect2:
	if world != null and world.has_method("camera_view_rect"):
		return world.call("camera_view_rect")
	return get_viewport_rect()


func _on_screen(p: Vector2) -> bool:
	return _view_rect().grow(SCREEN_MARGIN).has_point(p)
