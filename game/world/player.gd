class_name WorldPlayer
extends Node2D

## Nhân vật chính ở chế độ khám phá (top-down).
## Chỉ đi 4 hướng lên/xuống/trái/phải, không đi chéo; bị chặn bởi World.is_blocked().
## Sprite bản mới xuất từ truongcon_stardew.aseprite (tools/art/build_player.py → player_sheet_v2.png): đã vẽ đúng cỡ
## NPC bản đồ (~43 px) và có viền sẵn nên vẽ ×1,0, không dùng shader viền; bóng đổ (layer "Bong") là sprite riêng
## nằm dưới. Có thể chạy xe máy (nhanh hơn).

const SHEET: Texture2D = preload("res://game/art/player_sheet_v2.png")
## Bóng đổ (layer "Bong"), cùng lưới khung với SHEET.
const SHADOW_SHEET: Texture2D = preload("res://game/art/player_sheet_v2_shadow.png")
const BIKE_SIDE: Texture2D = preload("res://game/art/bike_side.png")
const BIKE_SIDE_B: Texture2D = preload("res://game/art/bike_side_b.png") # khung nan hoa thứ hai
const BIKE_FRONT: Texture2D = preload("res://game/art/bike_front.png")
const BIKE_BACK: Texture2D = preload("res://game/art/bike_back.png")
const BIKE_PARKED: Texture2D = preload("res://game/art/bike_parked.png") # xe đỗ, không có chân người
## Người lái ngồi trên xe (ảnh ghép người + xe, cao RIDE_HEIGHT, mép dưới = mặt đất), vẽ bằng
## tools/art/build_dream_bike.py. Ngang: hai khung nan hoa A/B, quay phải (lật để quay trái).
const RIDE_SIDE_A: Texture2D = preload("res://game/art/bike_ride_side.png")
const RIDE_SIDE_B: Texture2D = preload("res://game/art/bike_ride_side_b.png")
const RIDE_FRONT: Texture2D = preload("res://game/art/bike_ride_front.png")
const RIDE_BACK: Texture2D = preload("res://game/art/bike_ride_back.png")
const RIDE_HEIGHT: int = 60
const Audio := preload("res://game/audio/audio_director.gd")
const FRAME_SIZE: int = 64
## Art mới đã cùng cỡ NPC bản đồ → vẽ ×1,0 (sheet cũ cần ×0,8).
const SPRITE_SCALE: float = 1.0
## Gốc toạ độ (giữa hai bàn chân, ngay dưới hàng viền chân thấp nhất) trong ô 64×64.
const FOOT_IN_FRAME: Vector2 = Vector2(32, 58)
const WALK_SPEED: float = 80.0 # px/s
const BIKE_SPEED: float = 210.0
const FOOT_HALF_WIDTH: int = 5
## Né góc (px): vướng mép vật trong phạm vi này thì tự trượt ngang để lách qua.
const SLIDE_MAX: int = 6
const SLIDE_MAX_RIDING: int = 8
const FOOT_HEIGHT: int = 5

## [khung đầu, số khung, thời lượng mỗi khung (s)] theo tag + thời lượng khung trong file Aseprite
## (player_sheet_v2.json; idle có nhịp thở + chớp mắt ở khung thứ 3). Test so khớp với JSON.
const ANIMS: Dictionary = {
	"idle": [0, 4, [0.45, 0.3, 0.11, 0.45]],
	"walk_down": [4, 4, [0.14, 0.14, 0.14, 0.14]],
	"walk_up": [8, 4, [0.14, 0.14, 0.14, 0.14]],
	"walk_left": [12, 4, [0.14, 0.14, 0.14, 0.14]],
	"walk_right": [16, 4, [0.14, 0.14, 0.14, 0.14]],
}
## Khung chạm đất trong chu kỳ đi (khung 1 và 3 của tag – hai chân dang rộng) → phát tiếng bước chân.
const STEP_FRAMES: Array[int] = [0, 2]
## Đứng yên quay lưng/quay ngang: art chỉ có idle nhìn thẳng → giữ khung chụm chân của tag đi theo hướng đó.
const IDLE_HOLD: Dictionary = {Vector2i(0, -1): 9, Vector2i(-1, 0): 13, Vector2i(1, 0): 17}
const DIRECTIONS: Array = [
	[Vector2i(0, -1), "walk_up", [&"p1_jump", &"p2_jump"]],
	[Vector2i(0, 1), "walk_down", [&"p1_crouch", &"p2_crouch"]],
	[Vector2i(-1, 0), "walk_left", [&"p1_left", &"p2_left"]],
	[Vector2i(1, 0), "walk_right", [&"p1_right", &"p2_right"]],
]

