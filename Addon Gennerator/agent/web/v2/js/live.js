// 🔴 ดู AI เขียนสด — ระบบ AI 2 ตัว พิมพ์ทีละตัวในแท็บของใครของมัน (🧠 นักวางแผน / 🔍 ผู้ตรวจ)
// + ไฟล์ที่ช่างสร้างเขียน โผล่ในต้นไม้ทันที และ (ถ้าเปิดตามดู) เปิดให้ดูทีละไฟล์
const Live = {
  follow: store("live.follow") ?? true,   // ตามดู: สลับไปแท็บ AI / เปิดไฟล์ที่ถูกเขียนให้เอง
  streams: [],                            // ประวัติ (ล่าสุด 30 ครั้ง)
  cur: null, models: {}, queue: [], fresh: new Map(), treeTimer: null, round: 0,
};
const ROLE_LIVE = { planner: "🧠 นักวางแผน", reviewer: "🔍 ผู้ตรวจ", research: "🌐 ค้นคว้า" };
const liveRole = (role) => (ROLE_LIVE[role] ? role : "planner");

function liveModel(role = "planner") {
  role = liveRole(role);
  let m = Live.models[role];
  if (!m || m.isDisposed()) {
    m = monaco.editor.createModel(`// ${ROLE_LIVE[role]} — แท็บนี้โชว์สิ่งที่ AI ตัวนี้กำลังพิมพ์แบบสด ๆ (สั่งงานที่ 🧩 สร้าง › ให้ AI ออกแบบ)\n`, "json",
      monaco.Uri.parse(`aistream:///${role}.json`));
    Live.models[role] = m;
  }
  return m;
}

function openLiveTab(focus = true, role = Live.cur?.role || "planner") {
  role = liveRole(role);
  let tab = Ed.tabs.find((t) => t.live === role);
  if (!tab) {
    tab = { id: "ai-live-" + role, path: "", title: `${ROLE_LIVE[role]}เขียน`, kind: "text", live: role, model: liveModel(role), dirty: false };
    const i = Ed.tabs.findIndex((t) => t.live);             // แท็บ AI อยู่ติดกัน
    Ed.tabs.splice(i < 0 ? Ed.tabs.length : i + (role === "reviewer" ? 1 : 0), 0, tab);
  }
  if (focus) activate(tab); else renderTabs();
  return tab;
}

function setFollow(v) {
  Live.follow = v;
  store("live.follow", v);
  drawLiveButton();
  toast(v ? "👁 ตามดู AI: เปิด — สลับไปดูตอน AI พิมพ์ / เปิดไฟล์ที่ถูกเขียนให้เอง" : "👁 ตามดู AI: ปิด — AI ยังพิมพ์ในแท็บ 🔴 ได้ แต่ไม่สลับจอให้");
}
function drawLiveButton() {
  const b = $("#tb-live");
  if (!b) return;
  b.textContent = Live.follow ? "👁 ตามดู AI: เปิด" : "👁 ตามดู AI: ปิด";
  b.classList.toggle("on", Live.follow);
}

function liveAppend(role, text) {
  const m = liveModel(role);
  const line = m.getLineCount(), col = m.getLineMaxColumn(line);
  m.applyEdits([{ range: new monaco.Range(line, col, line, col), text }]);
  if (Ed.active?.live === liveRole(role) && Live.follow) Ed.editor.revealLine(m.getLineCount(), monaco.editor.ScrollType.Immediate);
}

function liveStatus() {
  const c = Live.cur;
  if (!c) return;
  const now = Date.now();
  const typing = (now - (c.tFirst || now)) / 1000;
  const rate = c.tFirst && typing > 0.5 ? Math.round(c.text.length / 3.2 / typing) : 0;
  $("#sb-busy").textContent = `🔴 ${ROLE_LIVE[c.role] || c.role} กำลังพิมพ์ · ${c.text.length.toLocaleString()} ตัวอักษร` +
    (rate ? ` · ~${rate} tok/s` : "") + ` · ${((now - c.t0) / 1000).toFixed(0)} วิ`;
}

