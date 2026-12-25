// 🤖 AI ช่วยเขียน: แชทแผงขวา (รู้ไฟล์ที่เปิด + ปัญหา) · เดาโค้ดต่อแบบ Copilot (กด Tab รับ) — เปิด/ปิดได้ทั้งคู่
const Ai = { msgs: store("chat") || [], busy: false, ctrl: null, status: null, inlineReg: null };

function toggleChat(show) {
  const main = $("#main");
  const open = show ?? main.classList.contains("no-right");
  main.classList.toggle("no-right", !open);
  $("#right").classList.toggle("hidden", !open);
  $("#tb-ai").classList.toggle("on", open);
  if (open) { renderChat(); setTimeout(() => $("#chat-in")?.focus(), 30); }
}

function renderChat() {
  const box = $("#right");
  if (!Settings.ext.aiChat) {
    box.innerHTML = `<div class="side-head"><b>🤖 AI</b><button class="icon" onclick="toggleChat(false)">✕</button></div>
      <div class="side-sec muted">AI Chat ปิดอยู่ — เปิดได้ที่ 🧰 ส่วนเสริม</div>`;
    return;
  }
  const model = Ai.status?.chat_model || App.status?.config?.planner || "";
  box.innerHTML = `<div class="side-head"><b>🤖 AI ช่วยเขียนแอดออน</b><span class="muted" title="โมเดล">${esc(model)}</span>
      <button class="icon" title="ล้างแชท" onclick="Ai.msgs=[];store('chat',[]);renderChat()">🧹</button><button class="icon" onclick="toggleChat(false)">✕</button></div>
    <div class="chat-log" id="chat-log"></div>
    <div class="chat-foot">
      <div class="chat-ctx"><label><input type="checkbox" id="cx-file" checked> ไฟล์ที่เปิด</label><label><input type="checkbox" id="cx-sel" checked> ส่วนที่เลือก</label>
        <label><input type="checkbox" id="cx-pb" checked> ปัญหา</label></div>
      <textarea id="chat-in" rows="3" placeholder="ถามหรือสั่ง เช่น: ทำไมไอเทมนี้เป็นสีม่วงดำ / เขียนสคริปต์ให้ดาบนี้ยิงลูกไฟ / แก้ error ในไฟล์นี้  (Enter ส่ง · Shift+Enter ขึ้นบรรทัด)"></textarea>
      <div class="row" style="display:flex;gap:6px"><button id="chat-send" class="primary">ส่ง</button><button id="chat-stop" class="hidden">⏹ หยุด</button>
        <span class="muted small grow">${Ai.status && !Ai.status.ollama ? "⚠ Ollama ยังไม่เปิด — เปิดผ่าน start.bat" : "ทำงานในเครื่อง ไม่ส่งข้อมูลออกไปไหน"}</span></div></div>`;
  drawChat();
  const inp = $("#chat-in");
  inp.onkeydown = (e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); sendChat(); } };
  $("#chat-send").onclick = sendChat;
  $("#chat-stop").onclick = () => Ai.ctrl?.abort();
}

function mdToHtml(text) {
  // โค้ดบล็อก ```lang … ``` → กล่องโค้ด + ปุ่มแทรก
  const parts = [];
  let last = 0, n = 0;
  for (const m of text.matchAll(/```(\w*)\n?([\s\S]*?)(```|$)/g)) {
    parts.push(esc(text.slice(last, m.index)));
    const id = `cb${Date.now()}_${n++}`;
    Ai.blocks = Ai.blocks || {};
    Ai.blocks[id] = m[2];
    parts.push(`<pre>${esc(m[2])}</pre><div class="code-actions"><button data-cb="${id}" data-act="insert" title="แทรกที่เคอร์เซอร์ / แทนส่วนที่เลือก">⤵ แทรก</button>
      <button data-cb="${id}" data-act="replace" title="แทนเนื้อหาทั้งไฟล์ที่เปิด">⟲ แทนทั้งไฟล์</button><button data-cb="${id}" data-act="copy">📋 คัดลอก</button>
      <button data-cb="${id}" data-act="new" title="สร้างเป็นไฟล์ใหม่">📄 ไฟล์ใหม่</button></div>`);
    last = m.index + m[0].length;
  }
  parts.push(esc(text.slice(last)));
  return parts.join("");
}

