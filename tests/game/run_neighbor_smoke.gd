extends SceneTree
@warning_ignore_start("integer_division") # chia nguyên có chủ ý (ô lưới, nhịp, frame…)

## Smoke test NHÀ BÊN CẠNH & VƯỜN RAU (game/home/neighbor_scene.gd, art NhaKeBen_VuonRau.aseprite + CayTrong_GiaiDoan):
## dữ liệu tự sinh khớp FarmState (3×7 = 21 ô đất vẽ tay), ảnh nạp được (lọc NEAREST), mọi ô đất / điểm tương tác đi bộ
## tới được (BFS bằng va chạm thật của WorldPlayer, từ cổng vườn qua hiên vô tới trong nhà), đi bằng phím thật, cuốc →
## gieo → tưới bằng phím E thật (đất chưa cuốc có cỏ dại → đất khô → đất ướt, cây giai đoạn 0), [K] đổi hạt, qua ngày
## (FarmState.new_day) cây lớn đúng giai đoạn 1..4 + đất khô lại, hái vô kho (TradeState) + mọc lại, bình tưới cạn → múc ở
## giếng, y-sort cây (gốc cây), lớp trên làm trong, võng trong cảnh (người nằm, võng đong đưa, giữ phím cho qua giờ,
## tự dậy 22:50), sọt bán rau, giường (trả sleep), cổng / Esc về (trả kết quả), save cũ 4×6 dồn về 3×7, camera không ra
## ngoài nét vẽ, và nối với main.gd thật (farm_house → cảnh → về xóm; giường → sang ngày).
## Không đụng save thật: user://test_neighbor_*.cfg.
## Chạy: godot --headless --path . --fixed-fps 60 -s res://tests/game/run_neighbor_smoke.gd

const NeighborScene := preload("res://game/home/neighbor_scene.gd")
const Data := preload("res://game/home/neighbor_house_data.gd")
const FarmState := preload("res://game/sim/farm_state.gd")
const TradeState := preload("res://game/sim/trade_state.gd")
const Goods := preload("res://game/data/goods.gd")
const HammockGame := preload("res://game/home/hammock_game.gd")
const HomeState := preload("res://game/home/home_state.gd")
const Activities := preload("res://game/world/activities.gd")

var _failures: int = 0
var _scene: Node2D
var _main: Node
var _auto_dialog: bool = true
var _dlg_choice: int = 0
var _frame: int = 0


func _check(condition: bool, label: String) -> void:
	print(("PASS  " if condition else "FAIL  ") + label)
	if not condition:
		_failures += 1


func _initialize() -> void:
	GameState.save_path = "user://test_neighbor_smoke.cfg"
	HomeState.save_path = "user://test_neighbor_home.cfg"
	Activities.save_path = "user://test_neighbor_world.cfg"
	_main_flow.call_deferred()


## Tự bấm qua hội thoại: câu thoại → tiếp; lựa chọn → _dlg_choice.
func _process(_delta: float) -> bool:
	_frame += 1
	if not _auto_dialog or _frame % 3 != 0:
		return false
	var dialog: DialogBox = _current_dialog()
	if dialog == null:
		return false
	if dialog._mode == 1:
		dialog._text.visible_ratio = 1.0
		dialog._advanced.emit()
	elif dialog._mode == 2:
		dialog._chosen.emit(_dlg_choice)
	elif dialog._mode == 3:
		dialog._named.emit("")
	return false


func _current_dialog() -> DialogBox:
	if _main != null and is_instance_valid(_main) and _main.get("dialog") != null:
		return _main.get("dialog")
	if _scene != null and is_instance_valid(_scene):
		return _scene.get("dialog")
	return null


func _frames(n: int) -> void:
	for i in range(n):
		await process_frame


func _until(cond: Callable, max_frames: int = 600) -> bool:
	for i in range(max_frames):
		if cond.call():
			return true
		await process_frame
	return bool(cond.call())


func _reset_state() -> void:
	GameState.reset()
	HomeState.reset()
	FarmState.reset()
	TradeState.reset()
	GameState.stage = GameState.Stage.TUTORIAL
	GameState.set_time(1, 8 * 60)


