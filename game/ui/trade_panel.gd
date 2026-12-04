extends "res://game/home/home_panel.gd"
@warning_ignore_start("integer_division") # chia nguyên có chủ ý (ô lưới, nhịp, frame…)

## SẠP HÀNG HOÁ Ở CHỢ (mở rộng v6): bán rau củ, muối, tôm cá; mua hạt giống; mua hàng chợ.
## Khung bàn phím dùng chung HomePanel (1152×648): trái = bảng giá chợ hôm nay (▲ lên ▼ xuống so với hôm qua),
## giữa = hình + thông tin món đang chọn, phải = danh sách. [A]/[D] đổi sạp (Bán hàng · Hạt giống · Mua hàng).
## Giá: TradeState (Goods tất định theo ngày + phước hôm nay). Trang không tự trừ giờ – story_v6 trừ SHOP_MINUTES
## nếu có mua bán.
## run() → {traded: bool, sold: tiền bán được, spent: tiền đã mua}.
## Test: press(...) như HomePanel; tab() đọc sạp đang mở.

const Goods := preload("res://game/data/goods.gd")
const TradeState := preload("res://game/sim/trade_state.gd")
const Blessings := preload("res://game/sim/blessings.gd")

const TABS: Array[StringName] = [&"sell", &"seed", &"buy"]
const TAB_NAMES: Dictionary = {&"sell": "Bán hàng", &"seed": "Hạt giống", &"buy": "Mua hàng"}
const SELLER: String = "Cô Út sạp hàng hoá"

var _tab: int = 0
var _focus: StringName = &""
var _sold: int = 0
var _spent: int = 0
var _icons: Dictionary = {}


func tab() -> StringName:
	return TABS[_tab]


func run() -> Dictionary:
	title = "SẠP HÀNG HOÁ – CHỢ BÌNH KÊ"
	var last: int = 0
	while true:
		_refresh_subtitle()
		var ids: Array[StringName] = _ids_for(tab())
		var opts: Array = []
		for id in ids:
			opts.append(_option(id))
		opts.append(opt(&"back", "Thôi, đi tiếp", "Rời sạp."))
		var pick_i: int = await pick(String(TAB_NAMES[tab()]), opts, func(i: int) -> void: _focus = ids[i] if i < ids.size() else &"",
			true, mini(last, opts.size() - 1))
		if pick_i == -2 or pick_i == -3:
			_tab = posmod(_tab + (-1 if pick_i == -2 else 1), TABS.size())
			last = 0
			continue
		if pick_i < 0 or pick_i >= ids.size():
			break
		last = pick_i
		await _deal(ids[pick_i])
	return {"traded": _sold > 0 or _spent > 0, "sold": _sold, "spent": _spent}


func _ids_for(t: StringName) -> Array[StringName]:
	var out: Array[StringName] = []
	for id in Goods.ORDER:
		match t:
			&"sell":
				if TradeState.count(id) > 0:
					out.append(id)
			&"seed":
				if Goods.is_seed(id):
					out.append(id)
			&"buy":
				if not Goods.is_seed(id):
					out.append(id)
	return out


func _option(id: StringName) -> Dictionary:
	var u: String = Goods.unit(id)
	match tab():
		&"sell":
			return opt(id, "%s ×%d – %s/%s" % [Goods.display_name(id), TradeState.count(id), GameState.money_text(TradeState.sell_price(id)), u],
				String(Goods.info(id).get("text", "")))
		_:
			var price: int = TradeState.buy_price(id)
			return opt(id, "%s – %s/%s" % [Goods.display_name(id), GameState.money_text(price), u], String(Goods.info(id).get("text", "")),
				GameState.money < price, "Hổng đủ tiền (cần %s)." % GameState.money_text(price))


func _refresh_subtitle() -> void:
	var parts: PackedStringArray = []
	for i in range(TABS.size()):
		var n: String = String(TAB_NAMES[TABS[i]])
		parts.append("[%s]" % n if i == _tab else n)
	subtitle = "%s   ·   %s" % [GameState.money_text(GameState.money), "  ".join(parts)]


## Mua/bán món id: chọn số lượng.
func _deal(id: StringName) -> void:
	var selling: bool = tab() == &"sell"
	var u: String = Goods.unit(id)
	var each: int = TradeState.sell_price(id) if selling else TradeState.buy_price(id)
	var cap: int = TradeState.count(id) if selling else (GameState.money / maxi(1, each))
	if cap <= 0:
		message("Hổng đủ tiền." if not selling else "Hết hàng rồi.", BAD)
		return
	var amounts: Array[int] = []
	for n in [1, 5, 10, cap]:
		if n <= cap and not amounts.has(n):
			amounts.append(n)
	var opts: Array = []
	for n in amounts:
		var label: String = "%s %d %s – %s" % ["Bán" if selling else "Mua", n, u, GameState.money_text(each * n)]
		if n == cap and n > 1:
			label = "%s hết %d %s – %s" % ["Bán" if selling else "Mua", n, u, GameState.money_text(each * n)] if selling else label
		opts.append(opt(StringName(str(n)), label))
	opts.append(opt(&"back", "Thôi"))
	var q: int = await pick("%s – %s/%s" % [Goods.display_name(id), GameState.money_text(each), u], opts,
		func(_i: int) -> void: _focus = id)
	if q < 0 or q >= amounts.size():
		return
	var n2: int = amounts[q]
	if selling:
		var got: int = TradeState.sell(id, n2)
		if got <= 0:
			message(TradeState.last_error, BAD)
			return
		_sold += got
		Audio.sfx(&"coin", -4.0)
		message("Bán %d %s %s, được %s." % [n2, u, Goods.display_name(id).to_lower(), GameState.money_text(got)], GOOD)
	else:
		if not TradeState.buy(id, n2):
			message(TradeState.last_error, BAD)
			return
		_spent += each * n2
		Audio.sfx(&"coin", -6.0, 0.9)
		var tail: String = " Về vườn nhà bên cạnh gieo nghen." if Goods.is_seed(id) else ""
		message("Mua %d %s %s (%s).%s" % [n2, u, Goods.display_name(id).to_lower(), GameState.money_text(each * n2), tail], GOOD)


