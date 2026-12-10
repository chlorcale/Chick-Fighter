extends Node2D

## TRANG TRÍ BAN ĐÊM của bản đồ thế giới (chỉ trình diễn, không đổi gameplay). NightLights tạo node này làm con và gọi
## tick(delta) mỗi khung. Dữ liệu: "leds" / "fires" / "glows" trong game/art/world_map/night.json
## (tools/art/world_map_night.py dò từ tranh):
##   • Dây đèn LED nhiều màu: chợ Bình Kê (căng giữa các cột đèn hai bên chợ + dọc bờ sông), quán cafe/karaoke/quán
##     nhậu (dọc mép trên tường), tường vòm sân Olympia (vàng – đỏ, chừa cổng), mạn ghe chợ nổi (bóng đèn in xuống
##     nước). Mỗi bóng: 1 px sáng + chữ thập mờ + quầng mềm 9 px, sáng lung linh theo sóng chạy dọc dây (nhẹ, không
##     chớp giật). Dây điện mảnh màu tối chỉ hiện về đêm.
##   • Lửa: đuốc sân Olympia (quầng lửa cam chập chờn, tàn lửa bay lên, vũng sáng cam dưới chân, PointLight2D cho 2 đuốc
##     cổng), lò nướng / bếp quán (quầng nhỏ).
##   • Đèn lồng đỏ, đèn pha sân Olympia (trắng lạnh), đèn tiệm (vàng).
## Mọi thứ cộng sáng → màu nhân NightLights.inv_modulate (bù CanvasModulate). Chỉ hiện/vẽ phần trong tầm camera
## (NightLights.view) và chỉ khi trời tối (NightLights.level).

const PALETTE: Array[Color] = [
	Color(1.0, 0.26, 0.3), Color(1.0, 0.8, 0.28), Color(0.38, 1.0, 0.45), Color(0.38, 0.64, 1.0), Color(1.0, 0.45, 0.85),
]
const RIM_PALETTE: Array[Color] = [Color(1.0, 0.78, 0.32), Color(1.0, 0.32, 0.22)]
const BULB_STEP: float = 5.0
const REDRAW_INTERVAL: float = 1.0 / 15.0
const OVER_Z: int = 60
const FIRE_COLOR: Color = Color(1.0, 0.48, 0.16)
const FIRE_CORE: Color = Color(1.0, 0.8, 0.45)
const GLOW_COLORS: Dictionary = {
	"red": Color(1.0, 0.3, 0.2), "white": Color(0.82, 0.92, 1.0), "warm": Color(1.0, 0.76, 0.42),
}

var lights: Node          # NightLights (cha)
var map_view: Node
var data: Dictionary = {}
var led_count: int = 0
var bulb_count: int = 0
var fire_count: int = 0

var _over: Node2D         # lớp trên mọi thứ (dây LED căng trên cao, quầng lửa, đèn lồng)
var _strings: Array = []  # Dictionary: bulbs, colors, wire, rect, node (bóng), wire_node, refl (bóng in nước)…
var _fires: Array = []    # Dictionary: pos, size, glow, core, pool, embers, light, seed
var _glows: Array = []    # [Sprite2D, Vector2 pos, Color, float seed, float alpha]
var _t: float = 0.0
var _redraw_t: float = 0.0
var _level: float = 0.0
var _inv: Color = Color.WHITE


## Node vẽ bằng hàm gọi lại (dây LED, tàn lửa, bóng nước).
class DrawFn extends Node2D:
	var fn: Callable

	func _draw() -> void:
		if fn.is_valid():
			fn.call(self)


func _ready() -> void:
	_over = Node2D.new()
	_over.name = "Over"
	_over.z_index = OVER_Z
	add_child(_over)
	var i: int = 0
	for led in data.get("leds", []):
		_add_string(led, i)
		i += 1
	for fire in data.get("fires", []):
		_add_fire(fire)
	for g in data.get("glows", []):
		_add_glow(g)
	led_count = _strings.size()
	fire_count = _fires.size()


func _add_material() -> CanvasItemMaterial:
	return lights.call("add_material")


func _glow_tex() -> Texture2D:
	return lights.call("glow_texture")


# ======================================================================== dây LED

