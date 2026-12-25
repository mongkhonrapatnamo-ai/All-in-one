# -*- coding: utf-8 -*-
"""
install_particles.py — ใส่ particle จากแพ็ก particle ของผู้ใช้ (particles/*.json + textures/particle/*.png) เข้าแพ็กหลัก  (21 ต.ค. 2026)
  ผู้ใช้: "ทำดาบหมูเสร็จแล้ว skill 1 3 ... ต้องปรับ particle ใหม่" + zip สกิล1/s1pig.zip สกิล3/s3pig.zip
  - ไฟล์ลง RP/particles/<หมวด>/ ลายลง RP/textures/particle/<หมวด>/ (หมวดตามกฎ tools/packpaths.py FX_RULES)
  - path ลายในไฟล์ -> path ใหม่ (textures/particle/<หมวด>/<ชื่อ>)
  - --rename old=new : เปลี่ยนชื่อ particle (identifier shadow:old -> shadow:new, ชื่อไฟล์ + ชื่อลายตาม) — ใช้ตอนชื่อชนของเดิมในแพ็ก
  - --time  name=วินาที : ตั้ง emitter_lifetime_once.active_time ใหม่ (ชื่อหลัง rename)
  - identifier ชนกับไฟล์อื่นในแพ็ก (ที่ไม่ใช่ไฟล์ที่จะทับ) = หยุด ไม่เขียน
  - ไฟล์ที่ทับ สำรองไว้ _backup/install_particles_<เวลา>/
  python tools/install_particles.py <โฟลเดอร์ต้นทาง> [--rename a=b] [--time a=10] [--apply]   (ไม่ใส่ --apply = ดูอย่างเดียว)
"""
import json
import shutil
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import jsonc  # noqa: E402
import packpaths as _pp  # noqa: E402

WORK = TOOLS.parent
PACK = WORK / "EpicFight - YKatana - Scythe"
RP = PACK / "RP"


def opts(argv, flag):
    out = {}
    for i, a in enumerate(argv):
        if a == flag and i + 1 < len(argv):
            k, v = argv[i + 1].split("=", 1)
            out[k] = v
    return out


def pack_ids():
    """identifier -> ไฟล์ ของ particle ที่มีในแพ็กแล้ว"""
    out = {}
    for f in (RP / "particles").rglob("*.json"):
        try:
            out[jsonc.load(str(f))["particle_effect"]["description"]["identifier"]] = f
        except Exception:
            pass
    return out


def main(argv):
    if not argv or argv[0].startswith("--"):
        raise SystemExit(__doc__)
    src = Path(argv[0])
    apply = "--apply" in argv
    ren = opts(argv, "--rename")
    times = {k: float(v) for k, v in opts(argv, "--time").items()}
    have = pack_ids()
    plan = []
    for f in sorted((src / "particles").glob("*.json")):
        data = json.loads(f.read_text(encoding="utf-8"))
        desc = data["particle_effect"]["description"]
        ns, old = desc["identifier"].split(":", 1)
        name = ren.get(old, old)
        desc["identifier"] = f"{ns}:{name}"
        brp = desc.get("basic_render_parameters", {})
        tex_old = brp.get("texture", "")
        tex_src = None
        if tex_old.startswith("textures/particle/"):
            tname = tex_old[len("textures/particle/"):]
            tex_src = src / "textures/particle" / (tname + ".png")
            if not tex_src.exists():
                raise SystemExit(f"✘ {f.name}: ไม่มีลาย {tex_src}")
            if old != name and tname.startswith(old):
                tname = name + tname[len(old):]
            brp["texture"] = _pp.ref_texture("textures/particle/" + tname)
        if name in times:
            life = data["particle_effect"]["components"].get("minecraft:emitter_lifetime_once")
            if not life:
                raise SystemExit(f"✘ {name}: ไม่มี emitter_lifetime_once ให้ตั้งเวลา")
            life["active_time"] = times[name]
        cat = _pp.category("RP", "particles", name + ".particle.json")
        dst = RP / "particles" / cat / (name + ".particle.json")
        tdst = RP / (brp["texture"] + ".png") if tex_src else None
        clash = have.get(desc["identifier"])
        if clash and clash.resolve() != dst.resolve():
            raise SystemExit(f"✘ identifier {desc['identifier']} ชนกับ {clash.relative_to(PACK)} — ใช้ --rename")
        if tdst and tdst.exists() and not dst.exists():
            raise SystemExit(f"✘ ลาย {tdst.relative_to(PACK)} มีอยู่แล้ว (ของ particle อื่น) — ใช้ --rename")
        what = "ทับ" if dst.exists() else "ใหม่"
        plan.append((dst, data, tex_src, tdst))
        print(f"  {what:4s} {desc['identifier']:28s} -> {dst.relative_to(PACK).as_posix()}"
              + (f"  (ชื่อเดิม {old})" if old != name else "")
              + (f"  active_time {times[name]:g}" if name in times else ""))
    if not apply:
        print("(ดูอย่างเดียว — เติม --apply เพื่อเขียน)")
        return
    bk = WORK / "_backup" / f"install_particles_{time.strftime('%Y%m%d-%H%M%S')}"
    for dst, data, tex_src, tdst in plan:
        for p in (dst, tdst):
            if p and p.exists():
                b = bk / p.relative_to(WORK)
                b.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(p, b)
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes((json.dumps(data, ensure_ascii=False, indent="\t") + "\n").encode("utf-8"))
        if tex_src:
            tdst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(tex_src, tdst)
    print(f"เขียน {len(plan)} particle" + (f" / สำรองของเดิม {bk}" if bk.exists() else ""))


if __name__ == "__main__":
    main(sys.argv[1:])
