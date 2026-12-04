extends SceneTree

## Công cụ soát hình sân đấu (KHÔNG phải test tự động). Chạy CÓ cửa sổ:
##   godot --path . -s res://tests/tools/shot_battle.gd -- out=<thư_mục> [variants=chieu,toi,lien_tinh,olympic]
##     [frames=khung_chờ,...] [gap=khoảng_cách_gà] [burst=1]
## burst=1: cho khán giả reo hò (jump_burst) 14 khung trước mỗi ảnh để xem sóng nhảy / hoa giấy / đèn loé.
## Mỗi biến thể: dựng BattleDirector (đối thủ thật), chờ qua màn mở đầu, đặt hai gà cách nhau `gap` px rồi chụp
## ở từng mốc khung hình trong `frames` (ảnh <biến thể>_<khung>.png). Thêm ảnh _wide (hai gà xa nhau → camera mở rộng).

var _out: String = ""
var _variants: PackedStringArray = ["chieu", "toi", "lien_tinh", "olympic"]
var _frames: PackedInt32Array = [240]
var _gap: float = 260.0
var _vi: int = 0
var _frame: int = 0
var _director: BattleDirector
var _wide: bool = false
var _burst: bool = false


func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("out="):
			_out = arg.substr(4)
		elif arg.begins_with("variants="):
			_variants = arg.substr(9).split(",")
		elif arg.begins_with("frames="):
			_frames = PackedInt32Array()
			for f in arg.substr(7).split(","):
				_frames.append(int(f))
		elif arg == "burst=1":
			_burst = true
		elif arg.begins_with("gap="):
			_gap = float(arg.substr(4))
	root.size = Vector2i(1280, 720)
	GameState.reset()


func _side() -> Dictionary:
	return {"owner": "T", "name": "Gà", "breed": 0, "lv": 3, "cards": [&"cuong_no", &"mai_rua", &"gio_song"]}


func _start() -> void:
	if _director != null:
		_director.queue_free()
	var v: String = _variants[_vi]
	var opp: Dictionary = GameState.opponent_side("lt_tam_can_tho")
	if opp.is_empty():
		opp = _side()
	var config: Dictionary = {"player": _side(), "opponent": opp, "mode": "normal", "seed": 5, "arena_variant": StringName(v)}
	_director = BattleDirector.new()
	_director.setup(config)
	root.add_child(_director)
	_frame = 0


func _process(_delta: float) -> bool:
	if _vi >= _variants.size():
		return true
	if _director == null:
		_start()
		return false
	_frame += 1
	var last: int = _frames[_frames.size() - 1]
	if _frame > 20 and _frame <= last + 90:
		_director.phase = BattleDirector.Phase.FIGHT
		var gap: float = 760.0 if _wide else _gap
		_director.fighters[0].body.global_position.x = 500.0 - gap * 0.5
		_director.fighters[1].body.global_position.x = 500.0 + gap * 0.5
		_director.fighters[1].ai.script_mode = EnemyAI.Mode.IDLE
	if _burst and ((_frame + 14) in _frames or _frame + 14 == last + 90):
		_director.arena.jump_burst()
	if _frame in _frames and not _wide:
		_save("%s_%d" % [_variants[_vi], _frame])
	if _frame == last and not _wide:
		_wide = true
	elif _frame == last + 90 and _wide:
		_save("%s_wide" % _variants[_vi])
		_wide = false
		_vi += 1
		_director.queue_free()
		_director = null
	return false


func _save(name: String) -> void:
	var img: Image = root.get_texture().get_image()
	var path: String = _out.path_join(name + ".png")
	img.save_png(path)
	print("shot ", path)
