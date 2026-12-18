class_name GarageScreen
extends CanvasLayer

## TIỆM ĐỘ XE "SỬA XE BẢY ĐEN" (chủ dự án 2026-12-15) – bấm E ở tiệm sửa xe trên bản đồ (chợ Bình Kê).
## Nền: TRANH CỦA CHỦ DỰ ÁN (D:/GameArt/TiemXe_Garage.aseprite → game/art/garage/interior.png, 8 khung, ×2) + lớp
## ánh sáng của tranh (light_mul nhân / light_add cộng / light_dust bụi nắng) phủ lên cả xe + thợ cho hoà vào tranh.
## Xe nhiều lớp game/art/garage/bikes/<mẫu>_<lớp>.png (×2, cùng gốc) đặt trên cầu nâng; thợ Bảy Đen mechanic.png –
## tools/art/build_garage.py xuất tất cả. Món đang chọn hiện thử ngay trên xe (chưa mất tiền); E = độ (trả tiền,
## thợ siết ốc / xịt sơn, rồi nổ máy thử); R = rồ ga thử (pô lửa phụt lửa); Esc = ra về.
## Thẻ: Sơn · Tem · Trái · Bình xăng con · Pô · Vỏ · Đèn · Mua xe (mua mẫu mới hoặc đổi qua xe đã có).
## Chỉ số và giá: game/data/bike_parts.gd; xe của người chơi: game/sim/bike_state.gd.
## Dùng: var g := GarageScreen.new(); add_child(g); var r: Dictionary = await g.run()  → {"spent", "jobs"}
## Test: press(key) (KEY_W/S/A/D/E/R/ESCAPE) điều khiển như bàn phím; work_time = 0 để bỏ chờ.

signal closed(result: Dictionary)

const BikeParts := preload("res://game/data/bike_parts.gd")
const BikeState := preload("res://game/sim/bike_state.gd")
const Audio := preload("res://game/audio/audio_director.gd")
const NightLights := preload("res://game/world/night_lights.gd")
const ART: String = "res://game/art/garage/"
const META_PATH: String = "res://game/art/garage/garage.json"
const SCALE: float = 2.0
## Phút trôi mỗi lần độ một món / mua xe.
const JOB_MINUTES: int = 20
const TABS: Array[StringName] = [&"paint", &"decal", &"engine", &"carb", &"exhaust", &"tires", &"light", &"buy"]
const TAB_NAMES: Dictionary = {&"paint": "Sơn", &"decal": "Tem", &"engine": "Trái", &"carb": "Bình xăng",
	&"exhaust": "Pô", &"tires": "Vỏ xe", &"light": "Đèn", &"buy": "Mua xe"}
const STAT_KEYS: Array[String] = ["speed", "accel", "grip", "tough"]
const STAT_NAMES: Dictionary = {"speed": "Tốc độ", "accel": "Độ bốc", "grip": "Bám đường", "tough": "Lì đòn"}
const STAT_MAX: float = 200.0
const ROWS_VISIBLE: int = 7
const GREET: Array[String] = [
	"Bảy Đen nè. Độ gì cứ nói, anh làm liền tay!",
	"Xe đẹp phải có pô kêu, sơn bóng. Ngó thử món nào đi em.",
	"Tiền nào của nấy nghen. Trái 63 là hú như máy bay đó!",
]

var work_time: float = 1.1
var tab: int = 0
var row: int = 0
var spent: int = 0
var jobs: Array = []

var _meta: Dictionary = {}
var _root: Control
var _ui: Control
var _bike_root: Node2D
var _layers: Dictionary = {} # tên lớp → Sprite2D
var _flames: BikeFlames
var _smoke: ExhaustSmoke
var _glow: Sprite2D
var _mech: Sprite2D
var _bubble: Label
var _bubble_t: float = 0.0
var _sfx: Sfx
var _t: float = 0.0
var _shake: float = 0.0
var _spin: float = 0.0
var _busy: bool = false
var _sparks: Array[Dictionary] = []
var _fx: Node2D
var _bg: Sprite2D
var _light_add: Sprite2D
var _dust: Sprite2D
var _scroll: int = 0
var _preview_model: StringName = &""
var _open: bool = true


