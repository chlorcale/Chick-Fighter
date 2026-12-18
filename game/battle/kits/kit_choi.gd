extends RefCounted

## Bộ chiêu Gà chọi – võ sĩ cước pháp lửa. Art: D:/GameArt/ga_choi_fight_combo.aseprite (ô 192×128, 394 frame, 34 tag)
## và ga_choi_fight_movelist.md. Passive Hỏa Cước (engine, cờ burn_heavy): đòn H / SP / SUPER trúng thì đốt cháy.
## Lối đánh: cước tầm xa (Đá Ngang Xuyên Tâm có sóng chấn), lướt dài (dash_forward/dash_back), phản đòn, lốc xoáy lửa
## bay (đạn FX_LocXoayLua), phượng hoàng chống nhảy (bất tử khi bay lên), cột lửa dọc mặt đất, Bách Cước bấm liên tục.
## Hộp va chạm đo bằng tools/art/kit_boxes.py (gốc chân (103, 111), ×2) + soi frame; chỉ số frame 0-based trong tag.
## Không dùng H_PhiCuocDai: art tự bay tới +50 px trong ô (cuối tag gà đứng ở +100 px trận) mà engine chưa có root
## motion → hết đòn gà sẽ giật lùi 100 px. Định dạng: kits/README.md.

enum Level { MID, HIGH, LOW }

const BURN: Dictionary = {"ticks": 150, "every": 50, "dmg": 1}

const DEF: Dictionary = {
	"sheet_path": "res://game/art/fighters/choi_sheet.png", "mask_path": "res://game/art/fighters/choi_mask.png",
	"meta": "res://game/art/fighters/choi.json", "foot": Vector2(103, 111), "scale": 2.0, "body_scale": 1.0,
	"x_comp": 10.0,
	"hurt_stand": Rect2(-40, -114, 80, 114), "hurt_crouch": Rect2(-44, -76, 88, 76), "hurt_air": Rect2(-38, -104, 76, 92),
	"push_half": 30.0, "can_jump": true, "can_crouch": true, "can_dash": true,
	"te_ticks": 34, "wake_ticks": 64, "wake_invuln": 50, "wake_armor": 0,
	"vang_fly_last": 7, "vang_land": [8, 9], "vang_land_ticks": 12,
	"taunt": &"gay_vo", "taunts": {"L": &"chao_vo", "M": &"tu_khi", "H": &"gay_vo"},
	"portrait": Rect2(100, 46, 28, 28), "heavy_k": &"da_vong_cau",
	"helmet": {"tag": "L_MoChop", "active": [2, 3], "dmg": 9, "kb": 70.0, "box": Rect2(24, -112, 72, 52), "speed": 6.0},
	"aura_color": Color(1.0, 0.4, 0.2),
	"ai_roles": {"jab": [InputBits.LIGHT, ""], "mid": [InputBits.HEAVY, ""], "heavy": [InputBits.SPECIAL, ""],
		"low": [InputBits.LIGHT, "down"], "sweep": [InputBits.HEAVY, "down"], "anti_air": [InputBits.SPECIAL, "down"],
		"rush": [InputBits.ACTION_H, ""], "projectile": [InputBits.ACTION_H, "down"],
		"counter": [InputBits.ACTION_H, "back"], "super": [InputBits.ACTION_H, "fwd"]},
	"ai_moves": {"jab": &"mo_chop", "mid": &"da_vong_cau", "heavy": &"da_ngang", "low": &"mo_thap",
		"sweep": &"quet_tru", "anti_air": &"da_lon_nguoc", "rush": &"bach_cuoc", "projectile": &"loc_xoay_lua",
		"counter": &"phan_don", "super": &"thien_cuoc_hoa_long"},
	"ai_routes": [
		[["jab", "jab", "mid", "heavy"], 0, 2], [["jab", "mid", "heavy"], 0, 1], [["jab", "mid", "rush"], 1, 2],
		[["jab", "mid", "super"], 2, 2], [["mid", "heavy"], 0, 1], [["jab", "mid", "heavy", "projectile"], 0, 3],
		[["low", "jab", "mid"], 0, 2], [["mid", "rush"], 1, 1], [["jab", "jab"], 0, 1], [["low", "sweep"], 0, 2],
		[["jab", "jab", "jab", "mid"], 0, 2, "dao"],
	],
}

