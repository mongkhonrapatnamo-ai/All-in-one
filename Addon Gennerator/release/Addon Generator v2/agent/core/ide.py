# -*- coding: utf-8 -*-
"""v2 (IDE แบบ VS Code): ไฟล์ในแพ็ก · ค้นหา · schema/typings สำหรับเติมคำ · นำเข้าแอดออนเดิม · ซิงก์เข้าเกม

ไฟล์ของโปรเจกต์ที่หน้าเว็บเห็น:
  BP/…, RP/…   = workspace/<slug>/build/BP|RP  (แพ็กจริงที่ zip เป็น .mcaddon)
  input/…      = ไฟล์ที่โยนเข้ามา (โหมดสร้างเร็ว/AI ใช้)
แก้ไฟล์ใน BP/RP เอง → จด path ไว้ใน project.data["manual"] แล้วตอนสร้างใหม่จากสเปก ไฟล์นั้นไม่ถูกทับ (Pipeline.build)
โปรเจกต์ที่นำเข้าจากแอดออนเดิม = mode "code": ไม่มีสเปก สร้าง = ตรวจ + zip อย่างเดียว
"""
from __future__ import annotations

import io
import json
import os
import re
import shutil
import time
import zipfile
from functools import lru_cache
from pathlib import Path

from .config import AGENT, KNOWLEDGE

TEXT_EXT = {".json", ".js", ".mjs", ".ts", ".lang", ".txt", ".md", ".mcfunction", ".material", ".html", ".css", ".xml", ".py",
            ".properties", ".ini", ".yml", ".yaml", ".csv", ".fragment", ".vertex"}
SCHEMAS = KNOWLEDGE / "schemas"
TYPINGS = KNOWLEDGE / "typings"
SKIP_DIRS = {".git", "node_modules", "__pycache__"}


class IdeError(Exception):
    pass


# ------------------------------------------------------------------ #
# path ในโปรเจกต์
# ------------------------------------------------------------------ #
def roots(p) -> dict[str, Path]:
    return {"BP": p.build_dir / "BP", "RP": p.build_dir / "RP", "input": p.input_dir}


def resolve(p, rel: str) -> Path:
    """'BP/items/x.json' → path จริง (กันหลุดออกนอกโปรเจกต์)"""
    rel = str(rel or "").replace("\\", "/").strip("/")
    head, _, rest = rel.partition("/")
    base = roots(p).get(head)
    if base is None:
        raise IdeError(f"path ต้องขึ้นต้นด้วย BP/ RP/ หรือ input/ (ได้ '{rel}')")
    target = (base / rest).resolve() if rest else base.resolve()
    if target != base.resolve() and base.resolve() not in target.parents:
        raise IdeError("path หลุดออกนอกโปรเจกต์")
    return target


def listing(p) -> list[dict]:
    """ทุกไฟล์/โฟลเดอร์ (แบบแบน หน้าเว็บประกอบเป็นต้นไม้เอง)"""
    manual = set(p.data.get("manual") or [])
    out = []
    for name, base in roots(p).items():
        out.append({"path": name, "dir": True})
        if not base.is_dir():
            continue
        for f in sorted(base.rglob("*")):
            if any(part in SKIP_DIRS for part in f.relative_to(base).parts):
                continue
            rel = f"{name}/{f.relative_to(base).as_posix()}"
            if f.is_dir():
                out.append({"path": rel, "dir": True})
            else:
                st = f.stat()
                out.append({"path": rel, "size": st.st_size, "mtime": st.st_mtime, "manual": rel in manual})
    return out


def read(p, rel: str) -> bytes:
    f = resolve(p, rel)
    if not f.is_file():
        raise FileNotFoundError(rel)
    return f.read_bytes()


def _mark(p, rel: str, on: bool = True) -> None:
    manual = [x for x in (p.data.get("manual") or []) if x != rel]
    if on and not rel.startswith("input/"):
        manual.append(rel)
    p.data["manual"] = manual
    p.data["deleted"] = [x for x in (p.data.get("deleted") or []) if x != rel]


def write(p, rel: str, data: bytes, conflict: str = "replace", hint: str = "") -> dict:
    """บันทึก (ตัวแก้โค้ด = ทับ) · โยนไฟล์เข้า: conflict rename = ชื่อซ้ำตั้งชื่อใหม่ _2 · skip = ข้าม · เนื้อเหมือนเดิมเป๊ะ = ไม่ทำสำเนา"""
    from .project import free_name
    rel = str(rel).replace("\\", "/").strip("/")
    f = resolve(p, rel)
    if f.is_dir():
        raise IdeError("เป็นโฟลเดอร์")
    if conflict != "replace" and rel.startswith("input/"):
        e = p.add_file(f.name, data, conflict=conflict, hint=hint)
        return {"path": f"input/{e['name']}", "size": len(data), "skipped": e.get("skipped", ""), "renamed_from": e.get("renamed_from", "")}
    renamed = ""
    if conflict != "replace" and f.exists():
        new, same = free_name(f.parent, f.name, data)
        if same or conflict == "skip":
            return {"path": rel.rsplit("/", 1)[0] + "/" + new if same else rel, "size": len(data), "skipped": "same" if same else "exists"}
        renamed, rel, f = rel, rel.rsplit("/", 1)[0] + "/" + new, f.parent / new
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_bytes(data)
    if rel.startswith("input/"):
        p.add_file(f.name, data, save=False)        # วิเคราะห์ใหม่ (หน้าที่ไฟล์ / ข้อมูลโมเดล)
    else:
        _mark(p, rel)
    p.save()
    return {"path": rel, "size": len(data), "mtime": f.stat().st_mtime, **({"renamed_from": renamed} if renamed else {})}