func _init() -> void:
	layer = 40


func _ready() -> void:
	if FileAccess.file_exists(META_PATH):
		var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(META_PATH))
		if parsed is Dictionary:
			_meta = parsed
	_sfx = Sfx.new()
	add_child(_sfx)
	_root = Control.new()
	_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.mouse_filter = Control.MOUSE_FILTER_STOP
	add_child(_root)
	_bg = _sheet_sprite("interior.png", 0)
	_root.add_child(_bg)
	# thợ Bảy Đen đứng cạnh cầu nâng (chân tại "mechanic" – toạ độ tranh)
	var mf: Array = _meta.get("mech_frame", [64, 132])
	var foot: Array = _meta.get("mechanic", [86, 302])
	_mech = Sprite2D.new()
	_mech.texture = load(ART + "mechanic.png")
	_mech.hframes = 3
	_mech.centered = false
	_mech.scale = Vector2(SCALE, SCALE)
	_mech.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_mech.position = Vector2(float(foot[0]) - float(mf[0]) * 0.5, float(foot[1]) - float(mf[1])) * SCALE
	_root.add_child(_mech)
	# xe trên cầu nâng
	_bike_root = Node2D.new()
	_root.add_child(_bike_root)
	for lname in ["back", "wheels", "body", "decal", "base", "engine", "carb", "exhaust"]:
		var s := Sprite2D.new()
		s.centered = false
		s.scale = Vector2(SCALE, SCALE)
		s.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		_bike_root.add_child(s)
		_layers[lname] = s
	_glow = Sprite2D.new()
	_glow.texture = NightLights.headlight_texture()
	_glow.material = NightLights.add_material()
	_glow.centered = false
	_glow.offset = Vector2(0, -24)
	_glow.scale = Vector2(3.2, 1.4)
	_glow.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	_root.add_child(_glow)
	_smoke = ExhaustSmoke.new()
	_root.add_child(_smoke)
	_flames = BikeFlames.new()
	_flames.pixel_size = 2.0
	_root.add_child(_flames)
	_fx = Node2D.new()
	_fx.draw.connect(_draw_sparks)
	_root.add_child(_fx)
	# ánh sáng của tranh phủ lên xe + thợ
	var mul := Sprite2D.new()
	mul.texture = load(ART + "light_mul.png")
	mul.centered = false
	mul.scale = Vector2(SCALE, SCALE)
	mul.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	var mm := CanvasItemMaterial.new()
	mm.blend_mode = CanvasItemMaterial.BLEND_MODE_MUL
	mul.material = mm
	_root.add_child(mul)
	_light_add = _sheet_sprite("light_add.png", 1)
	_root.add_child(_light_add)
	_dust = _sheet_sprite("light_dust.png", 0)
	_root.add_child(_dust)
	_bubble = UISkin.label("", UISkin.FS_BODY, UISkin.INK)
	_bubble.add_theme_stylebox_override("normal", UISkin.panel_style(&"paper"))
	_bubble.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_bubble.position = Vector2(40, 300)
	_bubble.size = Vector2(330, 10)
	_bubble.visible = false
	_root.add_child(_bubble)
	_ui = Control.new()
	_ui.set_anchors_preset(Control.PRESET_FULL_RECT)
	_ui.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_ui.draw.connect(_draw_ui)
	_root.add_child(_ui)
	_root.modulate.a = 0.0
	create_tween().tween_property(_root, "modulate:a", 1.0, 0.35)
	_say(GREET[randi() % GREET.size()])
	_refresh()


## Tấm 2 cột × 4 hàng (8 khung 640×360) ×2; blend 1 = cộng (lớp "screen" của tranh).
func _sheet_sprite(file: String, blend: int) -> Sprite2D:
	var sp := Sprite2D.new()
	sp.texture = load(ART + file)
	sp.hframes = 2
	sp.vframes = 4
	sp.centered = false
	sp.scale = Vector2(SCALE, SCALE)
	sp.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	if blend == 1:
		var m := CanvasItemMaterial.new()
		m.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
		sp.material = m
	return sp


