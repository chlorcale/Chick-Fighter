extends SceneTree

## Smoke test đời sống mở rộng v6: vườn nhà (FarmState: cuốc/gieo/tưới/lớn theo ngày/mưa/hái/mọc lại), giá hàng hoá
## theo ngày (Goods tất định), kho + mua bán (TradeState: chợ, tận gốc, giới hạn gốc), phước (Blessings), thẻ xăm,
## lưu/tải + save cũ không có mục v6, định dạng interactables_v6, Liên tỉnh đá mỗi tối, các trang mini-game mới tự chơi
## (cào muối, hái rau, ao tôm, chùa Khmer, vườn, võng) và sạp hàng hoá (TradePanel).
## Không đụng save thật: user://test_v6_smoke*.cfg.
## Chạy: godot --headless --path . --fixed-fps 60 -s res://tests/game/run_v6_smoke.gd

const Activities := preload("res://game/world/activities.gd")
const Goods := preload("res://game/data/goods.gd")
const Fortunes := preload("res://game/data/fortunes.gd")
const FarmState := preload("res://game/sim/farm_state.gd")
const TradeState := preload("res://game/sim/trade_state.gd")
const Blessings := preload("res://game/sim/blessings.gd")
const InteractablesV6 := preload("res://game/world/interactables_v6.gd")
const Leagues := preload("res://game/story/story_leagues.gd")
const Tournaments := preload("res://game/data/tournaments.gd")
const Calendar := preload("res://game/data/calendar.gd")
const SaltGame := preload("res://game/world/minigames/salt_game.gd")
const VegGame := preload("res://game/world/minigames/veg_game.gd")
const ShrimpGame := preload("res://game/world/minigames/shrimp_game.gd")
const TempleGame := preload("res://game/world/minigames/temple_game.gd")
const GardenGame := preload("res://game/home/garden_game.gd")
const HammockGame := preload("res://game/home/hammock_game.gd")
const TradePanel := preload("res://game/ui/trade_panel.gd")
const RunnerV6 := preload("res://game/world/activity_runner_v6.gd")

const TEST_SAVE: String = "user://test_v6_smoke.cfg"
const TEST_WORLD_SAVE: String = "user://test_v6_smoke_world.cfg"

var _failures: int = 0


func _check(condition: bool, label: String) -> void:
	print(("PASS  " if condition else "FAIL  ") + label)
	if not condition:
		_failures += 1


func _initialize() -> void:
	GameState.save_path = TEST_SAVE
	Activities.save_path = TEST_WORLD_SAVE
	GameState.reset()
	_test_goods_prices()
	_test_farm()
	_test_trade()
	_test_blessings()
	_test_save_load()
	_test_interactables()
	_test_league_every_evening()
	_run_pages.call_deferred()


# =================================================================== giá

func _test_goods_prices() -> void:
	var same: bool = true
	var changes: int = 0
	for id in Goods.ORDER:
		for d in range(1, 30):
			if Goods.market_sell(id, d) != Goods.market_sell(id, d):
				same = false
			if not Goods.is_seed(id) and Goods.market_sell(id, d) != Goods.market_sell(id, d + 1):
				changes += 1
	_check(same, "prices are deterministic per (good, day)")
	_check(changes > 50, "market prices move from day to day (%d changes)" % changes)
	var ok_bounds: bool = true
	var ok_round: bool = true
	var ok_markup: bool = true
	var ok_source: bool = true
	for id in Goods.ORDER:
		for d in range(1, 60):
			var s: int = Goods.market_sell(id, d)
			var b: int = Goods.market_buy(id, d)
			var base: int = int(Goods.info(id)["base"])
			if not Goods.is_seed(id) and (s < base * 0.5 - 500 or s > base * 1.6 + 500):
				ok_bounds = false
			if s % Goods.ROUND_TO != 0 or b % Goods.ROUND_TO != 0:
				ok_round = false
			if not Goods.is_seed(id) and b < s:
				ok_markup = false
			var src: int = Goods.source_price(id, d)
			if src > 0 and src >= base:
				ok_source = false
	_check(ok_bounds, "produce/trade sell price stays within 50%–160% of base")
	_check(ok_round, "prices rounded to 500đ")
	_check(ok_markup, "market sells to you dearer than it buys from you")
	_check(ok_source, "source price is below base (buy cheap at source)")
	_check(Goods.source_price(&"muoi", 3) > 0 and Goods.source_price(&"ot", 3) == 0, "salt buyable at source, chili only grown")
	_check(Array(Goods.sold_at(&"ao_tom")) == [&"tom_dat", &"ca_ro"], "ao_tom sells shrimp + fish")
	# Có ngày bán lời khi mua gốc: giá chợ hôm nào đó > giá gốc.
	var profit: bool = false
	for d in range(1, 20):
		if Goods.market_sell(&"tom_dat", d) > Goods.source_price(&"tom_dat", 1):
			profit = true
	_check(profit, "buying shrimp at source can be sold at a profit on some day")
	_check(Goods.trend_mark(&"muoi", 5) in ["▲", "–", "▼"], "trend mark")
	var rain_days: int = 0
	for d in range(1, 101):
		if Goods.rains_on(d):
			rain_days += 1
	_check(rain_days > 5 and rain_days < 40, "rain ~20%% of nights (%d/100)" % rain_days)


