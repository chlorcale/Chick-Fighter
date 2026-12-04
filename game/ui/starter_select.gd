class_name StarterSelect
extends CanvasLayer

## Màn chọn chiến kê đầu tiên (ván mới, lúc Chú Tư giao gà – main.gd _talk_chu_tu). Hiện mọi giống trong
## BreedCatalog.ORDER có "starter": true: dải thẻ có hình gà động (FighterView.make_portrait), bên dưới là hình lớn +
## tên, độ hiếm, giới thiệu (blurb), nội tại (passive_text) và thanh chỉ số gốc GameState.BREED_STATS.
##
## HỢP ĐỒNG: add_child(StarterSelect.new()); `var breed: int = await sel.run()` → id giống (BreedCatalog); người gọi
## tự queue_free (sau khi phủ màn đen, để màn không biến mất đột ngột). Không lưu gì – main.gd đổi gà đầu bằng GameState.choose_starter().
## Phím: A/D hoặc ←/→ (W/S cũng được) đổi gà · E/J/Enter/Space chọn. Chuột: rê để xem, bấm thẻ đang chọn hoặc nút để chọn.

signal _picked(breed: int)

const Breeds := preload("res://game/data/breeds.gd")
const BG := Color(0.08, 0.05, 0.04)
const FRAME := Color(0.98, 0.82, 0.38)
const DIM := Color(0.72, 0.68, 0.62)
const RARITY_TEXT: Dictionary = {&"common": "Phổ biến", &"uncommon": "Khá hiếm", &"rare": "Hiếm"}
const RARITY_COLOR: Dictionary = {&"common": Color(0.7, 0.9, 0.6), &"uncommon": Color(0.5, 0.8, 1.0),
	&"rare": Color(1.0, 0.7, 0.3)}
## Tên Chú Tư gợi ý cho từng giống (ô đặt tên sau khi chọn). Gà nòi giữ "Ô Mun" như bản cũ.
const DEFAULT_NAMES: Dictionary = {0: "Ô Mun", 1: "Vàng Anh", 2: "Cột Đình", 3: "Lửa Rơm", 4: "Trọc Lóc", 5: "Bông Lau",
	6: "Cao Bồi"}
## Thanh chỉ số: [khóa BREED_STATS, nhãn, màu].
const STAT_ROWS: Array = [["hp", "HP", Color(0.85, 0.3, 0.25)], ["atk", "ATK", Color(0.95, 0.6, 0.2)],
	["def", "DEF", Color(0.5, 0.7, 0.95)], ["spd", "SPD", Color(0.45, 0.85, 0.45)], ["weight", "WEIGHT", Color(0.75, 0.6, 0.45)]]

## Danh sách giống được chọn (theo ORDER, chỉ starter).
var breeds: Array[int] = []
var index: int = 0

var _canvas: Control
var _sfx: Sfx
var _time: float = 0.0
var _thumbs: Array[Node2D] = []
var _big: Node2D
var _big_t: float = 0.0      ## thời gian từ lúc đổi gà (hiệu ứng nảy + gáy)
var _big_taunting: bool = false
var _stat_max: Dictionary = {}
var _card_rects: Array[Rect2] = []
var _button_rect: Rect2 = Rect2()
var _hover_button: bool = false
var _done: bool = false
var _result: int = -1


func _ready() -> void:
	layer = 40
	for b in Breeds.ORDER:
		if bool(Breeds.info(b).get("starter", false)):
			breeds.append(b)
	if breeds.is_empty():
		breeds.append(Breeds.GA_NOI)
	index = clampi(index, 0, breeds.size() - 1)
	for row in STAT_ROWS:
		var m: float = 0.001
		for b in breeds:
			m = maxf(m, float(GameState.BREED_STATS[b][row[0]]))
		_stat_max[row[0]] = m
	_sfx = Sfx.new()
	add_child(_sfx)
	_canvas = Control.new()
	_canvas.set_anchors_preset(Control.PRESET_FULL_RECT)
	_canvas.mouse_filter = Control.MOUSE_FILTER_STOP
	_canvas.draw.connect(_draw_screen)
	_canvas.gui_input.connect(_on_gui_input)
	UISkin.pixel(_canvas)
	add_child(_canvas)
	for b in breeds:
		var p: Node2D = FighterView.make_portrait(_side(b), "idle")
		_canvas.add_child(p)
		_thumbs.append(p)
	_rebuild_big()


