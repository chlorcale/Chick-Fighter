extends RefCounted

## Bộ chiêu Gà tre trắng – D:/GameArt/ga_tre_trang_fight_combo.aseprite (128×96, 204 frame, 28 tag) và
## ga_tre_trang_fight_movelist.md. Gà tre (bantam): body_scale 0,9 × scale 2, gốc chân (66, 92).
## Bản sắc: nhanh, khiển GIÓ – NƯỚC – đàn LÍNH GÀ CON. Passive Khiên Nước (engine): đỡ hao ít Block Gauge.
## Đạn tách khỏi hình: lưỡi gió (Phong Nhận), thủy cầu, chùm lông, trứng pháo, đội gà con (vẽ bằng ProjView).
## Hộp va chạm đo bằng tools/art/kit_boxes.py --scale=1.8 + cắt frame xem trực tiếp. Định dạng: kits/README.md.

enum Level { MID, HIGH, LOW }

## Lính gà con (mũ trắng, giáo tăm) cắt từ frame cuối SP_GoiLinh (frame 135, con lính đứng riêng) – đạn "chick" vẽ lại
## đúng con lính của art thay vì hình tròn vẽ bằng code. Art quay trái → lật.
const SOLDIER: Dictionary = {"frame": 135, "rect": Rect2(0, 62, 38, 30), "flip": true}

const DEF: Dictionary = {
	"sheet_path": "res://game/art/fighters/tre_trang_sheet.png", "mask_path": "res://game/art/fighters/tre_trang_mask.png",
	"meta": "res://game/art/fighters/tre_trang.json", "foot": Vector2(66, 92), "scale": 2.0, "body_scale": 0.9,
	"hurt_stand": Rect2(-44, -104, 82, 104), "hurt_crouch": Rect2(-46, -72, 88, 72), "hurt_air": Rect2(-42, -100, 80, 88),
	"push_half": 28.0, "can_jump": true, "can_crouch": true, "can_dash": true, "air_jumps": 0,
	"te_ticks": 28, "wake_ticks": 40, "wake_invuln": 30, "wake_armor": 0,
	"vang_fly_last": 6, "vang_land": [7, 11], "vang_land_ticks": 26,
	"taunt": &"xoe_duoi", "portrait": Rect2(64, 34, 26, 26), "heavy_k": &"phong_nhan",
	"helmet": {"tag": "L_ChuongGio", "active": [1, 2], "dmg": 9, "kb": 70.0, "box": Rect2(20, -90, 84, 64), "speed": 6.5},
	"aura_color": Color(0.7, 0.9, 1.0),
	"ai_roles": {"jab": [InputBits.LIGHT, ""], "mid": [InputBits.HEAVY, ""], "heavy": [InputBits.SPECIAL, ""],
		"low": [InputBits.LIGHT, "down"], "sweep": [InputBits.HEAVY, "down"], "anti_air": [InputBits.SPECIAL, "down"],
		"rush": [InputBits.ACTION_H, "fwd"], "projectile": [InputBits.ACTION_H, ""],
		"super": [InputBits.ACTION_H, "fwd"]},
	"ai_moves": {"jab": &"chuong_gio", "mid": &"phong_nhan", "heavy": &"cuong_phong", "low": &"dap_nuoc",
		"sweep": &"quet_gio", "anti_air": &"thuy_tru", "rush": &"luot_song", "projectile": &"thuy_cau",
		"super": &"dai_quan"},
	"ai_routes": [
		[["jab", "jab", "mid", "heavy"], 0, 2], [["jab", "mid", "heavy"], 0, 1], [["jab", "mid", "rush"], 1, 2],
		[["jab", "mid", "super"], 2, 2], [["mid", "heavy"], 0, 1], [["low", "anti_air"], 0, 2],
		[["low", "jab", "mid"], 0, 2], [["mid", "rush"], 1, 1], [["jab", "jab"], 0, 1], [["low", "sweep"], 0, 2],
		[["anti_air", "super"], 2, 3], [["jab", "jab", "jab", "mid"], 0, 2, "dao"],
	],
}

