extends Cutscene

## Cắt cảnh mở đầu game mới (~50 giây, có hình), khung điện ảnh (hai dải đen), phụ đề:
##   1. Hồi ức (tông nâu cũ): sới gà Ao Làng (BattleArena thật), trận đá dàn dựng: gườm nhau → lao vào, bay lên đá nhau
##      → mổ, tát cánh → gáy thị uy → lần lao lên thứ hai "đóng băng" thành hai bóng đen trước vầng mặt trời → VA CHẠM:
##      trắng xoá cả màn hình rồi tối dần.
##   2. Huyền thoại gà chín cựa: con gà vàng rực trong vòng sáng giữa trời sao (lời ông nội). Mây dày lên…
##   3. …hạ dần từ trời xuống: xuyên qua mây, thấy cả xã Bình Kê từ trên cao, ống kính hạ dần xuống làng.
##   4. Lia qua các công trình nổi bật (bảng tên góc trái): Chùa Khmer, cầu cá tra, sân gà Olympia, trường THPT.
##   5. Bên trong nhà mình: bàn thờ ông nội, ống kính lùi dần ra cả gian nhà.
##   6. Ngoài sân: ống kính tiếp tục lui ra, thấy cả nhà mình ở ngã ba kho lúa buổi sáng.
## Phụ đề tự qua sau vài giây; E / Space / Enter / J qua câu kế (và bỏ qua đoạn chờ); Esc bỏ qua cả đoạn.
## Kế thừa Cutscene (cùng tín hiệu _next) để test và main bấm qua như cắt cảnh chữ cũ.
## Dùng (main._new_game): var intro := IntroCutscene.new(); add_child(intro); await intro.play_intro()

const Audio := preload("res://game/audio/audio_director.gd")
const HomeScene := preload("res://game/home/home_scene.gd")
const Supporters := preload("res://game/data/supporters.gd")

const BAR_H: float = 96.0
enum Shot { FIGHT = 1, LEGEND = 2, DESCEND = 3, TOUR = 4, INTERIOR = 5, EXTERIOR = 6 }
## Lời theo cảnh: [cảnh, người nói, lời]
const SCRIPT: Array = [
	[Shot.FIGHT, "", "Mười năm trước, ông nội dắt bạn – thằng nhóc bảy tuổi – ra sới coi đá gà."],
	[Shot.FIGHT, "Ông nội", "Coi kỹ nghen con. Gà hay là gà biết đọc đối thủ: lúc nào tới, lúc nào lui."],
	[Shot.LEGEND, "Ông nội", "Hồi xưa vua Hùng kén rể, đòi voi chín ngà, gà chín cựa, ngựa chín hồng mao…"],
	[Shot.LEGEND, "Ông nội", "Con gà chín cựa đó là huyền thoại. Mai mốt con lớn, ráng nuôi được con gà như vậy nghen."],
	[Shot.DESCEND, "", "Xứ kênh rạch chằng chịt, chợ nổi lênh đênh, ruộng lúa thẳng cánh cò bay."],
	[Shot.TOUR, "", "Ở đây, chiều nào sới gà làng cũng rộn tiếng hò reo."],
	[Shot.INTERIOR, "", "Mười năm sau. Ông nội đã đi xa, để lại cái chuồng gà sau nhà…"],
	[Shot.EXTERIOR, "", "…và một giấc mơ: nuôi gà, luyện gà, đá thắng giải Ao Làng rồi vươn ra cả miền Tây."],
]
## Hạ từ trời xuống: [tâm từ, tâm tới, zoom từ, zoom tới, giây] (toạ độ bản đồ World).
const DESCEND: Array = [Vector2(2560, 1440), Vector2(2480, 1560), 0.26, 1.35, 7.0]
## Lia công trình: [tên, tâm, zoom]. Mỗi chỗ: lướt tới TOUR_MOVE giây rồi trôi chậm TOUR_HOLD giây.
const TOUR: Array = [
	["Chùa Khmer", Vector2(4542, 300), 1.6],
	["Cầu cá tra", Vector2(150, 1430), 2.0],
	["Sân gà Olympia", Vector2(4130, 2470), 1.45],
	["Trường THPT Bình Kê", Vector2(4540, 975), 1.6],
]
const TOUR_MOVE: float = 1.5
const TOUR_HOLD: float = 2.3
## Trong nhà: [tâm từ (bàn thờ), tâm tới, zoom từ, zoom tới, giây] (toạ độ nhà HomeScene).
const INTERIOR: Array = [Vector2(736, 130), Vector2(560, 300), 5.0, 2.1, 6.5]
## Ngoài sân: [tâm từ, tâm tới, zoom từ, zoom tới, giây] (toạ độ bản đồ World).
const EXTERIOR: Array = [Vector2(1524, 1540), Vector2(1524, 1500), 4.2, 1.5, 7.5]
## Trận dàn dựng: khung hình khoá [giây, x, độ cao (âm = trên không)] của gà trái (nòi) / gà phải (chọi), toạ độ sới.
const FIGHT_LEN: float = 8.6
const FIGHT_KEYS: Array = [
	[[0.0, 330, 0], [1.2, 385, 0], [1.5, 440, 0], [1.9, 455, -76], [2.4, 450, 0], [2.75, 470, 0], [3.3, 452, 0],
		[3.75, 405, 0], [4.6, 392, 0], [5.2, 425, 0], [5.6, 446, -92], [7.0, 448, -96], [7.4, 440, 0], [8.0, 395, 0],
		[8.6, 330, 0]],
	[[0.0, 670, 0], [1.2, 615, 0], [1.5, 560, 0], [1.9, 545, -76], [2.4, 550, 0], [2.75, 580, 0], [3.3, 545, 0],
		[3.75, 540, 0], [4.6, 605, 0], [5.2, 575, 0], [5.6, 554, -92], [7.0, 552, -96], [7.4, 560, 0], [8.0, 605, 0],
		[8.6, 670, 0]],
]
## [giây, sự kiện] theo thứ tự.
const FIGHT_EVENTS: Array = [
	[0.0, &"walk"], [1.2, &"dash"], [1.5, &"jump"], [1.78, &"air_attack"], [1.9, &"clash"], [2.4, &"land"],
	[2.55, &"a_attack"], [2.75, &"b_hit"], [3.25, &"b_attack"], [3.45, &"a_hit"], [4.4, &"taunt"], [5.1, &"dash"],
	[5.35, &"jump"], [5.42, &"heavy"], [5.6, &"freeze"], [7.0, &"release"], [7.4, &"land"], [8.0, &"back"],
]

