class_name Moves
extends RefCounted
@warning_ignore_start("integer_division") # chia nguyên có chủ ý (ô lưới, nhịp, frame…)

## Bảng chiêu của chiến kê – theo D:/GameArt/rooster_fight_movelist.md và file
## rooster_fight_combo.aseprite (153 frame, 21 tag). Thời lượng mỗi frame lấy đúng từ file Aseprite
## (ms → tick 60 Hz), nên hoạt ảnh và frame data luôn khớp nhau.
##
## Nút (vẫn A S W D H J K L U I O):  J = L (nhẹ) · K = M (vừa) · L = H (mạnh) · H = S (đặc biệt)
## Hộp va chạm tính bằng pixel thế giới khi gà nhìn sang PHẢI, gốc ở chân; y âm là hướng lên.
## Sprite 128×112 phóng ×2, gốc chân ở (56, 105) trong ảnh.

enum Level { MID, HIGH, LOW }

const META_PATH: String = "res://game/art/rooster.json"
const HURT_STAND := Rect2(-44, -116, 86, 116)
const HURT_CROUCH := Rect2(-46, -74, 92, 74)
const HURT_AIR := Rect2(-40, -108, 80, 96)
const PUSH_HALF_WIDTH: float = 32.0

## Bộ chiêu (kit). Mỗi giống/chiến kê dùng một kit; gà nòi và gà tre dùng chung kit "rooster".
const KIT_ROOSTER: StringName = &"rooster"
const KIT_DONGTAO: StringName = &"dongtao"
const DongTaoKit = preload("res://game/battle/kit_dongtao.gd")
## Bộ gà 2026-12 (mỗi giống một kit, xem game/data/breeds.gd "kit"): file game/battle/kits/kit_<id>.gd khai báo
## DEF (thông số kit như dict trả về của kit()), TABLE, COMMANDS, MOVE_LIST, COMBOS, ANIMS. Định dạng ở kits/README.md.
const KIT_NOI: StringName = &"noi"
const KIT_TRE_VANG: StringName = &"tre_vang"
const KIT_CHOI: StringName = &"choi"
const KIT_TRUI: StringName = &"trui"
const KIT_TRE_TRANG: StringName = &"tre_trang"
const KIT_AC: StringName = &"ac"
const KIT_DIR: String = "res://game/battle/kits/kit_%s.gd"
## Thông số mặc định của mọi kit (kit file chỉ cần ghi phần khác).
const KIT_DEFAULTS: Dictionary = {
	"x_comp": 0.0, "scale": 2.0, "body_scale": 1.0,
	"hurt_stand": HURT_STAND, "hurt_crouch": HURT_CROUCH, "hurt_air": HURT_AIR, "push_half": PUSH_HALF_WIDTH,
	"can_jump": true, "can_crouch": true, "can_dash": true, "air_jumps": 0,
	"te_ticks": 32, "wake_ticks": 41, "wake_invuln": 35, "wake_armor": 0,
	"vang_fly_last": 7, "vang_land": [8, 10], "vang_land_ticks": 15,
	"guard_all_heights": false, "guard_cost_mult": 1.0, "guard_push": 1.0,
	"portrait": Rect2(40, 20, 40, 40), "heavy_k": &"", "helmet": {},
}

## Phản ứng của bên trúng đòn → tag hoạt ảnh + thời gian khóa (tick).
## Hitstun dài hơn hoạt ảnh một chút để các combo trong bảng chiêu nối được.
const REACTIONS: Dictionary = {
	&"nhe": {"tag": "HIT_Nhe", "stun": 20},
	&"nang": {"tag": "HIT_Nang", "stun": 34},
	&"te": {"tag": "TE_NgaNgua", "stun": 32},
	&"vang": {"tag": "VANG_RaXa", "stun": 46},
}
const DOWN_TICKS: int = 30          # NAM_Dat sau khi té / văng
const BLOCKSTUN: Dictionary = {"L": 16, "M": 18, "H": 22, "SP": 10, "SUPER": 0, "PROJ": 8}
const CANCEL_WINDOW_TICKS: int = 8  # cửa sổ nối đòn kể từ lúc chạm (trúng hoặc bị đỡ)

