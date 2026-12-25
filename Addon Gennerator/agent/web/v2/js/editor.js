// ตัวแก้โค้ด (Monaco = ตัวเดียวกับใน VS Code) + แท็บ + เปิด/บันทึก + schema + typings + ส่วนเสริมที่ทำงานในตัวแก้
const Ed = { editor: null, tabs: [], active: null, schemaMap: new Map(), lens: [], typingsLoaded: false };

function defineTheme() {
  monaco.editor.defineTheme("moonveil-navy", {
    base: "vs-dark", inherit: true,
    rules: [
      { token: "string.key.json", foreground: "8AB4FF" }, { token: "string.value.json", foreground: "F0C674" },
      { token: "number", foreground: "B5E3A8" }, { token: "keyword", foreground: "C792EA" }, { token: "keyword.json", foreground: "C792EA" },
      { token: "comment", foreground: "4E6A94", fontStyle: "italic" }, { token: "delimiter", foreground: "7D91B3" },
      { token: "string", foreground: "F0C674" }, { token: "type", foreground: "5EEAD4" }, { token: "identifier", foreground: "D7E3F7" },
    ],
    colors: {
      "editor.background": "#0C1526", "editor.foreground": "#D7E3F7", "editor.lineHighlightBackground": "#101D33",
      "editor.lineHighlightBorder": "#00000000", "editorLineNumber.foreground": "#34476A", "editorLineNumber.activeForeground": "#8FB4FF",
      "editor.selectionBackground": "#1E3A6D", "editor.inactiveSelectionBackground": "#172C52", "editorCursor.foreground": "#60A5FA",
      "editorIndentGuide.background1": "#16233A", "editorIndentGuide.activeBackground1": "#2A4170", "editorWhitespace.foreground": "#1F3050",
      "editorWidget.background": "#0E1729", "editorWidget.border": "#243759", "editorSuggestWidget.background": "#0E1729",
      "editorSuggestWidget.border": "#243759", "editorSuggestWidget.selectedBackground": "#16305A", "editorSuggestWidget.highlightForeground": "#60A5FA",
      "editorHoverWidget.background": "#0E1729", "editorHoverWidget.border": "#243759", "editorGutter.background": "#0C1526",
      "minimap.background": "#0A1222", "scrollbarSlider.background": "#1D2C4A88", "scrollbarSlider.hoverBackground": "#2A4170AA",
      "editorBracketMatch.background": "#1E3A6D", "editorBracketMatch.border": "#3B82F6", "editorError.foreground": "#F87171",
      "editorWarning.foreground": "#FBBF24", "editorInfo.foreground": "#7DD3FC", "editorGhostText.foreground": "#5B7299",
      "editorStickyScroll.background": "#0C1526", "input.background": "#05080F", "focusBorder": "#3B82F6", "list.hoverBackground": "#13213A",
      "list.activeSelectionBackground": "#16305A", "quickInput.background": "#0A1120", "peekViewEditor.background": "#0A1222",
      "editorBracketHighlight.foreground1": "#F0C674", "editorBracketHighlight.foreground2": "#C792EA", "editorBracketHighlight.foreground3": "#60A5FA",
    },
  });
}

function editorOptions() {
  return {
    theme: "moonveil-navy", automaticLayout: true, fontSize: Settings.fontSize, tabSize: Settings.tabSize, insertSpaces: true,
    wordWrap: Settings.wordWrap, minimap: { enabled: Settings.minimap }, stickyScroll: { enabled: Settings.stickyScroll },
    lineNumbers: Settings.lineNumbers, renderWhitespace: Settings.renderWhitespace, smoothScrolling: Settings.smoothScroll,
    cursorBlinking: Settings.cursorBlinking, cursorSmoothCaretAnimation: "on", fontFamily: "'Cascadia Code', Consolas, monospace",
    fontLigatures: Settings.fontLigatures, bracketPairColorization: { enabled: Settings.ext.bracketColors },
    guides: { indentation: Settings.ext.indentGuides, bracketPairs: Settings.ext.bracketColors ? "active" : false },
    autoClosingBrackets: "always", autoClosingQuotes: "always", autoIndent: "full", formatOnPaste: Settings.formatOnPaste,
    linkedEditing: Settings.ext.autoRenameTag, suggest: { showWords: false, preview: true }, quickSuggestions: { strings: true, other: true, comments: false },
    inlineSuggest: { enabled: true, showToolbar: "onHover", keepOnBlur: false }, scrollBeyondLastLine: false, padding: { top: 6 }, mouseWheelZoom: true, fixedOverflowWidgets: true,
    "semanticHighlighting.enabled": true, folding: true, showFoldingControls: "mouseover", renderLineHighlight: "all",
  };
}

