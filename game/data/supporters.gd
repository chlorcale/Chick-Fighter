extends RefCounted

## Tác giả + người ủng hộ: màn «Ủng hộ tác giả» (menu Esc, màn tiêu đề) và Bảng công đức ở Chùa Khmer
## (game/ui/donate_screen.gd). Ủng hộ là tự nguyện, không mở khóa gì trong game.
## Thêm người ủng hộ: chép một dòng ["Tên", "lời nhắn"] vào SUPPORTERS (lời nhắn để "" nếu không có), mới nhất lên đầu.
## Dùng: const Supporters := preload("res://game/data/supporters.gd")

const AUTHORS: Array[String] = ["Hồng Phi Trường", "Nguyễn Mai Huy Phát", "Phạm Quốc Việt"]

## [tên, lời nhắn]. Tên hiện trên bảng công đức theo đúng thứ tự này.
const SUPPORTERS: Array = []

## Tài khoản nhận ủng hộ (mã VietQR: game/art/ui/donate_qr.png).
const BANK: Dictionary = {
	"bank": "OCB – Ngân hàng Phương Đông",
	"holder": "HONG PHI TRUONG",
	"account": "0004100049345002",
}

## Nội dung chuyển khoản gợi ý để được khắc tên lên bảng công đức.
const TRANSFER_NOTE: String = "GA + tên của bạn"


## "A, B & C" (hai người: "A & B").
static func authors_text() -> String:
	if AUTHORS.size() <= 2:
		return " & ".join(AUTHORS)
	return ", ".join(AUTHORS.slice(0, AUTHORS.size() - 1)) + " & " + AUTHORS[AUTHORS.size() - 1]
