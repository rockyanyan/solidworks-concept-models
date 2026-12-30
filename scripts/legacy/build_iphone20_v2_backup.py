"""
iPhone 20「Horizon / 无界」概念机 — SolidWorks 参数化建模

设计语言（幻想概念，2030 世代）：
  - 真全面屏：屏下前摄 + 屏下 Face ID，正面无任何开孔、无灵动岛
  - 等宽 1.15 mm 极窄边框，2.5D 微曲盖板，钛金属一体中框
  - 背部「Horizon」横向悬浮相机横梁：两端桥脚与机身相连，中段离背板 0.60 mm 悬空
  - 三摄横排（主摄/超广角/长焦）+ 闪光灯 + LiDAR + 麦克风孔
  - MagSafe 磁吸环与定位圈（背部中央）
  - 全无线设计：底部无 USB-C / 无扬声器开孔；两侧为固态压感按键条

坐标约定（mm）：
  X 宽 [-36, +36]，Y 高 [-74, +74]，Z 厚 [0 正面 .. 7.2 背面]，镜头朝 +Z

v2 增补：背面 MagSafe 环中央的 Apple 风格概念徽标浮雕、底部 USB-C 全功能接口
（跑道形开口 + 金属舌片）与两侧扬声器微孔阵列。
"""
import sys
import os
import json

sys.path.insert(0, r"C:\Users\Administrator\.workbuddy\skills\solidworks-automation\scripts")
from sw_connect import mm
from sw_session import SolidWorksSession
from sw_part import sketch, sketch_line, sketch_arc, sketch_circle, sketch_slot, _ensure_sketch_selected
from sw_sketch_quality import fully_define_sketch
from sw_appearance import material_variant, material_values, get_material_property_values, verify_appearance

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
BRIDGE_X = 6.0                 # 两端桥脚宽度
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

# v2: USB-C 接口与扬声器微孔（底端面 Y=-74）
USBC_Z = 3.675                 # 接口中心高度（机身厚度中点）
USBC_W, USBC_H = 8.40, 2.60    # USB-C 孔宽 x 高
USBC_R = USBC_H / 2.0
USBC_DEPTH = 4.20              # 从底端面切入深度
SPK_R = 0.45                   # 扬声器微孔半径
SPK_XS = (6.6, 8.3, 10.0, 11.7, -6.6, -8.3, -10.0, -11.7)

# v2: 背面概念徽标（位于 MagSafe 环中心）
LOGO_Z0, LOGO_Z1 = 7.30, 7.52

LOG = []


# ---------------- 草图基元 ----------------
def begin_sketch(model):
    model.ClearSelection2(True)
    model.SketchManager.AddToDB = True
    model.SketchManager.DisplayWhenAdded = False


def end_sketch(model):
    model.SketchManager.AddToDB = False
    model.SketchManager.DisplayWhenAdded = True


def rounded_rect(model, cx, cy, w, h, r):
    """4 条直线 + 4 段 90° 圆弧构成闭合圆角矩形（mm）"""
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


def slot(model, x1, y1, x2, y2, r):
    sketch_slot(model, mm(x1), mm(y1), mm(x2), mm(y2), mm(r))


# ---------------- 特征基元 ----------------
def boss_z(model, ref, z0, z1, name):
    _ensure_sketch_selected(model, ref)
    f = model.FeatureManager.FeatureExtrusion3(
        True, False, False, 0, 0, mm(z1 - z0), 0.0,
        False, False, False, False, 0.0, 0.0,
        False, False, False, False, True, False, True,
        0 if abs(z0) < 1e-9 else 3, mm(z0), False)
    if f is None:
        raise RuntimeError(f"凸台拉伸失败: {name}")
    f.Name = name
    return f


def cut_z(model, ref, z0, depth, name):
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
    return f


def cut_y_from_bottom(model, ref, depth, name):
    """Top Plane 草图：从底端面 Y=-74 向 +Y 切入 depth（mm）。
    Top Plane 草图坐标 (u,v) -> 实体 (X=u, Z=-v)。
    """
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
    return f


def volume_mm3(model):
    return float(model.Extension.CreateMassProperty.Volume) * 1e9


def add_rounded_feature(model, name, cx, cy, w, h, r, z0, z1):
    begin_sketch(model)
    with sketch(model, "Front Plane") as ref:
        rounded_rect(model, cx, cy, w, h, r)
        fully_define_sketch(model)
    end_sketch(model)
    boss_z(model, ref, z0, z1, name)
    v = volume_mm3(model)
    LOG.append((name, round(v, 2)))
    print(f"{name}: vol={v:.2f} mm3")
    return ref


