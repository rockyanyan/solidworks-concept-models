import sys, os, json
sys.path.insert(0, r"C:\Users\Administrator\.workbuddy\skills\solidworks-automation\scripts")
from sw_session import SolidWorksSession
from sw_review import run_review

OUT = r"C:\Users\Administrator\WorkBuddy\2026-12-29-14-20-18\output"
sldprt = os.path.join(OUT, "5559-2x2P_HG_White.sldprt")
step = os.path.join(OUT, "5559-2x2P_HG_White.step")
review_dir = os.path.join(OUT, "review")
os.makedirs(review_dir, exist_ok=True)

with SolidWorksSession(version=None, visible=True) as s:
    model = s.open(sldprt, silent=True)
    model.ForceRebuild3(False)
    report, report_path = run_review(
        model, review_dir, basename="5559",
        views=["isometric", "front", "back", "top", "right"],
        expected_outputs=[sldprt, step],
    )
    print("REPORT:", report_path)
    print("EVALUATION:", json.dumps(report.get("evaluation"), ensure_ascii=False))
    print("CHECKS:", json.dumps(report.get("checks"), ensure_ascii=False))
    print("SUMMARY:", json.dumps(report.get("summary", {}), ensure_ascii=False)[:1500])
    print("FILES:", [k for k in report.keys()])