func run() -> Dictionary:
	var result: Dictionary = await closed
	return result


# ================================================================== xe xem trước

## Xe đang xem: xe đang chạy + món đang chọn ở thẻ hiện tại (thử, chưa trả tiền); thẻ Mua xe: mẫu xe đang chọn.
func preview_bike() -> Dictionary:
	var cur: Dictionary = BikeState.current().duplicate()
	var t: StringName = TABS[tab]
	if t == &"buy":
		var m: StringName = BikeParts.MODEL_ORDER[row]
		for b in BikeState.bikes:
			if StringName(b["model"]) == m:
				return b.duplicate()
		return BikeParts.stock(m)
	var ids: Array[StringName] = BikeParts.part_ids(t)
	cur[t] = ids[clampi(row, 0, ids.size() - 1)]
	return cur


func _refresh() -> void:
	var bike: Dictionary = preview_bike()
	var model: StringName = StringName(bike["model"])
	var art: String = String(BikeParts.model(model)["art"])
	var pre: String = ART + "bikes/" + art + "_"
	(_layers["back"] as Sprite2D).texture = load(pre + "back.png")
	(_layers["body"] as Sprite2D).texture = load(pre + "body.png")
	(_layers["body"] as Sprite2D).modulate = BikeParts.paint_color(bike)
	var decal: StringName = StringName(bike.get("decal", &"zin"))
	(_layers["decal"] as Sprite2D).visible = decal != &"zin"
	if decal != &"zin":
		(_layers["decal"] as Sprite2D).texture = load(pre + "decal_%s.png" % decal)
	(_layers["base"] as Sprite2D).texture = load(pre + "base.png")
	(_layers["engine"] as Sprite2D).texture = load(pre + "engine_%s.png" % bike.get("engine", &"zin"))
	(_layers["carb"] as Sprite2D).texture = load(pre + "carb_%s.png" % bike.get("carb", &"zin"))
	(_layers["exhaust"] as Sprite2D).texture = load(pre + "exhaust_%s.png" % bike.get("exhaust", &"zin"))
	_set_wheels(bike)
	_glow.self_modulate = BikeParts.light_color(bike) * 0.55
	_preview_model = model
	_ui.queue_redraw()


func _set_wheels(bike: Dictionary) -> void:
	var art: String = String(BikeParts.model(StringName(bike["model"]))["art"])
	var frame: int = int(_spin / 0.05) % 2
	(_layers["wheels"] as Sprite2D).texture = load(ART + "bikes/%s_wheels_%s_%d.png" % [art, bike.get("tires", &"zin"), frame])


## Gốc vẽ xe (góc trên-trái khung 200×120 ×2) – mặt đất của xe trùng mặt bàn nâng.
func _bike_origin() -> Vector2:
	var lift: Array = _meta.get("lift", [226, 268])
	var ground: float = float(_meta.get("ground", 96))
	var fw: float = float((_meta.get("frame", [176, 100]) as Array)[0])
	return Vector2(float(lift[0]) - fw * 0.5, float(lift[1]) - ground) * SCALE


func _model_meta() -> Dictionary:
	var art: String = String(BikeParts.model(_preview_model)["art"])
	return (_meta.get("models", {}) as Dictionary).get(art, {})


func _exhaust_tip() -> Vector2:
	var bike: Dictionary = preview_bike()
	var tips: Dictionary = _model_meta().get("exhaust_tip", {})
	var tip: Array = tips.get(String(bike.get("exhaust", &"zin")), [20, 90, -1])
	return _bike_root.position + Vector2(float(tip[0]), float(tip[1])) * SCALE


# ================================================================== vòng lặp

