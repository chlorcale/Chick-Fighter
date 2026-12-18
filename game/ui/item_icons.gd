extends RefCounted

## Hình món đồ cho khung mua bán (DialogBox.choose(..., icons, previews)):
##   gear_icon(id)      – lớp trang bị cắt từ khung đứng (idle) của gà đang chọn, cắt sát phần có hình
##   gear_preview(id)   – gà đang chọn mặc thử món đó (khung idle + lớp trang bị) – "phòng thử đồ"
##   breed_icon(b)      – khung idle của giống gà (sheet kit)
##   egg_icon(id|breed) – trứng game/art/home/egg(_rare).png nhuộm theo giống (IncubatorUI.egg_look)
##   food_icon(id)      – đồ ăn vẽ pixel 16×16 ngay trong code (lúa, bao cám, chai thuốc, hộp pate)
##   goods_icon(id) / seed_icon(id) – ảnh 16×16 ở game/art/goods/
##   item_icon(id)      – tự chọn theo loại món (ItemCatalog)
## Ảnh được cache theo khoá; trả về null nếu không có hình (DialogBox bỏ trống ô hình).
## Dùng: const ItemIcons := preload("res://game/ui/item_icons.gd")

const Items := preload("res://game/data/items.gd")
const Breeds := preload("res://game/data/breeds.gd")
const Goods := preload("res://game/data/goods.gd")
const IncubatorUI := preload("res://game/home/incubator_ui.gd")

static var _cache: Dictionary = {}

## Đồ ăn: 16×16, mỗi ký tự một màu trong bảng FOOD_PAL ('.' = trong suốt).
const FOOD_PAL: Dictionary = {
	"k": Color(0.24, 0.15, 0.09), "y": Color(0.96, 0.8, 0.3), "Y": Color(0.86, 0.62, 0.18), "g": Color(0.45, 0.62, 0.24),
	"b": Color(0.8, 0.66, 0.44), "B": Color(0.62, 0.48, 0.3), "w": Color(0.98, 0.95, 0.86), "r": Color(0.78, 0.22, 0.16),
	"u": Color(0.36, 0.56, 0.82), "U": Color(0.22, 0.36, 0.62), "s": Color(0.74, 0.76, 0.8), "S": Color(0.5, 0.52, 0.58),
	"o": Color(0.95, 0.55, 0.2), "c": Color(0.42, 0.78, 0.86),
}
const FOOD_ART: Dictionary = {
	&"lua": [
		"................", "......y.y.......", ".....yYy.y......", "....yY.yYy..y...", "....y.yY.y.yY...",
		"...yY.y..yYy....", "...y..yY.y......", "......g.g.......", ".......gg.......", ".......g........",
		"......gg........", "......g.........", ".....gg.........", ".....g..........", "....gg..........", "................"],
	&"cam": [
		"................", "......kkkk......", ".....kbbbbk.....", "......kbbk......", ".....kbbbbk.....",
		"....kbbbbbbk....", "...kbbbbbbbbk...", "...kbrrrrrrbk...", "...kbrwwwwrbk...", "...kbrrrrrrbk...",
		"...kbbbbbbbbk...", "...kBbbbbbbBk...", "...kBBBBBBBBk...", "....kkkkkkkk....", "................", "................"],
	&"thuoc_bo": [
		"................", "......kkkk......", "......kSSk......", "......kkkk......", ".......kk.......",
		"......kwwk......", ".....kwwwwk.....", "....kwrrrrwk....", "....kwrwwrwk....", "....kwrrrrwk....",
		"....kcccccck....", "....kcccccck....", "....kcccccck....", ".....kkkkkk.....", "................", "................"],
	&"cam_cao_dam": [
		"................", "......kkkk......", ".....kuuuuk.....", "......kuuk......", ".....kuuuuk.....",
		"....kuuuuuuk....", "...kuuuuuuuuk...", "...kuwwwwwwuk...", "...kuwyyyywuk...", "...kuwwwwwwuk...",
		"...kuuuuuuuuk...", "...kUuuuuuuUk...", "...kUUUUUUUUk...", "....kkkkkkkk....", "................", "................"],
	&"pate_meo": [
		"................", "................", "................", "...kkkkkkkkkk...", "..kssssssssssk..",
		"..kSSSSSSSSSSk..", "..kooooooooook..", "..kowwwwwwwwok..", "..kowkwwwkwwok..", "..kowwwkwwwwok..",
		"..kooooooooook..", "..kSSSSSSSSSSk..", "...kkkkkkkkkk...", "................", "................", "................"],
}


