extends CanvasLayer

## Menu tạm dừng (phím Esc khi đang đi lại tự do): Tiếp tục · Lưu game · Cài đặt · Sổ tay · Về màn hình chính · Thoát game.
## Trang Cài đặt (GameSettings): nhạc nền / âm thanh môi trường / hiệu ứng âm thanh (A/D ±10%, bấm chuột lên thanh),
## toàn màn hình, chỉ đường cho người mới. Mở thì dừng cả cây cảnh (get_tree().paused) – nhạc (AudioDirector,
## PROCESS_MODE_ALWAYS) vẫn chạy nên chỉnh âm lượng nghe được liền.
## Chỉ mở khi Sổ tay (guidebook.can_open) cũng mở được: không trong hội thoại / trận / mini-game / bản đồ M.
## Màn tiêu đề dùng open_settings_only() để vào thẳng trang cài đặt.
## main.gd: save_requested → lưu hết; exit_requested(to_title) → về tiêu đề hoặc thoát game.
## Dùng: const PauseMenu := preload("res://game/ui/pause_menu.gd")

const Act2Board := preload("res://game/story/act2_board.gd")
const RivalIntro := preload("res://game/ui/rival_intro.gd")
const GameSettings := preload("res://game/ui/game_settings.gd")

signal save_requested
signal exit_requested(to_title: bool)
signal closed

const MAIN_ITEMS: Array = [
	[&"resume", "Tiếp tục"],
	[&"save", "Lưu game"],
	[&"settings", "Cài đặt"],
	[&"book", "Sổ tay hướng dẫn  [V]"],
	[&"donate", "Ủng hộ tác giả"],
	[&"title", "Về màn hình chính"],
	[&"quit", "Thoát game"],
]
const ROW_H: float = 50.0
const PANEL_W: float = 720.0

var guidebook: CanvasLayer
## main gán: màn ủng hộ (mục «Ủng hộ tác giả» mở nó đè lên bảng, đóng thì quay lại bảng).
var donate: CanvasLayer
## Cảnh con đang chiếu đè (sổ manh mối) – menu nhường phím cho nó.
var _sub: Node
var open: bool = false
## "main" | "settings" | "confirm"
var page: String = "main"
var index: int = 0
## Mở từ màn tiêu đề: chỉ trang cài đặt, Esc đóng hẳn.
var settings_only: bool = false

var _confirm_title: bool = false
var _toast: String = ""
var _toast_t: float = 0.0
var _canvas: Control
var _bg: ColorRect
var _sfx: Sfx
var _rows: Array[Rect2] = []
var _bars: Array[Rect2] = []
var _was_paused: bool = false


func _ready() -> void:
	layer = 75
	process_mode = Node.PROCESS_MODE_ALWAYS
	_sfx = Sfx.new()
	add_child(_sfx)
	_bg = ColorRect.new()
	_bg.color = Color(0.04, 0.03, 0.02, 0.62)
	_bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	_bg.mouse_filter = Control.MOUSE_FILTER_STOP
	add_child(_bg)
	_canvas = Control.new()
	_canvas.set_anchors_preset(Control.PRESET_FULL_RECT)
	_canvas.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_canvas.draw.connect(_draw_menu)
	UISkin.pixel(_canvas)
	add_child(_canvas)
	_bg.gui_input.connect(_on_mouse)
	visible = false


# ================================================================== mở / đóng

func can_open() -> bool:
	if open or guidebook == null or not is_instance_valid(guidebook):
		return false
	if bool(guidebook.get("open")):
		return false
	return bool(guidebook.call("can_open"))


func open_menu() -> bool:
	if not can_open():
		return false
	settings_only = false
	_show("main")
	_was_paused = get_tree().paused
	get_tree().paused = true
	return true


## Màn tiêu đề: vào thẳng trang cài đặt (không dừng cây cảnh). Chờ signal closed.
func open_settings_only() -> void:
	settings_only = true
	_show("settings")


