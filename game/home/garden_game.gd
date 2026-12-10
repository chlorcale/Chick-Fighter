extends "res://game/world/minigames/minigame.gd"
@warning_ignore_start("integer_division") # chia nguyên có chủ ý (ô lưới, nhịp, frame…)

## VƯỜN NHÀ BÊN CẠNH (mở rộng v6 – trồng rau kiểu Stardew Valley). Trang riêng 384×216 (khung mini-game, art ở
## game/art/minigames/garden/, dựng bởi tools/art/build_v6_life.py): hiên nhà bên cạnh có cái võng, lu nước mưa,
## vườn 4×6 luống (FarmState), hàng rào tre, cổng ra xóm.
## Phím: [W/A/S/D] đi · [J]/[E] làm trên luống trước mặt (cuốc → gieo → tưới → hái) · [K] đổi loại hạt giống
##       · [J]/[E] ở lu nước: múc đầy bình tưới · ở võng: nằm võng (HammockGame) · ở cổng hoặc [Esc]: về xóm.
## Mỗi động tác tốn giờ thật của ngày (FarmState.ACTION_MINUTES → GameState.spend_time); quá 23:00 thì tự rời vườn
## (main._check_bedtime đưa về ngủ). Trang KHÔNG đi qua Activities.spend: kết quả luôn "cancelled" = true.
## Kết quả: {cancelled: true, actions, hammock: bool, day_over: bool, harvested: {id: số}}.
## Test: act_on_plot(i) làm việc kế tiếp trên luống i (như bấm J), leave() rời trang.

const FarmState := preload("res://game/sim/farm_state.gd")
const TradeState := preload("res://game/sim/trade_state.gd")
const Goods := preload("res://game/data/goods.gd")

const TILE: int = 22
const GRID_ORIGIN: Vector2 = Vector2(168, 94)
const BOUNDS: Rect2 = Rect2(12, 86, 360, 116)
const HAMMOCK: Vector2 = Vector2(72, 90)
const JAR: Vector2 = Vector2(342, 106)
const GATE: Vector2 = Vector2(36, 200)
const SPAWN: Vector2 = Vector2(52, 192)
const WALK_SPEED: float = 74.0
const NEAR: float = 18.0
const REFILL_MINUTES: int = 2
const ACTION_NAMES: Dictionary = {&"till": "Cuốc đất", &"plant": "Gieo hạt", &"water": "Tưới", &"harvest": "Hái"}

## Đã xem bảng hướng dẫn trong phiên chơi này (lần sau vào thẳng vườn).
static var _intro_seen: bool = false
## Loại hạt đang cầm (chỉ số trong TradeState.seeds_owned()).
static var _seed_index: int = 0

var _soil: Array[Sprite2D] = []
var _crops: Array[Sprite2D] = []
var _hero: Sprite2D
var _tool: Sprite2D
var _overlay: Node2D
var _pos: Vector2 = SPAWN
var _facing: StringName = &"up"
var _walk_t: float = 0.0
var _act_t: float = 0.0
var _time: float = 0.0
var _actions: int = 0
var _harvested: Dictionary = {}
var _last_hint: String = ""
var _auto_t: float = 0.0
var _auto_step: int = 0


func _page() -> String:
	return "garden"


func _intro() -> Array:
	return ["VƯỜN NHÀ", "Căn nhà bên cạnh cũng là của nhà mình – sau hè có miếng vườn %d×%d luống.\n\n[W/A/S/D] đi · [J] làm trên luống trước mặt: cuốc đất → gieo hạt ([K] đổi loại hạt) → tưới mỗi ngày → rau lớn theo ngày → chín thì [J] hái.\nBình tưới cạn thì ra lu nước múc. Mệt thì ra hiên nằm võng. [Esc] hoặc ra cổng để về xóm.\nHạt giống mua ở sạp hàng hoá ngoài chợ; rau hái về bán ở đó luôn." % [FarmState.ROWS, FarmState.COLS]]


