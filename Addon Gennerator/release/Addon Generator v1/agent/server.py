# -*- coding: utf-8 -*-
"""Addon Generator — เซิร์ฟเวอร์หน้าเว็บ (ไม่ต้องลงอะไรเพิ่ม ใช้ Python ล้วน)

    python agent\\server.py          แล้วเปิด http://127.0.0.1:1560
หน้าต่าง cmd ที่รันอยู่ = หน้าจอดูว่า AI กำลังคิด/พิมพ์/ตรวจอะไร แบบสด ๆ
"""
from __future__ import annotations

import json
import mimetypes
import os
import queue
import sys
import threading
import time
import traceback
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from core import assets, config, knowledge, log, research  # noqa: E402
from core import spec as specmod  # noqa: E402
from core.llm import Ollama  # noqa: E402
from core.pipeline import WORKER, Pipeline  # noqa: E402
from core.project import CATEGORIES, Project  # noqa: E402

CFG = config.load()
SYS = log.Logger(None)


_IDS_CACHE: dict = {}


def _project_ids_cached(slug: str) -> dict:
    """ชื่อที่แพ็กประกาศ (เก็บไว้ 20 วิ — AI เดาโค้ดเรียกถี่มาก ไม่ต้องสแกนแพ็กทุกครั้ง)"""
    from core import ide
    hit = _IDS_CACHE.get(slug)
    if hit and time.time() - hit[0] < 20:
        return hit[1]
    ids = ide.project_ids(Project.load(slug))
    _IDS_CACHE[slug] = (time.time(), ids)
    return ids


def run_tests_job(rounds: int):
    import subprocess
    cmd = [sys.executable, str(config.ROOT / "tests" / "run_tests.py"), "--rounds", str(rounds)]
    SYS.step(f"เริ่มชุดทดสอบ AI ({rounds} รอบ) — ดูผลสดในหน้าต่างนี้", role="system")
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                            errors="replace", cwd=str(config.ROOT))
    for line in proc.stdout:
        line = line.rstrip()
        if line:
            SYS.info(line, role="system")
    proc.wait()
    SYS.ok("ชุดทดสอบจบแล้ว — ดูรายงานที่ tests/report.md", role="system")


