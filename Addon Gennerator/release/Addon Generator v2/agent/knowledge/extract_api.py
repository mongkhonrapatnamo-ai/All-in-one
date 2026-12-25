# -*- coding: utf-8 -*-
"""อ่าน index.d.ts ของ @minecraft/server (ของจริงจาก npm) แล้วสร้าง 3 อย่าง

  1) knowledge/api_<ver>.json         รายชื่อ class/enum/event/เมธอดทั้งหมด (ตัวตรวจ + AI ใช้)
  2) validators/mock/server_generated.mjs   enum ครบทุกตัว + class เปล่า ๆ ให้ import ได้ไม่พัง
  3) knowledge/api_cheatsheet.md      สรุปเมธอดของ class หลัก ให้ AI อ่านตอนต้องเขียนสคริปต์

    python agent\\knowledge\\extract_api.py
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TYP = HERE / "typings"
MOCK = HERE.parent / "validators" / "mock"

RX_BLOCK = re.compile(r"^export (enum|class|interface) (\w+)(?:<[^>]*>)?(?: extends (\w+))?[^{]*\{(.*?)^\}", re.S | re.M)
RX_ENUM_VAL = re.compile(r"^\s*(\w+)\s*=\s*('([^']*)'|\"([^\"]*)\"|(-?\d+))\s*,?\s*$", re.M)
RX_MEMBER = re.compile(r"^    (?:static )?(readonly )?(\w+)(\??)\s*(\(.*?\))?\s*:\s*([^;]+);", re.M | re.S)
RX_CONST = re.compile(r"^export const (\w+)(?::\s*(\w+))?(?:\s*=\s*([^;]+))?;", re.M)


def strip_comments(t: str) -> str:
    return re.sub(r"/\*.*?\*/", "", t, flags=re.S)


def parse(dts: Path) -> dict:
    raw = dts.read_text(encoding="utf-8")
    t = strip_comments(raw)
    api = {"enums": {}, "classes": {}, "interfaces": {}, "consts": {}}
    for kind, name, parent, body in RX_BLOCK.findall(t):
        if kind == "enum":
            vals = {}
            for m in RX_ENUM_VAL.finditer(body):
                key = m.group(1)
                vals[key] = m.group(3) if m.group(3) is not None else (m.group(4) if m.group(4) is not None else int(m.group(5)))
            api["enums"][name] = vals
        else:
            members = {}
            for ro, mname, opt, args, typ in RX_MEMBER.findall(body):
                if mname == "constructor":
                    continue
                sig = re.sub(r"\s+", " ", (args or "")).strip()
                members[mname] = {"method": bool(args), "readonly": bool(ro), "optional": bool(opt),
                                  "args": sig, "type": re.sub(r"\s+", " ", typ.strip())}
            (api["classes"] if kind == "class" else api["interfaces"])[name] = {"extends": parent or None, "members": members}
    for name, typ, val in RX_CONST.findall(t):
        api["consts"][name] = val.strip() if val else typ
    return api


def events_of(api: dict, cls: str) -> list[str]:
    return sorted((api["classes"].get(cls) or {}).get("members", {}).keys())


def gen_mock(api: dict, ui: dict, out: Path) -> None:
    lines = ["// สร้างจาก index.d.ts โดย knowledge/extract_api.py — อย่าแก้มือ",
             "// enum ครบทุกตัว + class เปล่าให้ import ได้ (ตัวที่ต้องทำงานจริงเขียนเองใน server.mjs)", ""]
    for name, vals in sorted(api["enums"].items()):
        body = ", ".join(f"{json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}" for k, v in vals.items())
        lines.append(f"export const {name} = Object.freeze({{ {body} }});")
    lines.append("")
    for name in sorted(api["classes"]):
        lines.append(f"export class {name} {{ }}")
    for name, v in api["consts"].items():
        if re.fullmatch(r"-?\d+", str(v)):
            lines.append(f"export const {name} = {v};")
    lines.append("")
    lines.append("export const EVENTS_2X = " + json.dumps({
        "world.afterEvents": events_of(api, "WorldAfterEvents"),
        "world.beforeEvents": events_of(api, "WorldBeforeEvents"),
        "system.beforeEvents": events_of(api, "SystemBeforeEvents"),
        "system.afterEvents": events_of(api, "SystemAfterEvents"),
    }, ensure_ascii=False) + ";")
    lines.append("export const METHODS = " + json.dumps({
        c: sorted(m for m, info in api["classes"][c]["members"].items())
        for c in ("Entity", "Player", "Dimension", "World", "System", "ItemStack", "Block", "ScreenDisplay", "Container")
        if c in api["classes"]
    }) + ";")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")

    ul = ["// สร้างจาก @minecraft/server-ui index.d.ts — อย่าแก้มือ"]
    for name, vals in sorted(ui["enums"].items()):
        body = ", ".join(f"{json.dumps(k)}: {json.dumps(v)}" for k, v in vals.items())
        ul.append(f"export const {name} = Object.freeze({{ {body} }});")
    (out.parent / "server_ui_generated.mjs").write_text("\n".join(ul) + "\n", encoding="utf-8")


def cheatsheet(api: dict, ver: str) -> str:
    want = ["World", "WorldAfterEvents", "WorldBeforeEvents", "System", "Entity", "Player", "Dimension", "ItemStack",
            "ScreenDisplay", "EntityHealthComponent", "EntityEquippableComponent", "EntityInventoryComponent", "Container", "Block"]
    out = [f"# @minecraft/server {ver} — สรุปจาก index.d.ts จริง (สร้างอัตโนมัติ)", ""]
    for c in want:
        info = api["classes"].get(c)
        if not info:
            continue
        out.append(f"## {c}" + (f" extends {info['extends']}" if info["extends"] else ""))
        for m, d in sorted(info["members"].items()):
            if d["method"]:
                out.append(f"- {m}{d['args']}: {d['type']}")
            else:
                out.append(f"- {'readonly ' if d['readonly'] else ''}{m}: {d['type']}")
        out.append("")
    out.append("## enum ที่ใช้บ่อย")
    for e in ("EntityDamageCause", "EquipmentSlot", "GameMode", "CommandPermissionLevel", "CustomCommandParamType"):
        if e in api["enums"]:
            out.append(f"- {e}: " + ", ".join(api["enums"][e].keys()))
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    srv = next(TYP.glob("minecraft-server-2*/package/index.d.ts"))
    ui_d = next(TYP.glob("minecraft-server-ui-*/package/index.d.ts"))
    ver = srv.parts[-3].replace("minecraft-server-", "")
    api = parse(srv)
    ui = parse(ui_d)
    (HERE / f"api_{ver}.json").write_text(json.dumps(api, ensure_ascii=False, indent=1), encoding="utf-8")
    gen_mock(api, ui, MOCK / "server_generated.mjs")
    (HERE / "api_cheatsheet.md").write_text(cheatsheet(api, ver), encoding="utf-8")
    print(f"@minecraft/server {ver}: enum {len(api['enums'])} · class {len(api['classes'])} · interface {len(api['interfaces'])}")
    print("world.afterEvents :", len(events_of(api, "WorldAfterEvents")), events_of(api, "WorldAfterEvents")[:8], "...")
    print("world.beforeEvents:", events_of(api, "WorldBeforeEvents"))
    print("Entity methods    :", len(api["classes"]["Entity"]["members"]))
    print("chatSend มีไหม    :", "chatSend" in api["classes"]["WorldBeforeEvents"]["members"])