## Test: số giây mỗi câu (−1 = theo độ dài chữ).
var line_seconds: float = -1.0
var skipped: bool = false

var _stage_layer: CanvasLayer
var _stage: Node2D
## "Máy quay" tự làm: tâm nhìn (toạ độ cảnh) + độ phóng; _stage được dời/phóng theo nó (không dùng Camera2D).
var _cam_pos: Vector2 = Vector2.ZERO
var _cam_zoom: float = 2.0
var _map: MapView
var _arena: BattleArena
var _fighters: Array[Node2D] = []
var _legend: Node2D
var _legend_glow: Sprite2D
var _legend_bird: Sprite2D
var _tint: CanvasModulate
var _ui: Control
var _cover: ColorRect
var _cap_speaker: Label
var _cap_text: Label
var _title_card: Label
## Khung mở đầu trên nền đen: tên các tác giả «… trình bày» (Supporters.AUTHORS).
var _credit: Label
var _skip_hint: Label
var _shot: int = -1
var _shot_t: float = 0.0
var _line_id: int = 0
## Chiêu của từng con (tag Aseprite của kit): [nhẹ, vừa, nặng].
var _moves: Array = []
var _fight_t: float = 0.0
var _event_i: int = 0
var _slow: float = 1.0
var _slow_until: float = -1.0
## Tốc độ hoạt ảnh riêng của hai con gà (đóng băng: gần 0 – giữ nguyên dáng giữa không trung).
var _pose_speed: float = 1.0
var _shake: float = 0.0
var _punch: float = 0.0
var _flash: float = 0.0
var _silhouette: float = 0.0
var _silhouette_target: float = 0.0
var _fx_back: Node2D
var _fx: Node2D
## Lông bay / tia lửa: {p, v, rot, spin, life, max, col, kind}
var _particles: Array[Dictionary] = []
var _rng := RandomNumberGenerator.new()
var _stars: Array[Vector3] = []
var _interior: Node2D
## Mây lúc hạ từ trời xuống (0..1 độ dày) + bảng tên công trình đang lia tới.
var _clouds: float = 0.0
var _sky: float = 0.0
var _place: String = ""
var _place_a: float = 0.0
## Đã có tín hiệu _next (bấm E / test) từ lúc bắt đầu chờ hiện tại chưa.
var _poked: bool = false
## Trận dàn dựng vừa tới lúc bung ra (VA CHẠM) – cảnh 1 kết thúc ở đây.
var _released: bool = false


func _ready() -> void:
	super._ready()
	crickets = false
	_bg.visible = false
	_speaker.visible = false
	_label.visible = false
	_hint.visible = false
	# Lớp cảnh (theo camera) nằm dưới lớp phụ đề (layer của Cutscene = 92), trên màn đen chuyển cảnh của main (90).
	_stage_layer = CanvasLayer.new()
	_stage_layer.layer = 91
	add_child(_stage_layer)
	_stage = Node2D.new()
	_stage.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_stage_layer.add_child(_stage)
	_tint = CanvasModulate.new()
	_tint.color = Color.WHITE
	_stage.add_child(_tint)
	_build_ui()
	_next.connect(func() -> void: _poked = true)
	var rng := RandomNumberGenerator.new()
	rng.seed = 9
	for i in range(90):
		_stars.append(Vector3(rng.randf(), rng.randf() * 0.8, rng.randf_range(0.5, 2.0)))


func _build_ui() -> void:
	_ui = Control.new()
	_ui.set_anchors_preset(Control.PRESET_FULL_RECT)
	_ui.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_ui.draw.connect(_draw_ui)
	add_child(_ui)
	_title_card = _make_label(UISkin.FS_BIG, UISkin.GOLD, true)
	_title_card.set_anchors_preset(Control.PRESET_CENTER_TOP)
	_title_card.offset_left = -560.0
	_title_card.offset_right = 560.0
	_title_card.offset_top = BAR_H + 26.0
	_title_card.offset_bottom = BAR_H + 120.0
	UISkin.label_shadow(_title_card, 8)
	_title_card.modulate.a = 0.0
	_cap_speaker = _make_label(UISkin.FS_BODY, UISkin.GOLD, true)
	_cap_speaker.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	_cap_speaker.offset_top = -BAR_H + 6.0
	_cap_speaker.offset_bottom = -BAR_H + 34.0
	_cap_text = _make_label(UISkin.FS_BODY, Color(0.96, 0.94, 0.86), false)
	_cap_text.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	_cap_text.offset_left = -560.0
	_cap_text.offset_right = 560.0
	_cap_text.offset_top = -BAR_H + 34.0
	_cap_text.offset_bottom = -6.0
	_skip_hint = _make_label(UISkin.FS_SMALL, Color(0.62, 0.58, 0.5), true)
	_skip_hint.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	_skip_hint.offset_left = -360.0
	_skip_hint.offset_right = -16.0
	_skip_hint.offset_top = 14.0
	_skip_hint.offset_bottom = 40.0
	_skip_hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_skip_hint.text = "[E] tiếp   [Esc] bỏ qua"
	_cover = ColorRect.new()
	_cover.color = Color.BLACK
	_cover.set_anchors_preset(Control.PRESET_FULL_RECT)
	_cover.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_cover)
	_credit = _make_label(UISkin.FS_BIG, UISkin.GOLD, true)
	if _credit.get_parent() != null:
		_credit.get_parent().remove_child(_credit)
	add_child(_credit) # trên màn đen (_cover)
	_credit.set_anchors_preset(Control.PRESET_FULL_RECT)
	_credit.offset_left = 0.0
	_credit.offset_right = 0.0
	_credit.offset_top = 0.0
	_credit.offset_bottom = 0.0
	_credit.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_credit.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_credit.text = "%s\n\ntrình bày" % "\n".join(Supporters.AUTHORS).to_upper() # mỗi tác giả một dòng
	UISkin.label_shadow(_credit, 8)
	_credit.modulate.a = 0.0


