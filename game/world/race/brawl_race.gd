extends Node

## ĐUA XE ĐỐI KHÁNG – Trường đua Bình Kê (chủ dự án 2026-12-15; thay nhà thờ cũ trên bản đồ).
## Góc nhìn sau lưng xe, đường giả 3D (đoạn đường chiếu phối cảnh, có cua + dốc) vẽ ở độ phân giải 320×180 rồi
## phóng ×4 cho ra pixel. Đường đua kín, đua một mạch từ cổng XUẤT PHÁT tới cổng ĐÍCH với 5–7 tay đua khác.
## Vừa chạy vừa đánh: J đấm, K đạp (đạp đẩy đối thủ dạt ra), đối thủ cũng đánh lại; hết sức thì té xe (mất vài giây
## rồi dựng xe chạy tiếp). Xe đã độ ở tiệm Bảy Đen chạy đúng chỉ số (game/data/bike_parts.gd): tốc độ tối đa, độ bốc,
## bám đường (ôm cua), lì đòn (sức), bánh gai (chạy lề đất), pô xăng lửa = L/Shift XẢ LỬA tăng tốc (3 lần, lửa đốt
## luôn đứa bám đuôi).
## Phím: W/↑ ga · S/↓ thắng · A/D (←/→) lái · J đấm · K đạp · L/Shift xả lửa · Esc bỏ cuộc.
## Hình: game/art/brawl/ (tools/art/build_brawl_race.py). Nhạc: track "race" của AudioDirector.
## Dùng: var r := BrawlRace.new(); r.setup(&"de_ruong", seed); add_child(r); var res: Dictionary = await r.run()
## Kết quả: {cancelled, course, place, racers, time, knockouts, crashes, top_kmh}
## Test: autopilot = true (tự lái, tự đánh), time_scale để chạy nhanh.

signal finished(result: Dictionary)

const BikeParts := preload("res://game/data/bike_parts.gd")
const BikeState := preload("res://game/sim/bike_state.gd")
const Audio := preload("res://game/audio/audio_director.gd")
const ART: String = "res://game/art/brawl/"
## Về đích: chiếu ~10 giây clip bốc đầu (chủ dự án chọn: youtube.com/watch?v=cK-jVH6SnA0, đoạn 34,5–44,5 s).
const FINISH_VIDEO: String = "res://game/art/brawl/finish_boc_dau.ogv"

const VW: int = 576                # dựng 576×324 rồi phóng ×2 lên 1152×648 (cùng mật độ điểm ảnh với tranh tiệm xe)
const VH: int = 324
const K: float = VW / 320.0        # hệ số đổi các khoảng cách màn hình viết theo khung cũ 320×180
const SEG: float = 200.0
const ROAD_W: float = 2000.0       # nửa bề rộng đường (đơn vị thế giới)
const RUMBLE: int = 3
const DRAW_DIST: int = 150
const CAM_H: float = 1000.0
const DEPTH: float = 0.84          # 1 / tan(nửa góc nhìn 100°)
const PX_WORLD: float = CAM_H / (VW * 0.5)  # 1 px hình = ~3,47 đơn vị: xe đối thủ ngang hàng = đúng cỡ xe mình (1:1)
## Cỡ thật của từng vật so với khung vẽ (cây dừa cao vút, ba gác ngang cỡ xe máy…)
const PROP_SCALE: Dictionary = {
	"palm": 2.6, "banana": 1.7, "straw": 1.5, "pole": 2.4, "sign": 1.4, "arrow_l": 1.3, "arrow_r": 1.3, "hut": 2.4,
	"house": 2.6, "tires": 1.3, "crowd0": 1.7, "crowd1": 1.7, "rock": 1.8, "lamp": 2.2, "bagac": 0.85, "billboard": 2.2,
	"tube_g": 2.6, "tube_p": 2.6, "tube_w": 2.6, "cafe": 2.4, "stilt": 2.6, "nipa": 1.9, "thotnot": 2.8, "jars": 1.4,
	"altar": 1.5,
}
## Vật bắc ngang đường (cổng) – vẽ theo bề rộng đường, không tính đâm.
const SPANS: Array[String] = ["start", "finish", "gate_ap"]
## Nền 3 lớp: tốc độ cuộn (px / đơn vị cua) – nhỏ để vào cua không quay vòng vòng (chủ dự án 2026-12-15: "chóng mặt").
const PARALLAX: Dictionary = {"sky": 2.5, "far": 7.0, "mid": 16.0}
const HORIZON_Y: float = VH * 0.5 + 6.0
const KMH_UNITS: float = 75.0      # 1 km/h = 75 đơn vị/giây
const CENTRIFUGAL: float = 0.3
const PLAYER_Z: float = CAM_H * DEPTH  # camera đứng sau xe người chơi một khoảng

## Đường đua: tên, nền trời, phí vào cửa, thưởng hạng 1/2/3, số đối thủ, km/h đối thủ [min, max], độ dài (đoạn),
## độ cua / độ dốc, vật bên đường, bảng màu, số xe ba gác chạy chậm.
const COURSES: Dictionary = {
	&"de_ruong": {"name": "Đường đê ruộng lúa", "sky": "day", "entry": 100000, "prize": [800000, 300000, 100000],
		"rivals": 5, "kmh": [118.0, 138.0], "length": 3000, "curvy": 1.0, "hilly": 0.5, "traffic": 3, "seed": 11,
		"props": ["palm", "banana", "straw", "hut", "pole", "sign", "palm", "banana"],
		"village": ["tube_g", "tube_p", "tube_w", "cafe", "house", "hut", "jars", "altar", "palm"],
		"water": {"side": 1.0, "from": 2.9, "to": 7.0, "near": ["nipa", "palm", "stilt"],
			"colors": [Color("5a9ab8"), Color("528fac")], "bank": Color("9a7a52")},
		"colors": {"grass": [Color("6cae48"), Color("62a242")], "rumble": [Color("e0e0dc"), Color("d23a2e")],
			"road": [Color("6a6a70"), Color("646469")], "lane": Color("f0f0ea"), "fog": Color("c8e4fa")}},
	&"dua_song": {"name": "Đường dừa ven sông", "sky": "river", "entry": 300000, "prize": [2500000, 1000000, 400000],
		"rivals": 6, "kmh": [138.0, 160.0], "length": 3600, "curvy": 1.2, "hilly": 1.0, "traffic": 5, "seed": 23,
		"props": ["palm", "palm", "banana", "hut", "pole", "arrow_l", "arrow_r", "nipa"],
		"village": ["stilt", "cafe", "tube_g", "tube_w", "hut", "jars", "palm", "house"],
		"water": {"side": -1.0, "from": 2.5, "to": 26.0, "near": ["nipa", "stilt", "nipa", "palm"],
			"colors": [Color("e8a878"), Color("d89a70")], "bank": Color("8a6a48")},
		"colors": {"grass": [Color("8aa84a"), Color("7c9a42")], "rumble": [Color("f2f0e8"), Color("2a6ad0")],
			"road": [Color("706a68"), Color("6a6462")], "lane": Color("fff0c0"), "fog": Color("f8d8b0")}},
	&"that_son": {"name": "Đèo Thất Sơn về đêm", "sky": "night", "entry": 800000, "prize": [7000000, 3000000, 1000000],
		"rivals": 7, "kmh": [158.0, 182.0], "length": 4200, "curvy": 1.45, "hilly": 1.6, "traffic": 6, "seed": 37,
		"props": ["rock", "lamp", "thotnot", "tires", "arrow_l", "arrow_r", "thotnot", "rock"],
		"village": ["tube_w", "tube_g", "cafe", "thotnot", "altar", "lamp"],
		"colors": {"grass": [Color("2e3a3a"), Color("283434")], "rumble": [Color("c8c8d0"), Color("c02a2a")],
			"road": [Color("3a3a44"), Color("36363f")], "lane": Color("e8e070"), "fog": Color("2a2444")}},
}
## Xe người chơi xuất phát ở đây (sau vạch, đối thủ xếp lưới quanh).
const START_Z: float = 1200.0
const ORDER: Array[StringName] = [&"de_ruong", &"dua_song", &"that_son"]
## Thưởng hạng chỉ tính đủ lần đầu mỗi ngày mỗi đường; đua lại trong ngày nhận REPLAY_FACTOR.
const REPLAY_FACTOR: float = 0.1
const RIVAL_NAMES: Array[String] = ["Tèo Bốc Đầu", "Ba Khùng", "Út Lụi", "Sáu Xăng Lửa", "Hai Lúa Côn Tay",
	"Bảy Bánh Gai", "Tư Trái 63", "Năm Lì Đòn", "Chín Ngựa Sắt", "Mười Bông Mai"]
const PAINTS: Array[Color] = [Color(0.9, 0.2, 0.18), Color(0.15, 0.4, 0.85), Color(0.95, 0.8, 0.15), Color(0.2, 0.7, 0.3),
	Color(0.95, 0.5, 0.12), Color(0.6, 0.3, 0.8), Color(0.15, 0.15, 0.18), Color(0.92, 0.92, 0.9)]
const SHIRTS: Array[Color] = [Color(0.95, 0.95, 0.92), Color(0.2, 0.2, 0.24), Color(0.85, 0.25, 0.3),
	Color(0.3, 0.55, 0.9), Color(0.95, 0.75, 0.2), Color(0.3, 0.7, 0.45), Color(0.9, 0.5, 0.7)]

