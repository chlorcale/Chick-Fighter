extends CanvasLayer

## Thông báo thành tựu nhỏ gọn: một dải giấy mỏng trượt vào từ mép phải, ngay dưới biển đồng hồ, kèm tiếng "ting"
## nhẹ hai nốt (sinh bằng code, bus Sfx, nhỏ) – không che bảng trạng thái (trái) hay tiêu đề màn hình (giữa). Nghe Achievements.add_listener;
## nhiều thành tựu cùng lúc thì xếp hàng lần lượt. main.gd tạo một lần.
## Dùng: const AchievementToast := preload("res://game/ui/achievement_toast.gd")

const SHOW_TIME: float = 2.6
const SLIDE_TIME: float = 0.3
const WIDTH: float = 300.0
const HEIGHT: float = 40.0
## WIDTH: bề rộng chuẩn (dải co giãn theo tên thành tựu, tối đa WIDTH + 140). Tiếng báo: hai nốt sine ngắn tắt dần (G5 → C6), mức nhỏ.
const CHIME_DB: float = -14.0
## Mép trên (dưới biển đồng hồ góc phải).
const TOP: float = 104.0

## Hàng chờ (id thành tựu) – test đọc.
var queue: Array[StringName] = []
## Thành tựu đang hiện (&"" = không có).
var current: StringName = &""
var _t: float = 0.0
var _canvas: Control
var _chime_player: AudioStreamPlayer
static var _chime: AudioStreamWAV


func _ready() -> void:
	layer = 85
	process_mode = Node.PROCESS_MODE_ALWAYS
	_canvas = Control.new()
	_canvas.set_anchors_preset(Control.PRESET_FULL_RECT)
	_canvas.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_canvas.draw.connect(_draw_toast)
	UISkin.pixel(_canvas)
	add_child(_canvas)
	_chime_player = AudioStreamPlayer.new()
	_chime_player.bus = &"Sfx" if AudioServer.get_bus_index(&"Sfx") >= 0 else &"Master"
	_chime_player.stream = _make_chime()
	_chime_player.volume_db = CHIME_DB
	add_child(_chime_player)
	Achievements.add_listener(_on_unlocked)


## "Ting-ting" mềm: hai nốt sine có bồi âm nhẹ, mỗi nốt tắt dần theo hàm mũ, 22 kHz 16-bit mono.
static func _make_chime() -> AudioStreamWAV:
	if _chime != null:
		return _chime
	var rate: int = 22050
	var notes: Array = [[783.99, 0.0], [1046.5, 0.11]]
	var length: float = 0.6
	var n: int = int(rate * length)
	var data := PackedByteArray()
	data.resize(n * 2)
	for i in range(n):
		var t: float = float(i) / float(rate)
		var v: float = 0.0
		for note in notes:
			var dt: float = t - float(note[1])
			if dt >= 0.0:
				var env: float = exp(-dt * 7.0) * minf(1.0, dt * 400.0)
				v += (sin(TAU * float(note[0]) * dt) + 0.25 * sin(TAU * float(note[0]) * 2.0 * dt)) * env
		data.encode_s16(i * 2, int(clampf(v * 0.3, -1.0, 1.0) * 32767.0))
	_chime = AudioStreamWAV.new()
	_chime.format = AudioStreamWAV.FORMAT_16_BITS
	_chime.mix_rate = rate
	_chime.stereo = false
	_chime.data = data
	return _chime


func _exit_tree() -> void:
	Achievements.remove_listener(_on_unlocked)


func _on_unlocked(id: StringName) -> void:
	queue.append(id)


func is_showing() -> bool:
	return current != &""


func _process(delta: float) -> void:
	if current == &"" and not queue.is_empty():
		current = queue.pop_front()
		_t = 0.0
		if _chime_player != null and _chime_player.is_inside_tree():
			_chime_player.play()
	if current == &"":
		return
	_t += delta
	if _t >= SHOW_TIME + SLIDE_TIME * 2.0:
		current = &""
	_canvas.queue_redraw()


func _draw_toast() -> void:
	if current == &"":
		return
	var a: Dictionary = Achievements.info(current)
	var k: float = 1.0
	if _t < SLIDE_TIME:
		k = _t / SLIDE_TIME
	elif _t > SHOW_TIME + SLIDE_TIME:
		k = 1.0 - (_t - SHOW_TIME - SLIDE_TIME) / SLIDE_TIME
	k = clampf(k, 0.0, 1.0)
	k = 1.0 - pow(1.0 - k, 3.0)
	var view: Vector2 = _canvas.size
	var label: String = "Thành tựu: "
	var title: String = String(a.get("title", ""))
	var lw: float = UISkin.text_size(label, UISkin.FS_SMALL, true).x
	var w: float = clampf(58.0 + lw + UISkin.text_size(title, UISkin.FS_SMALL, true).x, 200.0, WIDTH + 140.0)
	var r := Rect2(Vector2(view.x - (w + 12.0) * k, TOP), Vector2(w, HEIGHT))
	r.position = r.position.round()
	UISkin.draw_panel(_canvas, r, &"tooltip")
	# huy hiệu nhỏ: biểu tượng thành tựu trong vòng vàng (bí mật: vòng tím)
	var c: Vector2 = r.position + Vector2(24, HEIGHT * 0.5)
	var ring: Color = Color(0.62, 0.45, 0.85) if bool(a.get("secret", false)) else UISkin.GOLD
	_canvas.draw_circle(c, 15.0, UISkin.INK)
	_canvas.draw_circle(c, 13.0, ring)
	UISkin.draw_icon(_canvas, a.get("icon", &"star"), c, 1.0)
	var y: float = UISkin.baseline_in(r.position.y, HEIGHT, UISkin.FS_SMALL, true)
	UISkin.draw_text(_canvas, Vector2(r.position.x + 46, y), label, UISkin.FS_SMALL, UISkin.INK_SOFT, true)
	UISkin.draw_text(_canvas, Vector2(r.position.x + 46 + lw, y), title, UISkin.FS_SMALL, UISkin.INK, true)
