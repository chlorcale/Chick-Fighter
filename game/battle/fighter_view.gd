class_name FighterView
extends Node2D

## Phần hình của một chiến kê: sprite theo kit (rooster_fight_combo / dongtao_fight_combo), bóng đổ,
## đổi màu lông theo bộ phận (mặt nạ *_mask.png), chớp màu khi trúng/đỡ, bóng mờ (afterimage),
## hào quang Special và sao choáng. Chỉ hiển thị – không quyết định gameplay.

const SHEET: Texture2D = preload("res://game/art/rooster_sheet.png")
const META_PATH: String = "res://game/art/rooster.json"
const CELL := Vector2i(128, 112)
const FOOT := Vector2(56, 105)
const SCALE: float = 2.0

## Hoạt ảnh lấy theo tag của rooster_fight_combo.aseprite; thời lượng frame đúng như file art.
## Các tag ngã/văng/nằm/đứng dậy vẽ gà lùi 12 px trong ảnh (xem movelist) – bù lại bằng X_COMP_TAGS.
const X_COMP_TAGS: Array[String] = ["TE_NgaNgua", "VANG_RaXa", "NAM_Dat", "DUNG_Day"]

## Lớp trang bị dựng sẵn (tools/art/build_gear.py): game/art/gear/<kit>_<item id>.png, cùng bố cục ô với sheet.
const GEAR_DIR: String = "res://game/art/gear/"
## Ô → tên uniform trong rooster.gdshader (thứ tự vẽ do shader quyết: Cựa, Đầu, Mào, Giáp, Cánh, Vũ khí).
const GEAR_UNIFORMS: Dictionary = {&"spur": "spur", &"head": "head", &"comb": "comb", &"armor": "armor",
	&"wing": "wing", &"weapon": "weapon"}
static var _gear_textures: Dictionary = {}

var kit: StringName = &"rooster"
var hue: float = 0.0
var saturation: float = 1.0
## Đổi màu theo bộ phận: {"body"|"neck"|"tail"|"legs"|"comb": [lệch hue, ×sat, ×value]}.
var colors: Dictionary = {}
var body_scale: float = 1.0
## Món đang gắn (item id của GameState.ITEMS: vũ khí + 5 ô) – đặt trước add_child; xem gear_items().
var gear: Array[StringName] = []
var fx_parent: Node2D
var ground_y: float = 0.0
var facing: int = 1
var shake_ticks: int = 0
var aura: float = 0.0
var stars: bool = false
var shield_ticks: int = 0
## Trạng thái kéo dài (do BattleDirector đặt mỗi tick): bỏng (lửa liếm quanh thân), nản chí (mây đen + giọt mồ hôi),
## đứng hình (tô xanh xám + đồng hồ).
var burning: bool = false
var shaken: bool = false
var stopped: bool = false

var _sprite: Sprite2D
var _material: ShaderMaterial
var _shadow: Node2D
var _bottoms: Array = []
var _flash: float = 0.0
var _flash_color: Color = Color.WHITE
var _time: float = 0.0
var _pose_frame: int = 1
var _pose_rotation: float = 0.0
var _pose_offset: Vector2 = Vector2.ZERO
var _pose_squash: float = 1.0
var _foot: Vector2 = FOOT
## Tỉ lệ pixel art → pixel thế giới của kit (rooster/dongtao/bộ mới ×2; Gà trụi lông vẽ ×1,75 nên ×1,2).
var _kscale: float = SCALE


## Biên độ đổi màu tối đa cho art mới: (lệch hue, ±sat, ±value) – giữ màu đặc trưng của giống, chỉ khác nhau chút ít.
const RECOLOR_LIMIT := Vector3(0.035, 0.2, 0.2)


