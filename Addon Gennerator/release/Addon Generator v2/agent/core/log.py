# -*- coding: utf-8 -*-
"""ท่อข่าวกลาง — ทุกอย่างที่ AI ทำ ส่งมาที่นี่ที่เดียว แล้วกระจายไป 3 ที่

  1) หน้าต่าง cmd   พิมพ์สี ๆ ให้เห็นว่า AI กำลังคิด/พิมพ์/ตรวจอะไรอยู่
  2) หน้าเว็บ       ผ่าน Server-Sent Events (/api/events)
  3) ไฟล์ log.txt  ของโปรเจกต์นั้น ๆ (ย้อนดูทีหลังได้)
"""
from __future__ import annotations

import json
import os
import queue
import sys
import threading
import time
from pathlib import Path

if os.name == "nt":
    os.system("")  # เปิดโหมดสี ANSI ใน cmd ของ Windows
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

C = {
    "reset": "\033[0m", "dim": "\033[2m", "bold": "\033[1m",
    "red": "\033[91m", "green": "\033[92m", "yellow": "\033[93m",
    "blue": "\033[94m", "magenta": "\033[95m", "cyan": "\033[96m", "white": "\033[97m",
    "gray": "\033[90m",
}

# บทบาท -> (ป้ายชื่อ, สี)
ROLE_STYLE = {
    "planner": ("🧠 นักวางแผน", "cyan"),
    "reviewer": ("🔍 ผู้ตรวจ", "magenta"),
    "builder": ("🔨 ช่างสร้าง", "yellow"),
    "validator": ("✅ ตัวตรวจกฎ", "green"),
    "research": ("🌐 ค้นเว็บ", "blue"),
    "system": ("⚙ ระบบ", "gray"),
    "user": ("🙋 คุณ", "white"),
}

KIND_COLOR = {"error": "red", "warn": "yellow", "ok": "green", "step": "bold", "file": "gray"}

_lock = threading.Lock()
_subs: list[queue.Queue] = []
_history: list[dict] = []          # เก็บไว้ให้หน้าเว็บที่เพิ่งเปิดเห็นย้อนหลัง
_HISTORY_MAX = 800
_project_log: dict[str, Path] = {}
_token_line_open = False


def attach_project(slug: str, path: Path) -> None:
    _project_log[slug] = path


def subscribe() -> queue.Queue:
    q: queue.Queue = queue.Queue(maxsize=5000)
    with _lock:
        _subs.append(q)
        for ev in _history[-300:]:
            try:
                q.put_nowait(ev)
            except queue.Full:
                break
    return q


def unsubscribe(q: queue.Queue) -> None:
    with _lock:
        if q in _subs:
            _subs.remove(q)


def _broadcast(ev: dict) -> None:
    with _lock:
        if ev["kind"] != "token":
            _history.append(ev)
            if len(_history) > _HISTORY_MAX:
                del _history[: len(_history) - _HISTORY_MAX]
        dead = []
        for q in _subs:
            try:
                q.put_nowait(ev)
            except queue.Full:
                dead.append(q)
        for q in dead:
            _subs.remove(q)


def _console(ev: dict) -> None:
    global _token_line_open
    kind, role, text = ev["kind"], ev.get("role") or "system", ev.get("text", "")
    label, color = ROLE_STYLE.get(role, (role, "white"))
    try:
        if kind == "token":
            if not _token_line_open:
                sys.stdout.write(f"{C['gray']}   {label} พิมพ์: {C['reset']}{C['dim']}")
                _token_line_open = True
            sys.stdout.write(text)
            sys.stdout.flush()
            return
        if _token_line_open:
            sys.stdout.write(C["reset"] + "\n")
            _token_line_open = False
        ts = time.strftime("%H:%M:%S", time.localtime(ev["t"]))
        kc = C.get(KIND_COLOR.get(kind, ""), "")
        head = f"{C['gray']}{ts}{C['reset']} {C[color]}{label}{C['reset']}"
        proj = f" {C['gray']}[{ev['project']}]{C['reset']}" if ev.get("project") else ""
        body = text if kind != "step" else f"━━ {text} ━━"
        sys.stdout.write(f"{head}{proj} {kc}{body}{C['reset']}\n")
        sys.stdout.flush()
    except Exception:
        pass


def _file(ev: dict) -> None:
    slug = ev.get("project")
    if not slug or slug not in _project_log or ev["kind"] == "token":
        return
    try:
        ts = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(ev["t"]))
        label = ROLE_STYLE.get(ev.get("role") or "system", (ev.get("role"),))[0]
        with open(_project_log[slug], "a", encoding="utf-8") as f:
            f.write(f"{ts} [{ev['kind']}] {label}: {ev.get('text', '')}\n")
            if ev.get("detail"):
                f.write("    " + str(ev["detail"]).replace("\n", "\n    ") + "\n")
    except Exception:
        pass


def emit(kind: str, text: str = "", role: str = "system", project: str | None = None, **data) -> None:
    ev = {"t": time.time(), "kind": kind, "role": role, "text": text, "project": project}
    ev.update(data)
    _console(ev)
    _file(ev)
    _broadcast(ev)


class Logger:
    """ตัวช่วยผูกชื่อโปรเจกต์ไว้ จะได้ไม่ต้องส่งทุกครั้ง"""

    def __init__(self, project: str | None = None):
        self.project = project

    def step(self, text, role="system", **kw):
        emit("step", text, role, self.project, **kw)

    def info(self, text, role="system", **kw):
        emit("info", text, role, self.project, **kw)

    def ok(self, text, role="system", **kw):
        emit("ok", text, role, self.project, **kw)

    def warn(self, text, role="system", **kw):
        emit("warn", text, role, self.project, **kw)

    def error(self, text, role="system", **kw):
        emit("error", text, role, self.project, **kw)

    def say(self, role, text, **kw):
        """ข้อความพูดคุยของ AI (โชว์เป็นฟองแชทในหน้าเว็บ)"""
        emit("say", text, role, self.project, **kw)

    def token(self, role, text):
        emit("token", text, role, self.project)

    def stream(self, state: str, role: str, **kw):
        """AI เริ่ม/จบการพิมพ์หนึ่งครั้ง (หน้าเว็บ v2 เปิดแท็บ "AI กำลังเขียน" ตามดูสด ๆ)"""
        emit("stream", state, role, self.project, **kw)

    def file(self, text, **kw):
        emit("file", text, "builder", self.project, **kw)

    def status(self, state: str, **kw):
        emit("status", state, "system", self.project, **kw)


def sse_format(ev: dict) -> bytes:
    return ("data: " + json.dumps(ev, ensure_ascii=False) + "\n\n").encode("utf-8")
