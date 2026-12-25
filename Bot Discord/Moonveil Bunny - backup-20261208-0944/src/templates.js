// Shop texts that staff can rewrite from Discord with /ข้อความ แก้
// {ตัวแปร} gets filled by the bot, :emoji: becomes the server's custom emoji.
const db = require('./db.js');

const RIGHTS = [
  '•  ไม่สามารถแจกจ่ายได้',
  '•  สามารถดัดแปลง สี ได้',
  '•  ไม่สามารถดัดแปลงและนำไปขายต่อได้',
  '•  ให้ cr.{ร้าน} 🐰',
  'สอบถามเพิ่มเติมที่ https://discord.com/channels/1405197158877233253/1405776207135379499'
].join('\n');

const DEFAULTS = {
  receipt: [
    'ใบเสร็จ 🧾 : {สินค้า} :note2:',
    'ขอบคุณที่อุดหนุน {ร้าน} นะคะ 🐰',
    '',
    ':pinned: รหัสสินค้า {รหัส} เก็บรหัสดีๆนะคะ :note:',
    'สินค้าเป็น {สิทธิ์สินค้า} ราคา {ราคา}',
    '',
    'ยอดคงเหลือ : {คงเหลือ} :fire~1:',
    '',
    'สิทธิ์ของผู้ซื้อ :hourglass~2:',
    '{สิทธิ์ผู้ซื้อ}',
    '',
    'ไฟล์หายหาไม่เจอ /คลังของฉัน ได้เลย :bunny_1:'
  ].join('\n'),

  product: [
    '{สินค้า} :note2:',
    '{รายละเอียด}',
    ' ราคา {ราคา}  :fire~1:',
    'สิทธิ์สินค้า : {สิทธิ์สินค้า} :pinned:',
    'หมวดหมู่ : {หมวด}',
    '{เวอร์ชัน}',
    'ส่งงานทาง DM เท่านั้นนะคะ  :moon:',
    'รับงานได้ตลอดเพียงแค่ /คลังของฉัน',
    'สิทธิ์ผู้ซื้อ :',
    '{สิทธิ์ผู้ซื้อ}'
  ].join('\n'),

  shop: [
    'ร้านค้าสำเร็จ {ร้าน} 🐰',
    'จะได้รับงานใน Dm ส่วนตัวของลูกค้าเลยค่ะ',
    '',
    '**วิธีการซื้อสินค้า**',
    'กด **ดูสินค้า** แล้วจะมีหมวดหมู่ให้เลือกค่ะ',
    'เช็ครายละเอียดสินค้าดีๆก่อนซื้อนะ',
    'กด **เติมเงิน** ซอง TrueMoney เข้าทันทีเลย',
    '1บาท = 1 พอยต์ นะ',
    'กด **เช็คเงิน** เพื่อดูยอดที่เหลือ',
    'หากใช้ธนาคาร กด **เติมเงิน** > **โอนธนาคาร** แล้วแจ้งสลิปรับพอยต์ก่อนน้าา',
    'กด **คลังของฉัน** เพื่อรับไฟล์ที่เคยซื้ออีกครั้ง ! !',
    'หากไม่ขึ้นกดตั๋วแจ้งได้เลย',
    '',
    'หากไม่ใช่งานที่สามารถแจกได้ห้ามส่งต่อ นะ  :warn: ทางเราไม่คืนเงินนะคะถ้าเติมยอดเกิน ขออภัยด้วยจริงๆค่ะ',
    ':wing2: :ribbon2: ขอบคุณที่ใช้บริการนะคะ :ribbon2: :wing1:',
    '',
    '**สิทธิ์ของผู้ซื้อ**',
    '{สิทธิ์ผู้ซื้อ}'
  ].join('\n'),

  topup: [
    '**เติมพอยต์** 1 บาท = 1 พอยต์',
    '',
    '**ซอง TrueMoney** ({โหมดซอง})',
    '**1.** เปิดแอป TrueMoney > ส่งซองของขวัญ แบ่งให้ **1 คน**',
    '**2.** คัดลอกลิงก์ซอง แล้วกด **ใส่ลิงก์ซอง** ด้านล่าง',
    '',
    '**โอนธนาคาร / พร้อมเพย์** (แอดมินยืนยัน)',
    '**1.** กด **โอนธนาคาร** เพื่อดู QR',
    '**2.** โอนแล้วพิมพ์ `/แจ้งสลิป` แนบรูปสลิปและใส่จำนวนเงิน',
    '**3.** แอดมินตรวจแล้วพอยต์เข้า บอทแจ้งทาง DM',
    '',
    '-# ลิงก์ซองใช้ได้ครั้งเดียว อย่าส่งให้คนอื่นน้า · ทางเราไม่คืนเงินถ้าเติมยอดเกินนะคะ :warn:'
  ].join('\n'),

  ticket: [
    '**สั่งทำงาน**',
    'อยากได้แอดออน โมเดล หรือสกินแบบของตัวเอง กดปุ่มด้านล่างได้เลยค่ะ',
    '',
    '**1.** กรอกรายละเอียดงานสั้น ๆ',
    '**2.** บอทเปิดห้องคุยส่วนตัวกับทีมงาน (เห็นแค่คุณกับแอดมิน)',
    '**3.** แอดมินประเมินราคา แล้วกดจ่ายด้วยพอยต์ในห้องนั้นได้เลย',
    '',
    '-# เปิดได้พร้อมกันสูงสุด 3 ตั๋วต่อคน'
  ].join('\n'),

  addon: [
    '**คิดราคาแอดออน** 🐰',
    'เลือกออปชันที่อยากได้ บอทคำนวณราคาให้ทันที',
    '',
    '**1.** กดปุ่ม **คิดราคาแอดออน** หรือ **คิดราคาแอดออนพลัง**',
    '**2.** เลือกออปชัน กรอกจำนวน (ถ้ามี) และเลือกประเภทงาน',
    '**3.** กด **ยืนยันสั่งทำ** หักพอยต์ทันที ทีมงานรับงานในคิว',
    '**4.** บอทแจ้งทาง DM ตอนรับงาน งานเสร็จ หรือถูกยกเลิก (ยกเลิกคืนพอยต์ให้)',
    '',
    '-# ดูสถานะได้ที่ /ออเดอร์ของฉัน · 1 บาท = 1 พอยต์'
  ].join('\n'),

  rights: RIGHTS
};

