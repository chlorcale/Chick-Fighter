class_name BattleFx
extends Node2D

## Hiệu ứng thị giác trong trận: tia trúng đòn, khiên đỡ, lông bay, bụi, vòng sóng va chạm.
## Không tham gia logic trận (GDD 4.11: hiệu ứng lông bay chỉ là hình ảnh).

## Tốc độ hiệu ứng (quay chậm khi K.O.; chỉ hình ảnh).
var time_scale: float = 1.0:
	set(value):
		time_scale = value
		for child in get_children():
			if child is CPUParticles2D:
				(child as CPUParticles2D).speed_scale = value
var _bursts: Array[Dictionary] = []
## Cỡ một "pixel" của vụ nổ (px trận ≈ 1,5 px art của gà) – nổ vuông vức hợp với sprite.
const BLAST_PX: float = 3.0
const BLAST_WHITE: Color = Color(1.0, 0.98, 0.85)
const BLAST_YELLOW: Color = Color(1.0, 0.86, 0.3)
const BLAST_ORANGE: Color = Color(1.0, 0.52, 0.12)
const BLAST_RED: Color = Color(0.78, 0.2, 0.08)
const BLAST_DARK: Color = Color(0.42, 0.1, 0.06)
const SMOKE: Color = Color(0.32, 0.29, 0.31)
const SMOKE_LIGHT: Color = Color(0.5, 0.46, 0.46)
var _feather_texture: Texture2D
var _dust_texture: Texture2D


func _ready() -> void:
	z_index = 5
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_feather_texture = _pixel_texture(PackedStringArray([
		"..##", ".###", "###.", "##..",
	]))
	_dust_texture = _pixel_texture(PackedStringArray([
		".##.", "####", "####", ".##.",
	]))


func _pixel_texture(rows: PackedStringArray) -> Texture2D:
	var image := Image.create(rows[0].length(), rows.size(), false, Image.FORMAT_RGBA8)
	for y in range(rows.size()):
		for x in range(rows[y].length()):
			image.set_pixel(x, y, Color.WHITE if rows[y][x] == "#" else Color(0, 0, 0, 0))
	return ImageTexture.create_from_image(image)


## kind: 0 light, 1 heavy, 2 special, 3 block, 4 clash.
## scale: to theo sát thương (tia lớn hơn, nhiều lông hơn ở đòn nặng).
func hit_spark(pos: Vector2, kind: int, direction: int, scl: float = 1.0) -> void:
	var colors: Array[Color] = [Color(1.0, 0.95, 0.6), Color(1.0, 0.7, 0.25), Color(1.0, 0.95, 0.35),
		Color(0.55, 0.8, 1.0), Color(1.0, 1.0, 1.0)]
	var sizes: Array[float] = [34.0, 54.0, 86.0, 40.0, 70.0]
	var lives: Array[float] = [0.16, 0.22, 0.34, 0.16, 0.28]
	_bursts.append({"pos": pos, "kind": kind, "dir": direction, "t": 0.0, "life": lives[kind] * (0.8 + 0.2 * scl),
		"size": sizes[kind] * scl, "color": colors[kind], "seed": randi()})
	if kind <= 2:
		feathers(pos, int(float(5 + kind * 6) * scl), direction)
	if kind == 2 and scl > 1.4:
		feathers(pos + Vector2(0, -30), 10, -direction)


func feathers(pos: Vector2, amount: int, direction: int) -> void:
	var p := CPUParticles2D.new()
	p.texture = _feather_texture
	p.one_shot = true
	p.emitting = false
	p.amount = amount
	p.lifetime = 0.9
	p.explosiveness = 0.95
	p.position = pos
	p.direction = Vector2(float(direction), -0.8)
	p.spread = 70.0
	p.initial_velocity_min = 120.0
	p.initial_velocity_max = 320.0
	p.gravity = Vector2(0, 520)
	p.damping_min = 80.0
	p.damping_max = 140.0
	p.angular_velocity_min = -400.0
	p.angular_velocity_max = 400.0
	p.scale_amount_min = 2.0
	p.scale_amount_max = 3.0
	var ramp := Gradient.new()
	ramp.set_color(0, Color(0.85, 0.25, 0.1))
	ramp.set_color(1, Color(0.15, 0.2, 0.22, 0.0))
	ramp.add_point(0.4, Color(0.95, 0.6, 0.2))
	p.color_ramp = ramp
	add_child(p)
	p.speed_scale = time_scale
	p.emitting = true
	get_tree().create_timer(1.2 / maxf(time_scale, 0.1)).timeout.connect(p.queue_free)