async function initEditor() {
  defineTheme();
  Ed.editor = monaco.editor.create($("#editor"), { ...editorOptions(), model: null });
  const J = monaco.languages.json.jsonDefaults;
  J.setModeConfiguration({ ...J.modeConfiguration, completionItems: true, hovers: true, documentSymbols: true, colors: true, foldingRanges: true, diagnostics: true, selectionRanges: true });
  applyJsonSchemas();
  setupScripts();
  registerIntellisense();
  registerEditorExtras();

  const ed = Ed.editor;
  ed.onDidChangeCursorPosition((e) => {
    $("#sb-pos").textContent = `Ln ${e.position.lineNumber}, Col ${e.position.column}`;
  });
  ed.onDidChangeModelContent(() => {
    const t = Ed.active;
    if (!t || t.model !== ed.getModel() || t.live) return;
    const dirty = t.model.getAlternativeVersionId() !== t.savedVersion;
    if (dirty !== t.dirty) { t.dirty = dirty; renderTabs(); }
    if (t.path.endsWith(".json")) scheduleSchema(t);
    if (dirty && Settings.autoSave === "afterDelay") {
      clearTimeout(t.autoTimer);
      t.autoTimer = setTimeout(() => saveTab(t, { auto: true }), Settings.autoSaveDelay);
    }
  });
  ed.onDidBlurEditorText(() => { if (Settings.autoSave === "onFocusChange") saveAll({ auto: true }); });
  monaco.editor.onDidChangeMarkers(() => { renderLens(); emit("markers"); });
  // Ctrl+S ในตัวแก้ (ปุ่มนอกตัวแก้จับที่ app.js)
  ed.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyCode.KeyS, () => saveTab(Ed.active));
  ed.addAction({ id: "studio.formatSave", label: "บันทึก + จัดรูปแบบ", keybindings: [monaco.KeyMod.CtrlCmd | monaco.KeyMod.Shift | monaco.KeyCode.KeyS],
    run: async () => { await ed.getAction("editor.action.formatDocument")?.run(); saveTab(Ed.active); } });
  on("settings", () => { ed.updateOptions(editorOptions()); applyJsonSchemas(); setupScripts(); renderLens(); });
  window.addEventListener("blur", () => { if (Settings.autoSave === "onWindowChange" || Settings.ext.autoSaveWindow) saveAll({ auto: true }); });
  document.addEventListener("visibilitychange", () => { if (document.hidden && Settings.ext.autoSaveWindow) saveAll({ auto: true }); });
  window.addEventListener("beforeunload", (e) => { if (Ed.tabs.some((t) => t.dirty)) { e.preventDefault(); e.returnValue = ""; } });
}

/* ---------- schema ตามชนิดไฟล์ (อัปเดตเมื่อ format_version เปลี่ยน) ---------- */
function applyJsonSchemas() {
  const schemas = [];
  if (Settings.ext.schema) {
    for (const [uri, url] of Ed.schemaMap) if (url) schemas.push({ uri: url, fileMatch: [uri] });
  }
  monaco.languages.json.jsonDefaults.setDiagnosticsOptions({
    validate: true, allowComments: true, trailingCommas: "ignore", enableSchemaRequest: true, schemaRequest: "warning",
    schemaValidation: Settings.ext.schema ? "warning" : "ignore", comments: "ignore", schemas,
  });
}
function scheduleSchema(tab) {
  clearTimeout(tab.schemaTimer);
  tab.schemaTimer = setTimeout(() => updateSchema(tab), 500);
}
function updateSchema(tab) {
  if (!tab.model || !tab.path.endsWith(".json")) return;
  const { kind, fv } = detectKind(tab.path, tab.model.getValue());
  tab.schemaKind = kind;
  const url = schemaUrl(kind, fv);
  const key = tab.model.uri.toString();
  if (Ed.schemaMap.get(key) !== url) {
    Ed.schemaMap.set(key, url);
    applyJsonSchemas();
  }
  if (Ed.active === tab) showStatus(tab);
}

