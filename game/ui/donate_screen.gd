class_name DonateScreen
extends CanvasLayer

## Màn «Ủng hộ tác giả» / «Bảng công đức» (cùng một màn, khác tiêu đề):
##   trái  – bảng công đức sơn đỏ chữ vàng: tên người ủng hộ (Supporters.SUPPORTERS), A/D lật trang;
##   phải  – mã VietQR (donate_qr.png, lọc mịn để app ngân hàng quét được), chủ tài khoản, số tài khoản, nội dung CK.
## Mở: open_screen(board) – board = true ở Chùa Khmer (tiêu đề «BẢNG CÔNG ĐỨC»). Esc / E / J đóng → signal closed.
## Chạy cả khi cây cảnh đang dừng (mở từ menu Esc). Nuốt mọi phím khi đang mở.

const Supporters := preload("res://game/data/supporters.gd")
const QR_PATH: String = "res://game/art/ui/donate_qr.png"
const ROWS_PER_PAGE: int = 9
const BOARD_RED: Color = Color(0.55, 0.09, 0.06)
const BOARD_EDGE: Color = Color(0.36, 0.05, 0.03)

signal closed

var open: bool = false
var board: bool = false
var page: int = 0
var _canvas: Control
var _qr: TextureRect
var _bg: ColorRect
var _sfx: Sfx
var _time: float = 0.0


func _ready() -> void:
	layer = 80
	process_mode = Node.PROCESS_MODE_ALWAYS
	_sfx = Sfx.new()
	add_child(_sfx)
	_bg = ColorRect.new()
	_bg.color = Color(0.04, 0.03, 0.02, 0.78)
	_bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	_bg.mouse_filter = Control.MOUSE_FILTER_STOP
	add_child(_bg)
	_canvas = Control.new()
	_canvas.set_anchors_preset(Control.PRESET_FULL_RECT)
	_canvas.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_canvas.draw.connect(_draw_screen)
	UISkin.pixel(_canvas)
	add_child(_canvas)
	_qr = TextureRect.new()
	_qr.texture = load(QR_PATH) as Texture2D
	_qr.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_qr.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	_qr.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	_qr.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_qr)
	visible = false


func open_screen(as_board: bool = false) -> void:
	board = as_board
	page = 0
	open = true
	visible = true
	_sfx.play(&"card", -6.0)
	_layout()
	_canvas.queue_redraw()


func close_screen() -> void:
	if not open:
		return
	open = false
	visible = false
	_sfx.play(&"select", -8.0, 0.8)
	closed.emit()


func page_count() -> int:
	return maxi(1, ceili(float(Supporters.SUPPORTERS.size()) / float(ROWS_PER_PAGE)))


func _input(event: InputEvent) -> void:
	if not open or not (event is InputEventKey):
		return
	get_viewport().set_input_as_handled()
	var key := event as InputEventKey
	if not key.pressed or key.echo:
		return
	match key.physical_keycode:
		KEY_ESCAPE, KEY_BACKSPACE, KEY_E, KEY_J, KEY_ENTER, KEY_SPACE:
			close_screen()
		KEY_A, KEY_LEFT:
			page = maxi(0, page - 1)
			_canvas.queue_redraw()
		KEY_D, KEY_RIGHT:
			page = mini(page_count() - 1, page + 1)
			_canvas.queue_redraw()


func _process(delta: float) -> void:
	if not open:
		return
	_time += delta
	_layout()
	_canvas.queue_redraw()


## Khung chính và ô mã QR (theo cỡ màn hình).
func _panel_rect() -> Rect2:
	var size: Vector2 = _canvas.size
	var w: float = minf(1100.0, size.x - 48.0)
	var h: float = minf(620.0, size.y - 40.0)
	return Rect2(roundf((size.x - w) * 0.5), roundf((size.y - h) * 0.5), w, h)


func _qr_rect() -> Rect2:
	var p: Rect2 = _panel_rect()
	var right_x: float = p.position.x + p.size.x * 0.5 + 16.0
	var right_w: float = p.size.x * 0.5 - 52.0
	var side: float = minf(right_w, p.size.y - 250.0)
	return Rect2(roundf(right_x + (right_w - side) * 0.5), p.position.y + 92.0, side, roundf(side * 718.0 / 803.0))


func _layout() -> void:
	var r: Rect2 = _qr_rect()
	_qr.position = r.position
	_qr.size = r.size


func _text(pos: Vector2, text: String, size: int, color: Color, bold: bool = false,
		align: int = HORIZONTAL_ALIGNMENT_LEFT, width: float = -1.0, outline: int = 0) -> void:
	UISkin.draw_text(_canvas, pos, text, size, color, bold, align, width, outline, Color(0.12, 0.04, 0.02))