def op(p, action: str, rel: str, to: str | None = None) -> dict:
    """mkdir / delete (ลง .trash → คืน {"trash": id}) / restore (rel = id ถังขยะ) / rename / copy"""
    if action == "restore":
        return _restore(p, rel)
    src = resolve(p, rel)
    if action == "mkdir":
        src.mkdir(parents=True, exist_ok=True)
        return {}
    if not src.exists():
        raise FileNotFoundError(rel)
    if action == "delete":
        # ไม่ลบทิ้งจริง — ย้ายไปถังขยะของโปรเจกต์ (.trash/<id>/) ให้ Ctrl+Z ในต้นไม้ไฟล์ย้อนได้
        gone = [x for x in (p.data.get("manual") or []) if x == rel or x.startswith(rel + "/")]
        names = ({src.name} if src.is_file() else {f.name for f in src.rglob("*")}) if rel.startswith("input/") else set()
        files = [f for f in p.data["files"] if f["name"] in names]
        tid = f"{int(time.time() * 1000)}"
        box = p.dir / ".trash" / tid
        (box / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), str(box / rel))
        (box / "meta.json").write_text(json.dumps({"rel": rel, "manual": gone, "files": files, "t": time.time(),
                                                   "was_deleted": rel in (p.data.get("deleted") or [])}, ensure_ascii=False), encoding="utf-8")
        _prune_trash(p)
        p.data["manual"] = [x for x in (p.data.get("manual") or []) if x not in gone]
        if rel.startswith(("BP/", "RP/")):              # ไฟล์ที่ระบบสร้างแล้วผู้ใช้ลบ → สร้างใหม่รอบหน้าก็ลบทิ้งให้
            p.data["deleted"] = list(dict.fromkeys((p.data.get("deleted") or []) + [rel]))
        p.data["files"] = [f for f in p.data["files"] if f not in files]
        p.save()
        return {"trash": tid}
    elif action in ("rename", "copy"):
        if not to:
            raise IdeError("ต้องบอกชื่อใหม่")
        dst = resolve(p, to)
        if dst.exists():
            raise IdeError(f"มี {to} อยู่แล้ว")
        dst.parent.mkdir(parents=True, exist_ok=True)
        if action == "rename":
            shutil.move(str(src), str(dst))
            p.data["manual"] = [to + x[len(rel):] if x == rel or x.startswith(rel + "/") else x for x in (p.data.get("manual") or [])]
            if rel.startswith("input/") and to.startswith("input/"):     # ไฟล์วัตถุดิบเปลี่ยนชื่อ → ข้อมูลไฟล์ (หน้าที่/โน้ต) ตามไปด้วย
                for f in p.data["files"]:
                    if f["name"] == src.name:
                        f["name"] = dst.name
        elif src.is_dir():
            shutil.copytree(src, dst)
        else:
            shutil.copyfile(src, dst)
        if action == "copy" and dst.is_dir():          # ก๊อปทั้งโฟลเดอร์ = ทุกไฟล์ข้างในนับเป็นไฟล์ที่แก้เอง
            for f in dst.rglob("*"):
                if f.is_file():
                    _mark(p, to + "/" + f.relative_to(dst).as_posix())
        if dst.is_file():
            _mark(p, to)
            if to.startswith("input/") and action == "copy":
                p.add_file(dst.name, dst.read_bytes(), save=False)
    else:
        raise IdeError(f"ไม่รู้จักคำสั่ง {action}")
    p.save()
    return {}


def _restore(p, tid: str) -> dict:
    """เอาของในถังขยะกลับที่เดิม (Ctrl+Z หลังลบ)"""
    if not re.fullmatch(r"\d+", str(tid or "")):
        raise IdeError("รหัสถังขยะไม่ถูก")
    box = p.dir / ".trash" / tid
    try:
        meta = json.loads((box / "meta.json").read_text(encoding="utf-8"))
    except Exception:
        raise IdeError("ไม่เจอของในถังขยะแล้ว (เก็บไว้ 7 วัน)")
    rel = meta["rel"]
    dst = resolve(p, rel)
    if dst.exists():
        raise IdeError(f"มี {rel} อยู่แล้ว — ย้ายของเดิมออกก่อน")
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(box / rel), str(dst))
    shutil.rmtree(box, ignore_errors=True)
    p.data["manual"] = list(dict.fromkeys((p.data.get("manual") or []) + meta.get("manual", [])))
    if not meta.get("was_deleted"):
        p.data["deleted"] = [x for x in (p.data.get("deleted") or []) if x != rel]
    names = {f["name"] for f in p.data["files"]}
    p.data["files"] += [f for f in meta.get("files", []) if f["name"] not in names]
    p.save()
    return {"path": rel}


def _prune_trash(p, days: float = 7) -> None:
    for d in (p.dir / ".trash").glob("*"):
        try:
            if d.is_dir() and time.time() - int(d.name) / 1000 > days * 86400:
                shutil.rmtree(d, ignore_errors=True)
        except ValueError:
            pass


