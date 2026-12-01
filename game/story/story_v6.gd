extends RefCounted

## ĐỜI SỐNG MỞ RỘNG v6 – xử lý các điểm tương tác mới của main.gd (id ở game/world/interactables_v6.gd):
##  - farm_house   → nhà bên cạnh + vườn rau đi bộ được (game/home/neighbor_scene.gd – thay trang GardenGame cũ):
##                   cuốc/gieo/tưới/hái trên 21 ô đất vẽ tay, nằm võng ngoài hiên (giờ trôi), ngủ ở giường, bán rau ở sọt.
##  - cho_hang_hoa → sạp hàng hoá ở chợ (game/ui/trade_panel.gd): bán hàng, mua hạt giống, mua hàng.
##  - hammock()    → nằm võng ngoài hiên (game/home/hammock_game.gd) – cũng mở từ menu "Về nhà".
## (chua_khmer, mieu_truong_con, ruong_muoi, ruong_rau, ao_tom chạy qua ActivityRunner → activity_runner_v6.gd.)
## Trang võng (menu "Về nhà") dùng khung mini-game của ActivityRunner (_play: mờ, ẩn xóm, trang riêng) và tự trừ giờ;
## nhà bên cạnh là cảnh đi bộ riêng (NeighborScene tự ẩn/hiện xóm như HomeScene).

const NeighborScene := preload("res://game/home/neighbor_scene.gd")
const HammockGame := preload("res://game/home/hammock_game.gd")
const TradePanel := preload("res://game/ui/trade_panel.gd")
const Goods := preload("res://game/data/goods.gd")
const FarmState := preload("res://game/sim/farm_state.gd")
const TradeState := preload("res://game/sim/trade_state.gd")
const LifeState := preload("res://game/sim/life_state.gd")

const SHOP_MINUTES: int = 5
const SELLER: String = "Cô Út sạp hàng hoá"

var main: Node


func _init(p_main: Node) -> void:
	main = p_main


func _dialog() -> DialogBox:
	return main.dialog


## Trang mini-game của ActivityRunner (cần World đã dựng).
func _play(page: Node) -> Dictionary:
	if main.activities == null:
		page.free()
		return {"cancelled": true}
	return await main.activities._play(page)


# =================================================================== vườn nhà bên cạnh

## Gói hạt giống tặng lần đầu ghé nhà bên cạnh (game mới chưa có hạt → vườn mở ra mà hổng có gì để gieo).
const STARTER_SEEDS: Dictionary = {&"hat_hanh_la": 3, &"hat_ca_chua": 2}


func farm_house() -> void:
	await main.life.tutorial("farm")
	if LifeState.unlock("starter_seeds"):
		var parts: PackedStringArray = []
		for id in STARTER_SEEDS:
			TradeState.add(id, int(STARTER_SEEDS[id]))
			parts.append("%d %s %s" % [int(STARTER_SEEDS[id]), Goods.unit(id), Goods.display_name(id).to_lower()])
		await _dialog().say([["Mẹ", "(Gọi điện) Mẹ để sẵn %s trên bàn nhà bên đó. Gieo thử đi con, hết thì ra sạp hàng hoá ở chợ mua thêm." % ", ".join(parts)]])
	var r: Dictionary = await NeighborScene.run(main)
	if bool(r.get("sleep", false)):
		# ngủ ở giường nhà bên cạnh: như ngủ ở nhà chính (lưu game, báo cáo buổi sáng – vườn lớn thêm một ngày)
		await main.call("_sleep_until_morning", false)
		return
	var harvested: Dictionary = r.get("harvested", {})
	if not harvested.is_empty() and TradeState.total_units() > 0:
		var parts: PackedStringArray = []
		for id in harvested:
			parts.append("%d %s %s" % [int(harvested[id]), Goods.unit(id), Goods.display_name(id).to_lower()])
		await _dialog().say([["", "Hái được %s. Đem ra sạp hàng hoá ở chợ bán nghen (giá lên xuống theo ngày)." % ", ".join(parts)]])


# =================================================================== võng

func hammock() -> void:
	var r: Dictionary = await _play(HammockGame.new())
	var spent: int = int(r.get("minutes", 0))
	if spent <= 0:
		if bool(r.get("stopped", false)):
			await _dialog().say([["", "Khuya rồi (%s), hổng nằm võng nữa – vô ngủ thôi." % GameState.time_text()]])
		return
	var line: String = "Bạn nằm võng đong đưa, nghe gió đồng thổi mát rượi… (%s → %s)." % [String(r.get("from", "")), GameState.time_text()]
	if bool(r.get("stopped", false)):
		line += " Khuya rồi, vô ngủ thôi."
	await _dialog().say([["", line]])


# =================================================================== sạp hàng hoá ở chợ

func market() -> void:
	if not await main.life.gate(&"cho_hang_hoa", SELLER):
		return
	await main.life.tutorial("trade")
	var panel: CanvasLayer = TradePanel.new()
	panel.set("dialog", _dialog())
	main.add_child(panel)
	var r: Dictionary = await panel.call("run")
	panel.queue_free()
	if bool(r.get("traded", false)):
		GameState.spend_time(SHOP_MINUTES)
		var sold: int = int(r.get("sold", 0))
		if sold > 0:
			await _dialog().say([[SELLER, "Hàng tươi vầy mai đem ra nữa nghen con, cô lấy hết!"]])