func _process(delta: float) -> void:
	_t += delta
	var f8: int = int(_t / (float(_meta.get("interior_ms", 110)) / 1000.0)) % 8
	_bg.frame = f8
	_light_add.frame = f8
	_dust.frame = f8
	# thợ: đang làm → giơ cờ lê; rảnh → thở, thỉnh thoảng chống nạnh
	if _busy:
		_mech.frame = 1
	else:
		_mech.frame = 2 if int(_t / 3.0) % 3 == 2 else 0
	var base: Vector2 = _bike_origin()
	var shake := Vector2.ZERO
	if _shake > 0.0:
		_shake = maxf(0.0, _shake - delta)
		shake = Vector2(randf_range(-1, 1), randf_range(-1, 1)).round() * 2.0
		_spin += delta
		_set_wheels(preview_bike())
	_bike_root.position = base + shake
	var lamp: Array = _model_meta().get("lamp", [150, 30])
	_glow.position = _bike_root.position + Vector2(float(lamp[0]), float(lamp[1])) * SCALE
	if _bubble_t > 0.0:
		_bubble_t -= delta
		if _bubble_t <= 0.0:
			_bubble.visible = false
	if not _sparks.is_empty():
		for s in _sparks:
			s["age"] += delta
			s["pos"] += s["vel"] * delta
			s["vel"] += Vector2(0, 600) * delta
		_sparks = _sparks.filter(func(s: Dictionary) -> bool: return float(s["age"]) < float(s["life"]))
		_fx.queue_redraw()


func _draw_sparks() -> void:
	for s in _sparks:
		var t: float = float(s["age"]) / float(s["life"])
		var c: Color = s["col"]
		c.a = 1.0 - t
		_fx.draw_rect(Rect2((s["pos"] as Vector2).floor(), Vector2(2, 2)), c)


func _emit_sparks(at: Vector2, n: int, col: Color) -> void:
	for i in range(n):
		_sparks.append({"pos": at, "vel": Vector2(randf_range(-160, 160), randf_range(-260, -60)), "age": 0.0,
			"life": randf_range(0.3, 0.7), "col": col})


func _say(text: String, seconds: float = 3.5) -> void:
	_bubble.text = "Bảy Đen: " + text
	_bubble.visible = true
	_bubble.size = Vector2(330, 10)
	_bubble.position = Vector2(24, _mech.position.y - 12.0 - _bubble.get_minimum_size().y)
	_bubble_t = seconds


# ================================================================== phím

func _input(event: InputEvent) -> void:
	if not _open or not (event is InputEventKey):
		return
	get_viewport().set_input_as_handled()
	var key := event as InputEventKey
	if not key.pressed or (key.echo and key.physical_keycode in [KEY_E, KEY_ENTER, KEY_SPACE, KEY_ESCAPE]):
		return
	press(key.physical_keycode)


func press(code: int) -> void:
	if _busy:
		return
	match code:
		KEY_A, KEY_LEFT, KEY_Q:
			tab = posmod(tab - 1, TABS.size())
			_enter_tab()
		KEY_D, KEY_RIGHT, KEY_TAB:
			tab = posmod(tab + 1, TABS.size())
			_enter_tab()
		KEY_W, KEY_UP:
			row = posmod(row - 1, _row_count())
			_sfx.play(&"select", -8.0)
			_refresh()
		KEY_S, KEY_DOWN:
			row = posmod(row + 1, _row_count())
			_sfx.play(&"select", -8.0)
			_refresh()
		KEY_E, KEY_ENTER, KEY_SPACE, KEY_J:
			_confirm()
		KEY_R:
			rev()
		KEY_ESCAPE, KEY_BACKSPACE:
			close()


func _row_count() -> int:
	var t: StringName = TABS[tab]
	return BikeParts.MODEL_ORDER.size() if t == &"buy" else BikeParts.part_ids(t).size()


## Vào thẻ: con trỏ đứng ở món đang gắn (thẻ Mua xe: xe đang chạy).
func _enter_tab() -> void:
	_sfx.play(&"card", -8.0)
	var t: StringName = TABS[tab]
	var cur: Dictionary = BikeState.current()
	if t == &"buy":
		row = maxi(0, BikeParts.MODEL_ORDER.find(StringName(cur["model"])))
	else:
		row = maxi(0, BikeParts.part_ids(t).find(StringName(cur.get(t, &"zin"))))
	_scroll = 0
	_refresh()


func close() -> void:
	if not _open:
		return
	_open = false
	Audio.engine(false)
	var tw := create_tween()
	tw.tween_property(_root, "modulate:a", 0.0, 0.3)
	await tw.finished
	closed.emit({"spent": spent, "jobs": jobs})
	queue_free()


