extends Cutscene

## CẮT CẢNH ACT 2 (owner duyệt 2026-12-14) – dựa trên Cutscene (test tự bấm qua bằng _next như mọi cắt cảnh):
##  • play_rival(rid, side): giới thiệu đối thủ Liên tỉnh kế tiếp – sau khi đăng ký (đối thủ 1) và sau mỗi vòng thắng.
##    Con gà đối thủ trượt vào khung (FighterView.make_portrait), tên to, chủ gà · quê · Lv, biệt danh, điểm mạnh, và
##    "đề bài chuẩn bị" (cũng hiện trên bảng mục tiêu ✓/□); lời thoại chạy ở dải dưới.
##  • play_clue(id): một mảnh manh mối gà chín cựa (thắng vòng 1–4).
##  • play_finale(): vô địch Liên tỉnh – ghép đủ mảnh, mở câu hỏi cho Act 3.
## Dữ liệu chữ: game/data/act2_arc.gd.

const Arc := preload("res://game/data/act2_arc.gd")
const Act2Board := preload("res://game/story/act2_board.gd")
const Tournaments := preload("res://game/data/tournaments.gd")
const BAR_H: float = 64.0

var _card: Control
var _portrait: Node2D
var _stage: Node2D


func _ready() -> void:
	super._ready()
	crickets = false
	_bg.color = Color(0.06, 0.035, 0.03)
	# Lời thoại xuống dải dưới (Cutscene đặt giữa màn hình).
	for l in [_speaker, _label]:
		(l as Label).set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
		(l as Label).offset_left = -520.0
		(l as Label).offset_right = 520.0
	_speaker.offset_top = -BAR_H - 118.0
	_speaker.offset_bottom = _speaker.offset_top + 30.0
	_label.offset_top = -BAR_H - 88.0
	_label.offset_bottom = -BAR_H - 8.0
	_label.add_theme_font_size_override("font_size", UISkin.FS_BODY)
	_hint.offset_top = -BAR_H + 18.0
	_card = Control.new()
	_card.set_anchors_preset(Control.PRESET_FULL_RECT)
	_card.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_card)
	move_child(_card, 1) # trên nền, dưới chữ thoại
	_card.draw.connect(_draw_card)
	_stage = Node2D.new()
	_card.add_child(_stage)


## Dải đen trên/dưới + vệt chéo đỏ – vàng sau con gà (kiểu áp phích sới).
func _draw_card() -> void:
	var s: Vector2 = _card.size
	var cx: float = s.x * 0.70
	var band := PackedVector2Array([Vector2(cx - 170, 0), Vector2(cx + 60, 0), Vector2(cx - 40, s.y), Vector2(cx - 270, s.y)])
	_card.draw_colored_polygon(band, Color(0.55, 0.1, 0.06, 0.85))
	var thin := PackedVector2Array([Vector2(cx + 80, 0), Vector2(cx + 104, 0), Vector2(cx + 4, s.y), Vector2(cx - 20, s.y)])
	_card.draw_colored_polygon(thin, Color(0.95, 0.75, 0.3, 0.8))
	_card.draw_rect(Rect2(0, 0, s.x, BAR_H), Color.BLACK)
	_card.draw_rect(Rect2(0, s.y - BAR_H, s.x, BAR_H), Color.BLACK)
	# Bóng dưới chân con gà
	_card.draw_set_transform(Vector2(cx, s.y * 0.66), 0.0, Vector2(1.0, 0.22))
	_card.draw_circle(Vector2.ZERO, 120.0, Color(0, 0, 0, 0.45))
	_card.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


func _text(text: String, size: int, color: Color, pos: Vector2, width: float, bold: bool = false) -> Label:
	var l := UISkin.label(text, size, color, bold, 2)
	l.position = pos
	l.custom_minimum_size = Vector2(width, 0)
	l.size = Vector2(width, 0)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_card.add_child(l)
	return l


func _slide_in(node: CanvasItem, from: Vector2, delay: float) -> void:
	var to: Vector2 = node.get("position")
	node.set("position", to + from)
	node.modulate.a = 0.0
	var tw := create_tween().set_parallel(true)
	tw.tween_property(node, "position", to, 0.45).set_delay(delay).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	tw.tween_property(node, "modulate:a", 1.0, 0.3).set_delay(delay)