def add_circle_feature(model, name, x, y, r, z0, z1):
    begin_sketch(model)
    with sketch(model, "Front Plane") as ref:
        sketch_circle(model, mm(x), mm(y), mm(r))
        fully_define_sketch(model)
    end_sketch(model)
    boss_z(model, ref, z0, z1, name)
    v = volume_mm3(model)
    LOG.append((name, round(v, 2)))
    print(f"{name}: vol={v:.2f} mm3")
    return ref


# ---------------- 按面几何着色 ----------------
def paint_faces(model):
    """按面几何精确分色，应在最终 ForceRebuild3 之后调用。"""
    body = model.GetBodies2(0, False)[0]
    palette = {
        "screen": (0.012, 0.014, 0.020),
        "titanium": (0.22, 0.23, 0.25),
        "backglass": (0.155, 0.175, 0.215),
        "silver": (0.68, 0.70, 0.73),
        "gap": (0.06, 0.065, 0.075),
        "lensbarrel": (0.78, 0.79, 0.81),
        "lensblack": (0.018, 0.020, 0.025),
        "lensglass": (0.040, 0.070, 0.180),
        "flash": (0.96, 0.91, 0.76),
        "key": (0.46, 0.47, 0.50),
        "logo": (0.86, 0.87, 0.89),
    }
    counts = {k: 0 for k in palette}
    for face in body.GetFaces():
        box = [v * 1000.0 for v in face.GetBox]
        x0, y0, z0, x1, y1, z1 = box
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        dx, dy, dz = x1 - x0, y1 - y0, z1 - z0

        kind = "titanium"
        if dz < 0.12:  # 仅对近似水平面分类
            if abs(z1 - LOGO_Z1) < 0.06 and abs(cx) < 6 and abs(cy - MAG_XY[1]) < 7:
                kind = "logo"                         # 背面概念徽标浮雕
            elif abs(z1 - (USBC_Z + 0.22)) < 0.06 and dx < 8 and dy < 6:
                kind = "silver"                       # USB-C 内部金属舌片
            elif z1 < 0.25 and dx > 50 and dy > 100:
                kind = "screen"                       # 全面屏盖板正面
            elif abs(z1 - 7.35) < 0.08 and dx > 50 and dy > 100:
                kind = "backglass"                    # 陶瓷背板大面
            elif abs(z1 - 7.35) < 0.08 and 22 < dx < 30 and 22 < dy < 30:
                kind = "silver"                       # MagSafe 磁吸环
            elif abs(z1 - 9.85) < 0.08 and dx > 40 and dy > 15:
                kind = "silver"                       # Horizon 横梁顶面
            elif abs(z1 - 7.95) < 0.08 and dx > 40 and dy > 15:
                kind = "gap"                          # 悬浮梁底面（悬空缝）
            elif abs(z1 - 11.35) < 0.08 and dx < 8:
                kind = "lensglass"                    # 镜片玻璃
            elif abs(z1 - 11.28) < 0.08 and dx < 10:
                kind = "lensblack"                    # 镜头黑圈
            elif abs(z1 - 11.10) < 0.08 and dx < 13:
                kind = "lensbarrel"                   # 镜筒金属环顶
            elif abs(z1 - 10.08) < 0.08 and dx < 5:
                kind = "flash"                        # 闪光灯
            elif abs(z1 - 10.05) < 0.08 and dx < 4:
                kind = "lensblack"                    # LiDAR
        if kind == "titanium" and abs(cx) > 35.9 and 1.5 < dz < 3.5 and dx < 0.6:
            kind = "key"                              # 侧边固态压感条

        try:
            face.MaterialPropertyValues = material_variant(material_values(palette[kind],
                                                                          specular=0.65))
            counts[kind] += 1
        except Exception as exc:
            print("面着色失败:", kind, str(exc)[:80])
    print("面着色统计:", counts)
    return counts


