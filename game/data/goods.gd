extends RefCounted

## HÀNG HOÁ & CÂY TRỒNG (mở rộng đời sống v6 – owner duyệt): danh mục hàng hoá (rau củ vườn nhà, muối hột, tôm, cá),
## hạt giống, bảng cây trồng (số ngày lớn, hái lại, sản lượng) và GIÁ THEO NGÀY.
## Chỉ có hằng số + hàm thuần (không trạng thái): giá là hàm tất định của (ngày, mặt hàng) → test kiểm được, lưu game
## không cần ghi giá. Trạng thái (kho hàng, vườn) ở game/sim/trade_state.gd và game/sim/farm_state.gd.
## Dùng: const Goods := preload("res://game/data/goods.gd")
##
## Ba mức giá (đều làm tròn 500đ):
##   market_sell(id, day)  – chợ Bình Kê MUA của mình (mình bán ra) = base × hệ số chợ hôm đó
##   market_buy(id, day)   – chợ BÁN cho mình (mình mua vô)        = base × hệ số chợ × 1,2
##   source_price(id, day) – mua tận gốc (ruộng muối, ao tôm, ruộng rau) = base × 0,75 × hệ số gốc (dao động ít)
## Hệ số chợ = 1 + vol × (0,65 × sóng nhiều ngày + 0,35 × nhiễu từng ngày) → giá có xu hướng lên/xuống vài ngày liền,
## mua gốc rẻ rồi canh ngày giá chợ cao mà bán thì có lời; gặp ngày giá rớt thì lỗ (PLACEHOLDER cân bằng).

const KIND_PRODUCE: StringName = &"produce"
const KIND_SEED: StringName = &"seed"
const KIND_TRADE: StringName = &"trade"

