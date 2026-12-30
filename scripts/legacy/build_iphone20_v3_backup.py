"""
iPhone 20「Horizon / 无界」概念机 — SolidWorks 参数化精细建模 (v3)

设计语言（幻想概念，2030 世代）：
  - 真全面屏：屏下前摄 + 屏下 Face ID，正面无任何开孔、无灵动岛
  - 等宽 1.15 mm 极窄边框 + 0.35 mm 抛光高光边，钛金属一体中框与天线隔断
  - 背部「Horizon」横向悬浮相机横梁：两端桥脚连机身、中段离背板 0.60 mm 悬空
  - 三摄横排：法兰/滚花/台阶/黑圈/光圈/镜片/镀膜/瞳孔/反光点九层光学结构
  - 双色温闪光灯、LiDAR、横梁激光铭牌、麦克风倒角环
  - MagSafe 磁吸环 + 18 颗磁铁阵列 + 定位圈 + 中央概念徽标浮雕
  - USB-C 全功能接口：跑道开口 + 金属内衬 + 金属舌片 + 双面金色触点
  - 上下立体声微孔、顶部/底部麦克风、SIM 卡托轮廓与顶出孔、分段固态压感按键

坐标约定（mm）：
  X 宽 [-36, +36]，Y 高 [-74, +74]，Z 厚 [0 正面 .. 7.2 背面]，镜头朝 +Z

v3 变更：在 v2（徽标 + USB-C）基础上将镜头、横梁、中框、按键、接口做工业设计级细化，
并改用「特征面签名着色」保证多层细小结构分色精确。
"""
import sys
import os
import json
import math

sys.path.insert(0, r"C:\Users\Administrator\.workbuddy\skills\solidworks-automation\scripts")
from sw_connect import mm
from sw_session import SolidWorksSession
from sw_part import sketch, sketch_line, sketch_arc, sketch_circle, sketch_slot, _ensure_sketch_selected
from sw_sketch_quality import fully_define_sketch
from sw_appearance import material_variant, material_values

OUT_DIR = r"C:\Users\Administrator\WorkBuddy\2026-12-29-14-20-18\output"
os.makedirs(OUT_DIR, exist_ok=True)

# ---------------- 概念机公称尺寸 (mm) ----------------
W, H, T = 72.0, 148.0, 7.20
R_CORNER = 12.0
BEZEL = 1.15

BODY_Z0, BODY_Z1 = 0.15, 7.20
SCREEN_Z0, SCREEN_Z1 = 0.00, 0.20
BACK_Z0, BACK_Z1 = 7.10, 7.35

CAM_Y0, CAM_Y1 = 44.0, 64.0
CAM_X = 31.0
BRIDGE_X = 6.0
BRIDGE_Z0, BRIDGE_Z1 = 7.30, 8.00
BAR_Z0, BAR_Z1 = 7.95, 9.85
BAR_R = 6.0

LENS_XS = (-21.5, -7.0, 7.5)
LENS_Y = 54.0
LENS_R = 5.60
RING_R = 4.40
GLASS_R = 3.30
FLASH_XY, FLASH_R = (22.0, 58.0), 2.15
LIDAR_XY, LIDAR_R = (22.0, 50.0), 1.55
MIC_XY, MIC_R = (-26.5, 47.5), 0.70

MAG_XY, MAG_RO, MAG_RI = (0.0, -6.0), 13.8, 12.1

KEY_Z0, KEY_Z1 = 2.35, 4.85
KEY_OUT = 0.24
KEY_IN = 0.10

# 底部 USB-C 与扬声器
USBC_Z = 3.675
USBC_W, USBC_H = 8.90, 3.00
USBC_R = USBC_H / 2.0
USBC_DEPTH = 4.20
SPK_R = 0.45
SPK_XS = (6.6, 8.3, 10.0, 11.7, -6.6, -8.3, -10.0, -11.7)

LOGO_Z0, LOGO_Z1 = 7.30, 7.52