## Một đòn:
##  tag      tag Aseprite; frames lấy theo tag
##  cat      L | M | H | SP | SUPER | TAUNT – dùng cho luật cancel
##  hits     [{frames: [chỉ số frame trong tag], dmg, react, level, kb, hitstop, box, launch?}]
##  cancel   các nhóm được nối sang khi đòn đã chạm (JUMP = nhảy hủy)
##  loop     [từ, đến, số vòng tối đa] – đòn rush bấm S liên tục để lặp
##  cost     vạch Special Gauge
const TABLE: Dictionary = {
	&"mo_nhanh": {"name": "Mổ Nhanh", "tag": "L_MoNhanh", "cat": "L",
		"hits": [{"frames": [2], "dmg": 5, "react": &"nhe", "level": Level.MID, "kb": 8.0, "hitstop": 4,
			"box": Rect2(40, -98, 76, 44)}],
		"cancel": ["L", "M", "SP", "SUPER"]},
	&"da_nhe": {"name": "Đá Nhẹ", "tag": "light_kick", "cat": "L",
		"hits": [{"frames": [2], "dmg": 6, "react": &"nhe", "level": Level.MID, "kb": 10.0, "hitstop": 4,
			"box": Rect2(36, -72, 82, 58)}],
		"cancel": ["L", "M", "SP", "SUPER"]},
	&"tat_canh": {"name": "Tát Cánh", "tag": "M_TatCanh", "cat": "M",
		"hits": [{"frames": [2, 3], "dmg": 8, "react": &"nang", "level": Level.MID, "kb": 18.0, "hitstop": 6,
			"box": Rect2(28, -116, 106, 76)}],
		"cancel": ["H", "SP", "SUPER"]},
	&"cua_hat": {"name": "Cựa Hất", "tag": "H_CuaHat", "cat": "H",
		"hits": [{"frames": [2, 3], "dmg": 11, "react": &"vang", "level": Level.MID, "kb": 70.0, "hitstop": 8,
			"launch": 640.0, "box": Rect2(18, -170, 92, 136)}],
		"cancel": ["JUMP", "SP"]},
	&"da_cua_bay": {"name": "Đá Cựa Bay", "tag": "heavy_kick", "cat": "H",
		"hits": [{"frames": [5, 6], "dmg": 16, "react": &"te", "level": Level.MID, "kb": 90.0, "hitstop": 9,
			"box": Rect2(40, -112, 124, 84)}],
		"cancel": []},
	&"mo_thap": {"name": "Mổ Thấp", "tag": "L_MoNhanh", "cat": "L", "crouch": true, "squash": 0.82,
		"hits": [{"frames": [2], "dmg": 4, "react": &"nhe", "level": Level.LOW, "kb": 12.0, "hitstop": 4,
			"box": Rect2(36, -48, 80, 48)}],
		"cancel": ["L", "M"]},
	&"quet_canh": {"name": "Quét Cánh", "tag": "M_TatCanh", "cat": "M", "crouch": true, "squash": 0.78,
		"hits": [{"frames": [2, 3], "dmg": 7, "react": &"te", "level": Level.LOW, "kb": 30.0, "hitstop": 6,
			"box": Rect2(26, -44, 104, 44)}],
		"cancel": []},
	&"air_j": {"name": "Đá Nhẹ trên không", "tag": "light_kick", "cat": "L", "air": true,
		"hits": [{"frames": [2, 3], "dmg": 5, "react": &"nhe", "level": Level.HIGH, "kb": 16.0, "hitstop": 4,
			"box": Rect2(14, -76, 100, 84)}],
		"cancel": []},
	&"air_k": {"name": "Tát Cánh trên không", "tag": "M_TatCanh", "cat": "M", "air": true,
		"hits": [{"frames": [2, 3], "dmg": 7, "react": &"nang", "level": Level.HIGH, "kb": 40.0, "hitstop": 6,
			"box": Rect2(14, -104, 110, 100)}],
		"cancel": []},
	&"air_l": {"name": "Đá Cựa trên không", "tag": "heavy_kick", "cat": "H", "air": true,
		"hits": [{"frames": [5, 6], "dmg": 10, "react": &"te", "level": Level.HIGH, "kb": 70.0, "hitstop": 8,
			"box": Rect2(24, -90, 120, 100)}],
		"cancel": []},
	&"mo_lien_hoan": {"name": "Mổ Liên Hoàn", "tag": "SP_MoLienHoan", "cat": "SP", "cost": 1,
		"freeze_text": "MỔ LIÊN HOÀN!", "loop": [2, 7, 3],
		"hits": [
			{"frames": [2], "dmg": 2, "react": &"nhe", "level": Level.MID, "kb": 4.0, "hitstop": 2, "box": Rect2(36, -104, 112, 58), "loop": true},
			{"frames": [3], "dmg": 2, "react": &"nhe", "level": Level.MID, "kb": 4.0, "hitstop": 2, "box": Rect2(36, -104, 112, 58), "loop": true},
			{"frames": [4], "dmg": 2, "react": &"nhe", "level": Level.MID, "kb": 4.0, "hitstop": 2, "box": Rect2(36, -104, 112, 58), "loop": true},
			{"frames": [5], "dmg": 2, "react": &"nhe", "level": Level.MID, "kb": 4.0, "hitstop": 2, "box": Rect2(36, -104, 112, 58), "loop": true},
			{"frames": [6], "dmg": 2, "react": &"nhe", "level": Level.MID, "kb": 4.0, "hitstop": 2, "box": Rect2(36, -104, 112, 58), "loop": true},
			{"frames": [7], "dmg": 2, "react": &"nhe", "level": Level.MID, "kb": 4.0, "hitstop": 2, "box": Rect2(36, -104, 112, 58), "loop": true},
			{"frames": [8], "dmg": 8, "react": &"vang", "level": Level.MID, "kb": 130.0, "hitstop": 10, "launch": 520.0,
				"box": Rect2(36, -108, 116, 66)},
		],
		"cancel": []},
	&"phun_long": {"name": "Phun Lông", "tag": "SP_PhunLong", "cat": "SP", "spawn": 2, "hits": [], "cancel": []},
	&"loc_xoay_canh": {"name": "Lốc Xoáy Cánh", "tag": "SUP_LocXoayCanh", "cat": "SUPER", "cost": 2,
		"unblockable": true, "pull": [2, 8], "freeze_text": "LỐC XOÁY CÁNH!",
		"hits": [
			{"frames": [3], "dmg": 3, "react": &"nang", "level": Level.MID, "kb": 0.0, "hitstop": 2, "box": Rect2(-160, -190, 320, 190)},
			{"frames": [4], "dmg": 3, "react": &"nang", "level": Level.MID, "kb": 0.0, "hitstop": 2, "box": Rect2(-160, -190, 320, 190)},
			{"frames": [5], "dmg": 3, "react": &"nang", "level": Level.MID, "kb": 0.0, "hitstop": 2, "box": Rect2(-160, -190, 320, 190)},
			{"frames": [6], "dmg": 3, "react": &"nang", "level": Level.MID, "kb": 0.0, "hitstop": 2, "box": Rect2(-160, -190, 320, 190)},
			{"frames": [7], "dmg": 3, "react": &"nang", "level": Level.MID, "kb": 0.0, "hitstop": 2, "box": Rect2(-160, -190, 320, 190)},
			{"frames": [8], "dmg": 3, "react": &"nang", "level": Level.MID, "kb": 0.0, "hitstop": 2, "box": Rect2(-160, -190, 320, 190)},
			{"frames": [9], "dmg": 12, "react": &"vang", "level": Level.MID, "kb": 220.0, "hitstop": 14, "launch": 760.0,
				"box": Rect2(-170, -210, 340, 210)},
		],
		"cancel": []},
	&"gay_thi_uy": {"name": "Gáy Thị Uy", "tag": "TAUNT_GayThiUy", "cat": "TAUNT", "gain_frame": 6, "hits": [], "cancel": []},
}