/* ---------- สคริปต์: typings ของ @minecraft/* ให้เติมคำแบบ VS Code ---------- */
async function setupScripts() {
  const T = monaco.languages.typescript;
  const opts = { target: T.ScriptTarget.ES2020, module: T.ModuleKind.ESNext, moduleResolution: T.ModuleResolutionKind.NodeJs,
    allowJs: true, checkJs: Settings.checkJs && Settings.ext.scriptTypes, allowNonTsExtensions: true, noEmit: true,
    lib: ["es2020"], strict: false, noImplicitAny: false };
  T.javascriptDefaults.setCompilerOptions(opts);
  T.typescriptDefaults.setCompilerOptions(opts);
  T.javascriptDefaults.setDiagnosticsOptions({ noSemanticValidation: !Settings.checkJs, noSyntaxValidation: false, noSuggestionDiagnostics: true,
    diagnosticCodesToIgnore: [2307, 7016, 80001, 80006] });
  if (Ed.typingsLoaded || !Settings.ext.scriptTypes) return;
  // ของที่มีในสคริปต์ของเกมโดยไม่ต้อง import (Bedrock มี console แต่ไม่มี DOM/setTimeout)
  const globals = `declare var console: { log(...a: any[]): void; warn(...a: any[]): void; error(...a: any[]): void; info(...a: any[]): void; };`;
  T.javascriptDefaults.addExtraLib(globals, "file:///node_modules/@types/bedrock-globals/index.d.ts");
  T.typescriptDefaults.addExtraLib(globals, "file:///node_modules/@types/bedrock-globals/index.d.ts");
  try {
    const libs = await api("ide/typings");
    for (const [name, lib] of Object.entries(libs)) {
      const uri = `file:///node_modules/${name}/index.d.ts`;
      T.javascriptDefaults.addExtraLib(lib.text, uri);
      T.typescriptDefaults.addExtraLib(lib.text, uri);
      T.javascriptDefaults.addExtraLib(JSON.stringify({ name, version: lib.version, types: "index.d.ts" }), `file:///node_modules/${name}/package.json`);
    }
    Ed.typingsLoaded = true;
    emit("output", { kind: "ok", text: `โหลด typings: ${Object.entries(libs).map(([n, l]) => `${n} ${l.version}`).join(" · ")} — เติมคำในสคริปต์ได้แบบ VS Code` });
  } catch (e) { console.warn("typings", e); }
}

/* ---------- ส่วนเสริมในตัวแก้: Error Lens · Auto Comment Blocks · Auto Close Tag ---------- */
function registerEditorExtras() {
  // Auto Comment Blocks: พิมพ์ /** แล้ว Enter → กล่องคอมเมนต์ JSDoc
  const doc = {
    onEnterRules: [
      { beforeText: /^\s*\/\*\*(?!\/)([^*]|\*(?!\/))*$/, afterText: /^\s*\*\/$/, action: { indentAction: monaco.languages.IndentAction.IndentOutdent, appendText: " * " } },
      { beforeText: /^\s*\/\*\*(?!\/)([^*]|\*(?!\/))*$/, action: { indentAction: monaco.languages.IndentAction.None, appendText: " * " } },
      { beforeText: /^(\t|( {2})*) \*( ([^*]|\*(?!\/))*)?$/, action: { indentAction: monaco.languages.IndentAction.None, appendText: "* " } },
      { beforeText: /^(\t|( {2})*) \*\/\s*$/, action: { indentAction: monaco.languages.IndentAction.None, removeText: 1 } },
      { beforeText: /^\s*\/\/.+/, afterText: /^.+$/, action: { indentAction: monaco.languages.IndentAction.None, appendText: "// " } },
    ],
  };
  const applyComment = () => {
    for (const lang of ["javascript", "typescript"]) {
      if (Settings.ext.autoCommentBlocks) monaco.languages.setLanguageConfiguration(lang, doc);
    }
  };
  applyComment();
  on("settings", applyComment);
  // พิมพ์ /** ครบแล้วปิดให้เป็น /** */ ทันที
  Ed.editor.onDidType((ch) => {
    if (!Settings.ext.autoCommentBlocks || ch !== "*") return;
    const m = Ed.editor.getModel(), p = Ed.editor.getPosition();
    if (!m || !["javascript", "typescript"].includes(m.getLanguageId())) return;
    const line = m.getLineContent(p.lineNumber);
    if (line.slice(0, p.column - 1).endsWith("/**") && !line.slice(p.column - 1).includes("*/")) {
      Ed.editor.executeEdits("autoComment", [{ range: new monaco.Range(p.lineNumber, p.column, p.lineNumber, p.column), text: " */" }]);
      Ed.editor.setPosition(p);
    }
  });
  // Auto Close Tag: พิมพ์ > หลัง <tag → เติม </tag> (HTML / XML)
  Ed.editor.onDidType((ch) => {
    if (!Settings.ext.autoCloseTag || ch !== ">") return;
    const m = Ed.editor.getModel(), p = Ed.editor.getPosition();
    if (!m || !["html", "xml"].includes(m.getLanguageId())) return;
    const before = m.getLineContent(p.lineNumber).slice(0, p.column - 1);
    const t = before.match(/<([a-zA-Z][\w:.-]*)(?:\s[^<>]*)?>$/);
    if (!t || before.endsWith("/>") || /^(br|hr|img|input|meta|link|area|base|col|embed|source|track|wbr)$/i.test(t[1])) return;
    Ed.editor.executeEdits("autoClose", [{ range: new monaco.Range(p.lineNumber, p.column, p.lineNumber, p.column), text: `</${t[1]}>` }]);
    Ed.editor.setPosition(p);
  });
}

