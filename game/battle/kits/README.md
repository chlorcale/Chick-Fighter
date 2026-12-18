# Bộ chiêu (kit) – định dạng file `kit_<id>.gd`

Mỗi giống gà dùng một kit (`game/data/breeds.gd` → khóa `kit`). Kit cũ `rooster` (Moves.TABLE) và `dongtao`
(`game/battle/kit_dongtao.gd`) viết sẵn trong `moves.gd`; các kit mới là một file `kit_<id>.gd` (extends RefCounted)
chỉ chứa hằng số. `Moves.kit(id)` gộp `Moves.KIT_DEFAULTS` ← `DEF`, tải sheet/mask, gắn `TABLE`, `COMMANDS`,
`MOVE_LIST`, `COMBOS`, `ANIMS`. Sprite: `game/art/fighters/<id>_sheet.png` + `<id>.json` + `<id>_mask.png`
(`tools/art/build_fighter_sheet.py <file.aseprite> <id> game/art/fighters --native`).

Đo hộp va chạm: `python tools/art/kit_boxes.py <id> [tag…]` in khung bao từng frame theo toạ độ trận
(gốc ở chân, ×scale, nhìn phải, y âm là lên). Kiểm tra: `godot --headless --path . --fixed-fps 60
-s res://tests/game/run_kits_smoke.gd -- kits=<id>`.

## DEF
| khóa | ý nghĩa |
|---|---|
| `sheet_path`, `mask_path`, `meta` | đường dẫn res:// tới sheet, mask, json |
| `foot` | Vector2 – điểm chân chạm đất trong ô (px art); gốc lật hướng |
| `scale` | px art → px trận (mặc định 2; Gà trụi lông vẽ ×1,75 nên 1,2) |
| `body_scale` | thu nhỏ thêm (gà tre 0,9) |
| `x_comp` | bù x (px art) cho các tag nằm/té nếu art vẽ lệch |
| `hurt_stand`, `hurt_crouch`, `hurt_air` | Rect2 thân (px trận, gốc chân) |
| `push_half` | nửa bề ngang pushbox |
| `can_jump`, `can_crouch`, `can_dash`, `air_jumps` | khả năng di chuyển; `air_jumps` = 1 → nhảy kép |
| `te_ticks`, `wake_ticks`, `wake_invuln`, `wake_armor` | ≈ tổng tick tag TE / DUNG, bất tử khi dậy, giáp khi dậy |
| `vang_fly_last`, `vang_land`, `vang_land_ticks` | chỉ số frame (0-based) trong tag VANG: frame bay cuối, [đầu, cuối] tiếp đất |
| `guard_all_heights`, `guard_cost_mult`, `guard_push` | Thiết Giáp kiểu Đông Tảo |
| `taunt` / `taunts` | id đòn khiêu khích (S+H) / {"L"|"M"|"H": id} cho S+L, S+M, S+H |
| `portrait` | Rect2 vùng đầu gà trong frame 1 (px sheet) – ảnh mặt trên HUD |
| `heavy_k`, `helmet` | đòn K mà vũ khí Quạt lông/Nón bảo hiểm biến đổi; spec Húc Nón {tag, active, dmg, kb, box, speed} |
| `aura_color` | màu bóng mờ khi lướt/đạp |
| `tut_combo` | chữ combo 3 đòn cho bài tập (mặc định: combo đầu trong `COMBOS`) |
| `ai_roles` | vai trò AI → [nút, hướng]: nút `EnemyAI.L/M/H/S` (=InputBits LIGHT/HEAVY/SPECIAL/ACTION_H), hướng `""`/`fwd`/`back`/`down`/`motion_super` |
| `ai_moves` | vai trò → id đòn (jab, mid, heavy, low, sweep, anti_air, rush, projectile, super; tuỳ chọn quake, counter) |
| `ai_routes` | combo AI: [[vai trò…], vạch cần, tier tối thiểu] – mỗi bước phải là cancel hợp lệ |

## ANIMS
`idle, walk_f, walk_b, guard, guard_hit, nhe, nang, te, nam, vang, dung, taunt` (bắt buộc) và tuỳ chọn
`jump` (chọn frame theo vận tốc dọc), `jump2` (nhảy lần hai), `dash_f`, `dash_b`, `crouch` = [tag, chỉ số frame].

## TABLE – một đòn
`name, tag, cat` (L | M | H | SP | SUPER | TAUNT), `hits`, `cancel` (nhóm được nối khi đã chạm; "JUMP" = nhảy hủy).
Mọi chỉ số frame là **0-based trong tag**.