## Danh sách hiển thị trong menu tạm dừng.
const MOVE_LIST: Array = [
	["Mổ Nhanh", "J"], ["Đá Nhẹ", "→ + J  (hoặc J thứ hai trong chuỗi)"], ["Tát Cánh", "K"],
	["Đá Cựa Bay (đánh ngã)", "L"], ["Cựa Hất (hất tung, chống nhảy)", "↓ + L"],
	["Mổ Thấp / Quét Cánh (đòn thấp)", "↓ + J / ↓ + K"], ["Đòn trên không", "J / K / L khi nhảy"],
	["Mổ Liên Hoàn – 1 vạch (bấm H liên tục)", "H   hoặc  → ↓ ↘ + H"],
	["Phun Lông (bắn lông)", "↓ + H   hoặc  ↓ ↘ → + H"],
	["LỐC XOÁY CÁNH – 2 vạch, không đỡ được", "← + H   hoặc  ↓ ↘ → ↓ ↘ → + H"],
	["Gáy Thị Uy (+25% thanh nộ)", "H + L cùng lúc"],
	["Đỡ bằng cánh (cúi + lùi: đỡ đòn thấp)", "giữ lùi (ngược hướng đối thủ)"],
	["Lướt", "bấm đúp ← hoặc →"],
]

