# MCSim — เครื่องจำลอง Minecraft Bedrock (มือถือ) สำหรับทดสอบแอดออน

รันแอดออน Minecraft Bedrock บนคอมโดยไม่ต้องเปิดเกม เพื่อดูว่า **สคริปต์ทำงานไหม พังตรงไหน และ log ออกมาว่าอะไร**

ระบบนี้ไม่ใช่โปรแกรมเลียนแบบกราฟิกของเกม แต่เป็นการจำลอง **สภาพแวดล้อมที่แอดออนมองเห็น** —
โลก บล็อก เอนทิตี ผู้เล่น ฟอร์ม UI อีเวนต์ และ tick loop 20 TPS — แล้วรันสคริปต์ `@minecraft/server`
ของคุณจริง ๆ บนนั้น

```
โฟลเดอร์แอดออน / .mcaddon
        │
        ├── ตรวจไฟล์ (manifest, JSON, เท็กซ์เจอร์, import)   → mcsim validate
        ├── รันในโลกจำลอง เก็บ log                          → mcsim run
        ├── รัน scenario แล้วบอกผ่าน/ไม่ผ่าน                 → mcsim test
        └── หน้าจอมือถือให้กดทดสอบเอง                        → mcsim serve
```

---

## ติดตั้ง

ต้องมี **Node.js 20.10 ขึ้นไป** อย่างเดียว ไม่มี dependency อื่นเลย

```bash
node --version
```

ไม่ต้อง `npm install` — ระบบใช้แต่ของที่มากับ Node

---

## ใช้งานเร็ว ๆ

ลองกับแอดออนตัวอย่างที่แถมมาให้ก่อน:

```bash
node bin/mcsim.js validate examples/sample_addon
```

```bash
node bin/mcsim.js run examples/sample_addon --ticks 200
```

```bash
node bin/mcsim.js serve examples/sample_addon
```

แล้วเปิดเบราว์เซอร์ไป `http://127.0.0.1:8123`

พอใช้กับแอดออนของตัวเอง ก็เปลี่ยน path เป็นโฟลเดอร์แอดออนของคุณ หรือไฟล์ `.mcaddon` / `.mcpack` ตรง ๆ:

```bash
node bin/mcsim.js run "C:\Users\Admin\Downloads\myaddon.mcaddon" --ticks 300
```

---

## 4 คำสั่งหลัก

### 1. `validate` — ตรวจไฟล์โดยไม่ต้องรัน

จับพวกที่ทำให้ "แอดออนไม่ขึ้นในเกม" ตั้งแต่ยังไม่เข้าโลก:

| ตรวจอะไร | ตัวอย่างที่จับได้ |
|---|---|
| manifest | ไม่มี `min_engine_version`, UUID ซ้ำกับ header, `version` ไม่ใช่ `[1,0,0]` |
| UUID | UUID ซ้ำข้ามแพ็ก (เกมจะโหลดแค่อันเดียว) |
| dependency | BP อ้างถึง RP ที่ไม่ได้ใส่มาด้วย |
| JSON | comma เกิน / วงเล็บไม่ปิด พร้อมบอกบรรทัด |
| entity/item/block | ไม่มี `identifier`, ใช้ namespace `minecraft:` ทับของเดิม, id ซ้ำ |
| เท็กซ์เจอร์ | `item_texture.json` ชี้ไปไฟล์ที่ไม่มีจริง (พลาดบ่อยบน Android เพราะแยกตัวพิมพ์เล็กใหญ่) |
| ภาษา | ไม่มี `item.<id>` / `tile.<id>.name` ใน `.lang` |
| สคริปต์ | syntax error, `import "./utils"` ลืม `.js`, import โมดูลที่ไม่ได้ประกาศใน manifest, ใช้ `setTimeout` / `fetch` / `localStorage` ที่ Bedrock ไม่มี |

```bash
node bin/mcsim.js validate examples/broken_addon
```

