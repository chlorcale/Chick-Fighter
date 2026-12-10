extends SceneTree

## Công cụ soát hình màn chọn gà đầu tiên (StarterSelect) – KHÔNG phải test tự động. Chạy CÓ cửa sổ:
##   godot --path . -s res://tests/tools/shot_starter.gd -- out=<thư_mục> [picks=0,3,6] [size=1280x720]
## Mỗi mục trong `picks` (chỉ số trong danh sách của màn chọn): chọn mục đó, chờ ~1,2 s rồi chụp starter_<i>.png.

var _out: String = "."
var _picks: PackedInt32Array = [0, 2, 6]
var _sel: StarterSelect
var _pi: int = 0
var _frame: int = 0


func _initialize() -> void:
	var size := Vector2i(1280, 720)
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("out="):
			_out = arg.substr(4)
		elif arg.begins_with("picks="):
			_picks = PackedInt32Array()
			for p in arg.substr(6).split(","):
				_picks.append(int(p))
		elif arg.begins_with("size="):
			var wh: PackedStringArray = arg.substr(5).split("x")
			size = Vector2i(int(wh[0]), int(wh[1]))
	root.size = size
	GameState.reset()
	_sel = StarterSelect.new()
	root.add_child(_sel)


func _process(_delta: float) -> bool:
	if _pi >= _picks.size():
		return true
	if _frame == 0:
		_sel.index = clampi(_picks[_pi], 0, _sel.breeds.size() - 1)
		_sel._rebuild_big()
	_frame += 1
	if _frame == 75:
		var img: Image = root.get_texture().get_image()
		var path: String = _out.path_join("starter_%d.png" % _picks[_pi])
		img.save_png(path)
		print("shot ", path)
		_frame = 0
		_pi += 1
	return false
