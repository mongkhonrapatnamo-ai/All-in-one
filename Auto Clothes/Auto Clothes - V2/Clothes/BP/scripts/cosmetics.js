/**
 * ทะเบียนเครื่องแต่งกาย - ไฟล์นี้ถูกสร้างโดย tools/build.py - อย่าแก้ด้วยมือ
 * ให้แก้ที่ tools/wardrobe.json (หรือใช้โปรแกรม Wardrobe Studio) แล้วสั่ง build ใหม่
 */

export const MENU_TITLE = "ตู้เสื้อผ้า (Wardrobe)";

/** ช่องตัวเลขของผู้เล่นที่ใช้เก็บค่า - หนึ่งช่องใส่ได้หลายหมวด */
export const SLOTS = {
    "variant": { event: "bunny:variant_", categories: ["models"] },
    "mark_variant": { event: "bunny:mark_variant_", categories: ["outfit"] },
};

export const CATEGORIES = [
    {
        id: "models",
        name: "§0§lชุดโมเดล (Models)",
        icon: "textures/ui/bunny/anastasia_h1",
        slot: "variant",
        stride: 1,
        prop: "bunny:models",
        options: [
            { id: "", name: "§4§lไม่ใส่ (None)", value: 0, icon: "textures/ui/bunny/none" },
            { id: "anastasia_h1", name: "§5§lAnastasia_H1", value: 1, icon: "textures/ui/bunny/anastasia_h1" },
            { id: "anastasia_h2", name: "§5§lAnastasia_H2", value: 2, icon: "textures/ui/bunny/anastasia_h2" },
            { id: "ear_yanyu", name: "§5§lear_yanyu", value: 3, icon: "textures/ui/bunny/ear_yanyu" },
            { id: "ranka", name: "§5§lranka", value: 4, icon: "textures/ui/bunny/ranka" },
            { id: "doll_empty", name: "§5§ldoll_empty", value: 5, icon: "textures/ui/bunny/none" },
            { id: "squid", name: "§5§lsquid", value: 6, icon: "textures/ui/bunny/squid" },
            { id: "yanyu", name: "§5§lyanyu", value: 7, icon: "textures/ui/bunny/yanyu" },
            { id: "ravella", name: "§5§lravella", value: 8, icon: "textures/ui/bunny/ravella" },
        ],
    },
    {
        id: "outfit",
        name: "§0§lชุด (Outfit)",
        icon: "textures/ui/bunny/1",
        slot: "mark_variant",
        stride: 1,
        prop: "bunny:outfit",
        options: [
            { id: "", name: "§4§lไม่ใส่ (None)", value: 0, icon: "textures/ui/bunny/none" },
            { id: "1", name: "§5§l1", value: 1, icon: "textures/ui/bunny/1" },
            { id: "2", name: "§5§l2", value: 2, icon: "textures/ui/bunny/2" },
            { id: "3", name: "§5§l3", value: 3, icon: "textures/ui/bunny/3" },
            { id: "4", name: "§5§l4", value: 4, icon: "textures/ui/bunny/4" },
            { id: "5", name: "§5§l5", value: 5, icon: "textures/ui/bunny/5" },
            { id: "6", name: "§5§l6", value: 6, icon: "textures/ui/bunny/6" },
            { id: "7", name: "§5§l7", value: 7, icon: "textures/ui/bunny/7" },
            { id: "8", name: "§5§l8", value: 8, icon: "textures/ui/bunny/8" },
            { id: "9", name: "§5§l9", value: 9, icon: "textures/ui/bunny/9" },
            { id: "10", name: "§5§l10", value: 10, icon: "textures/ui/bunny/10" },
            { id: "11", name: "§5§l11", value: 11, icon: "textures/ui/bunny/11" },
            { id: "12", name: "§5§l12", value: 12, icon: "textures/ui/bunny/12" },
            { id: "13", name: "§5§l13", value: 13, icon: "textures/ui/bunny/13" },
            { id: "14", name: "§5§l14", value: 14, icon: "textures/ui/bunny/14" },
            { id: "15", name: "§5§l15", value: 15, icon: "textures/ui/bunny/15" },
            { id: "16", name: "§5§l16", value: 16, icon: "textures/ui/bunny/16" },
            { id: "17", name: "§5§l17", value: 17, icon: "textures/ui/bunny/17" },
            { id: "18", name: "§5§l18", value: 18, icon: "textures/ui/bunny/18" },
            { id: "19", name: "§5§l19", value: 19, icon: "textures/ui/bunny/19" },
            { id: "20", name: "§5§l20", value: 20, icon: "textures/ui/bunny/20" },
            { id: "21", name: "§5§l21", value: 21, icon: "textures/ui/bunny/21" },
            { id: "22", name: "§5§l22", value: 22, icon: "textures/ui/bunny/22" },
            { id: "23", name: "§5§l23", value: 23, icon: "textures/ui/bunny/23" },
            { id: "24", name: "§5§l24", value: 24, icon: "textures/ui/bunny/24" },
            { id: "25", name: "§5§l25", value: 25, icon: "textures/ui/bunny/25" },
            { id: "26", name: "§5§l26", value: 26, icon: "textures/ui/bunny/26" },
            { id: "27", name: "§5§l27", value: 27, icon: "textures/ui/bunny/27" },
        ],
    },
];

export const CATEGORY_BY_ID = new Map(CATEGORIES.map((c) => [c.id, c]));
