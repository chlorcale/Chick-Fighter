extends RefCounted
@warning_ignore_start("integer_division") # chia nguyên có chủ ý (ô lưới, nhịp, frame…)

## HOẠT ĐỘNG MỞ RỘNG v6 cho ActivityRunner (game/world/activity_runner.gd gọi run(runner, id)):
##  - chua_khmer      Chùa Khmer: thắp hương cầu phước (15', có phước cả ngày: chợ mua hàng +5%, vé số dễ trúng hơn)
##                    · xin xăm (TempleGame bản "khmer", 30'): thẻ xăm có số + thơ lục bát (game/data/fortunes.gd).
##  - mieu_truong_con Miếu Ông Trường Con: thắp nhang khấn cho gà (15'): gà +Thể trạng, trận kế được Ông phù hộ.
##  - ruong_muoi      Ruộng muối: phụ cào muối (SaltGame, 2 giờ: tiền công + chia muối) · mua muối hột tận ruộng (5').
##  - ruong_rau       Ruộng rau: phụ hái rau (VegGame, 1,5 giờ: tiền công + rau mang về) · mua rau sỉ (5').
##  - ao_tom          Ao tôm: kéo lưới (ShrimpGame, 1 giờ, thuê lưới) – tôm cá bắt được thành hàng · mua tôm cá tận ao (5').
## Mỗi việc chính một lần/ngày (Activities.mark_done: xin_xam, mieu_truong_con, ruong_muoi, ruong_rau, ao_tom – dấu "!"
## của World theo "hint"). Kết quả trả về cho runner: "spend_minutes" (Activities.time_cost) hoặc "cancelled".
## PLACEHOLDER: mọi con số tiền công / chia hàng.

const Activities := preload("res://game/world/activities.gd")
const Goods := preload("res://game/data/goods.gd")
const Fortunes := preload("res://game/data/fortunes.gd")
const TradeState := preload("res://game/sim/trade_state.gd")
const ItemIcons := preload("res://game/ui/item_icons.gd")
const Blessings := preload("res://game/sim/blessings.gd")
const TempleGame := preload("res://game/world/minigames/temple_game.gd")
const SaltGame := preload("res://game/world/minigames/salt_game.gd")
const VegGame := preload("res://game/world/minigames/veg_game.gd")
const ShrimpGame := preload("res://game/world/minigames/shrimp_game.gd")

const IDS: Array[StringName] = [&"chua_khmer", &"mieu_truong_con", &"ruong_muoi", &"ruong_rau", &"ao_tom"]

const INCENSE_MINUTES: int = 15
const BUY_MINUTES: int = 5
const SALT_PAY_PER_HEAP: int = 8000        # công cào mỗi đống muối
const SALT_SHARE_EVERY: int = 2            # cứ 2 đống chủ ruộng chia 1 thúng muối
const VEG_PAY_PER_BUNCH: int = 2000        # công hái mỗi bó
const VEG_SHARE_EVERY: int = 4             # cứ 4 bó cô chủ cho mang về 1 bó rau muống
const NET_FEE: int = 30000                 # thuê lưới, kéo ao tôm
const SHRIMP_PER_KG: int = 10              # 10 con tôm đất ≈ 1 ký
const FISH_PER_KG: int = 5                 # 5 con cá rô ≈ 1 ký

const MONK: String = "Sư cả"
const SALT_OWNER: String = "Chú Ba ruộng muối"
const VEG_OWNER: String = "Cô Tám ruộng rau"
const POND_OWNER: String = "Anh Hai ao tôm"


static func run(r: Node, id: StringName) -> Dictionary:
	match id:
		&"chua_khmer":
			return await _chua_khmer(r)
		&"mieu_truong_con":
			return await _mieu(r)
		&"ruong_muoi":
			return await _ruong_muoi(r)
		&"ruong_rau":
			return await _ruong_rau(r)
		&"ao_tom":
			return await _ao_tom(r)
	return {"cancelled": true}


static func _say(r: Node, lines: Array) -> void:
	await r.dialog.say(lines)


static func _prayer() -> String:
	return GameState.chicken_name if Activities.has_chicken() else "cả nhà"


# ================================================================== chùa Khmer

