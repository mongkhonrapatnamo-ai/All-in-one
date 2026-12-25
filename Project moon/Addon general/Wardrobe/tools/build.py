# -*- coding: utf-8 -*-
"""สร้างแอดออนตู้เสื้อผ้าทั้งหมดจากทะเบียน tools/wardrobe.json

ปกติไม่ต้องรันเอง — หน้า UI (WardrobeManager.py) เรียกให้อัตโนมัติ
รันเองก็ได้:  python tools/build.py
"""
import json, io, os, re, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CFG = os.path.join(HERE, "wardrobe.json")

# หาโฟลเดอร์แพ็คเอง (โฟลเดอร์ที่มีทั้ง BP และ RP)
PACK = next((os.path.join(ROOT, d) for d in sorted(os.listdir(ROOT))
             if os.path.isdir(os.path.join(ROOT, d, "BP")) and os.path.isdir(os.path.join(ROOT, d, "RP"))), None)
if not PACK:
    print("หาโฟลเดอร์แพ็คไม่เจอ (ต้องมีโฟลเดอร์ที่มีทั้ง BP และ RP)")
    sys.exit(1)
BP, RP = os.path.join(PACK, "BP"), os.path.join(PACK, "RP")

# ที่มาของไฟล์ผู้เล่น - ห้ามเปลี่ยน (ดู HANDOFF.md ข้อ 1)
ANIMAL = r"D:/Project moon/tranfrom Animal/Animal/Morph 0.5 R"
VANILLA = r"D:/bedrock-samples-v1.26.40.27-preview-full"

CHANNEL_COMPONENT = {"variant": "minecraft:variant",
                     "mark_variant": "minecraft:mark_variant",
                     "skin_id": "minecraft:skin_id"}
VANILLA_BONES = {
    "root": (None, [0.0, 0.0, 0.0]), "waist": ("root", [0.0, 12.0, 0.0]),
    "body": ("waist", [0.0, 24.0, 0.0]), "head": ("body", [0.0, 24.0, 0.0]),
    "hat": ("head", [0.0, 24.0, 0.0]), "cape": ("body", [0.0, 24.0, 3.0]),
    "jacket": ("body", [0.0, 24.0, 0.0]),
    "leftArm": ("body", [5.0, 22.0, 0.0]), "rightArm": ("body", [-5.0, 22.0, 0.0]),
    "leftSleeve": ("leftArm", [5.0, 22.0, 0.0]), "rightSleeve": ("rightArm", [-5.0, 22.0, 0.0]),
    "leftLeg": ("root", [1.9, 12.0, 0.0]), "rightLeg": ("root", [-1.9, 12.0, 0.0]),
    "leftPants": ("leftLeg", [1.9, 12.0, 0.0]), "rightPants": ("rightLeg", [-1.9, 12.0, 0.0]),
}
INFLATE = {0: 0.6, 0.25: 0.6, 0.5: 0.85}   # ต้องพ้นชั้น 0/0.25/0.5 ของผู้เล่น


def load_jsonc(p):
    return json.loads(re.sub(r"^\s*//.*$", "", io.open(p, encoding="utf-8-sig").read(), flags=re.M))