const COMBOS: String = "Combo: J J K L · K ↓L nhảy J · J K H (bấm H liên tục) · J K ←H"

const ANIMS: Dictionary = {
	"idle": "idle", "walk_f": "run_right", "walk_b": "run_left", "guard": "GUARD_DoCanh",
	"guard_hit": "GUARD_DoCanh", "nhe": "HIT_Nhe", "nang": "HIT_Nang", "te": "TE_NgaNgua",
	"nam": "NAM_Dat", "vang": "VANG_RaXa", "dung": "DUNG_Day", "taunt": "TAUNT_GayThiUy",
}

static var _meta: Dictionary = {}
static var _cache: Dictionary = {}
static var _kits: Dictionary = {}


## Thông số của một kit (hình, gốc chân, hộp thân, luật riêng). Kết quả được lưu đệm.
##  te_ticks/wake_ticks/wake_invuln/wake_armor: thời lượng té, đứng dậy, bất tử và giáp khi dậy (tick)
##  vang_fly_last / vang_land: frame cuối lúc bay và các frame tiếp đất trong tag VANG_RaXa (0-based)
##  guard_all_heights: đỡ được mọi tầng đòn; guard_cost_mult: hệ số tốn Block Gauge; guard_push: hệ số bị đẩy khi đỡ
##  ai: lệnh cho AI – [nút, hướng] với hướng "" | "fwd" | "back" | "down" | "H" (bấm kèm nút H)
static func kit(kit_id: StringName) -> Dictionary:
	if _kits.has(kit_id):
		return _kits[kit_id]
	var k: Dictionary
	if not kit_id in [KIT_ROOSTER, KIT_DONGTAO] and ResourceLoader.exists(KIT_DIR % kit_id):
		k = _load_kit_file(kit_id)
		_kits[kit_id] = k
		return k
	match kit_id:
		KIT_DONGTAO:
			k = {
				"id": KIT_DONGTAO, "meta": "res://game/art/dongtao.json",
				"sheet": load("res://game/art/dongtao_sheet.png"), "mask": load("res://game/art/dongtao_mask.png"),
				"foot": Vector2(57, 105), "x_comp": 10.0, "table": DongTaoKit.TABLE, "move_list": DongTaoKit.MOVE_LIST,
				"combos": DongTaoKit.COMBOS, "anims": DongTaoKit.ANIMS,
				"hurt_stand": Rect2(-50, -124, 100, 124), "hurt_crouch": Rect2(-50, -124, 100, 124),
				"hurt_air": Rect2(-48, -116, 96, 104), "push_half": 38.0,
				"can_jump": false, "can_crouch": false, "can_dash": false,
				"te_ticks": 43, "wake_ticks": 62, "wake_invuln": 37, "wake_armor": 1,
				"vang_fly_last": 6, "vang_land": [7, 11], "vang_land_ticks": 28,
				"guard_all_heights": true, "guard_cost_mult": 1.5, "guard_push": 0.15,
				"taunt": &"dam_nguc", "portrait": Rect2(60, 40, 40, 40),
				"ai": {"rush": [&"S", ""], "quake": [&"S", "down"], "counter": [&"S", "back"],
					"super": [&"S", "fwd"], "taunt": [&"S", "H"]},
			}
		_:
			k = {
				"id": KIT_ROOSTER, "meta": META_PATH,
				"sheet": load("res://game/art/rooster_sheet.png"), "mask": load("res://game/art/rooster_mask.png"),
				"foot": Vector2(56, 105), "x_comp": 12.0, "table": TABLE, "move_list": MOVE_LIST,
				"combos": COMBOS, "anims": ANIMS,
				"hurt_stand": HURT_STAND, "hurt_crouch": HURT_CROUCH, "hurt_air": HURT_AIR, "push_half": PUSH_HALF_WIDTH,
				"can_jump": true, "can_crouch": true, "can_dash": true,
				"te_ticks": int(REACTIONS[&"te"]["stun"]), "wake_ticks": 41, "wake_invuln": 35, "wake_armor": 0,
				"vang_fly_last": 7, "vang_land": [8, 10], "vang_land_ticks": 15,
				"guard_all_heights": false, "guard_cost_mult": 1.0, "guard_push": 1.0,
				"taunt": &"gay_thi_uy", "portrait": Rect2(50, 36, 40, 40),
				"ai": {"rush": [&"S", ""], "projectile": [&"S", "down"], "super": [&"S", "back"], "taunt": [&"S", "H"],
					"launcher": [&"H", "down"], "sweep": [&"M", "down"], "low": [&"L", "down"]},
			}
	_kits[kit_id] = k
	return k