## p_kit rỗng: shader đổi màu toàn bộ hình (cách cũ). Có kit: dùng mặt nạ bộ phận của kit.
static func make_material(p_hue: float, p_sat: float, p_kit: StringName = &"", p_colors: Dictionary = {},
		p_gear: Array = []) -> ShaderMaterial:
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://game/battle/rooster.gdshader")
	# Art mới (bộ giống 2026-12) vẽ sẵn màu đặc trưng của giống (đuôi vàng gà tre, lông trắng, gà ác đen): chỉ cho lệch
	# màu nhẹ. Bảng màu đối thủ/gà nở được chỉnh cho art rooster cũ (đuôi xanh đen) – lệch hue −0,22 trên đuôi vàng ra hồng.
	var natural: bool = p_kit != &"" and p_kit != Moves.KIT_ROOSTER
	mat.set_shader_parameter("hue_shift", clampf(p_hue, -RECOLOR_LIMIT.x, RECOLOR_LIMIT.x) if natural else p_hue)
	mat.set_shader_parameter("saturation", clampf(p_sat, 1.0 - RECOLOR_LIMIT.y, 1.0 + RECOLOR_LIMIT.y) if natural else p_sat)
	if p_kit != &"":
		mat.set_shader_parameter("use_mask", true)
		mat.set_shader_parameter("part_mask", Moves.kit(p_kit)["mask"])
		for part in ["body", "neck", "tail", "legs", "comb"]:
			var v: Array = p_colors.get(part, [0.0, 1.0, 1.0])
			var hsv := Vector3(float(v[0]), float(v[1]), float(v[2]))
			if natural:
				# Đuôi là nét nhận diện giống (đuôi vàng gà tre, đuôi trắng…) – không đổi hue, chỉ đậm/nhạt chút ít.
				var hue_lim: float = 0.0 if part == "tail" else RECOLOR_LIMIT.x
				hsv = Vector3(clampf(hsv.x, -hue_lim, hue_lim),
					clampf(hsv.y, 1.0 - RECOLOR_LIMIT.y, 1.0 + RECOLOR_LIMIT.y),
					clampf(hsv.z, 1.0 - RECOLOR_LIMIT.z, 1.0 + RECOLOR_LIMIT.z))
			mat.set_shader_parameter(part + "_hsv", hsv)
		apply_gear(mat, p_kit, p_gear)
	return mat


## Vật liệu cho một bên đấu (kit + màu trong dữ liệu đối thủ + lớp trang bị).
static func material_for_side(side: Dictionary) -> ShaderMaterial:
	return make_material(float(side.get("hue", 0.0)), float(side.get("sat", 1.0)), Moves.kit_for_side(side),
		side.get("colors", {}), gear_items(side))


## Món đang gắn của một bên đấu: "weapon" + "gear" {ô: id} (bản dựng v2); side cũ: dao_chan / mao_sat (bool).
static func gear_items(side: Dictionary) -> Array[StringName]:
	var out: Array[StringName] = []
	var weapon: StringName = StringName(side.get("weapon", &""))
	if weapon == &"" and bool(side.get("dao_chan", false)):
		weapon = &"dao_chan"
	if weapon != &"":
		out.append(weapon)
	var gear_dict: Dictionary = side.get("gear", {})
	for slot in GEAR_UNIFORMS.keys():
		var id: StringName = StringName(gear_dict.get(slot, &""))
		if id != &"" and not out.has(id):
			out.append(id)
	if bool(side.get("mao_sat", false)) and not out.has(&"mao_sat"):
		out.append(&"mao_sat")
	return out


## Texture lớp trang bị của một món cho một kit (null nếu món không có hình – đồ ăn, trứng… hoặc chưa dựng).
static func gear_texture(p_kit: StringName, item: StringName) -> Texture2D:
	var key: String = "%s_%s" % [p_kit, item]
	if not _gear_textures.has(key):
		var path: String = GEAR_DIR + key + ".png"
		var tex: Texture2D = load(path) if ResourceLoader.exists(path) else null
		if tex == null and FileAccess.file_exists(path):
			# Ảnh chưa import xong (editor đang mở / .import hỏng): đọc thẳng PNG.
			var img := Image.load_from_file(path)
			if img != null and not img.is_empty():
				tex = ImageTexture.create_from_image(img)
		_gear_textures[key] = tex
	return _gear_textures[key]


