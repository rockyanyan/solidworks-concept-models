"""生成 iPhone 20「Horizon」概念设计板（整合 SolidWorks 多视图渲染）。"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = r"C:\Users\Administrator\WorkBuddy\2026-12-29-14-20-18"
REV = os.path.join(ROOT, "output", "review_iphone")
OUT = os.path.join(ROOT, "output", "iPhone20_Concept_Board.png")

W, H = 1800, 1320
BG = (245, 245, 247)
INK = (29, 29, 31)
MUTED = (110, 114, 122)
ACCENT = (72, 93, 168)
CARD = (255, 255, 255)


def font(size, bold=False, cjk=False):
    paths = []
    if cjk:
        paths = [r"C:\Windows\Fonts\msyhbd.ttc" if bold else r"C:\Windows\Fonts\msyh.ttc",
                 r"C:\Windows\Fonts\simhei.ttf"]
    else:
        paths = [r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
                 r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf"]
    for p in paths:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def clean_blue_triad(im):
    """去除 SolidWorks 参考三轴的蓝色像素，并把渐变背景柔化为纯白。"""
    arr = np.array(im.convert("RGB")).astype(float)
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    mask = (b > 110) & (b > r + 45) & (b > g + 45)
    if mask.any():
        ys, xs = np.where(mask)
        y0, y1 = max(0, ys.min() - 8), min(arr.shape[0], ys.max() + 9)
        x0, x1 = max(0, xs.min() - 8), min(arr.shape[1], xs.max() + 9)
        patch = arr[y0:y1, x0:x1].copy()
        pm = mask[y0:y1, x0:x1]
        bg = np.median(patch[~pm], axis=0) if (~pm).any() else np.array([40, 40, 45])
        patch[pm] = bg
        arr[y0:y1, x0:x1] = patch
    # 暗部 gamma 提亮，保留深空钛与徽标/按键细节
    arr = 255.0 * np.power(np.clip(arr / 255.0, 0.0, 1.0), 0.72)
    # 背景白化：将亮度 > 178 的浅灰渐变线性推至纯白
    lum = arr.mean(axis=2)
    t = np.clip((lum - 178) / 55.0, 0.0, 1.0)[:, :, None]
    arr = arr + (255.0 - arr) * t
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def round_card(canvas, box, radius=24, fill=CARD, shadow=True):
    x0, y0, x1, y1 = box
    if shadow:
        sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        sd.rounded_rectangle((x0, y0 + 8, x1, y1 + 12), radius=radius, fill=(20, 28, 46, 24))
        sh = sh.filter(ImageFilter.GaussianBlur(14))
        canvas.alpha_composite(sh)
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle(box, radius=radius, fill=fill)


def paste_view(canvas, name, box, scale=1.0, rotate=0):
    """把 SolidWorks 预览裁去多余白边，居中贴合到卡片区域。"""
    im = clean_blue_triad(Image.open(os.path.join(REV, f"iPhone20_{name}.bmp")))
    if rotate:
        im = im.rotate(rotate, expand=True, fillcolor="white")
    arr = np.array(im)
    # 零件区域：非近白像素
    nonwhite = (arr.min(axis=2) < 215)
    ys, xs = np.where(nonwhite)
    if len(xs) == 0:
        return
    pad = 26
    x0, x1 = max(0, xs.min() - pad), min(arr.shape[1], xs.max() + pad)
    y0, y1 = max(0, ys.min() - pad), min(arr.shape[0], ys.max() + pad)
    crop = im.crop((x0, y0, x1, y1))
    bx0, by0, bx1, by1 = box
    bw, bh = bx1 - bx0, by1 - by0
    ratio = min(bw / crop.width, bh / crop.height) * scale
    nw, nh = int(crop.width * ratio), int(crop.height * ratio)
    crop = crop.resize((nw, nh), Image.Resampling.LANCZOS)
    # 用卡片底色羽化边缘，与背景自然融合
    px = bx0 + (bw - nw) // 2
    py = by0 + (bh - nh) // 2
    canvas.paste(crop, (px, py))


def main():
    canvas = Image.new("RGBA", (W, H), BG + (255,))

    # ---------------- 标题区 ----------------
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle((80, 54, 306, 86), radius=16, fill=(29, 29, 31))
    d.text((98, 59), "AI-GENERATED  CONCEPT", font=font(15, True), fill=(255, 255, 255))
    d.text((80, 104), "iPhone 20  —  Horizon", font=font(56, True), fill=INK)
    d.text((82, 178), "灵动岛前摄  ·  精确 Apple 徽标  ·  嵌入式实体按键  ·  悬浮横梁三摄  ·  原色钛金属",
           font=font(22, False, cjk=True), fill=MUTED)
    d.text((W - 80, 110), "FICTIONAL DESIGN · NOT AN APPLE PRODUCT",
           font=font(15, True), fill=ACCENT, anchor="ra")
    d.text((W - 80, 140), "SOLIDWORKS PARAMETRIC MODEL  /  2030 CONCEPT",
           font=font(13, False), fill=MUTED, anchor="ra")

    # ---------------- 主卡片：背面 / 正面 / 侧面与等轴测 ----------------
    card1 = (80, 232, 660, 1010)
    card2 = (684, 232, 1264, 1010)
    card3 = (1288, 232, 1720, 1010)
    for c in (card1, card2, card3):
        round_card(canvas, c, radius=26)

    # 卡片标签
    d.text((112, 260), "01  BACK", font=font(15, True), fill=ACCENT)
    d.text((112, 286), "Horizon 悬浮相机横梁", font=font(23, True, cjk=True), fill=INK)
    d.text((716, 260), "02  FRONT", font=font(15, True), fill=ACCENT)
    d.text((716, 286), "灵动岛前摄 + Face ID", font=font(23, True, cjk=True), fill=INK)
    d.text((1320, 260), "03  PROFILE", font=font(15, True), fill=ACCENT)
    d.text((1320, 286), "7.20 mm 嵌入式实体按键", font=font(23, True, cjk=True), fill=INK)

    # 贴入 SolidWorks 渲染
    paste_view(canvas, "front", (110, 340, 630, 930))   # front = 背面（镜头面）
    paste_view(canvas, "back", (714, 340, 1234, 930))   # back = 正面（屏幕面）
    paste_view(canvas, "right", (1310, 325, 1698, 455), scale=0.92, rotate=90)
    d.text((1320, 460), "SIDE  /  安装槽 + 独立圆角键体", font=font(13, False, cjk=True), fill=MUTED)
    d.line((1304, 490, 1704, 490), fill=(230, 232, 238), width=2)
    paste_view(canvas, "bottom", (1310, 505, 1698, 665), scale=0.95)
    d.text((1320, 668), "BOTTOM  /  USB-C 8.9 × 3.0 mm + 立体声微孔",
           font=font(13, False, cjk=True), fill=MUTED)
    d.line((1304, 700, 1704, 700), fill=(230, 232, 238), width=2)
    paste_view(canvas, "isometric", (1310, 715, 1698, 966), scale=0.82)
    d.text((1320, 974), "3/4 VIEW  /  悬浮缝隙 0.60 mm", font=font(13, False, cjk=True), fill=MUTED)

    # 背面卡片特征标注
    d.rounded_rectangle((112, 930, 626, 980), radius=12, fill=(245, 246, 250))
    d.text((128, 942), "三摄 11.2 mm 镜筒 · Flash + LiDAR · MagSafe 环中央精确 Apple 徽标",
           font=font(15, False, cjk=True), fill=MUTED)
    d.rounded_rectangle((716, 930, 1230, 980), radius=12, fill=(245, 246, 250))
    d.text((732, 942), "灵动岛 21.6 × 6.4 mm  ·  前摄镜头 / 点阵投影 / 泛光  ·  1.15 mm 边框",
           font=font(15, False, cjk=True), fill=MUTED)

    # ---------------- 底部参数条 ----------------
    specs = [
        ("72.0 × 148.0 × 7.20", "机身尺寸 (mm)", "含镜头总厚 11.35 mm"),
        ("1.15 mm", "四边等宽边框", "四角 R12 连续曲率"),
        ("3 × Ø11.2 mm", "Horizon 三摄", "悬浮横梁离背板 0.60 mm"),
        ("USB-C", "全功能接口", "金属内衬 + 双面金触点"),
        ("5 个", "独立实体按键", "安装槽 + 深黑缝隙 + 圆角键体"),
    ]
    cw = (W - 160 - 4 * 18) // 5
    for i, (big, title, sub) in enumerate(specs):
        x0 = 80 + i * (cw + 18)
        round_card(canvas, (x0, 1038, x0 + cw, 1260), radius=20)
        d.text((x0 + 22, 1062), big, font=font(24, True, cjk=True), fill=INK)
        d.text((x0 + 22, 1104), title, font=font(17, True, cjk=True), fill=ACCENT)
        d.text((x0 + 22, 1146), sub, font=font(14, False, cjk=True), fill=MUTED)
        # 配色色卡
        swatches = [(0.39, 0.40, 0.42), (0.215, 0.235, 0.275), (0.71, 0.72, 0.75), (0.035, 0.065, 0.17)]
        for j, col in enumerate(swatches):
            rgb = tuple(int(v * 255) for v in col)
            d.rounded_rectangle((x0 + 22 + j * 30, 1196, x0 + 44 + j * 30, 1224),
                                radius=6, fill=rgb, outline=(215, 218, 224), width=1)

    d.text((80, 1282), "AI-generated concept imagery · Fictional design, not an Apple product · Parametric SolidWorks part · 85 fully defined sketches",
           font=font(13), fill=MUTED)
    d.text((W - 80, 1282), "AI 生成概念图 · 非官方设计",
           font=font(13, False, cjk=True), fill=ACCENT, anchor="ra")

    canvas.convert("RGB").save(OUT, quality=95)
    print("BOARD:", OUT, os.path.getsize(OUT), "bytes")


if __name__ == "__main__":
    main()