PALETTE = {
    "screen": (0.010, 0.012, 0.018),
    "titanium": (0.22, 0.23, 0.25),
    "polished": (0.66, 0.68, 0.71),
    "backglass": (0.155, 0.175, 0.215),
    "silver": (0.68, 0.70, 0.73),
    "gap": (0.040, 0.045, 0.055),
    "lensbarrel": (0.72, 0.74, 0.77),
    "lensknurl": (0.30, 0.32, 0.35),
    "lensblack": (0.016, 0.018, 0.022),
    "lensaperture": (0.11, 0.13, 0.17),
    "lensglass": (0.030, 0.055, 0.150),
    "lenscoat": (0.060, 0.110, 0.260),
    "lenspupil": (0.008, 0.010, 0.014),
    "lensglint": (0.60, 0.76, 0.96),
    "flash": (0.98, 0.93, 0.74),
    "flashcool": (0.92, 0.95, 1.00),
    "lidar": (0.025, 0.030, 0.040),
    "key": (0.46, 0.47, 0.50),
    "keygroove": (0.16, 0.17, 0.19),
    "logo": (0.88, 0.89, 0.91),
    "gold": (0.88, 0.70, 0.30),
    "usbcmetal": (0.58, 0.60, 0.64),
    "magnet": (0.48, 0.50, 0.54),
    "engraving": (0.82, 0.84, 0.87),
}

FACE_COLORS = {}
LOG = []


# ---------------- 特征面签名着色 ----------------
def box_of(face):
    return face.GetBox if isinstance(face.GetBox, tuple) else face.GetBox()


def face_sig(face):
    """以 0.01 mm 精度量化面包围盒，作为跨重建的面标识。"""
    return tuple(int(round(v * 1e6)) for v in box_of(face))


def tag_feature(feat, kind):
    if feat is None:
        return 0
    fs = feat.GetFaces if isinstance(feat.GetFaces, tuple) else feat.GetFaces()
    n = 0
    for face in (fs or []):
        try:
            FACE_COLORS[face_sig(face)] = kind
            n += 1
        except Exception:
            pass
    return n


def apply_colors(model):
    counts = {k: 0 for k in PALETTE}
    body = model.GetBodies2(0, False)[0]
    for face in body.GetFaces():
        kind = FACE_COLORS.get(face_sig(face))
        if kind is None:
            kind = fallback_kind(face)
        try:
            face.MaterialPropertyValues = material_variant(
                material_values(PALETTE[kind], specular=0.68))
            counts[kind] += 1
        except Exception as exc:
            print("面着色失败:", kind, str(exc)[:80])
    print("面着色统计:", {k: v for k, v in counts.items() if v})
    return counts


def fallback_kind(face):
    x0, y0, z0, x1, y1, z1 = [v * 1000.0 for v in box_of(face)]
    dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    if dz < 0.12:
        if z1 < 0.25 and dx > 50 and dy > 100:
            return "screen"
        if abs(z1 - 7.35) < 0.08 and dx > 50 and dy > 100:
            return "backglass"
        if abs(z1 - 9.85) < 0.08 and dx > 40 and dy > 15:
            return "silver"
    if abs(cx) > 35.9 and 1.5 < dz < 3.5 and dx < 0.6:
        return "key"
    return "titanium"


# ---------------- 草图基元 ----------------
def begin_sketch(model):
    model.ClearSelection2(True)
    model.SketchManager.AddToDB = True
    model.SketchManager.DisplayWhenAdded = False


def end_sketch(model):
    model.SketchManager.AddToDB = False
    model.SketchManager.DisplayWhenAdded = True


def rounded_rect(model, cx, cy, w, h, r):
    a, b = w / 2.0, h / 2.0
    if r > min(a, b) - 1e-6:
        raise ValueError("圆角半径超出轮廓半宽")
    sketch_line(model, mm(cx - a + r), mm(cy - b), mm(cx + a - r), mm(cy - b))
    sketch_arc(model, mm(cx + a - r), mm(cy - b + r),
               mm(cx + a - r), mm(cy - b), mm(cx + a), mm(cy - b + r), 1)
    sketch_line(model, mm(cx + a), mm(cy - b + r), mm(cx + a), mm(cy + b - r))
    sketch_arc(model, mm(cx + a - r), mm(cy + b - r),
               mm(cx + a), mm(cy + b - r), mm(cx + a - r), mm(cy + b), 1)
    sketch_line(model, mm(cx + a - r), mm(cy + b), mm(cx - a + r), mm(cy + b))
    sketch_arc(model, mm(cx - a + r), mm(cy + b - r),
               mm(cx - a + r), mm(cy + b), mm(cx - a), mm(cy + b - r), 1)
    sketch_line(model, mm(cx - a), mm(cy + b - r), mm(cx - a), mm(cy - b + r))
    sketch_arc(model, mm(cx - a + r), mm(cy - b + r),
               mm(cx - a), mm(cy - b + r), mm(cx - a + r), mm(cy - b), 1)