enum Phase { COUNTDOWN, RACE, FINISH, DONE }

var autopilot: bool = false
## Chiếu clip lúc về đích (tắt khi chạy headless / test).
var finish_video: bool = DisplayServer.get_name() != "headless"
var _video_layer: CanvasLayer
var _video_skip: bool = false
var time_scale: float = 1.0
var course_id: StringName = &"de_ruong"
var phase: int = Phase.COUNTDOWN
## Esc mở bảng tạm dừng (chủ dự án 2026-12-17: Esc không được thoát ngay): đứng hình, chọn Tiếp tục / Bỏ cuộc.
var paused: bool = false
var pause_pick: int = 0
const PAUSE_OPTIONS: Array[String] = ["Tiếp tục đua", "Bỏ cuộc (mất phí vào cửa)"]

# đường
var _curve: PackedFloat32Array = PackedFloat32Array()
var _hy: PackedFloat32Array = PackedFloat32Array()   # độ cao đầu mỗi đoạn
var _props: Array = []                               # mỗi đoạn: [[tên, x (đơn vị nửa đường), hệ số cỡ], …]
var _seg_count: int = 0
var _finish_z: float = 0.0
var _course: Dictionary = {}
var _rng := RandomNumberGenerator.new()

# người chơi
var pz: float = 0.0
var px: float = 0.0
var speed: float = 0.0
var hp: float = 100.0
var hp_max: float = 100.0
var max_speed: float = 0.0
var _accel: float = 0.0
var _grip: float = 100.0
var _fire: bool = false
var _offroad_ok: bool = false
var boosts: int = 0
var _boost_t: float = 0.0
var _pose: String = "ride0"
var _lean: float = 0.0             # -1 … 1: ôm cua trái / phải (theo tay lái + độ cong đường)
var _pose_t: float = 0.0
var _attack: String = ""
var _attack_hit: bool = false
var _crash_t: float = 0.0
var _crash_x: float = 0.0
var _hit_t: float = 0.0
var _shake: float = 0.0
var _keys: Dictionary = {}
var time: float = 0.0
var knockouts: int = 0
var crashes: int = 0
var top_kmh: float = 0.0
var place: int = 0
var _finish_t: float = 0.0
var _countdown: float = 3.4
var _sky_off: float = 0.0
var _flames: Array[Dictionary] = []
var _sparks: Array[Dictionary] = []
var _msg: String = ""
var _msg_t: float = 0.0

# đối thủ + xe chậm
var rivals: Array[Dictionary] = []
var _traffic: Array[Dictionary] = []
var _finished_rivals: int = 0

# hình
var _riders: Texture2D
var _props_tex: Texture2D
var _sky: Texture2D
var _far: Texture2D
var _tint: Color = Color.WHITE   # ánh sáng chung lên nhà cửa / xe (đêm tối xanh, chiều vàng cam)
var _mid: Texture2D
var _rmeta: Dictionary = {}
var _pmeta: Dictionary = {}
var _paint: Color
var _shirt: Color = Color(0.92, 0.3, 0.22)
var _helmet: Color = Color(0.96, 0.96, 0.94)

# cây cảnh
var _vp: SubViewport
var _canvas: Node2D
var _screen_layer: CanvasLayer
var _post: ShaderMaterial
var _flash: float = 0.0
var _hud_layer: CanvasLayer
var _hud: Control
var _sfx_cd: float = 0.0


func setup(p_course: StringName, seed_value: int = 1) -> void:
	course_id = p_course if COURSES.has(p_course) else &"de_ruong"
	_course = COURSES[course_id]
	_rng.seed = seed_value * 7919 + int(_course["seed"])


static func course_info(id: StringName) -> Dictionary:
	return COURSES.get(id, {})


## Đường đua đã mở: đường đầu luôn mở; đường sau mở khi đã về top 3 ở đường trước.
static func unlocked(id: StringName) -> bool:
	var i: int = ORDER.find(id)
	if i <= 0:
		return i == 0
	var best: int = int(BikeState.record(ORDER[i - 1]).get("best", 0))
	return best >= 1 and best <= 3


## Tiền thưởng theo hạng (0 nếu ngoài top 3); first = lần đầu hôm nay ở đường này.
static func prize_for(id: StringName, p_place: int, first: bool) -> int:
	var prizes: Array = (COURSES.get(id, {}) as Dictionary).get("prize", [])
	if p_place < 1 or p_place > prizes.size():
		return 0
	var amount: int = int(prizes[p_place - 1])
	return amount if first else int(round(float(amount) * REPLAY_FACTOR))


func _ready() -> void:
	if _course.is_empty():
		setup(course_id)
	_load_art()
	_build_track()
	_setup_player()
	_setup_rivals()
	_build_view()
	Audio.music(&"race", 0.6)
	Audio.engine(true, 0.0)


func run() -> Dictionary:
	var result: Dictionary = await finished
	return result


# ================================================================== dựng

func _load_art() -> void:
	_riders = load(ART + "riders.png")
	_props_tex = load(ART + "props.png")
	_sky = load(ART + "sky_%s.png" % String(_course["sky"]))
	_far = load(ART + "far_%s.png" % String(_course["sky"]))
	_mid = load(ART + "mid_%s.png" % String(_course["sky"]))
	match String(_course["sky"]):
		"night":
			_tint = Color(0.5, 0.52, 0.78)
		"river":
			_tint = Color(1.0, 0.9, 0.8)
	for pair in [["riders.json", "_rmeta"], ["props.json", "_pmeta"]]:
		var path: String = ART + String(pair[0])
		if FileAccess.file_exists(path):
			var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
			if parsed is Dictionary:
				set(String(pair[1]), parsed)


func _add_road(enter: int, hold: int, leave: int, curve: float, height: float) -> void:
	var start_y: float = _hy[_hy.size() - 1] if _hy.size() > 0 else 0.0
	var end_y: float = start_y + height * SEG
	var total: int = enter + hold + leave
	for n in range(total):
		var c: float
		if n < enter:
			c = curve * _ease_in(float(n) / float(maxi(enter, 1)))
		elif n < enter + hold:
			c = curve
		else:
			c = curve * (1.0 - _ease_in(float(n - enter - hold) / float(maxi(leave, 1))))
		_curve.append(c)
		var t: float = float(n + 1) / float(total)
		_hy.append(start_y + (end_y - start_y) * (0.5 - cos(t * PI) * 0.5))
		_props.append([])


static func _ease_in(t: float) -> float:
	return t * t


func _build_track() -> void:
	var length: int = int(_course["length"])
	var curvy: float = float(_course["curvy"])
	var hilly: float = float(_course["hilly"])
	_add_road(0, 80, 0, 0.0, 0.0)
	while _curve.size() < length - 140:
		var kind: float = _rng.randf()
		var n: int = _rng.randi_range(20, 60)
		var curve: float = _rng.randf_range(1.5, 4.5) * curvy * (1.0 if _rng.randf() < 0.5 else -1.0)
		var height: float = _rng.randf_range(-40.0, 40.0) * hilly
		if kind < 0.25:
			_add_road(n / 2, n, n / 2, 0.0, height)
		elif kind < 0.75:
			_add_road(n / 2, n, n / 2, curve, height * 0.5)
		else:
			# khúc chữ S
			_add_road(n / 3, n / 2, n / 3, curve, height * 0.3)
			_add_road(n / 3, n / 2, n / 3, -curve, -height * 0.3)
	_add_road(30, 300, 30, 0.0, 0.0)
	_seg_count = _curve.size()
	_finish_z = float(_seg_count - 330) * SEG
	# vật bên đường: xóm (nhà san sát HAI bên) xen đồng/kênh (cây, rơm, dừa nước)
	var kinds: Array = _course["props"]
	var village: Array = _course.get("village", kinds)
	var water: Dictionary = _course.get("water", {})
	var fseg0: int = int(_finish_z / SEG)
	for i in range(36, _seg_count):
		var in_village: bool = (i / 110) % 2 == 0 or absi(i - fseg0) < 60
		if in_village and i % 110 == 0:
			(_props[i] as Array).append(["gate_ap", 0.0, 2.7])
		for side in [-1.0, 1.0]:
			var wet: bool = not water.is_empty() and float(water["side"]) == side
			if in_village and i % 4 == (0 if side < 0.0 else 2):
				var k: String = String(village[_rng.randi() % village.size()])
				if wet:
					k = String((water["near"] as Array)[_rng.randi() % (water["near"] as Array).size()])
				var x: float = 1.75 if k.begins_with("tube") or k in ["house", "cafe", "stilt", "hut"] else 1.45
				(_props[i] as Array).append([k, side * (x + _rng.randf_range(0.0, 0.15)), 1.0])
			elif not in_village and (i % 6 == (1 if side < 0.0 else 4) or _rng.randf() < 0.04):
				var k2: String = String(kinds[_rng.randi() % kinds.size()])
				if wet:
					k2 = String((water["near"] as Array)[_rng.randi() % (water["near"] as Array).size()])
				if k2 == "arrow_l" or k2 == "arrow_r":
					if absf(_curve[i]) < 1.5:
						continue
					k2 = "arrow_l" if _curve[i] < 0.0 else "arrow_r"
					if side != (1.0 if _curve[i] < 0.0 else -1.0):
						continue
				var hi: float = 2.3 if wet else 2.8
				(_props[i] as Array).append([k2, side * _rng.randf_range(1.4, hi), 1.0])
	# khán giả hai bên vạch xuất phát / đích + cổng
	for i in range(4, 30, 3):
		(_props[i] as Array).append(["crowd0", -1.5, 1.0])
		(_props[i] as Array).append(["crowd1", 1.5, 1.0])
	(_props[12] as Array).append(["start", 0.0, 2.6])
	var fseg: int = int(_finish_z / SEG)
	(_props[fseg] as Array).append(["finish", 0.0, 2.6])
	for i in range(fseg - 24, fseg + 6, 3):
		(_props[i] as Array).append(["crowd1", -1.5, 1.0])
		(_props[i] as Array).append(["crowd0", 1.5, 1.0])
		(_props[i] as Array).append(["tires", -1.25, 1.0])
	# xe ba gác chở dừa chạy chậm giữa đường
	for k in range(int(_course["traffic"])):
		_traffic.append({"z": _rng.randf_range(0.15, 0.85) * _finish_z, "x": _rng.randf_range(-0.6, 0.6),
			"speed": _rng.randf_range(35.0, 55.0) * KMH_UNITS})