# =================================================================== vườn

func _test_farm() -> void:
	FarmState.reset()
	TradeState.reset()
	_check(FarmState.plots.size() == FarmState.ROWS * FarmState.COLS and FarmState.ROWS == 3 and FarmState.COLS == 7, "garden is 3×7 (21 hand-drawn plots)")
	_check(FarmState.next_action(0) == &"till", "fresh plot → till")
	_check(not bool(FarmState.plant(0, &"hat_rau_muong")["ok"]), "can't plant untilled soil")
	_check(bool(FarmState.till(0)["ok"]) and FarmState.next_action(0) == &"plant", "till → plant next")
	_check(not bool(FarmState.plant(0, &"hat_rau_muong")["ok"]), "can't plant without seeds")
	TradeState.add(&"hat_rau_muong", 2)
	TradeState.add(&"hat_cai_ngot", 1)
	var p: Dictionary = FarmState.plant(0, &"hat_rau_muong")
	_check(bool(p["ok"]) and TradeState.count(&"hat_rau_muong") == 1 and FarmState.stage(0) == 0, "plant uses one seed packet, stage 0")
	_check(FarmState.next_action(0) == &"water", "planted → water")
	_check(bool(FarmState.water(0)["ok"]) and not bool(FarmState.water(0)["ok"]), "water once per day")
	# ngày không mưa để kiểm luống khô không lớn
	var dry_day: int = 2
	while Goods.rains_on(dry_day):
		dry_day += 1
	FarmState.new_day(dry_day)
	_check(int(FarmState.plot(0)["growth"]) == 1 and FarmState.stage(0) >= 1, "watered plot grows one day overnight")
	var r: Dictionary = FarmState.new_day(dry_day)
	_check(int(FarmState.plot(0)["growth"]) == 1 and int(r["dry"]) == 1, "unwatered plot doesn't grow (dry counted)")
	# mưa tự tưới
	var rain_day: int = 2
	while not Goods.rains_on(rain_day):
		rain_day += 1
	FarmState.new_day(rain_day)
	_check(bool(FarmState.plot(0)["watered"]), "rainy night waters planted plots")
	FarmState.water(0)
	FarmState.new_day(dry_day)
	FarmState.water(0)
	FarmState.new_day(dry_day)
	_check(FarmState.is_ripe(0) and FarmState.stage(0) == 4 and FarmState.next_action(0) == &"harvest", "rau muống ripe after 3 watered days")
	var h: Dictionary = FarmState.harvest(0)
	_check(bool(h["ok"]) and StringName(h["produce"]) == &"rau_muong" and TradeState.count(&"rau_muong") == int(h["qty"])
		and int(h["qty"]) >= 2, "harvest adds produce to goods (%d bó)" % int(h.get("qty", 0)))
	_check(bool(h["regrow"]) and int(FarmState.plot(0)["state"]) == FarmState.PLANTED and FarmState.stage(0) == 3,
		"rau muống regrows (stays planted)")
	for i in range(2):
		FarmState.water(0)
		FarmState.new_day(dry_day)
	_check(FarmState.is_ripe(0), "regrown after 2 more watered days")
	# cải ngọt: nhổ cả gốc
	FarmState.till(1)
	FarmState.plant(1, &"hat_cai_ngot")
	for i in range(4):
		FarmState.water(1)
		FarmState.new_day(dry_day)
	var h2: Dictionary = FarmState.harvest(1)
	_check(bool(h2["ok"]) and not bool(h2["regrow"]) and int(FarmState.plot(1)["state"]) == FarmState.TILLED, "cải ngọt harvested → back to tilled")
	# bình tưới
	FarmState.can_water = 0
	FarmState.till(2)
	_check(not bool(FarmState.water(2)["ok"]), "empty watering can refuses")
	FarmState.refill()
	_check(FarmState.can_water == FarmState.CAN_CAPACITY, "refill at the water jar")
	_check(FarmState.morning_line({"ripe": {"rau_muong": 1}, "rain": true}).contains("mưa"), "morning line mentions rain/ripe")
	# end_day của GameState gọi vườn
	FarmState.reset()
	FarmState.till(5)
	TradeState.add(&"hat_ot", 1)
	FarmState.plant(5, &"hat_ot")
	FarmState.water(5)
	var summary: Dictionary = GameState.end_day()
	_check(summary.has("farm") and int(FarmState.plot(5)["growth"]) == 1, "GameState.end_day grows the garden")


