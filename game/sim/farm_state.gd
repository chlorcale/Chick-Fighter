extends RefCounted

## VƯỜN NHÀ (nhà bên cạnh cũng là của mình – trồng rau kiểu Stardew Valley / Harvest Moon): lưới luống ROWS × COLS.
## Mỗi luống: đất cỏ (UNTILLED) → cuốc (TILLED) → gieo hạt (PLANTED, growth = 0) → tưới mỗi ngày → lớn theo ngày
## (mỗi đêm luống đã tưới +1 ngày) → chín (growth ≥ days) → hái: ra hàng hoá (TradeState) rồi mọc lại (regrow) hoặc
## nhổ gốc về đất cuốc. Đêm mưa (Goods.rains_on) tự tưới mọi luống đã gieo.
## Trạng thái lưu chung file save GameState (mục [farm]) qua to_dict()/from_dict() – save cũ không có mục này → vườn mới.
## GameState.end_day() gọi new_day(); GameState.reset() gọi reset().
## Dùng: const FarmState := preload("res://game/sim/farm_state.gd")

const Goods := preload("res://game/data/goods.gd")
const TradeState := preload("res://game/sim/trade_state.gd")

## 3 luống × 7 ô = đúng 21 ô đất vẽ tay trong NhaKeBen_VuonRau.aseprite (neighbor_house_data.gd PLOTS, hàng trên→dưới,
## trái→phải; chỉ số i = row * COLS + col). Bản cũ 4×6 = 24 luống – save cũ được dồn lại (from_dict, xem _migrate).
const ROWS: int = 3
const COLS: int = 7
const UNTILLED: int = 0
const TILLED: int = 1
const PLANTED: int = 2
## Phút tốn cho mỗi động tác trong vườn (cuốc, gieo, tưới, hái). PLACEHOLDER.
const ACTION_MINUTES: Dictionary = {&"till": 5, &"plant": 2, &"water": 2, &"harvest": 3, &"clear": 3}
## Bình tưới: số luống tưới được mỗi lần múc đầy ở lu nước.
const CAN_CAPACITY: int = 12

## Mỗi luống: {"state": int, "crop": StringName, "growth": int, "watered": bool, "harvests": int}.
static var plots: Array[Dictionary] = []
static var can_water: int = CAN_CAPACITY
static var total_harvested: int = 0
static var rng: RandomNumberGenerator = RandomNumberGenerator.new()


static func _static_init() -> void:
	reset()


static func reset() -> void:
	plots = []
	for i in range(ROWS * COLS):
		plots.append(_empty_plot())
	can_water = CAN_CAPACITY
	total_harvested = 0
	if rng == null:   # GameState._static_init có thể gọi reset() trước khi biến tĩnh của script này được khởi tạo
		rng = RandomNumberGenerator.new()
	rng.randomize()


static func _empty_plot(state: int = UNTILLED) -> Dictionary:
	return {"state": state, "crop": &"", "growth": 0, "watered": false, "harvests": 0}


static func index(row: int, col: int) -> int:
	return row * COLS + col


static func valid(i: int) -> bool:
	return i >= 0 and i < plots.size()


static func plot(i: int) -> Dictionary:
	return plots[i] if valid(i) else {}


static func crop_info(i: int) -> Dictionary:
	return Goods.crop(StringName(plot(i).get("crop", &"")))


static func is_ripe(i: int) -> bool:
	var p: Dictionary = plot(i)
	if int(p.get("state", UNTILLED)) != PLANTED:
		return false
	var c: Dictionary = Goods.crop(StringName(p["crop"]))
	return not c.is_empty() and int(p["growth"]) >= int(c["days"])


## Khung hình cây 0..4: 0 hạt vừa gieo, 1 mầm, 2 cây non, 3 cây lớn (chưa chín / đang ra lứa mới), 4 chín. −1 = không có cây.
static func stage(i: int) -> int:
	var p: Dictionary = plot(i)
	if int(p.get("state", UNTILLED)) != PLANTED:
		return -1
	var c: Dictionary = Goods.crop(StringName(p["crop"]))
	if c.is_empty():
		return -1
	var days: int = int(c["days"])
	var g: int = int(p["growth"])
	if g >= days:
		return 4
	if int(p.get("harvests", 0)) > 0:
		return 3
	if g <= 0:
		return 0
	var t: float = float(g) / float(days)
	if t < 0.34:
		return 1
	if t < 0.67:
		return 2
	return 3


## Việc hợp lý kế tiếp cho luống i (cho nhắc phím): &"till" | &"plant" | &"water" | &"harvest" | &"" (đợi lớn).
static func next_action(i: int) -> StringName:
	var p: Dictionary = plot(i)
	match int(p.get("state", UNTILLED)):
		UNTILLED:
			return &"till"
		TILLED:
			return &"plant"
		PLANTED:
			if is_ripe(i):
				return &"harvest"
			if not bool(p["watered"]):
				return &"water"
	return &""