var world: Node
var can_move: bool = true
var riding: bool = false
var facing: Vector2i = Vector2i(0, 1)

var _sprite: Sprite2D
var _shadow: Sprite2D
var _bike: Sprite2D
var _anim: String = "idle"
var _anim_frame: int = 0
var _anim_time: float = 0.0
var _held_order: Array[int] = [] # chỉ số hướng, phím nhấn sau cùng nằm cuối
var _remainder: float = 0.0
var _smoke: ExhaustSmoke
var _smoke_timer: float = 0.0
var _wheel_time: float = 0.0
## Lắc lư trên cầu khỉ / cầu ván hẹp (World.set_wobble mỗi frame) và cúi đầu khi vỏ lãi chui dưới cầu – chỉ đổi hình.
var _wobble_amp: float = 0.0
var _wobble_phase: float = 0.0
var _duck: bool = false
var _base_sprite_pos: Vector2 = Vector2.ZERO
var _base_bike_pos: Vector2 = Vector2.ZERO
## Đèn pha xe về đêm (NightLights): chùm sáng nón trước xe + bóng đèn ở đầu xe.
var _hl_beam: Sprite2D
var _hl_lamp: Sprite2D
const NightLights := preload("res://game/world/night_lights.gd")
## Độ xe (tiệm Bảy Đen): màu sơn, tốc độ/độ bốc, pô phun lửa, màu đèn – đọc BikeState mỗi khi xe đổi.
const BikeState := preload("res://game/sim/bike_state.gd")
const BikeParts := preload("res://game/data/bike_parts.gd")
## Đổi màu sơn xe Dream trên bản đồ: ba sắc đỏ đô của tools/art/build_dream_bike.py (PLUM, PLUM_L, PLUM_D) → màu mới.
const PAINT_SHADER: String = """
shader_type canvas_item;
uniform vec4 paint : source_color = vec4(0.541, 0.141, 0.243, 1.0);
const vec3 P0 = vec3(138.0, 36.0, 62.0) / 255.0;
const vec3 P1 = vec3(178.0, 62.0, 88.0) / 255.0;
const vec3 P2 = vec3(92.0, 22.0, 44.0) / 255.0;
void fragment() {
	vec4 c = COLOR;
	if (distance(c.rgb, P0) < 0.03) {
		c.rgb = paint.rgb;
	} else if (distance(c.rgb, P1) < 0.03) {
		c.rgb = clamp(paint.rgb * 1.22 + vec3(0.07), 0.0, 1.0);
	} else if (distance(c.rgb, P2) < 0.03) {
		c.rgb = paint.rgb * 0.66;
	}
	COLOR = c;
}
"""
## Thời gian lên hết ga (giây) với độ bốc 100; bốc cao thì nhanh hơn.
const BIKE_RAMP: float = 0.55
static var _paint_shader: Shader
var _bike_ver: int = -1
var _bike_stats: Dictionary = {}
var _bike_speed: float = 0.0
var _flames: BikeFlames
var _fire_timer: float = 0.0
var _moving_time: float = 0.0
var _fired_start: bool = false
var _light_color: Color = Color(1.0, 0.86, 0.55)


func _ready() -> void:
	_smoke = ExhaustSmoke.new() # con đầu tiên: khói vẽ dưới xe
	add_child(_smoke)
	_shadow = Sprite2D.new() # bóng đổ dưới chân (ẩn khi chạy xe – ảnh xe có bóng riêng)
	_shadow.name = "Shadow"
	_shadow.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_shadow.texture = SHADOW_SHEET
	_shadow.centered = false
	_shadow.region_enabled = true
	add_child(_shadow)
	_sprite = Sprite2D.new()
	_sprite.name = "Body"
	_sprite.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_sprite.texture = SHEET
	_sprite.centered = false
	_sprite.region_enabled = true
	_sprite.scale = Vector2(SPRITE_SCALE, SPRITE_SCALE)
	add_child(_sprite)
	_bike = Sprite2D.new() # ảnh ghép người + xe khi đang chạy xe (đã có viền sẵn)
	_bike.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_bike.centered = false
	_bike.visible = false
	add_child(_bike)
	if _paint_shader == null:
		_paint_shader = Shader.new()
		_paint_shader.code = PAINT_SHADER
	var mat := ShaderMaterial.new()
	mat.shader = _paint_shader
	_bike.material = mat
	_flames = BikeFlames.new()
	add_child(_flames)
	_hl_beam = Sprite2D.new()
	_hl_beam.texture = NightLights.headlight_texture()
	_hl_beam.material = NightLights.add_material()
	_hl_beam.centered = false
	_hl_beam.offset = Vector2(0, -24)
	_hl_beam.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	_hl_beam.visible = false
	add_child(_hl_beam)
	move_child(_hl_beam, 1)   # dưới thân xe, trên khói
	_hl_lamp = Sprite2D.new()
	_hl_lamp.texture = NightLights.glow_texture()
	_hl_lamp.material = NightLights.add_material()
	_hl_lamp.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	_hl_lamp.visible = false
	add_child(_hl_lamp)
	_apply_frame()