func _music() -> StringName:
	return &"-"


func _ambience() -> Dictionary:
	return {&"birds": 0.5, &"leaves": 0.4, &"village": 0.15}


func _wants(action: StringName) -> bool:
	return action in [&"confirm", &"cancel"]


func _hint_text() -> String:
	return "[W/A/S/D] Đi   ·   [J] Làm   ·   [K] Đổi hạt   ·   [Esc] Về"


func run() -> Dictionary:
	_live = true
	_phase_time = 0.0
	if _intro_seen:
		press(&"confirm")
	_intro_seen = true
	var r: Dictionary = await finished
	return r


func _build() -> void:
	backdrop("bg")
	for i in range(FarmState.ROWS * FarmState.COLS):
		var rc: Vector2i = Vector2i(i % FarmState.COLS, i / FarmState.COLS)
		var tl: Vector2 = GRID_ORIGIN + Vector2(rc.x * TILE, rc.y * TILE)
		var s := Sprite2D.new()
		s.centered = false
		s.position = tl
		s.z_index = -6
		add_child(s)
		_soil.append(s)
		var c: Sprite2D = sprite(null, tl + Vector2(TILE * 0.5, TILE - 3), 0)
		_crops.append(c)
	_hero = hero_sprite(_pos, 8, 0)
	_tool = Sprite2D.new()
	_tool.z_index = 1
	_hero.add_child(_tool)
	_tool.visible = false
	_overlay = Node2D.new()
	_overlay.z_index = 200
	_overlay.draw.connect(_draw_overlay)
	add_child(_overlay)
	_refresh_plots()


func _start() -> void:
	use_timer(false)
	_update_texts()


# ================================================================== vị trí / mục tiêu

func _plot_at(p: Vector2) -> int:
	var rel: Vector2 = p - GRID_ORIGIN
	if rel.x < 0 or rel.y < 0:
		return -1
	var col: int = int(rel.x) / TILE
	var row: int = int(rel.y) / TILE
	if col >= FarmState.COLS or row >= FarmState.ROWS:
		return -1
	return FarmState.index(row, col)


func _facing_vec() -> Vector2:
	return {&"up": Vector2(0, -1), &"down": Vector2(0, 1), &"left": Vector2(-1, 0), &"right": Vector2(1, 0)}.get(_facing, Vector2.UP)


## Luống trước mặt người chơi (−1 nếu không có).
func target_plot() -> int:
	var t: int = _plot_at(_pos + Vector2(0, -4) + _facing_vec() * 12.0)
	if t < 0:
		t = _plot_at(_pos + Vector2(0, -4))
	return t


func _near(p: Vector2, r: float = NEAR) -> bool:
	return _pos.distance_to(p) <= r


func _seed_id() -> StringName:
	var owned: Array[StringName] = TradeState.seeds_owned()
	if owned.is_empty():
		return &""
	return owned[posmod(_seed_index, owned.size())]


# ================================================================== thao tác

func _unhandled_input(event: InputEvent) -> void:
	if phase == Phase.PLAY and event is InputEventKey and (event as InputEventKey).pressed and not (event as InputEventKey).echo \
			and (event as InputEventKey).physical_keycode == KEY_K:
		get_viewport().set_input_as_handled()
		cycle_seed()
		return
	super._unhandled_input(event)


func press(action: StringName) -> void:
	if phase == Phase.PLAY and action == &"cancel":
		leave()
		return
	super.press(action)


func cycle_seed() -> void:
	var owned: Array[StringName] = TradeState.seeds_owned()
	if owned.is_empty():
		toast("Hết hạt giống – ra chợ mua!", Color(1.0, 0.75, 0.5))
		return
	_seed_index = posmod(_seed_index + 1, owned.size())
	sfx(&"ui_move", -8.0)
	toast("%s (còn %d)" % [Goods.display_name(_seed_id()), TradeState.count(_seed_id())], Color(0.9, 1.0, 0.7))
	_update_texts()


