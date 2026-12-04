class_name BreedCatalog
extends RefCounted

## Giống gà – phần giá/passive/mở khóa (GDD 5.1, 7.2). Chỉ số gốc vẫn nằm ở GameState.BREED_STATS
## (Đông Tảo theo Owner: HP 130, SPD 140, WEIGHT 12 – xem chú thích ở đó) để code trận cũ không đổi.
## Chỉ số giống trùng MovementConfig.Breed (0 nòi, 1 tre vàng, 2 Đông Tảo, 3 chọi, 4 trụi lông, 5 tre trắng, 6 gà ác).
## Dùng: const Breeds := preload("res://game/data/breeds.gd") hoặc class_name BreedCatalog.

const GA_NOI: int = 0
const GA_TRE: int = 1          # Gà tre vàng đuôi dài (bộ chiêu ga_tre_duoi_dai v3) – bay 2 lần
const GA_DONG_TAO: int = 2     # Đông Tảo (bản vẽ v2) – lì đòn
const GA_CHOI: int = 3         # Gà chọi – cước pháp, lửa
const GA_TRUI_LONG: int = 4    # Gà trụi lông – sát thương tinh thần
const GA_TRE_TRANG: int = 5    # Gà tre trắng – gió, nước, gọi lính gà con
const GA_AC: int = 6           # Gà ác cao bồi – súng, roi, thòng lọng (đội mũ: không gắn được Mào)

## price: giá mua gà Lv1 ở chợ (GDD 7.2: tre 250k / nòi 400k / Đông Tảo 600k) và là "Giá giống" của công thức 6.
## unlock: Act mở mua (GDD 5.1: Đông Tảo mở ở Act 2). rarity: dùng cho trứng/ấp (common | uncommon | rare).
## kit: bộ chiêu trong trận (Moves.kit). blurb: một dòng giới thiệu (màn chọn gà đầu tiên, sạp chợ).
## no_slots: ô trang bị con này không gắn được (gà ác đội mũ cao bồi → không có Mào).
## starter: được chọn làm gà đầu tiên lúc bắt đầu game.
const BREEDS: Array[Dictionary] = [
	{"id": &"ga_noi", "name": "Gà nòi", "price": 400000, "unlock": 1, "rarity": &"common", "kit": &"noi",
		"passive": &"ben_bi", "passive_text": "Bền Bỉ: −10% hao Block Gauge",
		"blurb": "Chiến kê chuẩn mực: mổ nhanh, đá cựa, đủ đòn cao thấp. Dễ chơi.", "starter": true},
	{"id": &"ga_tre", "name": "Gà tre vàng", "price": 250000, "unlock": 1, "rarity": &"common", "kit": &"tre_vang",
		"passive": &"song_phi", "passive_text": "Song Phi: bay 2 lần trên không · dash hồi nhanh 30%",
		"blurb": "Nhỏ con, đuôi dài, nhanh nhất sới. Nhảy kép, đá chúc từ trên cao, bắn sóng âm.", "starter": true},
	{"id": &"ga_dong_tao", "name": "Gà Đông Tảo", "price": 600000, "unlock": 2, "rarity": &"rare", "kit": &"dongtao",
		"passive": &"gong", "passive_text": "Lì Đòn: không bị Light đẩy lùi, choáng ngắn hơn 25%, −10% sát thương nhận",
		"blurb": "Chân to như cột đình, chậm mà lì. Húc có giáp, dậm đất rung sân.", "starter": true},
	{"id": &"ga_choi", "name": "Gà chọi", "price": 500000, "unlock": 1, "rarity": &"uncommon", "kit": &"choi",
		"passive": &"hoa_cuoc", "passive_text": "Hỏa Cước: đòn đá Mạnh/Đặc biệt đốt cháy đối thủ (mất máu theo giây)",
		"blurb": "Võ sĩ cước pháp: đá xoay tầm xa, lướt dài, lốc xoáy lửa.", "starter": true},
	{"id": &"ga_trui_long", "name": "Gà trụi lông", "price": 450000, "unlock": 1, "rarity": &"uncommon", "kit": &"trui",
		"passive": &"mat_day", "passive_text": "Mặt Dày: khiêu khích & chiêu Đặc biệt gây sát thương tinh thần (đối thủ mất nộ, yếu đòn)",
		"blurb": "Trụi lủi mà chảnh: kính đen bắn laze, phun lửa, ném trứng bom, làm đối thủ nản chí.", "starter": true},
	{"id": &"ga_tre_trang", "name": "Gà tre trắng", "price": 350000, "unlock": 1, "rarity": &"common", "kit": &"tre_trang",
		"passive": &"khien_nuoc", "passive_text": "Khiên Nước: đỡ đòn hao ít Block Gauge (−30%) · dash hồi nhanh 30%",
		"blurb": "Nhanh nhẹn, điều khiển gió nước và gọi đàn gà con xông trận.", "starter": true},
	{"id": &"ga_ac", "name": "Gà ác cao bồi", "price": 700000, "unlock": 2, "rarity": &"rare", "kit": &"ac",
		"passive": &"tay_sung", "passive_text": "Tay Súng Nhanh: chí mạng +7%, bắn xa · đội mũ nên không gắn Mào",
		"blurb": "Cao bồi miền Tây: rút súng nhanh, roi da, thòng lọng, thuốc nổ.", "starter": true, "no_slots": [&"comb"]},
]

