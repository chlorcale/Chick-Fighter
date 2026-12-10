extends "res://game/world/minigames/minigame.gd"

## TRANG RUỘNG MUỐI (mở rộng v6): ô ruộng muối trắng lóa dưới nắng, chòi muối, cối xay gió bơm nước biển phía xa.
## Ba ô muối trước mặt, hột muối kết dày. [A]/[D] bước qua ô bên cạnh; vạch chạy qua lại trên thanh nhịp – nhấn [E]
## khi vạch trong ô vàng để cào một đường (giữa ô = "Ngọt!", gom nhiều muối). Muối trong ô cạn dần; gom đủ một mẻ thì
## một đống muối trắng dựng lên trên bờ. TIME_LIMIT giây. Kết quả: {heaps, perfect, misses}.

const TIME_LIMIT: float = 30.0
const PANS: int = 3
const PAN_X: Array[float] = [86.0, 192.0, 298.0]
const STAND_Y: float = 200.0
const HEAP_SIZE: float = 0.5           # lượng muối (đơn vị ô) cho một đống
const GAIN_PERFECT: float = 0.3
const GAIN_GOOD: float = 0.2
const GAIN_MISS: float = 0.05
const RAKE_COOLDOWN: float = 0.3
const HEAP_ROW_Y: float = 104.0
const HEAP_X0: float = 120.0
const HEAP_STEP: float = 26.0
const MAX_HEAPS: int = 6

var _salt: Array[float] = [1.0, 1.0, 1.0]
var _crystals: Array[Sprite2D] = []
var _heaps: Array[Sprite2D] = []
var _hero: Sprite2D
var _rake: Sprite2D
var _mill: Sprite2D
var _workers: Array[Sprite2D] = []
var _bar: Node2D
var _pan: int = 1
var _hero_x: float = 192.0
var _collected: float = 0.0
var _heap_count: int = 0
var _perfect: int = 0
var _misses: int = 0
var _cursor: float = 0.0
var _cursor_dir: float = 1.0
var _zone_center: float = 0.5
var _zone_width: float = 0.24
var _cool: float = 0.0
var _swing: float = 0.0
var _time: float = 0.0
var _auto_t: float = 0.0


func _page() -> String:
	return "salt"


func _intro() -> Array:
	return ["CÀO MUỐI", "Nắng gắt, hột muối kết trắng cả ô ruộng – phụ chú Ba cào muối!\n\nVạch đỏ chạy qua lại trên thanh nhịp: nhấn [E] khi vạch nằm trong ô vàng để cào một đường (ngay giữa là \"ngọt\", gom nhiều muối). Ô nào cạn thì [A]/[D] bước qua ô bên cạnh.\nGom đủ mẻ là dựng được một đống muối. Cào trong %d giây!" % int(TIME_LIMIT)]


func _hint_text() -> String:
	return "[E] Cào   ·   [A]/[D] Đổi ô   ·   [Esc] Nghỉ"


func _ambience() -> Dictionary:
	return {&"birds": 0.25, &"leaves": 0.35, &"river": 0.2}


func _wants(action: StringName) -> bool:
	return action in [&"confirm", &"cancel", &"left", &"right"]


func _build() -> void:
	backdrop("bg")
	_mill = sprite(frame("mill", 2, 0), Vector2(46, 70), -6)
	_workers.append(sprite(frame("worker", 2, 0), Vector2(250, 88), -5))
	_workers.append(sprite(frame("worker", 2, 1), Vector2(330, 84), -5))
	_workers[1].flip_h = true
	for i in range(PANS):
		var c: Sprite2D = sprite(tex("crystals"), Vector2(PAN_X[i], 184), -2)
		_crystals.append(c)
	_hero = hero_sprite(Vector2(_hero_x, STAND_Y), 8, 3)
	_rake = Sprite2D.new()
	_rake.texture = tex("rake")
	_rake.centered = false
	if _rake.texture != null:
		_rake.offset = Vector2(-_rake.texture.get_width() * 0.5, -_rake.texture.get_height())
	_rake.position = Vector2(0, -14)
	_rake.z_index = -1
	_hero.add_child(_rake)
	_bar = Node2D.new()
	_bar.z_index = 20
	_bar.draw.connect(_draw_bar)
	add_child(_bar)