def search(p, query: str, regex: bool = False, case: bool = False, word: bool = False, limit: int = 600) -> dict:
    if not query:
        return {"matches": [], "files": 0}
    flags = 0 if case else re.IGNORECASE
    pat = query if regex else re.escape(query)
    if word:
        pat = rf"\b{pat}\b"
    try:
        rx = re.compile(pat, flags)
    except re.error as e:
        raise IdeError(f"regex ผิด: {e}")
    matches, files = [], 0
    for item in listing(p):
        if item.get("dir") or Path(item["path"]).suffix.lower() not in TEXT_EXT or item["size"] > 3_000_000:
            continue
        try:
            text = read(p, item["path"]).decode("utf-8", errors="replace")
        except Exception:
            continue
        hit = False
        for n, line in enumerate(text.splitlines(), 1):
            for m in rx.finditer(line):
                hit = True
                matches.append({"path": item["path"], "line": n, "col": m.start() + 1, "len": m.end() - m.start(),
                                "text": line.strip()[:240]})
                if len(matches) >= limit:
                    return {"matches": matches, "files": files + 1, "truncated": True}
        files += hit
    return {"matches": matches, "files": files}


# ------------------------------------------------------------------ #
# ของที่แพ็กประกาศไว้ (เติมคำเฉพาะแอดออน: ชื่อ texture / geometry / animation / เสียง …)
# ------------------------------------------------------------------ #
def _jsonc(data: bytes):
    from . import jsonc
    try:
        return jsonc.loads(data.decode("utf-8-sig", errors="replace"))
    except Exception:
        return None


def project_ids(p) -> dict:
    out = {k: set() for k in ("items", "entities", "blocks", "geometries", "animations", "controllers", "render_controllers",
                              "particles", "sounds", "textures", "item_textures", "terrain_textures", "namespaces",
                              "item_defs", "attachables", "entity_defs", "client_entities")}   # *_defs = แยก BP/RP (เทมเพลตเช็คส่วนที่ขาด)
    for item in listing(p):
        rel = item["path"]
        if item.get("dir") or not rel.startswith(("BP/", "RP/")):
            continue
        low = rel.lower()
        if low.startswith("rp/textures/") and low.endswith((".png", ".tga", ".jpg")):
            out["textures"].add(rel[3:].rsplit(".", 1)[0])
            continue
        if not low.endswith(".json") or item["size"] > 4_000_000:
            continue
        d = _jsonc(read(p, rel))
        if not isinstance(d, dict):
            continue
        for key, bucket, own in (("minecraft:item", "items", "item_defs"), ("minecraft:entity", "entities", "entity_defs"),
                                 ("minecraft:block", "blocks", "blocks"), ("minecraft:client_entity", "entities", "client_entities"),
                                 ("minecraft:attachable", "items", "attachables")):
            ident = ((d.get(key) or {}).get("description") or {}).get("identifier") if isinstance(d.get(key), dict) else None
            if isinstance(ident, str):
                out[bucket].add(ident)
                out[own].add(ident)
                if ":" in ident:
                    out["namespaces"].add(ident.split(":")[0])
        for g in d.get("minecraft:geometry") or []:
            ident = (g.get("description") or {}).get("identifier") if isinstance(g, dict) else None
            if ident:
                out["geometries"].add(ident)
        for k, v in d.items():
            if k.startswith("geometry.") and isinstance(v, dict):          # รูปแบบโมเดลเก่า
                out["geometries"].add(k.split(":")[0])
        for key, bucket in (("animations", "animations"), ("animation_controllers", "controllers"),
                            ("render_controllers", "render_controllers")):
            if isinstance(d.get(key), dict):
                out[bucket] |= {k for k in d[key] if isinstance(k, str)}
        pe = (d.get("particle_effect") or {}).get("description") or {}
        if pe.get("identifier"):
            out["particles"].add(pe["identifier"])
        if isinstance(d.get("sound_definitions"), dict):
            out["sounds"] |= set(d["sound_definitions"])
        if low.endswith("item_texture.json") and isinstance(d.get("texture_data"), dict):
            out["item_textures"] |= set(d["texture_data"])
        if low.endswith("terrain_texture.json") and isinstance(d.get("texture_data"), dict):
            out["terrain_textures"] |= set(d["texture_data"])
    return {k: sorted(v) for k, v in out.items()}


@lru_cache(maxsize=1)
def vanilla_ids() -> dict:
    from . import knowledge
    v = knowledge.vanilla()
    return {"sounds": sorted(knowledge.vanilla_sounds()), "particles": sorted(knowledge.vanilla_particles()),
            "entities": sorted(v.get("entities", set())), "blocks": sorted(knowledge.vanilla_blocks()),
            "items": sorted(v.get("items", set())), "effects": sorted(v.get("effects", set())),
            "animations": sorted(v.get("animations", set())), "geometries": sorted(v.get("geometries", set())),
            "textures": sorted(v.get("textures", set())), "fogs": sorted(v.get("fogs", set())),
            "item_icons": sorted(v.get("item_icons", set())), "item_groups": sorted(v.get("item_groups", set())),
            "game_version": v.get("game_version"),
            "molang": molang_queries()}


