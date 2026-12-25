# -*- coding: utf-8 -*-
# อ่าน JSON ที่มีคอมเมนต์ // และ /* */ (แบบที่ Bedrock ยอมรับ)
import json

BS = chr(92)


def strip(s):
    out = []
    i = 0
    ins = False
    esc = False
    while i < len(s):
        c = s[i]
        if ins:
            out.append(c)
            if esc:
                esc = False
            elif c == BS:
                esc = True
            elif c == '"':
                ins = False
            i += 1
            continue
        if c == '"':
            ins = True
            out.append(c)
            i += 1
            continue
        if c == '/' and i + 1 < len(s) and s[i + 1] == '/':
            while i < len(s) and s[i] != '\n':
                i += 1
            continue
        if c == '/' and i + 1 < len(s) and s[i + 1] == '*':
            i += 2
            while i + 1 < len(s) and not (s[i] == '*' and s[i + 1] == '/'):
                i += 1
            i += 2
            continue
        out.append(c)
        i += 1
    return ''.join(out)


def load(path):
    return json.loads(strip(open(path, encoding='utf-8-sig').read()))