function renderLens() {
  const ed = Ed.editor, model = ed?.getModel();
  if (!model) return;
  if (!Settings.ext.errorLens || model.uri.scheme === "aistream") { Ed.lens = ed.deltaDecorations(Ed.lens, []); return; }
  const markers = monaco.editor.getModelMarkers({ resource: model.uri });
  const byLine = new Map();
  for (const mk of markers) {
    const cur = byLine.get(mk.startLineNumber);
    if (!cur || mk.severity > cur.severity) byLine.set(mk.startLineNumber, mk);
  }
  const S = monaco.MarkerSeverity;
  const decos = [...byLine.values()].map((mk) => {
    const cls = mk.severity >= S.Error ? "lens-error" : mk.severity >= S.Warning ? "lens-warning" : "lens-info";
    return { range: new monaco.Range(mk.startLineNumber, 1, mk.startLineNumber, 1),
      options: { isWholeLine: true, after: { content: `   ${mk.severity >= S.Error ? "⛔" : "⚠"} ${mk.message.split("\n")[0].slice(0, 160)}`, inlineClassName: cls } } };
  });
  Ed.lens = ed.deltaDecorations(Ed.lens, decos);
}

/* ---------- แท็บ ---------- */
function tabById(id) { return Ed.tabs.find((t) => t.id === id); }
function uriOf(path) { return monaco.Uri.parse("file:///" + path.split("/").map(enc).join("/")); }

async function ensureModel(path, text) {
  const uri = uriOf(path);
  let model = monaco.editor.getModel(uri);
  if (!model) {
    if (text === undefined) text = await (await fetch(fsUrl(path))).text();
    model = monaco.editor.createModel(text, langOf(path), uri);
  }
  return model;
}

async function openFile(path, opts = {}) {
  let tab = Ed.tabs.find((t) => t.path === path);
  if (!tab) {
    const kind = isText(path) ? "text" : isImage(path) ? "image" : isAudio(path) ? "audio" : "binary";
    tab = { id: "f:" + path, path, title: baseName(path), kind, dirty: false };
    if (kind === "text") {
      try { tab.model = await ensureModel(path); } catch (e) { return toast("เปิดไฟล์ไม่ได้: " + e.message); }
      tab.savedVersion = tab.model.getAlternativeVersionId();
      if (path.endsWith(".json")) updateSchema(tab);
    }
    const preview = Ed.tabs.find((t) => t.preview && !t.dirty);
    if (opts.preview !== false && preview && Settings.previewTabs !== false) closeTab(preview, true);
    tab.preview = opts.preview === true;
    const i = Ed.active ? Ed.tabs.indexOf(Ed.active) + 1 : Ed.tabs.length;
    Ed.tabs.splice(i, 0, tab);
  } else if (opts.preview === false) tab.preview = false;
  activate(tab);
  if (opts.line && tab.model) {
    Ed.editor.revealLineInCenter(opts.line);
    Ed.editor.setPosition({ lineNumber: opts.line, column: opts.col || 1 });
    Ed.editor.focus();
  }
  return tab;
}