func close_menu() -> void:
	if not open:
		return
	open = false
	visible = false
	if not settings_only:
		get_tree().paused = _was_paused
	_sfx.play(&"select", -8.0, 0.8)
	closed.emit()


func _show(p: String) -> void:
	open = true
	visible = true
	page = p
	index = 0
	_toast = ""
	_sfx.play(&"card", -8.0, 0.9)
	_canvas.queue_redraw()


func _items() -> Array:
	match page:
		"settings":
			var out: Array = []
			for e in GameSettings.ENTRIES:
				out.append([e[0], e[1]])
			out.append([&"back", "Xong" if settings_only else "Quay lại"])
			return out
		"confirm":
			return [[&"save_exit", "Lưu rồi thoát"], [&"exit", "Thoát không lưu"], [&"cancel", "Thôi"]]
	var clues: int = Act2Board.clues().size()
	if clues > 0:
		# Act 2: sổ manh mối gà chín cựa (chỉ hiện khi đã có mảnh) – chen sau "Sổ tay".
		var items: Array = MAIN_ITEMS.duplicate()
		items.insert(4, [&"clues", "Sổ manh mối của ông (%d/%d)" % [clues, Act2Board.Arc.CLUE_ORDER.size()]])
		return items
	return MAIN_ITEMS


# ================================================================== phím / chuột

func _unhandled_input(event: InputEvent) -> void:
	if open or not (event is InputEventKey):
		return
	var key := event as InputEventKey
	if key.pressed and not key.echo and key.physical_keycode == KEY_ESCAPE and open_menu():
		get_viewport().set_input_as_handled()


## Khi mở: nuốt mọi phím.
func _input(event: InputEvent) -> void:
	if not open or not (event is InputEventKey):
		return
	if _sub != null and is_instance_valid(_sub):
		return
	get_viewport().set_input_as_handled()
	var key := event as InputEventKey
	if not key.pressed:
		return
	var n: int = _items().size()
	match key.physical_keycode:
		KEY_ESCAPE, KEY_BACKSPACE:
			if key.echo:
				return
			_back()
		KEY_W, KEY_UP:
			index = posmod(index - 1, n)
			_sfx.play(&"select", -8.0)
		KEY_S, KEY_DOWN:
			index = posmod(index + 1, n)
			_sfx.play(&"select", -8.0)
		KEY_A, KEY_LEFT:
			_adjust(-1)
		KEY_D, KEY_RIGHT:
			_adjust(1)
		KEY_E, KEY_J, KEY_ENTER, KEY_KP_ENTER, KEY_SPACE:
			if not key.echo:
				_activate()
		KEY_V:
			if page == "main" and not key.echo:
				_activate_id(&"book")
	_canvas.queue_redraw()


func _on_mouse(event: InputEvent) -> void:
	if not open:
		return
	if event is InputEventMouseMotion:
		var hit: int = _row_at((event as InputEventMouseMotion).position)
		if hit >= 0 and hit != index:
			index = hit
			_canvas.queue_redraw()
	elif event is InputEventMouseButton and (event as InputEventMouseButton).pressed:
		var mb := event as InputEventMouseButton
		if mb.button_index == MOUSE_BUTTON_RIGHT:
			_back()
		elif mb.button_index == MOUSE_BUTTON_LEFT:
			var hit: int = _row_at(mb.position)
			if hit < 0:
				return
			index = hit
			var item: Array = _items()[hit]
			if page == "settings" and hit < _bars.size() and _bars[hit].has_point(mb.position):
				var t: float = clampf((mb.position.x - _bars[hit].position.x) / _bars[hit].size.x, 0.0, 1.0)
				GameSettings.set_value(item[0], snappedf(t, 0.1))
				_sfx.play(&"select", -6.0, 0.8 + t * 0.6)
			else:
				_activate()
		_canvas.queue_redraw()


func _row_at(p: Vector2) -> int:
	for i in range(_rows.size()):
		if _rows[i].has_point(p):
			return i
	return -1


