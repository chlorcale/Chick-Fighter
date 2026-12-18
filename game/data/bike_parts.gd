extends RefCounted

## ĐỘ XE – tiệm "Sửa xe Bảy Đen" (chợ Bình Kê). Chủ dự án 2026-12-15: độ màu sơn, trái 63/54, bình bông mai, pô xăng
## lửa, bánh gai, móc pô, mua xe mới; độ xong xe đổi hình + chạy khác (nhanh hơn, bốc hơn, pô phun lửa…).
## Chỉ số gốc 100 = xe Dream zin của ông nội. Cộng dồn: mẫu xe + từng món đang gắn.
##   speed  tốc độ tối đa (bản đồ: × hệ số đi xe; trường đua: km/h tối đa)
##   accel  độ bốc (thời gian lên ga trên bản đồ; gia tốc ở trường đua)
##   grip   bám đường (ôm cua, đẩy ra lề ít hơn)
##   tough  lì đòn (máu ở trường đua – bị đấm/đạp mất ít hơn)
## Cờ: fire (pô phun lửa: bản đồ phụt lửa khi rồ ga, trường đua có "xả lửa" tăng tốc), loud (tiếng máy cao + to),
## offroad (bánh gai: chạy lấn ra lề đất ít bị chậm).
## PLACEHOLDER: mọi con số/giá – chủ dự án chỉnh.
## Dùng: const BikeParts := preload("res://game/data/bike_parts.gd")

## Mẫu xe bán ở tiệm (mua xe mới) – tên nhại xe có thật (chủ dự án 2026-12-15: "dùng các xe có thật nhưng thay tên
## một chút"). "art": bộ hình trong game/art/garage/bikes/ (tools/art/build_garage.py). Id giữ như cũ cho file lưu.
const MODELS: Dictionary = {
	&"dream": {"name": "Honha Đrim 100 của ông", "price": 0, "art": "drim",
		"stats": {"speed": 100, "accel": 100, "grip": 100, "tough": 100}, "paint": &"zin",
		"desc": "Xe số ông nội để lại: yếm kem, baga crôm. Máy lì, đề một phát nổ liền."},
	&"wave": {"name": "Honha Uây Anpha 110", "price": 12000000, "art": "uay",
		"stats": {"speed": 112, "accel": 110, "grip": 106, "tough": 96}, "paint": &"bac",
		"desc": "Xe số quốc dân dáng gọn, nhẹ, bốc. Dân chạy chợ chuộng."},
	&"contay": {"name": "Suzuka Sachia 150", "price": 38000000, "art": "sachia",
		"stats": {"speed": 136, "accel": 128, "grip": 114, "tough": 102}, "paint": &"xanh_gp",
		"desc": "Côn tay đầu nhọn đèn đôi, mâm đúc 6 cây. Vô số là vọt – dân chơi mê."},
	&"xh": {"name": "Honha XH 150i", "price": 75000000, "art": "xh",
		"stats": {"speed": 128, "accel": 124, "grip": 122, "tough": 112}, "paint": &"trang_ngoc",
		"desc": "Tay ga sang, sàn phẳng, mâm 16 in. Êm, đầm, ôm cua chắc."},
	&"moto": {"name": "Hạli 84", "price": 160000000, "art": "hali",
		"stats": {"speed": 152, "accel": 126, "grip": 118, "tough": 140}, "paint": &"den_nham",
		"desc": "Mô-tô cruiser máy V đôi, bình xăng hạt đậu, pô đôi crôm. Nổ máy là cả xóm ngoái lại."},
}
const MODEL_ORDER: Array[StringName] = [&"dream", &"wave", &"contay", &"xh", &"moto"]

## Các ô độ, theo thứ tự thẻ trong tiệm.
const SLOTS: Array[StringName] = [&"paint", &"decal", &"engine", &"carb", &"exhaust", &"tires", &"light"]
const SLOT_NAMES: Dictionary = {
	&"paint": "Sơn", &"decal": "Tem", &"engine": "Trái (nòng)", &"carb": "Bình xăng con", &"exhaust": "Pô",
	&"tires": "Vỏ xe", &"light": "Đèn",
}

