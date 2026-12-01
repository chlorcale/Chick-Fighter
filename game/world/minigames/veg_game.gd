extends "res://game/world/minigames/minigame.gd"

## TRANG RUỘNG RAU (mở rộng v6): liếp rau muống, cải ngọt xanh mướt bên bờ kinh, cô Tám đội nón lá hái phía xa.
## Một liếp rau trước mặt (SLOTS khóm). Khóm chín (xanh đậm, lấp lánh) thì [E] hái được một bó; khóm còn non mà hái
## là khựng tay; chín lâu quá thì úa vàng, bỏ. [A]/[D] đi dọc liếp. Hái rồi một lát khóm mới lên lại.
## TIME_LIMIT giây. Kết quả: {bunches, wilted, young}.

const TIME_LIMIT: float = 30.0
const SLOTS: int = 13
const FIRST_X: float = 48.0
const STEP: float = 24.0
const ROW_Y: float = 182.0
const HERO_Y: float = 204.0
const WALK_SPEED: float = 96.0
const REACH: float = 11.0
const RIPEN_EVERY: float = 0.9
const WILT_AFTER: float = 6.5
const REGROW_AFTER: float = 3.5
const YOUNG: int = 0
const RIPE: int = 1
const WILTED: int = 2
const PICKED: int = 3

var _state: Array[int] = []
var _age: Array[float] = []
var _plants: Array[Sprite2D] = []
var _hero: Sprite2D
var _basket: Sprite2D
var _aunt: Sprite2D
var _hero_x: float = 40.0
var _facing: StringName = &"right"
var _walk_t: float = 0.0
var _ripen_t: float = 0.0
var _stun: float = 0.0
var _bunches: int = 0
var _wilted: int = 0
var _young: int = 0
var _time: float = 0.0
var _sparkle: Node2D


func _page() -> String:
	return "veg"


func _intro() -> Array:
	return ["HÁI RAU", "Rau lên đều quá, phụ cô Tám hái cho kịp chợ sáng!\n\n[A]/[D] đi dọc liếp rau. Khóm nào xanh đậm, lấp lánh là chín – đứng ngay đó nhấn [E] hái một bó.\nKhóm còn non mà hái là khựng tay; chín lâu quá thì úa vàng, bỏ. Hái trong %d giây!" % int(TIME_LIMIT)]


func _hint_text() -> String:
	return "[A]/[D] Đi   ·   [E] Hái   ·   [Esc] Nghỉ"


func _ambience() -> Dictionary:
	return {&"birds": 0.55, &"leaves": 0.35, &"river": 0.15}


func _build() -> void:
	backdrop("bg")
	_aunt = sprite(frame("aunt", 2, 0), Vector2(300, 128), -5)
	for i in range(SLOTS):
		var s: Sprite2D = sprite(frame("plant", 4, 0), Vector2(_slot_x(i), ROW_Y), 2)
		_plants.append(s)
		_state.append(YOUNG)
		_age.append(randf() * 2.0)
	for k in range(4):
		var i: int = randi_range(0, SLOTS - 1)
		_state[i] = RIPE
		_age[i] = randf() * 2.0
	_hero = hero_sprite(Vector2(_hero_x, HERO_Y), 16, 4)
	_basket = sprite(tex("basket"), Vector2(18, 206), 3)
	_sparkle = Node2D.new()
	_sparkle.z_index = 6
	_sparkle.draw.connect(_draw_sparkle)
	add_child(_sparkle)


func _slot_x(i: int) -> float:
	return FIRST_X + STEP * float(i)


func _start() -> void:
	time_left = TIME_LIMIT
	_update_status()


func _nearest() -> int:
	var best: int = -1
	var best_d: float = REACH
	for i in range(SLOTS):
		var d: float = absf(_slot_x(i) - _hero_x)
		if d <= best_d:
			best_d = d
			best = i
	return best


func _on_action(action: StringName) -> void:
	if action != &"confirm" or _stun > 0.0:
		return
	var i: int = _nearest()
	if i < 0:
		return
	match _state[i]:
		RIPE:
			_state[i] = PICKED
			_age[i] = 0.0
			_bunches += 1
			var pos := Vector2(_slot_x(i), ROW_Y - 10)
			fxl.call("burst", pos, Color(0.45, 0.8, 0.3), 10, 30.0, 70.0, 0.6, 20.0)
			sound(&"pick", pos)
			if _bunches % 5 == 0:
				toast("%d bó rồi!" % _bunches, Color(0.8, 1.0, 0.6))
		YOUNG:
			_young += 1
			_stun = 0.45
			toast("Còn non mà!", Color(1.0, 0.7, 0.5))
			sound(&"miss", Vector2(_slot_x(i), ROW_Y))
		WILTED:
			_state[i] = PICKED
			_age[i] = 0.0
			toast("Úa rồi, bỏ…", Color(0.9, 0.8, 0.5))
			sound(&"drop", Vector2(_slot_x(i), ROW_Y))