function drawChat() {
  const log = $("#chat-log");
  if (!log) return;
  log.innerHTML = Ai.msgs.length ? Ai.msgs.map((m) => `<div class="msg ${m.role === "user" ? "user" : "ai"}">${m.role === "user" ? esc(m.content) : mdToHtml(m.content)}</div>`).join("")
    : `<div class="muted small">ตัวอย่างที่ถามได้:<br>• ไอเทมนี้ใส่แล้วมองไม่เห็นบนตัว ต้องแก้ตรงไหน<br>• เขียน animation controller ให้ท่าตีเล่นตอนกดตี<br>• อธิบายไฟล์นี้หน่อย<br>• เพิ่มสกิลวาร์ปในสคริปต์นี้<br><br>AI เห็นไฟล์ที่เปิดอยู่ + ปัญหาที่ตัวตรวจเจอ (ติ๊กออกได้ด้านล่าง)</div>`;
  log.scrollTop = 1e9;
  log.onclick = async (e) => {
    const b = e.target.closest("[data-cb]");
    if (!b) return;
    const code = Ai.blocks[b.dataset.cb];
    const act = b.dataset.act;
    if (act === "copy") { navigator.clipboard.writeText(code); return toast("คัดลอกแล้ว"); }
    if (act === "new") {
      const path = await ask("สร้างไฟล์จากโค้ดนี้", "path (เช่น BP/scripts/skill.js หรือ RP/animations/x.animation.json)", "BP/");
      if (!path) return;
      await api(P("/fs/" + path.split("/").map(enc).join("/")), { method: "PUT", body: code });
      await loadTree();
      return openFile(path, { preview: false });
    }
    const t = Ed.active;
    if (!t?.model) return toast("เปิดไฟล์ก่อน");
    const ed = Ed.editor;
    if (act === "replace") {
      ed.pushUndoStop();
      ed.executeEdits("ai", [{ range: t.model.getFullModelRange(), text: code }]);
    } else {
      const sel = ed.getSelection();
      ed.executeEdits("ai", [{ range: sel, text: code, forceMoveMarkers: true }]);
    }
    ed.pushUndoStop();
    ed.focus();
    toast("ใส่โค้ดแล้ว — Ctrl+Z ย้อนได้");
  };
}

async function sendChat(textArg) {
  const inp = $("#chat-in");
  const text = (textArg ?? inp?.value ?? "").trim();
  if (!text || Ai.busy) return;
  if (inp) inp.value = "";
  const t = Ed.active;
  const ctx = {};
  if (t?.model) {
    const sel = Ed.editor.getModel() === t.model ? Ed.editor.getSelection() : null;
    if ($("#cx-file")?.checked !== false) { ctx.path = t.path; ctx.content = t.model.getValue(); ctx.line = Ed.editor.getPosition()?.lineNumber; }
    if (sel && !sel.isEmpty() && $("#cx-sel")?.checked !== false) ctx.selection = t.model.getValueInRange(sel);
  }
  if ($("#cx-pb")?.checked !== false) ctx.problems = collectProblems().slice(0, 25).map((p) => `${p.path}${p.line ? ":" + p.line : ""} ${p.msg}`);
  Ai.msgs.push({ role: "user", content: text });
  const reply = { role: "assistant", content: "" };
  Ai.msgs.push(reply);
  drawChat();
  Ai.busy = true;
  $("#chat-send")?.classList.add("hidden");
  $("#chat-stop")?.classList.remove("hidden");
  Ai.ctrl = new AbortController();
  try {
    const r = await fetch("/api/ai/chat", { method: "POST", headers: { "Content-Type": "application/json" }, signal: Ai.ctrl.signal,
      body: JSON.stringify({ messages: Ai.msgs.slice(0, -1).slice(-12), context: ctx }) });
    const reader = r.body.getReader();
    const dec = new TextDecoder();
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      reply.content += dec.decode(value, { stream: true });
      const log = $("#chat-log");
      if (log) {
        const last = log.lastElementChild;
        if (last) last.innerHTML = mdToHtml(reply.content);
        log.scrollTop = 1e9;
      }
    }
  } catch (e) {
    if (e.name !== "AbortError") reply.content += `\n[ผิดพลาด: ${e.message}]`;
    else reply.content += "\n[หยุดแล้ว]";
  }
  Ai.busy = false;
  store("chat", Ai.msgs.slice(-40));
  drawChat();
  $("#chat-send")?.classList.remove("hidden");
  $("#chat-stop")?.classList.add("hidden");
}

