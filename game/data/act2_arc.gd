extends RefCounted

## ACT 2 – MẠCH LIÊN TỈNH (owner duyệt 2026-12-14). Dữ liệu thuần, game/story/act2_board.gd đọc:
##  • RIVALS: mỗi đối thủ Liên tỉnh (id trong game/data/opponents.gd) → biệt danh, lời giới thiệu cắt cảnh
##    (game/ui/rival_intro.gd), điểm mạnh, "đề bài" chuẩn bị (✓/□ trên bảng mục tiêu) và mảnh manh mối khi thắng.
##  • CLUES: mảnh manh mối gà chín cựa (thắng vòng 1–4 mỗi vòng một mảnh); vô địch → CLUE_FINALE ghép đủ, mở câu hỏi Act 3.
## Lời thoại ở đây là BẢN NHÁP ngắn – tác giả đang nghiên cứu cốt truyện, sửa thẳng chuỗi ở file này là được.
##
## Đề bài (prep) – mỗi mục {"type", ..., "text"}:
##   level      {"n"}            gà đang chọn đạt Lv n
##   gear       {"slot"}         gắn đồ ở ô slot (head/armor/wing/spur/comb)
##   mutation   {"n"}            gà đang chọn có ít nhất n đột biến
##   practice   {"tag", "n"}     đánh trúng n đòn loại tag ở sân tập (tính từ khi vòng này bắt đầu)
##                               tag: heavy (đòn nặng), low (đòn thấp), air (đòn trên không), special (chiêu đặc biệt),
##                               any (đòn bất kỳ)
##   spar       {"n"}            đá giao hữu n keo (tính từ khi vòng này bắt đầu)

const RIVALS: Dictionary = {
	"lt_hai_ben_tre": {
		"title": "Gà nòi dao chân xứ dừa",
		"lines": [
			["Ông bầu Sáu Lộc", "Vòng một: Hai Bến Tre! Con Thanh Long của ổng mang dao chân – đá trúng một đòn nặng là xiểng niểng."],
			["Hai Bến Tre", "Gà làng mới lên hả? Tui hổng ăn hiếp con nít đâu… mà con Thanh Long thì hổng biết nhường."],
		],
		"strengths": ["Dao chân: đòn nặng rất đau", "Đá đều tay, ép sát"],
		"prep": [
			{"type": "level", "n": 6, "text": "Gà đạt Lv6"},
			{"type": "gear", "slot": "head", "text": "Gắn đồ bảo vệ đầu (mũ/mão) – đỡ dao chân"},
			{"type": "practice", "tag": "heavy", "n": 5, "text": "Tập đòn nặng ở sân tập"},
		],
		"clue": "photo",
	},
	"lt_ba_ca_mau": {
		"title": "Gà Đông Tảo lì đòn Đất Mũi",
		"lines": [
			["Ông bầu Sáu Lộc", "Vòng hai: Ba Cà Mau, dân Đất Mũi! Con Đất Mũi đỡ lì nhứt sới – đánh hoài hổng thủng."],
			["Ba Cà Mau", "Gà tui hổng vội. Đứng đó chờ gà cậu mệt thì thôi."],
		],
		"strengths": ["Đỡ lì, thủ chắc", "Thân nặng, ít bị đẩy lùi"],
		"prep": [
			{"type": "level", "n": 7, "text": "Gà đạt Lv7"},
			{"type": "practice", "tag": "special", "n": 5, "text": "Tập chiêu đặc biệt ở sân tập (phá thế đỡ lì)"},
			{"type": "gear", "slot": "armor", "text": "Gắn giáp – trận dài, phải bền"},
		],
		"clue": "letter",
	},
	"lt_nam_chau_doc": {
		"title": "Gà quạt lông vùng Bảy Núi",
		"lines": [
			["Ông bầu Sáu Lộc", "Vòng ba: Năm Châu Đốc từ vùng Bảy Núi! Con Thất Sơn nhảy như chim, quạt cánh từ trên xuống."],
			["Năm Châu Đốc", "Ở núi gà phải nhảy mới sống. Gà đồng bằng ngó lên trời coi chừng chóng mặt nghen."],
		],
		"strengths": ["Hay nhảy vào đánh từ trên", "Quạt lông, cánh gió"],
		"prep": [
			{"type": "level", "n": 8, "text": "Gà đạt Lv8"},
			{"type": "mutation", "n": 1, "text": "Đột biến lần đầu"},
			{"type": "practice", "tag": "air", "n": 5, "text": "Tập đòn trên không ở sân tập (đánh chặn)"},
		],
		"clue": "spur",
	},
	"lt_sau_vinh_long": {
		"title": "Hắc Hổ – bán kết",
		"lines": [
			["Ông bầu Sáu Lộc", "BÁN KẾT! Sáu Vĩnh Long với con Hắc Hổ – hung nhứt giải, vô là dồn, hổng cho thở."],
			["Sáu Vĩnh Long", "Tới đây là giỏi rồi nhỏ. Mà giỏi tới đâu cũng dừng ở Hắc Hổ thôi."],
		],
		"strengths": ["Hung hăng, dồn liên tục", "Đòn thấp quét chân"],
		"prep": [
			{"type": "level", "n": 9, "text": "Gà đạt Lv9"},
			{"type": "practice", "tag": "low", "n": 6, "text": "Tập đòn thấp ở sân tập (quen tầm thấp)"},
			{"type": "spar", "n": 1, "text": "Đá giao hữu một keo cho quen nhịp dồn"},
		],
		"clue": "fisher",
	},
	"lt_tam_can_tho": {
		"title": "Rồng Lửa – nhà vô địch cũ",
		"lines": [
			["Ông bầu Sáu Lộc", "CHUNG KẾT! Tám Cần Thơ – ba năm vô địch Liên tỉnh! Con Rồng Lửa: dao chân, nhanh, khôn, hổng chừa sơ hở."],
			["Tám Cần Thơ", "Ông nội em hồi xưa cũng đứng chỗ em đứng đó. Coi thử cháu có giống ông hông."],
		],
		"strengths": ["Toàn diện: nhanh, khôn, đánh đau", "Dao chân + mão cắt gọn"],
		"prep": [
			{"type": "level", "n": 10, "text": "Gà đạt Lv10"},
			{"type": "mutation", "n": 2, "text": "Hai lần đột biến"},
			{"type": "practice", "tag": "special", "n": 8, "text": "Tập chiêu đặc biệt ở sân tập"},
		],
		"clue": "",
	},
}