def main():
    with SolidWorksSession(version=None, visible=True) as s:
        # 关闭同名旧文档，避免覆盖保存失败
        try:
            s.close(title="iPhone20_Horizon.SLDPRT")
        except Exception:
            pass
        m = s.new_part()

        # 01 钛金属一体中框（平面大圆角 R12）
        add_rounded_feature(m, "01_钛金属中框", 0, 0, W, H, R_CORNER, BODY_Z0, BODY_Z1)

        # 02 全面屏盖板玻璃（1.15 mm 等宽边框，无任何开孔）
        add_rounded_feature(m, "02_真全面屏玻璃", 0, 0,
                            W - 2 * BEZEL, H - 2 * BEZEL, R_CORNER - 0.8,
                            SCREEN_Z0, SCREEN_Z1)

        # 03 陶瓷背板玻璃
        add_rounded_feature(m, "03_背板玻璃", 0, 0,
                            W - 1.6, H - 1.6, R_CORNER - 0.6,
                            BACK_Z0, BACK_Z1)

        # 04 Horizon 相机横梁左右桥脚（连接背板，中段留悬空缝）
        for sign, tag in ((-1, "左"), (1, "右")):
            x_c = sign * (CAM_X - BRIDGE_X / 2.0)
            add_rounded_feature(m, f"04_{tag}桥脚", x_c, (CAM_Y0 + CAM_Y1) / 2,
                                BRIDGE_X, CAM_Y1 - CAM_Y0, 2.5,
                                BRIDGE_Z0, BRIDGE_Z1)

        # 05 Horizon 悬浮横梁主体
        add_rounded_feature(m, "05_Horizon悬浮相机横梁", 0, (CAM_Y0 + CAM_Y1) / 2,
                            2 * CAM_X, CAM_Y1 - CAM_Y0, BAR_R,
                            BAR_Z0, BAR_Z1)

        # 06 三颗镜头金属镜筒
        for i, lx in enumerate(LENS_XS, start=1):
            add_circle_feature(m, f"06_镜头{i}镜筒", lx, LENS_Y, LENS_R, 9.80, 11.10)

        # 07 三颗镜头黑色内圈
        for i, lx in enumerate(LENS_XS, start=1):
            add_circle_feature(m, f"07_镜头{i}黑圈", lx, LENS_Y, RING_R, 11.05, 11.28)

        # 08 三颗镜片玻璃
        for i, lx in enumerate(LENS_XS, start=1):
            add_circle_feature(m, f"08_镜头{i}镜片", lx, LENS_Y, GLASS_R, 11.23, 11.35)

        # 09 闪光灯 / LiDAR
        add_circle_feature(m, "09_闪光灯", FLASH_XY[0], FLASH_XY[1], FLASH_R, 9.80, 10.08)
        add_circle_feature(m, "10_LiDAR扫描仪", LIDAR_XY[0], LIDAR_XY[1], LIDAR_R, 9.80, 10.05)

        # 11 麦克风微孔（切除）
        begin_sketch(m)
        with sketch(m, "Front Plane") as ref:
            sketch_circle(m, mm(MIC_XY[0]), mm(MIC_XY[1]), mm(MIC_R))
            fully_define_sketch(m)
        end_sketch(m)
        cut_z(m, ref, 8.90, 1.50, "11_麦克风微孔")

        # 12 MagSafe 磁吸环 + 定位点
        begin_sketch(m)
        with sketch(m, "Front Plane") as ref:
            ring(m, MAG_XY[0], MAG_XY[1], MAG_RO, MAG_RI)
            fully_define_sketch(m)
        end_sketch(m)
        boss_z(m, ref, 7.30, 7.55, "12_MagSafe磁吸环")

        # 14 两侧固态压感按键条（无机械开孔）
        half_w = W / 2.0
        kw = KEY_OUT + KEY_IN
        for name, x_c, y0, y1, x_sign in (
            ("14_左侧音量触感条", -half_w - (KEY_OUT - KEY_IN) / 2.0, 8.0, 38.0, -1),
            ("15_左侧操作触感条", -half_w - (KEY_OUT - KEY_IN) / 2.0, 43.0, 50.0, -1),
            ("16_右侧电源触感条", half_w + (KEY_OUT - KEY_IN) / 2.0, 14.0, 44.0, 1),
            ("17_右侧相机压感条", half_w + (KEY_OUT - KEY_IN) / 2.0, -10.0, 8.0, 1),
        ):
            add_rounded_feature(m, name, x_c, (y0 + y1) / 2, kw, y1 - y0, 0.10,
                                KEY_Z0, KEY_Z1)

        # ---- v2 增补：底部 USB-C 全功能接口 + 扬声器微孔 ----
        begin_sketch(m)
        with sketch(m, "Top Plane") as ref:
            half_span = (USBC_W - USBC_H) / 2.0
            # CreateSketchSlot 第 2 参为槽总宽（非半径）
            slot(m, -half_span, -USBC_Z, half_span, -USBC_Z, USBC_H)
            fully_define_sketch(m)
        end_sketch(m)
        v_before = volume_mm3(m)
        cut_y_from_bottom(m, ref, USBC_DEPTH, "18_USB-C跑道形接口")
        print("18 USB-C 开口:", round(volume_mm3(m), 2), "mm3, delta:",
              round(volume_mm3(m) - v_before, 2))
        for f in m.GetBodies2(0, False)[0].GetFaces():
            fx0, fy0, fz0, fx1, fy1, fz1 = [v * 1000 for v in f.GetBox]
            if -74.1 <= fy0 <= -70.0 and fy1 <= -69.5 and (fy1 - fy0) > 3.0 and (fx1 - fx0) < 12:
                print("   底面槽壁:", "Y", round(fy0, 2), round(fy1, 2),
                      "X", round(fx0, 2), round(fx1, 2),
                      "Z", round(fz0, 2), round(fz1, 2))

        begin_sketch(m)
        with sketch(m, "Front Plane") as ref:
            rect(m, -3.20, -73.70, 3.20, -69.20)   # 尾端与槽底壁重叠，确保合并
            fully_define_sketch(m)
        end_sketch(m)
        boss_z(m, ref, USBC_Z - 0.22, USBC_Z + 0.22, "19_USB-C金属舌片")
        print("19 金属舌片:", round(volume_mm3(m), 2), "mm3")

        begin_sketch(m)
        with sketch(m, "Top Plane") as ref:
            for sx in SPK_XS:
                sketch_circle(m, mm(sx), mm(-USBC_Z), mm(SPK_R))
            fully_define_sketch(m)
        end_sketch(m)
        cut_y_from_bottom(m, ref, 1.80, "20_底部扬声器微孔阵列")
        print("20 扬声器孔:", round(volume_mm3(m), 2), "mm3")

        # ---- v2 增补：背面 MagSafe 环中央的概念徽标浮雕 ----
        for name, cx, cy, r in (
            ("21_徽标左瓣", -1.35, -6.35, 2.95),
            ("22_徽标右瓣", 1.35, -6.35, 2.95),
            ("23_徽标中部", 0.0, -5.85, 2.75),
        ):
            add_circle_feature(m, name, cx, cy, r, LOGO_Z0, LOGO_Z1)

        begin_sketch(m)
        with sketch(m, "Front Plane") as ref:
            sketch_circle(m, mm(3.05), mm(-4.15), mm(1.35))
            fully_define_sketch(m)
        end_sketch(m)
        cut_z(m, ref, 7.35, 0.26, "24_徽标咬口")

        begin_sketch(m)
        with sketch(m, "Front Plane") as ref:
            sketch_circle(m, mm(0.0), mm(-2.95), mm(0.80))
            fully_define_sketch(m)
        end_sketch(m)
        cut_z(m, ref, 7.35, 0.26, "25_徽标顶部凹口")

        begin_sketch(m)
        with sketch(m, "Front Plane") as ref:
            slot(m, -0.30, -3.15, 0.95, -2.35, 0.90)
            fully_define_sketch(m)
        end_sketch(m)
        boss_z(m, ref, LOGO_Z0, LOGO_Z1, "26_徽标叶片")
        print("26 徽标完成:", round(volume_mm3(m), 2), "mm3")

        # 自定义属性（概念设计元数据）
        cpm = m.Extension.CustomPropertyManager("")
        props = {
            "PartNo": "iPhone20-Horizon-Concept",
            "Description": "iPhone 20 概念机：真全面屏无开孔 / 钛金属中框 / 悬浮横梁三摄 / USB-C 全功能接口 / 背面概念徽标",
            "Dimensions": "72.0(W) x 148.0(H) x 7.20(T) mm; with camera plateau 11.35 mm",
            "Display": "6.4in edge-to-edge, 1.15mm symmetric bezel, under-display camera & Face ID",
            "Camera": "Horizon floating bar, 3x lenses dia 11.2mm, flash + LiDAR + mic",
            "Ports": "USB-C 8.4x2.6mm full-function port with metal tongue + stereo speaker micro-holes",
            "DesignLanguage": "Bezel-less / Solid-state haptics / USB-C + wireless / MagSafe",
            "Note": "Fictional concept design, not an Apple product",
        }
        for k, val in props.items():
            try:
                cpm.Add3(k, 30, val, 2)
            except Exception as exc:
                print("属性写入失败", k, exc)

        m.ForceRebuild3(False)
        # 重建完成后再按面几何分色，避免颜色被重建重置
        paint_faces(m)
        m.ViewZoomtofit2()
        box = [round(x * 1000, 2) for x in m.GetPartBox(True)]
        print("最终包围盒 mm:", box, "体积:", round(volume_mm3(m), 2), "mm3")

        sldprt = os.path.join(OUT_DIR, "iPhone20_Horizon.SLDPRT")
        step = os.path.join(OUT_DIR, "iPhone20_Horizon.step")
        if not s.save(m, sldprt):
            raise RuntimeError("SLDPRT 保存失败")
        if not s.export(m, step):
            raise RuntimeError("STEP 导出失败")
        print("SAVED:", sldprt, os.path.getsize(sldprt), "bytes")
        print("STEP:", step, os.path.getsize(step), "bytes")
        with open(os.path.join(OUT_DIR, "iphone20_build_log.json"), "w", encoding="utf-8") as fp:
            json.dump({"log": LOG, "bbox_mm": box,
                       "final_volume_mm3": round(volume_mm3(m), 2),
                       "files": [sldprt, step]}, fp, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
