# -*- coding: utf-8 -*-
"""
packpaths.py — กฎแยกไฟล์ในแพ็กเป็นโฟลเดอร์ย่อยตามอาวุธ + path ที่ tools ใช้แล้วชี้ที่ใหม่เอง  (20 ต.ค. 2026)
  ผู้ใช้: "แยกไฟล์แยกเป็นโฟลเดอร์ให้หน่อย แยกเป็นหมวดหมู่ไว้ทั้ง rp bp" -> เลือก "แยกตามอาวุธ" (ชื่อโฟลเดอร์อังกฤษ)
  ที่มาเดียวของกฎ: cat_rel(ฝั่ง, path) — tools/reorg_pack.py ใช้ย้ายไฟล์ / tools อื่นใช้ผ่าน PackPath / pack_str

  โฟลเดอร์ที่แยก (ลูกตรงของโฟลเดอร์เหล่านี้ -> <โฟลเดอร์>/<หมวด>/<ไฟล์>):
    RP: animations / models/entity / particles / textures/particle / sounds/mb / attachables / entity
    BP: entities / items / scripts (สกิล -> scripts/skills)
  ที่เหลือไม่ย้าย (ไฟล์น้อย/ประเภทเดียว หรือเกมต้องการที่ตายตัว): animation_controllers / render_controllers / textures/attachables /
    textures/items / textures/entity / item_texture.json / sound_definitions.json / texts / ui / models/player-model / manifest
  เกมอ่านโฟลเดอร์ย่อยได้เอง (อ้างด้วย id ไม่ใช่ path) — ที่อ้างด้วย path: ลาย particle ("textures/particle/...") / เสียง ("sounds/mb/...")
    / import ในสคริปต์ / path ท่าใน rig ของ Blockbench -> reorg_pack.py แก้ให้

  PackPath(root): Path ของโฟลเดอร์ RP/BP — `RP / "animations/Bow-EpicFight.animation.json"` = animations/bow/Bow-EpicFight.animation.json
    + `.glob("*.json")` ในโฟลเดอร์ที่แยกหมวด = ค้นโฟลเดอร์ย่อยด้วย (tools เดิมที่ไล่ไฟล์ชั้นเดียวได้ครบเหมือนเดิม)
  pack_str(root): แบบ str ให้ tools ที่ต่อ path ด้วย + (RP + 'animations/...')
"""
import pathlib