## Sóng chấn lớn (Địa Chấn, Thái Sơn Áp Đỉnh): vòng sóng dẹt trên mặt đất, nứt đất, đá văng, bụi.
func quake(pos: Vector2, radius: float) -> void:
	_bursts.append({"pos": pos, "kind": 5, "dir": 1, "t": 0.0, "life": 0.9, "size": radius,
		"color": Color(1.0, 0.85, 0.5), "seed": randi()})
	dust(pos + Vector2(-radius * 0.4, 0), 10, -1.0)
	dust(pos + Vector2(radius * 0.4, 0), 10, 1.0)
	dust(pos, 14)
	rocks(pos, 8 + int(radius / 60.0))


## Sóng chấn ngắn phía trước (Dậm Chân).
func shock(pos: Vector2, width: float, direction: int) -> void:
	_bursts.append({"pos": pos, "kind": 6, "dir": direction, "t": 0.0, "life": 0.35, "size": width,
		"color": Color(1.0, 0.9, 0.6), "seed": randi()})
	dust(pos, 8, float(direction))


## Tàn lửa bay lên (bỏng, phun lửa, cước lửa).
func embers(pos: Vector2, amount: int = 8) -> void:
	var p := CPUParticles2D.new()
	p.texture = _dust_texture
	p.one_shot = true
	p.amount = amount
	p.lifetime = 0.7
	p.explosiveness = 0.8
	p.position = pos
	p.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	p.emission_rect_extents = Vector2(26, 30)
	p.direction = Vector2(0, -1)
	p.spread = 25.0
	p.initial_velocity_min = 40.0
	p.initial_velocity_max = 120.0
	p.gravity = Vector2(0, -60)
	p.scale_amount_min = 1.5
	p.scale_amount_max = 3.0
	var ramp := Gradient.new()
	ramp.set_color(0, Color(1.0, 0.9, 0.4, 1.0))
	ramp.add_point(0.5, Color(1.0, 0.45, 0.1, 0.9))
	ramp.set_color(ramp.get_point_count() - 1, Color(0.4, 0.1, 0.05, 0.0))
	p.color_ramp = ramp
	p.speed_scale = time_scale
	add_child(p)
	p.emitting = true
	get_tree().create_timer(1.0).timeout.connect(p.queue_free)


## Vụ nổ (trứng bom, thuốc nổ): quả cầu lửa PIXEL (ô vuông, viền răng cưa, lớp màu như art) + vòng sóng chấm + khói
## ô vuông bốc lên + đá văng.
func explosion(pos: Vector2, radius: float) -> void:
	_bursts.append({"pos": (pos / BLAST_PX).round() * BLAST_PX, "kind": 7, "dir": 1, "t": 0.0, "life": 0.7, "size": radius,
		"color": Color(1.0, 0.7, 0.25), "seed": randi()})
	embers(pos, 16)
	dust(Vector2(pos.x, 0), 14)
	rocks(Vector2(pos.x, 0), 6)


func rocks(pos: Vector2, amount: int) -> void:
	var p := CPUParticles2D.new()
	p.texture = _dust_texture
	p.one_shot = true
	p.amount = amount
	p.lifetime = 0.8
	p.explosiveness = 0.95
	p.position = pos
	p.direction = Vector2(0, -1)
	p.spread = 60.0
	p.initial_velocity_min = 180.0
	p.initial_velocity_max = 380.0
	p.gravity = Vector2(0, 1100)
	p.scale_amount_min = 2.0
	p.scale_amount_max = 3.5
	p.color = Color(0.45, 0.36, 0.26)
	add_child(p)
	p.emitting = true
	get_tree().create_timer(1.0).timeout.connect(p.queue_free)