func _setup_player() -> void:
	var bike: Dictionary = BikeState.current()
	var s: Dictionary = BikeParts.stats(bike)
	max_speed = BikeParts.top_kmh(s) * KMH_UNITS
	_accel = max_speed / (5.0 * 100.0 / maxf(float(s["accel"]), 40.0))
	_grip = float(s["grip"])
	hp_max = float(s["tough"])
	hp = hp_max
	_fire = bool(s["fire"])
	_offroad_ok = bool(s["offroad"])
	boosts = 3 if _fire else 0
	_paint = BikeParts.paint_color(bike)
	pz = START_Z
	px = 0.0


func _setup_rivals() -> void:
	var n: int = int(_course["rivals"])
	var names: Array = RIVAL_NAMES.duplicate()
	for i in range(n):
		var nm: String = String(names.pop_at(_rng.randi() % names.size()))
		var kmh: float = _rng.randf_range(float(_course["kmh"][0]), float(_course["kmh"][1]))
		var row_i: int = i / 2
		rivals.append({"name": nm, "z": START_Z + float(row_i - 1) * 420.0 + 200.0, "x": -0.45 if i % 2 == 0 else 0.45,
			"speed": 0.0, "max": kmh * KMH_UNITS, "hp": 70.0 + _rng.randf_range(0.0, 30.0) * (1.0 + ORDER.find(course_id) * 0.3),
			"hp_max": 0.0, "paint": PAINTS[_rng.randi() % PAINTS.size()], "shirt": SHIRTS[_rng.randi() % SHIRTS.size()],
			"helmet": PAINTS[_rng.randi() % PAINTS.size()], "pose": "ride0", "pose_t": 0.0, "crash_t": 0.0,
			"atk_cd": _rng.randf_range(1.0, 3.0), "lane": -0.45 if i % 2 == 0 else 0.45, "done": false, "time": 0.0,
			"aggr": _rng.randf_range(0.4, 1.0)})
		rivals[i]["hp_max"] = rivals[i]["hp"]


func _build_view() -> void:
	_vp = SubViewport.new()
	_vp.size = Vector2i(VW, VH)
	_vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	_vp.canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_NEAREST
	add_child(_vp)
	_canvas = Node2D.new()
	_canvas.draw.connect(_draw_scene)
	_vp.add_child(_canvas)
	_screen_layer = CanvasLayer.new()
	_screen_layer.layer = 20
	add_child(_screen_layer)
	var screen := TextureRect.new()
	screen.texture = _vp.get_texture()
	screen.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	screen.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	screen.stretch_mode = TextureRect.STRETCH_SCALE
	screen.set_anchors_preset(Control.PRESET_FULL_RECT)
	_screen_layer.add_child(screen)
	# hậu kỳ: chỉnh màu, bloom, hơi nóng, mờ tốc độ, vignette (race_post.gdshader)
	_post = ShaderMaterial.new()
	_post.shader = load("res://game/world/race/race_post.gdshader")
	var night: bool = String(_course.get("sky", "day")) == "night"
	_post.set_shader_parameter("haze", 0.0 if night else 1.0)
	_post.set_shader_parameter("horizon", HORIZON_Y / float(VH))
	_post.set_shader_parameter("bloom", 0.7 if night else 0.35)
	if night:
		_post.set_shader_parameter("shadow_tint", Vector3(0.85, 0.88, 1.15))
		_post.set_shader_parameter("light_tint", Vector3(1.1, 1.0, 0.85))
	elif String(_course.get("sky", "")) == "river":
		_post.set_shader_parameter("light_tint", Vector3(1.1, 1.0, 0.86))
	screen.material = _post
	_hud_layer = CanvasLayer.new()
	_hud_layer.layer = 21
	add_child(_hud_layer)
	_hud = Control.new()
	_hud.set_anchors_preset(Control.PRESET_FULL_RECT)
	_hud.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_hud.draw.connect(_draw_hud)
	_hud_layer.add_child(_hud)


# ================================================================== phím

func _input(event: InputEvent) -> void:
	if not (event is InputEventKey) or phase == Phase.DONE:
		return
	var key := event as InputEventKey
	if is_instance_valid(_video_layer):
		get_viewport().set_input_as_handled()
		if key.pressed and not key.echo and key.physical_keycode in [KEY_E, KEY_J, KEY_SPACE, KEY_ENTER, KEY_KP_ENTER,
				KEY_ESCAPE]:
			_video_skip = true
		return
	get_viewport().set_input_as_handled()
	var code: int = key.physical_keycode
	if paused:
		if key.pressed and not key.echo:
			match code:
				KEY_W, KEY_UP, KEY_S, KEY_DOWN:
					pause_pick = 1 - pause_pick
					Audio.sfx(&"ui_move", -6.0)
				KEY_E, KEY_J, KEY_SPACE, KEY_ENTER, KEY_KP_ENTER:
					press(&"resume" if pause_pick == 0 else &"quit")
				KEY_ESCAPE:
					press(&"resume")
		return
	var act: StringName = &""
	match code:
		KEY_W, KEY_UP:
			act = &"throttle"
		KEY_S, KEY_DOWN:
			act = &"brake"
		KEY_A, KEY_LEFT:
			act = &"left"
		KEY_D, KEY_RIGHT:
			act = &"right"
		KEY_J:
			act = &"punch"
		KEY_K:
			act = &"kick"
		KEY_L, KEY_SHIFT:
			act = &"boost"
		KEY_ESCAPE:
			act = &"cancel"
	if act == &"":
		return
	if act in [&"throttle", &"brake", &"left", &"right"]:
		_keys[act] = key.pressed
	elif key.pressed and not key.echo:
		press(act)


## Bấm một lần (test cũng gọi): punch / kick / boost / cancel (mở bảng tạm dừng) / resume / quit (bỏ cuộc thật).
func press(act: StringName) -> void:
	if paused and not act in [&"resume", &"quit", &"cancel"]:
		return
	match act:
		&"punch", &"kick":
			_start_attack(String(act))
		&"boost":
			_start_boost()
		&"cancel":
			if phase == Phase.DONE:
				return
			if paused:
				press(&"resume")
				return
			paused = true
			pause_pick = 0
			_keys.clear()
			Audio.engine(true, 0.0)
			Audio.sfx(&"ui_move", -4.0)
			_hud.queue_redraw()
		&"resume":
			paused = false
			_hud.queue_redraw()
		&"quit":
			paused = false
			if phase != Phase.DONE:
				_end(true)


func hold(act: StringName, on: bool) -> void:
	_keys[act] = on


func _held(act: StringName) -> bool:
	return bool(_keys.get(act, false))


# ================================================================== mô phỏng

func _physics_process(delta: float) -> void:
	if phase == Phase.DONE:
		return
	if paused:
		_hud.queue_redraw()
		return
	var dt: float = delta * time_scale
	var steps: int = maxi(1, int(ceil(time_scale)))
	for i in range(steps):
		_step(dt / float(steps))
	_canvas.queue_redraw()
	_hud.queue_redraw()


func _step(dt: float) -> void:
	_msg_t = maxf(0.0, _msg_t - dt)
	_shake = maxf(0.0, _shake - dt)
	_sfx_cd = maxf(0.0, _sfx_cd - dt)
	_update_fx(dt)
	if phase == Phase.COUNTDOWN:
		var before: int = int(ceil(_countdown))
		_countdown -= dt
		var after: int = int(ceil(_countdown))
		if after != before and after > 0:
			Audio.sfx(&"bike_horn" if after == 1 else &"ui_move", -6.0)
		if _countdown <= 0.0:
			phase = Phase.RACE
			_say("ĐUA!", 1.0)
			Audio.sfx(&"rev", -2.0)
		Audio.engine(true, 0.35 if _held(&"throttle") or autopilot else 0.05)
		return
	if phase == Phase.RACE:
		time += dt
	if autopilot:
		_autopilot(dt)
	_update_player(dt)
	_update_rivals(dt)
	_update_traffic(dt)
	_update_place()
	if phase == Phase.RACE and pz >= _finish_z:
		phase = Phase.FINISH
		_finish_t = 2.4
		_update_place()
		_say("VỀ ĐÍCH – HẠNG %d!" % place, 2.4)
		_flash = 0.55
		Audio.sfx(&"levelup" if place <= 3 else &"bike_horn", -2.0)
	if phase == Phase.FINISH:
		_finish_t -= dt
		if _finish_t <= 0.0 and not is_instance_valid(_video_layer):
			if finish_video and ResourceLoader.exists(FINISH_VIDEO):
				_play_finish_video()
			else:
				_end(false)