def molang_queries() -> list[str]:
    """ชื่อ query.* ทั้งหมดที่เอกสารทางการ (bedrock-samples) พูดถึง — ใช้เติมคำ q./query."""
    names: dict[str, int] = {}
    ddir = KNOWLEDGE / "docs"
    for f in ddir.glob("*.txt") if ddir.is_dir() else []:
        for m in re.finditer(r"\b(?:query|q)\.([a-z_][a-z0-9_]*)", f.read_text(encoding="utf-8", errors="replace")):
            names[m.group(1)] = names.get(m.group(1), 0) + 1
    bad = re.compile(r"^(foo\d*|moo|function_name)$")
    return [n for n, _ in sorted(names.items(), key=lambda kv: -kv[1]) if not bad.match(n)]


# ------------------------------------------------------------------ #
# schema ทั้งไฟล์ สำหรับตัวแก้โค้ด (ประกอบจาก schema ทางการของ Mojang ที่เป็นแค่ส่วนย่อย)
# ------------------------------------------------------------------ #
def _v(s) -> tuple:
    try:
        return tuple(int(x) for x in str(s).split(".")[:3])
    except Exception:
        return (0,)


def _strip_ids(x):
    """เอา $id ออก — ถ้าเหลือไว้ใน definitions ที่ย้ายมาซ้อน การอ้าง #/definitions/… จะหลุดฐาน"""
    if isinstance(x, dict):
        return {k: _strip_ids(v) for k, v in x.items() if k not in ("$id", "$schema")}
    if isinstance(x, list):
        return [_strip_ids(v) for v in x]
    return x


@lru_cache(maxsize=64)
def _load(path: str) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _pick_folder(kind_dir: Path, fv: str, needs: tuple[str, ...]) -> tuple[Path, Path] | None:
    """โฟลเดอร์เวอร์ชันสูงสุดที่ไม่เกิน format_version และมีไฟล์ที่ต้องใช้ (ไม่มี → ตัวเก่าสุดที่มี)"""
    if not kind_dir.is_dir():
        return None
    cands = []
    for d in kind_dir.iterdir():
        if d.is_dir() and d.name[:1].isdigit():
            f = next((d / n for n in needs if (d / n).is_file()), None)
            if f:
                cands.append((_v(d.name), d, f))
    if not cands:
        return None
    cands.sort()
    ok = [c for c in cands if c[0] <= _v(fv)]
    c = ok[-1] if ok else cands[0]
    return c[1], c[2]


FV = {"type": "string", "description": "เวอร์ชันรูปแบบไฟล์ (format_version)", "examples": ["1.21.120", "1.21.90", "1.20.80"]}


def doc_schema(kind: str, fv: str = "1.21.120") -> dict:
    kind = kind.lower()
    if kind == "item":
        got = _pick_folder(SCHEMAS / "server" / "item", fv, ("ItemObject.json", "ItemDocument.json"))
        if not got:
            return {}
        folder, f = got
        root = _strip_ids(_load(str(f)))
        defs = root.pop("definitions", {})
        return {"$schema": "http://json-schema.org/draft-07/schema#", "title": f"Item ({folder.name})", "type": "object",
                "properties": {"format_version": FV, "minecraft:item": {"$ref": "#/definitions/__item"}},
                "required": ["format_version", "minecraft:item"], "definitions": {**defs, "__item": root},
                "x-schema-version": folder.name}
    if kind == "entity":
        got = _pick_folder(SCHEMAS / "server" / "entity", fv, ("ActorDefinitions.json",))
        if not got:
            return {}
        folder, f = got
        root = _strip_ids(_load(str(f)))
        defs = root.pop("definitions", {})
        comps = {"type": "object", "properties": root.get("properties", {}), "patternProperties": root.get("patternProperties", {})}
        desc = {"type": "object", "properties": {
            "identifier": {"type": "string", "description": "ชื่อเอนทิตี้ เช่น mb:boss"},
            "is_spawnable": {"type": "boolean"}, "is_summonable": {"type": "boolean"}, "is_experimental": {"type": "boolean"},
            "runtime_identifier": {"type": "string"}, "spawn_category": {"type": "string"},
            "properties": {"type": "object", "description": "property ของเอนทิตี้ (ตู้เสื้อผ้าใช้ int property)"},
            "animations": {"type": "object"}, "scripts": {"type": "object"}}, "required": ["identifier"]}
        event = {"type": "object", "properties": {k: {} for k in ("add", "remove", "sequence", "randomize", "trigger", "set_property",
                                                                   "queue_command", "emit_vibration", "reset_target", "filters", "weight")}}
        return {"$schema": "http://json-schema.org/draft-07/schema#", "title": f"Entity ({folder.name})", "type": "object",
                "properties": {"format_version": FV, "minecraft:entity": {"type": "object", "properties": {
                    "description": desc, "components": {"$ref": "#/definitions/__comps"},
                    "component_groups": {"type": "object", "additionalProperties": {"$ref": "#/definitions/__comps"}},
                    "events": {"type": "object", "additionalProperties": event}}, "required": ["description"]}},
                "required": ["format_version", "minecraft:entity"], "definitions": {**defs, "__comps": comps},
                "x-schema-version": folder.name}
    if kind == "particle":
        return particle_schema()
    from . import ide_schemas
    return ide_schemas.SCHEMAS.get(kind, {})