## Đèn pha xe máy của người chơi về đêm: hướng theo hướng nhìn; bóng đèn ở đầu xe.
func _update_headlight() -> void:
	var lv: float = NightLights.level if riding else 0.0
	var on: bool = lv > 0.05 and visible
	_hl_beam.visible = on
	_hl_lamp.visible = on
	if not on:
		return
	var dir: Vector2i = facing
	match _anim:
		"walk_left":
			dir = Vector2i(-1, 0)
		"walk_right":
			dir = Vector2i(1, 0)
		"walk_up":
			dir = Vector2i(0, -1)
		"walk_down", "idle":
			if _anim == "walk_down" or (facing.y >= 0 and facing.x == 0):
				dir = Vector2i(0, 1)
	var lamp: Vector2
	var beam: Vector2
	if dir.x != 0:
		lamp = Vector2(31.0 * dir.x, -34.0)
		beam = Vector2(33.0 * dir.x, -2.0)
		_hl_beam.rotation = 0.0
		_hl_beam.scale = Vector2(1.6 * dir.x, 0.75)
	elif dir.y < 0:
		lamp = Vector2(0, -42.0)
		beam = Vector2(0, -40.0)
		_hl_beam.rotation = -PI * 0.5
		_hl_beam.scale = Vector2(1.4, 0.75)
	else:
		lamp = Vector2(0, -26.0)
		beam = Vector2(0, -1.0)
		_hl_beam.rotation = PI * 0.5
		_hl_beam.scale = Vector2(1.5, 0.8)
	_hl_lamp.position = lamp + (_bike.position - _base_bike_pos)
	_hl_lamp.scale = Vector2(0.32, 0.32)
	_hl_lamp.self_modulate = NightLights._scaled(1.15 * lv) * _light_color
	_hl_beam.position = beam
	_hl_beam.self_modulate = NightLights._scaled(0.85 * lv) * _light_color
	# đi lên: chùm sáng phía trước (trên) xe – vẽ sau thân xe sẽ đè người; giữ dưới thân bằng thứ tự con


func set_riding(value: bool) -> void:
	if value != riding:
		Audio.sfx(&"bike_start" if value else &"bike_stop", -4.0)
		if not value:
			Audio.engine(false)
	riding = value
	_bike.visible = value
	_sprite.visible = not value
	_wheel_time = 0.0
	_apply_frame()


func _physics_process(delta: float) -> void:
	var direction_index: int = _read_direction() if can_move else -1
	if direction_index < 0:
		_held_order.clear()
		_remainder = 0.0
		_set_anim("idle")
	else:
		var entry: Array = DIRECTIONS[direction_index]
		facing = entry[0]
		_set_anim(String(entry[1]))
		_remainder += (_ride_speed(delta) if riding else WALK_SPEED) * delta
		var steps: int = int(_remainder)
		_remainder -= float(steps)
		var step: Vector2i = entry[0]
		for i in range(steps):
			var next: Vector2 = position + Vector2(step)
			if _blocked_at(next):
				# Né góc: vướng mép vật (gốc cây, góc tường, cột) thì trượt ngang 1 px về phía còn trống gần nhất
				# (≤ SLIDE_MAX px) để lách qua thay vì đứng khựng lại.
				var nudge: Vector2 = _slide_dir(step)
				if nudge == Vector2.ZERO:
					break
				position += nudge
				continue
			position = next
	if direction_index < 0:
		_bike_speed = 0.0
		_moving_time = 0.0
		_fired_start = false
	_advance_anim(delta)
	_sync_bike()
	_update_bike_fx(delta, direction_index >= 0)
	_update_headlight()
	if riding:
		Audio.engine(true, 1.0 if direction_index >= 0 else 0.0) # tiếng máy theo tay ga
		Audio.engine_pitch = 1.18 if bool(_bike_stats.get("loud", false)) else 1.0


