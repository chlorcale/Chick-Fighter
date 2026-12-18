extends RefCounted

## BẢNG MỤC TIÊU ACT 2 + manh mối gà chín cựa + "thua thì phải biết vì sao" (owner duyệt 2026-12-14).
## Thay câu "không biết làm gì thì ấn M" bằng bảng 3 tầng:
##   ★ việc chính – vòng Liên tỉnh kế tiếp: đối thủ, tối nào, còn mấy ngày (chưa đăng ký thì: đi đăng ký)
##   ✓/□ đề bài chuẩn bị cho đối thủ đó (game/data/act2_arc.gd) + bài học trận thua gần nhất
##   ○ việc phụ – quest hàng xóm đang nhận
## Quy tắc Act 2 giữ nguyên: KHÔNG tự vẽ đường. Mỗi dòng mang id mục tiêu; người chơi bấm vào dòng (world.gd) hoặc
## chọn chỗ trên bản đồ M thì mới hiện đường đi.
## Dữ liệu lưu ở LifeState.arc (xem life_state.gd). Toàn hàm tĩnh.

const Arc := preload("res://game/data/act2_arc.gd")
const LifeState := preload("res://game/sim/life_state.gd")
const Tournaments := preload("res://game/data/tournaments.gd")
const Calendar := preload("res://game/data/calendar.gd")
const Neighbours := preload("res://game/story/neighbours.gd")
const Mutations := preload("res://game/data/mutations.gd")

const TID: StringName = &"lien_tinh"
const VENUE: StringName = &"arena_lien_tinh"
const MAIN_MARK: String = "★"
const DONE_MARK: String = "✓"
const TODO_MARK: String = "□"
const SIDE_MARK: String = "○"
const PRACTICE_NAMES: Dictionary = {"heavy": "đòn nặng", "low": "đòn thấp", "air": "đòn trên không",
	"special": "chiêu đặc biệt", "any": "đòn"}


## Bảng hiện khi Act 2 đã mở và chưa vô địch Liên tỉnh.
static func active() -> bool:
	return LifeState.finale_act1 and not GameState.is_champion(TID)


## Id đối thủ vòng Liên tỉnh kế tiếp (chưa đăng ký: đối thủ vòng 1); "" khi đã vô địch.
static func rival_id() -> String:
	var rounds: Array = Tournaments.rounds(TID)
	if rounds.is_empty() or GameState.is_champion(TID):
		return ""
	return String(rounds[clampi(GameState.league_round(TID), 0, rounds.size() - 1)])


static func rival(id: String) -> Dictionary:
	return Arc.RIVALS.get(id, {})


# =================================================================== đếm (sân tập, giao hữu)

static func tag_count(tag: String) -> int:
	return int((LifeState.arc.get("tags", {}) as Dictionary).get(tag, 0))


static func spar_count() -> int:
	return int(LifeState.arc.get("spar", 0))


## Cộng số đòn trúng ở sân tập theo loại (battle_director gửi {"heavy": n, …}); "any" = tổng.
static func record_practice(tags: Dictionary) -> void:
	var all: Dictionary = LifeState.arc.get("tags", {})
	var total: int = 0
	for tag in tags:
		if String(tag) == "any":
			continue
		all[String(tag)] = int(all.get(String(tag), 0)) + int(tags[tag])
	total = int(tags.get("any", 0))
	all["any"] = int(all.get("any", 0)) + total
	LifeState.arc["tags"] = all


static func record_spar() -> void:
	LifeState.arc["spar"] = spar_count() + 1


## Mốc đếm của vòng hiện tại: bài tập tính từ khi gặp đối thủ này. Gọi lười – đổi đối thủ thì chụp mốc mới.
static func ensure_base() -> void:
	var rid: String = rival_id()
	var base: Dictionary = LifeState.arc.get("base", {})
	if String(base.get("rid", "-")) == rid:
		return
	LifeState.arc["base"] = {"rid": rid, "tags": (LifeState.arc.get("tags", {}) as Dictionary).duplicate(), "spar": spar_count()}


