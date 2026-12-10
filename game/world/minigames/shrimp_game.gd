extends "res://game/world/minigames/minigame.gd"

## TRANG AO TÔM (mở rộng v6): nhìn từ trên xuống – mặt ao xanh rêu, bờ đất, chòi canh, máy sục khí quạt nước trắng xoá.
## Tôm đất, cá rô lội lờ đờ; thấy vợt tới gần thì búng đi. [W/A/S/D] lùa vợt, [E] chụp xuống: vợt trúng con nào là
## bắt con đó (tôm nhỏ, lẹ; cá to, chậm). Chụp xong phải nhấc vợt lên một chút mới chụp tiếp. TIME_LIMIT giây.
## Kết quả: {shrimp, fish, scoops}.

const TIME_LIMIT: float = 30.0
const POND: Rect2 = Rect2(30, 44, 324, 138)
const NET_SPEED: float = 120.0
const NET_RADIUS: float = 13.0
const SCOOP_TIME: float = 0.45
const FLEE_RADIUS: float = 28.0
const SHRIMP_COUNT: int = 9
const FISH_COUNT: int = 3
const HERO_POS: Vector2 = Vector2(192, 212)

var _critters: Array[Dictionary] = []   # {sprite, kind, pos, vel, turn, flee}
var _net: Sprite2D
var _net_pos: Vector2 = Vector2(192, 120)
var _scoop: float = 0.0
var _hero: Sprite2D
var _aerator: Sprite2D
var _pole: Node2D
var _shrimp: int = 0
var _fish: int = 0
var _scoops: int = 0
var _time: float = 0.0
var _ripple_t: float = 0.0
var _auto_t: float = 0.0


func _page() -> String:
	return "shrimp"


func _intro() -> Array:
	return ["KÉO VỢT AO TÔM", "Anh Hai cho mượn vợt – lùa bắt tôm đất với cá rô!\n\n[W/A/S/D] đưa vợt tới chỗ tôm cá, nhấn [E] chụp xuống. Tôm nhỏ mà lẹ, thấy vợt là búng đi; cá rô to, chậm hơn.\nBắt được bao nhiêu mang về bấy nhiêu. Chụp trong %d giây!" % int(TIME_LIMIT)]


func _hint_text() -> String:
	return "[W/A/S/D] Lùa vợt   ·   [E] Chụp   ·   [Esc] Nghỉ"


func _ambience() -> Dictionary:
	return {&"river": 0.5, &"birds": 0.3, &"leaves": 0.2}


func _build() -> void:
	backdrop("bg")
	_aerator = sprite(frame("aerator", 2, 0), Vector2(318, 70), -4)
	for i in range(SHRIMP_COUNT):
		_spawn(&"shrimp")
	for i in range(FISH_COUNT):
		_spawn(&"fish")
	_pole = Node2D.new()
	_pole.z_index = 4
	_pole.draw.connect(_draw_pole)
	add_child(_pole)
	_net = Sprite2D.new()
	_net.texture = frame("net", 2, 0)
	_net.z_index = 5
	add_child(_net)
	_hero = hero_sprite(HERO_POS, 8, 6)


func _spawn(kind: StringName) -> void:
	var item_name: String = "shrimp" if kind == &"shrimp" else "fish"
	var s := Sprite2D.new()
	s.texture = frame(item_name, 2, 0)
	s.z_index = -2
	add_child(s)
	var pos := Vector2(randf_range(POND.position.x + 10, POND.end.x - 10), randf_range(POND.position.y + 10, POND.end.y - 10))
	var speed: float = 22.0 if kind == &"shrimp" else 14.0
	var ang: float = randf() * TAU
	_critters.append({"sprite": s, "kind": kind, "pos": pos, "vel": Vector2(cos(ang), sin(ang)) * speed, "turn": randf_range(0.6, 2.0),
		"flee": 0.0, "name": item_name})


func _start() -> void:
	time_left = TIME_LIMIT
	_update_status()


func _on_action(action: StringName) -> void:
	if action == &"confirm" and _scoop <= 0.0:
		_scoop = SCOOP_TIME
		_scoops += 1
		sound(&"splash", _net_pos)
		fxl.call("splash", _net_pos, 8)
		fxl.call("ripple", _net_pos, 12.0, 0.8)
		var caught: Array[Dictionary] = []
		for c in _critters:
			var r: float = NET_RADIUS + (2.0 if StringName(c["kind"]) == &"fish" else 0.0)
			if (c["pos"] as Vector2).distance_to(_net_pos) <= r:
				caught.append(c)
		for c in caught:
			_critters.erase(c)
			(c["sprite"] as Sprite2D).queue_free()
			if StringName(c["kind"]) == &"shrimp":
				_shrimp += 1
			else:
				_fish += 1
			_spawn(StringName(c["kind"]))
		if not caught.is_empty():
			sound(&"catch", _net_pos)
			toast("Dính %d con!" % caught.size() if caught.size() > 1 else "Dính rồi!", Color(0.8, 1.0, 0.9))
		# tôm gần đó giật mình búng đi
		for c in _critters:
			if (c["pos"] as Vector2).distance_to(_net_pos) <= FLEE_RADIUS * 1.6:
				c["flee"] = 0.6