class Handler(BaseHTTPRequestHandler):
    server_version = "AddonGenerator/1.0"

    def log_message(self, fmt, *args):  # ไม่ต้องพิมพ์ทุก request ลง cmd (รก)
        pass

    # ------------------------------------------------------------ #
    def _json(self, obj, code=200):
        body = json.dumps(obj, ensure_ascii=False, default=lambda o: sorted(o) if isinstance(o, set) else str(o)).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _err(self, msg, code=400):
        self._json({"error": msg}, code)

    def _body(self) -> bytes:
        n = int(self.headers.get("Content-Length") or 0)
        return self.rfile.read(n) if n else b""

    def _jbody(self) -> dict:
        try:
            return json.loads(self._body().decode("utf-8") or "{}")
        except Exception:
            return {}

    MIME = {".js": "application/javascript", ".mjs": "application/javascript", ".css": "text/css", ".html": "text/html",
            ".json": "application/json", ".svg": "image/svg+xml", ".ttf": "font/ttf", ".woff": "font/woff", ".woff2": "font/woff2",
            ".png": "image/png", ".ogg": "audio/ogg", ".wav": "audio/wav", ".tga": "image/x-tga", ".jpg": "image/jpeg"}

    def _redirect(self, to: str):
        self.send_response(302)
        self.send_header("Location", to)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _static(self, rel: str, query: str = ""):
        # /  → หน้าแรกตามชุด (v2 ถ้ามี)  ·  /v1/ = หน้าเดิม  ·  /v2/ = IDE  ·  /vendor/ = Monaco (แคชได้)
        ed = CFG.get("edition", "both")
        if rel in ("", "/"):
            return self._redirect(config.home(CFG))
        if rel in ("/v1", "/v2"):
            return self._redirect(rel + "/")
        # ชุดแยกเวอร์ชัน: ไม่มีอีกเวอร์ชันให้ไป (ชุด v2 ยังใช้ฟอร์มของ v1 ที่ฝังในแท็บ ?embed=quick ได้)
        if (ed == "v1" and rel.startswith("/v2/")) or (ed == "v2" and rel == "/v1/" and "embed=" not in query):
            return self._redirect(config.home(CFG))
        rel = rel.lstrip("/")
        if rel.endswith("/"):
            rel += "index.html"
        f = (config.WEB / rel).resolve()
        if not str(f).startswith(str(config.WEB.resolve())) or not f.is_file():
            return self._err("ไม่พบหน้า", 404)
        data = f.read_bytes()
        if f.name == "index.html":           # บอกหน้าเว็บว่าเป็นชุดไหน (ชุดแยก = ซ่อนปุ่มสลับ v1/v2)
            data = data.replace(b"<html", f'<html data-edition="{ed}"'.encode(), 1)
        self.send_response(200)
        ctype = self.MIME.get(f.suffix.lower()) or mimetypes.guess_type(str(f))[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript", "application/json"):
            ctype += "; charset=utf-8"
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "max-age=86400" if rel.startswith("vendor/") else "no-store")
        self.end_headers()
        self.wfile.write(data)

    MOCK_DIR = config.AGENT / "validators" / "mock"

    def _mock(self, rel: str):
        """สนามทดลอง: ตัวจำลอง @minecraft/server (ไฟล์ .mjs ชุดเดียวกับที่ตัวตรวจแพ็กใช้) + ความรู้ที่มันต้องอ่าน"""
        if rel in ("knowledge/vanilla.json", "knowledge/commands.json"):
            f = config.KNOWLEDGE / rel.split("/", 1)[1]
            return self._raw(f.read_bytes() if f.is_file() else b"{}", f.name)
        if "/" in rel or not rel.endswith(".mjs") or not (self.MOCK_DIR / rel).is_file() or rel in ("run.mjs", "loader.mjs"):
            return self._err("ไม่พบไฟล์", 404)
        return self._raw((self.MOCK_DIR / rel).read_bytes(), rel)

    def _raw(self, data: bytes, name: str, cache: bool = False):
        ctype = self.MIME.get(Path(name).suffix.lower()) or mimetypes.guess_type(name)[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript", "application/json"):
            ctype += "; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "max-age=3600" if cache else "no-store")
        self.end_headers()
        self.wfile.write(data)

    # ------------------------------------------------------------ #
    def do_GET(self):
        try:
            u = urllib.parse.urlparse(self.path)
            parts = [urllib.parse.unquote(x) for x in u.path.strip("/").split("/") if x]
            if parts[:1] == ["mock"] and len(parts) >= 2:
                return self._mock("/".join(parts[1:]))
            if not parts or parts[0] not in ("api",):
                return self._static(u.path, u.query)
            if parts[1:] == ["events"]:
                return self._sse()
            if parts[1:] == ["status"]:
                llm = Ollama(CFG)
                models, running = [], []
                try:
                    models = [m["name"] for m in llm.models()]
                    running = [{"name": m["name"], "vram": m.get("size_vram", 0), "size": m.get("size", 0)} for m in llm.running()]
                except Exception:
                    pass
                v = knowledge.vanilla()
                return self._json({"ollama": bool(models), "models": models, "running": running, "config": CFG,
                                   "busy": WORKER.current, "categories": CATEGORIES, "roles": assets.ROLES,
                                   "knowledge": {"game": v.get("game_version"), "sounds": len(v.get("sounds", [])),
                                                 "particles": len(v.get("particles", [])), "packs": len(knowledge.index().get("packs", [])),
                                                 "notes": len(list((config.KNOWLEDGE / "notes").glob("*.md"))) if (config.KNOWLEDGE / "notes").is_dir() else 0}})
            if parts[1:] == ["projects"]:
                return self._json(Project.list_all())
            if parts[1:] == ["presets"]:
                from core import quick
                d = dict(quick.presets())
                d["sounds"] = knowledge.popular_vanilla_sounds(80)
                d["particles"] = knowledge.popular_vanilla_particles(60)
                d["triggers"] = specmod.TRIGGERS
                d["event_when"] = specmod.EVENT_WHEN
                d["charge_anims"] = specmod.CHARGE_ANIMS
                return self._json(d)
            if parts[1:] == ["catalog"]:
                # รายชื่อของที่มีจริงในเกม ให้ตัวต่อพลังเลือก (โหลดครั้งเดียวตอนเปิดหน้าเว็บ)
                v = knowledge.vanilla()
                return self._json({
                    "actions": knowledge.actions(),
                    "sounds": sorted(knowledge.vanilla_sounds()), "particles": sorted(knowledge.vanilla_particles()),
                    "entities": sorted(v.get("entities", set())), "blocks": sorted(knowledge.vanilla_blocks()),
                    "items": sorted(v.get("items", set())), "fogs": sorted(v.get("fogs", set())),
                    "animations": sorted(v.get("animations", set())),
                    "popular_sounds": knowledge.popular_vanilla_sounds(80),
                    "popular_particles": knowledge.popular_vanilla_particles(60)})
            if parts[1:] == ["library"]:
                from core import library
                return self._json({"mine": library.load()})
            if parts[1:2] == ["ide"]:
                from core import assist, ide
                q = dict(urllib.parse.parse_qsl(u.query))
                if parts[2:] == ["schema"]:
                    return self._json(ide.doc_schema(q.get("kind", ""), q.get("fv", "1.21.120")))
                if parts[2:] == ["typings"]:
                    return self._json(ide.typings())
                if parts[2:] == ["vanilla"]:
                    return self._json(ide.vanilla_ids())
                if parts[2:] == ["assist"]:
                    return self._json(assist.status(CFG))
                if parts[2:] == ["mojang"]:
                    d = ide.mojang_dir()
                    return self._json({"path": str(d) if d else None})
            if parts[1:] == ["library", "export"]:
                from core import library
                data = json.dumps(library.load(), ensure_ascii=False, indent=1).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Disposition", "attachment; filename=moonveil_powers.json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return
            if len(parts) >= 3 and parts[1] == "projects":
                p = Project.load(parts[2])
                if len(parts) >= 4 and parts[3] in ("tree", "fs", "ids", "search"):
                    from core import ide
                    q = dict(urllib.parse.parse_qsl(u.query))
                    if parts[3] == "tree":
                        return self._json({"files": ide.listing(p), "mode": p.data.get("mode", "spec"),
                                           "pack_name": ide.pack_name(p), "has_spec": bool(p.data.get("spec"))})
                    if parts[3] == "fs":
                        rel = "/".join(parts[4:])
                        # import "./skills" (ไม่มี .js) — Bedrock ยอม เบราว์เซอร์ไม่ยอม → สนามทดลองขอไฟล์ไหนไม่มี ลองเติม .js ให้
                        if rel.startswith("BP/scripts/") and not Path(rel).suffix and not ide.resolve(p, rel).is_file():
                            rel += ".js"
                        return self._raw(ide.read(p, rel), rel)
                    if parts[3] == "ids":
                        return self._json(ide.project_ids(p))
                    return self._json(ide.search(p, q.get("q", ""), q.get("regex") == "1", q.get("case") == "1", q.get("word") == "1"))
                if len(parts) == 3:
                    from builders.pack import custom_ids
                    d = p.public()
                    d["summary"] = specmod.summary_th(p.data["spec"]) if p.data.get("spec") else ""
                    d["custom"] = custom_ids(p.files(), (p.data.get("spec") or {}).get("namespace") or CFG["namespace"])
                    return self._json(d)
                if parts[3] == "download":
                    f = p.mcaddon()
                    if not f:
                        return self._err("ยังไม่มีไฟล์ .mcaddon", 404)
                    data = f.read_bytes()
                    self.send_response(200)
                    self.send_header("Content-Type", "application/octet-stream")
                    self.send_header("Content-Disposition", f"attachment; filename*=UTF-8''{urllib.parse.quote(f.name)}")
                    self.send_header("Content-Length", str(len(data)))
                    self.end_headers()
                    self.wfile.write(data)
                    return
                if parts[3] == "file" and len(parts) > 4:
                    rel = "/".join(parts[4:])
                    f = (p.build_dir / rel).resolve()
                    if not str(f).startswith(str(p.build_dir.resolve())) or not f.is_file():
                        return self._err("ไม่พบไฟล์", 404)
                    if f.suffix.lower() in (".png", ".jpg"):
                        data = f.read_bytes()
                        self.send_response(200)
                        self.send_header("Content-Type", "image/png")
                        self.send_header("Content-Length", str(len(data)))
                        self.end_headers()
                        self.wfile.write(data)
                        return
                    return self._json({"path": rel, "text": f.read_text(encoding="utf-8", errors="replace")[:200000]})
                if parts[3] == "input" and len(parts) > 4:
                    f = (p.input_dir / parts[4]).resolve()
                    if f.parent != p.input_dir.resolve() or not f.is_file():
                        return self._err("ไม่พบไฟล์", 404)
                    data = f.read_bytes()
                    self.send_response(200)
                    self.send_header("Content-Type", mimetypes.guess_type(str(f))[0] or "application/octet-stream")
                    self.send_header("Content-Length", str(len(data)))
                    self.end_headers()
                    self.wfile.write(data)
                    return
                if parts[3] == "contentlog":
                    from core import contentlog
                    spec = p.data.get("spec") or {}
                    ns = spec.get("namespace", CFG["namespace"])
                    kws = [spec.get("pack_name", ""), p.slug] + [f"{ns}:{i['id']}" for i in spec.get("items", [])] + \
                          [f"{ns}_{i['id']}" for i in spec.get("items", [])]
                    return self._json(contentlog.read(kws))
                if parts[3] == "log":
                    lf = p.dir / "log.txt"
                    return self._json({"text": lf.read_text(encoding="utf-8", errors="replace")[-60000:] if lf.is_file() else ""})
            if parts[1:] == ["tests"]:
                rep = config.ROOT / "tests" / "report.json"
                return self._json(json.loads(rep.read_text(encoding="utf-8")) if rep.is_file() else {})
            if parts[1:] == ["notes"]:
                nd = config.KNOWLEDGE / "notes"
                return self._json([{"name": f.stem, "text": f.read_text(encoding="utf-8")} for f in sorted(nd.glob("*.md"))] if nd.is_dir() else [])
            return self._err("ไม่รู้จักคำสั่ง", 404)
        except FileNotFoundError as e:
            self._err(f"ไม่พบ {e}" if str(e) else "ไม่พบโปรเจกต์", 404)
        except Exception as e:
            from core.ide import IdeError
            if isinstance(e, IdeError):
                return self._err(str(e))
            if isinstance(e, GONE):
                return
            traceback.print_exc()
            self._err(str(e), 500)

    def do_PUT(self):
        """บันทึกไฟล์จากตัวแก้โค้ด: PUT /api/projects/<slug>/fs/<path>  (body = เนื้อไฟล์ดิบ)"""
        try:
            parts = [urllib.parse.unquote(x) for x in urllib.parse.urlparse(self.path).path.strip("/").split("/") if x]
            if len(parts) >= 5 and parts[:2] == ["api", "projects"] and parts[3] == "fs":
                from core import ide
                p = Project.load(parts[2])
                if WORKER.current and WORKER.current.get("slug") == p.slug:
                    return self._err("AI กำลังทำโปรเจกต์นี้อยู่ — รอให้เสร็จก่อนค่อยบันทึก")
                q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)   # ?conflict=rename = โยนไฟล์เข้า (ไม่ทับของเดิม)
                return self._json(ide.write(p, "/".join(parts[4:]), self._body(),
                                            conflict=(q.get("conflict") or ["replace"])[0], hint=(q.get("hint") or [""])[0]))
            self._err("ไม่รู้จักคำสั่ง", 404)
        except FileNotFoundError:
            self._err("ไม่พบโปรเจกต์", 404)
        except Exception as e:
            from core.ide import IdeError
            self._err(str(e), 400 if isinstance(e, IdeError) else 500)

    def _stream_text(self, gen):
        """ส่งข้อความทีละท่อน (แชท AI) — จบที่ปิดการเชื่อมต่อ"""
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()
        try:
            for piece in gen:
                self.wfile.write(piece.encode("utf-8"))
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass
        self.close_connection = True

    def do_DELETE(self):
        try:
            parts = [urllib.parse.unquote(x) for x in urllib.parse.urlparse(self.path).path.strip("/").split("/") if x]
            if len(parts) == 3 and parts[1] == "library":
                from core import library
                library.remove(parts[2])
                return self._json({"mine": library.load()})
            if len(parts) >= 3 and parts[1] == "projects":
                p = Project.load(parts[2])
                if len(parts) == 3:
                    if WORKER.current and WORKER.current.get("slug") == p.slug:
                        return self._err("โปรเจกต์นี้กำลังทำงานอยู่")
                    p.delete()
                    return self._json({"ok": True})
                if parts[3] == "files" and len(parts) > 4:
                    p.remove_file(parts[4])
                    return self._json(p.public())
            self._err("ไม่รู้จักคำสั่ง", 404)
        except Exception as e:
            self._err(str(e), 500)

    def do_POST(self):
        try:
            parts = [urllib.parse.unquote(x) for x in urllib.parse.urlparse(self.path).path.strip("/").split("/") if x]
            if parts[:1] != ["api"]:
                return self._err("ไม่รู้จักคำสั่ง", 404)
            if parts[1:] == ["projects"]:
                b = self._jbody()
                p = Project.create(b.get("name") or "โปรเจกต์ใหม่", b.get("category") or "misc")
                SYS.info(f"สร้างโปรเจกต์ใหม่: {p.data['name']} ({p.slug})")
                return self._json(p.public())
            if parts[1:] == ["stop"]:
                WORKER.stop()
                SYS.warn("สั่งหยุด AI แล้ว (จะหยุดหลังจบประโยคที่กำลังพิมพ์)")
                return self._json({"ok": True})
            if parts[1:] == ["config"]:
                b = self._jbody()
                global CFG
                CFG = config.save(b)
                SYS.info(f"บันทึกค่าตั้ง: นักวางแผน={CFG['planner']} ผู้ตรวจ={CFG['reviewer']}")
                return self._json(CFG)
            if parts[1:] == ["research"]:
                topic = (self._jbody().get("topic") or "").strip()
                if not topic:
                    return self._err("ใส่หัวข้อก่อน")
                llm = Ollama(CFG)
                WORKER.llm = llm
                ok = WORKER.start("research", None, lambda: research.research(topic, llm, CFG, SYS, CFG.get("allow_web", True)))
                return self._json({"ok": ok}) if ok else self._err("AI ยังทำงานอื่นอยู่")
            if parts[1:] == ["ai", "complete"]:
                from core import assist, ide
                b = self._jbody()
                ids = None
                if b.get("slug"):          # ชื่อที่แพ็กนี้ประกาศเอง (เสียง/พาร์ติเคิล/มอน) → ตัวตรวจคำแนะนำยอมรับ
                    try:
                        ids = _project_ids_cached(b["slug"])
                    except Exception:
                        ids = None
                t0 = time.time()
                try:
                    items = assist.complete(CFG, b.get("prefix", ""), b.get("suffix", ""), b.get("lang", ""), b.get("path", ""),
                                            neighbors=b.get("neighbors"), count=int(b.get("count") or 1), ids=ids)
                except Exception as e:
                    return self._json({"items": [], "error": str(e)})
                return self._json({"items": items, "ms": int((time.time() - t0) * 1000)})
            if parts[1:] == ["ai", "edit"]:
                from core import assist
                b = self._jbody()
                return self._stream_text(assist.edit_stream(CFG, b.get("instruction", ""), b.get("path", ""), b.get("lang", ""),
                                                            b.get("selection", ""), b.get("before", ""), b.get("after", ""), b.get("model")))
            if parts[1:] == ["ai", "pull"]:
                # ดาวน์โหลดโมเดลเข้า Ollama (ผู้ใช้กดเองในตั้งค่า) — ส่งความคืบหน้าทีละบรรทัด
                from core import assist
                return self._stream_text(assist.pull_stream(CFG, str(self._jbody().get("model") or "")))
            if parts[1:] == ["ai", "chat"]:
                from core import assist
                b = self._jbody()
                return self._stream_text(assist.chat_stream(CFG, b.get("messages") or [], b.get("context") or {}))
            if parts[1:] == ["projects", "import-folder"]:
                # เปิดแอดออนจากโฟลเดอร์ในเครื่อง (ก๊อปมาไว้ในโปรเจกต์ ต้นฉบับไม่ถูกแตะ)
                from core import ide
                b = self._jbody()
                src = Path(str(b.get("path") or "").strip().strip('"'))
                p = Project.create(b.get("name") or src.name or "แอดออน", "misc")
                try:
                    info = ide.import_folder(p, src)
                except Exception:
                    p.delete()
                    raise
                ide.finish_import(p, info)
                SYS.info(f"นำเข้าแอดออนจาก {src} → โปรเจกต์ {p.slug} (ก๊อปมา ต้นฉบับไม่แก้)")
                return self._json({"slug": p.slug, **info})
            if parts[1:] == ["library"]:
                from core import library
                try:
                    entry = library.add(self._jbody())
                except ValueError as e:
                    return self._err(str(e))
                return self._json({"ok": True, "entry": entry, "mine": library.load()})
            if parts[1:] == ["library", "import"]:
                from core import library
                n = library.import_many(self._jbody())
                return self._json({"ok": True, "count": n, "mine": library.load()})
            if parts[1:] == ["tests"]:
                rounds = int(self._jbody().get("rounds") or 1)
                ok = WORKER.start("tests", None, lambda: run_tests_job(rounds))
                return self._json({"ok": ok}) if ok else self._err("AI ยังทำงานอื่นอยู่")
            if len(parts) >= 4 and parts[1] == "projects":
                p = Project.load(parts[2])
                act = parts[3]
                if act == "fsop":
                    from core import ide
                    b = self._jbody()
                    res = ide.op(p, b.get("op", ""), b.get("path", ""), b.get("to"))
                    return self._json({"ok": True, **(res or {})})
                if act == "import-pack":
                    from core import ide
                    info = ide.import_zip(p, self._body())
                    ide.finish_import(p, info)
                    log.Logger(p.slug).info(f"นำเข้าแอดออน {urllib.parse.unquote(self.headers.get('X-Filename') or '')}: {info['packs']}")
                    return self._json(info)
                if act == "scaffold":
                    from core import ide
                    ide.scaffold(p, CFG)
                    return self._json({"ok": True})
                if act == "link-script":
                    from core import ide
                    return self._json({"ok": True, "changed": ide.link_script(p, CFG, self._jbody().get("path", ""))})
                if act == "manifest":
                    from core import ide
                    b = self._jbody()
                    packs = [t for t in (b.get("packs") or ["BP", "RP"]) if t in ("BP", "RP")]
                    made = ide.ensure_manifests(p, CFG, packs=packs, force=bool(b.get("force")))
                    if made:
                        log.Logger(p.slug).ok("สร้าง manifest: " + ", ".join(made), role="builder")
                    return self._json({"ok": True, "made": made})
                if act == "livesync":
                    from core import ide
                    out = ide.live_sync(p)
                    log.Logger(p.slug).ok("ซิงก์เข้าเกมแล้ว: " + " · ".join(out.values()) + " — ในเกมพิมพ์ /reload (สคริปต์) หรือออกเข้าโลกใหม่ (RP)")
                    return self._json({"ok": True, "paths": out})
                if act == "check":
                    # v2 ปุ่ม "สร้าง + ทดสอบ": มีสเปก → สร้างจากสเปก (ไฟล์ที่แก้เองไม่ถูกทับ) · ไม่มีสเปก → ตรวจ + zip ตามที่เป็น
                    if WORKER.current and WORKER.current.get("slug") == p.slug:
                        return self._err("AI กำลังทำโปรเจกต์นี้อยู่ รอให้เสร็จก่อน")
                    pipe = Pipeline(p, CFG)
                    spec = p.data.get("spec") or {}
                    # สเปกยังไม่มีไอเทมเลย (เพิ่งเปิดแบบฟอร์ม) = ยังสร้างจากสเปกไม่ได้ → ตรวจ + zip ตามที่เป็น (เติม manifest ที่ขาดให้)
                    from_spec = p.data.get("mode") != "code" and (spec.get("items") or spec.get("wardrobe"))
                    res = pipe.run("", skip_ai=True) if from_spec else pipe.check_only()
                    p.reload()
                    return self._json({"ok": bool(res.get("ok")), "error": res.get("error", ""), "issues": p.data.get("issues"),
                                       "playtest": p.data.get("playtest"), "status": p.data.get("status"), "mcaddon": bool(p.mcaddon())})
                if act == "upload":
                    name = urllib.parse.unquote(self.headers.get("X-Filename") or "file.bin")
                    # โยนไฟล์ชื่อซ้ำ = ไม่ทับของเดิม (ตั้งชื่อใหม่) · X-Path = path ในโฟลเดอร์ที่ลากมา (เอาชื่อโฟลเดอร์ไปตั้งชื่อใหม่)
                    src = urllib.parse.unquote(self.headers.get("X-Path") or "").replace("\\", "/")
                    entry = p.add_file(name, self._body(), conflict=self.headers.get("X-Conflict") or "rename",
                                       hint=src.rsplit("/", 2)[-2] if "/" in src else "")
                    lg = log.Logger(p.slug)
                    if entry.get("skipped"):
                        lg.info(f"ข้าม {name} — " + ("มีไฟล์เนื้อเดียวกันอยู่แล้ว" if entry["skipped"] == "same" else "มีชื่อนี้อยู่แล้ว"))
                    else:
                        lg.info((f"ชื่อซ้ำ {entry['renamed_from']} → ตั้งเป็น {entry['name']} (ไม่ทับของเดิม) · " if entry.get("renamed_from") else "")
                                + f"รับไฟล์ {entry['name']} → เดาว่าเป็น {assets.ROLES.get(entry['role'], entry['role'])} ({entry['summary']})")
                    return self._json({**p.public(), "entry": entry})
                if act == "file":
                    b = self._jbody()
                    p.set_file(b.get("name"), b.get("role"), b.get("note"))
                    return self._json(p.public())
                if act == "meta":
                    b = self._jbody()
                    if "name" in b:
                        p.data["name"] = str(b["name"])[:60]
                    if "category" in b and b["category"] in CATEGORIES:
                        p.data["category"] = b["category"]
                    if "request" in b:
                        p.data["request"] = str(b["request"])[:4000]
                    p.save()
                    return self._json(p.public())
                if act == "autodraft":
                    # โยนไฟล์แล้วจับคู่เป็นไอเทมให้เอง (ไม่ใช้ AI)
                    from core import quick
                    q = quick.auto_draft(p.files(), p.data["name"], p.data.get("category", "misc"))
                    q["_auto"] = True
                    p.data["quick"] = q
                    p.save()
                    log.Logger(p.slug).info(f"จัดไฟล์อัตโนมัติ: ได้ {len(q['items'])} ไอเทม"
                                            + (f" + ตู้เสื้อผ้า {sum(len(c['options']) for c in q['wardrobe']['categories'])} แบบ" if q.get("wardrobe") else ""))
                    return self._json(q)
                if act == "quick":
                    # แบบฟอร์มสร้างเร็ว → สเปก → (สร้างเลย) ไม่ใช้ AI
                    from core import quick
                    from builders.pack import custom_ids
                    b = self._jbody()
                    q = b.get("quick") or {}
                    p.data["quick"] = q
                    ref: dict = {}
                    try:
                        raw = quick.compile_quick(q, CFG["namespace"], ref)
                    except Exception as e:
                        p.save()
                        return self._json({"ok": False, "errors": [str(e)]})
                    spec, fixes = specmod.normalize(raw, CFG)
                    errs = specmod.validate(spec, p.files(), custom_ids(p.files(), spec["namespace"]))
                    p.data["spec"] = spec
                    ref["ns"] = spec["namespace"]
                    p.data["quick_map"] = ref           # ลำดับในแบบฟอร์ม → id (หน้าเว็บเอาไปจับคู่ผลทดลองกับแถว)
                    p.save()
                    built = None
                    if b.get("build") and not errs:
                        # สร้างทันทีในคำขอนี้เลย (ไม่ถึง 1-2 วิ) ไม่ต้องต่อคิวรอ AI
                        if WORKER.current and WORKER.current.get("slug") == p.slug:
                            return self._err("AI กำลังทำโปรเจกต์นี้อยู่ รอให้เสร็จก่อน หรือกดหยุด")
                        res = Pipeline(p, CFG).run("", skip_ai=True)
                        p.reload()
                        built = {"ok": bool(res.get("ok")), "error": res.get("error", "")}
                    return self._json({"ok": not errs, "errors": errs, "fixes": fixes, "built": built,
                                       "summary": specmod.summary_th(spec), "map": ref,
                                       "playtest": p.data.get("playtest") if built else None})
                if act == "spec":
                    b = self._jbody()
                    spec, fixes = specmod.normalize(b.get("spec") or {}, CFG)
                    from builders.pack import custom_ids
                    errs = specmod.validate(spec, p.files(), custom_ids(p.files(), spec["namespace"]))
                    p.data["spec"] = spec
                    p.save()
                    return self._json({"ok": not errs, "errors": errs, "fixes": fixes, "summary": specmod.summary_th(spec)})
                if act in ("generate", "chat", "rebuild"):
                    text = (self._jbody().get("text") or "").strip()
                    if act != "rebuild" and not text:
                        return self._err("พิมพ์ก่อนว่าอยากได้อะไร")
                    llm = Ollama(CFG)
                    WORKER.llm = llm
                    pipe = Pipeline(p, CFG, llm)
                    fn = (lambda: pipe.run(text)) if act == "generate" else \
                         (lambda: pipe.run(text, edit=True)) if act == "chat" else (lambda: pipe.run("", skip_ai=True))
                    if act == "chat" and not p.data.get("spec"):
                        fn = lambda: pipe.run(text)  # noqa: E731  ยังไม่มีสเปก → สร้างใหม่เลย
                    ok = WORKER.start(act, p.slug, fn)
                    return self._json({"ok": ok}) if ok else self._err("AI กำลังทำงานอื่นอยู่ รอให้เสร็จก่อน หรือกดหยุด")
                if act == "open":
                    os.startfile(str(p.dir))
                    return self._json({"ok": True})
                if act == "install":
                    f = p.mcaddon()
                    if not f:
                        return self._err("ยังไม่มีไฟล์ .mcaddon")
                    os.startfile(str(f))
                    log.Logger(p.slug).info(f"ส่ง {f.name} ให้ Minecraft นำเข้าแล้ว")
                    return self._json({"ok": True})
            self._err("ไม่รู้จักคำสั่ง", 404)
        except FileNotFoundError:
            self._err("ไม่พบโปรเจกต์", 404)
        except Exception as e:
            if isinstance(e, GONE):
                return
            traceback.print_exc()
            self._err(str(e), 500)

    # ------------------------------------------------------------ #
    def _sse(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "keep-alive")
        self.end_headers()
        q = log.subscribe()
        try:
            while True:
                try:
                    ev = q.get(timeout=15)
                    self.wfile.write(log.sse_format(ev))
                except queue.Empty:
                    self.wfile.write(b": ping\n\n")
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
            pass
        finally:
            log.unsubscribe(q)


