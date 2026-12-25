# -*- coding: utf-8 -*-
"""คุยกับ Ollama

บทเรียนจากการวัดจริง (bench/bench2_result.txt)
  - ทั้ง qwen3.6 และ ornith เป็นโมเดล "คิดก่อนตอบ" ถ้าเปิด think แล้วบังคับ format
    จะตอบว่างเปล่า → งานที่ต้องได้ JSON ใช้ think=False + format=schema เสมอ
  - ปิด think แล้วเร็วมาก: qwen ~49 tok/s, ornith ~37 tok/s, อ่าน prompt ~250-900 tok/s
  - แต่ทั้งคู่ "แต่งชื่อคอมโพเนนต์ Bedrock เอง" (เช่น minecraft:off_hand_equipped ที่ไม่มีจริง)
    → ห้ามให้ AI เขียนไฟล์ Bedrock ตรง ๆ ให้ออกแค่สเปก แล้วโค้ดของเราเป็นคนเขียนไฟล์
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request

from . import jsonc
from .config import load as load_config


class LLMError(RuntimeError):
    pass


def _looping(tail: str) -> bool:
    """ท่อนท้าย 160 ตัวอักษร โผล่ซ้ำเป๊ะ ≥5 ครั้งใน 3000 ตัวหลัง = วนแล้ว
    (สเปกปกติที่มีขั้นตอนคล้ายกันหลายอัน ไม่ซ้ำเป๊ะยาวขนาดนี้)"""
    if len(tail) < 2000:
        return False
    probe = tail[-160:]
    return len(probe.strip()) > 40 and tail.count(probe) >= 5


class Ollama:
    def __init__(self, cfg: dict | None = None):
        self.cfg = cfg or load_config()
        self.host = self.cfg["ollama"].rstrip("/")
        self.stop_flag = False

    # ------------------------------------------------------------------ #
    def _req(self, path, payload=None, timeout=15):
        data = json.dumps(payload).encode() if payload is not None else None
        req = urllib.request.Request(self.host + path, data=data,
                                     headers={"Content-Type": "application/json"} if data else {})
        return urllib.request.urlopen(req, timeout=timeout)

    def models(self) -> list[dict]:
        with self._req("/api/tags") as r:
            return json.loads(r.read().decode()).get("models", [])

    def running(self) -> list[dict]:
        with self._req("/api/ps") as r:
            return json.loads(r.read().decode()).get("models", [])

    def alive(self) -> bool:
        try:
            self.models()
            return True
        except Exception:
            return False

    # ------------------------------------------------------------------ #
    def chat(self, model: str, messages: list[dict], *, schema: dict | None = None,
             think: bool = False, log=None, role: str = "planner", temperature: float = 0.3,
             num_predict: int = 4096, show_tokens: bool = True) -> str:
        """ส่งแชท แล้วสตรีมตัวอักษรที่ AI พิมพ์ไปให้ log ดูสด ๆ ด้วย"""
        body = {
            "model": model,
            "messages": messages,
            "stream": True,
            "think": think,
            "keep_alive": self.cfg.get("keep_alive", "15m"),
            "options": {
                "temperature": temperature,
                "num_ctx": int(self.cfg.get("num_ctx", 16384)),
                "num_predict": num_predict,
            },
        }
        if schema:
            body["format"] = schema
        t0 = time.time()
        parts: list[str] = []
        think_chars = 0
        buf = ""
        stats = {}
        if log and show_tokens and hasattr(log, "stream"):
            log.stream("start", role, model=model, json=bool(schema))
        try:
            with self._req("/api/chat", body, timeout=1800) as r:
                for raw in r:
                    if self.stop_flag:
                        raise LLMError("ผู้ใช้สั่งหยุด")
                    line = raw.decode("utf-8", "replace").strip()
                    if not line:
                        continue
                    ev = json.loads(line)
                    if ev.get("error"):
                        raise LLMError(ev["error"])
                    msg = ev.get("message") or {}
                    if msg.get("thinking"):
                        think_chars += len(msg["thinking"])
                    piece = msg.get("content") or ""
                    if piece:
                        parts.append(piece)
                        total = sum(len(x) for x in parts)
                        # จับ "พิมพ์วน" (เจอจริงกับ ornith: วนจนชนเพดาน 6000 token เสีย 3 นาทีต่อรอบ)
                        if total > 2000 and total // 400 != (total - len(piece)) // 400 and _looping("".join(parts)[-3000:]):
                            raise LLMError("AI พิมพ์วนซ้ำ — ตัดทิ้งแล้วขอใหม่")
                        if log and show_tokens:
                            buf += piece
                            if len(buf) >= 24 or "\n" in buf:
                                log.token(role, buf)
                                buf = ""
                    if ev.get("done"):
                        stats = ev
                        break
        except urllib.error.URLError as e:
            if log and show_tokens and hasattr(log, "stream"):
                log.stream("end", role, model=model, error=str(e))
            raise LLMError(f"ต่อ Ollama ไม่ได้ ({e}) — เปิดโปรแกรม Ollama ก่อน") from e
        except LLMError as e:
            if log and show_tokens and hasattr(log, "stream"):
                log.stream("end", role, model=model, error=str(e))
            raise
        if log and show_tokens and buf:
            log.token(role, buf)
        text = "".join(parts)
        if log and show_tokens and hasattr(log, "stream"):
            log.stream("end", role, model=model, tokens=stats.get("eval_count", 0), seconds=round(time.time() - t0, 1))
        if log:
            n = stats.get("eval_count", 0)
            dur = (stats.get("eval_duration") or 1) / 1e9
            load = (stats.get("load_duration") or 0) / 1e9
            log.info(f"{model}: {n} tok ใน {time.time() - t0:.1f} วิ ({n / dur:.0f} tok/s"
                     + (f", โหลดโมเดล {load:.0f} วิ" if load > 2 else "") + ")", role=role)
        return text

    def chat_json(self, model, messages, *, schema=None, log=None, role="planner",
                  retries: int = 2, **kw):
        """เหมือน chat แต่ต้องได้ JSON — ถ้าพังจะบอก AI ว่าพังตรงไหนแล้วให้ตอบใหม่"""
        msgs = list(messages)
        last_err = None
        for attempt in range(retries + 1):
            try:
                text = self.chat(model, msgs, schema=schema, log=log, role=role, **kw)
            except LLMError as e:
                # วนเอง (ตัวจับของเรา) หรือ Ollama ตัดเอง ("token repeat limit reached") → ขอใหม่แบบไม่ซ้ำ
                looped = "วนซ้ำ" in str(e) or "repeat" in str(e).lower()
                if not looped or attempt >= retries:
                    raise
                last_err = e
                if log:
                    log.warn(f"{e} (ครั้งที่ {attempt + 1})", role=role)
                msgs = msgs + [{"role": "user", "content": "Your previous answer started repeating the same text. "
                                "Write the complete JSON again, compactly, without repeating anything."}]
                kw["temperature"] = min(0.8, kw.get("temperature", 0.3) + 0.2)
                continue
            try:
                return jsonc.extract_json(text)
            except Exception as e:
                last_err = e
                if log:
                    log.warn(f"คำตอบไม่ใช่ JSON ที่ใช้ได้ ({e}) — ขอใหม่ครั้งที่ {attempt + 1}", role=role)
                msgs = msgs + [
                    {"role": "assistant", "content": text[-4000:]},
                    {"role": "user", "content": f"That was not valid JSON ({e}). Reply again with ONLY the complete JSON object."},
                ]
        raise LLMError(f"AI ตอบ JSON ไม่ได้ {retries + 1} ครั้ง: {last_err}")
