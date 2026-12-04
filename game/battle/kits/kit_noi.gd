extends RefCounted

## Bộ chiêu Gà nòi (bản vẽ mới) – D:/GameArt/rooster_new_fight_combo.aseprite (128×96, 212 frame, 25 tag) và
## rooster_new_fight_movelist.md. Cùng lối đánh với kit "rooster" cũ (Moves.TABLE) + Mổ Đôi (bấm J lần hai).
## Nhịp mới của art: f nén → f đánh (ACTIVE) → f hit-stop có tia nổ; hitbox phủ cả frame đánh lẫn frame hit-stop.
## Hộp va chạm đo bằng tools/art/kit_boxes.py (gốc chân (65, 87), ×2). Định dạng: kits/README.md.

enum Level { MID, HIGH, LOW }

const DEF: Dictionary = {
	"sheet_path": "res://game/art/fighters/noi_sheet.png", "mask_path": "res://game/art/fighters/noi_mask.png",
	"meta": "res://game/art/fighters/noi.json", "foot": Vector2(65, 87), "scale": 2.0, "body_scale": 1.0,
	"hurt_stand": Rect2(-44, -118, 88, 118), "hurt_crouch": Rect2(-46, -76, 92, 76), "hurt_air": Rect2(-40, -108, 80, 96),
	"push_half": 32.0, "can_jump": true, "can_crouch": true, "can_dash": true,
	"te_ticks": 36, "wake_ticks": 43, "wake_invuln": 35, "wake_armor": 0,
	"vang_fly_last": 6, "vang_land": [7, 11], "vang_land_ticks": 22,
	"taunt": &"gay_thi_uy", "portrait": Rect2(60, 22, 36, 36), "heavy_k": &"tat_canh",
	"helmet": {"tag": "L_MoNhanh", "active": [1, 2], "dmg": 9, "kb": 70.0, "box": Rect2(30, -112, 104, 74), "speed": 6.0},
	"aura_color": Color(1.0, 0.8, 0.4),
	"ai_roles": {"jab": [InputBits.LIGHT, ""], "mid": [InputBits.HEAVY, ""], "heavy": [InputBits.SPECIAL, ""],
		"low": [InputBits.LIGHT, "down"], "sweep": [InputBits.HEAVY, "down"], "anti_air": [InputBits.SPECIAL, "down"],
		"rush": [InputBits.ACTION_H, ""], "projectile": [InputBits.ACTION_H, "down"], "super": [InputBits.ACTION_H, "back"]},
	"ai_moves": {"jab": &"mo_nhanh", "mid": &"tat_canh", "heavy": &"da_cua_bay", "low": &"mo_thap",
		"sweep": &"quet_canh", "anti_air": &"cua_hat", "rush": &"mo_lien_hoan", "projectile": &"phun_long",
		"super": &"loc_xoay_canh"},
	"ai_routes": [
		[["jab", "jab", "mid", "heavy"], 0, 2], [["jab", "mid", "heavy"], 0, 1], [["jab", "mid", "rush"], 1, 2],
		[["jab", "mid", "super"], 2, 2], [["mid", "heavy"], 0, 1], [["low", "jab", "mid"], 0, 2],
		[["mid", "rush"], 1, 1], [["jab", "jab"], 0, 1], [["low", "sweep"], 0, 2],
		[["jab", "jab", "jab", "mid"], 0, 2, "dao"],
	],
}

