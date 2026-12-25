# Addon Generator — กฎของโปรเจกต์ (สำหรับ Claude)

## กฎจากผู้ใช้
- งานนี้ทำใน `E:\Addon Gennerator` เท่านั้น
- `E:\Project moon` = ตัวอย่างให้ศึกษา **อ่านอย่างเดียว ห้ามแก้** (คัดลอกออกมาเป็น fixture ได้)
- `E:\bedrock-samples-v1.26.40.27-preview-full` = ของทางการ Mojang อ่านอย่างเดียว
- ห้ามเดา ต้องอ่านไฟล์จริง / ContentLog จริง (`%APPDATA%\Minecraft Bedrock\logs\ContentLog*.txt`)
- ผู้ใช้เข้าเกมทดสอบเอง
- sandbox ลบไฟล์บนไดรฟ์ C: ไม่ได้ (ต้องให้ผู้ใช้ลบเอง)

## ภาพรวม (รายละเอียด README.md / PLAN.md)
- AI สองตัวผ่าน Ollama (`E:\Addon Gennerator\AI`): นักวางแผน qwen3.6:35b-a3b, ผู้ตรวจ ornith:35b — `think=false` + JSON schema (`additionalProperties: true` เสมอ)
- AI เขียนแค่ **สเปก** (`agent/core/spec.py`) → `agent/builders/pack.py` เขียนไฟล์ → `agent/validators/checks.py` + `schema.py` + `mock/` (เกมจำลอง Node) ตรวจ
- สคริปต์ในเกม = `agent/runtime/gen_core.js` + `gen_fx.js` (ตัวแปล steps) สำหรับ @minecraft/server 2.7.0
- โหมดสร้างเร็ว (ไม่ใช้ AI): `agent/core/quick.py` (จับคู่ไฟล์ + แบบฟอร์ม → สเปก) + `agent/runtime/presets.json` (สำเร็จรูป 53 แบบ + กลุ่มธาตุ + เซ็ตพลัง 8 ชุด + `compat` ตัวเริ่ม↔สำเร็จรูป, AI ใช้เป็นทางลัด `{"do":"preset",...}` ได้) + `agent/web/quick.js`
- ตัวต่อพลัง (ไม่ใช้ AI): `agent/web/steps.js` วาดบล็อกทุกคำสั่งจาก `actions.json` (ความสามารถที่ `preset: "__custom"` เก็บ `steps` ตรง ๆ) · คลังพลังของฉัน = `library/powers.json` (`agent/core/library.py`)
- ตัวเริ่มพลังของไอเทม = `spec.TRIGGERS` (use on_hit charge while_held while_worn on_kill on_hurt on_jump on_sneak low_hp) · ทั้งแพ็ก = `spec.events` (join/respawn/every) + `spec.sets` (ใส่ครบเซ็ต)
- ไอเทมชาร์จ = use_duration 99999 + food can_always_eat + use_animation (สูตรโล่ mb:mb_shield ที่ใช้ได้ในเกม) · ctx.power คูณ damage/heal/shield/dot/knockback/explosion
- เกมจำลองเก็บไทม์ไลน์ (`REPORT.timeline` → `result.timeline["<id>|<ตัวเริ่ม>"]`) หน้าเว็บโชว์ใต้แต่ละไอเทม · ทดสอบตัวเริ่มทีละอย่างโดยปิด while_* / events / sets ชั่วคราว
- manifest: name = "(ชื่อแอดออน) BP/RP", description = "Moonveil bunny BP/RP" (config: pack_description) · pack_icon = `agent/templates/pack_icon.png` (โลโก้ Moonveil Bunny) ถ้าผู้ใช้ไม่ได้โยนรูปหน้าแพ็กมา
  · สเปก → `builders/pack.py` เขียน · โปรเจกต์โค้ด/สเปกว่าง/เทมเพลต 📦 → `ide.ensure_manifests()` (เติมที่ขาด, ผูก uuid กับอีกแพ็ก, force = คง uuid เดิม)
- schema แบบเข้ม (strict_schema) ปิดไว้: grammar บังคับลำดับช่อง → ช่องหาย
- เพิ่มคำสั่งสกิลใหม่ต้องแก้: `runtime/actions.json`, `runtime/gen_core.js` (ACTIONS), `web/steps.js` (ST_GROUPS + ACT_TH), (ถ้าต้องนับผล) `validators/mock/*` + ใส่ใน `tests/powers_test.py` · ต้องรีสตาร์ทเซิร์ฟเวอร์ (actions.json ถูก cache)
- เปิดโปรแกรม: `start.bat` → v2 (`/v2/`) · `start v1.bat` → v1 (`/v1/`) — เครื่องยนต์ (agent/core, builders, validators) ใช้ร่วมกัน
- หน้าเว็บ: `agent/web/v1/` (แบบเดิม: ฟอร์มสร้างเร็ว + AI; `?embed=quick&project=` = ฟอร์มอย่างเดียวให้ v2 ฝังในแท็บ) · `agent/web/v2/` (Addon Studio แบบ VS Code)
  · `agent/web/vendor/monaco/` = Monaco 0.57.0 จาก npm (MIT, ออฟไลน์ได้) — ธีมทั้งสองเวอร์ชัน = น้ำเงินดำ