func _seg_index(z: float) -> int:
	return clampi(int(floor(z / SEG)), 0, _seg_count - 1)


func _update_player(dt: float) -> void:
	var seg: int = _seg_index(pz)
	var cap: float = max_speed * (1.25 if _boost_t > 0.0 else 1.0)
	if _crash_t > 0.0:
		_crash_t -= dt
		speed = maxf(0.0, speed - max_speed * 1.2 * dt)
		pz += speed * dt
		if _crash_t <= 0.0:
			px = clampf(px, -0.8, 0.8)
			hp = maxf(hp, hp_max * 0.55)
			_say("Dựng xe chạy tiếp!", 1.2)
		return
	var pct: float = speed / max_speed
	var steer: float = dt * 2.0 * pct
	if phase == Phase.FINISH:
		_keys[&"throttle"] = false
	if _held(&"left"):
		px -= steer
	elif _held(&"right"):
		px += steer
	px -= steer * pct * _curve[seg] * CENTRIFUGAL * (100.0 / maxf(_grip, 50.0))
	if _boost_t > 0.0:
		_boost_t -= dt
		speed += _accel * 1.8 * dt
	elif _held(&"throttle") and phase == Phase.RACE:
		speed += _accel * dt
	elif _held(&"brake"):
		speed -= max_speed * 0.8 * dt
	else:
		speed -= max_speed * 0.18 * dt
	# lề đất: chậm lại (bánh gai đỡ hơn) + đụng vật bên đường thì té
	if absf(px) > 1.0:
		var limit: float = max_speed * (0.7 if _offroad_ok else 0.3)
		if speed > limit:
			speed -= max_speed * (0.6 if _offroad_ok else 1.4) * dt
		if _rng.randf() < 0.5:
			_spark(Vector2(VW * 0.5 + _rng.randf_range(-10, 10) * K, VH - 4), Color(0.7, 0.6, 0.4))
		var water: Dictionary = _course.get("water", {})
		if not water.is_empty() and signf(px) == float(water["side"]) and absf(px) > float(water["from"]) - 0.05:
			_crash("Lọt xuống kênh!" if float(water["to"]) < 10.0 else "Lọt xuống sông!")
			return
		for p in _props[seg]:
			var w: float = _prop_half_width(String(p[0])) * float(p[2])
			if String(p[0]) not in SPANS and absf(px - float(p[1])) < w + 0.12 and pct > 0.25:
				_crash("Đâm vô %s!" % _prop_label(String(p[0])))
				return
	speed = clampf(speed, 0.0, cap)
	px = clampf(px, -2.6, 2.6)
	pz += speed * dt
	top_kmh = maxf(top_kmh, speed / KMH_UNITS)
	# tư thế
	if _pose_t > 0.0:
		_pose_t -= dt
		if _attack != "" and not _attack_hit and _pose_t < 0.17:
			_attack_hit = true
			_resolve_attack()
		if _pose_t <= 0.0:
			_attack = ""
	if _pose_t <= 0.0:
		if _hit_t > 0.0:
			_pose = "hit"
		else:
			_pose = _lean_pose(_lean, "ride1" if int(time * 8.0) % 2 == 1 and speed > 100.0 else "ride0")
	_hit_t = maxf(0.0, _hit_t - dt)
	var hand: float = (1.0 if _held(&"right") else 0.0) - (1.0 if _held(&"left") else 0.0)
	var want: float = clampf(hand * 0.75 + clampf(_curve[seg] * 0.9, -0.7, 0.7) * pct, -1.0, 1.0)
	_lean = move_toward(_lean, want, dt * 3.5)
	_sky_off += _curve[seg] * pct * dt
	Audio.engine(true, clampf(0.15 + pct * 0.85, 0.0, 1.0))
	if _fire and _held(&"throttle") and pct > 0.3 and _rng.randf() < dt * 0.8:
		_flame(false)


func _crash(why: String) -> void:
	_crash_t = 2.6
	_crash_x = px
	crashes += 1
	_shake = 0.5
	_pose = "crash"
	Audio.sfx(&"crash", -2.0)
	_say(why, 1.6)


## Tư thế nghiêng: |lean| 0.15 / 0.45 / 0.75 → bậc 1 / 2 / 3.
static func _lean_pose(lean: float, upright: String) -> String:
	var a: float = absf(lean)
	if a < 0.15:
		return upright
	var step: int = 1 if a < 0.45 else (2 if a < 0.75 else 3)
	return "lean_%s%d" % ["l" if lean < 0.0 else "r", step]


func _prop_half_width(k: String) -> float:
	var r: Array = _pmeta.get(k, [0, 0, 32, 32])
	return float(r[2]) * float(PROP_SCALE.get(k, 1.0)) * PX_WORLD / ROAD_W * 0.5


func _prop_label(k: String) -> String:
	match k:
		"palm":
			return "cây dừa"
		"banana":
			return "bụi chuối"
		"straw":
			return "đống rơm"
		"pole":
			return "cột điện"
		"hut":
			return "nhà lá"
		"rock":
			return "tảng đá"
		"lamp":
			return "cột đèn"
		"tires":
			return "chồng lốp"
		"tube_g", "tube_p", "tube_w", "house":
			return "nhà người ta"
		"cafe":
			return "quán cà phê võng"
		"stilt":
			return "nhà sàn"
		"nipa":
			return "bụi dừa nước"
		"thotnot":
			return "cây thốt nốt"
		"jars":
			return "hàng lu nước"
		"altar":
			return "bàn thờ thiên"
	return "bảng hiệu"


# ------------------------------------------------------------------ đánh nhau

func _start_attack(kind: String) -> void:
	if phase == Phase.COUNTDOWN or _crash_t > 0.0 or _pose_t > 0.0:
		return
	var target: Dictionary = _nearest_rival(320.0, 1.0)
	var side: float = -1.0
	if not target.is_empty():
		side = signf(float(target["x"]) - px)
		if side == 0.0:
			side = -1.0
	_attack = kind
	_attack_hit = false
	_pose = "%s_%s" % [kind, "l" if side < 0.0 else "r"]
	_pose_t = 0.32 if kind == "punch" else 0.45
	Audio.sfx(&"whoosh", -10.0, 1.3)


func _resolve_attack() -> void:
	var side: float = -1.0 if _pose.ends_with("_l") else 1.0
	var reach: float = 0.62 if _attack == "kick" else 0.5
	for r in rivals:
		if float(r["crash_t"]) > 0.0 or bool(r["done"]):
			continue
		var dz: float = float(r["z"]) - pz
		var dx: float = (float(r["x"]) - px) * side
		if absf(dz) < 300.0 and dx > 0.05 and dx < reach:
			var dmg: float = _rng.randf_range(7.0, 11.0) if _attack == "punch" else _rng.randf_range(12.0, 18.0)
			r["hp"] = float(r["hp"]) - dmg
			r["pose"] = "hit"
			r["pose_t"] = 0.3
			if _attack == "kick":
				r["x"] = float(r["x"]) + 0.3 * side
				r["speed"] = float(r["speed"]) * 0.85
			_shake = 0.15
			Audio.sfx(&"punch" if _attack == "punch" else &"kick", -3.0, _rng.randf_range(0.9, 1.1))
			_spark(Vector2(VW * 0.5 + side * 44.0 * K, VH - 60.0 * K), Color(1, 0.9, 0.4), 8)
			if float(r["hp"]) <= 0.0:
				_rival_crash(r, true)
			return
	Audio.sfx(&"whoosh", -12.0, 0.8)


func _rival_crash(r: Dictionary, by_player: bool) -> void:
	r["crash_t"] = 3.4
	r["hp"] = 0.0
	r["pose"] = "crash"
	if by_player:
		knockouts += 1
		_say("%s té xe!" % String(r["name"]), 1.4)
	Audio.sfx(&"crash", -6.0)


func _nearest_rival(max_dz: float, max_dx: float) -> Dictionary:
	var best: Dictionary = {}
	var best_d: float = INF
	for r in rivals:
		if float(r["crash_t"]) > 0.0 or bool(r["done"]):
			continue
		var dz: float = absf(float(r["z"]) - pz)
		var dx: float = absf(float(r["x"]) - px)
		if dz < max_dz and dx < max_dx and dz + dx * 400.0 < best_d:
			best_d = dz + dx * 400.0
			best = r
	return best


