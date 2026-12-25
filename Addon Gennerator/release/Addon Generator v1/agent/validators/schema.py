# -*- coding: utf-8 -*-
"""ตรวจไฟล์กับ JSON schema ทางการของ Mojang (จาก bedrock-samples) ตาม format_version ของไฟล์นั้น

ทำไมสำคัญ: บั๊ก minecraft:pushable ที่ทำให้ player.json พังทั้งไฟล์ —
schema ของ entity 1.26.30 ไม่มีคอมโพเนนต์นี้ → จับได้ทันทีโดยไม่ต้องจำกฎเอง
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from core.config import KNOWLEDGE

SCHEMAS = KNOWLEDGE / "schemas"

try:
    from jsonschema import Draft7Validator
except Exception:          # ยังไม่ได้ลง jsonschema — ตรวจแค่ชื่อคอมโพเนนต์
    Draft7Validator = None


def _v(s) -> tuple:
    try:
        return tuple(int(x) for x in str(s).split(".")[:3])
    except Exception:
        return (0,)


@lru_cache(maxsize=64)
def _pick(kind: str, fmt: str) -> Path | None:
    """โฟลเดอร์ schema เวอร์ชันสูงสุดที่ไม่เกิน format ของไฟล์"""
    base = SCHEMAS / kind
    if not base.is_dir():
        return None
    want = _v(fmt)
    vers = sorted((d for d in base.iterdir() if d.is_dir() and d.name[0].isdigit()), key=lambda d: _v(d.name))
    ok = [d for d in vers if _v(d.name) <= want]
    return ok[-1] if ok else (vers[0] if vers else None)


@lru_cache(maxsize=32)
def _load(path: str) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _find_root(folder: Path, names: tuple[str, ...]) -> dict | None:
    for n in names:
        f = folder / n
        if f.is_file():
            return _load(str(f))
    # รุ่นเก่าไม่มี ItemObject แยก ให้หาไฟล์ที่ใหญ่สุดที่มี properties.components
    return None


def _errors(validator, doc, limit=6) -> list[str]:
    out = []
    errs = [e for e in validator.iter_errors(doc) if "is valid under each of" not in e.message]   # oneOf กำกวมใน schema เอง ไม่ใช่ความผิดของไฟล์
    for e in sorted(errs, key=lambda e: [str(p) for p in e.path])[:limit]:
        where = "/".join(str(p) for p in e.path) or "(root)"
        out.append(f"{where}: {e.message[:180]}")
    return out


def check_item(doc: dict) -> list[tuple[str, str]]:
    """คืน [(level, msg)]"""
    fmt = str(doc.get("format_version", "1.20.0"))
    folder = _pick("server/item", fmt)
    if not folder:
        return []
    root = _find_root(folder, ("ItemObject.json",))
    if not root:
        return []
    out = []
    item = doc.get("minecraft:item") or {}
    comp_def = root["properties"]["components"]
    ref = comp_def.get("$ref")
    comps_schema = root["definitions"][ref.split("/")[-1]] if ref else comp_def
    known = set((comps_schema.get("properties") or {}).keys())
    for c in (item.get("components") or {}):
        if c.startswith("minecraft:") and known and c not in known:
            out.append(("error", f"ไม่มีคอมโพเนนต์ {c} ในไอเทม format {fmt} (schema {folder.name}) — เกมจะไม่รู้จัก/ไอเทมโหลดไม่ขึ้น"))
    if Draft7Validator:
        try:
            v = Draft7Validator(root)
            for msg in _errors(v, item):
                out.append(("error", f"ผิด schema ทางการ ({folder.name}): {msg}"))
        except Exception as e:
            out.append(("info", f"ตรวจ schema ไม่ได้: {e}"))
    return out


def check_entity(doc: dict) -> list[tuple[str, str]]:
    fmt = str(doc.get("format_version", "1.20.0"))
    folder = _pick("server/entity", fmt)
    if not folder or not (folder / "ActorDefinitions.json").is_file():
        return []
    root = _load(str(folder / "ActorDefinitions.json"))
    props = root.get("properties") or {}
    ent = doc.get("minecraft:entity") or {}
    out = []
    sets = [("components", ent.get("components") or {})] + \
        [(f"component_groups/{g}", c or {}) for g, c in (ent.get("component_groups") or {}).items()]
    validators = {}
    for where, comps in sets:
        for c, val in comps.items():
            if not c.startswith("minecraft:"):
                continue
            if c not in props and not any(__import__("re").match(p, c) for p in (root.get("patternProperties") or {})):
                out.append(("error", f"{where}: ไม่มีคอมโพเนนต์ {c} ใน entity format {fmt} (schema {folder.name}) "
                                     f"— ทั้งไฟล์ entity จะโหลดไม่ขึ้น → event/property หายหมด"))
                continue
            if Draft7Validator and c in props:
                if c not in validators:
                    validators[c] = Draft7Validator({"definitions": root.get("definitions", {}), **props[c]})
                for msg in _errors(validators[c], val, limit=2):
                    out.append(("warn", f"{where}/{c}: {msg}"))
    return out[:40]
