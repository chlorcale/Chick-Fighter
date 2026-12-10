extends SceneTree

## Công cụ soát hình (KHÔNG phải test tự động): dựng World như main.gd (kèm DayNight), đặt người chơi ở từng điểm,
## chờ vài khung rồi lưu ảnh màn hình. Cần chạy CÓ cửa sổ (không --headless):
##   godot --path . -s res://tests/tools/shot_world.gd -- out=<thư_mục> shots=x,y,giờ,tên[;x,y,giờ,tên…] [walk=dx,dy,khung]
## giờ = phút trong ngày (vd 1260 = 21:00). walk: giữ phím đi theo hướng (dx,dy) trong số khung cho trước rồi chụp
## (để xem người chơi có xuyên tường không). In ra vị trí chân sau khi đi. bike=1: cưỡi xe máy (xem đèn pha). map=1: mở bản đồ lớn (M) rồi chụp.
## filters=money,fight,tech,house: bật bộ lọc bản đồ M. mini=1: hiện bản đồ nhỏ (không ghi vào file cài đặt của người chơi).
## target=<id>: đặt mục tiêu chỉ đường (xem đường gợi ý).
## guide=<id>: chỉ đường tự chọn tới id (như bấm chỗ đó trên bản đồ M) – vệt sáng trên mặt đất, nét đứt trên bản đồ M/N.
## list=<n>: dời con trỏ danh sách bên phải bản đồ M xuống n dòng.

const DayNight := preload("res://game/world/day_night.gd")

var _world: World
var _dn: Node
var _shots: Array = []
var _out: String = ""
var _i: int = 0
var _wait: int = 0
var _walk: Vector2i = Vector2i.ZERO
var _walk_frames: int = 0
var _walking: int = 0
var _bike: bool = false
var _map: bool = false
var _filters: PackedStringArray = []
var _mini: bool = false
var _target: String = ""
var _guide: String = ""
var _list: int = 0


func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("out="):
			_out = arg.substr(4)
		elif arg.begins_with("shots="):
			for s in arg.substr(6).split(";"):
				var p: PackedStringArray = s.split(",")
				_shots.append([Vector2(float(p[0]), float(p[1])), int(p[2]), p[3]])
		elif arg == "map=1":
			_map = true
		elif arg.begins_with("filters="):
			_filters = arg.substr(8).split(",")
		elif arg == "mini=1":
			_mini = true
		elif arg.begins_with("target="):
			_target = arg.substr(7)
		elif arg.begins_with("guide="):
			_guide = arg.substr(6)
		elif arg.begins_with("list="):
			_list = int(arg.substr(5))
		elif arg == "bike=1":
			_bike = true
		elif arg.begins_with("walk="):
			var w: PackedStringArray = arg.substr(5).split(",")
			_walk = Vector2i(int(w[0]), int(w[1]))
			_walk_frames = int(w[2])
	GameState.reset()
	GameState.stage = GameState.Stage.TUTORIAL
	root.size = Vector2i(1280, 720)
	_world = World.new()
	root.add_child(_world)
	_dn = DayNight.new()
	_dn.world = _world
	_world.add_child(_dn)


func _process(_delta: float) -> bool:
	if _shots.is_empty():
		print("no shots")
		return true
	if _i >= _shots.size():
		return true
	var shot: Array = _shots[_i]
	if _wait == 0:
		GameState.minutes = int(shot[1])
		_dn.call("_snap")   # DayNight đuổi giờ từ từ – chụp thì nhảy thẳng tới giờ cần xem
		_world.player.position = shot[0]
		if _target != "":
			_world.marker_target = StringName(_target)
		if _world.map_overlay != null:
			_world.map_overlay.minimap_on = _mini
			for f in _filters:
				_world.map_overlay.filters_on[StringName(f)] = true
			_world.map_overlay.set("_list_index", _list)
			if _guide != "":
				_world.map_overlay.call("wait_grid")
				_world.map_overlay.call("clear_guide")
				_world.map_overlay.call("set_guide", StringName(_guide))
		if _bike and not _world.player.riding:
			_world.mount_bike(true)
		_walking = _walk_frames
		_press(true)
	_wait += 1
	if _walking > 0:
		_walking -= 1
		if _walking == 0:
			_press(false)
		return false
	if _wait < _walk_frames + 40:
		_dn.call("_snap")
		return false
	if _map and _wait == _walk_frames + 40 and _world.map_overlay != null and not _world.map_overlay.open:
		_world.map_overlay.call("open_map")
		_wait -= 20
		return false
	var img: Image = root.get_texture().get_image()
	var path: String = _out.path_join(String(shot[2]) + ".png")
	img.save_png(path)
	print("shot ", path, " feet=", _world.player.position)
	var nl: Node = _dn.get("night_lights")
	if nl != null:
		var lv: int = 0
		for l in nl._lamps:
			lv += int((l[0] as Node2D).visible)
		var wv: int = 0
		for w in nl._windows:
			wv += int((w[0] as Node2D).visible)
		print("  night level=%.2f tint=%s lamps %d/%d windows %d/%d" % [nl.level, _dn.current_tint(), lv, nl.lamp_count, wv, nl.window_count])
	_i += 1
	_wait = 0
	return false


func _press(on: bool) -> void:
	var action: String = ""
	if _walk.x > 0:
		action = "p1_right"
	elif _walk.x < 0:
		action = "p1_left"
	elif _walk.y > 0:
		action = "p1_crouch"
	elif _walk.y < 0:
		action = "p1_jump"
	if action == "" or not InputMap.has_action(action):
		return
	if on:
		Input.action_press(action)
	else:
		Input.action_release(action)