# =================================================================== mua bán

func _test_trade() -> void:
	TradeState.reset()
	Blessings.reset()
	GameState.money = 100000
	var price: int = TradeState.buy_price(&"hat_bi_do")
	_check(TradeState.buy(&"hat_bi_do", 2) and GameState.money == 100000 - price * 2 and TradeState.count(&"hat_bi_do") == 2,
		"buy seeds at the market")
	GameState.money = 0
	_check(not TradeState.buy(&"hat_bi_do", 1) and TradeState.last_error != "", "can't buy without money")
	GameState.money = 1000000
	var src: int = TradeState.source_price(&"muoi")
	_check(TradeState.buy_source(&"muoi", 5) and TradeState.count(&"muoi") == 5 and GameState.money == 1000000 - src * 5,
		"buy salt at source price")
	_check(TradeState.source_left(&"muoi") == TradeState.SOURCE_STOCK - 5, "source stock limited per day")
	_check(not TradeState.buy_source(&"muoi", TradeState.SOURCE_STOCK), "can't exceed daily source stock")
	_check(not TradeState.buy_source(&"ot", 1), "chili not sold at source")
	var each: int = TradeState.sell_price(&"muoi")
	var m0: int = GameState.money
	var got: int = TradeState.sell(&"muoi", 3)
	_check(got == each * 3 and GameState.money == m0 + got and TradeState.count(&"muoi") == 2, "sell salt at today's price")
	_check(TradeState.sell(&"muoi", 9) == 0, "can't sell more than owned")
	Blessings.light_incense()
	_check(TradeState.sell_price(&"muoi") >= each and Blessings.sell_bonus() > 0.0, "incense blessing raises sell price")
	Blessings.reset()
	_check(TradeState.summary().contains("Muối hột"), "goods summary")


func _test_blessings() -> void:
	Blessings.reset()
	_check(Blessings.lottery_luck() == 0.0 and Blessings.sell_bonus() == 0.0, "no blessing by default")
	Blessings.set_fortune(3, 2)
	_check(Blessings.fortune_today() and Blessings.sell_bonus() > 0.0 and Blessings.lottery_luck() > 0.0, "top fortune → bonus + luck")
	Blessings.set_fortune(4, 0)
	_check(Blessings.sell_bonus() == 0.0, "low fortune doesn't penalise")
	var c0: float = float(GameState.active_chicken()["condition"]) if not GameState.chickens.is_empty() else 0.0
	Blessings.pray_shrine()
	_check(Blessings.shrine_today() and Blessings.shrine_buff, "shrine prayer sets fight buff")
	if GameState.stage >= GameState.Stage.TUTORIAL and not GameState.chickens.is_empty():
		_check(float(GameState.active_chicken()["condition"]) >= c0, "shrine prayer adds condition")
	_check(Blessings.consume_fight_buff() and not Blessings.shrine_buff, "fight buff consumed once")
	_check(Fortunes.count() == Blessings.FORTUNE_COUNT and Fortunes.slip_text(1).contains("Quẻ"), "fortune sticks (%d)" % Fortunes.count())
	var tiers: Dictionary = {}
	for s in Fortunes.STICKS:
		tiers[int(s["tier"])] = true
	_check(tiers.size() == 3, "fortunes have all three tiers")
	Blessings.reset()


# =================================================================== lưu / tải