## Gắn các lớp trang bị vào vật liệu rooster.gdshader. Mỗi ô một lớp (món sau cùng của ô thắng).
static func apply_gear(mat: ShaderMaterial, p_kit: StringName, items: Array) -> void:
	var any: bool = false
	for slot in GEAR_UNIFORMS.keys():
		mat.set_shader_parameter("has_" + String(GEAR_UNIFORMS[slot]), false)
	for item in items:
		var slot: StringName = StringName(GameState.ITEMS.get(StringName(item), {}).get("slot", &""))
		if not GEAR_UNIFORMS.has(slot):
			continue
		var tex: Texture2D = gear_texture(p_kit, StringName(item))
		if tex == null:
			continue
		var u: String = String(GEAR_UNIFORMS[slot])
		mat.set_shader_parameter("gear_" + u, tex)
		mat.set_shader_parameter("has_" + u, true)
		any = true
	mat.set_shader_parameter("use_gear", any)


## Hình chiến kê có đủ lớp trang bị, dùng NGOÀI trận (Pre-battle, màn kết quả, chuồng gà…).
## HỢP ĐỒNG: trả về FighterView.Portrait (Node2D). Gốc node = điểm chân chạm đất; nhìn sang PHẢI; 1 pixel art = 1 đơn vị
## (trong trận vẽ ×2 – người gọi tự đặt scale). Gà tre đã thu 0,9 như trong trận. `tag`: tên trạng thái của kit
## ("idle", "taunt", "walk_f", "guard", "nhe", "nang", "te", "nam", "vang", "dung") hoặc tên tag Aseprite; lặp vòng.
## Đổi sau: set_tag(tag, loop), set_facing(±1), modulate (tô tối/mờ), speed. side cùng dạng bên đấu của trận.
static func make_portrait(side: Dictionary, tag: String = "idle") -> Node2D:
	var p := Portrait.new()
	p.setup(side, tag)
	return p


class Portrait:
	extends Node2D
	var kit: StringName = &"rooster"
	var tag: String = "idle"
	var loop: bool = true
	var facing: int = 1
	var speed: float = 1.0
	var body_scale: float = 1.0
	var sprite: Sprite2D
	var shader_material: ShaderMaterial
	var _time: float = 0.0
	var _x_comp: float = 0.0

	func setup(side: Dictionary, p_tag: String) -> void:
		kit = Moves.kit_for_side(side)
		var kd: Dictionary = Moves.kit(kit)
		# 1 pixel art = 1 đơn vị ở kit ×2; kit vẽ to hơn (trụi lông ×1,75) thu lại cho cùng cỡ.
		body_scale = float(kd.get("body_scale", 1.0)) * float(kd.get("scale", 2.0)) / 2.0
		texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		sprite = Sprite2D.new()
		sprite.name = "Sprite"
		sprite.texture = FighterView.sheet_for(kit)
		sprite.region_enabled = true
		sprite.centered = false
		sprite.offset = -FighterView.foot_for(kit)
		shader_material = FighterView.material_for_side(side)
		sprite.material = shader_material
		add_child(sprite)
		set_tag(p_tag)

	## Đổi hoạt ảnh (tên trạng thái của kit hoặc tag Aseprite); loop = false giữ frame cuối.
	func set_tag(p_tag: String, p_loop: bool = true) -> void:
		var anims: Dictionary = Moves.kit(kit)["anims"]
		tag = String(anims.get(p_tag, p_tag))
		if not (Moves.meta(kit)["tags"] as Dictionary).has(tag):
			tag = String(anims["idle"])
		loop = p_loop
		_time = 0.0
		var lying: Array = [anims["te"], anims["vang"], anims["nam"], anims["dung"]]
		_x_comp = float(Moves.kit(kit)["x_comp"]) if lying.has(tag) else 0.0
		_refresh()

	func set_facing(dir: int) -> void:
		facing = -1 if dir < 0 else 1
		_refresh()

	## Khung bao gần đúng của con gà (toạ độ cục bộ) – để căn chỉnh UI.
	func visual_rect() -> Rect2:
		return Rect2(Vector2(-44, -76) * body_scale, Vector2(88, 78) * body_scale)

	func _process(delta: float) -> void:
		_time += delta * speed
		_refresh()

	func _refresh() -> void:
		if sprite == null:
			return
		sprite.region_rect = FighterView.frame_region(FighterView.tag_frame_at(tag, int(_time * 60.0), loop, kit), kit)
		sprite.scale = Vector2(body_scale * float(facing), body_scale)
		sprite.position = Vector2(_x_comp * body_scale * float(facing), 0)
		shader_material.set_shader_parameter("glint_phase", _time * 0.6)


