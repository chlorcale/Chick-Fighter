extends Node2D

## Cá, vịt bơi vòng vòng trong ao / ruộng nước / khúc kênh của chúng (vật thể rời, thay cho layer bản đồ chạy thẳng
## một đoạn rồi nhảy về chỗ cũ – nhìn như bơi khỏi ao). Dữ liệu: game/art/world_map/swimmers.json + swimmers_atlas.png
## (tools/art/world_map_swimmers.py). Node bản đồ gốc cùng tên bị ẩn (MapView.set_node_hidden).
## Mỗi con: chọn một điểm đích ngẫu nhiên trong mặt nạ vùng bơi, bơi tới (chậm dần khi gần), nghỉ một chút rồi đi tiếp;
## bước kế tiếp rơi ra ngoài mặt nạ thì đổi đích. Ảnh theo hướng: ảnh "dirs" cùng chiều, thiếu thì lật ảnh chiều kia.
## World tạo và gắn: pond_life.setup(map_view) (thêm vào lớp GroundFx – trên nền/mặt nước, dưới vật thể).

const DATA_PATH: String = "res://game/art/world_map/swimmers.json"
const ATLAS_PATH: String = "res://game/art/world_map/swimmers_atlas.png"
## Nhân tốc độ gốc (con vật trong tranh bơi khá nhanh) cho dáng thong thả.
const SPEED_SCALE: Vector2 = Vector2(0.3, 0.55)
const WAIT_DUCK: Vector2 = Vector2(0.4, 3.0)
const WAIT_FISH: Vector2 = Vector2(0.0, 1.2)
## Chỉ cập nhật con vật trong vùng nhìn thấy (+ lề) – ngoài vùng thì đứng yên, không tốn gì.
const VIEW_MARGIN: float = 160.0

var map_view: Node2D
var _items: Array[Dictionary] = []
var _rng := RandomNumberGenerator.new()
var _atlas: Texture2D


func setup(view: Node2D) -> void:
	map_view = view
	_rng.seed = 23111999
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	if not FileAccess.file_exists(DATA_PATH) or not ResourceLoader.exists(ATLAS_PATH):
		return
	var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(DATA_PATH))
	if typeof(data) != TYPE_DICTIONARY:
		return
	_atlas = load(ATLAS_PATH) as Texture2D
	var frame_ms: float = float(data.get("frame_ms", 80))
	for kind: Dictionary in data.get("kinds", []):
		_add(kind, frame_ms)
	if map_view != null and map_view.has_method("add_ground"):
		map_view.add_ground(self)


func _add(k: Dictionary, frame_ms: float) -> void:
	var name_s: String = String(k.get("name", ""))
	if map_view != null and map_view.has_method("has_node_named") and map_view.has_node_named(name_s):
		map_view.set_node_hidden(name_s, true)
	var rects: Array[Rect2] = []
	for f: Array in k.get("frames", []):
		rects.append(Rect2(f[0], f[1], f[2], f[3]))
	if rects.is_empty():
		return
	var dirs: Array = k.get("dirs", [])
	var right: Array[int] = []
	var left: Array[int] = []
	for i in rects.size():
		var d: int = int(dirs[i]) if i < dirs.size() else 0
		if d > 0:
			right.append(i)
		elif d < 0:
			left.append(i)
	if right.is_empty() and left.is_empty():
		for i in rects.size():
			right.append(i)
	var reg: Array = k.get("region", [0, 0, 1, 1])
	var mask: PackedStringArray = PackedStringArray(k.get("mask", []))
	var sprite := Sprite2D.new()
	sprite.texture = _atlas
	sprite.region_enabled = true
	sprite.region_rect = rects[0]
	sprite.centered = true
	add_child(sprite)
	var start := Vector2(k.get("start", [reg[0], reg[1]])[0], k.get("start", [reg[0], reg[1]])[1])
	var fish: bool = String(k.get("kind", "duck")) == "fish"
	var item := {
		"sprite": sprite, "rects": rects, "right": right, "left": left, "fish": fish,
		"origin": Vector2(reg[0], reg[1]), "cell": int(k.get("cell", 4)), "mask": mask,
		"speed": float(k.get("speed", 20.0)) * _rng.randf_range(SPEED_SCALE.x, SPEED_SCALE.y),
		"frame_time": frame_ms / 1000.0 * (1.6 if fish else 2.0),
		"pos": start, "target": start, "wait": _rng.randf_range(0.0, 2.0), "face": 1 if not right.is_empty() else -1,
		"anim_t": _rng.randf() * 2.0, "anim_i": 0,
	}
	if not _inside(item, start):
		var p: Variant = _random_point(item)
		if p != null:
			item["pos"] = p
			item["target"] = p
	sprite.position = item["pos"]
	_items.append(item)
	_apply_frame(item)