## Chạy cả đoạn; xong (hoặc Esc) thì màn hình đen, tự xoá.
func play_intro() -> void:
	if not is_node_ready():
		await ready
	Audio.music(&"memory")
	Audio.ambience({&"river": 0.5, &"birds": 0.4})
	# 0. tên tác giả trên nền đen
	if not skipped:
		var show := create_tween()
		show.tween_property(_credit, "modulate:a", 1.0, 0.7)
		await show.finished
		await _hold(2.4)
		var hide := create_tween()
		hide.tween_property(_credit, "modulate:a", 0.0, 0.5)
		await hide.finished
	_credit.modulate.a = 0.0
	# 1. trận đá hồi ức → va chạm: trắng xoá rồi tối dần
	await _cut_to(Shot.FIGHT)
	await _say_lines(Shot.FIGHT)
	if not skipped:
		await _hold(FIGHT_LEN + 1.0, func() -> bool: return _released)
	if not skipped:
		await _white_out()
	# 2. huyền thoại (vòng sáng giữa trời sao), mây dày dần ở câu cuối
	if not skipped:
		_setup_shot(Shot.LEGEND)
		var into := create_tween()
		into.tween_property(_cover, "color:a", 0.0, 0.9)
		await into.finished
		await _say_lines(Shot.LEGEND)
	if not skipped:
		_hide_caption()
		var thick := create_tween()
		thick.tween_property(self, "_clouds", 1.0, 0.9)
		await thick.finished
	# 3. hạ từ trời xuống xã Bình Kê (xuyên mây)
	if not skipped:
		_setup_shot(Shot.DESCEND)
		await _say_lines(Shot.DESCEND)
		await _hold(float(DESCEND[4]) - _shot_t)
	# 4. lia các công trình
	if not skipped:
		_setup_shot(Shot.TOUR)
		await _say_lines(Shot.TOUR)
		await _hold(float(TOUR.size()) * (TOUR_MOVE + TOUR_HOLD) - _shot_t)
	# 5. trong nhà → 6. lui ra ngoài sân
	if not skipped:
		await _cut_to(Shot.INTERIOR, 0.5, 0.8)
		await _say_lines(Shot.INTERIOR)
		await _hold(float(INTERIOR[4]) - _shot_t)
	if not skipped:
		await _cut_to(Shot.EXTERIOR, 0.3, 0.4)
		await _say_lines(Shot.EXTERIOR)
		await _hold(float(EXTERIOR[4]) - _shot_t)
	_hide_caption()
	_cover.color = Color(0, 0, 0, _cover.color.a)
	var fade := create_tween()
	fade.tween_property(_cover, "color:a", 1.0, 0.5)
	await fade.finished
	queue_free()


## Phụ đề các câu của một cảnh, lần lượt.
func _say_lines(shot: int) -> void:
	for line in SCRIPT:
		if skipped:
			return
		if int(line[0]) != shot:
			continue
		_show_line(String(line[1]), String(line[2]))
		await _wait_line(String(line[2]))


## Chờ tối đa `secs` giây (hoặc tới khi `until` đúng); bấm E (_next) / Esc thì thôi chờ.
func _hold(secs: float, until: Callable = Callable()) -> void:
	_poked = false
	var t: float = 0.0
	while t < secs and not _poked and not skipped and not (until.is_valid() and bool(until.call())):
		await get_tree().process_frame
		t += get_process_delta_time()


## Va chạm cuối trận hồi ức: trắng xoá tức thì, giữ một nhịp rồi tối dần về đen.
func _white_out() -> void:
	_hide_caption()
	_cover.color = Color(1, 1, 1, 1)
	_sfx.play(&"hit_special", -2.0, 0.8)
	await _hold(0.35)
	var dark := create_tween()
	dark.tween_property(_cover, "color", Color(0, 0, 0, 1), 1.4)
	await dark.finished


func _cut_to(shot: int, out_secs: float = 0.45, in_secs: float = 0.6) -> void:
	if _shot >= 0:
		var out := create_tween()
		out.tween_property(_cover, "color:a", 1.0, out_secs)
		await out.finished
	_hide_caption()
	_setup_shot(shot)
	var into := create_tween()
	into.tween_property(_cover, "color:a", 0.0, in_secs)
	await into.finished