static func sheet_for(p_kit: StringName) -> Texture2D:
	return Moves.kit(p_kit)["sheet"]


static func foot_for(p_kit: StringName) -> Vector2:
	return Moves.kit(p_kit)["foot"]


static func frame_region(frame: int, p_kit: StringName = &"rooster") -> Rect2:
	return Moves.frame_rect(frame, p_kit)


## Frame (1-based) của tag tại thời điểm `ticks` (tính theo thời lượng trong file art).
static func tag_frame_at(tag: String, ticks: int, loop: bool = true, p_kit: StringName = &"rooster") -> int:
	var frames: Array[int] = Moves.tag_frames(tag, p_kit)
	var total: int = Moves.tag_ticks(tag, p_kit)
	var t: int = ticks % total if loop else mini(ticks, total - 1)
	for f in frames:
		t -= Moves.frame_ticks(f, p_kit)
		if t < 0:
			return f
	return frames[frames.size() - 1]


func _ready() -> void:
	_bottoms = Moves.meta(kit)["bottoms"]
	_foot = foot_for(kit)
	_kscale = float(Moves.kit(kit).get("scale", SCALE))
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST

	_shadow = Node2D.new()
	_shadow.z_index = -1
	_shadow.draw.connect(_draw_shadow)
	add_child(_shadow)

	_sprite = Sprite2D.new()
	_sprite.texture = sheet_for(kit)
	_sprite.region_enabled = true
	_sprite.centered = false
	_sprite.offset = -_foot
	_material = make_material(hue, saturation, kit, colors, gear)
	_sprite.material = _material
	add_child(_sprite)
	play_tag(anim_tag("idle"), 0)


## Tag hoạt ảnh của kit cho một trạng thái ("idle", "walk_f", "guard", "nhe", "te", "taunt"…).
func anim_tag(state: String) -> String:
	return String((Moves.kit(kit)["anims"] as Dictionary).get(state, "idle"))


func x_comp_tags() -> Array:
	var anims: Dictionary = Moves.kit(kit)["anims"]
	return [anims["te"], anims["vang"], anims["nam"], anims["dung"]]


## Phát một tag theo thời gian (vòng lặp hoặc giữ frame cuối).
func play_tag(tag: String, ticks: int, loop: bool = true, airborne_fix: bool = false, squash: float = 1.0) -> void:
	set_frame(tag_frame_at(tag, ticks, loop, kit), airborne_fix, 0.0, Vector2.ZERO, squash, tag in x_comp_tags())


## Phát ngược một tag (đi lùi của kit chỉ có một tag đi bộ).
func play_tag_reverse(tag: String, ticks: int) -> void:
	var frames: Array[int] = Moves.tag_frames(tag, kit)
	var total: int = Moves.tag_ticks(tag, kit)
	var t: int = ticks % total
	for i in range(frames.size() - 1, -1, -1):
		t -= Moves.frame_ticks(frames[i], kit)
		if t < 0:
			set_frame(frames[i])
			return
	set_frame(frames[0])


func set_frame(frame: int, airborne_fix: bool = false, rotation_rad: float = 0.0,
		offset: Vector2 = Vector2.ZERO, squash: float = 1.0, x_comp: bool = false) -> void:
	_set_pose(frame, airborne_fix)
	_pose_rotation = rotation_rad
	_pose_offset += offset
	_pose_squash = squash
	if x_comp:
		_pose_offset.x += float(Moves.kit(kit)["x_comp"]) * _kscale * body_scale


## Chọn frame của tag nhảy bất kỳ theo vận tốc dọc: bỏ frame nén đầu và frame tiếp đất cuối, phần giữa trải từ
## lúc bật lên (vận tốc âm) tới lúc rơi (dương). Kit mới: tag "jump" / "JUMP2_NhayKep" (nhảy lần hai).
func set_jump_tag(tag: String, vertical_velocity: float) -> void:
	var frames: Array[int] = Moves.tag_frames(tag, kit)
	var lo: int = 1 if frames.size() > 3 else 0
	var hi: int = frames.size() - 2 if frames.size() > 3 else frames.size() - 1
	var k: float = clampf((vertical_velocity + 600.0) / 1200.0, 0.0, 1.0)
	_set_pose(frames[lo + int(round(k * float(hi - lo)))], true)


