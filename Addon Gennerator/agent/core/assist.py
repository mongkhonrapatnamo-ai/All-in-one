# -*- coding: utf-8 -*-
"""v2: AI ช่วยเขียน (แบบ Copilot แต่รู้เรื่องแอดออน Bedrock)

  complete()   เดาโค้ดต่อจากเคอร์เซอร์ (ตัวหนังสือจาง ๆ กด Tab รับ) — ใช้โมเดลเล็ก assist_model แบบ FIM
  chat_stream() แชทในแผงข้าง รู้ไฟล์ที่เปิดอยู่ + ปัญหาที่ตัวตรวจเจอ — ใช้ตัววางแผน (หรือ chat_model)
ทั้งสองอย่างเปิด/ปิดได้จากหน้าเว็บ และไม่ทำงานเลยถ้าไม่ได้เปิด
"""
from __future__ import annotations

import json
import re
import threading
import urllib.error
import urllib.request
from collections import OrderedDict
from functools import lru_cache
from pathlib import Path

from . import jsonnav, knowledge

SYSTEM = """You are the coding assistant inside "Addon Studio", an editor for Minecraft Bedrock add-ons made by a Thai creator (Moonveil Bunny).
Answer in Thai unless the user writes English. Be concrete and short.
Facts you must respect:
- Behavior pack (BP): manifest, items/, entities/, scripts/ (@minecraft/server 2.x, @minecraft/server-ui 2.x), recipes/, loot_tables/.
- Resource pack (RP): manifest, attachables/, entity/, models/entity/*.geo.json, animations/, animation_controllers/, render_controllers/,
  textures/ (item_texture.json maps icon names), sounds/sound_definitions.json, particles/.
- Items: format_version 1.21.120, components use {"value": ...} forms, custom items that should fire itemUse need minecraft:use_modifiers.
- Scripts 2.x: entity.isValid is a PROPERTY, world.beforeEvents.chatSend is not stable, use system.beforeEvents.startup for custom commands,
  world.afterEvents.worldLoad instead of worldInitialize.
- Never invent component names. If unsure, say so.
When you give code, put it in one fenced block with the language (json / javascript) so the editor can insert it."""