static func _chua_khmer(r: Node) -> Dictionary:
	var lit: bool = Blessings.incense_today()
	var drawn: bool = Activities.is_done(&"xin_xam")
	var options: Array = ["Thắp hương cầu phước (15 phút)" + (" – thắp rồi" if lit else ""),
		"Xin xăm (30 phút)" + (" – mai xin tiếp" if drawn else ""), "Hỏi chuyện chùa", "Xem bảng công đức", "Thôi"]
	var details: Array = ["Có phước cả ngày: ra chợ bán hàng được giá hơn %d%%, vé số dễ trúng hơn chút." % int(round(Blessings.INCENSE_BONUS * 100.0)),
		"Thắp hương rồi lắc ống xăm, rút một thẻ có số. Quẻ thượng thì bữa đó buôn bán thêm lời.", "",
		"Tấm bảng khắc tên những người ủng hộ người làm game (kèm mã QR để ủng hộ).", ""]
	var pick: int = await r.dialog.choose(MONK, "Mô Phật. Con vô lễ Phật hả? Chùa mình lúc nào cũng mở cửa đón bà con.",
		options, details)
	match pick:
		0:
			if lit:
				await _say(r, [[MONK, "Con thắp hương hồi nãy rồi, lòng thành một lần là đủ. Đi làm ăn đi con."]])
				return {"cancelled": true}
			Blessings.light_incense()
			r.air_fx.smoke(_fx_spot(r), 8)
			r.fx.emit(&"incense", _fx_spot(r))
			await _say(r, [["", "Bạn thắp ba cây hương, chắp tay khấn cho %s mạnh giỏi, buôn bán thuận buồm." % _prayer()],
				[MONK, "Có phước rồi đó con. Hôm nay ra chợ bán hàng, người ta mua lẹ lắm."]])
			return {"cancelled": false, "spend_minutes": INCENSE_MINUTES, "incense": true}
		1:
			if drawn:
				await _say(r, [[MONK, "Mỗi ngày xin một quẻ thôi con. Quẻ hôm nay là số %d đó, nhớ lời bàn mà làm." % Blessings.fortune_number]])
				return {"cancelled": true}
			return await _xin_xam(r)
		2:
			await _say(r, [[MONK, "Chùa Khmer mình mái cong nhiều tầng, đầu đao hình rắn thần Naga. Bà con Khmer, Kinh, Hoa trong xóm đều ghé lễ Phật."],
				[MONK, "Mùa lễ hội thì có đua ghe ngo, vui lắm. Con rảnh thì ghé phụ chùa quét sân nghen."]])
			return {"cancelled": true}
		3:
			var host: Node = r.get_parent()
			if host != null and host.has_method("show_donate"):
				await host.call("show_donate", true)
			await _say(r, [[MONK, "Ai có lòng thì chùa ghi tên lên bảng. Có hay không cũng là bà con xóm mình cả, con."]])
			return {"cancelled": true}
	return {"cancelled": true}


static func _xin_xam(r: Node) -> Dictionary:
	var number: int = Activities.rng.randi_range(1, Fortunes.count())
	var s: Dictionary = Fortunes.stick(number)
	var game: Node = TempleGame.new()
	game.set("page_name", "khmer")
	game.set("stick_number", number)
	game.set("fortune", Fortunes.slip_text(number))
	game.set("prayer", _prayer())
	var page: Dictionary = await r._play(game)
	if bool(page.get("cancelled", false)):
		await _say(r, [[MONK, "Ừ, lúc nào lòng yên thì con vô xin cũng được."]])
		return {"cancelled": true}
	Activities.mark_done(&"xin_xam")
	var tier: int = int(s["tier"])
	Blessings.set_fortune(number, tier)
	Blessings.light_incense()
	var lines: Array = [[MONK, "Xăm số %d, %s: «%s»" % [number, Fortunes.tier_name(tier).to_lower(), String(s["poem"]).replace("\n", " ")]],
		[MONK, String(s["advice"])]]
	if tier >= 2:
		lines.append(["", "Quẻ thượng! Hôm nay ra chợ bán hàng được giá hơn %d%%." % int(round((Blessings.INCENSE_BONUS + Blessings.FORTUNE_BONUS) * 100.0))])
	elif tier == 0:
		lines.append([MONK, "Quẻ hạ cũng đừng lo con. Quẻ là lời nhắc, sống ngay thẳng thì gặp lành."])
	await _say(r, lines)
	return {"cancelled": false, "fortune": number, "tier": tier}


