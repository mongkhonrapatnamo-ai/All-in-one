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
            { id: "ear_yanyu", name: "§5§lear_yanyu", value: 3, icon: "textures/ui/bunny/ear_yanyu", mode: 0, hide: 0 },
            { id: "ranka", name: "§5§lranka", value: 4, icon: "textures/ui/bunny/ranka", mode: 0, hide: 1 },
            { id: "doll_empty", name: "§5§ldoll_empty", value: 5, icon: "textures/ui/bunny/none", mode: 0, hide: 0 },
            { id: "squid", name: "§5§lsquid", value: 6, icon: "textures/ui/bunny/squid", mode: 0, hide: 0 },
            { id: "yanyu", name: "§5§lyanyu", value: 7, icon: "textures/ui/bunny/yanyu", mode: 0, hide: 1 },
            { id: "ravella", name: "§5§lravella", value: 8, icon: "textures/ui/bunny/ravella", mode: 0, hide: 1 },
        ],
    },
    {
        id: "outfit",
        name: "§0§lชุด (Outfit)",
        icon: "textures/ui/bunny/1",
        prop: "mb:wd_skin",
        modeProp: null,
        save: "bunny:outfit",
        options: [
            { id: "", name: "§4§lไม่ใส่ (None)", value: 0, icon: "textures/ui/bunny/none", mode: 0, hide: 0 },
            { id: "1", name: "§5§l1", value: 1, icon: "textures/ui/bunny/1", mode: 0, hide: 0 },
            { id: "2", name: "§5§l2", value: 2, icon: "textures/ui/bunny/2", mode: 0, hide: 0 },
            { id: "3", name: "§5§l3", value: 3, icon: "textures/ui/bunny/3", mode: 0, hide: 0 },
            { id: "4", name: "§5§l4", value: 4, icon: "textures/ui/bunny/4", mode: 0, hide: 0 },
            { id: "5", name: "§5§l5", value: 5, icon: "textures/ui/bunny/5", mode: 0, hide: 0 },
            { id: "6", name: "§5§l6", value: 6, icon: "textures/ui/bunny/6", mode: 0, hide: 0 },
            { id: "7", name: "§5§l7", value: 7, icon: "textures/ui/bunny/7", mode: 0, hide: 0 },
            { id: "8", name: "§5§l8", value: 8, icon: "textures/ui/bunny/8", mode: 0, hide: 0 },
            { id: "9", name: "§5§l9", value: 9, icon: "textures/ui/bunny/9", mode: 0, hide: 0 },
            { id: "10", name: "§5§l10", value: 10, icon: "textures/ui/bunny/10", mode: 0, hide: 0 },
            { id: "11", name: "§5§l11", value: 11, icon: "textures/ui/bunny/11", mode: 0, hide: 0 },
            { id: "12", name: "§5§l12", value: 12, icon: "textures/ui/bunny/12", mode: 0, hide: 0 },
            { id: "13", name: "§5§l13", value: 13, icon: "textures/ui/bunny/13", mode: 0, hide: 0 },
            { id: "14", name: "§5§l14", value: 14, icon: "textures/ui/bunny/14", mode: 0, hide: 0 },
            { id: "15", name: "§5§l15", value: 15, icon: "textures/ui/bunny/15", mode: 0, hide: 0 },
            { id: "16", name: "§5§l16", value: 16, icon: "textures/ui/bunny/16", mode: 0, hide: 0 },
            { id: "17", name: "§5§l17", value: 17, icon: "textures/ui/bunny/17", mode: 0, hide: 0 },
            { id: "18", name: "§5§l18", value: 18, icon: "textures/ui/bunny/18", mode: 0, hide: 0 },
            { id: "19", name: "§5§l19", value: 19, icon: "textures/ui/bunny/19", mode: 0, hide: 0 },
            { id: "20", name: "§5§l20", value: 20, icon: "textures/ui/bunny/20", mode: 0, hide: 0 },
            { id: "21", name: "§5§l21", value: 21, icon: "textures/ui/bunny/21", mode: 0, hide: 0 },
            { id: "22", name: "§5§l22", value: 22, icon: "textures/ui/bunny/22", mode: 0, hide: 0 },
            { id: "23", name: "§5§l23", value: 23, icon: "textures/ui/bunny/23", mode: 0, hide: 0 },
            { id: "24", name: "§5§l24", value: 24, icon: "textures/ui/bunny/24", mode: 0, hide: 0 },
            { id: "25", name: "§5§l25", value: 25, icon: "textures/ui/bunny/25", mode: 0, hide: 0 },
            { id: "26", name: "§5§l26", value: 26, icon: "textures/ui/bunny/26", mode: 0, hide: 0 },
            { id: "27", name: "§5§l27", value: 27, icon: "textures/ui/bunny/27", mode: 0, hide: 0 },
        ],
    },
    {
        id: "cat",
        name: "อก",
        icon: "textures/ui/bunny/cat",
        prop: "mb:wd_2",
        modeProp: "mb:wd_2m",
        save: "bunny:cat",
        options: [
            { id: "", name: "§4§lไม่ใส่ (None)", value: 0, icon: "textures/ui/bunny/none", mode: 0, hide: 0 },
            { id: "cat", name: "§lอก", value: 1, icon: "textures/ui/bunny/cat", mode: 1, hide: 0 },
            { id: "28", name: "§lอก แบบ 2", value: 2, icon: "textures/ui/bunny/28", mode: 1, hide: 0 },
        ],
    },
];

export const CATEGORY_BY_ID = new Map(CATEGORIES.map((c) => [c.id, c]));