func _start_boost() -> void:
	if not _fire or boosts <= 0 or _boost_t > 0.0 or phase != Phase.RACE or _crash_t > 0.0:
		if not _fire and phase == Phase.RACE:
			_say("Phải gắn pô xăng lửa mới xả lửa được!", 1.4)
		return
	boosts -= 1
	_boost_t = 1.6
	_flame(true)
	Audio.sfx(&"backfire", 0.0)
	_say("XẢ LỬA!", 0.9)
	# lửa đốt đứa bám đuôi
	for r in rivals:
		var dz: float = pz - float(r["z"])
		if dz > 0.0 and dz < 420.0 and absf(float(r["x"]) - px) < 0.45 and float(r["crash_t"]) <= 0.0:
			r["hp"] = float(r["hp"]) - 15.0
			r["pose"] = "hit"
			r["pose_t"] = 0.4
			r["speed"] = float(r["speed"]) * 0.8
			if float(r["hp"]) <= 0.0:
				_rival_crash(r, true)


func _player_hit(dmg: float, from_side: float) -> void:
	if _crash_t > 0.0:
		return
	hp -= dmg * 100.0 / maxf(hp_max, 50.0)
	_hit_t = 0.25
	_flash = maxf(_flash, 0.18)
	_shake = 0.2
	px += from_side * -0.08
	Audio.sfx(&"punch", -4.0, 0.8)
	_spark(Vector2(VW * 0.5 - from_side * 20.0 * K, VH - 46.0 * K), Color(1, 0.5, 0.4), 6)
	if hp <= 0.0:
		hp = 0.0
		_crash("Bị đánh té xe!")


# ------------------------------------------------------------------ đối thủ

func _update_rivals(dt: float) -> void:
	for r in rivals:
		if bool(r["done"]):
			r["z"] = float(r["z"]) + float(r["speed"]) * dt
			continue
		if float(r["pose_t"]) > 0.0:
			r["pose_t"] = float(r["pose_t"]) - dt
			if float(r["pose_t"]) <= 0.0 and String(r["pose"]) != "crash":
				r["pose"] = "ride0"
		if float(r["crash_t"]) > 0.0:
			r["crash_t"] = float(r["crash_t"]) - dt
			r["speed"] = maxf(0.0, float(r["speed"]) - float(r["max"]) * 1.2 * dt)
			r["z"] = float(r["z"]) + float(r["speed"]) * dt
			if float(r["crash_t"]) <= 0.0:
				r["hp"] = float(r["hp_max"]) * 0.6
				r["pose"] = "ride0"
				r["x"] = clampf(float(r["x"]), -0.8, 0.8)
			continue
		if phase == Phase.COUNTDOWN:
			continue
		# bám đuôi cao su: bị bỏ xa thì nhanh hơn chút, vượt xa thì chậm lại – cuộc đua luôn sát nút
		var gap: float = float(r["z"]) - pz
		var band: float = 1.0
		if gap < -3000.0:
			band = 1.08
		elif gap > 8000.0:
			band = 0.93
		var target: float = float(r["max"]) * band * (0.96 + 0.04 * sin(time * 0.7 + float(r["aggr"]) * 9.0))
		if float(r["speed"]) < target:
			r["speed"] = minf(target, float(r["speed"]) + float(r["max"]) / 5.0 * dt)
		else:
			r["speed"] = maxf(target, float(r["speed"]) - float(r["max"]) / 4.0 * dt)
		# lái: giữ làn, né xe phía trước, áp sát người chơi để đánh
		var want: float = float(r["lane"])
		var near_player: bool = absf(gap) < 900.0
		if near_player and float(r["aggr"]) > 0.55 and _crash_t <= 0.0:
			want = px + (0.42 if float(r["x"]) > px else -0.42)
		for o in rivals:
			if is_same(o, r) or float(o["crash_t"]) > 0.0:
				continue
			var dz: float = float(o["z"]) - float(r["z"])
			if dz > 0.0 and dz < 600.0 and absf(float(o["x"]) - float(r["x"])) < 0.3:
				want = float(o["x"]) + (0.5 if float(r["x"]) >= float(o["x"]) else -0.5)
		for t in _traffic:
			var dz2: float = float(t["z"]) - float(r["z"])
			if dz2 > 0.0 and dz2 < 1500.0 and absf(float(t["x"]) - float(r["x"])) < 0.4:
				want = float(t["x"]) + (0.6 if float(r["x"]) >= float(t["x"]) else -0.6)
		want = clampf(want, -0.85, 0.85)
		r["steer"] = clampf((want - float(r["x"])) * 3.0, -0.6, 0.6)
		r["x"] = move_toward(float(r["x"]), want, dt * 0.9)
		r["z"] = float(r["z"]) + float(r["speed"]) * dt
		# đánh người chơi khi kề bên
		r["atk_cd"] = float(r["atk_cd"]) - dt
		var dzp: float = float(r["z"]) - pz
		var dxp: float = float(r["x"]) - px
		if float(r["atk_cd"]) <= 0.0 and absf(dzp) < 280.0 and absf(dxp) < 0.55 and _crash_t <= 0.0 \
				and phase == Phase.RACE:
			var skill: float = float(ORDER.find(course_id)) * 0.15 + 0.4
			r["atk_cd"] = _rng.randf_range(1.4, 2.6) / (0.6 + float(r["aggr"]) * skill)
			var kick: bool = _rng.randf() < 0.4
			var toward: String = "l" if dxp > 0.0 else "r"
			r["pose"] = ("kick_" if kick else "punch_") + toward
			r["pose_t"] = 0.4
			if _rng.randf() < 0.75:
				_player_hit(_rng.randf_range(10.0, 15.0) if kick else _rng.randf_range(6.0, 9.0), signf(dxp))
				if kick:
					px -= signf(dxp) * 0.2
		# đụng xe người chơi: hai bên dạt ra
		if absf(dzp) < 160.0 and absf(dxp) < 0.22 and _crash_t <= 0.0:
			var push: float = 0.12 * (1.0 if dxp >= 0.0 else -1.0)
			r["x"] = float(r["x"]) + push
			px -= push * 0.6
			if _sfx_cd <= 0.0:
				_sfx_cd = 0.4
				Audio.sfx(&"kick", -10.0, 1.4)
		if float(r["z"]) >= _finish_z and not bool(r["done"]):
			r["done"] = true
			r["time"] = time
			_finished_rivals += 1


func _update_traffic(dt: float) -> void:
	for t in _traffic:
		t["z"] = float(t["z"]) + float(t["speed"]) * dt
		var dz: float = float(t["z"]) - pz
		if _crash_t <= 0.0 and absf(dz) < 180.0 and absf(float(t["x"]) - px) < 0.32:
			if speed - float(t["speed"]) > max_speed * 0.3:
				_crash("Tông xe ba gác chở dừa!")
			else:
				speed = float(t["speed"]) * 0.9
				px += 0.1 * (1.0 if px >= float(t["x"]) else -1.0)
		for r in rivals:
			if float(r["crash_t"]) > 0.0:
				continue
			var dz2: float = float(t["z"]) - float(r["z"])
			if absf(dz2) < 150.0 and absf(float(t["x"]) - float(r["x"])) < 0.25:
				_rival_crash(r, false)


func _update_place() -> void:
	var ahead: int = 0
	for r in rivals:
		if bool(r["done"]) and phase != Phase.FINISH:
			ahead += 1
		elif bool(r["done"]) and float(r["time"]) <= time:
			ahead += 1
		elif not bool(r["done"]) and float(r["z"]) > pz:
			ahead += 1
	if phase != Phase.FINISH or place == 0:
		place = ahead + 1


func _autopilot(dt: float) -> void:
	var seg: int = _seg_index(pz)
	# cua gắt: nhả ga khi văng ra gần lề (như người chơi phải làm)
	var drift: float = absf(_curve[seg]) * CENTRIFUGAL * 100.0 / maxf(_grip, 50.0)
	_keys[&"throttle"] = not (drift > 0.9 and absf(px) > 0.55)
	var want: float = clampf(_curve[seg] * 0.08, -0.5, 0.5)
	for t in _traffic:
		var dz: float = float(t["z"]) - pz
		if dz > 0.0 and dz < 2500.0 and absf(float(t["x"]) - px) < 0.45:
			want = float(t["x"]) + (0.65 if px >= float(t["x"]) else -0.65)
	want = clampf(want, -0.8, 0.8)
	_keys[&"left"] = px > want + 0.05
	_keys[&"right"] = px < want - 0.05
	if not _nearest_rival(260.0, 0.55).is_empty() and _rng.randf() < dt * 3.0:
		press(&"kick" if _rng.randf() < 0.5 else &"punch")
	if _fire and boosts > 0 and _rng.randf() < dt * 0.1:
		press(&"boost")