func _setup_shot(shot: int) -> void:
	_shot = shot
	_shot_t = 0.0
	var on_map: bool = shot in [Shot.DESCEND, Shot.TOUR, Shot.EXTERIOR]
	if on_map and _map == null:
		_map = MapView.new()
		_stage.add_child(_map)
		_stage.move_child(_map, 0)
	if _map != null:
		_map.visible = on_map
	if _arena != null:
		_arena.visible = shot == Shot.FIGHT
	for f in _fighters:
		f.visible = shot == Shot.FIGHT
	if _fx != null:
		_fx.visible = shot == Shot.FIGHT
		_fx_back.visible = shot == Shot.FIGHT
	if _legend != null:
		_legend.visible = shot == Shot.LEGEND
	if _interior != null:
		_interior.visible = shot == Shot.INTERIOR
	_title_card.modulate.a = 0.0
	_place = ""
	_place_a = 0.0
	match shot:
		Shot.FIGHT:
			if _arena == null:
				_arena = BattleArena.new()
				_arena.weather = {"none": true}
				_arena.position = Vector2(0, 6000) # xa bản đồ, khỏi chồng hình
				_stage.add_child(_arena)
				_build_fighters()
			_arena.visible = true
			_cam_pos = _arena.position + Vector2(500, -150)
			_cam_zoom = 1.5
			_arena.follow_camera(Vector2(500, -150))
			_reset_fight()
			_tint.color = Color(1.0, 0.82, 0.6) # tông nâu cũ của ký ức
			Audio.ambience({&"crowd": 0.55, &"crickets": 0.15})
			Audio.sfx(&"rooster_crow", -6.0)
		Shot.LEGEND:
			if _legend == null:
				_build_legend()
			_legend.visible = true
			_cam_pos = _legend.position
			_cam_zoom = 2.0
			_tint.color = Color.WHITE
			Audio.ambience({&"crickets": 0.5, &"leaves": 0.15})
		Shot.DESCEND:
			_cam_pos = DESCEND[0]
			_cam_zoom = float(DESCEND[2])
			_sky = 1.0
			_title_card.text = "XÃ BÌNH KÊ · MIỀN TÂY NAM BỘ"
			create_tween().tween_property(_title_card, "modulate:a", 1.0, 1.0).set_delay(2.6)
			Audio.ambience({&"river": 0.5, &"birds": 0.5, &"leaves": 0.2})
		Shot.TOUR:
			_clouds = 0.0
			_sky = 0.0
			_tint.color = Color(1.0, 0.95, 0.86)
		Shot.INTERIOR:
			if _interior == null:
				_interior = HomeScene.build_interior()
				_interior.position = Vector2(0, 12000)
				_stage.add_child(_interior)
				_stage.move_child(_interior, 0)
			_interior.visible = true
			_cam_pos = _interior.position + (INTERIOR[0] as Vector2)
			_cam_zoom = float(INTERIOR[2])
			_tint.color = Color(1.0, 0.9, 0.78)
			_title_card.text = "MƯỜI NĂM SAU"
			create_tween().tween_property(_title_card, "modulate:a", 1.0, 1.0).set_delay(0.5)
			Audio.ambience({&"birds": 0.4, &"leaves": 0.2})
		Shot.EXTERIOR:
			_cam_pos = EXTERIOR[0]
			_cam_zoom = float(EXTERIOR[2])
			_tint.color = Color(1.0, 0.97, 0.9)
			Audio.ambience({&"birds": 0.6, &"leaves": 0.3, &"village": 0.3})


func _build_fighters() -> void:
	_rng.seed = 77
	_fx_back = Node2D.new()
	_fx_back.position = _arena.position
	_fx_back.draw.connect(_draw_fx_back)
	_stage.add_child(_fx_back)
	for i in range(2):
		var side := {"breed": 0 if i == 0 else 3, "name": "Gà %d" % i}
		var p: Node2D = FighterView.make_portrait(side, "idle")
		p.scale = Vector2(FighterView.SCALE, FighterView.SCALE)
		p.call("set_facing", 1 if i == 0 else -1)
		_stage.add_child(p)
		_fighters.append(p)
		var kit: StringName = Moves.kit_for_side(side)
		var picks: Array = ["", "", ""]
		for t in (Moves.meta(kit)["tags"] as Dictionary).keys():
			var tag: String = String(t)
			for k in range(3):
				if picks[k] == "" and tag.begins_with(["L_", "M_", "H_"][k]):
					picks[k] = tag
		for k in range(3):
			if picks[k] == "":
				picks[k] = "dash_f"
		_moves.append(picks)
	_fx = Node2D.new()
	_fx.position = _arena.position
	_fx.draw.connect(_draw_fx)
	_stage.add_child(_fx)


func _reset_fight() -> void:
	_released = false
	_fight_t = 0.0
	_event_i = 0
	_slow = 1.0
	_slow_until = -1.0
	_silhouette = 0.0
	_silhouette_target = 0.0
	_pose_speed = 1.0
	_particles.clear()