def rect(model, x1, y1, x2, y2):
    sketch_line(model, mm(x1), mm(y1), mm(x2), mm(y1))
    sketch_line(model, mm(x2), mm(y1), mm(x2), mm(y2))
    sketch_line(model, mm(x2), mm(y2), mm(x1), mm(y2))
    sketch_line(model, mm(x1), mm(y2), mm(x1), mm(y1))


def ring(model, cx, cy, ro, ri):
    sketch_circle(model, mm(cx), mm(cy), mm(ro))
    sketch_circle(model, mm(cx), mm(cy), mm(ri))


def slot(model, x1, y1, x2, y2, width):
    sketch_slot(model, mm(x1), mm(y1), mm(x2), mm(y2), mm(width))


# ---------------- 特征基元 ----------------
def boss_z(model, ref, z0, z1, name, kind=None):
    _ensure_sketch_selected(model, ref)
    f = model.FeatureManager.FeatureExtrusion3(
        True, False, False, 0, 0, mm(z1 - z0), 0.0,
        False, False, False, False, 0.0, 0.0,
        False, False, False, False, True, False, True,
        0 if abs(z0) < 1e-9 else 3, mm(z0), False)
    if f is None:
        raise RuntimeError(f"凸台拉伸失败: {name}")
    f.Name = name
    if kind:
        tag_feature(f, kind)
    return f


def cut_z(model, ref, z0, depth, name, kind=None):
    _ensure_sketch_selected(model, ref)
    f = model.FeatureManager.FeatureCut4(
        True, False, True, 0, 0, mm(depth), 0.0,
        False, False, False, False, 0.0, 0.0,
        False, False, False, False, False,
        True, True, False, False,
        False, 0 if abs(z0) < 1e-9 else 3, mm(z0), False, False)
    if f is None:
        raise RuntimeError(f"切除失败: {name}")
    f.Name = name
    if kind:
        tag_feature(f, kind)
    return f


def cut_y_bottom(model, ref, depth, name, kind=None):
    """Top Plane：从底端面 Y=-74 向 +Y 切入。草图 (u,v)->(X=u, Z=-v)。"""
    _ensure_sketch_selected(model, ref)
    f = model.FeatureManager.FeatureCut4(
        True, False, True, 0, 0, mm(depth), 0.0,
        False, False, False, False, 0.0, 0.0,
        False, False, False, False, False,
        True, True, False, False, False,
        3, mm(74.0), True, False)
    if f is None:
        raise RuntimeError(f"底面切除失败: {name}")
    f.Name = name
    if kind:
        tag_feature(f, kind)
    return f


def cut_y_top(model, ref, depth, name, kind=None):
    """Top Plane：从顶端面 Y=+74 向 -Y 切入。"""
    _ensure_sketch_selected(model, ref)
    f = model.FeatureManager.FeatureCut4(
        True, False, False, 0, 0, mm(depth), 0.0,
        False, False, False, False, 0.0, 0.0,
        False, False, False, False, False,
        True, True, False, False, False,
        3, mm(74.0), False, False)
    if f is None:
        raise RuntimeError(f"顶面切除失败: {name}")
    f.Name = name
    if kind:
        tag_feature(f, kind)
    return f


def boss_y_bottom(model, ref, depth, name, kind=None):
    """Top Plane：从底端面 Y=-74 向 +Y 拉伸。"""
    _ensure_sketch_selected(model, ref)
    f = model.FeatureManager.FeatureExtrusion3(
        True, False, True, 0, 0, mm(depth), 0.0,
        False, False, False, False, 0.0, 0.0,
        False, False, False, False, True, False, True,
        3, mm(74.0), True)
    if f is None:
        raise RuntimeError(f"底面拉伸失败: {name}")
    f.Name = name
    if kind:
        tag_feature(f, kind)
    return f


def cut_x_right(model, ref, depth, name, kind=None):
    """Right Plane：从右侧面 X=+36 向 -X 切入。草图 (u,v)->(Y=v, Z=-u)。"""
    _ensure_sketch_selected(model, ref)
    f = model.FeatureManager.FeatureCut4(
        True, False, False, 0, 0, mm(depth), 0.0,
        False, False, False, False, 0.0, 0.0,
        False, False, False, False, False,
        True, True, False, False, False,
        3, mm(36.0), False, False)
    if f is None:
        raise RuntimeError(f"右侧切除失败: {name}")
    f.Name = name
    if kind:
        tag_feature(f, kind)
    return f