## Clip về đích: phủ màn đen, phim giữa màn theo đúng tỉ lệ, tắt nhạc/tiếng máy để nghe tiếng gốc. Bấm E/Esc bỏ qua.
func _play_finish_video() -> void:
	var stream: VideoStream = load(FINISH_VIDEO)
	if stream == null:
		_end(false)
		return
	Audio.engine(false)
	_video_skip = false
	var lyr := CanvasLayer.new()
	lyr.layer = 40
	add_child(lyr)
	_video_layer = lyr
	var view: Vector2 = get_viewport().get_visible_rect().size
	var shade := ColorRect.new()
	shade.color = Color(0.02, 0.01, 0.03, 1.0)
	shade.size = view
	lyr.add_child(shade)
	var border := ColorRect.new()
	border.color = Color(0.95, 0.78, 0.3)
	lyr.add_child(border)
	var vp := VideoStreamPlayer.new()
	vp.stream = stream
	vp.expand = true
	vp.bus = Audio._bus_or_master(Audio.BUS_SFX)
	lyr.add_child(vp)
	var title := Label.new()
	title.text = "VỀ ĐÍCH – HẠNG %d/%d!" % [place, rivals.size() + 1]
	title.add_theme_font_override("font", UISkin.font(true))
	title.add_theme_font_size_override("font_size", UISkin.FS_BIG)
	title.add_theme_color_override("font_color", UISkin.GOLD)
	title.add_theme_color_override("font_outline_color", Color(0.1, 0.04, 0.02))
	title.add_theme_constant_override("outline_size", 6)
	lyr.add_child(title)
	var hint := Label.new()
	hint.text = "E / Esc: bỏ qua"
	hint.add_theme_font_override("font", UISkin.font())
	hint.add_theme_font_size_override("font_size", UISkin.FS_SMALL)
	hint.add_theme_color_override("font_color", UISkin.DIM)
	lyr.add_child(hint)
	var muted: Dictionary = {}
	for bus in [Audio.BUS_MUSIC, Audio.BUS_AMB]:
		var bi: int = AudioServer.get_bus_index(bus)
		if bi >= 0:
			muted[bi] = AudioServer.is_bus_mute(bi)
			AudioServer.set_bus_mute(bi, true)
	vp.play()
	var limit: float = vp.get_stream_length()
	if limit <= 0.0:
		limit = 10.5
	var t: float = 0.0
	while is_inside_tree() and vp.is_playing() and not _video_skip and t < limit + 0.5:
		var tex: Texture2D = vp.get_video_texture()
		var src: Vector2 = tex.get_size() if tex != null and tex.get_width() > 0 else Vector2(16, 9)
		var box := Rect2(view.x * 0.08, view.y * 0.16, view.x * 0.84, view.y * 0.72)
		var k: float = minf(box.size.x / src.x, box.size.y / src.y)
		var sz: Vector2 = (src * k).floor()
		vp.size = sz
		vp.position = (box.position + (box.size - sz) * 0.5).floor()
		border.position = vp.position - Vector2(4, 4)
		border.size = sz + Vector2(8, 8)
		title.position = Vector2(vp.position.x, vp.position.y - 58.0)
		hint.position = Vector2(vp.position.x + sz.x - 130.0, vp.position.y + sz.y + 10.0)
		await get_tree().process_frame
		t += get_process_delta_time()
	vp.stop()
	for bi in muted:
		AudioServer.set_bus_mute(int(bi), bool(muted[bi]))
	if is_instance_valid(lyr):
		lyr.queue_free()
	_end(false)


func _end(cancelled: bool) -> void:
	if phase == Phase.DONE:
		return
	phase = Phase.DONE
	Audio.engine(false)
	finished.emit({"cancelled": cancelled, "course": course_id, "place": place, "racers": rivals.size() + 1,
		"time": time, "knockouts": knockouts, "crashes": crashes, "top_kmh": top_kmh})


# ================================================================== hiệu ứng

func _say(text: String, seconds: float) -> void:
	_msg = text
	_msg_t = seconds


func _spark(at: Vector2, col: Color, n: int = 1) -> void:
	for i in range(n):
		_sparks.append({"pos": at, "vel": Vector2(_rng.randf_range(-60, 60), _rng.randf_range(-70, 10)) * K, "age": 0.0,
			"col": col})


func _flame(big: bool) -> void:
	_flames.append({"age": 0.0, "len": 22.0 if big else 11.0})
	if not big:
		Audio.sfx(&"backfire", -12.0, _rng.randf_range(0.9, 1.2))


func _update_fx(dt: float) -> void:
	_flash = maxf(0.0, _flash - dt * 1.6)
	if _post != null:
		var fast: float = clampf((speed / maxf(max_speed, 1.0) - 0.55) / 0.45, 0.0, 1.0) * 0.5
		_post.set_shader_parameter("speed", 1.0 if _boost_t > 0.0 else fast)
		_post.set_shader_parameter("flash", _flash)
	for s in _sparks:
		s["age"] = float(s["age"]) + dt
		s["pos"] = (s["pos"] as Vector2) + (s["vel"] as Vector2) * dt
		s["vel"] = (s["vel"] as Vector2) + Vector2(0, 160) * dt
	_sparks = _sparks.filter(func(s: Dictionary) -> bool: return float(s["age"]) < 0.5)
	for f in _flames:
		f["age"] = float(f["age"]) + dt
	_flames = _flames.filter(func(f: Dictionary) -> bool: return float(f["age"]) < 0.3)
	if _boost_t > 0.0 and _rng.randf() < 0.5:
		_flames.append({"age": 0.0, "len": 16.0})


# ================================================================== vẽ (320×180)

func _project(wx: float, wy: float, wz: float, cam_x: float, cam_y: float, cam_z: float) -> Vector3:
	## → (x màn hình, y màn hình, tỉ lệ)
	var cz: float = wz - cam_z
	if cz <= 0.01:
		cz = 0.01
	var s: float = DEPTH / cz
	return Vector3(VW * 0.5 + s * (wx - cam_x) * VW * 0.5, VH * 0.5 - s * (wy - cam_y) * VH * 0.5, s)


func _seg_y(z: float) -> float:
	var i: int = _seg_index(z)
	var prev: float = _hy[i - 1] if i > 0 else 0.0
	var t: float = fposmod(z, SEG) / SEG
	return lerpf(prev, _hy[i], t)