static func _fx_spot(r: Node) -> Vector2:
	if r.world != null and r.world.get("player") != null:
		return r.world.player.position + Vector2(0, -24)
	return Vector2.ZERO


# ================================================================== miếu Ông Trường Con

static func _mieu(r: Node) -> Dictionary:
	var who: String = "Bà cụ giữ miếu"
	var options: Array = ["Thắp nhang khấn cho gà (15 phút)" + (" – khấn rồi" if Blessings.shrine_today() else ""), "Hỏi chuyện miếu", "Thôi"]
	var details: Array = ["Gà nào cũng khoẻ thêm (+%d Thể trạng); trận kế gà được Ông phù hộ (+%d%% công)." % [int(Blessings.SHRINE_CONDITION),
		int(round(Blessings.SHRINE_ATK * 100.0))], "", ""]
	var pick: int = await r.dialog.choose(who, "Miếu Ông Trường Con nè con. Người trong xóm hay ghé thắp nhang cầu bình an cho gà vịt, ruộng vườn.",
		options, details)
	if pick == 1:
		await _say(r, [[who, "Miếu nhỏ vậy chớ ông bà mình gìn giữ mấy đời rồi. Ai nuôi gà đá cũng ghé khấn trước khi ra sới."],
			[who, "Khấn thì khấn cho gà mạnh, chớ hổng phải khấn cho ăn gian người ta à nghen."]])
		return {"cancelled": true}
	if pick != 0:
		return {"cancelled": true}
	if Blessings.shrine_today():
		await _say(r, [[who, "Con khấn hồi nãy rồi. Ông nghe rồi, đừng lo."]])
		return {"cancelled": true}
	var n: int = Blessings.pray_shrine()
	Activities.mark_done(&"mieu_truong_con")
	r.air_fx.smoke(_fx_spot(r), 6)
	r.fx.emit(&"incense", _fx_spot(r))
	var lines: Array = [["", "Bạn cắm nén nhang, khấn Ông phù hộ cho %s mạnh khoẻ, ra sới đá hay." % _prayer()]]
	if n > 0:
		lines.append(["", "Đàn gà khoẻ hẳn ra (+%d Thể trạng mỗi con). Trận tới gà được Ông phù hộ." % int(Blessings.SHRINE_CONDITION)])
	else:
		lines.append(["", "Lòng nhẹ tênh. (Có gà rồi thì Ông phù hộ cho gà.)"])
	await _say(r, lines)
	return {"cancelled": false, "spend_minutes": 15}


# ================================================================== mua hàng tận gốc

## Hỏi mua một trong các mặt hàng của nơi source. Trả true nếu đã mua (tốn BUY_MINUTES).
static func _buy_source(r: Node, who: String, source: StringName) -> bool:
	var ids: Array[StringName] = Goods.sold_at(source)
	var options: Array = []
	var details: Array = []
	for id in ids:
		options.append("%s – %s/%s (còn %d)" % [Goods.display_name(id), GameState.money_text(TradeState.source_price(id)),
			Goods.unit(id), TradeState.source_left(id)])
		details.append("Chợ đang mua %s/%s %s. Đang có %d %s." % [GameState.money_text(TradeState.sell_price(id)), Goods.unit(id),
			Goods.trend_mark(id, GameState.day), TradeState.count(id), Goods.unit(id)])
	options.append("Thôi")
	details.append("")
	var icons: Array = []
	var previews: Array = []
	for id in ids:
		icons.append(ItemIcons.goods_icon(id))
		previews.append(ItemIcons.goods_icon(id, 112))
	var pick: int = await r.dialog.choose(who, "Mua tận gốc rẻ hơn ngoài chợ. Lấy món nào con?", options, details, -2, icons, previews)
	if pick < 0 or pick >= ids.size():
		return false
	var id: StringName = ids[pick]
	var left: int = TradeState.source_left(id)
	if left <= 0:
		await _say(r, [[who, "Bữa nay hết %s rồi con, mai ghé sớm nghen." % Goods.display_name(id)]])
		return false
	var price: int = TradeState.source_price(id)
	var qty: Array[int] = []
	for n in [1, 5, left]:
		if n <= left and n > 0 and not qty.has(n) and price * n <= GameState.money:
			qty.append(n)
	if qty.is_empty():
		await _say(r, [[who, "Một %s %s lận, con chưa đủ tiền." % [Goods.unit(id), GameState.money_text(price)]]])
		return false
	var q_opts: Array = []
	for n in qty:
		q_opts.append("%d %s – %s" % [n, Goods.unit(id), GameState.money_text(price * n)])
	q_opts.append("Thôi")
	var q: int = await r.dialog.choose(who, "%s %s/%s. Lấy bao nhiêu?" % [Goods.display_name(id), GameState.money_text(price), Goods.unit(id)], q_opts)
	if q < 0 or q >= qty.size():
		return false
	if not TradeState.buy_source(id, qty[q]):
		await _say(r, [[who, TradeState.last_error]])
		return false
	await _say(r, [["", "Mua %d %s %s (%s). Đem ra sạp hàng hoá ở chợ canh giá mà bán." % [qty[q], Goods.unit(id),
		Goods.display_name(id).to_lower(), GameState.money_text(price * qty[q])]]])
	return true


