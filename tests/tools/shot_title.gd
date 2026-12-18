extends SceneTree

## Soát hình màn tiêu đề + khung tên tác giả mở đầu (KHÔNG phải test tự động). Chạy CÓ cửa sổ:
##   godot --path . -s res://tests/tools/shot_title.gd -- out=<thư_mục>

var _out: String = ""
var _frame: int = 0
var _intro: Node


func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("out="):
			_out = arg.substr(4)
	root.size = Vector2i(1280, 720)
	root.add_child(TitleScreen.new())


func _process(_delta: float) -> bool:
	_frame += 1
	if _frame == 90:
		root.get_texture().get_image().save_png(_out.path_join("title.png"))
		print("saved title.png")
		for c in root.get_children():
			if c is TitleScreen:
				c.queue_free()
		_intro = load("res://game/ui/intro_cutscene.gd").new()
		root.add_child(_intro)
		_intro.call("play_intro")
	if _frame == 200:
		root.get_texture().get_image().save_png(_out.path_join("intro_credit.png"))
		print("saved intro_credit.png")
		return true
	return false
