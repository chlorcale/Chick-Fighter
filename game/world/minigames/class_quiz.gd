extends RefCounted

## Lớp học THPT Bình Kê (GDD 6: T2–T6 học 2 tiết sáng, +5 Technology/tiết; quiz đúng +2 Technology – GDD 7.1).
## Hai tiết, mỗi tiết một môn (Công nghệ / Sinh học luôn có một tiết), mỗi tiết PER_PERIOD câu hỏi bằng
## DialogBox.choose. Câu hỏi là kiến thức thật của các môn cấp 2 – cấp 3, ngắn gọn.
## Đáp án đúng luôn là phương án đầu trong QUESTIONS; thứ tự hiển thị được xáo.
## current_answer: chỉ số đáp án đúng của câu đang hỏi (test đọc để trả lời).

const TEACHER: String = "Thầy Khoa"
const PER_PERIOD: int = 2
const TECH_PER_RIGHT: int = 2
## Kiến thức thật các môn cấp 2 – cấp 3, câu ngắn (đáp án ≤ ~18 ký tự cho vừa thẻ trên bảng).
const SUBJECTS: Dictionary = {
	"Công nghệ": [
		{"q": "1 byte bằng bao nhiêu bit?", "a": ["8 bit", "2 bit", "10 bit", "16 bit"],
			"why": "1 byte = 8 bit – đơn vị nhỏ nhất để lưu một ký tự."},
		{"q": "Điện sinh hoạt trong nhà ở Việt Nam là bao nhiêu vôn?", "a": ["220 V", "110 V", "12 V", "380 V"],
			"why": "Lưới điện nhà mình là 220 V, tần số 50 Hz."},
		{"q": "Thiết bị nào tự ngắt điện khi chập mạch hay quá tải?", "a": ["Aptomat", "Ổ cắm", "Bóng đèn", "Công tắc"],
			"why": "Aptomat (cầu dao tự động) tự nhảy khi chập điện, giữ an toàn cho cả nhà."},
		{"q": "Trong máy tính, CPU làm nhiệm vụ gì?", "a": ["Xử lý, tính toán", "Lưu điện", "Phát âm thanh", "Hiện hình ảnh"],
			"why": "CPU là bộ xử lý trung tâm – “bộ não” của máy tính."},
		{"q": "Phân bón nào cung cấp chất đạm cho cây?", "a": ["Phân urê", "Phân lân", "Phân kali", "Vôi bột"],
			"why": "Urê giàu nitơ (đạm): cây xanh lá, lớn nhanh. Lân cho rễ, kali cho trái."},
		{"q": "Đèn và quạt trong nhà được mắc với nhau kiểu gì?", "a": ["Song song", "Nối tiếp", "Chéo nhau", "Không cần dây"],
			"why": "Mắc song song: món nào cũng đủ 220 V, tắt đèn thì quạt vẫn chạy."},
	],
	"Sinh học": [
		{"q": "Khi quang hợp, cây xanh hút khí gì từ không khí?", "a": ["Khí CO2", "Khí O2", "Khí N2", "Khí H2"],
			"why": "Cây lấy CO2 và nước, nhờ ánh sáng tạo chất bột rồi nhả ra O2."},
		{"q": "Bộ phận nào của tế bào chứa ADN, điều khiển tế bào?", "a": ["Nhân tế bào", "Màng tế bào", "Không bào", "Thành tế bào"],
			"why": "Nhân chứa vật chất di truyền (ADN), điều khiển mọi hoạt động sống của tế bào."},
		{"q": "Tế bào người bình thường có bao nhiêu nhiễm sắc thể?", "a": ["46 chiếc", "23 chiếc", "48 chiếc", "44 chiếc"],
			"why": "46 nhiễm sắc thể, xếp thành 23 cặp."},
		{"q": "Cơ quan nào bơm máu đi khắp cơ thể?", "a": ["Tim", "Phổi", "Gan", "Thận"],
			"why": "Tim co bóp bơm máu đi nuôi cơ thể; phổi lo trao đổi khí."},
		{"q": "Con gà thuộc lớp động vật nào?", "a": ["Lớp Chim", "Lớp Bò sát", "Lớp Thú", "Lớp Lưỡng cư"],
			"why": "Có lông vũ, mỏ sừng, đẻ trứng – gà thuộc lớp Chim."},
		{"q": "Theo hệ ABO, nhóm máu nào cho được mọi nhóm khác?", "a": ["Nhóm O", "Nhóm A", "Nhóm B", "Nhóm AB"],
			"why": "Nhóm O là “người cho phổ thông”; nhóm AB nhận được của mọi nhóm."},
	],
	"Toán": [
		{"q": "Tổng ba góc trong một tam giác bằng bao nhiêu độ?", "a": ["180 độ", "90 độ", "360 độ", "270 độ"],
			"why": "Tam giác nào cũng vậy: ba góc cộng lại đúng 180 độ."},
		{"q": "Tam giác vuông có hai cạnh góc vuông 3 và 4. Cạnh huyền dài bao nhiêu?", "a": ["5", "7", "6", "12"],
			"why": "Định lý Py-ta-go: 3×3 + 4×4 = 25 = 5×5."},
		{"q": "Căn bậc hai của 144 là bao nhiêu?", "a": ["12", "14", "72", "16"],
			"why": "12 × 12 = 144."},
		{"q": "Số pi xấp xỉ bằng bao nhiêu?", "a": ["3,14", "2,71", "1,41", "3,41"],
			"why": "Pi khoảng 3,14 – dùng để tính chu vi, diện tích hình tròn."},
		{"q": "Giải phương trình 2x + 6 = 0. x bằng mấy?", "a": ["x = -3", "x = 3", "x = 6", "x = -6"],
			"why": "2x = -6 nên x = -3."},
		{"q": "Diện tích hình tròn bán kính r tính sao?", "a": ["pi × r × r", "2 × pi × r", "r × r", "pi × r"],
			"why": "S = pi × r × r. Còn 2 × pi × r là chu vi."},
	],
	"Vật lý": [
		{"q": "Cường độ dòng điện đo bằng đơn vị gì?", "a": ["Ampe (A)", "Vôn (V)", "Oát (W)", "Ôm"],
			"why": "Ampe đo cường độ dòng điện; Vôn đo hiệu điện thế; Oát đo công suất."},
		{"q": "Ở áp suất bình thường, nước sôi ở bao nhiêu độ C?", "a": ["100 độ C", "80 độ C", "50 độ C", "120 độ C"],
			"why": "Nước sôi ở 100 độ C (lên núi cao thì sôi sớm hơn)."},
		{"q": "Âm thanh KHÔNG truyền được qua môi trường nào?", "a": ["Chân không", "Nước", "Không khí", "Thép"],
			"why": "Âm cần chất (rắn, lỏng, khí) để truyền; chân không thì im re."},
		{"q": "Ánh sáng Mặt Trời tới Trái Đất mất khoảng bao lâu?", "a": ["Khoảng 8 phút", "1 giây", "1 ngày", "1 năm"],
			"why": "Khoảng 8 phút 20 giây, dù ánh sáng đi 300.000 km mỗi giây."},
		{"q": "Nhìn từ bờ, đáy ao trông cạn hơn thật là do đâu?", "a": ["Khúc xạ ánh sáng", "Phản xạ ánh sáng", "Nước lạnh", "Gió thổi"],
			"why": "Ánh sáng bị bẻ gãy khi đi từ nước ra không khí – khúc xạ. Lội ao coi chừng sâu!"},
	],
	"Hóa học": [
		{"q": "Công thức hóa học của nước là gì?", "a": ["H2O", "CO2", "NaCl", "O2"],
			"why": "Hai nguyên tử hiđro và một nguyên tử oxi: H2O."},
		{"q": "Muối ăn có công thức hóa học là gì?", "a": ["NaCl", "KCl", "CaCO3", "H2SO4"],
			"why": "Natri clorua – NaCl. Muối hột ruộng muối nhà mình đó!"},
		{"q": "Dung dịch có pH nhỏ hơn 7 thì có tính gì?", "a": ["Tính axit", "Tính bazơ", "Trung tính", "Tính muối"],
			"why": "pH < 7: axit (chanh, giấm); pH = 7: trung tính; pH > 7: bazơ."},
		{"q": "Khí nào chiếm nhiều nhất trong không khí?", "a": ["Nitơ", "Oxi", "CO2", "Hiđro"],
			"why": "Nitơ khoảng 78%, oxi khoảng 21%."},
		{"q": "Kim loại nào ở thể lỏng ở nhiệt độ thường?", "a": ["Thủy ngân", "Sắt", "Nhôm", "Đồng"],
			"why": "Thủy ngân lỏng ở nhiệt độ phòng – có trong nhiệt kế cũ, rất độc."},
	],
	"Lịch sử": [
		{"q": "Chiến thắng Điện Biên Phủ diễn ra năm nào?", "a": ["1954", "1945", "1975", "1930"],
			"why": "Ngày 7/5/1954 – “lừng lẫy năm châu, chấn động địa cầu”."},
		{"q": "Bác Hồ đọc Tuyên ngôn Độc lập vào ngày nào?", "a": ["2/9/1945", "30/4/1975", "19/8/1945", "7/5/1954"],
			"why": "Ngày 2/9/1945 tại Quảng trường Ba Đình – nay là Quốc khánh."},
		{"q": "Ai đánh tan quân Nam Hán trên sông Bạch Đằng năm 938?", "a": ["Ngô Quyền", "Trần Hưng Đạo", "Lê Lợi", "Quang Trung"],
			"why": "Ngô Quyền cắm cọc trên sông Bạch Đằng, mở ra thời kỳ độc lập."},
		{"q": "Ngày giải phóng miền Nam, thống nhất đất nước là ngày nào?", "a": ["30/4/1975", "2/9/1945", "7/5/1954", "1/1/1976"],
			"why": "Ngày 30/4/1975."},
		{"q": "Quang Trung đại phá quân Thanh vào dịp nào?", "a": ["Tết Kỷ Dậu 1789", "Tết năm 1945", "Năm 938", "Năm 1288"],
			"why": "Tết Kỷ Dậu 1789, trận Ngọc Hồi – Đống Đa."},
	],
	"Địa lý": [
		{"q": "Sông Mê Kông vào Việt Nam chia thành hai nhánh nào?", "a": ["Sông Tiền, Hậu", "Sông Hồng, Đà", "Sông Cầu, Thương", "Sông Mã, Chu"],
			"why": "Sông Tiền và sông Hậu – hai dòng chính của miền Tây."},
		{"q": "Đỉnh núi cao nhất Việt Nam là đỉnh nào?", "a": ["Phan Xi Păng", "Núi Bà Đen", "Ngọc Linh", "Lang Biang"],
			"why": "Phan Xi Păng cao hơn 3.100 m, ở dãy Hoàng Liên Sơn."},
		{"q": "Đồng bằng sông Cửu Long là “vựa” gì lớn nhất nước?", "a": ["Vựa lúa", "Vựa than", "Vựa chè", "Vựa cà phê"],
			"why": "Miền Tây làm ra hơn một nửa sản lượng lúa cả nước."},
		{"q": "Đại dương nào lớn nhất thế giới?", "a": ["Thái Bình Dương", "Đại Tây Dương", "Ấn Độ Dương", "Bắc Băng Dương"],
			"why": "Thái Bình Dương rộng hơn cả tổng diện tích đất liền."},
		{"q": "Trái Đất tự quay quanh trục một vòng mất bao lâu?", "a": ["Khoảng 24 giờ", "12 giờ", "365 ngày", "30 ngày"],
			"why": "Khoảng 24 giờ – nên mới có ngày và đêm."},
		{"q": "Điểm cực Nam đất liền Việt Nam thuộc tỉnh nào?", "a": ["Cà Mau", "Kiên Giang", "Bạc Liêu", "Sóc Trăng"],
			"why": "Mũi Cà Mau – đất mũi, nơi cực Nam Tổ quốc."},
	],
	"Ngữ văn": [
		{"q": "Truyện Kiều là tác phẩm của ai?", "a": ["Nguyễn Du", "Nguyễn Trãi", "Hồ Xuân Hương", "Tố Hữu"],
			"why": "Nguyễn Du viết Truyện Kiều bằng thơ lục bát, hơn 3.000 câu."},
		{"q": "Truyện thơ Lục Vân Tiên do ai sáng tác?", "a": ["Nguyễn Đình Chiểu", "Nguyễn Du", "Nam Cao", "Xuân Diệu"],
			"why": "Cụ Đồ Chiểu – nhà thơ lớn của Nam Bộ."},
		{"q": "Thơ lục bát gồm cặp câu mấy chữ?", "a": ["Câu 6 và câu 8", "Câu 5 và câu 7", "Câu 7 và câu 8", "Câu 4 và câu 6"],
			"why": "Lục là sáu, bát là tám: câu 6 chữ rồi câu 8 chữ."},
		{"q": "Truyện ngắn “Lão Hạc” là của nhà văn nào?", "a": ["Nam Cao", "Tô Hoài", "Kim Lân", "Ngô Tất Tố"],
			"why": "Nam Cao viết “Lão Hạc” năm 1943."},
		{"q": "“Bình Ngô đại cáo” do ai viết?", "a": ["Nguyễn Trãi", "Lý Thường Kiệt", "Lê Lợi", "Nguyễn Du"],
			"why": "Nguyễn Trãi viết thay Lê Lợi năm 1428 – bản tuyên ngôn độc lập thứ hai."},
	],
	"Tiếng Anh": [
		{"q": "Từ “chicken” trong tiếng Anh nghĩa là gì?", "a": ["Con gà", "Con vịt", "Con chó", "Con cá"],
			"why": "Chicken là con gà (cũng là thịt gà). Gà trống là rooster."},
		{"q": "Quá khứ đơn của động từ “go” là gì?", "a": ["went", "goed", "gone", "goes"],
			"why": "go → went → gone: động từ bất quy tắc."},
		{"q": "Câu “How are you?” dùng để làm gì?", "a": ["Hỏi thăm sức khỏe", "Hỏi tên", "Hỏi tuổi", "Hỏi giờ"],
			"why": "Hỏi thăm “Bạn khỏe không?” – đáp: I'm fine, thank you."},
		{"q": "Số nhiều của từ “child” là gì?", "a": ["children", "childs", "childes", "child"],
			"why": "child → children, cũng bất quy tắc như man → men."},
		{"q": "Từ “rooster” là con gì?", "a": ["Gà trống", "Gà mái", "Gà con", "Con công"],
			"why": "Rooster là gà trống; gà mái là hen, gà con là chick."},
	],
}
const PRAISE: Array[String] = ["Giỏi! Cộng điểm miệng.", "Đúng rồi, ngồi xuống em.", "Chính xác. Cả lớp vỗ tay cho bạn!"]

