extends SceneTree

## Soát hình manh mối gà chín cựa (KHÔNG phải test tự động). Chạy CÓ cửa sổ:
##   godot --path . -s res://tests/tools/shot_clues.gd -- out=<thư_mục>
## Ảnh: clue_photo/letter/spur/fisher.png (cắt cảnh từng mảnh), clue_notebook.png (sổ, thiếu một mảnh),
## clue_finale.png (ghép mảnh khi vô địch).

const LifeState := preload("res://game/sim/life_state.gd")
const Act2Board := preload("res://game/story/act2_board.gd")
const RivalIntro := preload("res://game/ui/rival_intro.gd")

var _out: String = ""
var _frame: int = 0
var _cut: Node
var _steps: Array = [["photo", "clue"], ["letter", "clue"], ["spur", "clue"], ["fisher", "clue"], ["", "notebook"], ["", "finale"]]
var _i: int = -1


func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("out="):
			_out = arg.substr(4)
	root.size = Vector2i(1280, 720)
	GameState.reset()
	LifeState.reset()


func _process(_delta: float) -> bool:
	_frame += 1
	if _frame % 120 == 1:
		if _cut != null:
			_cut.queue_free()
		_i += 1
		if _i >= _steps.size():
			return true
		var step: Array = _steps[_i]
		_cut = RivalIntro.new()
		root.add_child(_cut)
		match String(step[1]):
			"clue":
				Act2Board.give_clue(String(step[0]))
				_cut.call("play_clue", String(step[0]))
			"notebook":
				LifeState.arc["clues"] = ["photo", "letter", "spur"]
				_cut.call("play_notebook")
			"finale":
				LifeState.arc["clues"] = ["photo", "letter", "spur", "fisher"]
				_cut.call("play_finale", "Tí")
	if _frame % 120 == 100:
		var step: Array = _steps[_i]
		var name: String = "clue_%s.png" % (String(step[0]) if String(step[1]) == "clue" else String(step[1]))
		root.get_texture().get_image().save_png(_out.path_join(name))
		print("saved ", name)
	return false