func _on_action(action: StringName) -> void:
	if action != &"confirm" or _act_t > 0.0:
		return
	if _near(HAMMOCK, 20.0):
		result = {"cancelled": true, "hammock": true}
		_leave_with(result)
		return
	if _near(JAR, 22.0):
		_refill()
		return
	if _near(GATE, 18.0):
		leave()
		return
	var i: int = target_plot()
	if i >= 0:
		act_on_plot(i)


func _refill() -> void:
	if FarmState.can_water >= FarmState.CAN_CAPACITY:
		toast("Bình tưới còn đầy mà!", Color(0.85, 0.95, 1.0))
		return
	FarmState.refill()
	fxl.call("splash", JAR + Vector2(0, -14), 8)
	sound(&"splash", JAR)
	toast("Múc đầy bình tưới (%d luống)" % FarmState.CAN_CAPACITY, Color(0.7, 0.9, 1.0))
	_spend(REFILL_MINUTES)


## Làm việc kế tiếp trên luống i (cuốc / gieo / tưới / hái) – như bấm J khi đứng trước luống. Trả kết quả FarmState.
func act_on_plot(i: int) -> Dictionary:
	var what: StringName = FarmState.next_action(i)
	var r: Dictionary = {"ok": false, "reason": "Rau đang lớn, tưới rồi – mai coi lại."}
	match what:
		&"till":
			r = FarmState.till(i)
		&"plant":
			var seed_id: StringName = _seed_id()
			if seed_id == &"":
				r = {"ok": false, "reason": "Hết hạt giống – ra sạp hàng hoá ngoài chợ mua nghen."}
			else:
				r = FarmState.plant(i, seed_id)
		&"water":
			r = FarmState.water(i)
		&"harvest":
			r = FarmState.harvest(i)
	var spot: Vector2 = _plot_center(i)
	if not bool(r.get("ok", false)):
		toast(String(r.get("reason", "")), Color(1.0, 0.8, 0.55))
		return r
	_actions += 1
	_act_t = 0.3
	_tool.texture = tex({&"till": "hoe", &"plant": "seed_bag", &"water": "can", &"harvest": "basket"}.get(what, "hoe"))
	match what:
		&"till":
			fxl.call("burst", spot, Color(0.45, 0.3, 0.18), 10, 26.0, 60.0, 0.5, 14.0)
			sound(&"drop", spot)
		&"plant":
			fxl.call("burst", spot, Color(0.85, 0.75, 0.45), 6, 14.0, 40.0, 0.4, 8.0)
			sfx(&"ui_confirm", -10.0, 1.3)
		&"water":
			fxl.call("splash", spot, 10)
			sound(&"splash", spot)
		&"harvest":
			var id: StringName = StringName(r["produce"])
			_harvested[id] = int(_harvested.get(id, 0)) + int(r["qty"])
			fxl.call("burst", spot + Vector2(0, -6), Color(0.5, 0.85, 0.35), 14, 30.0, 70.0, 0.7, 24.0)
			sound(&"pick", spot)
			toast("+%d %s %s" % [int(r["qty"]), Goods.unit(id), Goods.display_name(id).to_lower()], Color(0.8, 1.0, 0.6))
	_refresh_plots()
	_spend(int(r.get("minutes", 0)))
	return r


func _spend(minutes: int) -> void:
	if minutes <= 0:
		return
	var over: bool = GameState.spend_time(minutes)
	_update_texts()
	if over or GameState.day_over():
		toast("Khuya rồi, vô ngủ thôi!", Color(1.0, 0.8, 0.5))
		_leave_with({"cancelled": true, "day_over": true})


func leave() -> void:
	_leave_with({"cancelled": true})


func _leave_with(r: Dictionary) -> void:
	if phase == Phase.DONE:
		return
	r["cancelled"] = true
	r["actions"] = _actions
	r["harvested"] = _harvested.duplicate()
	r["hammock"] = bool(r.get("hammock", false))
	r["day_over"] = bool(r.get("day_over", false))
	result = r
	running = false
	_end()