var current_answer: int = -1


## Kế hoạch hai tiết cho trang lớp học (quiz_page.gd): {subjects: [môn 1, môn 2], questions: [{q, answers, correct,
## why, header, subject}]} – Công nghệ / Sinh học luôn có một tiết.
static func build(rng: RandomNumberGenerator) -> Dictionary:
	var names: Array = SUBJECTS.keys()
	var core: String = "Công nghệ" if rng.randf() < 0.5 else "Sinh học"
	names.erase(core)
	var other: String = String(names[rng.randi_range(0, names.size() - 1)])
	var periods: Array[String] = [core, other]
	var questions: Array = []
	for p in range(periods.size()):
		var pool: Array = (SUBJECTS[periods[p]] as Array).duplicate()
		_shuffle(pool, rng)
		for n in range(mini(PER_PERIOD, pool.size())):
			var question: Dictionary = pool[n]
			var answers: Array = (question["a"] as Array).duplicate()
			var correct: String = answers[0]
			_shuffle(answers, rng)
			questions.append({"q": question["q"], "answers": answers, "correct": answers.find(correct),
				"why": question["why"], "header": "Tiết %d · %s" % [p + 1, periods[p]], "subject": periods[p],
				"praise": PRAISE[questions.size() % PRAISE.size()]})
	return {"subjects": periods, "questions": questions}