func _cancel_result() -> Dictionary:
	return {"cancelled": true, "shrimp": _shrimp, "fish": _fish}


func _result_info(r: Dictionary) -> Array:
	var s: int = int(r.get("shrimp", 0))
	var f: int = int(r.get("fish", 0))
	if s + f <= 0:
		return ["TRẬT HẾT RỒI", "Tôm lẹ lắm, đưa vợt chặn đầu rồi hẵng chụp.", false]
	return ["KÉO XONG!", "Bắt được %d con tôm đất, %d con cá rô." % [s, f], true]


func _update_status() -> void:
	set_status("Tôm: %d   ·   Cá rô: %d" % [_shrimp, _fish])


func _tick(delta: float) -> void:
	time_left -= delta
	_scoop = maxf(0.0, _scoop - delta)
	var move := Vector2.ZERO
	if held(&"left"):
		move.x -= 1.0
	if held(&"right"):
		move.x += 1.0
	if held(&"up"):
		move.y -= 1.0
	if held(&"down"):
		move.y += 1.0
	if autopilot:
		move = _auto_move(delta)
	if move != Vector2.ZERO and _scoop <= SCOOP_TIME * 0.4:
		_net_pos += move.normalized() * NET_SPEED * delta
	_net_pos = _net_pos.clamp(POND.position + Vector2(6, 6), POND.end - Vector2(6, 6))
	_move_critters(delta)
	if time_left <= 0.0 and running:
		finish({"shrimp": _shrimp, "fish": _fish, "scoops": _scoops}, 0.6)
	_update_status()


func _auto_move(delta: float) -> Vector2:
	var best: Dictionary = {}
	var best_d: float = 9999.0
	for c in _critters:
		var d: float = (c["pos"] as Vector2).distance_to(_net_pos)
		if d < best_d:
			best_d = d
			best = c
	if best.is_empty():
		return Vector2.ZERO
	_auto_t += delta
	if best_d <= NET_RADIUS * 0.7 and _scoop <= 0.0 and _auto_t > 0.25:
		_auto_t = 0.0
		press(&"confirm")
		return Vector2.ZERO
	return (best["pos"] as Vector2) - _net_pos


func _move_critters(delta: float) -> void:
	for c in _critters:
		var pos: Vector2 = c["pos"]
		var vel: Vector2 = c["vel"]
		var shrimp: bool = StringName(c["kind"]) == &"shrimp"
		c["turn"] = float(c["turn"]) - delta
		if float(c["turn"]) <= 0.0:
			c["turn"] = randf_range(0.6, 2.2)
			var ang: float = randf() * TAU
			vel = Vector2(cos(ang), sin(ang)) * (22.0 if shrimp else 14.0)
		var to_net: Vector2 = pos - _net_pos
		if to_net.length() < FLEE_RADIUS and _scoop <= 0.0 and randf() < (0.9 if shrimp else 0.35) * delta * 4.0:
			c["flee"] = 0.35
		if float(c["flee"]) > 0.0:
			c["flee"] = float(c["flee"]) - delta
			var away: Vector2 = to_net.normalized() if to_net.length() > 0.1 else Vector2.RIGHT
			vel = away * (95.0 if shrimp else 45.0)
		elif vel.length() > (22.0 if shrimp else 14.0):
			vel = vel.normalized() * (22.0 if shrimp else 14.0)
		pos += vel * delta
		if pos.x < POND.position.x + 6 or pos.x > POND.end.x - 6:
			vel.x = -vel.x
		if pos.y < POND.position.y + 6 or pos.y > POND.end.y - 6:
			vel.y = -vel.y
		pos = pos.clamp(POND.position + Vector2(6, 6), POND.end - Vector2(6, 6))
		c["pos"] = pos
		c["vel"] = vel


func _animate(delta: float) -> void:
	_time += delta
	_aerator.texture = frame("aerator", 2, int(_time * 8.0) % 2)
	for c in _critters:
		var s: Sprite2D = c["sprite"]
		var vel: Vector2 = c["vel"]
		s.position = (c["pos"] as Vector2).round()
		s.texture = frame(String(c["name"]), 2, int(_time * (10.0 if float(c["flee"]) > 0.0 else 4.0)) % 2)
		if absf(vel.x) > 0.5:
			s.flip_h = vel.x < 0.0
	_net.position = _net_pos.round()
	_net.texture = frame("net", 2, 1 if _scoop > SCOOP_TIME * 0.4 else 0)
	_ripple_t -= delta
	if _ripple_t <= 0.0:
		_ripple_t = 0.7
		fxl.call("ripple", Vector2(318, 78) + Vector2(randf_range(-10, 10), randf_range(-4, 6)), 10.0, 1.0)
	_pole.queue_redraw()


func _draw_pole() -> void:
	var hand: Vector2 = HERO_POS + Vector2(4, -30)
	var tip: Vector2 = _net_pos + Vector2(0, 4)
	_pole.draw_line(hand, tip, Color(0.35, 0.22, 0.1), 2.0)
	_pole.draw_line(hand + Vector2(0, -1), tip + Vector2(0, -1), Color(0.65, 0.45, 0.22), 1.0)
