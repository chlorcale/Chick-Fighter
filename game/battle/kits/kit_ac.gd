extends RefCounted

## Bộ chiêu Gà ác cao bồi – tay súng miền Tây. Art: D:/GameArt/ga_ac_fight_combo.aseprite (ô 160×96, 408 frame, 27 tag)
## và ga_ac_fight_movelist.md. Lối đánh: roi da tầm xa để nối combo, súng là đạn nhanh sát thương thấp (mỗi loại chỉ một
## loạt trên sân – "solo"), thòng lọng kéo đối thủ về, thuốc nổ ném vòng cung, đạn tím xuyên nhiều nhịp; siêu chiêu
## Ngưng Đọng Thời Gian (nhịp "stop" đứng hình rồi 6 viên đạn lao ra) và Mắt Tử Thần (không đỡ được). Nền hiệu ứng
## của hai siêu chiêu này vẽ toàn màn hình (screen_fx) – lớp nền trong ô sheet đã xoá bằng tools/art/strip_cell_fx.py.
## Hộp va chạm đo bằng tools/art/kit_boxes.py (gốc chân (71, 94), ×2) + dò điểm loé nòng súng trong sheet; đạn sinh ở
## giữa vệt đạn vẽ sẵn trong frame bắn để nối liền hình. Chỉ số frame 0-based trong tag. Định dạng: kits/README.md.

enum Level { MID, HIGH, LOW }

const DEF: Dictionary = {
	"sheet_path": "res://game/art/fighters/ac_sheet.png", "mask_path": "res://game/art/fighters/ac_mask.png",
	"meta": "res://game/art/fighters/ac.json", "foot": Vector2(71, 94), "scale": 2.0, "body_scale": 1.0,
	"x_comp": 10.0,
	"hurt_stand": Rect2(-44, -116, 88, 116), "hurt_crouch": Rect2(-46, -80, 92, 80), "hurt_air": Rect2(-40, -108, 80, 96),
	"push_half": 32.0, "can_jump": true, "can_crouch": true, "can_dash": true,
	"te_ticks": 49, "wake_ticks": 83, "wake_invuln": 66, "wake_armor": 0,
	"vang_fly_last": 7, "vang_land": [8, 9], "vang_land_ticks": 12,
	"taunt": &"nghieng_mu", "taunts": {"L": &"xoay_sung", "H": &"nghieng_mu"},
	"portrait": Rect2(68, 32, 30, 30), "heavy_k": &"", "tut_combo": "J → K (roi rồi ba phát súng)",
	"aura_color": Color(0.72, 0.45, 1.0),
	"ai_roles": {"jab": [InputBits.LIGHT, ""], "mid": [InputBits.HEAVY, ""], "heavy": [InputBits.SPECIAL, ""],
		"low": [InputBits.LIGHT, "down"], "sweep": [InputBits.HEAVY, "down"], "anti_air": [InputBits.SPECIAL, "down"],
		"rush": [InputBits.ACTION_H, ""], "projectile": [InputBits.SPECIAL, "fwd"],
		"super": [InputBits.ACTION_H, "fwd"]},
	"ai_moves": {"jab": &"quat_roi", "mid": &"ba_phat", "heavy": &"da_cua_thep", "low": &"roi_thap",
		"sweep": &"roi_quet_chan", "anti_air": &"cua_thep_hat", "rush": &"thong_long", "projectile": &"song_sung",
		"super": &"ngung_dong"},
	"ai_routes": [
		[["jab", "heavy"], 0, 1], [["jab", "mid"], 0, 1], [["jab", "sweep"], 0, 2], [["low", "sweep"], 0, 2],
		[["low", "jab", "heavy"], 0, 2], [["jab", "rush"], 0, 2], [["jab", "super"], 2, 2],
		[["jab", "heavy", "super"], 2, 3], [["low", "jab", "mid"], 0, 3],
	],
}