func _build_legend() -> void:
	_legend = Node2D.new()
	_legend.position = Vector2(0, -6000)
	_stage.add_child(_legend)
	var sky := Node2D.new()
	sky.draw.connect(func() -> void:
		sky.draw_rect(Rect2(-700, -420, 1400, 840), Color(0.03, 0.03, 0.08))
		for s in _stars:
			var tw: float = 0.5 + 0.5 * sin(_shot_t * s.z * 2.0 + s.x * 20.0)
			sky.draw_rect(Rect2(Vector2(-330.0 + s.x * 660.0, -190.0 + s.y * 380.0), Vector2(1, 1)), Color(1, 0.95, 0.8, 0.3 + 0.6 * tw))
		sky.draw_circle(Vector2(0, 40), 70.0 + sin(_shot_t * 1.5) * 4.0, Color(1.0, 0.75, 0.25, 0.10)))
	_legend.add_child(sky)
	var kit: StringName = &"noi"
	var sheet: Texture2D = FighterView.sheet_for(kit)
	var tag: String = String(Moves.kit(kit)["anims"]["taunt"])
	var frame: int = FighterView.tag_frame_at(tag, 40, false, kit)
	var shader := Shader.new()
	shader.code = """shader_type canvas_item;
uniform vec4 tint : source_color = vec4(1.0, 0.8, 0.3, 1.0);
void fragment() {
	float a = texture(TEXTURE, UV).a;
	float edge = 1.0 - smoothstep(0.0, 1.0, a);
	COLOR = vec4(tint.rgb + vec3(0.25) * edge, a * tint.a);
}"""
	for glow in [true, false]:
		var spr := Sprite2D.new()
		spr.texture = sheet
		spr.region_enabled = true
		spr.region_rect = FighterView.frame_region(frame, kit)
		spr.centered = false
		spr.offset = -FighterView.foot_for(kit)
		var mat := ShaderMaterial.new()
		mat.shader = shader
		mat.set_shader_parameter("tint", Color(1.0, 0.7, 0.2, 0.35) if glow else Color(1.0, 0.84, 0.36, 1.0))
		spr.material = mat
		spr.position = Vector2(0, 70)
		spr.scale = Vector2(1.6, 1.6) * (1.06 if glow else 1.0)
		_legend.add_child(spr)
		if glow:
			_legend_glow = spr
		else:
			_legend_bird = spr


func _show_line(speaker: String, text: String) -> void:
	_line_id += 1
	_cap_speaker.text = speaker
	_cap_text.text = text
	_cap_text.modulate.a = 0.0
	_cap_speaker.modulate.a = 0.0
	var tween := create_tween().set_parallel(true)
	tween.tween_property(_cap_text, "modulate:a", 1.0, 0.5)
	tween.tween_property(_cap_speaker, "modulate:a", 1.0, 0.5)


func _hide_caption() -> void:
	_cap_text.text = ""
	_cap_speaker.text = ""


## Chờ người chơi bấm (tín hiệu _next) hoặc hết giờ đọc của câu.
func _wait_line(text: String) -> void:
	var secs: float = line_seconds if line_seconds >= 0.0 else clampf(2.4 + text.length() * 0.045, 3.0, 6.5)
	if _shot == Shot.FIGHT and line_seconds < 0.0:
		secs = 3.4 # hai câu ≈ 6,8 s: vừa hết thì trận dàn dựng bung ra (7,0 s) → trắng xoá
	var my_id: int = _line_id
	get_tree().create_timer(secs).timeout.connect(func() -> void:
		if my_id == _line_id and is_inside_tree():
			_next.emit())
	await _next
	_line_id += 1


func _process(delta: float) -> void:
	_shot_t += delta
	match _shot:
		Shot.FIGHT:
			_update_fight(delta)
		Shot.LEGEND:
			if _legend != null:
				_legend.get_child(0).queue_redraw()
				var s: float = 1.6 + minf(_shot_t, 6.0) * 0.04
				_legend_bird.scale = Vector2(s, s)
				_legend_glow.scale = Vector2(s, s) * (1.06 + sin(_shot_t * 3.0) * 0.03)
		Shot.DESCEND:
			# hạ dần: zoom tăng theo hàm mũ (cảm giác rơi đều), mây tan trong ~3 giây, trời đêm → sáng
			var k: float = _ease(_shot_t / float(DESCEND[4]))
			_cam_zoom = float(DESCEND[2]) * pow(float(DESCEND[3]) / float(DESCEND[2]), k)
			_cam_pos = (DESCEND[0] as Vector2).lerp(DESCEND[1], k)
			_clouds = clampf(1.0 - _shot_t / 3.2, 0.0, 1.0)
			_sky = clampf(1.0 - _shot_t / 2.2, 0.0, 1.0)
			_tint.color = Color(0.55, 0.6, 0.85).lerp(Color(1.0, 0.95, 0.86), clampf(_shot_t / 3.0, 0.0, 1.0))
		Shot.TOUR:
			_update_tour()
		Shot.INTERIOR:
			var k: float = _ease(_shot_t / float(INTERIOR[4]))
			_cam_zoom = float(INTERIOR[2]) * pow(float(INTERIOR[3]) / float(INTERIOR[2]), k)
			_cam_pos = _interior.position + (INTERIOR[0] as Vector2).lerp(INTERIOR[1], k)
		Shot.EXTERIOR:
			var k: float = _ease(_shot_t / float(EXTERIOR[4]))
			_cam_zoom = float(EXTERIOR[2]) * pow(float(EXTERIOR[3]) / float(EXTERIOR[2]), k)
			_cam_pos = (EXTERIOR[0] as Vector2).lerp(EXTERIOR[1], k)
	_apply_camera()
	_ui.queue_redraw()


static func _ease(t: float) -> float:
	var k: float = clampf(t, 0.0, 1.0)
	return k * k * (3.0 - 2.0 * k)


## Lia công trình: lướt nhanh (đầu-cuối êm) tới chỗ kế rồi trôi chậm + phóng nhẹ; bảng tên hiện lúc dừng.
func _update_tour() -> void:
	var seg: float = TOUR_MOVE + TOUR_HOLD
	var i: int = mini(int(_shot_t / seg), TOUR.size() - 1)
	var t: float = _shot_t - float(i) * seg
	var cur: Array = TOUR[i]
	var from_pos: Vector2 = (DESCEND[1] as Vector2) if i == 0 else (TOUR[i - 1][1] as Vector2)
	var from_zoom: float = float(DESCEND[3]) if i == 0 else float(TOUR[i - 1][2]) * 1.06
	if t < TOUR_MOVE:
		var k: float = _ease(t / TOUR_MOVE)
		# lướt xa: thu ống kính lại giữa đường rồi phóng vào (như flycam)
		var far: float = clampf(from_pos.distance_to(cur[1]) / 3000.0, 0.0, 1.0)
		_cam_pos = from_pos.lerp(cur[1], k)
		_cam_zoom = lerpf(from_zoom, float(cur[2]), k) * (1.0 - 0.45 * far * sin(k * PI))
		_place_a = maxf(0.0, _place_a - get_process_delta_time() * 4.0)
	else:
		var h: float = clampf((t - TOUR_MOVE) / TOUR_HOLD, 0.0, 1.0)
		_cam_pos = (cur[1] as Vector2) + Vector2(18.0 * h, -6.0 * h)
		_cam_zoom = float(cur[2]) * (1.0 + 0.06 * h)
		_place = String(cur[0])
		_place_a = minf(1.0, (t - TOUR_MOVE) * 3.0) * clampf((TOUR_HOLD - (t - TOUR_MOVE)) * 3.0, 0.0, 1.0)


