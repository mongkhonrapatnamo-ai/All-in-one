/**
 * ทะเบียนเครื่องแต่งกาย - ไฟล์นี้ถูกสร้างโดย tools/build.py - อย่าแก้ด้วยมือ
 * ให้แก้ที่ tools/wardrobe.json (หรือใช้โปรแกรม Wardrobe Studio) แล้วสั่ง build ใหม่
 */

export const MENU_TITLE = "ตู้เสื้อผ้า (Wardrobe)";

/** ช่องตัวเลขของผู้เล่นที่ใช้เก็บค่า - หนึ่งช่องใส่ได้หลายหมวด */
export const SLOTS = {
    "variant": { event: "bunny:variant_", categories: ["models"] },
};

export const CATEGORIES = [
    {
        id: "models",
        name: "§0§lชุดโมเดล (Models)",
        icon: "textures/ui/bunny/black_hair_red_eyes",
        slot: "variant",
        stride: 1,
        prop: "bunny:models",
        options: [
            { id: "", name: "§4§lไม่ใส่ (None)", value: 0, icon: "textures/ui/bunny/none" },
            { id: "black_hair_red_eyes", name: "§5§lBlack hair, red eyes", value: 1, icon: "textures/ui/bunny/black_hair_red_eyes" },
        ],
    },
];

export const CATEGORY_BY_ID = new Map(CATEGORIES.map((c) => [c.id, c]));
