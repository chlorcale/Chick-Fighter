class_name BattleHud
extends CanvasLayer
@warning_ignore_start("integer_division") # chia nguyên có chủ ý (ô lưới, nhịp, frame…)

## HUD trận đấu. Chỉ quan sát BattleDirector, không giữ dữ liệu gameplay.
## Màu (GDD 10.3 / baseline): HP đỏ, Block Gauge xanh dương, Special cam (5 vạch), Card vàng.

const HP_COLOR := Color(0.92, 0.22, 0.18)
const HP_LOW_COLOR := Color(1.0, 0.55, 0.1)
const TRAIL_COLOR := Color(1.0, 0.92, 0.75)
const GUARD_COLOR := Color(0.3, 0.6, 1.0)
const SPECIAL_COLOR := Color(1.0, 0.6, 0.12)
const CARD_COLOR := Color(1.0, 0.84, 0.28)
const PANEL := Color(0.07, 0.05, 0.04, 0.85)
const FRAME := Color(0.98, 0.82, 0.38)

## Ảnh HUD arcade (tools/art/build_battle_hud.py) – vẽ ở "pixel thiết kế" phóng ×2.
const ART_DIR := "res://game/art/ui/battle_hud/"
const PX: float = 2.0
## Bố cục dải trên tính bằng pixel thiết kế, rộng 576 (= 1152 px màn hình), căn giữa màn hình; P2 là ảnh gương của P1.
const LAYOUT_W: float = 576.0
const PORTRAIT_POS := Vector2(4, 3)     # khung 46×46, ruột 40×40 (chân dung 40 px ×2)
const BAR_POS := Vector2(42, 8)         # khung thanh máu 222×30
const EMBLEM_POS := Vector2(256, 0)     # huy hiệu 64×60
const EMBLEM_PANEL := Rect2(14, 20, 36, 27)
const TAB_POS := Vector2(260, 57)       # thẻ "HIỆP n" 56×14
const PLATE_POS := Vector2(52, 40)      # bảng tên
const PLATE_SIZE := Vector2(150, 13)
## Hình học cửa sổ trong hp_frame.png – phải khớp HP_* ở tools/art/build_battle_hud.py.
const HP_H: int = 30
const HP_ROW0: int = 5
const HP_ROW1: int = 19
const GUARD_ROW0: int = 22
const GUARD_ROW1: int = 25
const HP_INSET: int = 5
const HP_LEN: int = 198
const GUARD_LEN: int = 120
## Màu từng hàng của máu (trên → dưới): đỏ thẫm khối có gờ sáng.
const HP_ROW_COLORS: Array[Color] = [Color(1.0, 0.89, 0.75), Color(1.0, 0.63, 0.47), Color(0.96, 0.38, 0.27),
	Color(0.91, 0.25, 0.19), Color(0.87, 0.19, 0.16), Color(0.84, 0.16, 0.14), Color(0.8, 0.13, 0.13),
	Color(0.75, 0.11, 0.12), Color(0.67, 0.09, 0.12), Color(0.59, 0.07, 0.11), Color(0.5, 0.05, 0.1),
	Color(0.42, 0.04, 0.09), Color(0.34, 0.03, 0.09), Color(0.25, 0.02, 0.07)]
const GUARD_ROW_COLORS: Array[Color] = [Color(0.67, 0.86, 1.0), Color(0.27, 0.55, 0.94), Color(0.14, 0.33, 0.75)]
## Bảng màu chữ kim loại cho từng kiểu băng chữ (9 hàng pixel font từ đỉnh chữ hoa → chân chữ) + viền trong / viền ngoài.
const BANNER_STYLES: Dictionary = {
	&"round": {"rows": ["fffcdc", "fff0a0", "ffde6e", "fac446", "c46e1e", "e49230", "f6b848", "ffd66e", "ffecaa"],
		"inner": "300e06", "outer": "a8281a", "shine": 0.55},
	&"go": {"rows": ["ffffe6", "fff696", "ffd650", "ffaa28", "d64614", "ec601c", "f88028", "ffa03c", "ffc464"],
		"inner": "3a0a04", "outer": "c03810", "shine": 0.7},
	&"ko": {"rows": ["ffffff", "ffece0", "ffc8b4", "ff9678", "b41414", "d6241e", "ec3c28", "fa5c38", "ff8250"],
		"inner": "1e0404", "outer": "ffaa28", "shine": 0.6},
	&"time": {"rows": ["ffffff", "e8f4ff", "c8e2fa", "a4ccf0", "466eaa", "628cc8", "84aee2", "aacef6", "cee8ff"],
		"inner": "0a142e", "outer": "78b4f0", "shine": 0.6},
	&"ready": {"rows": ["ffffff", "f0f0f0", "dcdee4", "c8ccd6", "787c8c", "969aaa", "b4b8c6", "ced2de", "e6e8f0"],
		"inner": "14141e", "outer": "", "shine": 0.4},
	&"win": {"rows": ["fffcdc", "fff0a0", "ffde6e", "fac446", "c46e1e", "e49230", "f6b848", "ffd66e", "ffecaa"],
		"inner": "3c1408", "outer": "7a420e", "shine": 0.55},
	&"win_silver": {"rows": ["ffffff", "eef0f6", "d6dae6", "bcc2d2", "5c6478", "7c8498", "9ca4b8", "bec4d4", "dee2ec"],
		"inner": "141828", "outer": "3a4258", "shine": 0.45},
}

var director: BattleDirector
var hint: String = ""

var _canvas: Control
var _font: Font
var _font_bold: Font
var _trail: Array[float] = [1.0, 1.0]
var _trail_delay: Array[float] = [0.0, 0.0]
var _last_hp: Array[float] = [1.0, 1.0]
var _announce: Dictionary = {}
var _cut_in: Dictionary = {}
var _combos: Array[Dictionary] = [{}, {}]
var _popups: Array[Dictionary] = []
var _portraits: Array[TextureRect] = []
var _pause_index: int = 0
var _pause_page: int = 0
var _bar_shake: Array[float] = [0.0, 0.0]
var _bar_flash: Array[float] = [0.0, 0.0]
var _debris: Array[Dictionary] = []
var _time: float = 0.0
# Trình diễn điện ảnh.
var _letterbox: float = 0.0
var _letterbox_target: float = 0.0
var _flash_color: Color = Color.WHITE
var _flash: float = 0.0
var _grade: float = 0.0
var _vs: float = 0.0
var _vs_t: float = 0.0
var _plates: Array[float] = [-1.0, -1.0]
var _callout: Dictionary = {}
var _heartbeat: float = 0.0
## Cắt cảnh "CÔNG AN TỚI!" (chế độ báo công an).
var _raid: float = -1.0
var _siren_beep: float = 0.0
var _tex: Dictionary = {}
## Băng chữ lớn (HIỆP n / ĐÁ! / K.O. …): cây node riêng để xoay – nghiêng – phóng cả cụm, chữ tô dải màu kim loại
## bằng clip_children (lớp mask vẽ chữ, lớp con vẽ các dải màu chỉ hiện trong nét chữ).
var _ban_root: Node2D
var _ban_back: Node2D
var _ban_text: Node2D
var _ban_outline: Node2D
var _ban_mask: Node2D
var _ban_grad: Node2D
var _ban_front: Node2D


func _ready() -> void:
	layer = 20
	process_mode = Node.PROCESS_MODE_ALWAYS
	_font = DialogBox.make_font()
	_font_bold = DialogBox.make_font(true)
	_canvas = Control.new()
	_canvas.set_anchors_preset(Control.PRESET_FULL_RECT)
	_canvas.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_canvas.draw.connect(_draw_hud)
	UISkin.pixel(_canvas)
	add_child(_canvas)
	for i in range(2):
		var portrait := TextureRect.new()
		var f: BattleDirector.Fighter = director.fighters[i]
		var atlas := AtlasTexture.new()
		atlas.atlas = FighterView.sheet_for(f.kit)
		atlas.region = f.kdef["portrait"] # đầu gà ở frame idle đầu tiên
		portrait.texture = atlas
		portrait.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		portrait.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		portrait.size = Vector2(80, 80) # vùng chân dung 40×40 → ×2, nét pixel đều
		portrait.flip_h = i == 1
		portrait.material = FighterView.material_for_side(f.side)
		_canvas.add_child(portrait)
		_portraits.append(portrait)
	_setup_banner()


func _art(file_name: String) -> Texture2D:
	if not _tex.has(file_name):
		var path: String = ART_DIR + file_name
		_tex[file_name] = load(path) if ResourceLoader.exists(path) else null
	return _tex[file_name]


func _setup_banner() -> void:
	_ban_root = Node2D.new()
	_ban_root.name = "Banner"
	_ban_root.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_ban_root.visible = false
	add_child(_ban_root)
	_ban_back = _banner_layer(_ban_root, _draw_banner_back)
	_ban_text = Node2D.new()
	_ban_root.add_child(_ban_text)
	_ban_outline = _banner_layer(_ban_text, _draw_banner_outline)
	_ban_mask = _banner_layer(_ban_text, _draw_banner_mask)
	_ban_mask.clip_children = CanvasItem.CLIP_CHILDREN_ONLY
	_ban_grad = _banner_layer(_ban_mask, _draw_banner_grad)
	_ban_front = _banner_layer(_ban_root, _draw_banner_front)


func _banner_layer(parent: Node, callback: Callable) -> Node2D:
	var node := Node2D.new()
	node.draw.connect(callback)
	parent.add_child(node)
	return node


## Giữ nguyên chữ BattleDirector gửi; kiểu trình diễn suy từ nội dung (HIỆP n, ĐÁ!, K.O., HẾT GIỜ, … THẮNG …).
func announce(text: String, ticks: int, color: Color, size_mult: float = 1.0) -> void:
	var kind: StringName = _banner_kind(text, color)
	var k: int = {&"go": 12, &"ko": 11, &"round": 8, &"time": 9, &"ready": 6, &"win": 6, &"win_silver": 6}.get(kind,
		clampi(roundi(5.0 * size_mult), 4, 8))
	if kind == &"ko" and size_mult > 2.25:
		k = 12 # đòn kết thúc trận: lớn hơn K.O. thường
	# thu nhỏ theo bậc nguyên cho vừa màn hình (chữ pixel chỉ sắc ở hệ số nguyên)
	var max_w: float = minf(_canvas.size.x if _canvas != null else 1152.0, 1400.0) * 0.86
	while k > 3 and _font_bold.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, 11 * k).x > max_w:
		k -= 1
	_announce = {"text": text, "life": float(ticks) / 60.0, "t": 0.0, "color": color, "size": size_mult, "kind": kind,
		"k": k, "tw": _font_bold.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, 11 * k).x}