func dust(pos: Vector2, amount: int = 8, spread_x: float = 1.0) -> void:
	var p := CPUParticles2D.new()
	p.texture = _dust_texture
	p.one_shot = true
	p.amount = amount
	p.lifetime = 0.45
	p.explosiveness = 1.0
	p.position = pos
	p.direction = Vector2(spread_x, -0.4)
	p.spread = 80.0
	p.initial_velocity_min = 40.0
	p.initial_velocity_max = 130.0
	p.gravity = Vector2(0, 80)
	p.scale_amount_min = 2.0
	p.scale_amount_max = 4.0
	var ramp := Gradient.new()
	ramp.set_color(0, Color(0.85, 0.75, 0.55, 0.85))
	ramp.set_color(1, Color(0.85, 0.75, 0.55, 0.0))
	p.color_ramp = ramp
	add_child(p)
	p.emitting = true
	get_tree().create_timer(0.8).timeout.connect(p.queue_free)


func _process(delta: float) -> void:
	for i in range(_bursts.size() - 1, -1, -1):
		_bursts[i]["t"] += delta * time_scale
		if _bursts[i]["t"] >= _bursts[i]["life"]:
			_bursts.remove_at(i)
	queue_redraw()


func _draw() -> void:
	for b in _bursts:
		var k: float = float(b["t"]) / float(b["life"])
		var pos: Vector2 = b["pos"]
		var size: float = float(b["size"])
		var color: Color = b["color"]
		var kind: int = int(b["kind"])
		var rng := RandomNumberGenerator.new()
		rng.seed = int(b["seed"])
		var fade := Color(color.r, color.g, color.b, 1.0 - k)
		if kind == 5:
			# Vòng sóng dẹt + vết nứt hình răng cưa tỏa hai phía.
			var r: float = size * (0.15 + 0.85 * sqrt(k))
			var ring := PackedVector2Array()
			for i in range(33):
				var a: float = TAU * float(i) / 32.0
				ring.append(pos + Vector2(cos(a) * r, sin(a) * r * 0.12 - 4.0))
			draw_polyline(ring, Color(1.0, 0.95, 0.75, 0.9 * (1.0 - k)), 6.0 * (1.0 - k) + 1.5)
			for side in [-1.0, 1.0]:
				for c in range(3):
					var p := pos + Vector2(0, -2)
					var line := PackedVector2Array([p])
					var length: float = minf(size, 260.0) * (0.45 + 0.25 * float(c)) * minf(1.0, k * 4.0)
					var segs: int = 7
					for seg in range(segs):
						p += Vector2(side * length / float(segs), rng.randf_range(-3, 3) + float(c - 1) * 1.5)
						line.append(p)
					draw_polyline(line, Color(0.22, 0.14, 0.08, 0.85 * (1.0 - k * k)), 3.0)
			continue
		if kind == 7:
			_draw_pixel_blast(pos, size, k, rng)
			continue
		if kind == 6:
			var w: float = size * (0.4 + 0.8 * k)
			var arc := PackedVector2Array()
			for i in range(17):
				var a: float = PI + PI * float(i) / 16.0
				arc.append(pos + Vector2(cos(a) * w * 0.5 + float(b["dir"]) * w * 0.25, sin(a) * 26.0 * (1.0 - k) - 2.0))
			draw_polyline(arc, Color(1.0, 0.95, 0.7, 0.85 * (1.0 - k)), 4.0)
			continue
		if kind == 3:
			# Khiên đỡ: lục giác xanh.
			var hexagon := PackedVector2Array()
			for i in range(7):
				var a: float = TAU * float(i) / 6.0 + PI / 6.0
				hexagon.append(pos + Vector2(cos(a), sin(a)) * size * (0.7 + 0.5 * k))
			draw_polyline(hexagon, fade, 5.0)
			continue
		# Vòng sóng (ô vuông, không tròn trơn).
		_pixel_ring(pos, size * (0.3 + 1.1 * k), Color(1, 1, 1, 0.8 * (1.0 - k)), 1 if k > 0.5 else 2)
		# Tia sáng nhọn.
		var rays: int = 8 + kind * 4
		for i in range(rays):
			var a: float = TAU * float(i) / float(rays) + rng.randf_range(-0.2, 0.2)
			var length: float = size * rng.randf_range(0.6, 1.25) * (0.5 + k)
			var inner: float = size * 0.25 * k
			var dir := Vector2(cos(a), sin(a))
			var side := Vector2(-dir.y, dir.x) * 4.0 * (1.0 - k)
			draw_colored_polygon(PackedVector2Array([
				pos + dir * inner + side, pos + dir * length, pos + dir * inner - side]), fade)
		if k < 0.35:
			_pixel_disc(pos, size * 0.35 * (1.0 - k * 2.0), Color(1, 1, 1, 0.95))
		if kind == 2:
			for bolt in range(5):
				var p := pos
				var line := PackedVector2Array([p])
				for seg in range(5):
					p += Vector2(rng.randf_range(-26, 26), rng.randf_range(-26, 26))
					line.append(p)
				draw_polyline(line, Color(0.6, 0.85, 1.0, 1.0 - k), 3.0)