func _hint_text() -> String:
	return "[A/D] đổi sạp   [W/S] chọn   [E] xác nhận   [Esc] quay lại"


# =================================================================== vẽ

func _icon(id: StringName) -> Texture2D:
	if not _icons.has(id):
		var path: String = Goods.icon_path(id)
		_icons[id] = load(path) as Texture2D if ResourceLoader.exists(path) else null
	return _icons[id]


## Trái: bảng giá chợ hôm nay (hàng không phải hạt giống).
func _draw_left(b: Control) -> void:
	var x: float = LEFT.position.x
	var y: float = LEFT.position.y
	b.draw_rect(Rect2(LEFT.position + Vector2(0, -4), LEFT.size + Vector2(0, 4)), PANEL2)
	text(Vector2(x + 12, y + 28), "Giá chợ %s (ngày %d)" % [GameState.weekday_name(), GameState.day], FS, GOLD, true)
	y += 44
	for id in Goods.ORDER:
		if Goods.is_seed(id):
			continue
		var trend: int = Goods.trend(id, GameState.day)
		var col: Color = GOOD if trend > 0 else (BAD if trend < 0 else TEXT)
		var t: Texture2D = _icon(id)
		if t != null:
			b.draw_texture_rect(t, Rect2(Vector2(x + 10, y + 4), Vector2(24, 24)), false)
		text(Vector2(x + 42, y + 24), Goods.display_name(id), FS, TEXT if id != _focus else GOLD, id == _focus)
		text(Vector2(x + LEFT.size.x - 40, y + 24), GameState.money_text(TradeState.sell_price(id)), FS, col, false,
			HORIZONTAL_ALIGNMENT_RIGHT, 140)
		text(Vector2(x + LEFT.size.x - 12, y + 24), Goods.trend_mark(id, GameState.day), FS, col, true, HORIZONTAL_ALIGNMENT_RIGHT, 24)
		y += 34
	var bless: String = Blessings.status_text()
	if bless != "":
		wrap_text(Vector2(x + 10, LEFT.end.y - 58), "Phước hôm nay: " + bless, LEFT.size.x - 20, FS_SMALL, Color(0.95, 0.85, 0.6), 3, true)


## Giữa: món đang chọn.
func _draw_mid(b: Control) -> void:
	var x: float = MID.position.x
	var y: float = MID.position.y
	b.draw_rect(Rect2(MID.position + Vector2(0, -4), MID.size + Vector2(0, 4)), PANEL2)
	if _focus == &"" or not Goods.has(_focus):
		wrap_text(Vector2(x + 14, y + 16), "Bán rau vườn nhà, muối hột, tôm cá; mua hạt giống về gieo.\n\nMua tận gốc (ruộng muối, ao tôm, ruộng rau) rẻ – canh bữa giá chợ lên (▲) mà bán thì có lời.",
			MID.size.x - 28, FS, TEXT, 12)
		return
	var id: StringName = _focus
	var t: Texture2D = _icon(id)
	if t != null:
		b.draw_texture_rect(t, Rect2(Vector2(x + MID.size.x * 0.5 - 32, y + 10), Vector2(64, 64)), false)
	text(Vector2(x, y + 104), Goods.display_name(id), FS_TITLE, GOLD, true, HORIZONTAL_ALIGNMENT_CENTER, MID.size.x)
	var u: String = Goods.unit(id)
	var lines: PackedStringArray = []
	lines.append("Đang có: %d %s" % [TradeState.count(id), u])
	if Goods.is_seed(id):
		var c: Dictionary = Goods.crop(Goods.crop_of_seed(id))
		lines.append("Giá gói: %s" % GameState.money_text(TradeState.buy_price(id)))
		lines.append("Chín sau %d ngày tưới%s" % [int(c.get("days", 0)), (", hái lại sau %d ngày" % int(c["regrow"])) if int(c.get("regrow", 0)) > 0 else ""])
	else:
		lines.append("Chợ mua: %s/%s %s" % [GameState.money_text(TradeState.sell_price(id)), u, Goods.trend_mark(id, GameState.day)])
		lines.append("Hôm qua: %s/%s" % [GameState.money_text(Goods.market_sell(id, GameState.day - 1)), u])
		lines.append("Chợ bán: %s/%s" % [GameState.money_text(TradeState.buy_price(id)), u])
		var src: StringName = StringName(Goods.info(id).get("source", &""))
		if src != &"":
			lines.append("Mua gốc: %s – %s" % [{&"ruong_muoi": "ruộng muối", &"ao_tom": "ao tôm", &"ruong_rau": "ruộng rau"}.get(src, String(src)),
				GameState.money_text(TradeState.source_price(id))])
		elif Goods.kind(id) == Goods.KIND_PRODUCE:
			lines.append("Trồng ở vườn nhà")
	var yy: float = y + 124
	for l in lines:
		text(Vector2(x + 14, yy + 20), l, FS, TEXT)
		yy += 28
	wrap_text(Vector2(x + 14, yy + 8), String(Goods.info(id).get("text", "")), MID.size.x - 28, FS, Color(0.78, 0.92, 0.76), 4)