func _banner_kind(text: String, color: Color) -> StringName:
	var up: String = text.to_upper()
	if up.begins_with("ĐÁ"):
		return &"go"
	if up.begins_with("K.O") or up.begins_with("HẠ ĐO VÁN"):
		return &"ko"
	if up.begins_with("HẾT GIỜ"):
		return &"time"
	if up.begins_with("SẴN SÀNG"):
		return &"ready"
	if up.begins_with("HIỆP") or up.begins_with("HELL MODE") or up.begins_with("CẦM CỰ"):
		return &"round"
	if up.contains("THẮNG") or up.begins_with("HOÀN THÀNH"):
		# vàng cho người chơi, bạc cho đối thủ (BattleDirector truyền màu xám bạc khi P2 thắng)
		return &"win" if color.b < color.r * 0.8 else &"win_silver"
	return &"generic"


func cut_in(index: int, text: String) -> void:
	_cut_in = {"index": index, "text": text, "t": 0.0, "life": 0.75}


func combo(index: int, hits: int, damage: int) -> void:
	_combos[index] = {"hits": hits, "damage": damage, "t": 0.0}


func popup(index: int, text: String, color: Color) -> void:
	_popups.append({"index": index, "text": text, "color": color, "t": 0.0})


## Dải đen điện ảnh trên/dưới (0 tắt … 1 đầy).
func letterbox(target: float) -> void:
	_letterbox_target = target


func flash(color: Color, alpha: float) -> void:
	_flash_color = color
	_flash = maxf(_flash, alpha)


## Phủ màu "K.O." (ấm, tối viền) cho đòn kết thúc trận.
func grade(amount: float) -> void:
	_grade = amount


func vs_splash(seconds: float) -> void:
	_vs = seconds
	_vs_t = 0.0


func name_plate(index: int) -> void:
	_plates[index] = 0.0


func clear_plates() -> void:
	_plates = [-1.0, -1.0]


func callout(text: String, ticks: int) -> void:
	_callout = {"text": text, "t": 0.0, "life": float(ticks) / 60.0}


## Công an ập vào: băng chữ lớn nhấp nháy đỏ – xanh (chỉ trình diễn).
func raid_cut_in() -> void:
	_raid = 0.0


func reset_round() -> void:
	_combos = [{}, {}]
	_trail = [1.0, 1.0]
	_last_hp = [1.0, 1.0]
	_letterbox_target = 0.0
	_grade = 0.0


func toggle_pause() -> void:
	var tree := get_tree()
	tree.paused = not tree.paused
	_pause_index = 0
	_pause_page = 0


func _process(delta: float) -> void:
	_time += delta
	# chân dung gà (con của _canvas, vẽ sau) không được đè lên bảng tạm dừng
	var paused: bool = get_tree().paused
	for portrait in _portraits:
		if portrait.visible == paused:
			portrait.visible = not paused
	var real_delta: float = delta / maxf(Engine.time_scale, 0.01)
	if not _announce.is_empty():
		_announce["t"] += real_delta
		if _announce["t"] >= _announce["life"]:
			_announce = {}
	_update_banner(paused)
	if not _cut_in.is_empty():
		_cut_in["t"] += real_delta
		if _cut_in["t"] >= _cut_in["life"]:
			_cut_in = {}
	for i in range(2):
		if not _combos[i].is_empty():
			_combos[i]["t"] += real_delta
			if _combos[i]["t"] > 1.6:
				_combos[i] = {}
		var ratio: float = director.fighters[i].hp_ratio()
		if ratio < _last_hp[i]:
			_trail_delay[i] = 0.55
			var lost: float = _last_hp[i] - ratio
			_bar_shake[i] = minf(10.0, 3.0 + lost * 120.0)
			_bar_flash[i] = 0.18
			_spawn_debris(i, ratio, lost)
		_last_hp[i] = ratio
		_bar_shake[i] = maxf(0.0, _bar_shake[i] - real_delta * 30.0)
		_bar_flash[i] = maxf(0.0, _bar_flash[i] - real_delta)
		if _trail_delay[i] > 0.0:
			_trail_delay[i] -= real_delta
		else:
			_trail[i] = move_toward(_trail[i], ratio, real_delta * 0.6)
		_trail[i] = maxf(_trail[i], ratio)
	for i in range(_debris.size() - 1, -1, -1):
		var d: Dictionary = _debris[i]
		d["t"] += real_delta
		d["vel"] += Vector2(0, 900) * real_delta
		d["pos"] += d["vel"] * real_delta
		d["rot"] += float(d["spin"]) * real_delta
		if d["t"] > 0.9:
			_debris.remove_at(i)
	for i in range(_popups.size() - 1, -1, -1):
		_popups[i]["t"] += real_delta
		if _popups[i]["t"] > 1.0:
			_popups.remove_at(i)
	_letterbox = move_toward(_letterbox, _letterbox_target, real_delta * 5.0)
	_flash = maxf(0.0, _flash - real_delta * 3.0)
	if _vs > 0.0:
		_vs_t += real_delta
		if _vs_t >= _vs:
			_vs = 0.0
	for i in range(2):
		if _plates[i] >= 0.0:
			_plates[i] += real_delta
	if not _callout.is_empty():
		_callout["t"] += real_delta
		if _callout["t"] >= _callout["life"]:
			_callout = {}
	if _raid >= 0.0:
		_raid += real_delta
	# Báo công an: còi hú dồn dập dần ở 10 giây cuối.
	if director.mode == &"police" and director.phase == BattleDirector.Phase.FIGHT and director.clock_ticks < 600:
		_siren_beep -= real_delta
		if _siren_beep <= 0.0:
			_siren_beep = 0.35 + 1.4 * float(director.clock_ticks) / 600.0
			director.sfx.play(&"siren", -14.0 + 8.0 * (1.0 - float(director.clock_ticks) / 600.0), 1.0)
	# Nhịp tim khi máu người chơi thấp.
	if director.phase == BattleDirector.Phase.FIGHT and director.fighters[0].hp_ratio() <= 0.25 and director.fighters[0].alive():
		_heartbeat += real_delta
		if _heartbeat >= 0.8:
			_heartbeat = 0.0
			director.sfx.play(&"heartbeat", -4.0)
	else:
		_heartbeat = 0.7
	_canvas.queue_redraw()


func _unhandled_input(event: InputEvent) -> void:
	if not get_tree().paused or not (event is InputEventKey) or not event.pressed or event.echo:
		return
	var code: int = (event as InputEventKey).physical_keycode
	get_viewport().set_input_as_handled()
	match code:
		KEY_W, KEY_UP, KEY_S, KEY_DOWN:
			_pause_index = 1 - _pause_index
		KEY_A, KEY_LEFT:
			_pause_page -= 1
		KEY_D, KEY_RIGHT:
			_pause_page += 1
		KEY_ESCAPE:
			toggle_pause()
		KEY_E, KEY_J, KEY_ENTER, KEY_SPACE:
			var picked: int = _pause_index # toggle_pause() đặt lại _pause_index = 0
			toggle_pause()
			if picked == 1:
				director.forfeit()


# ------------------------------------------------------------------ vẽ

func _text(pos: Vector2, text: String, size: int, color: Color = Color.WHITE,
		align: int = HORIZONTAL_ALIGNMENT_LEFT, width: float = -1.0, bold: bool = false, outline: int = 6) -> void:
	# Viền "đóng dấu" (UISkin.draw_string_crisp) – viền glyph của Godot lệch nét với font pixel phóng nguyên lần.
	UISkin.draw_string_crisp(_canvas, _font_bold if bold else _font, pos, text, align, width, size, color, outline, Color.BLACK)


## Độ lệch ngang của hàng y trong hp_frame.png (khung nghiêng "/").
func _slant(y: int) -> int:
	return (HP_H - 1 - y) / 2


## Gốc x (màn hình) của dải HUD 576 pixel thiết kế, căn giữa.
func _layout_x() -> float:
	return roundf(_canvas.size.x * 0.5 - LAYOUT_W)


## Điểm màn hình của toạ độ thiết kế p (bố cục P1); P2 lật gương quanh tâm màn hình.
func _art_point(i: int, p: Vector2) -> Vector2:
	var gx: float = _layout_x()
	if i == 1:
		return Vector2(gx + (LAYOUT_W - p.x) * PX, p.y * PX)
	return Vector2(gx + p.x * PX, p.y * PX)


## Đặt phép biến đổi vẽ theo pixel thiết kế tại p (P2 lật ngang). Nhớ _reset_xf() sau khi vẽ.
func _art_xf(i: int, p: Vector2, ofs: Vector2 = Vector2.ZERO) -> void:
	_canvas.draw_set_transform(_art_point(i, p) + ofs, 0.0, Vector2(-PX if i == 1 else PX, PX))


func _reset_xf() -> void:
	_canvas.draw_set_transform_matrix(Transform2D.IDENTITY)


## Điểm màn hình trên cửa sổ máu: u = 0..1 dọc thanh tính từ đầu chân dung, v = 0..1 từ trên xuống.
func _hp_point(i: int, u: float, v: float) -> Vector2:
	var y: float = float(HP_ROW0) + v * float(HP_ROW1 - HP_ROW0)
	var x: float = float(_slant(int(y)) + HP_INSET) + u * float(HP_LEN)
	return _art_point(i, BAR_POS + Vector2(x, y))