func run() -> int:
	if _result < 0:          # người chơi có thể bấm chọn ngay lúc màn còn đang hiện dần (trước khi main.gd gọi run)
		_result = await _picked
	return _result


static func default_name(b: int) -> String:
	return String(DEFAULT_NAMES.get(b, "Ô Mun"))


func selected_breed() -> int:
	return breeds[index]


func _side(b: int) -> Dictionary:
	return {"breed": b, "lv": 1, "name": Breeds.display_name(b)}


func _rebuild_big() -> void:
	if _big != null:
		_big.queue_free()
	_big = FighterView.make_portrait(_side(selected_breed()), "idle")
	_canvas.add_child(_big)
	_big_t = 0.0
	_big_taunting = false


## Khung bao khung idle đầu tiên của kit (json "boxes") so với điểm chân: (tâm x − chân x, bề ngang), nhân body_scale.
## Kit không có "boxes" (rooster/dongtao cũ): coi như gà đứng giữa, rộng 64 px.
func _visual_span(p: Node2D) -> Vector2:
	var portrait := p as FighterView.Portrait
	if portrait == null:
		return Vector2(0, 64)
	var body: float = portrait.body_scale
	var meta: Dictionary = Moves.meta(portrait.kit)
	var boxes: Array = meta.get("boxes", [])
	var tags: Dictionary = meta.get("tags", {})
	var first: int = int((tags.get("idle", [1, 1]) as Array)[0]) - 1
	if boxes.is_empty() or first < 0 or first >= boxes.size():
		return Vector2(0, 64) * body
	var b: Array = boxes[first]
	var foot: Vector2 = FighterView.foot_for(portrait.kit)
	return Vector2((float(b[0]) + float(b[2])) * 0.5 - foot.x, float(b[2]) - float(b[0])) * body


func _select(i: int) -> void:
	i = posmod(i, breeds.size())
	if i == index:
		return
	index = i
	_sfx.play(&"select", -6.0)
	_rebuild_big()


func _confirm() -> void:
	if _done:
		return
	_done = true
	_result = selected_breed()
	_sfx.play(&"confirm")
	_picked.emit(_result)


# =================================================================== cập nhật & nhập

func _process(delta: float) -> void:
	_time += delta
	_big_t += delta
	_layout()
	_canvas.queue_redraw()


## Vị trí các thẻ / hình (theo cỡ canvas hiện tại – co giãn được).
func _layout() -> void:
	var size: Vector2 = _canvas.size
	var n: int = breeds.size()
	var margin: float = 24.0
	var gap: float = 10.0
	var cw: float = floorf((size.x - margin * 2.0 - gap * float(n - 1)) / float(n))
	var ch: float = clampf(size.y * 0.24, 130.0, 190.0)
	var top: float = 74.0
	_card_rects.clear()
	var thumb_scale: float = clampf(ch / 120.0, 1.0, 1.8)
	for i in range(n):
		var r := Rect2(margin + float(i) * (cw + gap), top, cw, ch)
		_card_rects.append(r)
		var p: Node2D = _thumbs[i]
		var vis: Vector2 = _visual_span(p)      # [lệch tâm hình so với chân, bề ngang hình] (px art, đã nhân body_scale)
		var fit: float = minf(thumb_scale, (r.size.x - 12.0) / maxf(vis.y, 1.0))
		var k: float = UISkin.crisp_scale(p, fit, UISkin.body_scale_of(p))
		if k * vis.y > r.size.x - 4.0:
			k = fit          # gà đuôi dài: chịu tỉ lệ lẻ còn hơn tràn khỏi thẻ
		var lift: float = -4.0 if i == index else 0.0
		p.scale = Vector2(k, k)
		p.position = UISkin.snap(p, Vector2(r.position.x + r.size.x * 0.5 - vis.x * k, r.position.y + r.size.y - 30.0 + lift))
		p.modulate = Color.WHITE if i == index else Color(0.55, 0.52, 0.5)
	# Hình lớn: nảy nhẹ khi vừa đổi, thỉnh thoảng gáy thị uy.
	var big_s: float = clampf(size.y / 720.0, 0.6, 2.0) * 3.0
	var pop: float = 1.0 + 0.08 * maxf(0.0, 1.0 - _big_t * 5.0)
	var k2: float = UISkin.crisp_scale(_big, big_s * pop, UISkin.body_scale_of(_big))
	_big.scale = Vector2(k2, k2)
	var big_vis: Vector2 = _visual_span(_big)
	if k2 * big_vis.y > size.x * 0.4 - 40.0:
		k2 = (size.x * 0.4 - 40.0) / maxf(big_vis.y, 1.0)
		_big.scale = Vector2(k2, k2)
	_big.position = UISkin.snap(_big, Vector2(size.x * 0.22 - big_vis.x * k2, size.y - 92.0))
	var portrait := _big as FighterView.Portrait
	if portrait != null:
		var cycle: float = fmod(_big_t, 6.0)
		var want: bool = cycle > 4.4
		if want != _big_taunting:
			_big_taunting = want
			portrait.set_tag("taunt" if want else "idle", not want)
	var bw: float = minf(300.0, size.x * 0.26)
	_button_rect = Rect2(roundf(size.x * 0.22 - bw * 0.5), size.y - 74.0, roundf(bw), 46.0)