# ---------------- หมวด (ชื่อโฟลเดอร์) ----------------
ANIM_RULES = [            # คำนำหน้าชื่อไฟล์ท่า -> หมวด (เทียบตามลำดับ)
    ("bow", ("Bow-", "mb_bow")),
    ("lance", ("Lance-",)),
    ("guitar", ("Guitar-",)),
    ("gothic", ("Gothic-",)),
    ("shield", ("Shield-",)),
    ("reigirisu", ("Reigirisu-",)),
    ("scythe", ("Scythe-",)),
    ("ykatana", ("YKatana-",)),
    ("spear", ("Spear-", "mb_spear_holds")),
    ("axe", ("Axe-", "axe-epicfight")),
    ("dagger", ("Dagger-", "dagger-epicfight")),
    ("katana", ("1-", "2-", "katana-epicfight")),
]
MODEL_RULES = [           # คำในชื่อ (ตัวเล็ก) -> หมวด — ykatana ก่อน katana
    ("bow", ("bow",)), ("lance", ("lance",)), ("guitar", ("guitar",)), ("gothic", ("gothic",)), ("shield", ("shield",)),
    ("reigirisu", ("reigirisu",)), ("scythe", ("scythe",)), ("ykatana", ("ykatana",)), ("spear", ("spear",)),
    ("axe", ("axe",)), ("dagger", ("dagger",)), ("katana", ("katana", "epicfight_sword")), ("demon_spell", ("demon_spell",)),
    ("items", ("held_item",)), ("wardrobe", ("wardrobe",)),
]
FX_RULES = [              # particle / ลาย particle: คำนำหน้าชื่อ -> หมวด (ตรวจกับสคริปต์ที่ปล่อยแล้ว 20 ต.ค.)
    ("bow", ("bow_s", "mb_bow_")),
    ("guitar", ("mb_gt_", "riff_")),
    ("gothic", ("pact_", "pink_", "wave_", "xfount_")),   # (21 ต.ค.) xfount_ = สกิล 1 ดาบหมูชุดใหม่ (s1pig)
    ("shield", ("gloom_", "seal_", "vow_", "mb_sh_")),   # (21 ต.ค.) mb_sh_ = ตีพิเศษโล่ (tools/build_shield_fx.py)
    ("spear", ("bolt_", "lattice_", "mb_spear_", "void_")),
    ("ykatana", ("rakugetsu_", "tenman_", "yakkyo_")),
    ("katana", ("mb_katana_", "mb_wave_fire", "shadow_rush_", "mb_rush_")),
    ("dagger", ("mb_shadow_", "shadow_ascend_", "shadow_dance_", "shadow_slash")),
    ("axe", ("mb_axe_",)),
    ("demon_spell", ("demon_spell",)),
]
SOUND_RULES = [
    ("ykatana", ("yume_katana",)), ("gothic", ("gothic",)), ("shield", ("shield",)), ("guitar", ("guitar",)),
    ("demon_spell", ("demon_spell",)), ("spear", ("dark_spear", "ds_")), ("dagger", ("dagger",)),
    ("katana", ("kat", "sheathe")), ("axe", ("axe", "slish", "darknslash", "hand")),
]
SKILL_SCRIPTS = ("bow.js", "lance_throw.js", "demon_spell.js")       # + skill_*.js (ยกเว้น skill_len.js)

SPLIT = {"RP": ("animations", "models/entity", "particles", "textures/particle", "sounds/mb", "attachables", "entity"),
         "BP": ("entities", "items", "scripts")}


def _by_prefix(name, rules, default):
    for cat, pre in rules:
        if name.startswith(pre):
            return cat
    return default


def _by_word(name, rules, default):
    low = name.lower()
    for cat, words in rules:
        if any(w in low for w in words):
            return cat
    return default


def category(side, folder, filename):
    """หมวดของไฟล์ filename ที่อยู่ตรงใต้ folder ("" = ไม่ย้าย)"""
    stem = filename.split(".")[0]
    if side == "RP":
        if folder == "animations":
            return _by_prefix(stem, ANIM_RULES, "core")
        if folder == "models/entity":
            return _by_word(stem, MODEL_RULES, "core")
        if folder in ("particles", "textures/particle"):
            return _by_prefix(stem, FX_RULES, "misc")
        if folder == "sounds/mb":
            return _by_prefix(stem, SOUND_RULES, "misc")
        if folder == "attachables":
            return "items" if stem.startswith("mb_item_") else "weapons"
        if folder == "entity":
            if stem.startswith("bow_"):
                return "bow"
            if "lance" in stem:
                return "lance"
            return "core"
    else:
        if folder == "entities":
            if stem.startswith("bow_"):
                return "bow"
            if "lance" in stem:
                return "lance"
            return "core"
        if folder == "items":
            return "weapons"
        if folder == "scripts":
            if filename in SKILL_SCRIPTS or (filename.startswith("skill_") and filename != "skill_len.js"):
                return "skills"
            return ""
    return ""


def cat_rel(side, rel):
    """path ในแพ็ก (นับจาก RP/ หรือ BP/, แบบ /) -> path ที่แยกหมวดแล้ว / ไม่ใช่ลูกตรงของโฟลเดอร์ที่แยก = เท่าเดิม (รันซ้ำได้)"""
    rel = rel.replace("\\", "/")
    for folder in SPLIT.get(side, ()):
        pre = folder + "/"
        if rel.startswith(pre):
            rest = rel[len(pre):]
            if "/" in rest or not rest:
                return rel
            cat = category(side, folder, rest)
            return f"{folder}/{cat}/{rest}" if cat else rel
    return rel


