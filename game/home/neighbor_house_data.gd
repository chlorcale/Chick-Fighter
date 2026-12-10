extends RefCounted

## TỰ SINH bởi tools/art/build_neighbor_house.py từ NhaKeBen_VuonRau.aseprite + CayTrong_GiaiDoan.aseprite –
## ĐỪNG SỬA TAY. Toạ độ = px ảnh = px thế giới (gốc 0,0 góc trên trái). Ảnh trong res://game/art/home/neighbor/

const ART: String = "res://game/art/home/neighbor/"
const SIZE: Vector2i = Vector2i(912, 592)
## Vùng có nét vẽ (bỏ nền tối ngoài nhà) – camera không ra ngoài vùng này.
const CONTENT: Rect2i = Rect2i(32, 40, 880, 536)
const FLOOR_SORT: int = -100000
## Chiều cao bóng người mẫu 06_Guide (px) – người chơi phóng cho khớp.
const GUIDE_HEIGHT: int = 57
## Đồ vật y-sort: pos = góc trên trái, sort = gốc y-sort (FLOOR_SORT = sát nền).
const OBJECTS: Array[Dictionary] = [
	{"name": "bui_co_5", "tex": "floor_bui_co_5.png", "pos": Vector2(603, 425), "size": Vector2(23, 13), "sort": -100000},
	{"name": "hang_rao_tre_tren", "tex": "obj_hang_rao_tre_tren.png", "pos": Vector2(578, 52), "size": Vector2(314, 36), "sort": 88},
	{"name": "gian_bau_cot_sau", "tex": "obj_gian_bau_cot_sau.png", "pos": Vector2(612, 72), "size": Vector2(259, 62), "sort": 134},
	{"name": "hang_rao_tre_trai_tren", "tex": "obj_hang_rao_tre_trai_tren.png", "pos": Vector2(574, 80), "size": Vector2(14, 70), "sort": 150},
	{"name": "tu_vai_khung_sat", "tex": "obj_tu_vai_khung_sat.png", "pos": Vector2(150, 64), "size": Vector2(60, 114), "sort": 178},
	{"name": "ke_tivi_crt", "tex": "obj_ke_tivi_crt.png", "pos": Vector2(210, 90), "size": Vector2(66, 88), "sort": 178},
	{"name": "cay_nuoc_binh_20l", "tex": "obj_cay_nuoc_binh_20l.png", "pos": Vector2(278, 114), "size": Vector2(24, 66), "sort": 180},
	{"name": "tu_lanh", "tex": "obj_tu_lanh.png", "pos": Vector2(378, 83), "size": Vector2(44, 97), "sort": 180},
	{"name": "ke_inox_bep_gas", "tex": "obj_ke_inox_bep_gas.png", "pos": Vector2(302, 107), "size": Vector2(84, 75), "sort": 182},
	{"name": "gian_bau_cot_truoc_day_leo", "tex": "obj_gian_bau_cot_truoc_day_leo.png", "pos": Vector2(612, 120), "size": Vector2(259, 62), "sort": 182},
	{"name": "lu_nuoc_hien", "tex": "obj_lu_nuoc_hien.png", "pos": Vector2(531, 163), "size": Vector2(38, 41), "sort": 204},
	{"name": "chau_rua_mat", "tex": "obj_chau_rua_mat.png", "pos": Vector2(439, 168), "size": Vector2(34, 42), "sort": 210},
	{"name": "ghe_nhua_xanh_4", "tex": "obj_ghe_nhua_xanh_4.png", "pos": Vector2(266, 206), "size": Vector2(22, 28), "sort": 234},
	{"name": "giuong_go_chan_xanh", "tex": "obj_giuong_go_chan_xanh.png", "pos": Vector2(44, 126), "size": Vector2(98, 114), "sort": 240},
	{"name": "ghe_nhua_hien", "tex": "obj_ghe_nhua_hien.png", "pos": Vector2(528, 214), "size": Vector2(22, 28), "sort": 242},
	{"name": "quat_dung", "tex": "obj_quat_dung.png", "pos": Vector2(157, 196), "size": Vector2(26, 50), "sort": 246},
	{"name": "ban_go_nho_binh_thuy", "tex": "obj_ban_go_nho_binh_thuy.png", "pos": Vector2(480, 199), "size": Vector2(42, 59), "sort": 258},
	{"name": "gio_rau_vua_hai", "tex": "obj_gio_rau_vua_hai.png", "pos": Vector2(841, 238), "size": Vector2(34, 27), "sort": 265},
	{"name": "ghe_nhua_do_1", "tex": "obj_ghe_nhua_do_1.png", "pos": Vector2(212, 240), "size": Vector2(22, 28), "sort": 268},
	{"name": "ghe_nhua_do_2", "tex": "obj_ghe_nhua_do_2.png", "pos": Vector2(296, 244), "size": Vector2(22, 28), "sort": 272},
	{"name": "ban_nhua_xanh", "tex": "obj_ban_nhua_xanh.png", "pos": Vector2(236, 232), "size": Vector2(58, 50), "sort": 282},
	{"name": "vong_luoi_nhieu_mau", "tex": "obj_vong_luoi_nhieu_mau.png", "pos": Vector2(449, 265), "size": Vector2(110, 30), "sort": 295},
	{"name": "nguong_cua_hong", "tex": "obj_nguong_cua_hong.png", "pos": Vector2(424, 240), "size": Vector2(8, 64), "sort": -100000},
	{"name": "ghe_nhua_do_3", "tex": "obj_ghe_nhua_do_3.png", "pos": Vector2(250, 284), "size": Vector2(22, 28), "sort": 312},
	{"name": "cot_hien_trai", "tex": "obj_cot_hien_trai.png", "pos": Vector2(442, 226), "size": Vector2(14, 92), "sort": 318},
	{"name": "cot_hien_phai", "tex": "obj_cot_hien_phai.png", "pos": Vector2(554, 226), "size": Vector2(14, 92), "sort": 318},
	{"name": "chau_kieng_cua", "tex": "obj_chau_kieng_cua.png", "pos": Vector2(192, 307), "size": Vector2(29, 39), "sort": 346},
	{"name": "ban_tho_ong_dia_than_tai", "tex": "obj_ban_tho_ong_dia_than_tai.png", "pos": Vector2(44, 302), "size": Vector2(42, 48), "sort": 350},
	{"name": "nguong_cua_chinh", "tex": "obj_nguong_cua_chinh.png", "pos": Vector2(120, 352), "size": Vector2(64, 8), "sort": -100000},
	{"name": "bu_nhin_non_la", "tex": "obj_bu_nhin_non_la.png", "pos": Vector2(846, 301), "size": Vector2(42, 67), "sort": 368},
	{"name": "bac_tam_cap_cua_chinh", "tex": "obj_bac_tam_cap_cua_chinh.png", "pos": Vector2(115, 360), "size": Vector2(74, 24), "sort": -100000},
	{"name": "than_bui_chuoi", "tex": "obj_than_bui_chuoi.png", "pos": Vector2(856, 398), "size": Vector2(20, 42), "sort": 440},
	{"name": "ga_mai_nha_ben_qua", "tex": "obj_ga_mai_nha_ben_qua.png", "pos": Vector2(700, 452), "size": Vector2(17, 16), "sort": 468},
	{"name": "cuoc_dung", "tex": "obj_cuoc_dung.png", "pos": Vector2(714, 474), "size": Vector2(14, 54), "sort": 528},
	{"name": "lu_nuoc_tuoi", "tex": "obj_lu_nuoc_tuoi.png", "pos": Vector2(671, 491), "size": Vector2(38, 41), "sort": 532},
	{"name": "sot_ban_rau_bang_gia", "tex": "obj_sot_ban_rau_bang_gia.png", "pos": Vector2(812, 470), "size": Vector2(58, 68), "sort": 538},
	{"name": "gieng_nuoc", "tex": "obj_gieng_nuoc.png", "pos": Vector2(596, 468), "size": Vector2(66, 69), "sort": 537},
	{"name": "hang_rao_tre_trai_duoi", "tex": "obj_hang_rao_tre_trai_duoi.png", "pos": Vector2(574, 362), "size": Vector2(14, 196), "sort": 558},
	{"name": "thung_tuoi", "tex": "obj_thung_tuoi.png", "pos": Vector2(674, 532), "size": Vector2(28, 24), "sort": 556},
	{"name": "hang_rao_tre_phai", "tex": "obj_hang_rao_tre_phai.png", "pos": Vector2(884, 80), "size": Vector2(14, 492), "sort": 572},
	{"name": "hang_rao_tre_duoi_trai", "tex": "obj_hang_rao_tre_duoi_trai.png", "pos": Vector2(578, 540), "size": Vector2(142, 36), "sort": 576},
	{"name": "hang_rao_tre_duoi_phai", "tex": "obj_hang_rao_tre_duoi_phai.png", "pos": Vector2(776, 540), "size": Vector2(118, 36), "sort": 576},
	{"name": "cong_tre_vuon", "tex": "obj_cong_tre_vuon.png", "pos": Vector2(722, 534), "size": Vector2(54, 42), "sort": 576},
]
## Lớp trên (mái hiên, dây phơi đồ, giàn bầu, lá chuối): làm trong khi người chơi đứng dưới.
const ABOVE: Array[Dictionary] = [
	{"name": "day_phoi_do", "tex": "above_day_phoi_do.png", "pos": Vector2(426, 153), "size": Vector2(166, 33)},
	{"name": "mai_ngoi_hien", "tex": "above_mai_ngoi_hien.png", "pos": Vector2(423, 130), "size": Vector2(166, 20)},
	{"name": "gian_bau_mai_la_trai_bau", "tex": "above_gian_bau_mai_la_trai_bau.png", "pos": Vector2(604, 76), "size": Vector2(274, 72)},
	{"name": "la_bui_chuoi", "tex": "above_la_bui_chuoi.png", "pos": Vector2(824, 368), "size": Vector2(88, 37)},
]
## Ô đất trồng rau (07_Interact/vung_dat_trong_rau_32px): PLOT_ROWS luống × PLOT_COLS ô, hàng trên→dưới, trái→phải.
const PLOT_ROWS: int = 3
const PLOT_COLS: int = 7
const PLOTS: Array[Rect2i] = [
	Rect2i(608, 224, 32, 32), Rect2i(640, 224, 32, 32), Rect2i(672, 224, 32, 32), Rect2i(704, 224, 32, 32), Rect2i(736, 224, 32, 32), Rect2i(768, 224, 32, 32), Rect2i(800, 224, 32, 32),
	Rect2i(608, 320, 32, 32), Rect2i(640, 320, 32, 32), Rect2i(672, 320, 32, 32), Rect2i(704, 320, 32, 32), Rect2i(736, 320, 32, 32), Rect2i(768, 320, 32, 32), Rect2i(800, 320, 32, 32),
	Rect2i(608, 416, 32, 32), Rect2i(640, 416, 32, 32), Rect2i(672, 416, 32, 32), Rect2i(704, 416, 32, 32), Rect2i(736, 416, 32, 32), Rect2i(768, 416, 32, 32), Rect2i(800, 416, 32, 32),
]
## Vùng tương tác (07_Interact): đứng trong vùng là bấm E được.
const HAMMOCK_ZONES: Array[Rect2i] = [Rect2i(452, 258, 102, 66)]
const SALE_ZONES: Array[Rect2i] = [Rect2i(806, 462, 68, 84)]
const WATER_ZONES: Array[Rect2i] = [Rect2i(526, 154, 50, 60), Rect2i(590, 460, 114, 90)]
const EXIT_ZONES: Array[Rect2i] = [Rect2i(120, 356, 64, 18), Rect2i(728, 556, 42, 20)]
## Cây trồng: crops/crops.png – hàng = CROP_ROW[id], cột = giai đoạn 0..4, ô CROP_CELL neo đáy ô đất 32×32.
const CROP_CELL: Vector2i = Vector2i(32, 48)
const CROP_ROW: Dictionary = {&"rau_muong": 0, &"cai_ngot": 1, &"ca_chua": 2, &"ot": 3, &"hanh_la": 4, &"dua_leo": 5, &"bi_do": 6, &"kho_qua": 7}
## Cây có art vẽ tay (CayTrong_GiaiDoan.aseprite) + biểu tượng thu hoạch crops/icon_<id>.png.
const HAND_DRAWN: Array[StringName] = [&"rau_muong", &"cai_ngot", &"ca_chua", &"ot", &"hanh_la"]
## crops/soil.png: SOIL_VARIANTS hàng × [khô, ướt, chưa cuốc] ô 32×32. crops/weeds.png: WEED_VARIANTS ô 32×32 cỏ dại.
const SOIL_VARIANTS: int = 5
const WEED_VARIANTS: int = 6

