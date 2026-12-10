extends SceneTree

## Kiểm tra bộ chiêu (kit) của các giống gà – bộ gà 2026-12 (game/battle/kits/kit_<id>.gd) và kit cũ.
## Chạy: godot --headless --path . --fixed-fps 60 -s res://tests/game/run_kits_smoke.gd [-- kits=noi,choi quick=1]
##  1. Tĩnh: mọi tag hoạt ảnh/đòn có trong sheet, chỉ số frame nằm trong tag, lệnh/AI/taunt trỏ tới đòn có thật.
##  2. Từng đòn: gà thử (P1) đứng cách bao cát (P2, AI đứng yên) ~130 px, ép ra đòn → đòn phải kết thúc (không kẹt),
##     ghi đòn nào trúng (đòn đánh hụt chỉ là cảnh báo – taunt, phản đòn, đạn bay xa…).
##  3. AI-vs-AI: mỗi kit đấu một trận ngắn với kit khác – phải phân thắng bại, không kẹt.
## In PASS/FAIL/WARN; thoát mã 1 nếu có FAIL. Lỗi script của Godot in ra stderr – đọc cùng kết quả.

const ALL_KITS: Array = [&"noi", &"tre_vang", &"dongtao", &"choi", &"trui", &"tre_trang", &"ac"]
const KIT_BREED: Dictionary = {&"noi": 0, &"tre_vang": 1, &"dongtao": 2, &"choi": 3, &"trui": 4, &"tre_trang": 5, &"ac": 6}
const Runner = preload("res://tests/game/ai_match_runner.gd")

var _failures: int = 0
var _warnings: int = 0
var _kits: Array = []
var _quick: bool = false
var _driver: Node


func _check(condition: bool, label: String) -> void:
	print(("PASS  " if condition else "FAIL  ") + label)
	if not condition:
		_failures += 1


func _warn(label: String) -> void:
	print("WARN  " + label)
	_warnings += 1


func _initialize() -> void:
	_kits = ALL_KITS.duplicate()
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("kits="):
			_kits = []
			for k in arg.substr(5).split(","):
				_kits.append(StringName(k))
		elif arg == "quick=1":
			_quick = true
	for k in _kits:
		_static_checks(k)
	_driver = MoveDriver.new()
	_driver.tree_owner = self
	for k in _kits:
		for id in Moves.move_ids(k):
			_driver.jobs.append([k, id])
	root.add_child.call_deferred(_driver)


func _static_checks(k: StringName) -> void:
	var kd: Dictionary = Moves.kit(k)
	_check(StringName(kd["id"]) == k, "%s: kit tải được (id %s)" % [k, kd["id"]])
	var meta: Dictionary = Moves.meta(k)
	var tags: Dictionary = meta["tags"]
	for key in (kd["anims"] as Dictionary).keys():
		var v: Variant = kd["anims"][key]
		var tag: String = String(v[0]) if v is Array else String(v)
		_check(tags.has(tag), "%s: anims.%s → tag %s có trong sheet" % [k, key, tag])
	var table: Dictionary = kd["table"]
	for id in table.keys():
		var m: Dictionary = table[id]
		if not tags.has(String(m["tag"])):
			_check(false, "%s.%s: tag %s có trong sheet" % [k, id, m["tag"]])
			continue
		var n: int = Moves.tag_frames(String(m["tag"]), k).size()
		var ok: bool = true
		for hit in m["hits"]:
			for fr in hit["frames"]:
				ok = ok and int(fr) >= 0 and int(fr) < n
			ok = ok and hit.has("box") and hit.has("dmg") and hit.has("react") and hit.has("level")
		for key in ["loop", "hold"]:
			if m.has(key):
				ok = ok and int(m[key][0]) <= int(m[key][1]) and int(m[key][1]) < n
		for seg in m.get("slide", []):
			ok = ok and int(seg[1]) < n
		for spec in m.get("proj", []):
			ok = ok and int(spec.get("frame", 0)) < n
			if spec.has("tag"):
				ok = ok and tags.has(String(spec["tag"]))
		if m.has("beam"):
			ok = ok and int(m["beam"]["frames"][1]) < n
		if m.has("counter"):
			ok = ok and m.has("active") and int(m["active"]) < n
		if m.has("gain_frame"):
			ok = ok and int(m["gain_frame"]) < n
		_check(ok, "%s.%s (%s, %d frame): chỉ số frame/khóa hợp lệ" % [k, id, m["tag"], n])
	for btn in (kd.get("commands", {}) as Dictionary).keys():
		for rule in kd["commands"][btn]:
			_check(table.has(StringName(rule["move"])), "%s: lệnh %s → %s có trong bảng" % [k, btn, rule["move"]])
	if kd.has("ai_moves"):
		for role in kd["ai_moves"].keys():
			_check(table.has(StringName(kd["ai_moves"][role])), "%s: AI %s → %s" % [k, role, kd["ai_moves"][role]])
	for key in (kd.get("taunts", {"H": kd["taunt"]}) as Dictionary).values():
		_check(table.has(StringName(key)), "%s: taunt %s có trong bảng" % [k, key])
	_check(table.has(StringName(kd["taunt"])), "%s: taunt mặc định %s" % [k, kd["taunt"]])
	if StringName(kd.get("heavy_k", &"")) != &"":
		_check(table.has(StringName(kd["heavy_k"])), "%s: heavy_k %s" % [k, kd["heavy_k"]])
	var vang: int = Moves.tag_frames(String(kd["anims"]["vang"]), k).size()
	_check(int(kd["vang_fly_last"]) < vang and int(kd["vang_land"][1]) < vang, "%s: vang_fly_last/vang_land trong tag" % k)