func _draw_screen() -> void:
	if not open:
		return
	var p: Rect2 = _panel_rect()
	UISkin.draw_panel(_canvas, p, &"wood")
	var title: String = "BẢNG CÔNG ĐỨC" if board else "ỦNG HỘ TÁC GIẢ"
	_text(Vector2(p.position.x + 36.0, p.position.y + 74.0), title, UISkin.FS_HUGE, UISkin.INK_RED, true)
	_text(Vector2(p.position.x, p.position.y + 70.0), "Game của " + Supporters.authors_text(), UISkin.FS_BODY,
		UISkin.INK_SOFT, false, HORIZONTAL_ALIGNMENT_RIGHT, p.size.x - 40.0)

	# --- trái: tấm bảng gỗ sơn đỏ, chữ vàng
	var left := Rect2(p.position.x + 32.0, p.position.y + 92.0, p.size.x * 0.5 - 52.0, p.size.y - 150.0)
	_canvas.draw_rect(left.grow(6.0), BOARD_EDGE)
	_canvas.draw_rect(left, BOARD_RED)
	_canvas.draw_rect(Rect2(left.position + Vector2(8, 8), left.size - Vector2(16, 16)), UISkin.GOLD, false, 2.0)
	_text(Vector2(left.position.x, left.position.y + 50.0), "CÔNG ĐỨC VÔ LƯỢNG", UISkin.FS_BIG, UISkin.GOLD, true,
		HORIZONTAL_ALIGNMENT_CENTER, left.size.x, 0)
	var list: Array = Supporters.SUPPORTERS
	var y: float = left.position.y + 92.0
	if list.is_empty():
		_text(Vector2(left.position.x + 24.0, y + 10.0), "Bảng còn trống.", UISkin.FS_BODY, Color(1.0, 0.9, 0.7), true)
		_text(Vector2(left.position.x + 24.0, y + 44.0), "Người ủng hộ đầu tiên sẽ được", UISkin.FS_BODY, Color(1.0, 0.9, 0.7))
		_text(Vector2(left.position.x + 24.0, y + 74.0), "khắc tên ở đây trong bản cập nhật.", UISkin.FS_BODY, Color(1.0, 0.9, 0.7))
	else:
		var start: int = page * ROWS_PER_PAGE
		for i in range(start, mini(list.size(), start + ROWS_PER_PAGE)):
			var row: Array = list[i]
			var who: String = String(row[0]) if row.size() > 0 else ""
			var note: String = String(row[1]) if row.size() > 1 else ""
			_text(Vector2(left.position.x + 24.0, y), "%d. %s" % [i + 1, who], UISkin.FS_BODY, UISkin.GOLD, true)
			if note != "":
				_text(Vector2(left.position.x + 24.0, y), note, UISkin.FS_BODY,
					Color(1.0, 0.88, 0.7), false, HORIZONTAL_ALIGNMENT_RIGHT, left.size.x - 48.0)
			y += 36.0
		if page_count() > 1:
			_text(Vector2(left.position.x, left.end.y - 18.0), "< A    trang %d/%d    D >" % [page + 1, page_count()],
				UISkin.FS_BODY, Color(1.0, 0.9, 0.7), false, HORIZONTAL_ALIGNMENT_CENTER, left.size.x)

	# --- phải: mã QR + thông tin chuyển khoản
	var q: Rect2 = _qr_rect()
	var rx: float = p.position.x + p.size.x * 0.5 + 16.0
	var rw: float = p.size.x * 0.5 - 52.0
	var ty: float = q.end.y + 34.0
	_text(Vector2(rx, ty), "Quét mã bằng app ngân hàng", UISkin.FS_BODY, UISkin.INK, true, HORIZONTAL_ALIGNMENT_CENTER, rw)
	_text(Vector2(rx, ty + 32.0), "%s · %s" % [Supporters.BANK["holder"], Supporters.BANK["bank"]], UISkin.FS_BODY,
		UISkin.INK_SOFT, false, HORIZONTAL_ALIGNMENT_CENTER, rw)
	_text(Vector2(rx, ty + 64.0), "STK %s" % Supporters.BANK["account"], UISkin.FS_BODY, UISkin.INK_RED, true,
		HORIZONTAL_ALIGNMENT_CENTER, rw)
	_text(Vector2(rx, ty + 96.0), "Nội dung: %s (để khắc tên lên bảng)" % Supporters.TRANSFER_NOTE, UISkin.FS_BODY,
		UISkin.INK_SOFT, false, HORIZONTAL_ALIGNMENT_CENTER, rw)

	# --- chân
	_text(Vector2(p.position.x + 36.0, p.end.y - 22.0),
		"Ủng hộ là tự nguyện, không mở khóa gì trong game. Cảm ơn bạn đã chơi!", UISkin.FS_BODY, UISkin.INK_SOFT)
	UISkin.draw_key_hints(_canvas, Vector2(p.end.x - 20.0, p.end.y - 10.0), [["Esc", "Đóng"]] if page_count() == 1
		else [["A/D", "Lật trang"], ["Esc", "Đóng"]])
