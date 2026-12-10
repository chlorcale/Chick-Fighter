-- Xuất layer của NhaKeBen_VuonRau.aseprite / CayTrong_GiaiDoan.aseprite cho tools/art/build_neighbor_house.py.
-- Chạy: aseprite -b <file.aseprite> --script-param out=<thư_mục> --script-param aux=05_Collision,06_Guide,07_Interact
--        --script export_neighbor_house.lua
-- KHÔNG sửa file .aseprite (chỉ đọc, không lưu). Thư mục <out> và <out>/aux phải có sẵn.
--
-- Kết quả trong <out>:
--   manifest.tsv : mỗi dòng một layer lá HIỆN không thuộc nhóm aux (thứ tự vẽ dưới→trên)
--                  idx \t nhóm_gốc \t đường_dẫn_nhóm \t tên \t x \t y \t op   (op = độ mờ cel × layer × nhóm cha, 0..255)
--                  ảnh: L####.png (frame 1, đã cắt theo cel – x, y là góc trên trái cel)
--   hidden.tsv   : layer lá bị ẩn (bỏ qua) – nhóm_gốc \t tên
--   aux.tsv      : từng layer lá của các nhóm aux (ẩn hay hiện đều xuất): idx \t nhóm_gốc \t tên \t x \t y  → aux/A##.png
--   size.txt     : rộng cao số_frame
local spr = app.activeSprite
if spr.colorMode ~= ColorMode.RGB then
  app.command.ChangePixelFormat { format = "rgb" }
end
local out = app.params.out
local aux_groups = {}
for g in string.gmatch(app.params.aux or "", "[^,]+") do aux_groups[g] = true end
local lines, hidden, aux = {}, {}, {}
local idx = 0
local function top(l)
  local t = l
  while t.parent ~= spr do t = t.parent end
  return t
end
local function grouppath(l)
  local p = ""
  local t = l.parent
  while t ~= spr do
    p = (p == "") and t.name or (t.name .. "/" .. p)
    t = t.parent
  end
  return p
end
local function visible(l)
  local t = l
  while t ~= spr do
    if not t.isVisible then return false end
    t = t.parent
  end
  return true
end
local function group_opacity(l)
  local o = 255
  local t = l.parent
  while t ~= spr do
    o = o * (t.opacity or 255) / 255
    t = t.parent
  end
  return o
end
local function walk(layers)
  for _, l in ipairs(layers) do
    local t = top(l)
    if l.isGroup then
      walk(l.layers)
    elseif aux_groups[t.name] then
      local n = #aux + 1
      local cel = l:cel(1)
      if cel == nil or cel.image:isEmpty() then
        aux[n] = string.format("%d\t%s\t%s\t-1\t-1", n, t.name, l.name)
      else
        cel.image:saveAs(string.format("%s/aux/A%02d.png", out, n))
        aux[n] = string.format("%d\t%s\t%s\t%d\t%d", n, t.name, l.name, cel.position.x, cel.position.y)
      end
    elseif not visible(l) then
      hidden[#hidden + 1] = t.name .. "\t" .. l.name
    else
      local cel = l:cel(1)
      if cel ~= nil and not cel.image:isEmpty() then
        idx = idx + 1
        cel.image:saveAs(string.format("%s/L%04d.png", out, idx))
        local op = math.floor((cel.opacity or 255) * (l.opacity or 255) / 255 * group_opacity(l) / 255 + 0.5)
        lines[#lines + 1] = string.format("%d\t%s\t%s\t%s\t%d\t%d\t%d", idx, t.name, grouppath(l), l.name,
          cel.position.x, cel.position.y, op)
      end
    end
  end
end
walk(spr.layers)
local function write(name, list)
  local f = io.open(out .. "/" .. name, "w")
  f:write(table.concat(list, "\n"))
  f:close()
end
write("manifest.tsv", lines)
write("hidden.tsv", hidden)
write("aux.tsv", aux)
local f = io.open(out .. "/size.txt", "w")
f:write(string.format("%d %d %d", spr.width, spr.height, #spr.frames))
f:close()
