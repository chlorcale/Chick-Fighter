extends "res://game/world/minigames/minigame.gd"
@warning_ignore_start("integer_division") # chia nguyên có chủ ý (ô lưới, nhịp, frame…)

## NẰM VÕNG NGOÀI HIÊN (mở rộng v6): hiên nhà bên cạnh, cái võng dù đong đưa giữa hai cột, hàng dừa, ruộng xa.
## Nằm võng thì giờ trôi (BASE_RATE phút game mỗi giây); GIỮ [E]/[J]/[Space] để cho qua giờ lẹ (tăng dần tới ×MAX_SPEED),
## buông ra là chậm lại. Bảng góc phải: đồng hồ + tốc độ (Tua nhanh ×n). Không bao giờ qua STOP_AT (22:50) – tới đó tự dậy
## (giờ đi ngủ 23:00 vẫn do main lo). [Esc] (hoặc [A]/[D]) dậy bất cứ lúc nào.
## Trang không đi qua Activities.spend: giờ trừ thẳng bằng GameState.spend_time trong lúc nằm.
## Kết quả: {cancelled: true, minutes: số phút đã nằm, from: "HH:MM", to: "HH:MM", stopped: bool (bị chặn ở STOP_AT)}.

const Calendar := preload("res://game/data/calendar.gd")

const BASE_RATE: float = 1.0          # phút game / giây khi nằm yên
const MAX_SPEED: float = 30.0         # giữ phím: ×30
const RAMP: float = 2.2               # giây để lên tới tốc độ tối đa
const STOP_AT: int = 22 * 60 + 50
const HAMMOCK_ANCHOR: Vector2 = Vector2(192, 98)

## Đã xem hướng dẫn trong phiên chơi này.
static var _intro_seen: bool = false

var _hammock: Sprite2D
var _swing: float = 0.0
var _speed: float = 1.0
var _carry: float = 0.0
var _spent: int = 0
var _from: String = ""
var _time: float = 0.0
var _tint: CanvasModulate
var _grade: Dictionary = {}   # thông số ánh sáng gốc của trang (tint, nắng) – nhân thêm màu theo giờ
var _clock_label: Label
var _speed_label: Label
var _clock_panel: PanelContainer
var _auto_t: float = 0.0
var _stopped: bool = false
var _zzz: Node2D


func _page() -> String:
	return "hammock"


func _intro() -> Array:
	return ["NẰM VÕNG", "Ra hiên nằm võng, nghe gió đồng thổi mát rượi…\n\nGiờ trôi chầm chậm. GIỮ [E] (hoặc [J], [Space]) cho qua giờ lẹ – giữ càng lâu càng nhanh, tới ×%d. Buông ra là chậm lại.\nTới 22:50 là tự dậy đi ngủ. [Esc] dậy bất cứ lúc nào." % int(MAX_SPEED)]


func _hint_text() -> String:
	return "GIỮ [E] Cho qua giờ lẹ   ·   [Esc] Dậy"


func _music() -> StringName:
	return &"-"


func _ambience() -> Dictionary:
	if GameState.minutes >= 18 * 60:
		return {&"crickets": 0.6, &"leaves": 0.35}
	return {&"birds": 0.45, &"leaves": 0.5}


func _wants(action: StringName) -> bool:
	return action in [&"confirm", &"cancel", &"left", &"right"]


func run() -> Dictionary:
	_live = true
	_phase_time = 0.0
	if _intro_seen:
		press(&"confirm")
	_intro_seen = true
	var r: Dictionary = await finished
	return r


func press(action: StringName) -> void:
	if phase == Phase.PLAY and action in [&"cancel", &"left", &"right"]:
		get_up()
		return
	super.press(action)


func _build() -> void:
	_tint = CanvasModulate.new()
	add_child(_tint)
	_grade = _lighting()
	backdrop("bg")
	_hammock = Sprite2D.new()
	_hammock.texture = frame("hammock", 3, 1)
	_hammock.centered = false
	if _hammock.texture != null:
		_hammock.offset = Vector2(-floorf(_hammock.texture.get_width() * 0.5), 0)
	_hammock.position = HAMMOCK_ANCHOR
	_hammock.z_index = 2
	add_child(_hammock)
	_zzz = Node2D.new()
	_zzz.z_index = 10
	_zzz.draw.connect(_draw_zzz)
	add_child(_zzz)
	# đồng hồ + tốc độ (góc phải trên)
	_clock_panel = make_panel()
	_clock_panel.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	_clock_panel.offset_left = -300
	_clock_panel.offset_right = -12
	_clock_panel.offset_top = 10
	_clock_panel.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	ui.add_child(_clock_panel)
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 0)
	_clock_panel.add_child(box)
	_clock_label = make_label(UISkin.FS_BIG, INK, true)
	_clock_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(_clock_label)
	_speed_label = make_label(UISkin.FS_BODY, Color(0.55, 0.2, 0.08), true)
	_speed_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(_speed_label)
	ui.move_child(_clock_panel, 0)
	_from = GameState.time_text()
	_update_clock()


func _start() -> void:
	use_timer(false)
	_from = GameState.time_text()
	if GameState.minutes >= STOP_AT:
		_stopped = true
		toast("Khuya rồi, vô ngủ thôi!", Color(1.0, 0.85, 0.5))
		get_up()


func get_up() -> void:
	if phase == Phase.DONE:
		return
	result = {"cancelled": true, "minutes": _spent, "from": _from, "to": GameState.time_text(), "stopped": _stopped}
	running = false
	_end()


