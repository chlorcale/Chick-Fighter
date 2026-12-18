extends Node2D
@warning_ignore_start("integer_division") # chia nguyên có chủ ý (ô lưới, nhịp, frame…)

## Người đi chợ ở Chợ Bình Kê và kè chợ nổi: đi lang thang theo mạng lối đi (game/art/world_map/market_lanes.json,
## dựng sẵn bởi tools/art/build_world_map.py: điểm lưới 12 px ở lối trống, nối 4 hướng), dừng xem hàng ở các điểm
## sát sạp. Không chặn người chơi (nhẹ, Y-sort chung với người chơi qua MapView.add_actor); né người chơi: điểm kế
## tiếp quá gần người chơi thì đứng chờ hoặc rẽ lối khác, nên không bao giờ dồn người chơi vào góc.
## Ảnh: game/art/world_map/shoppers.png – mỗi hàng một người (NPC của bản đồ, đổi màu áo), 4 khung
## (đứng, bước trái, nhún, bước phải), ô 24×46, gốc ở chân (12, 45).
## Chợ vãn theo giờ (open_share): ngày đông đủ; 17:00 → 19:00 vãn dần còn ~40%, 21:00 ~15%, khuya chỉ 1–2 người;
## 4:00–6:30 đông lại (chợ sớm). Mỗi người có thứ hạng cố định (_rank) → ai về trước/ra sau luôn như nhau theo giờ,
## hiện/ẩn mờ dần (không nhấp nháy). Người ẩn vẫn đi tiếp (mô phỏng không đổi), chỉ không vẽ.
## (2026-12-17) Hình 4 hướng + áo mưa (game/world/npc_walk.gd, hàng "shopper_<biến thể>"), khung bước theo quãng
## đường. Mưa: chợ vãn còn ~35 %, ai còn lại mặc áo mưa. Không dừng xem hàng / ít đi qua chỗ mái che, sạp vẽ đè lên chân
## (npc_occlude.png) → hết cảnh người cụt nửa sau mái che.

const SHEET: Texture2D = preload("res://game/art/world_map/shoppers.png")
const NpcWalk := preload("res://game/world/npc_walk.gd")
## Mưa: phần người đi chợ còn ở lại (số kia về).
const RAIN_SHARE: float = 0.35
const LANES_PATH: String = "res://game/art/world_map/market_lanes.json"
const CELL: Vector2i = Vector2i(24, 46)
const FOOT: Vector2 = Vector2(12, 45)
const COUNT: int = 46
const AVOID_RADIUS: float = 14.0
const ACTIVE_MARGIN: float = 260.0
## Tốc độ hiện/ẩn mờ (alpha / giây).
const FADE_SPEED: float = 1.2

var world: Node
var rng := RandomNumberGenerator.new()
var nodes: PackedVector2Array = PackedVector2Array()
var links: Array[PackedInt32Array] = []
var browse: Dictionary = {}
var people: Array[Dictionary] = []
var _variants: int = 1
var _four_way: bool = false
var _rain: bool = false
var _rain_check: float = 0.0


func _ready() -> void:
	rng.seed = 20261117
	var file := FileAccess.open(LANES_PATH, FileAccess.READ)
	if file == null:
		push_warning("MarketCrowd: thiếu %s" % LANES_PATH)
		return
	var data: Dictionary = JSON.parse_string(file.get_as_text())
	for p in data["nodes"]:
		nodes.append(Vector2(p[0], p[1]))
	links.resize(nodes.size())
	for i in range(nodes.size()):
		links[i] = PackedInt32Array()
	for pair in data["links"]:
		links[int(pair[0])].append(int(pair[1]))
		links[int(pair[1])].append(int(pair[0]))
	for i in data["browse"]:
		browse[int(i)] = true
	_variants = maxi(1, SHEET.get_height() / CELL.y)
	_four_way = NpcWalk.has_row("shopper_0")
	_rain = NpcWalk.raining()
	if nodes.is_empty():
		return
	var used: Dictionary = {}
	for k in range(COUNT):
		var start: int = rng.randi() % nodes.size()
		for attempt in range(20):
			if not used.has(start) and links[start].size() > 0:
				break
			start = rng.randi() % nodes.size()
		used[start] = true
		_spawn(k, start)
	var share: float = _share()
	for person in people:
		_fade(person, share, 0.0)   # vào World lúc tối: chợ đã vãn sẵn, không mờ dần từ đông