## Giới thiệu đối thủ rid (side: bên đấu dựng sẵn, có thể đã bị phạt yếu đi). extra: lời thoại thêm sau lời của Arc.
func play_rival(rid: String, side: Dictionary, extra: Array = []) -> void:
	var info: Dictionary = Act2Board.rival(rid)
	var rounds: Array = Tournaments.rounds(Act2Board.TID)
	var r: int = rounds.find(rid)
	var n: int = rounds.size()
	var stage: String = "CHUNG KẾT" if r == n - 1 else ("BÁN KẾT" if r == n - 2 else "VÒNG %d/%d" % [r + 1, n])
	var w: float = get_viewport().get_visible_rect().size.x
	var h: float = get_viewport().get_visible_rect().size.y
	var x0: float = 56.0
	var col: float = minf(w * 0.5, 560.0)
	var y: float = BAR_H + 26.0
	var tag := _text("%s · LIÊN TỈNH MIỀN TÂY" % stage, UISkin.FS_BODY, UISkin.GOLD, Vector2(x0, y), col, true)
	_slide_in(tag, Vector2(-60, 0), 0.1)
	y += 34.0
	var name_l := _text(String(side.get("name", "?")).to_upper(), UISkin.FS_HUGE, Color(1.0, 0.93, 0.8), Vector2(x0, y), col, true)
	_slide_in(name_l, Vector2(-90, 0), 0.25)
	y += 56.0
	var who := _text("Lv%d · gà của %s · %s" % [int(side.get("lv", 1)), String(side.get("owner", "?")), String(side.get("region", ""))],
		UISkin.FS_BODY, Color(0.92, 0.85, 0.72), Vector2(x0, y), col)
	_slide_in(who, Vector2(-60, 0), 0.4)
	y += 30.0
	if info.has("title"):
		var title := _text("«%s»" % String(info["title"]), UISkin.FS_BODY, Color(1.0, 0.72, 0.5), Vector2(x0, y), col)
		_slide_in(title, Vector2(-60, 0), 0.5)
		y += 40.0
	var strengths: PackedStringArray = []
	for s in info.get("strengths", []):
		strengths.append("♦ " + String(s))
	if not strengths.is_empty():
		var st := _text("\n".join(strengths), UISkin.FS_SMALL, Color(0.95, 0.9, 0.82), Vector2(x0, y), col)
		_slide_in(st, Vector2(-40, 0), 0.6)
		y += 18.0 * strengths.size() + 16.0
	var prep: PackedStringArray = ["CHUẨN BỊ:"]
	for task in info.get("prep", []):
		prep.append("%s %s" % [Act2Board.DONE_MARK if Act2Board.task_done(task) else Act2Board.TODO_MARK, Act2Board.task_text(task)])
	if prep.size() > 1:
		var pl := _text("\n".join(prep), UISkin.FS_SMALL, Color(0.75, 0.9, 0.7), Vector2(x0, y), col)
		_slide_in(pl, Vector2(-40, 0), 0.75)
	# Con gà đối thủ: ×4, nhìn sang trái, trượt vào từ phải.
	_portrait = FighterView.make_portrait(side, "taunt")
	_portrait.scale = Vector2(4, 4)
	_portrait.call("set_facing", -1)
	_portrait.position = Vector2(w * 0.70, h * 0.66)
	_stage.add_child(_portrait)
	_slide_in(_portrait, Vector2(w * 0.4, 0), 0.0)
	_sfx.play(&"cheer", -8.0)
	Act2Board.mark_rival_seen(rid)
	var lines: Array = (info.get("lines", []) as Array).duplicate()
	lines.append_array(extra)
	if lines.is_empty():
		lines = [["", "%s của %s đang chờ ở sới." % [String(side.get("name", "?")), String(side.get("owner", "?"))]]]
	await play(lines)


## Một mảnh manh mối: chữ "MẢNH MANH MỐI n/4", tên mảnh, hình của mảnh (game/art/clues/<id>.png ×3) rơi xuống
## giữa màn hình, lời kể, rồi dòng ghi sổ.
func play_clue(id: String) -> void:
	var info: Dictionary = Act2Board.clue_info(id)
	if info.is_empty():
		queue_free()
		return
	_draw_clue_header("MẢNH MANH MỐI %d/%d" % [Act2Board.clue_number(id), Arc.CLUE_ORDER.size()], String(info.get("name", "")))
	var w: float = get_viewport().get_visible_rect().size.x
	var pic: TextureRect = _clue_pic(id, 3.0, Vector2(w * 0.5, CLUE_PIC_Y + 126.0), true)
	if pic != null:
		_drop_in(pic, 0.35, -2.5)
	_sfx.play(&"confirm", -4.0)
	var lines: Array = (info.get("lines", []) as Array).duplicate()
	lines.append(["", "Ghi vào sổ manh mối: %s" % String(info.get("note", ""))])
	await play(lines)


## Vô địch Liên tỉnh: bốn hình xếp hàng (mảnh nào có thì hiện, lần lượt rơi xuống) → câu hỏi mở cho Act 3.
func play_finale(player_name: String) -> void:
	_draw_clue_header("GHÉP MẢNH", "")
	_clue_row(true)
	var lines: Array = []
	for line in Arc.CLUE_FINALE:
		var text: String = String(line[1])
		lines.append([String(line[0]), text % player_name if text.contains("%s") else text])
	await play(lines)


## Sổ manh mối (menu ESC): bốn ô hình (chưa có thì là bóng tối "???"), mỗi mảnh đã có một dòng ghi chép.
func play_notebook() -> void:
	var lines: Array = []
	for id in Arc.CLUE_ORDER:
		if Act2Board.has_clue(String(id)):
			var info: Dictionary = Act2Board.clue_info(String(id))
			lines.append([String(info.get("name", "")), String(info.get("note", ""))])
	if lines.is_empty():
		lines.append(["", "Chưa có mảnh nào. Thắng các vòng Liên tỉnh để lần ra chuyện của ông."])
	_draw_clue_header("SỔ MANH MỐI CỦA ÔNG", "")
	_clue_row(false)
	await play(lines)


