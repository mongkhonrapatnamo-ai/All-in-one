# -*- coding: utf-8 -*-
"""
rig_skin.py — เปลี่ยนสกินตัวคนในทุก rig (.bbmodel) เป็นสกินของผู้ใช้  (21 ต.ค. 2026)
  ผู้ใช้: "เปลี่ยนสกินทุกสกินใน bbmodel เป็นสกินผมให้หน่อยทั้งหมดเลย"
  สกิน = bow + prompt/skin.png (ผู้ใช้ส่งมา 18 ต.ค. — ตอนนั้นใส่แค่ bow-model.bbmodel / build_bow.py SKIN)
  rig ทุกตัว: atlas 2048x1024 ที่ resolution 256x128 (x8) — ตัวคนใช้ uv 0..64 x 0..64 = มุมซ้ายบน 512x512 ของ atlas
    -> ล้างช่องนั้นแล้ววางสกิน 64x64 ขยาย x8 แบบ NEAREST (ส่วนอื่นของ atlas = ลายอาวุธ ไม่แตะ)
  ตรวจก่อนแก้ทุกตัว: เมช/กล่องของตัวคน (ลูกของโครง P*) อยู่ใน uv 0..64 / ของอาวุธไม่มีชิ้นไหนใช้ช่องนั้น — ไม่ผ่าน = ข้ามตัวนั้น
  rig: โฟลเดอร์แพ็กหลัก + โฟลเดอร์ Epic Fight (axe / spear / scythe / ykatana) — ไม่แตะไฟล์ต้นฉบับใน * + prompt/ และแพ็กแยก
  สกินเท่าเดิมแล้ว = ข้าม / สำรองก่อนแก้ _backup/rig_skin_<เวลา>/ / ⚠ เปิด rig ค้างใน Blockbench อยู่ = ปิดแล้วเปิดใหม่ (Save จากของเก่าจะทับสกินคืน)
  python tools/rig_skin.py [--apply]   (ไม่ใส่ = ดูอย่างเดียว)
"""
import base64
import io
import json
import shutil
import sys
import time
from pathlib import Path

from PIL import Image, ImageChops

sys.stdout.reconfigure(encoding="utf-8")
TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import skeleton as SK  # noqa: E402

WORK = TOOLS.parent
SKIN = WORK / "bow + prompt" / "skin.png"
RIGS = sorted((WORK / "EpicFight - YKatana - Scythe").glob("*.bbmodel")) + sorted(WORK.glob("*.bbmodel"))
BODY = set(SK.SKELETON)
UV_SKIN = 64            # สกิน 64x64 = uv 0..64


def element_uvs(e):
    uvs = []
    if e.get("type") == "mesh":
        for f in e.get("faces", {}).values():
            uvs += list(f.get("uv", {}).values())
    else:
        for f in e.get("faces", {}).values():
            u = f.get("uv")
            if u and f.get("texture") is not None:
                uvs += [u[:2], u[2:]]
    return uvs


def parents(d):
    groups = {g["uuid"]: g["name"] for g in d.get("groups", [])}
    out = {}

    def walk(nodes, g):
        for n in nodes:
            if isinstance(n, str):
                out[n] = g
            else:
                walk(n.get("children", []), groups.get(n.get("uuid"), g))
    walk(d.get("outliner", []), None)
    return out


def check(d):
    """(ok, ข้อความ) — ตัวคนอยู่ใน uv 0..64 และอาวุธไม่ทับช่องนั้น"""
    par = parents(d)
    body_max, clash = 0.0, []
    for e in d.get("elements", []):
        uvs = element_uvs(e)
        if not uvs:
            continue
        if par.get(e["uuid"]) in BODY:
            body_max = max(body_max, max(max(u[0], u[1]) for u in uvs))
        elif min(u[0] for u in uvs) < UV_SKIN and min(u[1] for u in uvs) < UV_SKIN:
            clash.append(e.get("name"))
    if body_max > UV_SKIN + 1e-6:
        return False, f"ตัวคนใช้ uv เกิน {UV_SKIN} ({body_max:g})"
    if clash:
        return False, f"ชิ้นอาวุธใช้ช่องสกิน: {clash[:4]}"
    return True, ""


def main(argv):
    apply = "--apply" in argv
    skin = Image.open(SKIN).convert("RGBA")
    if skin.size != (64, 64):
        raise SystemExit(f"✘ สกินไม่ใช่ 64x64 ({skin.size})")
    bk = WORK / "_backup" / f"rig_skin_{time.strftime('%Y%m%d-%H%M%S')}"
    n = 0
    for rig in RIGS:
        d = json.loads(rig.read_text(encoding="utf-8"))
        tex = d.get("textures") or []
        res_w = (d.get("resolution") or {}).get("width")
        if len(tex) != 1 or not str(tex[0].get("source", "")).startswith("data:image/png;base64,") or not res_w:
            print(f"  ข้าม {rig.name}: ลายไม่ใช่ atlas เดียวแบบฝังในไฟล์")
            continue
        atlas = Image.open(io.BytesIO(base64.b64decode(tex[0]["source"].split(",", 1)[1]))).convert("RGBA")
        k = atlas.width // res_w
        if k < 1 or atlas.width != res_w * k or atlas.height != (d["resolution"]["height"]) * k:
            print(f"  ข้าม {rig.name}: ขนาด atlas {atlas.size} ไม่ตรง resolution {d['resolution']}")
            continue
        ok, why = check(d)
        if not ok:
            print(f"  ข้าม {rig.name}: {why}")
            continue
        S = UV_SKIN * k
        big = skin.resize((S, S), Image.NEAREST)
        if ImageChops.difference(atlas.crop((0, 0, S, S)), big).getbbox() is None:
            print(f"  {rig.relative_to(WORK).as_posix()}: สกินผู้ใช้อยู่แล้ว")
            continue
        n += 1
        print(f"  {'เปลี่ยน' if apply else 'จะเปลี่ยน'} {rig.relative_to(WORK).as_posix()} (atlas {atlas.width}x{atlas.height} x{k} ช่อง {S}x{S})")
        if not apply:
            continue
        img = atlas.copy()
        img.paste(Image.new("RGBA", (S, S), (0, 0, 0, 0)), (0, 0))
        img.paste(big, (0, 0))
        buf = io.BytesIO()
        img.save(buf, "PNG")
        dst = bk / rig.relative_to(WORK)
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(rig, dst)
        tex[0]["source"] = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
        rig.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    if apply and n:
        print(f"เปลี่ยนสกิน {n} rig / สำรองของเดิม {bk}")
    elif not apply and n:
        print("(ดูอย่างเดียว — เติม --apply เพื่อเขียน)")


if __name__ == "__main__":
    main(sys.argv[1:])
