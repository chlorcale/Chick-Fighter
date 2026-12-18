extends RefCounted

## Bộ chiêu Gà trụi lông – D:/GameArt/ga_trui_long_fight_combo.aseprite (128×128, 197 frame, 28 tag) và
## ga_trui_long_fight_movelist.md. Art vẽ ×1,75 nên scale 1,2 (cao ngang các gà khác), gốc chân (52, 126).
## Bản sắc: gà chảnh, mặt dày – sát thương TINH THẦN. Ba kiểu khiêu khích (H+J / H+K / H+L) vừa nạp nộ vừa làm đối thủ
## mất nộ + "nản chí" (passive Mặt Dày ×1,5); Laze Kính (nhịp cuối) và Laze Quét cũng gây nản chí.
## Không có tag nhảy → can_jump false: chống nhảy bằng Đá Santo (bất tử f3–f4) và laze; né bằng Lướt Né Moonwalk.
## Hộp va chạm đo bằng tools/art/kit_boxes.py + cắt frame xem trực tiếp. Định dạng: kits/README.md.

enum Level { MID, HIGH, LOW }

const FIRE_BURN: Dictionary = {"ticks": 180, "every": 60, "dmg": 1}

const DEF: Dictionary = {
	"sheet_path": "res://game/art/fighters/trui_sheet.png", "mask_path": "res://game/art/fighters/trui_mask.png",
	"meta": "res://game/art/fighters/trui.json", "foot": Vector2(52, 126), "scale": 1.2, "body_scale": 1.0,
	"hurt_stand": Rect2(-36, -116, 74, 116), "hurt_crouch": Rect2(-38, -80, 78, 80), "hurt_air": Rect2(-36, -104, 72, 92),
	"push_half": 30.0, "can_jump": false, "can_crouch": true, "can_dash": true,
	"te_ticks": 33, "wake_ticks": 40, "wake_invuln": 30, "wake_armor": 0,
	"vang_fly_last": 7, "vang_land": [8, 11], "vang_land_ticks": 22,
	"taunt": &"khoe_co_bap", "taunts": {"L": &"nhay_lac", "M": &"chinh_kinh", "H": &"khoe_co_bap"},
	"portrait": Rect2(54, 26, 34, 34), "heavy_k": &"quat_day_chuyen",
	"helmet": {"tag": "H_CoRoi", "active": [2, 3], "dmg": 9, "kb": 70.0, "box": Rect2(20, -100, 76, 64), "speed": 6.0},
	"aura_color": Color(1.0, 0.5, 0.4),
	"ai_roles": {"jab": [InputBits.LIGHT, ""], "mid": [InputBits.HEAVY, ""], "heavy": [InputBits.SPECIAL, ""],
		"low": [InputBits.LIGHT, "down"], "sweep": [InputBits.HEAVY, "down"], "anti_air": [InputBits.SPECIAL, "down"],
		"rush": [InputBits.ACTION_H, "fwd"], "projectile": [InputBits.ACTION_H, ""],
		"super": [InputBits.ACTION_H, "fwd"]},
	"ai_moves": {"jab": &"tat_canh", "mid": &"quat_day_chuyen", "heavy": &"co_roi", "low": &"da_got",
		"sweep": &"quet_day_chuyen", "anti_air": &"da_santo", "rush": &"phun_lua", "projectile": &"laze_kinh",
		"super": &"phuong_hoang_lua"},
	"ai_routes": [
		[["jab", "jab", "mid", "heavy"], 0, 2], [["jab", "mid", "heavy"], 0, 1], [["jab", "mid", "rush"], 0, 2],
		[["jab", "mid", "super"], 2, 2], [["mid", "heavy"], 0, 1], [["low", "mid", "heavy"], 0, 2],
		[["jab", "low", "anti_air"], 0, 2], [["mid", "rush"], 0, 1], [["jab", "jab"], 0, 1], [["low", "sweep"], 0, 2],
		[["jab", "jab", "jab", "mid"], 0, 2, "dao"],
	],
}