# ================================================================== ruộng muối

static func _ruong_muoi(r: Node) -> Dictionary:
	var done: bool = Activities.is_done(&"ruong_muoi")
	var pick: int = await r.dialog.choose(SALT_OWNER, "Nắng to vầy là muối kết hột đẹp lắm. Phụ chú cào muối hông con?",
		["Phụ cào muối (2 giờ)" + (" – mai quay lại" if done else ""), "Mua muối hột tận ruộng (5 phút)", "Thôi"],
		["Cào muối gom thành đống: mỗi đống %s, cứ %d đống chú chia 1 thúng muối." % [GameState.money_text(SALT_PAY_PER_HEAP), SALT_SHARE_EVERY],
		"Giá gốc hôm nay %s/thúng (chợ mua %s)." % [GameState.money_text(TradeState.source_price(&"muoi")),
			GameState.money_text(TradeState.sell_price(&"muoi"))], ""])
	if pick == 1:
		return {"cancelled": not await _buy_source(r, SALT_OWNER, &"ruong_muoi"), "spend_minutes": BUY_MINUTES}
	if pick != 0:
		return {"cancelled": true}
	if done:
		await _say(r, [[SALT_OWNER, "Ruộng cào sạch hột rồi con. Mai nắng lên lại kết muối, ghé phụ chú tiếp."]])
		return {"cancelled": true}
	var page: Dictionary = await r._play(SaltGame.new())
	if bool(page.get("cancelled", false)):
		await _say(r, [[SALT_OWNER, "Nắng quá hả con? Vô chòi uống miếng nước rồi về."]])
		return page
	Activities.mark_done(&"ruong_muoi")
	var heaps: int = int(page.get("heaps", 0))
	var share: int = heaps / SALT_SHARE_EVERY
	var reward: Dictionary = Activities.grant(heaps * SALT_PAY_PER_HEAP, heaps * 2)
	TradeState.add(&"muoi", share)
	var lines: Array = [[SALT_OWNER, "Cào được %d đống, giỏi! Tiền công nè." % heaps], ["", "Nhận %s." % Activities.reward_text(reward)]]
	if share > 0:
		lines.append(["", "Chú Ba chia thêm %d thúng muối hột – đem ra chợ bán." % share])
	await _say(r, lines)
	return {"cancelled": false, "heaps": heaps, "reward": reward, "salt": share}


# ================================================================== ruộng rau