const TABLE: Dictionary = {
	# ---- L (J)
	&"mo_chop": {"name": "Mổ Chớp", "tag": "L_MoChop", "cat": "L", "chain_next": &"da_tong",
		"hits": [{"frames": [2, 3], "dmg": 5, "react": &"nhe", "level": Level.MID, "kb": 8.0, "hitstop": 4,
			"box": Rect2(28, -112, 62, 42)}],
		"cancel": ["L", "M", "SP", "SUPER"]},
	&"da_tong": {"name": "Đá Tống", "tag": "L_DaTong", "cat": "L",
		"hits": [{"frames": [3, 4], "dmg": 6, "react": &"nhe", "level": Level.MID, "kb": 12.0, "hitstop": 4,
			"box": Rect2(24, -112, 70, 52)}],
		"cancel": ["L", "M", "SP", "SUPER"]},
	&"mo_thap": {"name": "Mổ Thấp", "tag": "L_MoChop", "cat": "L", "crouch": true, "squash": 0.72,
		"hits": [{"frames": [2, 3], "dmg": 4, "react": &"nhe", "level": Level.LOW, "kb": 10.0, "hitstop": 4,
			"box": Rect2(26, -74, 64, 54)}],
		"cancel": ["L", "M"]},
	# ---- M (K)
	&"da_vong_cau": {"name": "Đá Vòng Cầu", "tag": "M_DaVongCau", "cat": "M",
		"hits": [{"frames": [4, 5], "dmg": 8, "react": &"nang", "level": Level.MID, "kb": 20.0, "hitstop": 6,
			"box": Rect2(12, -138, 78, 66)}],
		"cancel": ["H", "SP", "SUPER"]},
	&"da_che": {"name": "Đá Chẻ", "tag": "M_DaChe", "cat": "M",
		"hits": [{"frames": [5, 6], "dmg": 9, "react": &"nang", "level": Level.HIGH, "kb": 24.0, "hitstop": 7,
			"box": Rect2(14, -130, 76, 130), "fx": "shock"}],
		"cancel": ["SP", "SUPER"]},
	&"quet_tru": {"name": "Quét Trụ", "tag": "M_QuetTru", "cat": "M", "crouch": true,
		"hits": [{"frames": [4, 5], "dmg": 7, "react": &"te", "level": Level.LOW, "kb": 30.0, "hitstop": 6,
			"box": Rect2(0, -40, 92, 40)}],
		"cancel": []},
	# ---- H (L)
	&"da_ngang": {"name": "Đá Ngang Xuyên Tâm", "tag": "H_DaNgangXuyenTam", "cat": "H",
		"slide": [[2, 3, 2.0]],
		"hits": [
			{"frames": [4, 5], "dmg": 10, "react": &"nang", "level": Level.MID, "kb": 40.0, "hitstop": 8,
				"box": Rect2(30, -106, 96, 46)},
			{"frames": [6, 7, 8], "dmg": 4, "react": &"nang", "level": Level.MID, "kb": 50.0, "hitstop": 5,
				"box": Rect2(100, -122, 82, 84)},
		],
		"cancel": ["SP", "SUPER"]},
	&"da_lon_nguoc": {"name": "Đá Lộn Ngược", "tag": "H_DaLonNguoc", "cat": "H",
		"hits": [{"frames": [2, 3, 4], "dmg": 11, "react": &"vang", "level": Level.MID, "kb": 40.0, "hitstop": 8,
			"launch": 620.0, "box": Rect2(-64, -200, 136, 160)}],
		"cancel": ["JUMP", "SP"]},
	# ---- trên không
	&"air_j": {"name": "Đá Tống trên không", "tag": "L_DaTong", "cat": "L", "air": true,
		"hits": [{"frames": [3, 4], "dmg": 5, "react": &"nhe", "level": Level.HIGH, "kb": 16.0, "hitstop": 4,
			"box": Rect2(14, -104, 80, 100)}],
		"cancel": []},
	&"air_k": {"name": "Đá Chẻ trên không", "tag": "M_DaChe", "cat": "M", "air": true,
		"hits": [{"frames": [5, 6], "dmg": 7, "react": &"nang", "level": Level.HIGH, "kb": 36.0, "hitstop": 6,
			"box": Rect2(10, -120, 82, 130)}],
		"cancel": []},
	&"air_l": {"name": "Đá Ngang trên không", "tag": "H_DaNgangXuyenTam", "cat": "H", "air": true,
		"hits": [{"frames": [4, 5], "dmg": 10, "react": &"te", "level": Level.HIGH, "kb": 70.0, "hitstop": 8,
			"box": Rect2(24, -112, 104, 70)}],
		"cancel": []},
	# ---- S (H) – đặc biệt
	&"bach_cuoc": {"name": "Bách Cước Liên Hoàn", "tag": "SP_BachCuoc", "cat": "SP", "cost": 1,
		"freeze_text": "BÁCH CƯỚC!", "loop": [3, 12, 3],
		"hits": [
			{"frames": [3, 4], "dmg": 2, "react": &"nhe", "level": Level.MID, "kb": 3.0, "hitstop": 2, "box": Rect2(16, -124, 78, 66), "loop": true},
			{"frames": [5, 6], "dmg": 2, "react": &"nhe", "level": Level.MID, "kb": 3.0, "hitstop": 2, "box": Rect2(16, -124, 78, 66), "loop": true},
			{"frames": [7, 8], "dmg": 2, "react": &"nhe", "level": Level.MID, "kb": 3.0, "hitstop": 2, "box": Rect2(16, -124, 78, 66), "loop": true},
			{"frames": [9, 10], "dmg": 2, "react": &"nhe", "level": Level.MID, "kb": 3.0, "hitstop": 2, "box": Rect2(16, -124, 78, 66), "loop": true},
			{"frames": [11, 12], "dmg": 2, "react": &"nhe", "level": Level.MID, "kb": 3.0, "hitstop": 2, "box": Rect2(16, -124, 78, 66), "loop": true},
			{"frames": [14, 15], "dmg": 8, "react": &"vang", "level": Level.MID, "kb": 120.0, "hitstop": 10, "launch": 480.0,
				"box": Rect2(18, -132, 98, 84)},
		],
		"cancel": []},
	&"loc_xoay_lua": {"name": "Lốc Xoáy Lửa", "tag": "SP_LocXoayLua", "cat": "SP",
		"hits": [
			{"frames": [3, 4], "dmg": 2, "react": &"nhe", "level": Level.MID, "kb": 4.0, "hitstop": 2, "box": Rect2(-50, -156, 126, 156)},
			{"frames": [6, 7], "dmg": 2, "react": &"nhe", "level": Level.MID, "kb": 4.0, "hitstop": 2, "box": Rect2(-50, -156, 126, 156)},
			{"frames": [9, 10], "dmg": 2, "react": &"nhe", "level": Level.MID, "kb": 6.0, "hitstop": 2, "box": Rect2(-50, -156, 126, 156)},
		],
		"proj": [{"frame": 14, "kind": "loc_xoay", "tag": "FX_LocXoayLua", "offset": Vector2(66, -65), "vel": Vector2(5.5, 0),
			"life": 100, "hits": 3, "every": 12, "half": Vector2(34, 60), "dmg": 3, "react": "nhe", "kb": 10.0, "hitstop": 3,
			"burn": BURN, "sfx": "gust", "pitch": 0.8, "last": {"react": &"nang", "kb": 50.0, "hitstop": 6}}],
		"cancel": []},
	&"phuong_hoang": {"name": "Phượng Hoàng Thăng Thiên", "tag": "SP_PhuongHoangThangThien", "cat": "SP",
		"invuln": [3, 6],
		"hits": [
			{"frames": [3], "dmg": 5, "react": &"nang", "level": Level.MID, "kb": 10.0, "hitstop": 5,
				"box": Rect2(-10, -176, 84, 176)},
			{"frames": [4, 5], "dmg": 8, "react": &"vang", "level": Level.MID, "kb": 40.0, "hitstop": 10, "launch": 660.0,
				"box": Rect2(-34, -236, 108, 196)},
		],
		"cancel": []},
	&"dap_dat_hoa_tru": {"name": "Đạp Đất Hỏa Trụ", "tag": "SP_DapDatHoaTru", "cat": "SP",
		"hits": [
			{"frames": [5, 6], "dmg": 3, "react": &"nhe", "level": Level.MID, "kb": 4.0, "hitstop": 3, "box": Rect2(18, -92, 56, 92)},
			{"frames": [7, 8], "dmg": 3, "react": &"nhe", "level": Level.MID, "kb": 4.0, "hitstop": 3, "box": Rect2(52, -100, 56, 100)},
			{"frames": [9, 10], "dmg": 3, "react": &"nhe", "level": Level.MID, "kb": 4.0, "hitstop": 3, "box": Rect2(84, -104, 58, 104)},
			{"frames": [11, 12, 13], "dmg": 5, "react": &"te", "level": Level.MID, "kb": 60.0, "hitstop": 8,
				"box": Rect2(112, -112, 62, 112)},
		],
		"cancel": []},
	&"phan_don": {"name": "Phản Đòn", "tag": "COUNTER_PhanDon", "cat": "SP", "counter": [1, 3], "active": 5,
		"whiff_hold": 12,
		"hits": [{"frames": [5, 6], "dmg": 10, "react": &"te", "level": Level.MID, "kb": 90.0, "hitstop": 10,
			"counter_only": true, "box": Rect2(6, -144, 88, 136)}],
		"cancel": []},
	# ---- siêu chiêu (2 vạch)
	&"thien_cuoc_hoa_long": {"name": "Thiên Cước Hỏa Long", "tag": "SUP_ThienCuocHoaLong", "cat": "SUPER", "cost": 2,
		"freeze_text": "THIÊN CƯỚC HỎA LONG!", "invuln": [0, 15],
		# nền đỏ sậm + chớp sáng lúc giáng cước vẽ trong ô art → đã xoá (tools/art/strip_cell_fx.py), engine phủ toàn màn hình
		"screen_fx": {"frames": [0, 19], "kind": "inferno", "flash": 16},
		"hits": [
			{"frames": [8], "dmg": 8, "react": &"vang", "level": Level.MID, "kb": 30.0, "hitstop": 10, "launch": 760.0,
				"box": Rect2(24, -200, 118, 200)},
			{"frames": [11, 12], "dmg": 6, "react": &"vang", "level": Level.MID, "kb": 20.0, "hitstop": 6,
				"box": Rect2(0, -300, 190, 250)},
			{"frames": [15, 16], "dmg": 10, "react": &"vang", "level": Level.MID, "kb": 40.0, "hitstop": 12,
				"box": Rect2(-10, -270, 230, 270)},
			{"frames": [17, 18], "dmg": 6, "react": &"te", "level": Level.MID, "kb": 160.0, "hitstop": 12,
				"box": Rect2(10, -220, 220, 220), "fx": "quake"},
		],
		"cancel": []},
	# ---- khiêu khích / tụ khí
	&"chao_vo": {"name": "Chào Võ", "tag": "TAUNT_ChaoVo", "cat": "TAUNT", "gain_frame": 7, "gain_ratio": 0.2,
		"taunt_text": "CHÀO VÕ!", "self_buff": {"frame": 10, "guard": 30.0}, "hits": [], "cancel": []},
	&"gay_vo": {"name": "Gáy Võ", "tag": "TAUNT_GayVo", "cat": "TAUNT", "gain_frame": 6, "gain_ratio": 0.25,
		"taunt_text": "Ò Ó O!", "hits": [], "cancel": []},
	&"tu_khi": {"name": "Tụ Khí", "tag": "POWER_TuKhi", "cat": "TAUNT", "hold": [1, 6, 5], "gain_frame": 1,
		"gain_ratio": 0.06, "taunt_text": "TỤ KHÍ!", "hits": [], "cancel": []},
}