const TABLE: Dictionary = {
	# ---------------------------------------------------------------- đòn thường
	# Tát Cánh: cánh trụi vung trái tay, đánh ở f3–f4; nhích tới một chút (cánh ngắn).
	&"tat_canh": {"name": "Tát Cánh", "tag": "L_TatCanh", "cat": "L", "chain_next": &"da_got", "slide": [[0, 1, 2.5]],
		"hits": [{"frames": [2, 3], "dmg": 5, "react": &"nhe", "level": Level.MID, "kb": 8.0, "hitstop": 4,
			"box": Rect2(14, -108, 62, 60)}],
		"cancel": ["L", "M", "SP", "SUPER"]},
	# Đá Gót: mũi chân chọc ống chân (đòn thấp đứng) – J lần hai trong chuỗi, hoặc ↓+J.
	&"da_got": {"name": "Đá Gót", "tag": "L_DaGot", "cat": "L", "slide": [[0, 1, 2.5]],
		"hits": [{"frames": [1, 2], "dmg": 4, "react": &"nhe", "level": Level.LOW, "kb": 10.0, "hitstop": 4,
			"box": Rect2(10, -42, 64, 42)}],
		"cancel": ["L", "M", "H", "SP", "SUPER"]},
	# Quất Dây Chuyền: ngậm dây chuyền vàng quất như roi, đầu dây chạm mép khung (tầm xa nhất trong đòn thường).
	&"quat_day_chuyen": {"name": "Quất Dây Chuyền", "tag": "M_QuatDayChuyen", "cat": "M",
		"hits": [{"frames": [3, 4], "dmg": 8, "react": &"nang", "level": Level.MID, "kb": 18.0, "hitstop": 6,
			"box": Rect2(34, -100, 72, 56)}],
		"cancel": ["H", "SP", "SUPER"]},
	&"quet_day_chuyen": {"name": "Quét Dây Chuyền", "tag": "M_QuatDayChuyen", "cat": "M", "crouch": true, "squash": 0.8,
		"hits": [{"frames": [3, 4], "dmg": 7, "react": &"te", "level": Level.LOW, "kb": 30.0, "hitstop": 6,
			"box": Rect2(30, -50, 74, 50)}],
		"cancel": []},
	# Cổ Roi: cổ dài vụt ngang, mào quất trúng ở f3–f4 – đánh ngã.
	&"co_roi": {"name": "Cổ Roi", "tag": "H_CoRoi", "cat": "H",
		"hits": [{"frames": [2, 3], "dmg": 13, "react": &"te", "level": Level.MID, "kb": 80.0, "hitstop": 9,
			"box": Rect2(24, -100, 72, 64)}],
		"cancel": []},
	# Đá Santo: lộn ngược, chân quét vòng cung lửa từ dưới lên đầu (chống nhảy), bất tử f3–f4.
	# Hộp bắt đầu sau lưng (x âm) – vòng lộn phủ cả hai phía, và không sinh "chân vươn ra" phá bất tử.
	&"da_santo": {"name": "Đá Santo", "tag": "H_DaSanto", "cat": "H", "invuln": [2, 3],
		"hits": [{"frames": [2, 3, 4], "dmg": 12, "react": &"vang", "level": Level.MID, "kb": 70.0, "hitstop": 8,
			"launch": 620.0, "box": Rect2(-20, -160, 100, 150)}],
		"cancel": ["SP"]},
	# ---------------------------------------------------------------- đặc biệt
	# Laze Kính Đen: tia laze ngang tầm đầu, mọc dần từ kính ra tới ~400 px (beam range; hộp dài bị cắt theo đầu tia).
	# Giữ H để lặp f4–f6 (tối đa 4 lượt).
	# Đánh liên tục: nhịp mở, 2 nhịp mỗi lượt, nhịp cuối hất văng + nản chí. Ngồi xuống thì tia bay qua đầu.
	&"laze_kinh": {"name": "Laze Kính Đen", "tag": "SP_LazeKinh", "cat": "SP", "hold": [3, 5, 4],
		"beam": {"frames": [2, 6], "y": -96.0, "x0": 34.0, "color": Color(1.0, 0.15, 0.25), "width": 10.0,
			"range": 400.0, "start": 92.0, "grow": 34.0},
		"hits": [
			{"frames": [2], "dmg": 3, "react": &"nhe", "level": Level.MID, "kb": 6.0, "hitstop": 3,
				"box": Rect2(-4, -110, 1100, 28)},
			{"frames": [3], "dmg": 1, "react": &"nhe", "level": Level.MID, "kb": 2.0, "hitstop": 2,
				"box": Rect2(-4, -110, 1100, 28), "loop": true},
			{"frames": [5], "dmg": 1, "react": &"nhe", "level": Level.MID, "kb": 2.0, "hitstop": 2,
				"box": Rect2(-4, -110, 1100, 28), "loop": true},
			{"frames": [6], "dmg": 4, "react": &"vang", "level": Level.MID, "kb": 90.0, "hitstop": 8, "launch": 380.0,
				"box": Rect2(-4, -110, 1100, 28), "mental": {"drain": 0.06, "ticks": 120, "text": "LÓA MẮT!"}},
		],
		"cancel": []},
	# Phun Lửa: lửa từ mỏ (f3–f7), giữ H lặp f4–f7 (tối đa 3 lượt); mỗi lượt phả thêm 2 đốm lửa bay xa hơn khung.
	&"phun_lua": {"name": "Phun Lửa", "tag": "SP_PhunLua", "cat": "SP", "hold": [3, 6, 3],
		"proj": [
			{"frame": 3, "kind": "fire", "draw": "fire", "solo": false, "offset": Vector2(96, -84), "vel": Vector2(6, 0),
				"life": 12, "hits": 1, "half": Vector2(18, 16), "dmg": 1, "react": "nhe", "kb": 4.0, "hitstop": 2,
				"burn": FIRE_BURN, "sfx": "dash", "pitch": 0.6},
			{"frame": 5, "kind": "fire", "draw": "fire", "solo": false, "offset": Vector2(96, -78), "vel": Vector2(6, 0),
				"life": 12, "hits": 1, "half": Vector2(18, 16), "dmg": 1, "react": "nhe", "kb": 4.0, "hitstop": 2,
				"burn": FIRE_BURN, "sfx": "dash", "pitch": 0.6},
		],
		"hits": [
			{"frames": [2], "dmg": 2, "react": &"nhe", "level": Level.MID, "kb": 4.0, "hitstop": 2,
				"box": Rect2(30, -110, 50, 40)},
			{"frames": [3, 4], "dmg": 2, "react": &"nhe", "level": Level.MID, "kb": 4.0, "hitstop": 2,
				"box": Rect2(30, -114, 82, 60), "loop": true, "burn": FIRE_BURN},
			{"frames": [5, 6], "dmg": 2, "react": &"nhe", "level": Level.MID, "kb": 6.0, "hitstop": 2,
				"box": Rect2(30, -114, 82, 60), "loop": true, "burn": FIRE_BURN},
		],
		"cancel": []},
	# Ném Trứng Bom: quả trứng (đạn bay vòng cầu, rơi ~290 px) nổ khi chạm đất/trúng; trứng trong hình nổ sát chân (f6–f7).
	&"nem_trung_bom": {"name": "Ném Trứng Bom", "tag": "SP_NemTrungBom", "cat": "SP", "no_aura": true,
		"proj": [{"frame": 3, "kind": "egg", "draw": "egg", "offset": Vector2(64, -104), "vel": Vector2(5.5, -6.5),
			"gravity": 0.42, "life": 90, "hits": 1, "half": Vector2(12, 14), "dmg": 10, "react": "nang", "kb": 40.0,
			"hitstop": 6, "burst": {"radius": 58.0, "dmg": 10, "react": "nang", "kb": 40.0, "hitstop": 6}}],
		"hits": [{"frames": [5, 6], "dmg": 5, "react": &"nang", "level": Level.MID, "kb": 30.0, "hitstop": 5,
			"box": Rect2(34, -52, 52, 52)}],
		"cancel": []},
	# Lốc Xoáy (1 vạch): xoay tít, cánh + dây chuyền tạo lốc hút đối thủ vào; giữ H lặp f3–f6 (3 lượt). f7–f8 chóng mặt.
	&"loc_xoay": {"name": "Lốc Xoáy", "tag": "SP_LocXoay", "cat": "SP", "cost": 1, "freeze_text": "LỐC XOÁY!",
		"hold": [2, 5, 3], "pull": [1, 5],
		"hits": [
			{"frames": [2, 3], "dmg": 2, "react": &"nhe", "level": Level.MID, "kb": 0.0, "hitstop": 2,
				"box": Rect2(-72, -118, 150, 118), "loop": true, "pull_in": true},
			{"frames": [4, 5], "dmg": 2, "react": &"nhe", "level": Level.MID, "kb": 0.0, "hitstop": 2,
				"box": Rect2(-72, -118, 150, 118), "loop": true, "pull_in": true},
		],
		"cancel": ["H"]},
	# Bắn Lông Tơ: rùng mình bắn 3 cọng lông cuối cùng (một chùm 3 lông, trúng 3 nhịp). Đạn rời gà ở f5.
	&"ban_long_to": {"name": "Bắn Lông Tơ", "tag": "SP_BanLongTo", "cat": "SP", "no_aura": true,
		"proj": [{"frame": 4, "kind": "feather", "draw": "feather", "offset": Vector2(60, -72), "vel": Vector2(8, 0),
			"life": 120, "hits": 3, "every": 5, "half": Vector2(30, 16), "dmg": 3, "react": "nhe", "kb": 6.0,
			"hitstop": 2, "last": {"react": &"nang", "kb": 30.0, "hitstop": 4}}],
		"hits": [], "cancel": []},
	# Lướt Né Moonwalk: trượt lùi ~75 px, bất tử f1–f6 (né đòn / đạn), hồi f7–f9.
	&"luot_ne": {"name": "Lướt Né Moonwalk", "tag": "SP_LuotNe", "cat": "SP", "invuln": [0, 5],
		"slide": [[0, 6, -2.7]], "hits": [], "cancel": []},
	# ---------------------------------------------------------------- siêu chiêu
	# Phượng Hoàng Lửa: bốc cháy, bay lên rồi bổ nhào tới (~85 px), nổ lửa f6–f8. Bất tử f2–f6.
	&"phuong_hoang_lua": {"name": "Phượng Hoàng Lửa", "tag": "SUP_PhuongHoangLua", "cat": "SUPER", "cost": 2,
		"freeze_text": "PHƯỢNG HOÀNG LỬA!", "invuln": [1, 5], "slide": [[2, 4, 6.0]],
		"hits": [
			{"frames": [4], "dmg": 8, "react": &"nang", "level": Level.MID, "kb": 10.0, "hitstop": 5,
				"box": Rect2(-30, -110, 120, 100)},
			{"frames": [5], "dmg": 8, "react": &"nang", "level": Level.MID, "kb": 10.0, "hitstop": 5,
				"box": Rect2(10, -100, 100, 100), "burn": {"ticks": 240, "every": 60, "dmg": 1}},
			{"frames": [6, 7], "dmg": 14, "react": &"vang", "level": Level.MID, "kb": 160.0, "hitstop": 14,
				"launch": 700.0, "box": Rect2(-10, -130, 150, 130), "burn": {"ticks": 240, "every": 60, "dmg": 1}},
		],
		"cancel": []},
	# Laze Quét (không đỡ được): tia ngang phóng nhanh tới ~460 px (f3) rồi quét chéo xuống đất gần dần (f4–f8), nổ f9.
	&"laze_quet": {"name": "Laze Quét", "tag": "SUP_LazeQuet", "cat": "SUPER", "cost": 2, "unblockable": true,
		"freeze_text": "LAZE QUÉT!",
		"beam": {"frames": [2, 2], "y": -98.0, "x0": 34.0, "color": Color(1.0, 0.1, 0.2), "width": 14.0,
			"range": 460.0, "start": 92.0, "grow": 70.0},
		"hits": [
			{"frames": [2], "dmg": 6, "react": &"nang", "level": Level.MID, "kb": 10.0, "hitstop": 5,
				"box": Rect2(-4, -118, 1100, 40)},
			{"frames": [3], "dmg": 5, "react": &"nang", "level": Level.MID, "kb": 6.0, "hitstop": 4,
				"box": Rect2(-4, -112, 320, 112)},
			{"frames": [4], "dmg": 5, "react": &"nang", "level": Level.MID, "kb": 6.0, "hitstop": 4,
				"box": Rect2(-4, -104, 200, 104)},
			{"frames": [5, 6, 7], "dmg": 5, "react": &"nang", "level": Level.MID, "kb": 6.0, "hitstop": 4,
				"box": Rect2(20, -92, 100, 92)},
			{"frames": [8, 9], "dmg": 9, "react": &"te", "level": Level.MID, "kb": 120.0, "hitstop": 12,
				"box": Rect2(20, -72, 110, 72), "mental": {"drain": 0.12, "ticks": 200, "text": "SỢ KÍNH ĐEN!"}},
		],
		"cancel": []},
	# ---------------------------------------------------------------- khiêu khích (nộ + sát thương tinh thần)
	&"nhay_lac": {"name": "Nhảy Lắc", "tag": "TAUNT_NhayLac", "cat": "TAUNT", "gain_frame": 4, "gain_ratio": 0.15,
		"taunt_text": "XẬP XÌNH!", "mental": {"drain": 0.06, "ticks": 120, "text": "NHỨC ĐẦU!"}, "hits": [], "cancel": []},
	&"chinh_kinh": {"name": "Chỉnh Kính", "tag": "TAUNT_ChinhKinh", "cat": "TAUNT", "gain_frame": 3, "gain_ratio": 0.1,
		"taunt_text": "TING!", "mental": {"drain": 0.12, "ticks": 150, "text": "BỊ COI THƯỜNG!"}, "hits": [], "cancel": []},
	&"khoe_co_bap": {"name": "Khoe Cơ Bắp", "tag": "TAUNT_KhoeCoBap", "cat": "TAUNT", "gain_frame": 3, "gain_ratio": 0.2,
		"taunt_text": "CƠ BẮP!", "mental": {"drain": 0.08, "ticks": 120, "text": "NẢN CHÍ!"}, "hits": [], "cancel": []},
}

