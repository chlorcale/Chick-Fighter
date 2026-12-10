class_name MovementConfig
extends RefCounted

## Shared, breed-based movement presets.
## P1/P2 identity does not select a breed; the caller must provide it explicitly.
enum Breed {
	GA_NOI,
	GA_TRE,
	GA_DONG_TAO, # Owner-approved tank preset (Gà Đông Tảo movelist: walk speed 70% of Gà nòi).
	# Owner 2026-12-04: thêm 4 giống mới (mỗi con một bộ chiêu riêng).
	GA_CHOI,
	GA_TRUI_LONG,
	GA_TRE_TRANG,
	GA_AC,
}

const JUMP_IMPULSE: float = 600.0
const GRAVITY: float = 2000.0

var _breed: int = -1
var _speed: float = 0.0

var breed: int:
	get:
		return _breed

var speed: float:
	get:
		return _speed

var jump_impulse: float:
	get:
		return JUMP_IMPULSE

var gravity: float:
	get:
		return GRAVITY


func _init(p_breed: int) -> void:
	_breed = p_breed
	match p_breed:
		Breed.GA_NOI:
			_speed = 200.0
		Breed.GA_TRE:
			_speed = 260.0
		Breed.GA_DONG_TAO:
			_speed = 140.0
		Breed.GA_CHOI:
			_speed = 220.0
		Breed.GA_TRUI_LONG:
			_speed = 190.0
		Breed.GA_TRE_TRANG:
			_speed = 250.0
		Breed.GA_AC:
			_speed = 210.0
		_:
			_breed = -1
			_speed = 0.0
			push_error("MovementConfig: unsupported breed preset: %d" % p_breed)