# =================================================================== đề bài

static func min_mutation_cost() -> int:
	var best: int = 0
	for id in Mutations.MUTATIONS:
		var c: int = Mutations.cost(id)
		if best == 0 or c < best:
			best = c
	return maxi(best, 1)


## Tiến độ hiện tại của một đề bài (so với task.n). Bài sân tập / giao hữu đếm từ mốc của task ("base") hoặc mốc vòng.
static func progress(task: Dictionary) -> int:
	var c: Dictionary = GameState.active_chicken()
	match String(task.get("type", "")):
		"level":
			return GameState.level
		"gear":
			return 1 if StringName((c.get("gear", {}) as Dictionary).get(StringName(String(task.get("slot", ""))), &"")) != &"" else 0
		"mutation":
			return (c.get("mutations", []) as Array).size()
		"practice":
			var tag: String = String(task.get("tag", "any"))
			var since: int = int(task["base"]) if task.has("base") else \
				int(((LifeState.arc.get("base", {}) as Dictionary).get("tags", {}) as Dictionary).get(tag, 0))
			return maxi(0, tag_count(tag) - since)
		"spar":
			var since_spar: int = int(task["base"]) if task.has("base") else int((LifeState.arc.get("base", {}) as Dictionary).get("spar", 0))
			return maxi(0, spar_count() - since_spar)
	return 0


static func task_done(task: Dictionary) -> bool:
	return progress(task) >= int(task.get("n", 1))


## Chữ một dòng đề bài, kèm tiến độ khi chưa xong ("(2/5)", "(đang Lv5)", "(cần 6 Biotech · có 4)").
static func task_text(task: Dictionary) -> String:
	var text: String = String(task.get("text", ""))
	if task_done(task):
		return text
	var n: int = int(task.get("n", 1))
	match String(task.get("type", "")):
		"level":
			return "%s (đang Lv%d)" % [text, GameState.level]
		"mutation":
			return "%s (cần %d Biotech · có %d)" % [text, min_mutation_cost(), GameState.biotech]
		"practice", "spar":
			return "%s (%d/%d)" % [text, progress(task), n]
	return text


## Chỗ đi làm đề bài (bấm dòng trên bảng mới vẽ đường): sân tập/chuồng → nhà; đồ → tiệm Cô Ba; đột biến → nhà nếu đủ
## Biotech, không thì trường THPT; giao hữu → sới Liên tỉnh.
static func task_target(task: Dictionary) -> StringName:
	match String(task.get("type", "")):
		"gear":
			return &"co_ba"
		"mutation":
			return &"home" if GameState.biotech >= min_mutation_cost() else &"thpt"
		"practice", "level":
			return &"home"
		"spar":
			return VENUE
	return &""


static func prep_tasks(rid: String = "") -> Array:
	return rival(rid if rid != "" else rival_id()).get("prep", [])


# =================================================================== bảng