func _draw_scene() -> void:
	var cols: Dictionary = _course["colors"]
	var shake := Vector2.ZERO
	if _shake > 0.0:
		shake = Vector2(_rng.randi_range(-2, 2), _rng.randi_range(-1, 1))
	_canvas.position = shake
	# trời (lặp ngang theo cua)
	# nền 3 lớp, mỗi lớp cuộn một tốc độ (chậm) theo cua; chân lớp xa/gần nằm ngay chân trời
	_draw_band(_sky, PARALLAX["sky"], HORIZON_Y - float(_sky.get_height()))
	_draw_band(_far, PARALLAX["far"], HORIZON_Y - float(_far.get_height()))
	_draw_band(_mid, PARALLAX["mid"], HORIZON_Y - float(_mid.get_height()))
	var fog: Color = cols["fog"]
	_canvas.draw_rect(Rect2(-4, HORIZON_Y - 1.0, VW + 8, VH), (cols["grass"][0] as Color).darkened(0.1))
	var base_i: int = _seg_index(pz - PLAYER_Z)
	var cam_z: float = pz - PLAYER_Z
	var cam_y: float = CAM_H + _seg_y(pz)
	var cam_x: float = px * ROAD_W
	var base_pct: float = fposmod(pz - PLAYER_Z, SEG) / SEG
	var dx: float = -_curve[base_i] * base_pct
	var x_acc: float = 0.0
	var maxy: float = VH
	var proj: Array = [] # mỗi đoạn vẽ: [chỉ số, p1, p2, clip]
	var road_quads: Array = [] # vẽ đường SAU khi phủ hết cỏ – cỏ đoạn xa không đè lên mép đường đoạn gần (hết vệt xanh)
	for n in range(DRAW_DIST):
		var i: int = base_i + n
		if i >= _seg_count - 1:
			break
		var z1: float = float(i) * SEG
		var z2: float = z1 + SEG
		var y1: float = _hy[i - 1] if i > 0 else 0.0
		var y2: float = _hy[i]
		var p1: Vector3 = _project(x_acc, y1, z1, cam_x, cam_y, cam_z)
		var p2: Vector3 = _project(x_acc + dx, y2, z2, cam_x, cam_y, cam_z)
		x_acc += dx
		dx += _curve[i]
		if z1 - cam_z <= DEPTH or p2.y >= p1.y or p2.y >= maxy:
			proj.append([i, p1, p2, maxy, false])
			continue
		var fog_k: float = clampf(float(n) / float(DRAW_DIST), 0.0, 1.0)
		fog_k = fog_k * fog_k * 0.85
		var alt: int = (i / RUMBLE) % 2
		var grass: Color = (cols["grass"][alt] as Color).lerp(fog, fog_k)
		_canvas.draw_rect(Rect2(-4, p2.y, VW + 8, p1.y - p2.y + 1), grass)
		road_quads.append([i, p1, p2, alt, fog_k])
		proj.append([i, p1, p2, maxy, true])
		maxy = p2.y
	var water: Dictionary = _course.get("water", {})
	for qi in range(road_quads.size() - 1, -1, -1): # xa → gần
		var q: Array = road_quads[qi]
		var i: int = q[0]
		var p1: Vector3 = q[1]
		var p2: Vector3 = q[2]
		var alt: int = q[3]
		var fog_k: float = q[4]
		var rumble: Color = (cols["rumble"][alt] as Color).lerp(fog, fog_k)
		var road: Color = (cols["road"][alt] as Color).lerp(fog, fog_k)
		var w1: float = p1.z * ROAD_W * VW * 0.5
		var w2: float = p2.z * ROAD_W * VW * 0.5
		if not water.is_empty():
			# kênh / sông dọc đường: bờ đất + mặt nước (vạch sóng lấp lánh theo đoạn)
			var sd: float = float(water["side"])
			var a0: float = float(water["from"])
			var a1: float = float(water["to"])
			var bank: Color = (water["bank"] as Color).lerp(fog, fog_k)
			var wc: Color = ((water["colors"] as Array)[alt] as Color).lerp(fog, fog_k * 0.7)
			_poly_x(p1, p2, w1, w2, sd, a0 - 0.12, a0, bank)
			_poly_x(p1, p2, w1, w2, sd, a0, a1, wc)
			if (i + int(time * 3.0)) % 5 == 0:
				_poly_x(p1, p2, w1, w2, sd, a0 + 0.4, a0 + 0.55, wc.lightened(0.25))
		var r1: float = w1 / 6.0
		var r2: float = w2 / 6.0
		_poly(p1.x - w1 - r1, p1.y, p1.x - w1, p2.x - w2, p2.y, p2.x - w2 - r2, rumble)
		_poly(p1.x + w1, p1.y, p1.x + w1 + r1, p2.x + w2 + r2, p2.y, p2.x + w2, rumble)
		_poly(p1.x - w1, p1.y, p1.x + w1, p2.x + w2, p2.y, p2.x - w2, road)
		if alt == 0:
			var l1: float = w1 / 40.0
			var l2: float = w2 / 40.0
			var lane: Color = (cols["lane"] as Color).lerp(fog, fog_k)
			for k in [-1, 1]:
				var lx1: float = p1.x + w1 * 0.33 * k
				var lx2: float = p2.x + w2 * 0.33 * k
				_poly(lx1 - l1, p1.y, lx1 + l1, lx2 + l2, p2.y, lx2 - l2, lane)
		# vạch xuất phát / đích ca rô
		if i == 12 or i == int(_finish_z / SEG):
			_checker(p1, p2, w1, w2)
	# vật + xe: xa → gần
	var buckets: Dictionary = {}
	for r in rivals:
		var ri: int = _seg_index(float(r["z"]))
		if not buckets.has(ri):
			buckets[ri] = []
		(buckets[ri] as Array).append(r)
	for t in _traffic:
		var ti: int = _seg_index(float(t["z"]))
		if not buckets.has(ti):
			buckets[ti] = []
		(buckets[ti] as Array).append(t)
	for k in range(proj.size() - 1, 0, -1):
		var e: Array = proj[k]
		var i: int = e[0]
		var p1: Vector3 = e[1]
		var clip: float = e[3]
		for p in _props[i]:
			_draw_prop(String(p[0]), p1.x + p1.z * float(p[1]) * ROAD_W * VW * 0.5, p1.y, p1.z * float(p[2]), clip)
		if buckets.has(i):
			var list: Array = buckets[i]
			list.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return float(a["z"]) > float(b["z"]))
			for obj in list:
				var p2: Vector3 = e[2]
				var t: float = fposmod(float(obj["z"]), SEG) / SEG
				var sx: float = lerpf(p1.x, p2.x, t)
				var sy: float = lerpf(p1.y, p2.y, t)
				var sc: float = lerpf(p1.z, p2.z, t)
				var ox: float = sx + sc * float(obj["x"]) * ROAD_W * VW * 0.5
				if obj.has("name"):
					_draw_rider(obj, ox, sy, sc, clip)
				else:
					_draw_prop("bagac", ox, sy, sc, clip)
	_draw_player()
	for s in _sparks:
		var c: Color = s["col"]
		c.a = 1.0 - float(s["age"]) / 0.5
		_canvas.draw_rect(Rect2((s["pos"] as Vector2).floor(), Vector2(2, 2)), c)
	if _boost_t > 0.0:
		# vệt gió hai bên khi xả lửa
		for k in range(10):
			var yy: float = fposmod(time * 400.0 + k * 37.0, VH)
			var xx: float = 8.0 + fposmod(k * 53.0, 40.0)
			_canvas.draw_line(Vector2(xx, yy), Vector2(xx - 4, yy + 10), Color(1, 1, 1, 0.5))
			_canvas.draw_line(Vector2(VW - xx, yy), Vector2(VW - xx + 4, yy + 10), Color(1, 1, 1, 0.5))
	if String(_course["sky"]) == "night":
		_canvas.draw_rect(Rect2(-4, -4, VW + 8, VH + 8), Color(0.05, 0.04, 0.12, 0.18))


func _draw_band(tex: Texture2D, rate: float, y: float) -> void:
	if tex == null:
		return
	var w: float = float(tex.get_width())
	var off: float = fposmod(_sky_off * rate, w)
	for k in range(-1, 2):
		_canvas.draw_texture(tex, Vector2(floorf(-off + k * w), floorf(y)))


func _poly(x1: float, y1: float, x2: float, x3: float, y2: float, x4: float, c: Color) -> void:
	if absf(y1 - y2) < 0.01:
		return
	# draw_primitive: tứ giác vẽ thẳng, không tam giác hoá (đoạn đường thoái hoá ở xa không báo lỗi)
	_canvas.draw_primitive(PackedVector2Array([Vector2(x1, y1), Vector2(x2, y1), Vector2(x3, y2), Vector2(x4, y2)]),
		PackedColorArray([c, c, c, c]), PackedVector2Array())


## Dải song song với đường, từ a0 đến a1 (đơn vị nửa bề rộng đường) về phía side.
func _poly_x(p1: Vector3, p2: Vector3, w1: float, w2: float, side: float, a0: float, a1: float, c: Color) -> void:
	var x1a: float = p1.x + w1 * a0 * side
	var x1b: float = p1.x + w1 * a1 * side
	var x2a: float = p2.x + w2 * a0 * side
	var x2b: float = p2.x + w2 * a1 * side
	if side < 0.0:
		_poly(x1b, p1.y, x1a, x2a, p2.y, x2b, c)
	else:
		_poly(x1a, p1.y, x1b, x2b, p2.y, x2a, c)


func _checker(p1: Vector3, p2: Vector3, w1: float, w2: float) -> void:
	var n: int = 12
	for k in range(n):
		var a: float = -1.0 + 2.0 * float(k) / float(n)
		var b: float = -1.0 + 2.0 * float(k + 1) / float(n)
		var c := Color(0.95, 0.95, 0.95) if k % 2 == 0 else Color(0.12, 0.12, 0.14)
		_poly(p1.x + w1 * a, p1.y, p1.x + w1 * b, p2.x + w2 * b, lerpf(p1.y, p2.y, 0.5), p2.x + w2 * a, c)


func _draw_prop(k: String, sx: float, sy: float, scale: float, clip: float) -> void:
	var r: Array = _pmeta.get(k, [])
	if r.is_empty():
		return
	var ps: float = float(PROP_SCALE.get(k, 1.0))
	var w: float = float(r[2]) * scale * ps * PX_WORLD * VW * 0.5
	var h: float = float(r[3]) * scale * ps * PX_WORLD * VW * 0.5
	if k in SPANS:
		w = scale * ROAD_W * VW * 0.5 * 2.6
		h = w * float(r[3]) / float(r[2])
	if w < 0.6 or sy - h > VH:
		return
	var dst := Rect2(sx - w * 0.5, sy - h, w, h)
	var src := Rect2(r[0], r[1], r[2], r[3])
	if dst.end.y > clip:
		var cut: float = (dst.end.y - clip) / h
		if cut >= 1.0:
			return
		dst.size.y *= 1.0 - cut
		src.size.y *= 1.0 - cut
	_canvas.draw_texture_rect_region(_props_tex, dst, src, _tint)


func _rider_src(pose: String, layer: int) -> Rect2:
	var fw: float = float(_rmeta.get("frame", [128, 104])[0])
	var fh: float = float(_rmeta.get("frame", [128, 104])[1])
	var row: int = int((_rmeta.get("poses", {}) as Dictionary).get(pose, 0))
	return Rect2(layer * fw, row * fh, fw, fh)


func _draw_layers(pose: String, dst: Rect2, clip: float, paint: Color, shirt: Color, helmet: Color) -> void:
	var cols: Array[Color] = [Color.WHITE, paint, shirt, helmet]
	for layer in range(4):
		var src: Rect2 = _rider_src(pose, layer)
		var d: Rect2 = dst
		if d.end.y > clip:
			var cut: float = (d.end.y - clip) / d.size.y
			if cut >= 1.0:
				return
			d.size.y *= 1.0 - cut
			src.size.y *= 1.0 - cut
		_canvas.draw_texture_rect_region(_riders, d, src, cols[layer] * _tint.lightened(0.35))


func _draw_rider(r: Dictionary, sx: float, sy: float, scale: float, clip: float) -> void:
	var fr: Array = _rmeta.get("frame", [128, 104])
	var w: float = float(fr[0]) * scale * PX_WORLD * VW * 0.5
	var h: float = float(fr[1]) * scale * PX_WORLD * VW * 0.5
	if w < 1.0:
		return
	var pose: String = String(r["pose"])
	if pose == "crash":
		_draw_layers("crash_bike", Rect2(sx - w * 0.5, sy - h, w, h), clip, r["paint"], r["shirt"], r["helmet"])
		var f: int = int(time * 6.0) % 2
		_draw_layers("crash_rider%d" % f, Rect2(sx - w * 0.3, sy - h * 1.2, w, h), clip, r["paint"], r["shirt"],
			r["helmet"])
		return
	if pose == "ride0":
		# đối thủ cũng ôm cua theo đường + lúc lạng lách
		var lean: float = clampf(_curve[_seg_index(float(r["z"]))] * 0.9, -0.8, 0.8) + float(r.get("steer", 0.0))
		pose = _lean_pose(lean, "ride1" if int(time * 7.0 + float(r["aggr"]) * 10.0) % 2 == 1 else "ride0")
	_draw_layers(pose, Rect2(sx - w * 0.5, sy - h, w, h), clip, r["paint"], r["shirt"], r["helmet"])


