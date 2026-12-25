# -*- coding: utf-8 -*-
"""วงจรทำงานของ AI สองตัว

  คำขอ + ไฟล์
     │
     ▼
  🧠 นักวางแผน (qwen3.6)  เขียนสเปก JSON
     │
     ▼
  ✅ ตัวตรวจสเปก (Python)  คำสั่งมีจริงไหม / เสียง-พาร์ติเคิล-เอฟเฟกต์มีในเกมไหม / ไฟล์ที่อ้างมีไหม
     │ ผิด → ส่ง error กลับให้นักวางแผนแก้ (วนได้ fix_rounds ครั้ง)
     ▼
  🔍 ผู้ตรวจ (ornith)  อ่านคำขอ + สเปก → "ทำครบตามที่ขอไหม ใช้ได้จริงไหม"
     │ มีปัญหา → นักวางแผนแก้ → กลับไปตรวจสเปกใหม่ (วนได้ review_rounds ครั้ง)
     ▼
  🔨 ตัวสร้าง (Python)  เขียนไฟล์ BP/RP
     ▼
  ✅ ตัวตรวจแพ็ก  schema ทางการ + กฎที่เจอมา + ทดลองกดทุกสกิลในตัวจำลองเกม
     │ สกิลไหนกดแล้วไม่เกิดอะไร / สคริปต์พัง → ส่งกลับให้นักวางแผนแก้
     ▼
  📦 .mcaddon
"""
from __future__ import annotations

import copy
import json
import re
import threading
import time
import traceback

from builders import pack as packer
from validators import checks

from . import knowledge, prompts, research
from . import spec as specmod
from .config import OUT, load as load_config
from .llm import LLMError, Ollama
from .log import Logger
from .project import Project


class Stop(Exception):
    pass