# =================================================================== thao tác (trả {ok, reason, …}; không tự trừ giờ)

static func till(i: int) -> Dictionary:
	if not valid(i):
		return {"ok": false, "reason": "Hổng có luống này."}
	if int(plots[i]["state"]) != UNTILLED:
		return {"ok": false, "reason": "Luống này cuốc rồi."}
	plots[i] = _empty_plot(TILLED)
	return {"ok": true, "minutes": int(ACTION_MINUTES[&"till"])}


## Gieo gói hạt seed_id (lấy từ kho hàng hoá TradeState) lên luống đã cuốc.
static func plant(i: int, seed_id: StringName) -> Dictionary:
	if not valid(i):
		return {"ok": false, "reason": "Hổng có luống này."}
	var crop_id: StringName = Goods.crop_of_seed(seed_id)
	if crop_id == &"":
		return {"ok": false, "reason": "Đó đâu phải hạt giống."}
	if int(plots[i]["state"]) == UNTILLED:
		return {"ok": false, "reason": "Phải cuốc đất trước đã."}
	if int(plots[i]["state"]) == PLANTED:
		return {"ok": false, "reason": "Luống này có cây rồi."}
	if TradeState.count(seed_id) <= 0:
		return {"ok": false, "reason": "Hết %s rồi – ra chợ mua thêm nghen." % Goods.display_name(seed_id)}
	TradeState.take(seed_id, 1)
	plots[i] = {"state": PLANTED, "crop": crop_id, "growth": 0, "watered": false, "harvests": 0}
	return {"ok": true, "minutes": int(ACTION_MINUTES[&"plant"]), "crop": crop_id}


static func water(i: int) -> Dictionary:
	if not valid(i):
		return {"ok": false, "reason": "Hổng có luống này."}
	var p: Dictionary = plots[i]
	if int(p["state"]) == UNTILLED:
		return {"ok": false, "reason": "Đất cỏ, tưới chi cho uổng nước."}
	if bool(p["watered"]):
		return {"ok": false, "reason": "Luống này tưới rồi."}
	if can_water <= 0:
		return {"ok": false, "reason": "Bình tưới cạn rồi – ra lu nước múc thêm."}
	can_water -= 1
	p["watered"] = true
	return {"ok": true, "minutes": int(ACTION_MINUTES[&"water"])}


static func refill() -> void:
	can_water = CAN_CAPACITY


## Hái luống chín: cộng hàng vào kho (TradeState); cây hái lại được thì lùi về regrow ngày, không thì về đất cuốc.
## Trả {ok, produce, qty, minutes, regrow}.
static func harvest(i: int) -> Dictionary:
	if not is_ripe(i):
		return {"ok": false, "reason": "Chưa chín đâu, ráng đợi thêm."}
	var p: Dictionary = plots[i]
	var c: Dictionary = Goods.crop(StringName(p["crop"]))
	var y: Array = c["yield"]
	var qty: int = rng.randi_range(int(y[0]), int(y[1]))
	var produce: StringName = StringName(c["produce"])
	TradeState.add(produce, qty)
	total_harvested += qty
	var regrow: int = int(c["regrow"])
	if regrow > 0:
		p["growth"] = int(c["days"]) - regrow
		p["harvests"] = int(p.get("harvests", 0)) + 1
	else:
		plots[i] = _empty_plot(TILLED)
	return {"ok": true, "produce": produce, "qty": qty, "minutes": int(ACTION_MINUTES[&"harvest"]), "regrow": regrow > 0}


## Nhổ bỏ cây (luống về đất cuốc).
static func clear(i: int) -> Dictionary:
	if not valid(i) or int(plots[i]["state"]) != PLANTED:
		return {"ok": false, "reason": "Hổng có cây để nhổ."}
	plots[i] = _empty_plot(TILLED)
	return {"ok": true, "minutes": int(ACTION_MINUTES[&"clear"])}


# =================================================================== qua đêm