def write(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(obj, io.open(p, "w", encoding="utf-8"), indent=2, ensure_ascii=False)


def build(verbose=True):
    log, cfg = [], load_jsonc(CFG)
    CATS = cfg["categories"]
    for c in CATS:
        c.setdefault("eventPrefix", "bunny:%s_" % c["id"])
        c.setdefault("prop", "bunny:%s" % c["id"])

    # ---------- ตรวจทะเบียน ----------
    geos = {}
    mdir = os.path.join(RP, "models/entity")
    if os.path.isdir(mdir):
        for f in os.listdir(mdir):
            if f.endswith(".geo.json"):
                for g in load_jsonc(os.path.join(mdir, f))["minecraft:geometry"]:
                    geos[g["description"]["identifier"]] = f

    bad = []
    for c in CATS:
        if c["channel"] not in CHANNEL_COMPONENT:
            bad.append("หมวด %s: channel ไม่รู้จัก" % c["id"])
        seen = set()
        for it in c["items"]:
            v = it["value"]
            if v == 0 or v in seen:
                bad.append("หมวด %s: value %s ซ้ำหรือเป็น 0" % (c["id"], v))
            seen.add(v)
            if not os.path.exists(os.path.join(RP, it["texture"] + ".png")):
                bad.append("หมวด %s value %s: ไม่พบ %s.png" % (c["id"], v, it["texture"]))
            if it.get("geometry") and it["geometry"] not in geos:
                bad.append("หมวด %s value %s: ไม่พบ geometry %s" % (c["id"], v, it["geometry"]))
    if bad:
        return False, bad

    # ---------- โมเดล: กระดูก + inflate ----------
    fixed = 0
    for f in sorted(os.listdir(mdir)) if os.path.isdir(mdir) else []:
        if not f.endswith(".geo.json"):
            continue
        p = os.path.join(mdir, f)
        d = json.load(io.open(p, encoding="utf-8"))
        touched = False
        for geo in d["minecraft:geometry"]:
            bones = geo["bones"]
            names = {b["name"] for b in bones}
            for b in bones:
                spec = VANILLA_BONES.get(b["name"])
                if spec:
                    par, piv = spec
                    if par and b.get("parent") != par:
                        b["parent"] = par; touched = True
                    if b.get("pivot") != piv:
                        b["pivot"] = piv; touched = True
                for cu in b.get("cubes", []):
                    if all(v > 0 for v in cu["size"]):        # แผ่นแบน (ผม) ไม่แตะ
                        old = cu.get("inflate", 0)
                        if old in INFLATE and INFLATE[old] != old:
                            cu["inflate"] = INFLATE[old]; touched = True
            # เติมกระดูกแม่ที่ขาดตลอดสาย ไม่งั้น parent ชี้ไปหาของที่ไม่มี = สายขาด
            add, have = [], set(names)
            for b in list(bones):
                cur = VANILLA_BONES.get(b["name"], (None, None))[0]
                while cur and cur not in have:
                    par, piv = VANILLA_BONES[cur]
                    e = {"name": cur, "pivot": piv}
                    if par:
                        e["parent"] = par
                    add.append(e); have.add(cur); touched = True
                    cur = par
            if "root" not in have:
                add.append({"name": "root", "pivot": [0.0, 0.0, 0.0]}); touched = True
            # เรียงให้แม่มาก่อนลูก
            order = list(VANILLA_BONES)
            add.sort(key=lambda x: order.index(x["name"]) if x["name"] in order else 99)
            geo["bones"] = add + bones
        if touched:
            write(p, d); fixed += 1
    log.append("โมเดล: จัดให้ %d ไฟล์" % fixed)

    # ---------- BP/entities/player.json ----------
    bp = load_jsonc(os.path.join(VANILLA, "behavior_pack/entities/player.json"))
    ent = bp["minecraft:entity"]
    groups, events = ent.setdefault("component_groups", {}), ent.setdefault("events", {})
    for c in CATS:
        comp = CHANNEL_COMPONENT[c["channel"]]
        vals = [0] + [it["value"] for it in c["items"]]
        names = ["%s%d" % (c["eventPrefix"], v) for v in vals]
        for v, n in zip(vals, names):
            groups[n] = {comp: {"value": v}}
            events[n] = {"add": {"component_groups": [n]},
                         "remove": {"component_groups": [x for x in names if x != n]}}
    write(os.path.join(BP, "entities/player.json"), bp)

    # ---------- RP/entity/player.entity.json ----------
    rp = load_jsonc(os.path.join(ANIMAL, "entity/player.entity.json"))
    desc = rp["minecraft:client_entity"]["description"]
    keep = {"default", "cape", "animated"}
    for k in ("materials", "textures", "geometry"):
        desc[k] = {a: b for a, b in desc[k].items() if a in keep}
    van = load_jsonc(os.path.join(VANILLA, "resource_pack/entity/player.entity.json"))
    van = van["minecraft:client_entity"]["description"]
    for k in ("default", "cape"):
        if k in van["textures"]:
            desc["textures"][k] = van["textures"][k]

    tk, gk = {}, {}
    for c in CATS:
        for it in c["items"]:
            key = "%s%d" % (c["id"], it["value"])
            desc["textures"][key] = it["texture"]; tk[(c["id"], it["value"])] = key
            if it.get("geometry"):
                g = it["geometry"].replace("geometry.", "")
                desc["geometry"][g] = it["geometry"]; gk[(c["id"], it["value"])] = g

    copied = []
    for r in ["animations/player.animation.json", "animations/player_firstperson.animation.json",
              "animations/morph.animation.json", "animations/new_morph.animation.json",
              "animation_controllers/player.animation_controllers.json"]:
        src = os.path.join(ANIMAL, r)
        if os.path.exists(src):
            dst = os.path.join(RP, r)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(src, dst); copied.append(r)
    have = set()
    for r in copied:
        have |= set(re.findall(r'"((?:controller\.)?animation\.[A-Za-z0-9_.]+)"\s*:',
                               io.open(os.path.join(RP, r), encoding="utf-8-sig", errors="ignore").read()))
    desc["animations"] = {k: v for k, v in desc["animations"].items()
                          if v in have or not v.startswith(("animation.morph.", "animation.mimikyu.", "animation.meowth."))}

    pa = [l for l in desc["scripts"]["pre_animation"]
          if not re.search(r"variable\.(is_normal_player|is_humanoid)\s*=", l)]
    desc["scripts"]["pre_animation"] = pa + ["variable.is_normal_player = 1.0;",
                                             "variable.is_humanoid = 0.0;"]

    overlays = [c for c in CATS if any(it.get("geometry") for it in c["items"])]
    desc["render_controllers"] = (
        [{"controller.render.player.first_person": "variable.is_first_person"},
         {"controller.render.player.third_person": "!variable.is_first_person && !variable.map_face_icon"}]
        + [{"controller.render.bunny.%s" % c["id"]:
            "!variable.is_first_person && !variable.map_face_icon && query.%s > 0" % c["channel"]} for c in overlays]
        + [{"controller.render.player.map": "variable.map_face_icon"}])
    write(os.path.join(RP, "entity/player.entity.json"), rp)

    # ---------- render controllers ----------
    vrc = load_jsonc(os.path.join(VANILLA,
                     "resource_pack/render_controllers/player.render_controllers.json"))["render_controllers"]
    ctrl = {}
    skin_cat = next((c for c in CATS if c["items"] and all(not it.get("geometry") for it in c["items"])), None)
    for name in ("controller.render.player.first_person", "controller.render.player.third_person"):
        c = json.loads(json.dumps(vrc[name]))
        if skin_cat:
            top = max(it["value"] for it in skin_cat["items"])
            arr = ["Texture.default"] * (top + 1)
            for it in skin_cat["items"]:
                arr[it["value"]] = "Texture.%s" % tk[(skin_cat["id"], it["value"])]
            c.setdefault("arrays", {})["textures"] = {"Array.skins": arr}
            c["textures"] = ["Array.skins[math.clamp(query.%s, 0, %d)]" % (skin_cat["channel"], top)]
        ctrl[name] = c

    for c in overlays:
        top = max(it["value"] for it in c["items"])
        tex = ["Texture.default"] * (top + 1)
        geo = [None] * (top + 1)
        for it in c["items"]:
            tex[it["value"]] = "Texture.%s" % tk[(c["id"], it["value"])]
            geo[it["value"]] = "Geometry.%s" % gk[(c["id"], it["value"])]
        first = next(g for g in geo if g)
        geo = [g or first for g in geo]
        ctrl["controller.render.bunny.%s" % c["id"]] = {
            "arrays": {"textures": {"Array.%s_tex" % c["id"]: tex},
                       "geometries": {"Array.%s_geo" % c["id"]: geo}},
            "geometry": "Array.%s_geo[math.clamp(query.%s, 0, %d)]" % (c["id"], c["channel"], top),
            "materials": [{"*": "Material.default"}],
            "textures": ["Array.%s_tex[math.clamp(query.%s, 0, %d)]" % (c["id"], c["channel"], top)]}
    write(os.path.join(RP, "render_controllers/bunny_player.render_controllers.json"),
          {"format_version": "1.8.0", "render_controllers": ctrl})

    # ---------- BP/scripts/cosmetics.js ----------
    js = lambda s: json.dumps(s, ensure_ascii=False)
    out = ["/**", " * สร้างโดย tools/build.py - อย่าแก้ด้วยมือ",
           " * แก้ผ่านหน้า UI (WardrobeManager.py) หรือ tools/wardrobe.json",
           " */", "export const CATEGORIES = ["]
    for c in CATS:
        out += ["    {", "        id: %s," % js(c["id"]), "        name: %s," % js(c["name"]),
                "        icon: %s," % js(c["icon"]), "        eventPrefix: %s," % js(c["eventPrefix"]),
                "        prop: %s," % js(c["prop"]), "        options: [",
                "            { name: %s, value: 0, icon: %s }," % (js(c["noneName"]), js("textures/ui/bunny/none"))]
        for it in c["items"]:
            out.append("            { name: %s, value: %d, icon: %s }," % (js(it["name"]), it["value"], js(it["icon"])))
        out += ["        ],", "    },"]
    out += ["];", "", "export const CATEGORY_BY_ID = new Map(CATEGORIES.map((c) => [c.id, c]));", ""]
    io.open(os.path.join(BP, "scripts/cosmetics.js"), "w", encoding="utf-8").write("\n".join(out))

    log.append("หมวด %d / แบบทั้งหมด %d" % (len(CATS), sum(len(c["items"]) for c in CATS)))
    if verbose:
        print("สร้างเสร็จ:", " | ".join(log))
    return True, log


if __name__ == "__main__":
    ok, msg = build()
    if not ok:
        print("ทะเบียนมีปัญหา:")
        for m in msg:
            print("  -", m)
        sys.exit(1)