/** ถาม AI เกี่ยวกับส่วนที่เลือก (คลิกขวาในตัวแก้ / Ctrl+L) */
function askAiAbout(prefix) {
  toggleChat(true);
  if (prefix) setTimeout(() => sendChat(prefix), 50);
}

/* ================= เดาโค้ดต่อแบบ Copilot ================= */
const Cp = { busy: 0, lastMs: 0, count: 0, accepted: 0, off: store("copilot.off") || {} };

async function refreshAiStatus() {
  try { Ai.status = await api("ide/assist"); } catch { Ai.status = null; }
  drawCopilotStatus();
  $("#sb-ollama").textContent = Ai.status?.ollama ? "● Ollama" : "○ Ollama ปิด";
  $("#sb-ollama").style.color = Ai.status?.ollama ? "var(--ok)" : "var(--dim)";
}

function drawCopilotStatus() {
  const el = $("#sb-ai");
  const on = Settings.ext.aiInline, ready = Ai.status?.assist_ready;
  const lang = Ed.active?.model?.getLanguageId();
  const offHere = lang && Cp.off[lang];
  el.textContent = !on ? "🤖 Copilot ปิด" : !ready ? "🤖 Copilot: ไม่มีโมเดล" : Cp.busy ? "🤖 Copilot …" : offHere ? `🤖 Copilot (ปิดใน ${lang})` : "🤖 Copilot";
  el.style.color = on && ready && !offHere ? "var(--ok)" : on ? "var(--warn)" : "";
  el.title = on && ready ? `เดาโค้ดต่อด้วย ${Ai.status.assist_model} · ล่าสุด ${Cp.lastMs} ms · เสนอ ${Cp.count} ครั้ง รับ ${Cp.accepted} ครั้ง — คลิกเพื่อตั้งค่า` : "คลิกเพื่อเปิด/ตั้งค่า";
}

function copilotMenu(e) {
  const lang = Ed.active?.model?.getLanguageId();
  menu(e.clientX, e.clientY - 150, [
    { label: Settings.ext.aiInline ? "⏸ ปิด Copilot (ทุกไฟล์)" : "▶ เปิด Copilot", run: () => { Settings.ext.aiInline = !Settings.ext.aiInline; saveSettings(); refreshAiStatus(); } },
    { label: lang ? (Cp.off[lang] ? `▶ เปิดใน ${lang}` : `⏸ ปิดเฉพาะ ${lang}`) : "(เปิดไฟล์ก่อน)", disabled: !lang,
      run: () => { Cp.off[lang] = !Cp.off[lang]; store("copilot.off", Cp.off); drawCopilotStatus(); } }, "-",
    { label: "✨ เดาตรงนี้เลย", key: "Alt+\\", run: () => Ed.editor.trigger("cp", "editor.action.inlineSuggest.trigger", {}) },
    { label: "✏️ สั่งแก้ด้วยคำพูด (inline chat)", key: "Ctrl+I", run: () => inlineEdit() },
    { label: "💬 แชท AI", key: "Ctrl+L", run: () => toggleChat(true) }, "-",
    { label: "⚙ เลือกโมเดล / ดาวน์โหลด", run: () => showView("settings") },
  ]);
}

/** ไฟล์ที่เปิดอยู่ในแท็บอื่น (แบบ Copilot ดู "แท็บข้างเคียง") — ไฟล์โฟลเดอร์เดียวกันก่อน */
function neighborFiles(path) {
  const dir = dirName(path);
  return Ed.tabs.filter((t) => t.model && t.path !== path && ext(t.path) === ext(path))
    .sort((a, b) => (dirName(b.path) === dir) - (dirName(a.path) === dir))
    .slice(0, 2).map((t) => ({ path: t.path, text: t.model.getValue().slice(0, 1800) }));
}

