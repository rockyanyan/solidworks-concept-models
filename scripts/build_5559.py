"""
根据 DLL-5559-4R-V0 (DL42002-4R-V0, 2x2P 4.2mm 母胶壳) 厂商规格书图纸重建。
规格书：C22367891.pdf 第 7 页 DL42002(DLL-5559)-4R-V0 (4 Circuits)
主尺寸：长(Z) 24.1±0.5、主体截面 9.7±0.4 x 9.7±0.4、含翼总高 11.8±0.4、孔距 4.2±0.2

坐标约定：
  Z=0        C向视图（插合面 / 前端面）
  Z=24.1     尾端面（端子插入方向看）
  X          列方向（2 列，中心 ±2.1）
  Y          行方向（2 行，中心 ±2.1）
孔位（前端面 C向视图）：4(-2.1,+2.1) 3(+2.1,+2.1) / 2(-2.1,-2.1) 1(+2.1,-2.1)
"""
import sys
import os
import json

sys.path.insert(0, r"C:\Users\Administrator\.workbuddy\skills\solidworks-automation\scripts")
from sw_connect import mm
from sw_session import SolidWorksSession
from sw_part import sketch, sketch_line, sketch_corner_rectangle, _ensure_sketch_selected
from sw_appearance import set_document_appearance, verify_appearance
from sw_sketch_quality import fully_define_sketch

OUT_DIR = r"C:\Users\Administrator\WorkBuddy\2026-12-29-14-20-18\output"
os.makedirs(OUT_DIR, exist_ok=True)

# ---------------- 厂商图纸尺寸 (mm) ----------------
PITCH = 4.2               # 孔距（行距/列距）4.2±0.2
CAV = 3.5                 # 端子腔方孔边长
BODY_W = 9.7              # 主体 X 宽 9.7±0.4
BODY_H = 9.7              # 主体 Y 高 9.7±0.4
BODY_L = 24.1             # 插合深度/总长 24.1±0.5
TOTAL_H = 11.8            # 含翼总高 11.8±0.4
KEY_C = 0.7               # 2/3 号腔下两角防呆倒角
WING_T = 1.05             # 上下翼单侧伸出 (11.8-9.7)/2

HALF_CAV = CAV / 2.0
HALF_W = BODY_W / 2.0
HALF_H = BODY_H / 2.0
P = PITCH / 2.0           # ±2.1

LOG = []


def poly(model, pts):
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        seg = sketch_line(model, mm(x1), mm(y1), mm(x2), mm(y2))
        if seg is None:
            raise RuntimeError(f"草图线段创建失败: {(x1, y1)} -> {(x2, y2)}")


def rect(model, x1, y1, x2, y2):
    sketch_corner_rectangle(model, mm(x1), mm(y1), mm(x2), mm(y2))


def begin_sketch(model):
    model.ClearSelection2(True)
    model.SketchManager.AddToDB = True
    model.SketchManager.DisplayWhenAdded = False


def end_sketch(model, ref):
    model.SketchManager.AddToDB = False
    model.SketchManager.DisplayWhenAdded = True
    return ref


def boss_z(model, ref, z0, z1, name):
    """沿 +Z 从 z0 拉伸至 z1（mm），起始偏移用 T0=3"""
    _ensure_sketch_selected(model, ref)
    f = model.FeatureManager.FeatureExtrusion3(
        True, False, False, 0, 0, mm(z1 - z0), 0.0,
        False, False, False, False, 0.0, 0.0,
        False, False, False, False, True, False, True,
        0 if abs(z0) < 1e-9 else 3, mm(z0), False
    )
    if f is None:
        raise RuntimeError(f"凸台拉伸失败: {name}")
    f.Name = name
    return f


def cut_z(model, ref, z0, depth, name, through=False):
    """沿 +Z 从 z0 切入 depth（mm）；through=True 时完全贯穿"""
    _ensure_sketch_selected(model, ref)
    end_cond = 1 if through else 0
    f = model.FeatureManager.FeatureCut4(
        True, False, True, end_cond, 0,
        mm(depth) if not through else mm(BODY_L + 10), 0,
        False, False, False, False, 0.0, 0.0,
        False, False, False, False, False,
        True, True, False, False,
        False, 0 if abs(z0) < 1e-9 else 3, mm(z0), False, False
    )
    if f is None:
        raise RuntimeError(f"切除失败: {name}")
    f.Name = name
    return f