static func _scaled(img: Image, target: int) -> ImageTexture:
	var k: int = maxi(1, floori(float(target) / float(maxi(img.get_width(), img.get_height()))))
	if k > 1:
		img.resize(img.get_width() * k, img.get_height() * k, Image.INTERPOLATE_NEAREST)
	return ImageTexture.create_from_image(img)


static func _image_of(tex: Texture2D) -> Image:
	if tex == null:
		return null
	var img: Image = tex.get_image()
	if img == null or img.is_empty():
		return null
	if img.is_compressed():
		img.decompress()
	if img.get_format() != Image.FORMAT_RGBA8:
		img.convert(Image.FORMAT_RGBA8)
	return img


## Kit của gà đang chọn (đồ mặc thử lên con này); chưa có gà → gà nòi.
static func active_kit() -> StringName:
	if GameState.chickens.is_empty():
		return Moves.kit_for_side({"breed": 0})
	var c: Dictionary = GameState.chickens[clampi(GameState.active, 0, GameState.chickens.size() - 1)]
	return Moves.kit_for_side({"breed": int(c.get("breed", 0))})


## Khung idle của một kit (ảnh RGBA, kích thước một ô sheet).
static func _idle_frame(kit: StringName, layer: Texture2D = null) -> Image:
	var tex: Texture2D = layer if layer != null else FighterView.sheet_for(kit)
	var img: Image = _image_of(tex)
	if img == null:
		return null
	var anims: Dictionary = Moves.kit(kit)["anims"]
	var frame: int = FighterView.tag_frame_at(String(anims["idle"]), 0, true, kit)
	var r: Rect2 = FighterView.frame_region(frame, kit)
	var ri := Rect2i(r.position, r.size).intersection(Rect2i(Vector2i.ZERO, img.get_size()))
	if ri.size.x <= 0 or ri.size.y <= 0:
		return null
	return img.get_region(ri)


static func _crop(img: Image, pad: int = 1) -> Image:
	var used: Rect2i = img.get_used_rect()
	if used.size.x <= 0 or used.size.y <= 0:
		return null
	used = used.grow(pad).intersection(Rect2i(Vector2i.ZERO, img.get_size()))
	return img.get_region(used)


## Kit có lớp hình cho món này: kit đang chọn, không thì nòi, không thì rooster cũ (gà ác không có ô mào…).
static func _gear_kit(id: StringName, kit: StringName) -> StringName:
	for k in [kit, &"noi", &"rooster"]:
		if FighterView.gear_texture(k, id) != null:
			return k
	return &""


static func gear_icon(id: StringName, kit: StringName = &"") -> Texture2D:
	if kit == &"":
		kit = active_kit()
	var key: String = "gear:%s:%s" % [kit, id]
	if not _cache.has(key):
		var tex: Texture2D = null
		var gk: StringName = _gear_kit(id, kit)
		if gk != &"":
			var img: Image = _idle_frame(gk, FighterView.gear_texture(gk, id))
			if img != null:
				img = _crop(img)
			if img != null:
				tex = _scaled(img, 28)
		_cache[key] = tex
	return _cache[key]


static func gear_preview(id: StringName, kit: StringName = &"") -> Texture2D:
	if kit == &"":
		kit = active_kit()
	var key: String = "wear:%s:%s" % [kit, id]
	if not _cache.has(key):
		var tex: Texture2D = null
		var gk: StringName = _gear_kit(id, kit)
		var base: Image = _idle_frame(gk if gk != &"" else kit)
		if base != null:
			if gk != &"":
				var layer: Image = _idle_frame(gk, FighterView.gear_texture(gk, id))
				if layer != null and layer.get_size() == base.get_size():
					base.blend_rect(layer, Rect2i(Vector2i.ZERO, layer.get_size()), Vector2i.ZERO)
			var cropped: Image = _crop(base, 2)
			if cropped != null:
				tex = _scaled(cropped, 136)
		_cache[key] = tex
	return _cache[key]