`examples/broken_addon` คือแพ็กที่จงใจทำพังไว้ ลองรันดูจะเห็นว่าจับได้ 10 ข้อ

### 2. `run` — โหลดเข้าโลกจำลองแล้วเก็บ log

```bash
node bin/mcsim.js run ./MyAddon --ticks 400 --players Steve,Alex --level debug
```

จะได้:

- log ทุกอย่างที่สคริปต์พิมพ์ (`console.log`, `world.sendMessage`, `player.sendMessage`, title, actionbar)
- error พร้อม stack trace ตอนสคริปต์พัง (ทั้งตอนโหลด และตอนอยู่ใน event handler)
- คำเตือนเมื่อ handler หรือ tick ใช้เวลาเกิน 50ms (บนมือถือจะกระตุก)
- สรุปท้ายว่า subscribe event อะไรไว้บ้าง และตัดสินว่า "รันได้" หรือ "มีปัญหา"

log ฉบับเต็มเก็บเป็น JSONL ที่ `.mcsim/logs/<เวลา>.jsonl` (เปลี่ยนได้ด้วย `--log`)

### 3. `test` — ตอบคำถามว่า "แอดออนใช้งานได้ไหม" เป็นผ่าน/ไม่ผ่าน

เขียน scenario เป็น JSON บอกว่าผู้เล่นทำอะไรบ้าง แล้วคาดหวังผลอะไร

```bash
node bin/mcsim.js test examples/sample_addon --scenario scenarios
```

exit code เป็น `0` เมื่อผ่านทั้งหมด → เอาไปต่อกับ CI ได้เลย
ใส่ `--report result.json` เพื่อเขียนผลเป็นไฟล์

### 4. `serve` — หน้าจอมือถือให้กดทดสอบเอง

```bash
node bin/mcsim.js serve ./MyAddon --port 8123
```

หน้าเว็บจะมี:

- **จอมือถือจำลอง** — แชท, actionbar, title, hotbar, เลือดผู้เล่น และ **ฟอร์ม UI ของจริง** (ActionForm / ModalForm / MessageForm) ที่กดตอบได้
- **ปุ่มสัมผัส** USE / BREAK / PLACE / SNEAK และ D-pad เดินไปมา
- **ช่องส่งอินพุต** แชท, `/command`, `scriptevent`, ให้ไอเทม, วาง/ทุบบล็อกที่พิกัดใด ๆ, สปอว์น/ตีมอบ
- **คอนโซล log** สด ๆ กรองตามระดับและค้นหาข้อความได้ กดดาวน์โหลดเป็น `.jsonl` ได้
- **แท็บสถานะ** ผู้เล่น / เอนทิตี / event ที่สคริปต์ดักไว้ / dynamic property + scoreboard

---

## เขียน scenario

ไฟล์ JSON หนึ่งไฟล์ = หนึ่งการทดสอบ เก็บไว้ในโฟลเดอร์ `scenarios/`

```json
{
  "name": "ทดสอบคำสั่ง !kit",
  "players": [{ "name": "Steve", "gameMode": "survival" }],
  "steps": [
    { "wait": 5 },
    { "action": "chat", "player": "Steve", "message": "!kit", "settle": 5 },
    { "action": "setHeldItem", "player": "Steve", "item": "mcsim:magic_wand" },
    { "action": "useItem", "player": "Steve", "settle": 3 }
  ],
  "duration": 60,
  "expect": {
    "noErrors": true,
    "logContains": ["ได้รับชุดเริ่มต้นแล้ว"],
    "playerTags": { "Steve": ["got_kit"] },
    "scoreboard": { "demo_uses": { "Steve": 1 } }
  }
}
```

**action ที่ใช้ได้**

