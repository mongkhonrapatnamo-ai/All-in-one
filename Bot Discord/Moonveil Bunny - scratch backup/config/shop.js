// config/shop.js
// กฎของร้าน: หมวดหมู่ ราคา ออปชันแอดออน ตัวคูณ และค่าต่างๆ
// แก้ราคาหรือเพิ่มออปชันได้จากไฟล์นี้โดยไม่ต้องแตะโค้ดส่วนอื่น

const categories = [
  { key: 'addon', label: 'แอดออน', kind: 'addon' },
  { key: 'addon_plus', label: 'แอดออนพลัง', kind: 'addon_plus' },
  { key: 'figure', label: 'ฟิกกุล่า', kind: 'product' },
  { key: 'particle', label: 'พาทติเคิล', kind: 'product' },
  { key: 'cmh', label: 'คมช', kind: 'product' },
  { key: 'fortune', label: 'ดูดวง', kind: 'product' },
  { key: 'skin', label: 'สกิน', kind: 'product' },
];

module.exports = {
  shopName: 'Moonveil bunny',
  // ยอดเติมต่อคำขอสูงสุด (พอยต์)
  maxTopupPoints: 100000,

  categories,

  addon: {
    basePrice: 20,
    options: [
      { key: 'none', label: 'ไม่มีออปชัน', price: 0 },
      { key: 'tail', label: 'จะงอยขยับ', price: 10 },
      { key: 'hair_physics', label: 'ผมฟิสิกส์', price: 45 },
      { key: 'glow_eyes', label: 'ตาเรืองแสง', price: 10 },
      { key: 'blink_eyes', label: 'ตากระพริบ', price: 40 },
      { key: 'bouncy_chest', label: 'อกเด้ง', price: 45 },
      { key: 'breathing_chest', label: 'อกหายใจ', price: 10 },
      { key: 'smooth_head', label: 'หัวสมูท', price: 50 },
      { key: 'eye_tracking', label: 'ตาตามกล้อง', price: 40 },
      { key: 'skin_follow', label: 'ตามสกิน', price: 40 },
      { key: 'bounce_body', label: 'ตัวเด้งดึ๋ง', price: 40 },
      { key: 'expression', label: 'สีหน้า (ต่อชิ้น)', price: 10, quantity: true },
      { key: 'ui', label: 'ใช้ UI', price: 20 },
      { key: 'store_model', label: 'ใช้โมเดลร้าน', price: 5 },
      { key: 'own_model', label: 'พกโมเดลมาเอง (ต่อชิ้น)', price: 1, quantity: true },
    ],
    // ตัวคูณประเภทงาน เลือกได้อย่างเดียว คูณหลังรวมออปชันแล้ว
    multipliers: [
      { key: 'none', label: 'ไม่คูณ', value: 1 },
      { key: 'cheung', label: 'เชิง (คูณ 2)', value: 2 },
      { key: 'khad', label: 'ขาด (คูณ 4)', value: 4 },
    ],
    quantityMin: 1,
    quantityMax: 20,
  },

  addonPlus: {
    basePrice: 20,
    options: [
      { key: 'short_skill', label: 'สกิลแบบย่อใช้', price: 20 },
      { key: 'select_skill', label: 'สกิลแบบเลือก', price: 20 },
    ],
  },

  pageSize: 10,
  draftTtlMinutes: 15,
  // รายการที่ค้างสถานะ pending นานกว่านี้ตอนบอทเริ่ม จะถูกตรวจซ้ำ
  pendingPurchaseTimeoutMinutes: 5,
  ticketCloseDelayMs: 5000,

  cooldownMs: {
    buy: 3000,
    topup: 5000,
    ticket: 10000,
    redeliver: 5000,
  },

  // ชื่อคำสั่ง (ถ้า Discord ไม่รับชื่อไทย ให้เปลี่ยน inventory เป็น 'inventory')
  commandNames: {
    setupShop: 'setup-shop',
    addProduct: 'add-product',
    addPoints: 'add-points',
    inventory: 'คลังของฉัน',
  },
};