func _back() -> void:
	match page:
		"main":
			close_menu()
		"settings":
			if settings_only:
				close_menu()
			else:
				page = "main"
				index = 2
				_sfx.play(&"select", -8.0)
		"confirm":
			page = "main"
			index = 4 if _confirm_title else 5
			_sfx.play(&"select", -8.0)
	_canvas.queue_redraw()


## A/D: chỉnh giá trị dòng cài đặt đang chọn.
func _adjust(dir: int) -> void:
	if page != "settings":
		return
	var items: Array = _items()
	var key: StringName = items[index][0]
	if key == &"back":
		return
	GameSettings.step(key, dir)
	_sfx.play(&"select", -6.0, 0.8 + GameSettings.volume(key) * 0.6 if _is_volume(key) else 1.0)


func _is_volume(key: StringName) -> bool:
	for e in GameSettings.ENTRIES:
		if e[0] == key:
			return String(e[2]) == "volume"
	return false


func _activate() -> void:
	var items: Array = _items()
	_activate_id(items[clampi(index, 0, items.size() - 1)][0])


func _activate_id(id: StringName) -> void:
	_sfx.play(&"card", -6.0)
	match id:
		&"resume":
			close_menu()
		&"save":
			save_requested.emit()
			_toast = "Đã lưu game ✓"
			_toast_t = 2.5
		&"settings":
			page = "settings"
			index = 0
		&"clues":
			_show_clues()
		&"donate":
			if donate != null and is_instance_valid(donate):
				donate.call("open_screen", false)
		&"book":
			close_menu()
			if guidebook != null and is_instance_valid(guidebook):
				guidebook.call("open_book")
		&"title", &"quit":
			_confirm_title = id == &"title"
			page = "confirm"
			index = 0
		&"save_exit", &"exit":
			if id == &"save_exit":
				save_requested.emit()
			var to_title: bool = _confirm_title
			close_menu()
			exit_requested.emit(to_title)
		&"cancel":
			_back()
		&"back":
			_back()
		_:
			if page == "settings":
				_adjust(1)
	_canvas.queue_redraw()


func _process(delta: float) -> void:
	if not open:
		return
	if _toast_t > 0.0:
		_toast_t -= delta
		if _toast_t <= 0.0:
			_toast = ""
	_canvas.queue_redraw() # mũi tên chỉ nhún nhún


# ================================================================== vẽ

