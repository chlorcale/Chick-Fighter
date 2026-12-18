extends RefCounted

## Cài đặt người chơi (không thuộc file lưu game): âm lượng nhạc / môi trường / hiệu ứng, toàn màn hình,
## trợ giúp người mới (dấu mục tiêu to + đường vàng tự chỉ lối tới mục tiêu).
## Lưu ở user://chick_fighter_settings.cfg (test đổi save_path để không đụng file thật).
## main.gd gọi apply() một lần lúc mở game; menu ESC (game/ui/pause_menu.gd) đổi giá trị rồi gọi set_value().
## Dùng: const GameSettings := preload("res://game/ui/game_settings.gd")

const Audio := preload("res://game/audio/audio_director.gd")

## [khoá, tên hiển thị, kiểu ("volume" 0–1 theo nấc 10% | "toggle"), mặc định]
const ENTRIES: Array = [
	[&"music", "Nhạc nền", "volume", 0.8],
	[&"ambience", "Âm thanh môi trường", "volume", 0.8],
	[&"sfx", "Hiệu ứng âm thanh", "volume", 0.9],
	[&"fullscreen", "Toàn màn hình", "toggle", false],
	[&"guide", "Chỉ đường cho người mới", "toggle", true],
	[&"post_fx", "Hiệu ứng đồ họa (màu, ánh sáng)", "toggle", true],
]

static var save_path: String = "user://chick_fighter_settings.cfg"
static var values: Dictionary = {}
static var _loaded: bool = false


static func ensure_loaded() -> void:
	if _loaded:
		return
	_loaded = true
	values.clear()
	for e in ENTRIES:
		values[e[0]] = e[3]
	var cfg := ConfigFile.new()
	if cfg.load(save_path) != OK:
		return
	for e in ENTRIES:
		var v: Variant = cfg.get_value("settings", String(e[0]), e[3])
		if String(e[2]) == "volume":
			values[e[0]] = clampf(snappedf(float(v), 0.1), 0.0, 1.0)
		else:
			values[e[0]] = bool(v)


static func get_value(key: StringName) -> Variant:
	ensure_loaded()
	return values.get(key)


static func volume(key: StringName) -> float:
	return float(get_value(key))


## Trợ giúp người mới đang bật không (World đọc mỗi khung: dấu mục tiêu to + đường chỉ lối).
static func guide_on() -> bool:
	return bool(get_value(&"guide"))


static func set_value(key: StringName, value: Variant) -> void:
	ensure_loaded()
	values[key] = value
	apply()
	save()


static func save() -> void:
	var cfg := ConfigFile.new()
	for k in values:
		cfg.set_value("settings", String(k), values[k])
	cfg.save(save_path)


## Áp toàn bộ: bus âm thanh (AudioDirector.set_volumes) + chế độ cửa sổ. Không đụng cửa sổ khi chạy headless.
static func apply() -> void:
	ensure_loaded()
	Audio.set_volumes(volume(&"music"), volume(&"ambience"), volume(&"sfx"))
	PostFx.refresh()
	if DisplayServer.get_name() == "headless":
		return
	var want_full: bool = bool(values[&"fullscreen"])
	var mode := DisplayServer.window_get_mode()
	var is_full: bool = mode == DisplayServer.WINDOW_MODE_FULLSCREEN or mode == DisplayServer.WINDOW_MODE_EXCLUSIVE_FULLSCREEN
	if want_full and not is_full:
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN)
	elif not want_full and is_full:
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED)


## Chữ giá trị: "80%" / "Bật" / "Tắt".
static func value_text(key: StringName) -> String:
	for e in ENTRIES:
		if e[0] == key:
			if String(e[2]) == "volume":
				return "%d%%" % roundi(volume(key) * 100.0)
			return "Bật" if bool(get_value(key)) else "Tắt"
	return ""


## Đổi một nấc: âm lượng ±10%, công tắc lật.
static func step(key: StringName, dir: int) -> void:
	for e in ENTRIES:
		if e[0] == key:
			if String(e[2]) == "volume":
				set_value(key, clampf(snappedf(volume(key) + 0.1 * float(dir), 0.1), 0.0, 1.0))
			else:
				set_value(key, not bool(get_value(key)))
			return