| action | ทำอะไร |
|---|---|
| `chat` | ผู้เล่นพิมพ์แชท (ยิง `beforeEvents.chatSend` → `afterEvents.chatSend`) |
| `command` | รัน `/command` ในฐานะผู้เล่นหรือ server |
| `scriptEvent` | ยิง `/scriptevent <id> <message>` |
| `useItem` / `useItemOnBlock` | ใช้ไอเทมในอากาศ / ใช้กับบล็อก |
| `breakBlock` / `placeBlock` / `hitBlock` | ทุบ / วาง / ต่อยบล็อก |
| `attack` / `interactEntity` | ตี / กดใส่มอบ |
| `giveItem` / `setHeldItem` | ใส่ของในกระเป๋า / ให้ถือในมือ |
| `spawnEntity` / `setBlock` | จัดฉากโลก |
| `move` / `sneak` / `setGameMode` | ขยับตัว / ย่อ / เปลี่ยนโหมด |
| `join` / `leave` | ผู้เล่นเข้า-ออกเกม |
| `queueFormAnswer` | คิวคำตอบของฟอร์มไว้ล่วงหน้า (ใช้เทสต์ UI) |
| `answerForm` | ตอบฟอร์มที่ค้างอยู่ตอนนี้ |
| `setTime` / `setWeather` / `log` | จัดสภาพแวดล้อม / เขียนหมายเหตุลง log |

ทุก step ใส่ `"wait": n` (รอ n tick ก่อนทำ), `"at": n` (ทำที่ tick ที่ n) หรือ `"settle": n` (รอ n tick หลังทำ) ได้

**เงื่อนไขใน `expect`**

`noErrors`, `noWarnings`, `scriptLoaded`, `logContains`, `logNotContains`, `logMatches` (regex),
`eventsSubscribed`, `scoreboard`, `worldDynamicProperties`, `playerTags`, `playerInventory`,
`blocks`, `entityExists`, `entityCount`, `maxHandlerErrors`

ใส่ `"assert"` ใน step กลาง ๆ ก็ได้ ถ้าอยากเช็คระหว่างทาง

---

## รองรับอะไรบ้าง

**โมดูลที่ import ได้** (เหมือนในเกม — อย่างอื่น import แล้ว error)

`@minecraft/server`, `@minecraft/server-ui`, `@minecraft/server-net`*, `@minecraft/server-admin`*,
`@minecraft/server-gametest`*, `@minecraft/debug-utilities`*, `@minecraft/math`
(\* = เป็น stub ที่ log บอกว่าไม่ทำงานบนมือถือ)

**ของที่จำลองครบพอใช้งานจริง**

- `world` — dimension ทั้ง 3, บล็อก, เอนทิตี, ผู้เล่น, scoreboard, dynamic property, เวลา, อากาศ, gamerule
- `system` — `run`, `runTimeout`, `runInterval`, `clearRun`, `runJob`, `waitTicks`, `currentTick`
- อีเวนต์ world/system ทั้ง before และ after (รวมการ `cancel` ใน before event)
- `Player` — `sendMessage`, `onScreenDisplay`, inventory, equipment, tag, effect, gamemode, XP
- `ItemStack` / `Container` / `ContainerSlot` / `Block` / `BlockPermutation`
- `@minecraft/server-ui` ครบทั้ง 3 ฟอร์ม พร้อมตอบผ่านหน้าเว็บหรือ scenario
- `runCommand` — say, tell, tellraw, title, give, summon, tp, setblock, fill, scoreboard, tag, effect, gamemode, time, weather, execute, function, scriptevent ฯลฯ พร้อม selector `@a @e @p @s @r[...]`
- custom component (`minecraft:custom_components`) และคำสั่งที่ลงทะเบียนผ่าน `system.beforeEvents.startup`

**ของที่ยังไม่จำลอง** — ฟิสิกส์, pathfinding ของมอบ, loot table, crafting/recipe, redstone,
structure, การเรนเดอร์จริง และ `minecraft:` component ฝั่ง data-driven ส่วนใหญ่
คำสั่งที่ไม่รู้จักจะขึ้น warning ว่า "MCSim ไม่จำลองคำสั่งนี้" แทนที่จะแกล้งว่าสำเร็จ