def banner():
    c = log.C
    print(f"""{c['magenta']}{c['bold']}
   ╔══════════════════════════════════════════════════╗
   ║        🐰  Addon Generator  —  Moonveil Bunny     ║
   ║   AI สองตัวช่วยกันสร้างแอดออน Minecraft Bedrock    ║
   ╚══════════════════════════════════════════════════╝{c['reset']}""")


GONE = (ConnectionAbortedError, ConnectionResetError, BrokenPipeError)   # หน้าเว็บตัดการเชื่อมต่อเอง


class Server(ThreadingHTTPServer):
    daemon_threads = True
    # Windows: SO_REUSEADDR ทำให้เปิดซ้ำพอร์ตเดิมได้เงียบ ๆ แต่คำขอยังไปตัวเก่า (โค้ดเก่า) → ปิดไว้ ให้ฟ้องแทน
    allow_reuse_address = os.name != "nt"

    def handle_error(self, request, client_address):
        # หน้าเว็บยกเลิกคำขอเอง (Copilot ตัดคำขอเก่าตอนพิมพ์ต่อ / รีเฟรชหน้า / ปิดแท็บ) = ปกติ ไม่ต้องพ่น traceback
        if isinstance(sys.exc_info()[1], GONE):
            return
        super().handle_error(request, client_address)