const TABLE: Dictionary = {
	# ---------------------------------------------------------------- đòn thường
	# Chưởng Gió: đẩy cánh như chưởng, vòng khí nổ trước ngực (f2–f3). Ra rất nhanh.
	&"chuong_gio": {"name": "Chưởng Gió", "tag": "L_ChuongGio", "cat": "L", "chain_next": &"dap_nuoc",
		"hits": [{"frames": [1, 2], "dmg": 5, "react": &"nhe", "level": Level.MID, "kb": 8.0, "hitstop": 4,
			"box": Rect2(26, -86, 78, 66)}],
		"cancel": ["L", "M", "SP", "SUPER"]},
	# Đạp Nước: đạp sát đất, tóe cột nước vào ống chân – đòn thấp (J lần hai trong chuỗi, hoặc ↓+J).
	&"dap_nuoc": {"name": "Đạp Nước", "tag": "L_DapNuoc", "cat": "L",
		"hits": [{"frames": [1, 2], "dmg": 5, "react": &"nhe", "level": Level.LOW, "kb": 10.0, "hitstop": 4,
			"box": Rect2(28, -52, 72, 52)}],
		"cancel": ["L", "M", "H", "SP", "SUPER"]},
	# Phong Nhận: chém bổ hai cánh (f3–f4) rồi lưỡi gió rời khung bay thẳng (~280 px).
	&"phong_nhan": {"name": "Phong Nhận", "tag": "M_PhongNhan", "cat": "M",
		"proj": [{"frame": 4, "kind": "wind_blade", "draw": "wind", "solo": false, "offset": Vector2(104, -62),
			"vel": Vector2(7, 0), "life": 40, "hits": 1, "half": Vector2(22, 44), "dmg": 4, "react": "nhe", "kb": 14.0,
			"hitstop": 3, "sfx": "dash", "pitch": 1.8}],
		"hits": [{"frames": [2, 3], "dmg": 6, "react": &"nang", "level": Level.MID, "kb": 16.0, "hitstop": 6,
			"box": Rect2(30, -116, 66, 104)}],
		"cancel": ["H", "SP", "SUPER"]},
	# Trứng Thẳng: ném trứng như bóng chày, vỡ tóe lòng đỏ ở mép khung (f4–f5).
	&"trung_thang": {"name": "Trứng Thẳng", "tag": "M_TrungThang", "cat": "M",
		"hits": [{"frames": [3, 4], "dmg": 8, "react": &"nang", "level": Level.MID, "kb": 20.0, "hitstop": 6,
			"box": Rect2(40, -96, 72, 64)}],
		"cancel": ["H", "SP", "SUPER"]},
	# Quét Gió: cúi thấp vỗ sập hai cánh, gió quét chân – đòn thấp đánh ngã.
	&"quet_gio": {"name": "Quét Gió", "tag": "H_CuongPhong", "cat": "M", "crouch": true, "squash": 0.8,
		"hits": [{"frames": [2, 3], "dmg": 7, "react": &"te", "level": Level.LOW, "kb": 30.0, "hitstop": 6,
			"box": Rect2(24, -46, 96, 46)}],
		"cancel": []},
	# Cuồng Phong Song Dực: vỗ sập hai cánh, cuồng phong thổi ngã và đẩy văng xa (f3–f5).
	&"cuong_phong": {"name": "Cuồng Phong Song Dực", "tag": "H_CuongPhong", "cat": "H",
		"hits": [{"frames": [2, 3, 4], "dmg": 13, "react": &"te", "level": Level.MID, "kb": 160.0, "hitstop": 9,
			"box": Rect2(26, -106, 94, 100)}],
		"cancel": []},
	# Thủy Trụ: đập cánh gọi cột nước phun thẳng lên trước mặt (x≈70, cao hết khung) – hất tung, chống nhảy.
	&"thuy_tru": {"name": "Thủy Trụ", "tag": "H_ThuyTru", "cat": "H",
		"hits": [{"frames": [3, 4, 5], "dmg": 12, "react": &"vang", "level": Level.MID, "kb": 50.0, "hitstop": 8,
			"launch": 660.0, "box": Rect2(34, -165, 72, 165)}],
		"cancel": ["JUMP", "SP", "SUPER"]},
	&"air_j": {"name": "Chưởng Gió trên không", "tag": "L_ChuongGio", "cat": "L", "air": true,
		"hits": [{"frames": [1, 2], "dmg": 5, "react": &"nhe", "level": Level.HIGH, "kb": 16.0, "hitstop": 4,
			"box": Rect2(14, -96, 90, 84)}],
		"cancel": []},
	&"air_k": {"name": "Phong Nhận trên không", "tag": "M_PhongNhan", "cat": "M", "air": true,
		"hits": [{"frames": [2, 3], "dmg": 7, "react": &"nang", "level": Level.HIGH, "kb": 40.0, "hitstop": 6,
			"box": Rect2(10, -116, 96, 110)}],
		"cancel": []},
	&"air_l": {"name": "Cuồng Phong trên không", "tag": "H_CuongPhong", "cat": "H", "air": true,
		"hits": [{"frames": [2, 3, 4], "dmg": 10, "react": &"te", "level": Level.HIGH, "kb": 80.0, "hitstop": 8,
			"box": Rect2(14, -106, 108, 104)}],
		"cancel": []},
	# ---------------------------------------------------------------- đặc biệt
	# Thủy Cầu: tụ cầu nước trên đầu rồi ném thẳng (đạn nước, f6).
	&"thuy_cau": {"name": "Thủy Cầu", "tag": "SP_ThuyCau", "cat": "SP", "no_aura": true,
		"proj": [{"frame": 5, "kind": "water", "draw": "water", "offset": Vector2(86, -68), "vel": Vector2(7, 0),
			"life": 110, "hits": 1, "half": Vector2(20, 20), "dmg": 11, "react": "nang", "kb": 50.0, "hitstop": 7,
			"sfx": "dash", "pitch": 0.8}],
		"hits": [], "cancel": []},
	# Phi Lông Trắng: cánh quét vòng cung qua đầu (chống nhảy, f3) rồi phóng chùm 3 lông như phi đao (f5).
	&"phi_long_trang": {"name": "Phi Lông Trắng", "tag": "SP_PhiLongTrang", "cat": "SP",
		"proj": [{"frame": 4, "kind": "feather", "draw": "feather", "offset": Vector2(92, -58), "vel": Vector2(9, 0),
			"life": 60, "hits": 3, "every": 4, "half": Vector2(30, 24), "dmg": 2, "react": "nhe", "kb": 4.0,
			"hitstop": 2, "last": {"react": &"nang", "kb": 24.0, "hitstop": 4}}],
		"hits": [{"frames": [2], "dmg": 7, "react": &"vang", "level": Level.MID, "kb": 50.0, "hitstop": 7,
			"launch": 560.0, "box": Rect2(-20, -160, 112, 104)}],
		"cancel": []},
	# Trứng Pháo Kích: bắn 3 trứng lên trời; trứng rơi sát trước mặt (f7–f9) và 3 trứng rơi xa ~150/210/270 px.
	&"trung_phao_kich": {"name": "Trứng Pháo Kích", "tag": "SP_TrungPhaoKich", "cat": "SP", "no_aura": true,
		"proj": [
			{"frame": 5, "kind": "egg_rain", "draw": "egg", "offset": Vector2(60, -200), "vel": Vector2(2.5, 0),
				"gravity": 0.3, "life": 80, "hits": 1, "half": Vector2(12, 14), "dmg": 4, "react": "nhe", "kb": 10.0,
				"hitstop": 3, "burst": {"radius": 36.0, "dmg": 4, "react": "nhe", "kb": 10.0, "hitstop": 3}},
			{"frame": 6, "kind": "egg_rain", "draw": "egg", "solo": false, "offset": Vector2(60, -210),
				"vel": Vector2(4, 0), "gravity": 0.3, "life": 80, "hits": 1, "half": Vector2(12, 14), "dmg": 4,
				"react": "nhe", "kb": 10.0, "hitstop": 3, "burst": {"radius": 36.0, "dmg": 4, "react": "nhe", "kb": 10.0,
				"hitstop": 3}},
			{"frame": 7, "kind": "egg_rain", "draw": "egg", "solo": false, "offset": Vector2(60, -220),
				"vel": Vector2(5.5, 0), "gravity": 0.3, "life": 80, "hits": 1, "half": Vector2(12, 14), "dmg": 5,
				"react": "nang", "kb": 30.0, "hitstop": 4, "burst": {"radius": 36.0, "dmg": 5, "react": "nang",
				"kb": 30.0, "hitstop": 4}},
		],
		"hits": [{"frames": [6, 7, 8], "dmg": 5, "react": &"nang", "level": Level.MID, "kb": 20.0, "hitstop": 5,
			"box": Rect2(30, -60, 92, 60)}],
		"cancel": []},
	# Lướt Sóng (1 vạch): cưỡi sóng lao tới ~85 px, giáp 1 đòn (xuyên đòn), va chạm liên tục; f8 sóng đổ.
	&"luot_song": {"name": "Lướt Sóng", "tag": "SP_LuotSong", "cat": "SP", "cost": 1, "freeze_text": "LƯỚT SÓNG!",
		"slide": [[1, 6, 3.0]], "armor": [1, 6], "armor_hits": 1,
		"hits": [
			{"frames": [2], "dmg": 2, "react": &"nhe", "level": Level.MID, "kb": 2.0, "hitstop": 2, "box": Rect2(0, -100, 96, 100)},
			{"frames": [3], "dmg": 2, "react": &"nhe", "level": Level.MID, "kb": 2.0, "hitstop": 2, "box": Rect2(0, -100, 96, 100)},
			{"frames": [4], "dmg": 2, "react": &"nhe", "level": Level.MID, "kb": 2.0, "hitstop": 2, "box": Rect2(0, -100, 96, 100)},
			{"frames": [5], "dmg": 2, "react": &"nhe", "level": Level.MID, "kb": 2.0, "hitstop": 2, "box": Rect2(0, -100, 96, 100)},
			{"frames": [6, 7], "dmg": 5, "react": &"nang", "level": Level.MID, "kb": 50.0, "hitstop": 6,
				"box": Rect2(0, -100, 100, 100)},
		],
		"cancel": []},
	# Gọi Lính Gà Con: hô xung phong, gà con đâm giáo tăm (f8–f9) rồi cả đội chạy tiếp dọc mặt đất (đạn, 3 nhịp).
	&"goi_linh": {"name": "Gọi Lính Gà Con", "tag": "SP_GoiLinh", "cat": "SP",
		"proj": [{"frame": 8, "kind": "chick", "draw": "chick", "cut": SOLDIER, "offset": Vector2(100, -14), "vel": Vector2(3.5, 0),
			"life": 90, "hits": 3, "every": 8, "half": Vector2(36, 18), "dmg": 3, "react": "nhe", "kb": 6.0,
			"hitstop": 2, "last": {"react": &"nang", "kb": 30.0, "hitstop": 4}, "sfx": "jump", "pitch": 1.6}],
		"hits": [{"frames": [7, 8], "dmg": 4, "react": &"nhe", "level": Level.MID, "kb": 6.0, "hitstop": 4,
			"box": Rect2(36, -60, 76, 60)}],
		"cancel": ["H"]},
	# ---------------------------------------------------------------- siêu chiêu
	# Đại Quân Xung Trận: hai hàng gà con ào lên giẫm (f4–f8), đồng loạt ném trứng nổ (f11–f13), đội lính chạy tiếp.
	&"dai_quan": {"name": "Đại Quân Xung Trận", "tag": "SUP_DaiQuanXungTran", "cat": "SUPER", "cost": 2,
		"freeze_text": "ĐẠI QUÂN XUNG TRẬN!", "invuln": [0, 2],
		"proj": [{"frame": 8, "kind": "chick_army", "draw": "chick", "cut": SOLDIER, "solo": false, "offset": Vector2(110, -14),
			"vel": Vector2(4.5, 0), "life": 80, "hits": 3, "every": 8, "half": Vector2(40, 18), "dmg": 2, "react": "nhe",
			"kb": 4.0, "hitstop": 2, "count": 2, "spread_x": 46.0, "sfx": "jump", "pitch": 1.6}],
		"hits": [
			{"frames": [3, 4], "dmg": 3, "react": &"nang", "level": Level.MID, "kb": 4.0, "hitstop": 3,
				"box": Rect2(-20, -56, 132, 56)},
			{"frames": [5, 6], "dmg": 3, "react": &"nang", "level": Level.MID, "kb": 4.0, "hitstop": 3,
				"box": Rect2(-20, -56, 132, 56)},
			{"frames": [7, 8], "dmg": 3, "react": &"nang", "level": Level.MID, "kb": 4.0, "hitstop": 3,
				"box": Rect2(-20, -56, 132, 56)},
			{"frames": [10], "dmg": 4, "react": &"nang", "level": Level.MID, "kb": 4.0, "hitstop": 4,
				"box": Rect2(30, -130, 86, 130)},
			{"frames": [11], "dmg": 4, "react": &"nang", "level": Level.MID, "kb": 4.0, "hitstop": 4,
				"box": Rect2(30, -130, 86, 130)},
			{"frames": [12], "dmg": 8, "react": &"vang", "level": Level.MID, "kb": 150.0, "hitstop": 14, "launch": 680.0,
				"box": Rect2(30, -130, 86, 130)},
		],
		"cancel": []},
	# Sóng Thần Phong Bạo (không đỡ được): vòi rồng hút đối thủ vào (f2–f5), sóng thần cuốn qua cả sân (f6–f9).
	&"song_than": {"name": "Sóng Thần Phong Bạo", "tag": "SUP_SongThanPhongBao", "cat": "SUPER", "cost": 2,
		"unblockable": true, "freeze_text": "SÓNG THẦN PHONG BẠO!", "invuln": [0, 5], "pull": [1, 4],
		"beam": {"frames": [5, 8], "y": -48.0, "x0": 96.0, "color": Color(0.3, 0.6, 1.0), "width": 34.0},
		"hits": [
			{"frames": [2], "dmg": 2, "react": &"nang", "level": Level.MID, "kb": 0.0, "hitstop": 2,
				"box": Rect2(-130, -170, 260, 170), "pull_in": true},
			{"frames": [3], "dmg": 2, "react": &"nang", "level": Level.MID, "kb": 0.0, "hitstop": 2,
				"box": Rect2(-130, -170, 260, 170), "pull_in": true},
			{"frames": [5], "dmg": 6, "react": &"nang", "level": Level.MID, "kb": 10.0, "hitstop": 4,
				"box": Rect2(-4, -150, 1100, 150)},
			{"frames": [6], "dmg": 6, "react": &"nang", "level": Level.MID, "kb": 10.0, "hitstop": 4,
				"box": Rect2(-4, -150, 1100, 150)},
			{"frames": [7], "dmg": 6, "react": &"nang", "level": Level.MID, "kb": 10.0, "hitstop": 4,
				"box": Rect2(-4, -150, 1100, 150)},
			{"frames": [8], "dmg": 9, "react": &"te", "level": Level.MID, "kb": 240.0, "hitstop": 14,
				"box": Rect2(-4, -150, 1100, 150)},
		],
		"cancel": []},
	# ---------------------------------------------------------------- khiêu khích
	&"xoe_duoi": {"name": "Xoè Đuôi", "tag": "TAUNT_XoeDuoi", "cat": "TAUNT", "gain_frame": 3, "gain_ratio": 0.15,
		"taunt_text": "XOÈ ĐUÔI!", "hits": [], "cancel": []},
}