const COMMANDS: Dictionary = {
	"S": [
		{"motion": [[2, 1], [3, 6], [2, 1], [3, 6]], "window": 40, "move": &"phuong_hoang_lua"},
		{"motion": [[2, 3], [1, 4], [2, 3], [1, 4]], "window": 40, "move": &"laze_quet"},
		{"motion": [[6], [2, 1], [3]], "move": &"loc_xoay"},
		{"motion": [[2, 1], [3, 6]], "move": &"laze_kinh"},
		{"motion": [[2, 3], [1, 4]], "move": &"phun_lua"},
		{"motion": [[2, 1, 3], [5, 4, 6], [2, 1, 3]], "move": &"nem_trung_bom"},
		{"dir": "fwd", "bars": 2, "move": &"phuong_hoang_lua"},
		{"dir": "back", "move": &"luot_ne"},
		{"dir": "down", "move": &"nem_trung_bom"},
		{"dir": "fwd", "move": &"phun_lua"},
		{"move": &"laze_kinh"},
	],
	"H": [{"dir": "down", "move": &"da_santo"}, {"move": &"co_roi"}],
	"M": [{"motion": [[2, 1], [3, 6]], "move": &"ban_long_to"}, {"dir": "down", "move": &"quet_day_chuyen"},
		{"move": &"quat_day_chuyen"}],
	"L": [{"dir": "down", "move": &"da_got"}, {"move": &"tat_canh"}],
}