## Hai tiết; trả về {"right", "total", "subjects": [tên môn], "cancelled": false}.
func run(dialog: DialogBox, rng: RandomNumberGenerator) -> Dictionary:
	var names: Array = SUBJECTS.keys()
	var core: String = "Công nghệ" if rng.randf() < 0.5 else "Sinh học"
	names.erase(core)
	var other: String = String(names[rng.randi_range(0, names.size() - 1)])
	var periods: Array[String] = [core, other]
	var right: int = 0
	var total: int = 0
	for p in range(periods.size()):
		var subject: String = periods[p]
		await dialog.say([[TEACHER, "Tiết %d: môn %s. Cả lớp trật tự!" % [p + 1, subject]]])
		var pool: Array = (SUBJECTS[subject] as Array).duplicate()
		_shuffle(pool, rng)
		for n in range(mini(PER_PERIOD, pool.size())):
			var question: Dictionary = pool[n]
			var answers: Array = (question["a"] as Array).duplicate()
			var correct: String = answers[0]
			_shuffle(answers, rng)
			current_answer = answers.find(correct)
			total += 1
			var pick: int = await dialog.choose(TEACHER, question["q"], answers)
			if pick == current_answer:
				right += 1
				await dialog.say([[TEACHER, "%s %s" % [PRAISE[(right - 1) % PRAISE.size()], question["why"]]]])
			else:
				await dialog.say([[TEACHER, "Sai rồi em. Đáp án: %s. %s" % [correct, question["why"]]]])
	current_answer = -1
	return {"right": right, "total": total, "subjects": periods, "cancelled": false}


static func _shuffle(items: Array, rng: RandomNumberGenerator) -> void:
	for i in range(items.size() - 1, 0, -1):
		var j: int = rng.randi_range(0, i)
		var tmp: Variant = items[i]
		items[i] = items[j]
		items[j] = tmp
