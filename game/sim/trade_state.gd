extends RefCounted

## KHO HÀNG HOÁ & BUÔN BÁN (mở rộng đời sống v6): rau củ vườn nhà, muối hột, tôm đất, cá rô, hạt giống.
## Kho tách khỏi GameState.inventory (đồ cho gà) – id hàng nằm ở game/data/goods.gd. Giá theo ngày tính ở Goods
## (tất định); bán ở chợ được cộng phước hôm nay (Blessings.sell_bonus). Mua tận gốc có giới hạn hàng mỗi ngày.
## Lưu chung save GameState (mục [trade]) qua to_dict()/from_dict() – save cũ không có mục này → kho trống.
## Dùng: const TradeState := preload("res://game/sim/trade_state.gd")

const Goods := preload("res://game/data/goods.gd")
const Blessings := preload("res://game/sim/blessings.gd")

## Hàng tận gốc mỗi ngày (mỗi mặt hàng): ruộng muối, ao tôm, ruộng rau chỉ bán chừng này cho mình.
const SOURCE_STOCK: int = 10

## id hàng → số lượng.
static var goods: Dictionary = {}
## Đã mua gốc hôm nay: {"day": int, id (String) → số}.
static var bought_today: Dictionary = {}
## Thống kê buôn bán (thành tựu / sổ tay): tổng tiền bán, tổng tiền mua.
static var total_sold: int = 0
static var total_spent: int = 0
static var last_error: String = ""


static func reset() -> void:
	goods = {}
	bought_today = {}
	total_sold = 0
	total_spent = 0
	last_error = ""


static func count(id: StringName) -> int:
	return int(goods.get(id, 0))


static func add(id: StringName, n: int) -> void:
	if n <= 0 or not Goods.has(id):
		return
	goods[id] = count(id) + n


static func take(id: StringName, n: int) -> bool:
	if n <= 0 or count(id) < n:
		return false
	var left: int = count(id) - n
	if left > 0:
		goods[id] = left
	else:
		goods.erase(id)
	return true


## Tổng số đơn vị hàng (không tính hạt giống).
static func total_units(include_seeds: bool = false) -> int:
	var n: int = 0
	for id in goods:
		if include_seeds or not Goods.is_seed(id):
			n += int(goods[id])
	return n


static func owned_ids(include_seeds: bool = true) -> Array[StringName]:
	var out: Array[StringName] = []
	for id in Goods.ORDER:
		if count(id) > 0 and (include_seeds or not Goods.is_seed(id)):
			out.append(id)
	return out


static func seeds_owned() -> Array[StringName]:
	var out: Array[StringName] = []
	for id in Goods.ORDER:
		if Goods.is_seed(id) and count(id) > 0:
			out.append(id)
	return out


# =================================================================== giá hôm nay

static func sell_price(id: StringName) -> int:
	return Goods.market_sell(id, GameState.day, Blessings.sell_bonus())


static func buy_price(id: StringName) -> int:
	return Goods.market_buy(id, GameState.day)


static func source_price(id: StringName) -> int:
	return Goods.source_price(id, GameState.day)


# =================================================================== chợ

## Bán n đơn vị ở chợ. Trả số tiền nhận (0 = không bán được, last_error giữ lý do).
static func sell(id: StringName, n: int) -> int:
	if n <= 0 or count(id) < n:
		last_error = "Hổng đủ hàng để bán."
		return 0
	var each: int = sell_price(id)
	take(id, n)
	var money: int = each * n
	GameState.money += money
	total_sold += money
	last_error = ""
	return money


## Mua n đơn vị ở chợ (hạt giống, hàng). Trả true nếu mua được.
static func buy(id: StringName, n: int) -> bool:
	if n <= 0 or not Goods.has(id):
		last_error = "Hổng có hàng này."
		return false
	var cost: int = buy_price(id) * n
	if GameState.money < cost:
		last_error = "Hổng đủ tiền (cần %s)." % GameState.money_text(cost)
		return false
	GameState.money -= cost
	total_spent += cost
	add(id, n)
	last_error = ""
	return true


# =================================================================== mua tận gốc

static func _sync_source_day() -> void:
	if int(bought_today.get("day", -1)) != GameState.day:
		bought_today = {"day": GameState.day}


static func source_left(id: StringName) -> int:
	_sync_source_day()
	return maxi(0, SOURCE_STOCK - int(bought_today.get(String(id), 0)))


## Mua n đơn vị tận gốc ở điểm source. Trả true nếu được.
static func buy_source(id: StringName, n: int) -> bool:
	var price: int = source_price(id)
	if n <= 0 or price <= 0:
		last_error = "Ở đây hổng bán món này."
		return false
	if source_left(id) < n:
		last_error = "Hôm nay chỉ còn %d %s." % [source_left(id), Goods.unit(id)]
		return false
	var cost: int = price * n
	if GameState.money < cost:
		last_error = "Hổng đủ tiền (cần %s)." % GameState.money_text(cost)
		return false
	GameState.money -= cost
	total_spent += cost
	bought_today[String(id)] = int(bought_today.get(String(id), 0)) + n
	add(id, n)
	last_error = ""
	return true


## Câu tóm tắt kho hàng ("Rau muống 3 bó, Muối hột 2 thúng" – "" nếu trống).
static func summary(include_seeds: bool = false) -> String:
	var parts: PackedStringArray = []
	for id in owned_ids(include_seeds):
		parts.append("%s %d %s" % [Goods.display_name(id), count(id), Goods.unit(id)])
	return ", ".join(parts)


# =================================================================== lưu / tải (mục [trade] trong save GameState)

static func to_dict() -> Dictionary:
	var inv: Dictionary = {}
	for id in goods:
		inv[String(id)] = int(goods[id])
	return {"goods": inv, "bought_today": bought_today.duplicate(), "sold": total_sold, "spent": total_spent}


static func from_dict(d: Dictionary) -> void:
	reset()
	var inv: Dictionary = d.get("goods", {})
	for k in inv:
		if Goods.has(StringName(k)) and int(inv[k]) > 0:
			goods[StringName(k)] = int(inv[k])
	bought_today = (d.get("bought_today", {}) as Dictionary).duplicate()
	total_sold = int(d.get("sold", 0))
	total_spent = int(d.get("spent", 0))