func _draw_menu() -> void:
	_rows.clear()
	_bars.clear()
	if not open:
		return
	var items: Array = _items()
	var view: Vector2 = _canvas.size
	var head: float = 92.0
	var foot: float = 72.0 if page != "confirm" else 110.0
	var h: float = head + items.size() * ROW_H + foot
	var w: float = PANEL_W if page == "settings" else 560.0
	var panel := Rect2(((view - Vector2(w, h)) * 0.5).round(), Vector2(w, h))
	UISkin.draw_panel(_canvas, panel, &"wood")
	var title: String = "Tạm dừng"
	match page:
		"settings":
			title = "Cài đặt"
		"confirm":
			title = "Về màn hình chính?" if _confirm_title else "Thoát game?"
	UISkin.draw_text(_canvas, Vector2(panel.position.x, panel.position.y + 58), title, UISkin.FS_BIG, UISkin.INK, true,
		HORIZONTAL_ALIGNMENT_CENTER, panel.size.x)
	var y: float = panel.position.y + head
	if page == "confirm":
		UISkin.draw_text(_canvas, Vector2(panel.position.x + 30, y + 6), "Những gì chưa lưu sẽ mất. Lưu trước cho chắc nghen.",
			UISkin.FS_SMALL, UISkin.INK_SOFT, true, HORIZONTAL_ALIGNMENT_CENTER, panel.size.x - 60)
		y += 30.0
	for i in range(items.size()):
		var row := Rect2(panel.position.x + 28, y, panel.size.x - 56, ROW_H - 6)
		_rows.append(row)
		var on: bool = i == index
		if on:
			_canvas.draw_rect(row, Color(0.86, 0.72, 0.5, 0.55))
			var nudge: float = 2.0 if fmod(Time.get_ticks_msec() / 1000.0, 0.6) < 0.3 else 0.0
			_canvas.draw_texture(UISkin.texture("cursor"), Vector2(row.position.x + 8 + nudge, row.position.y + 13))
		var key: StringName = items[i][0]
		UISkin.draw_text(_canvas, Vector2(row.position.x + 40, UISkin.baseline_in(row.position.y, row.size.y, UISkin.FS_BODY, on)),
			String(items[i][1]), UISkin.FS_BODY, UISkin.INK_RED if on else UISkin.INK, on)
		if page == "settings" and key != &"back":
			_draw_setting_value(key, row, on)
		y += ROW_H
	var hint: String = "[W/S] chọn · [E] chọn · [Esc] đóng"
	match page:
		"settings":
			hint = "[W/S] chọn · [A/D] chỉnh · [Esc] %s" % ("đóng" if settings_only else "quay lại")
		"confirm":
			hint = "[W/S] chọn · [E] chọn · [Esc] thôi"
	if _toast != "":
		UISkin.draw_text(_canvas, Vector2(panel.position.x, panel.end.y - 34), _toast, UISkin.FS_BODY, UISkin.INK_GREEN, true,
			HORIZONTAL_ALIGNMENT_CENTER, panel.size.x)
	UISkin.draw_text(_canvas, Vector2(panel.position.x, panel.end.y + 22), hint, UISkin.FS_SMALL, UISkin.CREAM, true,
		HORIZONTAL_ALIGNMENT_CENTER, panel.size.x, 4, UISkin.SHADOW)


func _draw_setting_value(key: StringName, row: Rect2, on: bool) -> void:
	var text: String = GameSettings.value_text(key)
	var right: float = row.end.x - 14.0
	if _is_volume(key):
		var bar := Rect2(right - 296.0, row.position.y + 12, 200.0, row.size.y - 24)
		_bars.resize(_rows.size())
		_bars[_rows.size() - 1] = bar.grow_individual(0, 8, 0, 8)
		var v: float = GameSettings.volume(key)
		for s in range(10):
			var seg := Rect2(bar.position.x + s * 20.0, bar.position.y, 16.0, bar.size.y)
			var filled: bool = float(s) < v * 10.0 - 0.01
			_canvas.draw_rect(seg, Color(0.9, 0.62, 0.2) if filled else Color(0.62, 0.5, 0.36, 0.35))
			_canvas.draw_rect(seg, UISkin.INK, false, 2.0)
		UISkin.draw_text(_canvas, Vector2(right - 80, UISkin.baseline_in(row.position.y, row.size.y, UISkin.FS_BODY, on)), text,
			UISkin.FS_BODY, UISkin.INK_RED if on else UISkin.INK, on, HORIZONTAL_ALIGNMENT_RIGHT, 80)
	else:
		var col: Color = UISkin.INK_GREEN if bool(GameSettings.get_value(key)) else UISkin.INK_SOFT
		UISkin.draw_text(_canvas, Vector2(right - 180, UISkin.baseline_in(row.position.y, row.size.y, UISkin.FS_BODY, true)),
			"◀ %s ▶" % text if on else text, UISkin.FS_BODY, col, true, HORIZONTAL_ALIGNMENT_RIGHT, 180)


## Sổ manh mối: chiếu RivalIntro.play_notebook đè lên menu (cây cảnh vẫn dừng), xong thì hiện menu lại.
func _show_clues() -> void:
	var cut: Node = RivalIntro.new()
	cut.process_mode = Node.PROCESS_MODE_ALWAYS
	_sub = cut
	visible = false
	get_parent().add_child(cut)
	await cut.call("play_notebook")
	_sub = null
	if open:
		visible = true