func _spawn() -> Node2D:
	if _scene != null and is_instance_valid(_scene):
		_scene.queue_free()
		await process_frame
	_scene = NeighborScene.new()
	root.add_child(_scene)
	await _frames(2)
	return _scene


func _player() -> WorldPlayer:
	return _scene.get("player") as WorldPlayer


func _key(code: Key) -> void:
	var ev := InputEventKey.new()
	ev.physical_keycode = code
	ev.keycode = code
	ev.pressed = true
	Input.parse_input_event(ev)
	await _frames(2)
	var ev2 := ev.duplicate() as InputEventKey
	ev2.pressed = false
	Input.parse_input_event(ev2)
	await _frames(1)


## Chờ động tác (vung dụng cụ) xong.
func _settle() -> void:
	await _until(func() -> bool: return float(_scene.get("_act_t")) <= 0.0 and not bool(_scene.get("busy")), 120)
	await _frames(1)


## Ngày khô (không mưa) kể từ d.
func _dry_day(d: int) -> int:
	while Goods.rains_on(d):
		d += 1
	return d


func _main_flow() -> void:
	_reset_state()
	_test_data()
	await _spawn()
	_test_build()
	_test_reachability()
	await _test_walk_keys()
	await _test_farming_keys()
	await _test_days_and_harvest()
	await _test_watering_can()
	_test_above_and_zoom()
	await _test_hammock()
	await _test_sale()
	await _test_session_exits()
	_test_migration()
	await _test_main_integration()
	print("NEIGHBOR SMOKE: %s (%d failures)" % ["PASS" if _failures == 0 else "FAIL", _failures])
	GameState.save_path = GameState.SAVE_PATH
	quit(1 if _failures > 0 else 0)


# =================================================================== dữ liệu + ảnh

func _test_data() -> void:
	_check(Data.PLOTS.size() == 21 and Data.PLOT_ROWS == FarmState.ROWS and Data.PLOT_COLS == FarmState.COLS
		and FarmState.plots.size() == Data.PLOTS.size(), "21 hand-drawn plots = FarmState %d×%d" % [FarmState.ROWS, FarmState.COLS])
	var aligned: bool = true
	for i in range(Data.PLOTS.size()):
		var r: Rect2i = Data.PLOTS[i]
		var row: int = i / Data.PLOT_COLS
		var col: int = i % Data.PLOT_COLS
		if r.size != Vector2i(32, 32) or r.position.x != Data.PLOTS[row * Data.PLOT_COLS].position.x + col * 32 \
				or r.position.y != Data.PLOTS[col].position.y + (Data.PLOTS[Data.PLOT_COLS].position.y - Data.PLOTS[0].position.y) * row:
			aligned = false
	_check(aligned, "plots are 32×32, row-major (row top→bottom, col left→right)")
	_check(Data.HAMMOCK_ZONES.size() == 1 and Data.SALE_ZONES.size() == 1 and Data.WATER_ZONES.size() == 2 and Data.EXIT_ZONES.size() == 2,
		"interact zones from 07_Interact: hammock, sale crate, 2 water spots, 2 exits")
	_check(Data.GUIDE_HEIGHT == 57 and is_equal_approx(NeighborScene.PLAYER_SCALE * 43.0, 57.0 + 1.0 / 3.0),
		"guide figure 57 px → player ×4/3 like the main house")
	var tex_ok: bool = true
	for f in ["ground.png", "collision.png", "crops/crops.png", "crops/soil.png", "crops/weeds.png"]:
		if load(Data.ART + f) == null:
			tex_ok = false
			print("   missing ", f)
	for e in Data.OBJECTS + Data.ABOVE:
		if load(Data.ART + String(e["tex"])) == null:
			tex_ok = false
			print("   missing ", e["tex"])
	_check(tex_ok, "all neighbor textures load (%d objects, %d above)" % [Data.OBJECTS.size(), Data.ABOVE.size()])
	var crops_ok: bool = true
	for id in Goods.CROPS:
		if not Data.CROP_ROW.has(id):
			crops_ok = false
			print("   no art row for ", id)
	_check(crops_ok, "every crop in Goods.CROPS has a growth-stage row in crops.png")
	var sheet: Texture2D = load(Data.ART + "crops/crops.png")
	_check(sheet != null and sheet.get_width() == Data.CROP_CELL.x * 5 and sheet.get_height() == Data.CROP_CELL.y * Data.CROP_ROW.size(),
		"crop atlas 5 stages × %d crops of 32×48" % Data.CROP_ROW.size())
	var icons_ok: bool = true
	for id in Data.HAND_DRAWN:
		if load(Data.ART + "crops/icon_%s.png" % String(id)) == null:
			icons_ok = false
	for id in [&"ca_chua", &"hanh_la", &"hat_ca_chua", &"hat_hanh_la"]:
		if not ResourceLoader.exists(Goods.icon_path(id)):
			icons_ok = false
	_check(icons_ok, "harvest icons + new goods icons (cà chua, hành lá + seed packets)")
	_check(not Goods.crop(&"ca_chua").is_empty() and Goods.crop_of_seed(&"hat_hanh_la") == &"hanh_la"
		and Goods.ORDER.has(&"hat_ca_chua"), "new crops cà chua / hành lá are buyable seeds")
	var no_predrawn: bool = true
	for e in Data.OBJECTS:
		if String(e["name"]).begins_with("luong_"):
			no_predrawn = false
	_check(no_predrawn, "pre-drawn vegetables on the plots are not exported (game draws real crops)")