## Nan hoa quay (xe ngang) và khói ống xả khi đang ngồi trên xe.
func _update_bike_fx(delta: float, moving: bool) -> void:
	if not riding:
		return
	if moving and (_anim == "walk_left" or _anim == "walk_right"):
		_wheel_time += delta
		_bike.texture = RIDE_SIDE_B if int(_wheel_time / 0.06) % 2 == 1 else RIDE_SIDE_A
	_smoke_timer -= delta
	if _smoke_timer > 0.0:
		return
	_smoke_timer = 0.09 if moving else 0.7
	var tip: Vector2
	var drift: Vector2
	match _anim:
		"walk_left":
			tip = Vector2(29, -14)
			drift = Vector2(14, -7)
		"walk_right":
			tip = Vector2(-29, -14)
			drift = Vector2(-14, -7)
		"walk_up":
			tip = Vector2(7, -8)
			drift = Vector2(2, 12)
		_:
			return # nhìn xuống: ống xả khuất sau xe
	if not moving:
		drift *= 0.4
	_smoke.emit(global_position + tip, drift)
	_fire(delta, moving, tip, drift)


## Tốc độ chạy xe hiện tại (px/s): lên ga dần theo độ bốc, tối đa BIKE_SPEED × hệ số tốc độ của đồ độ.
func _ride_speed(delta: float) -> float:
	var s: Dictionary = _bike_stats if not _bike_stats.is_empty() else BikeState.stats()
	var top: float = BIKE_SPEED * clampf(pow(float(s["speed"]) / 100.0, 0.8), 0.8, 1.6)
	var ramp: float = BIKE_RAMP * 100.0 / maxf(float(s["accel"]), 40.0)
	if _bike_speed < top * 0.35:
		_bike_speed = top * 0.35 # đề pa: vọt ngay một khúc
	_bike_speed = move_toward(_bike_speed, top, top / ramp * delta)
	_moving_time += delta
	return _bike_speed


## Đọc lại xe khi BikeState đổi (độ xe, mua xe): màu sơn, màu đèn, chỉ số.
func _sync_bike() -> void:
	if _bike_ver == BikeState.version:
		return
	_bike_ver = BikeState.version
	var bike: Dictionary = BikeState.current()
	_bike_stats = BikeParts.stats(bike)
	(_bike.material as ShaderMaterial).set_shader_parameter("paint", BikeParts.paint_color(bike))
	_light_color = BikeParts.light_color(bike)


## Pô xăng lửa: vừa rồ ga (mới chạy) phụt một lưỡi lửa dài + tiếng nổ; chạy đều thì thỉnh thoảng nổ lụp bụp.
func _fire(delta: float, moving: bool, tip: Vector2, drift: Vector2) -> void:
	if not bool(_bike_stats.get("fire", false)) or not moving:
		return
	_fire_timer -= delta
	var start: bool = _moving_time < 0.2 and not _fired_start
	if start:
		_fired_start = true
	if start or _fire_timer <= 0.0:
		_fire_timer = randf_range(0.5, 1.4)
		var dir: Vector2 = Vector2(signf(drift.x), 0.0) if absf(drift.x) > 0.1 else Vector2(0, signf(drift.y))
		_flames.burst(global_position + tip, dir, start)
		Audio.sfx(&"backfire", -6.0 if start else -12.0, randf_range(0.9, 1.15))


## Xe đỗ (không người): Node2D gốc ở điểm chạm đất, chứa sprite xe ngang có viền.
static func make_parked_bike() -> Node2D:
	var root := Node2D.new()
	var sprite := Sprite2D.new()
	sprite.texture = BIKE_PARKED
	sprite.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	sprite.centered = false
	sprite.position = Vector2(-34, -42)
	root.add_child(sprite)
	return root


