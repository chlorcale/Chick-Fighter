extends CanvasLayer
class_name PostFx

## Lớp hậu kỳ toàn màn hình (shader game/fx/post_fx.gdshader): nằm trên sân đấu / làng / nhà (lớp 0) và dưới mọi
## giao diện (HUD làng 10, HUD trận 20, hộp thoại 50…), nên chữ và bảng không bị đổi màu. Bật/tắt bằng cài đặt
## "Hiệu ứng đồ họa" (GameSettings &"post_fx"); main.gd thêm một lần lúc mở game.

const GameSettingsRef := preload("res://game/ui/game_settings.gd")
const LAYER: int = 8

static var _instance: PostFx

var rect: ColorRect


func _ready() -> void:
	layer = LAYER
	_instance = self
	rect = ColorRect.new()
	rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var mat := ShaderMaterial.new()
	mat.shader = load("res://game/fx/post_fx.gdshader")
	rect.material = mat
	add_child(rect)
	refresh()


func _exit_tree() -> void:
	if _instance == self:
		_instance = null


## Bật/tắt theo cài đặt (GameSettings.apply gọi). Chạy headless thì luôn tắt (khỏi tốn đọc màn hình trong test).
static func refresh() -> void:
	if _instance == null:
		return
	var on: bool = DisplayServer.get_name() != "headless" and bool(GameSettingsRef.get_value(&"post_fx"))
	_instance.visible = on