def boss_x_symmetric(model, ref, half_x, name):
    """在 Right Plane 草图双向对称拉伸 X∈[-half_x, +half_x]
    Right Plane 坐标映射：草图 (u,v) -> 实体 (Y=v, Z=-u)
    """
    _ensure_sketch_selected(model, ref)
    f = model.FeatureManager.FeatureExtrusion3(
        False, False, False, 0, 0, mm(half_x), mm(half_x),
        False, False, False, False, 0.0, 0.0,
        False, False, False, False, True, False, True,
        0, 0.0, False
    )
    if f is None:
        raise RuntimeError(f"对称凸台拉伸失败: {name}")
    f.Name = name
    return f


def volume_mm3(model):
    bodies = model.GetBodies2(0, False)
    if not bodies:
        return 0.0
    mp = model.Extension.CreateMassProperty
    return float(mp.Volume) * 1e9


def main():
    with SolidWorksSession(version=None, visible=True) as s:
        model = s.new_part()
        begin_sketch(model)
        with sketch(model, "Front Plane") as ref:
            rect(model, -HALF_W, -HALF_H, HALF_W, HALF_H)
            fully_define_sketch(model)
        end_sketch(model, ref)
        boss_z(model, ref, 0, BODY_L, "01_主体胶壳")
        v = volume_mm3(model)
        LOG.append(("01_主体胶壳", round(v, 2)))
        print("01 主体:", round(v, 2), "mm3")

        # 02 前端面顶部中央防呆凸键（尾端面看为底部中央凸台）
        begin_sketch(model)
        with sketch(model, "Front Plane") as ref:
            rect(model, -1.6, HALF_H, 1.6, HALF_H + 1.1)
            fully_define_sketch(model)
        end_sketch(model, ref)
        boss_z(model, ref, 0, 3.0, "02_前端顶防呆凸键")
        print("02 顶凸键:", round(volume_mm3(model), 2), "mm3")

        # 03 顶面两条纵向细导轨（沿 Z 全长，形成顶面双纵向筋线）
        begin_sketch(model)
        with sketch(model, "Front Plane") as ref:
            rect(model, -4.3, HALF_H, -3.8, HALF_H + 0.2)
            rect(model, 3.8, HALF_H, 4.3, HALF_H + 0.2)
            fully_define_sketch(model)
        end_sketch(model, ref)
        boss_z(model, ref, 0, BODY_L, "03_顶面双纵向导轨")
        print("03 纵向导轨:", round(volume_mm3(model), 2), "mm3")

        # 04 四个 3.5x3.5 方形端子腔，贯穿全长
        begin_sketch(model)
        with sketch(model, "Front Plane") as ref:
            for cx in (-P, P):
                for cy in (-P, P):
                    rect(model, cx - HALF_CAV, cy - HALF_CAV, cx + HALF_CAV, cy + HALF_CAV)
            fully_define_sketch(model)
        end_sketch(model, ref)
        cut_z(model, ref, 0, BODY_L, "04_四个端子腔贯穿", through=True)
        v4 = volume_mm3(model)
        LOG.append(("04_四个端子腔贯穿", round(v4, 2)))
        print("04 端子腔:", round(v4, 2), "mm3")

        # 05 2/3 号腔下两角防呆倒角（贯穿全长，前端/尾端两视图均可见）
        begin_sketch(model)
        with sketch(model, "Front Plane") as ref:
            for cx, cy in ((-P, -P), (P, P)):  # 2号腔(-2.1,-2.1) 与 3号腔(+2.1,+2.1)
                x_l, x_r, y_b = cx - HALF_CAV, cx + HALF_CAV, cy - HALF_CAV
                poly(model, [(x_l, y_b), (x_l + KEY_C, y_b), (x_l, y_b + KEY_C)])
                poly(model, [(x_r, y_b), (x_r, y_b + KEY_C), (x_r - KEY_C, y_b)])
            fully_define_sketch(model)
        end_sketch(model, ref)
        boss_z(model, ref, 0, BODY_L, "05_2与3号腔防呆倒角")
        print("05 腔防呆倒角:", round(volume_mm3(model), 2), "mm3")

        # 06 C向视图前端面左下外角 45° 倒角（切除）
        begin_sketch(model)
        with sketch(model, "Front Plane") as ref:
            poly(model, [(-HALF_W, -HALF_H), (-HALF_W + 1.3, -HALF_H), (-HALF_W, -HALF_H + 1.3)])
            fully_define_sketch(model)
        end_sketch(model, ref)
        cut_z(model, ref, 0, 3.0, "06_前端左下外角倒角")
        print("06 外角倒角:", round(volume_mm3(model), 2), "mm3")

        # 07 上下对称梯形侧翼（Y-Z 平面带斜边，沿 X 全宽对称拉伸）
        #     Right Plane 草图 (u,v) -> 实体 (Y=v, Z=-u)
        begin_sketch(model)
        with sketch(model, "Right Plane") as ref:
            # 上翼：Z=10..19，Y 由 4.85 斜升至 5.90 后斜回
            poly(model, [(-10.0, HALF_H), (-12.0, TOTAL_H / 2),
                         (-17.0, TOTAL_H / 2), (-19.0, HALF_H)])
            # 下翼：对称
            poly(model, [(-10.0, -HALF_H), (-12.0, -TOTAL_H / 2),
                         (-17.0, -TOTAL_H / 2), (-19.0, -HALF_H)])
            fully_define_sketch(model)
        end_sketch(model, ref)
        v6 = volume_mm3(model)
        boss_x_symmetric(model, ref, HALF_W, "07_上下梯形侧翼")
        v7 = volume_mm3(model)
        LOG.append(("07_上下梯形侧翼", round(v7, 2)))
        print("07 上下翼:", round(v7, 2), "mm3, delta:", round(v7 - v6, 2))

        # 08 尾端右下角斜切凸耳（对应侧视图右下角斜角）
        begin_sketch(model)
        with sketch(model, "Right Plane") as ref:
            poly(model, [(-21.6, -HALF_H), (-BODY_L, -HALF_H),
                         (-BODY_L, -HALF_H - 1.0), (-22.6, -HALF_H - 1.0)])
            fully_define_sketch(model)
        end_sketch(model, ref)
        boss_x_symmetric(model, ref, HALF_W, "08_尾端下凸耳")
        print("08 尾端下凸耳:", round(volume_mm3(model), 2), "mm3")

        # 外观：白色 PA66
        model.ClearSelection2(True)
        ok = set_document_appearance(model, (0.93, 0.93, 0.91))
        app = verify_appearance(model, (0.93, 0.93, 0.91))
        print("外观:", ok, app)

        # 自定义属性
        cpm = model.Extension.CustomPropertyManager("")
        props = {
            "PartNo": "DLL-5559-4R-V0 / DL42002(DLL-5559)-4R-V0",
            "Description": "2x2P 4.2mm 带翅白色母端子胶壳 (PA66 UL94V-0)",
            "Pitch": "4.2mm x 4.2mm",
            "Dimensions": "24.1(L) x 9.7(W) x 11.8(H incl. wings) mm",
            "Pinout": "1-红(充电中信12V+); 2-白(充电完成信号12V+); 3-黑(公共负极); 4-空",
            "Source": "JLCPCB C22367891 / ZHE JIANG DELI CONNECTORS DL42002-4R-V0 规格书 p7",
        }
        for k, val in props.items():
            try:
                cpm.Add3(k, 30, val, 2)
            except Exception as exc:
                print("属性写入失败", k, exc)

        model.ForceRebuild3(False)
        model.ViewZoomtofit2()

        sldprt = os.path.join(OUT_DIR, "5559-2x2P_HG_White.sldprt")
        step = os.path.join(OUT_DIR, "5559-2x2P_HG_White.step")
        if not s.save(model, sldprt):
            raise RuntimeError("SLDPRT 保存失败")
        if not s.export(model, step):
            raise RuntimeError("STEP 导出失败")
        print("SAVED:", sldprt, os.path.getsize(sldprt), "bytes")
        print("STEP:", step, os.path.getsize(step), "bytes")
        with open(os.path.join(OUT_DIR, "build_log.json"), "w", encoding="utf-8") as fp:
            json.dump({"log": LOG, "final_volume_mm3": round(volume_mm3(model), 2),
                       "appearance": app, "files": [sldprt, step]}, fp, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