## Thanh máu arcade: khung vàng (ảnh), máu đỏ khối từng hàng pixel, vệt máu vừa mất (chớp trắng rồi rút dần),
## vệt sáng chạy, nhấp nháy khi máu thấp; Block Gauge xanh ở rãnh dưới.
func _draw_hp_bar(f: BattleDirector.Fighter, i: int) -> void:
	var ratio: float = f.hp_ratio()
	var low: bool = ratio <= 0.3 and ratio > 0.0
	var pulse: float = 0.5 + 0.5 * sin(_time * 9.0)
	var shake := Vector2(randf_range(-_bar_shake[i], _bar_shake[i]), randf_range(-_bar_shake[i], _bar_shake[i]) * 0.5).round()
	_art_xf(i, BAR_POS, shake)
	var frame_mod := Color.WHITE
	if low:
		frame_mod = Color(1.0, 0.62 + 0.38 * (1.0 - pulse), 0.55 + 0.45 * (1.0 - pulse))
	var frame: Texture2D = _art("hp_frame.png")
	if frame != null:
		_canvas.draw_texture(frame, Vector2.ZERO, frame_mod)
	var fill: int = roundi(ratio * float(HP_LEN))
	if ratio > 0.0:
		fill = maxi(fill, 1)
	var trail: int = roundi(clampf(_trail[i], 0.0, 1.0) * float(HP_LEN))
	var flashing: bool = _bar_flash[i] > 0.0
	var rows: int = HP_ROW1 - HP_ROW0
	var glint: int = int(fmod(_time * 70.0 + float(i) * 120.0, float(HP_LEN) + 220.0)) - 40
	for y in range(HP_ROW0, HP_ROW1):
		var r: int = y - HP_ROW0
		var tt: float = float(r) / float(rows - 1)
		var x0: float = float(_slant(y) + HP_INSET)
		if trail > fill:
			var chip: Color = Color.WHITE if flashing else Color(1.0, 0.8, 0.68).lerp(Color(0.72, 0.24, 0.22), tt)
			_canvas.draw_rect(Rect2(x0 + float(fill), y, float(trail - fill), 1), chip)
		if fill <= 0:
			continue
		var c: Color = HP_ROW_COLORS[r]
		if low:
			c = c.lerp(Color(1.0, 0.84, 0.3) if r < 5 else Color(1.0, 0.42, 0.08), pulse * 0.6 * (1.0 - tt * 0.5))
		_canvas.draw_rect(Rect2(x0, y, float(fill), 1), c)
		# vệt sáng chạy chéo theo độ nghiêng khung
		var g0: int = clampi(glint, 0, fill)
		var g1: int = clampi(glint + 6, 0, fill)
		if g1 > g0:
			_canvas.draw_rect(Rect2(x0 + float(g0), y, float(g1 - g0), 1), Color(1, 1, 1, 0.26 if r > 0 else 0.5))
		# mép cắt sáng ở đầu thanh máu
		_canvas.draw_rect(Rect2(x0 + float(fill - 1), y, 1, 1), Color(1.0, 0.95, 0.82, 0.9 if r < rows - 2 else 0.5))
	# vạch chia 10% (chấm tối ở chân thanh)
	for k in range(1, 10):
		var u: int = roundi(float(HP_LEN) * float(k) / 10.0)
		if u < fill - 1:
			for y in [HP_ROW1 - 2, HP_ROW1 - 1]:
				_canvas.draw_rect(Rect2(_slant(y) + HP_INSET + u, y, 1, 1), Color(0, 0, 0, 0.32))
	# Block Gauge
	var guard_ratio: float = clampf(f.guard / BattleDirector.GUARD_MAX, 0.0, 1.0)
	var guard_fill: int = roundi(guard_ratio * float(GUARD_LEN))
	for y in range(GUARD_ROW0, GUARD_ROW1):
		var c: Color = GUARD_ROW_COLORS[y - GUARD_ROW0]
		if f.break_pending:
			c = Color(0.62, 0.62, 0.66).darkened(0.2 * float(y - GUARD_ROW0))
		elif guard_ratio < 0.3:
			c = c.lerp(Color.WHITE, 0.5 + 0.5 * sin(_time * 14.0))
		_canvas.draw_rect(Rect2(_slant(y) + HP_INSET, y, guard_fill, 1), c)
	_reset_xf()
	# số máu ở đầu thanh cạnh chân dung
	var top: float = (BAR_POS.y + float(HP_ROW0)) * PX
	var baseline: float = UISkin.baseline_in(top, float(HP_ROW1 - HP_ROW0) * PX, UISkin.FS_BODY, true) + shake.y
	var near: Vector2 = _art_point(i, BAR_POS + Vector2(_slant(12) + HP_INSET + 5, 0))
	if i == 0:
		_text(Vector2(near.x + shake.x, baseline), str(f.hp()), UISkin.FS_BODY, Color.WHITE, HORIZONTAL_ALIGNMENT_LEFT, -1, true, 5)
	else:
		_text(Vector2(near.x - 200.0 + shake.x, baseline), str(f.hp()), UISkin.FS_BODY, Color.WHITE, HORIZONTAL_ALIGNMENT_RIGHT,
			200.0, true, 5)


## Khung chân dung (nền màu phe: P1 đỏ ấm, P2 xanh) + bảng tên + dòng chủ gà · giống · cấp.
func _draw_identity(f: BattleDirector.Fighter, i: int) -> void:
	var warm: bool = i == 0
	var top_c: Color = Color(0.98, 0.62, 0.3) if warm else Color(0.45, 0.72, 0.98)
	var bot_c: Color = Color(0.42, 0.08, 0.06) if warm else Color(0.08, 0.14, 0.38)
	var hurt: bool = f.hp_ratio() <= 0.3 and f.alive()
	_art_xf(i, PORTRAIT_POS + Vector2(3, 3))
	for y in range(40):
		var c: Color = top_c.lerp(bot_c, float(y) / 39.0)
		if hurt:
			c = c.lerp(Color(0.9, 0.1, 0.05), 0.35 * (0.5 + 0.5 * sin(_time * 9.0)))
		_canvas.draw_rect(Rect2(0, y, 40, 1), c)
	# tia sáng chéo nền chân dung
	for k in range(3):
		var x0: int = 10 + k * 13
		_canvas.draw_colored_polygon(PackedVector2Array([Vector2(x0, 0), Vector2(x0 + 4, 0), Vector2(x0 - 8, 40),
			Vector2(x0 - 12, 40)]), Color(1, 1, 1, 0.1))
	_reset_xf()
	_art_xf(i, PORTRAIT_POS)
	var pf: Texture2D = _art("portrait_frame.png")
	if pf != null:
		_canvas.draw_texture(pf, Vector2.ZERO)
	# bảng tên: dải tối nghiêng có viền vàng, vạch màu phe ở đầu
	_art_xf(i, PLATE_POS)
	var pw: int = int(PLATE_SIZE.x)
	var ph: int = int(PLATE_SIZE.y)
	for y in range(ph):
		var x1: int = pw - y
		var c := Color(0.09, 0.05, 0.04, 0.9).lerp(Color(0.2, 0.1, 0.07, 0.9), float(y) / float(ph))
		if y == 0:
			c = Color(1.0, 0.86, 0.46)
		elif y == ph - 1:
			c = Color(0.55, 0.32, 0.1)
		elif y == 1 or y == ph - 2:
			c = Color(0.16, 0.07, 0.04)
		_canvas.draw_rect(Rect2(0, y, x1, 1), c)
		if y > 1 and y < ph - 2:
			_canvas.draw_rect(Rect2(0, y, 3, 1), Color(0.86, 0.2, 0.14) if warm else Color(0.25, 0.5, 0.95))
	_reset_xf()
	var plate_l: Vector2 = _art_point(i, PLATE_POS + Vector2(7, 0))
	var name_base: float = UISkin.baseline_in(PLATE_POS.y * PX, PLATE_SIZE.y * PX, UISkin.FS_BODY, true)
	var owner_line: String = "%s · %s Lv%d" % [String(f.side.get("owner", "")), GameState.BREED_NAMES[int(f.side["breed"])],
		int(f.side["lv"])]
	var span: float = (PLATE_SIZE.x - 20.0) * PX
	if i == 0:
		_text(Vector2(plate_l.x, name_base), String(f.side["name"]).to_upper(), UISkin.FS_BODY, Color.WHITE,
			HORIZONTAL_ALIGNMENT_LEFT, span, true, 5)
		_text(Vector2(plate_l.x, name_base + 30.0), owner_line, UISkin.FS_BODY, Color(0.96, 0.9, 0.76),
			HORIZONTAL_ALIGNMENT_LEFT, span + 60.0, false, 4)
	else:
		_text(Vector2(plate_l.x - span, name_base), String(f.side["name"]).to_upper(), UISkin.FS_BODY, Color.WHITE,
			HORIZONTAL_ALIGNMENT_RIGHT, span, true, 5)
		_text(Vector2(plate_l.x - span - 60.0, name_base + 30.0), owner_line, UISkin.FS_BODY, Color(0.96, 0.9, 0.76),
			HORIZONTAL_ALIGNMENT_RIGHT, span + 60.0, false, 4)
	var portrait: TextureRect = _portraits[i]
	var inner: Vector2 = _art_point(i, PORTRAIT_POS + Vector2(3, 3))
	portrait.position = inner if i == 0 else inner - Vector2(portrait.size.x, 0)
	portrait.modulate = Color.WHITE if f.alive() else Color(0.45, 0.42, 0.42)


## Thanh nộ (Special) 5 vạch: khung vàng, mỗi ô tô cam theo hàng pixel; vạch đầy nhấp nháy sáng.
func _draw_special(f: BattleDirector.Fighter, right: bool, w: float, h: float) -> void:
	var bars: int = f.special.get_available_bars()
	var partial: float = f.special.get_partial_bar_ratio()
	var seg: int = 19
	var total: int = seg * SpecialGaugeComponent.MAX_BARS - 1
	var sx: float = w - 40.0 - float(total) * PX - 40.0 if right else 40.0
	var sy: float = h - 40.0
	_text(Vector2(sx + (float(total) * PX + 10.0 if right else -30.0), sy + 14), str(bars), UISkin.FS_BIG,
		SPECIAL_COLOR if bars > 0 else Color(0.6, 0.6, 0.6), HORIZONTAL_ALIGNMENT_LEFT, -1, true)
	_canvas.draw_set_transform(Vector2(sx, sy), 0.0, Vector2(PX, PX))
	_canvas.draw_rect(Rect2(-3, -3, total + 6, 13), Color(0.16, 0.08, 0.04))
	_canvas.draw_rect(Rect2(-2, -2, total + 4, 11), Color(0.88, 0.62, 0.22))
	_canvas.draw_rect(Rect2(-2, -2, total + 4, 1), Color(1.0, 0.92, 0.6))
	_canvas.draw_rect(Rect2(-2, 8, total + 4, 1), Color(0.5, 0.28, 0.08))
	_canvas.draw_rect(Rect2(-1, -1, total + 2, 9), Color(0.16, 0.08, 0.04))
	var rows: Array[Color] = [Color(1.0, 0.95, 0.7), Color(1.0, 0.78, 0.3), Color(0.99, 0.62, 0.14), Color(0.92, 0.48, 0.08),
		Color(0.78, 0.34, 0.06), Color(0.58, 0.22, 0.05), Color(0.42, 0.15, 0.04)]
	for b in range(SpecialGaugeComponent.MAX_BARS):
		var x0: int = b * seg
		_canvas.draw_rect(Rect2(x0, 0, seg - 1, 7), Color(0.1, 0.05, 0.04))
		var fill: float = 1.0 if b < bars else (partial if b == bars else 0.0)
		var fw: int = roundi(float(seg - 1) * fill)
		if fw <= 0:
			continue
		for y in range(7):
			var c: Color = rows[y]
			if b >= bars:
				c = c.darkened(0.45)
			else:
				c = c.lerp(Color(1, 1, 0.8), 0.2 + 0.2 * sin(_time * 6.0 + float(b)))
			_canvas.draw_rect(Rect2(x0, y, fw, 1), c)
	_reset_xf()
	_text(Vector2(sx, sy - 10), "SPECIAL", UISkin.FS_SMALL, SPECIAL_COLOR, HORIZONTAL_ALIGNMENT_LEFT, -1, true, 4)