## Quả cầu lửa vẽ bằng ô vuông BLAST_PX: lõi trắng → vàng → cam → đỏ → viền đỏ sậm; mép răng cưa theo nhiễu góc.
## Nửa sau tắt dần: lõi rỗng ra, màu sậm lại thành khói, cụm khói ô vuông bốc lên; vòng sóng chấm lan ra ngoài.
func _draw_pixel_blast(pos: Vector2, size: float, k: float, rng: RandomNumberGenerator) -> void:
	var px: float = BLAST_PX
	var bumps: Array[float] = []
	for i in range(14):
		bumps.append(rng.randf_range(-0.14, 0.14))
	var grow: float = minf(1.0, k / 0.25)
	var r: float = size * (0.35 + 0.65 * sqrt(grow)) * (1.0 + 0.15 * maxf(0.0, k - 0.25))
	var hollow: float = clampf((k - 0.45) / 0.55, 0.0, 1.0)  # 0 → đặc, 1 → tan hết
	var cells: int = int(ceil(r * 1.2 / px))
	for gy in range(-cells, cells + 1):
		for gx in range(-cells, cells + 1):
			var off := Vector2(float(gx), float(gy)) * px
			var dist: float = off.length()
			if dist > r * 1.2:
				continue
			var ang: float = atan2(off.y, off.x)
			var bi: float = (ang + PI) / TAU * 14.0
			var i0: int = int(floor(bi)) % 14
			var edge: float = r * (1.0 + lerpf(bumps[i0], bumps[(i0 + 1) % 14], bi - floor(bi)))
			var d: float = dist / edge
			if d > 1.0 or d < hollow * 0.95:
				continue
			# lớp màu: sáng ở lõi, sậm ra mép; càng về cuối càng sậm (than → khói)
			var heat: float = d + k * 0.9
			var c: Color
			if heat < 0.35:
				c = BLAST_WHITE
			elif heat < 0.6:
				c = BLAST_YELLOW
			elif heat < 0.85:
				c = BLAST_ORANGE
			elif heat < 1.15:
				c = BLAST_RED
			elif heat < 1.4:
				c = BLAST_DARK
			else:
				c = SMOKE
			if d > 0.9 and heat < 1.15:
				c = BLAST_DARK  # viền ngoài sậm như art
			# vùng đang tan: rắc lỗ thưa (dither) cho mép trong lởm chởm
			if hollow > 0.0 and d < hollow * 1.25 and (gx + gy) % 2 == 0:
				continue
			c.a = 1.0 if k < 0.7 else clampf((1.0 - k) / 0.3, 0.0, 1.0)
			draw_rect(Rect2(pos + off - Vector2(px, px) * 0.5, Vector2(px, px)), c)
	# vòng sóng chấm (mỗi ô một chấm, cách quãng)
	if k < 0.5:
		var ring_r: float = size * (0.8 + 1.4 * k / 0.5)
		var steps: int = int(ring_r * TAU / (px * 2.0))
		var ring_c := Color(1.0, 0.95, 0.75, 0.85 * (1.0 - k / 0.5))
		for i in range(steps):
			if i % 2 == 1:
				continue
			var a: float = TAU * float(i) / float(steps)
			var q: Vector2 = pos + Vector2(cos(a), sin(a) * 0.55) * ring_r
			draw_rect(Rect2((q / px).floor() * px, Vector2(px, px)), ring_c)
	# tia lửa: ô sáng bay thẳng ra
	for j in range(10):
		var a: float = rng.randf_range(0.0, TAU)
		var dist2: float = size * (0.5 + 1.6 * k) * rng.randf_range(0.8, 1.3)
		if k < 0.6:
			var q: Vector2 = pos + Vector2(cos(a), sin(a)) * dist2
			draw_rect(Rect2((q / px).floor() * px, Vector2(px, px)), Color(1.0, 0.9, 0.4, 1.0 - k / 0.6))
	# khói ô vuông bốc lên (5 cụm), xuất hiện từ giữa đời vụ nổ
	if k > 0.3:
		var sk: float = (k - 0.3) / 0.7
		for j in range(5):
			var base_a: float = -PI * 0.5 + rng.randf_range(-1.2, 1.2)
			var start: Vector2 = pos + Vector2(cos(base_a), sin(base_a)) * size * 0.6
			var c := SMOKE_LIGHT if j % 2 == 0 else SMOKE
			c.a = 0.85 * (1.0 - sk)
			var center: Vector2 = start + Vector2(rng.randf_range(-10, 10), -size * 0.9 * sk)
			var pr: float = size * (0.18 + 0.22 * sk) * rng.randf_range(0.8, 1.2)
			var n: int = int(ceil(pr / px))
			for gy in range(-n, n + 1):
				for gx in range(-n, n + 1):
					if Vector2(float(gx), float(gy)).length() * px > pr:
						continue
					draw_rect(Rect2(((center / px).floor() + Vector2(float(gx), float(gy))) * px, Vector2(px, px)), c)


