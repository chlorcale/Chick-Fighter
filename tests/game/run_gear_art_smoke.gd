extends SceneTree

## Smoke test hình trang bị gà (chỉ hình – không đụng gameplay): mọi món có ô hiển thị (GameState.ITEMS, slot thuộc
## FighterView.GEAR_UNIFORMS) có lớp sprite cho cả hai kit, cùng kích thước sheet trận; từng frame, đồ nằm sát thân gà
## (không trôi ra xa – lỗi "bộ phận rời ra khi di chuyển" của bản dựng cũ); frame idle đầu tiên có đồ (chân dung
## Pre-battle / chuồng gà thấy được); bản nhỏ cho sân nhà cùng bố cục sheet nhỏ; vật liệu bật đúng lớp.
## Chạy: godot --headless --path . -s res://tests/game/run_gear_art_smoke.gd

const CELL := Vector2i(128, 112)
const COLS: int = 12
const YARD_DIR: String = "res://game/art/home/yard/"
## Đồ được phép chìa ra ngoài khung bao thân gà tối đa (px art): đuôi khăn, cựa, dao, quạt.
const MAX_OUT: int = 12

var _failures: int = 0


func _check(condition: bool, label: String) -> void:
	print(("PASS  " if condition else "FAIL  ") + label)
	if not condition:
		_failures += 1


func _initialize() -> void:
	_run.call_deferred()


func _gear_ids() -> Array[StringName]:
	var out: Array[StringName] = []
	for id in GameState.ITEMS.keys():
		if FighterView.GEAR_UNIFORMS.has(StringName(GameState.ITEMS[id].get("slot", &""))):
			out.append(StringName(id))
	return out


func _run() -> void:
	var ids: Array[StringName] = _gear_ids()
	_check(ids.size() >= 20, "có %d món trang bị hiển thị" % ids.size())
	for kit in [&"rooster", &"dongtao"]:
		var sheet: Image = (FighterView.sheet_for(kit) as Texture2D).get_image()
		var count: int = int(Moves.meta(kit)["count"])
		var bodies: Array[Rect2i] = []
		for f in range(count):
			var r := Rect2i((f % COLS) * CELL.x, (f / COLS) * CELL.y, CELL.x, CELL.y)
			bodies.append(sheet.get_region(r).get_used_rect())
		for id in ids:
			var tex: Texture2D = FighterView.gear_texture(kit, id)
			_check(tex != null, "%s/%s: có lớp sprite" % [kit, id])
			if tex == null:
				continue
			var img: Image = tex.get_image()
			_check(img.get_size() == sheet.get_size(), "%s/%s: cùng kích thước sheet (%s)" % [kit, id, img.get_size()])
			var floating: Array[int] = []
			var used_frames: int = 0
			for f in range(count):
				var r := Rect2i((f % COLS) * CELL.x, (f / COLS) * CELL.y, CELL.x, CELL.y)
				var g: Rect2i = img.get_region(r).get_used_rect()
				if g.size == Vector2i.ZERO:
					continue
				used_frames += 1
				if not bodies[f].grow(MAX_OUT).encloses(g):
					floating.append(f + 1)
			_check(floating.is_empty(), "%s/%s: đồ bám thân mọi frame (lệch: %s)" % [kit, id, floating])
			_check(used_frames >= count / 2, "%s/%s: có đồ ở %d/%d frame" % [kit, id, used_frames, count])
			var idle0 := Rect2i(0, 0, CELL.x, CELL.y)
			_check(img.get_region(idle0).get_used_rect().size != Vector2i.ZERO, "%s/%s: thấy đồ ở frame idle 1" % [kit, id])
	# Bản nhỏ cho sân nhà (build_rooster_walk.py thu nhỏ từ lớp trận).
	for v in ["noi", "tre", "dongtao"]:
		var ysheet: Texture2D = load(YARD_DIR + v + "_sheet.png")
		for id in ids:
			var path: String = YARD_DIR + "gear/%s_%s.png" % [v, id]
			var t: Texture2D = load(path) if ResourceLoader.exists(path) else null
			_check(t != null and ysheet != null and t.get_size() == ysheet.get_size(), "sân/%s/%s: lớp nhỏ cùng bố cục" % [v, id])
	# Vật liệu: một món mỗi ô → đúng uniform.
	var side: Dictionary = {"breed": 0, "weapon": &"dao_chan", "gear": {&"head": &"mu_thep", &"armor": &"giap_dong",
		&"wing": &"canh_lua", &"spur": &"cua_bac", &"comb": &"mao_dong"}}
	var mat: ShaderMaterial = FighterView.material_for_side(side)
	for u in ["head", "armor", "wing", "spur", "comb", "weapon"]:
		_check(bool(mat.get_shader_parameter("has_" + u)), "vật liệu bật lớp %s" % u)
	_check(bool(mat.get_shader_parameter("use_gear")), "vật liệu bật use_gear")
	print("RESULT: %s" % ("PASS" if _failures == 0 else "FAIL"))
	quit(1 if _failures > 0 else 0)