PARTICLE_COMPONENTS = {
    "Emitter Initialization": "emitter_initialization", "Emitter Lifetime Event": "emitter_lifetime_events",
    "Emitter Lifetime Expression": "emitter_lifetime_expression", "Emitter Lifetime Looping": "emitter_lifetime_looping",
    "Emitter Lifetime Once": "emitter_lifetime_once", "Emitter Local Space": "emitter_local_space",
    "Emitter Rate Instant": "emitter_rate_instant", "Emitter Rate Manual": "emitter_rate_manual", "Emitter Rate Steady": "emitter_rate_steady",
    "Emitter Shape Box": "emitter_shape_box", "Emitter Shape Custom": "emitter_shape_custom", "Emitter Shape Disc": "emitter_shape_disc",
    "Emitter Shape Entity AABB": "emitter_shape_entity_aabb", "Emitter Shape Point": "emitter_shape_point",
    "Emitter Shape Sphere": "emitter_shape_sphere", "Emitter Travel Distance Event": "emitter_travel_distance_events",
    "Particle Appearance Billboard": "particle_appearance_billboard", "Particle Appearance Lighting": "particle_appearance_lighting",
    "Particle Appearance Tinting": "particle_appearance_tinting", "Particle Expire If In Blocks": "particle_expire_if_in_blocks",
    "Particle Expire If Not In Blocks": "particle_expire_if_not_in_blocks", "Particle Initial Speed": "particle_initial_speed",
    "Particle Initial Spin": "particle_initial_spin", "Particle Initialization": "particle_initialization",
    "Particle Kill Plane": "particle_kill_plane", "Particle Lifetime Event": "particle_lifetime_events",
    "Particle Lifetime Expression": "particle_lifetime_expression", "Particle Motion Collision": "particle_motion_collision",
    "Particle Motion Dynamic": "particle_motion_dynamic", "Particle Motion Parametric": "particle_motion_parametric",
}


@lru_cache(maxsize=1)
def particle_schema() -> dict:
    base = SCHEMAS / "client" / "particles"
    folders = sorted((d for d in base.iterdir() if d.is_dir() and d.name[:1].isdigit()), key=lambda d: _v(d.name)) if base.is_dir() else []
    if not folders:
        return {}
    folder = folders[-1]
    defs, props = {}, {}
    for d in folders:                   # แต่ละเวอร์ชันมีไม่ครบทุกไฟล์ → รวมทุกเวอร์ชัน ตัวใหม่ทับตัวเก่า
        for f in d.glob("*.json"):
            s = _strip_ids(_load(str(f)))
            defs.update(s.pop("definitions", {}))
            comp = PARTICLE_COMPONENTS.get(f.stem)
            if comp:
                props[f"minecraft:{comp}"] = s
    return {"$schema": "http://json-schema.org/draft-07/schema#", "title": f"Particle ({folder.name})", "type": "object",
            "properties": {"format_version": {**FV, "examples": ["1.10.0"]}, "particle_effect": {"type": "object", "properties": {
                "description": {"type": "object", "properties": {
                    "identifier": {"type": "string"},
                    "basic_render_parameters": {"type": "object", "properties": {
                        "material": {"enum": ["particles_alpha", "particles_blend", "particles_add", "particles_opaque"]},
                        "texture": {"type": "string", "description": "เช่น textures/particle/particles"}}}}},
                "curves": {"type": "object"}, "events": {"type": "object"},
                "components": {"type": "object", "properties": props}}}},
            "definitions": defs, "x-schema-version": folder.name}


# ------------------------------------------------------------------ #
# typings ของสคริปต์ (@minecraft/server ฯลฯ จาก npm ที่โหลดไว้) — ตัวแก้โค้ดเติมคำ/เช็คชนิดได้แบบ VS Code
# ------------------------------------------------------------------ #
@lru_cache(maxsize=1)
def typings() -> dict:
    out = {}
    if not TYPINGS.is_dir():
        return out
    for d in TYPINGS.iterdir():
        m = re.match(r"minecraft-(.+)-(\d+\.\d+\.\d+.*)$", d.name)
        f = d / "package" / "index.d.ts"
        if m and f.is_file():
            out[f"@minecraft/{m.group(1)}"] = {"version": m.group(2), "text": f.read_text(encoding="utf-8")}
    return out


# ------------------------------------------------------------------ #
# นำเข้าแอดออนเดิมมาแก้ (ก๊อปมาไว้ในโปรเจกต์ — ต้นฉบับไม่ถูกแตะ)
# ------------------------------------------------------------------ #
def _pack_kind(manifest: dict) -> str:
    types = {m.get("type") for m in manifest.get("modules") or [] if isinstance(m, dict)}
    return "RP" if "resources" in types else "BP"