func _spawn_debris(i: int, ratio: float, lost: float) -> void:
	if _canvas == null or _canvas.size.x <= 0.0:
		return
	var count: int = clampi(int(lost * 120.0), 3, 16)
	var colors: Array[Color] = [Color(0.95, 0.2, 0.15), Color(1.0, 0.6, 0.3), Color(1, 1, 1)]
	for k in range(count):
		var u: float = ratio + randf() * lost
		_debris.append({"pos": _hp_point(i, u, randf()),
			"vel": Vector2(randf_range(-140, 140), randf_range(-260, -60)),
			"rot": randf() * TAU, "spin": randf_range(-12, 12), "size": randf_range(3.0, 7.0), "t": 0.0,
			"color": colors[randi() % colors.size()]})


func _draw_hud() -> void:
	if director == null or director.fighters.size() < 2:
		return
	var size: Vector2 = _canvas.size
	var w: float = size.x
	var h: float = size.y
	_draw_backdrop(w, h)

	for i in range(2):
		var f: BattleDirector.Fighter = director.fighters[i]
		_draw_hp_bar(f, i)
		_draw_identity(f, i)
		_draw_round_pips(i)
	_draw_clock(w)
	for i in range(2):
		var f: BattleDirector.Fighter = director.fighters[i]
		var right: bool = i == 1
		_draw_special(f, right, w, h)

		# Combo
		if not _combos[i].is_empty():
			var c: Dictionary = _combos[i]
			var pop: float = 1.0 + maxf(0.0, 0.3 - float(c["t"])) * 1.5
			var cx: float = 30.0 if not right else w - 230.0
			var cy: float = 340.0
			var alpha: float = clampf(1.6 - float(c["t"]), 0.0, 1.0)
			_text(Vector2(cx, cy), "%d" % int(c["hits"]), int(66 * pop), Color(1.0, 0.85, 0.3, alpha),
				HORIZONTAL_ALIGNMENT_LEFT, -1, true, 8)
			_text(Vector2(cx + 4, cy + 32.0), "ĐÒN LIÊN HOÀN", UISkin.FS_BODY, Color(1, 1, 1, alpha), HORIZONTAL_ALIGNMENT_LEFT, -1, true, 5)
			_text(Vector2(cx + 4, cy + 62.0), "%d sát thương" % int(c["damage"]), UISkin.FS_BODY, Color(1.0, 0.75, 0.6, alpha),
				HORIZONTAL_ALIGNMENT_LEFT, -1, false, 4)

	_draw_police(w, h)
	_draw_cards(director.fighters[0], w, h)
	_draw_objectives()

	for p in _popups:
		var f: BattleDirector.Fighter = director.fighters[int(p["index"])]
		var world: Vector2 = f.body.global_position + Vector2(0, -150)
		var screen: Vector2 = director.get_viewport().get_canvas_transform() * world
		var color: Color = p["color"]
		color.a = clampf(1.2 - float(p["t"]) * 1.2, 0.0, 1.0)
		_text(screen + Vector2(-200, -float(p["t"]) * 40.0), String(p["text"]), UISkin.FS_BODY, color,
			HORIZONTAL_ALIGNMENT_CENTER, 400, true, 5)

	for d in _debris:
		var c: Color = d["color"]
		c.a = clampf(1.0 - float(d["t"]) / 0.9, 0.0, 1.0)
		var half: float = float(d["size"]) * 0.5
		var rot: float = float(d["rot"])
		var p: Vector2 = d["pos"]
		var pts := PackedVector2Array()
		for corner in [Vector2(-half, -half * 0.6), Vector2(half, -half * 0.6), Vector2(half, half * 0.6), Vector2(-half, half * 0.6)]:
			pts.append(p + (corner as Vector2).rotated(rot))
		_canvas.draw_colored_polygon(pts, c)

	if director.rush_clash > 0:
		var a: int = director.fighters[0].mash
		var b: int = director.fighters[1].mash
		var share: float = 0.5 if a + b == 0 else float(a) / float(a + b)
		var meter := Rect2(w * 0.5 - 220.0, h * 0.28, 440.0, 22.0)
		_canvas.draw_rect(meter.grow(4), PANEL)
		_canvas.draw_rect(Rect2(meter.position, Vector2(meter.size.x * share, meter.size.y)), HP_COLOR)
		_canvas.draw_rect(Rect2(meter.position + Vector2(meter.size.x * share, 0), Vector2(meter.size.x * (1.0 - share), meter.size.y)), GUARD_COLOR)
		_canvas.draw_rect(meter.grow(4), FRAME, false, 3.0)
		_text(Vector2(0, h * 0.28 - 12.0), "BẤM H LIÊN TỤC!  %d – %d" % [a, b], UISkin.FS_BODY,
			Color(1.0, 0.85, 0.3).lerp(Color.WHITE, 0.5 + 0.5 * sin(_time * 16.0)), HORIZONTAL_ALIGNMENT_CENTER, w, true, 5)

	if hint != "":
		_text(Vector2(0, 162), hint, UISkin.FS_BODY, Color(0.9, 1.0, 0.9), HORIZONTAL_ALIGNMENT_CENTER, w, false, 5)
	_draw_cinematic(w, h)

	if not _cut_in.is_empty():
		_draw_cut_in(w, h)
	if _raid >= 0.0:
		_draw_raid(w, h)
	_text(Vector2(0, h - 8), "A/D đi · W nhảy · S cúi · J nhẹ · K vừa · L mạnh · H đặc biệt · U/I/O thẻ · giữ lùi = đỡ · Esc: bảng chiêu",
		UISkin.FS_SMALL, Color(0.95, 0.93, 0.86, 0.92), HORIZONTAL_ALIGNMENT_CENTER, w, true, 4)

	if get_tree().paused:
		_draw_pause(w, h)


## Bảng tạm dừng: tiêu đề + lựa chọn ở dải trên, bảng chiêu (khung gỗ, giấy) chiếm phần dưới màn hình.
## Bảng chiêu dài (nhiều đòn + combo) chia trang – A/D lật trang; không dòng nào tràn ra ngoài khung.
func _draw_pause(w: float, h: float) -> void:
	_canvas.draw_rect(Rect2(0, 0, w, h), Color(0, 0, 0, 0.7))
	var player: BattleDirector.Fighter = director.fighters[0]
	var panel := Rect2(32, 16, w - 64.0, h - 32.0)
	var inner_x: float = panel.position.x + 30.0
	var inner_w: float = panel.size.x - 60.0
	var top: float = panel.position.y + 152.0
	var bottom: float = panel.end.y - 44.0
	var pages: Array = pause_pages(player.kit, String(player.kdef.get("combos", "")), inner_w, bottom - top)
	_pause_page = clampi(_pause_page, 0, pages.size() - 1)
	var rows: Array = pages[_pause_page]
	if pages.size() == 1:
		# vừa một trang: khung ôm nội dung
		var used: float = 0.0
		for r in rows:
			used += float(r["h"])
		panel.size.y = minf(panel.size.y, 152.0 + used + 30.0)
	UISkin.draw_panel(_canvas, panel, &"wood")
	_text(Vector2(inner_x, panel.position.y + 76.0), "TẠM DỪNG", UISkin.FS_HUGE, UISkin.INK_RED, HORIZONTAL_ALIGNMENT_LEFT, -1, true, 0)
	var options: Array[String] = ["Tiếp tục", "Rời sân tập" if director.mode == &"practice" else "Bỏ cuộc (tính thua)"]
	var ox: float = inner_x + UISkin.text_size("TẠM DỪNG", UISkin.FS_HUGE, true).x + 56.0
	for i in range(2):
		var sel: bool = i == _pause_index
		var oy: float = panel.position.y + 52.0 + float(i) * 34.0
		if sel:
			_canvas.draw_texture(UISkin.texture("cursor"), Vector2(ox - 30.0, oy - 18.0))
		_text(Vector2(ox, oy), options[i], UISkin.FS_BODY, UISkin.INK_RED if sel else UISkin.INK_SOFT, HORIZONTAL_ALIGNMENT_LEFT, -1,
			sel, 0)
	_canvas.draw_rect(Rect2(inner_x, panel.position.y + 100.0, inner_w, 2.0), Color(UISkin.INK_SOFT, 0.5))
	_text(Vector2(inner_x, panel.position.y + 134.0), "BẢNG CHIÊU", UISkin.FS_BODY, UISkin.INK_RED, HORIZONTAL_ALIGNMENT_LEFT, -1, true, 0)
	_text(Vector2(inner_x, panel.position.y + 134.0), "J = L · K = M · L = H · H = S", UISkin.FS_BODY, UISkin.INK_SOFT,
		HORIZONTAL_ALIGNMENT_RIGHT, inner_w, false, 0)
	var y: float = top
	for r in rows:
		var base: float = y + 22.0
		match String(r["kind"]):
			"move":
				_text(Vector2(inner_x, base), String(r["name"]), UISkin.FS_BODY, UISkin.INK, HORIZONTAL_ALIGNMENT_LEFT, -1, false, 0)
				var kb: float = base + (30.0 if bool(r["split"]) else 0.0)
				_text(Vector2(inner_x, kb), String(r["keys"]), UISkin.FS_BODY, UISkin.INK_RED, HORIZONTAL_ALIGNMENT_RIGHT, inner_w,
					true, 0)
			"note":
				_text(Vector2(inner_x, base), String(r["name"]), UISkin.FS_BODY, UISkin.INK_SOFT, HORIZONTAL_ALIGNMENT_LEFT, -1, false, 0)
			"head":
				_canvas.draw_rect(Rect2(inner_x, y + 4.0, inner_w, 2.0), Color(UISkin.INK_SOFT, 0.35))
				_text(Vector2(inner_x, base + 6.0), String(r["name"]), UISkin.FS_BODY, UISkin.INK_RED, HORIZONTAL_ALIGNMENT_LEFT, -1,
					true, 0)
			"combo":
				_canvas.draw_rect(Rect2(inner_x + 6.0, y + 12.0, 6.0, 6.0), UISkin.INK_RED)
				_text(Vector2(inner_x + 24.0, base), String(r["name"]), UISkin.FS_BODY, UISkin.INK, HORIZONTAL_ALIGNMENT_LEFT, -1,
					false, 0)
		y += float(r["h"])
	if pages.size() > 1:
		var foot: String = "◄ A   Trang %d/%d   D ►" % [_pause_page + 1, pages.size()]
		_text(Vector2(inner_x, panel.end.y - 18.0), foot, UISkin.FS_BODY, UISkin.INK_SOFT, HORIZONTAL_ALIGNMENT_RIGHT, inner_w,
			true, 0)