## Kit từ file game/battle/kits/kit_<id>.gd: KIT_DEFAULTS ← DEF; tải sheet/mask (đường dẫn trong DEF), gắn bảng chiêu.
static func _load_kit_file(kit_id: StringName) -> Dictionary:
	var script: GDScript = load(KIT_DIR % kit_id)
	var c: Dictionary = script.get_script_constant_map()
	var k: Dictionary = KIT_DEFAULTS.duplicate(true)
	k.merge(c["DEF"] as Dictionary, true)
	k["id"] = kit_id
	k["sheet"] = load(String(k["sheet_path"]))
	k["mask"] = load(String(k["mask_path"]))
	k["table"] = c["TABLE"]
	k["commands"] = c.get("COMMANDS", {})
	k["move_list"] = c.get("MOVE_LIST", [])
	k["combos"] = c.get("COMBOS", "")
	k["anims"] = c["ANIMS"]
	var m: Dictionary = JSON.parse_string(FileAccess.open(String(k["meta"]), FileAccess.READ).get_as_text())
	k["_meta"] = m
	k["cell"] = Vector2i(int(m["cell"][0]), int(m["cell"][1]))
	k["cols"] = int(m.get("cols", 12))
	return k


## Kit của một bên đấu: khóa "kit" nếu có, không thì theo giống (BreedCatalog "kit": nòi → noi, Đông Tảo → dongtao…).
static func kit_for_side(side: Dictionary) -> StringName:
	if side.has("kit"):
		return StringName(side["kit"])
	var id: StringName = BreedCatalog.kit_of(int(side.get("breed", 0)))
	if id == KIT_DONGTAO or ResourceLoader.exists(KIT_DIR % id):
		return id
	return KIT_ROOSTER


## Ô sheet (px) và số cột của một kit (rooster/dongtao cũ: 128×112, 12 cột).
static func cell_of(kit_id: StringName) -> Vector2i:
	return kit(kit_id).get("cell", Vector2i(128, 112))


static func cols_of(kit_id: StringName) -> int:
	return int(kit(kit_id).get("cols", 12))