class Pipeline:
    def __init__(self, project: Project, cfg: dict | None = None, llm: Ollama | None = None,
                 planner: str | None = None, reviewer: str | None = None):
        self.p = project
        self.cfg = cfg or load_config()
        self.llm = llm or Ollama(self.cfg)
        self.log = Logger(project.slug)
        self.planner = planner or self.cfg["planner"]
        self.reviewer = reviewer or self.cfg["reviewer"]
        self.stats = {"planner_calls": 0, "reviewer_calls": 0, "spec_errors": [], "review_rounds": 0,
                      "fix_rounds": 0, "t0": time.time()}

    # ---------------------------------------------------------------- #
    def _custom(self) -> dict:
        ns = (self.p.data.get("spec") or {}).get("namespace") or self.cfg["namespace"]
        return packer.custom_ids(self.p.files(), ns)

    def _ask_planner(self, messages, model: str | None = None) -> dict:
        self.stats["planner_calls"] += 1
        self.log.say("planner", "กำลังคิดสเปก…")
        schema = specmod.strict_schema() if self.cfg.get("strict_schema", False) else specmod.SCHEMA
        if model and model != self.planner:
            return self.llm.chat_json(model, messages, schema=schema, log=self.log, role="planner",
                                      num_predict=4000, temperature=0.35)
        try:
            return self.llm.chat_json(self.planner, messages, schema=schema, log=self.log, role="planner",
                                      num_predict=4000, temperature=0.35)
        except LLMError as e:
            # นักวางแผนเขียนไม่ออก (พิมพ์วน/JSON พัง) → ให้ AI อีกตัวเขียนแทนรอบนี้ (สองตัวช่วยกัน)
            if not self.reviewer or self.reviewer == self.planner or "ผู้ใช้สั่งหยุด" in str(e):
                raise
            self.log.warn(f"{self.planner} เขียนสเปกไม่ออก ({e}) — ให้ {self.reviewer} เขียนแทนรอบนี้", role="planner")
            self.stats["planner_fallback"] = self.stats.get("planner_fallback", 0) + 1
            return self.llm.chat_json(self.reviewer, messages, schema=schema, log=self.log, role="planner",
                                      num_predict=4000, temperature=0.35)

    def _ask_reviewer(self, request, spec, playtest="") -> dict:
        self.stats["reviewer_calls"] += 1
        msgs = [{"role": "system", "content": prompts.reviewer_system()},
                {"role": "user", "content": prompts.reviewer_user(request, spec, specmod.summary_th(spec), self.p.files(), playtest)}]
        return self.llm.chat_json(self.reviewer, msgs, schema=specmod.REVIEW_SCHEMA, log=self.log, role="reviewer",
                                  num_predict=1500, temperature=0.2)

    def _check_spec(self, raw: dict) -> tuple[dict, list[str]]:
        used = json.dumps(raw, ensure_ascii=False).count('"preset"') // 2   # "do": "preset" + "preset": id
        self.stats["presets_used"] = max(self.stats.get("presets_used", 0), used)
        if not isinstance(raw, dict):
            return {"items": []}, ["The reply must be ONE JSON object (the spec), not a list or text"]
        try:
            spec, fixes = specmod.normalize(raw, self.cfg)
            custom = self._custom()
            specmod.autocorrect(spec, custom, fixes)
            for f in fixes[:10]:
                self.log.info("แก้ให้อัตโนมัติ: " + f, role="validator")
            errs = specmod.validate(spec, self.p.files(), custom)
        except Exception as e:
            # ที่พึ่งสุดท้าย: สเปกหน้าตาแปลกจนตัวตรวจพัง → ถือเป็น error ให้ AI แก้ ไม่ใช่หยุดทั้งงาน
            self.log.warn(f"ตัวตรวจอ่านสเปกไม่ได้ ({type(e).__name__}: {e}) — ส่งกลับให้แก้", role="validator")
            return (raw if isinstance(raw, dict) else {}), [f"The spec has a malformed value that could not be read ({e}). "
                                                           "Use exactly the field types shown in SPEC FORMAT."]
        prev = getattr(self, "_prev_spec", None)
        if errs and prev:
            restored = self._restore_broken(spec, prev, errs)
            if restored:
                self.log.info("โหมดแก้ต่อ: ส่วนที่พังระหว่างพิมพ์ใหม่ (ผู้ใช้ไม่ได้สั่งแก้) คืนจากเวอร์ชันก่อน: " + ", ".join(restored),
                              role="validator")
                errs = specmod.validate(spec, self.p.files(), custom)
        return spec, errs

    @staticmethod
    def _restore_broken(spec: dict, prev: dict, errs: list[str]) -> list[str]:
        """โหมดแก้ต่อต้องพิมพ์สเปกใหม่ทั้งก้อน แล้ว AI มักทำส่วนที่ไม่ได้สั่งแก้พัง (เจอ: aoe หาย on_each กลายเป็น "command": "damage")
        สกิล/ช่องไหนพัง แต่เวอร์ชันก่อนใช้ได้ → เอาของเดิมคืน (ส่วนที่ผู้ใช้สั่งแก้และไม่พังยังอยู่ครบ)"""
        restored = []
        old_sk = {s["id"]: s for s in prev.get("skills", [])}
        for sk in spec.get("skills", []):
            if sk["id"] in old_sk and any(e.startswith(f"skill {sk['id']}[") or e.startswith(f"skill {sk['id']}:") for e in errs):
                sk["steps"] = copy.deepcopy(old_sk[sk["id"]]["steps"])
                restored.append(f"สกิล {sk['id']}")
        old_it = {i["id"]: i for i in prev.get("items", [])}
        for it in spec.get("items", []):
            old = old_it.get(it["id"])
            if not old:
                continue
            for k in specmod.STEP_KEYS:
                if any(e.startswith(f"item {it['id']}.{k}") for e in errs) and old.get(k):
                    it[k] = copy.deepcopy(old[k])
                    restored.append(f"{it['id']}.{k}")
        return restored

    def _disputes_verified_id(self, text: str, checklist: bool = False) -> bool:
        """ข้อความของผู้ตรวจที่อ้างว่า id ที่ "ผ่านการเช็คกับไฟล์เกมแล้ว" ใช้ไม่ได้/ไม่มีจริง
        checklist=True: ข้อในเช็คลิสต์ที่ผู้ตรวจแต่งขึ้นเอง เช่น "เสียง random.fizz ใช้งานได้จริงใน Bedrock" (ติ๊กว่าไม่ผ่าน)"""
        neg = r"java|ไม่มี|ไม่ใช่|ไม่ทำงาน|not exist|doesn'?t exist|not valid|invalid|may not|อาจไม่|ใช้ไม่ได้|not a bedrock|ไม่รองรับ"
        if checklist:
            neg += r"|ใช้งานได้|ใช้ได้จริง|มีจริง|works?\b|valid|exists?|bedrock"
        if not re.search(neg, text, re.I):
            return False
        custom = self._custom()
        known = (knowledge.vanilla_sounds() | knowledge.vanilla_particles() | knowledge.vanilla().get("effects", set())
                 | knowledge.vanilla().get("animations", set()) | custom.get("sounds", set()) | custom.get("particles", set())
                 | custom.get("animations", set()))
        ids = re.findall(r"[a-z0-9_]+[:.][a-z0-9_.:]+|\b[a-z]+_[a-z_]+\b", text.lower())
        return any(i.strip(".") in known for i in ids)

    def _review_request(self, request: str, edit: bool) -> str:
        """โหมดแก้ต่อ: ผู้ตรวจต้องเห็นทั้งคำขอแรก + ทุกครั้งที่สั่งแก้ (บั๊กรอบทดสอบแรก: เห็นแค่คำขอแรก เลยสั่งย้อนการแก้กลับ)"""
        if not edit:
            return request
        orig = self.p.data.get("request") or ""
        earlier = [c for c in (self.p.data.get("changes") or []) if c != request]
        s = f"ORIGINAL REQUEST: {orig}\n"
        if earlier:
            s += "EARLIER CHANGE REQUESTS (already applied):\n- " + "\n- ".join(earlier[-5:]) + "\n"
        s += (f"LATEST CHANGE REQUEST: {request}\n"
              "RULE: change requests override the original request where they conflict "
              "(e.g. original said 3 skills, change adds a 4th → 4 skills is CORRECT).")
        return s

    # ---------------------------------------------------------------- #
    def plan(self, request: str, edit: bool = False) -> dict:
        """ให้ AI สองตัวช่วยกันจนได้สเปกที่ผ่านตัวตรวจ + ผู้ตรวจพอใจ"""
        cat = self.p.data.get("category", "misc")
        current = self.p.data.get("spec") if edit else None
        self._prev_spec = copy.deepcopy(current) if current else None
        custom = self._custom()
        ns = self.cfg["namespace"]
        notes = knowledge.notes_for(request)
        if notes:
            self.log.info(f"ใช้โน้ตที่เคยค้นไว้: {', '.join(n for n, _ in notes)}", role="planner")
        base = [{"role": "system", "content": prompts.planner_system(self.cfg)},
                {"role": "user", "content": prompts.planner_user(request, cat, self.p.files(), custom, ns, notes, current)}]
        msgs = list(base)
        self.log.step("นักวางแผนเริ่มออกแบบ" if not edit else "นักวางแผนแก้สเปกตามที่ขอ", role="planner")
        raw = self._ask_planner(msgs)

        def revise(last: dict, feedback: str, model: str | None = None) -> dict | None:
            """ขอแก้โดยส่งแค่ คำขอเดิม + สเปกล่าสุด + ข้อติ (ไม่ต่อบทสนทนายาวเรื่อย ๆ — ยาวแล้ว AI เพี้ยน พิมพ์ JSON พัง)
            ถ้าตอบพังจนหมดโควตา คืน None ให้คนเรียกใช้สเปกล่าสุดที่ดีแทน"""
            nonlocal msgs
            msgs = base + [{"role": "assistant", "content": json.dumps(last, ensure_ascii=False)},
                           {"role": "user", "content": feedback}]
            try:
                return self._ask_planner(msgs, model)
            except LLMError as e:
                self.log.warn(f"นักวางแผนตอบพังตอนแก้ ({e}) — ใช้สเปกล่าสุดที่ผ่านแทน", role="planner")
                return None

        # นักวางแผนขอค้นเว็บเอง (ครั้งเดียว)
        if raw.get("research") and self.cfg.get("allow_web", True) and not edit:
            topic = "; ".join(raw["research"][:2])
            self.log.say("planner", f"ขอไปค้นข้อมูลก่อน: {topic}")
            note = research.research(topic, self.llm, self.cfg, self.log, allow_web=True)
            if note:
                msgs.append({"role": "assistant", "content": json.dumps(raw, ensure_ascii=False)})
                msgs.append({"role": "user", "content": f"RESEARCH RESULT:\n{note[:3500]}\n\nNow write the final spec JSON (research: [])."})
                raw = self._ask_planner(msgs)
                base = list(msgs)          # รอบแก้ถัดไปยังเห็นผลค้นคว้า

        spec = None
        good = None            # สเปกล่าสุดที่ผ่านตัวตรวจกฎ (ใช้เป็นที่พึ่งถ้าการแก้รอบหลัง ๆ พัง)
        reviewed = []          # (ขาดกี่ข้อ, ปัญหากี่ข้อ, -รอบ, สเปก) ทุกเวอร์ชันที่ผู้ตรวจอ่านแล้ว
        review_round = 0
        last_errs = None
        while True:
            # ---- ตัวตรวจสเปก (วนแก้) ----
            for fix_round in range(self.cfg.get("fix_rounds", 3) + 1):
                spec, errs = self._check_spec(raw)
                if not errs:
                    self.log.ok("สเปกผ่านตัวตรวจกฎ", role="validator")
                    good = spec
                    break
                self.stats["spec_errors"].append(len(errs))
                self.log.warn(f"สเปกยังผิด {len(errs)} จุด", role="validator", detail="\n".join(errs[:12]))
                for e in errs[:6]:
                    self.log.info("• " + e, role="validator")
                if fix_round >= self.cfg.get("fix_rounds", 3):
                    if good:
                        self.log.warn("แก้ไม่ผ่านในโควตา — ใช้สเปกล่าสุดที่ผ่านตัวตรวจแทน", role="validator")
                        spec = good
                        break
                    raise RuntimeError(f"แก้สเปกไม่ผ่านใน {fix_round} รอบ: " + " | ".join(errs[:5]))
                self.stats["fix_rounds"] += 1
                # แก้แล้วยังผิดจุดเดิมเป๊ะ = ติดอยู่ → ให้ AI อีกตัวลองแก้แทน (ornith เคยพลาดข้อเดิม 4 รอบติด)
                stuck = errs == last_errs and self.reviewer and self.reviewer != self.planner
                last_errs = errs
                if stuck:
                    self.log.say("validator", f"{self.planner} แก้จุดเดิมไม่ได้ — ให้ {self.reviewer} ลองแก้แทน")
                    self.stats["planner_fallback"] = self.stats.get("planner_fallback", 0) + 1
                else:
                    self.log.say("validator", f"ส่งกลับให้นักวางแผนแก้ {len(errs)} จุด")
                new = revise(raw, prompts.fix_message(errs), self.reviewer if stuck else None)
                if new is None:
                    if good:
                        spec = good
                        break
                    raise RuntimeError("นักวางแผนตอบ JSON ไม่ได้ และยังไม่มีสเปกที่ผ่าน")
                raw = new

            self.log.say("planner", "สเปกที่ออกแบบ:\n" + specmod.summary_th(spec))
            if not self.reviewer or self.cfg.get("review_rounds", 2) <= 0:
                break
            # ---- ผู้ตรวจ (ตรวจทุกเวอร์ชัน รวมเวอร์ชันสุดท้าย แล้วเลือกเวอร์ชันที่ขาดน้อยสุด) ----
            self.log.step("ผู้ตรวจอ่านสเปกเทียบกับคำขอ", role="reviewer")
            try:
                rv = self._ask_reviewer(self._review_request(request, edit), spec)
            except LLMError as e:
                self.log.warn(f"ผู้ตรวจตอบไม่ได้ ({e}) — ข้ามขั้นตรวจ", role="reviewer")
                break
            problems = [p for p in (rv.get("problems") or []) if isinstance(p, str) and p.strip()]
            # ผู้ตรวจบางทีแต่งปัญหาเรื่อง "JSON ผิดไวยากรณ์" ทั้งที่สเปกผ่านตัวตรวจเครื่องมาแล้ว → ตัดทิ้ง
            noise = [p for p in problems if re.search(r"json|ไวยากรณ์|syntax|quote|parse", p, re.I)
                     and re.search(r"ผิด|invalid|error|broken|malformed|ขาด", p, re.I)]
            if noise:
                self.log.info(f"ตัดข้อติของผู้ตรวจที่ไม่จริง {len(noise)} ข้อ (สเปกผ่านตัวตรวจเครื่องแล้ว ไม่มี JSON ผิด)", role="validator")
                problems = [p for p in problems if p not in noise]
            # ผู้ตรวจเถียงว่าเสียง/พาร์ติเคิล "ไม่มีใน Bedrock" ทั้งที่ตัวตรวจเช็คกับไฟล์เกมจริงแล้ว (เจอ: random.fizz, แนะนำ minecraft:flame ที่ไม่มีจริง)
            disputes = [p for p in problems if self._disputes_verified_id(p)]
            if disputes:
                self.log.info(f"ตัดข้อติที่ขัดกับข้อมูลเกมจริง {len(disputes)} ข้อ: " + " | ".join(d[:90] for d in disputes),
                              role="validator")
                problems = [p for p in problems if p not in disputes]
            sugg = [s for s in (rv.get("suggestions") or []) if isinstance(s, str) and s.strip()]
            score = rv.get("score")
            checklist = [c for c in (rv.get("checklist") or []) if isinstance(c, dict)]
            missing = [c.get("requirement", "?") for c in checklist if c.get("present") is False]
            if checklist:
                self.log.info("เช็คลิสต์ของผู้ตรวจ: " + " · ".join(("✓ " if c.get("present") else "✗ ") + str(c.get("requirement", ""))[:60]
                                                              for c in checklist[:12]), role="reviewer")
            missing = [m for m in missing if not self._disputes_verified_id(str(m), checklist=True)]
            for m in missing:   # ผู้ตรวจบอกเองว่าไม่มี แต่ตอบ ok=true (เคยเจอ) → นับเป็นปัญหา
                msg = f"Requested but missing in the spec: {m}"
                if msg not in problems:
                    problems.append(msg)
            if missing:
                rv["ok"] = False
            reviewed.append((len(missing), len(problems), -review_round, spec))
            if rv.get("ok") or not problems:
                self.log.say("reviewer", f"ผ่าน ✓ (คะแนน {score}/10)" + ("\nข้อแนะนำ: " + "; ".join(sugg[:3]) if sugg else ""))
                break
            self.log.say("reviewer", f"ยังไม่ผ่าน (คะแนน {score}/10):\n- " + "\n- ".join(problems[:8]))
            if review_round >= self.cfg.get("review_rounds", 2):
                # หมดรอบแก้ → ใช้เวอร์ชันที่ผู้ตรวจบอกว่าขาดน้อยที่สุด (ไม่ใช่เวอร์ชันล่าสุดเสมอไป)
                best = min(reviewed, key=lambda r: r[:3])
                if best[3] is not spec:
                    self.log.info(f"หมดรอบแก้ — เลือกเวอร์ชันรอบที่ {-best[2] + 1} ซึ่งขาดน้อยที่สุด ({best[0]} ข้อ)", role="reviewer")
                spec = best[3]
                break
            review_round += 1
            self.stats["review_rounds"] += 1
            self.log.say("planner", "รับทราบ กำลังแก้ตามที่ผู้ตรวจบอก")
            keep = [str(c.get("requirement", "")) for c in checklist if c.get("present")]
            new = revise(spec, prompts.review_message(problems, sugg, keep))
            if new is None:
                break                      # ใช้ spec (ที่ผ่านตัวตรวจแล้ว) ต่อไปเลย
            raw = new
        self._messages = msgs
        return spec

    # ---------------------------------------------------------------- #
    def build(self, spec: dict) -> dict:
        self.log.step("สร้างไฟล์แอดออน", role="builder")
        self.p.data["build"] = int(self.p.data.get("build", 0)) + 1
        meta = dict(self.p.data["meta"], build=self.p.data["build"])
        # ไฟล์ที่ผู้ใช้แก้เองในตัวแก้โค้ด (v2) → เก็บไว้ก่อน แล้ววางทับของที่สร้างใหม่ (แก้มือชนะเสมอ)
        kept = {}
        for rel in self.p.data.get("manual") or []:
            f = self.p.build_dir / rel
            if f.is_file():
                kept[rel] = f.read_bytes()
        res = packer.build(spec, self.p.files(), self.p.build_dir, meta, self.cfg, self.log)
        for rel, data in kept.items():
            f = self.p.build_dir / rel
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(data)
        for rel in self.p.data.get("deleted") or []:
            f = self.p.build_dir / rel
            if rel in ("BP/manifest.json", "RP/manifest.json"):
                continue                   # ไม่มี manifest = เกมไม่รู้จักแพ็ก → ไม่ลบตาม
            if f.is_file():
                f.unlink()
        if kept:
            self.log.info(f"คงไฟล์ที่แก้เองไว้ {len(kept)} ไฟล์ (ไม่ถูกทับ): " + ", ".join(list(kept)[:6]), role="builder")
        for w in res["warnings"]:
            self.log.warn(w, role="builder")
        self.log.ok(f"เขียนไฟล์ {len(res['files'])} ไฟล์", role="builder")

        self.log.step("ตรวจแพ็ก (schema ทางการ + กฎ + ทดลองเล่นในตัวจำลอง)", role="validator")
        issues = checks.run(res["bp"], res["rp"])
        errors = [i for i in issues if i.level == "error"]
        for i in issues:
            (self.log.error if i.level == "error" else self.log.warn if i.level == "warn" else self.log.info)(
                f"{i.file}: {i.msg}" + (f" → {i.fix}" if i.fix else ""), role="validator")
        playtest = checks.LAST_PLAYTEST if res["scripts"] else None
        dead = []
        if playtest:
            for sid, d in (playtest.get("skills") or {}).items():
                if not any(k for k in d if k not in ("errors", "sounds", "particles", "titles", "commands")):
                    dead.append(sid)
        if dead:
            self.log.warn("สกิลที่กดแล้วไม่เกิดผลอะไรกับใครเลย (มีแค่เสียง/แสง): " + ", ".join(dead), role="validator")
        self.p.data["issues"] = [i.as_dict() for i in issues]
        self.p.data["warnings"] = res["warnings"]
        self.p.data["playtest"] = playtest
        self.p.save()
        return {"errors": errors, "issues": issues, "dead": dead, "playtest": playtest, "res": res}

    def check_only(self) -> dict:
        """โปรเจกต์ที่แก้โค้ดเอง (นำเข้าแอดออนเดิม/ไม่มีสเปก): ไม่สร้างไฟล์ใหม่ — ตรวจแพ็กตามที่เป็น แล้ว zip"""
        from . import ide
        p = self.p
        self.log.status("working")
        self.log.step("ตรวจแพ็ก (schema ทางการ + กฎ + ทดลองเล่นในตัวจำลอง)", role="validator")
        bp, rp = p.build_dir / "BP", p.build_dir / "RP"
        made = ide.ensure_manifests(p, self.cfg)          # แพ็กที่ยังไม่มี manifest → เติมให้ (รูปแบบ Moonveil)
        for d in (bp, rp):
            d.mkdir(parents=True, exist_ok=True)
        for rel in made:
            self.log.file(f"เขียน {rel}")
        if made:
            self.log.info("ยังไม่มี manifest → สร้างให้แล้ว: " + ", ".join(made) + " (ชื่อ \"" + ide.pack_name(p) + " BP/RP\" · uuid ผูก BP↔RP)", role="builder")
        issues = checks.run(bp, rp)
        errors = [i for i in issues if i.level == "error"]
        for i in issues:
            (self.log.error if i.level == "error" else self.log.warn if i.level == "warn" else self.log.info)(
                f"{i.file}: {i.msg}" + (f" → {i.fix}" if i.fix else ""), role="validator")
        p.data["issues"] = [i.as_dict() for i in issues]
        p.data["warnings"] = []
        p.data["playtest"] = checks.LAST_PLAYTEST
        name = ide.pack_name(p)
        dest = p.dir / f"{p.slug}.mcaddon"
        packer.package(p.build_dir, name, dest)
        (OUT / dest.name).write_bytes(dest.read_bytes())
        p.data["status"] = "error" if errors else "ok"
        p.save()
        self.log.ok(f"📦 {dest.name} ({'มี error ' + str(len(errors)) if errors else 'ผ่าน'})", role="builder")
        self.log.status("ok" if not errors else "error")
        return {"ok": not errors, "errors": len(errors)}

    def package(self) -> str:
        name = self.p.data["spec"]["pack_name"]
        dest = self.p.dir / f"{self.p.slug}.mcaddon"
        packer.package(self.p.build_dir, name, dest)
        out = OUT / dest.name
        out.write_bytes(dest.read_bytes())
        self.log.ok(f"📦 พร้อมนำเข้าเกม: {dest.name}  (สำเนาอยู่ใน out\\)", role="builder")
        return str(dest)

    # ---------------------------------------------------------------- #
    def run(self, request: str, edit: bool = False, skip_ai: bool = False) -> dict:
        p = self.p
        p.data["status"] = "working"
        if not edit and not skip_ai:
            p.data["request"] = request
            p.data["changes"] = []
        elif edit:
            p.data.setdefault("changes", []).append(request)
        p.save()
        p.add_history("user", request if not skip_ai else "(สร้างใหม่จากสเปกเดิม)")
        self.log.status("working")
        try:
            if skip_ai:
                spec = p.data.get("spec")
                if not spec:
                    raise RuntimeError("ยังไม่มีสเปก — ให้ AI ออกแบบก่อน")
                spec, errs = self._check_spec(spec)
                if errs:
                    raise RuntimeError("สเปกยังผิด: " + " | ".join(errs[:5]))
            else:
                spec = self.plan(request, edit=edit)
            p.data["spec"] = spec
            p.save()
            result = self.build(spec)

            # สคริปต์พัง / สกิลไม่ทำอะไร → ให้นักวางแผนแก้อีกรอบ (ถ้ามี AI)
            retry = 0
            while (result["errors"] or result["dead"]) and not skip_ai and retry < 2:
                retry += 1
                msg = []
                if result["errors"]:
                    msg.append("The built add-on failed validation / the game simulator:\n- " +
                               "\n- ".join(f"{e.file}: {e.msg}" for e in result["errors"][:10]))
                if result["dead"]:
                    msg.append("These skills did NOTHING to any entity when pressed in the simulator (only sound/particles): "
                               + ", ".join(result["dead"]) + ". Make them actually affect targets (damage/effect/heal/knockback...), "
                               "e.g. use target='enemies' with center/radius, or 'look', or wrap in aoe/projectile.")
                self.log.say("validator", "ทดลองเล่นแล้วเจอปัญหา ส่งกลับให้นักวางแผนแก้")
                msgs = getattr(self, "_messages", None) or [
                    {"role": "system", "content": prompts.planner_system(self.cfg)},
                    {"role": "user", "content": prompts.planner_user(request, p.data.get("category", "misc"), p.files(),
                                                                     self._custom(), self.cfg["namespace"], None, spec)}]
                msgs += [{"role": "assistant", "content": json.dumps(spec, ensure_ascii=False)},
                         {"role": "user", "content": "\n\n".join(msg) + "\nReply with the complete corrected spec JSON only."}]
                raw = self._ask_planner(msgs)
                spec2, errs = self._check_spec(raw)
                if errs:
                    self.log.warn("แก้แล้วสเปกยังผิด ใช้ของเดิม", role="validator")
                    break
                spec = spec2
                p.data["spec"] = spec
                p.save()
                result = self.build(spec)

            ok = not result["errors"]
            if ok:
                self.package()
            p.data["status"] = "ok" if ok else "error"
            p.data["not_supported"] = spec.get("not_supported") or []
            p.save()
            summary = specmod.summary_th(spec)
            if spec.get("not_supported"):
                self.log.warn("ส่วนที่ระบบยังทำไม่ได้: " + "; ".join(spec["not_supported"]), role="planner")
            p.add_history("ai", summary)
            took = time.time() - self.stats["t0"]
            (self.log.ok if ok else self.log.error)(
                f"{'เสร็จแล้ว ✓' if ok else 'สร้างเสร็จแต่ยังมี error'} ใช้เวลา {took:.0f} วิ "
                f"(นักวางแผน {self.stats['planner_calls']} ครั้ง, ผู้ตรวจ {self.stats['reviewer_calls']} ครั้ง)")
            self.log.status("ok" if ok else "error")
            return {"ok": ok, "spec": spec, "result": result, "stats": self.stats}
        except Exception as e:
            p.data["status"] = "error"
            p.save()
            self.log.error(f"หยุดทำงาน: {e}")
            self.log.info(traceback.format_exc()[-1500:])
            self.log.status("error")
            return {"ok": False, "error": str(e), "stats": self.stats}


# -------------------------------------------------------------------- #
# ตัวคุมงาน — ทีละงาน (โมเดลใหญ่ รันพร้อมกันไม่ไหว)
# -------------------------------------------------------------------- #
class Worker:
    def __init__(self):
        self.lock = threading.Lock()
        self.current: dict | None = None
        self.llm: Ollama | None = None

    def busy(self) -> bool:
        return self.current is not None

    def start(self, kind: str, slug: str | None, fn) -> bool:
        with self.lock:
            if self.current:
                return False
            self.current = {"kind": kind, "slug": slug, "t": time.time()}

        def runner():
            try:
                fn()
            except Exception as e:
                Logger(slug).error(f"งานพัง: {e}")
            finally:
                self.current = None
                Logger(slug).status("idle")

        threading.Thread(target=runner, daemon=True).start()
        return True

    def stop(self):
        if self.llm:
            self.llm.stop_flag = True


WORKER = Worker()
