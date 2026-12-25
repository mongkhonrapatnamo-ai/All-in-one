"""
javafix.py — แปลงโปรเจกต์ Blockbench แบบ Java / Free / Figura -> โปรเจกต์แบบ Bedrock ที่ลายไม่เพี้ยน
================================================================
ปัญหาที่ Bedrock ทำไม่ได้ (ถ้าแปลงตรง ๆ ลาย/สีจะเพี้ยน) -> วิธีแก้:
  [1] หมุน UV รายหน้า (face "rotation" 90/180/270)  Bedrock ไม่มี
      -> ตัดลายตรงนั้นมาหมุน/กลับด้านไว้ในรูปรวมเลย แล้วชี้หน้าไปที่ลายที่หมุนแล้ว (พิกเซลตรงเป๊ะ ไม่ย่อ/ไม่เบลอ)
  [2] หลายรูปในโมเดลเดียว (แต่ละรูปความละเอียดไม่เท่ากัน)  Bedrock ใส่ได้รูปเดียว
      -> รวมเป็นรูปเดียวแบบไม่ย่อรูปไหนเลย (หน่วย UV = 1 พิกเซลของรูปรวม) ขอบแต่ละรูปยืดสีออก กันสีข้าง ๆ ซึม
  [3] มุมหมุนหลายแกน: "ไม่ต้องแปลง" — ทดสอบใน Blockbench แล้ว (6 พ.ย. 2026, โมเดลหัวปกติ):
      ไฟล์เดียวกันเปิดเป็นแบบ Free กับแบบ Bedrock หน้าตาตรงกันเป๊ะ (ต่าง 2 จาก 114,840 พิกเซล)
      ส่วนถ้าแปลง XYZ -> ZYX ชิ้นที่หมุน 2-3 แกน (มวยผมหลังหัว) ผิดรูปทันที -> ห้ามแปลง (ตั้ง CONVERT_EULER = True เพื่อลองเท่านั้น)
  [4] ชิ้นที่ซ่อน (ปิดตา) ใน Blockbench: เลือกได้ว่าจะโชว์ไหม (reveal)

ใช้:  python javafix.py <ไฟล์.bbmodel> <โฟลเดอร์ปลายทาง> [ชื่อกลุ่มที่ให้ซ่อนต่อ ...]
      หรือ  javafix.to_bedrock(json) ในโปรแกรม (bbmodel.convert เรียกให้เองเมื่อเจอโมเดลแบบนี้)
"""
import base64
import copy
import json
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import bbmodel as BB  # noqa: E402
import imaging  # noqa: E402

np, cv2 = imaging.np, imaging.cv2
CONVERT_EULER = False        # ดูข้อ [3] หัวไฟล์: Blockbench ไม่ได้แยกลำดับหมุนตามแบบโปรเจกต์


def needs_fix(j, only=None):
    """โปรเจกต์นี้ต้องแปลงก่อนไหม (ไม่ใช่แบบ Bedrock และมีหน้าหมุน UV)
    only = uuid ของชิ้นที่ใส่ในเกมจริง (None = ทุกชิ้น) — หน้าหมุน UV ของชิ้นที่ซ่อนไว้ไม่นับ"""
    fmt = str((j.get("meta") or {}).get("model_format") or "free")
    if fmt.startswith("bedrock") or fmt == "modded_entity":
        return False
    return any(isinstance(f, dict) and f.get("rotation") and f.get("texture") is not None
               for e in j.get("elements") or [] if only is None or e.get("uuid") in only
               for f in (e.get("faces") or {}).values())


def _xyz_to_zyx(r):
    """มุม Blockbench (หมุนแบบ XYZ) -> มุม Blockbench แบบโปรเจกต์ Bedrock (ZYX) ที่ได้ท่าเดียวกัน"""
    if sum(1 for a in r if abs(a) > 1e-9) <= 1:
        return [float(a) for a in r]
    b = BB._to_bedrock_rot(r, "XYZ")            # ได้แบบไฟล์ Bedrock [-x, -y, z]
    return [round(-b[0], 5) + 0.0, round(-b[1], 5) + 0.0, round(b[2], 5) + 0.0]