## Vùng (Rect2 px trong sheet) của frame 1-based của một kit.
static func frame_rect(frame: int, kit_id: StringName = KIT_ROOSTER) -> Rect2:
	var c: Vector2i = cell_of(kit_id)
	var cols: int = cols_of(kit_id)
	var index: int = frame - 1
	return Rect2((index % cols) * c.x, (index / cols) * c.y, c.x, c.y)


## Lệnh (bảng chiêu kiểu dữ liệu) của kit; rỗng = kit cũ dùng lệnh viết tay trong BattleDirector.
static func commands(kit_id: StringName) -> Dictionary:
	return kit(kit_id).get("commands", {})


static func move_list(kit_id: StringName = KIT_ROOSTER) -> Array:
	return kit(kit_id)["move_list"]


static func meta(kit_id: StringName = KIT_ROOSTER) -> Dictionary:
	if kit_id == KIT_ROOSTER:
		if _meta.is_empty():
			_meta = JSON.parse_string(FileAccess.open(META_PATH, FileAccess.READ).get_as_text())
		return _meta
	var k: Dictionary = kit(kit_id)
	if not k.has("_meta"):
		k["_meta"] = JSON.parse_string(FileAccess.open(String(k["meta"]), FileAccess.READ).get_as_text())
	return k["_meta"]


## Số tick 60 Hz của một frame trong sheet (1-based).
static func frame_ticks(frame: int, kit_id: StringName = KIT_ROOSTER) -> int:
	var ms: float = float(meta(kit_id)["durations"][frame - 1])
	return maxi(1, int(round(ms * 0.06)))


## Các frame (1-based) của một tag.
static func tag_frames(tag: String, kit_id: StringName = KIT_ROOSTER) -> Array[int]:
	var range_pair: Array = meta(kit_id)["tags"][tag]
	var out: Array[int] = []
	for f in range(int(range_pair[0]), int(range_pair[1]) + 1):
		out.append(f)
	return out


static func tag_ticks(tag: String, kit_id: StringName = KIT_ROOSTER) -> int:
	var total: int = 0
	for f in tag_frames(tag, kit_id):
		total += frame_ticks(f, kit_id)
	return total


static func has_move(move_id: StringName, kit_id: StringName = KIT_ROOSTER) -> bool:
	return (kit(kit_id)["table"] as Dictionary).has(move_id)


## Mọi id đòn của một kit.
static func move_ids(kit_id: StringName = KIT_ROOSTER) -> Array:
	return (kit(kit_id)["table"] as Dictionary).keys()


## Trả về đòn kèm frames, ticks từng frame và AttackData cho từng nhịp đánh, cùng số liệu suy ra
## (startup, total, reach = tầm xa nhất phía trước, recovery = số tick sau nhịp cuối) cho AI.
static func get_move(move_id: StringName, kit_id: StringName = KIT_ROOSTER) -> Dictionary:
	var key: String = String(kit_id) + ":" + String(move_id)
	if _cache.has(key):
		return _cache[key]
	var move: Dictionary = (kit(kit_id)["table"][move_id] as Dictionary).duplicate(true)
	move["id"] = move_id
	move["kit"] = kit_id
	move["frames"] = tag_frames(String(move["tag"]), kit_id)
	var ticks: Array[int] = []
	for f in move["frames"]:
		ticks.append(frame_ticks(f, kit_id))
	move["ticks"] = ticks
	var first_active: int = 999
	var last_active: int = -1
	var reach: float = 0.0
	for hit in move["hits"]:
		first_active = mini(first_active, int(hit["frames"][0]))
		last_active = maxi(last_active, int(hit["frames"][-1]))
		reach = maxf(reach, (hit["box"] as Rect2).end.x)
		var heavy: bool = String(move["cat"]) != "L"
		var data: AttackData = AttackCatalog.get_attack(&"heavy" if heavy else &"light")
		data.hit_level = [AttackData.HitLevel.MID, AttackData.HitLevel.HIGH, AttackData.HitLevel.LOW][int(hit["level"])]
		data.base_knockback_px = float(hit["kb"])
		data.hitstop_ticks = int(hit["hitstop"])
		hit["data"] = data
	var startup: int = 0
	for i in range(mini(first_active, ticks.size())):
		startup += ticks[i]
	move["startup"] = startup
	var total: int = 0
	for t in ticks:
		total += t
	move["total"] = total
	move["reach"] = reach
	var recovery: int = 0
	if last_active >= 0:
		for i in range(last_active + 1, ticks.size()):
			recovery += ticks[i]
	move["recovery"] = recovery
	_cache[key] = move
	return move