- v2 backend: `core/ide.py` (ไฟล์ BP/RP/input, ค้นหา, ชื่อในแพ็ก, schema ทั้งไฟล์จาก schema ทางการ, typings, นำเข้าแอดออน, scaffold, Live Sync)
  · `core/ide_schemas.py` (schema เขียนเองของไฟล์ที่ Mojang ไม่มี) · `core/assist.py` (AI แชท stream + Copilot FIM + Ctrl+I แก้แบบสตรีม)
- Copilot (`assist.complete`): Qwen2.5-Coder repo-FIM (`<|repo_name|>`/`<|file_sep|>`) ใส่ไฟล์ข้างเคียง + `knowledge/copilot_examples.js`
  (ตัวอย่าง API 2.x ที่ถูก) + รายชื่อคีย์จาก schema + `knowledge/copilot_components.json` (ค่าที่ผ่าน schema แล้ว) → `_trim` (กลางบรรทัด = บรรทัดเดียว,
  ต้นบรรทัด = ≤4 บรรทัด/จนวงเล็บปิด, JSON ทีละ property) → `_check_script` (ชื่อ id + เมธอดจาก d.ts) / schema → cache + ตัดคำขอเก่า
- ดู AI สด: `llm.chat` ส่ง `stream start/end` + token → v2 `live.js` แท็บต่อบทบาท (aistream:///planner.json) · อย่าทดสอบถ้า RAM ว่าง < 16 GB
- ระดับของตัวตรวจ: error = เกมพังจริง/เห็นผิดจริง · warn = ContentLog ฟ้องแต่ยังเล่นได้ · info = ไม่มีผลในเกม — ปรับระดับต้องมีหลักฐานจาก ContentLog จริง
  · แก้ให้ในคลิกเดียว: `Issue(autofix="ชื่อ")` + ใส่วิธีแก้ใน `AUTOFIX` (web/v2/js/panels.js)
- ต้นไม้ไฟล์ v2: ปุ่มลัด `treeKey` (explorer.js) · ลบ = `.trash/` ย้อนได้ · ปุ่มตัวอักษรใช้ `keyOf(e)` (ดู e.code — คีย์บอร์ดไทยใช้ได้) ห้ามใช้ e.key กับตัวอักษร
- เทมเพลต v2 = `web/v2/js/templates.js` (pack BP/RP/both + `needs` ไฟล์คู่กันที่ขาด) · โยนไฟล์ = ไม่ทับ (`project.free_name`, `ide.write(conflict=...)`) · ตัวแก้โค้ดบันทึก = ทับ
- v2: แก้ไฟล์ใน BP/RP → `project.data["manual"]` → `Pipeline.build` เก็บไว้วางทับหลังสร้างใหม่ · ลบ → `data["deleted"]` · นำเข้า/เปล่า = `mode: "code"` → `Pipeline.check_only()` (ตรวจ + zip ไม่สร้างใหม่)
- Live Sync เขียนเฉพาะ `development_*_packs/<ชื่อแพ็ก> BP|RP` ที่มีไฟล์ป้าย `.addon_generator_sync` เท่านั้น (โฟลเดอร์ชื่อซ้ำของคนอื่น = ปฏิเสธ)
- ผู้ใช้มักเปิดโปรแกรมค้างไว้ที่พอร์ต 1560 (โค้ดเก่า) → ทดสอบด้วยเซิร์ฟเวอร์ของเราเอง `python agent\server.py --no-browser --port=1561` (launch.json: addon-generator-test) ห้ามปิดของผู้ใช้
- CSS ของ v2 ห้ามใช้คลาสกว้าง ๆ ที่ Monaco ใช้ (.tree .main .left .right .contents …) — เคยทำกล่องเติมคำว่างเปล่า (ใช้ #id แทน)
- Copilot JSON: `core/jsonnav.py` (ตำแหน่งเคอร์เซอร์ + เดิน schema) + `assist._trim_json` · ทดสอบ `python tests\copilot_test.py`
- config `edition` = both | v1 | v2 (ชุดแยกเวอร์ชัน: ซ่อนปุ่มสลับ `.ed-switch`, `/` ไปหน้าของชุดนั้น)
- ชุดแยกเวอร์ชัน: `build release.bat` → `agent/release.py` → `release/Addon Generator v1|v2/` (agent ที่ใช้ + web ของชุด + tests + config.json ที่ตั้ง edition)
  · ไฟล์ติดตั้งอยู่ที่ `agent/release_kit/` (start.bat install.bat = ASCII ล้วน · install.ps1 README.txt = UTF-8 มี BOM; แทน `@@NAME@@` ฯลฯ, บรรทัด `@v1 `/`@v2 ` = เฉพาะชุด)
  · install.ps1: Python 3.12 → pip → Node LTS → Ollama → `ollama pull` โมเดลใน config ของชุด (มี `AI\` ในชุด = ตั้ง OLLAMA_MODELS ไปที่นั่น) → ทางลัด → start.bat
  · ลบ/ทับเฉพาะโฟลเดอร์ที่มีป้าย `.addon_generator_release` · ไม่ทับงานผู้ใช้ในชุดเก่าถ้าไม่ใส่ `--force` · ไม่ลบ `AI\` ในชุด
  · เพิ่มโฟลเดอร์/ไฟล์ที่โปรแกรมต้องใช้ → เพิ่มใน `AGENT_PARTS` / `WEB_PARTS` ของ release.py ด้วย ไม่งั้นชุดแยกขาดไฟล์
- สนามทดลอง (เล่นได้ 3 มิติ): `web/v2/arena/` (main/world/view/hud/pack/audio.js + models/molang/vanilla/particles.js) เปิดจากปุ่ม 🎮 / F6 ใน v2 → แท็บใหม่ `/v2/arena/?project=`
  · ใช้ตัวจำลอง `validators/mock/server.mjs` ตัวเดียวกับตัวตรวจ (เสิร์ฟที่ `/mock/*.mjs`) — สนามตั้ง `globalThis.__GEN_ARENA` (hooks) ก่อน import
    ไม่มี hooks = พฤติกรรมเดิมทุกอย่าง (แก้ mock แล้วต้องรัน powers_test/presets_test/manual_spec_test ให้ผ่านเหมือนเดิม)
  · `three` = `web/vendor/three/` 0.186.1 (MIT, ออฟไลน์) · เกมเดินด้วย setInterval 20 tick/วิ แยกจาก rAF (แผงเบราว์เซอร์ซ่อน rAF ไม่ทำงาน)
  · ทดสอบในเบราว์เซอร์: `window.__arena` (sim, input, pending, draw()) — คลิก/คีย์ใส่ `pending` ให้ทำต้น tick
  · เฟส 1: โลกแบน y=60 · มอบของเกมเป็นกล่อง · พาร์ติเคิลของเกมประมาณสีจากชื่อ · เสียงในแพ็กเล่นจริง (ของเกม = เสียงสังเคราะห์)
  · เฟส 2: `models.js` geometry (1.12+ / เก่า 1.8 + สืบทอด, cube box/per-face uv, poly_mesh) → three.js ในพิกัดแบบ Blockbench (x กลับ, หมุน ZYX)
    แล้วหมุน 180° · อนิเมชัน/คอนโทรลเลอร์/เรนเดอร์คอนโทรลเลอร์ + Molang (`molang.js`) · แอตแทชเอเบิล = กระดูกชื่อเดียวกับเจ้าของ (หรือ `binding`) เกาะกระดูกเจ้าของ
    · ผู้เล่น = โครง humanoid + อนิเมชันผู้เล่นถอดจากของเกม (`vanilla.js`) + player.entity.json ของแพ็ก · มุมมองตา = โมเดลชุดที่ 2 ผูกกล้อง (คอ (0,24,0) = กล้อง) วาดฉากแยกทับบนสุด
    · มอบที่มี client_entity ในแพ็ก = โมเดลจริง (ไม่มี geometry → กล่องเดิม) · playAnimation / /playanimation (stop_expression, blend_out, controller)
    · พาร์ติเคิลแพ็กที่มีรูป = `particles.js` (uv/flipbook, ตัวปล่อย, แรงเร่ง) · รูปเฉพาะ .png · อนิเมชันของเกม (animation.player.*) ยังเล่นไม่ได้ → แจ้งในบันทึก
  · ทดสอบโมเดล: `python tests\make_arena_fixture.py` → โปรเจกต์ `_arena_models` · กล้องอิสระ: `__arena.view._three` (scene/camera/renderer) · `view.records` / `actorOf(e)`
- ทดสอบ v2 ในเบราว์เซอร์: ใช้โปรเจกต์ชื่อขึ้นต้น `_` เสมอ (autosave ค่าเริ่ม = หลังหยุดพิมพ์ 1 วิ → พิมพ์ทดสอบในโปรเจกต์จริงจะถูกบันทึก)

## ทดสอบ
- ไม่ใช้ AI: `python tests\manual_spec_test.py` (ต้อง error 0) · `python tests\presets_test.py` (ทุกความสามารถต้องมีผล) · `python tests\quick_test.py` (จับคู่ไฟล์) · `python tests\powers_test.py` (ทุกคำสั่ง + ทุกตัวเริ่ม + เหตุการณ์ + เซ็ต) · `python tests\ide_test.py` (v2: แก้เองไม่ถูกทับ นำเข้า schema Live Sync) · `python tests\rebuild.py <ชื่อโปรเจกต์>`
- ก่อนรันชุดทดสอบ AI: ปิดโปรแกรมกิน RAM (Roblox ฯลฯ) — โมเดล 20 GB ถูกสลับลงดิสก์แล้วเหลือ ~1 tok/s
- ใช้ AI: `python tests\run_tests.py [--rounds N] [--swap] [--only a,b]` → `tests/report.md`
- ความรู้: `agent\knowledge\indexer.py` / `extract_samples.py` / `extract_vanilla.py` / `extract_api.py`