## Chọn frame nhảy theo vận tốc dọc (tag jump 21–30).
func set_jump(vertical_velocity: float) -> void:
	var frame: int = 25
	if vertical_velocity < -380.0:
		frame = 23
	elif vertical_velocity < -120.0:
		frame = 24
	elif vertical_velocity < 150.0:
		frame = 25
	elif vertical_velocity < 380.0:
		frame = 26
	else:
		frame = 27
	_set_pose(frame, true)


func _set_pose(frame: int, airborne_fix: bool) -> void:
	_pose_frame = frame
	_pose_rotation = 0.0
	_pose_squash = 1.0
	_pose_offset = Vector2.ZERO
	if airborne_fix:
		# Frame nhảy trong file art tự nâng gà lên; độ cao thật do vật lý lo nên hạ về chân.
		_pose_offset.y = float(int(_foot.y) - int(_bottoms[frame - 1])) * _kscale * body_scale


func flash(color: Color, strength: float = 1.0) -> void:
	_flash_color = color
	_flash = strength


func spawn_afterimage(color: Color, life: float = 0.25) -> void:
	if fx_parent == null:
		return
	var ghost := Sprite2D.new()
	ghost.texture = _sprite.texture
	ghost.region_enabled = true
	ghost.region_rect = _sprite.region_rect
	ghost.centered = false
	ghost.offset = -_foot
	ghost.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	ghost.global_transform = _sprite.global_transform
	var mat := make_material(hue, saturation, kit, colors, gear)
	mat.set_shader_parameter("flash_color", color)
	mat.set_shader_parameter("flash", 0.7)
	ghost.material = mat
	ghost.modulate.a = 0.55
	ghost.z_index = -1
	fx_parent.add_child(ghost)
	var tween := ghost.create_tween()
	tween.tween_property(ghost, "modulate:a", 0.0, life)
	tween.tween_callback(ghost.queue_free)


func _physics_process(_delta: float) -> void:
	if shield_ticks > 0:
		shield_ticks -= 1


func _process(delta: float) -> void:
	_time += delta
	var s: float = _kscale * body_scale
	_sprite.region_rect = frame_region(_pose_frame, kit)
	_sprite.scale = Vector2(s * float(facing), s * _pose_squash)
	_sprite.rotation = _pose_rotation * float(facing)
	var jitter: float = 0.0
	if shake_ticks > 0:
		jitter = (3.0 if (Engine.get_physics_frames() % 2) == 0 else -3.0)
	_sprite.position = Vector2(_pose_offset.x * float(facing) + jitter, _pose_offset.y)

	_sprite.self_modulate = Color(0.62, 0.7, 0.9) if stopped else Color.WHITE
	_flash = maxf(0.0, _flash - delta * 6.0)
	_material.set_shader_parameter("flash", _flash)
	_material.set_shader_parameter("flash_color", _flash_color)
	_material.set_shader_parameter("glint_phase", _time * 0.6)

	_shadow.global_position = Vector2(global_position.x, ground_y)
	_shadow.queue_redraw()
	queue_redraw()


func _draw_shadow() -> void:
	var height: float = maxf(0.0, ground_y - global_position.y)
	var k: float = clampf(1.0 - height / 260.0, 0.35, 1.0)
	var w: float = 46.0 * body_scale * k
	var points := PackedVector2Array()
	for i in range(20):
		var a: float = TAU * float(i) / 20.0
		points.append(Vector2(cos(a) * w, sin(a) * 7.0 * k))
	_shadow.draw_colored_polygon(points, Color(0, 0, 0, 0.35 * k))


