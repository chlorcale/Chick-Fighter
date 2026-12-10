-- Xuất TỪNG LAYER của một file chiến kê (128×112) theo từng frame: L<số layer 2 chữ số>_<frame 3 chữ số>.png
-- (ảnh đủ khung, layer khác bị ẩn) + layers.txt (số, tên, opacity). Dùng cho tools/art/build_gear.py: đồ trang bị
-- bám đúng từng bộ phận (đầu, thân, cánh, chân) theo từng frame và bị che đúng thứ tự layer.
-- Chỉ đọc file .aseprite, không lưu lại.
-- aseprite -b <file>.aseprite --script-param out=<thư mục> --script export_fighter_layers.lua
local spr = app.activeSprite
local out = app.params.out
local layers = {}
for _, l in ipairs(spr.layers) do layers[#layers + 1] = l end
for li, l in ipairs(layers) do
  for _, o in ipairs(layers) do o.isVisible = (o == l) end
  for i = 1, #spr.frames do
    local img = Image(spr.spec)
    img:drawSprite(spr, i)
    img:saveAs(string.format("%s/L%02d_%03d.png", out, li, i))
  end
end
local f = io.open(out .. "/layers.txt", "w")
for li, l in ipairs(layers) do
  f:write(string.format("%d\t%s\t%d\n", li, l.name, l.opacity or 255))
end
f:close()
