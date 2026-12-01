extends RefCounted

## THẺ XĂM CHÙA KHMER (mở rộng v6): số thẻ 1..STICKS.size(), mỗi thẻ hai câu lục bát + lời bàn ngắn + bậc quẻ
## (0 hạ · 1 trung · 2 thượng – Blessings.set_fortune). Quẻ thượng: chợ mua hàng giá hơn chút + vé số dễ trúng;
## trung/hạ chỉ là lời nhắc (không phạt). PLACEHOLDER lời quẻ – chủ dự án duyệt lại.
## Dùng: const Fortunes := preload("res://game/data/fortunes.gd")

const TIER_NAMES: PackedStringArray = ["Quẻ hạ", "Quẻ trung", "Quẻ thượng"]

const STICKS: Array[Dictionary] = [
	{"tier": 2, "poem": "Nước lớn ghe về đầy khoang,\nSiêng tay gieo hạt, lúa vàng trổ bông.", "advice": "Làm ăn thuận, đi buôn có lời."},
	{"tier": 1, "poem": "Gió chướng thổi ngược con đò,\nChèo chậm mà chắc, khỏi lo giữa dòng.", "advice": "Việc gì cũng từ từ, chắc ăn hơn lẹ."},
	{"tier": 2, "poem": "Gà nhà gáy sớm đầu hiên,\nRa sân một trận, tiếng hay đồn dài.", "advice": "Gà đang sung, ra sới cứ bình tĩnh mà đá."},
	{"tier": 0, "poem": "Trời giăng mây xám đầu non,\nViệc to để bữa khác còn kịp thôi.", "advice": "Hôm nay chớ vội, giữ sức cho gà."},
	{"tier": 1, "poem": "Muối mặn từ nắng mà ra,\nMồ hôi đổ xuống mới thành hột trong.", "advice": "Có công thì có của, đừng ngại cực."},
	{"tier": 2, "poem": "Ruộng rau xanh mướt bờ kinh,\nTay siêng hái sớm, chợ mình bán nhanh.", "advice": "Vườn tược tốt, đem rau ra chợ bán liền."},
	{"tier": 0, "poem": "Nóng lòng thì dễ hỏng ăn,\nGà hăng quá trớn ăn đòn phản công.", "advice": "Đá thì giữ thủ, chớ ham đánh liều."},
	{"tier": 1, "poem": "Tiền vô cửa trước đường hoàng,\nRa cửa sau lẹ, nhớ càng giữ tay.", "advice": "Mua sắm vừa phải thôi nghen."},
	{"tier": 2, "poem": "Ao tôm sóng gợn lăn tăn,\nLưới quăng một mẻ, tôm càng đầy ghe.", "advice": "Ghé ao tôm, ruộng muối mua hàng gốc, có lời."},
	{"tier": 1, "poem": "Bạn hiền như nước giếng trong,\nCó qua có lại mới mong bền lâu.", "advice": "Ghé thăm hàng xóm, giúp người thì người giúp mình."},
	{"tier": 2, "poem": "Hoa sen nở giữa đầm lầy,\nLòng ngay thì gặp người ngay giúp mình.", "advice": "Có quý nhân phù trợ – người lớn tuổi trong xóm chỉ đường."},
	{"tier": 0, "poem": "Nước ròng bỏ lại bãi trơn,\nBước đi cho vững, chớ hờn chớ than.", "advice": "Gặp chuyện trắc trở thì bình tĩnh, mai tính tiếp."},
	{"tier": 1, "poem": "Nước lớn rồi lại nước ròng,\nThua keo này, chớ nản lòng keo sau.", "advice": "Thua thì luyện thêm, tuần sau đăng ký lại."},
	{"tier": 2, "poem": "Trăng rằm soi sáng mái đình,\nCửa nhà êm ấm, thân tình yên vui.", "advice": "Gia đạo bình an, về nhà ăn cơm với Mẹ, Ba."},
	{"tier": 1, "poem": "Chữ thầy như hạt giống gieo,\nHôm nay chưa thấy, mai theo lớn dần.", "advice": "Rảnh thì ghé lớp, chữ nghĩa hổng phụ người siêng."},
	{"tier": 0, "poem": "Gió to sóng dữ ngoài sông,\nỞ nhà vá lưới, đợi trông trời hiền.", "advice": "Việc xa để bữa khác, hôm nay lo chuyện trong nhà."},
	{"tier": 1, "poem": "Khổ qua đắng miệng ngọt lòng,\nRáng qua ngày khó, thong dong mai này.", "advice": "Cực trước sướng sau, ráng thêm chút nữa."},
	{"tier": 1, "poem": "Bí đỏ nằm đợi trên giàn,\nChờ đủ ngày tháng, trái càng thêm to.", "advice": "Đừng nóng ruột, cái gì tới sẽ tới."},
	{"tier": 2, "poem": "Cựa gà sắc bén như gươm,\nMà lòng người nuôi phải thương mới bền.", "advice": "Cho gà ăn đúng bữa, gà thương chủ, đá hăng."},
	{"tier": 0, "poem": "Đèn khuya leo lét bên thềm,\nThức khuya hao sức, ngủ thêm cho bền.", "advice": "Tối nay về ngủ sớm, mai làm tiếp."},
	{"tier": 2, "poem": "Chim trời về tổ đầy đàn,\nLộc trời rải xuống ngập tràn vườn ai.", "advice": "Hôm nay có lộc, ra chợ bán hàng được giá."},
	{"tier": 1, "poem": "Chợ đông người bán kẻ mua,\nGiá lên giá xuống, chớ thua chớ buồn.", "advice": "Canh bữa giá lên rồi hẵng bán."},
	{"tier": 0, "poem": "Con cá lội ngược dòng kinh,\nGắng sức quá mức thì mình mệt nhoài.", "advice": "Làm vừa sức thôi, gà cũng cần nghỉ."},
	{"tier": 2, "poem": "Mây tan trời lại sáng trưng,\nChuyện vui sắp tới, tưng bừng cửa nhà.", "advice": "Tin vui sắp tới, cứ vui vẻ mà làm."},
]


static func count() -> int:
	return STICKS.size()


## Thẻ số n (1..count()).
static func stick(n: int) -> Dictionary:
	return STICKS[clampi(n, 1, STICKS.size()) - 1]


static func tier_name(tier: int) -> String:
	return TIER_NAMES[clampi(tier, 0, 2)]


## Chữ trên lá xăm: bậc quẻ, thơ, lời bàn.
static func slip_text(n: int) -> String:
	var s: Dictionary = stick(n)
	return "%s\n\n%s\n\n%s" % [tier_name(int(s["tier"])), String(s["poem"]), String(s["advice"])]