## [[chữ, id mục tiêu], …]; dòng đầu là việc chính ★. days/day_name: còn mấy ngày tới vòng kế + tên thứ (StoryLife
## tính bằng StoryLeagues.days_until_round – file này không phụ thuộc StoryLeagues).
static func board(days: int, day_name: String) -> Array:
	var out: Array = []
	var rid: String = rival_id()
	if rid == "":
		return out
	ensure_base()
	var opp: Dictionary = GameState.Opponents.OPPONENTS.get(rid, {})
	var r: int = GameState.league_round(TID)
	var n: int = Tournaments.round_count(TID)
	if r < 0:
		var fee: int = int(Tournaments.info(TID)["entry"]["fee"])
		var money: String = "" if GameState.money >= fee else " – cần %s lệ phí" % GameState.money_text(fee)
		out.append(["%s Đăng ký giải Liên tỉnh (sới phía đông) · vòng 1 gặp %s%s" % [MAIN_MARK, String(opp.get("owner", "?")), money], VENUE])
	else:
		var when: String = "tối nay, 18:00–22:00" if days == 0 else "còn %d ngày" % days
		var stage: String = "Chung kết" if r == n - 1 else ("Bán kết" if r == n - 2 else "Vòng %d" % (r + 1))
		out.append(["%s %s – %s · tối %s (%s)" % [MAIN_MARK, stage, String(opp.get("owner", "?")), day_name, when], VENUE])
	for task in prep_tasks(rid):
		out.append(["%s %s" % [DONE_MARK if task_done(task) else TODO_MARK, task_text(task)], task_target(task)])
	var loss: Dictionary = LifeState.arc.get("loss", {})
	if String(loss.get("rid", "")) == rid and loss.has("task"):
		var t: Dictionary = loss["task"]
		out.append(["%s Rút kinh nghiệm: %s" % [DONE_MARK if task_done(t) else TODO_MARK, task_text(t)], task_target(t)])
	var side: Array = side_task()
	if not side.is_empty():
		out.append(["%s Việc phụ: %s" % [SIDE_MARK, String(side[0])], side[1]])
	return out


## Việc phụ: bước hiện tại của quest hàng xóm đang nhận (cái nhận sớm nhất). [] nếu không có.
static func side_task() -> Array:
	var best: String = ""
	var best_day: int = 1 << 30
	for qid in LifeState.active_quests():
		var d: int = int(LifeState.quest(qid).get("day", 0))
		if d < best_day:
			best_day = d
			best = qid
	if best == "":
		return []
	var info: Dictionary = Neighbours.quest_info(best)
	var steps: Array = info.get("steps", [])
	var step: int = clampi(int(LifeState.quest(best).get("step", 0)), 0, maxi(steps.size() - 1, 0))
	if steps.is_empty():
		return [String(info.get("name", best)), &""]
	return [String(steps[step].get("text", info.get("name", best))), StringName(steps[step].get("target", &""))]


# =================================================================== manh mối gà chín cựa

static func clues() -> Array:
	return LifeState.arc.get("clues", [])


static func has_clue(id: String) -> bool:
	return clues().has(id)


## Ghi một mảnh; false nếu đã có / id lạ.
static func give_clue(id: String) -> bool:
	if id == "" or not Arc.CLUES.has(id) or has_clue(id):
		return false
	var all: Array = clues().duplicate()
	all.append(id)
	LifeState.arc["clues"] = all
	return true


static func clue_info(id: String) -> Dictionary:
	return Arc.CLUES.get(id, {})


## Số thứ tự mảnh (1–4) trong CLUE_ORDER.
static func clue_number(id: String) -> int:
	return Arc.CLUE_ORDER.find(id) + 1


static func rival_seen(rid: String) -> bool:
	return (LifeState.arc.get("seen", []) as Array).has(rid)


static func mark_rival_seen(rid: String) -> void:
	var seen: Array = (LifeState.arc.get("seen", []) as Array).duplicate()
	if not seen.has(rid):
		seen.append(rid)
	LifeState.arc["seen"] = seen


# =================================================================== thua thì phải biết vì sao