func _spawn(k: int, start: int) -> void:
	var sprite := Sprite2D.new()
	sprite.texture = NpcWalk.sheet() if _four_way else SHEET
	sprite.centered = false
	sprite.region_enabled = true
	sprite.offset = -NpcWalk.foot() if _four_way else -FOOT
	sprite.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	sprite.position = nodes[start]
	var person: Dictionary = {
		"sprite": sprite, "at": start, "prev": -1, "next": start, "pos": nodes[start],
		"wait": rng.randf_range(0.0, 3.0), "variant": k % _variants, "speed": rng.randf_range(15.0, 26.0),
		"anim": rng.randf() * 4.0, "dir": Vector2.ZERO, "face": NpcWalk.Dir.DOWN, "dist": 0.0, "key": -1,
		"rank": (float((k * 29) % COUNT) + 0.5) / float(COUNT), "alpha": 1.0,
	}
	people.append(person)
	_apply_frame(person, -1 if _four_way else 0)
	if world != null and world.get("map_view") != null:
		world.map_view.add_actor(sprite)
	else:
		add_child(sprite)


func _process(delta: float) -> void:
	step(delta)


## Một bước mô phỏng (test gọi trực tiếp với delta cố định).
func step(delta: float) -> void:
	if people.is_empty():
		return
	var player_pos: Vector2 = Vector2(-9999, -9999)
	var view := Rect2(-1e9, -1e9, 2e9, 2e9)
	if world != null and world.get("player") != null:
		player_pos = world.player.position
		if world.get("map_view") != null:
			view = world.map_view.visible_map_rect().grow(ACTIVE_MARGIN)
	_rain_check -= delta
	if _rain_check <= 0.0:
		_rain_check = 1.0
		var r: bool = NpcWalk.raining()
		if r != _rain:
			_rain = r
			for person in people:
				person["key"] = -1
	var share: float = _share()
	for person in people:
		_update_person(person, delta, player_pos, view)
		_fade(person, share, delta)


## Phần người còn ở chợ: theo giờ, mưa thì vãn bớt.
func _share() -> float:
	return open_share(GameState.minutes) * (RAIN_SHARE if _rain else 1.0)


## Tỉ lệ người đi chợ còn ở chợ theo phút trong ngày (0..1), nội suy tuyến tính giữa các mốc – cố định theo giờ.
static func open_share(minute: int) -> float:
	const KEYS: Array = [
		[0, 0.04], [4 * 60, 0.04], [5 * 60, 0.6], [6 * 60 + 30, 1.0], [17 * 60, 1.0], [19 * 60, 0.4],
		[21 * 60, 0.15], [22 * 60 + 30, 0.04], [24 * 60, 0.04],
	]
	var m: int = posmod(minute, 1440)
	for i in range(KEYS.size() - 1):
		var a: Array = KEYS[i]
		var b: Array = KEYS[i + 1]
		if m >= int(a[0]) and m <= int(b[0]):
			return lerpf(float(a[1]), float(b[1]), float(m - int(a[0])) / maxf(1.0, float(int(b[0]) - int(a[0]))))
	return 1.0


func _fade(person: Dictionary, share: float, delta: float) -> void:
	var target: float = 1.0 if float(person["rank"]) < share else 0.0
	var a: float = float(person["alpha"])
	if a == target:
		return
	a = move_toward(a, target, FADE_SPEED * delta if delta > 0.0 else 1.0)
	person["alpha"] = a
	var sprite: Sprite2D = person["sprite"]
	sprite.modulate.a = a
	sprite.visible = a > 0.01


## Số người đi chợ đang hiện (test).
func visible_count() -> int:
	var n: int = 0
	for person in people:
		if (person["sprite"] as Sprite2D).visible:
			n += 1
	return n