def _num(v):
    try:
        return float(str(v).strip())
    except (TypeError, ValueError):
        return None


def _pack(patches, pad=1):
    """แผ่นลายที่หมุนแล้ว -> รูปเดียว  patches = [array]  คืน (รูป, [(x, y)])"""
    if not patches:
        return None, []
    width = max(256, max(p.shape[1] + pad * 2 for p in patches))
    order = sorted(range(len(patches)), key=lambda i: -patches[i].shape[0])
    pos, x, y, row_h = [None] * len(patches), 0, 0, 0
    for i in order:
        h, w = patches[i].shape[0] + pad * 2, patches[i].shape[1] + pad * 2
        if x + w > width:
            x, y, row_h = 0, y + row_h, 0
        pos[i] = (x + pad, y + pad)
        x += w
        row_h = max(row_h, h)
    out = np.zeros((y + row_h, width, 4), np.uint8)
    for i, p in enumerate(patches):
        px, py = pos[i]
        out[py - pad:py + p.shape[0] + pad, px - pad:px + p.shape[1] + pad] = cv2.copyMakeBorder(
            p, pad, pad, pad, pad, cv2.BORDER_REPLICATE)
    return out, pos


def _region(img, k, uv):
    """ลายของหน้า (หน่วย UV ของรูปนั้น) -> array ตามที่เห็นบนหน้า ก่อนหมุน (กลับด้านตามลำดับ uv แล้ว)"""
    u1, v1, u2, v2 = uv
    kx, ky = k
    w = max(1, int(round(abs(u2 - u1) * kx)))
    h = max(1, int(round(abs(v2 - v1) * ky)))
    xs = np.clip(((min(u1, u2) * kx) + (np.arange(w) + 0.5) * abs(u2 - u1) * kx / w).astype(int), 0, img.shape[1] - 1)
    ys = np.clip(((min(v1, v2) * ky) + (np.arange(h) + 0.5) * abs(v2 - v1) * ky / h).astype(int), 0, img.shape[0] - 1)
    d = img[ys][:, xs]
    if u1 > u2:
        d = d[:, ::-1]
    if v1 > v2:
        d = d[::-1, :]
    return d