func _test_build() -> void:
	_check(_scene.texture_filter == CanvasItem.TEXTURE_FILTER_NEAREST, "scene draws pixel-perfect (NEAREST)")
	var p: WorldPlayer = _player()
	_check(p.position == NeighborScene.SPAWN and not p._blocked_at(p.position), "player spawns inside the garden gate, not stuck")
	_check(is_equal_approx(p.scale.x, NeighborScene.PLAYER_SCALE), "player scaled ×4/3")
	var actors: Node2D = _scene.get_node(^"Actors")
	_check(actors.y_sort_enabled and actors.get_node_or_null(^"gieng_nuoc") != null and actors.get_node_or_null(^"bu_nhin_non_la") != null
		and actors.get_node_or_null(^"Hammock") != null, "y-sorted actors: well, scarecrow, hammock, furniture")
	var well: Node2D = actors.get_node(^"gieng_nuoc")
	_check(well.y_sort_enabled or well.position.y > 500.0, "well sorts by its base (sliced or base y)")
	var base_ok: bool = true
	for i in range(Data.PLOTS.size()):
		var holder: Node2D = actors.get_node(NodePath("crop_%d" % i))
		if holder == null or int(holder.position.y) != Data.PLOTS[i].position.y + NeighborScene.PLANT_BASE:
			base_ok = false
	_check(base_ok, "crop sprites y-sort at the plant base (plot top + %d)" % NeighborScene.PLANT_BASE)
	var all_untilled: bool = true
	for i in range(Data.PLOTS.size()):
		var v: Dictionary = _scene.call("plot_view", i)
		if int(v["soil"]) != 2 or int(v["stage"]) != -1:
			all_untilled = false
	_check(all_untilled, "fresh garden: every plot shows hard soil with weeds, no crops")


# =================================================================== đi bộ tới được

func _stand_ok(solid: PackedByteArray, fx: int, fy: int) -> bool:
	var w: int = Data.SIZE.x
	var h: int = Data.SIZE.y
	for yy in range(fy - WorldPlayer.FOOT_HEIGHT, fy + 1, 2):
		for xx in [fx - WorldPlayer.FOOT_HALF_WIDTH, fx - 2, fx, fx + 2, fx + WorldPlayer.FOOT_HALF_WIDTH - 1]:
			if xx < 0 or yy < 0 or xx >= w or yy >= h or solid[yy * w + xx] == 1:
				return false
	return true


func _reach_grid() -> Dictionary:
	var w: int = Data.SIZE.x
	var h: int = Data.SIZE.y
	var solid := PackedByteArray()
	solid.resize(w * h)
	for y in range(h):
		for x in range(w):
			solid[y * w + x] = 1 if _scene.call("is_blocked", x, y) else 0
	var seen: Dictionary = {}
	var start := Vector2i(NeighborScene.SPAWN)
	start -= Vector2i(start.x % 2, start.y % 2)   # lưới toạ độ chẵn
	var queue: Array[Vector2i] = [start]
	seen[start] = true
	var head: int = 0
	while head < queue.size():
		var p: Vector2i = queue[head]
		head += 1
		for d in [Vector2i(2, 0), Vector2i(-2, 0), Vector2i(0, 2), Vector2i(0, -2)]:
			var n: Vector2i = p + d
			if seen.has(n) or not _stand_ok(solid, n.x, n.y):
				continue
			seen[n] = true
			queue.append(n)
	return seen


