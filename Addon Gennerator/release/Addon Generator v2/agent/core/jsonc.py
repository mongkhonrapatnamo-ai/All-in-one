# -*- coding: utf-8 -*-
"""อ่าน JSON แบบที่ Bedrock ยอม (มีคอมเมนต์ // /* */ และ comma ท้ายได้)

แอดออนจริงใน Project moon ใส่คอมเมนต์ไทยไว้เต็มไฟล์ json.loads ธรรมดาอ่านไม่ได้
ตัวนี้ตัดคอมเมนต์แบบไม่ไปโดนข้อความในสตริง (เช่น "textures/..//" หรือ URL)
"""
from __future__ import annotations

import json
import re
from pathlib import Path

_TRAILING_COMMA = re.compile(r",(\s*[}\]])")


def strip_comments(text: str) -> str:
    out = []
    i, n = 0, len(text)
    in_str = False
    while i < n:
        c = text[i]
        if in_str:
            out.append(c)
            if c == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if c == '"':
                in_str = False
            i += 1
            continue
        if c == '"':
            in_str = True
            out.append(c)
            i += 1
            continue
        if c == "/" and i + 1 < n and text[i + 1] == "/":
            j = text.find("\n", i)
            i = n if j < 0 else j
            continue
        if c == "/" and i + 1 < n and text[i + 1] == "*":
            j = text.find("*/", i + 2)
            i = n if j < 0 else j + 2
            continue
        out.append(c)
        i += 1
    return "".join(out)


def loads(text: str):
    text = text.lstrip("﻿")
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    cleaned = _TRAILING_COMMA.sub(r"\1", strip_comments(text))
    return json.loads(cleaned)


def load(path) -> object:
    return loads(Path(path).read_text(encoding="utf-8-sig", errors="replace"))


def try_load(path):
    try:
        return load(path)
    except Exception:
        return None


def dump(obj, path, indent: int = 2) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=indent) + "\n", encoding="utf-8")


def extract_json(text: str):
    """ดึง JSON ก้อนแรกออกจากคำตอบของ AI (เผื่อมี ```json หรือคำพูดนำหน้า)"""
    if not text:
        raise ValueError("คำตอบว่างเปล่า")
    t = text.strip()
    t = re.sub(r"^```[a-zA-Z]*\s*", "", t)
    t = re.sub(r"\s*```\s*$", "", t)
    try:
        return loads(t)
    except Exception:
        pass
    start = min([i for i in (t.find("{"), t.find("[")) if i >= 0], default=-1)
    if start < 0:
        raise ValueError("ไม่เจอ JSON ในคำตอบ")
    opener = t[start]
    closer = "}" if opener == "{" else "]"
    depth, in_str, esc = 0, False, False
    for i in range(start, len(t)):
        c = t[i]
        if in_str:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                in_str = False
            continue
        if c == '"':
            in_str = True
        elif c in "{[":
            depth += 1
        elif c in "}]":
            depth -= 1
            if depth == 0:
                return loads(t[start:i + 1])
    # ตัดท้ายหาย (โมเดลพิมพ์ไม่จบ) — ลองปิดวงเล็บให้
    raise ValueError("JSON ไม่ครบ (AI พิมพ์ไม่จบ)")