## Thứ tự hiện trong menu (chọn gà đầu tiên, sạp chợ).
const ORDER: Array[int] = [GA_NOI, GA_TRE, GA_CHOI, GA_TRE_TRANG, GA_TRUI_LONG, GA_DONG_TAO, GA_AC]

## Tên gợi ý cho gà mới nở / mới mua (PLACEHOLDER, chỉ là gợi ý cho UI đặt tên).
const NAME_POOL: PackedStringArray = ["Tía", "Nhạn", "Điều", "Ó Ma", "Xám Tro", "Bông Lau", "Khét", "Lửa Rơm",
	"Mây Chiều", "Sấm Sét", "Bão Lũ", "Gió Chướng", "Mướp", "Ô Tía", "Chuối Mật", "Hồng Hạc"]


static func count() -> int:
	return BREEDS.size()


static func is_valid(breed: int) -> bool:
	return breed >= 0 and breed < BREEDS.size()


static func info(breed: int) -> Dictionary:
	return BREEDS[breed] if is_valid(breed) else {}


static func display_name(breed: int) -> String:
	return String(info(breed).get("name", "?"))


static func price(breed: int) -> int:
	return int(info(breed).get("price", 0))


static func kit_of(breed: int) -> StringName:
	return StringName(info(breed).get("kit", &"noi"))


static func blurb(breed: int) -> String:
	return String(info(breed).get("blurb", ""))


## Giống này có gắn được món ở ô `slot` không (gà ác đội mũ: không có Mào).
static func can_equip_slot(breed: int, slot: StringName) -> bool:
	return not (info(breed).get("no_slots", []) as Array).has(slot)


## Giống ngẫu nhiên khi nở Trứng lạ: rare với xác suất rare_chance, còn lại chia đều các giống thường/khá.
static func random_breed(rng: RandomNumberGenerator, rare_chance: float) -> int:
	var pool: Array[int] = []
	var want_rare: bool = rng.randf() < rare_chance
	for i in range(BREEDS.size()):
		if (StringName(BREEDS[i]["rarity"]) == &"rare") == want_rare:
			pool.append(i)
	return pool[rng.randi_range(0, pool.size() - 1)]


static func random_name(rng: RandomNumberGenerator) -> String:
	return NAME_POOL[rng.randi_range(0, NAME_POOL.size() - 1)]


## Màu lông ngẫu nhiên cho gà mới nở (cùng định dạng "colors" của OPPONENTS / rooster.gdshader:
## {bộ phận: [lệch hue, ×sat, ×value]}). PLACEHOLDER: biên độ lệch màu.
static func random_look(rng: RandomNumberGenerator) -> Dictionary:
	var body_hue: float = rng.randf_range(-0.12, 0.12)
	return {
		"hue": 0.0, "sat": 1.0,
		"colors": {
			"body": [body_hue, rng.randf_range(0.6, 1.3), rng.randf_range(0.85, 1.3)],
			"neck": [body_hue + rng.randf_range(-0.05, 0.05), rng.randf_range(0.6, 1.3), rng.randf_range(0.9, 1.25)],
			"tail": [rng.randf_range(-0.3, 0.3), rng.randf_range(0.7, 1.4), rng.randf_range(0.8, 1.8)],
		},
	}
