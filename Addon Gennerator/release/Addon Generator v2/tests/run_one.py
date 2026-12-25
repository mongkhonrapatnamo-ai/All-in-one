# -*- coding: utf-8 -*-
"""ลองให้ AI สร้างโปรเจกต์เดียวจาก command line (ไม่ต้องเปิดเว็บ)

    python tests\\run_one.py "ดาบไฟ ดาเมจ 10 ฟันแล้วติดไฟ" weapon [ไฟล์/โฟลเดอร์ ...]
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "agent"))
sys.stdout.reconfigure(encoding="utf-8")

from core.pipeline import Pipeline  # noqa: E402
from core.project import Project  # noqa: E402

req = sys.argv[1]
cat = sys.argv[2] if len(sys.argv) > 2 else "misc"
p = Project.create("_run_" + cat, cat)
for f in sys.argv[3:]:
    p.import_path(Path(f))
res = Pipeline(p).run(req)
print("\nผล:", "ผ่าน" if res.get("ok") else "ไม่ผ่าน", res.get("error", ""))
print("โฟลเดอร์:", p.dir)