## Chia bảng chiêu thành trang: [[{kind: move|note|head|combo, name, keys, split, h}…]…]. Tên đòn + phím chung một hàng nếu
## đủ chỗ, không thì phím xuống hàng dưới; combo tách theo "·", mỗi combo một hàng (combo quá dài thì bẻ tiếp).
static func pause_pages(kit_id: StringName, combos: String, width: float, height: float) -> Array:
	var rows: Array = []
	for entry in Moves.move_list(kit_id):
		var label: String = String(entry[0])
		var keys: String = String(entry[1])
		if keys == "":
			for line in _wrap_text(label, width):
				rows.append({"kind": "note", "name": line, "keys": "", "split": false, "h": 30.0})
			continue
		var split: bool = UISkin.text_size(label, UISkin.FS_BODY).x + UISkin.text_size(keys, UISkin.FS_BODY, true).x + 24.0 > width
		rows.append({"kind": "move", "name": label, "keys": keys, "split": split, "h": 60.0 if split else 30.0})
	var list: String = combos.strip_edges()
	if list.begins_with("Combo:"):
		list = list.substr(6)
	var items: PackedStringArray = list.split("·", false)
	if not items.is_empty():
		rows.append({"kind": "head", "name": "COMBO GỢI Ý", "keys": "", "split": false, "h": 40.0})
		for item in items:
			for line in _wrap_text(item.strip_edges(), width - 24.0):
				rows.append({"kind": "combo", "name": line, "keys": "", "split": false, "h": 30.0})
	var pages: Array = [[]]
	var used: float = 0.0
	for r in rows:
		var rh: float = float(r["h"])
		if used + rh > height and not (pages[-1] as Array).is_empty():
			pages.append([])
			used = 0.0
		if String(r["kind"]) == "combo" and (pages[-1] as Array).is_empty() and pages.size() > 1:
			# combo sang trang mới: lặp lại tiêu đề cho dễ hiểu
			pages[-1].append({"kind": "head", "name": "COMBO GỢI Ý (tiếp)", "keys": "", "split": false, "h": 40.0})
			used = 40.0
		pages[-1].append(r)
		used += rh
	return pages


## Bẻ dòng theo từ cho vừa width (FS_BODY).
static func _wrap_text(text: String, width: float) -> PackedStringArray:
	var out := PackedStringArray()
	var line: String = ""
	for word in text.split(" ", false):
		var trial: String = word if line == "" else line + " " + word
		if line != "" and UISkin.text_size(trial, UISkin.FS_BODY).x > width:
			out.append(line)
			line = word
		else:
			line = trial
	if line != "":
		out.append(line)
	return out


## Lớp dưới HUD: phủ màu K.O., viền đỏ nhịp tim khi máu thấp.
func _draw_backdrop(w: float, h: float) -> void:
	if _grade > 0.0:
		_canvas.draw_rect(Rect2(0, 0, w, h), Color(0.35, 0.12, 0.02, 0.18 * _grade))
		for k in range(6):
			var a: float = 0.1 * _grade * float(6 - k) / 6.0
			var e: float = float(k) * 22.0
			_canvas.draw_rect(Rect2(0, e, w, 22), Color(0, 0, 0, a))
			_canvas.draw_rect(Rect2(0, h - e - 22.0, w, 22), Color(0, 0, 0, a))
	var p: BattleDirector.Fighter = director.fighters[0]
	if p.hp_ratio() <= 0.25 and p.alive() and director.phase == BattleDirector.Phase.FIGHT:
		var beat: float = pow(maxf(0.0, sin(_time * TAU * 1.25)), 6.0)
		var strength: float = (0.25 - p.hp_ratio()) / 0.25 * 0.5 + 0.25
		for k in range(8):
			var a: float = strength * (0.4 + 0.6 * beat) * float(8 - k) / 8.0 * 0.38
			var e: float = float(k) * 9.0
			var c := Color(0.85, 0.05, 0.02, a)
			_canvas.draw_rect(Rect2(0, e, w, 9), c)
			_canvas.draw_rect(Rect2(0, h - e - 9.0, w, 9), c)
			_canvas.draw_rect(Rect2(e, 0, 9, h), c)
			_canvas.draw_rect(Rect2(w - e - 9.0, 0, 9, h), c)


## Dải đen điện ảnh, màn VS, bảng tên khi ra sân, lời bình (HOÀN HẢO / LỘI NGƯỢC DÒNG), chớp màn hình.
func _draw_cinematic(w: float, h: float) -> void:
	if _letterbox > 0.0:
		var bar: float = h * 0.11 * _letterbox
		_canvas.draw_rect(Rect2(0, 0, w, bar), Color(0, 0, 0, 0.92))
		_canvas.draw_rect(Rect2(0, h - bar, w, bar), Color(0, 0, 0, 0.92))
	for i in range(2):
		if _plates[i] >= 0.0:
			_draw_plate(i, w, h)
	if _vs > 0.0:
		_draw_vs(w, h)
	if director.phase == BattleDirector.Phase.INTRO and not director.untimed() and director.cinematics:
		_text(Vector2(0, 162), "J / K / L / H: bỏ qua", UISkin.FS_BODY, Color(1, 1, 1, 0.6 + 0.3 * sin(_time * 4.0)),
			HORIZONTAL_ALIGNMENT_CENTER, w, false, 4)
	if not _callout.is_empty():
		var t: float = float(_callout["t"])
		var a: float = clampf(minf(t * 6.0, (float(_callout["life"]) - t) * 3.0), 0.0, 1.0)
		var sc: float = 1.0 + maxf(0.0, 0.2 - t) * 2.0
		_text(Vector2(0, h * 0.56), String(_callout["text"]), int(44 * sc), Color(1.0, 0.95, 0.55, a),
			HORIZONTAL_ALIGNMENT_CENTER, w, true, 9)
	if _flash > 0.0:
		var c: Color = _flash_color
		c.a = _flash
		_canvas.draw_rect(Rect2(0, 0, w, h), c)


func _draw_plate(i: int, w: float, h: float) -> void:
	var f: BattleDirector.Fighter = director.fighters[i]
	var t: float = _plates[i]
	var k: float = clampf(t / 0.25, 0.0, 1.0)
	var right: bool = i == 1
	var pw: float = 420.0
	var x: float = lerpf(-pw, 40.0, k) if not right else lerpf(w, w - pw - 40.0, k)
	var y: float = h * 0.66
	var panel := Rect2(x, y, pw, 112)
	_canvas.draw_rect(panel, Color(0.06, 0.04, 0.03, 0.88))
	_canvas.draw_rect(Rect2(panel.position, Vector2(pw, 5)), HP_COLOR if not right else GUARD_COLOR)
	_canvas.draw_rect(panel, FRAME, false, 2.0)
	var align: int = HORIZONTAL_ALIGNMENT_RIGHT if right else HORIZONTAL_ALIGNMENT_LEFT
	_text(Vector2(x + 16, y + 48), String(f.side["name"]).to_upper(), UISkin.FS_BIG, Color.WHITE, align, pw - 32.0, true, 6)
	_text(Vector2(x + 16, y + 78), "Chủ gà: %s" % String(f.side.get("owner", "")), UISkin.FS_BODY, Color(0.9, 0.9, 0.9), align, pw - 32.0, false, 4)
	_text(Vector2(x + 16, y + 104), "%s · Lv%d" % [GameState.BREED_NAMES[int(f.side["breed"])], int(f.side["lv"])], UISkin.FS_BODY,
		FRAME, align, pw - 32.0, true, 4)


func _draw_vs(w: float, h: float) -> void:
	var t: float = _vs_t
	var a: float = clampf(minf(t * 5.0, (_vs - t) * 4.0), 0.0, 1.0)
	var slide: float = (1.0 - clampf(t / 0.2, 0.0, 1.0)) * w * 0.5
	_canvas.draw_colored_polygon(PackedVector2Array([Vector2(-slide, h * 0.3), Vector2(w * 0.54 - slide, h * 0.3),
		Vector2(w * 0.46 - slide, h * 0.7), Vector2(-slide, h * 0.7)]), Color(0.55, 0.1, 0.06, 0.85 * a))
	_canvas.draw_colored_polygon(PackedVector2Array([Vector2(w * 0.54 + slide, h * 0.3), Vector2(w + slide, h * 0.3),
		Vector2(w + slide, h * 0.7), Vector2(w * 0.46 + slide, h * 0.7)]), Color(0.1, 0.18, 0.45, 0.85 * a))
	for i in range(2):
		var f: BattleDirector.Fighter = director.fighters[i]
		var align: int = HORIZONTAL_ALIGNMENT_LEFT if i == 0 else HORIZONTAL_ALIGNMENT_RIGHT
		var x: float = 60.0 - slide if i == 0 else slide
		_text(Vector2(x, h * 0.5 + 12), String(f.side["name"]).to_upper(), UISkin.FS_BIG, Color(1, 1, 1, a), align, w - 60.0, true, 8)
		_text(Vector2(x, h * 0.5 + 46), "%s · %s" % [String(f.side.get("owner", "")), GameState.BREED_NAMES[int(f.side["breed"])]],
			UISkin.FS_BODY, Color(1.0, 0.85, 0.5, a), align, w - 60.0, false, 5)
	var vs_scale: float = 1.0 + maxf(0.0, 0.25 - t) * 4.0
	_text(Vector2(0, h * 0.5 + 24), "VS", int(88 * vs_scale), Color(1.0, 0.92, 0.5, a), HORIZONTAL_ALIGNMENT_CENTER, w, true, 12)