const INFO = {
  shop: { label: 'แผงร้านค้า', vars: ['ร้าน', 'สิทธิ์ผู้ซื้อ'], panel: true },
  topup: { label: 'แผงเติมเงิน', vars: ['ร้าน', 'โหมดซอง', 'สิทธิ์ผู้ซื้อ'], panel: true },
  ticket: { label: 'แผงสั่งทำงาน (ตั๋ว)', vars: ['ร้าน', 'สิทธิ์ผู้ซื้อ'], panel: true },
  addon: { label: 'แผงคิดราคาแอดออน', vars: ['ร้าน', 'สิทธิ์ผู้ซื้อ'], panel: true },
  receipt: { label: 'ใบเสร็จ (ส่งทาง DM)', vars: ['ร้าน', 'สินค้า', 'รหัส', 'สิทธิ์สินค้า', 'ราคา', 'คงเหลือ', 'สิทธิ์ผู้ซื้อ', 'หมวด', 'เลขรายการ'] },
  product: { label: 'โพสต์สินค้า', vars: ['ร้าน', 'สินค้า', 'รายละเอียด', 'ราคา', 'สิทธิ์สินค้า', 'หมวด', 'เวอร์ชัน', 'สิทธิ์ผู้ซื้อ', 'รหัส'] },
  rights: { label: 'สิทธิ์ของผู้ซื้อ (มาตรฐาน)', vars: ['ร้าน'] }
};