func _draw() -> void:
	if aura > 0.0:
		var rng := RandomNumberGenerator.new()
		rng.seed = int(_time * 30.0)
		for bolt in range(4):
			var p := Vector2(rng.randf_range(-60, 60), rng.randf_range(-130, -10))
			var line := PackedVector2Array([p])
			for seg in range(4):
				p += Vector2(rng.randf_range(-18, 18), rng.randf_range(-22, 10))
				line.append(p)
			draw_polyline(line, Color(1.0, 0.95, 0.4, aura), 3.0)
			draw_polyline(line, Color(1, 1, 1, aura), 1.0)
		draw_circle(Vector2(0, -60), 70.0, Color(1.0, 0.8, 0.2, 0.12 * aura))
	if stars:
		for i in range(3):
			var a: float = _time * 5.0 + TAU * float(i) / 3.0
			var c := Vector2(cos(a) * 30.0, -128.0 + sin(a) * 8.0)
			_draw_star(c, 7.0, Color(1.0, 0.9, 0.3))
	var top: float = -120.0 * body_scale * _kscale / SCALE
	if burning:
		for i in range(5):
			var ph: float = _time * 9.0 + float(i) * 1.9
			var x: float = (float(i) - 2.0) * 14.0 + sin(ph) * 3.0
			var h: float = 16.0 + 8.0 * absf(sin(ph * 0.7))
			var base := Vector2(x, -18.0 - float(i % 2) * 26.0)
			draw_colored_polygon(PackedVector2Array([base + Vector2(-6, 0), base + Vector2(0, -h), base + Vector2(6, 0)]),
				Color(1.0, 0.5, 0.1, 0.75))
			draw_colored_polygon(PackedVector2Array([base + Vector2(-3, 0), base + Vector2(0, -h * 0.6), base + Vector2(3, 0)]),
				Color(1.0, 0.9, 0.4, 0.85))
	if shaken:
		var c := Vector2(0, top - 14.0)
		for i in range(4):
			draw_circle(c + Vector2(-18.0 + 12.0 * float(i), sin(_time * 2.0 + float(i)) * 2.0), 9.0, Color(0.32, 0.34, 0.42, 0.85))
		for i in range(3):
			var dy: float = fmod(_time * 60.0 + float(i) * 9.0, 26.0)
			draw_line(c + Vector2(-12.0 + 12.0 * float(i), 8.0 + dy), c + Vector2(-14.0 + 12.0 * float(i), 14.0 + dy),
				Color(0.55, 0.7, 1.0, 0.8), 2.0)
		var drop := Vector2(22.0 * float(facing), top + 26.0)
		draw_circle(drop, 5.0, Color(0.6, 0.85, 1.0, 0.9))
		draw_colored_polygon(PackedVector2Array([drop + Vector2(-4, -1), drop + Vector2(0, -10), drop + Vector2(4, -1)]),
			Color(0.6, 0.85, 1.0, 0.9))
	if stopped:
		var c := Vector2(0, top - 16.0)
		draw_circle(c, 13.0, Color(0.85, 0.9, 1.0, 0.9))
		draw_arc(c, 13.0, 0.0, TAU, 20, Color(0.25, 0.3, 0.5), 2.0)
		draw_line(c, c + Vector2(0, -9), Color(0.2, 0.2, 0.3), 2.0)
		draw_line(c, c + Vector2(7, 2), Color(0.2, 0.2, 0.3), 2.0)
	if shield_ticks > 0:
		var center := Vector2(34.0 * float(facing), -62.0)
		var alpha: float = clampf(float(shield_ticks) / 6.0, 0.0, 1.0)
		var arc := PackedVector2Array()
		for i in range(13):
			var a: float = -1.1 + 2.2 * float(i) / 12.0
			arc.append(center + Vector2(cos(a) * 22.0 * float(facing), sin(a) * 60.0))
		draw_polyline(arc, Color(0.45, 0.75, 1.0, alpha), 9.0)
		draw_polyline(arc, Color(0.9, 0.97, 1.0, alpha), 3.0)


func _draw_star(c: Vector2, r: float, color: Color) -> void:
	var points := PackedVector2Array()
	for i in range(10):
		var a: float = -PI / 2.0 + PI * float(i) / 5.0
		var radius: float = r if i % 2 == 0 else r * 0.45
		points.append(c + Vector2(cos(a), sin(a)) * radius)
	draw_colored_polygon(points, color)