func _start() -> void:
	time_left = TIME_LIMIT
	_new_zone()
	_update_status()


func _new_zone() -> void:
	_zone_width = maxf(0.14, 0.24 - 0.008 * float(_perfect + _heap_count))
	_zone_center = randf_range(0.15 + _zone_width * 0.5, 0.85 - _zone_width * 0.5)


func _on_action(action: StringName) -> void:
	match action:
		&"left", &"right":
			var to: int = clampi(_pan + (-1 if action == &"left" else 1), 0, PANS - 1)
			if to != _pan:
				_pan = to
				sfx(&"ui_move", -12.0)
		&"confirm":
			_rake_once()


func _rake_once() -> void:
	if _cool > 0.0 or _heap_count >= MAX_HEAPS:
		return
	if absf(_hero_x - PAN_X[_pan]) > 6.0:
		return
	_cool = RAKE_COOLDOWN
	_swing = 0.28
	var d: float = absf(_cursor - _zone_center)
	var gain: float = GAIN_MISS
	if d <= _zone_width * 0.18:
		gain = GAIN_PERFECT
		_perfect += 1
		toast("Ngọt!", Color(1.0, 0.95, 0.6))
	elif d <= _zone_width * 0.5:
		gain = GAIN_GOOD
	else:
		_misses += 1
		toast("Trật nhịp!", Color(1.0, 0.6, 0.5))
		sound(&"miss", Vector2(PAN_X[_pan], 180))
	var take: float = minf(_salt[_pan], gain)
	if take <= 0.001:
		toast("Ô này cạn rồi!", Color(1.0, 0.8, 0.5))
		return
	_salt[_pan] -= take
	_collected += take
	var spot := Vector2(PAN_X[_pan] + randf_range(-14, 14), 178)
	fxl.call("burst", spot, Color(0.98, 0.98, 1.0), 10 if gain >= GAIN_GOOD else 4, 30.0, 60.0, 0.6, 18.0)
	sound(&"cut", spot)
	while _collected >= HEAP_SIZE and _heap_count < MAX_HEAPS:
		_collected -= HEAP_SIZE
		_add_heap()
	_new_zone()
	if _heap_count >= MAX_HEAPS or _total_salt() <= 0.01:
		finish({"heaps": _heap_count, "perfect": _perfect, "misses": _misses}, 0.8)


func _total_salt() -> float:
	var t: float = 0.0
	for s in _salt:
		t += s
	return t


func _add_heap() -> void:
	var pos := Vector2(HEAP_X0 + HEAP_STEP * float(_heap_count), HEAP_ROW_Y)
	var h: Sprite2D = sprite(tex("heap"), pos, -3)
	h.scale = Vector2(1, 0.2)
	_heaps.append(h)
	_heap_count += 1
	fxl.call("burst", pos + Vector2(0, -8), Color(1.0, 1.0, 1.0), 12, 26.0, 40.0, 0.7, 20.0)
	sound(&"pick", pos)
	toast("Thêm một đống muối!", Color(0.9, 1.0, 0.95))


func _cancel_result() -> Dictionary:
	return {"cancelled": true, "heaps": _heap_count}


func _result_info(r: Dictionary) -> Array:
	var heaps: int = int(r.get("heaps", 0))
	if heaps <= 0:
		return ["CHƯA ĐƯỢC ĐỐNG NÀO", "Cào muối phải đều tay, canh nhịp mới gom được.", false]
	return ["CÀO XONG!", "Dựng được %d đống muối trắng (%d đường cào ngọt)." % [heaps, int(r.get("perfect", 0))], true]


func _update_status() -> void:
	set_status("Đống muối: %d/%d   ·   ô %d còn %d%%" % [_heap_count, MAX_HEAPS, _pan + 1, int(roundf(_salt[_pan] * 100.0))])