# =================================================================== vũ khí đổi lối đánh (GDD 5.2)

## Đòn "Heavy" của GDD (nút K, nhóm M đứng) theo kit – đòn mà Quạt lông / Nón bảo hiểm biến đổi (kit()["heavy_k"]).
const HEAVY_K: Dictionary = {&"rooster": &"tat_canh", &"dongtao": &"dam_chan"}
## Startup Light gốc của GDD (Bảng 4.3) – Dao chân giảm startup đi (5 − light_startup) tick so với art.
const GDD_LIGHT_STARTUP: int = 5
## Luồng gió Quạt lông (GDD 4.11 lớp 7: 400 px/s, tồn tại 1,2 s). PLACEHOLDER: sát thương, đẩy lùi.
const GUST: Dictionary = {"speed": 400.0 / 60.0, "life": 72, "dmg": 3, "kb": 110.0, "react": &"nhe", "hitstop": 5,
	"half": Vector2(30, 40), "y": -62.0}
## Cú lao có giáp của Nón bảo hiểm (thay Heavy K). PLACEHOLDER: tốc độ lao, sát thương, hộp.
const HELMET_RUSH: Dictionary = {
	&"rooster": {"tag": "L_MoNhanh", "active": [2, 3], "dmg": 9, "kb": 70.0, "box": Rect2(30, -112, 104, 74), "speed": 6.0},
	&"dongtao": {"tag": "L_HucDau", "active": [2, 3], "dmg": 10, "kb": 60.0, "box": Rect2(34, -124, 100, 70), "speed": 5.0},
}
static var _variant_cache: Dictionary = {}


## Đòn của một bên đấu sau khi áp vũ khí (cờ hành vi trong side["flags"]). Không cờ liên quan → đúng get_move().
##  light_startup: Light đứng/cúi ra nhanh hơn (5 − light_startup) tick (art 6 → 4 tick với Dao chân).
##  heavy_gust: Heavy K đánh hụt thì bắn luồng gió ở đầu pha hồi ("gust_spawn"); một luồng trên sân.
##  heavy_rush + heavy_armor_hits + heavy_startup_add: Heavy K thành "Húc Nón" – lao tới, giáp chịu N đòn, startup +6.
static func weapon_move(move_id: StringName, kit_id: StringName, flags: Dictionary) -> Dictionary:
	var base: Dictionary = get_move(move_id, kit_id)
	var light_cut: int = 0
	if flags.has("light_startup") and String(base["cat"]) == "L" and not base.has("air"):
		light_cut = maxi(0, GDD_LIGHT_STARTUP - int(flags["light_startup"]))
	var heavy: bool = StringName(kit(kit_id).get("heavy_k", HEAVY_K.get(kit_id, &""))) == move_id and move_id != &""
	var gust: bool = heavy and bool(flags.get("heavy_gust", false))
	var rush: bool = heavy and bool(flags.get("heavy_rush", false))
	if light_cut == 0 and not gust and not rush:
		return base
	var key: String = "%s:%s:%d:%s:%s:%d:%d" % [kit_id, move_id, light_cut, gust, rush,
		int(flags.get("heavy_armor_hits", 1)), int(flags.get("heavy_startup_add", 0))]
	if _variant_cache.has(key):
		return _variant_cache[key]
	var move: Dictionary
	if rush:
		move = _helmet_rush(kit_id, base, int(flags.get("heavy_armor_hits", 1)), int(flags.get("heavy_startup_add", 0)))
	else:
		move = base.duplicate(true)
		if light_cut > 0:
			_cut_startup(move, light_cut)
			move["weapon_fx"] = &"dao_chan"
		if gust:
			var last_active: int = -1
			for hit in move["hits"]:
				last_active = maxi(last_active, int(hit["frames"][-1]))
			move["gust_spawn"] = mini(last_active + 1, (move["frames"] as Array).size() - 1)
			move["weapon_fx"] = &"quat_long"
	_variant_cache[key] = move
	return move