const TABLE: Dictionary = {
	&"mo_nhanh": {"name": "Mổ Nhanh", "tag": "L_MoNhanh", "cat": "L", "chain_next": &"mo_doi",
		"hits": [{"frames": [1, 2], "dmg": 5, "react": &"nhe", "level": Level.MID, "kb": 8.0, "hitstop": 4,
			"box": Rect2(36, -108, 72, 46)}],
		"cancel": ["L", "M", "SP", "SUPER"]},
	&"mo_doi": {"name": "Mổ Đôi", "tag": "L_MoDoi", "cat": "L",
		"hits": [{"frames": [1, 2], "dmg": 5, "react": &"nhe", "level": Level.MID, "kb": 10.0, "hitstop": 4,
			"box": Rect2(32, -96, 76, 64)}],
		"cancel": ["L", "M", "SP", "SUPER"]},
	&"da_nhe": {"name": "Đá Nhẹ", "tag": "light_kick", "cat": "L",
		"hits": [{"frames": [1, 2], "dmg": 6, "react": &"nhe", "level": Level.MID, "kb": 10.0, "hitstop": 4,
			"box": Rect2(30, -80, 64, 58)}],
		"cancel": ["L", "M", "SP", "SUPER"]},
	&"tat_canh": {"name": "Tát Cánh", "tag": "M_TatCanh", "cat": "M",
		"hits": [{"frames": [2, 3], "dmg": 8, "react": &"nang", "level": Level.MID, "kb": 18.0, "hitstop": 6,
			"box": Rect2(24, -116, 102, 80)}],
		"cancel": ["H", "SP", "SUPER"]},
	&"cua_hat": {"name": "Cựa Hất", "tag": "H_CuaHat", "cat": "H",
		"hits": [{"frames": [1, 2], "dmg": 11, "react": &"vang", "level": Level.MID, "kb": 70.0, "hitstop": 8,
			"launch": 640.0, "box": Rect2(8, -172, 66, 146)}],
		"cancel": ["JUMP", "SP"]},
	&"da_cua_bay": {"name": "Đá Cựa Bay", "tag": "heavy_kick", "cat": "H",
		"hits": [{"frames": [4, 5], "dmg": 16, "react": &"te", "level": Level.MID, "kb": 90.0, "hitstop": 9,
			"box": Rect2(30, -140, 96, 112)}],
		"cancel": []},
	&"mo_thap": {"name": "Mổ Thấp", "tag": "L_MoNhanh", "cat": "L", "crouch": true, "squash": 0.82,
		"hits": [{"frames": [1, 2], "dmg": 4, "react": &"nhe", "level": Level.LOW, "kb": 12.0, "hitstop": 4,
			"box": Rect2(34, -50, 74, 50)}],
		"cancel": ["L", "M"]},
	&"quet_canh": {"name": "Quét Cánh", "tag": "M_TatCanh", "cat": "M", "crouch": true, "squash": 0.78,
		"hits": [{"frames": [2, 3], "dmg": 7, "react": &"te", "level": Level.LOW, "kb": 30.0, "hitstop": 6,
			"box": Rect2(24, -46, 102, 46)}],
		"cancel": []},
	&"air_j": {"name": "Đá Nhẹ trên không", "tag": "light_kick", "cat": "L", "air": true,
		"hits": [{"frames": [1, 2], "dmg": 5, "react": &"nhe", "level": Level.HIGH, "kb": 16.0, "hitstop": 4,
			"box": Rect2(14, -84, 84, 84)}],
		"cancel": []},
	&"air_k": {"name": "Tát Cánh trên không", "tag": "M_TatCanh", "cat": "M", "air": true,
		"hits": [{"frames": [2, 3], "dmg": 7, "react": &"nang", "level": Level.HIGH, "kb": 40.0, "hitstop": 6,
			"box": Rect2(14, -110, 112, 100)}],
		"cancel": []},
	&"air_l": {"name": "Đá Cựa trên không", "tag": "heavy_kick", "cat": "H", "air": true,
		"hits": [{"frames": [4, 5], "dmg": 10, "react": &"te", "level": Level.HIGH, "kb": 70.0, "hitstop": 8,
			"box": Rect2(20, -120, 110, 110)}],
		"cancel": []},
	&"mo_lien_hoan": {"name": "Mổ Liên Hoàn", "tag": "SP_MoLienHoan", "cat": "SP", "cost": 1,
		"freeze_text": "MỔ LIÊN HOÀN!", "loop": [2, 7, 3],
		"hits": [
			{"frames": [2], "dmg": 2, "react": &"nhe", "level": Level.MID, "kb": 4.0, "hitstop": 2, "box": Rect2(34, -108, 74, 58), "loop": true},
			{"frames": [3], "dmg": 2, "react": &"nhe", "level": Level.MID, "kb": 4.0, "hitstop": 2, "box": Rect2(34, -108, 74, 58), "loop": true},
			{"frames": [4], "dmg": 2, "react": &"nhe", "level": Level.MID, "kb": 4.0, "hitstop": 2, "box": Rect2(34, -108, 74, 58), "loop": true},
			{"frames": [5], "dmg": 2, "react": &"nhe", "level": Level.MID, "kb": 4.0, "hitstop": 2, "box": Rect2(34, -108, 74, 58), "loop": true},
			{"frames": [6], "dmg": 2, "react": &"nhe", "level": Level.MID, "kb": 4.0, "hitstop": 2, "box": Rect2(34, -108, 74, 58), "loop": true},
			{"frames": [7], "dmg": 2, "react": &"nhe", "level": Level.MID, "kb": 4.0, "hitstop": 2, "box": Rect2(34, -108, 74, 58), "loop": true},
			{"frames": [8, 9], "dmg": 8, "react": &"vang", "level": Level.MID, "kb": 130.0, "hitstop": 10, "launch": 520.0,
				"box": Rect2(30, -112, 96, 70)},
		],
		"cancel": []},
	&"phun_long": {"name": "Phun Lông", "tag": "SP_PhunLong", "cat": "SP", "no_aura": true,
		"proj": [{"frame": 2, "kind": "feather", "tag": "FX_LongPhi", "offset": Vector2(70, -86), "vel": Vector2(8, 0),
			"life": 140, "hits": 5, "every": 4, "half": Vector2(46, 22), "dmg": 3, "react": "nhe", "kb": 6.0,
			"hitstop": 2, "last": {"react": &"nang", "kb": 30.0, "hitstop": 4}}],
		"hits": [], "cancel": []},
	&"loc_xoay_canh": {"name": "Lốc Xoáy Cánh", "tag": "SUP_LocXoayCanh", "cat": "SUPER", "cost": 2,
		"unblockable": true, "pull": [3, 10], "freeze_text": "LỐC XOÁY CÁNH!",
		"hits": [
			{"frames": [3, 4], "dmg": 3, "react": &"nang", "level": Level.MID, "kb": 0.0, "hitstop": 2, "box": Rect2(-150, -190, 300, 190)},
			{"frames": [5, 6], "dmg": 3, "react": &"nang", "level": Level.MID, "kb": 0.0, "hitstop": 2, "box": Rect2(-150, -190, 300, 190)},
			{"frames": [7, 8], "dmg": 3, "react": &"nang", "level": Level.MID, "kb": 0.0, "hitstop": 2, "box": Rect2(-150, -190, 300, 190)},
			{"frames": [9, 10], "dmg": 3, "react": &"nang", "level": Level.MID, "kb": 0.0, "hitstop": 2, "box": Rect2(-150, -190, 300, 190)},
			{"frames": [11], "dmg": 3, "react": &"nang", "level": Level.MID, "kb": 0.0, "hitstop": 2, "box": Rect2(-150, -190, 300, 190)},
			{"frames": [12], "dmg": 12, "react": &"vang", "level": Level.MID, "kb": 220.0, "hitstop": 14, "launch": 760.0,
				"box": Rect2(-170, -210, 340, 210)},
		],
		"cancel": []},
	&"gay_thi_uy": {"name": "Gáy Thị Uy", "tag": "TAUNT_GayThiUy", "cat": "TAUNT", "gain_frame": 5, "hits": [], "cancel": []},
}