## id → {name, unit, base (đ), kind, vol (biên độ giá chợ), period (chu kỳ sóng giá, ngày), source (nơi mua gốc –
## id điểm tương tác, "" = không mua gốc được), icon (ảnh 16×16 ở game/art/goods/), text}.
const GOODS: Dictionary = {
	# --- rau củ (vườn nhà, ruộng rau)
	&"rau_muong": {"name": "Rau muống", "unit": "bó", "base": 6000, "kind": KIND_PRODUCE, "vol": 0.28, "period": 5,
		"source": &"ruong_rau", "text": "Rau muống nước, xào tỏi là hết sẩy."},
	&"cai_ngot": {"name": "Cải ngọt", "unit": "bó", "base": 9000, "kind": KIND_PRODUCE, "vol": 0.25, "period": 6,
		"source": &"ruong_rau", "text": "Cải ngọt non, nấu canh tôm ngọt lịm."},
	&"dua_leo": {"name": "Dưa leo", "unit": "ký", "base": 8000, "kind": KIND_PRODUCE, "vol": 0.3, "period": 4,
		"source": &"ruong_rau", "text": "Dưa leo giòn, ăn kèm cơm tấm."},
	&"ot": {"name": "Ớt hiểm", "unit": "bịch", "base": 10000, "kind": KIND_PRODUCE, "vol": 0.35, "period": 7,
		"source": &"", "text": "Ớt hiểm cay xé lưỡi, chợ nào cũng cần."},
	&"bi_do": {"name": "Bí đỏ", "unit": "trái", "base": 40000, "kind": KIND_PRODUCE, "vol": 0.2, "period": 8,
		"source": &"", "text": "Bí đỏ dây, nấu canh hay chưng đường đều ngon."},
	&"kho_qua": {"name": "Khổ qua", "unit": "ký", "base": 10000, "kind": KIND_PRODUCE, "vol": 0.3, "period": 6,
		"source": &"", "text": "Khổ qua dồn thịt – ăn cho «qua» cái khổ."},
	# cà chua, hành lá: thêm cùng nhà bên cạnh vẽ tay (CayTrong_GiaiDoan.aseprite có art 5 giai đoạn) – giá PLACEHOLDER
	&"ca_chua": {"name": "Cà chua", "unit": "ký", "base": 12000, "kind": KIND_PRODUCE, "vol": 0.3, "period": 5,
		"source": &"", "text": "Cà chua chín cây đỏ mọng, nấu canh chua hay xào trứng đều bắt cơm."},
	&"hanh_la": {"name": "Hành lá", "unit": "bó", "base": 5000, "kind": KIND_PRODUCE, "vol": 0.25, "period": 4,
		"source": &"", "text": "Hành lá xanh mướt – thiếu nó tô cháo, tô hủ tiếu mất ngon."},
	# --- hàng buôn (mua tận gốc, bán ở chợ)
	&"muoi": {"name": "Muối hột", "unit": "thúng", "base": 20000, "kind": KIND_TRADE, "vol": 0.18, "period": 9,
		"source": &"ruong_muoi", "text": "Muối hột trắng tinh, cào từ ruộng muối ven biển."},
	&"tom_dat": {"name": "Tôm đất", "unit": "ký", "base": 80000, "kind": KIND_TRADE, "vol": 0.3, "period": 5,
		"source": &"ao_tom", "text": "Tôm đất tươi rói, nhảy tanh tách trong rổ."},
	&"ca_ro": {"name": "Cá rô đồng", "unit": "ký", "base": 50000, "kind": KIND_TRADE, "vol": 0.25, "period": 7,
		"source": &"ao_tom", "text": "Cá rô đồng nuôi kèm ao tôm, kho tộ ăn cơm hết nồi."},
	# --- cá tự câu (bờ kênh) – không mua gốc được, đem bán ở xe thu mua nông sản (PLACEHOLDER cân bằng)
	&"ca_loc": {"name": "Cá lóc đồng", "unit": "con", "base": 9000, "kind": KIND_TRADE, "vol": 0.25, "period": 6,
		"source": &"", "text": "Cá lóc đồng tự tay câu ở bờ kênh – nướng trui, kho tộ đều bắt cơm."},
	# --- hạt giống (chỉ chợ bán; bán lại được 40%)
	&"hat_rau_muong": {"name": "Hạt rau muống", "unit": "gói", "base": 3000, "kind": KIND_SEED, "vol": 0.0, "period": 1,
		"source": &"", "crop": &"rau_muong", "text": "Gieo một luống. 3 ngày ra rau, cắt xong 2 ngày mọc lại."},
	&"hat_cai_ngot": {"name": "Hạt cải ngọt", "unit": "gói", "base": 3000, "kind": KIND_SEED, "vol": 0.0, "period": 1,
		"source": &"", "crop": &"cai_ngot", "text": "Gieo một luống. 4 ngày ăn được, nhổ cả gốc."},
	&"hat_dua_leo": {"name": "Hạt dưa leo", "unit": "gói", "base": 5000, "kind": KIND_SEED, "vol": 0.0, "period": 1,
		"source": &"", "crop": &"dua_leo", "text": "Gieo một luống. 6 ngày ra trái, hái xong 3 ngày có lứa mới."},
	&"hat_ot": {"name": "Hạt ớt hiểm", "unit": "gói", "base": 6000, "kind": KIND_SEED, "vol": 0.0, "period": 1,
		"source": &"", "crop": &"ot", "text": "Gieo một luống. 7 ngày ra trái, hái xong 3 ngày chín lứa mới."},
	&"hat_bi_do": {"name": "Hạt bí đỏ", "unit": "gói", "base": 8000, "kind": KIND_SEED, "vol": 0.0, "period": 1,
		"source": &"", "crop": &"bi_do", "text": "Gieo một luống. 9 ngày ra bí, hái một lần."},
	&"hat_kho_qua": {"name": "Hạt khổ qua", "unit": "gói", "base": 6000, "kind": KIND_SEED, "vol": 0.0, "period": 1,
		"source": &"", "crop": &"kho_qua", "text": "Gieo một luống. 7 ngày ra trái, hái xong 3 ngày có lứa mới."},
	&"hat_ca_chua": {"name": "Hạt cà chua", "unit": "gói", "base": 5000, "kind": KIND_SEED, "vol": 0.0, "period": 1,
		"source": &"", "crop": &"ca_chua", "text": "Gieo một luống. 6 ngày ra trái, hái xong 3 ngày chín lứa mới."},
	&"hat_hanh_la": {"name": "Hạt hành lá", "unit": "gói", "base": 2000, "kind": KIND_SEED, "vol": 0.0, "period": 1,
		"source": &"", "crop": &"hanh_la", "text": "Gieo một luống. 4 ngày cắt được, cắt xong 2 ngày mọc lại."},
}
## Thứ tự hiện trong bảng giá / sạp chợ.
const ORDER: Array[StringName] = [&"rau_muong", &"cai_ngot", &"dua_leo", &"ot", &"ca_chua", &"hanh_la", &"bi_do", &"kho_qua",
	&"muoi", &"tom_dat", &"ca_ro", &"ca_loc", &"hat_rau_muong", &"hat_cai_ngot", &"hat_dua_leo", &"hat_ot", &"hat_ca_chua", &"hat_hanh_la",
	&"hat_bi_do", &"hat_kho_qua"]