var _reach: Dictionary = {}


func _test_reachability() -> void:
	_reach = _reach_grid()
	_check(_reach.size() > 5000, "walkable area from the gate (%d cells)" % _reach.size())
	_check(_reach.has(Vector2i(500, 300)) and _reach.has(Vector2i(250, 330)),
		"porch and house interior reachable from the garden (porch ↔ garden path open)")
	var leak: bool = false
	for p in _reach:
		if not Rect2(Data.CONTENT).has_point(Vector2(p)):
			leak = true
	_check(not leak, "walkable area stays inside the drawn art")
	# mỗi ô đất: có chỗ đứng tới được mà target_plot() chọn đúng ô đó
	var plots_ok: int = 0
	for i in range(Data.PLOTS.size()):
		if _stand_for_plot(i) != Vector2(-1, -1):
			plots_ok += 1
	_check(plots_ok == Data.PLOTS.size(), "every plot can be targeted from a reachable spot (%d/%d)" % [plots_ok, Data.PLOTS.size()])
	var ids: Dictionary = {}
	for it in _scene.call("interactables"):
		ids[StringName(it["id"])] = false
	for p in _reach:
		if (p.x + p.y) % 4 != 0:
			continue
		var it: Dictionary = _scene.call("nearest_interactable", Vector2(p))
		if not it.is_empty():
			ids[StringName(it["id"])] = true
	var missing: Array = []
	for id in ids:
		if not ids[id]:
			missing.append(id)
	_check(missing.is_empty(), "every interactable reachable (%d ids; missing %s)" % [ids.size(), str(missing)])


## Chỗ đứng tới được (dưới / trên / trái / phải ô, nhìn vô ô) mà target_plot() == i. (-1,-1) nếu không có.
func _stand_for_plot(i: int) -> Vector2:
	var r := Rect2(Data.PLOTS[i])
	var c: Vector2 = r.get_center()
	var tries: Array = [[Vector2(c.x, r.end.y + 6), Vector2i(0, -1)], [Vector2(c.x, r.position.y - 2), Vector2i(0, 1)],
		[Vector2(c.x, r.end.y + 4), Vector2i(0, -1)], [Vector2(r.position.x - 6, c.y + 6), Vector2i(1, 0)]]
	for t in tries:
		var p: Vector2 = t[0]
		var q := Vector2i(int(p.x) - int(p.x) % 2, int(p.y) - int(p.y) % 2)
		for dq in [Vector2i.ZERO, Vector2i(2, 0), Vector2i(0, 2), Vector2i(-2, 0), Vector2i(0, -2)]:
			if not _reach.has(q + dq):
				continue
			_scene.call("teleport", Vector2(q + dq), t[1])
			if int(_scene.call("target_plot")) == i:
				return Vector2(q + dq)
	return Vector2(-1, -1)


func _test_walk_keys() -> void:
	_scene.call("teleport", NeighborScene.SPAWN, Vector2i(0, -1))
	var p: WorldPlayer = _player()
	var y0: float = p.position.y
	Input.action_press(&"p1_jump")
	await _frames(40)
	Input.action_release(&"p1_jump")
	await _frames(2)
	_check(p.position.y < y0 - 20.0, "W walks up into the garden (%.0f → %.0f)" % [y0, p.position.y])


# =================================================================== trồng bằng phím thật

