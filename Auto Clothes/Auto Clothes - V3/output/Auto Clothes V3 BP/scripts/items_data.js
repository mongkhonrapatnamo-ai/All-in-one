// สร้างอัตโนมัติจาก *.item.json — ห้ามแก้ตรงนี้
export const ITEMS = {
  "autoclothes:free_hat": {
    "offhand": false,
    "held": [],
    "worn": [
      {
        "effect": "night_vision",
        "amplifier": 0
      }
    ],
    "hit": null,
    "hurt": null,
    "block": null
  }
};
export const NS = "autoclothes";
// (V3) ของที่กดแล้วใส่เลย (ไม่เปลืองช่องเกราะ): ID -> property ของช่อง + เลขของชิ้น
export const FREE = {
  "autoclothes:free_hat": {
    "prop": "autoclothes:fw_head",
    "value": 1,
    "name": "หมวกกดแล้วใส่ (ทดสอบ)"
  }
};