func _add_string(led: Dictionary, index: int) -> void:
	var pts: Array = led.get("pts", [])
	if pts.size() < 2:
		return
	var kind: String = String(led.get("kind", "market"))
	var sag: float = float(led.get("sag", 4.0))
	var bulbs := PackedVector2Array()
	var colors := PackedColorArray()
	var wire := PackedVector2Array()
	for s in range(pts.size() - 1):
		var a := Vector2(pts[s][0], pts[s][1])
		var b := Vector2(pts[s + 1][0], pts[s + 1][1])
		var n: int = maxi(2, int(round(a.distance_to(b) / BULB_STEP)))
		for j in range(n):
			var t: float = float(j) / float(n)
			bulbs.append((a.lerp(b, t) + Vector2(0, sag * 4.0 * t * (1.0 - t))).round())
		var nw: int = maxi(2, int(a.distance_to(b) / 2.0))
		for j in range(nw):
			var t: float = float(j) / float(nw)
			wire.append(a.lerp(b, t) + Vector2(0, sag * 4.0 * t * (1.0 - t)))
	var last := Vector2(pts[-1][0], pts[-1][1])
	bulbs.append(last.round())
	wire.append(last)
	for i in range(bulbs.size()):
		if kind == "rim":
			colors.append(RIM_PALETTE[i % RIM_PALETTE.size()])
		else:
			colors.append(PALETTE[(i + index) % PALETTE.size()])
	var rect := Rect2(bulbs[0], Vector2.ZERO)
	for p in bulbs:
		rect = rect.expand(p)
	var entry: Dictionary = {
		"kind": kind, "bulbs": bulbs, "colors": colors, "wire": wire, "rect": rect.grow(12.0),
		"speed": 1.6 + float(index % 5) * 0.35, "phase": float(index) * 1.7, "water_y": float(led.get("water_y", -1.0)),
	}
	# bóng đèn (cộng sáng) + dây điện (thường, vẽ sau lưng bóng)
	var node := DrawFn.new()
	node.material = _add_material()
	node.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR   # quầng mềm; ô bóng 1 px vẫn sắc nét
	node.fn = _draw_bulbs.bind(entry)
	node.visible = false
	var wire_node := DrawFn.new()
	wire_node.show_behind_parent = true
	wire_node.fn = _draw_wire.bind(entry)
	node.add_child(wire_node)
	entry["node"] = node
	entry["wire_node"] = wire_node
	if kind == "boat" and map_view != null and map_view.has_method("add_actor"):
		# dây trên mạn ghe: Y-sort ngay sau chiếc ghe (ghe trước mặt vẫn che dây của ghe phía sau)
		var sort_y: float = float(entry["water_y"]) - 0.5
		node.position = Vector2(0, sort_y)
		node.set_meta("offset", Vector2(0, -sort_y))
		map_view.add_actor(node)
		var refl := DrawFn.new()
		refl.material = _add_material()
		refl.fn = _draw_reflection.bind(entry)
		refl.visible = false
		map_view.add_ground(refl)
		entry["refl"] = refl
	else:
		_over.add_child(node)
	_strings.append(entry)
	bulb_count += bulbs.size()


func _sc(c: Color, a: float) -> Color:
	return Color(c.r * _inv.r * a, c.g * _inv.g * a, c.b * _inv.b * a, 1.0)


func _draw_bulbs(ci: CanvasItem, entry: Dictionary) -> void:
	var off: Vector2 = ci.get_meta("offset", Vector2.ZERO)
	var bulbs: PackedVector2Array = entry["bulbs"]
	var colors: PackedColorArray = entry["colors"]
	var speed: float = entry["speed"]
	var phase: float = entry["phase"]
	var glow: Texture2D = _glow_tex()
	for i in range(bulbs.size()):
		var p: Vector2 = bulbs[i] + off
		# sóng sáng chạy dọc dây + lệch pha nhẹ từng bóng → lung linh, không chớp tắt
		var tw: float = 0.6 + 0.3 * sin(_t * speed - float(i) * 0.55 + phase) + 0.1 * sin(_t * 5.3 + float(i) * 2.1)
		var a: float = _level * tw
		var c: Color = colors[i]
		ci.draw_texture_rect(glow, Rect2(p - Vector2(4.0, 4.0), Vector2(9, 9)), false, _sc(c, a * 0.4))
		var arm: Color = _sc(c, a * 0.35)
		ci.draw_rect(Rect2(p + Vector2(-1, 0), Vector2.ONE), arm)
		ci.draw_rect(Rect2(p + Vector2(1, 0), Vector2.ONE), arm)
		ci.draw_rect(Rect2(p + Vector2(0, -1), Vector2.ONE), arm)
		ci.draw_rect(Rect2(p + Vector2(0, 1), Vector2.ONE), arm)
		ci.draw_rect(Rect2(p, Vector2.ONE), _sc(c.lerp(Color.WHITE, 0.4), a * 1.05))