const COMMANDS: Dictionary = {
	"S": [
		{"motion": [[2, 1], [3, 6], [2, 1], [3, 6]], "window": 40, "move": &"dai_quan"},
		{"motion": [[2, 3], [1, 4], [2, 3], [1, 4]], "window": 40, "move": &"song_than"},
		{"motion": [[6], [2, 1], [3]], "move": &"phi_long_trang"},
		{"motion": [[2, 1], [3, 6]], "move": &"thuy_cau"},
		{"motion": [[2, 3], [1, 4]], "move": &"trung_phao_kich"},
		{"motion": [[2, 1, 3], [5, 4, 6], [2, 1, 3]], "move": &"goi_linh"},
		{"dir": "fwd", "bars": 2, "move": &"dai_quan"},
		{"dir": "fwd", "move": &"luot_song"},
		{"dir": "back", "move": &"trung_phao_kich"},
		{"dir": "down", "move": &"goi_linh"},
		{"move": &"thuy_cau"},
	],
	"H": [{"air": true, "move": &"air_l"}, {"dir": "down", "move": &"thuy_tru"}, {"move": &"cuong_phong"}],
	"M": [{"air": true, "move": &"air_k"}, {"dir": "down", "move": &"quet_gio"}, {"dir": "fwd", "move": &"trung_thang"},
		{"move": &"phong_nhan"}],
	"L": [{"air": true, "move": &"air_j"}, {"dir": "down", "move": &"dap_nuoc"}, {"move": &"chuong_gio"}],
}