func _cancel_result() -> Dictionary:
	return {"cancelled": true, "bunches": _bunches}


func _result_info(r: Dictionary) -> Array:
	var n: int = int(r.get("bunches", 0))
	if n <= 0:
		return ["CHƯA HÁI ĐƯỢC BÓ NÀO", "Canh khóm xanh đậm lấp lánh mà hái nghen.", false]
	return ["HÁI XONG!", "Hái được %d bó rau (để úa %d khóm)." % [n, int(r.get("wilted", 0))], true]


func _update_status() -> void:
	set_status("Rau hái: %d bó" % _bunches)


func _tick(delta: float) -> void:
	time_left -= delta
	_stun = maxf(0.0, _stun - delta)
	# đi
	var dir: float = 0.0
	if _stun <= 0.0:
		if held(&"left"):
			dir -= 1.0
		if held(&"right"):
			dir += 1.0
	if autopilot:
		dir = _auto_dir()
	if dir != 0.0:
		_facing = &"left" if dir < 0.0 else &"right"
		_hero_x = clampf(_hero_x + dir * WALK_SPEED * delta, 20.0, 366.0)
		_walk_t += delta
	else:
		_walk_t = 0.0
	# rau lớn / úa / lên lại
	_ripen_t += delta
	if _ripen_t >= RIPEN_EVERY:
		_ripen_t = 0.0
		var young: Array[int] = []
		for i in range(SLOTS):
			if _state[i] == YOUNG:
				young.append(i)
		if not young.is_empty():
			var k: int = young[randi_range(0, young.size() - 1)]
			_state[k] = RIPE
			_age[k] = 0.0
	for i in range(SLOTS):
		_age[i] += delta
		if _state[i] == RIPE and _age[i] >= WILT_AFTER:
			_state[i] = WILTED
			_wilted += 1
		elif _state[i] == PICKED and _age[i] >= REGROW_AFTER:
			_state[i] = YOUNG
			_age[i] = 0.0
	if autopilot:
		var n: int = _nearest()
		if n >= 0 and _state[n] == RIPE and absf(_slot_x(n) - _hero_x) < 4.0:
			press(&"confirm")
	if time_left <= 0.0 and running:
		finish({"bunches": _bunches, "wilted": _wilted, "young": _young}, 0.6)
	_update_status()


func _auto_dir() -> float:
	var best: int = -1
	var best_d: float = 9999.0
	for i in range(SLOTS):
		if _state[i] == RIPE:
			var d: float = absf(_slot_x(i) - _hero_x)
			if d < best_d:
				best_d = d
				best = i
	if best < 0 or best_d < 3.0:
		return 0.0
	return signf(_slot_x(best) - _hero_x)


func _animate(delta: float) -> void:
	_time += delta
	_aunt.texture = frame("aunt", 2, int(_time * 1.5) % 2)
	for i in range(SLOTS):
		var f: int = [0, 1, 2, 3][_state[i]]
		_plants[i].texture = frame("plant", 4, f)
	_hero.position = Vector2(roundf(_hero_x), HERO_Y + (1.0 if _stun > 0.0 else 0.0))
	if _walk_t > 0.0:
		_hero.texture = hero_texture(hero_walk(_facing, _walk_t))
	else:
		_hero.texture = hero_texture(16 if _facing == &"right" else 12)
	_sparkle.queue_redraw()


func _draw_sparkle() -> void:
	for i in range(SLOTS):
		if _state[i] != RIPE:
			continue
		var on: bool = int(_time * 4.0 + float(i) * 1.7) % 3 == 0
		if not on:
			continue
		var p := Vector2(_slot_x(i) + float((i * 5) % 7) - 3.0, ROW_Y - 16.0 - float((i * 3) % 5))
		_sparkle.draw_rect(Rect2(p, Vector2(1, 1)), Color(1, 1, 0.85))
		_sparkle.draw_rect(Rect2(p + Vector2(-1, 0), Vector2(3, 1)), Color(1, 1, 0.7, 0.6))
		_sparkle.draw_rect(Rect2(p + Vector2(0, -1), Vector2(1, 3)), Color(1, 1, 0.7, 0.6))
	if phase == Phase.PLAY:
		var n: int = _nearest()
		if n >= 0:
			var x: float = _slot_x(n)
			var y: float = ROW_Y + 3.0
			_sparkle.draw_rect(Rect2(Vector2(x - 9, y), Vector2(18, 1)), Color(1.0, 0.9, 0.4, 0.9))