func _draw_wire(ci: CanvasItem, entry: Dictionary) -> void:
	var off: Vector2 = (ci.get_parent() as CanvasItem).get_meta("offset", Vector2.ZERO)
	var wire: PackedVector2Array = entry["wire"]
	if off != Vector2.ZERO:
		var moved := PackedVector2Array()
		for p in wire:
			moved.append(p + off)
		wire = moved
	ci.draw_polyline(wire, Color(0.05, 0.04, 0.05, 0.8 * clampf(_level * 1.5, 0.0, 1.0)), 1.0)


## Bóng đèn của dây trên ghe in xuống mặt nước: vệt dọc ngắn đứt quãng, gợn lắc nhẹ.
func _draw_reflection(ci: CanvasItem, entry: Dictionary) -> void:
	var bulbs: PackedVector2Array = entry["bulbs"]
	var colors: PackedColorArray = entry["colors"]
	var wy: float = entry["water_y"]
	for i in range(0, bulbs.size(), 2):
		var wob: float = round(sin(_t * 1.8 + float(i) * 0.9))
		var a: float = _level * (0.55 + 0.45 * sin(_t * 2.6 + float(i) * 1.3))
		var x: float = bulbs[i].x + wob
		var y: float = wy + float(i % 3)
		ci.draw_rect(Rect2(x, y, 1, 3), _sc(colors[i], a * 0.55))
		ci.draw_rect(Rect2(x - wob, y + 5, 1, 2), _sc(colors[i], a * 0.3))


# ======================================================================== lửa

func _add_fire(fire: Dictionary) -> void:
	var pos := Vector2(fire["pos"][0], fire["pos"][1])
	var size: float = float(fire.get("size", 10))
	var torch: bool = String(fire.get("kind", "")) == "torch"
	var glow := Sprite2D.new()
	glow.texture = _glow_tex()
	glow.material = _add_material()
	glow.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	glow.position = pos
	glow.visible = false
	_over.add_child(glow)
	var core := Sprite2D.new()
	core.texture = _glow_tex()
	core.material = _add_material()
	core.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	core.position = pos + Vector2(0, 2)
	core.visible = false
	_over.add_child(core)
	# vũng sáng cam dưới chân đuốc / quanh lò (lớp mặt đất)
	var base: Vector2 = pos + Vector2(0, size * 1.75 if torch else size * 0.6)
	var rx: int = 46 if torch else int(clampf(size * 1.4, 16.0, 34.0))
	var pool := Sprite2D.new()
	pool.texture = lights.call("pool_texture", rx, int(rx * 0.45))
	pool.material = _add_material()
	pool.position = base.round()
	pool.visible = false
	if map_view != null and map_view.has_method("add_ground"):
		map_view.add_ground(pool)
	else:
		add_child(pool)
	var embers := DrawFn.new()
	embers.material = _add_material()
	embers.visible = false
	_over.add_child(embers)
	var light: PointLight2D = null
	if torch and pos.y > 2400.0:
		# chỉ 2 đuốc ở cổng có PointLight2D thật (giới hạn 16 đèn / vật; cột đèn đường quanh cổng đã chiếm nhiều)
		light = PointLight2D.new()
		light.texture = lights.get("_light_tex")
		light.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
		light.texture_scale = 95.0 / 64.0
		light.color = Color(1.0, 0.52, 0.22)
		light.position = pos + Vector2(0, 14)
		light.energy = 0.0
		light.visible = false
		add_child(light)
	var entry: Dictionary = {
		"pos": pos, "size": size, "torch": torch, "glow": glow, "core": core, "pool": pool, "embers": embers,
		"light": light, "seed": fposmod(pos.x * 0.137 + pos.y * 0.071, 6.28),
	}
	embers.fn = _draw_embers.bind(entry)
	_fires.append(entry)


func _flicker(seed_v: float) -> float:
	return 0.8 + 0.1 * sin(_t * 13.0 + seed_v) + 0.07 * sin(_t * 7.3 + seed_v * 2.0) + 0.05 * sin(_t * 23.0 + seed_v * 3.0)