## Cây trồng: id → {name, seed, produce, days (ngày tưới để chín lần đầu), regrow (ngày chín lại sau khi hái, 0 = nhổ
## cả gốc), yield [min, max] (đơn vị hàng mỗi lần hái)}.
const CROPS: Dictionary = {
	&"rau_muong": {"name": "Rau muống", "seed": &"hat_rau_muong", "produce": &"rau_muong", "days": 3, "regrow": 2, "yield": [2, 3]},
	&"cai_ngot": {"name": "Cải ngọt", "seed": &"hat_cai_ngot", "produce": &"cai_ngot", "days": 4, "regrow": 0, "yield": [2, 3]},
	&"dua_leo": {"name": "Dưa leo", "seed": &"hat_dua_leo", "produce": &"dua_leo", "days": 6, "regrow": 3, "yield": [2, 4]},
	&"ot": {"name": "Ớt hiểm", "seed": &"hat_ot", "produce": &"ot", "days": 7, "regrow": 3, "yield": [2, 3]},
	&"bi_do": {"name": "Bí đỏ", "seed": &"hat_bi_do", "produce": &"bi_do", "days": 9, "regrow": 0, "yield": [1, 2]},
	&"kho_qua": {"name": "Khổ qua", "seed": &"hat_kho_qua", "produce": &"kho_qua", "days": 7, "regrow": 3, "yield": [2, 3]},
	&"ca_chua": {"name": "Cà chua", "seed": &"hat_ca_chua", "produce": &"ca_chua", "days": 6, "regrow": 3, "yield": [2, 3]},
	&"hanh_la": {"name": "Hành lá", "seed": &"hat_hanh_la", "produce": &"hanh_la", "days": 4, "regrow": 2, "yield": [2, 3]},
}
const CROP_ORDER: Array[StringName] = [&"rau_muong", &"cai_ngot", &"dua_leo", &"ot", &"ca_chua", &"hanh_la", &"bi_do", &"kho_qua"]

const MARKET_MARKUP: float = 1.2     # chợ bán cho mình đắt hơn giá chợ mua của mình 20%
const SOURCE_FACTOR: float = 0.75    # giá tận gốc ≈ 75% giá chợ trung bình
const SOURCE_VOL: float = 0.08
const SEED_RESELL: float = 0.4
const ROUND_TO: int = 500
## Xác suất trời mưa qua đêm (mưa thì luống đã gieo tự được tưới).
const RAIN_CHANCE: float = 0.2


static func has(id: StringName) -> bool:
	return GOODS.has(id)


static func info(id: StringName) -> Dictionary:
	return GOODS.get(id, {})


static func display_name(id: StringName) -> String:
	return String(info(id).get("name", String(id)))


static func unit(id: StringName) -> String:
	return String(info(id).get("unit", ""))


static func kind(id: StringName) -> StringName:
	return StringName(info(id).get("kind", &""))