## Huy chương hiệp thắng dưới đầu trong thanh máu + "ĐIỂM QUYẾT ĐỊNH" khi chỉ còn một hiệp nữa là thắng trận.
func _draw_round_pips(i: int) -> void:
	var need: int = director.rounds_to_win
	if need <= 1:
		return
	var wins: int = director.round_wins[i]
	var empty: Texture2D = _art("pip_empty.png")
	var won: Texture2D = _art("pip_win.png")
	for k in range(need):
		var p := Vector2(236.0 - float(k) * 15.0, 40.0)
		_art_xf(i, p)
		if k < wins:
			var glow: float = 0.5 + 0.5 * sin(_time * 5.0 + float(k))
			_canvas.draw_rect(Rect2(-1, -1, 14, 14), Color(1.0, 0.8, 0.3, 0.18 + 0.2 * glow))
			if won != null:
				_canvas.draw_texture(won, Vector2.ZERO, Color.WHITE.lerp(Color(1.0, 1.0, 0.85), glow * 0.4))
		elif empty != null:
			_canvas.draw_texture(empty, Vector2.ZERO)
	_reset_xf()
	if wins == need - 1 and director.phase in [BattleDirector.Phase.FIGHT, BattleDirector.Phase.ROUND_INTRO]:
		var pulse: float = 0.6 + 0.4 * sin(_time * 6.0)
		var edge: Vector2 = _art_point(i, Vector2(248.0, 0.0))
		var y: float = (40.0 + 12.0) * PX + 16.0
		if i == 0:
			_text(Vector2(edge.x - 300.0, y), "ĐIỂM QUYẾT ĐỊNH", UISkin.FS_SMALL, Color(1.0, 0.45, 0.25, pulse),
				HORIZONTAL_ALIGNMENT_RIGHT, 300.0, true, 4)
		else:
			_text(Vector2(edge.x, y), "ĐIỂM QUYẾT ĐỊNH", UISkin.FS_SMALL, Color(1.0, 0.45, 0.25, pulse),
				HORIZONTAL_ALIGNMENT_LEFT, -1, true, 4)


## Huy hiệu giữa (mào gà + bát giác vàng) chứa đồng hồ; thẻ "HIỆP n" bên dưới khi trận nhiều hiệp.
func _draw_clock(w: float) -> void:
	var gx: float = roundf(w * 0.5 - LAYOUT_W)
	var origin := Vector2(gx + EMBLEM_POS.x * PX, EMBLEM_POS.y * PX)
	var urgent: bool = director.overtime or (director.clock_ticks < 600 and not director.untimed())
	var pulse: float = 0.5 + 0.5 * sin(_time * 10.0)
	var tint := Color.WHITE
	if urgent and director.phase == BattleDirector.Phase.FIGHT:
		tint = Color(1.0, 0.7 + 0.3 * pulse, 0.65 + 0.35 * pulse)
	var emblem: Texture2D = _art("emblem.png")
	if emblem != null:
		_canvas.draw_set_transform(origin, 0.0, Vector2(PX, PX))
		_canvas.draw_texture(emblem, Vector2.ZERO, tint)
		_reset_xf()
	var label: String = "--" # font pixel không có "∞"
	if not director.untimed():
		label = "%02d" % int(ceil(float(maxi(director.clock_ticks, 0)) / 60.0))
	var color: Color = Color(1.0, 0.95, 0.72)
	if urgent:
		color = Color(1.0, 0.42, 0.28).lerp(Color(1.0, 0.85, 0.6), pulse * 0.5)
	var panel := Rect2(origin + EMBLEM_PANEL.position * PX, EMBLEM_PANEL.size * PX)
	_text(Vector2(panel.position.x, UISkin.baseline_in(panel.position.y, panel.size.y, UISkin.FS_HUGE, true) + 2.0), label,
		UISkin.FS_HUGE, color, HORIZONTAL_ALIGNMENT_CENTER, panel.size.x, true, 6)
	if director.rounds_to_win > 1:
		var tab: Texture2D = _art("round_tab.png")
		var tp := Vector2(gx + TAB_POS.x * PX, TAB_POS.y * PX)
		if tab != null:
			_canvas.draw_set_transform(tp, 0.0, Vector2(PX, PX))
			_canvas.draw_texture(tab, Vector2.ZERO)
			_reset_xf()
		var tab_text: String = "HIỆP PHỤ" if director.overtime else "HIỆP %d" % director.round_index
		_text(Vector2(tp.x, UISkin.baseline_in(tp.y + 2.0 * PX, 10.0 * PX, UISkin.FS_BODY, true)), tab_text, UISkin.FS_BODY,
			Color(1.0, 0.93, 0.7), HORIZONTAL_ALIGNMENT_CENTER, 56.0 * PX, true, 4)


## Báo công an: dòng đếm ngược dưới đồng hồ + đèn đỏ/xanh hai mép màn hình mạnh dần ở 10 giây cuối.
## Hell Mode: nhãn đỏ dưới đồng hồ.
func _draw_police(w: float, h: float) -> void:
	if director.hell_mode and director.mode != &"police":
		_text(Vector2(0, 160), "HELL MODE", UISkin.FS_SMALL, Color(1.0, 0.35, 0.2, 0.75 + 0.25 * sin(_time * 5.0)),
			HORIZONTAL_ALIGNMENT_CENTER, w, true, 4)
	if director.mode != &"police" or director.raid:
		return
	var secs: int = int(ceil(float(maxi(director.clock_ticks, 0)) / 60.0))
	var urgent: float = clampf(1.0 - float(director.clock_ticks) / 600.0, 0.0, 1.0)
	var pulse: float = 0.5 + 0.5 * sin(_time * (4.0 + 10.0 * urgent))
	_text(Vector2(0, 132), "Công an tới trong %d…" % secs, UISkin.FS_BODY, Color(0.7, 0.85, 1.0).lerp(Color(1.0, 0.4, 0.35), urgent * pulse),
		HORIZONTAL_ALIGNMENT_CENTER, w, true, 6)
	if director.phase != BattleDirector.Phase.FIGHT:
		return
	var level: float = 0.12 + 0.55 * urgent
	var swap: bool = int(_time * (3.0 + 6.0 * urgent)) % 2 == 0
	for k in range(6):
		var a: float = level * float(6 - k) / 6.0 * (0.4 + 0.6 * pulse)
		var e: float = float(k) * 12.0
		var left := Color(0.95, 0.1, 0.1, a) if swap else Color(0.15, 0.35, 1.0, a)
		var right := Color(0.15, 0.35, 1.0, a) if swap else Color(0.95, 0.1, 0.1, a)
		_canvas.draw_rect(Rect2(e, 0, 12, h), left)
		_canvas.draw_rect(Rect2(w - e - 12.0, 0, 12, h), right)


func _draw_raid(w: float, h: float) -> void:
	var t: float = _raid
	var k: float = clampf(t / 0.15, 0.0, 1.0)
	var swap: bool = int(t * 8.0) % 2 == 0
	_canvas.draw_rect(Rect2(0, 0, w, h), (Color(0.9, 0.1, 0.1, 0.18) if swap else Color(0.15, 0.3, 1.0, 0.18)))
	var band_h: float = 150.0 * k
	var y: float = h * 0.42
	_canvas.draw_rect(Rect2(0, y - band_h * 0.5, w, band_h), Color(0.03, 0.04, 0.1, 0.9))
	for i in range(16):
		var x: float = fmod(float(i) * 140.0 + t * 900.0, w + 140.0) - 140.0
		var c := Color(0.95, 0.15, 0.15, 0.85) if (i + int(t * 8.0)) % 2 == 0 else Color(0.2, 0.4, 1.0, 0.85)
		_canvas.draw_rect(Rect2(x, y - band_h * 0.5, 70, 8), c)
		_canvas.draw_rect(Rect2(w - x - 70.0, y + band_h * 0.5 - 8.0, 70, 8), c)
	if band_h > 60.0:
		var shake := Vector2(sin(t * 50.0) * 4.0, cos(t * 43.0) * 2.0) * maxf(0.0, 1.0 - t)
		_text(Vector2(0, y + 18) + shake, "CÔNG AN TỚI!", int(76 * (1.0 + maxf(0.0, 0.25 - t) * 2.0)),
			Color(1.0, 0.95, 0.9), HORIZONTAL_ALIGNMENT_CENTER, w, true, 12)
		_text(Vector2(0, y + 56), "Tuýt tuýt! Giải tán! Bà con chạy tán loạn…", UISkin.FS_BODY, Color(0.75, 0.85, 1.0),
			HORIZONTAL_ALIGNMENT_CENTER, w, true, 6)


func _draw_cards(f: BattleDirector.Fighter, w: float, h: float) -> void:
	if f.cards == null:
		return
	var hand: Array[StringName] = f.cards.get_hand_card_ids()
	var card_w: float = 104.0
	var card_h: float = 66.0
	var total: float = float(hand.size()) * (card_w + 8.0)
	var x0: float = w * 0.5 - total * 0.5
	var y: float = h - 96.0
	var selected: int = f.cards.get_selected_index()
	var gauge: int = f.card_gauge.get_current_gauge()

	# Card Gauge 5 ô + tiến độ hồi.
	var regen: float = float(f.card_gauge.get_regen_progress_ticks()) / float(CardGaugeComponent.REGEN_INTERVAL_TICKS)
	for g in range(CardGaugeComponent.MAX_GAUGE):
		var pip := Rect2(w * 0.5 - 70.0 + float(g) * 28.0, y - 24.0, 24, 12)
		_canvas.draw_rect(pip.grow(2), PANEL)
		if g < gauge:
			_canvas.draw_rect(pip, CARD_COLOR)
		elif g == gauge:
			_canvas.draw_rect(Rect2(pip.position, Vector2(pip.size.x * regen, pip.size.y)), CARD_COLOR.darkened(0.45))

	if f.cards.is_shuffling():
		_text(Vector2(0, y + 40), "Đang xáo bài… %.1fs" % (float(f.cards.get_shuffle_remaining_ticks()) / 60.0),
			UISkin.FS_BODY, CARD_COLOR, HORIZONTAL_ALIGNMENT_CENTER, w, false, 4)
		return
	for i in range(hand.size()):
		var info: Dictionary = GameState.CARD_INFO.get(hand[i], {"name": String(hand[i]), "cost": 0, "color": Color.GRAY})
		var lift: float = 10.0 if i == selected else 0.0
		var rect := Rect2(x0 + float(i) * (card_w + 8.0), y - lift, card_w, card_h)
		var affordable: bool = gauge >= int(info["cost"])
		var base: Color = (info["color"] as Color).darkened(0.25 if affordable else 0.6)
		_canvas.draw_rect(rect, base)
		_canvas.draw_rect(Rect2(rect.position, Vector2(rect.size.x, 28)), base.lightened(0.2))
		_canvas.draw_rect(rect, FRAME if i == selected else Color(0.15, 0.1, 0.08), false, 3.0 if i == selected else 2.0)
		_text(rect.position + Vector2(0, 22), String(info["name"]), UISkin.FS_BODY, Color.WHITE, HORIZONTAL_ALIGNMENT_CENTER,
			rect.size.x, false, 4)
		for c in range(int(info["cost"])):
			_canvas.draw_circle(rect.position + Vector2(rect.size.x - 10.0 - float(c) * 14.0, 40), 5.0, CARD_COLOR)
		if i == selected:
			_text(rect.position + Vector2(6, 60), "[O] tung", UISkin.FS_SMALL, CARD_COLOR, HORIZONTAL_ALIGNMENT_LEFT, -1, true, 3)

	var effects: Array[StringName] = f.cards.get_active_effect_ids()
	var ey: float = y - 44.0
	for effect_id in effects:
		var remain: float = float(f.cards.get_active_effect_remaining_ticks(effect_id)) / 60.0
		var label: String = {&"attack_power_bonus": "Cuồng Nộ +30% ATK", &"incoming_damage_reduction": "Mai Rùa −25% sát thương",
			&"heavy_knockback_bonus": "Gió Sông: Heavy đẩy xa"}.get(effect_id, String(effect_id))
		_text(Vector2(0, ey), "%s  %.1fs" % [label, remain], UISkin.FS_BODY, CARD_COLOR, HORIZONTAL_ALIGNMENT_CENTER, w, false, 5)
		ey -= 30.0