const TABLE: Dictionary = {
	# ---- L (J): roi da, rút súng
	&"quat_roi": {"name": "Quất Roi", "tag": "L_QuatRoi", "cat": "L",
		"hits": [{"frames": [5, 6], "dmg": 5, "react": &"nhe", "level": Level.MID, "kb": 10.0, "hitstop": 5,
			"box": Rect2(40, -84, 100, 84)}],
		"cancel": ["L", "M", "H", "SP", "SUPER"]},
	&"roi_thap": {"name": "Roi Thấp", "tag": "L_QuatRoi", "cat": "L", "crouch": true, "squash": 0.8,
		"hits": [{"frames": [5, 6], "dmg": 4, "react": &"nhe", "level": Level.LOW, "kb": 10.0, "hitstop": 4,
			"box": Rect2(40, -52, 96, 52)}],
		"cancel": ["L", "M"]},
	&"rut_sung": {"name": "Rút Súng Nhanh", "tag": "L_RutSungNhanh", "cat": "L", "no_aura": true,
		"proj": [{"frame": 3, "kind": "rut_sung", "draw": "bullet", "offset": Vector2(100, -64), "vel": Vector2(20, 0),
			"life": 26, "half": Vector2(16, 8), "dmg": 5, "react": "nhe", "kb": 12.0, "hitstop": 4, "sfx": "block", "pitch": 1.8}],
		"hits": [], "cancel": []},
	# ---- M (K): ba phát liên hoàn, roi quét chân
	&"ba_phat": {"name": "Ba Phát Liên Hoàn", "tag": "M_BaPhatLienHoan", "cat": "M", "no_aura": true,
		"proj": [
			{"frame": 3, "kind": "ba_phat", "draw": "bullet", "offset": Vector2(96, -58), "vel": Vector2(16, 0), "life": 34,
				"half": Vector2(16, 8), "dmg": 3, "react": "nhe", "kb": 6.0, "hitstop": 3, "sfx": "block", "pitch": 1.7},
			{"frame": 5, "kind": "ba_phat", "draw": "bullet", "offset": Vector2(96, -59), "vel": Vector2(16, 0), "life": 34,
				"half": Vector2(16, 8), "dmg": 3, "react": "nhe", "kb": 6.0, "hitstop": 3, "sfx": "block", "pitch": 1.7},
			{"frame": 7, "kind": "ba_phat", "draw": "bullet", "offset": Vector2(96, -60), "vel": Vector2(16, 0), "life": 34,
				"half": Vector2(16, 8), "dmg": 3, "react": "nang", "kb": 30.0, "hitstop": 5, "sfx": "block", "pitch": 1.5},
		],
		"hits": [], "cancel": []},
	&"roi_quet_chan": {"name": "Roi Quét Chân", "tag": "M_RoiQuetChan", "cat": "M", "crouch": true,
		"hits": [{"frames": [4, 5], "dmg": 7, "react": &"te", "level": Level.LOW, "kb": 30.0, "hitstop": 6,
			"box": Rect2(30, -38, 102, 38)}],
		"cancel": []},
	# ---- H (L): đá cựa thép, song súng
	&"da_cua_thep": {"name": "Đá Cựa Thép", "tag": "H_DaCuaThep", "cat": "H", "slide": [[3, 5, 1.5]],
		"hits": [{"frames": [4, 5], "dmg": 12, "react": &"nang", "level": Level.MID, "kb": 60.0, "hitstop": 8,
			"box": Rect2(12, -118, 80, 80)}],
		"cancel": ["SP", "SUPER"]},
	&"cua_thep_hat": {"name": "Cựa Thép Hất", "tag": "H_DaCuaThep", "cat": "H",
		"hits": [{"frames": [4, 5], "dmg": 11, "react": &"vang", "level": Level.MID, "kb": 40.0, "hitstop": 8,
			"launch": 600.0, "box": Rect2(-12, -160, 96, 130)}],
		"cancel": ["JUMP", "SP"]},
	&"song_sung": {"name": "Song Súng", "tag": "H_SongSung", "cat": "H", "no_aura": true,
		"proj": [
			{"frame": 4, "kind": "song_sung", "draw": "bullet", "offset": Vector2(104, -59), "vel": Vector2(18, 0.6), "life": 32,
				"half": Vector2(16, 8), "dmg": 2, "react": "nhe", "kb": 4.0, "hitstop": 2, "sfx": "block", "pitch": 1.8},
			{"frame": 6, "kind": "song_sung", "draw": "bullet", "offset": Vector2(110, -80), "vel": Vector2(18, -0.8), "life": 32,
				"half": Vector2(16, 8), "dmg": 2, "react": "nhe", "kb": 4.0, "hitstop": 2, "sfx": "block", "pitch": 1.6},
			{"frame": 8, "kind": "song_sung", "draw": "bullet", "offset": Vector2(104, -69), "vel": Vector2(18, 0.3), "life": 32,
				"half": Vector2(16, 8), "dmg": 2, "react": "nhe", "kb": 4.0, "hitstop": 2, "sfx": "block", "pitch": 1.8},
			{"frame": 10, "kind": "song_sung", "draw": "bullet", "offset": Vector2(110, -88), "vel": Vector2(18, -1.2), "life": 32,
				"half": Vector2(16, 8), "dmg": 2, "react": "nhe", "kb": 4.0, "hitstop": 2, "sfx": "block", "pitch": 1.6},
			{"frame": 12, "kind": "song_sung", "draw": "bullet", "offset": Vector2(104, -53), "vel": Vector2(18, 0.8), "life": 32,
				"half": Vector2(16, 8), "dmg": 2, "react": "nhe", "kb": 4.0, "hitstop": 2, "sfx": "block", "pitch": 1.8},
			{"frame": 14, "kind": "song_sung", "draw": "bullet", "offset": Vector2(110, -69), "vel": Vector2(18, 0), "life": 32,
				"half": Vector2(16, 8), "dmg": 3, "react": "nang", "kb": 40.0, "hitstop": 5, "sfx": "block", "pitch": 1.5},
		],
		"hits": [], "cancel": []},
	# ---- trên không
	&"air_j": {"name": "Quất Roi trên không", "tag": "L_QuatRoi", "cat": "L", "air": true,
		"hits": [{"frames": [5, 6], "dmg": 5, "react": &"nhe", "level": Level.HIGH, "kb": 14.0, "hitstop": 4,
			"box": Rect2(36, -84, 100, 96)}],
		"cancel": []},
	&"air_k": {"name": "Bắn Chúc Xuống", "tag": "L_RutSungNhanh", "cat": "M", "air": true, "no_aura": true,
		"proj": [{"frame": 3, "kind": "rut_sung", "draw": "bullet", "offset": Vector2(70, -60), "vel": Vector2(15, 6),
			"gravity": 0.0, "life": 40, "half": Vector2(14, 10), "dmg": 5, "react": "nang", "kb": 20.0, "hitstop": 4,
			"sfx": "block", "pitch": 1.8}],
		"hits": [], "cancel": []},
	&"air_l": {"name": "Đá Cựa Thép trên không", "tag": "H_DaCuaThep", "cat": "H", "air": true,
		"hits": [{"frames": [4, 5], "dmg": 9, "react": &"te", "level": Level.HIGH, "kb": 60.0, "hitstop": 8,
			"box": Rect2(8, -112, 86, 112)}],
		"cancel": []},
	# ---- S (H) – đặc biệt
	&"thong_long": {"name": "Thòng Lọng", "tag": "SP_ThongLong", "cat": "SP",
		"proj": [{"frame": 11, "kind": "lasso", "draw": "lasso", "offset": Vector2(68, -84), "vel": Vector2(12, 0.6),
			"life": 16, "hits": 1, "half": Vector2(26, 30), "dmg": 7, "react": "te", "kb": 160.0, "hitstop": 8,
			"pull_in": true, "sfx": "gust", "pitch": 1.3}],
		"hits": [], "cancel": []},
	&"thuoc_no": {"name": "Thuốc Nổ", "tag": "SP_ThuocNo", "cat": "SP",
		"proj": [{"frame": 8, "kind": "dynamite", "draw": "dynamite", "offset": Vector2(56, -72), "vel": Vector2(2.9, -8.5),
			"gravity": 1.42, "life": 60, "half": Vector2(12, 10), "dmg": 10, "react": "te", "kb": 70.0, "hitstop": 8,
			"sfx": "whiff", "pitch": 0.8,
			"burst": {"radius": 64.0, "dmg": 10, "react": "te", "kb": 80.0, "hitstop": 10}}],
		"hits": [], "cancel": []},
	&"dan_tim": {"name": "Đạn Tím Xuyên Thấu", "tag": "SP_DanTimXuyen", "cat": "SP", "cost": 1,
		"freeze_text": "ĐẠN TÍM XUYÊN!",
		"proj": [{"frame": 8, "kind": "dan_tim", "draw": "bullet", "offset": Vector2(90, -74), "vel": Vector2(20, -0.8),
			"life": 34, "hits": 3, "every": 3, "half": Vector2(30, 12), "dmg": 4, "react": "nhe", "kb": 8.0, "hitstop": 3,
			"sfx": "hit_special", "pitch": 1.4, "last": {"dmg": 5, "react": &"nang", "kb": 60.0, "hitstop": 6}}],
		"hits": [], "cancel": []},
	# ---- siêu chiêu (2 vạch)
	&"ngung_dong": {"name": "Ngưng Đọng Thời Gian", "tag": "SUP_NgungDongThoiGian", "cat": "SUPER", "cost": 2,
		"freeze_text": "NGƯNG ĐỌNG THỜI GIAN!", "screen_fx": {"frames": [4, 29], "kind": "time_stop"},
		"hits": [{"frames": [4], "dmg": 2, "react": &"nhe", "level": Level.MID, "kb": 0.0, "hitstop": 6, "stop": 120,
			"box": Rect2(0, -240, 640, 240)}],
		"proj": [
			{"frame": 30, "kind": "dong_ho", "draw": "bullet", "offset": Vector2(120, -56), "vel": Vector2(22, 0), "life": 32,
				"count": 5, "spread_y": 14.0, "half": Vector2(16, 8), "dmg": 4, "react": "nhe", "kb": 0.0, "hitstop": 2,
				"stop": 16, "sfx": "block", "pitch": 1.4},
			{"frame": 31, "kind": "dong_ho_cuoi", "draw": "bullet", "offset": Vector2(110, -64), "vel": Vector2(22, 0),
				"life": 34, "half": Vector2(18, 12), "dmg": 8, "react": "te", "kb": 140.0, "hitstop": 12,
				"sfx": "hit_special", "pitch": 1.2},
		],
		"cancel": []},
	&"mat_tu_than": {"name": "Mắt Tử Thần", "tag": "SUP_MatTuThan", "cat": "SUPER", "cost": 2, "unblockable": true,
		"freeze_text": "MẮT TỬ THẦN!", "screen_fx": {"frames": [3, 23], "kind": "dead_eye"},
		"hits": [
			{"frames": [12, 13], "dmg": 4, "react": &"nang", "level": Level.MID, "kb": 6.0, "hitstop": 3, "box": Rect2(40, -132, 560, 118)},
			{"frames": [14, 15], "dmg": 4, "react": &"nang", "level": Level.MID, "kb": 6.0, "hitstop": 3, "box": Rect2(40, -132, 560, 118)},
			{"frames": [16, 17], "dmg": 4, "react": &"nang", "level": Level.MID, "kb": 6.0, "hitstop": 3, "box": Rect2(40, -132, 560, 118)},
			{"frames": [18, 19], "dmg": 4, "react": &"nang", "level": Level.MID, "kb": 6.0, "hitstop": 3, "box": Rect2(40, -132, 560, 118)},
			{"frames": [20, 21], "dmg": 4, "react": &"nang", "level": Level.MID, "kb": 6.0, "hitstop": 3, "box": Rect2(40, -132, 560, 118)},
			{"frames": [22, 23], "dmg": 9, "react": &"vang", "level": Level.MID, "kb": 160.0, "hitstop": 14, "launch": 520.0,
				"box": Rect2(40, -132, 560, 118)},
		],
		"cancel": []},
	# ---- khiêu khích
	&"xoay_sung": {"name": "Xoay Súng", "tag": "TAUNT_XoaySung", "cat": "TAUNT", "gain_frame": 30, "gain_ratio": 0.3,
		"taunt_text": "XOAY SÚNG!", "hits": [], "cancel": []},
	&"nghieng_mu": {"name": "Nghiêng Mũ Chào", "tag": "TAUNT_NghiengMu", "cat": "TAUNT", "gain_frame": 6, "gain_ratio": 0.2,
		"taunt_text": "HOWDY!", "hits": [], "cancel": []},
}

