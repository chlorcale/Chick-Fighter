extends SceneTree

## Công cụ soát hình độ xe + trường đua (KHÔNG phải test tự động). Chạy CÓ cửa sổ:
##   godot --path . -s res://tests/tools/shot_bike.gd -- out=<thư_mục>
## Ảnh: disclaimer.png (dòng lưu ý đầu game), shop_front.png (trước tiệm sửa xe, người đứng trước xe đậu),
## racetrack.png (trường đua thay nhà thờ), garage.png / garage_tuned.png (tiệm độ xe zin → độ full, pô phun lửa),
## race_1.png / race_2.png / race_3.png (ruộng / sông / đèo đêm), race_fight.png (đang đấm), finish_video.png (clip về đích).

const BikeState := preload("res://game/sim/bike_state.gd")
const BrawlRace := preload("res://game/world/race/brawl_race.gd")

var _out: String = ""
var _world: World
var _frame: int = 0
var _node: Node


func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("out="):
			_out = arg.substr(4)
	root.size = Vector2i(1280, 720)
	GameState.reset()
	GameState.money = 80000000
	GameState.set_time(5, 9 * 60)
	BikeState.reset()


func _shot(name: String) -> void:
	var img: Image = root.get_texture().get_image()
	img.save_png(_out.path_join(name))
	print("saved ", name)


func _process(_delta: float) -> bool:
	_frame += 1
	match _frame:
		2:
			_node = DisclaimerScreen.new()
			root.add_child(_node)
			_node.call("run")
		60:
			_shot("disclaimer.png")
			_node.queue_free()
			_world = World.new()
			root.add_child(_world)
			_world.player.position = Vector2(3268, 1902)
			_world.player.call("set_riding", false) if _world.player.has_method("set_riding") else null
		90:
			_shot("shop_front.png")
			_world.player.position = World.RACETRACK_GATE + Vector2(0, 10)
		120:
			_shot("racetrack.png")
			_world.queue_free()
			_node = GarageScreen.new()
			root.add_child(_node)
		170:
			_shot("garage.png")
			BikeState.install(&"paint", &"do_ferrari") if false else null
			for pair in [[&"engine", &"trai_63"], [&"carb", &"bong_mai"], [&"exhaust", &"po_lua"], [&"tires", &"banh_gai"],
					[&"decal", &"tem_lua"], [&"light", &"led_xanh"]]:
				BikeState.install(pair[0], pair[1])
			var paints: Array = preload("res://game/data/bike_parts.gd").part_ids(&"paint")
			BikeState.install(&"paint", paints[3])
			_node.set("tab", 4)
			_node.call("_enter_tab")
			_node.call("rev")
		178:
			_shot("garage_tuned.png")
			_node.queue_free()
			_node = BrawlRace.new()
			_node.call("setup", &"de_ruong", 3)
			_node.set("autopilot", true)
			root.add_child(_node)
		420:
			_shot("race_1.png")
		436:
			_node.call("press", &"punch")
		444:
			_shot("race_fight.png")
			_node.queue_free()
			BikeState.add_model(&"moto")
			BikeState.install(&"exhaust", &"po_lua")
			_node = BrawlRace.new()
			_node.call("setup", &"that_son", 3)
			_node.set("autopilot", true)
			root.add_child(_node)
		700:
			_node.call("press", &"boost")
		706:
			_shot("race_3.png")
			_node.queue_free()
			_node = BrawlRace.new()
			_node.call("setup", &"dua_song", 5)
			_node.set("autopilot", true)
			root.add_child(_node)
		860:
			_shot("race_2.png")
		1000:
			_shot("race_2b.png")
			_node.call("_play_finish_video")
		1120:
			_shot("finish_video.png")
		1124:
			return true
	return false