func _draw_objectives() -> void:
	if director.objectives.is_empty():
		return
	var y: float = 214.0
	var panel_h: float = 36.0 + 30.0 * float(director.objectives.size())
	_canvas.draw_rect(Rect2(14, y - 30, 620, panel_h), Color(0, 0, 0, 0.5))
	_text(Vector2(24, y - 12), "NHIỆM VỤ", UISkin.FS_SMALL, FRAME, HORIZONTAL_ALIGNMENT_LEFT, -1, true, 4)
	for objective in director.objectives:
		y += 30.0
		var done: bool = int(objective["value"]) >= int(objective["goal"])
		var mark: String = "✔" if done else "□"
		_text(Vector2(24, y), "%s %s  %d/%d" % [mark, String(objective["text"]), int(objective["value"]), int(objective["goal"])],
			UISkin.FS_BODY, Color(0.6, 1.0, 0.6) if done else Color.WHITE, HORIZONTAL_ALIGNMENT_LEFT, 600, false, 4)


func _draw_cut_in(w: float, h: float) -> void:
	var t: float = float(_cut_in["t"])
	var life: float = float(_cut_in["life"])
	var k: float = clampf(t / 0.12, 0.0, 1.0)
	var out: float = clampf((life - t) / 0.15, 0.0, 1.0)
	var band_h: float = 110.0 * k * out
	var y: float = h * 0.62
	_canvas.draw_rect(Rect2(0, y - band_h * 0.5, w, band_h), Color(0.08, 0.04, 0.02, 0.85))
	_canvas.draw_rect(Rect2(0, y - band_h * 0.5, w, 4), SPECIAL_COLOR)
	_canvas.draw_rect(Rect2(0, y + band_h * 0.5 - 4, w, 4), SPECIAL_COLOR)
	for i in range(14):
		var lx: float = fmod(float(i) * 97.0 + t * 2400.0, w + 200.0) - 100.0
		_canvas.draw_line(Vector2(lx, y - band_h * 0.4), Vector2(lx + 60.0, y - band_h * 0.4), Color(1, 0.9, 0.5, 0.5 * out), 2.0)
	if band_h > 40.0:
		var right: bool = int(_cut_in["index"]) == 1
		var slide: float = (1.0 - k) * 300.0 * (1.0 if right else -1.0)
		_text(Vector2(slide, y + 18), String(_cut_in["text"]), 55, Color(1.0, 0.9, 0.35, out),
			HORIZONTAL_ALIGNMENT_CENTER, w, true, 10)


# ------------------------------------------------------------------ băng chữ lớn (HIỆP n / ĐÁ! / K.O. / HẾT GIỜ / THẮNG)

## Viền ngoài dày 2 điểm ảnh font: lưới 5×5 bỏ tâm và bốn góc.
const RING2: Array[Vector2] = [Vector2(-1, -2), Vector2(0, -2), Vector2(1, -2), Vector2(-2, -1), Vector2(-1, -1), Vector2(0, -1),
	Vector2(1, -1), Vector2(2, -1), Vector2(-2, 0), Vector2(-1, 0), Vector2(1, 0), Vector2(2, 0), Vector2(-2, 1), Vector2(-1, 1),
	Vector2(0, 1), Vector2(1, 1), Vector2(2, 1), Vector2(-1, 2), Vector2(0, 2), Vector2(1, 2)]


static func _ease_out(x: float) -> float:
	x = clampf(x, 0.0, 1.0)
	return 1.0 - (1.0 - x) * (1.0 - x) * (1.0 - x)


static func _ease_out_back(x: float) -> float:
	x = clampf(x, 0.0, 1.0)
	var c1: float = 2.2
	return 1.0 + (c1 + 1.0) * pow(x - 1.0, 3.0) + c1 * pow(x - 1.0, 2.0)


## Phóng "đóng sầm": từ to rơi xuống nhỏ hơn cỡ thật (va chạm ở 0.1 s) rồi nảy lại tắt dần, sau đó phình rất chậm.
static func _slam(t: float, from: float) -> float:
	var impact: float = 0.1
	if t < impact:
		var e: float = t / impact
		return lerpf(from, 0.86, e * e)
	var u: float = t - impact
	return 1.0 - 0.14 * cos(u * 26.0) * exp(-u * 9.0) + minf(u, 3.0) * 0.02


func _banner_style() -> Dictionary:
	var kind: StringName = _announce.get("kind", &"generic")
	if BANNER_STYLES.has(kind):
		var st: Dictionary = BANNER_STYLES[kind]
		var rows: Array[Color] = []
		for hex in st["rows"]:
			rows.append(Color(String(hex)))
		return {"rows": rows, "inner": Color(String(st["inner"])),
			"outer": Color(String(st["outer"])) if String(st["outer"]) != "" else Color(0, 0, 0, 0), "shine": float(st["shine"])}
	var c: Color = _announce.get("color", Color.WHITE)
	var generic: Array[Color] = [c.lerp(Color.WHITE, 0.85), c.lerp(Color.WHITE, 0.6), c.lerp(Color.WHITE, 0.35),
		c.lerp(Color.WHITE, 0.15), c.darkened(0.5), c.darkened(0.32), c.darkened(0.15), c, c.lerp(Color.WHITE, 0.3)]
	return {"rows": generic, "inner": c.darkened(0.88), "outer": Color(0, 0, 0, 0), "shine": 0.45}


## Đường chân chữ để tâm chữ hoa (cao 9 điểm ảnh font) nằm ở y = 0.
func _banner_base(k: int) -> Vector2:
	return Vector2(-roundf(float(_announce["tw"]) * 0.5), float(roundi(4.5 * float(k))))


func _update_banner(paused: bool) -> void:
	if _ban_root == null:
		return
	var shown: bool = not _announce.is_empty() and not paused
	_ban_root.visible = shown
	if not shown:
		return
	var t: float = float(_announce["t"])
	var life: float = float(_announce["life"])
	var kind: StringName = _announce["kind"]
	var w: float = _canvas.size.x
	var h: float = _canvas.size.y
	var pos := Vector2(roundf(w * 0.5), roundf(h * 0.42))
	var sc := Vector2.ONE
	var rot: float = 0.0
	var out_k: float = clampf((life - t) / 0.16, 0.0, 1.0) # 1 → 0 khi rút đi
	var alpha: float = 1.0
	match kind:
		&"ready":
			pos.x += -(1.0 - _ease_out(t / 0.16)) * w * 0.8 + (1.0 - out_k) * w * 0.8
		&"win", &"win_silver":
			pos.y -= h * 0.55 * (1.0 - _ease_out_back(t / 0.34))
			alpha = out_k
		_:
			var from: float = {&"go": 3.6, &"ko": 3.4}.get(kind, 3.0)
			sc = Vector2.ONE * _slam(t, from)
			sc.x *= 1.0 + (1.0 - out_k) * 0.6
			sc.y *= lerpf(0.15, 1.0, out_k)
			alpha = out_k * clampf(0.35 + t * 14.0, 0.0, 1.0)
			rot = {&"go": -0.07, &"ko": 0.05, &"round": -0.05, &"time": -0.04}.get(kind, -0.04)
	var shake: float = 0.0
	if kind == &"go" or kind == &"ko":
		shake = maxf(0.0, 0.32 - t) * 34.0
	elif kind == &"round" or kind == &"time":
		shake = maxf(0.0, 0.22 - t) * 20.0
	pos += Vector2(sin(t * 97.0), cos(t * 83.0) * 0.6) * shake
	_ban_root.position = pos
	_ban_root.rotation = rot
	_ban_root.scale = sc
	_ban_root.modulate = Color(1, 1, 1, alpha)
	_ban_text.skew = 0.24 if kind == &"ready" else 0.16
	for node in [_ban_back, _ban_outline, _ban_mask, _ban_grad, _ban_front]:
		(node as CanvasItem).queue_redraw()