const COMMANDS: Dictionary = {
	"S": [
		{"motion": [[2, 1], [3, 6], [2, 1], [3, 6]], "window": 40, "move": &"ngung_dong"},
		{"motion": [[2, 3], [1, 4], [2, 3], [1, 4]], "window": 40, "move": &"mat_tu_than"},
		{"motion": [[6], [2, 1], [3]], "move": &"dan_tim"},
		{"motion": [[2, 1], [3, 6]], "move": &"thuoc_no"},
		{"dir": "fwd", "bars": 2, "move": &"ngung_dong"},
		{"dir": "back", "bars": 2, "move": &"mat_tu_than"},
		{"dir": "down", "move": &"thuoc_no"},
		{"dir": "fwd", "move": &"dan_tim"},
		{"move": &"thong_long"},
	],
	"H": [{"air": true, "move": &"air_l"}, {"dir": "down", "move": &"cua_thep_hat"}, {"dir": "fwd", "move": &"song_sung"},
		{"move": &"da_cua_thep"}],
	"M": [{"air": true, "move": &"air_k"}, {"dir": "down", "move": &"roi_quet_chan"}, {"move": &"ba_phat"}],
	"L": [{"air": true, "move": &"air_j"}, {"dir": "down", "move": &"roi_thap"}, {"dir": "fwd", "move": &"rut_sung"},
		{"move": &"quat_roi"}],
}