const COMMANDS: Dictionary = {
	"S": [
		{"motion": [[2, 1], [3, 6], [2, 1], [3, 6]], "window": 40, "move": &"thien_cuoc_hoa_long"},
		{"motion": [[6], [2, 1], [3]], "move": &"phuong_hoang"},
		{"motion": [[2, 3], [1, 4]], "move": &"dap_dat_hoa_tru"},
		{"motion": [[2, 1], [3, 6]], "move": &"loc_xoay_lua"},
		{"dir": "down_fwd", "move": &"phuong_hoang"},
		{"dir": "fwd", "bars": 2, "move": &"thien_cuoc_hoa_long"},
		{"dir": "down", "move": &"loc_xoay_lua"},
		{"dir": "back", "move": &"phan_don"},
		{"dir": "fwd", "move": &"dap_dat_hoa_tru"},
		{"move": &"bach_cuoc"},
	],
	"H": [{"air": true, "move": &"air_l"}, {"dir": "down", "move": &"da_lon_nguoc"}, {"move": &"da_ngang"}],
	"M": [{"air": true, "move": &"air_k"}, {"dir": "down", "move": &"quet_tru"}, {"dir": "fwd", "move": &"da_che"},
		{"move": &"da_vong_cau"}],
	"L": [{"air": true, "move": &"air_j"}, {"dir": "down", "move": &"mo_thap"}, {"dir": "fwd", "move": &"da_tong"},
		{"move": &"mo_chop"}],
}

