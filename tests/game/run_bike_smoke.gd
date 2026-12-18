extends SceneTree

## Smoke test độ xe + trường đua (2026-12-15): chỉ số phụ tùng, lưu/tải xe, tiệm Bảy Đen (độ trái 63, pô lửa, mua xe,
## thiếu tiền), World (trước tiệm sửa xe, trường đua thay nhà thờ, điểm tương tác), cuộc đua đối kháng chạy hết
## headless bằng autopilot (đường 1 với xe zin, đường 3 với mô-tô độ full + xả lửa), bỏ cuộc, thưởng/mở khóa đường.
## Chạy: godot --headless --path . --fixed-fps 60 -s res://tests/game/run_bike_smoke.gd

const BikeParts := preload("res://game/data/bike_parts.gd")
const BikeState := preload("res://game/sim/bike_state.gd")
const BrawlRace := preload("res://game/world/race/brawl_race.gd")
const ViewSettings := preload("res://game/world/view_settings.gd")
const TEST_VIEW: String = "user://test_bike_view.cfg"

var _failures: int = 0


func _check(condition: bool, label: String) -> void:
	print(("PASS  " if condition else "FAIL  ") + label)
	if not condition:
		_failures += 1


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	GameState.reset()
	_parts()
	_state_roundtrip()
	await _garage()
	_world_check()
	await _races()
	print("DONE failures=%d" % _failures)
	quit(1 if _failures > 0 else 0)


func _parts() -> void:
	var stock: Dictionary = BikeParts.stats(BikeParts.stock(&"dream"))
	_check(int(stock["speed"]) == 100 and not bool(stock["fire"]), "stock Dream: speed 100, no fire")
	var tuned: Dictionary = BikeParts.stock(&"dream")
	tuned["engine"] = &"trai_63"
	tuned["carb"] = &"bong_mai"
	tuned["exhaust"] = &"po_lua"
	tuned["tires"] = &"banh_gai"
	var s: Dictionary = BikeParts.stats(tuned)
	_check(int(s["speed"]) > 125 and int(s["accel"]) > 130 and bool(s["fire"]) and bool(s["loud"]) and bool(s["offroad"]),
		"trái 63 + bình bông mai + pô lửa + bánh gai: faster, punchier, fire/loud/offroad (%s)" % str(s))
	_check(BikeParts.top_kmh(s) > BikeParts.top_kmh(stock), "tuned top speed %d > stock %d km/h" % [int(BikeParts.top_kmh(s)), int(BikeParts.top_kmh(stock))])
	var all_ok: bool = true
	for slot in BikeParts.SLOTS:
		for id in BikeParts.part_ids(slot):
			var p: Dictionary = BikeParts.part(slot, id)
			all_ok = all_ok and String(p.get("name", "")) != ""
	_check(all_ok, "every part in every slot has a name")


func _state_roundtrip() -> void:
	BikeState.reset()
	BikeState.install(&"paint", BikeParts.part_ids(&"paint")[2])
	BikeState.add_model(&"wave")
	BikeState.install(&"exhaust", &"po_lua")
	BikeState.record_race(&"de_ruong", 2, 3)
	var d: Dictionary = BikeState.to_dict()
	BikeState.reset()
	BikeState.from_dict(d)
	_check(BikeState.bikes.size() == 2 and BikeState.active == 1 and StringName(BikeState.current()["exhaust"]) == &"po_lua",
		"bike garage saves/loads (2 bikes, active Wave with pô lửa)")
	_check(int(BikeState.record(&"de_ruong")["best"]) == 2, "race record saved")
	BikeState.from_dict({"bikes": [{"model": "khong_co"}], "active": 9})
	_check(BikeState.bikes.size() >= 1 and StringName(BikeState.current()["model"]) == &"dream", "bad save data falls back to stock Dream")
	BikeState.reset()


func _wait(frames: int) -> void:
	for i in range(frames):
		await process_frame


