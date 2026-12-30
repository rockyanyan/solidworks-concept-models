"""生成参考两视图与 SolidWorks 模型两视图的对照图"""
from PIL import Image, ImageDraw, ImageFont
import os

BASE = r"C:\Users\Administrator\WorkBuddy\2026-12-29-14-20-18"
REVIEW = os.path.join(BASE, "output", "review")
OUT = os.path.join(BASE, "output", "5559_model_vs_reference.png")

FONT_PATH = r"C:\Windows\Fonts\msyh.ttc"
try:
    font_title = ImageFont.truetype(FONT_PATH, 26)
    font_sub = ImageFont.truetype(FONT_PATH, 22)
    font_num = ImageFont.truetype(FONT_PATH, 34)
    font_note = ImageFont.truetype(FONT_PATH, 16)
except Exception:
    font_title = font_sub = font_num = font_note = ImageFont.load_default()


def fit(im, size=(540, 405)):
    im = im.copy()
    im.thumbnail(size, Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", size, (255, 255, 255))
    canvas.paste(im, ((size[0] - im.width) // 2, (size[1] - im.height) // 2))
    return canvas


def cavity_centers(im):
    """检测四个端子腔（亮色方孔）中心，用于准确标注孔位编号"""
    import numpy as np
    arr = np.asarray(im.convert("RGB"))
    # 亮色空腔（R,G,B 均 > 205），排除纯白背景：只取图像中部区域
    h, w, _ = arr.shape
    mask = (arr[:, :, 0] > 200) & (arr[:, :, 1] > 200) & (arr[:, :, 2] > 200)
    roi = np.zeros_like(mask)
    roi[int(h * 0.15):int(h * 0.85), int(w * 0.18):int(w * 0.82)] = True
    mask &= roi
    # 连通域（4邻域 BFS）
    visited = np.zeros_like(mask)
    blobs = []
    for y in range(h):
        for x in range(w):
            if not mask[y, x] or visited[y, x]:
                continue
            stack = [(y, x)]
            visited[y, x] = True
            pts = []
            while stack:
                cy, cx = stack.pop()
                pts.append((cy, cx))
                for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    ny, nx = cy + dy, cx + dx
                    if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not visited[ny, nx]:
                        visited[ny, nx] = True
                        stack.append((ny, nx))
            if len(pts) < 400:
                continue
            ys = [p[0] for p in pts]
            xs = [p[1] for p in pts]
            bw, bh = max(xs) - min(xs), max(ys) - min(ys)
            # 只保留近似正方形的端子腔，排除背景和大片阴影
            if bw > 40 and 0.7 < bw / max(bh, 1) < 1.4 and len(pts) < 20000:
                blobs.append((sum(xs) / len(xs), sum(ys) / len(ys), len(pts)))
    blobs.sort(key=lambda b: (round(b[1] / 60), b[0]))
    top = sorted(blobs[:2], key=lambda b: b[0])
    bottom = sorted(blobs[2:], key=lambda b: b[0])
    return [top[0][:2], top[1][:2], bottom[0][:2], bottom[1][:2]]


def stamp(im, numbers):
    centers = cavity_centers(im)
    if len(centers) != 4:
        print("警告：未能检测到 4 个端子腔，仅找到", len(centers))
        return im
    d = ImageDraw.Draw(im)
    for txt, (x, y) in zip(numbers, centers):
        d.text((x, y), txt, font=font_num, fill=(210, 30, 30), anchor="mm")
    return im


sheet = Image.new("RGB", (1200, 1010), (255, 255, 255))
d = ImageDraw.Draw(sheet)
d.text((40, 18), "5559-2x2P 母 HG(白) | 参考图 vs SolidWorks 模型", font=font_title, fill=(20, 20, 20))
d.text((40, 455), "C向视图（插合面）", font=font_sub, fill=(30, 60, 120))
d.text((640, 455), "插件端子插入方向看（尾端面）", font=font_sub, fill=(30, 60, 120))

# 上排：参考图（只截图形部分，避免压标题）
ref_c = fit(Image.open(os.path.join(BASE, "view_c_zoom.png")).convert("RGB").crop((60, 255, 730, 730)))
ref_i = fit(Image.open(os.path.join(BASE, "view_insert_zoom.png")).convert("RGB").crop((70, 240, 730, 660)))
sheet.paste(ref_c, (40, 55))
sheet.paste(ref_i, (640, 55))

# 下排：模型视图
front = fit(Image.open(os.path.join(REVIEW, "5559_front.bmp")).convert("RGB").crop((200, 30, 1400, 970)))
front = stamp(front, ["4", "3", "2", "1"])
back = fit(Image.open(os.path.join(REVIEW, "5559_back.bmp")).convert("RGB").crop((200, 30, 1400, 970)).rotate(180))
back = stamp(back, ["2", "1", "4", "3"])
sheet.paste(front, (40, 495))
sheet.paste(back, (640, 495))

d.text((40, 935), "红色数字为孔位编号 | 1-红 充电中信12V+；2-白 充电完成信号12V+；3-黑 公共负极；4-空",
       font=font_note, fill=(70, 70, 70))
d.text((40, 965), "已按图建立：2/3号腔防呆倒角、两侧带翅双槽、上下凸缘与中央防呆键；节距 4.2mm，白色 PA66",
       font=font_note, fill=(70, 70, 70))
sheet.save(OUT)
print("SAVED:", OUT, os.path.getsize(OUT))