func _test_save_load() -> void:
	GameState.reset()
	FarmState.till(3)
	TradeState.add(&"hat_dua_leo", 1)
	FarmState.plant(3, &"hat_dua_leo")
	FarmState.water(3)
	TradeState.add(&"tom_dat", 4)
	TradeState.total_sold = 12345
	Blessings.set_fortune(7, 2)
	Blessings.shrine_buff = true
	GameState.save()
	FarmState.reset()
	TradeState.reset()
	Blessings.reset()
	_check(GameState.load_save(), "save loads")
	_check(int(FarmState.plot(3)["state"]) == FarmState.PLANTED and StringName(FarmState.plot(3)["crop"]) == &"dua_leo"
		and bool(FarmState.plot(3)["watered"]), "garden restored from save")
	_check(TradeState.count(&"tom_dat") == 4 and TradeState.total_sold == 12345, "goods restored from save")
	_check(Blessings.fortune_number == 7 and Blessings.fortune_tier == 2 and Blessings.shrine_buff, "blessings restored from save")
	# save cũ: không có mục [farm]/[trade]/[blessing]
	var cfg := ConfigFile.new()
	cfg.load(TEST_SAVE)
	for sec in ["farm", "trade", "blessing"]:
		if cfg.has_section(sec):
			cfg.erase_section(sec)
	cfg.save(TEST_SAVE)
	TradeState.add(&"muoi", 3)
	_check(GameState.load_save(), "old save (no v6 sections) loads")
	_check(FarmState.counts()["untilled"] == FarmState.ROWS * FarmState.COLS and TradeState.total_units(true) == 0
		and not Blessings.shrine_buff, "old save → empty garden, empty goods, no blessing")
	DirAccess.remove_absolute(ProjectSettings.globalize_path(TEST_SAVE))


func _test_interactables() -> void:
	var ok: bool = true
	var ids: Array = []
	for it in InteractablesV6.ITEMS:
		if not (it.has("id") and it.has("pos") and it.has("radius") and it.has("label")):
			ok = false
		if not (it["id"] is StringName and it["pos"] is Vector2 and it["radius"] is float and it["label"] is String):
			ok = false
		if it.has("hint") and not Activities.DAILY.has(StringName(it["hint"])):
			ok = false
		ids.append(it["id"])
	_check(ok, "interactables_v6 entries match World.INTERACTABLES format (hints are Activities ids)")
	for id in [&"farm_house", &"cho_hang_hoa", &"chua_khmer", &"mieu_truong_con", &"ruong_muoi", &"ruong_rau", &"ao_tom"]:
		_check(ids.has(id) and InteractablesV6.PLACES.has(id), "interactable + place: %s" % id)
	for id in RunnerV6.IDS:
		_check(Calendar.TIME_COSTS.has(id), "time cost defined: %s" % id)


func _test_league_every_evening() -> void:
	_check(Leagues.every_evening(&"lien_tinh") and not Leagues.every_evening(&"olympic"), "Liên tỉnh any round on its days, Olympic weekends")
	_check(Leagues.round_weekday(&"lien_tinh", 0) == -1 and Leagues.match_days_text(&"lien_tinh") == "Thứ 2, Thứ 4, Thứ 6",
		"Liên tỉnh plays Mon/Wed/Fri (%s)" % Leagues.match_days_text(&"lien_tinh"))
	_check(Leagues.round_weekday(&"olympic", 0) == 5 and Leagues.round_weekday(&"olympic", 4) == 6, "Olympic keeps Sat/Sun rounds")
	_check(Tournaments.info(&"lien_tinh")["weekdays"] == [0, 2, 4] and Leagues.rounds_per_evening(&"lien_tinh") == 1
		and Leagues.retry_round(&"lien_tinh") and not Leagues.retry_round(&"olympic"), "Liên tỉnh: T2/T4/T6, one round per evening, retry on loss")


# =================================================================== trang mini-game

func _run_page(page: Node, label: String, shorten: bool = true) -> Dictionary:
	page.set("autopilot", true)
	root.add_child(page)
	var waiter: Array = [null]
	var co := func() -> void:
		waiter[0] = await page.call("run")
	co.call()
	var frames: int = 0
	var shortened: bool = false
	while waiter[0] == null and frames < 60 * 40:
		await process_frame
		frames += 1
		if shorten and not shortened and bool(page.get("running")) and float(page.get("time_left")) > 4.0:
			page.set("time_left", 4.0)
			shortened = true
	var r: Dictionary = waiter[0] if waiter[0] is Dictionary else {}
	_check(not r.is_empty(), "%s page finishes (%d frames): %s" % [label, frames, str(r)])
	page.queue_free()
	await process_frame
	return r