## Bớt `cut` tick khởi động: lấy dần từ frame trước nhịp đánh dài nhất (mỗi frame ≥ 1 tick).
static func _cut_startup(move: Dictionary, cut: int) -> void:
	var ticks: Array[int] = (move["ticks"] as Array[int]).duplicate()
	var first: int = int(move["hits"][0]["frames"][0])
	for _i in range(cut):
		var best: int = -1
		for i in range(first):
			if ticks[i] > 1 and (best < 0 or ticks[i] > ticks[best]):
				best = i
		if best < 0:
			break
		ticks[best] -= 1
	_retime(move, ticks)


static func _retime(move: Dictionary, ticks: Array[int]) -> void:
	move["ticks"] = ticks
	var first: int = 999
	var last: int = -1
	for hit in move["hits"]:
		first = mini(first, int(hit["frames"][0]))
		last = maxi(last, int(hit["frames"][-1]))
	var startup: int = 0
	for i in range(mini(first, ticks.size())):
		startup += ticks[i]
	var total: int = 0
	for t in ticks:
		total += t
	var recovery: int = 0
	for i in range(last + 1, ticks.size()):
		recovery += ticks[i]
	move["startup"] = startup
	move["total"] = total
	move["recovery"] = recovery


## "Húc Nón": cú lao đầu đội nón bảo hiểm (dùng frame mổ/húc đầu của kit), có giáp từ lúc khởi động tới hết nhịp đánh.
static func _helmet_rush(kit_id: StringName, base: Dictionary, armor_hits: int, startup_add: int) -> Dictionary:
	var spec: Dictionary = kit(kit_id).get("helmet", {})
	if spec.is_empty():
		spec = HELMET_RUSH.get(kit_id, HELMET_RUSH[&"rooster"])
	# Kit không có tag húc (sheet khác) → giữ nguyên đòn K gốc thay vì tạo đòn hỏng.
	if not (meta(kit_id)["tags"] as Dictionary).has(String(spec["tag"])):
		return base
	var active: Array = spec["active"]
	var move: Dictionary = {"name": "Húc Nón", "tag": spec["tag"], "cat": "M", "id": &"huc_non", "kit": kit_id,
		"armor": [0, int(active[-1])], "armor_hits": maxi(1, armor_hits), "weapon_fx": &"non_bao_hiem",
		"run": {"frames": [0, int(active[0]) - 1], "speed": float(spec["speed"]), "max_loops": 1, "stop_dist": 0.0},
		"hits": [{"frames": active.duplicate(), "dmg": int(spec["dmg"]), "react": &"nang", "level": Level.MID,
			"kb": float(spec["kb"]), "hitstop": 8, "box": spec["box"]}],
		"cancel": ["SP", "SUPER"]}
	move["frames"] = tag_frames(String(spec["tag"]), kit_id)
	var ticks: Array[int] = []
	for f in move["frames"]:
		ticks.append(frame_ticks(f, kit_id))
	# Startup = startup Heavy K gốc + startup_add, chia đều cho các frame khởi động.
	var target: int = int(base["startup"]) + startup_add
	var pre: int = int(active[0])
	for i in range(pre):
		ticks[i] = target / pre + (1 if i < target % pre else 0)
	var data: AttackData = AttackCatalog.get_attack(&"heavy")
	data.base_knockback_px = float(spec["kb"])
	data.hitstop_ticks = 8
	move["hits"][0]["data"] = data
	move["reach"] = (spec["box"] as Rect2).end.x
	_retime(move, ticks)
	return move


static func world_rect(local: Rect2, origin: Vector2, facing: int) -> Rect2:
	if facing >= 0:
		return Rect2(origin + local.position, local.size)
	return Rect2(Vector2(origin.x - local.position.x - local.size.x, origin.y + local.position.y), local.size)