def to_bedrock(j, reveal=None, keep_hidden=(), only=None):
    """คืน (json โปรเจกต์แบบ Bedrock, รายงาน [ข้อความ])
    reveal: None = ซ่อน/โชว์ตามเดิม / True = โชว์ทุกชิ้น ยกเว้นกลุ่มใน keep_hidden
    only: uuid ของชิ้นที่ใส่ในเกมจริง (None = ทุกชิ้น) — รูปของชิ้นที่เหลือไม่รวมเข้ารูปรวม (รูปเล็ก ไม่โดนย่อ)"""
    j = copy.deepcopy(j)
    rep = []
    texs = j.get("textures") or []
    res = j.get("resolution") or {}
    rw, rh = res.get("width") or 16, res.get("height") or 16
    groups = {g["uuid"]: g for g in (j.get("groups") or []) if isinstance(g, dict) and g.get("uuid")}
    elements = [e for e in j.get("elements") or [] if isinstance(e, dict)]
    live = [e for e in elements if only is None or e.get("uuid") in only]

    # ---------- รูปที่ใช้จริง
    used = sorted({f["texture"] for e in live for f in (e.get("faces") or {}).values()
                   if isinstance(f, dict) and isinstance(f.get("texture"), int)})
    imgs, kk = {}, {}
    for i in used:
        raw = BB._decode_texture(texs[i]) if i < len(texs) else None
        a = imaging.load(raw) if raw else None
        if a is None:
            rep.append(f"อ่านรูปที่ {i + 1} ไม่ได้ — หน้าที่ใช้รูปนี้จะหายไป")
            continue
        imgs[i] = a
        kk[i] = (a.shape[1] / (texs[i].get("uv_width") or rw), a.shape[0] / (texs[i].get("uv_height") or rh))

    # ---------- [1] หน้าที่หมุน UV -> ตัดลายมาหมุนไว้
    patches, patch_of, n_rot = [], {}, 0
    for e in live:
        for f in (e.get("faces") or {}).values():
            if not isinstance(f, dict) or f.get("texture") not in imgs or not f.get("rotation") or len(f.get("uv") or []) != 4:
                continue
            key = (f["texture"], tuple(round(x, 5) for x in f["uv"]), int(f["rotation"]) % 360)
            if key not in patch_of:
                d = _region(imgs[f["texture"]], kk[f["texture"]], f["uv"])
                patch_of[key] = len(patches)
                patches.append(np.ascontiguousarray(np.rot90(d, -(key[2] // 90))))   # หมุนตามเข็มนาฬิกาแบบ Blockbench
            n_rot += 1
    sheet, ppos = _pack(patches)
    # ตัดแต่ละรูปเหลือส่วนที่ใช้จริง (ลายที่หมุนตัดเก็บไว้ใน patches แล้ว) -> รูปรวมเล็ก ไม่ต้องย่อ
    cut, off = BB._crop_used(imgs, kk, live, skip_rotated=True)
    all_imgs = dict(cut)
    if sheet is not None:
        all_imgs["patches"] = sheet
    if not all_imgs:
        return j, ["ไม่มีรูปในโมเดล"]
    atlas, pos = BB._atlas(all_imgs) if len(all_imgs) > 1 else (next(iter(all_imgs.values())), {next(iter(all_imgs)): (0, 0)})
    aw, ah = atlas.shape[1], atlas.shape[0]
    if n_rot:
        rep.append(f"หน้าที่หมุน UV {n_rot} หน้า ({len(patches)} ลาย) -> หมุนลายไว้ในรูปแล้ว (Bedrock หมุน UV รายหน้าไม่ได้)")
    if len(imgs) > 1:
        rep.append(f"รูป {len(imgs)} รูป -> รวมเป็นรูปเดียว {aw}x{ah} px ไม่ย่อรูปไหนเลย (ลายคมเท่าเดิม)")

    # ---------- UV ใหม่ของทุกหน้า (หน่วย = พิกเซลของรูปรวม)
    for e in elements:
        e["box_uv"] = False
        e.pop("uv_offset", None)
        for f in (e.get("faces") or {}).values():
            if not isinstance(f, dict):
                continue
            t = f.get("texture")
            if t not in imgs:
                if t is not None:
                    f["texture"] = None
                continue
            if f.get("rotation") and len(f.get("uv") or []) == 4:
                key = (t, tuple(round(x, 5) for x in f["uv"]), int(f["rotation"]) % 360)
                if key not in patch_of:                      # ชิ้นที่ไม่ได้ใส่ในเกม -> ไม่มีลายหมุนไว้ ตัดรูปทิ้ง
                    f["texture"] = None
                    continue
                p = patches[patch_of[key]]
                x0, y0 = pos["patches"]
                px, py = ppos[patch_of[key]]
                f["uv"] = [x0 + px, y0 + py, x0 + px + p.shape[1], y0 + py + p.shape[0]]
                f.pop("rotation", None)
            else:
                x0, y0 = pos[t][0] - off[t][0], pos[t][1] - off[t][1]
                kx, ky = kk[t]
                u1, v1, u2, v2 = f.get("uv") or [0, 0, 0, 0]
                f["uv"] = [round(u1 * kx + x0, 5), round(v1 * ky + y0, 5), round(u2 * kx + x0, 5), round(v2 * ky + y0, 5)]
                f.pop("rotation", None)
            f["texture"] = 0

    # ---------- [3] มุมหมุน XYZ -> ZYX (ปิดไว้: Blockbench ใช้ลำดับเดียวกันทั้งสองแบบ ดูหัวไฟล์)
    if not CONVERT_EULER:
        return _finish(j, texs, used, atlas, reveal, keep_hidden, groups, elements, rep)
    n_multi = 0
    for e in elements:
        r = e.get("rotation")
        if r and sum(1 for a in r if abs(a) > 1e-9) > 1:
            e["rotation"] = _xyz_to_zyx(r)
            n_multi += 1
    rest = {}
    for g in groups.values():
        r = g.get("rotation") or [0, 0, 0]
        rest[g["uuid"]] = list(r)
        if sum(1 for a in r if abs(a) > 1e-9) > 1:
            g["rotation"] = _xyz_to_zyx(r)
            n_multi += 1
    n_kf = 0
    for a in j.get("animations") or []:
        for gid, an in (a.get("animators") or {}).items():
            base = rest.get(gid, [0, 0, 0])
            base_new = (groups.get(gid) or {}).get("rotation") or base
            for kf in an.get("keyframes") or []:
                if kf.get("channel") != "rotation":
                    continue
                for dp in kf.get("data_points") or []:
                    v = [_num(dp.get(c, 0)) for c in "xyz"]
                    if None in v:
                        continue                                     # สูตร molang: แปลงไม่ได้ ปล่อยไว้
                    tot = [b + x for b, x in zip(base, v)]
                    if sum(1 for x in tot if abs(x) > 1e-9) <= 1:
                        continue
                    new = [n - b for n, b in zip(_xyz_to_zyx(tot), base_new)]
                    for c, x in zip("xyz", new):
                        dp[c] = f"{round(x, 6) + 0.0:g}"
                    n_kf += 1
    if n_multi or n_kf:
        rep.append(f"หมุนหลายแกน {n_multi} ชิ้น/กลุ่ม + keyframe {n_kf} จุด -> แปลงลำดับหมุน XYZ เป็น ZYX")
    return _finish(j, texs, used, atlas, reveal, keep_hidden, groups, elements, rep)


def _finish(j, texs, used, atlas, reveal, keep_hidden, groups, elements, rep):
    aw, ah = atlas.shape[1], atlas.shape[0]
    # ---------- [4] ชิ้นที่ซ่อน
    if reveal:
        hidden_ids = set()

        def collect(nodes, hide):
            for n in nodes:
                if isinstance(n, str):
                    if hide:
                        hidden_ids.add(n)
                    continue
                g = groups.get(n.get("uuid"), n)
                h = hide or g.get("name") in keep_hidden
                if g.get("uuid") in groups:
                    groups[g["uuid"]]["visibility"] = not h
                collect(n.get("children", []), h)
        collect(j.get("outliner") or [], False)
        shown = 0
        for e in elements:
            want = e["uuid"] not in hidden_ids
            if e.get("visibility") is False and want:
                shown += 1
            e["visibility"] = want
        rep.append(f"โชว์ชิ้นที่ซ่อนไว้ใน Blockbench {shown} ชิ้น" + (f" (ยังซ่อน: {', '.join(keep_hidden)})" if keep_hidden else ""))

    # ---------- โปรเจกต์ Bedrock รูปเดียว
    png = imaging.png(atlas)
    j["meta"] = {**(j.get("meta") or {}), "model_format": "bedrock", "box_uv": False}
    j["resolution"] = {"width": aw, "height": ah}
    name = j.get("name") or "model"
    if not j.get("model_identifier"):
        j["model_identifier"] = re.sub(r"[^a-z0-9_]+", "_", name.lower()).strip("_") or "converted_model"
    t0 = copy.deepcopy(texs[used[0]]) if used else {}
    t0.update({"name": f"{name}_atlas.png", "width": aw, "height": ah, "uv_width": aw, "uv_height": ah,
               "source": "data:image/png;base64," + base64.b64encode(png).decode(), "path": "", "relative_path": "",
               "layers_enabled": False, "internal": True, "saved": False})
    t0.pop("layers", None)
    j["textures"] = [t0]
    # รูปต้นฉบับที่ใหญ่สุด (px) — ใช้ตัดสินว่าย่อรูปรวมได้แค่ไหนโดยไม่ทำให้ลายของรูปไหนเสีย
    j["_aw_atlas_src"] = max((max(texs[i].get("width") or 0, texs[i].get("height") or 0) for i in used
                              if i < len(texs)), default=0)
    return j, rep


def main():
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    keep = tuple(sys.argv[3:])
    j = json.loads(src.read_text("utf-8-sig"))
    nj, rep = to_bedrock(j, reveal=True, keep_hidden=keep)
    out.mkdir(parents=True, exist_ok=True)
    dst = out / f"{src.stem}_bedrock.bbmodel"
    dst.write_text(json.dumps(nj, ensure_ascii=False), "utf-8")
    for r in rep:
        print("-", r)
    print("->", dst)


if __name__ == "__main__":
    main()