func _run_pages() -> void:
	GameState.reset()
	GameState.set_time(GameState.day, 9 * 60)
	var salt: Dictionary = await _run_page(SaltGame.new(), "salt (cào muối)")
	_check(not bool(salt.get("cancelled", true)) and salt.has("heaps"), "salt result has heaps (%d)" % int(salt.get("heaps", -1)))
	var veg: Dictionary = await _run_page(VegGame.new(), "veg (hái rau)")
	_check(not bool(veg.get("cancelled", true)) and int(veg.get("bunches", 0)) > 0, "veg autopilot picks bunches (%d)" % int(veg.get("bunches", 0)))
	var shrimp: Dictionary = await _run_page(ShrimpGame.new(), "shrimp (ao tôm)")
	_check(not bool(shrimp.get("cancelled", true)) and shrimp.has("shrimp") and shrimp.has("fish"), "shrimp result has catch")
	var khmer: Node = TempleGame.new()
	khmer.set("page_name", "khmer")
	khmer.set("stick_number", 12)
	khmer.set("fortune", Fortunes.slip_text(12))
	var kr: Dictionary = await _run_page(khmer, "khmer temple (xin xăm)", false)
	_check(String(kr.get("fortune", "")).contains("\n") and int(kr.get("incense", 0)) == 3, "khmer xin xăm returns numbered fortune")
	# vườn: tự cuốc → gieo → tưới luống 0
	FarmState.reset()
	TradeState.reset()
	TradeState.add(&"hat_rau_muong", 1)
	var t0: int = GameState.minutes
	var g: Dictionary = await _run_page(GardenGame.new(), "garden", false)
	_check(int(FarmState.plot(0)["state"]) == FarmState.PLANTED and bool(FarmState.plot(0)["watered"]) and int(g.get("actions", 0)) == 3,
		"garden: tilled, planted, watered plot 0")
	_check(GameState.minutes - t0 == 5 + 2 + 2, "garden actions spend game time (%d min)" % (GameState.minutes - t0))
	# võng: giữ phím cho qua giờ, không qua 22:50
	var t1: int = GameState.minutes
	var h: Dictionary = await _run_page(HammockGame.new(), "hammock", false)
	_check(int(h.get("minutes", 0)) > 5 and GameState.minutes == t1 + int(h["minutes"]), "hammock fast-forwards time (%d min)" % int(h.get("minutes", 0)))
	GameState.set_time(GameState.day, 22 * 60 + 45)
	var h2: Dictionary = await _run_page(HammockGame.new(), "hammock late", false)
	_check(GameState.minutes <= HammockGame.STOP_AT and bool(h2.get("stopped", false)), "hammock stops at 22:50 (now %s)" % GameState.time_text())
	await _test_trade_panel()
	print("V6 SMOKE: %s (%d failures)" % ["PASS" if _failures == 0 else "FAIL", _failures])
	GameState.save_path = GameState.SAVE_PATH
	Activities.save_path = Activities.SAVE_PATH
	quit(1 if _failures > 0 else 0)


func _test_trade_panel() -> void:
	TradeState.reset()
	TradeState.add(&"rau_muong", 3)
	GameState.money = 50000
	var panel: CanvasLayer = TradePanel.new()
	root.add_child(panel)
	var waiter: Array = [null]
	var co := func() -> void:
		waiter[0] = await panel.call("run")
	co.call()
	await process_frame
	_check(panel.call("tab") == &"sell" and panel.call("current_id") == &"rau_muong", "trade panel opens on sell tab with produce")
	var each: int = TradeState.sell_price(&"rau_muong")
	panel.call("press", &"confirm")   # chọn rau muống
	await process_frame
	panel.call("press", &"confirm")   # bán 1
	await process_frame
	_check(TradeState.count(&"rau_muong") == 2 and GameState.money == 50000 + each, "panel sells one bunch")
	panel.call("press", &"right")     # sạp hạt giống
	await process_frame
	_check(panel.call("tab") == &"seed", "A/D switches to seeds tab")
	panel.call("press", &"confirm")   # hạt rau muống
	await process_frame
	panel.call("press", &"confirm")   # mua 1
	await process_frame
	_check(TradeState.count(&"hat_rau_muong") == 1, "panel buys a seed packet")
	panel.call("press", &"cancel")
	for i in range(5):
		await process_frame
	_check(waiter[0] is Dictionary and bool(waiter[0]["traded"]), "panel closes with traded = true")
	panel.queue_free()