# ================================================================== độ / mua

func _confirm() -> void:
	var t: StringName = TABS[tab]
	if t == &"buy":
		await _buy_model(BikeParts.MODEL_ORDER[row])
		return
	var ids: Array[StringName] = BikeParts.part_ids(t)
	var id: StringName = ids[row]
	var cur: Dictionary = BikeState.current()
	if StringName(cur.get(t, &"zin")) == id:
		_say("Món này đang gắn trên xe rồi em.", 2.5)
		_sfx.play(&"select", -6.0, 0.7)
		return
	var p: Dictionary = BikeParts.part(t, id)
	var price: int = int(p.get("price", 0))
	if GameState.money < price:
		_say("Còn thiếu %s. Đi làm thêm rồi ghé nghen!" % GameState.money_text(price - GameState.money), 3.0)
		_sfx.play(&"select", -4.0, 0.6)
		return
	GameState.money -= price
	spent += price
	_busy = true
	await _work(t)
	BikeState.install(t, id)
	GameState.spend_time(JOB_MINUTES)
	jobs.append({"slot": t, "id": id, "price": price})
	_busy = false
	_refresh()
	_say(_done_line(t, id, p), 4.0)
	rev()


func _buy_model(m: StringName) -> void:
	for i in range(BikeState.bikes.size()):
		if StringName(BikeState.bikes[i]["model"]) == m:
			if i == BikeState.active:
				_say("Xe này em đang chạy đó.", 2.5)
				return
			BikeState.select(i)
			_sfx.play(&"confirm", -4.0)
			_say("Dắt %s ra. Chạy cẩn thận nghen!" % String(BikeParts.model(m)["name"]), 3.0)
			_refresh()
			rev()
			return
	var price: int = int(BikeParts.model(m)["price"])
	if GameState.money < price:
		_say("%s giá %s. Em còn thiếu %s." % [String(BikeParts.model(m)["name"]), GameState.money_text(price),
			GameState.money_text(price - GameState.money)], 3.5)
		_sfx.play(&"select", -4.0, 0.6)
		return
	GameState.money -= price
	spent += price
	BikeState.add_model(m)
	GameState.spend_time(JOB_MINUTES)
	jobs.append({"slot": &"buy", "id": m, "price": price})
	Audio.sfx(&"coin", -4.0)
	_refresh()
	_say("Xe mới cáu cạnh! Muốn độ gì thì qua mấy thẻ kia.", 4.0)
	rev()


## Thợ làm: xịt sơn / dán tem (xì xì + bụi màu) hoặc siết ốc (tạch tạch + tia lửa hàn) trong work_time giây.
func _work(t: StringName) -> void:
	var center: Vector2 = _bike_root.position + Vector2(100, 70) * SCALE
	var painting: bool = t == &"paint" or t == &"decal"
	Audio.sfx(&"spray" if painting else &"wrench", -4.0)
	var steps: int = 4
	for i in range(steps):
		if painting:
			var bike: Dictionary = preview_bike()
			_emit_sparks(center + Vector2(randf_range(-120, 120), randf_range(-60, 20)), 10, BikeParts.paint_color(bike))
		else:
			_emit_sparks(center + Vector2(randf_range(-60, 60), randf_range(-10, 40)), 12, Color(1.0, 0.8, 0.3))
		if work_time > 0.0:
			await get_tree().create_timer(work_time / float(steps)).timeout
	Audio.sfx(&"coin", -6.0)


func _done_line(t: StringName, id: StringName, p: Dictionary) -> String:
	var pname: String = String(p.get("name", ""))
	match t:
		&"paint":
			return "Sơn %s bóng loáng! Phơi nắng chút là khô." % pname.to_lower()
		&"engine":
			return "Lên %s rồi! Nghe tiếng máy đi em." % pname if id != &"zin" else "Trả lại trái zin, êm ru."
		&"carb":
			return "Gắn %s – vô ga là bốc!" % pname.to_lower() if id != &"zin" else "Về bình zin, tiết kiệm xăng."
		&"exhaust":
			if id == &"po_lua":
				return "Pô xăng lửa đó! Rồ ga thử coi – lửa phụt ra sau luôn!"
			return "%s xong. Nghe đanh chưa?" % pname
		&"tires":
			return "Thay %s xong. Chạy thử coi bám không." % pname.to_lower()
		&"light":
			return "Đèn %s – tối chạy ngoài đường nhìn sang lắm." % pname
	return "Xong %s!" % pname.to_lower()