const CLUE_ART: String = "res://game/art/clues/%s.png"
const CLUE_PIC_Y: float = BAR_H + 86.0


## Hình một mảnh (TextureRect phóng nguyên lần, tâm ở center). dark: chưa có → bóng tối.
func _clue_pic(id: String, scale_by: float, center: Vector2, frame: bool, dark: bool = false) -> TextureRect:
	var path: String = CLUE_ART % id
	if not ResourceLoader.exists(path):
		return null
	var tex: Texture2D = load(path) as Texture2D
	var pic := TextureRect.new()
	pic.texture = tex
	pic.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	pic.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	pic.stretch_mode = TextureRect.STRETCH_SCALE
	pic.size = tex.get_size() * scale_by
	pic.position = (center - pic.size * 0.5).round()
	pic.pivot_offset = pic.size * 0.5
	pic.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if dark:
		pic.modulate = Color(0.07, 0.07, 0.1)
	if frame:
		# khung gỗ mỏng + bóng đổ
		var back := ColorRect.new()
		back.color = Color(0, 0, 0, 0.55)
		back.position = Vector2(6, 6)
		back.size = pic.size
		back.show_behind_parent = true
		back.mouse_filter = Control.MOUSE_FILTER_IGNORE
		pic.add_child(back)
	_card.add_child(pic)
	return pic


## Hàng bốn ô hình (×2) + tên dưới mỗi ô. drop: lần lượt rơi xuống (cảnh ghép mảnh).
func _clue_row(drop: bool) -> void:
	var w: float = get_viewport().get_visible_rect().size.x
	var n: int = Arc.CLUE_ORDER.size()
	var cell: float = 112.0 * 2.0
	var gap: float = 18.0
	var x0: float = w * 0.5 - (cell * n + gap * (n - 1)) * 0.5
	for i in range(n):
		var id: String = String(Arc.CLUE_ORDER[i])
		var have: bool = Act2Board.has_clue(id)
		var cx: float = x0 + cell * 0.5 + i * (cell + gap)
		var pic: TextureRect = _clue_pic(id, 2.0, Vector2(cx, CLUE_PIC_Y + 84.0), true, not have)
		var name_l := _text(String(Act2Board.clue_info(id).get("name", "")) if have else "???", UISkin.FS_SMALL,
			Color(1.0, 0.9, 0.7) if have else Color(0.5, 0.5, 0.55), Vector2(cx - cell * 0.5, CLUE_PIC_Y + 176.0), cell)
		name_l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		if pic != null and drop:
			_drop_in(pic, 0.3 + 0.35 * i, [-3.0, 2.0, -1.5, 2.5][i % 4])
		elif pic != null:
			_slide_in(pic, Vector2(0, 16), 0.1 + 0.08 * i)


## Hình rơi xuống bàn: từ trên, to hơn chút, nghiêng rồi nằm yên (góc nghiêng nhẹ còn lại).
func _drop_in(pic: Control, delay: float, tilt: float) -> void:
	var to: Vector2 = pic.position
	pic.position = to + Vector2(0, -40)
	pic.scale = Vector2(1.12, 1.12)
	pic.rotation_degrees = tilt * 3.0
	pic.modulate.a = 0.0
	var tw := create_tween().set_parallel(true)
	tw.tween_property(pic, "position", to, 0.4).set_delay(delay).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(pic, "scale", Vector2.ONE, 0.4).set_delay(delay)
	tw.tween_property(pic, "rotation_degrees", tilt, 0.4).set_delay(delay)
	tw.tween_property(pic, "modulate:a", 1.0, 0.2).set_delay(delay)
	tw.finished.connect(func() -> void: _sfx.play(&"card", -8.0, 0.8), CONNECT_ONE_SHOT)


func _draw_clue_header(title: String, sub: String) -> void:
	_bg.color = Color(0.03, 0.03, 0.05)
	_card.draw.disconnect(_draw_card)
	_card.draw.connect(func() -> void:
		_card.draw_rect(Rect2(0, 0, _card.size.x, BAR_H), Color.BLACK)
		_card.draw_rect(Rect2(0, _card.size.y - BAR_H, _card.size.x, BAR_H), Color.BLACK))
	var w: float = get_viewport().get_visible_rect().size.x
	var t := _text(title, UISkin.FS_SMALL if sub != "" else UISkin.FS_BODY, UISkin.GOLD, Vector2(0, BAR_H + 10.0), w, true)
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_slide_in(t, Vector2(0, -20), 0.1)
	if sub != "":
		var s := _text(sub, UISkin.FS_BODY, Color(1.0, 0.93, 0.8), Vector2(0, BAR_H + 32.0), w, true)
		s.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		_slide_in(s, Vector2(0, 20), 0.3)