func _test_farming_keys() -> void:
	GameState.set_time(1, 8 * 60)
	FarmState.reset()
	TradeState.reset()
	TradeState.add(&"hat_ca_chua", 2)
	var i: int = 7   # luống 2, ô đầu
	var stand: Vector2 = _stand_for_plot(i)
	_check(stand != Vector2(-1, -1), "found a spot in front of plot %d" % i)
	await _frames(2)
	_check(String(_scene.get("_prompt").text).begins_with("[E] Cuốc đất"), "prompt: [E] Cuốc đất… (%s)" % _scene.get("_prompt").text)
	var t0: int = GameState.minutes
	await _key(KEY_E)
	await _settle()
	var v: Dictionary = _scene.call("plot_view", i)
	_check(int(FarmState.plot(i)["state"]) == FarmState.TILLED and int(v["soil"]) == 0 and not (_scene.get("_weeds")[i] as Sprite2D).visible,
		"E tills: dry loose soil, weeds gone")
	_check(GameState.minutes - t0 == int(FarmState.ACTION_MINUTES[&"till"]), "tilling spends 5 min")
	await _key(KEY_E)
	await _settle()
	v = _scene.call("plot_view", i)
	var crop: Sprite2D = _scene.call("crop_sprite", i)
	_check(int(FarmState.plot(i)["state"]) == FarmState.PLANTED and StringName(v["crop"]) == &"ca_chua" and int(v["stage"]) == 0
		and crop.visible and int(crop.region_rect.position.y) == int(Data.CROP_ROW[&"ca_chua"]) * Data.CROP_CELL.y
		and int(crop.region_rect.position.x) == 0, "E plants tomato: stage-0 sprite (atlas row %d)" % int(Data.CROP_ROW[&"ca_chua"]))
	_check(TradeState.count(&"hat_ca_chua") == 1, "planting uses one seed packet")
	await _key(KEY_E)
	await _settle()
	v = _scene.call("plot_view", i)
	_check(bool(FarmState.plot(i)["watered"]) and int(v["soil"]) == 1 and FarmState.can_water == FarmState.CAN_CAPACITY - 1,
		"E waters: wet soil, can %d/%d" % [FarmState.can_water, FarmState.CAN_CAPACITY])
	var acts: int = int(_scene.get("_actions"))
	await _key(KEY_E)
	await _settle()
	_check(int(_scene.get("_actions")) == acts and String(_scene.call("last_toast")) != "", "E on a watered growing plot does nothing (hint shown)")
	_check(GameState.minutes - t0 == 5 + 2 + 2, "till + plant + water = 9 game minutes (%d)" % (GameState.minutes - t0))
	# K đổi hạt
	TradeState.add(&"hat_rau_muong", 1)
	var s0: StringName = _scene.call("seed_in_hand")
	await _key(KEY_K)
	var s1: StringName = _scene.call("seed_in_hand")
	_check(s0 != s1 and s1 != &"", "K cycles the seed in hand (%s → %s)" % [s0, s1])


func _test_days_and_harvest() -> void:
	var i: int = 7
	var d: int = 2
	var stages: Array = [int(_scene.call("plot_view", i)["stage"])]
	var soil_dry_next_day: bool = true
	for k in range(6):
		d = _dry_day(d + 1)
		FarmState.new_day(d)
		_scene.call("refresh_plots")
		if int(_scene.call("plot_view", i)["soil"]) != 0:
			soil_dry_next_day = false
		stages.append(int(_scene.call("plot_view", i)["stage"]))
		FarmState.water(i)
	_scene.call("refresh_plots")
	_check(soil_dry_next_day, "soil is dry again every morning (needs watering)")
	var monotonic: bool = true
	for k in range(1, stages.size()):
		if int(stages[k]) < int(stages[k - 1]):
			monotonic = false
	_check(monotonic and stages.has(1) and stages.has(2) and stages.has(3) and int(stages.back()) == 4,
		"tomato grows through stages 0→4 over 6 watered days %s" % str(stages))
	var crop: Sprite2D = _scene.call("crop_sprite", i)
	_check(int(crop.region_rect.position.x) == 4 * Data.CROP_CELL.x, "ripe sprite = stage-4 column")
	var _stand: Vector2 = _stand_for_plot(i)
	await _frames(2)
	_check(String(_scene.get("_prompt").text).begins_with("[E] Hái"), "prompt: [E] Hái cà chua (%s)" % _scene.get("_prompt").text)
	var before: int = TradeState.count(&"ca_chua")
	await _key(KEY_E)
	await _settle()
	var got: int = TradeState.count(&"ca_chua") - before
	var harvested: Dictionary = _scene.get("_harvested")
	_check(got >= 2 and got <= 3 and int(harvested.get(&"ca_chua", 0)) == got, "E harvests %d kg tomatoes into inventory" % got)
	_check(int(_scene.call("plot_view", i)["stage"]) == 3, "tomato regrows (back to stage 3)")
	# ô cạnh: rau muống (vẽ tay) lớn tới chín; dưa leo (art cũ) cũng có hàng
	_check(int(Data.CROP_ROW[&"dua_leo"]) >= Data.HAND_DRAWN.size(), "old crops (dưa leo, bí đỏ, khổ qua) fall back to the old strips")