func _inside(item: Dictionary, p: Vector2) -> bool:
	var mask: PackedStringArray = item["mask"]
	if mask.is_empty():
		return true
	var c: int = item["cell"]
	var local: Vector2 = p - item["origin"]
	var gy: int = int(floor(local.y / c))
	var gx: int = int(floor(local.x / c))
	if gy < 0 or gy >= mask.size() or gx < 0 or gx >= mask[gy].length():
		return false
	return mask[gy].unicode_at(gx) == 49 # "1"


func _random_point(item: Dictionary) -> Variant:
	var mask: PackedStringArray = item["mask"]
	if mask.is_empty():
		return null
	var c: int = item["cell"]
	for _i in 40:
		var gy: int = _rng.randi_range(0, mask.size() - 1)
		var row: String = mask[gy]
		if row.is_empty():
			continue
		var gx: int = _rng.randi_range(0, row.length() - 1)
		if row.unicode_at(gx) == 49:
			return item["origin"] + Vector2((gx + 0.5) * c, (gy + 0.5) * c)
	return null


## Đích mới ưu tiên gần chỗ đang đứng (bơi vòng vòng quanh ao thay vì băng qua cả ao mỗi lần).
func _pick_target(item: Dictionary) -> void:
	var best: Variant = null
	for _i in 4:
		var p: Variant = _random_point(item)
		if p == null:
			break
		if best == null or (p as Vector2).distance_to(item["pos"]) < (best as Vector2).distance_to(item["pos"]):
			best = p
		if _rng.randf() < 0.35:
			break
	if best != null:
		item["target"] = best


func _process(delta: float) -> void:
	if _items.is_empty():
		return
	var view := Rect2()
	if map_view != null and map_view.has_method("visible_map_rect"):
		view = map_view.visible_map_rect().grow(VIEW_MARGIN)
	for item in _items:
		var pos: Vector2 = item["pos"]
		if view.size != Vector2.ZERO and not view.has_point(pos):
			continue
		_step(item, delta)


func _step(item: Dictionary, delta: float) -> void:
	var pos: Vector2 = item["pos"]
	var moving: bool = false
	if item["wait"] > 0.0:
		item["wait"] = float(item["wait"]) - delta
		if item["wait"] <= 0.0:
			_pick_target(item)
	else:
		var to: Vector2 = item["target"] - pos
		var dist: float = to.length()
		if dist < 1.5:
			var w: Vector2 = WAIT_FISH if item["fish"] else WAIT_DUCK
			item["wait"] = _rng.randf_range(w.x, w.y)
			if item["wait"] <= 0.0:
				_pick_target(item)
		else:
			var spd: float = float(item["speed"]) * clampf(dist / 24.0, 0.45, 1.0)
			var nxt: Vector2 = pos + to / dist * minf(spd * delta, dist)
			if _inside(item, nxt):
				item["pos"] = nxt
				moving = true
				if absf(to.x) > 0.4:
					item["face"] = 1 if to.x > 0.0 else -1
			else:
				_pick_target(item)
	# hoạt hình: đang bơi thì đổi khung đều, nghỉ thì chậm gấp ba
	item["anim_t"] = float(item["anim_t"]) + delta * (1.0 if moving else 0.33)
	var ft: float = item["frame_time"]
	if item["anim_t"] >= ft:
		item["anim_t"] = fmod(float(item["anim_t"]), ft)
		item["anim_i"] = int(item["anim_i"]) + 1
	var bob: float = sin(float(Time.get_ticks_msec()) * 0.004 + pos.x) * (0.0 if item["fish"] else 0.5)
	(item["sprite"] as Sprite2D).position = (item["pos"] as Vector2).round() + Vector2(0, roundf(bob))
	_apply_frame(item)


func _apply_frame(item: Dictionary) -> void:
	var sprite: Sprite2D = item["sprite"]
	var face: int = item["face"]
	var list: Array[int] = item["right"] if face > 0 else item["left"]
	var flip: bool = false
	if list.is_empty():
		list = item["left"] if face > 0 else item["right"]
		flip = true
	if list.is_empty():
		return
	var rects: Array[Rect2] = item["rects"]
	sprite.region_rect = rects[list[int(item["anim_i"]) % list.size()]]
	sprite.flip_h = flip


## Số con đang có (test).
func count() -> int:
	return _items.size()


## Mọi con còn trong vùng bơi của nó? (test)
func all_inside() -> bool:
	for item in _items:
		if not _inside(item, item["pos"]) and not (item["mask"] as PackedStringArray).is_empty():
			return false
	return true