func _tick(delta: float) -> void:
	time_left -= delta
	_cool = maxf(0.0, _cool - delta)
	var speed: float = 1.1 + 0.08 * float(_heap_count)
	_cursor += _cursor_dir * speed * delta
	if _cursor >= 1.0:
		_cursor = 1.0
		_cursor_dir = -1.0
	elif _cursor <= 0.0:
		_cursor = 0.0
		_cursor_dir = 1.0
	if autopilot:
		_auto_t += delta
		if _salt[_pan] <= 0.01:
			for k in range(PANS):
				if _salt[k] > 0.01:
					press(&"left" if k < _pan else &"right")
					break
		elif _auto_t >= 0.35 and absf(_cursor - _zone_center) <= _zone_width * 0.3:
			_auto_t = 0.0
			press(&"confirm")
	if time_left <= 0.0 and running:
		finish({"heaps": _heap_count, "perfect": _perfect, "misses": _misses}, 0.6)
	_update_status()


func _animate(delta: float) -> void:
	_time += delta
	_mill.texture = frame("mill", 2, int(_time * 4.0) % 2)
	for i in range(_workers.size()):
		_workers[i].texture = frame("worker", 2, (int(_time * 1.6) + i) % 2)
	for i in range(PANS):
		_crystals[i].modulate.a = clampf(0.15 + _salt[i] * 0.85, 0.0, 1.0)
	for h in _heaps:
		h.scale.y = minf(1.0, h.scale.y + delta * 4.0)
	# bước qua ô kế
	var target: float = PAN_X[_pan]
	var walking: bool = absf(_hero_x - target) > 0.5
	_hero_x = move_toward(_hero_x, target, 140.0 * delta)
	_hero.position = Vector2(roundf(_hero_x), STAND_Y)
	if walking:
		_hero.texture = hero_texture(hero_walk(&"right" if target > _hero_x else &"left", _time))
	else:
		_hero.texture = hero_texture(8)
	_swing = maxf(0.0, _swing - delta)
	var t: float = _swing / 0.28
	_rake.position = Vector2(0, -14 + roundf(sin(t * PI) * 8.0))
	_rake.rotation = -0.4 * sin(t * PI)
	_bar.queue_redraw()


func _draw_bar() -> void:
	if phase != Phase.PLAY:
		return
	var r := Rect2(Vector2(_hero_x - 40, 118), Vector2(80, 7))
	_bar.draw_rect(r.grow(2), Color(0.2, 0.1, 0.05))
	_bar.draw_rect(r.grow(1), Color(0.85, 0.65, 0.3))
	_bar.draw_rect(r, Color(0.35, 0.2, 0.12))
	var z0: float = r.position.x + r.size.x * (_zone_center - _zone_width * 0.5)
	_bar.draw_rect(Rect2(Vector2(z0, r.position.y), Vector2(r.size.x * _zone_width, r.size.y)), Color(0.95, 0.8, 0.3))
	var zc: float = r.position.x + r.size.x * _zone_center
	_bar.draw_rect(Rect2(Vector2(zc - r.size.x * _zone_width * 0.18, r.position.y), Vector2(r.size.x * _zone_width * 0.36, r.size.y)),
		Color(1.0, 0.98, 0.8))
	var cx: float = roundf(r.position.x + r.size.x * _cursor)
	_bar.draw_rect(Rect2(Vector2(cx - 1, r.position.y - 3), Vector2(2, r.size.y + 6)), Color(0.85, 0.15, 0.1))
	# mũi tên trên ô đang đứng
	var ax: float = PAN_X[_pan]
	var ay: float = 132.0 + (1.0 if int(_time * 3.0) % 2 == 0 else 0.0)
	_bar.draw_colored_polygon(PackedVector2Array([Vector2(ax - 4, ay), Vector2(ax + 4, ay), Vector2(ax, ay + 4)]),
		Color(1.0, 0.85, 0.35))