const COMMANDS: Dictionary = {
	"S": [
		{"motion": [[2, 1], [3, 6], [2, 1], [3, 6]], "window": 40, "move": &"loc_xoay_canh"},
		{"dir": "back", "move": &"loc_xoay_canh"},
		{"motion": [[6], [2, 1], [3]], "move": &"mo_lien_hoan"},
		{"motion": [[2, 1], [3, 6]], "move": &"phun_long"},
		{"dir": "down", "move": &"phun_long"},
		{"move": &"mo_lien_hoan"},
	],
	"H": [{"air": true, "move": &"air_l"}, {"dir": "down", "move": &"cua_hat"}, {"move": &"da_cua_bay"}],
	"M": [{"air": true, "move": &"air_k"}, {"dir": "down", "move": &"quet_canh"}, {"move": &"tat_canh"}],
	"L": [{"air": true, "move": &"air_j"}, {"dir": "down", "move": &"mo_thap"}, {"dir": "fwd", "move": &"da_nhe"},
		{"move": &"mo_nhanh"}],
}

const MOVE_LIST: Array = [
	["Mổ Nhanh → Mổ Đôi", "J, J"], ["Đá Nhẹ", "→ + J"], ["Tát Cánh", "K"],
	["Đá Cựa Bay (đánh ngã)", "L"], ["Cựa Hất (hất tung, chống nhảy)", "↓ + L"],
	["Mổ Thấp / Quét Cánh (đòn thấp)", "↓ + J / ↓ + K"], ["Đòn trên không", "J / K / L khi nhảy"],
	["Mổ Liên Hoàn – 1 vạch (bấm H liên tục)", "H   hoặc  → ↓ ↘ + H"],
	["Phun Lông (bắn lông)", "↓ + H   hoặc  ↓ ↘ → + H"],
	["LỐC XOÁY CÁNH – 2 vạch, không đỡ được", "← + H   hoặc  ↓ ↘ → ↓ ↘ → + H"],
	["Gáy Thị Uy (+25% thanh nộ)", "H + L cùng lúc"],
	["Đỡ bằng cánh (cúi + lùi: đỡ đòn thấp)", "giữ lùi (ngược hướng đối thủ)"],
	["Lướt", "bấm đúp ← hoặc →"],
]

const COMBOS: String = "Combo: J J →J K L · K ↓L nhảy J · J K H (bấm H liên tục) · J K ←H"

const ANIMS: Dictionary = {
	"idle": "idle", "walk_f": "walk", "walk_b": "walk_back", "guard": "GUARD_DoCanh", "guard_hit": "GUARD_TrungDon",
	"nhe": "HIT_Nhe", "nang": "HIT_Nang", "te": "TE_NgaNgua", "nam": "NAM_Dat", "vang": "VANG_RaXa", "dung": "DUNG_Day",
	"taunt": "TAUNT_GayThiUy", "jump": "jump", "dash_f": "dash_forward", "crouch": ["jump", 0],
}