function registerInline() {
  const provider = {
    async provideInlineCompletions(model, pos, ctx, token) {
      const lang = model.getLanguageId();
      if (!Settings.ext.aiInline || !Ai.status?.assist_ready || Cp.off[lang]) return { items: [] };
      if (!["json", "javascript", "typescript"].includes(lang)) return { items: [] };
      const explicit = ctx.triggerKind === monaco.languages.InlineCompletionTriggerKind.Explicit;
      if (!explicit) {
        await sleep(280);                               // รอหยุดพิมพ์ครู่หนึ่ง (Copilot ก็รอแบบนี้)
        if (token.isCancellationRequested) return { items: [] };
      }
      const offset = model.getOffsetAt(pos);
      const text = model.getValue();
      const after = model.getLineContent(pos.lineNumber).slice(pos.column - 1);
      if (!explicit && after.trim() && !/^[)\]}"'`,;:\s]*$/.test(after)) return { items: [] };   // กลางคำ = ไม่เดา
      const ctl = new AbortController();
      token.onCancellationRequested(() => ctl.abort());
      Cp.busy++; drawCopilotStatus();
      try {
        const r = await fetch("/api/ai/complete", { method: "POST", signal: ctl.signal, headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ prefix: text.slice(Math.max(0, offset - 3500), offset), suffix: text.slice(offset, offset + 1200), lang,
            path: decodeURIComponent(model.uri.path.slice(1)), neighbors: neighborFiles(decodeURIComponent(model.uri.path.slice(1))),
            count: explicit ? 3 : 1, slug: App.slug }) }).then((x) => x.json());
        Cp.lastMs = r.ms || 0;
        if (token.isCancellationRequested || !r.items?.length) return { items: [] };
        Cp.count++;
        const range = new monaco.Range(pos.lineNumber, pos.column, pos.lineNumber, pos.column);
        return { items: r.items.map((t) => ({ insertText: t, range, command: { id: "studio.copilotAccepted", title: "" } })) };
      } catch { return { items: [] }; }
      finally { Cp.busy--; drawCopilotStatus(); }
    },
    freeInlineCompletions() { }, disposeInlineCompletions() { },
  };
  for (const lang of ["json", "javascript", "typescript"]) monaco.languages.registerInlineCompletionsProvider(lang, provider);
  monaco.editor.registerCommand("studio.copilotAccepted", () => { Cp.accepted++; drawCopilotStatus(); });
  const ed = Ed.editor, K = monaco.KeyMod, C = monaco.KeyCode;
  const visible = "inlineSuggestionVisible";
  ed.addAction({ id: "studio.aiSuggest", label: "Copilot: เดาโค้ดต่อจากตรงนี้", keybindings: [K.Alt | C.Backslash],
    run: (e) => { if (!Settings.ext.aiInline) toast("Copilot ปิดอยู่ — เปิดที่ 🤖 มุมขวาล่าง"); e.trigger("cp", "editor.action.inlineSuggest.trigger", {}); } });
  ed.addCommand(K.CtrlCmd | C.RightArrow, () => ed.trigger("cp", "editor.action.inlineSuggest.acceptNextWord", {}), visible);
  ed.addCommand(K.Alt | C.BracketRight, () => ed.trigger("cp", "editor.action.inlineSuggest.showNext", {}), visible);
  ed.addCommand(K.Alt | C.BracketLeft, () => ed.trigger("cp", "editor.action.inlineSuggest.showPrevious", {}), visible);
  ed.addAction({ id: "studio.aiEdit", label: "Copilot: สั่งแก้ด้วยคำพูด (inline chat)", keybindings: [K.CtrlCmd | C.KeyI],
    contextMenuGroupId: "0_ai", contextMenuOrder: 0, run: () => inlineEdit() });
  ed.addAction({ id: "studio.aiExplain", label: "AI: อธิบาย / แก้ส่วนที่เลือก", contextMenuGroupId: "0_ai", contextMenuOrder: 1,
    run: () => askAiAbout("อธิบายส่วนที่เลือกหน่อย ถ้ามีจุดผิดบอกวิธีแก้ด้วย") });
  ed.addAction({ id: "studio.aiFix", label: "AI: แก้ปัญหาในไฟล์นี้", contextMenuGroupId: "0_ai", contextMenuOrder: 2,
    run: () => askAiAbout("แก้ปัญหาทั้งหมดในไฟล์นี้ ส่งไฟล์ที่แก้แล้วมาทั้งไฟล์") });
  on("active", drawCopilotStatus);
  $("#sb-ai").onclick = copilotMenu;
}