func _plot_center(i: int) -> Vector2:
	return GRID_ORIGIN + Vector2((i % FarmState.COLS) * TILE + TILE * 0.5, (i / FarmState.COLS) * TILE + TILE * 0.5)


# ================================================================== vẽ / cập nhật

func _refresh_plots() -> void:
	for i in range(_soil.size()):
		var p: Dictionary = FarmState.plot(i)
		var state: int = int(p.get("state", FarmState.UNTILLED))
		var f: int = 0
		if state != FarmState.UNTILLED:
			f = 2 if bool(p.get("watered", false)) else 1
		_soil[i].texture = frame("soil", 3, f)
		var st: int = FarmState.stage(i)
		if st < 0:
			_crops[i].texture = null
		else:
			var t: Texture2D = frame("crop_" + String(p["crop"]), 5, st)
			_crops[i].texture = t
			if t != null:
				_crops[i].offset = Vector2(-floorf(t.get_width() * 0.5), -t.get_height())
		_crops[i].z_index = int(_crops[i].position.y / 4.0)


func _update_texts() -> void:
	var seed_id: StringName = _seed_id()
	var seed_txt: String = "%s ×%d" % [Goods.display_name(seed_id), TradeState.count(seed_id)] if seed_id != &"" else "hết hạt"
	set_status("%s · %s · %s   ·   Bình tưới %d/%d   ·   Hạt: %s" % [GameState.weekday_name(), GameState.time_text(),
		GameState.period_name(), FarmState.can_water, FarmState.CAN_CAPACITY, seed_txt])
	var hint: String = _context_hint()
	if hint != _last_hint:
		_last_hint = hint
		set_texts("VƯỜN NHÀ", hint)


func _context_hint() -> String:
	var tail: String = "   ·   [K] Đổi hạt   ·   [Esc] Về"
	if _near(HAMMOCK, 20.0):
		return "[J] Nằm võng (cho qua giờ)" + tail
	if _near(JAR, 22.0):
		return "[J] Múc nước vô bình tưới" + tail
	if _near(GATE, 18.0):
		return "[J] Ra cổng về xóm" + tail
	var i: int = target_plot()
	if i < 0:
		return "[W/A/S/D] Đi   ·   [J] Làm" + tail
	var what: StringName = FarmState.next_action(i)
	if what == &"":
		var c: Dictionary = FarmState.crop_info(i)
		var p: Dictionary = FarmState.plot(i)
		return "%s: còn %d ngày nữa chín" % [String(c.get("name", "Rau")), maxi(0, int(c.get("days", 0)) - int(p.get("growth", 0)))] + tail
	var mins: int = int(FarmState.ACTION_MINUTES.get(what, 0))
	var item_name: String = String(ACTION_NAMES.get(what, ""))
	if what == &"plant" and _seed_id() != &"":
		item_name += " " + Goods.display_name(Goods.crop_of_seed(_seed_id())).to_lower()
	return "[J] %s (%d phút)" % [item_name, mins] + tail


func _tick(delta: float) -> void:
	_act_t = maxf(0.0, _act_t - delta)
	var move := Vector2.ZERO
	if _act_t <= 0.0:
		if held(&"left"):
			move.x -= 1.0
		if held(&"right"):
			move.x += 1.0
		if held(&"up"):
			move.y -= 1.0
		if held(&"down"):
			move.y += 1.0
	if autopilot:
		move = Vector2.ZERO
		_auto(delta)
	if move != Vector2.ZERO:
		if absf(move.x) > absf(move.y):
			_facing = &"left" if move.x < 0.0 else &"right"
		else:
			_facing = &"up" if move.y < 0.0 else &"down"
		var next: Vector2 = _pos + move.normalized() * WALK_SPEED * delta
		next = next.clamp(BOUNDS.position, BOUNDS.end)
		if next.distance_to(JAR) < 12.0:
			next = _pos
		_pos = next
		_walk_t += delta
	else:
		_walk_t = 0.0
	if running:
		_update_texts()


