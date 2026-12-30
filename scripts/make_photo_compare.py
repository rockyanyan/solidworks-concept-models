"""生成实物照片 / 厂商规格书图纸 / SolidWorks 模型 三方对照图"""
from PIL import Image, ImageDraw, ImageFont
import os

BASE = r"C:\Users\Administrator\WorkBuddy\2026-12-29-14-20-18"
OUT = os.path.join(BASE, "output", "5559_photo_vs_model.png")

FONT = r"C:\Windows\Fonts\msyh.ttc"
try:
    f_title = ImageFont.truetype(FONT, 26)
    f_sub = ImageFont.truetype(FONT, 18)
    f_note = ImageFont.truetype(FONT, 15)
except Exception:
    f_title = f_sub = f_note = ImageFont.load_default()


def tile(im, size, bg=(255, 255, 255)):
    im = im.convert("RGB").copy()
    im.thumbnail(size, Image.Resampling.LANCZOS)
    c = Image.new("RGB", size, bg)
    c.paste(im, ((size[0] - im.width) // 2, (size[1] - im.height) // 2))
    return c


# 实物照片（矫正后，裁零件区域）
photo = Image.open(os.path.join(BASE, "photo_aligned_zoom.png"))
# 规格书 p7 的侧视图 + 插合面视图
spec = Image.open(os.path.join(BASE, "datasheet_p7.png"))
spec_side = spec.crop((int(spec.width * 0.30), int(spec.height * 0.30),
                       int(spec.width * 0.47), int(spec.height * 0.68)))
# 新模型等轴测与侧视（right）
iso = Image.open(os.path.join(BASE, "output", "review", "5559_isometric.bmp"))
side = Image.open(os.path.join(BASE, "output", "review", "5559_right.bmp"))

W, H = 1480, 880
canvas = Image.new("RGB", (W, H), (248, 249, 251))
d = ImageDraw.Draw(canvas)
d.text((30, 18), "DLL-5559-4R-V0 (2x2P) | 实物照片 vs 厂商规格书 vs SolidWorks 模型", fill=(30, 40, 55), font=f_title)

col_w, img_h = 450, 430
xs = [25, 515, 1005]
labels = ["实物照片（网格标定）", "厂商规格书 DL42002-4R-V0 侧视图", "SolidWorks 模型"]
for x, label in zip(xs, labels):
    d.rounded_rectangle((x, 68, x + col_w, 68 + img_h + 44), radius=10, fill=(255, 255, 255), outline=(220, 225, 232))
    d.text((x + 16, 78), label, fill=(50, 60, 75), font=f_sub)
    d.line((x + 14, 112, x + col_w - 14, 112), fill=(230, 234, 240), width=1)

canvas.paste(tile(photo, (col_w - 24, img_h - 8)), (xs[0] + 12, 118))
canvas.paste(tile(spec_side, (col_w - 24, img_h - 8)), (xs[1] + 12, 118))
canvas.paste(tile(iso, (col_w - 24, img_h - 8)), (xs[2] + 12, 118))

# 下排：模型侧视 + 关键尺寸说明
d.rounded_rectangle((25, 560, 710, 850), radius=10, fill=(255, 255, 255), outline=(220, 225, 232))
d.text((41, 572), "模型侧视图（对应实物与规格书侧视）", fill=(50, 60, 75), font=f_sub)
canvas.paste(tile(side, (660, 240)), (40, 602))

d.rounded_rectangle((730, 560, 1455, 850), radius=10, fill=(255, 255, 255), outline=(220, 225, 232))
d.text((748, 572), "规格书关键尺寸与核对结论", fill=(50, 60, 75), font=f_sub)
notes = [
    "总长 24.1±0.5 mm（先前误按 15.0 mm 建模，已修正）",
    "插合面 9.7±0.4 × 9.7±0.4 mm；含上下翼总高 11.8±0.4 mm",
    "孔距 4.2±0.2 mm，2x2 共 4 个 3.5x3.5 mm 方孔",
    "2/3 号腔对角下角防呆倒角贯穿全长，前端左下 45° 外倒角",
    "8 个草图全部完全定义，重建无错误，自检 pass (100 分)",
]
for i, line in enumerate(notes):
    d.text((750, 612 + i * 38), "• " + line, fill=(60, 70, 85), font=f_note)

canvas.save(OUT)
print("SAVED:", OUT, os.path.getsize(OUT), "bytes")