## Tốc độ hiện tại (×1 … ×MAX_SPEED) – test đọc.
func speed() -> float:
	return _speed


func _tick(delta: float) -> void:
	var holding: bool = held(&"confirm")
	if autopilot:
		_auto_t += delta
		holding = true
		if _auto_t >= 1.2:
			get_up()
			return
	var st: Dictionary = {"speed": _speed, "carry": _carry, "spent": _spent}
	var stop: bool = advance(st, holding, delta)
	_speed = float(st["speed"])
	_carry = float(st["carry"])
	_spent = int(st["spent"])
	if stop:
		_stopped = true
		toast("Khuya rồi, vô ngủ thôi!", Color(1.0, 0.85, 0.5))
		get_up()
		return
	_update_clock()


## Một bước đồng hồ khi nằm võng (dùng chung: trang võng này + võng ngoài hiên nhà bên cạnh – neighbor_scene.gd).
## st = {"speed": float (×1…×MAX_SPEED), "carry": float (phút lẻ), "spent": int (phút đã nằm)} – sửa tại chỗ.
## holding: đang giữ phím cho qua giờ lẹ. Trừ giờ thẳng bằng GameState.spend_time, không bao giờ qua STOP_AT.
## Trả true khi phải dậy (tới STOP_AT / quá giờ ngủ).
static func advance(st: Dictionary, holding: bool, delta: float) -> bool:
	var spd_now: float = float(st.get("speed", 1.0))
	if holding:
		spd_now = minf(MAX_SPEED, spd_now + (MAX_SPEED / RAMP) * delta)
	else:
		spd_now = maxf(1.0, spd_now - (MAX_SPEED / 0.6) * delta)
	st["speed"] = spd_now
	var carry: float = float(st.get("carry", 0.0)) + BASE_RATE * spd_now * delta
	var whole: int = int(carry)
	st["carry"] = carry
	if whole <= 0:
		return false
	var room: int = STOP_AT - GameState.minutes
	var step: int = mini(whole, room)
	st["carry"] = carry - float(whole)
	if step > 0:
		GameState.spend_time(step)
		st["spent"] = int(st.get("spent", 0)) + step
	return GameState.minutes >= STOP_AT or GameState.day_over() or step < whole


func _update_clock() -> void:
	_clock_label.text = "%s · %s" % [GameState.weekday_name(), GameState.time_text()]
	var mult: int = int(roundf(_speed))
	_speed_label.text = ("Tua nhanh ×%d" % mult) if mult > 1 else "▶ ×1 – giữ [E] cho lẹ"
	_speed_label.add_theme_color_override("font_color", Color(0.75, 0.25, 0.08) if mult > 1 else INK_SOFT)
	set_status("Nằm được %s" % _duration_text(_spent))


static func _duration_text(m: int) -> String:
	if m < 60:
		return "%d phút" % m
	return "%d giờ %02d phút" % [m / 60, m % 60]


func _animate(delta: float) -> void:
	_time += delta
	# võng đong đưa: nhanh hơn chút khi cho qua giờ lẹ
	_swing += delta * (1.6 + 0.04 * _speed)
	var s: float = sin(_swing)
	_hammock.texture = frame("hammock", 3, 0 if s < -0.4 else (2 if s > 0.4 else 1))
	_hammock.position = HAMMOCK_ANCHOR + Vector2(roundf(s * 2.0), 0)
	var day: Color = Color.WHITE.lerp(Calendar.light_at(GameState.minutes), 0.85)
	if light != null and light.visible:
		# lớp shader đọc màn hình rồi vẽ lại trong cùng canvas → CanvasModulate sẽ nhuộm hai lần; nhuộm trong shader
		_tint.color = Color.WHITE
		var base: Color = _grade.get("tint", Color.WHITE)
		light.call("set_param", "tint", Color(base.r * day.r, base.g * day.g, base.b * day.b))
		var sun: Vector4 = _grade.get("sun", Vector4.ZERO)
		var k: float = clampf(day.v * 1.4 - 0.4, 0.0, 1.0)   # đêm: tắt nắng + tia sáng
		light.call("set_param", "sun", Vector4(sun.x, sun.y, sun.z, sun.w * k))
		var rays: Vector4 = _grade.get("rays", Vector4.ZERO)
		light.call("set_param", "rays", Vector4(rays.x, rays.y, rays.z, rays.w * k))
	else:
		_tint.color = day
	_zzz.queue_redraw()


func _draw_zzz() -> void:
	if phase != Phase.PLAY:
		return
	var base: Vector2 = HAMMOCK_ANCHOR + Vector2(-26 + roundf(sin(_swing) * 2.0), 14)
	for k in range(3):
		var t: float = fmod(_time * (0.5 + 0.02 * _speed) + float(k) / 3.0, 1.0)
		var p: Vector2 = base + Vector2(t * 10.0 + float(k) * 2.0, -t * 26.0)
		var a: float = 1.0 - t
		var sz: float = 2.0 + float(k)
		var col := Color(1.0, 1.0, 1.0, a * 0.9)
		# chữ "z" pixel nhỏ
		_zzz.draw_rect(Rect2(p, Vector2(sz + 1, 1)), col)
		_zzz.draw_rect(Rect2(p + Vector2(0, sz), Vector2(sz + 1, 1)), col)
		for j in range(int(sz)):
			_zzz.draw_rect(Rect2(p + Vector2(sz - float(j), float(j)), Vector2(1, 1)), col)