## Tàn lửa: vài chấm cam bay lên từ ngọn lửa, lắc ngang, mờ dần.
func _draw_embers(ci: CanvasItem, entry: Dictionary) -> void:
	var pos: Vector2 = entry["pos"]
	var size: float = entry["size"]
	var n: int = 5 if bool(entry["torch"]) else 2
	var seed_v: float = entry["seed"]
	for k in range(n):
		var ph: float = fposmod(_t * 0.55 + float(k) / float(n) + seed_v, 1.0)
		var y: float = pos.y - size * 0.3 - ph * (26.0 if bool(entry["torch"]) else 14.0)
		var x: float = pos.x + sin(_t * 2.7 + float(k) * 2.3 + seed_v) * 3.0 * ph + float(k % 3 - 1) * 2.0
		var c: Color = FIRE_CORE.lerp(FIRE_COLOR, ph)
		ci.draw_rect(Rect2(Vector2(x, y).round(), Vector2.ONE), _sc(c, _level * (1.0 - ph) * 1.1))


# ======================================================================== đèn lồng, đèn pha

func _add_glow(g: Dictionary) -> void:
	var pos := Vector2(g["pos"][0], g["pos"][1])
	var radius: float = float(g.get("radius", 16))
	var color: Color = GLOW_COLORS.get(String(g.get("color", "warm")), GLOW_COLORS["warm"])
	var s := Sprite2D.new()
	s.texture = _glow_tex()
	s.material = _add_material()
	s.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	s.position = pos
	s.scale = Vector2.ONE * radius * 2.0 / 64.0
	s.visible = false
	_over.add_child(s)
	var alpha: float = 0.75 if String(g.get("color", "")) == "white" else 0.6
	_glows.append([s, pos, color, fposmod(pos.x * 0.21, 6.28), alpha])


# ======================================================================== cập nhật

func _near(r: Rect2) -> bool:
	if not bool(lights.get("has_view")):
		return true
	return (lights.get("view") as Rect2).intersects(r)


## level / inv: NightLights.level / NightLights.inv_modulate của khung này.
func tick(delta: float, level: float, inv: Color) -> void:
	_t += delta
	_level = level
	_inv = inv
	var on: bool = _level > 0.02
	_redraw_t -= delta
	var redraw: bool = _redraw_t <= 0.0
	if redraw:
		_redraw_t = REDRAW_INTERVAL
	for entry in _strings:
		var vis: bool = on and _near(entry["rect"])
		var node: Node2D = entry["node"]
		node.visible = vis
		if entry.has("refl"):
			(entry["refl"] as Node2D).visible = vis
		if vis and redraw:
			node.queue_redraw()
			(entry["wire_node"] as Node2D).queue_redraw()
			if entry.has("refl"):
				(entry["refl"] as Node2D).queue_redraw()
	for f in _fires:
		var pos: Vector2 = f["pos"]
		var vis: bool = on and _near(Rect2(pos - Vector2(60, 60), Vector2(120, 140)))
		var glow: Sprite2D = f["glow"]
		var core: Sprite2D = f["core"]
		var pool: Sprite2D = f["pool"]
		var embers: Node2D = f["embers"]
		var light: PointLight2D = f["light"]
		glow.visible = vis
		core.visible = vis
		pool.visible = vis
		embers.visible = vis
		if light != null:
			light.visible = vis
		if not vis:
			continue
		var fl: float = _flicker(f["seed"])
		var size: float = f["size"]
		# đuốc cổng to; đuốc trong sân (giữa khán đài) và lò/bếp nhỏ hơn để không chói lên đám khán giả
		var big: float = 2.6 if f["light"] != null else 1.8
		glow.scale = Vector2.ONE * size * big * (0.94 + 0.06 * fl) / 64.0
		glow.self_modulate = _sc(FIRE_COLOR, _level * 0.62 * fl)
		core.scale = Vector2(0.8, 1.0) * size * 0.95 / 64.0
		core.self_modulate = _sc(FIRE_CORE, _level * 0.45 * fl)
		pool.self_modulate = _sc(FIRE_COLOR, _level * 0.42 * fl)
		if light != null:
			light.energy = 1.0 * _level * fl
		if redraw:
			embers.queue_redraw()
	for g in _glows:
		var s: Sprite2D = g[0]
		var vis: bool = on and _near(Rect2((g[1] as Vector2) - Vector2(30, 30), Vector2(60, 60)))
		s.visible = vis
		if vis:
			var sway: float = 0.92 + 0.08 * sin(_t * 1.9 + float(g[3]))
			s.self_modulate = _sc(g[2], _level * float(g[4]) * sway)