## Món theo ô: id → {name, price, mod (cộng vào chỉ số), cờ, desc}. Món đầu mỗi ô là đồ zin (giá 0).
const PARTS: Dictionary = {
	&"paint": {
		&"zin": {"name": "Sơn zin", "price": 0, "desc": "Màu xuất xưởng của xe."},
		&"do_do": {"name": "Đỏ đô", "price": 250000, "color": Color(0.54, 0.14, 0.24)},
		&"den_nham": {"name": "Đen nhám", "price": 300000, "color": Color(0.17, 0.17, 0.2)},
		&"trang_ngoc": {"name": "Trắng ngọc trai", "price": 350000, "color": Color(0.95, 0.94, 0.9)},
		&"bac": {"name": "Bạc titan", "price": 300000, "color": Color(0.7, 0.72, 0.76)},
		&"xanh_gp": {"name": "Xanh GP", "price": 300000, "color": Color(0.12, 0.33, 0.78)},
		&"vang_chanh": {"name": "Vàng chanh", "price": 300000, "color": Color(0.94, 0.86, 0.16)},
		&"cam_lua": {"name": "Cam tia lửa", "price": 300000, "color": Color(0.96, 0.46, 0.1)},
		&"hong_sen": {"name": "Hồng cánh sen", "price": 300000, "color": Color(0.93, 0.36, 0.62)},
		&"xanh_reu": {"name": "Xanh rêu", "price": 250000, "color": Color(0.32, 0.42, 0.24)},
		&"tim_mong": {"name": "Tím mộng mơ", "price": 350000, "color": Color(0.52, 0.3, 0.78)},
	},
	&"decal": {
		&"zin": {"name": "Không dán tem", "price": 0},
		&"soc_dua": {"name": "Sọc đua đôi", "price": 300000, "desc": "Hai sọc trắng chạy dọc thân."},
		&"tem_lua": {"name": "Tem ngọn lửa", "price": 400000, "desc": "Lửa cam liếm từ đầu xe ra sau."},
		&"ran_ri": {"name": "Rằn ri", "price": 350000, "desc": "Mảng rằn ri lính."},
		&"ca_ro": {"name": "Ca rô cờ đích", "price": 350000, "desc": "Ô cờ đen trắng như vạch đích."},
	},
	&"engine": {
		&"zin": {"name": "Trái zin", "price": 0, "desc": "Nòng xuất xưởng."},
		&"trai_54": {"name": "Trái 54", "price": 1500000, "mod": {"speed": 12, "accel": 10, "tough": -3},
			"desc": "Nòng 54 ly: máy khoẻ thấy rõ, vẫn còn êm."},
		&"trai_63": {"name": "Trái 63", "price": 3500000, "mod": {"speed": 24, "accel": 18, "tough": -6},
			"desc": "Nòng 63 ly: hú như máy bay, ăn xăng như uống nước."},
	},
	&"carb": {
		&"zin": {"name": "Bình xăng con zin", "price": 0},
		&"bong_mai": {"name": "Bình bông mai", "price": 1200000, "mod": {"speed": 5, "accel": 15},
			"desc": "Lọc gió hình bông mai mạ crôm: hút gió mạnh, vô ga là bốc."},
	},
	&"exhaust": {
		&"zin": {"name": "Pô zin", "price": 0},
		&"moc_po": {"name": "Móc pô", "price": 400000, "mod": {"speed": 3, "accel": 5}, "loud": true,
			"desc": "Móc ruột pô: tiếng máy đanh, to cả xóm nghe."},
		&"po_lua": {"name": "Pô xăng lửa", "price": 2500000, "mod": {"speed": 6, "accel": 8}, "loud": true, "fire": true,
			"desc": "Pô titan cháy xanh tím. Rồ ga là phụt lửa; ở trường đua có XẢ LỬA tăng tốc."},
	},
	&"tires": {
		&"zin": {"name": "Vỏ zin", "price": 0},
		&"banh_gai": {"name": "Bánh gai", "price": 800000, "mod": {"grip": 8}, "offroad": true,
			"desc": "Vỏ gai cục: lấn ra lề đất, ruộng khô vẫn chạy ngon."},
		&"vo_tron": {"name": "Vỏ trơn đua", "price": 1100000, "mod": {"grip": 14, "speed": 4},
			"desc": "Vỏ trơn bản to: ôm cua dính đường nhựa, ra lề đất thì trượt."},
	},
	&"light": {
		&"zin": {"name": "Đèn vàng zin", "price": 0, "color": Color(1.0, 0.86, 0.55)},
		&"led_trang": {"name": "LED trắng", "price": 250000, "color": Color(0.92, 0.96, 1.0)},
		&"led_xanh": {"name": "LED xanh dương", "price": 250000, "color": Color(0.45, 0.7, 1.0)},
		&"led_tim": {"name": "LED tím", "price": 250000, "color": Color(0.8, 0.5, 1.0)},
	},
}