func _draw_player() -> void:
	var fr: Array = _rmeta.get("frame", [128, 104])
	var w: float = float(fr[0])
	var h: float = float(fr[1])
	var bob: float = 0.0
	if absf(px) > 1.0 and speed > 100.0:
		bob = float(_rng.randi_range(-1, 1))
	var base := Vector2(VW * 0.5, VH - 2.0 + bob)
	if _crash_t > 0.0:
		var t: float = 1.0 - _crash_t / 2.6
		var slide: float = 1.0 if _crash_x >= 0.0 else -1.0
		_draw_layers("p_crash_bike", Rect2(base.x - w * 0.5 + slide * t * 50.0 * K, base.y - h, w, h), VH, _paint, _shirt,
			_helmet)
		var f: int = int(time * 8.0) % 2
		var arc: float = sin(minf(t * 1.4, 1.0) * PI) * 40.0 * K
		_draw_layers("p_crash_rider%d" % f, Rect2(base.x - w * 0.5 - slide * t * 30.0 * K, base.y - h - arc, w, h), VH,
			_paint, _shirt, _helmet)
		return
	# lửa pô (phụt xuống/ra sau – về phía camera)
	for f in _flames:
		var age: float = float(f["age"]) / 0.3
		var ln: float = float(f["len"]) * (1.0 - age * 0.5)
		var ex: Vector2 = base + Vector2(22.0 + _lean * 6.0, -19.0)
		for k in range(int(ln)):
			var u: float = float(k) / maxf(ln, 1.0)
			var c: Color = Color(0.6, 0.7, 1.0) if u < 0.15 else (Color(1, 0.9, 0.5) if u < 0.4 else Color(1, 0.5, 0.15))
			c.a = 1.0 - age
			var half: float = (2.5 - u * 2.0) * K
			_canvas.draw_rect(Rect2(ex.x + k * 0.6 * K - half, ex.y + k * 0.7 * K, half * 2.0 + 1.0, K), c)
	# bóng xe dưới bánh
	_canvas.draw_rect(Rect2(base.x - 16.0 + _lean * 8.0, base.y - 2.0, 32.0, 3.0), Color(0, 0, 0, 0.28))
	_draw_layers("p_" + _pose, Rect2(base.x - w * 0.5, base.y - h, w, h), VH + 10.0, _paint, _shirt, _helmet)


# ================================================================== HUD (độ phân giải đầy đủ)

func _draw_hud() -> void:
	var ci: Control = _hud
	var view: Vector2 = _hud.get_viewport_rect().size
	var right: float = view.x - 24.0
	var info: String = String(_course["name"])
	UISkin.draw_text(ci, Vector2(24, 40), info, UISkin.FS_BODY, UISkin.CREAM, true, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 4)
	# hạng + giờ
	UISkin.draw_text(ci, Vector2(24, 92), "HẠNG %d/%d" % [place if place > 0 else rivals.size() + 1, rivals.size() + 1],
		UISkin.FS_BIG, UISkin.GOLD, true, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 6)
	UISkin.draw_text(ci, Vector2(24, 122), _time_text(time), UISkin.FS_BODY, UISkin.CREAM, false,
		HORIZONTAL_ALIGNMENT_LEFT, -1.0, 4)
	# đồng hồ tốc độ
	var kmh: int = int(speed / KMH_UNITS)
	UISkin.draw_text(ci, Vector2(0, 92), "%d km/h" % kmh, UISkin.FS_BIG, UISkin.CREAM, true,
		HORIZONTAL_ALIGNMENT_RIGHT, right, 6)
	if _fire:
		var fire_txt: String = "XẢ LỬA [L]: " + ("%d lần" % boosts if boosts > 0 else "hết")
		UISkin.draw_text(ci, Vector2(0, 124), fire_txt, UISkin.FS_BODY, Color(1.0, 0.6, 0.25), true,
			HORIZONTAL_ALIGNMENT_RIGHT, right, 4)
	# thanh sức của mình
	_bar(ci, Rect2(24, 140, 260, 16), hp / hp_max, Color(0.4, 0.9, 0.4), "Sức")
	# đối thủ gần nhất (tên + sức)
	var near: Dictionary = _nearest_rival(700.0, 1.2)
	if not near.is_empty():
		_bar(ci, Rect2(right - 260.0, 140, 260, 16), float(near["hp"]) / float(near["hp_max"]), Color(0.95, 0.4, 0.3),
			String(near["name"]))
	# tiến độ đường đua (chấm đối thủ)
	var track := Rect2(view.x * 0.5 - 300.0, view.y - 30.0, 600, 8)
	ci.draw_rect(track, Color(0, 0, 0, 0.55))
	for r in rivals:
		var u: float = clampf(float(r["z"]) / _finish_z, 0.0, 1.0)
		ci.draw_rect(Rect2(track.position.x + u * track.size.x - 3, track.position.y - 3, 6, 14), r["paint"])
	var pu: float = clampf(pz / _finish_z, 0.0, 1.0)
	ci.draw_rect(Rect2(track.position.x + pu * track.size.x - 5, track.position.y - 6, 10, 20), UISkin.GOLD)
	UISkin.draw_text(ci, Vector2(track.end.x + 10, track.end.y + 4), "ĐÍCH", UISkin.FS_SMALL, UISkin.CREAM, true)
	# đếm ngược / thông báo
	if phase == Phase.COUNTDOWN:
		var n: int = int(ceil(_countdown))
		UISkin.draw_text(ci, Vector2(0, view.y * 0.46), str(n) if n <= 3 else "", UISkin.FS_HUGE * 2, UISkin.GOLD, true,
			HORIZONTAL_ALIGNMENT_CENTER, view.x, 8)
		UISkin.draw_text(ci, Vector2(0, view.y * 0.58), "W ga · A/D lái · J đấm · K đạp" + (" · L xả lửa" if _fire else ""),
			UISkin.FS_BODY, UISkin.CREAM, false, HORIZONTAL_ALIGNMENT_CENTER, view.x, 4)
	if _msg_t > 0.0:
		UISkin.draw_text(ci, Vector2(0, view.y * 0.35), _msg, UISkin.FS_BIG, Color(1.0, 0.9, 0.5), true,
			HORIZONTAL_ALIGNMENT_CENTER, view.x, 6)
	UISkin.draw_text(ci, Vector2(0, 40), "[Esc] Tạm dừng", UISkin.FS_SMALL, UISkin.CREAM, false,
		HORIZONTAL_ALIGNMENT_RIGHT, right, 4)
	if paused:
		_draw_pause(ci, view)


func _bar(ci: Control, r: Rect2, v: float, col: Color, label: String) -> void:
	ci.draw_rect(r.grow(2), Color(0, 0, 0, 0.7))
	ci.draw_rect(Rect2(r.position, Vector2(r.size.x * clampf(v, 0.0, 1.0), r.size.y)), col)
	UISkin.draw_text(ci, Vector2(r.position.x, r.position.y - 4), label, UISkin.FS_SMALL, UISkin.CREAM, true,
		HORIZONTAL_ALIGNMENT_LEFT, -1.0, 4)


static func _time_text(t: float) -> String:
	var m: int = int(t / 60.0)
	var s: float = t - float(m) * 60.0
	return "%d:%05.2f" % [m, s]


## Bảng tạm dừng (Esc): nền tối + khung gỗ, hai lựa chọn.
func _draw_pause(ci: Control, view: Vector2) -> void:
	ci.draw_rect(Rect2(Vector2.ZERO, view), Color(0.02, 0.02, 0.05, 0.62))
	var box := Rect2(view.x * 0.5 - 230.0, view.y * 0.5 - 120.0, 460.0, 236.0)
	UISkin.draw_panel(ci, box)
	UISkin.draw_text(ci, Vector2(box.position.x, box.position.y + 62.0), "TẠM DỪNG", UISkin.FS_BIG, UISkin.GOLD, true,
		HORIZONTAL_ALIGNMENT_CENTER, box.size.x, 6)
	for i in range(PAUSE_OPTIONS.size()):
		var y: float = box.position.y + 118.0 + i * 44.0
		var sel: bool = i == pause_pick
		UISkin.draw_text(ci, Vector2(box.position.x, y), ("▶ " if sel else "") + PAUSE_OPTIONS[i], UISkin.FS_BODY,
			UISkin.GOLD if sel else UISkin.CREAM, true, HORIZONTAL_ALIGNMENT_CENTER, box.size.x, 4)
	UISkin.draw_text(ci, Vector2(box.position.x, box.end.y - 30.0), "W/S chọn · Enter/E xác nhận · Esc đua tiếp",
		UISkin.FS_SMALL, Color(0.32, 0.2, 0.1), false, HORIZONTAL_ALIGNMENT_CENTER, box.size.x, 0)
