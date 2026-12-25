# -*- coding: utf-8 -*-
"""
bbjson.py — เขียน JSON หน้าตาเดียวกับที่ Blockbench เซฟไฟล์ .animation.json (1 ต.ค. 2026)
  แท็บย่อหน้า / array ของตัวเลข-ข้อความอยู่บรรทัดเดียว "[0, 85, 0]" / object แตกบรรทัด
  ใช้เติมคลิปเข้าไฟล์อนิเมชั่นของผู้ใช้โดยไม่ทำให้ส่วนที่เหลือของไฟล์เปลี่ยนหน้าตา
  (เช็ก: อ่าน Skill-EpicFight.animation.json แล้วเขียนกลับ = ไฟล์เดิมทุกตัวอักษร)
"""
import json


def _scalar(v):
    return json.dumps(v, ensure_ascii=False)


def dumps(obj, ind=0):
    t = "\t"
    if isinstance(obj, dict):
        if not obj:
            return "{}"
        # คีย์เฟรมแบบ pre/post (Blockbench ใช้ oneLiner) -> บรรทัดเดียว
        if set(obj) <= {"pre", "post", "lerp_mode"} and all(not isinstance(v, dict) for v in obj.values()):
            return "{" + ", ".join(f"{_scalar(k)}: {dumps(v, ind + 1)}" for k, v in obj.items()) + "}"
        items = [f"{t * (ind + 1)}{_scalar(k)}: {dumps(v, ind + 1)}" for k, v in obj.items()]
        return "{\n" + ",\n".join(items) + "\n" + t * ind + "}"
    if isinstance(obj, list):
        if all(not isinstance(x, (dict, list)) for x in obj):
            return "[" + ", ".join(_scalar(x) for x in obj) + "]"
        items = [f"{t * (ind + 1)}{dumps(x, ind + 1)}" for x in obj]
        return "[\n" + ",\n".join(items) + "\n" + t * ind + "]"
    return _scalar(obj)


def dump_file(path, obj):
    path.write_text(dumps(obj), encoding="utf-8")