## Rồ ga thử: tiếng máy hú, xe rung, bánh sau quay; pô lửa phụt lửa 3 lần, pô thường xả khói.
func rev() -> void:
	var bike: Dictionary = preview_bike()
	var s: Dictionary = BikeParts.stats(bike)
	var loud: bool = bool(s["loud"])
	Audio.sfx(&"rev", -2.0 if loud else -6.0, 1.15 if loud else 1.0)
	_shake = 1.2
	var tip: Vector2 = _exhaust_tip()
	for i in range(5):
		_smoke.emit(tip, Vector2(-40, -18))
		if bool(s["fire"]) and i % 2 == 0:
			_flames.burst(tip, Vector2.LEFT, i == 0)
			Audio.sfx(&"backfire", -4.0, randf_range(0.9, 1.1))
		if not is_inside_tree():
			return
		await get_tree().create_timer(0.22).timeout


# ================================================================== bảng bên phải

## Bảng bên phải bám mép phải khung nhìn (gốc 1152×648, co giãn "expand").
func _panel_rect() -> Rect2:
	var view: Vector2 = _ui.get_viewport_rect().size if _ui != null else Vector2(1152, 648)
	return Rect2(view.x - 404.0, 12.0, 392.0, view.y - 24.0)


func _draw_ui() -> void:
	var ci: Control = _ui
	var PANEL: Rect2 = _panel_rect()
	UISkin.draw_panel(ci, PANEL, &"wood")
	var x0: float = PANEL.position.x + 22.0
	var w: float = PANEL.size.x - 44.0
	var y: float = PANEL.position.y + 34.0
	UISkin.draw_text(ci, Vector2(x0, y), "TIỆM ĐỘ XE BẢY ĐEN", UISkin.FS_BODY, UISkin.GOLD, true, HORIZONTAL_ALIGNMENT_LEFT,
		-1.0, 4)
	y += 26.0
	var cur: Dictionary = BikeState.current()
	UISkin.draw_text(ci, Vector2(x0, y), _fit("Xe: " + String(BikeParts.model(StringName(cur["model"]))["name"]), UISkin.FS_SMALL, w - 110.0),
		UISkin.FS_SMALL, UISkin.INK)
	UISkin.draw_text(ci, Vector2(x0, y), GameState.money_text(GameState.money), UISkin.FS_SMALL, UISkin.INK_GREEN, true,
		HORIZONTAL_ALIGNMENT_RIGHT, w)
	y += 14.0
	# thẻ: 2 hàng × 4
	var tw: float = (w - 6.0) / 4.0
	for i in range(TABS.size()):
		var r := Rect2(x0 + float(i % 4) * (tw + 2.0), y + float(i / 4) * 30.0, tw, 28.0)
		UISkin.draw_panel(ci, r, &"tab_on" if i == tab else &"tab_off")
		UISkin.draw_text(ci, Vector2(r.position.x, UISkin.baseline_in(r.position.y, r.size.y)), TAB_NAMES[TABS[i]],
			UISkin.FS_SMALL, UISkin.INK if i == tab else UISkin.CREAM, i == tab, HORIZONTAL_ALIGNMENT_CENTER, r.size.x)
	y += 66.0
	# danh sách
	var list := Rect2(x0 - 4.0, y, w + 8.0, ROWS_VISIBLE * 34.0 + 12.0)
	UISkin.draw_panel(ci, list, &"paper")
	var n: int = _row_count()
	if row < _scroll:
		_scroll = row
	elif row >= _scroll + ROWS_VISIBLE:
		_scroll = row - ROWS_VISIBLE + 1
	var t: StringName = TABS[tab]
	for k in range(_scroll, mini(n, _scroll + ROWS_VISIBLE)):
		var ry: float = list.position.y + 6.0 + float(k - _scroll) * 34.0
		var rr := Rect2(list.position.x + 6.0, ry, list.size.x - 12.0, 32.0)
		if k == row:
			ci.draw_rect(rr, Color(0.95, 0.78, 0.4, 0.55))
			ci.draw_rect(Rect2(rr.position, Vector2(4, rr.size.y)), UISkin.INK_RED)
		_draw_row(ci, t, k, rr)
	if _scroll > 0:
		UISkin.draw_text(ci, Vector2(list.end.x - 20.0, list.position.y + 14.0), "^", UISkin.FS_SMALL, UISkin.INK_SOFT)
	if _scroll + ROWS_VISIBLE < n:
		UISkin.draw_text(ci, Vector2(list.end.x - 20.0, list.end.y - 4.0), "v", UISkin.FS_SMALL, UISkin.INK_SOFT)
	y = list.end.y + 18.0
	# mô tả
	for line in _wrap(_row_desc(t, row), w, 2):
		UISkin.draw_text(ci, Vector2(x0, y), line, UISkin.FS_SMALL, UISkin.INK)
		y += 14.0
	y += 6.0
	# chỉ số: hiện tại (đặc) → thử (vàng: tăng / đỏ: giảm)
	var now: Dictionary = BikeState.stats()
	var pv: Dictionary = BikeParts.stats(preview_bike())
	for key in STAT_KEYS:
		UISkin.draw_text(ci, Vector2(x0, y + 11.0), STAT_NAMES[key], UISkin.FS_SMALL, UISkin.INK, true)
		var bar := Rect2(x0 + 96.0, y, w - 150.0, 14.0)
		ci.draw_rect(bar, Color(0.1, 0.07, 0.05))
		var a: float = clampf(float(now[key]) / STAT_MAX, 0.0, 1.0)
		var b: float = clampf(float(pv[key]) / STAT_MAX, 0.0, 1.0)
		ci.draw_rect(Rect2(bar.position, Vector2(bar.size.x * minf(a, b), bar.size.y)), Color(0.85, 0.72, 0.45))
		if b > a:
			ci.draw_rect(Rect2(bar.position + Vector2(bar.size.x * a, 0), Vector2(bar.size.x * (b - a), bar.size.y)),
				Color(0.45, 0.95, 0.4))
		elif a > b:
			ci.draw_rect(Rect2(bar.position + Vector2(bar.size.x * b, 0), Vector2(bar.size.x * (a - b), bar.size.y)),
				Color(0.9, 0.3, 0.25))
		var diff: int = int(round(float(pv[key]) - float(now[key])))
		var txt: String = str(int(pv[key])) + (" (%+d)" % diff if diff != 0 else "")
		UISkin.draw_text(ci, Vector2(bar.end.x + 6.0, y + 11.0), txt, UISkin.FS_SMALL,
			UISkin.INK_GREEN if diff > 0 else (UISkin.INK_RED if diff < 0 else UISkin.INK), diff != 0)
		y += 22.0
	var flags: PackedStringArray = []
	if bool(pv["fire"]):
		flags.append("Pô phun lửa")
	if bool(pv["loud"]):
		flags.append("Tiếng máy to")
	if bool(pv["offroad"]):
		flags.append("Chạy lề đất tốt")
	flags.append("Tối đa %d km/h" % int(BikeParts.top_kmh(pv)))
	var fy: float = y + 8.0
	for line in _wrap(" · ".join(flags), w, 2):
		UISkin.draw_text(ci, Vector2(x0, fy), line, UISkin.FS_SMALL, UISkin.INK_RED)
		fy += 14.0
	# phím
	var hy: float = PANEL.end.y - 20.0
	UISkin.draw_text(ci, Vector2(x0, hy - 16.0), "[A/D] Thẻ   [W/S] Chọn   [E] " + ("Mua / Chạy xe này" if t == &"buy" else "Độ món này"),
		UISkin.FS_SMALL, UISkin.INK_SOFT)
	UISkin.draw_text(ci, Vector2(x0, hy), "[R] Rồ ga thử   [Esc] Ra về", UISkin.FS_SMALL, UISkin.INK_SOFT)