/* ---------- Ctrl+I: สั่งแก้ด้วยคำพูด → AI พิมพ์ลงไฟล์ให้เห็นสด ๆ ---------- */
async function inlineEdit() {
  const ed = Ed.editor, t = Ed.active;
  if (!t?.model) return toast("เปิดไฟล์ก่อน");
  if (!Ai.status?.ollama) return toast("Ollama ยังไม่เปิด");
  const sel = ed.getSelection();
  const vis = ed.getScrolledVisiblePosition(sel.getStartPosition());
  const rect = $("#editor").getBoundingClientRect();
  const box = document.createElement("div");
  box.className = "inline-ask";
  box.style.left = Math.min(rect.left + (vis?.left || 40), innerWidth - 480) + "px";
  box.style.top = Math.max(rect.top + 4, rect.top + (vis?.top || 0) - 44) + "px";
  const smart = store("edit.smart") || false;
  box.innerHTML = `<span>✏️</span><input placeholder="${sel.isEmpty() ? "เขียนโค้ดอะไรตรงนี้? เช่น เพิ่มสกิลวาร์ปเมื่อกดย่อ" : "จะแก้ส่วนที่เลือกยังไง? เช่น เปลี่ยนเป็นลูกน้ำแข็ง ดาเมจ 10"}">
    <label class="small muted" title="ใช้ ${esc(Ai.status?.chat_model || "")} แทนตัวเล็ก — เก่งกว่า แต่ช้ากว่า (โหลดครั้งแรก ~20 วิ)"><input type="checkbox" id="ia-smart" ${smart ? "checked" : ""}> ตัวเก่ง</label>
    <span class="muted small">Enter · Esc</span>`;
  document.body.appendChild(box);
  const inp = $("input", box);
  inp.focus();
  let closing = false;
  const instr = await new Promise((res) => {
    inp.onkeydown = (e) => { if (e.key === "Enter") res(inp.value.trim()); if (e.key === "Escape") res(""); };
    inp.onblur = () => setTimeout(() => { if (!box.contains(document.activeElement) && !closing) res(""); }, 150);
  });
  closing = true;
  const useSmart = $("#ia-smart", box)?.checked;
  store("edit.smart", !!useSmart);
  box.remove();
  if (!instr) return ed.focus();
  const model = t.model;
  const original = model.getValueInRange(sel);
  const start = sel.getStartPosition();
  const before = model.getValueInRange(new monaco.Range(1, 1, start.lineNumber, start.column));
  const endPos = sel.getEndPosition();
  const last = model.getLineCount();
  const afterText = model.getValueInRange(new monaco.Range(endPos.lineNumber, endPos.column, last, model.getLineMaxColumn(last)));
  ed.pushUndoStop();
  let range = sel, written = "";
  const status = $("#sb-busy");
  status.textContent = `✏️ AI กำลังเขียนลงไฟล์… (Esc หยุด)`;
  const ctl = new AbortController();
  const esc_ = (e) => { if (e.key === "Escape") ctl.abort(); };
  document.addEventListener("keydown", esc_, true);
  const deco = ed.createDecorationsCollection([]);
  try {
    const r = await fetch("/api/ai/edit", { method: "POST", signal: ctl.signal, headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ instruction: instr, path: t.path, lang: model.getLanguageId(), selection: original, before: before.slice(-3000),
        after: afterText.slice(0, 1500), model: useSmart ? Ai.status?.chat_model : undefined }) });
    const reader = r.body.getReader(), dec = new TextDecoder();
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      const piece = dec.decode(value, { stream: true });
      if (piece.startsWith("\u0000ERROR")) throw new Error(piece.slice(7));
      written += piece;
      // วางแทนส่วนเดิมทุกท่อนที่ได้มา (เห็น AI พิมพ์ลงไฟล์สด ๆ)
      ed.executeEdits("ai-edit", [{ range, text: written }]);
      const endOff = model.getOffsetAt(range.getStartPosition()) + written.length;
      const endP = model.getPositionAt(endOff);
      range = new monaco.Range(start.lineNumber, start.column, endP.lineNumber, endP.column);
      deco.set([{ range, options: { className: "ai-writing", isWholeLine: false } }]);
      ed.revealPositionInCenterIfOutsideViewport(endP);
    }
    // ส่วนที่เลือกไม่ได้ลงท้ายด้วยขึ้นบรรทัด → ไม่เอาบรรทัดว่างเกินมาท้าย
    const tidy = /\n\s*$/.test(original) ? written : written.replace(/\s+$/, "");
    if (tidy !== written) ed.executeEdits("ai-edit", [{ range, text: tidy }]);
    ed.pushUndoStop();
    toast("✏️ AI แก้เสร็จ — Ctrl+Z ย้อนกลับได้ทั้งก้อน");
  } catch (e) {
    if (e.name === "AbortError") toast("หยุดแล้ว (เก็บส่วนที่เขียนไว้ — Ctrl+Z ย้อน)");
    else { ed.executeEdits("ai-edit", [{ range, text: original }]); toast("❌ " + e.message, 5000); }
  } finally {
    document.removeEventListener("keydown", esc_, true);
    deco.clear();
    status.textContent = "";
    ed.focus();
  }
}