def main():
    banner()
    llm = Ollama(CFG)
    if llm.alive():
        names = [m["name"] for m in llm.models()]
        SYS.ok(f"เจอ Ollama แล้ว — โมเดล: {', '.join(names)}")
        for role, key in (("นักวางแผน", "planner"), ("ผู้ตรวจ", "reviewer")):
            if CFG[key] not in names:
                SYS.warn(f"{role} ตั้งไว้เป็น {CFG[key]} แต่ไม่มีในเครื่อง — เลือกใหม่ในหน้าเว็บ (⚙)")
    else:
        SYS.warn("ยังไม่เจอ Ollama ที่ 127.0.0.1:11434 — เปิดโปรแกรม Ollama ก่อน (หน้าเว็บใช้ได้ แต่ AI จะยังไม่ทำงาน)")
    v = knowledge.vanilla()
    SYS.info(f"ความรู้: เกม {v.get('game_version')} · เสียง {len(v.get('sounds', []))} · พาร์ติเคิล {len(v.get('particles', []))} "
             f"· แอดออนตัวอย่าง {len(knowledge.index().get('packs', []))} แพ็ก")
    port = int(next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--port=")), CFG["port"]))
    url = f"http://127.0.0.1:{port}"
    try:
        srv = Server(("127.0.0.1", port), Handler)
    except OSError:
        SYS.error(f"พอร์ต {port} มีโปรแกรมนี้เปิดอยู่แล้ว (หน้าต่างเก่ายังไม่ปิด) — ปิดหน้าต่างเก่าก่อนแล้วเปิดใหม่ ไม่งั้นจะได้โค้ดเก่า")
        sys.exit(1)
    page = url + ("/v1/" if "--v1" in sys.argv else config.home(CFG))
    both = CFG.get("edition", "both") == "both"
    SYS.ok(f"เปิดหน้าเว็บที่ {page}" + (f"  (v2 = Addon Studio · v1 = {url}/v1/)" if both else "") + "  — ปิดหน้าต่างนี้ = ปิดโปรแกรม")
    if "--no-browser" not in sys.argv:
        threading.Timer(1.0, lambda: webbrowser.open(page)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