def cut_x_left(model, ref, depth, name, kind=None):
    """Right Plane：从左侧面 X=-36 向 +X 切入。"""
    _ensure_sketch_selected(model, ref)
    f = model.FeatureManager.FeatureCut4(
        True, False, True, 0, 0, mm(depth), 0.0,
        False, False, False, False, 0.0, 0.0,
        False, False, False, False, False,
        True, True, False, False, False,
        3, mm(36.0), True, False)
    if f is None:
        # 备用偏移方向
        _ensure_sketch_selected(model, ref)
        f = model.FeatureManager.FeatureCut4(
            True, False, False, 0, 0, mm(depth), 0.0,
            False, False, False, False, 0.0, 0.0,
            False, False, False, False, False,
            True, True, False, False, False,
            3, mm(36.0), True, False)
    if f is None:
        raise RuntimeError(f"左侧切除失败: {name}")
    f.Name = name
    if kind:
        tag_feature(f, kind)
    return f


def volume_mm3(model):
    return float(model.Extension.CreateMassProperty.Volume) * 1e9


def log_step(name, model):
    v = volume_mm3(model)
    LOG.append((name, round(v, 2)))
    print(f"{name}: vol={v:.2f} mm3")
    return v


def add_rounded_feature(model, name, cx, cy, w, h, r, z0, z1, kind=None):
    begin_sketch(model)
    with sketch(model, "Front Plane") as ref:
        rounded_rect(model, cx, cy, w, h, r)
        fully_define_sketch(model)
    end_sketch(model)
    f = boss_z(model, ref, z0, z1, name, kind)
    log_step(name, model)
    return f


def add_circle_feature(model, name, x, y, r, z0, z1, kind=None):
    begin_sketch(model)
    with sketch(model, "Front Plane") as ref:
        sketch_circle(model, mm(x), mm(y), mm(r))
        fully_define_sketch(model)
    end_sketch(model)
    f = boss_z(model, ref, z0, z1, name, kind)
    log_step(name, model)
    return f


def add_circles_feature(model, name, circles, z0, z1, kind=None):
    """circles: [(x, y, r), ...]"""
    begin_sketch(model)
    with sketch(model, "Front Plane") as ref:
        for x, y, r in circles:
            sketch_circle(model, mm(x), mm(y), mm(r))
        fully_define_sketch(model)
    end_sketch(model)
    f = boss_z(model, ref, z0, z1, name, kind)
    log_step(name, model)
    return f


def cut_circles_z(model, name, circles, z0, depth, kind=None):
    begin_sketch(model)
    with sketch(model, "Front Plane") as ref:
        for x, y, r in circles:
            sketch_circle(model, mm(x), mm(y), mm(r))
        fully_define_sketch(model)
    end_sketch(model)
    f = cut_z(model, ref, z0, depth, name, kind)
    log_step(name, model)
    return f