static func breed_icon(breed: int, target: int = 28) -> Texture2D:
	var key: String = "breed:%d:%d" % [breed, target]
	if not _cache.has(key):
		var tex: Texture2D = null
		var img: Image = _idle_frame(Moves.kit_for_side({"breed": breed}))
		if img != null:
			img = _crop(img)
		if img != null:
			tex = _scaled(img, target)
		_cache[key] = tex
	return _cache[key]


static func egg_icon(breed: int, rare: bool = false, target: int = 28) -> Texture2D:
	var key: String = "egg:%d:%s:%d" % [breed, rare, target]
	if not _cache.has(key):
		var tex: Texture2D = null
		var img: Image = _image_of(load("res://game/art/home/%s.png" % ("egg_rare" if rare else "egg")))
		if img != null:
			var tint: Color = IncubatorUI.egg_look(breed)["tint"]
			for y in range(img.get_height()):
				for x in range(img.get_width()):
					var c: Color = img.get_pixel(x, y)
					if c.a > 0.0:
						img.set_pixel(x, y, Color(c.r * tint.r, c.g * tint.g, c.b * tint.b, c.a))
			img = _crop(img)
		if img != null:
			tex = _scaled(img, target)
		_cache[key] = tex
	return _cache[key]


static func food_icon(id: StringName, target: int = 28) -> Texture2D:
	var key: String = "food:%s:%d" % [id, target]
	if not _cache.has(key):
		var tex: Texture2D = null
		if FOOD_ART.has(id):
			var rows: Array = FOOD_ART[id]
			var img := Image.create(16, 16, false, Image.FORMAT_RGBA8)
			img.fill(Color(0, 0, 0, 0))
			for y in range(mini(rows.size(), 16)):
				var line: String = rows[y]
				for x in range(mini(line.length(), 16)):
					var ch: String = line[x]
					if FOOD_PAL.has(ch):
						img.set_pixel(x, y, FOOD_PAL[ch])
			tex = _scaled(img, target)
		_cache[key] = tex
	return _cache[key]


static func goods_icon(id: StringName, target: int = 28) -> Texture2D:
	return _file_icon("res://game/art/goods/%s.png" % String(id), target)


static func seed_icon(id: StringName, target: int = 28) -> Texture2D:
	var path: String = "res://game/art/goods/hat_%s.png" % String(id)
	if not ResourceLoader.exists(path):
		return goods_icon(id, target)
	return _file_icon(path, target)


static func _file_icon(path: String, target: int) -> Texture2D:
	var key: String = "file:%s:%d" % [path, target]
	if not _cache.has(key):
		var tex: Texture2D = null
		if ResourceLoader.exists(path):
			var img: Image = _image_of(load(path))
			if img != null:
				tex = _scaled(img, target)
		_cache[key] = tex
	return _cache[key]


## Hình nhỏ (hàng lựa chọn) của một món trong ItemCatalog.
static func item_icon(id: StringName) -> Texture2D:
	if not Items.has(id):
		return null
	if Items.is_equipment(id):
		return gear_icon(id)
	if Items.is_food(id):
		return food_icon(id)
	if Items.is_egg(id):
		var b: int = int(Items.get_item(id).get("breed", 0))
		return egg_icon(b, b < 0)
	return null


## Hình lớn (khung xem trước) của một món: trang bị = gà đang chọn mặc thử; còn lại = hình nhỏ phóng to.
static func item_preview(id: StringName) -> Texture2D:
	if not Items.has(id):
		return null
	if Items.is_equipment(id):
		return gear_preview(id)
	if Items.is_food(id):
		return food_icon(id, 112)
	if Items.is_egg(id):
		var b: int = int(Items.get_item(id).get("breed", 0))
		return egg_icon(b, b < 0, 112)
	return null
