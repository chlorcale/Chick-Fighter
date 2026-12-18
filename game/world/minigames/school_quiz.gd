extends RefCounted

## Trường làng Bình Kê: cô Hạnh đố 3 câu kiến thức phổ thông (chọn ngẫu nhiên trong bộ câu hỏi) bằng DialogBox.choose.
## Đáp án đúng luôn là phương án đầu tiên trong QUESTIONS; thứ tự hiển thị được xáo.
## current_answer: chỉ số đáp án đúng của câu đang hỏi (test đọc để trả lời).

const TEACHER: String = "Cô Hạnh"
const COUNT: int = 3
## Kiến thức phổ thông thật (cấp 2 – cấp 3), câu ngắn: câu hỏi ≤ ~80 ký tự, đáp án ≤ ~18 ký tự để vừa bảng/thẻ.
const QUESTIONS: Array[Dictionary] = [
	{"q": "Một giờ có bao nhiêu giây?",
		"a": ["3.600 giây", "60 giây", "600 giây", "36.000 giây"],
		"why": "1 giờ = 60 phút, 1 phút = 60 giây → 60 × 60 = 3.600 giây."},
	{"q": "Hành tinh nào ở gần Mặt Trời nhất?",
		"a": ["Sao Thủy", "Sao Kim", "Trái Đất", "Sao Hỏa"],
		"why": "Thứ tự từ Mặt Trời ra: Thủy, Kim, Trái Đất, Hỏa…"},
	{"q": "Ở áp suất bình thường, nước đóng băng ở bao nhiêu độ C?",
		"a": ["0 độ C", "10 độ C", "-10 độ C", "4 độ C"],
		"why": "Nước đóng băng ở 0 độ C và sôi ở 100 độ C."},
	{"q": "25% của 200.000đ là bao nhiêu?",
		"a": ["50.000đ", "25.000đ", "75.000đ", "20.000đ"],
		"why": "25% là một phần tư: 200.000 : 4 = 50.000đ."},
	{"q": "Một ki-lô-gam (1 kg) bằng bao nhiêu gam?",
		"a": ["1.000 gam", "100 gam", "10 gam", "10.000 gam"],
		"why": "1 kg = 1.000 g. Ra chợ cân cá là phải nhớ!"},
	{"q": "Mua 3 ký cá tra, mỗi ký 40.000đ. Hết bao nhiêu tiền?",
		"a": ["120.000đ", "100.000đ", "140.000đ", "43.000đ"],
		"why": "40.000 × 3 = 120.000đ."},
	{"q": "Con nào dưới đây là động vật có vú (thú)?",
		"a": ["Con dơi", "Con gà", "Con cá lóc", "Con rắn"],
		"why": "Dơi biết bay nhưng đẻ con và nuôi con bằng sữa nên là thú."},
	{"q": "Hình vuông cạnh 5 m thì chu vi là bao nhiêu?",
		"a": ["20 m", "25 m", "10 m", "15 m"],
		"why": "Chu vi hình vuông = cạnh × 4 = 5 × 4 = 20 m."},
	{"q": "Trái Đất quay quanh Mặt Trời một vòng mất khoảng bao lâu?",
		"a": ["365 ngày", "30 ngày", "24 giờ", "10 năm"],
		"why": "Khoảng 365 ngày (một năm). Còn tự quay quanh trục thì mất 24 giờ."},
	{"q": "Cầu vồng thường được kể là có mấy màu?",
		"a": ["7 màu", "5 màu", "3 màu", "9 màu"],
		"why": "Đỏ, cam, vàng, lục, lam, chàm, tím – ánh nắng tách màu qua giọt mưa."},
	{"q": "Bị bỏng nhẹ (phỏng nước sôi), nên làm gì trước tiên?",
		"a": ["Xả nước mát", "Bôi kem đánh răng", "Bôi nước mắm", "Thoa dầu ăn"],
		"why": "Xả nước mát sạch 15–20 phút. Đừng bôi kem đánh răng hay nước mắm nghen!"},
	{"q": "Số nguyên tố nhỏ nhất là số nào?",
		"a": ["2", "1", "0", "3"],
		"why": "2 chỉ chia hết cho 1 và chính nó; 1 không phải số nguyên tố."},
	{"q": "Lá cây có màu xanh là nhờ chất gì?",
		"a": ["Diệp lục", "Tinh bột", "Muối khoáng", "Nước"],
		"why": "Diệp lục hấp thụ ánh sáng để cây quang hợp, nên lá có màu xanh."},
	{"q": "Sông Cửu Long – “chín con rồng” – đổ ra biển bằng mấy cửa?",
		"a": ["Chín cửa", "Năm cửa", "Bảy cửa", "Mười hai cửa"],
		"why": "Chín cửa sông nên kêu là Cửu Long (nay vài cửa đã bồi lấp)."},
]
const PRAISE: Array[String] = ["Giỏi quá! Đúng rồi con.", "Chính xác! Cô cho con một điểm mười.", "Đúng rồi, nhớ bài kỹ ghê ha!"]

var current_answer: int = -1


## Bộ COUNT câu cho trang lớp học (quiz_page.gd): [{q, answers (đã xáo), correct, why, header}].
static func build(rng: RandomNumberGenerator) -> Array:
	var order: Array = range(QUESTIONS.size())
	_shuffle(order, rng)
	var out: Array = []
	for n in range(COUNT):
		var question: Dictionary = QUESTIONS[order[n]]
		var answers: Array = (question["a"] as Array).duplicate()
		var correct: String = answers[0]
		_shuffle(answers, rng)
		out.append({"q": question["q"], "answers": answers, "correct": answers.find(correct), "why": question["why"],
			"header": "Câu %d/%d" % [n + 1, COUNT], "praise": PRAISE[n % PRAISE.size()]})
	return out


## Hỏi COUNT câu; trả về {"right": số câu đúng, "total": COUNT, "cancelled": false}.
func run(dialog: DialogBox, rng: RandomNumberGenerator) -> Dictionary:
	var order: Array = range(QUESTIONS.size())
	_shuffle(order, rng)
	var right: int = 0
	for n in range(COUNT):
		var question: Dictionary = QUESTIONS[order[n]]
		var answers: Array = (question["a"] as Array).duplicate()
		var correct: String = answers[0]
		_shuffle(answers, rng)
		current_answer = answers.find(correct)
		var pick: int = await dialog.choose(TEACHER, "Câu %d/%d: %s" % [n + 1, COUNT, question["q"]], answers)
		if pick == current_answer:
			right += 1
			await dialog.say([[TEACHER, "%s %s" % [PRAISE[n % PRAISE.size()], question["why"]]]])
		else:
			await dialog.say([[TEACHER, "Chưa đúng rồi con. Đáp án là: %s. %s" % [correct, question["why"]]]])
	current_answer = -1
	return {"right": right, "total": COUNT, "cancelled": false}


static func _shuffle(items: Array, rng: RandomNumberGenerator) -> void:
	for i in range(items.size() - 1, 0, -1):
		var j: int = rng.randi_range(0, i)
		var tmp: Variant = items[i]
		items[i] = items[j]
		items[j] = tmp