def main():
    with SolidWorksSession(version=None, visible=True) as s:
        try:
            s.close(title="iPhone20_Horizon.SLDPRT")
        except Exception:
            pass
        m = s.new_part()

        # ==================== 01-03 机身主体 ====================
        add_rounded_feature(m, "01_钛金属中框", 0, 0, W, H, R_CORNER,
                            BODY_Z0, BODY_Z1, "titanium")
        add_rounded_feature(m, "02_真全面屏玻璃", 0, 0,
                            W - 2 * BEZEL, H - 2 * BEZEL, R_CORNER - 0.8,
                            SCREEN_Z0, SCREEN_Z1, "screen")
        add_rounded_feature(m, "03_陶瓷背板玻璃", 0, 0,
                            W - 1.6, H - 1.6, R_CORNER - 0.6,
                            BACK_Z0, BACK_Z1, "backglass")

        # ==================== 04-05 Horizon 悬浮横梁 ====================
        for sign, tag in ((-1, "左"), (1, "右")):
            x_c = sign * (CAM_X - BRIDGE_X / 2.0)
            add_rounded_feature(m, f"04_{tag}桥脚", x_c, (CAM_Y0 + CAM_Y1) / 2,
                                BRIDGE_X, CAM_Y1 - CAM_Y0, 2.5,
                                BRIDGE_Z0, BRIDGE_Z1, "titanium")
        add_rounded_feature(m, "05_Horizon悬浮相机横梁", 0, (CAM_Y0 + CAM_Y1) / 2,
                            2 * CAM_X, CAM_Y1 - CAM_Y0, BAR_R,
                            BAR_Z0, BAR_Z1, "silver")
        # 横梁顶面倒角台阶，形成抛光折线
        add_rounded_feature(m, "05b_横梁顶面倒角台阶", 0, (CAM_Y0 + CAM_Y1) / 2,
                            2 * CAM_X - 0.90, CAM_Y1 - CAM_Y0 - 0.90, BAR_R - 0.40,
                            9.80, 9.93, "polished")

        # ==================== 06-08 三摄九层光学结构 ====================
        for i, lx in enumerate(LENS_XS, start=1):
            add_circle_feature(m, f"06_{i}号镜筒法兰", lx, LENS_Y, LENS_R + 0.28,
                               9.80, 10.08, "lensbarrel")
            add_circle_feature(m, f"06b_{i}号镜筒主体", lx, LENS_Y, LENS_R,
                               9.80, 11.10, "lensbarrel")
            # 滚花点阵：24 个微孔沿 R5.25 圆周
            knurl = [(lx + 5.25 * math.cos(2 * math.pi * k / 24),
                      LENS_Y + 5.25 * math.sin(2 * math.pi * k / 24), 0.16)
                     for k in range(24)]
            cut_circles_z(m, f"27_{i}号镜筒滚花刻纹", knurl, 10.25, 0.55, "lensknurl")
            add_circle_feature(m, f"28_{i}号镜筒抛光台阶", lx, LENS_Y, 5.15,
                               10.90, 11.14, "polished")
            add_circle_feature(m, f"07_{i}号镜头黑圈", lx, LENS_Y, RING_R,
                               11.05, 11.28, "lensblack")
            add_circle_feature(m, f"29_{i}号光圈金属环", lx, LENS_Y, 3.72,
                               11.20, 11.34, "lensaperture")
            add_circle_feature(m, f"08_{i}号镜片玻璃", lx, LENS_Y, GLASS_R,
                               11.28, 11.38, "lensglass")
            add_circle_feature(m, f"30_{i}号镀膜内环", lx, LENS_Y, 2.30,
                               11.36, 11.43, "lenscoat")
            add_circle_feature(m, f"31_{i}号中心瞳孔", lx, LENS_Y, 1.20,
                               11.41, 11.46, "lenspupil")
            add_circle_feature(m, f"32_{i}号镀膜反光点", lx - 1.05, LENS_Y + 1.10, 0.36,
                               11.44, 11.49, "lensglint")

        # ==================== 09-10 闪光灯 / LiDAR / 麦克风 ====================
        add_circle_feature(m, "33_闪光灯金属外环", FLASH_XY[0], FLASH_XY[1], 2.48,
                           9.80, 10.12, "polished")
        add_circle_feature(m, "09_闪光灯暖色LED", FLASH_XY[0], FLASH_XY[1], 1.62,
                           10.08, 10.22, "flash")
        add_circle_feature(m, "34_闪光灯冷色副LED", FLASH_XY[0] + 0.78, FLASH_XY[1] + 0.78, 0.56,
                           10.20, 10.27, "flashcool")
        add_circle_feature(m, "35_LiDAR金属外环", LIDAR_XY[0], LIDAR_XY[1], 1.88,
                           9.80, 10.10, "polished")
        add_circle_feature(m, "10_LiDAR感应窗", LIDAR_XY[0], LIDAR_XY[1], 1.25,
                           10.06, 10.22, "lidar")
        add_circle_feature(m, "36_麦克风金属倒角环", MIC_XY[0], MIC_XY[1], 1.08,
                           9.80, 9.98, "polished")
        cut_circles_z(m, "11_麦克风微孔", [(MIC_XY[0], MIC_XY[1], MIC_R)],
                      8.90, 1.50, "gap")

        # 横梁激光铭牌条与刻度
        add_rounded_feature(m, "37_横梁激光铭牌", 26.0, 46.8, 7.4, 0.95, 0.40,
                            9.80, 9.96, "engraving")
        begin_sketch(m)
        with sketch(m, "Front Plane") as ref:
            for k in range(4):
                rect(m, 23.2 + k * 1.8, 46.62, 23.55 + k * 1.8, 46.98)
            fully_define_sketch(m)
        end_sketch(m)
        cut_z(m, ref, 9.80, 0.20, "37b_铭牌微刻线", "gap")

        # ==================== 12 MagSafe 磁吸环与磁铁阵列 ====================
        begin_sketch(m)
        with sketch(m, "Front Plane") as ref:
            ring(m, MAG_XY[0], MAG_XY[1], MAG_RO, MAG_RI)
            fully_define_sketch(m)
        end_sketch(m)
        boss_z(m, ref, 7.30, 7.55, "12_MagSafe磁吸环", "silver")
        # 18 颗圆周磁铁 + 4 颗内圈对齐磁铁
        mags = [(MAG_XY[0] + 10.95 * math.cos(2 * math.pi * k / 18),
                 MAG_XY[1] + 10.95 * math.sin(2 * math.pi * k / 18), 0.75)
                for k in range(18)]
        mags += [(MAG_XY[0] + dx, MAG_XY[1] + dy, 0.60)
                 for dx, dy in ((0, -5.8), (0, 5.8), (-5.8, 0), (5.8, 0))]
        add_circles_feature(m, "39_MagSafe磁铁阵列", mags, 7.30, 7.42, "magnet")

        # ==================== 38 抛光高光边框 ====================
        begin_sketch(m)
        with sketch(m, "Front Plane") as ref:
            rounded_rect(m, 0, 0, W, H, R_CORNER)
            rounded_rect(m, 0, 0, W - 0.70, H - 0.70, R_CORNER - 0.35)
            fully_define_sketch(m)
        end_sketch(m)
        boss_z(m, ref, 0.08, 0.22, "38_正面抛光高光边", "polished")

        begin_sketch(m)
        with sketch(m, "Front Plane") as ref:
            rounded_rect(m, 0, 0, W - 1.60, H - 1.60, R_CORNER - 0.60)
            rounded_rect(m, 0, 0, W - 2.15, H - 2.15, R_CORNER - 0.88)
            fully_define_sketch(m)
        end_sketch(m)
        boss_z(m, ref, 7.24, 7.37, "38b_背板抛光高光边", "polished")

        # ==================== 40-43 中框天线隔断条 ====================
        def side_antenna(e):
            for y0, y1 in ((24.0, 25.0), (-25.0, -24.0)):
                rect(e, -6.30, y0, -5.20, y1)   # u=-Z, v=Y -> Z 5.2..6.3
        begin_sketch(m)
        with sketch(m, "Right Plane") as ref:
            side_antenna(m)
            fully_define_sketch(m)
        end_sketch(m)
        cut_x_right(m, ref, 0.36, "40_右侧天线隔断条", "gap")

        begin_sketch(m)
        with sketch(m, "Right Plane") as ref:
            side_antenna(m)
            fully_define_sketch(m)
        end_sketch(m)
        cut_x_left(m, ref, 0.36, "41_左侧天线隔断条", "gap")

        def cap_antenna(e):
            for x0, x1 in ((-20.5, -19.5), (19.5, 20.5)):
                rect(e, x0, -6.30, x1, -5.20)
        begin_sketch(m)
        with sketch(m, "Top Plane") as ref:
            cap_antenna(m)
            fully_define_sketch(m)
        end_sketch(m)
        cut_y_top(m, ref, 0.36, "42_顶部天线隔断条", "gap")

        begin_sketch(m)
        with sketch(m, "Top Plane") as ref:
            cap_antenna(m)
            fully_define_sketch(m)
        end_sketch(m)
        cut_y_bottom(m, ref, 0.36, "43_底部天线隔断条", "gap")

        # ==================== 14-17 分段固态压感按键 ====================
        half_w = W / 2.0
        kw = KEY_OUT + KEY_IN
        key_specs = (
            ("14_左侧音量加触感条", -half_w - (KEY_OUT - KEY_IN) / 2.0, 24.0, 38.0, -1),
            ("14b_左侧音量减触感条", -half_w - (KEY_OUT - KEY_IN) / 2.0, 8.0, 22.0, -1),
            ("15_左侧操作触感条", -half_w - (KEY_OUT - KEY_IN) / 2.0, 43.0, 50.0, -1),
            ("16_右侧电源触感条", half_w + (KEY_OUT - KEY_IN) / 2.0, 14.0, 44.0, 1),
            ("17_右侧相机压感条", half_w + (KEY_OUT - KEY_IN) / 2.0, -10.0, 8.0, 1),
        )
        for name, x_c, y0, y1, x_sign in key_specs:
            add_rounded_feature(m, name, x_c, (y0 + y1) / 2, kw, y1 - y0, 0.10,
                                KEY_Z0, KEY_Z1, "key")

        # 按键中线高光分割细槽（左右各一草图）
        def key_groove_r(e):
            rect(e, -3.66, 13.6, -3.56, 44.4)
            rect(e, -3.66, -9.6, -3.56, 7.6)
        begin_sketch(m)
        with sketch(m, "Right Plane") as ref:
            key_groove_r(m)
            fully_define_sketch(m)
        end_sketch(m)
        cut_x_right(m, ref, 0.32, "46_右侧按键分割线", "keygroove")

        def key_groove_l(e):
            rect(e, -3.66, 8.2, -3.56, 38.0)
            rect(e, -3.66, 43.2, -3.56, 49.8)
        begin_sketch(m)
        with sketch(m, "Right Plane") as ref:
            key_groove_l(m)
            fully_define_sketch(m)
        end_sketch(m)
        cut_x_left(m, ref, 0.32, "46b_左侧按键分割线", "keygroove")

        # 相机压感条横向防滑纹理（6 道）
        def cam_key_grip(e):
            for k in range(6):
                y = -8.5 + k * 2.8
                rect(e, -4.30, y, -2.90, y + 0.35)
        begin_sketch(m)
        with sketch(m, "Right Plane") as ref:
            cam_key_grip(m)
            fully_define_sketch(m)
        end_sketch(m)
        cut_x_right(m, ref, 0.32, "47_相机压感条防滑纹", "keygroove")

        # ==================== 48 SIM 卡托轮廓与顶出孔 ====================
        def sim_outline(e):
            rect(e, -5.90, -46.0, -1.30, -28.0)
            rect(e, -5.55, -45.65, -1.65, -28.35)
        begin_sketch(m)
        with sketch(m, "Right Plane") as ref:
            sim_outline(m)
            fully_define_sketch(m)
        end_sketch(m)
        cut_x_left(m, ref, 0.14, "48_SIM卡托轮廓缝", "gap")
        begin_sketch(m)
        with sketch(m, "Right Plane") as ref:
            sketch_circle(m, mm(-3.60), mm(-44.0), mm(0.28))
            fully_define_sketch(m)
        end_sketch(m)
        cut_x_left(m, ref, 0.45, "48b_SIM卡托顶出孔", "gap")

        # ==================== 18-20 USB-C 与扬声器 ====================
        begin_sketch(m)
        with sketch(m, "Top Plane") as ref:
            half_span = (USBC_W - USBC_H) / 2.0
            slot(m, -half_span, -USBC_Z, half_span, -USBC_Z, USBC_H)
            fully_define_sketch(m)
        end_sketch(m)
        v_before = volume_mm3(m)
        cut_y_bottom(m, ref, USBC_DEPTH, "18_USB-C跑道形接口", "gap")
        print("18 USB-C 开口 delta:", round(volume_mm3(m) - v_before, 2))

        # USB-C 金属内衬环（外 9.2x3.2 略压住开口壁，内 8.45x2.65 留通道）
        begin_sketch(m)
        with sketch(m, "Top Plane") as ref:
            slot(m, -(9.20 - 3.20) / 2.0, -USBC_Z, (9.20 - 3.20) / 2.0, -USBC_Z, 3.20)
            slot(m, -(8.45 - 2.65) / 2.0, -USBC_Z, (8.45 - 2.65) / 2.0, -USBC_Z, 2.65)
            fully_define_sketch(m)
        end_sketch(m)
        boss_y_bottom(m, ref, 0.75, "49_USB-C金属内衬环", "usbcmetal")

        begin_sketch(m)
        with sketch(m, "Front Plane") as ref:
            rect(m, -3.20, -73.70, 3.20, -69.20)
            fully_define_sketch(m)
        end_sketch(m)
        boss_z(m, ref, USBC_Z - 0.22, USBC_Z + 0.22, "19_USB-C金属舌片", "usbcmetal")

        # 舌片双面金色触点
        contacts = []
        for k in range(10):
            x = -2.52 + k * 0.56
            contacts.append((x, -71.60, 0.14, 0.80))
        for tag, z0, z1 in (("50a_USB-C上排金触点", USBC_Z + 0.22, USBC_Z + 0.25),
                            ("50b_USB-C下排金触点", USBC_Z - 0.25, USBC_Z - 0.22)):
            begin_sketch(m)
            with sketch(m, "Front Plane") as ref:
                for x, y, hw, hh in contacts:
                    rect(m, x - hw, y - hh, x + hw, y + hh)
                fully_define_sketch(m)
            end_sketch(m)
            boss_z(m, ref, z0, z1, tag, "gold")

        # 底部扬声器微孔阵列 + 麦克风
        begin_sketch(m)
        with sketch(m, "Top Plane") as ref:
            for sx in SPK_XS:
                sketch_circle(m, mm(sx), mm(-USBC_Z), mm(SPK_R))
            fully_define_sketch(m)
        end_sketch(m)
        cut_y_bottom(m, ref, 1.80, "20_底部扬声器微孔阵列", "gap")

        begin_sketch(m)
        with sketch(m, "Top Plane") as ref:
            sketch_circle(m, mm(15.0), mm(-USBC_Z), mm(0.55))
            fully_define_sketch(m)
        end_sketch(m)
        cut_y_bottom(m, ref, 1.50, "52_底部麦克风孔", "gap")

        # 顶部扬声器微孔阵列 + 麦克风
        begin_sketch(m)
        with sketch(m, "Top Plane") as ref:
            for sx in SPK_XS:
                sketch_circle(m, mm(sx), mm(-USBC_Z), mm(SPK_R))
            fully_define_sketch(m)
        end_sketch(m)
        cut_y_top(m, ref, 1.80, "53_顶部扬声器微孔阵列", "gap")

        begin_sketch(m)
        with sketch(m, "Top Plane") as ref:
            sketch_circle(m, mm(-18.0), mm(-USBC_Z), mm(0.55))
            fully_define_sketch(m)
        end_sketch(m)
        cut_y_top(m, ref, 1.50, "54_顶部麦克风孔", "gap")

        # ==================== 21-26 背面概念徽标浮雕 ====================
        for name, cx, cy, r in (
            ("21_徽标左瓣", -1.35, -6.35, 2.95),
            ("22_徽标右瓣", 1.35, -6.35, 2.95),
            ("23_徽标中部", 0.0, -5.85, 2.75),
        ):
            add_circle_feature(m, name, cx, cy, r, LOGO_Z0, LOGO_Z1, "logo")

        cut_circles_z(m, "24_徽标咬口", [(3.05, -4.15, 1.35)], 7.35, 0.26, "backglass")
        cut_circles_z(m, "25_徽标顶部凹口", [(0.0, -2.95, 0.80)], 7.35, 0.26, "backglass")
        begin_sketch(m)
        with sketch(m, "Front Plane") as ref:
            slot(m, -0.30, -3.15, 0.95, -2.35, 0.90)
            fully_define_sketch(m)
        end_sketch(m)
        boss_z(m, ref, LOGO_Z0, LOGO_Z1, "26_徽标叶片", "logo")

        # ==================== 自定义属性 ====================
        cpm = m.Extension.CustomPropertyManager("")
        props = {
            "PartNo": "iPhone20-Horizon-Concept-v3",
            "Description": "iPhone 20 概念机精细版：真全面屏 / 悬空横梁九层三摄 / 天线中框 / USB-C 金触点 / 磁吸阵列",
            "Dimensions": "72.0(W) x 148.0(H) x 7.20(T) mm; with camera plateau 11.49 mm",
            "Display": "6.4in edge-to-edge, 1.15mm symmetric bezel, polished rim",
            "Camera": "Horizon floating bar, 3x 9-layer optical lenses, dual-tone flash + LiDAR + engraving",
            "Ports": "USB-C with metal liner and dual-row gold contacts, stereo speaker grilles, SIM tray",
            "DesignLanguage": "Bezel-less / Solid-state haptics / Antenna breaks / MagSafe / USB-C + wireless",
            "Note": "Fictional concept design, not an Apple product",
        }
        for k, val in props.items():
            try:
                cpm.Add3(k, 30, val, 2)
            except Exception as exc:
                print("属性写入失败", k, exc)

        m.ForceRebuild3(False)
        apply_colors(m)
        m.ViewZoomtofit2()
        box = [round(x * 1000, 2) for x in m.GetPartBox(True)]
        bodies = m.GetBodies2(0, False)
        print("最终包围盒 mm:", box, "实体数:", len(bodies), "体积:", round(volume_mm3(m), 2), "mm3")

        sldprt = os.path.join(OUT_DIR, "iPhone20_Horizon.SLDPRT")
        step = os.path.join(OUT_DIR, "iPhone20_Horizon.step")
        if not s.save(m, sldprt):
            raise RuntimeError("SLDPRT 保存失败")
        if not s.export(m, step):
            raise RuntimeError("STEP 导出失败")
        print("SAVED:", sldprt, os.path.getsize(sldprt), "bytes")
        print("STEP:", step, os.path.getsize(step), "bytes")
        with open(os.path.join(OUT_DIR, "iphone20_build_log.json"), "w", encoding="utf-8") as fp:
            json.dump({"version": "v3", "log": LOG, "bbox_mm": box,
                       "bodies": len(bodies),
                       "final_volume_mm3": round(volume_mm3(m), 2),
                       "files": [sldprt, step]}, fp, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
