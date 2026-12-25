# -*- coding: utf-8 -*-
"""อ่าน .json ที่มีคอมเมนต์ // และ /* */ อยู่ข้างใน

ไฟล์ของ Bedrock หลายตัว (โดยเฉพาะที่เขียนเอง) ใส่คอมเมนต์ไว้
json ปกติของ Python อ่านไม่ได้ ต้องตัดคอมเมนต์ทิ้งก่อน
ตัดแบบระวังสตริง - เครื่องหมาย // ที่อยู่ในเครื่องหมายคำพูดจะไม่ถูกตัด
"""
import io
import json

BS = chr(92)


def strip(s):
    out = []
    instr = False
    esc = False
    i = 0
    n = len(s)
    while i < n:
        c = s[i]
        if instr:
            out.append(c)
            if esc:
                esc = False
            elif c == BS:
                esc = True
            elif c == '"':
                instr = False
            i += 1
            continue
        if c == '"':
            instr = True
            out.append(c)
            i += 1
            continue
        if c == '/' and i + 1 < n and s[i + 1] == '/':
            while i < n and s[i] not in '\r\n':
                i += 1
            continue
        if c == '/' and i + 1 < n and s[i + 1] == '*':
            j = s.find('*/', i + 2)
            i = n if j < 0 else j + 2
            continue
        out.append(c)
        i += 1
    return ''.join(out)


def loads(text):
    return json.loads(strip(text))


def load(path):
    with io.open(path, encoding='utf-8-sig', errors='replace') as f:
        return loads(f.read())


def try_load(path):
    """อ่านไม่ได้ก็ไม่ต้องพัง - คืน None แทน"""
    try:
        return load(path)
    except Exception:
        return None