const MOVE_LIST: Array = [
	["Mổ Chớp → Đá Tống", "J, J"], ["Đá Tống", "→ + J"], ["Đá Vòng Cầu", "K"],
	["Đá Chẻ (bổ từ trên, phải đỡ đứng)", "→ + K"], ["Quét Trụ (đòn thấp, đánh ngã)", "↓ + K"],
	["Đá Ngang Xuyên Tâm (tầm xa, sóng chấn)", "L"], ["Đá Lộn Ngược (hất tung, chống nhảy)", "↓ + L"],
	["Mổ Thấp (đòn thấp)", "↓ + J"], ["Đòn trên không", "J / K / L khi nhảy"],
	["Bách Cước Liên Hoàn – 1 vạch (bấm H liên tục)", "H"],
	["Lốc Xoáy Lửa (đạn lốc lửa)", "↓ + H   hoặc  ↓ ↘ → + H"],
	["Phượng Hoàng Thăng Thiên (chống nhảy, bất tử khi bay)", "→ ↓ ↘ + H   hoặc  ↘ + H"],
	["Đạp Đất Hỏa Trụ (4 cột lửa)", "→ + H   hoặc  ↓ ↙ ← + H"],
	["Phản Đòn (bắt đòn rồi đá trả)", "← + H"],
	["THIÊN CƯỚC HỎA LONG – 2 vạch", "↓ ↘ → ↓ ↘ → + H   hoặc  → + H (đủ 2 vạch)"],
	["Chào Võ (+20% nộ, hồi thủ)", "H + J cùng lúc"], ["Tụ Khí (giữ H để tụ tiếp)", "H + K cùng lúc"],
	["Gáy Võ (+25% thanh nộ)", "H + L cùng lúc"],
	["Hỏa Cước (nội tại): đòn Mạnh (L), chiêu H và siêu chiêu trúng thì đốt cháy", ""],
	["Đỡ (cúi + lùi: đỡ đòn thấp)", "giữ lùi (ngược hướng đối thủ)"],
	["Lướt xa / lùi né", "bấm đúp → / ←"],
]

const COMBOS: String = "Combo: J J K L · J K L ↓↘→H · ↓L nhảy J · J K H (bấm H liên tục) · ↓J ↓K · J K ↓↘→↓↘→H · J K L →H (2 vạch)"

const ANIMS: Dictionary = {
	"idle": "idle", "walk_f": "walk", "walk_b": "walk_back", "guard": "GUARD_ThuThe", "guard_hit": "GUARD_TrungDon",
	"nhe": "HIT_Nhe", "nang": "HIT_Nang", "te": "TE_NgaNgua", "nam": "NAM_Dat", "vang": "VANG_RaXa", "dung": "DUNG_Day",
	"taunt": "WIN_HacLap", "jump": "jump", "dash_f": "dash_forward", "dash_b": "dash_back", "crouch": ["H_DaLonNguoc", 1],
}