func _apply_camera() -> void:
	var view: Vector2 = get_viewport().get_visible_rect().size
	var zoom: float = _cam_zoom
	var center: Vector2 = _cam_pos
	if _shot == Shot.FIGHT and _fighters.size() == 2:
		# đẩy ống kính vào điểm giao đấu khi va chạm / đóng băng; rung khi trúng đòn
		var mid: Vector2 = (_fighters[0].position + _fighters[1].position) * 0.5 + Vector2(0, -40)
		var k: float = maxf(_punch, _silhouette * 0.8)
		zoom *= 1.0 + 0.3 * k
		center = center.lerp(mid, 0.55 * k)
		center += Vector2(_rng.randf_range(-1, 1), _rng.randf_range(-1, 1)) * _shake
	if _map != null and _map.visible:
		# không lộ khoảng trống ngoài mép bản đồ
		var half: Vector2 = view * 0.5 / zoom
		var size := Vector2(World.MAP_SIZE)
		center.x = clampf(center.x, half.x, size.x - half.x) if half.x * 2.0 < size.x else size.x * 0.5
		center.y = clampf(center.y, half.y - BAR_H / zoom, size.y - half.y + BAR_H / zoom) if half.y * 2.0 < size.y else size.y * 0.5
	_stage.scale = Vector2(zoom, zoom)
	_stage.position = (view * 0.5 - center * zoom).round()


## Trận dàn dựng (cảnh 2): thời gian riêng _fight_t chạy theo _slow (chậm lại lúc va chạm / đóng băng), vị trí nội suy
## mượt giữa các khung khoá FIGHT_KEYS, sự kiện FIGHT_EVENTS đổi hoạt ảnh + hiệu ứng. Hết FIGHT_LEN thì lặp lại.
func _update_fight(delta: float) -> void:
	if _fighters.size() < 2:
		return
	if _slow_until >= 0.0 and _fight_t >= _slow_until:
		_slow = 1.0
		_slow_until = -1.0
	_fight_t += delta * _slow
	while _event_i < FIGHT_EVENTS.size() and _fight_t >= float(FIGHT_EVENTS[_event_i][0]):
		_fight_event(FIGHT_EVENTS[_event_i][1])
		_event_i += 1
	if _fight_t >= FIGHT_LEN:
		_fight_t -= FIGHT_LEN
		_event_i = 0
	for i in range(2):
		var f: Node2D = _fighters[i]
		f.position = _arena.position + _fight_pos(i, _fight_t)
		f.set("speed", _slow * _pose_speed)
		var dark: float = _silhouette
		f.modulate = Color(1, 1, 1).lerp(Color(0.08, 0.04, 0.05), dark)
	_silhouette = move_toward(_silhouette, _silhouette_target, delta * (5.0 if _silhouette_target > _silhouette else 3.0))
	_shake = maxf(0.0, _shake - delta * 18.0)
	_punch = maxf(0.0, _punch - delta * 1.6)
	_flash = maxf(0.0, _flash - delta * 2.6)
	for pt in _particles:
		pt["life"] = float(pt["life"]) - delta * _slow
		pt["v"] = (pt["v"] as Vector2) * (1.0 - 1.2 * delta * _slow) + Vector2(0, (40.0 if pt["kind"] == &"feather" else 260.0) * delta * _slow)
		pt["p"] = (pt["p"] as Vector2) + (pt["v"] as Vector2) * delta * _slow
		pt["rot"] = float(pt["rot"]) + float(pt["spin"]) * delta * _slow
	_particles = _particles.filter(func(pt: Dictionary) -> bool: return float(pt["life"]) > 0.0)
	var memory := Color(1.0, 0.82, 0.6)
	_tint.color = memory.lerp(Color(0.9, 0.6, 0.45), _silhouette)
	_fx_back.queue_redraw()
	_fx.queue_redraw()


func _fight_pos(i: int, t: float) -> Vector2:
	var keys: Array = FIGHT_KEYS[i]
	for k in range(keys.size() - 1):
		var a: Array = keys[k]
		var b: Array = keys[k + 1]
		if t <= float(b[0]):
			var u: float = clampf((t - float(a[0])) / maxf(float(b[0]) - float(a[0]), 0.001), 0.0, 1.0)
			var e: float = u * u * (3.0 - 2.0 * u)
			var x: float = lerpf(float(a[1]), float(b[1]), e)
			# lên: chậm dần ở đỉnh (ease-out); xuống: nhanh dần (ease-in) – như rơi thật
			var ya: float = float(a[2])
			var yb: float = float(b[2])
			var ye: float = (1.0 - (1.0 - u) * (1.0 - u)) if yb < ya else u * u
			return Vector2(x, lerpf(ya, yb, ye))
	var last: Array = keys[keys.size() - 1]
	return Vector2(float(last[1]), float(last[2]))


