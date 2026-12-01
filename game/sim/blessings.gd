extends RefCounted

## PHƯỚC LỘC TRONG NGÀY (chùa Khmer, miếu Ông Trường Con – mở rộng đời sống v6):
##  - Thắp hương ở chùa: "có phước" cả ngày → chợ mua hàng của mình +INCENSE_BONUS giá, vé số dễ trúng hơn chút.
##  - Xin xăm: một quẻ có số (1..FORTUNE_COUNT) + bậc (0 hạ · 1 trung · 2 thượng): thượng +FORTUNE_BONUS giá bán,
##    hạ thì không cộng (chỉ lời nhắc cẩn thận) – may mắn chỉ có lợi, không phạt.
##  - Cúng miếu Ông Trường Con: mọi con gà +SHRINE_CONDITION Thể trạng ngay, và gà sẽ đá trận kế "được Ông phù hộ"
##    (+SHRINE_ATK ATK, một trận – main.run_match tiêu cờ sau trận). Mỗi việc một lần/ngày.
## Lưu chung save GameState (mục [blessing]) qua to_dict()/from_dict(). PLACEHOLDER: mọi con số.
## Dùng: const Blessings := preload("res://game/sim/blessings.gd")

const INCENSE_BONUS: float = 0.05
const FORTUNE_BONUS: float = 0.05
const LOTTERY_LUCK: float = 0.03       # cộng thêm vào tỉ lệ trúng giải khuyến khích khi có phước
const SHRINE_CONDITION: float = 10.0
const SHRINE_ATK: float = 0.05
const FORTUNE_COUNT: int = 24      # = Fortunes.count() (game/data/fortunes.gd)

static var incense_day: int = 0
static var fortune_day: int = 0
static var fortune_number: int = 0
static var fortune_tier: int = 1
static var shrine_day: int = 0
## Trận kế được Ông phù hộ (+ATK) – còn hiệu lực tới khi đá xong một trận.
static var shrine_buff: bool = false


static func reset() -> void:
	incense_day = 0
	fortune_day = 0
	fortune_number = 0
	fortune_tier = 1
	shrine_day = 0
	shrine_buff = false


static func incense_today() -> bool:
	return incense_day == GameState.day


static func fortune_today() -> bool:
	return fortune_day == GameState.day


static func shrine_today() -> bool:
	return shrine_day == GameState.day


static func light_incense() -> void:
	incense_day = GameState.day


static func set_fortune(number: int, tier: int) -> void:
	fortune_day = GameState.day
	fortune_number = number
	fortune_tier = clampi(tier, 0, 2)


## Cúng miếu: gà nào cũng +Thể trạng, cờ phù hộ trận kế. Trả số con được cộng.
static func pray_shrine() -> int:
	shrine_day = GameState.day
	shrine_buff = true
	var n: int = 0
	if GameState.stage >= GameState.Stage.TUTORIAL:
		for c in GameState.chickens:
			c["condition"] = minf(float(c["condition"]) + SHRINE_CONDITION, GameState.CONDITION_MAX)
			n += 1
	return n


## Cộng % giá bán ở chợ hôm nay (0 nếu không có phước).
static func sell_bonus() -> float:
	var b: float = 0.0
	if incense_today():
		b += INCENSE_BONUS
	if fortune_today() and fortune_tier >= 2:
		b += FORTUNE_BONUS
	return b


## May mắn cho vé số (cộng vào tỉ lệ trúng).
static func lottery_luck() -> float:
	return LOTTERY_LUCK if incense_today() or (fortune_today() and fortune_tier >= 2) else 0.0


static func consume_fight_buff() -> bool:
	var had: bool = shrine_buff
	shrine_buff = false
	return had


## Dòng trạng thái ngắn ("" nếu không có gì).
static func status_text() -> String:
	var parts: PackedStringArray = []
	if incense_today():
		parts.append("có phước (+%d%% giá bán)" % int(round(INCENSE_BONUS * 100.0)))
	if fortune_today():
		parts.append("xăm số %d (%s)" % [fortune_number, ["quẻ hạ", "quẻ trung", "quẻ thượng"][fortune_tier]])
	if shrine_buff:
		parts.append("gà được Ông phù hộ trận tới")
	return ", ".join(parts)


static func to_dict() -> Dictionary:
	return {"incense_day": incense_day, "fortune_day": fortune_day, "fortune_number": fortune_number,
		"fortune_tier": fortune_tier, "shrine_day": shrine_day, "shrine_buff": shrine_buff}


static func from_dict(d: Dictionary) -> void:
	reset()
	incense_day = int(d.get("incense_day", 0))
	fortune_day = int(d.get("fortune_day", 0))
	fortune_number = int(d.get("fortune_number", 0))
	fortune_tier = clampi(int(d.get("fortune_tier", 1)), 0, 2)
	shrine_day = int(d.get("shrine_day", 0))
	shrine_buff = bool(d.get("shrine_buff", false))
