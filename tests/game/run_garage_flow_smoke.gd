extends SceneTree

## Smoke test luồng tiệm độ xe trong game thật (main.tscn): vào thế giới, bấm E ở tiệm Bảy Đen, độ một món,
## bấm Esc (phím thật qua Input) → tiệm đóng, màn hình không kẹt đen, không bật menu tạm dừng, đi lại được.
## Chạy: godot --headless --path . --fixed-fps 60 -s res://tests/game/run_garage_flow_smoke.gd

const BikeState := preload("res://game/sim/bike_state.gd")

var _main: Node
var _failures: int = 0
var _frames: int = 0
var _step: int = 0
var _wait: int = 0
var _shop: GarageScreen


func _check(condition: bool, label: String) -> void:
	print(("PASS  " if condition else "FAIL  ") + label)
	if not condition:
		_failures += 1


func _initialize() -> void:
	_main = (load("res://game/main.tscn") as PackedScene).instantiate()
	root.add_child(_main)


func _find(type_check: Callable) -> Node:
	for child in _main.get_children():
		if type_check.call(child):
			return child
	return null


func _drive_ui() -> void:
	if _frames % 4 != 0:
		return
	var dialog: DialogBox = _main.dialog
	var title: Node = _find(func(n: Node) -> bool: return n is TitleScreen)
	var cut: Node = _find(func(n: Node) -> bool: return n is Cutscene)
	if title != null:
		title._picked.emit("new")
	elif dialog._mode == 3:
		dialog._named.emit("")
	elif cut != null:
		cut._next.emit()
	elif dialog._mode == 1:
		dialog._text.visible_ratio = 1.0
		dialog._advanced.emit()
	elif dialog._mode == 2:
		dialog._chosen.emit(0)


func _idle() -> bool:
	return _main.world != null and _main.world.player.can_move and not _main._busy and not _main.dialog.is_open()


func _key(code: int, pressed: bool) -> void:
	var ev := InputEventKey.new()
	ev.physical_keycode = code
	ev.keycode = code
	ev.pressed = pressed
	Input.parse_input_event(ev)


func _process(_delta: float) -> bool:
	_frames += 1
	if _frames > 60 * 240:
		_check(false, "timed out at step %d" % _step)
		print("DONE failures=%d" % _failures)
		return true
	if _wait > 0:
		_wait -= 1
		return false
	match _step:
		0:
			if _idle():
				GameState.money = 5000000
				_main.world.player.position = Vector2(3268, 1902)
				_main.call("_on_interact", &"garage")
				_step = 1
			else:
				_drive_ui()
		1:
			_shop = _find(func(n: Node) -> bool: return n is GarageScreen)
			if _shop != null:
				_shop.work_time = 0.0
				_wait = 40
				_step = 2
		2:
			_check(_main._fade.color.a < 0.05, "garage visible (fade cleared, a=%.2f)" % _main._fade.color.a)
			_shop.press(KEY_D)
			_shop.press(KEY_D)
			_shop.press(KEY_S)
			_shop.press(KEY_E)
			_wait = 20
			_step = 3
		3:
			_check(StringName(BikeState.current()["engine"]) != &"zin", "tuned something in the garage")
			_key(KEY_ESCAPE, true)
			_wait = 2
			_step = 4
		4:
			_key(KEY_ESCAPE, false)
			_wait = 180
			_step = 5
		5:
			if _main.dialog.is_open():
				_drive_ui()
				return false
			_check(_find(func(n: Node) -> bool: return n is GarageScreen) == null, "garage closed by Esc")
			_check(_main._fade.color.a < 0.05, "screen not stuck black after Esc (fade a=%.2f)" % _main._fade.color.a)
			_check(not paused, "game not paused (pause menu did not open)")
			_check(not _main._busy and _main.world.player.can_move, "player can move again")
			print("DONE failures=%d" % _failures)
			return true
	return false