function get(kind) {
  const t = db.getSettings().templates || {};
  return typeof t[kind] === 'string' && t[kind].trim() ? t[kind] : DEFAULTS[kind];
}

function set(kind, text) {
  const t = { ...(db.getSettings().templates || {}) };
  if (text == null) delete t[kind]; else t[kind] = String(text);
  db.updateSettings({ templates: t });
}

function isCustom(kind) {
  const t = db.getSettings().templates || {};
  return typeof t[kind] === 'string' && !!t[kind].trim();
}

// Fills {ตัวแปร}. A line that only held an empty variable disappears.
function fill(text, vars) {
  const all = { ร้าน: db.getSettings().brand || 'Moonveil bunny', ...vars };
  const out = [];
  for (const line of String(text).split('\n')) {
    let hadVar = false;
    const filled = line.replace(/\{([^{}\n]{1,30})\}/g, (m, k) => {
      if (!(k in all)) return m;
      hadVar = true;
      return all[k] == null ? '' : String(all[k]);
    });
    if (hadVar && !filled.trim()) continue;
    out.push(filled);
  }
  return out.join('\n').replace(/\n{3,}/g, '\n\n').trim();
}

// default buyer rights, or the product's own rights
function rightsFor(p) {
  if (p && p.rights) return p.rights;
  return fill(get('rights'), {});
}

// ---------- custom emoji ----------
const FALLBACK = {
  note: '📝', pinned: '📌', pin: '📌', fire: '🔥', hourglass: '⏳', bunny: '🐰', moon: '🌙',
  warn: '⚠️', warning: '⚠️', wing: '🪽', ribbon: '🎀', heart: '💗', star: '⭐'
};
const emojiCache = new Map(); // guildId -> { at, list }

async function guildEmojis(guild) {
  if (!guild || !guild.emojis) return [];
  const hit = emojiCache.get(guild.id);
  if (hit && Date.now() - hit.at < 10 * 60e3) return hit.list;
  let list = [];
  try {
    const col = await guild.emojis.fetch();
    list = [...col.values()]
      .map(e => ({ name: e.name, id: e.id, str: e.toString() }))
      .sort((a, b) => (BigInt(a.id) < BigInt(b.id) ? -1 : 1));
  } catch (err) {
    console.warn('[EMOJI] โหลดอีโมจิของเซิร์ฟไม่ได้:', err.message);
  }
  emojiCache.set(guild.id, { at: Date.now(), list });
  return list;
}

function clearEmojiCache() { emojiCache.clear(); }

// :fire: -> <:fire:123>, :fire~1: -> the second emoji called "fire" (same as Discord's own naming)
async function emojify(text, guild) {
  if (!text || !String(text).includes(':')) return text;
  const list = await guildEmojis(guild);
  const over = db.getSettings().emojis || {};
  return String(text).replace(/(<a?)?:([A-Za-z0-9_]{2,32})(?:~(\d{1,2}))?:(\d{15,22}>)?/g, (m, open, name, n, close) => {
    if (open || close) return m; // already a real emoji
    const key = n ? `${name}~${n}` : name;
    if (over[key]) return over[key];
    if (over[name] && !n) return over[name];
    const same = list.filter(e => e.name === name);
    const pick = same[n ? Number(n) : 0] || same[0];
    if (pick) return pick.str;
    const base = name.toLowerCase().replace(/_?\d+$/, '');
    return FALLBACK[base] || m;
  });
}

// fill + emoji in one go, cut to the embed limit
async function render(kind, guild, vars = {}) {
  const text = fill(get(kind), { สิทธิ์ผู้ซื้อ: fill(get('rights'), {}), ...vars });
  return (await emojify(text, guild)).slice(0, 4096);
}

module.exports = { DEFAULTS, INFO, get, set, isCustom, fill, render, rightsFor, emojify, clearEmojiCache };