func _test_watering_can() -> void:
	var i: int = 8
	FarmState.till(i)
	TradeState.add(&"hat_hanh_la", 1)
	FarmState.plant(i, &"hat_hanh_la")
	FarmState.can_water = 0
	var r: Dictionary = _scene.call("act_on_plot", i)
	await _settle()
	_check(not bool(r["ok"]) and not bool(FarmState.plot(i)["watered"]), "empty can can't water")
	_scene.call("refresh_plots")
	var v: Dictionary = _scene.call("plot_view", i)
	_check(StringName(v["crop"]) == &"hanh_la" and int(v["stage"]) == 0, "scallion plot shows its own sprite row")
	# múc nước ở giếng / lu tưới
	var spot: Vector2 = _reachable_for(&"water", Vector2(650, 540))
	_check(spot != Vector2(-1, -1), "found a spot at the well / water jar")
	await _frames(2)
	var t0: int = GameState.minutes
	await _key(KEY_E)
	await _settle()
	_check(FarmState.can_water == FarmState.CAN_CAPACITY and GameState.minutes - t0 == NeighborScene.REFILL_MINUTES,
		"E at the well refills the can (%d/%d)" % [FarmState.can_water, FarmState.CAN_CAPACITY])


## Chỗ đứng tới được gần near mà nearest_interactable là id (teleport tới đó). (-1,-1) nếu không có.
func _reachable_for(id: StringName, near: Vector2) -> Vector2:
	var best := Vector2(-1, -1)
	var best_d: float = INF
	for p in _reach:
		var it: Dictionary = _scene.call("nearest_interactable", Vector2(p))
		if it.is_empty() or StringName(it["id"]) != id:
			continue
		var dd: float = Vector2(p).distance_to(near)
		if dd < best_d:
			best_d = dd
			best = Vector2(p)
	if best != Vector2(-1, -1):
		_scene.call("teleport", best, Vector2i(0, -1))
	return best


# =================================================================== lớp trên, camera

func _test_above_and_zoom() -> void:
	var transparent: Dictionary = {}
	for e in Data.ABOVE:
		var r := Rect2(e["pos"], e["size"])
		for p in _reach:
			if not r.grow(10).has_point(Vector2(p) + Vector2(0, -26)) or (p.x + p.y) % 6 != 0:
				continue
			_scene.call("_update_above", Vector2(p))
			if float(_scene.call("above_alpha", String(e["name"]))) < 0.99:
				transparent[String(e["name"])] = true
				break
	_check(transparent.has("mai_ngoi_hien") and transparent.size() >= 2,
		"above layers turn see-through when standing under them (%s)" % str(transparent.keys()))
	# camera: không bao giờ ra ngoài vùng có nét vẽ, ở mọi nấc zoom
	var cam: Camera2D = _scene.call("camera")
	_check(cam.limit_left >= 0 and cam.limit_top >= 0 and cam.limit_right <= Data.SIZE.x and cam.limit_bottom <= Data.SIZE.y,
		"camera limits inside the art (%d,%d)-(%d,%d)" % [cam.limit_left, cam.limit_top, cam.limit_right, cam.limit_bottom])
	var ok: bool = true
	var z0: int = NeighborScene.zoom_index
	for k in range(6):
		_scene.call("step_zoom", -1)
		if float(_scene.call("target_zoom")) < float(_scene.call("min_zoom")) - 0.001:
			ok = false
	_check(ok, "zooming out never shows outside the art")
	NeighborScene.zoom_index = z0


# =================================================================== võng

