// Figma development plugin: builds the Auto Clothes V3 glass dashboard + Glass UI Kit on the current page.
// Same build script that was prepared for the Figma MCP (use_figma), adapted to run locally (no MCP calls needed).
// Safe to run again: it removes only its own previous output and reuses its variables/styles by name.
const newAL = (dir) => { const f = figma.createFrame(); f.layoutMode = dir || 'HORIZONTAL'; f.primaryAxisSizingMode = 'AUTO'; f.counterAxisSizingMode = 'AUTO'; return f; };

async function build() {
  // Auto Clothes V3 — Glass dashboard + mini UI kit. Retry-safe: removes its own previous output, reuses variables/styles by name.
  const SCREEN = 'Dashboard — Glass (Auto Clothes V3)';
  const KIT = 'Glass UI Kit — Auto Clothes V3';
  const out = { ids: {}, errors: [], font: null, counts: {} };
  const err = (w, e) => out.errors.push(w + ': ' + String(e && e.message ? e.message : e));
  const hex = (h) => { h = h.replace('#', ''); return { r: parseInt(h.slice(0, 2), 16) / 255, g: parseInt(h.slice(2, 4), 16) / 255, b: parseInt(h.slice(4, 6), 16) / 255 }; };
  const rgba = (h, a) => Object.assign(hex(h), { a: a == null ? 1 : a });
  const page = figma.currentPage;
  try { page.name = 'Dashboard'; } catch (e) {}
  for (const n of page.children.slice()) {
    if (n.name === SCREEN || n.name === KIT || n.name === 'Outfit Row' || /^(State|Tone|Variant|Style)=/.test(n.name)) n.remove();
  }

  // ---------- tokens: local variables "AC Glass" ----------
  const C = {
    'bg/warm': '#FFF2E8', 'bg/lilac': '#EFEAFF',
    'glass/fill': '#FFFFFF', 'glass/stroke': '#FFFFFF',
    'text/primary': '#1D1B24', 'text/secondary': '#6E697C', 'text/tertiary': '#A19CAE', 'text/inverse': '#FFFFFF',
    'accent/orange': '#FF7A1A', 'accent/orange-soft': '#FFE0CA', 'accent/lilac': '#8B7CF6',
    'surface/dark': '#1D1B24', 'line/divider': '#1D1B24', 'track/off': '#D8D4E1', 'eye/glow': '#4FDDFF',
    'status/success': '#1E9E62', 'status/success-bg': '#DBF4E7',
    'status/warning': '#B26A00', 'status/warning-bg': '#FFEDC4',
    'status/danger': '#D63A3A', 'status/danger-bg': '#FCE0E0',
    'status/info': '#5853D6', 'status/info-bg': '#E6E4FF',
    'status/neutral': '#6E697C', 'status/neutral-bg': '#ECEAF2',
  };
  const F = { 'radius/card': 28, 'radius/control': 999, 'space/card': 20, 'space/gap': 16 };
  const V = {};
  try {
    const cols = await figma.variables.getLocalVariableCollectionsAsync();
    let col = cols.find((c) => c.name === 'AC Glass');
    const have = {};
    if (col) {
      for (const id of col.variableIds) { const v = await figma.variables.getVariableByIdAsync(id); if (v) have[v.name] = v; }
    } else {
      col = figma.variables.createVariableCollection('AC Glass');
      try { col.renameMode(col.modes[0].modeId, 'Light'); } catch (e) {}
    }
    const mode = col.modes[0].modeId;
    for (const k in C) {
      const v = have[k] || figma.variables.createVariable(k, col, 'COLOR');
      v.setValueForMode(mode, rgba(C[k]));
      v.scopes = k.indexOf('text/') === 0 ? ['TEXT_FILL', 'STROKE_COLOR'] : (k === 'glass/stroke' || k === 'line/divider') ? ['STROKE_COLOR'] : k.indexOf('bg/') === 0 ? ['FRAME_FILL'] : ['FRAME_FILL', 'SHAPE_FILL', 'TEXT_FILL', 'STROKE_COLOR'];
      V[k] = v;
    }
    for (const k in F) {
      const v = have[k] || figma.variables.createVariable(k, col, 'FLOAT');
      v.setValueForMode(mode, F[k]);
      v.scopes = k.indexOf('radius') === 0 ? ['CORNER_RADIUS'] : ['GAP'];
      V[k] = v;
    }
  } catch (e) { err('variables', e); }
  const P = (k, op) => {
    let p = { type: 'SOLID', color: hex(C[k]) };
    if (op != null && op < 1) p.opacity = op;
    if (V[k]) { try { p = figma.variables.setBoundVariableForPaint(p, 'color', V[k]); } catch (e) {} }
    return p;
  };
  const RAW = (h, op) => (op != null && op < 1 ? { type: 'SOLID', color: hex(h), opacity: op } : { type: 'SOLID', color: hex(h) });
  const DIAG = [[0.5, 0.5, 0], [-0.5, 0.5, 0.5]];
  const grad = (a, b) => ({ type: 'GRADIENT_LINEAR', gradientTransform: DIAG, gradientStops: [{ position: 0, color: rgba(a) }, { position: 1, color: rgba(b) }] });
  const bindR = (n, k) => { n.cornerRadius = F[k]; if (V[k]) { try { for (const c of ['topLeftRadius', 'topRightRadius', 'bottomLeftRadius', 'bottomRightRadius']) n.setBoundVariable(c, V[k]); } catch (e) {} } };
  const bindPad = (n, k) => { if (V[k]) { try { for (const c of ['paddingTop', 'paddingRight', 'paddingBottom', 'paddingLeft']) n.setBoundVariable(c, V[k]); } catch (e) {} } };
  const bindGap = (n, k) => { if (V[k]) { try { n.setBoundVariable('itemSpacing', V[k]); } catch (e) {} } };

  // ---------- font (Thai-capable; product uses Segoe UI / Leelawadee UI, not available in Figma) ----------
  const fonts = await figma.listAvailableFontsAsync();
  const fam = {};
  for (const f of fonts) { const k = f.fontName.family; (fam[k] = fam[k] || []).push(f.fontName.style); }
  const FAM = ['Anuphan', 'IBM Plex Sans Thai', 'Noto Sans Thai', 'Prompt', 'Kanit', 'Sarabun'].find((x) => fam[x]) || 'Inter';
  const sty = fam[FAM] || ['Regular'];
  const pick = (...rs) => { for (const r of rs) { const s = sty.find((x) => r.test(x)); if (s) return s; } return sty.indexOf('Regular') >= 0 ? 'Regular' : sty[0]; };
  const WT = { r: pick(/^regular$/i), m: pick(/^medium$/i, /^regular$/i), s: pick(/^semi ?bold$/i, /^medium$/i), b: pick(/^bold$/i, /^semi ?bold$/i) };
  for (const k in WT) await figma.loadFontAsync({ family: FAM, style: WT[k] });
  try { await figma.loadFontAsync({ family: 'Inter', style: 'Regular' }); } catch (e) {}
  out.font = { family: FAM, styles: WT };

  // ---------- text styles ----------
  const ROLE = { display: [32, 40, 's', -2], h1: [22, 30, 's', -1], title: [16, 24, 's', 0], body: [14, 21, 'r', 0], strong: [14, 21, 'm', 0], label: [13, 20, 'm', 0], caption: [12, 18, 'r', 0], micro: [11, 16, 'm', 0] };
  const TS = {};
  try {
    const have = await figma.getLocalTextStylesAsync();
    for (const k in ROLE) {
      const r = ROLE[k], nm = 'AC/' + k;
      const s = have.find((x) => x.name === nm) || figma.createTextStyle();
      s.name = nm; s.fontName = { family: FAM, style: WT[r[2]] }; s.fontSize = r[0];
      s.lineHeight = { unit: 'PIXELS', value: r[1] }; s.letterSpacing = { unit: 'PERCENT', value: r[3] };
      TS[k] = s;
    }
  } catch (e) { err('textStyles', e); }
  const styled = [];
  const T = (chars, role, tok, op, name) => {
    const r = ROLE[role];
    const t = figma.createText();
    t.fontName = { family: FAM, style: WT[r[2]] };
    t.characters = chars;
    t.fontSize = r[0];
    t.lineHeight = { unit: 'PIXELS', value: r[1] };
    if (r[3]) t.letterSpacing = { unit: 'PERCENT', value: r[3] };
    t.fills = [P(tok || 'text/primary', op)];
    t.name = name || chars.slice(0, 28);
    styled.push([t, role]);
    return t;
  };

  // ---------- effect styles (glass = background blur + soft shadow) ----------
  const shadow = (c, y, r) => ({ type: 'DROP_SHADOW', color: c, offset: { x: 0, y }, radius: r, spread: 0, visible: true, blendMode: 'NORMAL', showShadowBehindNode: false });
  const GLASS_FX = [{ type: 'BACKGROUND_BLUR', blurType: 'NORMAL', radius: 28, visible: true }, shadow({ r: 0.42, g: 0.28, b: 0.2, a: 0.1 }, 16, 40)];
  const DARK_FX = [{ type: 'BACKGROUND_BLUR', blurType: 'NORMAL', radius: 24, visible: true }, shadow({ r: 0.11, g: 0.1, b: 0.14, a: 0.24 }, 18, 40)];
  const SOFT_FX = [shadow({ r: 0.11, g: 0.1, b: 0.14, a: 0.12 }, 4, 12)];
  const ACC_FX = [shadow({ r: 1, g: 0.48, b: 0.1, a: 0.32 }, 14, 30)];
  const ES = {};
  try {
    const have = await figma.getLocalEffectStylesAsync();
    for (const [nm, fx] of [['Glass/Card', GLASS_FX], ['Glass/Dark', DARK_FX], ['Elevation/Soft', SOFT_FX], ['Elevation/Accent', ACC_FX]]) {
      const s = have.find((x) => x.name === nm) || figma.createEffectStyle();
      s.name = nm; s.effects = fx; ES[nm] = s;
    }
  } catch (e) { err('effectStyles', e); }
  const fxq = [];
  const FX = (n, nm, fx) => { n.effects = fx; fxq.push([n, nm]); };

  // ---------- layout helpers ----------
  const padOf = (f, pad) => { const p = [].concat(pad); const t = p[0], r = p.length > 1 ? p[1] : t, b = p.length > 2 ? p[2] : t, l = p.length > 3 ? p[3] : r; f.paddingTop = t; f.paddingRight = r; f.paddingBottom = b; f.paddingLeft = l; };
  const lay = (f, o) => {
    f.fills = o.fill ? [].concat(o.fill) : [];
    f.clipsContent = false;
    if (o.gap != null) f.itemSpacing = o.gap;
    if (o.pad != null) padOf(f, o.pad);
    if (o.r != null) f.cornerRadius = o.r;
    if (o.align) f.counterAxisAlignItems = o.align;
    if (o.justify) f.primaryAxisAlignItems = o.justify;
    return f;
  };
  const AL = (dir, o) => { o = o || {}; const f = newAL(dir); f.name = o.name || (dir === 'VERTICAL' ? 'Stack' : 'Row'); return lay(f, o); };
  const add = (p, c, h, v) => { p.appendChild(c); if (h) c.layoutSizingHorizontal = h; if (v) c.layoutSizingVertical = v; if (c.type === 'TEXT' && h === 'FILL') c.textAutoResize = 'HEIGHT'; return c; };
  const spacer = (p, axis) => { const s = figma.createFrame(); s.name = 'Spacer'; s.fills = []; p.appendChild(s); s.resize(4, 4); if (axis === 'H') s.layoutSizingHorizontal = 'FILL'; else s.layoutSizingVertical = 'FILL'; return s; };
  const strokeIn = (f, tok, op) => { f.strokes = [P(tok, op)]; f.strokeWeight = 1; f.strokeAlign = 'INSIDE'; return f; };
  const glass = (dir, o) => {
    o = Object.assign({ pad: 20, gap: 16, r: 28 }, o || {});
    const f = AL(dir, o);
    if (o.dark) { f.fills = [P('surface/dark', 0.84)]; strokeIn(f, 'glass/stroke', 0.14); FX(f, 'Glass/Dark', DARK_FX); }
    else { f.fills = [P('glass/fill', o.op != null ? o.op : 0.56)]; strokeIn(f, 'glass/stroke', 0.85); FX(f, 'Glass/Card', GLASS_FX); }
    if (o.r === 28) bindR(f, 'radius/card');
    if (o.pad === 20) bindPad(f, 'space/card');
    return f;
  };
  const pillBox = (name, blur) => { const f = AL('HORIZONTAL', { name, pad: 3, gap: 2, r: 999, align: 'CENTER', fill: P('glass/fill', 0.6) }); strokeIn(f, 'glass/stroke', 0.9); if (blur) FX(f, 'Glass/Card', GLASS_FX); return f; };

  // ---------- icons (Lucide-style strokes, imported as SVG) ----------
  const ICON = {
    dashboard: '<rect width="7" height="9" x="3" y="3" rx="1"/><rect width="7" height="5" x="14" y="3" rx="1"/><rect width="7" height="9" x="14" y="12" rx="1"/><rect width="7" height="5" x="3" y="16" rx="1"/>',
    shirt: '<path d="M20.38 3.46 16 2a4 4 0 0 1-8 0L3.62 3.46a2 2 0 0 0-1.34 2.23l.58 3.47a1 1 0 0 0 .99.84H6v10c0 1.1.9 2 2 2h8a2 2 0 0 0 2-2V10h2.15a1 1 0 0 0 .99-.84l.58-3.47a2 2 0 0 0-1.34-2.23z"/>',
    sword: '<polyline points="14.5 17.5 3 6 3 3 6 3 17.5 14.5"/><line x1="13" x2="19" y1="19" y2="13"/><line x1="16" x2="20" y1="16" y2="20"/><line x1="19" x2="21" y1="21" y2="19"/>',
    folder: '<path d="M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.69-.9L9.6 3.9A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z"/>',
    box: '<path d="M21 8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16Z"/><path d="m3.3 7 8.7 5 8.7-5"/><path d="M12 22V12"/>',
    hammer: '<path d="m15 12-8.373 8.373a1 1 0 1 1-3-3L12 9"/><path d="m18 15 4-4"/><path d="m21.5 11.5-1.914-1.914A2 2 0 0 1 19 8.172V7l-2.26-2.26a6 6 0 0 0-4.202-1.756L9 2.96l.92.82A6.18 6.18 0 0 1 12 8.4V10l2 2h1.172a2 2 0 0 1 1.414.586L18.5 14.5"/>',
    sliders: '<line x1="21" x2="14" y1="4" y2="4"/><line x1="10" x2="3" y1="4" y2="4"/><line x1="21" x2="12" y1="12" y2="12"/><line x1="8" x2="3" y1="12" y2="12"/><line x1="21" x2="16" y1="20" y2="20"/><line x1="12" x2="3" y1="20" y2="20"/><line x1="14" x2="14" y1="2" y2="6"/><line x1="8" x2="8" y1="10" y2="14"/><line x1="16" x2="16" y1="18" y2="22"/>',
    search: '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
    bell: '<path d="M10.268 21a2 2 0 0 0 3.464 0"/><path d="M3.262 15.326A1 1 0 0 0 4 17h16a1 1 0 0 0 .74-1.673C19.41 13.956 18 12.499 18 8A6 6 0 0 0 6 8c0 4.499-1.411 5.956-2.738 7.326"/>',
    eye: '<path d="M2.062 12.348a1 1 0 0 1 0-.696 10.75 10.75 0 0 1 19.876 0 1 1 0 0 1 0 .696 10.75 10.75 0 0 1-19.876 0"/><circle cx="12" cy="12" r="3"/>',
    zap: '<path d="M4 14a1 1 0 0 1-.78-1.63l9.9-10.2a.5.5 0 0 1 .86.46l-1.92 6.02A1 1 0 0 0 13 10h7a1 1 0 0 1 .78 1.63l-9.9 10.2a.5.5 0 0 1-.86-.46l1.92-6.02A1 1 0 0 0 11 14z"/>',
    wind: '<path d="M12.8 19.6A2 2 0 1 0 14 16H2"/><path d="M17.5 8a2.5 2.5 0 1 1 2 4H2"/><path d="M9.8 4.4A2 2 0 1 1 11 8H2"/>',
    glasses: '<circle cx="6" cy="15" r="4"/><circle cx="18" cy="15" r="4"/><path d="M14 15a2 2 0 0 0-4 0"/><path d="M2.5 13 5 7c.7-1.3 1.4-2 3-2"/><path d="M21.5 13 19 7c-.7-1.3-1.5-2-3-2"/>',
    send: '<path d="M14.536 21.686a.5.5 0 0 0 .937-.024l6.5-19a.496.496 0 0 0-.635-.635l-19 6.5a.5.5 0 0 0-.024.937l7.93 3.18a2 2 0 0 1 1.112 1.11z"/><path d="m21.854 2.147-10.94 10.939"/>',
    file: '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="M16 13H8"/><path d="M16 17H8"/>',
    check: '<path d="M20 6 9 17l-5-5"/>',
    alert: '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
    rotate: '<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/>',
    play: '<polygon points="6 3 20 12 6 21 6 3"/>',
  };
  const svgOf = (inner, col) => '<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none">' + inner.replace(/<(path|circle|rect|line|polyline|polygon)\b/g, '<$1 fill="none" stroke="' + col + '" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"') + '</svg>';
  const IC = {};
  const is20 = (n) => n.type === 'INSTANCE' && Math.round(n.width) === 20 && Math.round(n.height) === 20;
  const tint = (root, tok, op) => {
    const list = is20(root) ? [root] : root.findAll(is20);
    for (const ic of list) for (const v of ic.findAll((x) => 'strokes' in x && x.strokes.length > 0)) v.strokes = [P(tok, op)];
  };
  const icon = (k, tok) => { const i = (IC[k] || IC.dashboard).createInstance(); i.name = 'Icon'; if (tok) tint(i, tok); return i; };

  // ---------- UI kit frame (components live here) ----------
  const X0 = 100, Y0 = 100;
  const kit = AL('VERTICAL', { name: KIT, pad: 48, gap: 32, r: 32, fill: grad(C['bg/warm'], C['bg/lilac']) });
  kit.x = X0 + 1440 + 160; kit.y = Y0;
  kit.appendChild(T('Glass UI Kit', 'h1'));
  kit.appendChild(T('Variables: AC Glass · Effect styles: Glass/Card (Background blur 28 + เงานุ่ม), Glass/Dark · Text styles: AC/*', 'caption', 'text/secondary'));
  const kitRow = (label, wrapW) => {
    const sec = AL('VERTICAL', { name: label, gap: 12 }); kit.appendChild(sec);
    sec.appendChild(T(label, 'label', 'text/secondary'));
    const row = AL('HORIZONTAL', { name: label + ' items', gap: 16, align: 'CENTER' }); sec.appendChild(row);
    if (wrapW) { row.resize(wrapW, 40); row.layoutWrap = 'WRAP'; row.counterAxisSpacing = 16; row.layoutSizingVertical = 'HUG'; }
    return row;
  };
  try {
    const sw = kitRow('Colors (Variables)', 760);
    for (const k of ['accent/orange', 'accent/orange-soft', 'accent/lilac', 'surface/dark', 'text/secondary', 'eye/glow', 'status/success', 'status/warning', 'status/danger', 'status/info']) {
      const cell = AL('VERTICAL', { name: k, gap: 6 }); sw.appendChild(cell);
      const r = figma.createRectangle(); r.name = 'Swatch'; cell.appendChild(r); r.resize(64, 44); r.cornerRadius = 12; r.fills = [P(k)];
      cell.appendChild(T(k, 'micro', 'text/secondary'));
    }
  } catch (e) { err('swatches', e); }
  try {
    const row = kitRow('Icons (20 px)', 560);
    for (const k in ICON) {
      try { const n = figma.createNodeFromSvg(svgOf(ICON[k], C['text/primary'])); row.appendChild(n); const c = figma.createComponentFromNode(n); c.name = 'Icon/' + k; c.fills = []; IC[k] = c; }
      catch (e) { err('icon ' + k, e); }
    }
  } catch (e) { err('icons', e); }

  // ---------- components ----------
  const comp = (name, dir, o) => {
    o = o || {};
    const c = figma.createComponent(); c.name = name;
    c.layoutMode = dir; c.primaryAxisSizingMode = 'AUTO'; c.counterAxisSizingMode = 'AUTO';
    lay(c, o);
    if (!o.align) c.counterAxisAlignItems = 'CENTER';
    return c;
  };
  const variantsOf = (s) => (s.type === 'COMPONENT_SET' ? s.children : [s]);
  const textProp = (s, prop, def, layer) => { const key = s.addComponentProperty(prop, 'TEXT', def); for (const v of variantsOf(s)) { const t = v.findOne((n) => n.type === 'TEXT' && n.name === layer); if (t) t.componentPropertyReferences = { characters: key }; } return key; };
  const swapProp = (s, prop, def, layer) => { const key = s.addComponentProperty(prop, 'INSTANCE_SWAP', def.id); for (const v of variantsOf(s)) { const i = v.findOne((n) => n.type === 'INSTANCE' && n.name === layer); if (i) i.componentPropertyReferences = { mainComponent: key }; } return key; };
  const mkSet = (row, name, comps, desc) => {
    const s = figma.combineAsVariants(comps, row); s.name = name;
    s.layoutMode = 'HORIZONTAL'; s.primaryAxisSizingMode = 'AUTO'; s.counterAxisSizingMode = 'AUTO';
    s.itemSpacing = 16; padOf(s, 16); s.counterAxisAlignItems = 'CENTER';
    s.fills = []; s.strokes = [RAW('#9747FF')]; s.strokeWeight = 1; s.dashPattern = [6, 4]; s.cornerRadius = 16;
    if (desc) s.description = desc;
    return s;
  };
  const make = (s, props) => { const base = s.type === 'COMPONENT_SET' ? s.defaultVariant : s; const i = base.createInstance(); if (props) { try { i.setProperties(props); } catch (e) { err('props ' + s.name, e); } } return i; };
  let SEG, SEG_L, PILL, PILL_L, BTN, BTN_L, BTN_I, TGL, NAV, NAV_I, KPI, KPI_L, KPI_V, KPI_N, KPI_I, ROW, ROW_N, ROW_M, ROW_E, ROW_H, ROW_U;
  try {
    const rA = kitRow('Segment · Status pill');
    SEG = mkSet(rA, 'Segment', [true, false].map((sel) => {
      const c = comp('State=' + (sel ? 'Selected' : 'Default'), 'HORIZONTAL', { pad: [8, 16], r: 999, justify: 'CENTER', fill: sel ? P('surface/dark') : null });
      if (sel) FX(c, 'Elevation/Soft', SOFT_FX);
      c.appendChild(T('แท็บ', 'label', sel ? 'text/inverse' : 'text/secondary', null, 'Label'));
      return c;
    }), 'แท็บ/ตัวเลือกแบบเม็ดยา — Selected = พื้นเข้ม');
    SEG_L = textProp(SEG, 'Label', 'แท็บ', 'Label');
    const TONE = { Success: 'success', Warning: 'warning', Danger: 'danger', Info: 'info', Neutral: 'neutral' };
    PILL = mkSet(rA, 'Status Pill', Object.keys(TONE).map((tn) => {
      const k = 'status/' + TONE[tn];
      const c = comp('Tone=' + tn, 'HORIZONTAL', { pad: [4, 10], gap: 6, r: 999, fill: P(k + '-bg') });
      const d = figma.createEllipse(); d.name = 'Dot'; c.appendChild(d); d.resize(6, 6); d.fills = [P(k)];
      c.appendChild(T('สถานะ', 'micro', k, null, 'Label'));
      return c;
    }), 'สถานะของชุด: พร้อมใช้ / เตือน / พัง / ซิงก์ / ข้าม');
    PILL_L = textProp(PILL, 'Label', 'สถานะ', 'Label');
  } catch (e) { err('kit A', e); }
  try {
    const rB = kitRow('Button · Toggle · Nav item');
    BTN = mkSet(rB, 'Button', ['Primary', 'Secondary', 'Accent'].map((vn) => {
      const solid = vn !== 'Secondary';
      const c = comp('Variant=' + vn, 'HORIZONTAL', { pad: [12, 18], gap: 8, r: 999, justify: 'CENTER', fill: vn === 'Primary' ? P('surface/dark') : vn === 'Accent' ? P('accent/orange') : P('glass/fill', 0.72) });
      if (!solid) strokeIn(c, 'glass/stroke', 1);
      if (vn === 'Accent') FX(c, 'Elevation/Accent', ACC_FX); else FX(c, 'Elevation/Soft', SOFT_FX);
      c.appendChild(icon('hammer', solid ? 'text/inverse' : 'text/primary'));
      c.appendChild(T('ปุ่ม', 'strong', solid ? 'text/inverse' : 'text/primary', null, 'Label'));
      return c;
    }), 'ปุ่มเม็ดยา: Primary (เข้ม) / Secondary (กระจก) / Accent (ส้ม) + ไอคอนสลับได้');
    BTN_L = textProp(BTN, 'Label', 'ปุ่ม', 'Label');
    BTN_I = swapProp(BTN, 'Icon', IC.hammer, 'Icon');
    TGL = mkSet(rB, 'Toggle', [true, false].map((on) => {
      const c = figma.createComponent(); c.name = 'State=' + (on ? 'On' : 'Off'); c.resize(40, 24); c.cornerRadius = 12;
      c.fills = [on ? P('accent/orange') : P('track/off')];
      const k = figma.createEllipse(); k.name = 'Knob'; c.appendChild(k); k.resize(18, 18); k.x = on ? 19 : 3; k.y = 3; k.fills = [RAW('#FFFFFF')]; k.effects = SOFT_FX;
      return c;
    }), 'สวิตช์เปิด/ปิด');
    NAV = mkSet(rB, 'Nav Item', [true, false].map((a) => {
      const c = comp('State=' + (a ? 'Active' : 'Default'), 'HORIZONTAL', { pad: 14, r: 18, justify: 'CENTER', fill: a ? P('surface/dark') : null });
      if (a) FX(c, 'Elevation/Soft', SOFT_FX);
      c.appendChild(icon('dashboard', a ? 'text/inverse' : 'text/secondary'));
      return c;
    }), 'ปุ่มเมนูแถบซ้าย (ไอคอนสลับได้)');
    NAV_I = swapProp(NAV, 'Icon', IC.dashboard, 'Icon');
  } catch (e) { err('kit B', e); }
  try {
    const rC = kitRow('KPI card · Outfit row');
    rC.counterAxisAlignItems = 'MIN';
    KPI = mkSet(rC, 'KPI Card', [false, true].map((acc) => {
      const c = comp('Style=' + (acc ? 'Accent' : 'Glass'), 'VERTICAL', { pad: 18, gap: 6, r: 24, align: 'MIN' });
      c.resize(300, 120); c.primaryAxisSizingMode = 'AUTO';
      if (acc) { c.fills = [grad('#FF9D57', '#FF6B1F')]; FX(c, 'Elevation/Accent', ACC_FX); }
      else { c.fills = [P('glass/fill', 0.56)]; strokeIn(c, 'glass/stroke', 0.85); FX(c, 'Glass/Card', GLASS_FX); }
      const top = AL('HORIZONTAL', { name: 'Top', gap: 8, align: 'CENTER' }); add(c, top, 'FILL');
      add(top, T('หัวข้อ', 'label', acc ? 'text/inverse' : 'text/secondary', null, 'Label'), 'FILL');
      const bd = AL('HORIZONTAL', { name: 'Badge', pad: 6, r: 999, fill: P('glass/fill', acc ? 0.22 : 0.9) }); top.appendChild(bd);
      bd.appendChild(icon('shirt', acc ? 'text/inverse' : 'text/primary'));
      c.appendChild(T('0', 'display', acc ? 'text/inverse' : 'text/primary', null, 'Value'));
      add(c, T('รายละเอียด', 'caption', acc ? 'text/inverse' : 'text/secondary', acc ? 0.88 : null, 'Note'), 'FILL');
      return c;
    }), 'การ์ดตัวเลขสรุป: Glass / Accent (ส้ม)');
    KPI_L = textProp(KPI, 'Label', 'หัวข้อ', 'Label'); KPI_V = textProp(KPI, 'Value', '0', 'Value'); KPI_N = textProp(KPI, 'Note', 'รายละเอียด', 'Note'); KPI_I = swapProp(KPI, 'Icon', IC.shirt, 'Icon');
    ROW = comp('Outfit Row', 'HORIZONTAL', { pad: [8, 12], gap: 12 });
    rC.appendChild(ROW);
    ROW.resize(640, 52); ROW.counterAxisSizingMode = 'AUTO';
    ROW.strokes = [P('line/divider', 0.07)]; ROW.strokeAlign = 'INSIDE'; ROW.strokeTopWeight = 0; ROW.strokeLeftWeight = 0; ROW.strokeRightWeight = 0; ROW.strokeBottomWeight = 1;
    ROW.description = 'แถวตารางชุดในตู้: Name, Meta, Eyes, Hair, Updated + Status pill';
    const th = figma.createRectangle(); th.name = 'Thumb'; ROW.appendChild(th); th.resize(36, 36); th.cornerRadius = 10; th.fills = [grad('#F7B2D0', '#C9B8FF')];
    const nc = AL('VERTICAL', { name: 'Name col', gap: 0 }); add(ROW, nc, 'FILL');
    add(nc, T('ชื่อชุด', 'strong', 'text/primary', null, 'Name'), 'FILL');
    add(nc, T('wd_id', 'caption', 'text/tertiary', null, 'Meta'), 'FILL');
    const cell = (txt, w, name, role, tok, al) => { const t = T(txt, role, tok, null, name); ROW.appendChild(t); t.resize(w, t.height); t.textAutoResize = 'HEIGHT'; if (al) t.textAlignHorizontal = al; return t; };
    cell('ตา', 110, 'Eyes', 'body', 'text/secondary');
    cell('ผม', 70, 'Hair', 'body', 'text/secondary');
    const sc = AL('HORIZONTAL', { name: 'Status col' }); ROW.appendChild(sc); sc.resize(100, 24); sc.layoutSizingVertical = 'HUG';
    const sp = make(PILL, { Tone: 'Success', [PILL_L]: 'พร้อมใช้' }); sp.name = 'Status'; sc.appendChild(sp);
    cell('อัปเดต', 76, 'Updated', 'caption', 'text/tertiary', 'RIGHT');
    ROW_N = textProp(ROW, 'Name', 'ชื่อชุด', 'Name'); ROW_M = textProp(ROW, 'Meta', 'wd_id', 'Meta'); ROW_E = textProp(ROW, 'Eyes', 'ตา', 'Eyes'); ROW_H = textProp(ROW, 'Hair', 'ผม', 'Hair'); ROW_U = textProp(ROW, 'Updated', 'อัปเดต', 'Updated');
  } catch (e) { err('kit C', e); }

  // ---------- screen ----------
  const screen = figma.createFrame(); screen.name = SCREEN; screen.resize(1440, 1024); screen.x = X0; screen.y = Y0; screen.clipsContent = true;
  screen.fills = [grad(C['bg/warm'], C['bg/lilac'])];
  const bg = figma.createFrame(); bg.name = 'Background (blur blobs)'; screen.appendChild(bg); bg.x = 0; bg.y = 0; bg.resize(1440, 1024); bg.fills = []; bg.clipsContent = true; bg.constraints = { horizontal: 'STRETCH', vertical: 'STRETCH' };
  for (const [h, op, x, y, s] of [['#FF8B45', 0.5, -200, -240, 640], ['#FFC59C', 0.7, 820, -280, 720], ['#C8B6FF', 0.62, 1000, 470, 760], ['#FFB1CB', 0.48, 140, 640, 600], ['#FFDD87', 0.38, 540, 200, 420]]) {
    const e = figma.createEllipse(); e.name = 'Blob'; bg.appendChild(e); e.x = x; e.y = y; e.resize(s, s); e.fills = [RAW(h, op)]; e.effects = [{ type: 'LAYER_BLUR', blurType: 'NORMAL', radius: 180, visible: true }];
  }
  bg.locked = true;
  const app = AL('HORIZONTAL', { name: 'App', pad: 20, gap: 20 }); screen.appendChild(app); app.x = 0; app.y = 0; app.resize(1440, 1024); app.constraints = { horizontal: 'STRETCH', vertical: 'STRETCH' };
  const side = glass('VERTICAL', { name: 'Sidebar', pad: [16, 14], gap: 8, align: 'CENTER' }); app.appendChild(side); side.resize(76, 984); side.layoutSizingVertical = 'FILL';
  const main = AL('VERTICAL', { name: 'Main', gap: 16 }); add(app, main, 'FILL', 'FILL'); bindGap(main, 'space/gap');
  const top = AL('HORIZONTAL', { name: 'Top bar', gap: 12, align: 'CENTER' }); add(main, top, 'FILL');
  const kr = AL('HORIZONTAL', { name: 'KPIs', gap: 16 }); add(main, kr, 'FILL'); bindGap(kr, 'space/gap');
  const mid = AL('HORIZONTAL', { name: 'Workspace', gap: 16 }); main.appendChild(mid); mid.resize(1304, 400); mid.layoutSizingHorizontal = 'FILL'; bindGap(mid, 'space/gap');
  const prev = glass('VERTICAL', { name: 'Preview 3D', gap: 14 }); add(mid, prev, 'FILL', 'FILL');
  const insp = glass('VERTICAL', { name: 'Inspector', gap: 12 }); mid.appendChild(insp); insp.resize(380, 400); insp.layoutSizingVertical = 'HUG';
  const bot = AL('HORIZONTAL', { name: 'Lists', gap: 16 }); add(main, bot, 'FILL', 'FILL'); bindGap(bot, 'space/gap');
  const tbl = glass('VERTICAL', { name: 'Outfits table', gap: 8 }); add(bot, tbl, 'FILL', 'FILL');
  const hist = glass('VERTICAL', { name: 'Build history', gap: 12 }); bot.appendChild(hist); hist.resize(300, 300); hist.layoutSizingVertical = 'FILL';
  const act = glass('VERTICAL', { name: 'Activity', gap: 14, dark: true }); bot.appendChild(act); act.resize(300, 300); act.layoutSizingVertical = 'FILL';

  try {
    const logo = AL('HORIZONTAL', { name: 'Logo', r: 16, justify: 'CENTER', align: 'CENTER', fill: grad('#FF9D57', '#FF5E8A') });
    side.appendChild(logo); logo.resize(48, 48); FX(logo, 'Elevation/Accent', ACC_FX);
    logo.appendChild(T('AC', 'title', 'text/inverse'));
    const g = figma.createFrame(); g.name = 'Gap'; g.fills = []; side.appendChild(g); g.resize(8, 10);
    for (const [k, a] of [['dashboard', 1], ['shirt', 0], ['sword', 0], ['folder', 0], ['box', 0], ['hammer', 0]]) {
      const n = make(NAV, { State: a ? 'Active' : 'Default', [NAV_I]: IC[k].id }); n.name = 'Nav / ' + k; side.appendChild(n); tint(n, a ? 'text/inverse' : 'text/secondary');
    }
    spacer(side, 'V');
    const st = make(NAV, { State: 'Default', [NAV_I]: IC.sliders.id }); st.name = 'Nav / settings'; side.appendChild(st); tint(st, 'text/secondary');
  } catch (e) { err('sidebar', e); }

  try {
    const tt = AL('VERTICAL', { name: 'Title', gap: 0 }); top.appendChild(tt);
    tt.appendChild(T('Auto Clothes V3', 'h1'));
    tt.appendChild(T('แผงควบคุม · ตู้เสื้อผ้า Epic Fight', 'caption', 'text/secondary'));
    spacer(top, 'H');
    const modes = pillBox('Mode switch', true); top.appendChild(modes);
    for (const [l, s] of [['ไอเทม', 0], ['ตู้เสื้อผ้า', 1], ['คลังไฟล์', 0]]) modes.appendChild(make(SEG, { State: s ? 'Selected' : 'Default', [SEG_L]: l }));
    spacer(top, 'H');
    const search = AL('HORIZONTAL', { name: 'Search', pad: [0, 8, 0, 16], gap: 10, r: 999, align: 'CENTER', fill: P('glass/fill', 0.6) }); strokeIn(search, 'glass/stroke', 0.9); FX(search, 'Glass/Card', GLASS_FX);
    top.appendChild(search); search.resize(272, 44);
    search.appendChild(icon('search', 'text/tertiary'));
    add(search, T('ค้นหาชุดหรือไอเทม…', 'body', 'text/tertiary'), 'FILL');
    const kbd = AL('HORIZONTAL', { name: 'Shortcut', pad: [3, 8], r: 8, fill: P('glass/fill', 0.9) }); search.appendChild(kbd); kbd.appendChild(T('Ctrl K', 'micro', 'text/secondary'));
    const bell = AL('HORIZONTAL', { name: 'Notifications', pad: 12, r: 999, align: 'CENTER', fill: P('glass/fill', 0.6) }); strokeIn(bell, 'glass/stroke', 0.9); FX(bell, 'Glass/Card', GLASS_FX); top.appendChild(bell);
    bell.appendChild(icon('bell', 'text/primary'));
    const dot = figma.createEllipse(); dot.name = 'Unread'; bell.appendChild(dot); dot.layoutPositioning = 'ABSOLUTE'; dot.resize(10, 10); dot.x = 26; dot.y = 9; dot.fills = [P('accent/orange')]; dot.strokes = [RAW('#FFFFFF')]; dot.strokeWeight = 2;
    const b = make(BTN, { Variant: 'Primary', [BTN_L]: 'สร้างแอดออน', [BTN_I]: IC.hammer.id }); top.appendChild(b); tint(b, 'text/inverse');
  } catch (e) { err('top bar', e); }

  try {
    for (const [s, l, v, n, k] of [
      ['Accent', 'ชุดในตู้เสื้อผ้า', '74', 'พร้อมใช้ 72 · เตือน 2 · พัง 0', 'shirt'],
      ['Glass', 'ตาเรืองแสง', '32', 'ลบเอง 2 · บอทลบให้ 30', 'eye'],
      ['Glass', 'ผมฟิสิกส์', '41', 'ปอยละโซ่ · หมุนจากโคนผม', 'wind'],
      ['Glass', 'แอดออนล่าสุด', 'v1.0.37', 'สร้างเสร็จใน 24.7 วิ · ไม่มี error', 'hammer'],
    ]) {
      const c = make(KPI, { Style: s, [KPI_L]: l, [KPI_V]: v, [KPI_N]: n, [KPI_I]: IC[k].id }); c.name = 'KPI / ' + l; add(kr, c, 'FILL'); tint(c, s === 'Accent' ? 'text/inverse' : 'text/primary');
    }
  } catch (e) { err('kpis', e); }

  try {
    const ph = AL('HORIZONTAL', { name: 'Header', gap: 12, align: 'CENTER' }); add(prev, ph, 'FILL');
    const pt = AL('VERTICAL', { name: 'Title', gap: 0 }); add(ph, pt, 'FILL');
    pt.appendChild(T('พรีวิว 3D', 'title'));
    pt.appendChild(T("Stella de L'amour · 64×64 · หัวมองตามเมาส์", 'caption', 'text/secondary'));
    const poses = pillBox('Pose switch', false); ph.appendChild(poses);
    for (const [l, s] of [['ยืน', 0], ['เดิน', 1], ['หันหัว', 0], ['กะพริบตา', 0]]) poses.appendChild(make(SEG, { State: s ? 'Selected' : 'Default', [SEG_L]: l }));
    const stage = AL('VERTICAL', { name: 'Stage', r: 22, justify: 'CENTER', align: 'CENTER', fill: P('glass/fill', 0.36) }); strokeIn(stage, 'glass/stroke', 0.7);
    add(prev, stage, 'FILL', 'FILL'); stage.clipsContent = true; stage.minHeight = 220;
    const fig = figma.createFrame(); fig.name = 'Character (vector placeholder)'; fig.fills = []; fig.clipsContent = false; stage.appendChild(fig); fig.resize(150, 232);
    const R = (nm, x, y, w, h, fill, r, fx) => { const n = figma.createRectangle(); n.name = nm; fig.appendChild(n); n.x = x; n.y = y; n.resize(w, h); n.fills = [fill]; if (r) n.cornerRadius = r; if (fx) n.effects = fx; return n; };
    const E = (nm, x, y, w, h, fill, fx) => { const n = figma.createEllipse(); n.name = nm; fig.appendChild(n); n.x = x; n.y = y; n.resize(w, h); n.fills = [fill]; if (fx) n.effects = fx; return n; };
    const blur = (r) => [{ type: 'LAYER_BLUR', blurType: 'NORMAL', radius: r, visible: true }];
    const hx = 47, hair = '#F29BC2', skin = '#F7D9C4', dress = '#ECE6FF';
    E('Floor shadow', 10, 210, 130, 18, RAW('#1D1B24', 0.16), blur(6));
    R('Hair strand L', hx - 9, 14, 14, 76, RAW(hair), 6); R('Hair strand R', hx + 51, 14, 14, 76, RAW(hair), 6);
    R('Leg L', hx, 136, 28, 76, RAW('#4A4460'), 4); R('Leg R', hx + 28, 136, 28, 76, RAW('#413B55'), 4);
    R('Shoe L', hx, 204, 28, 10, RAW('#2B2737'), 3); R('Shoe R', hx + 28, 204, 28, 10, RAW('#2B2737'), 3);
    R('Arm L', hx - 26, 58, 26, 74, RAW(skin), 6); R('Arm R', hx + 56, 58, 26, 74, RAW(skin), 6);
    R('Sleeve L', hx - 26, 58, 26, 26, RAW(dress), 6); R('Sleeve R', hx + 56, 58, 26, 26, RAW(dress), 6);
    R('Dress', hx, 56, 56, 82, RAW(dress), 6); R('Belt', hx, 94, 56, 8, RAW('#B9A8FF'));
    R('Head', hx, 0, 56, 56, RAW(skin), 8);
    const ht = R('Hair top', hx, 0, 56, 15, RAW(hair), 8); ht.bottomLeftRadius = 0; ht.bottomRightRadius = 0;
    R('Fringe', hx + 5, 13, 46, 7, RAW(hair), 3);
    E('Eye glow L', hx + 7, 25, 19, 19, P('eye/glow', 0.8), blur(7)); E('Eye glow R', hx + 30, 25, 19, 19, P('eye/glow', 0.8), blur(7));
    R('Eye L', hx + 12, 30, 9, 9, P('eye/glow'), 2); R('Eye R', hx + 35, 30, 9, 9, P('eye/glow'), 2);
    R('Mouth', hx + 24, 46, 8, 2, RAW('#D98C7C'), 1);
    const chip = (txt, tok) => { const c = AL('HORIZONTAL', { name: 'Chip', pad: [6, 12], gap: 6, r: 999, align: 'CENTER', fill: P('glass/fill', 0.8) }); strokeIn(c, 'glass/stroke', 0.9); if (tok) { const d = figma.createEllipse(); d.name = 'Dot'; c.appendChild(d); d.resize(8, 8); d.fills = [P(tok)]; } c.appendChild(T(txt, 'caption', 'text/primary')); return c; };
    const sync = chip('ซิงก์กับ Blockbench แล้ว', 'status/success'); stage.appendChild(sync); sync.layoutPositioning = 'ABSOLUTE'; sync.x = 16; sync.y = 16;
    const ctr = AL('VERTICAL', { name: 'View controls', pad: 4, gap: 2, r: 999, align: 'CENTER', fill: P('glass/fill', 0.8) }); strokeIn(ctr, 'glass/stroke', 0.9);
    stage.appendChild(ctr); ctr.layoutPositioning = 'ABSOLUTE';
    for (const k of ['rotate', 'eye', 'play']) { const bt = AL('HORIZONTAL', { name: 'Ctl ' + k, pad: 9, r: 999 }); bt.appendChild(icon(k, 'text/secondary')); ctr.appendChild(bt); }
    ctr.x = Math.max(16, stage.width - 16 - ctr.width); ctr.y = 16; ctr.constraints = { horizontal: 'MAX', vertical: 'MIN' };
    const pf = AL('HORIZONTAL', { name: 'Effects', gap: 8, align: 'CENTER' }); add(prev, pf, 'FILL');
    pf.appendChild(chip('ตาเรืองแสง · 140', 'eye/glow')); pf.appendChild(chip('กะพริบทุก 4 วิ', 'accent/lilac')); pf.appendChild(chip('ผม 4 ปอย · เดินแล้วปลิวไปข้างหลัง', 'accent/orange')); pf.appendChild(chip('แว่นตา · ปิด', 'status/neutral'));
    spacer(pf, 'H'); pf.appendChild(T('เซฟแล้วอัปเดตเอง', 'caption', 'text/tertiary'));
  } catch (e) { err('preview', e); }

  try {
    const ih = AL('HORIZONTAL', { name: 'Header', gap: 12, align: 'CENTER' }); add(insp, ih, 'FILL');
    const th = AL('HORIZONTAL', { name: 'Thumb', r: 14, justify: 'CENTER', align: 'CENTER', fill: grad('#F7B2D0', '#C9B8FF') }); ih.appendChild(th); th.resize(44, 44);
    th.appendChild(T('S', 'title', 'text/inverse'));
    const it = AL('VERTICAL', { name: 'Title', gap: 0 }); add(ih, it, 'FILL');
    add(it, T("Stella de L'amour", 'title'), 'FILL');
    add(it, T('wd_stella · แก้ล่าสุด 2 นาทีที่แล้ว', 'caption', 'text/secondary'), 'FILL');
    ih.appendChild(make(PILL, { Tone: 'Success', [PILL_L]: 'พร้อมใช้' }));
    const tabs = pillBox('Tabs', false); add(insp, tabs, 'FILL');
    for (const [l, s] of [['ตรวจสอบ', 0], ['ตั้งค่า', 0], ['ตา', 1], ['Bones', 0]]) add(tabs, make(SEG, { State: s ? 'Selected' : 'Default', [SEG_L]: l }), 'FILL');
    const sl = AL('VERTICAL', { name: 'Glow level', gap: 10 }); add(insp, sl, 'FILL');
    const slr = AL('HORIZONTAL', { name: 'Label row', gap: 8, align: 'CENTER' }); add(sl, slr, 'FILL');
    add(slr, T('ความสว่างตาเรืองแสง', 'label', 'text/primary'), 'FILL');
    const val = AL('HORIZONTAL', { name: 'Value', pad: [2, 10], r: 999, fill: P('accent/orange-soft') }); slr.appendChild(val); val.appendChild(T('140 / 255', 'micro', 'accent/orange'));
    const track = figma.createFrame(); track.name = 'Slider track'; sl.appendChild(track); track.resize(340, 8); track.layoutSizingHorizontal = 'FILL'; track.cornerRadius = 4; track.fills = [P('line/divider', 0.08)]; track.clipsContent = false;
    const fw = Math.round((track.width * 140) / 255);
    const tf = figma.createRectangle(); tf.name = 'Fill'; track.appendChild(tf); tf.x = 0; tf.y = 0; tf.resize(fw, 8); tf.cornerRadius = 4; tf.fills = [grad('#FFB067', '#FF7A1A')]; tf.constraints = { horizontal: 'SCALE', vertical: 'MIN' };
    const kn = figma.createEllipse(); kn.name = 'Knob'; track.appendChild(kn); kn.resize(20, 20); kn.x = fw - 10; kn.y = -6; kn.fills = [RAW('#FFFFFF')]; kn.strokes = [P('accent/orange')]; kn.strokeWeight = 3; kn.effects = SOFT_FX; kn.constraints = { horizontal: 'SCALE', vertical: 'MIN' };
    const tl = AL('VERTICAL', { name: 'Effect toggles', gap: 0 }); add(insp, tl, 'FILL');
    for (const [k, l, on] of [['zap', 'ตาเรืองแสง (emissive)', 1], ['eye', 'ตากะพริบ', 1], ['wind', 'ผมฟิสิกส์ · ปอยละโซ่', 1], ['glasses', 'ชิ้นเสริม · แว่นตา', 0]]) {
      const r = AL('HORIZONTAL', { name: 'Row / ' + l, pad: [3, 0], gap: 10, align: 'CENTER' }); add(tl, r, 'FILL');
      r.appendChild(icon(k, 'text/secondary')); add(r, T(l, 'body'), 'FILL'); r.appendChild(make(TGL, { State: on ? 'On' : 'Off' }));
    }
    const ab = AL('HORIZONTAL', { name: 'Actions', gap: 10 }); add(insp, ab, 'FILL');
    const b1 = make(BTN, { Variant: 'Secondary', [BTN_L]: 'เปิดใน Blockbench', [BTN_I]: IC.box.id }); add(ab, b1, 'FILL'); tint(b1, 'text/primary');
    const b2 = make(BTN, { Variant: 'Secondary', [BTN_L]: 'ไฟล์ต้นฉบับ', [BTN_I]: IC.file.id }); ab.appendChild(b2); tint(b2, 'text/primary');
  } catch (e) { err('inspector', e); }
  try { const h = Math.max(400, Math.ceil(insp.height)); mid.resize(mid.width, h); mid.layoutSizingHorizontal = 'FILL'; insp.layoutSizingVertical = 'FILL'; } catch (e) { err('mid height', e); }

  try {
    const h = AL('HORIZONTAL', { name: 'Header', gap: 12, align: 'CENTER' }); add(tbl, h, 'FILL');
    add(h, T('ชุดในตู้ล่าสุด', 'title'), 'FILL');
    const flt = pillBox('Filters', false); h.appendChild(flt);
    for (const [l, s] of [['ทั้งหมด 74', 1], ['พร้อม 72', 0], ['เตือน 2', 0], ['พัง 0', 0]]) flt.appendChild(make(SEG, { State: s ? 'Selected' : 'Default', [SEG_L]: l }));
    const cols = AL('HORIZONTAL', { name: 'Columns', pad: [4, 12], gap: 12, align: 'CENTER' }); add(tbl, cols, 'FILL');
    const s36 = figma.createFrame(); s36.name = 'Thumb col'; s36.fills = []; cols.appendChild(s36); s36.resize(36, 4);
    const hc = (txt, w, al) => { const t = T(txt, 'micro', 'text/tertiary'); cols.appendChild(t); if (w) t.resize(w, t.height); else t.layoutSizingHorizontal = 'FILL'; t.textAutoResize = 'HEIGHT'; if (al) t.textAlignHorizontal = al; };
    hc('ชื่อชุด'); hc('ตา', 110); hc('ผม', 70); hc('สถานะ', 100); hc('อัปเดต', 76, 'RIGHT');
    const list = AL('VERTICAL', { name: 'Rows', gap: 0 }); add(tbl, list, 'FILL');
    for (const [n, m, e, hr, tone, tl, u, c1, c2] of [
      ["Stella de L'amour", 'wd_stella · 3 รูป', 'เรือง + กะพริบ', '4 ปอย', 'Success', 'พร้อมใช้', '2 นาที', '#F7B2D0', '#C9B8FF'],
      ['Panda Shop', 'wd_panda_shop · 2 รูป', 'บอทลบตาให้', '9 ปอย', 'Success', 'พร้อมใช้', '12 นาที', '#ECE9F2', '#9C98A8'],
      ['Eltonn_2', 'wd_eltonn_2 · มีแว่นตา', 'ข้าม (ไม่มั่นใจ)', '—', 'Warning', 'ตรวจดู', '1 ชม.', '#FFD7AD', '#FF9A52'],
      ['Kuro512B', 'wd_kuro512b · 512 px', 'ลบตาเอง', '6 ปอย', 'Info', 'ซิงก์แล้ว', 'เมื่อวาน', '#BCC8FF', '#6E70D9'],
    ]) {
      const r = make(ROW, { [ROW_N]: n, [ROW_M]: m, [ROW_E]: e, [ROW_H]: hr, [ROW_U]: u }); r.name = 'Row / ' + n; add(list, r, 'FILL');
      const st = r.findOne((x) => x.type === 'INSTANCE' && x.name === 'Status'); if (st) st.setProperties({ Tone: tone, [PILL_L]: tl });
      const tb = r.findOne((x) => x.name === 'Thumb'); if (tb) tb.fills = [grad(c1, c2)];
    }
  } catch (e) { err('table', e); }

  try {
    const h = AL('HORIZONTAL', { name: 'Header', gap: 8, align: 'CENTER' }); add(hist, h, 'FILL');
    add(h, T('ประวัติการสร้าง', 'title'), 'FILL'); h.appendChild(T('8 ครั้งล่าสุด', 'caption', 'text/tertiary'));
    const lb = AL('VERTICAL', { name: 'Latest', gap: 0 }); add(hist, lb, 'FILL');
    const vr = AL('HORIZONTAL', { name: 'Value', gap: 6, align: 'BASELINE' }); lb.appendChild(vr);
    vr.appendChild(T('24.7', 'display')); vr.appendChild(T('วินาที', 'label', 'text/secondary'));
    add(lb, T('v1.0.37 · ใส่ได้ 2/2 ชิ้น · เร็วขึ้น 2%', 'caption', 'text/secondary'), 'FILL');
    spacer(hist, 'V');
    const d = [31.2, 28.4, 35.1, 26.0, 27.3, 29.8, 25.2, 24.7];
    const ch = AL('HORIZONTAL', { name: 'Bars', align: 'MAX', justify: 'SPACE_BETWEEN' }); hist.appendChild(ch); ch.resize(260, 96); ch.layoutSizingHorizontal = 'FILL';
    d.forEach((v, i) => { const b = figma.createRectangle(); b.name = 'v1.0.' + (30 + i); ch.appendChild(b); b.resize(20, Math.round((v / 35.1) * 92)); b.cornerRadius = 6; b.fills = [i === d.length - 1 ? P('accent/orange') : P('accent/orange-soft')]; });
    const ax = AL('HORIZONTAL', { name: 'Axis', justify: 'SPACE_BETWEEN' }); add(hist, ax, 'FILL');
    d.forEach((v, i) => { const t = T(String(30 + i), 'micro', i === d.length - 1 ? 'text/primary' : 'text/tertiary'); ax.appendChild(t); t.resize(20, t.height); t.textAutoResize = 'HEIGHT'; t.textAlignHorizontal = 'CENTER'; });
  } catch (e) { err('history', e); }

  try {
    const h = AL('HORIZONTAL', { name: 'Header', gap: 8, align: 'CENTER' }); add(act, h, 'FILL');
    add(h, T('กิจกรรมล่าสุด', 'title', 'text/inverse'), 'FILL'); h.appendChild(T('Log', 'caption', 'text/inverse', 0.55));
    for (const [k, tok, l1, l2] of [
      ['box', 'accent/lilac', 'รับงานที่แก้ใน Blockbench', 'Kuro512B.blink.png · 2 นาทีที่แล้ว'],
      ['check', 'status/success', 'สร้างแอดออน v1.0.37 เสร็จ', 'ใส่ได้ 2/2 ชิ้น · 24.7 วิ'],
      ['alert', 'accent/orange', 'Eltonn_2 · ข้ามตาเรืองแสง', 'บอทไม่มั่นใจ — ลบตาเองได้'],
    ]) {
      const r = AL('HORIZONTAL', { name: 'Item', gap: 10, align: 'MIN' }); add(act, r, 'FILL');
      const bd = AL('HORIZONTAL', { name: 'Badge', pad: 7, r: 12, fill: P('glass/fill', 0.1) }); r.appendChild(bd); bd.appendChild(icon(k, tok));
      const tx = AL('VERTICAL', { name: 'Text', gap: 0 }); add(r, tx, 'FILL');
      add(tx, T(l1, 'label', 'text/inverse'), 'FILL'); add(tx, T(l2, 'caption', 'text/inverse', 0.55), 'FILL');
    }
    spacer(act, 'V');
    const s = make(BTN, { Variant: 'Accent', [BTN_L]: 'ส่งเข้า Minecraft', [BTN_I]: IC.send.id }); add(act, s, 'FILL'); tint(s, 'text/inverse');
  } catch (e) { err('activity', e); }

  // ---------- apply styles, validate, screenshot ----------
  let tsFail = 0, fxFail = 0;
  for (const [t, role] of styled) { if (TS[role]) { try { await t.setTextStyleIdAsync(TS[role].id); } catch (e) { if (!tsFail++) err('apply text style', e); } } }
  for (const [n, nm] of fxq) { if (ES[nm]) { try { await n.setEffectStyleIdAsync(ES[nm].id); } catch (e) { if (!fxFail++) err('apply effect style', e); } } }
  try {
    const all = screen.findAll(() => true);
    const types = {};
    for (const n of all) types[n.type] = (types[n.type] || 0) + 1;
    out.counts = { screenNodes: all.length, types, kitNodes: kit.findAll(() => true).length, textStyled: styled.length - tsFail, fxStyled: fxq.length - fxFail,
      wrongFont: all.filter((n) => n.type === 'TEXT' && n.fontName !== figma.mixed && n.fontName.family !== FAM).length,
      imageFills: all.filter((n) => Array.isArray(n.fills) && n.fills.some((f) => f.type === 'IMAGE')).length };
    const over = [];
    for (const f of all) {
      if (f.type !== 'FRAME' || f.layoutMode !== 'VERTICAL') continue;
      const kids = f.children.filter((c) => c.visible && c.layoutPositioning !== 'ABSOLUTE');
      const need = f.paddingTop + f.paddingBottom + kids.reduce((s, c) => s + c.height, 0) + Math.max(0, kids.length - 1) * f.itemSpacing;
      if (need > f.height + 1) over.push(f.name + ' ' + Math.round(need) + '>' + Math.round(f.height));
    }
    out.overflow = over;
    out.bounds = { mid: Math.round(mid.height), insp: Math.round(insp.height), bot: Math.round(bot.height), tbl: Math.round(tbl.height), prev: Math.round(prev.width) };
  } catch (e) { err('validate', e); }
  try { figma.currentPage.selection = [screen]; figma.viewport.scrollAndZoomIntoView([screen, kit]); } catch (e) {}
  out.ids = { screen: screen.id, kit: kit.id, sidebar: side.id, main: main.id, preview: prev.id, inspector: insp.id, table: tbl.id, history: hist.id, activity: act.id,
    sets: { Segment: SEG && SEG.id, StatusPill: PILL && PILL.id, Button: BTN && BTN.id, Toggle: TGL && TGL.id, NavItem: NAV && NAV.id, KPICard: KPI && KPI.id, OutfitRow: ROW && ROW.id } };
  return out;

}

build().then((out) => {
  console.log('[Auto Clothes dashboard]', JSON.stringify(out, null, 1));
  const warn = out.errors.length ? ' · คำเตือน ' + out.errors.length + ' รายการ (ดู Console): ' + out.errors[0] : '';
  figma.closePlugin('✓ สร้าง Dashboard + UI Kit เสร็จ (ฟอนต์ ' + (out.font && out.font.family) + ')' + warn);
}, (e) => {
  console.error(e);
  figma.closePlugin('❌ สร้างไม่สำเร็จ: ' + (e && e.message ? e.message : e));
});
