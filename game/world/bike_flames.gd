class_name BikeFlames
extends Node2D

## Lửa pô xăng lửa (độ xe – game/data/bike_parts.gd "fire"): các lưỡi lửa pixel phụt ra sau ống xả rồi tắt nhanh,
## lõi xanh tím → vàng → cam → khói đỏ thẫm. Toạ độ thế giới (top_level). Dùng chung cho bản đồ và tiệm độ xe.
## burst(world_pos, dir, big): dir = hướng phụt (đơn vị), big = phát rồ ga mạnh (lửa dài hơn).

const LIFE: float = 0.26
const MAX_FLAMES: int = 10
## Bước vẽ (px) – tiệm độ xe vẽ ×2 nên đặt pixel_size = 2.
var pixel_size: float = 1.0
var _flames: Array[Dictionary] = [] # {pos, dir, age, len}


func _ready() -> void:
	top_level = true


func burst(world_pos: Vector2, dir: Vector2, big: bool = false) -> void:
	if _flames.size() >= MAX_FLAMES:
		_flames.remove_at(0)
	var n: Vector2 = dir.normalized() if dir != Vector2.ZERO else Vector2.LEFT
	_flames.append({"pos": world_pos, "dir": n, "age": 0.0, "len": (16.0 if big else 9.0) + randf() * 4.0})
	queue_redraw()


func active() -> bool:
	return not _flames.is_empty()


func _process(delta: float) -> void:
	if _flames.is_empty():
		return
	for f in _flames:
		f["age"] += delta
	_flames = _flames.filter(func(f: Dictionary) -> bool: return f["age"] < LIFE)
	queue_redraw()


func _draw() -> void:
	var ps: float = pixel_size
	for f in _flames:
		var t: float = float(f["age"]) / LIFE
		var dir: Vector2 = f["dir"]
		var side := Vector2(-dir.y, dir.x)
		var length: float = float(f["len"]) * (0.55 + 0.45 * sin(minf(t * 2.2, 1.0) * PI * 0.5)) * (1.0 - t * 0.35)
		var origin: Vector2 = f["pos"]
		# từng "pixel" dọc lưỡi lửa: rộng ở gốc, nhọn ở ngọn; màu theo khoảng cách + tuổi
		var steps: int = int(length)
		for i in range(steps):
			var u: float = float(i) / maxf(length, 1.0)
			var half: float = (2.2 - u * 2.0) * (1.0 - t * 0.5)
			var wob: float = sin(float(i) * 0.9 + float(f["age"]) * 40.0) * 0.6 * u
			for k in range(-int(ceil(half)), int(ceil(half)) + 1):
				if absf(float(k)) > half + 0.25:
					continue
				var p: Vector2 = origin + dir * float(i) * ps + side * (float(k) + wob) * ps
				var col: Color
				var core: bool = absf(float(k)) < half * 0.5
				if u < 0.18 and core:
					col = Color(0.55, 0.62, 1.0) # lõi xanh
				elif u < 0.45:
					col = Color(1.0, 0.95, 0.55) if core else Color(1.0, 0.7, 0.2)
				elif u < 0.75:
					col = Color(1.0, 0.55, 0.12)
				else:
					col = Color(0.85, 0.22, 0.1)
				col.a = 1.0 - t * t
				draw_rect(Rect2((p / ps).floor() * ps, Vector2(ps, ps)), col)