func _unhandled_input(event: InputEvent) -> void:
	if _done or not (event is InputEventKey) or not event.pressed or event.echo:
		return
	var code: int = (event as InputEventKey).physical_keycode
	match code:
		KEY_A, KEY_LEFT, KEY_W, KEY_UP:
			_select(index - 1)
		KEY_D, KEY_RIGHT, KEY_S, KEY_DOWN:
			_select(index + 1)
		KEY_E, KEY_ENTER, KEY_KP_ENTER, KEY_SPACE, KEY_J:
			_confirm()
		_:
			return
	get_viewport().set_input_as_handled()


func _on_gui_input(event: InputEvent) -> void:
	if _done:
		return
	if event is InputEventMouseMotion:
		var pos: Vector2 = (event as InputEventMouseMotion).position
		_hover_button = _button_rect.has_point(pos)
		var i: int = _card_at(pos)
		if i >= 0:
			_select(i)
	elif event is InputEventMouseButton and (event as InputEventMouseButton).pressed:
		var mb := event as InputEventMouseButton
		match mb.button_index:
			MOUSE_BUTTON_LEFT:
				if _button_rect.has_point(mb.position):
					_confirm()
				else:
					var i: int = _card_at(mb.position)
					if i >= 0 and i == index:
						_confirm()
					elif i >= 0:
						_select(i)
			MOUSE_BUTTON_WHEEL_UP:
				_select(index - 1)
			MOUSE_BUTTON_WHEEL_DOWN:
				_select(index + 1)


func _card_at(pos: Vector2) -> int:
	for i in range(_card_rects.size()):
		if _card_rects[i].has_point(pos):
			return i
	return -1


# =================================================================== vẽ

func _text(pos: Vector2, text: String, size: int, color: Color = Color.WHITE,
		align: int = HORIZONTAL_ALIGNMENT_LEFT, width: float = -1.0, bold: bool = false, outline: int = 5) -> void:
	var o: int = mini(outline, 3) if size < 17 else outline
	UISkin.draw_text(_canvas, pos, text, size, color, bold, align, width, o, Color(0, 0, 0, color.a))


func _wrap(text: String, size: int, width: float) -> PackedStringArray:
	var out: PackedStringArray = []
	var line: String = ""
	for word in text.split(" "):
		var trial: String = word if line == "" else line + " " + word
		if line != "" and UISkin.text_size(trial, size).x > width:
			out.append(line)
			line = word
		else:
			line = trial
	if line != "":
		out.append(line)
	return out


