extends SceneTree

## Công cụ soát hình (KHÔNG phải test tự động): mở bội gà trong nhà, chụp danh sách việc có "Phun nước", bấm Phun nước
## rồi chụp lúc phim đang phun sương (≈1,7 giây vào phim) và sau khi phim xong. Chạy CÓ cửa sổ (để nghe tiếng phim):
##   godot --path . -s res://tests/tools/shot_spray.gd -- out=<thư_mục>

const HomeScene := preload("res://game/home/home_scene.gd")
const HomeState := preload("res://game/home/home_state.gd")

var _out: String = ""


func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("out="):
			_out = arg.substr(4)
	GameState.reset()
	HomeState.reset()
	GameState.set_time(1, 8 * 60)
	GameState.set_condition(0, 70.0)
	root.size = Vector2i(1280, 720)
	_run()


func _frames(n: int) -> void:
	for i in range(n):
		await process_frame


func _shot(shot_name: String) -> void:
	var path: String = _out.path_join(shot_name + ".png")
	root.get_texture().get_image().save_png(path)
	print("shot ", path)


func _run() -> void:
	var home: Node2D = HomeScene.new()
	root.add_child(home)
	await _frames(10)
	home.call("interact", &"coop_0")
	var p: CanvasLayer = null
	for i in range(120):
		p = home.get("open_panel") as CanvasLayer
		if p != null and bool(p.call("is_waiting")):
			break
		await process_frame
	for i in range(20):
		if StringName(p.call("current_id")) == &"spray":
			break
		p.call("press", &"down")
	await _frames(30)
	_shot("spray_menu")
	p.call("press", &"confirm")
	await create_timer(1.75).timeout
	_shot("spray_video")
	while bool(p.call("video_playing")):
		await process_frame
	await _frames(20)
	_shot("spray_after")
	quit(0)
