extends RefCounted
@warning_ignore_start("integer_division")

## Hình đi 4 hướng + áo mưa của NPC bản đồ (tools/art/build_npc_walk.py → game/art/world_map/npc_walk.png/json) và
## mặt nạ "che chân" (tools/art/build_npc_occlusion.py → npc_occlude.png). Dùng chung cho Pedestrians (người đi bộ)
## và MarketCrowd (người đi chợ).
## Khung trong một hàng: [xuống 0-3, lên 4-7, trái 8-11, phải 12-15] rồi cùng thứ tự bản áo mưa (+16). Trong 4 khung
## của một hướng: 0 bước, 1 chụm, 2 bước chân kia, 3 chụm → đứng yên dùng khung 1.

const SHEET_PATH: String = "res://game/art/world_map/npc_walk.png"
const DATA_PATH: String = "res://game/art/world_map/npc_walk.json"
const OCCLUDE_PATH: String = "res://game/art/world_map/npc_occlude.png"
const OCC_CELL: int = 8
## Quãng đường (px bản đồ) cho mỗi khung bước → chân khớp tốc độ, không trượt.
const STEP_PX: float = 5.0
enum Dir { DOWN, UP, LEFT, RIGHT }

static var _data: Dictionary = {}
static var _sheet: Texture2D
static var _occ: PackedByteArray = PackedByteArray()
static var _occ_size: Vector2i = Vector2i.ZERO


static func _load() -> void:
	if not _data.is_empty():
		return
	var f := FileAccess.open(DATA_PATH, FileAccess.READ)
	if f != null:
		_data = JSON.parse_string(f.get_as_text())
	if _data == null or _data.is_empty():
		_data = {"rows": {}, "cell": [32, 54], "foot": [16, 52], "frames": 16}
	_sheet = load(SHEET_PATH) if ResourceLoader.exists(SHEET_PATH) else null
	if ResourceLoader.exists(OCCLUDE_PATH):
		var tex: Texture2D = load(OCCLUDE_PATH)
		var img: Image = tex.get_image()
		if img != null:
			img.convert(Image.FORMAT_L8)
			_occ = img.get_data()
			_occ_size = img.get_size()


static func sheet() -> Texture2D:
	_load()
	return _sheet


static func has_row(id: String) -> bool:
	_load()
	return _sheet != null and (_data["rows"] as Dictionary).has(id)


static func cell() -> Vector2:
	_load()
	return Vector2(_data["cell"][0], _data["cell"][1])


## Gốc chân trong ô (dùng làm Sprite2D.offset = -foot).
static func foot() -> Vector2:
	_load()
	return Vector2(_data["foot"][0], _data["foot"][1])


static func region(id: String, dir: int, frame: int, rain: bool) -> Rect2:
	_load()
	var row: int = int((_data["rows"] as Dictionary).get(id, 0))
	var c: Vector2 = cell()
	var index: int = dir * 4 + posmod(frame, 4) + (int(_data["frames"]) if rain else 0)
	return Rect2(index * c.x, row * c.y, c.x, c.y)


## Hướng nhìn theo vận tốc, có trễ: chỉ đổi trục khi trục kia trội hẳn (đi chéo không giật qua lại).
static func dir_from(v: Vector2, prev: int) -> int:
	if v.length_squared() < 0.0001:
		return prev
	var horizontal: bool = prev == Dir.LEFT or prev == Dir.RIGHT
	var ax: float = absf(v.x)
	var ay: float = absf(v.y)
	if horizontal:
		if ay > ax * 1.35:
			return Dir.DOWN if v.y > 0.0 else Dir.UP
		return Dir.RIGHT if v.x > 0.0 else Dir.LEFT
	if ax > ay * 1.35:
		return Dir.RIGHT if v.x > 0.0 else Dir.LEFT
	return Dir.DOWN if v.y > 0.0 else Dir.UP


## Khung bước theo quãng đường đã đi.
static func walk_frame(distance: float) -> int:
	return int(distance / STEP_PX) % 4


## Đứng ở điểm này thì chân/thân dưới bị mái che, sạp, tán cây… vẽ đè (nhìn như người cụt nửa).
static func occluded(p: Vector2) -> bool:
	_load()
	if _occ.is_empty():
		return false
	var c := Vector2i(int(p.x) / OCC_CELL, int(p.y) / OCC_CELL)
	if c.x < 0 or c.y < 0 or c.x >= _occ_size.x or c.y >= _occ_size.y:
		return false
	return _occ[c.y * _occ_size.x + c.x] > 127


static func occlusion_mask() -> PackedByteArray:
	_load()
	return _occ


static func occlusion_size() -> Vector2i:
	_load()
	return _occ_size


## Test/ảnh chụp: ép mưa (1) / tạnh (0); −1 = theo thời tiết thật.
static var force_rain: int = -1


## Trời đang mưa (đủ để người ta mặc áo mưa / chạy về) – theo đồng hồ game.
static func raining() -> bool:
	if force_rain >= 0:
		return force_rain == 1
	var w: Dictionary = preload("res://game/sim/weather.gd").at()
	return float(w.get("rain", 0.0)) >= 0.3