def _post(cfg: dict, path: str, payload: dict, timeout: float = 120):
    req = urllib.request.Request(cfg["ollama"].rstrip("/") + path, data=json.dumps(payload).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    return urllib.request.urlopen(req, timeout=timeout)


def models(cfg: dict) -> list[str]:
    try:
        with urllib.request.urlopen(cfg["ollama"].rstrip("/") + "/api/tags", timeout=3) as r:
            return [m["name"] for m in json.loads(r.read().decode()).get("models", [])]
    except Exception:
        return []


def status(cfg: dict) -> dict:
    names = models(cfg)
    want = cfg.get("assist_model") or ""
    return {"ollama": bool(names) or _alive(cfg), "models": names, "assist_model": want,
            "assist_ready": any(n == want or n.split(":")[0] == want for n in names),
            "chat_model": cfg.get("chat_model") or cfg.get("planner"),
            "edit_model": cfg.get("edit_model") or want}


def _alive(cfg: dict) -> bool:
    try:
        with urllib.request.urlopen(cfg["ollama"].rstrip("/") + "/api/version", timeout=2):
            return True
    except Exception:
        return False


FIM = {  # รูปแบบเติมกลางโค้ดของโมเดลตระกูลต่าง ๆ
    "qwen": ("<|fim_prefix|>", "<|fim_suffix|>", "<|fim_middle|>"),
    "deepseek": ("<｜fim▁begin｜>", "<｜fim▁hole｜>", "<｜fim▁end｜>"),
    "codellama": ("<PRE> ", " <SUF>", " <MID>"),
    "starcoder": ("<fim_prefix>", "<fim_suffix>", "<fim_middle>"),
}
STOPS = ["<|endoftext|>", "<|file_sep|>", "<|fim_pad|>", "<|repo_name|>", "<|im_end|>", "```"]
EXAMPLES = Path(__file__).resolve().parents[1] / "knowledge" / "copilot_examples.js"

_latest = {"n": 0}                      # คำขอล่าสุด — คำขอเก่าที่ยังพิมพ์อยู่ตัดทิ้ง (ผู้ใช้พิมพ์ต่อไปแล้ว)
_cache: "OrderedDict[tuple, list[str]]" = OrderedDict()
_lock = threading.Lock()


@lru_cache(maxsize=1)
def _examples() -> str:
    try:
        return EXAMPLES.read_text(encoding="utf-8")
    except Exception:
        return ""


@lru_cache(maxsize=1)
def _component_examples() -> dict:
    try:
        return json.loads((EXAMPLES.parent / "copilot_components.json").read_text(encoding="utf-8"))
    except Exception:
        return {}


@lru_cache(maxsize=16)
def _schema_keys(kind: str, fv: str) -> tuple[str, frozenset]:
    """ชื่อคีย์ที่มีจริงของไฟล์ชนิดนี้ (จาก schema) → (ข้อความให้ AI อ่าน, ชุดคอมโพเนนต์ minecraft:* ที่ถูกต้อง)"""
    from . import ide
    sch = ide.doc_schema(kind, fv or "1.21.120")
    if not sch:
        return "", frozenset()
    defs = sch.get("definitions", {})
    comps: set[str] = set()
    keys: list[str] = []
    seen = set()

    def walk(node, depth):
        if depth > 5 or not isinstance(node, dict) or id(node) in seen:
            return
        seen.add(id(node))
        if "$ref" in node and node["$ref"].startswith("#/definitions/"):
            walk(defs.get(node["$ref"].split("/")[-1]), depth)
        for k, v in (node.get("properties") or {}).items():
            if k.startswith("minecraft:"):
                comps.add(k)
            if k not in keys:
                keys.append(k)
            walk(v, depth + 1)
        for alt in node.get("oneOf", []) + node.get("anyOf", []):
            walk(alt, depth)
        if isinstance(node.get("additionalProperties"), dict):
            walk(node["additionalProperties"], depth + 1)
    walk(sch, 0)
    text = f"Valid keys for a {kind} file (format {fv or 'any'}):\n" + "\n".join(keys[:400])
    return text, frozenset(comps)


@lru_cache(maxsize=16)
def _component_schemas(kind: str, fv: str) -> tuple[dict, dict]:
    """(definitions, {ชื่อคอมโพเนนต์: schema}) ของไอเทม/เอนทิตี้/พาร์ติเคิล — ไว้ตรวจค่าที่ AI เสนอ"""
    from . import ide
    sch = ide.doc_schema(kind, fv or "1.21.120")
    defs = sch.get("definitions", {})

    def res(n):
        for _ in range(8):
            if isinstance(n, dict) and "$ref" in n and n["$ref"].startswith("#/definitions/"):
                n = defs.get(n["$ref"].split("/")[-1], {})
        return n if isinstance(n, dict) else {}
    try:
        if kind == "item":
            comps = res(res(defs["__item"])["properties"]["components"])
        elif kind == "entity":
            comps = defs["__comps"]
        else:
            comps = sch["properties"]["particle_effect"]["properties"]["components"]
        return defs, comps.get("properties", {})
    except Exception:
        return defs, {}


def _json_values_ok(text: str, kind: str, fv: str) -> bool:
    """ "minecraft:durability": 100 ผิดชนิด (ต้องเป็น object) → ไม่เสนอ · ตรวจกับ schema ทางการ"""
    if kind not in ("item", "entity", "particle") or '"minecraft:' not in text:
        return True
    try:
        from jsonschema import Draft7Validator
        obj = json.loads("{" + text.strip().rstrip(",") + "}")
    except Exception:
        return True                  # ไม่ใช่ property เต็ม ๆ (เช่น เติมค่ากลางบรรทัด) → ปล่อยให้ตัวแก้ขีดเส้นแดงเอง
    defs, props = _component_schemas(kind, fv)
    for k, v in obj.items():
        if k in props:
            try:
                if not Draft7Validator({"definitions": defs, **props[k]}).is_valid(v):
                    return False
            except Exception:
                pass
    return True


def _kind_of(path: str, text: str) -> tuple[str, str]:
    """ชนิดไฟล์ JSON (เหมือน detectKind ฝั่งหน้าเว็บ แบบย่อ)"""
    fv = (re.search(r'"format_version"\s*:\s*"([\d.]+)"', text) or [None, ""])[1]
    for key, kind in (("minecraft:item", "item"), ("minecraft:entity", "entity"), ("minecraft:attachable", "attachable"),
                      ("minecraft:client_entity", "client_entity"), ("minecraft:block", "block"), ("minecraft:geometry", "geometry"),
                      ("particle_effect", "particle"), ("animation_controllers", "animation_controller"), ('"animations"', "animation"),
                      ("render_controllers", "render_controller"), ('"header"', "manifest"), ("texture_data", "atlas"),
                      ("sound_definitions", "sound_definitions"), ("minecraft:recipe", "recipe"), ('"pools"', "loot_table")):
        if key in text[:4000]:
            return kind, fv
    return "", fv


def _indent(s: str) -> int:
    return len(s) - len(s.lstrip(" \t"))


def _depth(s: str) -> int:
    s = re.sub(r'"(?:[^"\\]|\\.)*"|\'(?:[^\'\\]|\\.)*\'|`(?:[^`\\]|\\.)*`', "", s)
    return s.count("{") + s.count("[") + s.count("(") - s.count("}") - s.count("]") - s.count(")")


def _trim(text: str, prefix: str, suffix: str, lang: str) -> str:
    """ตัดคำตอบให้พอดีแบบ Copilot: กลางบรรทัด = จบบรรทัดเดียว · ต้นบรรทัด = บล็อกเล็ก ๆ · ไม่ซ้ำกับของหลังเคอร์เซอร์"""
    text = text.replace("\r", "")
    for s in STOPS:
        text = text.split(s)[0]
    line_prefix = prefix.rsplit("\n", 1)[-1]
    line_suffix = suffix.split("\n", 1)[0]
    # กลางบรรทัด = มีโค้ดตามหลังเคอร์เซอร์ หรือยังอยู่ในวงเล็บที่เปิดในบรรทัดนี้ (เช่น playSound(|);) → จบบรรทัดเดียว
    midline = (bool(line_suffix.strip()) and not re.fullmatch(r"[\s)\]}\"'`,;]*", line_suffix)) or \
        (lang != "json" and _depth(line_prefix) > 0 and line_suffix.strip()[:1] in (")", "]"))
    lines = text.split("\n")
    if midline:
        out = [lines[0]]
    else:
        out, depth, complete_at = [], 0, 0
        base = _indent(line_prefix)
        for i, ln in enumerate(lines):
            if i and not ln.strip():
                break                                            # บรรทัดว่าง = จบความคิด
            if i and depth <= 0 and _indent(ln) < base:
                break                                            # ถอยย่อหน้า = เป็นของบล็อกข้างนอก (เช่น "});")
            out.append(ln)
            depth += _depth(ln)
            if depth > 0:                                        # เปิดวงเล็บค้าง → ไปต่อจนปิด (ไม่เกิน 14 บรรทัด)
                if len(out) >= 14:
                    break
                continue
            complete_at = len(out)
            if lang == "json" or len(out) >= 4:                 # JSON = ทีละ property (หรือทีละก้อนที่ปิดครบ) · JS ≤ 4 บรรทัด
                break
        if depth > 0:                                            # วงเล็บยังไม่ปิด = ความคิดไม่ครบ → ตัดถึงจุดที่ครบล่าสุด
            out = out[:complete_at] if complete_at else ([] if lang == "json" else out[:1])
    res = "\n".join(out).rstrip()
    # ไม่ซ้ำกับของที่อยู่หลังเคอร์เซอร์อยู่แล้ว
    tail = line_suffix.strip()
    if tail and res.endswith(tail):
        res = res[: -len(tail)].rstrip()
    nxt = next((ln.strip() for ln in suffix.split("\n")[1:] if ln.strip()), "")
    res_lines = res.split("\n")
    if len(res_lines) > 1 and nxt and res_lines[-1].strip() == nxt:
        res = "\n".join(res_lines[:-1]).rstrip()
    if lang == "json" and res.strip():
        after = suffix.lstrip()
        if after[:1] in ("}", "]") and res.endswith(","):
            res = res[:-1]
        elif after[:1] == '"' and not res.rstrip().endswith((",", "{", "[")):
            res += ","
    if not res.strip() or suffix.startswith(res):
        return ""
    return res


# ---------- JSON: เดาให้ตรงตำแหน่ง (ในข้อความ / หลังค่า / บรรทัดใหม่) + คีย์และค่าต้องมีจริงใน schema ----------
@lru_cache(maxsize=24)
def _doc_schema(kind: str, fv: str) -> dict:
    from . import ide
    return ide.doc_schema(kind, fv or "1.21.120") if kind else {}


def json_context(path: str, prefix: str, suffix: str) -> dict:
    """ข้อมูลตำแหน่งเคอร์เซอร์ในไฟล์ JSON (คิดครั้งเดียว ใช้ทั้งตอนเขียน prompt และตอนกรองคำตอบ)"""
    kind, fv = _kind_of(path, prefix + suffix)
    cur = jsonnav.cursor(prefix, suffix)
    schema = _doc_schema(kind, fv)
    # วัตถุที่ครอบเคอร์เซอร์อยู่ (ตำแหน่งคีย์ = path เอง · ในค่า/หลังค่า = ตัด key สุดท้ายออก)
    obj_path = cur["path"] if cur["mode"] == "key" else cur["path"][:-1]
    obj_nodes, defs = jsonnav.at(schema, obj_path)
    val_nodes = jsonnav.at(schema, cur["path"])[0] if cur["mode"] != "key" else []
    return {"kind": kind, "fv": fv, "cur": cur, "schema": schema, "defs": defs, "obj_path": obj_path,
            "obj_nodes": obj_nodes, "val_nodes": val_nodes, "rejected": False}


def _value_hints(jc: dict) -> list[str]:
    """ค่าที่ใช้ได้จริงของบางคีย์ที่ schema บอกแค่ "string" (ให้ AI เลือกจากของจริง)"""
    path = jc["cur"]["path"]
    if path[-1:] == ["group"] and "menu_category" in path:
        from . import knowledge
        return ["minecraft:" + g for g in sorted(knowledge.vanilla().get("item_groups", set()))]
    return []


def _indent_unit(prefix: str) -> str:
    """หนึ่งระดับย่อหน้าของไฟล์นี้ (2 / 4 ช่อง หรือ tab)"""
    g = 0
    for ln in prefix.split("\n")[-300:]:
        if ln.startswith("\t"):
            return "\t"
        n = len(ln) - len(ln.lstrip(" "))
        if n and ln.strip():
            g = n if not g else __import__("math").gcd(g, n)
    return " " * (g if g in (2, 3, 4, 8) else 2)


def _scan_value(s: str, i: int, final: bool = True) -> int | None:
    """จุดจบของค่า JSON ที่เริ่มที่ s[i] — ยังไม่ครบ (วงเล็บไม่ปิด / ข้อความไม่ปิด) = None
    final=False (ระหว่างสตรีม): ตัวเลข/true ที่อยู่ท้ายสุดยังไม่นับว่าครบ (AI อาจพิมพ์ 2 แล้วต่อ 5)"""
    n = len(s)
    while i < n and s[i] in " \t":
        i += 1
    if i >= n:
        return None
    if s[i] == '"':
        j = i + 1
        while j < n and s[j] != '"':
            if s[j] == "\n":
                return None
            j += 2 if s[j] == "\\" else 1
        return j + 1 if j < n else None
    if s[i] in "{[":
        depth, j, ins = 0, i, False
        while j < n:
            ch = s[j]
            if ins:
                if ch == "\\":
                    j += 2
                    continue
                if ch == '"':
                    ins = False
            elif ch == '"':
                ins = True
            elif ch in "{[":
                depth += 1
            elif ch in "}]":
                depth -= 1
                if depth == 0:
                    return j + 1
            j += 1
        return None
    m = re.match(r"-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?|true|false|null", s[i:])
    if not m or (not final and i + m.end() >= n):
        return None
    return i + m.end()


_NOVAL = object()


def _parse(text: str):
    from . import jsonc
    try:
        return jsonc.loads(text)
    except Exception:
        return _NOVAL


def _reindent(block: str, model_ind: str, target: str) -> str:
    """บรรทัดที่ 2 เป็นต้นไปของก้อนที่ AI เขียน: ย้ายจากย่อหน้าของ AI ไปเป็นย่อหน้าที่ถูกตรงนี้"""
    lines = block.split("\n")
    out = [lines[0]]
    for ln in lines[1:]:
        body = ln[len(model_ind):] if ln.startswith(model_ind) else ln.lstrip(" \t")
        out.append(target + body)
    return "\n".join(out)


def _one_property(text: str, cursor_ind: str, final: bool = True) -> tuple[str, str, object, str] | None:
    """คำตอบของ AI → property ก้อนแรกที่ครบ ("key": value) · คืน (ข้อความ, key, ค่า, ย่อหน้าเดิมของ AI)
    cursor_ind = ย่อหน้าของบรรทัดเคอร์เซอร์ (ถ้า AI เริ่มเขียนต่อบรรทัดเดิม บรรทัดแรกของมันย่อหน้าเท่านี้)"""
    s = text.lstrip(" \t\r\n,")
    off = len(text) - len(s)
    m = re.match(r'"((?:[^"\\\n]|\\.)*)"\s*:', s)
    if not m:
        return None
    end = _scan_value(s, m.end(), final)
    if end is None:
        return None
    line_start = text.rfind("\n", 0, off) + 1
    before = text[line_start:off]
    if line_start == 0:
        model_ind = cursor_ind + (before if not before.strip() else "")
    else:
        model_ind = before if not before.strip() else cursor_ind
    return s[:end], m.group(1), _parse(s[m.end():end]), model_ind


def _trim_json(text: str, prefix: str, suffix: str, jc: dict) -> str:
    """ตัดคำตอบให้ลงตำแหน่งที่ถูกในไฟล์ JSON
      ในข้อความ "…|"        → ต่อแค่ตัวหนังสือในข้อความนั้น (ไม่ข้ามเครื่องหมาย " / ไม่ขึ้นบรรทัดใหม่)
      หลังค่า "a": ""|      → , + บรรทัดใหม่ + property ถัดไป (ย่อหน้าเดียวกับบรรทัดนี้)
      บรรทัดว่าง / หลัง { ,  → property หนึ่งก้อน
      หลัง :                → ค่าหนึ่งค่า
    คีย์ต้องมีจริงในตำแหน่งนี้ + ไม่ซ้ำกับที่มีแล้ว · ค่าต้องผ่าน schema — ไม่ผ่าน = ไม่เสนอ (jc["rejected"] = True)"""
    text = text.replace("\r", "")
    for s in STOPS:
        text = text.split(s)[0]
    cur, defs = jc["cur"], jc["defs"]
    line_prefix = prefix.rsplit("\n", 1)[-1]
    line_suffix = suffix.split("\n", 1)[0]
    nxt = suffix.lstrip()[:1]
    cur_ind = re.match(r"[ \t]*", line_prefix).group()

    def reject() -> str:
        jc["rejected"] = True
        return ""

    if cur["in_string"]:
        piece = re.split(r'["\n]', text, maxsplit=1)[0]
        rest = line_suffix.split('"', 1)[0]               # ตัวหนังสือที่อยู่หลังเคอร์เซอร์ในข้อความเดียวกัน
        if rest and piece.endswith(rest):
            piece = piece[: -len(rest)]
        if not piece.strip():
            return ""
        full = cur["partial"] + piece + rest
        if cur["in_key"]:
            if full in cur["siblings"] or not jsonnav.key_ok(jc["obj_nodes"], full):
                return reject()
        elif not jsonnav.value_ok(jc["val_nodes"], full, defs):
            return reject()
        return piece

    mode = cur["mode"]
    if mode in ("key", "after_value"):
        if mode == "key" and not line_prefix.strip():                     # บรรทัดว่าง (กด Enter แล้ว) → ใส่ตรงเคอร์เซอร์
            lead, target = "", line_prefix
        elif mode == "key" and line_prefix.rstrip().endswith(("{", ",")) and not line_suffix.strip(" \t}]"):
            target = cur_ind + (_indent_unit(prefix) if line_prefix.rstrip().endswith("{") else "")
            lead = "\n" + target                                           # ท้ายบรรทัดหลัง { หรือ , → ขึ้นบรรทัดใหม่ให้
        elif mode == "after_value" and line_prefix.strip() and not line_suffix.strip():
            target = cur_ind                                               # "group": ""| → ,⏎ property ถัดไป
            lead = ",\n" + target
        else:
            return ""
        got = _one_property(text, cur_ind)
        if not got:
            return ""
        prop, key, val, model_ind = got
        if key in cur["siblings"] or not jsonnav.key_ok(jc["obj_nodes"], key):
            return reject()
        if val is not _NOVAL and not jsonnav.value_ok(jsonnav.child(jc["obj_nodes"], key, defs), val, defs):
            return reject()
        tail = "," if nxt == '"' else ""
        if lead and line_suffix.strip()[:1] in ("}", "]"):
            tail += "\n" + cur_ind                                         # {|} → วงเล็บปิดไปอยู่บรรทัดของมันเอง
        return lead + _reindent(prop, model_ind, target) + tail

    if mode == "value":
        if not re.search(r":[ \t]*$", line_prefix):
            return ""
        s = text.lstrip(" \t")
        end = _scan_value(s, 0)
        if end is None:
            return ""
        val = _parse(s[:end])
        if val is not _NOVAL and not jsonnav.value_ok(jc["val_nodes"], val, defs):
            return reject()
        lead = "" if line_prefix.endswith((" ", "\t")) else " "
        return lead + s[:end] + ("," if nxt == '"' else "")

    return _trim(text, prefix, suffix, "json")                            # ใน [ ] / ราก → แบบทั่วไป


def _json_stop(jc: dict):
    """หยุดสตรีมทันทีที่รู้ผลแล้ว: ในข้อความเจอ " · ได้ property/ค่าครบหนึ่งก้อน · AI จะปิดวงเล็บ (= ไม่มีอะไรเสนอ)"""
    cur = jc["cur"]
    if cur["in_string"]:
        return lambda t: '"' in t or "\n" in t
    if cur["mode"] in ("key", "after_value"):
        def stop(t: str) -> bool:
            s = t.lstrip(" \t\r\n,")
            return bool(s) and (s[0] != '"' or _one_property(t, "", final=False) is not None)
        return stop
    if cur["mode"] == "value":
        return lambda t: bool(t.strip()) and _scan_value(t.lstrip(" \t"), 0, final=False) is not None
    return None


def _generate(cfg: dict, model: str, prompt: str, temperature: float, my_n: int, raw: bool,
              prefix: str = "", suffix: str = "", lang: str = "", trim=None, stop=None) -> str:
    """สตรีมจาก Ollama แล้วปิดทันทีถ้ามีคำขอใหม่กว่า หรือถ้าได้พอที่จะเสนอแล้ว (Ollama หยุดคิดเมื่อการเชื่อมต่อปิด)
    trim = ตัวตัดคำตอบ (ใช้ดูว่าได้พอหรือยัง) · stop(ข้อความที่ได้) → True = หยุดทันที (เช่น เจอ " ตอนเดาในข้อความ)"""
    trim = trim or (lambda t: _trim(t, prefix, suffix, lang))
    payload = {"model": model, "prompt": prompt, "raw": raw, "stream": True, "keep_alive": "30m",
               "options": {"temperature": temperature, "top_p": 0.9, "num_predict": 160, "num_ctx": 4096, "stop": STOPS}}
    if not raw:
        payload["think"] = False
    out = []
    nl = 0
    with _post(cfg, "/api/generate", payload, timeout=60) as r:
        for line in r:
            if _latest["n"] != my_n:
                return ""
            if not line.strip():
                continue
            d = json.loads(line.decode("utf-8"))
            piece = d.get("response", "")
            out.append(piece)
            if d.get("done") or (stop and stop("".join(out))):
                break
            if "\n" in piece:
                joined = "".join(out)
                nl = joined.count("\n")
                # ตัดแล้วใช้ไม่ถึงบรรทัดล่าสุดที่พิมพ์ครบ = พอแล้ว หยุดเลย (เร็วขึ้นมาก)
                kept = trim(joined)
                # ได้คำแนะนำที่ครบแล้ว และบรรทัดที่พิมพ์เพิ่มถูกตัดทิ้งอยู่ดี = พอ (ถ้ายังเปิดวงเล็บค้าง kept จะว่าง → พิมพ์ต่อ)
                if nl > 16 or (kept and kept.count("\n") + 1 < nl):
                    break
    return "".join(out)


# ---------- ตรวจคำแนะนำของสคริปต์: ชื่อที่ต้องมีจริง + เมธอดที่มีจริงใน @minecraft/server ----------
@lru_cache(maxsize=1)
def _members() -> dict[str, set[str]]:
    from . import ide
    text = (ide.typings().get("@minecraft/server") or {}).get("text", "")
    out: dict[str, set[str]] = {}
    for m in re.finditer(r"export (?:declare )?class (\w+)(?: extends (\w+))?[^{]*\{", text):
        start, depth, i = m.end(), 1, m.end()
        while depth and i < len(text):
            depth += {"{": 1, "}": -1}.get(text[i], 0)
            i += 1
        body = re.sub(r"/\*[\s\S]*?\*/", "", text[start:i - 1])
        names = set(re.findall(r"^\s*(?:readonly\s+|static\s+)*(\w+)\s*[?:(<]", body, re.M))
        out[m.group(1)] = names | out.get(m.group(2) or "", set())
    if "Player" in out and "Entity" in out:
        out["Player"] |= out["Entity"]
    return out


@lru_cache(maxsize=1)
def _known_ids() -> dict[str, set[str]]:
    from . import ide
    v = ide.vanilla_ids()
    return {"sound": set(v["sounds"]), "particle": set(v["particles"]), "entity": set(v["entities"]), "effect": set(v["effects"]),
            "item": set(v["items"])}


VAR_CLASS = [(r"\bworld\.(\w+)", "World"), (r"\bsystem\.(\w+)", "System"), (r"\b(?:dim|dimension)\.(\w+)", "Dimension"),
             (r"\bplayer\.(\w+)", "Player"), (r"\b(?:target|entity|attacker|victim|hitEntity|hurtEntity)\.(\w+)", "Entity")]
CALL_IDS = [(r"playSound\(\s*[\"']([^\"']+)", "sound"), (r"spawnParticle\(\s*[\"']([^\"']+)", "particle"),
            (r"spawnEntity\(\s*[\"']([^\"']+)", "entity"), (r"(?:add|remove|get)Effect\(\s*[\"']([^\"']+)", "effect"),
            (r"new ItemStack\(\s*[\"']([^\"']+)", "item")]


def _check_script(text: str, extra_ids: dict | None) -> str:
    """ตัดคำแนะนำตั้งแต่บรรทัดแรกที่เรียก API ที่ไม่มีจริง หรือใช้ชื่อเสียง/พาร์ติเคิล/มอน/เอฟเฟกต์ที่ไม่มีในเกมและในแพ็ก"""
    members, known = _members(), _known_ids()
    extra = extra_ids or {}
    good = []
    for ln in text.split("\n"):
        bad = False
        for rx, cls in VAR_CLASS:
            names = members.get(cls)
            if names and any(m not in names for m in re.findall(rx, ln)):
                bad = True
        for rx, kind in CALL_IDS:
            for ident in re.findall(rx, ln):
                full = ident if ":" in ident or kind in ("sound", "effect") else f"minecraft:{ident}"
                mine = set(extra.get({"entity": "entities"}.get(kind, kind + "s"), []))
                ok = ident in known[kind] or full in known[kind] or ident in mine or full in mine \
                    or ident.replace("minecraft:", "") in known[kind]
                if not ok and not (kind == "entity" and ":" in ident and not ident.startswith("minecraft:")):
                    bad = True
        if bad:
            break
        good.append(ln)
    return "\n".join(good).rstrip()


def build_prompt(model: str, prefix: str, suffix: str, lang: str, path: str, neighbors: list[dict] | None,
                 jc: dict | None = None) -> tuple[str, bool]:
    fam = next((k for k in FIM if k in model.lower()), None)
    if not fam:     # โมเดลที่ไม่รองรับ FIM → ขอให้เขียนต่อเฉย ๆ
        return (f"Continue this {lang or 'code'} from a Minecraft Bedrock add-on ({path}). "
                f"Reply with ONLY the text that comes next, no explanation.\n\n{prefix[-2500:]}"), False
    a, b, c = FIM[fam]
    ctx = ""
    if fam == "qwen":                          # รูปแบบหลายไฟล์ของ Qwen2.5-Coder: ให้ดูไฟล์ข้างเคียงแบบที่ Copilot ดูแท็บที่เปิดไว้
        files = []
        if lang in ("javascript", "typescript"):
            files.append(("docs/bedrock_script_examples.js", _examples()))
        elif lang == "json":
            jc = jc or json_context(path, prefix, suffix)
            kind, fv = jc["kind"], jc["fv"]
            ex = _component_examples().get(kind)
            if ex:                  # ค่าที่ถูกชนิดของคอมโพเนนต์ที่ใช้บ่อย (ผ่าน schema ทางการแล้ว) — ไม่ให้ AI เดารูปแบบค่าเอง
                files.append((f"docs/{kind}_component_examples.json", json.dumps({"components": ex}, ensure_ascii=False, indent=2)))
            # คีย์ที่ใส่ได้ "ตรงตำแหน่งเคอร์เซอร์" (ไม่ใช่ทั้งไฟล์) + ที่ใช้ไปแล้ว — วางไว้ท้ายสุด AI อ่านใกล้ที่สุด
            here = jsonnav.describe(jc["obj_nodes"], jc["defs"], jc["cur"]["siblings"]) if kind else ""
            if here:
                where = " > ".join(str(k) for k in jc["obj_path"]) or "(root)"
                hints = _value_hints(jc)
                doc = f"Keys allowed inside {where} - never repeat a key that is already used:\n{here}"
                if hints:
                    doc += f"\nAllowed values for {jc['cur']['path'][-1]}: " + ", ".join(hints[:60])
                files.append((f"docs/{kind}_keys_here.txt", doc))
            elif kind:
                keys, _ = _schema_keys(kind, fv)
                if keys:
                    files.append((f"docs/{kind}_keys.txt", keys[:2500]))
        for n in (neighbors or [])[:3]:
            if n.get("path") and n.get("text") and n["path"] != path:
                files.append((n["path"], n["text"][:1800]))
        ctx = "<|repo_name|>moonveil_addon\n" + "".join(f"<|file_sep|>{p}\n{t}\n" for p, t in files) + f"<|file_sep|>{path}\n"
    return f"{ctx}{a}{prefix[-3500:]}{b}{suffix[:1200]}{c}", True


def complete(cfg: dict, prefix: str, suffix: str, lang: str = "", path: str = "", model: str | None = None,
             neighbors: list[dict] | None = None, count: int = 1, ids: dict | None = None) -> list[str]:
    """เดาโค้ดต่อ คืนคำแนะนำ 1-3 แบบ (แบบแรกแม่นสุด) — ว่าง = ไม่มีอะไรน่าแนะนำ / มีคำขอใหม่กว่ามาแทนแล้ว
    ids = ชื่อที่แพ็กนี้ประกาศเอง (เสียง/พาร์ติเคิล/มอน) ให้ตัวตรวจคำแนะนำยอมรับ"""
    model = model or cfg.get("assist_model")
    key = (model, path, prefix[-600:], suffix[:300], count)
    with _lock:
        if key in _cache:
            _cache.move_to_end(key)
            return _cache[key]
        _latest["n"] += 1
        my_n = _latest["n"]
    jc = json_context(path, prefix, suffix) if lang == "json" else None
    prompt, raw = build_prompt(model, prefix, suffix, lang, path, neighbors, jc)
    trim = (lambda t: _trim_json(t, prefix, suffix, jc)) if jc else None
    stop = _json_stop(jc) if jc else None
    results: list[str] = []
    tries = max(1, min(3, count))
    i = -1
    while i + 1 < tries:
        i += 1
        text = _generate(cfg, model, prompt, 0.1 if i == 0 else 0.45 + 0.2 * i, my_n, raw, prefix, suffix, lang, trim, stop)
        if _latest["n"] != my_n:
            return []
        if jc:
            jc["rejected"] = False
            text = _trim_json(text, prefix, suffix, jc)
        else:
            text = _trim(text, prefix, suffix, lang)
        if lang in ("javascript", "typescript") and text:
            text = _check_script(text, ids)
            if text and _depth(text) > 0:            # ตัดแล้ววงเล็บค้าง → ไม่เสนอครึ่ง ๆ
                text = ""
        if jc:
            kind, fv = jc["kind"], jc["fv"]
            _, valid = _schema_keys(kind, fv) if kind in ("item", "entity", "particle") else ("", frozenset())
            bad = [k for k in re.findall(r'"(minecraft:[\w.]+)"\s*:', text) if valid and k not in valid]
            if jc["rejected"] or bad or not _json_values_ok(text, kind, fv):
                # คีย์ไม่มีจริง / ซ้ำ / ใส่ค่าผิดชนิด → ไม่เสนอ แล้วลองใหม่อีกครั้ง (ร้อนขึ้นหน่อย)
                if tries < 3 and i == tries - 1:
                    tries += 1
                continue
        if text and text not in results:
            results.append(text)
    with _lock:
        _cache[key] = results
        while len(_cache) > 200:
            _cache.popitem(last=False)
    return results


EDIT_SYSTEM = """You edit one file of a Minecraft Bedrock add-on inside a code editor (like Copilot inline chat).
Output ONLY the code that should replace the SELECTED part (or be inserted at the cursor when nothing is selected).
No explanation, no markdown fences, keep the indentation style of the surrounding code.
Use only real components / @minecraft/server 2.x APIs; never invent names.
Bedrock facts: addEffect(id, durationTicks, { amplifier }) — 20 ticks = 1 second, effect "level N" = amplifier N-1.
applyDamage(amount, { cause, damagingEntity }). Item JSON components use {"value": ...} objects (damage, display_name)."""


def _strip_fences(text: str) -> str:
    text = re.sub(r"^\s*```[\w-]*\n", "", text)
    return re.sub(r"\n?```\s*$", "", text)


def edit_stream(cfg: dict, instruction: str, path: str, lang: str, selection: str, before: str, after: str, model: str | None = None):
    """Ctrl+I: สั่งแก้ด้วยคำพูด → สตรีมโค้ดใหม่ลงไฟล์ทีละตัว (หน้าเว็บวางแทนส่วนที่เลือกไปเรื่อย ๆ ให้เห็นสด ๆ)"""
    model = model or cfg.get("edit_model") or cfg.get("assist_model")
    ctx = []
    if lang in ("javascript", "typescript"):
        ctx.append("Correct API usage examples:\n```js\n" + _examples()[:2500] + "\n```")
    elif lang == "json":
        kind, fv = _kind_of(path, before + selection + after)
        ex = _component_examples().get(kind)
        if ex:
            ctx.append(f"Correct {kind} component values:\n```json\n" + json.dumps(ex, ensure_ascii=False, indent=1)[:2500] + "\n```")
    user = (f"File: {path}\n" + ("\n\n".join(ctx) + "\n\n" if ctx else "") +
            f"Code before the selection:\n```\n{before[-2500:]}\n```\n"
            f"SELECTED code to replace (may be empty = insert):\n```\n{selection}\n```\n"
            f"Code after the selection:\n```\n{after[:1200]}\n```\n\nInstruction: {instruction}")
    payload = {"model": model, "messages": [{"role": "system", "content": EDIT_SYSTEM}, {"role": "user", "content": user}],
               "stream": True, "think": False, "keep_alive": "30m", "options": {"temperature": 0.2, "num_ctx": 8192, "num_predict": 1500}}
    buf, started = "", False
    try:
        with _post(cfg, "/api/chat", payload, timeout=600) as r:
            for line in r:
                if not line.strip():
                    continue
                d = json.loads(line.decode("utf-8"))
                piece = (d.get("message") or {}).get("content") or ""
                if not started:              # ตัด ```lang ตอนต้นออกก่อนส่ง
                    buf += piece
                    if "\n" in buf or len(buf) > 12:
                        started = True
                        piece, buf = re.sub(r"^\s*```[\w-]*\n?", "", buf), ""
                    else:
                        piece = ""
                if piece:
                    yield piece.replace("```", "")
                if d.get("done"):
                    break
        if buf:
            yield _strip_fences(buf)
    except urllib.error.HTTPError as e:
        yield f"\u0000ERROR ไม่มีโมเดล {model}" if e.code == 404 else f"\u0000ERROR Ollama error {e.code}"
    except urllib.error.URLError as e:
        yield f"\u0000ERROR ต่อ Ollama ไม่ได้: {e.reason}"


def pull_stream(cfg: dict, model: str):
    if not re.fullmatch(r"[\w.\-/]+(:[\w.\-]+)?", model or ""):
        yield "ERROR ชื่อโมเดลไม่ถูกต้อง\n"
        return
    try:
        with _post(cfg, "/api/pull", {"model": model, "stream": True}, timeout=7200) as r:
            last = ""
            for line in r:
                d = json.loads(line.decode("utf-8"))
                if d.get("error"):
                    yield f"ERROR {d['error']}\n"
                    return
                tot, com = d.get("total"), d.get("completed")
                msg = f"{d.get('status', '')} {com * 100 // tot}%" if tot and com else d.get("status", "")
                if msg != last:
                    yield msg + "\n"
                    last = msg
    except urllib.error.URLError as e:
        yield f"ERROR ต่อ Ollama ไม่ได้: {e.reason}\n"


def chat_stream(cfg: dict, messages: list[dict], context: dict | None = None, model: str | None = None):
    """คืน generator ของข้อความทีละท่อน"""
    model = model or cfg.get("chat_model") or cfg.get("planner")
    ctx = context or {}
    extra = []
    if ctx.get("path"):
        extra.append(f"Open file: {ctx['path']}" + (f" (cursor line {ctx['line']})" if ctx.get("line") else ""))
    if ctx.get("selection"):
        extra.append("Selected text:\n```\n" + ctx["selection"][:4000] + "\n```")
    elif ctx.get("content"):
        extra.append("File content:\n```\n" + ctx["content"][:12000] + "\n```")
    if ctx.get("problems"):
        extra.append("Problems reported by the validator / editor:\n- " + "\n- ".join(ctx["problems"][:25]))
    rules = knowledge.rules_text()
    system = SYSTEM + ("\n\nRules learned from real bugs:\n" + rules[:5000] if rules else "")
    msgs = [{"role": "system", "content": system}]
    if extra:
        msgs.append({"role": "system", "content": "\n\n".join(extra)})
    msgs += [m for m in messages if m.get("role") in ("user", "assistant")][-12:]
    payload = {"model": model, "messages": msgs, "stream": True, "think": False, "keep_alive": cfg.get("keep_alive", "15m"),
               "options": {"temperature": 0.3, "num_ctx": int(cfg.get("num_ctx", 16384))}}
    try:
        with _post(cfg, "/api/chat", payload, timeout=600) as r:
            for line in r:
                if not line.strip():
                    continue
                d = json.loads(line.decode("utf-8"))
                piece = (d.get("message") or {}).get("content") or ""
                if piece:
                    yield piece
                if d.get("done"):
                    break
    except urllib.error.HTTPError as e:
        if e.code == 404:
            yield f"\n\n[ไม่มีโมเดล {model} ในเครื่อง — เลือกโมเดลอื่นใน ⚙ ตั้งค่า › AI]"
        else:
            yield f"\n\n[Ollama ตอบ error {e.code}: {e.reason}]"
    except urllib.error.URLError as e:
        yield f"\n\n[ต่อ Ollama ไม่ได้: {e.reason}. เปิดโปรแกรมผ่าน start.bat หรือเปิด Ollama ก่อน]"