func _draw_banner_back() -> void:
	if _announce.is_empty():
		return
	var ci: Node2D = _ban_back
	var t: float = float(_announce["t"])
	var kind: StringName = _announce["kind"]
	var k: int = int(_announce["k"])
	var tw: float = float(_announce["tw"])
	var w: float = _canvas.size.x
	match kind:
		&"go":
			_banner_rings(ci, t, Color(1.0, 0.9, 0.55))
			_banner_star(ci, "burst_star_gold.png", t, tw, k, true)
			_banner_speed_lines(ci, t, 0.4, Color(1.0, 0.96, 0.8))
		&"ko":
			ci.draw_rect(Rect2(-w, -16.0 * k, w * 2.0, 32.0 * k), Color(0.05, 0.0, 0.0, 0.5))
			_banner_rings(ci, t, Color(1.0, 0.35, 0.2))
			_banner_star(ci, "burst_star_red.png", t, tw, k, false)
			_banner_speed_lines(ci, t, 0.45, Color(1.0, 0.8, 0.7))
		&"win", &"win_silver":
			var tex: Texture2D = _art("ribbon_gold.png" if kind == &"win" else "ribbon_silver.png")
			if tex != null:
				var sx: float = maxf(PX, (tw + 16.0 * float(k)) / 240.0)
				ci.draw_set_transform(Vector2.ZERO, 0.0, Vector2(sx, PX * 1.5))
				ci.draw_texture(tex, -tex.get_size() * 0.5 + Vector2(0, 1))
				ci.draw_set_transform_matrix(Transform2D.IDENTITY)
		&"ready":
			var band: float = 16.0 * float(k)
			ci.draw_rect(Rect2(-w, -band * 0.5, w * 2.0, band), Color(0.03, 0.03, 0.06, 0.62))
			ci.draw_rect(Rect2(-w, -band * 0.5, w * 2.0, 4), Color(0.85, 0.87, 0.95, 0.9))
			ci.draw_rect(Rect2(-w, band * 0.5 - 4.0, w * 2.0, 4), Color(0.55, 0.58, 0.7, 0.9))
			for j in range(9):
				var x: float = fposmod(float(j) * 211.0 + t * 1500.0, w * 2.0) - w
				var y: float = -band * 0.38 + fposmod(float(j) * 37.0, band * 0.76)
				ci.draw_rect(Rect2(x, roundf(y), 70.0 + float(j % 3) * 30.0, 4), Color(1, 1, 1, 0.22))
		_:
			var file: String = "burst_flame_red.png"
			var mod: Color = Color.WHITE
			if kind == &"time":
				file = "burst_flame_blue.png"
			elif kind == &"generic":
				file = "burst_flame_white.png"
				mod = (_announce["color"] as Color).lerp(Color.WHITE, 0.15)
			var tex: Texture2D = _art(file)
			if tex == null:
				return
			var sx: float = maxf(PX, (tw + 10.0 * float(k)) / 220.0)
			var ignite: float = _ease_out(t / 0.12)
			var flicker: float = 1.0 + 0.035 * sin(t * 41.0) + 0.02 * sin(t * 67.0)
			var sy: float = PX * lerpf(0.12, 1.0, ignite) * flicker
			ci.draw_set_transform(Vector2.ZERO, 0.0, Vector2(sx * lerpf(1.5, 1.0, ignite), sy))
			ci.draw_texture(tex, -tex.get_size() * 0.5, mod)
			var white: Texture2D = _art("burst_flame_white.png")
			if t < 0.18 and white != null and kind != &"generic":
				ci.draw_texture(white, -white.get_size() * 0.5, Color(1, 1, 1, 1.0 - t / 0.18))
			ci.draw_set_transform_matrix(Transform2D.IDENTITY)
			_banner_speed_lines(ci, t, 0.3, Color(1.0, 0.92, 0.7))


## Nổ hình sao sau chữ: bật ra (đàn hồi) rồi "thở" nhẹ; ĐÁ! xoay chậm.
func _banner_star(ci: Node2D, file: String, t: float, tw: float, k: int, spin: bool) -> void:
	var tex: Texture2D = _art(file)
	if tex == null:
		return
	var s: float = clampf((tw + 4.0 * float(k)) / 176.0, PX, 3.0)
	s *= _ease_out_back(t / 0.16) * (1.0 + 0.03 * sin(t * 12.0))
	ci.draw_set_transform(Vector2.ZERO, t * 0.35 if spin else 0.0, Vector2(s, s))
	ci.draw_texture(tex, -tex.get_size() * 0.5)
	ci.draw_set_transform_matrix(Transform2D.IDENTITY)


## Hai vòng sóng xung kích toả ra lúc chữ đập xuống.
func _banner_rings(ci: Node2D, t: float, color: Color) -> void:
	for r in range(2):
		var t_ring: float = t - 0.1 - float(r) * 0.08
		if t_ring <= 0.0 or t_ring >= 0.45:
			continue
		var e: float = _ease_out(t_ring / 0.45)
		var c := Color(color, 0.85 * (1.0 - t_ring / 0.45))
		ci.draw_arc(Vector2.ZERO, lerpf(60.0, 560.0, e), 0.0, TAU, 64, c, lerpf(14.0, 2.0, e))


## Tia tốc độ toả tròn (mảnh, nhọn) ngay sau va chạm.
func _banner_speed_lines(ci: Node2D, t: float, span: float, color: Color) -> void:
	var t_ring: float = t - 0.08
	if t_ring <= 0.0 or t_ring >= span:
		return
	var a: float = 1.0 - t_ring / span
	for j in range(20):
		var ang: float = float(j) / 20.0 * TAU + fposmod(float(j) * 0.37, 0.2)
		var dir := Vector2(cos(ang) * 1.7, sin(ang))
		var r0: float = 120.0 + 260.0 * _ease_out(t_ring / span) + fposmod(float(j) * 53.0, 50.0)
		var r1: float = r0 + 90.0 + fposmod(float(j) * 29.0, 80.0)
		var side := Vector2(-dir.y, dir.x).normalized() * 3.0
		ci.draw_colored_polygon(PackedVector2Array([dir * r0, dir * r1 + side, dir * r1 - side]), Color(color, 0.5 * a))


func _draw_banner_outline() -> void:
	if _announce.is_empty():
		return
	var ci: Node2D = _ban_outline
	var st: Dictionary = _banner_style()
	var k: int = int(_announce["k"])
	var size: int = 11 * k
	var text: String = String(_announce["text"])
	var base: Vector2 = _banner_base(k)
	# bề dày viền theo nửa điểm ảnh font (chữ ×8 → 4 px): đủ dày để nổi, không lấp lòng chữ / khe giữa chữ
	var u := float(maxi(2, roundi(float(k) * 0.5)))
	# bóng đổ, viền ngoài màu, viền trong tối (mỗi lớp là chính glyph đóng dấu lệch – nét pixel liền)
	for d in RING2:
		ci.draw_string(_font_bold, base + d * u + Vector2(u, 2.0 * u), text, HORIZONTAL_ALIGNMENT_LEFT, -1, size, Color(0, 0, 0, 0.6))
	var outer: Color = st["outer"]
	var inner: Color = st["inner"]
	for d in RING2:
		ci.draw_string(_font_bold, base + d * u, text, HORIZONTAL_ALIGNMENT_LEFT, -1, size, outer if outer.a > 0.0 else inner)
	if outer.a > 0.0:
		for d in UISkin.STAMP_DIRS:
			ci.draw_string(_font_bold, base + d * u, text, HORIZONTAL_ALIGNMENT_LEFT, -1, size, inner)


func _draw_banner_mask() -> void:
	if _announce.is_empty():
		return
	var k: int = int(_announce["k"])
	_ban_mask.draw_string(_font_bold, _banner_base(k), String(_announce["text"]), HORIZONTAL_ALIGNMENT_LEFT, -1, 11 * k, Color.WHITE)


## Dải màu kim loại theo từng hàng điểm ảnh font + vệt loá chéo quét qua (chỉ hiện trong nét chữ nhờ clip_children).
func _draw_banner_grad() -> void:
	if _announce.is_empty():
		return
	var ci: Node2D = _ban_grad
	var st: Dictionary = _banner_style()
	var rows: Array[Color] = st["rows"]
	var k: int = int(_announce["k"])
	var kf := float(k)
	var tw: float = float(_announce["tw"])
	var base: Vector2 = _banner_base(k)
	var x0: float = base.x - 3.0 * kf
	var width: float = tw + 6.0 * kf
	var cap_top: float = base.y - 9.0 * kf
	ci.draw_rect(Rect2(x0, cap_top - 6.0 * kf, width, 6.0 * kf), rows[0])
	for r in range(9):
		ci.draw_rect(Rect2(x0, cap_top + float(r) * kf, width, kf), rows[r])
	ci.draw_rect(Rect2(x0, base.y, width, 5.0 * kf), rows[8])
	var t: float = float(_announce["t"])
	var p: float = fposmod((t - 0.12) * 0.85, 1.7)
	if t > 0.12 and p < 1.0:
		var sx: float = x0 + p * width
		var top: float = cap_top - 5.0 * kf
		var bottom: float = base.y + 4.0 * kf
		var lean: float = (bottom - top) * 0.35
		ci.draw_colored_polygon(PackedVector2Array([Vector2(sx + lean, top), Vector2(sx + lean + 2.0 * kf, top),
			Vector2(sx + 2.0 * kf, bottom), Vector2(sx, bottom)]), Color(1, 1, 1, float(st["shine"])))


## Lớp trước: than hồng bay lên (HIỆP / ĐÁ! / K.O.) hoặc sao lấp lánh quanh dải lụa chiến thắng.
func _draw_banner_front() -> void:
	if _announce.is_empty():
		return
	var ci: Node2D = _ban_front
	var t: float = float(_announce["t"])
	var kind: StringName = _announce["kind"]
	var k: int = int(_announce["k"])
	var tw: float = float(_announce["tw"])
	var half: float = tw * 0.5 + 6.0 * float(k)
	if kind == &"win" or kind == &"win_silver":
		var gold: bool = kind == &"win"
		for j in range(12):
			var x: float = (fposmod(float(j) * 0.618, 1.0) * 2.0 - 1.0) * half
			var y: float = (-1.0 if j % 2 == 0 else 1.0) * (44.0 + fposmod(float(j) * 13.0, 26.0))
			var tw_k: float = maxf(0.0, sin(t * 5.0 + float(j) * 1.9))
			if tw_k <= 0.05:
				continue
			var c := Color(1.0, 0.95, 0.6, tw_k) if gold else Color(0.9, 0.95, 1.0, tw_k)
			var s: float = roundf(2.0 + 3.0 * tw_k) * 2.0
			ci.draw_rect(Rect2(x - 2.0, y - s, 4, s * 2.0), c)
			ci.draw_rect(Rect2(x - s, y - 2.0, s * 2.0, 4), c)
			ci.draw_rect(Rect2(x - 2.0, y - 2.0, 4, 4), Color.WHITE)
		return
	if kind == &"ready" or kind == &"generic":
		return
	var ember: Color = {&"time": Color(0.7, 0.9, 1.0), &"ko": Color(1.0, 0.55, 0.25)}.get(kind, Color(1.0, 0.78, 0.3))
	for j in range(18):
		var life: float = 0.9 + fposmod(float(j) * 0.29, 0.6)
		var lt: float = fposmod(t + float(j) * 0.173, life)
		var x: float = (fposmod(float(j) * 0.618, 1.0) * 2.0 - 1.0) * half + sin(lt * 6.0 + float(j)) * 8.0
		var y: float = 30.0 - lt * 150.0
		var a: float = (1.0 - lt / life) * clampf(t * 4.0, 0.0, 1.0)
		var s: float = 4.0 if j % 3 == 0 else 2.0
		ci.draw_rect(Rect2(roundf(x), roundf(y), s, s), Color(ember, a))