func _test_hammock() -> void:
	GameState.set_time(1, 14 * 60)
	var spot: Vector2 = _reachable_for(&"hammock", Vector2(503, 300))
	_check(spot != Vector2(-1, -1), "found a spot at the hammock")
	await _frames(2)
	_check(String(_scene.get("_prompt").text).contains("võng"), "prompt: [E] Nằm võng (%s)" % _scene.get("_prompt").text)
	await _key(KEY_E)
	var rig: Node2D = _scene.call("hammock_rig")
	_check(bool(_scene.call("is_lying")) and not _player().visible and (rig.get("body") as Sprite2D).visible,
		"E lies down: player sprite lies in the hammock")
	var t0: int = GameState.minutes
	_scene.set("hold_fast", true)
	var moved: bool = false
	for k in range(150):
		await process_frame
		if absf(float(rig.call("offset_at", 0.5))) >= 1.0:
			moved = true
	_scene.set("hold_fast", false)
	var spent: int = GameState.minutes - t0
	_check(moved, "hammock swings while lying")
	_check(spent > 20 and int(_scene.call("hammock_minutes")) == spent, "holding E fast-forwards time (%d min)" % spent)
	await _key(KEY_ESCAPE)
	_check(not bool(_scene.call("is_lying")) and _player().visible and _player().position == NeighborScene.HAMMOCK_EXIT,
		"Esc gets up in front of the hammock")
	# khuya: tự dậy ở 22:50
	GameState.set_time(1, 22 * 60 + 40)
	_scene.call("interact", &"hammock")
	_scene.set("hold_fast", true)
	await _until(func() -> bool: return not bool(_scene.call("is_lying")), 600)
	_scene.set("hold_fast", false)
	_check(not bool(_scene.call("is_lying")) and GameState.minutes <= HammockGame.STOP_AT,
		"hammock stops at 22:50 (now %s)" % GameState.time_text())
	GameState.set_time(1, 15 * 60)
	await _settle()


# =================================================================== sọt bán rau

func _test_sale() -> void:
	TradeState.reset()
	TradeState.add(&"rau_muong", 3)
	TradeState.add(&"muoi", 2)
	var money: int = GameState.money
	var expect: int = 3 * NeighborScene.sale_price(&"rau_muong")
	_dlg_choice = 0
	var spot: Vector2 = _reachable_for(&"sale", Vector2(830, 520))
	_check(spot != Vector2(-1, -1), "found a spot at the sale crate")
	_scene.call("interact", &"sale")
	await _until(func() -> bool: return not bool(_scene.get("busy")), 300)
	_check(GameState.money - money == expect and TradeState.count(&"rau_muong") == 0 and TradeState.count(&"muoi") == 2,
		"sale crate sells garden produce only (+%s, salt kept)" % GameState.money_text(GameState.money - money))
	_check(expect < 3 * TradeState.sell_price(&"rau_muong") or TradeState.sell_price(&"rau_muong") <= Goods.ROUND_TO,
		"middleman pays less than the market")


# =================================================================== phiên: cổng, Esc, giường

func _run_session(action: Callable) -> Dictionary:
	if _scene != null and is_instance_valid(_scene):
		_scene.queue_free()
		await process_frame
	var host := Node.new()
	root.add_child(host)
	var box: Array = [null]
	var co := func() -> void:
		box[0] = await NeighborScene.run(host)
	co.call()
	await _until(func() -> bool: return host.get_child_count() > 0, 60)
	_scene = host.get_child(0) as Node2D
	await _frames(3)
	await action.call()
	await _until(func() -> bool: return box[0] != null, 300)
	var r: Dictionary = box[0] if box[0] is Dictionary else {}
	await _frames(2)
	_check(host.get_child_count() == 0 or not is_instance_valid(_scene) or _scene.is_queued_for_deletion(), "scene frees itself after leaving")
	host.queue_free()
	_scene = null
	await process_frame
	return r


func _test_session_exits() -> void:
	# cổng vườn: E → về, kết quả có hành động / rau hái
	var r: Dictionary = await _run_session(func() -> void:
		_scene.call("act_on_plot", 0)
		await _settle()
		var p: Vector2 = Vector2(749, 564)
		_scene.call("teleport", p, Vector2i(0, 1))
		await _frames(2)
		await _key(KEY_E))
	_check(not r.is_empty() and not bool(r.get("sleep", true)) and int(r.get("actions", 0)) == 1 and r.has("harvested"),
		"gate + E leaves: result %s" % str(r))
	r = await _run_session(func() -> void:
		await _key(KEY_ESCAPE))
	_check(not r.is_empty() and not bool(r.get("sleep", true)), "Esc leaves")
	_dlg_choice = 0
	r = await _run_session(func() -> void:
		_scene.call("teleport", Vector2(150, 228), Vector2i(-1, 0))
		await _frames(2)
		await _key(KEY_E))
	_check(bool(r.get("sleep", false)), "bed → sleep (result sleep = true)")