func _draw_screen() -> void:
	var size: Vector2 = _canvas.size
	var w: float = size.x
	var h: float = size.y
	_canvas.draw_rect(Rect2(Vector2.ZERO, size), BG)
	_canvas.draw_colored_polygon(PackedVector2Array([Vector2(0, 0), Vector2(w * 0.46, 0), Vector2(w * 0.4, h), Vector2(0, h)]),
		Color(0.3, 0.1, 0.06))
	for i in range(16):
		var y: float = fmod(float(i) * 47.0 + _time * 40.0, h + 90.0)
		_canvas.draw_line(Vector2(0, y), Vector2(w, y - 90.0), Color(1, 1, 1, 0.025), 8.0)
	_text(Vector2(0, 44), "CHỌN CHIẾN KÊ ĐẦU TIÊN", UISkin.FS_BIG, FRAME, HORIZONTAL_ALIGNMENT_CENTER, w, true, 6)
	_text(Vector2(0, 64), "Chú Tư cho con lựa một con trong chuồng – con này sẽ theo con suốt chặng đầu.", UISkin.FS_SMALL,
		DIM, HORIZONTAL_ALIGNMENT_CENTER, w, true, 3)
	_draw_cards()
	_draw_detail(w, h)
	UISkin.draw_key_hints(_canvas, Vector2(w - 12, h - 10), [["A/D", "Đổi gà"], ["E/J", "Chọn"], ["Chuột", "Rê · bấm"]])


func _draw_cards() -> void:
	for i in range(_card_rects.size()):
		var r: Rect2 = _card_rects[i]
		var b: int = breeds[i]
		var sel: bool = i == index
		UISkin.draw_panel(_canvas, r, &"tab_on" if sel else &"dark")
		if sel:
			var pulse: float = 0.55 + 0.45 * sin(_time * 5.0)
			_canvas.draw_rect(r.grow(3.0), Color(FRAME.r, FRAME.g, FRAME.b, pulse), false, 3.0)
			_canvas.draw_texture(UISkin.texture("cursor"),
				Vector2(r.position.x + r.size.x * 0.5 - 8.0, r.end.y + 4.0 + (2.0 if fmod(_time, 0.6) < 0.3 else 0.0)))
		var rarity: StringName = StringName(Breeds.info(b).get("rarity", &"common"))
		_canvas.draw_rect(Rect2(r.position + Vector2(8, 8), Vector2(6, 6)), RARITY_COLOR.get(rarity, Color.WHITE))
		_text(Vector2(r.position.x, r.end.y - 10.0), Breeds.display_name(b), UISkin.FS_SMALL,
			(UISkin.INK_RED if sel else UISkin.CREAM), HORIZONTAL_ALIGNMENT_CENTER, r.size.x, true, 0 if sel else 3)