def ref_texture(ref):
    """ลายที่ไฟล์ JSON อ้าง ("textures/particle/<ชื่อ>" ไม่มีนามสกุล) -> path ใหม่"""
    pre = "textures/particle/"
    if ref.startswith(pre) and "/" not in ref[len(pre):]:
        return pre + category("RP", "textures/particle", ref[len(pre):]) + "/" + ref[len(pre):]
    return ref


def ref_sound(ref):
    """เสียงที่ sound_definitions อ้าง ("sounds/mb/<ชื่อ>") -> path ใหม่"""
    pre = "sounds/mb/"
    if ref.startswith(pre) and "/" not in ref[len(pre):]:
        return pre + category("RP", "sounds/mb", ref[len(pre):]) + "/" + ref[len(pre):]
    return ref


# ---------------- Path / str ที่ชี้ที่ใหม่เอง ----------------
_Base = type(pathlib.Path())


class PackPath(_Base):
    """Path ภายในแพ็ก (ราก = โฟลเดอร์ RP หรือ BP) — ต่อ path แล้วแปลงเป็นที่แยกหมวดเอง / glob ในโฟลเดอร์ที่แยก = ค้นลึก"""

    def __init__(self, *args, root=None):
        super().__init__(*args)
        self._pack_root = pathlib.Path(root) if root is not None else pathlib.Path(*args)

    def with_segments(self, *segs):
        return type(self)(*segs, root=self._pack_root)

    def _side_rel(self):
        """(ฝั่ง RP/BP, path นับจากฝั่งนั้น) — ราก = โฟลเดอร์ RP/BP เอง หรือโฟลเดอร์แพ็กที่มี RP/BP อยู่ข้างใน"""
        try:
            rel = pathlib.Path(self).relative_to(self._pack_root).as_posix()
        except ValueError:
            return "", None
        top = self._pack_root.name.upper()
        if top in ("RP", "BP"):
            return top, ("" if rel == "." else rel)
        head, _, rest = rel.partition("/")
        if head.upper() in ("RP", "BP"):
            return head.upper(), rest
        return "", None

    def __truediv__(self, key):
        p = super().__truediv__(key)
        side, rel = p._side_rel()
        if not side or not rel:
            return p
        new = cat_rel(side, rel)
        if new == rel:
            return p
        base = pathlib.Path(p)
        while base.name.upper() != side:              # เดินขึ้นไปหาโฟลเดอร์ RP/BP
            base = base.parent
        return type(self)(base, new, root=self._pack_root)

    def glob(self, pattern, *a, **k):
        side, rel = self._side_rel()
        if side and rel in SPLIT.get(side, ()) and "/" not in pattern and "**" not in pattern:
            return super().rglob(pattern, *a, **k)
        return super().glob(pattern, *a, **k)


def pack_path(root):
    """root = โฟลเดอร์แพ็ก (ที่มี RP/BP) หรือโฟลเดอร์ RP/BP"""
    return PackPath(root, root=root)


class PackStr(str):
    """str ของโฟลเดอร์ RP/BP (ลงท้าย /) — `RP + 'animations/X.json'` ได้ path ที่แยกหมวด"""

    def __new__(cls, s, root=None):
        o = super().__new__(cls, s)
        o._root = (root if root is not None else s).replace("\\", "/").rstrip("/") + "/"
        return o

    def __add__(self, other):
        s = str.__add__(self, other)
        full = s.replace("\\", "/")
        if not full.startswith(self._root):
            return PackStr(s, self._root)
        rel = full[len(self._root):]
        side = self._root.rstrip("/").split("/")[-1].upper()
        if side in ("RP", "BP"):
            new = cat_rel(side, rel)
        else:                                          # รากเป็นโฟลเดอร์แพ็ก: "RP/..." / "BP/..."
            head, _, rest = rel.partition("/")
            new = f"{head}/{cat_rel(head.upper(), rest)}" if head.upper() in ("RP", "BP") and rest else rel
        return PackStr(self._root + new, self._root)


def pack_str(root):
    return PackStr(root, root)