func _garage() -> void:
	BikeState.reset()
	GameState.money = 10000000
	var shop := GarageScreen.new()
	shop.work_time = 0.0
	root.add_child(shop)
	await _wait(2)
	shop.press(KEY_D)
	shop.press(KEY_D) # thẻ Trái
	_check(GarageScreen.TABS[shop.tab] == &"engine", "D twice → engine tab")
	var idx: int = BikeParts.part_ids(&"engine").find(&"trai_63")
	while shop.row != idx:
		shop.press(KEY_S)
	var before: int = GameState.money
	shop.press(KEY_E)
	await _wait(3)
	var price: int = int(BikeParts.part(&"engine", &"trai_63")["price"])
	_check(StringName(BikeState.current()["engine"]) == &"trai_63" and GameState.money == before - price,
		"độ trái 63: installed, paid %s" % GameState.money_text(price))
	shop.press(KEY_D)
	shop.press(KEY_D) # thẻ Pô
	idx = BikeParts.part_ids(&"exhaust").find(&"po_lua")
	while shop.row != idx:
		shop.press(KEY_S)
	shop.press(KEY_E)
	await _wait(3)
	_check(bool(BikeState.stats()["fire"]), "pô xăng lửa installed → fire flag")
	# mua xe: thiếu tiền
	GameState.money = 1000
	shop.tab = GarageScreen.TABS.find(&"buy")
	shop.row = BikeParts.MODEL_ORDER.find(&"moto")
	shop.press(KEY_E)
	await _wait(2)
	_check(BikeState.bikes.size() == 1 and GameState.money == 1000, "can't buy the Hạli 84 without money")
	GameState.money = 200000000
	shop.press(KEY_E)
	await _wait(2)
	_check(BikeState.bikes.size() == 2 and StringName(BikeState.current()["model"]) == &"moto", "bought the Hạli 84, riding it")
	shop.row = BikeParts.MODEL_ORDER.find(&"dream")
	shop.press(KEY_E)
	await _wait(2)
	_check(StringName(BikeState.current()["model"]) == &"dream" and StringName(BikeState.current()["engine"]) == &"trai_63",
		"switch back to the tuned Dream keeps its parts")
	var closed: Array = []
	shop.closed.connect(func(r: Dictionary) -> void: closed.append(r))
	shop.press(KEY_ESCAPE)
	await _wait(30)
	_check(closed.size() == 1 and int(closed[0]["spent"]) > 0 and (closed[0]["jobs"] as Array).size() == 3,
		"Esc closes the garage with the bill (%s)" % (str(closed[0]) if closed.size() > 0 else "-"))


func _world_check() -> void:
	ViewSettings.save_path = TEST_VIEW
	var world := World.new()
	root.add_child(world)
	_check(world.shop_front_parts.size() >= 8, "shop front rebuilt as separate y-sorted parts (%d)" % world.shop_front_parts.size())
	_check(world.racetrack_parts.size() == 2, "racetrack overlay + facade built")
	var ids: Array = []
	for it in World.INTERACTABLES:
		ids.append(it["id"])
	_check(&"garage" in ids and &"racetrack" in ids, "garage + racetrack are interactables")
	_check(World.PLACES.has(&"racetrack") and World.PLACES.has(&"garage"), "garage + racetrack on the map list")
	# xe đậu trước tiệm không được vẽ đè người chơi đứng trước (y lớn hơn)
	var bikes_ok: bool = true
	for part in world.shop_front_parts:
		if String(part.name).begins_with("bike"):
			bikes_ok = bikes_ok and part.position.y < 1900.0
	_check(bikes_ok, "parked bikes sort behind a player standing at the garage door")
	world.queue_free()