function openSpecial(id, title, html, onShow) {
  let tab = tabById(id);
  if (!tab) {
    tab = { id, title, kind: "special", html, onShow, path: "" };
    Ed.tabs.push(tab);
  } else { tab.html = html; tab.onShow = onShow; tab.rendered = false; }
  activate(tab);
  return tab;
}

function activate(tab) {
  const prev = Ed.active;
  if (prev && prev.model && prev !== tab) prev.viewState = Ed.editor.saveViewState();
  Ed.active = tab;
  const viewer = $("#viewer"), edEl = $("#editor");
  if (tab.kind === "text") {
    viewer.classList.add("hidden");
    edEl.classList.remove("hidden");
    Ed.editor.setModel(tab.model);
    if (tab.viewState) Ed.editor.restoreViewState(tab.viewState);
    Ed.editor.updateOptions({ readOnly: !!tab.live });
    renderLens();
    setTimeout(() => Ed.editor.focus(), 0);
  } else {
    edEl.classList.add("hidden");
    viewer.classList.remove("hidden");
    if (tab.kind === "special") {
      if (!tab.rendered || viewer.dataset.tab !== tab.id) {
        viewer.innerHTML = tab.html;
        tab.rendered = true;
        tab.onShow?.(viewer);
      }
    } else viewer.innerHTML = mediaHtml(tab);
    viewer.dataset.tab = tab.id;
  }
  renderTabs();
  showStatus(tab);
  emit("active", tab);
  store("tabs:" + App.slug, Ed.tabs.filter((t) => t.path).map((t) => t.path));
}

function mediaHtml(tab) {
  const url = fsUrl(tab.path) + "?t=" + Date.now();
  if (tab.kind === "image") {
    return `<div class="img-view"><img src="${url}" onload="this.nextElementSibling.textContent = this.naturalWidth + ' × ' + this.naturalHeight + ' px'">
      <div class="muted small"></div><div class="muted small">${esc(tab.path)}</div></div>`;
  }
  if (tab.kind === "audio") return `<div class="img-view"><audio controls src="${url}"></audio><div class="muted small">${esc(tab.path)}</div></div>`;
  return `<div class="img-view"><div class="muted">ไฟล์ชนิดนี้เปิดดูในนี้ไม่ได้ — <a href="${url}" download>ดาวน์โหลด</a></div></div>`;
}

function renderTabs() {
  const box = $("#tabs");
  box.innerHTML = "";
  for (const t of Ed.tabs) {
    const el = document.createElement("div");
    el.className = "tab" + (t === Ed.active ? " active" : "") + (t.dirty ? " dirty" : "") + (t.preview ? " preview" : "");
    el.title = t.path || t.title;
    el.innerHTML = `<span class="ic">${t.path ? fileIcon(t.path) : t.live ? (Live.cur?.role === t.live ? "🔴" : "") : ""}</span><span class="nm">${esc(t.title)}</span><span class="x" title="ปิด (Alt+W)"><span>×</span></span>`;
    el.onclick = (e) => { if (e.target.closest(".x")) return closeTab(t); activate(t); };
    el.ondblclick = () => { t.preview = false; renderTabs(); };
    el.onauxclick = (e) => { if (e.button === 1) closeTab(t); };
    el.oncontextmenu = (e) => {
      e.preventDefault();
      menu(e.clientX, e.clientY, [
        { label: "ปิด", key: "Alt+W", run: () => closeTab(t) }, { label: "ปิดอันอื่น", run: () => Ed.tabs.filter((x) => x !== t).forEach((x) => closeTab(x)) },
        { label: "ปิดทั้งหมด", run: () => [...Ed.tabs].forEach((x) => closeTab(x)) }, "-",
        { label: "คัดลอก path", disabled: !t.path, run: () => navigator.clipboard.writeText(t.path) },
        { label: "หาในต้นไม้ไฟล์", disabled: !t.path, run: () => revealInTree(t.path) },
      ]);
    };
    box.appendChild(el);
    if (t === Ed.active) setTimeout(() => el.scrollIntoView({ block: "nearest", inline: "nearest" }), 0);
  }
  if (!Ed.tabs.length) showWelcome();
}

