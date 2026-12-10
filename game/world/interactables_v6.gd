extends RefCounted

## ĐIỂM TƯƠNG TÁC MỞ RỘNG v6 (vườn nhà, hàng hoá, chùa Khmer, miếu, ruộng muối, ruộng rau, ao tôm).
## Cùng định dạng với World.INTERACTABLES (game/world/world.gd): id, pos, radius, label, (hint).
## "pos" là Vector2.ZERO giữ chỗ – người dựng bản đồ (world.gd) chép từng dòng sang World.INTERACTABLES với toạ độ
## thật trước cửa từng công trình. main.gd đã nối id → xử lý (game/story/story_v6.gd, game/world/activity_runner_v6.gd).
## "hint": id trong Activities; còn lượt hôm nay thì World vẽ dấu "!" (Activities.is_available).
## PLACES: tên + icon cho bản đồ lớn / mục tiêu chỉ đường (cùng định dạng World.PLACES).
## Dùng: const InteractablesV6 := preload("res://game/world/interactables_v6.gd")

const ITEMS: Array[Dictionary] = [
	# Căn nhà bên cạnh nhà mình (cũng của nhà mình): vườn rau 4×6 ô sau nhà + võng ngoài hiên.
	{"id": &"farm_house", "pos": Vector2.ZERO, "radius": 20.0, "label": "Nhà bên cạnh – vườn rau, võng ngoài hiên"},
	# Chợ Bình Kê: sạp hàng hoá (bán rau, muối, tôm cá; mua hạt giống) – đặt cạnh các sạp market_* cũ.
	{"id": &"cho_hang_hoa", "pos": Vector2.ZERO, "radius": 18.0, "label": "Sạp hàng hoá – bán rau củ, mua hạt giống"},
	# Chùa Khmer (mái cong nhiều tầng, cổng Naga): thắp hương cầu phước, xin xăm.
	{"id": &"chua_khmer", "pos": Vector2.ZERO, "radius": 22.0, "label": "Chùa Khmer – thắp hương, xin xăm", "hint": &"xin_xam"},
	# Miếu Ông Trường Con (miếu nhỏ ven đường / đầu cầu): thắp nhang khấn cho gà.
	{"id": &"mieu_truong_con", "pos": Vector2.ZERO, "radius": 16.0, "label": "Miếu Ông Trường Con – thắp nhang khấn gà",
		"hint": &"mieu_truong_con"},
	# Ruộng muối (ô ruộng trắng gần biển, chòi muối): phụ cào muối, mua muối hột tận ruộng.
	{"id": &"ruong_muoi", "pos": Vector2.ZERO, "radius": 22.0, "label": "Ruộng muối – phụ cào muối, mua muối hột",
		"hint": &"ruong_muoi"},
	# Ruộng rau (liếp rau muống, cải): phụ hái rau, mua rau sỉ.
	{"id": &"ruong_rau", "pos": Vector2.ZERO, "radius": 22.0, "label": "Ruộng rau – phụ hái rau, mua rau sỉ", "hint": &"ruong_rau"},
	# Ao tôm (bờ ao, chòi canh, máy sục khí): kéo lưới bắt tôm, mua tôm cá tận ao.
	{"id": &"ao_tom", "pos": Vector2.ZERO, "radius": 22.0, "label": "Ao tôm – kéo lưới, mua tôm đất, cá rô", "hint": &"ao_tom"},
]

## Địa danh cho bản đồ lớn (World.PLACES) – "pos" cũng là Vector2.ZERO giữ chỗ.
const PLACES: Dictionary = {
	&"farm_house": {"name": "Nhà bên cạnh – vườn rau", "pos": Vector2.ZERO, "icon": "home"},
	&"cho_hang_hoa": {"name": "Sạp hàng hoá", "pos": Vector2.ZERO, "icon": "market"},
	&"chua_khmer": {"name": "Chùa Khmer", "pos": Vector2.ZERO, "icon": "temple"},
	&"mieu_truong_con": {"name": "Miếu Ông Trường Con", "pos": Vector2.ZERO, "icon": "temple"},
	&"ruong_muoi": {"name": "Ruộng muối", "pos": Vector2.ZERO, "icon": "site"},
	&"ruong_rau": {"name": "Ruộng rau", "pos": Vector2.ZERO, "icon": "site"},
	&"ao_tom": {"name": "Ao tôm", "pos": Vector2.ZERO, "icon": "boat"},
}

const IDS: Array[StringName] = [&"farm_house", &"cho_hang_hoa", &"chua_khmer", &"mieu_truong_con", &"ruong_muoi",
	&"ruong_rau", &"ao_tom"]


static func has(id: StringName) -> bool:
	return IDS.has(id)