func _update_person(person: Dictionary, delta: float, player_pos: Vector2, view: Rect2) -> void:
	var sprite: Sprite2D = person["sprite"]
	if float(person["wait"]) > 0.0:
		person["wait"] = float(person["wait"]) - delta
		if view.has_point(person["pos"]):
			if _four_way:
				_apply_frame(person, -1)
			else:
				# đứng xem hàng: thỉnh thoảng nhún
				_apply_frame(person, 2 if fmod(float(person["anim"]) + float(person["wait"]), 2.6) < 0.3 else 0)
		return
	var target: Vector2 = nodes[int(person["next"])]
	var pos: Vector2 = person["pos"]
	if pos.distance_to(target) < 0.5:
		_arrive(person, player_pos)
		return
	if target.distance_to(player_pos) < AVOID_RADIUS or pos.distance_to(player_pos) < AVOID_RADIUS * 0.8 \
			and (target - pos).dot(player_pos - pos) > 0.0:
		# người chơi chắn lối: đứng chờ một chút rồi đổi hướng (quay lại điểm cũ)
		person["wait"] = rng.randf_range(0.3, 0.8)
		var back: int = int(person["at"])
		person["at"] = int(person["next"])
		person["next"] = back
		return
	var before: Vector2 = pos
	pos = pos.move_toward(target, float(person["speed"]) * delta)
	person["dist"] = float(person["dist"]) + before.distance_to(pos)
	person["pos"] = pos
	person["dir"] = (target - pos).normalized()
	person["anim"] = float(person["anim"]) + delta * 7.0
	if view.has_point(pos):
		sprite.position = pos.round()
		if _four_way:
			person["face"] = NpcWalk.dir_from(person["dir"], int(person["face"]))
			_apply_frame(person, NpcWalk.walk_frame(float(person["dist"])))
		else:
			sprite.flip_h = (person["dir"] as Vector2).x < -0.1
			_apply_frame(person, [1, 2, 3, 0][int(person["anim"]) % 4])
	else:
		sprite.position = pos.round()


func _arrive(person: Dictionary, player_pos: Vector2) -> void:
	var here: int = int(person["next"])
	person["prev"] = int(person["at"])
	person["at"] = here
	if browse.has(here) and rng.randf() < 0.35 and not NpcWalk.occluded(nodes[here]):
		person["wait"] = rng.randf_range(1.5, 5.0)
		_apply_frame(person, -1 if _four_way else 0)
	var options: PackedInt32Array = links[here]
	if options.is_empty():
		return
	var prev: int = int(person["prev"])
	var dir: Vector2 = person["dir"]
	var best: int = options[rng.randi() % options.size()]
	# ưu tiên đi thẳng, tránh quay đầu (trừ ngõ cụt)
	var straight: Array[int] = []
	var others: Array[int] = []
	for o in options:
		if o == prev and options.size() > 1:
			continue
		if nodes[o].distance_to(player_pos) < AVOID_RADIUS:
			continue
		if NpcWalk.occluded(nodes[o]) and rng.randf() < 0.85:
			continue # lối sau mái che/sạp: hầu như không vào (chân bị che)
		if (nodes[o] - nodes[here]).normalized().dot(dir) > 0.7:
			straight.append(o)
		else:
			others.append(o)
	if not straight.is_empty() and rng.randf() < 0.7:
		best = straight[rng.randi() % straight.size()]
	elif not others.is_empty():
		best = others[rng.randi() % others.size()]
	elif not straight.is_empty():
		best = straight[0]
	person["next"] = best


## frame: khung bước 0–3 (hình 4 hướng; −1 = đứng), hoặc khung của shoppers.png cũ.
func _apply_frame(person: Dictionary, frame: int) -> void:
	var sprite: Sprite2D = person["sprite"]
	if _four_way:
		var f: int = 1 if frame < 0 else frame
		var key: int = int(person["face"]) * 8 + f * 2 + int(_rain)
		if int(person["key"]) == key:
			return
		person["key"] = key
		sprite.region_rect = NpcWalk.region("shopper_%d" % int(person["variant"]), int(person["face"]), f, _rain)
		return
	sprite.region_rect = Rect2(frame * CELL.x, int(person["variant"]) * CELL.y, CELL.x, CELL.y)


## Vị trí chân hiện tại của mọi người đi chợ (test).
func positions() -> PackedVector2Array:
	var out := PackedVector2Array()
	for person in people:
		out.append(person["pos"])
	return out