def import_zip(p, content: bytes) -> dict:
    """ .mcaddon / .mcpack / .zip → แพ็กแรกของแต่ละชนิดลง build/BP กับ build/RP"""
    from . import jsonc
    found: dict[str, str] = {}
    skipped = []
    with zipfile.ZipFile(io.BytesIO(content)) as z:
        names = [n.replace("\\", "/") for n in z.namelist()]
        nested = [n for n in names if n.lower().endswith((".mcpack", ".zip"))]
        for n in nested:                            # .mcaddon ที่ข้างในเป็น .mcpack อีกชั้น
            r = import_zip(p, z.read(n))
            for k, v in r["packs"].items():
                found.setdefault(k, v)
        for m in [n for n in names if n.lower().endswith("manifest.json")]:
            root = m[: -len("manifest.json")]
            try:
                kind = _pack_kind(jsonc.loads(z.read(m).decode("utf-8-sig", errors="replace")))
            except Exception:
                continue
            if kind in found:
                skipped.append(root or "/")
                continue
            dst = roots(p)[kind]
            if dst.exists():
                shutil.rmtree(dst)
            for n in names:
                if n.startswith(root) and not n.endswith("/"):
                    out = dst / n[len(root):]
                    out.parent.mkdir(parents=True, exist_ok=True)
                    out.write_bytes(z.read(n))
            found[kind] = root or "/"
    if not found:
        raise IdeError("ไม่เจอ manifest.json ในไฟล์นี้ — ไม่ใช่แอดออน Bedrock")
    return {"packs": found, "skipped": skipped}


def import_folder(p, src: Path) -> dict:
    from . import jsonc
    src = Path(src)
    if not src.is_dir():
        raise IdeError(f"ไม่มีโฟลเดอร์ {src}")
    found, skipped = {}, []
    mans = sorted(src.rglob("manifest.json"), key=lambda f: len(f.parts))
    for m in mans:
        try:
            kind = _pack_kind(jsonc.loads(m.read_text(encoding="utf-8-sig", errors="replace")))
        except Exception:
            continue
        if kind in found:
            skipped.append(str(m.parent))
            continue
        dst = roots(p)[kind]
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(m.parent, dst, ignore=shutil.ignore_patterns(*SKIP_DIRS))
        found[kind] = str(m.parent)
    if not found:
        raise IdeError("ไม่เจอ manifest.json ในโฟลเดอร์นี้")
    return {"packs": found, "skipped": skipped}


def finish_import(p, info: dict) -> None:
    p.data["mode"] = "code"
    p.data["manual"] = [x["path"] for x in listing(p) if not x.get("dir") and x["path"].startswith(("BP/", "RP/"))]
    p.data["imported"] = {**info, "at": time.time()}
    p.data["status"] = "new"
    p.save()


def _read_manifest(p, tag: str) -> dict | None:
    from . import jsonc
    try:
        m = jsonc.loads((roots(p)[tag] / "manifest.json").read_text(encoding="utf-8-sig"))
        return m if isinstance(m, dict) else None
    except Exception:
        return None


def pack_name(p) -> str:
    """ชื่อแพ็กจาก manifest (โปรเจกต์นำเข้า) หรือชื่อโปรเจกต์"""
    for tag in ("BP", "RP"):
        name = str(((_read_manifest(p, tag) or {}).get("header") or {}).get("name") or "")
        name = re.sub(r"\s*(BP|RP|B\.P\.|R\.P\.|Behaviou?r( Pack)?|Resources?( Pack)?)$", "", name, flags=re.I).strip()
        if name and not name.startswith("pack."):
            return name
    return (p.data.get("spec") or {}).get("pack_name") or p.data.get("name") or p.slug


def _script_entry(bp: Path) -> str | None:
    """ไฟล์เริ่มของสคริปต์ใน BP/scripts (main.js > index.js > ไฟล์ที่ตื้นที่สุด) — ไม่มีสคริปต์ = None"""
    sd = bp / "scripts"
    if not sd.is_dir():
        return None
    js = sorted((f for f in sd.rglob("*") if f.is_file() and f.suffix in (".js", ".mjs")), key=lambda f: (len(f.parts), f.name))
    if not js:
        return None
    top = {f.name: f for f in js if f.parent == sd}
    entry = top.get("main.js") or top.get("index.js") or js[0]
    return entry.relative_to(bp).as_posix()