func _test_migration() -> void:
	var list: Array = []
	for k in range(24):
		list.append({"state": 0, "crop": "", "growth": 0, "watered": false, "harvests": 0})
	list[2] = {"state": 1, "crop": "", "growth": 0, "watered": false, "harvests": 0}
	list[22] = {"state": 2, "crop": "ot", "growth": 3, "watered": true, "harvests": 0}
	list[23] = {"state": 1, "crop": "", "growth": 0, "watered": false, "harvests": 0}
	FarmState.from_dict({"plots": list, "can": 5, "harvested": 9})
	_check(FarmState.plots.size() == 21 and int(FarmState.plot(2)["state"]) == FarmState.TILLED
		and StringName(FarmState.plot(0)["crop"]) == &"ot" and int(FarmState.plot(0)["growth"]) == 3
		and int(FarmState.plot(1)["state"]) == FarmState.TILLED and FarmState.can_water == 5,
		"old 4×6 save: extra planted/tilled plots move into free plots of the 3×7 garden")
	FarmState.reset()


# =================================================================== nối main.gd thật

func _test_main_integration() -> void:
	GameState.reset()
	_main = (load("res://game/main.tscn") as PackedScene).instantiate()
	root.add_child(_main)
	_dlg_choice = 0
	var ready: bool = await _until(func() -> bool:
		for child in _main.get_children():
			if child is TitleScreen:
				(child as TitleScreen)._picked.emit("new")
			elif child is Cutscene:
				(child as Cutscene)._next.emit()
		return _main.get("world") != null and not _current_dialog().is_open() and GameState.stage >= GameState.Stage.GO_CHU_TU, 3000)
	_check(ready, "main: new game reaches the village")
	if not ready:
		_main.queue_free()
		_main = null
		return
	GameState.stage = GameState.Stage.TUTORIAL
	GameState.set_time(GameState.day, 9 * 60)
	var world: Node = _main.get("world")
	_main.call("_on_interact", &"farm_house")
	var opened: bool = await _until(func() -> bool: return _find_scene() != null and _find_scene().visible \
		and not bool(world.get("visible")), 600)
	_check(opened, "main: farm_house opens the walkable neighbor house (world hidden)")
	var sc: Node2D = _find_scene()
	if sc != null:
		var hud: Node = _main.get("clock_hud")
		_check(hud.get("world") == sc, "main: clock HUD follows the neighbor scene")
		await _frames(20)
		sc.call("leave", false)
		var back: bool = await _until(func() -> bool: return not bool(_main.get("_busy")) and bool(world.get("visible")), 600)
		_check(back and _find_scene() == null and hud.get("world") == world, "main: leaving restores the village + clock HUD")
	# ngủ ở giường nhà bên cạnh → sang ngày (vườn lớn)
	FarmState.reset()
	FarmState.till(0)
	TradeState.add(&"hat_rau_muong", 1)
	FarmState.plant(0, &"hat_rau_muong")
	FarmState.water(0)
	var day0: int = GameState.day
	_main.call("_on_interact", &"farm_house")
	await _until(func() -> bool: return _find_scene() != null and _find_scene().visible, 600)
	await _frames(20)
	sc = _find_scene()
	if sc != null:
		sc.call("interact", &"bed")
	var slept: bool = await _until(func() -> bool: return GameState.day == day0 + 1 and not bool(_main.get("_busy")), 1200)
	_check(slept and bool(world.get("visible")), "main: sleeping in the neighbor bed advances the day (day %d)" % GameState.day)
	_check(int(FarmState.plot(0)["growth"]) == 1 or Goods.rains_on(GameState.day), "overnight the watered plot grew")
	_auto_dialog = false
	_main.queue_free()
	_main = null
	await _frames(2)


func _find_scene() -> Node2D:
	if _main == null:
		return null
	for child in _main.get_children():
		if child.get_script() == NeighborScene:
			return child as Node2D
	return null
