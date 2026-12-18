class_name DisclaimerScreen
extends CanvasLayer

## Màn cảnh báo khi mở game (chủ dự án 2026-12-15): hiện một lần mỗi lần mở game, trước màn tiêu đề.
## Chữ hiện dần; sau MIN_SHOW giây mới bấm E / Space / Enter để qua (tự qua sau AUTO_CLOSE giây).
## Chạy không cửa sổ (test headless) thì qua ngay.
## Dùng (main._ready): var d := DisclaimerScreen.new(); add_child(d); await d.run()

signal _done

const TEXT: String = "Mọi chi tiết trong game đều là giả tưởng trong thế giới ảo, game không cổ xúy đá gà mạng, đá gà ăn tiền, đua xe, độ xe, độ trái 63 gắng bình bông mai thêm bô xăng lửa. Vui lòng không đua xe đá gà dưới mọi hình thức"
const MIN_SHOW: float = 2.0
const AUTO_CLOSE: float = 12.0

var _t: float = 0.0
var _closing: bool = false
var _root: Control
var _hint: Label


func _init() -> void:
	layer = 95
	process_mode = Node.PROCESS_MODE_ALWAYS


func _ready() -> void:
	_root = Control.new()
	_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.mouse_filter = Control.MOUSE_FILTER_STOP
	add_child(_root)
	var bg := ColorRect.new()
	bg.color = Color(0.02, 0.02, 0.03)
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.add_child(bg)
	var icon := Control.new()
	icon.set_anchors_preset(Control.PRESET_CENTER_TOP)
	icon.position = Vector2(-28, 150)
	icon.size = Vector2(56, 50)
	icon.draw.connect(func() -> void:
		var tri := PackedVector2Array([Vector2(28, 0), Vector2(56, 50), Vector2(0, 50)])
		icon.draw_colored_polygon(tri, UISkin.GOLD)
		var inner := PackedVector2Array([Vector2(28, 8), Vector2(49, 46), Vector2(7, 46)])
		icon.draw_colored_polygon(inner, Color(0.12, 0.08, 0.04))
		icon.draw_rect(Rect2(25, 18, 6, 16), UISkin.GOLD)
		icon.draw_rect(Rect2(25, 38, 6, 5), UISkin.GOLD))
	_root.add_child(icon)
	var title := UISkin.label("LƯU Ý", UISkin.FS_BIG, UISkin.GOLD, true, 6)
	title.set_anchors_preset(Control.PRESET_TOP_WIDE)
	title.offset_top = 212
	title.offset_bottom = 256
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_root.add_child(title)
	var body := UISkin.label(TEXT, UISkin.FS_BODY, UISkin.CREAM, false, 4)
	body.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	body.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	body.set_anchors_preset(Control.PRESET_TOP_WIDE)
	body.offset_left = 150
	body.offset_right = -150
	body.offset_top = 272
	body.offset_bottom = 460
	body.add_theme_constant_override("line_spacing", 6)
	_root.add_child(body)
	_hint = UISkin.label("[E] Tôi đã hiểu", UISkin.FS_BODY, UISkin.DIM, false, 4)
	_hint.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	_hint.offset_top = -110
	_hint.offset_bottom = -70
	_hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_hint.modulate.a = 0.0
	_root.add_child(_hint)
	_root.modulate.a = 0.0
	create_tween().tween_property(_root, "modulate:a", 1.0, 0.6)


## Chờ người chơi đọc xong rồi tắt dần.
func run() -> void:
	if DisplayServer.get_name() == "headless":
		queue_free()
		return
	await _done
	var tw := create_tween()
	tw.tween_property(_root, "modulate:a", 0.0, 0.5)
	await tw.finished
	queue_free()


func _process(delta: float) -> void:
	_t += delta
	if _t >= MIN_SHOW and _hint.modulate.a < 1.0:
		_hint.modulate.a = minf(1.0, _hint.modulate.a + delta * 2.0)
	if _t >= AUTO_CLOSE:
		_close()


func _unhandled_input(event: InputEvent) -> void:
	if _t < MIN_SHOW or not event.is_pressed() or event.is_echo():
		return
	var ok: bool = event is InputEventMouseButton
	if event is InputEventKey:
		var code: int = (event as InputEventKey).physical_keycode
		ok = code in [KEY_E, KEY_SPACE, KEY_ENTER, KEY_KP_ENTER, KEY_J, KEY_ESCAPE]
	if ok:
		get_viewport().set_input_as_handled()
		_close()


func _close() -> void:
	if _closing:
		return
	_closing = true
	_done.emit()