func _race(cid: StringName, scale: float, give_up: bool = false) -> Dictionary:
	var game: Node = BrawlRace.new()
	game.call("setup", cid, 5)
	game.set("autopilot", true)
	game.set("time_scale", scale)
	root.add_child(game)
	var out: Array = []
	game.connect("finished", func(r: Dictionary) -> void: out.append(r))
	var frames: int = 0
	while out.is_empty() and frames < 60 * 120:
		await process_frame
		frames += 1
		if give_up and frames == 90:
			game.call("press", &"cancel")
		if give_up and frames == 92:
			_check(bool(game.get("paused")) and out.is_empty(), "Esc opens the pause box instead of quitting at once")
			var t0: float = float(game.get("time"))
			await _wait(3)
			_check(float(game.get("time")) == t0, "race clock stands still while paused")
			game.call("press", &"resume")
			await _wait(3)
			_check(not bool(game.get("paused")) and float(game.get("time")) > t0, "Esc again / Tiếp tục resumes the race")
			game.call("press", &"cancel")
			game.call("press", &"quit")
	game.queue_free()
	await _wait(2)
	return out[0] if not out.is_empty() else {}


func _races() -> void:
	BikeState.reset()
	var r: Dictionary = await _race(&"de_ruong", 6.0)
	_check(not r.is_empty() and not bool(r["cancelled"]) and int(r["place"]) >= 1 and int(r["place"]) <= int(r["racers"]),
		"course 1 runs to the finish on autopilot (place %s/%s, %s s, KO %s, crashes %s, top %s km/h)" % [
		r.get("place"), r.get("racers"), r.get("time"), r.get("knockouts"), r.get("crashes"), r.get("top_kmh")])
	_check(float(r.get("top_kmh", 0.0)) > 100.0, "stock Dream reaches > 100 km/h in the race")
	var c: Dictionary = await _race(&"de_ruong", 4.0, true)
	_check(bool(c.get("cancelled", false)), "Bỏ cuộc in the pause box gives up the race")
	_check(not BrawlRace.unlocked(&"that_son") and BrawlRace.unlocked(&"de_ruong"), "course 3 locked at start, course 1 open")
	BikeState.record_race(&"de_ruong", 2, 1)
	_check(BrawlRace.unlocked(&"dua_song"), "top 3 on course 1 unlocks course 2")
	_check(BrawlRace.prize_for(&"de_ruong", 1, true) == 800000 and BrawlRace.prize_for(&"de_ruong", 1, false) == 80000
		and BrawlRace.prize_for(&"de_ruong", 4, true) == 0, "prize: full first time today, 1/10 replay, none outside top 3")
	# đường 3 với mô-tô độ full
	BikeState.add_model(&"moto")
	for pair in [[&"engine", &"trai_63"], [&"carb", &"bong_mai"], [&"exhaust", &"po_lua"], [&"tires", &"vo_tron"]]:
		BikeState.install(pair[0], pair[1])
	var game_r: Dictionary = await _race(&"that_son", 6.0)
	_check(not game_r.is_empty() and not bool(game_r["cancelled"]) and float(game_r["top_kmh"]) > 170.0,
		"course 3 at night with the tuned 250cc (place %s, top %s km/h, KO %s, crashes %s)" % [game_r.get("place"), game_r.get("top_kmh"), game_r.get("knockouts"), game_r.get("crashes")])
	_check(int(game_r.get("place", 99)) <= 3, "a fully tuned 250cc can podium on course 3")
	# mỗi ngày chỉ được ghi danh đua một lần
	_check(not BikeState.entered_on(5), "not entered a race on day 5 yet")
	BikeState.mark_entered(5)
	_check(BikeState.entered_on(5) and not BikeState.entered_on(6), "entered on day 5 blocks day 5 only, day 6 is free")
	var saved: Dictionary = BikeState.to_dict()
	BikeState.reset()
	_check(not BikeState.entered_on(5), "reset clears the daily race entry")
	BikeState.from_dict(saved)
	_check(BikeState.entered_on(5), "daily race entry survives save/load")
	BikeState.reset()