static func _ruong_rau(r: Node) -> Dictionary:
	var done: bool = Activities.is_done(&"ruong_rau")
	var pick: int = await r.dialog.choose(VEG_OWNER, "Rau lên đều quá trời, cô hái hổng kịp. Phụ cô hông con?",
		["Phụ hái rau (1 tiếng rưỡi)" + (" – mai quay lại" if done else ""), "Mua rau sỉ tận ruộng (5 phút)", "Thôi"],
		["Hái rau chín: mỗi bó %s, cứ %d bó cô cho mang về 1 bó rau muống." % [GameState.money_text(VEG_PAY_PER_BUNCH), VEG_SHARE_EVERY],
		"Rau muống, cải ngọt, dưa leo giá gốc – đem ra chợ bán lại.", ""])
	if pick == 1:
		return {"cancelled": not await _buy_source(r, VEG_OWNER, &"ruong_rau"), "spend_minutes": BUY_MINUTES}
	if pick != 0:
		return {"cancelled": true}
	if done:
		await _say(r, [[VEG_OWNER, "Hái hết lứa chín rồi con. Mai rau lên lứa mới, ghé nghen."]])
		return {"cancelled": true}
	var page: Dictionary = await r._play(VegGame.new())
	if bool(page.get("cancelled", false)):
		await _say(r, [[VEG_OWNER, "Thôi để cô hái. Bữa nào rảnh ghé nghen con."]])
		return page
	Activities.mark_done(&"ruong_rau")
	var bunches: int = int(page.get("bunches", 0))
	var share: int = bunches / VEG_SHARE_EVERY
	var reward: Dictionary = Activities.grant(bunches * VEG_PAY_PER_BUNCH, bunches)
	TradeState.add(&"rau_muong", share)
	var lines: Array = [[VEG_OWNER, "Hái được %d bó, tay lẹ ghê!" % bunches], ["", "Nhận %s." % Activities.reward_text(reward)]]
	if share > 0:
		lines.append(["", "Cô Tám cho mang về %d bó rau muống." % share])
	await _say(r, lines)
	return {"cancelled": false, "bunches": bunches, "reward": reward}


# ================================================================== ao tôm

static func _ao_tom(r: Node) -> Dictionary:
	var done: bool = Activities.is_done(&"ao_tom")
	var pick: int = await r.dialog.choose(POND_OWNER, "Ao tôm nhà anh nè. Muốn kéo lưới thử tay hay mua tôm cá về bán?",
		["Thuê lưới kéo tôm – %s (1 giờ)" % GameState.money_text(NET_FEE) + (" – mai quay lại" if done else ""),
		"Mua tôm đất, cá rô tận ao (5 phút)", "Thôi"],
		["Lùa vợt bắt tôm, cá: bắt được bao nhiêu mang về bấy nhiêu (%d con tôm ≈ 1 ký, %d con cá ≈ 1 ký)." % [SHRIMP_PER_KG, FISH_PER_KG],
		"Tôm đất %s/ký, cá rô %s/ký giá gốc." % [GameState.money_text(TradeState.source_price(&"tom_dat")),
			GameState.money_text(TradeState.source_price(&"ca_ro"))], ""])
	if pick == 1:
		return {"cancelled": not await _buy_source(r, POND_OWNER, &"ao_tom"), "spend_minutes": BUY_MINUTES}
	if pick != 0:
		return {"cancelled": true}
	if done:
		await _say(r, [[POND_OWNER, "Kéo một lần thôi em, kéo hoài tôm nó sợ, hổng lớn."]])
		return {"cancelled": true}
	if GameState.money < NET_FEE:
		await _say(r, [[POND_OWNER, "Tiền thuê lưới %s lận, em chưa đủ." % GameState.money_text(NET_FEE)]])
		return {"cancelled": true}
	GameState.money -= NET_FEE
	var page: Dictionary = await r._play(ShrimpGame.new())
	if bool(page.get("cancelled", false)):
		GameState.money += NET_FEE
		await _say(r, [[POND_OWNER, "Hổng kéo nữa hả? Anh trả lại tiền lưới nè."]])
		return page
	Activities.mark_done(&"ao_tom")
	var shrimp: int = int(page.get("shrimp", 0))
	var fish: int = int(page.get("fish", 0))
	var kg_shrimp: int = shrimp / SHRIMP_PER_KG
	var kg_fish: int = fish / FISH_PER_KG
	if kg_shrimp == 0 and kg_fish == 0 and shrimp + fish > 0:
		kg_shrimp = 1 if shrimp >= fish else 0
		kg_fish = 0 if shrimp >= fish else 1
	TradeState.add(&"tom_dat", kg_shrimp)
	TradeState.add(&"ca_ro", kg_fish)
	var got: PackedStringArray = []
	if kg_shrimp > 0:
		got.append("%d ký tôm đất" % kg_shrimp)
	if kg_fish > 0:
		got.append("%d ký cá rô" % kg_fish)
	var lines: Array = [[POND_OWNER, "Bắt được %d con tôm, %d con cá. Được đó em!" % [shrimp, fish]]]
	lines.append(["", "Mang về %s. Ra sạp hàng hoá ở chợ bán liền cho tươi." % (", ".join(got) if not got.is_empty() else "… chưa đủ một ký nào")])
	await _say(r, lines)
	return {"cancelled": false, "shrimp": shrimp, "fish": fish}
