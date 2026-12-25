# -*- coding: utf-8 -*-
"""ตำแหน่งเคอร์เซอร์ใน JSON + เดิน schema ตาม path — ให้ Copilot รู้ว่าตรงนี้ใส่ "คีย์อะไร / ค่าแบบไหน" ได้

  cursor(prefix, suffix)   → path ของคีย์, อยู่ในข้อความไหม, เป็นตำแหน่งคีย์/ค่า/หลังค่า, คีย์พี่น้องที่มีแล้ว
  at(schema, path)         → schema ย่อยของตำแหน่งนั้น (คลาย $ref / oneOf / anyOf / allOf ให้แล้ว)
  key_ok / value_ok        → คีย์มีจริงไหม · ค่าถูกชนิดไหม (ใช้กรองคำแนะนำของ AI)
ไม่ต้องเป๊ะแบบตัว parse จริง — แค่พอรู้ตำแหน่งระหว่างพิมพ์ (ไฟล์ยังพังครึ่ง ๆ ได้)
"""
from __future__ import annotations

import json
import re


def _path(stack: list[dict]) -> list:
    out = []
    for f in stack:
        if f["t"] == "obj":
            if f["key"] is not None:
                out.append(f["key"])
        else:
            out.append(f["index"])
    return out


def _suffix_keys(suffix: str, in_string: bool) -> list[str]:
    """คีย์ในวัตถุเดียวกันที่อยู่หลังเคอร์เซอร์ (หยุดเมื่อวัตถุนี้ปิด)"""
    keys, depth, i, n = [], 0, 0, len(suffix)
    if in_string:                                   # ข้ามข้อความที่เคอร์เซอร์อยู่ข้างในก่อน
        q = suffix.find('"')
        nl = suffix.find("\n")
        i = q + 1 if q >= 0 and (nl < 0 or q < nl) else (nl if nl >= 0 else n)
    while i < n:
        c = suffix[i]
        if c == '"':
            j = i + 1
            while j < n and suffix[j] not in '"\n':
                j += 2 if suffix[j] == "\\" else 1
            s = suffix[i + 1:j]
            k = j + 1
            while k < n and suffix[k] in " \t\r\n":
                k += 1
            if depth == 0 and k < n and suffix[k] == ":":
                keys.append(s)
            i = j + 1
            continue
        if c == "/" and suffix[i + 1:i + 2] == "/":
            nl = suffix.find("\n", i)
            i = n if nl < 0 else nl
            continue
        if c in "{[":
            depth += 1
        elif c in "}]":
            depth -= 1
            if depth < 0:
                break
        i += 1
    return keys


def cursor(prefix: str, suffix: str = "") -> dict:
    """mode: key (ใส่ชื่อคีย์ได้) · value (หลัง :) · after_value (ค่าครบแล้ว ยังไม่มี ,) · element / after_element (ใน [ ]) · root"""
    stack: list[dict] = []
    i, n = 0, len(prefix)
    while i < n:
        c = prefix[i]
        if c == '"':
            j, s = i + 1, []
            while j < n and prefix[j] not in '"\n':
                if prefix[j] == "\\":
                    s.append(prefix[j + 1:j + 2])
                    j += 2
                    continue
                s.append(prefix[j])
                j += 1
            top = stack[-1] if stack else None
            if j >= n:                              # ข้อความยังไม่ปิด = เคอร์เซอร์อยู่ข้างใน
                in_key = bool(top and top["t"] == "obj" and top["expect_key"])
                sib = (top["keys"] if top and top["t"] == "obj" else []) + _suffix_keys(suffix, True)
                return {"path": _path(stack), "in_string": True, "in_key": in_key, "partial": prefix[i + 1:],
                        "mode": "key" if in_key else "value", "siblings": sib}
            if top and top["t"] == "obj" and top["expect_key"]:
                top["key"] = "".join(s)
                top["keys"].append(top["key"])
            elif top:
                top["done"] = True
            i = j + 1
            continue
        if c == "/" and prefix[i + 1:i + 2] == "/":
            nl = prefix.find("\n", i)
            i = n if nl < 0 else nl
            continue
        if c == "/" and prefix[i + 1:i + 2] == "*":
            e = prefix.find("*/", i + 2)
            i = n if e < 0 else e + 2
            continue
        top = stack[-1] if stack else None
        if c == "{":
            stack.append({"t": "obj", "key": None, "expect_key": True, "keys": [], "done": False})
        elif c == "[":
            stack.append({"t": "arr", "index": 0, "done": False})
        elif c in "}]":
            if stack:
                stack.pop()
            if stack:
                stack[-1]["done"] = True
        elif c == ":":
            if top and top["t"] == "obj":
                top["expect_key"], top["done"] = False, False
        elif c == ",":
            if top and top["t"] == "obj":
                top["expect_key"], top["key"], top["done"] = True, None, False
            elif top:
                top["index"] += 1
                top["done"] = False
        elif not c.isspace() and top:
            top["done"] = True                      # ตัวเลข / true / false / null
        i += 1
    top = stack[-1] if stack else None
    if not top:
        mode = "root"
    elif top["t"] == "obj":
        mode = "key" if top["expect_key"] else ("after_value" if top["done"] else "value")
    else:
        mode = "after_element" if top["done"] else "element"
    sib = (top["keys"] if top and top["t"] == "obj" else []) + _suffix_keys(suffix, False)
    return {"path": _path(stack), "in_string": False, "in_key": mode == "key", "partial": "", "mode": mode, "siblings": sib}