async function closeTab(t, silent) {
  if (t.dirty && !silent) {
    const v = await modal("บันทึกก่อนปิด?", `<p>${esc(t.path)} ยังไม่ได้บันทึก</p>`,
      [{ text: "ยกเลิก", value: null }, { text: "ไม่บันทึก", value: "drop" }, { text: "บันทึก", value: "save", primary: true }]);
    if (!v) return;
    if (v === "save") await saveTab(t);
    if (v === "drop" && t.model) t.model.setValue(await (await fetch(fsUrl(t.path))).text());
  }
  const i = Ed.tabs.indexOf(t);
  if (i < 0) return;
  Ed.tabs.splice(i, 1);
  if (t.model && !t.live && !/\.(js|mjs|ts)$/.test(t.path)) {         // สคริปต์เก็บ model ไว้ ให้ import ข้ามไฟล์ยังเติมคำได้
    Ed.schemaMap.delete(t.model.uri.toString());
    t.model.dispose();
  }
  if (Ed.active === t) {
    Ed.active = null;
    const next = Ed.tabs[Math.min(i, Ed.tabs.length - 1)];
    if (next) activate(next); else { Ed.editor.setModel(null); renderTabs(); }
  } else renderTabs();
  store("tabs:" + App.slug, Ed.tabs.filter((x) => x.path).map((x) => x.path));
}

async function saveTab(t, opts = {}) {
  if (!t || !t.model || t.live || (!t.dirty && !opts.force)) return false;
  clearTimeout(t.autoTimer);
  if (Settings.formatOnSave && !opts.auto && Ed.active === t) {
    try { await Ed.editor.getAction("editor.action.formatDocument")?.run(); } catch { }
  }
  const version = t.model.getAlternativeVersionId();
  try {
    await api(P("/fs/" + t.path.split("/").map(enc).join("/")), { method: "PUT", body: t.model.getValue() });
  } catch (e) { toast("❌ บันทึกไม่ได้: " + e.message, 5000); return false; }
  t.savedVersion = version;
  t.dirty = t.model.getAlternativeVersionId() !== version;
  t.preview = false;
  renderTabs();
  emit("saved", t, opts);
  return true;
}
async function saveAll(opts = {}) {
  let n = 0;
  for (const t of Ed.tabs) if (t.dirty && await saveTab(t, opts)) n++;
  return n;
}

function showStatus(tab) {
  $("#sb-lang").textContent = tab?.model ? ({ json: "JSON", javascript: "JavaScript", typescript: "TypeScript" }[tab.model.getLanguageId()] || tab.model.getLanguageId()) : "";
  $("#sb-indent").textContent = tab?.model ? `Spaces: ${Settings.tabSize}` : "";
  const k = tab?.schemaKind;
  $("#sb-schema").textContent = k ? `🧩 ${KIND_TH[k] || k}` : "";
  $("#sb-schema").title = k ? "เติมคำ + ตรวจตาม schema ชนิดนี้ (Ctrl+Space ดูคำแนะนำ)" : "";
  if (!tab?.model) $("#sb-pos").textContent = "";
}

/** ไฟล์ถูกเปลี่ยนจากข้างนอก (สร้างใหม่จากฟอร์ม/AI) → โหลดใหม่ถ้าไม่ได้แก้ค้างไว้ */
async function reloadOpenFiles() {
  for (const t of Ed.tabs) {
    if (!t.model || t.dirty || t.live) continue;
    try {
      const r = await fetch(fsUrl(t.path));
      if (!r.ok) continue;
      const text = await r.text();
      if (text !== t.model.getValue()) {
        const vs = t === Ed.active ? Ed.editor.saveViewState() : null;
        t.model.setValue(text);
        t.savedVersion = t.model.getAlternativeVersionId();
        if (vs) Ed.editor.restoreViewState(vs);
      }
    } catch { }
  }
  renderTabs();
}

/** โหลดสคริปต์ทั้งหมดของแพ็กเป็น model (ให้ import ข้ามไฟล์เติมคำได้) */
async function preloadScripts() {
  const js = App.tree.filter((f) => !f.dir && /^BP\/scripts\/.+\.(js|mjs)$/.test(f.path)).slice(0, 150);
  for (const f of js) { try { await ensureModel(f.path); } catch { } }
}

function disposeAllModels() {
  for (const m of monaco.editor.getModels()) m.dispose();
  Ed.tabs = [];
  Ed.active = null;
  Ed.schemaMap.clear();
  applyJsonSchemas();
}