func _fight_event(ev: StringName) -> void:
	var a: Node2D = _fighters[0]
	var b: Node2D = _fighters[1]
	match ev:
		&"walk":
			a.call("set_tag", "walk_f")
			b.call("set_tag", "walk_f")
		&"dash":
			a.call("set_tag", "dash_f", false)
			b.call("set_tag", "dash_f", false)
			_sfx.play(&"dash", -8.0)
		&"jump":
			a.call("set_tag", "jump", false)
			b.call("set_tag", "jump", false)
			_sfx.play(&"jump", -8.0)
		&"air_attack":
			a.call("set_tag", _moves[0][1], false)
			b.call("set_tag", _moves[1][1], false)
		&"clash":
			_impact(_mid() + Vector2(0, -50), 1.0, 16)
			_slow = 0.28
			_slow_until = 2.05
			_sfx.play(&"hit_heavy", -4.0)
			_arena.cheer(1.0)
		&"land":
			a.call("set_tag", "idle")
			b.call("set_tag", "idle")
			_sfx.play(&"land", -10.0)
		&"a_attack":
			a.call("set_tag", _moves[0][0], false)
		&"b_hit":
			b.call("set_tag", "nhe", false)
			_impact(b.position - _arena.position + Vector2(-18, -46), 0.45, 5)
			_sfx.play(&"hit_light", -6.0)
			_arena.cheer(0.5)
		&"b_attack":
			b.call("set_tag", _moves[1][1], false)
		&"a_hit":
			a.call("set_tag", "nang", false)
			_impact(a.position - _arena.position + Vector2(18, -50), 0.7, 9)
			_sfx.play(&"hit_heavy", -6.0)
			_arena.cheer(0.8)
		&"taunt":
			a.call("set_tag", "taunt", false)
			b.call("set_tag", "guard", false)
			_arena.cheer(0.6)
		&"heavy":
			a.call("set_tag", _moves[0][2], false)
			b.call("set_tag", _moves[1][1], false)
		&"freeze":
			_silhouette_target = 1.0
			_pose_speed = 0.04
			_punch = 1.0
			_sfx.play(&"super", -6.0)
		&"release":
			_released = true
			_silhouette_target = 0.0
			_pose_speed = 1.0
			_impact(_mid() + Vector2(0, -60), 1.3, 26)
			_sfx.play(&"hit_special", -4.0)
			_arena.cheer(1.0)
		&"back":
			a.call("set_tag", "walk_b")
			b.call("set_tag", "walk_b")


## Điểm giữa hai con gà (toạ độ sới).
func _mid() -> Vector2:
	return (_fighters[0].position + _fighters[1].position) * 0.5 - _arena.position


## Va chạm: chớp sáng, rung, đẩy ống kính, tia lửa toả tròn + lông gà (đỏ/đen/vàng) bay lả tả.
func _impact(at: Vector2, power: float, feathers: int) -> void:
	_flash = maxf(_flash, 0.55 * power)
	_shake = maxf(_shake, 7.0 * power)
	_punch = maxf(_punch, minf(1.0, power))
	for i in range(int(10 * power) + 4):
		var ang: float = _rng.randf() * TAU
		_particles.append({"p": at, "v": Vector2.from_angle(ang) * _rng.randf_range(120.0, 260.0) * power, "rot": ang,
			"spin": 0.0, "life": 0.28, "max": 0.28, "col": Color(1.0, 0.92, 0.55), "kind": &"spark"})
	var cols: Array[Color] = [Color(0.72, 0.16, 0.1), Color(0.12, 0.1, 0.12), Color(0.95, 0.7, 0.25), Color(0.5, 0.2, 0.08)]
	for i in range(feathers):
		var ang: float = _rng.randf_range(-PI, 0.0)
		var life: float = _rng.randf_range(1.6, 2.8)
		_particles.append({"p": at + Vector2(_rng.randf_range(-8, 8), _rng.randf_range(-8, 8)),
			"v": Vector2.from_angle(ang) * _rng.randf_range(40.0, 120.0), "rot": _rng.randf() * TAU,
			"spin": _rng.randf_range(-6.0, 6.0), "life": life, "max": life, "col": cols[i % cols.size()], "kind": &"feather"})


## Sau lưng hai con gà: lúc "đóng băng" có vầng mặt trời chiều lớn + tia nắng toả (nghệ thuật cắt bóng).
func _draw_fx_back() -> void:
	if _silhouette <= 0.01:
		return
	var c: Vector2 = _mid() + Vector2(0, -70)
	var k: float = _silhouette
	_fx_back.draw_rect(Rect2(c - Vector2(700, 420), Vector2(1400, 840)), Color(0.35, 0.1, 0.05, 0.45 * k))
	for i in range(18):
		var ang: float = TAU * float(i) / 18.0 + _shot_t * 0.15
		var tip: Vector2 = c + Vector2.from_angle(ang) * 520.0
		var side: Vector2 = Vector2.from_angle(ang + PI * 0.5) * 34.0
		_fx_back.draw_colored_polygon(PackedVector2Array([c, tip + side, tip - side]), Color(1.0, 0.75, 0.35, 0.10 * k))
	_fx_back.draw_circle(c, 150.0, Color(1.0, 0.55, 0.2, 0.3 * k))
	_fx_back.draw_circle(c, 112.0, Color(1.0, 0.75, 0.35, 0.7 * k))
	_fx_back.draw_circle(c, 92.0, Color(1.0, 0.92, 0.6, 1.0 * k))


