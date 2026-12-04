extends SceneTree
@warning_ignore_start("integer_division") # chia nguyên có chủ ý (ô lưới, nhịp, frame…)

## Công cụ soát hình (KHÔNG phải test tự động): dựng cảnh Nhà bên cạnh & vườn rau (game/home/neighbor_scene.gd), gieo
## sẵn vài ô rau đủ giai đoạn, rồi chụp: vườn ban ngày, trong nhà, nằm võng, vườn ban đêm. Chạy CÓ cửa sổ:
##   godot --path . -s res://tests/tools/shot_neighbor.gd -- out=<thư_mục>

const NeighborScene := preload("res://game/home/neighbor_scene.gd")
const FarmState := preload("res://game/sim/farm_state.gd")
const Goods := preload("res://game/data/goods.gd")

var _out: String = ""
var _scene: Node2D
var _step: int = 0
var _wait: int = 0
var _shots: Array = [
	["garden_day", Vector2(749, 420), 600, false],
	["house_day", Vector2(200, 400), 600, false],
	["hammock", Vector2(470, 330), 900, true],
	["garden_night", Vector2(749, 420), 1290, false],
]


func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("out="):
			_out = arg.substr(4)
	GameState.reset()
	root.size = Vector2i(1280, 720)
	_seed_garden()
	_scene = NeighborScene.new()
	root.add_child(_scene)


## Gieo các ô theo đủ giai đoạn (cà chua, hành lá… có tranh mới) để thấy cây trên luống; chừa vài ô chưa cuốc / vừa cuốc.
func _seed_garden() -> void:
	FarmState.reset()
	var crops: Array[StringName] = [&"ca_chua", &"hanh_la", &"dua_leo", &"bi_do", &"kho_qua"]
	for i in range(FarmState.plots.size()):
		var col: int = i % FarmState.COLS
		if col == 6:
			continue   # đất cỏ chưa cuốc
		if col == 5:
			FarmState.plots[i] = {"state": FarmState.TILLED, "crop": &"", "growth": 0, "watered": i % 2 == 0, "harvests": 0}
			continue
		var crop: StringName = crops[(i / FarmState.COLS + col) % crops.size()]
		var c: Dictionary = Goods.crop(crop)
		var days: int = int(c.get("days", 4))
		FarmState.plots[i] = {"state": FarmState.PLANTED, "crop": crop, "growth": int(round(days * col / 4.0)),
			"watered": i % 2 == 0, "harvests": 0}


func _process(_delta: float) -> bool:
	if _step >= _shots.size():
		return true
	var shot: Array = _shots[_step]
	if _wait == 0:
		GameState.minutes = int(shot[2])
		if _scene.has_method("teleport"):
			_scene.call("teleport", shot[1], Vector2i(0, -1))
		if bool(shot[3]) and _scene.has_method("lie_in_hammock"):
			_scene.call("lie_in_hammock")
	_wait += 1
	if _wait < 50:
		return false
	var img: Image = root.get_texture().get_image()
	var path: String = _out.path_join(String(shot[0]) + ".png")
	img.save_png(path)
	print("shot ", path)
	if bool(shot[3]) and _scene.has_method("get_up"):
		_scene.call("get_up")
	_step += 1
	_wait = 0
	return false