const MOVE_LIST: Array = [
	["Chưởng Gió → Đạp Nước", "J, J"], ["Đạp Nước (đòn thấp)", "↓ + J"],
	["Phong Nhận (chém + lưỡi gió bay)", "K"], ["Trứng Thẳng", "→ + K"], ["Quét Gió (thấp, đánh ngã)", "↓ + K"],
	["Cuồng Phong Song Dực (thổi ngã, đẩy xa)", "L"], ["Thủy Trụ (cột nước hất tung, chống nhảy)", "↓ + L"],
	["Đòn trên không", "J / K / L khi nhảy"],
	["Thủy Cầu (cầu nước)", "H   hoặc  ↓ ↘ → + H"],
	["Phi Lông Trắng (chém chống nhảy + 3 lông)", "→ ↓ ↘ + H"],
	["Trứng Pháo Kích (trứng rơi gần + xa)", "← + H   hoặc  ↓ ↙ ← + H"],
	["Gọi Lính Gà Con (đội lính chạy tới)", "↓ + H   hoặc  ↓ ↓ + H"],
	["Lướt Sóng – 1 vạch (lao tới, giáp 1 đòn)", "→ + H"],
	["ĐẠI QUÂN XUNG TRẬN – 2 vạch", "↓ ↘ → ↓ ↘ → + H   hoặc  → + H (đủ 2 vạch)"],
	["SÓNG THẦN PHONG BẠO – 2 vạch, không đỡ được", "↓ ↙ ← ↓ ↙ ← + H"],
	["Xoè Đuôi (+15% thanh nộ)", "H + L cùng lúc"],
	["Khiên Nước (cúi + lùi: đỡ đòn thấp)", "giữ lùi (ngược hướng đối thủ)"],
	["Lướt", "bấm đúp ← hoặc →"],
]

const COMBOS: String = "Combo: J J ↓L nhảy J · →K ↓H L · K →↓↘H · J K →H(1 vạch) · J K ↓↘→↓↘→H · ↓L ↓↙←↓↙←H"

const ANIMS: Dictionary = {
	"idle": "idle", "walk_f": "walk", "walk_b": "walk_back", "guard": "GUARD_KhienNuoc", "guard_hit": "GUARD_TrungDon",
	"nhe": "HIT_Nhe", "nang": "HIT_Nang", "te": "TE_NgaNgua", "nam": "NAM_Dat", "vang": "VANG_RaXa", "dung": "DUNG_Day",
	"taunt": "TAUNT_XoeDuoi", "jump": "jump", "dash_f": "dash_forward", "crouch": ["jump", 0],
}