## Đọc thống kê trận (BattleDirector._result()["stats"]) → {"tag", "text", "task"} – lý do thua chính + một đề bài
## sửa lỗi. my_lv/opp_lv: cấp hai con (thua sức thì nói thẳng).
static func analyse(stats: Dictionary, my_lv: int, opp_lv: int) -> Dictionary:
	var taken: int = int(stats.get("taken", 0))
	var landed: int = int(stats.get("landed", 0))
	var low: int = int(stats.get("taken_low", 0))
	var air: int = int(stats.get("taken_air", 0))
	var breaks: int = int(stats.get("guard_breaks", 0))
	var countered: int = int(stats.get("countered", 0))
	var blocks: int = int(stats.get("blocks", 0))
	if opp_lv - my_lv >= 2:
		var lv: int = mini(opp_lv - 1, GameState.level_cap())
		return {"tag": "level", "text": "Gà mình Lv%d, gà nó Lv%d – thua sức. Luyện thêm rồi đá lại." % [my_lv, opp_lv],
			"task": {"type": "level", "n": lv, "text": "Luyện gà lên Lv%d" % lv}}
	if breaks >= 2:
		return {"tag": "guard", "text": "Bị PHÁ THỦ %d lần – đỡ hoài thì vỡ. Đỡ vài đòn rồi lùi ra hoặc phản liền." % breaks,
			"task": {"type": "practice", "tag": "heavy", "n": 5, "text": "Tập đòn nặng ở sân tập (đỡ xong phản liền)"}}
	if low >= 3 and low * 3 >= taken:
		return {"tag": "low", "text": "Ăn %d đòn thấp – đứng đỡ hổng chặn được đòn thấp, phải giữ lùi + ngồi (S)." % low,
			"task": {"type": "practice", "tag": "low", "n": 5, "text": "Tập đòn thấp ở sân tập (quen tầm thấp)"}}
	if air >= 3 and air * 10 >= taken * 3:
		return {"tag": "air", "text": "Bị nhảy vô đánh từ trên %d lần – canh nó nhảy thì đánh chặn." % air,
			"task": {"type": "practice", "tag": "air", "n": 5, "text": "Tập đòn trên không ở sân tập (đánh chặn)"}}
	if bool(stats.get("gauge_full", false)) and int(stats.get("specials", 0)) == 0:
		return {"tag": "special", "text": "Thanh nộ đầy mà cả trận hổng xài chiêu đặc biệt lần nào.",
			"task": {"type": "practice", "tag": "special", "n": 5, "text": "Tập chiêu đặc biệt ở sân tập"}}
	if countered >= 2:
		return {"tag": "counter", "text": "Bị PHẢN ĐÒN %d lần – đánh liều vô lúc nó thủ thế. Đổi nhịp, nhử rồi mới đánh." % countered,
			"task": {"type": "practice", "tag": "any", "n": 12, "text": "Tập một buổi đủ ở sân tập, đổi nhiều chiêu"}}
	if blocks == 0 and taken >= 6:
		return {"tag": "block", "text": "Cả trận hổng đỡ đòn nào – giữ nút lùi (A/D ngược hướng) là đỡ được.",
			"task": {"type": "spar", "n": 1, "text": "Đá giao hữu một keo, tập giữ lùi để đỡ"}}
	if taken >= 4 and landed * 2 < taken:
		return {"tag": "trade", "text": "Trúng có %d đòn mà ăn tới %d đòn – thủ nhiều mà hổng đánh trả." % [landed, taken],
			"task": {"type": "practice", "tag": "heavy", "n": 5, "text": "Tập đòn nặng ở sân tập (đỡ xong phản liền)"}}
	return {"tag": "close", "text": "Thua sát nút – đá lại là có cửa. Nhớ lời Chú Tư dặn về thói quen của nó.",
		"task": {"type": "spar", "n": 1, "text": "Đá giao hữu một keo cho nóng tay"}}


## Ghi bài học trận thua Liên tỉnh vào bảng (đề bài đếm từ bây giờ).
static func note_loss(note: Dictionary) -> void:
	var rec: Dictionary = note.duplicate(true)
	rec["rid"] = rival_id()
	var task: Dictionary = rec.get("task", {})
	match String(task.get("type", "")):
		"practice":
			task["base"] = tag_count(String(task.get("tag", "any")))
		"spar":
			task["base"] = spar_count()
	rec["task"] = task
	LifeState.arc["loss"] = rec


static func clear_loss() -> void:
	LifeState.arc.erase("loss")