## Ngắt chữ theo bề rộng (font pixel FS_SMALL), tối đa max_lines dòng (dòng cuối cắt "…").
static func _wrap(text: String, width: float, max_lines: int) -> PackedStringArray:
	var out: PackedStringArray = []
	var line: String = ""
	for word in text.split(" "):
		var test: String = word if line == "" else line + " " + word
		if UISkin.text_size(test).x > width and line != "":
			out.append(line)
			line = word
		else:
			line = test
	if line != "":
		out.append(line)
	if out.size() > max_lines:
		out.resize(max_lines)
		out[max_lines - 1] = out[max_lines - 1] + "…"
	return out


func _draw_row(ci: Control, t: StringName, k: int, rr: Rect2) -> void:
	var cur: Dictionary = BikeState.current()
	var title: String
	var right: String
	var right_col: Color = UISkin.INK
	var tx: float = rr.position.x + 12.0
	if t == &"buy":
		var m: StringName = BikeParts.MODEL_ORDER[k]
		var info: Dictionary = BikeParts.model(m)
		title = String(info["name"])
		if StringName(cur["model"]) == m:
			right = "đang chạy ✓"
			right_col = UISkin.INK_GREEN
		elif BikeState.owns_model(m):
			right = "đã có"
			right_col = UISkin.INK_GREEN
		else:
			right = GameState.money_text(int(info["price"]))
			right_col = UISkin.INK if GameState.money >= int(info["price"]) else UISkin.INK_RED
	else:
		var id: StringName = BikeParts.part_ids(t)[k]
		var p: Dictionary = BikeParts.part(t, id)
		title = String(p.get("name", ""))
		if t == &"paint" or t == &"light":
			var col: Color = BikeParts.paint_color({"model": cur["model"], "paint": id}) if t == &"paint" \
				else BikeParts.light_color({"light": id})
			ci.draw_rect(Rect2(tx, rr.position.y + 8.0, 16, 16), UISkin.INK)
			ci.draw_rect(Rect2(tx + 2, rr.position.y + 10.0, 12, 12), col)
			tx += 24.0
		if StringName(cur.get(t, &"zin")) == id:
			right = "đang gắn ✓"
			right_col = UISkin.INK_GREEN
		else:
			var price: int = int(p.get("price", 0))
			right = "miễn phí" if price == 0 else GameState.money_text(price)
			right_col = UISkin.INK if GameState.money >= price else UISkin.INK_RED
	var base_y: float = UISkin.baseline_in(rr.position.y, rr.size.y, UISkin.FS_BODY)
	var room: float = rr.end.x - 16.0 - UISkin.text_size(right, UISkin.FS_SMALL, true).x - tx
	UISkin.draw_text(ci, Vector2(tx, base_y), _fit(title, UISkin.FS_BODY, room), UISkin.FS_BODY, UISkin.INK, false)
	UISkin.draw_text(ci, Vector2(rr.position.x, UISkin.baseline_in(rr.position.y, rr.size.y)), right, UISkin.FS_SMALL,
		right_col, true, HORIZONTAL_ALIGNMENT_RIGHT, rr.size.x - 8.0)


## Cắt chữ cho vừa bề rộng (thêm "…") – không để chữ tràn khung.
static func _fit(text: String, size: int, width: float, bold: bool = false) -> String:
	if UISkin.text_size(text, size, bold).x <= width:
		return text
	var t: String = text
	while t.length() > 1 and UISkin.text_size(t + "…", size, bold).x > width:
		t = t.substr(0, t.length() - 1)
	return t.strip_edges() + "…"


func _row_desc(t: StringName, k: int) -> String:
	if t == &"buy":
		return String(BikeParts.model(BikeParts.MODEL_ORDER[k]).get("desc", ""))
	var id: StringName = BikeParts.part_ids(t)[k]
	return String(BikeParts.part(t, id).get("desc", BikeParts.SLOT_NAMES.get(t, "")))
