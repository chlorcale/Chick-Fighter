"""Sân tập sau nhà (D:/GameArt/SanTap_NhaNhanVatChinh_v2.aseprite) → lớp nền cho BattleArena biến thể "san_tap".

Ảnh gốc 900×680, vẽ khớp sàn đấu: lớp 08_Guide có đường mặt đất ở y=550 và vạch x 216/684 (mép sân),
385/515 (chỗ đứng hai gà). Game phóng PX=2, gốc thế giới (-400, -1100) → mặt đất y=0, hai gà ở x 370 / 630.

Ra game/art/arena/san_tap/:
  sky.png   00_Bau_troi (thị sai xa)          far.png   01_Xa
  yard.png  02_Nha_vuon (trừ khói) + 03_San_sau + 04_San_tap, đã nhân bóng (bong_do_mat_dat, bong_tiep_xuc_ao)
  front.png 06_Tien_canh (lá chuối mờ, trước gà)
  light.png nang_chieu_am + tia_nang_xien (blend screen trong Aseprite → game cộng sáng)
  smoke.png khoi_bep_anim 16 khung ngang       dust.png bui_nang_bay 16 khung ngang (vùng cắt)
  dummy.png 05_Tuong_ga_rom 16 khung ngang: 0–7 gió nhẹ (gio_nhe), 8–15 trúng đòn (trung_don)
  san_tap.json  vị trí (góc trên-trái, toạ độ ảnh gốc) + kích thước ô của các dải khung.

Chạy: python tools/art/build_san_tap.py [đường dẫn .aseprite]
"""
import json
import os
import subprocess
import sys
import tempfile

from PIL import Image, ImageChops

ASEPRITE = os.environ.get("ASEPRITE", r"D:\aseprite\build\bin\aseprite.exe")
SRC = r"D:\GameArt\SanTap_NhaNhanVatChinh_v2.aseprite"
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "game", "art", "arena", "san_tap")
FRAMES = 16


def export_layers(src: str, tmp: str) -> None:
    subprocess.run([ASEPRITE, "-b", "--all-layers", "--split-layers", src,
                    "--save-as", os.path.join(tmp, "{layer}_{frame}.png")], check=True)


def layer(tmp: str, name: str, frame: int = 0) -> Image.Image:
    return Image.open(os.path.join(tmp, "%s_%d.png" % (name, frame))).convert("RGBA")


def over(base: Image.Image, top: Image.Image) -> Image.Image:
    return Image.alpha_composite(base, top)


def multiply(base: Image.Image, shade: Image.Image, opacity: int) -> Image.Image:
    """Nhân bóng (blend multiply, độ mờ lớp) lên phần đã có màu của base, giữ alpha của base."""
    rgb = base.convert("RGB")
    mult = ImageChops.multiply(rgb, shade.convert("RGB"))
    mask = shade.getchannel("A").point(lambda a: a * opacity // 255)
    mixed = Image.composite(mult, rgb, mask)
    out = mixed.convert("RGBA")
    out.putalpha(base.getchannel("A"))
    return out


def strip(images: list) -> tuple:
    """Cắt chung một khung bao cho mọi khung, xếp ngang. Trả về (ảnh dải, (x, y, w, h) trong ảnh gốc)."""
    box = None
    for im in images:
        b = im.getbbox()
        if b is None:
            continue
        box = b if box is None else (min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3]))
    w, h = box[2] - box[0], box[3] - box[1]
    sheet = Image.new("RGBA", (w * len(images), h), (0, 0, 0, 0))
    for i, im in enumerate(images):
        sheet.paste(im.crop(box), (i * w, 0))
    return sheet, [box[0], box[1], w, h]


def main() -> None:
    src = sys.argv[1] if len(sys.argv) > 1 else SRC
    os.makedirs(OUT, exist_ok=True)
    meta = {"px": 2, "origin": [-400, -1100], "ground_y": 550, "frames": FRAMES, "frame_ms": 100,
            "tags": {"gio_nhe": [0, 7], "trung_don": [8, 15]}}
    with tempfile.TemporaryDirectory() as tmp:
        export_layers(src, tmp)
        layer(tmp, "00_Bau_troi").save(os.path.join(OUT, "sky.png"))
        layer(tmp, "01_Xa").save(os.path.join(OUT, "far.png"))
        yard = Image.new("RGBA", (900, 680), (0, 0, 0, 0))
        for name in ["nen_co_vuon_sau", "dua_tre_sau_nha", "cot_dien_day_dien", "rao_tre_dan_vuon",
                     "cay_bang_goc_trai", "nha_chinh_nhan_vat", "chai_bep_mai_la", "bui_chuoi", "chuong_ga_san_tre",
                     "cay_rom_kho", "khap_lu_hien_nha", "ban_tho_ong_thien", "gian_phoi_quan_ao", "gieng_nuoc",
                     "ga_mai_moi_thoc", "03_San_sau", "04_San_tap"]:
            yard = over(yard, layer(tmp, name))
        yard = multiply(yard, layer(tmp, "bong_do_mat_dat"), 150)
        yard = multiply(yard, layer(tmp, "bong_tiep_xuc_ao"), 120)
        yard.save(os.path.join(OUT, "yard.png"))
        layer(tmp, "06_Tien_canh").save(os.path.join(OUT, "front.png"))
        light = over(layer(tmp, "nang_chieu_am"), layer(tmp, "tia_nang_xien"))
        light.save(os.path.join(OUT, "light.png"))
        for key, name in [("smoke", "khoi_bep_anim"), ("dust", "bui_nang_bay"), ("dummy", "05_Tuong_ga_rom")]:
            sheet, box = strip([layer(tmp, name, f) for f in range(FRAMES)])
            sheet.save(os.path.join(OUT, key + ".png"))
            meta[key] = box
    with open(os.path.join(OUT, "san_tap.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=1)
    print("san_tap ->", OUT, json.dumps({k: meta[k] for k in ["smoke", "dust", "dummy"]}))


if __name__ == "__main__":
    main()