## Màu sơn zin của mẫu xe dùng khi paint = "zin".
const ZIN_PAINT: Dictionary = {
	&"dream": Color(0.54, 0.14, 0.24), &"wave": Color(0.7, 0.72, 0.76), &"contay": Color(0.12, 0.33, 0.78),
	&"xh": Color(0.95, 0.94, 0.9), &"moto": Color(0.17, 0.17, 0.2),
}


static func part(slot: StringName, id: StringName) -> Dictionary:
	return (PARTS.get(slot, {}) as Dictionary).get(id, {})


static func part_ids(slot: StringName) -> Array[StringName]:
	var out: Array[StringName] = []
	for id in (PARTS.get(slot, {}) as Dictionary):
		out.append(StringName(id))
	return out


static func model(id: StringName) -> Dictionary:
	return MODELS.get(id, MODELS[&"dream"])


## Xe zin của một mẫu: mọi ô = "zin".
static func stock(model_id: StringName) -> Dictionary:
	var bike: Dictionary = {"model": model_id}
	for slot in SLOTS:
		bike[slot] = &"zin"
	return bike


## Chỉ số + cờ của một chiếc xe (dict như stock()).
static func stats(bike: Dictionary) -> Dictionary:
	var base: Dictionary = (model(StringName(bike.get("model", &"dream")))["stats"] as Dictionary)
	var out: Dictionary = {"speed": float(base["speed"]), "accel": float(base["accel"]), "grip": float(base["grip"]),
		"tough": float(base["tough"]), "fire": false, "loud": false, "offroad": false}
	for slot in SLOTS:
		var p: Dictionary = part(slot, StringName(bike.get(slot, &"zin")))
		for k in (p.get("mod", {}) as Dictionary):
			out[k] = float(out[k]) + float(p["mod"][k])
		for flag in ["fire", "loud", "offroad"]:
			if bool(p.get(flag, false)):
				out[flag] = true
	return out


static func paint_color(bike: Dictionary) -> Color:
	var id: StringName = StringName(bike.get("paint", &"zin"))
	if id == &"zin":
		return ZIN_PAINT.get(StringName(bike.get("model", &"dream")), ZIN_PAINT[&"dream"])
	return part(&"paint", id).get("color", ZIN_PAINT[&"dream"])


static func light_color(bike: Dictionary) -> Color:
	return part(&"light", StringName(bike.get("light", &"zin"))).get("color", Color(1.0, 0.86, 0.55))


## Chênh lệch chỉ số nếu gắn món id vào ô slot (để hiện +/− trong tiệm).
static func delta(bike: Dictionary, slot: StringName, id: StringName) -> Dictionary:
	var a: Dictionary = stats(bike)
	var trial: Dictionary = bike.duplicate()
	trial[slot] = id
	var b: Dictionary = stats(trial)
	var out: Dictionary = {}
	for k in ["speed", "accel", "grip", "tough"]:
		out[k] = float(b[k]) - float(a[k])
	return out


## Tốc độ tối đa ở trường đua (km/h) từ chỉ số speed.
static func top_kmh(s: Dictionary) -> float:
	return 80.0 + float(s["speed"]) * 0.6
