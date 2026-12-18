extends RefCounted

## XE CỦA NGƯỜI CHƠI: các xe đã mua (mỗi xe giữ đồ độ riêng), xe đang chạy, thành tích trường đua.
## Lưu chung save GameState (mục [bike]) qua to_dict()/from_dict(); GameState.reset() gọi reset().
## Đổi xe / độ xe phát changed (player.gd đổi màu sơn, tốc độ, lửa pô).
## Dùng: const BikeState := preload("res://game/sim/bike_state.gd")

const BikeParts := preload("res://game/data/bike_parts.gd")

## Các xe đã có: [{model, paint, decal, engine, carb, exhaust, tires, light}].
static var bikes: Array = []
static var active: int = 0
## Thành tích trường đua: course id → {"best": vị trí tốt nhất (0 = chưa đua), "wins": số lần nhất, "races": số lần}.
static var race_records: Dictionary = {}
## Ngày đua gần nhất ở trường đua (mỗi ngày một giải mỗi đường đua tính thưởng).
static var raced_today: Dictionary = {}
static var version: int = 0 # tăng mỗi lần xe đổi (player.gd so để cập nhật hình)


static func reset() -> void:
	bikes = [BikeParts.stock(&"dream")]
	active = 0
	race_records = {}
	raced_today = {}
	version += 1


static func current() -> Dictionary:
	if bikes.is_empty():
		reset()
	return bikes[clampi(active, 0, bikes.size() - 1)]


static func stats() -> Dictionary:
	return BikeParts.stats(current())


static func owns_model(model_id: StringName) -> bool:
	for b in bikes:
		if StringName(b["model"]) == model_id:
			return true
	return false


static func install(slot: StringName, id: StringName) -> void:
	current()[slot] = id
	version += 1


## Mua xe mới (xe zin) và chạy xe đó luôn.
static func add_model(model_id: StringName) -> void:
	bikes.append(BikeParts.stock(model_id))
	active = bikes.size() - 1
	version += 1


static func select(index: int) -> void:
	if index >= 0 and index < bikes.size():
		active = index
		version += 1


## Ghi kết quả một lần đua (place 1 = nhất). Trả về true nếu là lần đầu có thưởng hôm nay ở đường này.
static func record_race(course: StringName, place: int, day: int) -> bool:
	var rec: Dictionary = race_records.get(String(course), {"best": 0, "wins": 0, "races": 0})
	rec["races"] = int(rec["races"]) + 1
	if place == 1:
		rec["wins"] = int(rec["wins"]) + 1
	if int(rec["best"]) == 0 or place < int(rec["best"]):
		rec["best"] = place
	race_records[String(course)] = rec
	var first: bool = int(raced_today.get(String(course), 0)) != day
	raced_today[String(course)] = day
	return first


## Mỗi ngày chỉ được ghi danh đua MỘT lần (chủ dự án 2026-12-15) – tính lúc đóng phí vào cửa, bỏ cuộc cũng tính.
const ENTERED_KEY: String = "_entered"


static func mark_entered(day: int) -> void:
	raced_today[ENTERED_KEY] = day


static func entered_on(day: int) -> bool:
	return int(raced_today.get(ENTERED_KEY, 0)) == day


static func record(course: StringName) -> Dictionary:
	return race_records.get(String(course), {"best": 0, "wins": 0, "races": 0})


static func to_dict() -> Dictionary:
	var list: Array = []
	for b in bikes:
		var d: Dictionary = {}
		for k in b:
			d[String(k)] = String(b[k])
		list.append(d)
	return {"bikes": list, "active": active, "records": race_records.duplicate(true), "today": raced_today.duplicate()}


static func from_dict(d: Dictionary) -> void:
	reset()
	var list: Array = d.get("bikes", [])
	if not list.is_empty():
		bikes = []
		for raw in list:
			var m: StringName = StringName(raw.get("model", "dream"))
			if not BikeParts.MODELS.has(m):
				continue
			var b: Dictionary = BikeParts.stock(m)
			for slot in BikeParts.SLOTS:
				var id: StringName = StringName(raw.get(String(slot), "zin"))
				if not BikeParts.part(slot, id).is_empty():
					b[slot] = id
			bikes.append(b)
		if bikes.is_empty():
			bikes = [BikeParts.stock(&"dream")]
	active = clampi(int(d.get("active", 0)), 0, bikes.size() - 1)
	race_records = (d.get("records", {}) as Dictionary).duplicate(true)
	raced_today = (d.get("today", {}) as Dictionary).duplicate()
	version += 1