func _draw_detail(w: float, h: float) -> void:
	var b: int = selected_breed()
	var info: Dictionary = Breeds.info(b)
	var top: float = _card_rects[0].end.y + 30.0 if not _card_rects.is_empty() else 220.0
	# Bệ đứng cho hình lớn (trái).
	var stage_rect := Rect2(24, top, w * 0.4 - 30.0, h - top - 92.0)
	var cx: float = w * 0.22
	var ground_y: float = h - 92.0
	_canvas.draw_set_transform(Vector2(cx, ground_y), 0.0, Vector2(1.0, 0.28))
	_canvas.draw_circle(Vector2.ZERO, minf(stage_rect.size.x * 0.36, 150.0), Color(0, 0, 0, 0.35))
	_canvas.draw_set_transform(Vector2.ZERO)
	# Nút chọn.
	var btn: Rect2 = _button_rect
	UISkin.draw_panel(_canvas, btn, &"button_hover" if _hover_button else &"button")
	var pulse: float = 0.8 + 0.2 * sin(_time * 6.0)
	_text(Vector2(btn.position.x, UISkin.baseline_in(btn.position.y - 2.0, btn.size.y, UISkin.FS_BODY, true)),
		"CHỌN CON NÀY!", UISkin.FS_BODY, Color(1, 1, 1, pulse), HORIZONTAL_ALIGNMENT_CENTER, btn.size.x, true, 4)
	# Bảng thông tin (phải).
	var px: float = w * 0.42
	var panel := Rect2(px, top - 8.0, w - px - 24.0, h - top - 56.0)
	UISkin.draw_panel(_canvas, panel, &"dark")
	_canvas.draw_rect(Rect2(panel.position + Vector2(16, 16), Vector2(panel.size.x - 32, 2)), FRAME)
	var x: float = panel.position.x + 22.0
	var tw: float = panel.size.x - 44.0
	var y: float = panel.position.y + 52.0
	_text(Vector2(x, y), Breeds.display_name(b).to_upper(), UISkin.FS_BIG, FRAME, HORIZONTAL_ALIGNMENT_LEFT, -1, true, 6)
	var rarity: StringName = StringName(info.get("rarity", &"common"))
	var tag: String = "%s · giá chợ %s" % [String(RARITY_TEXT.get(rarity, "")), GameState.money_text(Breeds.price(b))]
	_text(Vector2(x, y - 2.0), tag, UISkin.FS_SMALL, RARITY_COLOR.get(rarity, DIM), HORIZONTAL_ALIGNMENT_RIGHT, tw, true, 3)
	y += 30.0
	for part in _wrap(Breeds.blurb(b), UISkin.FS_BODY, tw):
		_text(Vector2(x, y), part, UISkin.FS_BODY, Color(0.95, 0.93, 0.88), HORIZONTAL_ALIGNMENT_LEFT, tw, false, 4)
		y += 26.0
	y += 6.0
	var passive: String = String(info.get("passive_text", ""))
	if passive != "":
		var bits: PackedStringArray = passive.split(":", true, 1)
		var head: String = "Nội tại – " + bits[0].strip_edges()
		_text(Vector2(x, y), head, UISkin.FS_SMALL, Color(1.0, 0.85, 0.4), HORIZONTAL_ALIGNMENT_LEFT, tw, true, 3)
		y += 20.0
		var rest: String = bits[1].strip_edges() if bits.size() > 1 else ""
		for part in _wrap(rest, UISkin.FS_SMALL, tw):
			_text(Vector2(x, y), part, UISkin.FS_SMALL, Color(0.9, 0.86, 0.78), HORIZONTAL_ALIGNMENT_LEFT, tw, true, 3)
			y += 16.0
	# Thanh chỉ số.
	var stats: Dictionary = GameState.BREED_STATS[b]
	var rows: int = STAT_ROWS.size()
	var row_h: float = 24.0
	var sy: float = maxf(y + 10.0, panel.end.y - 24.0 - row_h * float(rows))
	var label_w: float = 86.0
	var val_w: float = 56.0
	var bar_w: float = tw - label_w - val_w
	for i in range(rows):
		var row: Array = STAT_ROWS[i]
		var key: String = row[0]
		var v: float = float(stats.get(key, 0.0))
		var ry: float = sy + float(i) * row_h
		_text(Vector2(x, ry + 12.0), String(row[1]), UISkin.FS_SMALL, FRAME, HORIZONTAL_ALIGNMENT_LEFT, -1, true, 3)
		var bar := Rect2(x + label_w, ry + 2.0, bar_w, 12.0)
		_canvas.draw_rect(bar.grow(2.0), Color(0, 0, 0, 0.85))
		_canvas.draw_rect(bar, Color(1, 1, 1, 0.06))
		var ratio: float = clampf(v / float(_stat_max[key]), 0.0, 1.0)
		var grow: float = clampf(_big_t * 4.0, 0.0, 1.0)
		var fill: float = maxf(2.0, bar.size.x * ratio * grow) if v > 0.0 else 0.0
		_canvas.draw_rect(Rect2(bar.position, Vector2(fill, bar.size.y)), row[2])
		if fill > 4.0:
			_canvas.draw_rect(Rect2(bar.position, Vector2(fill, 3.0)), Color(1, 1, 1, 0.25))
		var shown: String = ("%d" % int(v)) if key in ["hp", "spd"] else ("%.1f" % v).trim_suffix(".0")
		_text(Vector2(bar.end.x, ry + 12.0), shown, UISkin.FS_SMALL, Color.WHITE, HORIZONTAL_ALIGNMENT_RIGHT, val_w, true, 3)