## Tự chơi (test): cuốc → gieo (nếu có hạt) → tưới luống 0, rồi về.
func _auto(delta: float) -> void:
	_auto_t += delta
	if _auto_t < 0.25:
		return
	_auto_t = 0.0
	if _auto_step < 3:
		_auto_step += 1
		act_on_plot(0)
	else:
		leave()


func _animate(delta: float) -> void:
	_time += delta
	_hero.position = _pos.round()
	_hero.z_index = int(_pos.y / 4.0)
	if _act_t > 0.0:
		_hero.texture = hero_texture({&"up": 8, &"down": 4, &"left": 12, &"right": 16}.get(_facing, 8))
		_tool.visible = true
		var lift: float = sin((0.3 - _act_t) / 0.3 * PI) * 6.0
		_tool.position = _facing_vec() * 10.0 + Vector2(0, -16 - lift)
	else:
		_tool.visible = false
		if _walk_t > 0.0:
			_hero.texture = hero_texture(hero_walk(_facing, _walk_t))
		else:
			_hero.texture = hero_texture({&"up": 8, &"down": 0, &"left": 12, &"right": 16}.get(_facing, 0))
	_overlay.queue_redraw()


func _draw_overlay() -> void:
	if phase != Phase.PLAY:
		return
	var i: int = target_plot()
	if i >= 0 and not _near(HAMMOCK, 20.0) and not _near(JAR, 22.0):
		var tl: Vector2 = GRID_ORIGIN + Vector2((i % FarmState.COLS) * TILE, (i / FarmState.COLS) * TILE)
		var a: float = 0.6 + 0.3 * sin(_time * 6.0)
		var col := Color(1.0, 0.92, 0.45, a)
		var r := Rect2(tl, Vector2(TILE, TILE))
		# góc khung chọn (kiểu Stardew): bốn góc chữ L
		for corner in [Vector2(0, 0), Vector2(1, 0), Vector2(0, 1), Vector2(1, 1)]:
			var cx: float = r.position.x if corner.x == 0.0 else r.end.x - 4.0
			var cy: float = r.position.y if corner.y == 0.0 else r.end.y - 1.0
			_overlay.draw_rect(Rect2(Vector2(cx, cy), Vector2(4, 1)), col)
			var vx: float = r.position.x if corner.x == 0.0 else r.end.x - 1.0
			var vy: float = r.position.y if corner.y == 0.0 else r.end.y - 4.0
			_overlay.draw_rect(Rect2(Vector2(vx, vy), Vector2(1, 4)), col)
	# chỗ tương tác: võng, lu nước, cổng – dấu nhấp nháy khi đứng gần
	for spot in [HAMMOCK, JAR, GATE]:
		if _near(spot, 22.0):
			var y: float = spot.y - 30.0 + (1.0 if int(_time * 3.0) % 2 == 0 else 0.0)
			_overlay.draw_colored_polygon(PackedVector2Array([Vector2(spot.x - 4, y), Vector2(spot.x + 4, y), Vector2(spot.x, y + 5)]),
				Color(1.0, 0.85, 0.35))
	# rau chín lấp lánh
	for k in range(FarmState.ROWS * FarmState.COLS):
		if FarmState.is_ripe(k) and int(_time * 3.0 + float(k)) % 4 == 0:
			var c: Vector2 = _plot_center(k) + Vector2(float((k * 7) % 9) - 4.0, -10.0)
			_overlay.draw_rect(Rect2(c + Vector2(-1, 0), Vector2(3, 1)), Color(1, 1, 0.8, 0.9))
			_overlay.draw_rect(Rect2(c + Vector2(0, -1), Vector2(1, 3)), Color(1, 1, 0.8, 0.9))