const MOVE_LIST: Array = [
	["Quất Roi (tầm xa, nối combo)", "J"], ["Rút Súng Nhanh (1 viên)", "→ + J"], ["Roi Thấp (đòn thấp)", "↓ + J"],
	["Ba Phát Liên Hoàn (3 viên)", "K"], ["Roi Quét Chân (đòn thấp, đánh ngã)", "↓ + K"],
	["Đá Cựa Thép", "L"], ["Cựa Thép Hất (hất tung, chống nhảy)", "↓ + L"], ["Song Súng (6 viên quét)", "→ + L"],
	["Đòn trên không (K: bắn chúc xuống)", "J / K / L khi nhảy"],
	["Thòng Lọng (kéo đối thủ về, quật ngã)", "H"],
	["Thuốc Nổ (ném vòng cung, nổ)", "↓ + H   hoặc  ↓ ↘ → + H"],
	["Đạn Tím Xuyên Thấu – 1 vạch", "→ + H   hoặc  → ↓ ↘ + H"],
	["NGƯNG ĐỌNG THỜI GIAN – 2 vạch (đứng hình rồi 6 viên)", "↓ ↘ → ↓ ↘ → + H   hoặc  → + H (đủ 2 vạch)"],
	["MẮT TỬ THẦN – 2 vạch, không đỡ được", "↓ ↙ ← ↓ ↙ ← + H   hoặc  ← + H (đủ 2 vạch)"],
	["Xoay Súng (+30% thanh nộ)", "H + J cùng lúc"], ["Nghiêng Mũ Chào (+20% thanh nộ)", "H + L cùng lúc"],
	["Mỗi loại súng chỉ một loạt đạn trên sân", ""],
	["Đỡ (cúi + lùi: đỡ đòn thấp)", "giữ lùi (ngược hướng đối thủ)"],
	["Lướt", "bấm đúp → / ←"],
]

const COMBOS: String = "Combo: J L ↓↘→↓↘→H · J K · J ↓K · ↓J ↓K · J H (thòng lọng) · ↓L nhảy J · J ←H (2 vạch)"

const ANIMS: Dictionary = {
	"idle": "idle", "walk_f": "walk", "walk_b": "walk_back", "guard": "GUARD_VanhMu", "guard_hit": "GUARD_TrungDon",
	"nhe": "HIT_Nhe", "nang": "HIT_Nang", "te": "TE_NgaNgua", "nam": "NAM_Dat", "vang": "VANG_RaXa", "dung": "DUNG_Day",
	"taunt": "TAUNT_NghiengMu", "jump": "jump", "dash_f": "dash_forward", "crouch": ["M_RoiQuetChan", 2],
}
