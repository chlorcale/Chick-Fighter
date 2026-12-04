extends SceneTree
@warning_ignore_start("integer_division") # chia nguyên có chủ ý (ô lưới, nhịp, frame…)

## Kiểm tra hình (chỉ công cụ – không phải test gameplay): vẽ MỌI frame của mỗi kit chiến kê qua đúng đường vẽ của game
## (FighterView trong trận, FighterView.Portrait ngoài trận, YardChicken sheet nhỏ) – không đồ và với từng món trang bị –
## rồi lưu contact sheet PNG để soi bằng mắt (gà có liền một khối, đồ có bám đúng thân frame-by-frame không).
## Cần GPU (không chạy --headless: renderer giả không vẽ gì):
##   godot --path . --rendering-driver opengl3 -s res://tools/art/render_fighter_contact.gd -- <thư mục ra> [kit] [món,...]
## Mỗi ảnh: <kit>_<món|none>_<R|L>.png – lưới 12 cột, mỗi ô 1 frame (1 px art = 1 px, nền xám xanh), thêm hàng
## Portrait/flip. Không đụng dữ liệu game.

const CELL := Vector2i(128, 112)
const COLS: int = 12
const BG := Color(0.36, 0.43, 0.36)

var _out: String = ""
var _colors: Dictionary = {}
var _suffix: String = ""


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	_out = args[0] if args.size() > 0 else "user://fighter_contact"
	DirAccess.make_dir_recursive_absolute(_out)
	var kits: Array = [&"rooster", &"dongtao"]
	if args.size() > 1 and args[1] != "all":
		kits = [StringName(args[1])]
	var items: Array = [&""]
	if args.size() > 2:
		for s in args[2].split(","):
			items.append(StringName(s) if s != "none" else &"")
	else:
		for id in GameState.ITEMS.keys():
			if FighterView.GEAR_UNIFORMS.has(StringName(GameState.ITEMS[id].get("slot", &""))):
				items.append(StringName(id))
	var flips: Array = [1, -1]
	if args.size() > 3:
		flips = [int(args[3])] if args[3] != "both" else [1, -1]
	# Tham số 5 (tuỳ chọn): màu lông JSON {"body":[h,s,v],...} + hậu tố tên ảnh.
	if args.size() > 4:
		_colors = JSON.parse_string(args[4])
		_suffix = args[5] if args.size() > 5 else "c"
	for kit in kits:
		for item in items:
			for facing in flips:
				await _render(kit, item, facing)
	quit(0)


func _side(kit: StringName, item: StringName) -> Dictionary:
	var side: Dictionary = {"breed": 2 if kit == &"dongtao" else 0, "kit": kit, "hue": 0.0, "sat": 1.0}
	if item != &"":
		var slot: StringName = StringName(GameState.ITEMS[item]["slot"])
		if slot == &"weapon":
			side["weapon"] = item
		else:
			side["gear"] = {slot: item}
	return side


func _render(kit: StringName, item: StringName, facing: int) -> void:
	var count: int = int(Moves.meta(kit)["count"])
	var rows: int = (count + COLS - 1) / COLS
	var vp := SubViewport.new()
	vp.size = Vector2i(COLS * CELL.x, rows * CELL.y)
	vp.transparent_bg = false
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	vp.canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_NEAREST
	root.add_child(vp)
	var bg := ColorRect.new()
	bg.color = BG
	bg.size = Vector2(vp.size)
	vp.add_child(bg)
	var side: Dictionary = _side(kit, item)
	var foot: Vector2 = FighterView.foot_for(kit)
	for f in range(1, count + 1):
		var holder := Node2D.new()
		var cx: float = float(((f - 1) % COLS) * CELL.x)
		var cy: float = float(((f - 1) / COLS) * CELL.y)
		# Gốc FighterView = chân; trong trận vẽ ×2 → ở đây thu 0,5 để 1 px art = 1 px ảnh.
		var x: float = cx + (foot.x if facing > 0 else float(CELL.x) - foot.x)
		holder.position = Vector2(x, cy + foot.y)
		holder.scale = Vector2(0.5, 0.5)
		vp.add_child(holder)
		var view := FighterView.new()
		view.kit = kit
		view.hue = 0.0
		view.colors = _colors
		view.gear = FighterView.gear_items(side)
		view.facing = facing
		view.ground_y = cy + foot.y
		holder.add_child(view)
		view.set_frame(f)
	for i in range(4):
		await process_frame
	await RenderingServer.frame_post_draw
	var img: Image = vp.get_texture().get_image()
	var name: String = "%s_%s_%s%s.png" % [kit, String(item) if item != &"" else "none", "R" if facing > 0 else "L",
		("_" + _suffix) if _suffix != "" else ""]
	img.save_png(_out.path_join(name))
	print("wrote ", name)
	vp.queue_free()
	await process_frame