Một nhịp trong `hits`: `frames` (các frame có hitbox), `dmg` (hệ số = dmg/10 × (ATK−DEF)), `react` (`nhe` | `nang` |
`te` ngã | `vang` hất văng), `level` (`Level.MID/HIGH/LOW` – dùng enum của kit, cùng giá trị 0/1/2), `kb`, `hitstop`,
`box` (Rect2 px trận), tuỳ chọn `launch`, `loop` (reset mỗi vòng loop/hold), `ground_only`, `counter_only`,
`fx` ("quake" | "shock"), `burn` {ticks, every, dmg}, `mental` {drain (tỉ lệ thanh nộ), ticks, text}, `stop` (tick đứng
hình), `pull_in` (kéo về phía người đánh), `no_limb` (hộp dài không tạo "chân vươn ra" cho đối thủ đánh trúng –
tự bật với đòn có `beam`).

Khóa đòn tuỳ chọn:
- `cost` (vạch nộ), `freeze_text` (dừng hình + chữ), `unblockable`, `invuln` [từ, đến], `armor` [từ, đến] + `armor_hits`
- `loop` [từ, đến, vòng] – bấm S liên tục để lặp; `hold` [từ, đến, vòng] – GIỮ S để lặp (laze, phun lửa)
- `run` {frames, speed, max_loops, stop_dist} – lao tới (Húc Trâu); `slide` [[từ, đến, px/tick]…] – trượt theo frame (âm = lùi)
- `counter` [từ, đến] + `active` + `whiff_hold` – bắt đòn rồi đánh trả (nhịp `counter_only`)
- `pull` [từ, đến] – hút đối thủ vào; `air` – đòn trên không (hết khi chạm đất); `dive` {frame, vy, px} – đạp chúc
- `crouch`, `squash` – đòn cúi; `chain_next` – bấm lại cùng nút trong chuỗi thì thành đòn này (Mổ Nhanh → Mổ Đôi)
- `proj` [spec…] – đạn (xem `BattleDirector._spawn_spec`): frame, kind, tag | draw (bullet, egg, fire, water, wind, note,
  pebble, feather, chick, lasso, dynamite), offset, vel, gravity, life, hits, every, half, count, spread_y, solo, dmg,
  react, level, kb, hitstop, launch, burn, mental, stop, pull_in, last {…}, burst {radius, dmg, react, kb, launch},
  cut {frame, rect, flip} – vẽ bằng hình cắt từ một frame của sheet (lính gà con của Gà tre trắng)
- `beam` {frames, y, x0, color, width} – vẽ tia tới mép sân (hitbox vẫn là `hits` với box dài); thêm `range`, `start`,
  `grow` thì tia mọc dần từ `start` px (tính từ chân) thêm `grow` px/tick tới tối đa `range` px, và hộp dài của `hits`
  bị cắt theo đầu tia (laze của Gà trụi lông)
- `screen_fx` {frames, kind, flash?} – hiệu ứng phủ toàn màn hình dưới người ra chiêu ("time_stop" tím + vệt dọc,
  "dead_eye" viền tối đỏ, "inferno" đỏ sậm + lửa hắt + tàn lửa) – thay cho nền hiệu ứng vẽ trong ô sheet (đã xoá bằng
  tools/art/strip_cell_fx.py); `flash`: frame chớp sáng cả màn hình (1 lần mỗi khi vào frame đó)
- `self_buff` {frame, heal, guard}; `gain_frame` + `gain_ratio` + `taunt_text` + `mental` cho TAUNT; `no_aura`

## COMMANDS
`{"S": [luật…], "H": […], "M": […], "L": […]}` – luật đầu tiên khớp thắng: `move`, `air` (true: chỉ khi đang nhảy),
`motion` (các bước hướng numpad tương đối: 6 tiến, 4 lùi, 2 xuống, 3 xuống-tiến…) + `window`, `dir` (`down` `back`
`fwd` `neutral` `down_back` `down_fwd`), `bars`. Luật không điều kiện = mặc định. Nút: J = L, K = M, L = H, H = S.
Khiêu khích (S + nút) chỉ nhận khi hai nút được BẤM cách nhau ≤ 4 tick – nút còn giữ từ đòn trước không tính.
Siêu chiêu nên nhận cả `motion_super` của AI: ↓↘→↓↘→ = `[[2, 1], [3, 6], [2, 1], [3, 6]]` window 40.