# ---------------------------------------------------------------- schema
def resolve(node, defs: dict, depth: int = 0) -> list[dict]:
    """schema หนึ่งก้อน → รายการทางเลือกที่คลายแล้ว (ไม่มี $ref / oneOf / anyOf / allOf เหลือ)"""
    if not isinstance(node, dict) or depth > 14:
        return []
    out = []
    base = {k: v for k, v in node.items() if k not in ("$ref", "oneOf", "anyOf", "allOf")}
    if any(k in base for k in ("properties", "patternProperties", "additionalProperties", "items", "enum", "const", "type", "pattern")):
        out.append(base)
    ref = node.get("$ref")
    if isinstance(ref, str) and ref.startswith("#/definitions/"):
        out += resolve(defs.get(ref.split("/")[-1]), defs, depth + 1)
    for k in ("oneOf", "anyOf", "allOf"):
        for alt in node.get(k) or []:
            out += resolve(alt, defs, depth + 1)
    return out


def child(nodes: list[dict], key, defs: dict) -> list[dict]:
    out = []
    for nd in nodes:
        if isinstance(key, int):
            it = nd.get("items")
            if isinstance(it, dict):
                out += resolve(it, defs)
            elif isinstance(it, list) and key < len(it):
                out += resolve(it[key], defs)
            continue
        props = nd.get("properties") or {}
        if key in props:
            out += resolve(props[key], defs)
            continue
        hit = False
        for pat, sub in (nd.get("patternProperties") or {}).items():
            try:
                if re.search(pat, key):
                    out += resolve(sub, defs)
                    hit = True
            except re.error:
                pass
        if not hit and isinstance(nd.get("additionalProperties"), dict):
            out += resolve(nd["additionalProperties"], defs)
    return out


def at(schema: dict, path: list) -> tuple[list[dict], dict]:
    defs = schema.get("definitions", {}) if isinstance(schema, dict) else {}
    nodes = resolve(schema, defs)
    for k in path:
        if not nodes:
            break
        nodes = child(nodes, k, defs)
    return nodes, defs


def _objects(nodes: list[dict]) -> list[dict]:
    return [n for n in nodes if n.get("properties") or n.get("patternProperties") or "additionalProperties" in n]


def key_ok(nodes: list[dict], key: str) -> bool:
    """คีย์นี้มีจริงในตำแหน่งนี้ไหม — ไม่รู้จักตำแหน่ง (ไม่มี schema) หรือเป็น map เปิด (textures, animations …) = ยอม"""
    objs = _objects(nodes)
    if not objs:
        return True
    for nd in objs:
        if key in (nd.get("properties") or {}):
            return True
        for pat in nd.get("patternProperties") or {}:
            try:
                if re.search(pat, key):
                    return True
            except re.error:
                pass
        ap = nd.get("additionalProperties")
        if ap is True or isinstance(ap, dict):
            return True
    return False


def value_ok(nodes: list[dict], value, defs: dict) -> bool:
    """ค่านี้ผ่าน schema อย่างน้อยหนึ่งทางเลือกไหม (ไม่มี schema = ยอม)"""
    if not nodes:
        return True
    try:
        from jsonschema import Draft7Validator
    except ImportError:
        return True
    for nd in nodes:
        try:
            if Draft7Validator({"definitions": defs, **nd}).is_valid(value):
                return True
        except Exception:
            return True
    return False


def _type_of(nd: dict) -> str:
    if "enum" in nd:
        return " | ".join(json.dumps(v, ensure_ascii=False) for v in nd["enum"][:12])
    t = nd.get("type")
    if isinstance(t, list):
        return "/".join(t)
    if t:
        return t
    return "object" if nd.get("properties") else "any"


def describe(nodes: list[dict], defs: dict, used: list[str], limit: int = 1500) -> str:
    """รายชื่อคีย์ที่ใส่ได้ตรงนี้ + ชนิดค่า (ให้ AI อ่านก่อนเดา) — คีย์ที่ใช้แล้วติดป้ายไว้"""
    lines, seen = [], set()
    for nd in _objects(nodes):
        for k, sub in (nd.get("properties") or {}).items():
            if k in seen:
                continue
            seen.add(k)
            alts = resolve(sub, defs)
            typ = " or ".join(dict.fromkeys(_type_of(a) for a in alts)) or "any"
            desc = next((a.get("description") for a in [sub] + alts if a.get("description")), "")
            pat = next((a.get("pattern") for a in alts if a.get("pattern")), "")
            lines.append(f"- {k}: {typ}" + (f" (pattern {pat})" if pat else "") + (" [already used]" if k in used else "")
                         + (f" — {desc[:90]}" if desc else ""))
    text = "\n".join(lines)
    return text[:limit]
