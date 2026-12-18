extends SceneTree

## Công cụ soát hình Act 2 + thời tiết (KHÔNG phải test tự động). Chạy CÓ cửa sổ:
##   godot --path . -s res://tests/tools/shot_act2.gd -- out=<thư_mục>
## Ảnh: act2_board.png (bảng mục tiêu ★/✓□/○), rain.png, fog.png, storm.png (bản đồ), rival.png (cắt cảnh đối thủ),
## clue.png (mảnh manh mối), result_loss.png (vì sao thua), arena_rain.png (sới chiều đang mưa).

const DayNight := preload("res://game/world/day_night.gd")
const WeatherFX := preload("res://game/world/weather_fx.gd")
const Weather := preload("res://game/sim/weather.gd")
const LifeState := preload("res://game/sim/life_state.gd")
const Act2Board := preload("res://game/story/act2_board.gd")
const Leagues := preload("res://game/story/story_leagues.gd")
const RivalIntro := preload("res://game/ui/rival_intro.gd")
const Calendar := preload("res://game/data/calendar.gd")

var _out: String = ""
var _world: World
var _dn: Node
var _fx: CanvasLayer
var _frame: int = 0
var _cut: Node
var _result: ResultScreen
var _director: BattleDirector


func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("out="):
			_out = arg.substr(4)
	root.size = Vector2i(1280, 720)
	GameState.reset()
	LifeState.reset()
	GameState.stage = GameState.Stage.ACT_END
	GameState.act = 2
	GameState.tournament_progress["ao_lang"] = {"round": 3, "registered": false, "champion": true, "eliminated_week": 0}
	LifeState.finale_act1 = true
	GameState.level = 7
	GameState.money = 450000
	GameState.biotech = 4
	GameState.set_time(10, 10 * 60) # Thứ 4
	GameState.tournament_progress["lien_tinh"] = {"round": 1, "registered": true, "champion": false, "eliminated_week": 0}
	Act2Board.ensure_base()
	Act2Board.record_practice({"special": 2, "any": 6})
	Act2Board.note_loss(Act2Board.analyse({"taken": 9, "taken_low": 5, "landed": 3, "blocks": 2}, 7, 7))
	Act2Board.record_practice({"low": 1, "any": 1})
	LifeState.start_quest("q_com_tho_ho")
	_world = World.new()
	root.add_child(_world)
	_dn = DayNight.new()
	_dn.world = _world
	_world.add_child(_dn)
	_fx = WeatherFX.new()
	_fx.follow = _world
	_fx.night_source = func() -> float: return DayNight.night_factor(GameState.minutes)
	root.add_child(_fx)


func _shot(name: String) -> void:
	var img: Image = root.get_texture().get_image()
	img.save_png(_out.path_join(name))
	print("saved ", name)


func _board() -> void:
	var days: int = Leagues.days_until_round(Act2Board.TID)
	var lines: Array = Act2Board.board(days, Calendar.weekday_name(GameState.day + maxi(days, 0)))
	_world.set_status("Tí · %s · Gà Lv%d" % [GameState.money_text(GameState.money), GameState.level],
		"%s · %s: bấm một dòng bên dưới (hoặc ấn M) để chỉ đường" % [GameState.weekday_name(), GameState.period_name()], &"", lines)


func _weather(kind: StringName, minute: int) -> void:
	Weather.force_kind = kind
	GameState.minutes = minute
	_dn.call("_snap")


func _process(_delta: float) -> bool:
	_frame += 1
	match _frame:
		5:
			_world.player.position = World.SPAWN + Vector2(40, 30)
			_board()
		60:
			_shot("act2_board.png")
			_world.pick_board_target(&"co_ba")
		90:
			_shot("act2_board_pick.png")
			_weather(&"rain", Weather.rain_window().x + 50)
		200:
			_shot("rain.png")
			_weather(&"fog", 7 * 60 + 10)
		320:
			_shot("fog.png")
			_weather(&"storm", Weather.rain_window().x + 50)
		440:
			_fx.set("_flash_t", 0.3)
		442:
			_shot("storm.png")
			Weather.force_kind = &""
			_cut = RivalIntro.new()
			root.add_child(_cut)
			var side: Dictionary = GameState.opponent_side("lt_nam_chau_doc")
			_cut.call("play_rival", "lt_nam_chau_doc", side, [])
		530:
			_shot("rival.png")
			_cut.queue_free()
			_cut = RivalIntro.new()
			root.add_child(_cut)
			_cut.call("play_clue", "spur")
		600:
			_cut.emit_signal("_next")
		640:
			_shot("clue.png")
			_cut.queue_free()
			_result = ResultScreen.new()
			_result.won = false
			_result.rewards.append("Chưa bị loại – tối giải kế tiếp (Thứ 2, Thứ 4, Thứ 6) đá lại vòng này")
			_result.rewards.append("Vì sao thua: Ăn 5 đòn thấp – đứng đỡ hổng chặn được đòn thấp, phải giữ lùi + ngồi (S).")
			_result.rewards.append("Ghi lên bảng mục tiêu: Tập đòn thấp ở sân tập (quen tầm thấp)")
			_result.exp_gain = 45
			root.add_child(_result)
		720:
			_shot("result_loss.png")
			_result.queue_free()
			_world.visible = false
			_director = BattleDirector.new()
			_director.setup({"player": {"owner": "T", "name": "Ô Mun", "breed": 3, "lv": 7, "cards": []},
				"opponent": {"name": "Ba Khía", "owner": "Tèo", "breed": 0, "lv": 6}, "mode": "friendly", "title": "GIAO HỮU",
				"arena_variant": "chieu", "seed": 3, "weather": {"rain": 0.8, "cloud": 0.9, "storm": false}})
			root.add_child(_director)
		900:
			_shot("arena_rain.png")
			return true
	return false