## Nhân vật ngồi trên xe Dream nhìn ngang, quay phải (dùng cho mini-game đua xe).
## Gốc toạ độ = điểm chạm đất dưới tâm xe; ảnh 68x60 (RIDE_HEIGHT) nằm trong x -34..34, y -60..0,
## bánh sau tâm (-20, -11), bánh trước tâm (20, -11), bán kính ~10. Lọc NEAREST, viền có sẵn.
## Con duy nhất là Sprite2D tên "Bike": đổi bánh xe bằng set_rider_wheel_frame(node, i) hoặc gán
## trực tiếp texture = WorldPlayer.RIDE_SIDE_A / RIDE_SIDE_B (xoay vòng ~0,06 s/khung khi chạy).
## Quay trái: đặt scale.x = -1 cho node gốc.
static func make_rider_visual() -> Node2D:
	var root := Node2D.new()
	root.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	var sprite := Sprite2D.new()
	sprite.name = "Bike"
	sprite.texture = RIDE_SIDE_A
	sprite.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	sprite.centered = false
	sprite.position = Vector2(-34, -RIDE_HEIGHT)
	root.add_child(sprite)
	return root


## Khung nan hoa cho node từ make_rider_visual(): số chẵn = RIDE_SIDE_A, số lẻ = RIDE_SIDE_B.
static func set_rider_wheel_frame(visual: Node2D, frame: int) -> void:
	var sprite := visual.get_node_or_null(^"Bike") as Sprite2D
	if sprite != null:
		sprite.texture = RIDE_SIDE_B if frame % 2 == 1 else RIDE_SIDE_A


## Hướng đang đi = phím hướng được nhấn sau cùng còn đang giữ. Không bao giờ đi chéo.
func _read_direction() -> int:
	for i in range(DIRECTIONS.size()):
		var pressed: bool = false
		for action in DIRECTIONS[i][2]:
			if InputMap.has_action(action) and Input.is_action_pressed(action):
				pressed = true
		if pressed and not _held_order.has(i):
			_held_order.append(i)
		elif not pressed:
			_held_order.erase(i)
	return _held_order.back() if not _held_order.is_empty() else -1


## Hướng trượt 1 px vuông góc với step để lách qua mép vật cản: thử lệch k = 1..SLIDE_MAX px mỗi bên, bên nào có
## lối (đường trượt ngang không vướng + bước tới sau khi lệch không vướng) với k nhỏ nhất thì trượt về bên đó.
func _slide_dir(step: Vector2i) -> Vector2:
	var perp := Vector2(absf(float(step.y)), absf(float(step.x)))
	var max_k: int = SLIDE_MAX_RIDING if riding else SLIDE_MAX
	for k in range(1, max_k + 1):
		for sgn in [-1.0, 1.0]:
			var side: Vector2 = perp * sgn
			var ok: bool = true
			for j in range(1, k + 1):
				if _blocked_at(position + side * float(j)):
					ok = false
					break
			if ok and not _blocked_at(position + side * float(k) + Vector2(step)):
				return side
	return Vector2.ZERO


func _blocked_at(feet: Vector2) -> bool:
	var half: int = FOOT_HALF_WIDTH + (3 if riding else 0)
	var x: int = int(feet.x)
	var y: int = int(feet.y)
	# Xét ĐỦ mọi pixel của khung chân (x−half … x+half−1) × (y−FOOT_HEIGHT … y−1): lấy mẫu thưa trước đây lọt qua
	# hàng rào/cọc mảnh 1–2 px (rào trường THPT khi chạy xe…). tools/art/build_world_map.py foot_blocked() làm y hệt.
	if world.has_method("area_blocked"):
		return world.area_blocked(x - half, y - FOOT_HEIGHT, half * 2, FOOT_HEIGHT)
	# cảnh khác dùng chung WorldPlayer (nhà chính, nhà bên cạnh…) chỉ có is_blocked(x, y)
	for yy in range(y - FOOT_HEIGHT, y):
		for xx in range(x - half, x + half):
			if world.is_blocked(xx, yy):
				return true
	return false


func _set_anim(anim_name: String) -> void:
	if riding and anim_name == "idle":
		# Ngồi yên trên xe: giữ hướng đang nhìn.
		anim_name = {Vector2i(0, -1): "walk_up", Vector2i(-1, 0): "walk_left", Vector2i(1, 0): "walk_right"}.get(facing, "walk_down")
	if _anim == anim_name:
		return
	_anim = anim_name
	_anim_frame = 0
	_anim_time = 0.0
	_apply_frame()


func _advance_anim(delta: float) -> void:
	if riding:
		_apply_frame()
		return
	var data: Array = ANIMS[_anim]
	_anim_time += delta
	var duration: float = data[2][_anim_frame]
	if _anim_time >= duration:
		_anim_time -= duration
		_anim_frame = (_anim_frame + 1) % int(data[1])
		_apply_frame()
		if _anim != "idle" and STEP_FRAMES.has(_anim_frame):
			# Tiếng bước chân: ván gỗ trên cầu, còn lại là đường đất.
			var wood: bool = world != null and world.has_method("is_wood") and world.is_wood(position)
			Audio.sfx(&"step_wood" if wood else &"step_dirt", -9.0, randf_range(0.92, 1.08))