function onLiveEvent(ev) {
  // เปิดหน้าเว็บใหม่ เซิร์ฟเวอร์ส่งเหตุการณ์ย้อนหลังมาให้ด้วย — ของเก่าไม่ต้องเล่นซ้ำ (ไม่สลับแท็บ / ไม่เปิดไฟล์)
  if (ev.t && ev.t < Live.since) return;
  if (ev.kind === "stream" && ev.text === "start") {
    Live.round++;
    const role = liveRole(ev.role);
    Live.cur = { role, model: ev.model, json: ev.json, text: "", t0: Date.now(), round: Live.round };
    const m = liveModel(role);
    m.setValue(`// ${ROLE_LIVE[role]} · ${ev.model} · ครั้งที่ ${Live.round} — กำลังพิมพ์… (สด · ครั้งแรกรอโหลดโมเดลสักครู่)\n`);
    monaco.editor.setModelLanguage(m, ev.json ? "json" : "markdown");
    openLiveTab(Live.follow, role);
    $("#sb-busy").textContent = `🔴 ${ROLE_LIVE[role]} เตรียมพิมพ์ (โหลดโมเดล ${ev.model})…`;
    return;
  }
  if (ev.kind === "token" && Live.cur) {
    if (!Live.cur.tFirst) Live.cur.tFirst = Date.now();
    Live.cur.text += ev.text;
    liveAppend(Live.cur.role, ev.text);
    liveStatus();
    return;
  }
  if (ev.kind === "stream" && ev.text === "end" && Live.cur) {
    const c = Live.cur;
    c.t1 = Date.now();
    c.tokens = ev.tokens;
    c.error = ev.error;
    const m = liveModel(c.role);
    const head = `// ${ROLE_LIVE[c.role]} · ${c.model} · ครั้งที่ ${c.round} — ${c.error ? "❌ " + c.error : `เสร็จ ✓ ${ev.tokens || "?"} token ใน ${ev.seconds ?? ((c.t1 - c.t0) / 1000).toFixed(1)} วิ`}`;
    m.applyEdits([{ range: new monaco.Range(1, 1, 1, m.getLineMaxColumn(1)), text: head }]);
    Live.streams.push(c);
    if (Live.streams.length > 30) Live.streams.shift();
    Live.cur = null;
    $("#sb-busy").textContent = "";
    renderTabs();
    return;
  }
  if (ev.kind === "file") {
    const path = String(ev.text || "").replace(/^เขียน\s+/, "").trim();
    if (!/^(BP|RP)\//.test(path)) return;
    Live.fresh.set(path, Date.now());
    if (Live.follow && isText(path) && !Live.queue.includes(path)) Live.queue.push(path);
    clearTimeout(Live.treeTimer);                       // ต้นไม้ไฟล์อัปเดตทันทีที่มีไฟล์ใหม่ (ไม่ต้องรอให้เสร็จทั้งหมด)
    Live.treeTimer = setTimeout(() => loadTree(), 250);
    return;
  }
  if (ev.kind === "status" && ["ok", "error", "idle"].includes(ev.text)) setTimeout(replayFiles, 700);
}

/** เปิดไฟล์ที่ช่างสร้างเขียน ทีละไฟล์ (เร็วเกินตาจะตามทัน เลยเว้นจังหวะให้ดู) — จบที่ไฟล์ไอเทม */
async function replayFiles() {
  if (!Live.queue.length || !Live.follow) { Live.queue = []; return; }
  const score = (p) => (/\/items\//.test(p) ? 4 : /\/entities\//.test(p) ? 3 : /pack_data/.test(p) ? 2 : /attachables|animations/.test(p) ? 1 : 0);
  const list = Live.queue.splice(0).filter((p) => App.tree.some((f) => f.path === p)).slice(0, 25).sort((a, b) => score(a) - score(b));
  for (const p of list) {
    if (!Live.follow) break;
    await openFile(p, { preview: true });
    $("#sb-busy").textContent = `👁 ไฟล์ที่เพิ่งเขียน: ${p}`;
    await sleep(420);
  }
  $("#sb-busy").textContent = "";
}

async function showLiveHistory() {
  if (!Live.streams.length) return toast("ยังไม่มีประวัติ — สั่ง AI สร้างก่อน");
  const rows = Live.streams.map((s, i) => `<button data-i="${i}" style="text-align:left">${ROLE_LIVE[s.role] || s.role} · ครั้งที่ ${s.round} · ${esc(s.model)}
    <span class="muted small">· ${s.text.length.toLocaleString()} ตัวอักษร · ${((s.t1 - s.t0) / 1000).toFixed(1)} วิ${s.error ? " · ❌" : ""}</span></button>`).reverse().join("");
  const done = modal("🔴 AI เขียนอะไรไปบ้าง (ประวัติ)", `<div class="btn-list">${rows}</div>`, [{ text: "ปิด", value: null }]);
  let pick = null;
  $("#modal-body").onclick = (e) => { const b = e.target.closest("[data-i]"); if (b) { pick = Live.streams[+b.dataset.i]; $("#modal-buttons button").click(); } };
  await done;
  $("#modal-body").onclick = null;
  if (!pick) return;
  const m = liveModel(pick.role);
  m.setValue(`// ${ROLE_LIVE[pick.role] || pick.role} · ${pick.model} · ครั้งที่ ${pick.round} (ย้อนดู)\n${pick.text}`);
  monaco.editor.setModelLanguage(m, pick.json ? "json" : "markdown");
  openLiveTab(true, pick.role);
}

function initLive() {
  Live.since = Date.now() / 1000 - 1;
  on("ev", onLiveEvent);
  drawLiveButton();
  $("#tb-live").onclick = () => setFollow(!Live.follow);
  $("#tb-live").oncontextmenu = (e) => {
    e.preventDefault();
    menu(e.clientX, e.clientY, [{ label: "🧠 เปิดแท็บนักวางแผนเขียน", run: () => openLiveTab(true, "planner") },
      { label: "🔍 เปิดแท็บผู้ตรวจเขียน", run: () => openLiveTab(true, "reviewer") },
      { label: "📜 ประวัติที่ AI เขียน", run: showLiveHistory },
      { label: Live.follow ? "ปิดตามดู" : "เปิดตามดู", run: () => setFollow(!Live.follow) }]);
  };
}