---

## ตัวเลือกบรรทัดคำสั่ง

| ตัวเลือก | ความหมาย |
|---|---|
| `--ticks N` | รันกี่ tick (20 tick = 1 วินาที) ค่าเริ่มต้น 100 |
| `--tps N` | ความเร็ว tick loop ของ `serve` ค่าเริ่มต้น 20 |
| `--players a,b` | ชื่อผู้เล่นที่ให้เข้าเกม |
| `--scenario S` | ไฟล์ `.json` หรือโฟลเดอร์ scenario |
| `--port P` | พอร์ต dashboard |
| `--log FILE` | ที่เก็บ log JSONL |
| `--report FILE` | เขียนผลตรวจ/ผลเทสต์เป็น JSON |
| `--level L` | `trace` / `debug` / `info` / `warn` / `error` |
| `--auto-forms` | ตอบฟอร์มอัตโนมัติ (เลือกปุ่มแรก) ตอนรัน headless |
| `--no-validate` | ข้ามการตรวจไฟล์ก่อนรัน |
| `--quiet` / `--no-color` | ไม่พิมพ์ลงจอ / ปิดสี |

---

## โครงสร้างโปรเจกต์

```
bin/mcsim.js            จุดเริ่ม (เปิด --experimental-vm-modules ให้อัตโนมัติ)
src/cli.js              4 คำสั่ง: validate / run / test / serve
src/logger.js           บัสรวม log → จอ, ไฟล์ JSONL, dashboard
src/pack/loader.js      หาและอ่านแพ็ก (โฟลเดอร์ หรือ .mcaddon/.mcpack)
src/util/zip.js         ตัวอ่าน zip แบบไม่ง้อ dependency
src/validate/index.js   กฎตรวจไฟล์ทั้งหมด
src/runtime/
  engine.js             ตัวจำลอง + แอ็กชันของผู้เล่น
  sandbox.js            รันสคริปต์เป็น ES module ใน vm ที่ global เหมือน Bedrock
  world.js              World / Dimension / Scoreboard
  entity.js, player.js  Entity / Player และ component
  blocks.js, items.js   Block / BlockPermutation / ItemStack / Container
  system.js             ตัวจัดคิว tick (run / runInterval / runJob)
  commands.js           ตัวแปลคำสั่ง /... พร้อม selector
  events.js             EventSignal + รายชื่ออีเวนต์
  forms.js              ตัวจัดการฟอร์ม UI
  api/                  หน้าตาโมดูล @minecraft/*
src/scenario/runner.js  ตัวรัน scenario + ตัวตรวจเงื่อนไข
src/server/dashboard.js เว็บเซิร์ฟเวอร์ + SSE
web/                    หน้า dashboard (จอมือถือ + คอนโซล log)
examples/sample_addon   แอดออนตัวอย่างที่ทำงานได้
examples/broken_addon   แอดออนที่จงใจพัง ไว้ดูว่าระบบจับอะไรได้
scenarios/              ตัวอย่าง scenario
```

---

## ข้อควรรู้

- ผลจาก MCSim ใช้ **คัดกรอง** ปัญหาได้เร็วมาก แต่ยังต้องทดสอบในเกมจริงก่อนปล่อย เพราะส่วนที่เป็น
  data-driven (โมเดล, แอนิเมชัน, loot, recipe, พฤติกรรมมอบ) ไม่ได้จำลอง
- เวลาที่สคริปต์เรียก API ที่ MCSim ยังไม่รองรับ ระบบจะ **โยน error หรือขึ้น warning** ไม่ปล่อยผ่านเงียบ ๆ
  เพื่อไม่ให้เทสต์ผ่านด้วยเหตุผลผิด ๆ
- `.mcsim/` เก็บ log อย่างเดียว ลบทิ้งได้ตลอด