func _apply_frame() -> void:
	if _sprite == null:
		return
	var index: int = frame_index()
	_sprite.visible = not riding
	_shadow.visible = not riding
	if not riding:
		_sprite.region_rect = Rect2(index * FRAME_SIZE, 0, FRAME_SIZE, FRAME_SIZE)
		_sprite.position = -FOOT_IN_FRAME * SPRITE_SCALE # chân nhân vật nằm ở gốc toạ độ
		_shadow.region_rect = _sprite.region_rect
		_shadow.position = _sprite.position
		_shadow.scale = Vector2(SPRITE_SCALE, SPRITE_SCALE)
		_base_sprite_pos = _sprite.position
		if _wobble_amp > 0.0 or _duck:
			_apply_pose()
		return
	# Trên xe: chỉ vẽ ảnh ghép người ngồi + xe theo hướng (sprite đi bộ ẩn).
	match _anim:
		"walk_left", "walk_right":
			if _wheel_time == 0.0 or _held_order.is_empty() or (_bike.texture != RIDE_SIDE_A and _bike.texture != RIDE_SIDE_B):
				_bike.texture = RIDE_SIDE_A
			_bike.flip_h = _anim == "walk_left"
			_bike.position = Vector2(-34, -RIDE_HEIGHT)
		"walk_up":
			_bike.texture = RIDE_BACK
			_bike.flip_h = false
			_bike.position = Vector2(-15, -RIDE_HEIGHT)
		_:
			_bike.texture = RIDE_FRONT
			_bike.flip_h = false
			_bike.position = Vector2(-15, -RIDE_HEIGHT)
	_base_bike_pos = _bike.position
	if _wobble_amp > 0.0 or _duck:
		_apply_pose()


## Lắc lư (amp 0 = tắt, ~1 = cầu khỉ) theo đồng hồ t (s) – World gọi mỗi frame.
func set_wobble(amp: float, t: float) -> void:
	if amp == 0.0 and _wobble_amp == 0.0:
		return
	_wobble_amp = amp
	_wobble_phase = t
	_apply_pose()


## Cúi người (thấp xuống ~20%) khi vỏ lãi đang chui dưới mặt cầu.
func set_ducking(on: bool) -> void:
	if on == _duck:
		return
	_duck = on
	_apply_pose()


func is_ducking() -> bool:
	return _duck


## Góc nghiêng hiện tại (rad) của hình nhân vật – test đọc.
func pose_rotation() -> float:
	return _sprite.rotation if not riding else _bike.rotation


## Áp lắc lư/cúi lên sprite người và ảnh xe (xoay quanh chân = gốc node).
func _apply_pose() -> void:
	if _sprite == null:
		return
	var rot: float = 0.0
	var dx: float = 0.0
	if _wobble_amp > 0.0:
		rot = sin(_wobble_phase * 7.0) * 0.07 * _wobble_amp
		dx = roundf(sin(_wobble_phase * 3.5) * _wobble_amp)
	var sy: float = 0.8 if _duck else 1.0
	_sprite.rotation = rot
	_sprite.scale = Vector2(SPRITE_SCALE, SPRITE_SCALE * sy)
	_sprite.position = Vector2(dx, 0.0) + (_base_sprite_pos * Vector2(1.0, sy)).rotated(rot)
	_bike.rotation = rot
	_bike.scale = Vector2(1.0, sy)
	_bike.position = Vector2(dx, 0.0) + (_base_bike_pos * Vector2(1.0, sy)).rotated(rot)


## Quay mặt về hướng dir khi đứng yên (vd. quay sang người đang nói chuyện).
func face(dir: Vector2i) -> void:
	if dir == Vector2i.ZERO:
		return
	facing = dir
	if not riding:
		_set_anim("idle")
	_apply_frame()


## Tên hoạt ảnh + chỉ số khung trong tag đang vẽ (test đọc).
func anim_state() -> Array:
	return [_anim, _anim_frame]


## Ô khung đang vẽ trong SHEET (test đọc).
func frame_index() -> int:
	if _anim == "idle" and IDLE_HOLD.has(facing):
		return int(IDLE_HOLD[facing])
	return int(ANIMS[_anim][0]) + _anim_frame