## Trước hai con gà: tia lửa, lông bay, vệt tốc độ lúc đóng băng, chớp sáng va chạm.
func _draw_fx() -> void:
	for pt in _particles:
		var p: Vector2 = pt["p"]
		var a: float = clampf(float(pt["life"]) / float(pt["max"]), 0.0, 1.0)
		var col: Color = pt["col"]
		if pt["kind"] == &"spark":
			var v: Vector2 = pt["v"]
			_fx.draw_line(p, p - v * 0.04, Color(col, a), 2.0)
		else:
			var dir: Vector2 = Vector2.from_angle(float(pt["rot"]))
			var nrm := Vector2(-dir.y, dir.x)
			var poly := PackedVector2Array([p + dir * 5.0, p + nrm * 1.6, p - dir * 4.0, p - nrm * 1.6])
			_fx.draw_colored_polygon(poly, Color(col.lerp(Color(0.08, 0.04, 0.05), _silhouette), minf(1.0, a * 2.0)))
	if _silhouette > 0.01:
		var c: Vector2 = _mid() + Vector2(0, -60)
		for i in range(12):
			var y: float = c.y - 130.0 + float(i) * 24.0 + fmod(_shot_t * 400.0 + float(i) * 37.0, 24.0)
			_fx.draw_line(Vector2(c.x - 420.0, y), Vector2(c.x - 300.0 + float((i * 53) % 90), y), Color(1, 0.95, 0.8, 0.18 * _silhouette), 1.5)
			_fx.draw_line(Vector2(c.x + 420.0, y + 11.0), Vector2(c.x + 300.0 - float((i * 37) % 90), y + 11.0), Color(1, 0.95, 0.8, 0.18 * _silhouette), 1.5)
	if _flash > 0.0:
		var c2: Vector2 = _mid() + Vector2(0, -50)
		_fx.draw_circle(c2, 30.0 + (1.0 - _flash) * 90.0, Color(1, 1, 0.9, 0.5 * _flash))
		_fx.draw_rect(Rect2(c2 - Vector2(700, 400), Vector2(1400, 800)), Color(1, 0.97, 0.88, 0.35 * _flash * _flash))


func _draw_ui() -> void:
	var size: Vector2 = _ui.size
	if _sky > 0.0:
		_draw_sky(size)
	if _clouds > 0.0:
		_draw_clouds(size)
	# khung điện ảnh: hai dải đen trên/dưới
	_ui.draw_rect(Rect2(0, 0, size.x, BAR_H), Color.BLACK)
	_ui.draw_rect(Rect2(0, size.y - BAR_H, size.x, BAR_H), Color.BLACK)
	if _shot == Shot.FIGHT:
		# hạt phim + viền tối cho cảnh hồi ức
		var rng := RandomNumberGenerator.new()
		rng.seed = int(_shot_t * 12.0)
		for i in range(40):
			_ui.draw_rect(Rect2(rng.randf() * size.x, BAR_H + rng.randf() * (size.y - BAR_H * 2.0), 2, 2),
				Color(1, 0.95, 0.85, rng.randf_range(0.05, 0.18)))
	if _place != "" and _place_a > 0.0:
		# bảng tên công trình: dải giấy góc trái dưới dải đen trên
		var tw: float = UISkin.text_size(_place, UISkin.FS_BODY, true).x
		var plate := Rect2(Vector2(40.0 - (1.0 - _place_a) * 30.0, BAR_H + 22.0), Vector2(tw + 56.0, 46.0))
		_ui.draw_rect(plate, Color(0.06, 0.04, 0.03, 0.75 * _place_a))
		_ui.draw_rect(Rect2(plate.position, Vector2(6, plate.size.y)), Color(UISkin.GOLD, _place_a))
		UISkin.draw_text(_ui, Vector2(plate.position.x + 26.0, UISkin.baseline_in(plate.position.y, plate.size.y, UISkin.FS_BODY, true)),
			_place, UISkin.FS_BODY, Color(1.0, 0.95, 0.8, _place_a), true)


## Trời lúc mới hạ xuống: xanh đêm → hồng bình minh từ trên xuống (pixel bậc thang), tan dần.
func _draw_sky(size: Vector2) -> void:
	var bands: int = 12
	for b in range(bands):
		var u: float = float(b) / float(bands - 1)
		var c: Color = Color(0.05, 0.06, 0.18).lerp(Color(0.95, 0.62, 0.45), u)
		c.a = _sky * (1.0 - 0.35 * u)
		_ui.draw_rect(Rect2(0, size.y * float(b) / float(bands), size.x, ceilf(size.y / float(bands)) + 1.0), c)


## Mây pixel bay vụt lên (ống kính đang hạ xuống xuyên mây): khối chữ nhật bậc thang trắng / xám xanh.
func _draw_clouds(size: Vector2) -> void:
	var t: float = Time.get_ticks_msec() / 1000.0
	for k in range(26):
		var h: int = absi(hash(Vector2i(k, 5)))
		var w: float = 160.0 + float(h % 260)
		var speed: float = 260.0 + float((h / 7) % 300)
		var x: float = float(h % 1400) - 120.0
		var y: float = size.y + 200.0 - fposmod(float((h / 3) % 1000) + t * speed, size.y + 420.0)
		var a: float = _clouds * (0.55 + 0.4 * float(h % 3) / 2.0)
		var base := Color(0.96, 0.97, 1.0, a) if h % 4 else Color(0.78, 0.84, 0.95, a)
		var step: float = 8.0
		var rows: int = 5
		for r in range(rows):
			var inset: float = absf(float(r) - 2.0) * (w * 0.12)
			_ui.draw_rect(Rect2(Vector2(x + inset, y + float(r) * step * 3.0).snapped(Vector2(step, step)),
				Vector2(w - inset * 2.0, step * 3.0).snapped(Vector2(step, step))), base)


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and (event as InputEventKey).physical_keycode == KEY_ESCAPE:
		get_viewport().set_input_as_handled()
		skip()
		return
	super._unhandled_input(event)


## Bỏ qua cả đoạn (Esc / test).
func skip() -> void:
	skipped = true
	_next.emit()