const MOVE_LIST: Array = [
	["Tát Cánh → Đá Gót", "J, J"], ["Đá Gót (đòn thấp)", "↓ + J"], ["Quất Dây Chuyền (tầm xa)", "K"],
	["Quét Dây Chuyền (thấp, đánh ngã)", "↓ + K"], ["Cổ Roi (đánh ngã)", "L"],
	["Đá Santo (chống nhảy, bất tử lúc lộn)", "↓ + L"], ["Bắn Lông Tơ (3 lông)", "↓ ↘ → + K"],
	["Laze Kính Đen (giữ H kéo dài · nản chí)", "H   hoặc  ↓ ↘ → + H"],
	["Phun Lửa (giữ H · đốt cháy)", "→ + H   hoặc  ↓ ↙ ← + H"],
	["Ném Trứng Bom (nổ vòng cầu)", "↓ + H   hoặc  ↓ ↓ + H"],
	["Lốc Xoáy – 1 vạch (giữ H · hút vào)", "→ ↓ ↘ + H"], ["Lướt Né Moonwalk (bất tử)", "← + H"],
	["PHƯỢNG HOÀNG LỬA – 2 vạch", "↓ ↘ → ↓ ↘ → + H   hoặc  → + H (đủ 2 vạch)"],
	["LAZE QUÉT – 2 vạch, không đỡ được", "↓ ↙ ← ↓ ↙ ← + H"],
	["Nhảy Lắc (+15% nộ · đối thủ mất nộ)", "H + J cùng lúc"],
	["Chỉnh Kính (+10% nộ · đối thủ mất nhiều nộ)", "H + K cùng lúc"],
	["Khoe Cơ Bắp (+20% nộ · đối thủ nản chí)", "H + L cùng lúc"],
	["Gồng Da (cúi + lùi: đỡ đòn thấp)", "giữ lùi (ngược hướng đối thủ)"],
	["Lướt (không nhảy được)", "bấm đúp ← hoặc →"],
]

const COMBOS: String = "Combo: J J ↓L · K L rồi H+K · J K H (giữ H) · ←H rồi →↓↘H ↓L · J J K →H(2 vạch) · K ↓↙←↓↙←H rồi H+J"

const ANIMS: Dictionary = {
	"idle": "idle", "walk_f": "walk", "walk_b": "walk", "guard": "GUARD_GongDa", "guard_hit": "GUARD_TrungDon",
	"nhe": "HIT_Nhe", "nang": "HIT_Nang", "te": "TE_NgaNgua", "nam": "NAM_Dat", "vang": "VANG_RaXa", "dung": "DUNG_Day",
	"taunt": "TAUNT_NhayLac", "dash_f": "dash_forward", "dash_b": "SP_LuotNe", "crouch": ["GUARD_GongDa", 2],
}