def ensure_manifests(p, cfg: dict, packs=None, force: bool = False) -> list[str]:
    """เขียน manifest.json ที่ขาด ตามรูปแบบของผู้ใช้ (name "(ชื่อ) BP/RP" · description "Moonveil bunny BP/RP" · pack_icon)

    packs=None → เติมให้แพ็กที่มีไฟล์อยู่แต่ไม่มี manifest (โปรเจกต์ว่างเปล่าทั้งคู่ = เติมทั้ง BP + RP)
    uuid: ถ้าอีกแพ็กมี manifest อยู่แล้วและอ้าง uuid ไว้ → ใช้ uuid นั้น (ผูกกันติดทันที) ไม่งั้นใช้ uuid ของโปรเจกต์
    force=True → เขียนใหม่ทับ แต่คง uuid/เวอร์ชันเดิมของแพ็กนั้นไว้ (โลกที่ใส่แพ็กไว้แล้วยังจำได้)"""
    import uuid
    from .config import TEMPLATES
    r = roots(p)
    have = {t: (r[t] / "manifest.json").is_file() for t in ("BP", "RP")}
    if packs is None:
        filled = {t: r[t].is_dir() and any(f.is_file() for f in r[t].rglob("*")) for t in ("BP", "RP")}
        packs = [t for t in ("BP", "RP") if filled[t] or not any(have.values())]
    want = [t for t in packs if force or not have[t]]
    if not want:
        return []
    cur = {t: _read_manifest(p, t) if have[t] else None for t in ("BP", "RP")}
    other = {"BP": "RP", "RP": "BP"}
    meta = p.data.get("meta") or {}

    def own(t):
        return ((cur[t] or {}).get("header") or {}).get("uuid")

    def wanted_by(t):                       # uuid ที่อีกแพ็กประกาศว่าต้องพึ่ง = uuid ที่แพ็ก t ควรใช้
        for d in (cur[other[t]] or {}).get("dependencies") or []:
            if isinstance(d, dict) and d.get("uuid") and d["uuid"] != own(other[t]):
                return d["uuid"]
        return None

    def module_uuid(t, kind, key):
        for m in (cur[t] or {}).get("modules") or []:
            if isinstance(m, dict) and m.get("type") == kind and m.get("uuid"):
                return m["uuid"]
        return meta.get(key) or str(uuid.uuid4())

    head = {t: own(t) or wanted_by(t) or meta.get(f"uuid_{t.lower()}") or str(uuid.uuid4()) for t in ("BP", "RP")}
    name, brand = pack_name(p), cfg.get("pack_description", "Moonveil bunny")
    author, eng = cfg.get("author", "Moonveil bunny"), cfg.get("min_engine", [1, 21, 80])
    made = []
    for t in want:
        ver = ((cur[t] or {}).get("header") or {}).get("version") or [1, 0, 0]
        man = {"format_version": 2,
               "header": {"name": f"{name} {t}", "description": f"{brand} {t}", "uuid": head[t], "version": ver, "min_engine_version": eng},
               "modules": [], "dependencies": [], "metadata": {"authors": [author]}}
        if t == "BP":
            man["modules"].append({"description": f"{brand} BP", "type": "data", "uuid": module_uuid(t, "data", "uuid_bp_data"), "version": ver})
            entry = _script_entry(r["BP"])
            if entry:
                man["modules"].append({"description": f"{brand} BP", "type": "script", "language": "javascript",
                                       "uuid": module_uuid(t, "script", "uuid_bp_script"), "version": ver, "entry": entry})
        else:
            man["modules"].append({"description": f"{brand} RP", "type": "resources", "uuid": module_uuid(t, "resources", "uuid_rp_res"), "version": ver})
        o = other[t]
        if have[o] or o in want:            # ผูกกับอีกแพ็ก (ใส่ BP แล้ว RP ตามมาเอง)
            man["dependencies"].append({"uuid": head[o], "version": ((cur[o] or {}).get("header") or {}).get("version") or [1, 0, 0]})
        if t == "BP" and entry:
            man["dependencies"] += [{"module_name": "@minecraft/server", "version": cfg.get("script_server", "2.7.0")},
                                    {"module_name": "@minecraft/server-ui", "version": cfg.get("script_ui", "2.0.0")}]
        if not man["dependencies"]:
            del man["dependencies"]
        r[t].mkdir(parents=True, exist_ok=True)
        (r[t] / "manifest.json").write_bytes((json.dumps(man, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
        icon = TEMPLATES / "pack_icon.png"
        if icon.is_file() and not (r[t] / "pack_icon.png").is_file():
            shutil.copyfile(icon, r[t] / "pack_icon.png")
        made.append(f"{t}/manifest.json")
        # อีกแพ็กมี manifest อยู่ก่อนแล้วแต่ยังไม่ผูกกับแพ็กนี้ (เช่น ทำ BP ก่อน RP ทีหลัง) → เติม dependency แค่บรรทัดเดียว
        om = cur[o]
        if o not in want and isinstance(om, dict) and not any(isinstance(d, dict) and d.get("uuid") == head[t] for d in om.get("dependencies") or []):
            om.setdefault("dependencies", []).insert(0, {"uuid": head[t], "version": ver})
            (r[o] / "manifest.json").write_bytes((json.dumps(om, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
            made.append(f"{o}/manifest.json")
    # ผู้ใช้เคยลบ manifest ในตัวแก้โค้ด → เอาออกจากรายการ "ลบทิ้งทุกครั้งที่สร้างใหม่"
    p.data["deleted"] = [x for x in (p.data.get("deleted") or []) if x not in made]
    if p.data.get("mode") == "code" or not p.data.get("spec"):
        p.data["manual"] = list(dict.fromkeys((p.data.get("manual") or []) + made))
    p.save()
    return made


def link_script(p, cfg: dict, rel: str) -> list[str]:
    """สคริปต์ใหม่ต้องถูกโหลดถึงจะทำงาน: BP manifest ต้องมีโมดูลสคริปต์ + ไฟล์เริ่ม (entry) import ไฟล์ใหม่ — ขาดอะไรเติมให้"""
    import uuid
    rel = str(rel).replace("\\", "/").strip("/")
    if not rel.startswith("BP/scripts/") or not rel.endswith((".js", ".mjs")):
        raise IdeError("ต้องเป็นไฟล์ใน BP/scripts/")
    bp, target = roots(p)["BP"], rel.split("/", 1)[1]
    changed = [] if (bp / "manifest.json").is_file() else ensure_manifests(p, cfg, packs=["BP"])
    man = _read_manifest(p, "BP")
    if man is None:                                   # manifest อ่านไม่ได้ (JSON เสีย) — ไม่แตะของผู้ใช้
        return changed
    mods = man.setdefault("modules", [])
    script = next((m for m in mods if isinstance(m, dict) and m.get("type") == "script"), None)
    if script is None:
        ver = (man.get("header") or {}).get("version") or [1, 0, 0]
        script = {"description": f"{cfg.get('pack_description', 'Moonveil bunny')} BP", "type": "script", "language": "javascript",
                  "uuid": str(uuid.uuid4()), "version": ver, "entry": "scripts/main.js" if (bp / "scripts/main.js").is_file() else target}
        mods.append(script)
        deps = man.setdefault("dependencies", [])
        have = {d.get("module_name") for d in deps if isinstance(d, dict)}
        for mod, key, dv in (("@minecraft/server", "script_server", "2.7.0"), ("@minecraft/server-ui", "script_ui", "2.0.0")):
            if mod not in have:
                deps.append({"module_name": mod, "version": cfg.get(key, dv)})
        (bp / "manifest.json").write_bytes((json.dumps(man, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
        changed.append("BP/manifest.json")
    entry = str(script.get("entry") or "")
    ef = bp / entry
    if entry and entry != target and ef.is_file():
        spec = os.path.relpath(bp / target, ef.parent).replace("\\", "/")
        spec = re.sub(r"\.m?js$", "", spec if spec.startswith(".") else "./" + spec)
        text = ef.read_bytes().decode("utf-8", errors="replace")          # คงการขึ้นบรรทัดเดิมของไฟล์ (LF/CRLF)
        nl = "\r\n" if "\r\n" in text else "\n"
        if not re.search(r"""["']""" + re.escape(spec) + r"""(\.m?js)?["']""", text):
            ef.write_bytes((text.rstrip() + (nl if text.strip() else "") + f'import "{spec}";{nl}').encode("utf-8"))
            changed.append("BP/" + entry)
    for c in changed:
        _mark(p, c)
    p.save()
    return changed


def scaffold(p, cfg: dict) -> None:
    """โปรเจกต์เปล่า (เขียนโค้ดเอง): BP + RP พร้อม manifest ตามรูปแบบของผู้ใช้ + pack_icon + สคริปต์เริ่มต้น"""
    name, brand = p.data["name"], cfg.get("pack_description", "Moonveil bunny")
    files = {
        "BP/scripts/main.js": 'import { world } from "@minecraft/server";\n\nworld.afterEvents.playerSpawn.subscribe((ev) => {\n'
                              '    if (ev.initialSpawn) ev.player.sendMessage("§d' + name + ' §fพร้อมใช้งาน");\n});\n',
        "RP/textures/item_texture.json": json.dumps({"resource_pack_name": name, "texture_name": "atlas.items", "texture_data": {}}, indent=2) + "\n",
        "RP/texts/languages.json": '["en_US", "th_TH"]\n',
        "RP/texts/th_TH.lang": f"pack.name={name}\npack.description={brand}\n",
    }
    for rel, text in files.items():
        f = resolve(p, rel)
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(text.encode("utf-8"))                             # LF เหมือนไฟล์ที่ตัวแก้โค้ดบันทึก
    ensure_manifests(p, cfg, packs=("BP", "RP"))
    finish_import(p, {"packs": {"BP": "scaffold", "RP": "scaffold"}, "skipped": []})


# ------------------------------------------------------------------ #
# ซิงก์เข้าเกม (แบบ Live Server): ก๊อปแพ็กไปโฟลเดอร์ development ของเกม → ในเกมพิมพ์ /reload
# ------------------------------------------------------------------ #
MARK = ".addon_generator_sync"


def mojang_dir() -> Path | None:
    for d in (Path(os.environ.get("APPDATA", "")) / "Minecraft Bedrock" / "Users" / "Shared" / "games" / "com.mojang",
              Path(os.environ.get("LOCALAPPDATA", "")) / "Packages" / "Microsoft.MinecraftUWP_8wekyb3d8bbwe" / "LocalState" / "games" / "com.mojang"):
        if (d / "development_behavior_packs").is_dir():
            return d
    return None


def live_sync(p) -> dict:
    """ก๊อปทับเฉพาะโฟลเดอร์ที่โปรแกรมนี้สร้างเอง (มีไฟล์ป้าย MARK) — โฟลเดอร์ชื่อซ้ำของคนอื่นไม่แตะ"""
    base = mojang_dir()
    if not base:
        raise IdeError("ไม่เจอโฟลเดอร์ com.mojang ของเกม")
    safe = re.sub(r"[^\w\- ]", "_", pack_name(p)).strip() or p.slug
    out = {}
    for tag, sub in (("BP", "development_behavior_packs"), ("RP", "development_resource_packs")):
        src = p.build_dir / tag
        if not (src / "manifest.json").is_file():
            continue
        dst = base / sub / f"{safe} {tag}"
        if dst.exists() and not (dst / MARK).is_file():
            raise IdeError(f"มีโฟลเดอร์ {dst.name} ของคนอื่นอยู่แล้วใน {sub} — ไม่ทับให้ (เปลี่ยนชื่อแพ็กก่อน)")
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(src, dst)
        (dst / MARK).write_text(f"synced from Addon Generator project {p.slug} at {time.ctime()}\n", encoding="utf-8")
        out[tag] = str(dst)
    if not out:
        raise IdeError("ยังไม่มีแพ็ก (ไม่มี manifest.json) — กดสร้างก่อน")
    return out
