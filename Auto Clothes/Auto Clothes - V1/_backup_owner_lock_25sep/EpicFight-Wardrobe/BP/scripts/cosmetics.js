/**
 * ทะเบียนเครื่องแต่งกาย (โหมดคู่ Epic Fight) - ไฟล์นี้ถูกสร้างโดย tools/build.py - อย่าแก้ด้วยมือ
 * ให้แก้ที่ tools/wardrobe.json (หรือใช้โปรแกรม Wardrobe Studio) แล้วสั่ง build ใหม่
 * ค่าถูกส่งเป็น entity property ของ Epic Fight ผ่าน player.setProperty() - แพ็กนี้ไม่มี player.json ของตัวเอง
 */

export const MODE = "epicfight";
export const MENU_TITLE = "ตู้เสื้อผ้า (Wardrobe)";
export const REQUIRED = ["mb:wd_skin", "mb:wd_1", "mb:wd_2", "mb:wd_3"];

// "แทนที่ส่วนของตัว": โมเดลที่ทำมาใส่แทนหัว/ตัวจริง -> สั่ง Epic Fight ซ่อน bone ส่วนนั้น
// ตั้งค่าเริ่มต้นของแต่ละชิ้นได้ในทะเบียนโมเดล (wardrobe.json -> models -> "hide": ["head"])
export const HIDE_PROP = "mb:wd_hide";
export const HIDE_BITS = {"head": 1, "body": 2, "arms": 4, "legs": 8};
// (25 ก.ย.) property ทุกช่องที่ Epic Fight เปิดไว้ — ช่องที่ไม่มีหมวดใช้ (เช่นลบหมวดไปแล้ว) จะถูกล้างเป็น 0
//  ตอนเข้าเกม/ถอดทั้งหมด ไม่งั้นค่าเก่าที่ค้างในตัวผู้เล่นยังโชว์ชิ้นที่ลบไปแล้ว
export const SLOT_PROPS = ["mb:wd_skin", "mb:wd_1", "mb:wd_1m", "mb:wd_2", "mb:wd_2m", "mb:wd_3", "mb:wd_3m"];

export const CATEGORIES = [
    {
        id: "models",
        name: "§0§lชุดโมเดล (Models)",
        icon: "textures/ui/bunny/anastasia_h1",
        prop: "mb:wd_1",
        modeProp: "mb:wd_1m",
        save: "bunny:models",
        options: [
            { id: "", name: "§4§lไม่ใส่ (None)", value: 0, icon: "textures/ui/bunny/none", mode: 0, hide: 0 },
            { id: "anastasia_h1", name: "§5§lAnastasia_H1", value: 1, icon: "textures/ui/bunny/anastasia_h1", mode: 0, hide: 1 },
            { id: "anastasia_h2", name: "§5§lAnastasia_H2", value: 2, icon: "textures/ui/bunny/anastasia_h2", mode: 0, hide: 1 },
        ],
    },
    {
        id: "cat",
        name: "อก",
        icon: "textures/ui/bunny/chest",
        prop: "mb:wd_2",
        modeProp: "mb:wd_2m",
        save: "bunny:cat",
        options: [
            { id: "", name: "§4§lไม่ใส่ (None)", value: 0, icon: "textures/ui/bunny/none", mode: 0, hide: 0 },
            { id: "chest", name: "§5§lChest", value: 1, icon: "textures/ui/bunny/chest", mode: 1, hide: 0 },
        ],
    },
];

export const CATEGORY_BY_ID = new Map(CATEGORIES.map((c) => [c.id, c]));