static func is_seed(id: StringName) -> bool:
	return kind(id) == KIND_SEED


static func icon_path(id: StringName) -> String:
	return "res://game/art/goods/%s.png" % String(id)


static func crop(id: StringName) -> Dictionary:
	return CROPS.get(id, {})


## Cây mọc từ gói hạt id (&"" nếu không phải hạt).
static func crop_of_seed(seed_id: StringName) -> StringName:
	return StringName(info(seed_id).get("crop", &""))


# =================================================================== giá theo ngày

## Nhiễu tất định −1..1 theo (khóa, ngày, muối).
static func noise(key: String, day: int, salt: int = 0) -> float:
	var h: int = hash("%s|%d|%d" % [key, day, salt])
	return float(posmod(h, 2001)) / 1000.0 - 1.0


static func _round(v: float) -> int:
	return maxi(ROUND_TO, int(roundf(v / float(ROUND_TO))) * ROUND_TO)


## Hệ số giá chợ ngày day (≈ 1 ± vol): sóng chu kỳ `period` ngày (lệch pha theo mặt hàng) + nhiễu từng ngày.
static func market_factor(id: StringName, day: int) -> float:
	var g: Dictionary = info(id)
	var vol: float = float(g.get("vol", 0.0))
	if vol <= 0.0:
		return 1.0
	var period: float = maxf(2.0, float(g.get("period", 5)))
	var phase: float = (noise(String(id), 0, 7) + 1.0) * PI
	var wave: float = sin(float(day) * TAU / period + phase)
	return clampf(1.0 + vol * (0.65 * wave + 0.35 * noise(String(id), day, 1)), 0.5, 1.6)


## Chợ mua của mình (đ/đơn vị). bonus: may mắn hôm nay (+0,05 = +5%). Hạt giống: 40% giá gốc.
static func market_sell(id: StringName, day: int, bonus: float = 0.0) -> int:
	var g: Dictionary = info(id)
	if g.is_empty():
		return 0
	if StringName(g["kind"]) == KIND_SEED:
		return _round(float(g["base"]) * SEED_RESELL)
	return _round(float(g["base"]) * market_factor(id, day) * (1.0 + bonus))


## Chợ bán cho mình (đ/đơn vị). Hạt giống giá cố định.
static func market_buy(id: StringName, day: int) -> int:
	var g: Dictionary = info(id)
	if g.is_empty():
		return 0
	if StringName(g["kind"]) == KIND_SEED:
		return int(g["base"])
	return _round(float(g["base"]) * market_factor(id, day) * MARKET_MARKUP)


## Giá mua tận gốc (ruộng muối, ao tôm, ruộng rau) – dao động ít. 0 nếu mặt hàng không mua gốc được.
static func source_price(id: StringName, day: int) -> int:
	var g: Dictionary = info(id)
	if g.is_empty() or StringName(g.get("source", &"")) == &"":
		return 0
	var f: float = 1.0 + SOURCE_VOL * noise(String(id), day, 3)
	return _round(float(g["base"]) * SOURCE_FACTOR * f)


## Xu hướng giá chợ so với hôm qua: 1 lên, −1 xuống, 0 đứng (lệch < 3%).
static func trend(id: StringName, day: int) -> int:
	var a: float = market_factor(id, day - 1)
	var b: float = market_factor(id, day)
	if b > a * 1.03:
		return 1
	if b < a * 0.97:
		return -1
	return 0


static func trend_mark(id: StringName, day: int) -> String:
	return ["▼", "–", "▲"][trend(id, day) + 1]


## Mặt hàng mua gốc ở điểm source (ruong_muoi, ao_tom, ruong_rau).
static func sold_at(source: StringName) -> Array[StringName]:
	var out: Array[StringName] = []
	for id in ORDER:
		if StringName(info(id).get("source", &"")) == source:
			out.append(id)
	return out


## Đêm trước ngày day có mưa không (tất định).
static func rains_on(day: int) -> bool:
	return (noise("rain", day, 5) + 1.0) * 0.5 < RAIN_CHANCE