func _finish_moves(results: Array) -> void:
	for r in results:
		var label: String = "%s.%s" % [r[0], r[1]]
		if not bool(r[2]):
			_check(false, label + ": đòn kết thúc (không kẹt)")
		elif int(r[3]) <= 0 and not String(r[4]) in ["TAUNT"]:
			_warn(label + ": không trúng bao cát ở cự ly 130 px")
		else:
			print("PASS  %s: xong, trúng %d nhịp (%d HP)" % [label, int(r[3]), int(r[5])])
	_driver.queue_free()
	# AI-vs-AI
	var runner := Runner.new()
	var seed0: int = 11
	for i in range(_kits.size()):
		var k: StringName = _kits[i]
		var other: StringName = _kits[(i + 1) % _kits.size()] if _kits.size() > 1 else k
		var p: Dictionary = {"owner": "A", "name": String(k), "breed": KIT_BREED.get(k, 0), "kit": k, "lv": 3, "tier": 3,
			"skill": 0.7, "aggr": 0.6, "block": 0.3, "jumpy": 0.2}
		var o: Dictionary = {"owner": "B", "name": String(other), "breed": KIT_BREED.get(other, 0), "kit": other, "lv": 3,
			"tier": 3, "skill": 0.7, "aggr": 0.6, "block": 0.3, "jumpy": 0.2}
		runner.jobs.append({"p": p, "o": o, "p_ai": {"tier": 3, "skill": 0.7, "aggr": 0.6, "block": 0.3, "jumpy": 0.2},
			"seed": seed0 + i, "label": "%s vs %s" % [k, other], "round_time": 40.0})
	runner.all_done.connect(_finish_ai)
	root.add_child(runner)


func _finish_ai(results: Array) -> void:
	for r in results:
		_check(not bool(r["stalemate"]), "AI %s: trận kết thúc (%d khung, %d đòn trúng, specials %s)" % [r["label"],
			int(r["frames"]), int(r["hits"]), str(r["specials"])])
		_check(int(r["hits"]) > 5, "AI %s: hai bên có đánh nhau (%d đòn trúng)" % [r["label"], int(r["hits"])])
	print("--- kits smoke: %d FAIL, %d WARN" % [_failures, _warnings])
	quit(1 if _failures > 0 else 0)


class MoveDriver:
	extends Node
	var tree_owner: SceneTree
	var jobs: Array = []
	var results: Array = []
	var _d: BattleDirector
	var _job: Array = []
	var _t: int = 0
	var _started: bool = false
	var _hp0: int = 0

	func _physics_process(_delta: float) -> void:
		if _d == null:
			if jobs.is_empty():
				set_physics_process(false)
				tree_owner.call("_finish_moves", results)
				return
			_job = jobs.pop_front()
			_begin()
			return
		_t += 1
		var f: BattleDirector.Fighter = _d.fighters[0]
		var o: BattleDirector.Fighter = _d.fighters[1]
		if not _started:
			if _d.phase != BattleDirector.Phase.FIGHT:
				if _t > 400:
					_done(false)
				return
			var m: Dictionary = Moves.get_move(_job[1], _job[0])
			if m.has("air") and not f.airborne:
				if _t % 30 == 0:
					f.body.apply_launch(600.0)
				return
			if m.has("air") and f.body.velocity.y < -250.0:
				return
			f.body.global_position.x = o.x() - 130.0 * float(f.facing())
			f.special.add_points(f.special.get_maximum_points())
			_hp0 = o.hp()
			_d._start_move(f, _d._move_for(f, _job[1]))
			_started = true
			_t = 0
			return
		var proj_alive: bool = false
		for p in _d.projectiles:
			proj_alive = proj_alive or p.owner == 0
		if f.move.is_empty() and not proj_alive and f.react == &"" and o.react in [&"", &"guard"]:
			_done(true)
		elif _t > 900:
			_done(f.move.is_empty())

	func _begin() -> void:
		_d = BattleDirector.new()
		var k: StringName = _job[0]
		var p: Dictionary = {"owner": "A", "name": String(k), "breed": KIT_BREED.get(k, 0), "kit": k, "lv": 5}
		var o: Dictionary = {"owner": "B", "name": "Bao cát", "breed": 0, "kit": &"noi", "lv": 9, "tier": 1}
		_d.setup({"player": p, "opponent": o, "mode": "friendly", "seed": 3, "cinematics": false, "title": "T",
			"round_time": 99.0})
		add_child(_d)
		_d.fighters[0].source.configure({})
		_d.fighters[1].ai.script_mode = EnemyAI.Mode.IDLE
		_t = 0
		_started = false

	func _done(ended: bool) -> void:
		var hits: int = 0
		for e in _d.hit_log:
			if int(e[1]) == 0:
				hits += 1
		var m: Dictionary = Moves.get_move(_job[1], _job[0])
		results.append([_job[0], _job[1], ended, hits, String(m["cat"]), _hp0 - _d.fighters[1].hp()])
		_d.queue_free()
		_d = null