## Mảnh manh mối gà chín cựa – thứ tự = thứ tự nhận (thắng vòng 1 → 4).
const CLUE_ORDER: Array = ["photo", "letter", "spur", "fisher"]
const CLUES: Dictionary = {
	"photo": {
		"name": "Tấm hình cũ của ông",
		"lines": [
			["Ông bầu Sáu Lộc", "Khoan về đã em! Trên vách sới có tấm hình này treo mấy chục năm – nhìn kỹ coi phải ông nội em hông?"],
			["", "Tấm hình ố vàng: ông nội hồi trẻ ôm con gà Ô Tía. Chân con gà… cựa mọc dày hơn gà thường."],
		],
		"note": "Ông nội hồi trẻ ôm con Ô Tía ở sới Liên tỉnh. Chân con gà có nhiều cựa lạ.",
	},
	"letter": {
		"name": "Lá thư viết dở",
		"lines": [
			["Mẹ", "Con ơi, dọn tủ thờ mẹ thấy lá thư ông nội viết dở, chưa kịp gửi. Con đọc đi."],
			["", "«…gà chín cựa không phải chuyện kể cho con nít. Tôi thấy rồi, bằng con mắt mình, năm đó ở…» – chữ nhòe hết."],
		],
		"note": "Ông viết: «gà chín cựa không phải chuyện kể… Tôi thấy rồi, năm đó ở…» – phần sau nhòe mất.",
	},
	"spur": {
		"name": "Chiếc cựa trong rương",
		"lines": [
			["Ba", "Rương đồ của ông nội đó. Ba giữ hoài mà chưa mở. Giờ con lớn rồi, con mở đi."],
			["", "Trong rương, gói kỹ trong khăn rằn: một chiếc cựa gà to bất thường, cứng như sừng, khắc một dấu lạ."],
		],
		"note": "Một chiếc cựa to bất thường, cứng như sừng, có khắc dấu – ông gói kỹ trong khăn rằn.",
	},
	"fisher": {
		"name": "Lời kể của ông câu cá",
		"lines": [
			["Ông câu cá", "Bây là cháu ông Ô Tía hả? Hồi đó ông nội bây có đi một chuyến ra Bắc, về rồi hổng đá gà nữa."],
			["Ông câu cá", "Ổng nói với tui đúng một câu: «Con gà đó có thiệt. Mà tui chưa đủ sức giữ nó.»"],
		],
		"note": "Ông nội từng đi ra Bắc, về thì bỏ đá gà: «Con gà đó có thiệt. Mà tui chưa đủ sức giữ nó.»",
	},
}

## Vô địch Liên tỉnh: ghép đủ mảnh → câu hỏi mở cho Act 3 (chạy trước giấc mơ ông nội).
const CLUE_FINALE: Array = [
	["", "Đêm đó %s bày hết lên chiếu: tấm hình, lá thư, chiếc cựa, lời ông câu cá."],
	["", "Đếm cựa trên chân con Ô Tía trong hình… và dấu khắc trên chiếc cựa trong rương – giống y nhau."],
	["", "Ông nội đã thấy gà chín cựa. Ông đã đi ra Bắc tìm nó. Vậy sao ông quay về, và bỏ đá gà luôn?"],
]