## Đĩa đặc bằng ô BLAST_PX (tâm bám lưới ô).
func _pixel_disc(pos: Vector2, r: float, c: Color) -> void:
	var px: float = BLAST_PX
	var center: Vector2 = (pos / px).round() * px
	var n: int = int(ceil(r / px))
	for gy in range(-n, n + 1):
		var half: float = sqrt(maxf(0.0, r * r - float(gy * gy) * px * px))
		var w: int = int(round(half / px))
		if w <= 0 and absf(float(gy)) * px > r:
			continue
		draw_rect(Rect2(center + Vector2(-float(w) * px - px * 0.5, float(gy) * px - px * 0.5), Vector2(float(w * 2 + 1) * px, px)), c)


## Vòng tròn bằng ô BLAST_PX dày `thick` ô (kiểu vẽ tay pixel: mỗi góc một ô, không trùng lặp).
func _pixel_ring(pos: Vector2, r: float, c: Color, thick: int = 1) -> void:
	var px: float = BLAST_PX
	var center: Vector2 = (pos / px).round() * px
	var seen: Dictionary = {}
	for t in range(thick):
		var rr: float = r - float(t) * px
		if rr <= 0.0:
			break
		var steps: int = maxi(8, int(rr * TAU / px))
		for i in range(steps):
			var a: float = TAU * float(i) / float(steps)
			var cell := Vector2i(roundi(cos(a) * rr / px), roundi(sin(a) * rr / px))
			if seen.has(cell):
				continue
			seen[cell] = true
			draw_rect(Rect2(center + Vector2(cell) * px - Vector2(px, px) * 0.5, Vector2(px, px)), c)