## Sang ngày mới (GameState.end_day): luống đã tưới lớn thêm 1 ngày; xoá cờ tưới; đêm mưa thì tưới sẵn cho ngày mới.
## new_day_number: số ngày MỚI (để tính mưa). Trả {grew, dry, ripe: {crop: số luống}, rain}.
static func new_day(new_day_number: int) -> Dictionary:
	var grew: int = 0
	var dry: int = 0
	var ripe: Dictionary = {}
	var rain: bool = Goods.rains_on(new_day_number)
	for i in range(plots.size()):
		var p: Dictionary = plots[i]
		if int(p["state"]) != PLANTED:
			p["watered"] = false
			continue
		var c: Dictionary = Goods.crop(StringName(p["crop"]))
		if c.is_empty():
			plots[i] = _empty_plot(TILLED)
			continue
		var was_ripe: bool = int(p["growth"]) >= int(c["days"])
		if bool(p["watered"]) and not was_ripe:
			p["growth"] = mini(int(p["growth"]) + 1, int(c["days"]))
			grew += 1
		elif not was_ripe:
			dry += 1
		p["watered"] = rain
		if int(p["growth"]) >= int(c["days"]):
			ripe[String(p["crop"])] = int(ripe.get(String(p["crop"]), 0)) + 1
	can_water = CAN_CAPACITY
	return {"grew": grew, "dry": dry, "ripe": ripe, "rain": rain}


## Câu báo buổi sáng ("" nếu vườn chưa trồng gì).
static func morning_line(summary: Dictionary) -> String:
	var planted: int = 0
	for p in plots:
		if int(p["state"]) == PLANTED:
			planted += 1
	if planted == 0:
		return ""
	var parts: PackedStringArray = []
	if bool(summary.get("rain", false)):
		parts.append("Đêm qua mưa, vườn rau khỏi tưới")
	var ripe: Dictionary = summary.get("ripe", {})
	if not ripe.is_empty():
		var names: PackedStringArray = []
		for k in ripe:
			names.append("%s (%d luống)" % [Goods.display_name(StringName(k)), int(ripe[k])])
		parts.append("Vườn nhà có rau chín: " + ", ".join(names))
	elif int(summary.get("dry", 0)) > 0 and not bool(summary.get("rain", false)):
		parts.append("Hôm qua quên tưới %d luống rau – rau hổng lớn" % int(summary["dry"]))
	return ". ".join(parts) + ("." if not parts.is_empty() else "")


static func counts() -> Dictionary:
	var out: Dictionary = {"untilled": 0, "tilled": 0, "planted": 0, "ripe": 0, "thirsty": 0}
	for i in range(plots.size()):
		match int(plots[i]["state"]):
			UNTILLED:
				out["untilled"] += 1
			TILLED:
				out["tilled"] += 1
			PLANTED:
				out["planted"] += 1
				if is_ripe(i):
					out["ripe"] += 1
				elif not bool(plots[i]["watered"]):
					out["thirsty"] += 1
	return out


# =================================================================== lưu / tải (mục [farm] trong save GameState)

static func to_dict() -> Dictionary:
	var list: Array = []
	for p in plots:
		list.append({"state": int(p["state"]), "crop": String(p["crop"]), "growth": int(p["growth"]),
			"watered": bool(p["watered"]), "harvests": int(p.get("harvests", 0))})
	return {"plots": list, "can": can_water, "harvested": total_harvested}


static func from_dict(d: Dictionary) -> void:
	reset()
	var list: Array = _migrate(d.get("plots", []))
	for i in range(mini(list.size(), plots.size())):
		var e: Dictionary = list[i] if list[i] is Dictionary else {}
		var state: int = clampi(int(e.get("state", UNTILLED)), UNTILLED, PLANTED)
		var crop_id: StringName = StringName(e.get("crop", ""))
		if state == PLANTED and Goods.crop(crop_id).is_empty():
			state = TILLED
			crop_id = &""
		plots[i] = {"state": state, "crop": crop_id if state == PLANTED else &"", "growth": maxi(0, int(e.get("growth", 0))),
			"watered": bool(e.get("watered", false)), "harvests": maxi(0, int(e.get("harvests", 0)))}
	can_water = clampi(int(d.get("can", CAN_CAPACITY)), 0, CAN_CAPACITY)
	total_harvested = maxi(0, int(d.get("harvested", 0)))


## Save có nhiều luống hơn vườn hiện tại (bản cũ 4×6 = 24): giữ nguyên các luống đầu, dồn luống đang có cây / đã cuốc
## ở phần dư vào các ô còn đất cỏ (ưu tiên cây đang trồng); hết chỗ thì bỏ (ít khi – vườn đầy cả 21 ô).
static func _migrate(list: Array) -> Array:
	var n: int = ROWS * COLS
	if list.size() <= n:
		return list
	var out: Array = list.slice(0, n)
	var extra: Array = []
	for i in range(n, list.size()):
		var e: Dictionary = list[i] if list[i] is Dictionary else {}
		if int(e.get("state", UNTILLED)) != UNTILLED:
			extra.append(e)
	extra.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return int(a.get("state", 0)) > int(b.get("state", 0)))
	for e in extra:
		for i in range(n):
			var cur: Dictionary = out[i] if out[i] is Dictionary else {}
			if int(cur.get("state", UNTILLED)) == UNTILLED:
				out[i] = e
				break
	return out
