extends SceneTree

## Công cụ soát hình sân tập + màn ủng hộ (KHÔNG phải test tự động). Chạy CÓ cửa sổ:
##   godot --path . -s res://tests/tools/shot_practice.gd -- out=<thư_mục>
## Ảnh: practice_idle.png (gà đứng trước tượng gà rơm), practice_hit.png (đang đánh, bao cát trúng đòn),
## practice_pause.png (Esc: bảng chiêu + «Rời sân tập»), donate.png, board.png (bảng công đức).

var _out: String = ""
var _director: BattleDirector
var _frame: int = 0
var _donate: DonateScreen


func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("out="):
			_out = arg.substr(4)
	root.size = Vector2i(1280, 720)
	GameState.reset()
	var player: Dictionary = {"owner": "T", "name": "Ô Mun", "breed": 3, "lv": 5, "cards": []}
	_director = BattleDirector.new()
	_director.setup({"player": player, "opponent": {"name": "Gà rơm", "owner": "Sân tập", "breed": 0, "lv": 1},
		"mode": "practice", "title": "SÂN TẬP", "arena_variant": "san_tap", "seed": 3})
	root.add_child(_director)


func _shot(name: String) -> void:
	var img: Image = root.get_texture().get_image()
	img.save_png(_out.path_join(name))
	print("saved ", name)


func _process(_delta: float) -> bool:
	_frame += 1
	if _frame == 200:
		_shot("practice_idle.png")
	if _frame == 210:
		_director.fighters[0].body.global_position.x = 540.0
		Input.action_press(BattleDirector.PLAYER_ACTIONS[InputBits.HEAVY][0])
	if _frame == 214:
		Input.action_release(BattleDirector.PLAYER_ACTIONS[InputBits.HEAVY][0])
	if _frame == 226:
		_shot("practice_hit.png")
	if _frame == 260:
		_director.hud.toggle_pause()
	if _frame == 266:
		_shot("practice_pause.png")
		_director.hud.toggle_pause()
	if _frame == 280:
		_donate = DonateScreen.new()
		root.add_child(_donate)
	if _frame == 284:
		_donate.open_screen(false)
	if _frame == 292:
		_shot("donate.png")
		_donate.open_screen(true)
	if _frame == 300:
		_shot("board.png")
		print("practice hits ", _director.practice_hits)
		return true
	return false