async function renderAiSettings() {
  await refreshAiStatus();
  const box = $("#set-ai");
  if (!box) return;
  const s = Ai.status;
  if (!s?.ollama) { box.innerHTML = "⚠ Ollama ยังไม่เปิด — เปิดโปรแกรมผ่าน start.bat แล้ว AI จะใช้ได้"; return; }
  const opts = (cur) => s.models.map((m) => `<option ${m === cur ? "selected" : ""}>${esc(m)}</option>`).join("");
  box.innerHTML = `<div class="set-row"><label>💬 โมเดลแชท (Ctrl+L)</label><select id="ai-chat-m">${opts(s.chat_model)}</select></div>
    <div class="set-row"><label>🤖 โมเดล Copilot (เดาโค้ดต่อ)</label><select id="ai-inline-m">${s.assist_ready ? "" : `<option>${esc(s.assist_model)} (ยังไม่มี)</option>`}${opts(s.assist_model)}</select>
      <span class="muted">${s.assist_ready ? "✓ พร้อม · ตัวเล็กเร็ว ~0.3-0.5 วิ" : "ยังไม่มีโมเดลนี้"}</span></div>
    <div class="set-row"><label>✏️ โมเดลสั่งแก้ (Ctrl+I)</label><select id="ai-edit-m">${opts(s.edit_model)}</select>
      <span class="muted">ตัวเล็ก = เร็ว · ตัว 35B = เก่งกว่าแต่โหลด ~20 วิแรก</span></div>
    <div class="set-row"><label>⬇ ดาวน์โหลดโมเดล (Ollama)</label><div class="row"><input id="ai-pull" placeholder="เช่น qwen2.5-coder:1.5b" style="flex:1"><button id="ai-pull-b">โหลด</button></div>
      <span id="ai-pull-msg" class="muted"></span></div>`;
  $("#ai-chat-m").onchange = (e) => post("config", { chat_model: e.target.value }).then(refreshAiStatus);
  $("#ai-inline-m").onchange = (e) => post("config", { assist_model: e.target.value.replace(/ \(.*$/, "") }).then(renderAiSettings);
  $("#ai-edit-m").onchange = (e) => post("config", { edit_model: e.target.value }).then(refreshAiStatus);
  $("#ai-pull-b").onclick = async () => {
    const m = $("#ai-pull").value.trim();
    if (!m || !await confirmBox("ดาวน์โหลดโมเดล?", `<p>โหลด <b>${esc(m)}</b> จาก ollama.com เข้า E:\\Addon Gennerator\\AI (ขนาดตามโมเดล)</p>`, "โหลด")) return;
    const msg = $("#ai-pull-msg");
    const r = await fetch("/api/ai/pull", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ model: m }) });
    const reader = r.body.getReader(), dec = new TextDecoder();
    for (;;) { const { value, done } = await reader.read(); if (done) break; const t = dec.decode(value).trim().split("\n").pop(); if (msg) msg.textContent = t; }
    renderAiSettings();
  };
}
